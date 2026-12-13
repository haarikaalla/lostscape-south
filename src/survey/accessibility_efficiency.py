"""Survey-efficiency comparison with OSM road and settlement proximity baselines."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[2]
RADIUS_KM = 6371.0088
BUDGETS = (1, 2, 5, 10, 20)
SEEDS = (11, 29, 47, 71, 101)


def nearest_km(query: np.ndarray, reference: np.ndarray) -> np.ndarray:
    tree = BallTree(np.radians(reference), metric="haversine")
    distance, _ = tree.query(np.radians(query), k=1)
    return distance[:, 0] * RADIUS_KM


def yield_at_budget(labels: np.ndarray, score: np.ndarray, budget: int) -> float:
    count = max(1, int(np.ceil(len(labels) * budget / 100)))
    selected = np.argsort(-score)[:count]
    return float(labels[selected].sum() / (count * 25) * 100)


def main() -> None:
    data = pd.read_csv(ROOT / "data/private/model_table.csv")
    accessibility = np.load(ROOT / "data/private/osm_accessibility/osm_accessibility_points.npz")
    coordinates = data[["latitude", "longitude"]].to_numpy()
    data["road_distance_km"] = nearest_km(coordinates, accessibility["roads"])
    data["settlement_distance_km"] = nearest_km(coordinates, accessibility["settlements"])
    data[["feature_file", "spatial_block", "label_positive", "road_distance_km", "settlement_distance_km"]].to_csv(
        ROOT / "data/private/accessibility_distances_private.csv", index=False
    )

    predictions = pd.read_csv(ROOT / "data/private/predictions_private.csv")
    frames = []
    cursor = 0
    for seed in SEEDS:
        for held_out in sorted(data.feature_file.unique()):
            subset = data[data.feature_file.eq(held_out)].reset_index(drop=True).copy()
            count = len(subset)
            run = predictions.iloc[cursor : cursor + count]
            cursor += count
            if not (run.seed.eq(seed).all() and run.held_out.eq(held_out).all()):
                raise RuntimeError("Prediction ordering does not match model table")
            subset["model_probability"] = run.probability.to_numpy()
            subset["seed"] = seed
            frames.append(subset)
    evaluation = pd.concat(frames, ignore_index=True)
    rows = []
    rng = np.random.default_rng(20261112)
    for (seed, state_file), group in evaluation.groupby(["seed", "feature_file"]):
        labels = group.label_positive.to_numpy()
        scores = {
            "LostScape-PU": group.model_probability.to_numpy(),
            "major-road proximity": -group.road_distance_km.to_numpy(),
            "settlement proximity": -group.settlement_distance_km.to_numpy(),
        }
        for strategy, score in scores.items():
            for budget in BUDGETS:
                rows.append(
                    {
                        "seed": seed,
                        "held_out": state_file,
                        "strategy": strategy,
                        "budget_pct": budget,
                        "sites_per_100km2": yield_at_budget(labels, score, budget),
                    }
                )
        for budget in BUDGETS:
            random_score = rng.random(len(group))
            rows.append(
                {
                    "seed": seed,
                    "held_out": state_file,
                    "strategy": "random",
                    "budget_pct": budget,
                    "sites_per_100km2": yield_at_budget(labels, random_score, budget),
                }
            )
    detailed = pd.DataFrame(rows)
    detailed.to_csv(ROOT / "results/tables/survey_efficiency_accessibility.csv", index=False)

    summary_rows = []
    for state_file in sorted(evaluation.feature_file.unique()):
      state_cache = {}
      for seed in SEEDS:
        base = evaluation[
            evaluation.feature_file.eq(state_file) & evaluation.seed.eq(seed)
        ].reset_index(drop=True)
        block_indices = [indices.to_numpy() for _, indices in base.groupby("spatial_block").groups.items()]
        state_cache[seed] = (base, block_indices)
      for strategy in ("LostScape-PU", "major-road proximity", "settlement proximity", "random"):
       for budget in BUDGETS:
        values = detailed[
            detailed.held_out.eq(state_file)
            & detailed.strategy.eq(strategy)
            & detailed.budget_pct.eq(budget)
        ].sites_per_100km2.to_numpy()
        # Spatial-block bootstrap, with model seed sampled inside each replicate.
        bootstrap = []
        for _ in range(1000):
            seed = int(rng.choice(SEEDS))
            base, block_indices = state_cache[seed]
            selected_blocks = rng.integers(0, len(block_indices), size=len(block_indices))
            selected = np.concatenate([block_indices[index] for index in selected_blocks])
            labels = base.label_positive.to_numpy()[selected]
            if strategy == "LostScape-PU":
                score = base.model_probability.to_numpy()[selected]
            elif strategy == "major-road proximity":
                score = -base.road_distance_km.to_numpy()[selected]
            elif strategy == "settlement proximity":
                score = -base.settlement_distance_km.to_numpy()[selected]
            else:
                score = rng.random(len(selected))
            bootstrap.append(yield_at_budget(labels, score, budget))
        low, high = np.quantile(bootstrap, [0.025, 0.975])
        summary_rows.append(
            {
                "held_out": state_file,
                "strategy": strategy,
                "budget_pct": budget,
                "mean_sites_per_100km2": values.mean(),
                "ci_low": low,
                "ci_high": high,
                "positive_cells": int(data[data.feature_file.eq(state_file)].label_positive.sum()),
                "statistically_reliable": int(data[data.feature_file.eq(state_file)].label_positive.sum()) >= 20,
            }
        )
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(ROOT / "results/tables/survey_efficiency_accessibility_summary.csv", index=False)

    pooled = detailed.groupby(["strategy", "budget_pct"]).sites_per_100km2.agg(["mean", "std"]).reset_index()
    figure, axis = plt.subplots(figsize=(8, 5))
    for strategy, group in pooled.groupby("strategy"):
        axis.plot(group.budget_pct, group["mean"], marker="o", label=strategy)
    axis.set_xlabel("Area budget (%)")
    axis.set_ylabel("Observed positive cells per 100 km²")
    axis.set_title("Survey-efficiency strategies under state holdout")
    axis.legend(fontsize=8)
    figure.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        figure.savefig(ROOT / f"results/figures/survey_efficiency_accessibility.{suffix}", dpi=300)
    plt.close(figure)
    print(pooled.to_string(index=False))


if __name__ == "__main__":
    main()
