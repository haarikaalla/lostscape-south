"""Submit private fine-terrain CSV and 10 m patch TFRecord exports."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import ee
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[2]
PATCH_SIZE = 64


def _points(state: str, chunk_index: int = 0, chunks: int = 1) -> ee.FeatureCollection:
    manifest = pd.read_csv(ROOT / "data" / "private" / "fine_sample_manifest.csv")
    manifest = manifest[manifest["state"].eq(state)]
    if chunks > 1:
        shard = manifest["sample_id"].map(lambda value: int(value[:8], 16) % chunks)
        manifest = manifest[shard.eq(chunk_index)]
    features = []
    for row in manifest.itertuples(index=False):
        properties = {
            "sample_id": row.sample_id,
            "state": row.state,
            "label_positive": int(row.label_positive),
            "sample_role": row.sample_role,
            "spatial_block": row.spatial_block,
        }
        features.append(
            ee.Feature(ee.Geometry.Point([row.longitude, row.latitude]), properties)
        )
    return ee.FeatureCollection(features)


def _mask_s2(image: ee.Image) -> ee.Image:
    scl = image.select("SCL")
    clear = (
        scl.neq(3)
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    return (
        image.updateMask(clear)
        .select(["B2", "B3", "B4", "B8"])
        .multiply(0.0001)
        .copyProperties(image, ["system:time_start"])
    )


def patch_stack(cfg: dict, points: ee.FeatureCollection) -> ee.Image:
    region = points.geometry().bounds().buffer(1000)
    s2 = (
        ee.ImageCollection(cfg["gee"]["datasets"]["sentinel2"])
        .filterBounds(region)
        .filterDate("2017-03-28", "2026-11-10")
        .map(_mask_s2)
    )
    dry = s2.filter(ee.Filter.calendarRange(1, 3, "month")).median().rename(
        ["dry_b2", "dry_b3", "dry_b4", "dry_b8"]
    )
    post = s2.filter(ee.Filter.calendarRange(10, 12, "month")).median().rename(
        ["post_b2", "post_b3", "post_b4", "post_b8"]
    )
    s1 = (
        ee.ImageCollection(cfg["gee"]["datasets"]["sentinel1"])
        .filterBounds(region)
        .filterDate("2015-01-01", "2026-11-10")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .select(["VV", "VH"])
        .median()
        .rename(["vv_med", "vh_med"])
    )
    return ee.Image.cat([dry, post, s1]).float()


def terrain_stack(cfg: dict) -> ee.Image:
    dem = ee.Image(cfg["gee"]["datasets"]["dem"]).select("elevation").rename("elevation_m")
    slope = ee.Terrain.slope(dem).rename("slope_deg")
    tpi_300 = dem.subtract(dem.focalMean(300, "circle", "meters")).rename("tpi_300m")
    local_relief = dem.focalMax(300, "circle", "meters").subtract(
        dem.focalMin(300, "circle", "meters")
    ).rename("local_relief_300m")
    residual_90 = dem.subtract(dem.focalMean(90, "circle", "meters"))
    mound = residual_90.max(0).rename("mound_indicator_90m")
    depression = residual_90.min(0).abs().rename("depression_indicator_90m")
    roughness = dem.reduceNeighborhood(
        reducer=ee.Reducer.stdDev(), kernel=ee.Kernel.circle(90, "meters")
    ).rename("roughness_90m")
    laplacian = ee.Kernel.fixed(
        3,
        3,
        [[0, 1, 0], [1, -4, 1], [0, 1, 0]],
        1,
        1,
        False,
    )
    curvature = dem.convolve(laplacian).rename("curvature_laplacian")
    flow = ee.Image("MERIT/Hydro/v1_0_1").select("upa").rename("upstream_area_km2")
    return ee.Image.cat(
        [dem, slope, tpi_300, local_relief, mound, depression, roughness, curvature, flow]
    ).float()


def submit(cfg: dict) -> list[dict[str, str]]:
    tasks = []
    export_kind = os.environ.get("LOSTSCAPE_FINE_EXPORT_KIND", "all")
    selected_states = os.environ.get("LOSTSCAPE_FINE_STATES")
    states = cfg["region"]["states"]
    if selected_states:
        states = [state.strip() for state in selected_states.split(",")]
    patch_chunks = int(os.environ.get("LOSTSCAPE_PATCH_CHUNKS", "1"))
    weights = [[1] * PATCH_SIZE for _ in range(PATCH_SIZE)]
    kernel = ee.Kernel.fixed(PATCH_SIZE, PATCH_SIZE, weights, 31, 31, False)
    for state in states:
        points = _points(state)
        if export_kind in {"all", "terrain"}:
            terrain = terrain_stack(cfg).sampleRegions(
                collection=points,
                scale=30,
                geometries=False,
                tileScale=4,
            )
            terrain_task = ee.batch.Export.table.toDrive(
                collection=terrain,
                description=f"lostscape_fine_terrain_{state.lower().replace(' ', '_')}",
                folder="lostscape_south_private",
                fileNamePrefix=f"fine_terrain_{state.lower().replace(' ', '_')}",
                fileFormat="CSV",
            )
            terrain_task.start()
            tasks.append(
                {
                    "kind": "fine_terrain_30m",
                    "state": state,
                    "task_id": terrain_task.id,
                    "description": terrain_task.config.get("description"),
                }
            )

        if export_kind in {"all", "patch"}:
            for chunk_index in range(patch_chunks):
                chunk_points = _points(state, chunk_index, patch_chunks)
                arrays = patch_stack(cfg, chunk_points).neighborhoodToArray(kernel)
                patches = arrays.sampleRegions(
                    collection=chunk_points,
                    scale=10,
                    geometries=False,
                    tileScale=8,
                )
                suffix = f"_part{chunk_index + 1}of{patch_chunks}" if patch_chunks > 1 else ""
                patch_task = ee.batch.Export.table.toDrive(
                    collection=patches,
                    description=f"lostscape_patches_10m_{state.lower().replace(' ', '_')}{suffix}",
                    folder="lostscape_south_private",
                    fileNamePrefix=f"patches_10m_{state.lower().replace(' ', '_')}{suffix}",
                    fileFormat="TFRecord",
                )
                patch_task.start()
                tasks.append(
                    {
                        "kind": "patches_10m_64x64",
                        "state": state,
                        "chunk": f"{chunk_index + 1}/{patch_chunks}",
                        "task_id": patch_task.id,
                        "description": patch_task.config.get("description"),
                    }
                )
    return tasks


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    tasks = submit(cfg)
    output = ROOT / "results" / "tasks"
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = output / f"fine_tasks_{stamp}.json"
    path.write_text(json.dumps(tasks, indent=2))
    print(json.dumps(tasks, indent=2))


if __name__ == "__main__":
    main()
