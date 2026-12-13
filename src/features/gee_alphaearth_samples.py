"""Sample 2024 AlphaEarth embeddings at the existing private fine benchmark.

Dataset: GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL, CC BY 4.0.
Coordinates never leave data/private. Chunk files make the operation resumable.
"""

from __future__ import annotations

from pathlib import Path
import time

import ee
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/private/alphaearth"
BANDS = [f"A{i:02d}" for i in range(64)]


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv")
    image = (ee.ImageCollection("GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL")
             .filterDate("2024-01-01", "2025-01-01").mosaic().select(BANDS))
    OUT.mkdir(parents=True, exist_ok=True)
    chunk_size = 100
    for start in range(0, len(manifest), chunk_size):
        path = OUT / f"chunk_{start:04d}.csv"
        if path.exists():
            continue
        group = manifest.iloc[start:start + chunk_size]
        features = [ee.Feature(ee.Geometry.Point([r.longitude, r.latitude]), {"sample_id": r.sample_id})
                    for r in group.itertuples()]
        sampled = image.sampleRegions(collection=ee.FeatureCollection(features), scale=10, geometries=False)
        payload = sampled.getInfo()["features"]
        rows = [{**f["properties"]} for f in payload]
        pd.DataFrame(rows).to_csv(path, index=False)
        print(start, len(rows), flush=True)
        time.sleep(.5)
    chunks = [pd.read_csv(path) for path in sorted(OUT.glob("chunk_*.csv"))]
    merged = pd.concat(chunks, ignore_index=True)
    merged.to_csv(ROOT / "data/private/alphaearth_2024_fine_samples.csv", index=False)
    print({"rows": len(merged), "bands": len(BANDS)})


if __name__ == "__main__":
    main()
