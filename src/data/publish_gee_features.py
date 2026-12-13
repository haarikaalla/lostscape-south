"""Publish coordinate-free, four-state Earth Engine feature tables.

The released table contains environmental features only: no archaeological
labels, coordinates, geometries, source identifiers or model predictions.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data/private"
OUTPUT = ROOT / "data/processed/gee_features_four_states_public.csv.gz"
QA = ROOT / "results/tables/gee_feature_qa_by_state.csv"
METADATA = ROOT / "data/processed/gee_features_four_states_metadata.json"
STATE_FILES = {
    "Andhra Pradesh": "features_5km_andhra_pradesh.csv",
    "Karnataka": "features_5km_karnataka.csv",
    "Kerala": "features_5km_kerala.csv",
    "Tamil Nadu": "features_5km_tamil_nadu.csv",
}
EXCLUDE = {"system:index", "latitude", "longitude", ".geo"}


def main() -> None:
    frames: list[pd.DataFrame] = []
    qa_rows: list[dict] = []
    for state, filename in STATE_FILES.items():
        raw = pd.read_csv(PRIVATE / filename)
        numeric = [column for column in raw.select_dtypes(include=np.number).columns if column not in EXCLUDE]
        public = raw[numeric].replace([np.inf, -np.inf, -9999], np.nan).round(5)
        public.insert(0, "state", state)
        public.insert(0, "public_cell_id", [
            hashlib.sha256(f"{state}|{lat:.2f}|{lon:.2f}".encode()).hexdigest()[:16]
            for lat, lon in zip(raw.latitude, raw.longitude)
        ])
        frames.append(public)
        valid = public[numeric].notna()
        qa_rows.append({
            "state": state,
            "cell_n": len(public),
            "feature_n": len(numeric),
            "overall_valid_fraction": float(valid.to_numpy().mean()),
            "dry_valid_observation_median": float(raw.dry_valid_n.median()),
            "post_valid_observation_median": float(raw.post_valid_n.median()),
        })
    released = pd.concat(frames, ignore_index=True)
    if released.public_cell_id.duplicated().any():
        raise RuntimeError("Public cell identifier collision")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    released.to_csv(OUTPUT, index=False, compression="gzip")
    pd.DataFrame(qa_rows).to_csv(QA, index=False)
    metadata = {
        "title": "LostScape-South coordinate-free four-state Earth Engine feature table",
        "access_date": date.today().isoformat(),
        "states": list(STATE_FILES),
        "rows": len(released),
        "columns": list(released.columns),
        "spatial_coordinates": "not released",
        "archaeological_labels": "not included",
        "source_identifiers": [
            "COPERNICUS/S2_SR_HARMONIZED", "COPERNICUS/S1_GRD",
            "USGS/SRTMGL1_003", "UCSB-CHG/CHIRPS/DAILY", "ESA/WorldCover/v200",
        ],
        "licensing": "Derived features; upstream dataset terms and attribution remain applicable. See docs/DATA_SOURCES.md.",
        "regeneration": "python -m src.data.publish_gee_features",
    }
    METADATA.write_text(json.dumps(metadata, indent=2) + "\n")
    print(pd.DataFrame(qa_rows).to_string(index=False))


if __name__ == "__main__":
    main()
