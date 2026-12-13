"""Publication-format summary of the Macrostrat sensitivity experiment."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"


def main() -> None:
    increment = pd.read_csv(TABLES / "geology_increment.csv")
    polygons = pd.read_csv(TABLES / "macrostrat_polygon_resolution.csv")
    selected = increment[
        increment["design"].eq("leave_one_state_out")
        & increment["label_scope"].eq("all_site")
    ].copy()
    order = ["andhra_pradesh", "karnataka", "kerala", "tamil_nadu"]
    selected["state"] = pd.Categorical(selected["state"], order, ordered=True)
    selected = selected.sort_values("state")

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), constrained_layout=True)
    labels = [value.replace("_", " ").title() for value in selected["state"].astype(str)]
    axes[0].errorbar(
        selected["mean_pr_auc_difference"],
        labels,
        xerr=[
            selected["mean_pr_auc_difference"] - selected["difference_ci_low"],
            selected["difference_ci_high"] - selected["mean_pr_auc_difference"],
        ],
        fmt="o",
        color="#0072B2",
        ecolor="#56B4E9",
        capsize=3,
    )
    axes[0].axvline(0, color="#333333", linewidth=1)
    axes[0].set_xlabel("PR-AUC difference: Macrostrat − no geology")
    axes[0].set_title("A. Held-out-state geology increment")

    polygons = polygons.set_index("state").loc[
        ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]
    ].reset_index()
    axes[1].barh(
        polygons["state"],
        polygons["median_intersection_area_km2"],
        color="#D55E00",
    )
    axes[1].set_xlabel("Median mapped-unit intersection (km²)")
    axes[1].set_title("B. Macrostrat spatial coarseness")
    axes[1].invert_yaxis()
    fig.suptitle("Macrostrat is a coarse sensitivity layer and adds no reliable transfer gain")

    FIGURES.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf", "svg"):
        kwargs = {"dpi": 300} if suffix == "png" else {}
        fig.savefig(FIGURES / f"geology_sensitivity.{suffix}", bbox_inches="tight", **kwargs)
    plt.close(fig)


if __name__ == "__main__":
    main()
