"""Generate public-release diagrams, the four-state dashboard and result index."""
from __future__ import annotations

from pathlib import Path
import textwrap

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "results/figures"


def save(fig: plt.Figure, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf", "svg"):
        fig.savefig(FIG / f"{name}.{extension}", dpi=300 if extension == "png" else None, bbox_inches="tight")
    plt.close(fig)


def box(ax, xy, width, height, text, color, edge="#28313b"):
    patch = FancyBboxPatch(xy, width, height, boxstyle="round,pad=0.02,rounding_size=0.025",
                           facecolor=color, edgecolor=edge, linewidth=1.2)
    ax.add_patch(patch); ax.text(xy[0] + width/2, xy[1] + height/2, text, ha="center", va="center", fontsize=8)


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, color="#495057", linewidth=1.1))


def model_stack() -> None:
    fig, ax = plt.subplots(figsize=(12, 6)); ax.set_xlim(0, 12); ax.set_ylim(0, 6); ax.axis("off")
    box(ax,(.2,4.4),2,1,"REAL OPEN EVIDENCE\nOSM · Wikidata · ASI\nSentinel · Landsat", "#dbeafe")
    box(ax,(.2,2.6),2,1,"CONTEXT\nSRTM · CHIRPS\nWorldCover · MERIT", "#dcfce7")
    box(ax,(2.8,3.5),2.1,1.2,"FEATURE ENGINEERING\nseasonal indices · SAR\nterrain · time series", "#fef3c7")
    box(ax,(5.5,4.55),2.1,.85,"TABULAR ML\nLR · RF · HGB", "#e0e7ff")
    box(ax,(5.5,3.45),2.1,.85,"INCOMPLETE LABELS\nPU bagging", "#ede9fe")
    box(ax,(5.5,2.35),2.1,.85,"PYTORCH PATCH DL\nCNN · nnPU", "#fce7f3")
    box(ax,(8.25,3.5),1.8,1.2,"SPATIAL REALITY CHECK\nblocks · buffers\nstates · clusters", "#fee2e2")
    box(ax,(10.55,4.15),1.25,.85,"CALIBRATION\nUNCERTAINTY", "#cffafe")
    box(ax,(10.55,2.75),1.25,.85,"GENERALIZED\nOUTPUTS", "#ccfbf1")
    for start in [(.2+2,4.9),(.2+2,3.1)]: arrow(ax,start,(2.8,4.05))
    for y in [4.97,3.87,2.77]: arrow(ax,(4.9,4.05),(5.5,y))
    for y in [4.97,3.87,2.77]: arrow(ax,(7.6,y),(8.25,4.1))
    arrow(ax,(10.05,4.1),(10.55,4.57)); arrow(ax,(11.18,4.15),(11.18,3.6))
    ax.text(6.55,1.25,"Limited pilots: AlphaEarth narrow benchmark and OSM-derived small U-Net water segmentation\nBlocked: broad Prithvi/Clay comparison and independently validated water masks",ha="center",va="center",fontsize=8,color="#7f1d1d",
            bbox=dict(boxstyle="round,pad=.4",fc="#f3f4f6",ec="#9ca3af",linestyle="--"))
    ax.set_title("LostScape-South: implemented GeoAI and validation architecture", fontsize=15, weight="bold")
    save(fig,"model_stack_architecture")


def four_state_dashboard() -> None:
    assignment = pd.read_csv(ROOT / "results/tables_v3/phase2_assignment_counts.csv").set_index("state")
    broad = pd.read_csv(ROOT / "results/tables_v3/phase2_model_runs.csv")
    broad = broad[(broad.draw < 0) & broad.design.eq("leave_one_state_out") & broad.model.eq("gradient_boosting")]
    broad = broad.groupby("held_out").pooled_pr_auc.mean()
    water = pd.read_csv(ROOT / "results/tables/q1_water_validation_geometry.csv")
    water = water[water.design.eq("leave_one_state_out")].groupby("held_out").pooled_pr_auc.mean()
    cnn_path = ROOT / "results/tables/converged_cnn_spatial_cv_summary.csv"
    cnn = pd.read_csv(cnn_path) if cnn_path.exists() else pd.DataFrame()
    if len(cnn): cnn = cnn[cnn.design.eq("leave_one_state_out")].set_index("held_out_state")
    states = ["Andhra Pradesh","Karnataka","Kerala","Tamil Nadu"]; short=["AP","KA","KL","TN"]
    fig, axes = plt.subplots(2,2,figsize=(11,8)); colors=["#2563eb","#059669","#d97706","#be123c"]
    axes[0,0].bar(short,[assignment.loc[s,"unique_positive_cell_n"] for s in states],color=colors)
    axes[0,0].set_title("Broad documented-site positive cells");axes[0,0].set_ylabel("Unique 5-km cells")
    axes[0,1].bar(short,[broad.get(s,np.nan) for s in states],color=colors);axes[0,1].axhline(.25,ls="--",c="black",lw=1)
    axes[0,1].set_title("Broad archaeology: held-out-state GB");axes[0,1].set_ylabel("PR-AUC")
    axes[1,0].bar(short,[water.get(s,np.nan) for s in states],color=colors);axes[1,0].axhline(.5,ls="--",c="black",lw=1)
    axes[1,0].set_title("Water references: held-out-state model");axes[1,0].set_ylabel("PR-AUC")
    if len(cnn):
        values=[cnn.loc[s,"mean_pr_auc"] if s in cnn.index else np.nan for s in states]
        bars=axes[1,1].bar(short,values,color=colors);axes[1,1].set_title("Early-stopped CNN: narrow patches")
        axes[1,1].set_ylabel("PR-AUC")
        for bar,s in zip(bars,states):
            if s in cnn.index and not bool(cnn.loc[s,"reliable_n_ge_20"]): bar.set_hatch("//")
        axes[1,1].text(.5,-.18,"Hatching: <20 positive test patches",transform=axes[1,1].transAxes,ha="center",fontsize=8)
    for ax in axes.flat: ax.spines[["top","right"]].set_visible(False); ax.set_ylim(bottom=0)
    fig.suptitle("Four-state evidence dashboard: different tasks, different reliability",fontsize=15,weight="bold")
    fig.tight_layout();save(fig,"four_state_evidence_dashboard")


def results_index() -> None:
    figures = sorted((ROOT/"results/figures").glob("*.png")); maps = sorted((ROOT/"results/maps").glob("*.png"))
    tables = sorted((ROOT/"results/tables").glob("*.csv")); v3 = sorted((ROOT/"results/tables_v3").glob("*.csv")); v4 = sorted((ROOT/"results/tables_v4").glob("*.csv"))
    key_figures = ["integrated_architecture.png","model_stack_architecture.png","four_state_evidence_dashboard.png",
                   "v3_matched_task_contrast.png","v3_split_inflation.png","v3_broad_equal_n.png","v3_state_transfer.png",
                   "tank_detector_and_agreement.png","tank_cascade_robustness.png","site_damage_forecast_backtest.png"]
    lines=["# Results index","","Generated from tracked public-safe artifacts. Exact archaeological coordinates and private predictions are excluded.","",
           "## Key visual results",""]
    for name in key_figures:
        if (ROOT/"results/figures"/name).exists(): lines.append(f"- [`{name}`](figures/{name})")
    lines += ["","## Public maps",""]+[f"- [`{p.name}`](maps/{p.name})" for p in maps]
    lines += ["",f"## Aggregate tables ({len(tables) + len(v3) + len(v4)} CSV files)","",
              "### V3 preregistered tables",""]+[f"- [`{p.name}`](tables_v3/{p.name})" for p in v3]
    lines += ["","### V4 extension tables",""]+[f"- [`{p.name}`](tables_v4/{p.name})" for p in v4]
    lines += ["","### Other experiment tables",""]+[f"- [`{p.name}`](tables/{p.name})" for p in tables]
    lines += ["",f"## Figure inventory ({len(figures)} PNG previews)",""]+[f"- [`{p.name}`](figures/{p.name})" for p in figures]
    (ROOT/"results/RESULTS_INDEX.md").write_text("\n".join(lines)+"\n")


def main() -> None:
    plt.rcParams.update({"font.size":10,"figure.dpi":120});model_stack();four_state_dashboard();results_index()


if __name__ == "__main__": main()
