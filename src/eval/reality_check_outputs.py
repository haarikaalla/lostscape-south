"""Build negative-results evidence table and Part A publication figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results/tables"
FIGURES = ROOT / "results/figures"


def save(figure: plt.Figure, name: str) -> None:
    figure.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        figure.savefig(FIGURES / f"{name}.{suffix}", dpi=300)
    plt.close(figure)


def negative_table() -> pd.DataFrame:
    coarse = pd.read_csv(TABLES / "model_lift_over_random.csv")
    pu = coarse[coarse.test_family.eq("main_coarse")]
    fine = pd.read_csv(TABLES / "fine_scale_model_comparison.csv")
    geology = pd.read_csv(TABLES / "geology_increment.csv")
    conformal = pd.read_csv(TABLES / "conformal_coverage.csv")
    forecast = pd.read_csv(TABLES / "site_damage_forecast_model_comparison.csv")
    effort = pd.read_csv(TABLES / "survey_effort_model_cv.csv")
    hgb = pu[pu.model.eq("hist_gradient_boosting")].mean_pr_auc.mean()
    pu_value = pu[pu.model.str.contains("pu", case=False)].mean_pr_auc.mean()
    cnn = fine[fine.variant.eq("small_cnn")].iloc[0]
    nnpu = fine[fine.variant.eq("nnpu_cnn")].iloc[0]
    rows = [
        {"expected_claim": "PU learning improves over gradient boosting", "observed_result": f"coarse mean PR-AUC PU {pu_value:.4f} versus HGB {hgb:.4f}", "interpretation": "not supported"},
        {"expected_claim": "fine CNN/nnPU learns transferable morphology", "observed_result": f"spatial PR-AUC CNN {cnn.mean_pr_auc:.4f}; nnPU {nnpu.mean_pr_auc:.4f}; prevalence 0.2500", "interpretation": "near random with wide intervals"},
        {"expected_claim": "coarse Macrostrat geology adds predictive information", "observed_result": f"mean incremental PR-AUC {geology.mean_pr_auc_difference.mean():.4f}", "interpretation": "no reliable gain; coarse geology cannot rule out local controls"},
        {"expected_claim": "90% conformal target is attained", "observed_result": f"mean observed coverage {conformal.empirical_coverage.mean():.4f}", "interpretation": "target missed in the original spatial audit"},
        {"expected_claim": "forecast improves magnitude prediction over persistence", "observed_result": f"best mean MAE {forecast.groupby('model').mae.mean().min():.4f}", "interpretation": "persistence remains the magnitude baseline"},
        {"expected_claim": "survey-effort model strongly separates documented areas", "observed_result": f"mean transfer ROC-AUC {effort.roc_auc.mean():.4f}", "interpretation": "weak discrimination; blind spots are provisional"},
    ]
    result = pd.DataFrame(rows)
    result.to_csv(TABLES / "negative_results_summary.csv", index=False)
    return result


def main() -> None:
    summary = pd.read_csv(TABLES / "reality_check_model_summary.csv")
    inflation = pd.read_csv(TABLES / "split_inflation.csv")
    source = pd.read_csv(TABLES / "source_bias_counts.csv")
    negative = negative_table()

    figure, axis = plt.subplots(figsize=(9, 5))
    x = np.arange(len(inflation))
    axis.bar(x, inflation.random_minus_buffered_spatial, color="#bd6b3d")
    axis.set_xticks(x, inflation.model.str.replace("_", " "), rotation=35, ha="right")
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_ylabel("PR-AUC inflation: random − buffered spatial")
    axis.set_title("Random splitting inflates most model estimates")
    save(figure, "split_inflation")

    spatial = summary[summary.design.eq("spatial_block_25km_buffer")].sort_values("lift_over_random")
    figure, axis = plt.subplots(figsize=(9, 5))
    axis.errorbar(spatial.lift_over_random, spatial.model.str.replace("_", " "),
                  xerr=[spatial.lift_over_random-spatial.lift_ci_low, spatial.lift_ci_high-spatial.lift_over_random],
                  fmt="o", capsize=3)
    axis.axvline(1, color="black", linestyle="--")
    axis.set_xlabel("Lift over test prevalence (95% bootstrap interval)")
    save(figure, "reality_check_lift_forest")

    pivot = source.pivot(index="state", columns="source", values="positive_n").fillna(0)
    figure, axis = plt.subplots(figsize=(9, 5)); pivot.plot.bar(stacked=True, ax=axis)
    axis.set_ylabel("Megalith labels"); axis.set_title("State and source concentration")
    save(figure, "source_bias")

    figure, axis = plt.subplots(figsize=(11, 5.5)); axis.axis("off")
    table = axis.table(cellText=negative[["expected_claim", "interpretation"]].values,
                       colLabels=["Expected claim", "Observed interpretation"], loc="center", cellLoc="left")
    table.auto_set_font_size(False); table.set_fontsize(8); table.scale(1, 1.8)
    axis.set_title("Reality-check negative results", pad=20)
    save(figure, "negative_results_summary")

    figure, axis = plt.subplots(figsize=(10, 3.8)); axis.axis("off")
    labels = ["Random points\n(optimistic)", "Spatial blocks", "+25 km buffer", "State holdout", "Cluster holdout"]
    for index, label in enumerate(labels):
        x0 = 0.03 + index * 0.195
        axis.text(x0, .5, label, ha="center", va="center", transform=axis.transAxes,
                  bbox={"boxstyle":"round,pad=.6", "facecolor":"#dbe9f4", "edgecolor":"#315c7d"})
        if index < len(labels)-1:
            axis.annotate("", xy=(x0+.15,.5), xytext=(x0+.07,.5), xycoords=axis.transAxes,
                          arrowprops={"arrowstyle":"->", "color":"#555"})
    axis.set_title("Validation schemes from optimistic to stronger geographic separation")
    save(figure, "validation_scheme")


if __name__ == "__main__":
    main()
