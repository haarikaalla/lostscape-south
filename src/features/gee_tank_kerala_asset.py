"""Materialize corrected Kerala tank features as a private EE table asset."""

from __future__ import annotations

from pathlib import Path

import ee
import pandas as pd
import yaml

from src.features.gee_tank_features import stack

ROOT = Path(__file__).resolve().parents[2]
ASSET = "projects/lostscape-south-123456/assets/tank_features_kerala_corrected"


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    manifest = manifest[manifest.state.eq("Kerala")]
    features = [ee.Feature(ee.Geometry.Point([row.longitude, row.latitude]), {
        "sample_id": row.sample_id, "state": row.state, "label": int(row.label),
        "reference_source": row.reference_source, "spatial_block_50km": row.spatial_block_50km,
    }) for row in manifest.itertuples()]
    collection = ee.FeatureCollection(features)
    sampled = stack(cfg, collection.geometry().bounds()).sampleRegions(
        collection=collection, scale=30, geometries=True, tileScale=16
    )
    task = ee.batch.Export.table.toAsset(
        collection=sampled,
        description="lostscape_tank_features_kerala_asset",
        assetId=ASSET,
    )
    task.start()
    print(task.id)


if __name__ == "__main__":
    main()
