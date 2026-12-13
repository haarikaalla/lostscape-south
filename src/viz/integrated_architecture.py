"""Render the public-safe LostScape-South integrated research architecture."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


OUT = Path("results/figures")


def box(ax, xy, width, height, title, lines, color):
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.015,rounding_size=0.02",
        facecolor=color,
        edgecolor="#25324a",
        linewidth=1.3,
    )
    ax.add_patch(patch)
    x, y = xy
    ax.text(x + width / 2, y + height * 0.76, title, ha="center", va="center", weight="bold", fontsize=10)
    ax.text(x + width / 2, y + height * 0.39, "\n".join(lines), ha="center", va="center", fontsize=8.2)


def arrow(ax, start, end):
    ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "-|>", "lw": 1.4, "color": "#334155"})


def main():
    fig, ax = plt.subplots(figsize=(13, 7.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    box(ax, (0.02, 0.33), 0.19, 0.37, "Open evidence", ["OSM, Wikidata, ASI-Bhuvan", "Sentinel-1/2, Landsat", "DEM, land cover, rainfall", "roads and settlements"], "#dbeafe")
    box(ax, (0.28, 0.68), 0.20, 0.23, "Archaeological opportunity", ["LR, RF, gradient boosting", "PU bagging, CNN, nnPU", "calibration and conformal"], "#ede9fe")
    box(ax, (0.28, 0.385), 0.20, 0.23, "Water-system screening", ["seasonal optical + SAR", "JRC persistence + terrain", "baselines and cascade graph"], "#cffafe")
    box(ax, (0.28, 0.09), 0.20, 0.23, "Pressure monitoring", ["Landsat/Sentinel trends", "persistence and Theil-Sen", "built-growth ranking"], "#ffedd5")
    box(ax, (0.55, 0.53), 0.19, 0.30, "Trustworthiness layer", ["random vs buffered blocks", "state/source/cluster holdouts", "bootstrap CIs and lift", "simulation + negative controls"], "#dcfce7")
    box(ax, (0.55, 0.17), 0.19, 0.25, "Evidence boundaries", ["unknown age remains unknown", "thin states flagged unreliable", "no identity or damage claim", "generalized public cells"], "#fee2e2")
    box(ax, (0.81, 0.33), 0.17, 0.37, "Decision support", ["survey-budget ranking", "image-review priority", "water-system follow-up", "known-site pressure triage", "field verification required"], "#fef3c7")

    arrow(ax, (0.21, 0.515), (0.28, 0.795))
    arrow(ax, (0.21, 0.515), (0.28, 0.50))
    arrow(ax, (0.21, 0.515), (0.28, 0.205))
    for y in (0.795, 0.50, 0.205):
        arrow(ax, (0.48, y), (0.55, 0.68 if y > 0.35 else 0.295))
    arrow(ax, (0.74, 0.68), (0.81, 0.555))
    arrow(ax, (0.74, 0.295), (0.81, 0.445))

    ax.text(0.5, 0.975, "LostScape-South: integrated, task-specific heritage GeoAI", ha="center", va="top", fontsize=15, weight="bold")
    ax.text(0.5, 0.94, "Different targets share infrastructure, but not labels, meanings or evidence strength", ha="center", va="top", fontsize=10, color="#475569")
    fig.tight_layout()
    OUT.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(OUT / f"integrated_architecture.{suffix}", dpi=300 if suffix == "png" else None, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
