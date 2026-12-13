"""Block-wise conformal audit for fine-scale out-of-fold PU predictions."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.eval.conformal import conformal_quantile, empirical_coverage, prediction_sets

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    predictions = pd.read_csv(ROOT / "data/private/fine_pu_predictions_private.csv")
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    lookup = pd.DataFrame(
        {
            "sample_id": archive["sample_ids"].astype(str),
            "spatial_block": archive["spatial_blocks"].astype(str),
        }
    )
    predictions = predictions.merge(lookup, on="sample_id", validate="many_to_one")
    rows: list[dict[str, object]] = []
    alpha = 0.10
    for (variant, seed), run in predictions.groupby(["variant", "seed"]):
        for block, test in run.groupby("spatial_block"):
            calibration = run[run.spatial_block.ne(block)]
            if len(test) < 2 or len(calibration) < 2:
                continue
            q = conformal_quantile(
                calibration.y.to_numpy(), calibration.p.to_numpy(), alpha
            )
            sets = prediction_sets(test.p.to_numpy(), q)
            rows.append(
                {
                    "variant": variant,
                    "seed": seed,
                    "held_out_block": block,
                    "nominal_coverage": 1 - alpha,
                    "empirical_coverage": empirical_coverage(test.y.to_numpy(), sets),
                    "mean_set_size": float(sets.sum(axis=1).mean()),
                    "test_n": len(test),
                    "test_positives": int(test.y.sum()),
                    "calibration_n": len(calibration),
                    "calibration_positives": int(calibration.y.sum()),
                    "quantile": q,
                }
            )
    result = pd.DataFrame(rows)
    result["coverage_target_met"] = result.empirical_coverage.ge(result.nominal_coverage)
    result.to_csv(ROOT / "results/tables/fine_spatial_conformal_coverage.csv", index=False)

    summary = (
        result.groupby("variant")
        .agg(
            blocks=("held_out_block", "count"),
            weighted_coverage=(
                "empirical_coverage",
                lambda values: float(
                    np.average(values, weights=result.loc[values.index, "test_n"])
                ),
            ),
            mean_set_size=("mean_set_size", "mean"),
            blocks_meeting_target=("coverage_target_met", "sum"),
        )
        .reset_index()
    )
    summary["nominal_coverage"] = 0.90
    summary.to_csv(ROOT / "results/tables/fine_spatial_conformal_summary.csv", index=False)

    figure, axis = plt.subplots(figsize=(8, 4.8))
    for offset, (variant, group) in zip((-0.12, 0.12), result.groupby("variant")):
        grouped = group.groupby("held_out_block").apply(
            lambda x: np.average(x.empirical_coverage, weights=x.test_n),
            include_groups=False,
        )
        x = np.arange(len(grouped)) + offset
        axis.scatter(x, grouped, label=variant.replace("_", " "), s=40)
    axis.axhline(0.90, color="black", linestyle="--", label="nominal 90%")
    axis.set_xticks(np.arange(len(grouped)), grouped.index, rotation=45, ha="right")
    axis.set_ylim(0, 1.03)
    axis.set_ylabel("Empirical coverage")
    axis.set_xlabel("Held-out spatial block")
    axis.legend(fontsize=8)
    figure.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        figure.savefig(ROOT / f"results/figures/fine_spatial_conformal.{suffix}", dpi=300)
    plt.close(figure)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
