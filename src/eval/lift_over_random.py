"""Build prevalence and PR-AUC lift audit tables from tracked evaluation outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"

STATE_TEST_COUNTS = {
    "features_5km_andhra_pradesh.csv": (6822, 6),
    "features_5km_karnataka.csv": (7975, 6),
    "features_5km_kerala.csv": (1594, 8),
    "features_5km_tamil_nadu.csv": (5341, 120),
}


def _row(
    family: str,
    test_set: str,
    model: str,
    test_n: float,
    positives: float,
    mean_pr_auc: float,
    runs: int,
) -> dict[str, object]:
    prevalence = positives / test_n
    return {
        "test_family": family,
        "test_set": test_set,
        "model": model,
        "test_n": test_n,
        "positive_n": positives,
        "random_pr_auc": prevalence,
        "mean_pr_auc": mean_pr_auc,
        "lift_over_random": mean_pr_auc / prevalence,
        "runs": runs,
    }


def build() -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    for filename in ("baseline_spatial_cv.csv", "lostscape_pu_spatial_cv.csv"):
        frame = pd.read_csv(TABLES / filename)
        for (held_out, model), group in frame.groupby(["held_out", "model"]):
            test_n, positives = STATE_TEST_COUNTS[str(held_out)]
            rows.append(
                _row(
                    "main_coarse",
                    str(held_out).removeprefix("features_5km_").removesuffix(".csv"),
                    str(model),
                    test_n,
                    positives,
                    float(group["pr_auc"].mean()),
                    len(group),
                )
            )

    hampi = pd.read_csv(TABLES / "hampi_withheld_case.csv")
    rows.append(
        _row(
            "hampi_withheld",
            "Karnataka",
            "full_hgb",
            float(hampi["test_n"].iloc[0]),
            float(hampi["test_known_cells"].iloc[0]),
            float(hampi["pr_auc"].mean()),
            len(hampi),
        )
    )

    clusters = pd.read_csv(TABLES / "pseudo_discovery_cluster_tests.csv")
    for (state, method), group in clusters.groupby(["state", "method"]):
        # Clusters differ in size, so prevalence is the mean run-level prevalence.
        prevalence = float((group["target_cells"] / group["test_cells"]).mean())
        rows.append(
            {
                "test_family": "withheld_dense_clusters",
                "test_set": state,
                "model": method,
                "test_n": float(group["test_cells"].mean()),
                "positive_n": float(group["target_cells"].mean()),
                "random_pr_auc": prevalence,
                "mean_pr_auc": float(group["pr_auc"].mean()),
                "lift_over_random": float(group["pr_auc"].mean()) / prevalence,
                "runs": len(group),
            }
        )

    settlements = pd.read_csv(TABLES / "lost_settlement_holdouts.csv")
    for (state, method), group in settlements.groupby(["state", "method"]):
        prevalence = float((group["test_known_cells"] / group["test_n"]).mean())
        rows.append(
            {
                "test_family": "settlement_mound_holdout",
                "test_set": state,
                "model": method,
                "test_n": float(group["test_n"].mean()),
                "positive_n": float(group["test_known_cells"].mean()),
                "random_pr_auc": prevalence,
                "mean_pr_auc": float(group["pr_auc"].mean()),
                "lift_over_random": float(group["pr_auc"].mean()) / prevalence,
                "runs": len(group),
            }
        )

    landcover = pd.read_csv(TABLES / "landcover_transfer.csv")
    for held_out, group in landcover.groupby("held_out_worldcover"):
        rows.append(
            _row(
                "landcover_transfer",
                str(held_out),
                "full_hgb",
                float(group["test_n"].iloc[0]),
                float(group["test_positives"].iloc[0]),
                float(group["pr_auc"].mean()),
                len(group),
            )
        )

    return pd.DataFrame(rows)


if __name__ == "__main__":
    output = TABLES / "model_lift_over_random.csv"
    build().to_csv(output, index=False, float_format="%.6f")
    print(f"Wrote {output}")
