from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_v4_has_table_figure_and_log_for_every_item() -> None:
    log = (ROOT / "results/tables_v4/PHASE_LOG.md").read_text()
    for item in range(1, 16):
        assert list((ROOT / "results/tables_v4").glob(f"item{item:02d}_*.csv"))
        assert list((ROOT / "results/figures").glob(f"v4_item{item:02d}_*.png"))
        assert f"| {item} |" in log


def test_v4_adversarial_and_clusters_are_public_safe() -> None:
    shift = pd.read_csv(ROOT / "results/tables_v4/item13_adversarial_area_applicability.csv")
    assert set(shift.held_out_state) == {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}
    assert shift.adversarial_roc_auc.between(0.5, 1).all()
    clusters = pd.read_csv(ROOT / "results/tables_v4/item09_derived_burial_cluster_size.csv")
    assert set(clusters.status) == {"derived_not_recorded"}
    forbidden = {"lat", "latitude", "lon", "longitude", "geometry", "wkt"}
    assert not forbidden.intersection(c.lower() for c in clusters.columns)
