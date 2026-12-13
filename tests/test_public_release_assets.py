from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_four_state_dashboard_and_results_index_exist() -> None:
    assert (ROOT / "results/RESULTS_INDEX.md").is_file()
    for stem in ("four_state_evidence_dashboard", "model_stack_architecture"):
        for suffix in ("png", "pdf", "svg"):
            assert (ROOT / f"results/figures/{stem}.{suffix}").is_file()


def test_cnn_state_transfer_covers_all_states_and_flags_small_tests() -> None:
    table = pd.read_csv(ROOT / "results/tables/converged_cnn_spatial_cv_summary.csv")
    held = table[table["design"] == "leave_one_state_out"]
    assert set(held["held_out_state"]) == {
        "Andhra Pradesh",
        "Karnataka",
        "Kerala",
        "Tamil Nadu",
    }
    small = held[held["held_out_state"].isin(["Andhra Pradesh", "Karnataka", "Kerala"])]
    assert (small["test_positive_n"] < 20).all()
    assert (~small["reliable_n_ge_20"]).all()
