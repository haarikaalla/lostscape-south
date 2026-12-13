"""Figures for the validation-geometry revision."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results/tables"
FIGURES = ROOT / "results/figures"


def save(fig, name: str):
    for ext in ("png", "pdf", "svg"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def validation_contrast():
    archaeology = pd.read_csv(TABLES / "reality_check_model_summary.csv")
    water = pd.read_csv(TABLES / "q1_water_validation_geometry.csv")
    labels = ["Archaeology\nrandom", "Archaeology\nbuffered", "Water\nrandom", "Water\nbuffered", "Water\nstate holdout"]
    values = [
        archaeology.query("design == 'random_point' and model == 'logistic_regression'").pr_auc.iloc[0],
        archaeology.query("design == 'spatial_block_25km_buffer' and model == 'logistic_regression'").pr_auc.iloc[0],
        water.query("design == 'random'").pooled_pr_auc.mean(),
        water.query("design == 'buffered_25km'").pooled_pr_auc.mean(),
        water.query("design == 'leave_one_state_out'").pooled_pr_auc.mean(),
    ]
    prevalence = [0.25, 0.25, water.query("design == 'random'").prevalence.mean(), water.query("design == 'buffered_25km'").prevalence.mean(), water.query("design == 'leave_one_state_out'").prevalence.mean()]
    fig, ax = plt.subplots(figsize=(8.6, 4.7))
    colors = ["#b65f33", "#b65f33", "#278a8a", "#278a8a", "#278a8a"]
    bars = ax.bar(np.arange(len(values)), values, color=colors, edgecolor="black", linewidth=.6)
    ax.scatter(np.arange(len(values)), prevalence, marker="_", s=700, linewidth=2.5, color="black", label="test prevalence")
    for bar, value in zip(bars, values): ax.text(bar.get_x()+bar.get_width()/2, value+.018, f"{value:.3f}", ha="center", fontsize=9)
    ax.set_xticks(np.arange(len(values)), labels); ax.set_ylim(0, 1.04); ax.set_ylabel("Pooled PR-AUC")
    ax.set_title("Validation geometry changes archaeology far more than water screening")
    ax.legend(frameon=False, loc="upper left"); ax.grid(axis="y", alpha=.2)
    save(fig, "q1_validation_task_contrast")


def evidence_counts():
    data = pd.read_csv(TABLES / "q1_class_selection.csv")
    order = ["megalithic_burial", "prehistoric_megalithic_burial_rockcut", "documented_archaeological_site"]
    labels = ["Megalithic", "Prehistoric/burial/rock-cut", "All documented sites"]
    states = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]
    fig, ax = plt.subplots(figsize=(8.6, 4.7)); width=.2; x=np.arange(3)
    for i,state in enumerate(states):
        part=data[data.state.eq(state)].set_index("candidate_class").reindex(order)
        ax.bar(x+(i-1.5)*width,part.positive_n,width,label=state)
    ax.axhline(30,color="black",ls="--",lw=1,label="target n=30"); ax.axhline(20,color="grey",ls=":",lw=1,label="reliability n=20")
    ax.set_yscale("log"); ax.set_xticks(x,labels); ax.set_ylabel("Documented positives (log scale)")
    ax.set_title("Equal four-state evidence requires the broad documented-site class")
    ax.legend(frameon=False,ncol=2,fontsize=8); ax.grid(axis="y",alpha=.2)
    save(fig,"q1_state_class_evidence")


def aggregation_convention():
    data=pd.read_csv(TABLES/"q1_archaeology_repeated_spatial_cv.csv")
    means=data.groupby("model")[["pooled_pr_auc","mean_fold_pr_auc"]].mean().sort_values("pooled_pr_auc",ascending=False)
    fig,ax=plt.subplots(figsize=(7.7,4.7)); x=np.arange(len(means)); width=.36
    ax.bar(x-width/2,means.pooled_pr_auc,width,label="pooled held-out predictions",color="#466f9d")
    ax.bar(x+width/2,means.mean_fold_pr_auc,width,label="unweighted mean of folds",color="#df9b45")
    ax.set_xticks(x,[s.replace("_","\n") for s in means.index],fontsize=8); ax.set_ylabel("PR-AUC"); ax.set_ylim(0,.48)
    ax.set_title("PR-AUC convention changes the reported number, not the predictions")
    ax.legend(frameon=False); ax.grid(axis="y",alpha=.2)
    save(fig,"q1_pr_auc_convention")


def main():
    validation_contrast(); evidence_counts(); aggregation_convention()


if __name__ == "__main__": main()
