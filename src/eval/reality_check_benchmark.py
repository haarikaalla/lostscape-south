"""Unified split-sensitivity benchmark across tabular, PU and patch models."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.cluster import DBSCAN
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import BallTree

from src.models.cnn_experiment import _cnn_predict, _normalize, _patch_statistics
import src.models.cnn_experiment as cnn_module
from src.models.fine_pu_experiment import _nnpu_fit_predict, _pu_bagging

ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11, 29, 47, 71, 101]
EARTH_KM = 6371.0088
BENCHMARK_EPOCHS = 3


def terrain_features(ids: np.ndarray) -> np.ndarray:
    frames = []
    for state in ("andhra_pradesh", "karnataka", "kerala", "tamil_nadu"):
        frames.append(pd.read_csv(ROOT / f"data/private/fine_terrain_{state}.csv"))
    terrain = pd.concat(frames, ignore_index=True).set_index("sample_id")
    columns = [
        "curvature_laplacian", "depression_indicator_90m", "elevation_m",
        "local_relief_300m", "mound_indicator_90m", "roughness_90m",
        "slope_deg", "tpi_300m", "upstream_area_km2",
    ]
    return SimpleImputer().fit_transform(terrain.loc[ids, columns])


def buffered_train(train: np.ndarray, test: np.ndarray, coordinates: np.ndarray, km: float) -> np.ndarray:
    tree = BallTree(np.radians(coordinates[test]), metric="haversine")
    distance, _ = tree.query(np.radians(coordinates[train]), k=1)
    return train[distance[:, 0] * EARTH_KM > km]


def split_definitions(labels: np.ndarray, states: np.ndarray, blocks: np.ndarray, coordinates: np.ndarray, seed: int):
    index = np.arange(len(labels))
    train, test = train_test_split(index, test_size=0.25, stratify=labels, random_state=seed)
    yield "random_point", "random", 0, train, test

    # GroupKFold is used instead of shuffled StratifiedGroupKFold because the
    # observed 225-km groups are extremely unequal; the latter produced folds
    # of 5 versus 672 samples depending on seed.
    splitter = GroupKFold(n_splits=3)
    for fold, (train, test) in enumerate(splitter.split(index, labels, blocks)):
        yield "spatial_block_no_buffer", f"fold_{fold}", fold, train, test
        buffered = buffered_train(train, test, coordinates, 25.0)
        yield "spatial_block_25km_buffer", f"fold_{fold}", fold, buffered, test

    for state in sorted(np.unique(states)):
        test = index[states == state]
        train = index[states != state]
        yield "leave_one_state_out", state, 0, train, test

    positives = index[labels == 1]
    clusters = DBSCAN(
        eps=50.0 / EARTH_KM, min_samples=3, metric="haversine"
    ).fit_predict(np.radians(coordinates[positives]))
    for cluster in sorted(set(clusters) - {-1}):
        cluster_positive = positives[clusters == cluster]
        test_tree = BallTree(np.radians(coordinates[cluster_positive]), metric="haversine")
        distance, _ = test_tree.query(np.radians(coordinates), k=1)
        test = index[distance[:, 0] * EARTH_KM <= 50.0]
        train = index[distance[:, 0] * EARTH_KM > 75.0]
        yield "leave_one_cluster_out", f"cluster_{cluster}", cluster, train, test


def tabular_predictions(name: str, x: np.ndarray, y: np.ndarray, train: np.ndarray, test: np.ndarray, seed: int) -> np.ndarray:
    if name == "logistic_regression":
        model = make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed),
        )
    elif name == "random_forest":
        model = RandomForestClassifier(
            n_estimators=150, min_samples_leaf=3, class_weight="balanced_subsample",
            n_jobs=1, random_state=seed,
        )
    else:
        model = HistGradientBoostingClassifier(max_iter=150, l2_regularization=1.0, random_state=seed)
    model.fit(x[train], y[train])
    return model.predict_proba(x[test])[:, 1]


def bootstrap_summary(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261112)
    per_seed = []
    for _, run in group.groupby("seed"):
        per_seed.append(average_precision_score(run.y, run.p))
    bootstrap = []
    for _ in range(iterations):
        seed = int(rng.choice(group.seed.unique()))
        run = group[group.seed.eq(seed)]
        positive = run[run.y.eq(1)]
        negative = run[run.y.eq(0)]
        if positive.empty or negative.empty:
            continue
        sample = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ]
        )
        bootstrap.append(average_precision_score(sample.y, sample.p))
    prevalence = float(group[group.seed.eq(group.seed.min())].y.mean())
    low, high = np.quantile(bootstrap, [0.025, 0.975])
    mean = float(np.mean(per_seed))
    return {
        "pr_auc": mean,
        "pr_auc_ci_low": float(low),
        "pr_auc_ci_high": float(high),
        "prevalence": prevalence,
        "random_pr_auc": prevalence,
        "lift_over_random": mean / prevalence,
        "lift_ci_low": float(low / prevalence),
        "lift_ci_high": float(high / prevalence),
    }


def main() -> None:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    patches = archive["patches"]
    labels = archive["labels"].astype(int)
    ids = archive["sample_ids"].astype(str)
    states = archive["states"].astype(str)
    blocks = archive["spatial_blocks"].astype(str)
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    coordinates = manifest[["latitude", "longitude"]].to_numpy()
    x = np.concatenate([_patch_statistics(patches), terrain_features(ids)], axis=1)
    rows = []
    models = ["logistic_regression", "random_forest", "gradient_boosting", "pu_bagging", "cnn", "nnpu"]
    for seed in SEEDS:
        for design, held_out, fold, train, test in split_definitions(labels, states, blocks, coordinates, seed):
            if len(train) < 20 or labels[train].sum() < 2 or (labels[train] == 0).sum() < 2:
                continue
            for model in models:
                if model in {"logistic_regression", "random_forest", "gradient_boosting"}:
                    probability = tabular_predictions(model, x, labels, train, test, seed)
                elif model == "pu_bagging":
                    probability = _pu_bagging(x[train], labels[train], x[test], 3, seed, 5)
                elif model == "cnn":
                    probability = _cnn_predict(patches, labels, train, test, seed)
                else:
                    train_x, test_x = _normalize(patches[train], patches[test])
                    probability = _nnpu_fit_predict(train_x, labels[train], test_x, 0.25, seed, BENCHMARK_EPOCHS)
                rows.append(
                    pd.DataFrame(
                        {
                            "design": design, "held_out": held_out, "fold": fold,
                            "model": model, "seed": seed, "sample_id": ids[test],
                            "y": labels[test], "p": probability,
                        }
                    )
                )
            print(seed, design, held_out, len(train), len(test), flush=True)
    predictions = pd.concat(rows, ignore_index=True)
    predictions.to_csv(ROOT / "data/private/reality_check_predictions_private.csv", index=False)
    summaries = []
    for (design, model), group in predictions.groupby(["design", "model"]):
        first = group[group.seed.eq(SEEDS[0])]
        positives = int(first.drop_duplicates("sample_id").y.sum())
        summaries.append(
            {
                "design": design,
                "model": model,
                "test_positive_n": positives,
                "statistically_reliable": positives >= 20,
                "fixed_neural_epochs": BENCHMARK_EPOCHS,
                **bootstrap_summary(group),
            }
        )
    summary = pd.DataFrame(summaries)
    summary.to_csv(ROOT / "results/tables/reality_check_model_summary.csv", index=False)

    inflation = []
    for model in models:
        random_row = summary[(summary.design == "random_point") & (summary.model == model)].iloc[0]
        spatial_row = summary[(summary.design == "spatial_block_25km_buffer") & (summary.model == model)].iloc[0]
        no_buffer = summary[(summary.design == "spatial_block_no_buffer") & (summary.model == model)].iloc[0]
        inflation.append(
            {
                "model": model,
                "random_minus_buffered_spatial": random_row.pr_auc - spatial_row.pr_auc,
                "buffer_removal_gain": no_buffer.pr_auc - spatial_row.pr_auc,
                "random_pr_auc": random_row.pr_auc,
                "buffered_spatial_pr_auc": spatial_row.pr_auc,
                "unbuffered_spatial_pr_auc": no_buffer.pr_auc,
                "random_minus_spatial_ci_low_conservative": random_row.pr_auc_ci_low - spatial_row.pr_auc_ci_high,
                "random_minus_spatial_ci_high_conservative": random_row.pr_auc_ci_high - spatial_row.pr_auc_ci_low,
            }
        )
    pd.DataFrame(inflation).to_csv(ROOT / "results/tables/split_inflation.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    random.seed(20261112)
    np.random.seed(20261112)
    torch.set_num_threads(4)
    cnn_module.EPOCHS = BENCHMARK_EPOCHS
    main()
