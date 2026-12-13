"""Submit private Sentinel/NDVI/hillshade chips for author review."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import ee
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]


def mask(image: ee.Image) -> ee.Image:
    scl = image.select("SCL")
    clear = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
    return image.updateMask(clear).select(["B2", "B3", "B4", "B8"]).multiply(.0001)


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    samples = pd.read_csv(ROOT / "data/private/tanks/review_package/tank_review_unique_samples_private.csv")
    features = [ee.Feature(ee.Geometry.Point([row.longitude, row.latitude]), {"sample_id":row.sample_id}) for row in samples.itertuples()]
    collection = ee.FeatureCollection(features)
    region = collection.geometry().bounds()
    s2 = ee.ImageCollection(cfg["gee"]["datasets"]["sentinel2"]).filterBounds(region).filterDate("2023-01-01", "2026-11-10").map(mask).median()
    ndvi = s2.normalizedDifference(["B8", "B4"]).rename("ndvi")
    dem = ee.Image(cfg["gee"]["datasets"]["dem"]).select("elevation")
    hillshade = ee.Terrain.hillshade(dem).divide(255).rename("hillshade")
    image = ee.Image.cat([s2.rename(["b2","b3","b4","b8"]), ndvi, hillshade]).float().unmask(-9999)
    weights = [[1] * 64 for _ in range(64)]
    kernel = ee.Kernel.fixed(64, 64, weights, 31, 31, False)
    arrays = image.neighborhoodToArray(kernel)
    patches = arrays.sampleRegions(collection=collection, scale=10, geometries=False, tileScale=16)
    task = ee.batch.Export.table.toDrive(collection=patches, description="lostscape_tank_review_chips_20261112",
        folder="lostscape_south_private", fileNamePrefix="tank_review_chips_20261112", fileFormat="TFRecord")
    task.start()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = ROOT / f"results/tasks/tank_review_chip_task_{stamp}.json"
    path.write_text(json.dumps([{"task_id":task.id,"description":task.config.get("description"),"unique_samples":len(samples)}],indent=2))
    print(task.id, path)


if __name__ == "__main__":
    main()
