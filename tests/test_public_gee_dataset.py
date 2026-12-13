import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_public_gee_table_has_all_states_without_sensitive_columns() -> None:
    path = ROOT / "data/processed/gee_features_four_states_public.csv.gz"
    table = pd.read_csv(path)
    assert set(table.state) == {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}
    assert len(table) == 21732
    forbidden = {"lat", "latitude", "lon", "longitude", "geometry", "wkt", "label", "source_id"}
    assert not forbidden.intersection(column.lower() for column in table.columns)
    assert table.public_cell_id.is_unique


def test_public_gee_metadata_records_sources_and_privacy() -> None:
    metadata = json.loads((ROOT / "data/processed/gee_features_four_states_metadata.json").read_text())
    assert metadata["spatial_coordinates"] == "not released"
    assert metadata["archaeological_labels"] == "not included"
    assert "COPERNICUS/S2_SR_HARMONIZED" in metadata["source_identifiers"]
