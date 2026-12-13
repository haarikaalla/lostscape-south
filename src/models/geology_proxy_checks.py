"""Test whether coarse Macrostrat lithology is only a state/region proxy."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from src.models.geology_experiment import EXCLUDE, SEEDS, _add_all_site_label


ROOT = Path(__file__).resolve().parents[2]
PRIVATE_TABLE = ROOT / "data" / "private" / "model_table_macrostrat.csv"
RESULTS = ROOT / "results" / "tables"

VARIANTS = {
    "state_only": (False, ["state"]),
    "geology_only": (False, ["lith_class1"]),
    "state_plus_geology": (False, ["state", "lith_class1"]),
    "remote_only": (True, []),
    "remote_plus_state": (True, ["state"]),
    "remote_plus_geology": (True, ["lith_class1"]),
    "remote_plus_state_geology": (True, ["state", "lith_class1"]),
}


def _columns(data: pd.DataFrame, include_remote: bool, categorical: list[str]):
    numeric = []
    if include_remote:
        numeric = [
            column
            for column in data.select_dtypes(include=np.number).columns
            if column not in EXCLUDE
        ]
    return numeric, categorical


def _model(numeric: list[str], categorical: list[str], seed: int):
    transformers = []
    if numeric:
        transformers.append(("numeric", SimpleImputer(), numeric))
    if categorical:
        transformers.append(
            (
                "categorical",
                make_pipeline(
                    SimpleImputer(strategy="constant", fill_value="missing"),
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ),
                categorical,
            )
        )
    return make_pipeline(
        ColumnTransformer(transformers),
        HistGradientBoostingClassifier(max_iter=300, l2_regularization=1.0, random_state=seed),
    )


def _summarize(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261111)
    prevalence = float(group.drop_duplicates(["seed", "row_id"])["y"].mean())
    seed_scores = [
        average_precision_score(run["y"], run["p"])
        for _, run in group.groupby("seed")
    ]
    values = []
    seeds = group["seed"].unique()
    for _ in range(iterations):
        run = group[group["seed"].eq(rng.choice(seeds))]
        positive = run[run["y"].eq(1)]
        negative = run[run["y"].eq(0)]
        sample = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ],
            ignore_index=True,
        )
        values.append(average_precision_score(sample["y"], sample["p"]))
    low, high = np.quantile(values, [0.025, 0.975])
    mean_pr = float(np.mean(seed_scores))
    return {
        "random_pr_auc": prevalence,
        "mean_pr_auc": mean_pr,
        "pr_auc_ci_low": float(low),
        "pr_auc_ci_high": float(high),
        "lift_over_random": mean_pr / prevalence,
        "lift_ci_low": float(low / prevalence),
        "lift_ci_high": float(high / prevalence),
    }


def _run_design(
    data: pd.DataFrame,
    label_scope: str,
    label_column: str,
    design: str,
    state: str,
    variants: list[str],
    n_splits: int,
) -> list[pd.DataFrame]:
    result = []
    y = data[label_column].to_numpy()
    groups = data["spatial_block"].to_numpy()
    for seed in SEEDS:
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        for fold, (train, test) in enumerate(splitter.split(data, y, groups)):
            if np.unique(y[train]).size < 2:
                continue
            for variant in variants:
                include_remote, categorical = VARIANTS[variant]
                numeric, categorical = _columns(data, include_remote, categorical)
                model = _model(numeric, categorical, seed)
                columns = numeric + categorical
                model.fit(data.iloc[train][columns], y[train])
                probability = model.predict_proba(data.iloc[test][columns])[:, 1]
                result.append(
                    pd.DataFrame(
                        {
                            "design": design,
                            "state": state,
                            "label_scope": label_scope,
                            "variant": variant,
                            "seed": seed,
                            "fold": fold,
                            "row_id": data.index[test],
                            "y": y[test],
                            "p": probability,
                        }
                    )
                )
    return result


def main() -> None:
    data = _add_all_site_label(pd.read_csv(PRIVATE_TABLE))
    data["state"] = (
        data["feature_file"]
        .str.removeprefix("features_5km_")
        .str.removesuffix(".csv")
    )
    data["lith_class1"] = data["lith_class1"].fillna("missing")
    predictions: list[pd.DataFrame] = []

    for label_scope, label_column in {
        "megalith_only": "label_positive",
        "all_site": "label_all_site",
    }.items():
        predictions.extend(
            _run_design(
                data,
                label_scope,
                label_column,
                "pooled_spatial_blocks",
                "all_states",
                list(VARIANTS),
                5,
            )
        )

    within_variants = ["remote_only", "remote_plus_geology"]
    for state, subset in data.groupby("state"):
        predictions.extend(
            _run_design(
                subset,
                "all_site",
                "label_all_site",
                "within_state_blocks",
                state,
                within_variants,
                min(3, subset["spatial_block"].nunique()),
            )
        )
        if state == "tamil_nadu":
            predictions.extend(
                _run_design(
                    subset,
                    "megalith_only",
                    "label_positive",
                    "within_state_blocks",
                    state,
                    within_variants,
                    3,
                )
            )

    private = pd.concat(predictions, ignore_index=True)
    private.to_csv(ROOT / "data" / "private" / "geology_proxy_predictions_private.csv", index=False)
    rows = []
    for keys, group in private.groupby(["design", "state", "label_scope", "variant"]):
        design, state, label_scope, variant = keys
        unique = group[group["seed"].eq(SEEDS[0])]
        positive_n = int(unique["y"].sum())
        rows.append(
            {
                "design": design,
                "state": state,
                "label_scope": label_scope,
                "variant": variant,
                "evaluated_rows": int(unique["row_id"].nunique()),
                "positive_n": positive_n,
                "statistical_reliability": "not reliable: fewer than 20 positives" if positive_n < 20 else "adequate for pilot comparison",
                **_summarize(group),
            }
        )
    output = pd.DataFrame(rows)
    output.to_csv(RESULTS / "geology_proxy_checks.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
