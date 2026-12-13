"""State-transfer geology sensitivity experiment with bootstrap uncertainty."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score
from sklearn.neighbors import BallTree
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from src.eval.metrics import ranking_metrics


ROOT = Path(__file__).resolve().parents[2]
PRIVATE_TABLE = ROOT / "data" / "private" / "model_table_macrostrat.csv"
INVENTORY = ROOT / "data" / "private" / "master_inventory_precise.csv"
RESULTS = ROOT / "results" / "tables"
SEEDS = [11, 29, 47, 71, 101]
EXCLUDE = {
    "label_positive",
    "label_all_site",
    "latitude",
    "longitude",
    "distance_to_known_megalith_km",
    "distance_to_known_all_site_km",
    "block_x",
    "block_y",
    "spatial_block",
    "system:index",
    ".geo",
    "feature_file",
    "map_id",
    "source_id",
}
GEOLOGY_COLUMNS = ["lith_class1", "lith_type1", "lith", "name", "scale"]


def _add_all_site_label(data: pd.DataFrame) -> pd.DataFrame:
    inventory = pd.read_csv(INVENTORY).dropna(subset=["lat", "lon"])
    tree = BallTree(np.radians(inventory[["lat", "lon"]].to_numpy()), metric="haversine")
    distance, _ = tree.query(np.radians(data[["latitude", "longitude"]].to_numpy()), k=1)
    result = data.copy()
    result["distance_to_known_all_site_km"] = distance[:, 0] * 6371.0088
    result["label_all_site"] = (result["distance_to_known_all_site_km"] <= 3.6).astype("int8")
    return result


def _model(data: pd.DataFrame, use_geology: bool, seed: int):
    numeric = [
        column
        for column in data.select_dtypes(include=np.number).columns
        if column not in EXCLUDE
    ]
    if not use_geology:
        return numeric, make_pipeline(
            SimpleImputer(),
            HistGradientBoostingClassifier(max_iter=300, l2_regularization=1.0, random_state=seed),
        )
    categorical = [column for column in GEOLOGY_COLUMNS if column in data]
    transformer = ColumnTransformer(
        [
            ("numeric", SimpleImputer(), numeric),
            (
                "geology",
                make_pipeline(
                    SimpleImputer(strategy="constant", fill_value="missing"),
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ),
                categorical,
            ),
        ]
    )
    return numeric + categorical, make_pipeline(
        transformer,
        HistGradientBoostingClassifier(max_iter=300, l2_regularization=1.0, random_state=seed),
    )


def _bootstrap_summary(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261111)
    prevalence = float(group.drop_duplicates("row_id")["y"].mean())
    estimates: list[float] = []
    seeds = group["seed"].unique()
    for _ in range(iterations):
        seed = rng.choice(seeds)
        run = group[group["seed"].eq(seed)]
        positive = run[run["y"].eq(1)]
        negative = run[run["y"].eq(0)]
        # Stratification prevents undefined replicates in sparse held-out states.
        sampled = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ],
            ignore_index=True,
        )
        estimates.append(float(average_precision_score(sampled["y"], sampled["p"])))
    low, high = np.quantile(estimates, [0.025, 0.975])
    mean_pr = float(group.groupby("seed").apply(lambda x: average_precision_score(x["y"], x["p"]), include_groups=False).mean())
    return {
        "random_pr_auc": prevalence,
        "mean_pr_auc": mean_pr,
        "pr_auc_ci_low": float(low),
        "pr_auc_ci_high": float(high),
        "lift_over_random": mean_pr / prevalence,
        "lift_ci_low": float(low / prevalence),
        "lift_ci_high": float(high / prevalence),
    }


def main() -> None:
    data = _add_all_site_label(pd.read_csv(PRIVATE_TABLE))
    predictions: list[pd.DataFrame] = []
    metrics: list[dict[str, object]] = []
    label_specs = {"megalith_only": "label_positive", "all_site": "label_all_site"}
    variants = {"without_geology": False, "macrostrat_tiny": True}

    for label_scope, label_column in label_specs.items():
        for variant, use_geology in variants.items():
            for seed in SEEDS:
                for held_out in sorted(data["feature_file"].unique()):
                    train = data["feature_file"].ne(held_out)
                    test = ~train
                    columns, model = _model(data, use_geology, seed)
                    model.fit(data.loc[train, columns], data.loc[train, label_column])
                    probability = model.predict_proba(data.loc[test, columns])[:, 1]
                    y = data.loc[test, label_column].to_numpy()
                    state = held_out.removeprefix("features_5km_").removesuffix(".csv")
                    metrics.append(
                        {
                            "label_scope": label_scope,
                            "geology_variant": variant,
                            "seed": seed,
                            "held_out_state": state,
                            "test_n": int(test.sum()),
                            "positive_n": int(y.sum()),
                            "statistical_reliability": "not reliable: fewer than 20 positives" if y.sum() < 20 else "adequate for pilot comparison",
                            **ranking_metrics(y, probability),
                        }
                    )
                    predictions.append(
                        pd.DataFrame(
                            {
                                "label_scope": label_scope,
                                "geology_variant": variant,
                                "seed": seed,
                                "held_out_state": state,
                                "row_id": data.index[test],
                                "y": y,
                                "p": probability,
                            }
                        )
                    )

    metric_frame = pd.DataFrame(metrics)
    prediction_frame = pd.concat(predictions, ignore_index=True)
    summary_rows = []
    for keys, group in prediction_frame.groupby(["label_scope", "geology_variant", "held_out_state"]):
        label_scope, variant, state = keys
        positive_n = int(group.drop_duplicates("row_id")["y"].sum())
        summary_rows.append(
            {
                "label_scope": label_scope,
                "geology_variant": variant,
                "held_out_state": state,
                "test_n": int(group["row_id"].nunique()),
                "positive_n": positive_n,
                "statistical_reliability": "not reliable: fewer than 20 positives" if positive_n < 20 else "adequate for pilot comparison",
                **_bootstrap_summary(group),
            }
        )

    RESULTS.mkdir(parents=True, exist_ok=True)
    metric_frame.to_csv(RESULTS / "geology_state_transfer_runs.csv", index=False)
    pd.DataFrame(summary_rows).to_csv(RESULTS / "geology_state_transfer_summary.csv", index=False)
    prediction_frame.to_csv(ROOT / "data" / "private" / "geology_predictions_private.csv", index=False)
    print(pd.DataFrame(summary_rows).to_string(index=False))


if __name__ == "__main__":
    main()
