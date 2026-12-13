"""Build private Sentinel-2 patches and verified OSM polygon masks.

Coordinates, object IDs and arrays remain under data/private. Public evaluation
contains only state-level aggregate metrics.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path

import ee
import numpy as np
import pandas as pd
from pyproj import Transformer
import yaml

ROOT = Path(__file__).resolve().parents[2]
GEOMETRIES = ROOT / "data/private/tanks/osm_water_way_geometries_pilot.jsonl"
OUT = ROOT / "data/private/tanks/water_segmentation_patches_64px.npz"
SEED = 20261213
PATCHES_PER_STATE = 100
SIZE = 64
SCALE = 10


def composite() -> ee.Image:
    collection = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterDate("2024-01-01", "2025-01-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 50)))
    return collection.median().select(["B2", "B3", "B4", "B8"]).multiply(.0001)


def extract(record: dict, image: ee.Image) -> tuple[np.ndarray, np.ndarray]:
    coordinates = [[point["lon"], point["lat"]] for point in record["geometry"]]
    polygon = ee.Geometry.Polygon(coordinates)
    mask = ee.Image(0).paint(polygon, 1).rename("mask")
    stack = image.addBands(mask).float().unmask(-1)
    lon = sum(point[0] for point in coordinates[:-1]) / (len(coordinates) - 1)
    lat = sum(point[1] for point in coordinates[:-1]) / (len(coordinates) - 1)
    x, y = Transformer.from_crs(4326, 3857, always_xy=True).transform(lon, lat)
    array = ee.data.computePixels({
        "expression": stack,
        "fileFormat": "NUMPY_NDARRAY",
        "grid": {
            "dimensions": {"width": SIZE, "height": SIZE},
            "affineTransform": {"scaleX": SCALE, "shearX": 0, "translateX": x-SIZE*SCALE/2,
                                "shearY": 0, "scaleY": -SCALE, "translateY": y+SIZE*SCALE/2},
            "crsCode": "EPSG:3857",
        },
    })
    features = np.stack([array[name] for name in ("B2", "B3", "B4", "B8")]).astype("float32")
    return features, array["mask"].astype("uint8")


def main() -> None:
    config = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=config["gee"]["project"])
    records = [json.loads(line) for line in GEOMETRIES.read_text().splitlines()]
    frame = pd.DataFrame(records)
    frame = frame.loc[frame.closed_polygon_verified].copy()
    selected = pd.concat([
        group.sample(min(PATCHES_PER_STATE, len(group)), random_state=SEED)
        for _, group in frame.groupby("state")
    ]).reset_index(drop=True)
    image = composite()
    results: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    failures = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(extract, row._asdict(), image): i for i, row in enumerate(selected.itertuples(index=False))}
        for number, future in enumerate(as_completed(futures), 1):
            index = futures[future]
            try:
                features, mask = future.result()
                if mask.sum() >= 10 and mask.sum() < mask.size * .95 and np.isfinite(features).all():
                    results[index] = (features, mask)
                else:
                    failures.append((index, "mask_or_pixel_gate"))
            except Exception as error:
                failures.append((index, type(error).__name__))
            if number % 25 == 0:
                print(number, len(results), flush=True)
    keep = sorted(results)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT,
        x=np.stack([results[i][0] for i in keep]),
        y=np.stack([results[i][1] for i in keep]),
        state=selected.loc[keep, "state"].to_numpy(),
        osm_id=selected.loc[keep, "osm_id"].to_numpy(),
        failures=np.asarray(failures, dtype=object),
        source="OpenStreetMap ODbL 1.0 + Sentinel-2 Copernicus terms")
    print({"requested": len(selected), "retained": len(keep), "failures": len(failures)})


if __name__ == "__main__":
    main()
