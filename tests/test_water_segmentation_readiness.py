from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_readiness_audit_has_four_states_and_verified_pilot_masks() -> None:
    table = pd.read_csv(ROOT / "results/tables/water_segmentation_readiness.csv")
    assert set(table.state) == {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}
    assert table.closed_geometry_verified_n.sum() == 798
    assert table.raster_mask_n.sum() == 302
    assert (table.closed_geometry_verified_n <= table.geometry_pilot_n).all()
    assert table.potential_polygon_objects.sum() == 28019
