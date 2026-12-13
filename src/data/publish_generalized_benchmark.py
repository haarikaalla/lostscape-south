"""Create the public, coordinate-free 5-km benchmark with fixed split IDs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/private/model_table.csv"
OUTPUT = ROOT / "data/processed/generalized_5km_benchmark.csv.gz"
META = ROOT / "data/processed/generalized_5km_benchmark_metadata.json"
DROP = {"system:index", "latitude", "longitude", ".geo", "feature_file"}


def digest(value: str, width: int = 16) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:width]


def main() -> None:
    raw = pd.read_csv(SOURCE)
    state = raw.feature_file.str.removeprefix("features_5km_").str.removesuffix(".csv").str.replace("_", " ").str.title()
    output = raw.drop(columns=[column for column in DROP if column in raw]).copy()
    output = output.replace([np.inf, -np.inf, -9999], np.nan)
    output.insert(0, "state", state)
    output.insert(0, "public_cell_id", [digest(f"cell|{s}|{lat:.2f}|{lon:.2f}") for s, lat, lon in zip(state, raw.latitude, raw.longitude)])
    output["split_random_5fold"] = output.public_cell_id.map(lambda value: int(value[:8], 16) % 5)
    output["split_block_50km"] = [digest(f"b50|{int(lon/.5)}|{int(lat/.45)}", 12) for lat, lon in zip(raw.latitude, raw.longitude)]
    output["split_block_100km"] = [digest(f"b100|{int(lon/.9)}|{int(lat/.9)}", 12) for lat, lon in zip(raw.latitude, raw.longitude)]
    output["split_block_225km"] = raw.spatial_block.astype(str).map(lambda value: digest(f"b225|{value}", 12))
    output["split_state_holdout"] = state
    output = output.drop(columns=[column for column in ("block_x", "block_y", "spatial_block") if column in output])
    numeric = output.select_dtypes(include=np.number).columns
    output[numeric] = output[numeric].round(5)
    if output.public_cell_id.duplicated().any():
        raise RuntimeError("Public cell ID collision")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(OUTPUT, index=False, compression="gzip")
    metadata = {
        "rows": len(output), "states": sorted(output.state.unique()), "columns": list(output.columns),
        "cell_resolution": "approximately 5 km feature samples; locations withheld",
        "label": "label_positive is the observed primary megalith indicator, not confirmed absence for zero rows",
        "splits": {
            "split_random_5fold": "deterministic diagnostic only; not valid for headline spatial claims",
            "split_block_50km": "opaque fixed block ID",
            "split_block_100km": "opaque fixed block ID",
            "split_block_225km": "opaque fixed block ID used for strict coarse evaluation",
            "split_state_holdout": "state transfer grouping",
        },
        "privacy": "no coordinates, geometries, names or source record identifiers",
        "regeneration": "python -m src.data.publish_generalized_benchmark",
    }
    META.write_text(json.dumps(metadata, indent=2) + "\n")
    print(output.groupby("state").agg(rows=("public_cell_id", "size"), positives=("label_positive", "sum")))


if __name__ == "__main__":
    main()
