"""Download 10–30 m tank-detection features for private reference samples."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import ee
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]


def mask_s2(image: ee.Image) -> ee.Image:
    scl = image.select("SCL")
    mask = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
    scaled = image.updateMask(mask).select(["B3", "B4", "B8", "B11"]).multiply(.0001)
    ndwi = scaled.normalizedDifference(["B3", "B8"]).rename("ndwi")
    mndwi = scaled.normalizedDifference(["B3", "B11"]).rename("mndwi")
    ndvi = scaled.normalizedDifference(["B8", "B4"]).rename("ndvi")
    return ee.Image.cat([ndwi, mndwi, ndvi]).copyProperties(image, ["system:time_start"])


def stack(cfg: dict, region: ee.Geometry) -> ee.Image:
    s2 = ee.ImageCollection(cfg["gee"]["datasets"]["sentinel2"]).filterBounds(region).filterDate("2019-01-01", "2026-11-10").map(mask_s2)
    dry = s2.filter(ee.Filter.calendarRange(1, 3, "month"))
    post = s2.filter(ee.Filter.calendarRange(10, 12, "month"))
    dry_stats = dry.select(["ndwi", "mndwi", "ndvi"]).reduce(ee.Reducer.median().combine(ee.Reducer.stdDev(), "", True)).rename(
        ["dry_ndwi", "dry_mndwi", "dry_ndvi", "dry_ndwi_sd", "dry_mndwi_sd", "dry_ndvi_sd"])
    post_stats = post.select(["ndwi", "mndwi", "ndvi"]).reduce(ee.Reducer.median().combine(ee.Reducer.stdDev(), "", True)).rename(
        ["post_ndwi", "post_mndwi", "post_ndvi", "post_ndwi_sd", "post_mndwi_sd", "post_ndvi_sd"])
    water_frequency = s2.select("mndwi").map(lambda image: image.gt(0).rename("water")).mean().rename("s2_water_frequency")
    s1 = ee.ImageCollection(cfg["gee"]["datasets"]["sentinel1"]).filterBounds(region).filterDate("2019-01-01", "2026-11-10").filter(ee.Filter.eq("instrumentMode", "IW")).filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")).filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    sar = s1.select(["VV", "VH"]).reduce(ee.Reducer.median().combine(ee.Reducer.stdDev(), "", True)).rename(["vv_med", "vh_med", "vv_sd", "vh_sd"])
    jrc = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select(["occurrence", "seasonality", "recurrence", "max_extent"]).rename(["jrc_occurrence", "jrc_seasonality", "jrc_recurrence", "jrc_max_extent"])
    dem = ee.Image(cfg["gee"]["datasets"]["dem"]).select("elevation")
    residual = dem.subtract(dem.focalMean(90, "circle", "meters"))
    terrain = ee.Image.cat([dem.rename("elevation"), ee.Terrain.slope(dem).rename("slope"), residual.min(0).abs().rename("depression_90m"), residual.max(0).rename("bund_proxy_90m"), dem.focalMax(300,"circle","meters").subtract(dem.focalMin(300,"circle","meters")).rename("relief_300m")])
    # Preserve dry/non-water controls: JRC and optical/SAR composites are
    # masked outside their support, and sampleRegions otherwise drops rows.
    return ee.Image.cat([dry_stats, post_stats, water_frequency, sar, jrc, terrain]).float().unmask(-9999)


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    selected_states = os.environ.get("LOSTSCAPE_TANK_STATES")
    if selected_states:
        allowed = {value.strip() for value in selected_states.split(",")}
        manifest = manifest[manifest.state.isin(allowed)]
    tasks = []
    for state, group in manifest.groupby("state"):
        features = [ee.Feature(ee.Geometry.Point([row.longitude, row.latitude]), {"sample_id":row.sample_id, "state":state, "label":int(row.label), "reference_source":row.reference_source, "spatial_block_50km":row.spatial_block_50km}) for row in group.itertuples()]
        collection = ee.FeatureCollection(features)
        sampled = stack(cfg, collection.geometry().bounds()).sampleRegions(collection=collection, scale=30, geometries=False, tileScale=16)
        slug = state.lower().replace(" ", "_")
        task = ee.batch.Export.table.toDrive(
            collection=sampled,
            description=f"lostscape_tank_features_{slug}",
            folder="lostscape_south_private",
            fileNamePrefix=f"tank_features_30m_{slug}_corrected",
            fileFormat="CSV",
        )
        task.start()
        tasks.append({"state": state, "task_id": task.id, "description": task.config.get("description")})
        print(state, task.id, flush=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = ROOT / f"results/tasks/tank_feature_tasks_{stamp}.json"
    path.write_text(json.dumps(tasks, indent=2))
    print(path)


if __name__ == "__main__":
    main()
