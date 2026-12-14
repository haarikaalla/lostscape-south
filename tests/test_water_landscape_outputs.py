from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STATES = {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}


def test_water_association_reliability_gate_and_privacy() -> None:
    table = pd.read_csv(ROOT / "results/tables_v4/archaeology_osm_water_association.csv")
    assert set(table.state) == STATES
    assert (table.reliable_n20 == (table.positive_cells >= 20)).all()
    assert not {"latitude", "longitude", "lat", "lon", "geometry"}.intersection(table.columns)
    broad = table[table.class_scope.eq("broad_documented_site")]
    assert set(broad.state) == STATES
    assert broad.reliable_n20.all()


def test_cross_sensor_diagnostic_has_all_states() -> None:
    table = pd.read_csv(ROOT / "results/tables_v4/water_cross_sensor_disagreement.csv")
    assert set(table.state) == STATES
    assert set(table.label) == {0, 1}
    assert table.disagreement_mean.between(0, 1).all()
