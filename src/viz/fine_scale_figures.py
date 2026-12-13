"""Publication-ready comparison figures for the 30 m and 10 m experiments."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    tables = ROOT / "results/tables"
    terrain = pd.read_csv(tables / "fine_terrain_model_comparison.csv")
    cnn = pd.read_csv(tables / "cnn_patch_model_comparison.csv")
    pu = pd.read_csv(tables / "fine_pu_model_comparison.csv")
    terrain = terrain[terrain.design.eq("tamil_nadu_spatial_blocks")].copy()
    cnn = cnn[cnn.design.eq("tamil_nadu_spatial_blocks")].copy()
    pu = pu.copy()
    frame = pd.concat(
        [
            terrain[["variant", "mean_pr_auc", "pr_auc_ci_low", "pr_auc_ci_high"]],
            cnn[["variant", "mean_pr_auc", "pr_auc_ci_low", "pr_auc_ci_high"]],
            pu[["variant", "mean_pr_auc", "pr_auc_ci_low", "pr_auc_ci_high"]],
        ],
        ignore_index=True,
    ).drop_duplicates("variant")
    frame["label"] = frame.variant.str.replace("_", " ").str.title()
    frame.to_csv(tables / "fine_scale_model_comparison.csv", index=False)

    figure, axis = plt.subplots(figsize=(9, 5.2))
    frame = frame.sort_values("mean_pr_auc")
    axis.errorbar(
        frame.mean_pr_auc,
        frame.label,
        xerr=[
            frame.mean_pr_auc - frame.pr_auc_ci_low,
            frame.pr_auc_ci_high - frame.mean_pr_auc,
        ],
        fmt="o",
        capsize=3,
        color="#1f5a7a",
    )
    axis.axvline(0.25, linestyle="--", color="#9c3b2e", label="random prevalence (0.25)")
    axis.set_xlabel("PR-AUC (95% bootstrap interval)")
    axis.set_ylabel("")
    axis.set_title("Fine-scale Tamil Nadu spatial-block evaluation")
    axis.legend(fontsize=8)
    figure.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        figure.savefig(ROOT / f"results/figures/fine_scale_model_comparison.{suffix}", dpi=300)
    plt.close(figure)


if __name__ == "__main__":
    main()
