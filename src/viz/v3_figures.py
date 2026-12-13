"""Paper-ready V3 figures generated only from aggregate result tables."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.eval.reality_check_benchmark import ROOT

TABLES = ROOT / "results/tables_v3"
OUT = ROOT / "results/figures"
COLORS = {"archaeology": "#9c4a1a", "water": "#167b7d"}


def save(fig: plt.Figure, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def inventory() -> None:
    data = pd.read_csv(TABLES / "phase2_assignment_counts.csv")
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    x = np.arange(len(data)); ax.bar(x, data.unique_positive_cell_n, color="#375a7f")
    ax.set_xticks(x, ["Andhra\nPradesh", "Karnataka", "Kerala", "Tamil Nadu"])
    ax.set_ylabel("Unique positive 5-km cells")
    ax.axhline(data.unique_positive_cell_n.min(), color="#a63d40", ls="--", lw=1.4, label="equal-n = 126/state")
    for i, row in data.iterrows(): ax.text(i, row.unique_positive_cell_n + 7, str(row.unique_positive_cell_n), ha="center")
    ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); save(fig, "v3_four_state_evidence")


def phase1_inflation() -> None:
    data = pd.read_csv(TABLES / "phase1_inflation_attribution.csv")
    data = data[data.scenario.eq("deduplicated_full")].sort_values("inflation")
    labels = data.model.str.replace("_", " ").str.title(); fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.barh(labels, data.inflation, color=np.where(data.model.eq("nearest_training_positive"), "#a63d40", "#375a7f"))
    ax.axvline(0, color="black", lw=.8); ax.set_xlabel("Random minus buffered PR-AUC")
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); save(fig, "v3_split_inflation")


def broad_geometry() -> None:
    data = pd.read_csv(TABLES / "phase2_model_runs.csv"); data = data[data.draw.ge(0)]
    summary = data.groupby(["design", "model"]).pooled_pr_auc.agg(["mean", "std"]).reset_index()
    keep = ["random", "buffered_100km_25km"]; summary = summary[summary.design.isin(keep)]
    models = ["logistic_regression", "random_forest", "gradient_boosting", "pu_bagging"]
    fig, ax = plt.subplots(figsize=(8, 4.5)); width=.36; x=np.arange(4)
    for j, design in enumerate(keep):
        part=summary[summary.design.eq(design)].set_index("model").loc[models]
        ax.bar(x+(j-.5)*width, part["mean"], width, yerr=part["std"], capsize=3,
               label="Random" if design=="random" else "100-km blocks + 25-km buffer")
    ax.axhline(.25, color="black", ls="--", lw=1, label="constructed prevalence")
    ax.set_xticks(x, ["LR", "RF", "GB", "PU bagging"]); ax.set_ylabel("Equal-n PR-AUC (mean ± SD across draws)")
    ax.legend(frameon=False, ncol=2); ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); save(fig,"v3_broad_equal_n")


def matched_contrast() -> None:
    data = pd.read_csv(TABLES / "phase3_matched_contrast_summary.csv")
    data = data[(data.ratio.eq("1:3")) & data.model.eq("logistic_regression")]
    fig, axes = plt.subplots(1,2,figsize=(9,4),sharey=True)
    for ax,size in zip(axes,[50,225]):
        part=data[data.block_km.eq(size)]
        for i,task in enumerate(["archaeology","water"]):
            t=part[part.task.eq(task)].set_index("design")
            vals=[t.loc["random","pooled_pr_auc_mean"],t.loc["buffered","pooled_pr_auc_mean"]]
            ax.plot([0,1],vals,marker="o",lw=2.5,color=COLORS[task],label=task.title())
        ax.set_xticks([0,1],["Random","Buffered"]);ax.set_title(f"{size}-km blocks")
        ax.axhline(.25,color="black",ls="--",lw=1);ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Mean pooled PR-AUC");axes[1].legend(frameon=False)
    fig.text(.5,.01,"225-km archaeology: only 7% of draws pass the ≥20 positives/fold gate",ha="center",fontsize=8,color="#a63d40")
    fig.tight_layout(rect=(0,.04,1,1));save(fig,"v3_matched_task_contrast")


def state_transfer() -> None:
    data=pd.read_csv(TABLES/"phase2_model_runs.csv"); data=data[(data.draw<0)&data.design.eq("leave_one_state_out")]
    s=data.groupby(["held_out","model"]).pooled_pr_auc.agg(["mean","std"]).reset_index()
    states=["Andhra Pradesh","Karnataka","Kerala","Tamil Nadu"]; models=["logistic_regression","random_forest","gradient_boosting","pu_bagging"]
    fig,ax=plt.subplots(figsize=(8.2,4.8));x=np.arange(4);width=.19
    for j,model in enumerate(models):
        part=s[s.model.eq(model)].set_index("held_out").loc[states]
        ax.bar(x+(j-1.5)*width,part["mean"],width,label=model.replace("_"," ").title())
    ax.axhline(.25,color="black",ls="--",lw=1);ax.set_xticks(x,["AP","KA","KL","TN"]);ax.set_ylabel("Leave-one-state-out PR-AUC")
    ax.legend(frameon=False,ncol=2);ax.spines[["top","right"]].set_visible(False);fig.tight_layout();save(fig,"v3_state_transfer")


def main() -> None:
    plt.rcParams.update({"font.size":10,"axes.titleweight":"bold","figure.dpi":120})
    inventory(); phase1_inflation(); broad_geometry(); matched_contrast(); state_transfer()


if __name__ == "__main__": main()
