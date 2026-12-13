"""Compare 30 m terrain and coarse context on identical fine-sample splits."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import BallTree
from sklearn.pipeline import make_pipeline


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "tables"
SEEDS = [11, 29, 47, 71, 101]


def build_table() -> tuple[pd.DataFrame, list[str], list[str]]:
    files = [
        ROOT / "data" / "private" / f"fine_terrain_{state}.csv"
        for state in ("andhra_pradesh", "karnataka", "kerala", "tamil_nadu")
    ]
    terrain = pd.concat([pd.read_csv(path) for path in files], ignore_index=True)
    manifest = pd.read_csv(ROOT / "data" / "private" / "fine_sample_manifest.csv")
    data = terrain.merge(
        manifest[["sample_id", "latitude", "longitude"]], on="sample_id", validate="one_to_one"
    )
    coarse = pd.read_csv(ROOT / "data" / "private" / "model_table.csv")
    coarse["state"] = (
        coarse["feature_file"]
        .str.removeprefix("features_5km_")
        .str.removesuffix(".csv")
        .str.replace("_", " ")
        .str.title()
    )
    coarse_columns = [
        column
        for column in coarse.select_dtypes(include=np.number).columns
        if column
        not in {
            "system:index",
            "latitude",
            "longitude",
            "distance_to_known_megalith_km",
            "label_positive",
            "block_x",
            "block_y",
        }
    ]
    matched_rows = []
    for state, subset in data.groupby("state"):
        grid = coarse[coarse["state"].eq(state)]
        tree = BallTree(np.radians(grid[["latitude", "longitude"]]), metric="haversine")
        _, indices = tree.query(np.radians(subset[["latitude", "longitude"]]), k=1)
        values = grid.iloc[indices[:, 0]][coarse_columns].reset_index(drop=True)
        values.columns = [f"coarse_{column}" for column in values.columns]
        values["sample_id"] = subset["sample_id"].to_numpy()
        matched_rows.append(values)
    data = data.merge(pd.concat(matched_rows), on="sample_id", validate="one_to_one")
    terrain_columns = [
        "curvature_laplacian",
        "depression_indicator_90m",
        "elevation_m",
        "local_relief_300m",
        "mound_indicator_90m",
        "roughness_90m",
        "slope_deg",
        "tpi_300m",
        "upstream_area_km2",
    ]
    return data, terrain_columns, [f"coarse_{column}" for column in coarse_columns]


def model(seed: int):
    return make_pipeline(
        SimpleImputer(),
        HistGradientBoostingClassifier(
            max_iter=300, l2_regularization=1.0, random_state=seed
        ),
    )


def summarize(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261111)
    prevalence = float(group[group["seed"].eq(SEEDS[0])]["y"].mean())
    per_seed = [average_precision_score(run["y"], run["p"]) for _, run in group.groupby("seed")]
    bootstrap = []
    for _ in range(iterations):
        run = group[group["seed"].eq(rng.choice(SEEDS))]
        positive = run[run["y"].eq(1)]
        negative = run[run["y"].eq(0)]
        sample = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ]
        )
        bootstrap.append(average_precision_score(sample["y"], sample["p"]))
    low, high = np.quantile(bootstrap, [0.025, 0.975])
    mean = float(np.mean(per_seed))
    return {
        "random_pr_auc": prevalence,
        "mean_pr_auc": mean,
        "pr_auc_ci_low": float(low),
        "pr_auc_ci_high": float(high),
        "lift_over_random": mean / prevalence,
        "lift_ci_low": float(low / prevalence),
        "lift_ci_high": float(high / prevalence),
    }


def main() -> None:
    data, terrain_columns, coarse_columns = build_table()
    variants = {
        "coarse_context": coarse_columns,
        "fine_terrain_30m": terrain_columns,
        "coarse_plus_fine_terrain": coarse_columns + terrain_columns,
    }
    predictions = []
    for seed in SEEDS:
        for state in sorted(data["state"].unique()):
            train = data["state"].ne(state)
            test = ~train
            for variant, columns in variants.items():
                estimator = model(seed)
                estimator.fit(data.loc[train, columns], data.loc[train, "label_positive"])
                probability = estimator.predict_proba(data.loc[test, columns])[:, 1]
                predictions.append(
                    pd.DataFrame(
                        {
                            "design": "leave_one_state_out",
                            "held_out_state": state,
                            "variant": variant,
                            "seed": seed,
                            "row_id": data.index[test],
                            "y": data.loc[test, "label_positive"].to_numpy(),
                            "p": probability,
                        }
                    )
                )

    tamil_nadu = data[data["state"].eq("Tamil Nadu")]
    for seed in SEEDS:
        splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
        y = tamil_nadu["label_positive"].to_numpy()
        for fold, (train, test) in enumerate(
            splitter.split(tamil_nadu, y, tamil_nadu["spatial_block"])
        ):
            for variant, columns in variants.items():
                estimator = model(seed)
                estimator.fit(tamil_nadu.iloc[train][columns], y[train])
                probability = estimator.predict_proba(tamil_nadu.iloc[test][columns])[:, 1]
                predictions.append(
                    pd.DataFrame(
                        {
                            "design": "tamil_nadu_spatial_blocks",
                            "held_out_state": "Tamil Nadu",
                            "variant": variant,
                            "seed": seed,
                            "row_id": tamil_nadu.index[test],
                            "y": y[test],
                            "p": probability,
                        }
                    )
                )

    private = pd.concat(predictions, ignore_index=True)
    private.to_csv(ROOT / "data" / "private" / "fine_terrain_predictions_private.csv", index=False)
    rows = []
    for keys, group in private.groupby(["design", "held_out_state", "variant"]):
        design, state, variant = keys
        first = group[group["seed"].eq(SEEDS[0])]
        positives = int(first["y"].sum())
        rows.append(
            {
                "design": design,
                "held_out_state": state,
                "variant": variant,
                "test_n": int(first["row_id"].nunique()),
                "positive_n": positives,
                "statistical_reliability": "not reliable: fewer than 20 positives" if positives < 20 else "adequate for pilot comparison",
                **summarize(group),
            }
        )
    output = pd.DataFrame(rows)
    output.to_csv(RESULTS / "fine_terrain_model_comparison.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
