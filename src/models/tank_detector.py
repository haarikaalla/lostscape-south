"""Spatially blocked tank-reference classifier and independent water baselines."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, precision_recall_fscore_support
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11, 29, 47, 71, 101]
EARTH_KM = 6371.0088


def metrics(y: np.ndarray, p: np.ndarray, threshold: float = .5) -> dict[str, float]:
    prediction = p >= threshold
    precision, recall, f1, _ = precision_recall_fscore_support(y, prediction, average="binary", zero_division=0)
    return {"precision": precision, "recall": recall, "f1": f1, "pr_auc": average_precision_score(y, p)}


def best_threshold(y: np.ndarray, values: np.ndarray, candidates: list[float], greater: bool = True) -> float:
    scores = []
    for threshold in candidates:
        prediction = values >= threshold if greater else values <= threshold
        scores.append(precision_recall_fscore_support(y, prediction, average="binary", zero_division=0)[2])
    return candidates[int(np.argmax(scores))]


def main() -> None:
    path = ROOT / "data/private/tanks/tank_features_30m.csv"
    if not path.exists():
        raise SystemExit("Tank feature exports are not downloaded yet")
    data = pd.read_csv(path)
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    data = data.merge(manifest[["sample_id", "latitude", "longitude"]], on="sample_id", validate="one_to_one")
    exclude = {"label", "sample_id", "state", "reference_source", "spatial_block_50km", "latitude", "longitude", "system:index", ".geo"}
    features = [column for column in data.select_dtypes(include=np.number) if column not in exclude]
    data[features] = data[features].replace([-9999, np.inf, -np.inf], np.nan).fillna(data[features].median())
    rows = []; predictions = []
    for seed in SEEDS:
        splitter = GroupKFold(n_splits=5)
        for fold, (train, test) in enumerate(splitter.split(data, data.label, data.spatial_block_50km)):
            train_data, test_data = data.iloc[train], data.iloc[test]
            model = HistGradientBoostingClassifier(max_iter=200, l2_regularization=1, random_state=seed)
            model.fit(train_data[features], train_data.label)
            probability = model.predict_proba(test_data[features])[:, 1]

            ndwi_threshold = best_threshold(train_data.label.to_numpy(), train_data.post_mndwi.to_numpy(), [-.1, 0, .1, .2, .3])
            jrc_threshold = best_threshold(train_data.label.to_numpy(), train_data.jrc_occurrence.to_numpy(), [5, 10, 25, 50, 75])
            positive_train = train_data[train_data.label.eq(1)][["latitude", "longitude"]].to_numpy()
            tree = BallTree(np.radians(positive_train), metric="haversine")
            train_distance, _ = tree.query(np.radians(train_data[["latitude", "longitude"]]), k=1)
            # Exclude exact self-matches when selecting a useful OSM-proximity scale by using conservative fixed candidates.
            osm_threshold = best_threshold(train_data.label.to_numpy(), train_distance[:, 0] * EARTH_KM, [.5, 1, 2, 5, 10], greater=False)
            test_distance, _ = tree.query(np.radians(test_data[["latitude", "longitude"]]), k=1)
            variants = {
                "gradient_boosting": (probability, .5),
                "ndwi_threshold": (test_data.post_mndwi.to_numpy(), ndwi_threshold),
                "jrc_occurrence": (test_data.jrc_occurrence.to_numpy(), jrc_threshold),
                "osm_proximity": (-test_distance[:, 0] * EARTH_KM, -osm_threshold),
            }
            for variant, (score, threshold) in variants.items():
                result = metrics(test_data.label.to_numpy(), score, threshold)
                rows.append({"seed":seed, "fold":fold, "variant":variant, "test_n":len(test),
                             "positive_n":int(test_data.label.sum()), "threshold_selected_in_training":threshold,
                             "polygon_iou":"unavailable: centroid references only", **result})
                predictions.append(pd.DataFrame({"sample_id":test_data.sample_id, "state":test_data.state,
                    "spatial_block_50km":test_data.spatial_block_50km, "label":test_data.label,
                    "seed":seed, "fold":fold, "variant":variant, "score":score, "threshold":threshold}))
    runs = pd.DataFrame(rows); runs.to_csv(ROOT / "results/tables/tank_detector_spatial_cv_runs.csv", index=False)
    private = pd.concat(predictions, ignore_index=True); private.to_csv(ROOT / "data/private/tanks/tank_detector_predictions_private.csv", index=False)
    summary = runs.groupby("variant").agg(precision=("precision","mean"), recall=("recall","mean"),
        f1=("f1","mean"), pr_auc=("pr_auc","mean")).reset_index()
    first_seed = private[private.seed.eq(SEEDS[0])]
    summary["positive_n"] = summary.variant.map(
        first_seed.groupby("variant").apply(lambda group: int(group.drop_duplicates("sample_id").label.sum()), include_groups=False)
    )
    summary["test_n"] = summary.variant.map(
        first_seed.groupby("variant").sample_id.nunique()
    )
    summary["prevalence_random_pr_auc"] = summary.positive_n / summary.test_n
    summary["lift_over_random"] = summary.pr_auc / summary.prevalence_random_pr_auc
    rng = np.random.default_rng(20261112)
    for metric in ("precision", "recall", "f1", "pr_auc"):
        intervals = []
        for variant, group in runs.groupby("variant"):
            values = group[metric].to_numpy(); boot = rng.choice(values, (2000, len(values)), replace=True).mean(axis=1)
            intervals.append((variant, np.quantile(boot,.025), np.quantile(boot,.975)))
        ci = pd.DataFrame(intervals, columns=["variant", f"{metric}_ci_low", f"{metric}_ci_high"])
        summary = summary.merge(ci, on="variant")
    summary.to_csv(ROOT / "results/tables/tank_detector_spatial_cv_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
