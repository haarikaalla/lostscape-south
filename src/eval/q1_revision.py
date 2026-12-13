"""Q1 revision audits and task-matched validation experiments.

This module never creates archaeological labels. It audits the existing
provenance-preserving inventory, reruns the megalith benchmark with repeated
spatial folds and block-resampled intervals, and evaluates the water task under
random, buffered and state-holdout geometries. Row-level predictions and exact
coordinates remain private; only aggregate tables are public.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.eval.reality_check_benchmark import ROOT, buffered_train, terrain_features
from src.models.cnn_experiment import _patch_statistics
from src.models.fine_pu_experiment import _pu_bagging

SEEDS = (11, 29, 47, 71, 101)
MODELS = ("logistic_regression", "random_forest", "gradient_boosting", "pu_bagging")
REVISION_SEED = 20261212


def _model(name: str, seed: int):
    if name == "logistic_regression":
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed))
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=1, random_state=seed)
    return HistGradientBoostingClassifier(max_iter=180, l2_regularization=1.0, random_state=seed)


def _predict(name: str, x: np.ndarray, y: np.ndarray, train: np.ndarray, test: np.ndarray, seed: int) -> np.ndarray:
    if name == "pu_bagging":
        return _pu_bagging(x[train], y[train], x[test], 5, seed, 8)
    fitted = _model(name, seed)
    fitted.fit(x[train], y[train])
    return fitted.predict_proba(x[test])[:, 1]


def inventory_audit() -> None:
    data = pd.read_csv(ROOT / "data/private/master_inventory_precise.csv")
    counts = data.groupby(["state", "class", "source"]).size().rename("record_n").reset_index()
    counts.to_csv(ROOT / "results/tables/q1_class_state_source_counts.csv", index=False)

    attempts = []
    definitions = {
        "megalithic_burial": data["class"].eq("megalithic_burial"),
        "prehistoric_megalithic_burial_rockcut": data["class"].isin(["megalithic_burial", "burial_other"]),
        "documented_archaeological_site": pd.Series(True, index=data.index),
    }
    for label, mask in definitions.items():
        state_counts = data[mask].groupby("state").size()
        for state in sorted(data.state.unique()):
            n = int(state_counts.get(state, 0))
            attempts.append({"candidate_class": label, "state": state, "positive_n": n, "reliable_n_ge_20": n >= 20, "target_n_ge_30": n >= 30})
    pd.DataFrame(attempts).to_csv(ROOT / "results/tables/q1_class_selection.csv", index=False)

    # Audit residual near duplicates in the already distance-deduplicated inventory.
    lat0 = np.radians(data.lat.mean())
    xy = np.column_stack([data.lon * 111.32 * np.cos(lat0), data.lat * 110.57])
    dist = cdist(xy, xy)
    np.fill_diagonal(dist, np.inf)
    pairs = []
    for i, j in zip(*np.where(np.triu(dist <= 0.250, 1))):
        a, b = data.iloc[i], data.iloc[j]
        na = re.sub(r"[^a-z0-9]+", " ", str(a["name"]).lower()).strip()
        nb = re.sub(r"[^a-z0-9]+", " ", str(b["name"]).lower()).strip()
        similarity = difflib.SequenceMatcher(None, na, nb).ratio() if na and nb else 0.0
        pairs.append({"state": a.state, "source_a": a.source, "source_b": b.source, "distance_m": dist[i, j] * 1000,
                      "name_similarity": similarity, "same_site_candidate": similarity >= 0.75})
    pair_frame = pd.DataFrame(pairs)
    if pair_frame.empty:
        pair_frame = pd.DataFrame(columns=["state", "source_a", "source_b", "distance_m", "name_similarity", "same_site_candidate"])
    pair_frame.to_csv(ROOT / "results/tables/q1_near_duplicate_audit.csv", index=False)
    removed = pair_frame[pair_frame.same_site_candidate.eq(True)].groupby(["state", "source_b"]).size().rename("candidate_records_to_review").reset_index()
    removed.to_csv(ROOT / "results/tables/q1_deduplication_review_counts.csv", index=False)


def block_bootstrap(group: pd.DataFrame, iterations: int = 1000) -> tuple[float, float]:
    rng = np.random.default_rng(REVISION_SEED)
    blocks = group.block.unique()
    arrays = {block: (part.y.to_numpy(), part.p.to_numpy()) for block, part in group.groupby("block")}
    values = []
    for _ in range(iterations):
        chosen = rng.choice(blocks, len(blocks), replace=True)
        sample_y = np.concatenate([arrays[b][0] for b in chosen])
        sample_p = np.concatenate([arrays[b][1] for b in chosen])
        if np.unique(sample_y).size == 2:
            values.append(average_precision_score(sample_y, sample_p))
    return tuple(np.quantile(values, [0.025, 0.975])) if values else (np.nan, np.nan)


def archaeology_repeated_cv() -> None:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    patches, y = archive["patches"], archive["labels"].astype(int)
    ids, base_blocks = archive["sample_ids"].astype(str), archive["spatial_blocks"].astype(str)
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    coords = manifest[["latitude", "longitude"]].to_numpy()
    x = np.concatenate([_patch_statistics(patches), terrain_features(ids)], axis=1)
    rows = []
    index = np.arange(len(y))
    for repeat in range(10):
        # Greedy repeated block assignment avoids the pathological 1-positive
        # folds produced by off-the-shelf stratified group splitting on 14 very
        # unequal geographic blocks. Blocks remain indivisible.
        rng = np.random.default_rng(REVISION_SEED + repeat)
        block_stats = pd.DataFrame({"block": base_blocks, "y": y}).groupby("block").agg(n=("y", "size"), positives=("y", "sum")).reset_index()
        block_stats["jitter"] = rng.random(len(block_stats))
        block_stats = block_stats.sort_values(["positives", "n", "jitter"], ascending=[False, False, True])
        fold_blocks = [[], [], []]; fold_pos = np.zeros(3); fold_n = np.zeros(3)
        for row in block_stats.itertuples(index=False):
            score = fold_pos / max(block_stats.positives.sum(), 1) + fold_n / max(block_stats.n.sum(), 1)
            candidates = np.flatnonzero(score == score.min())
            target = int(rng.choice(candidates))
            fold_blocks[target].append(row.block); fold_pos[target] += row.positives; fold_n[target] += row.n
        for fold, held_blocks in enumerate(fold_blocks):
            test = index[np.isin(base_blocks, held_blocks)]
            train = index[~np.isin(base_blocks, held_blocks)]
            kept = buffered_train(train, test, coords, 25.0)
            if y[kept].sum() < 2 or (y[kept] == 0).sum() < 2 or y[test].sum() < 1:
                continue
            for model in MODELS:
                p = _predict(model, x, y, kept, test, SEEDS[repeat % len(SEEDS)])
                rows.append(pd.DataFrame({"repeat": repeat, "fold": fold, "block": base_blocks[test], "model": model,
                    "sample_id": ids[test], "y": y[test], "p": p, "train_n": len(kept), "test_n": len(test)}))
            pos = kept[y[kept] == 1]
            p = -cdist(coords[test], coords[pos]).min(axis=1)
            rows.append(pd.DataFrame({"repeat": repeat, "fold": fold, "block": base_blocks[test], "model": "nearest_training_positive",
                "sample_id": ids[test], "y": y[test], "p": p, "train_n": len(kept), "test_n": len(test)}))
    pred = pd.concat(rows, ignore_index=True)
    pred.to_csv(ROOT / "data/private/q1_repeated_spatial_predictions_private.csv", index=False)
    summaries = []
    fold_rows = []
    for (model, repeat), run in pred.groupby(["model", "repeat"]):
        pooled = average_precision_score(run.y, run.p)
        fold_scores = [average_precision_score(f.y, f.p) for _, f in run.groupby("fold") if f.y.nunique() == 2]
        low, high = block_bootstrap(run)
        prevalence = run.y.mean()
        summaries.append({"model": model, "repeat": repeat, "pooled_pr_auc": pooled, "mean_fold_pr_auc": np.mean(fold_scores),
                          "prevalence": prevalence, "lift_over_prevalence": pooled / prevalence,
                          "block_bootstrap_ci_low": low, "block_bootstrap_ci_high": high,
                          "test_positive_n": int(run.y.sum()), "reliable_n_ge_20": int(run.y.sum()) >= 20})
        for fold, f in run.groupby("fold"):
            fold_rows.append({"model": model, "repeat": repeat, "fold": fold, "test_n": len(f), "test_positive_n": int(f.y.sum()),
                              "prevalence": f.y.mean(), "pr_auc": average_precision_score(f.y, f.p) if f.y.nunique() == 2 else np.nan})
    summary = pd.DataFrame(summaries)
    summary.to_csv(ROOT / "results/tables/q1_archaeology_repeated_spatial_cv.csv", index=False)
    pd.DataFrame(fold_rows).to_csv(ROOT / "results/tables/q1_archaeology_fold_sizes.csv", index=False)
    paired = summary.pivot(index="repeat", columns="model", values="pooled_pr_auc")
    tests = []
    for model in MODELS:
        difference = paired[model] - paired["nearest_training_positive"]
        tests.append({"model": model, "comparison": "nearest_training_positive", "repeat_n": len(difference),
                      "median_paired_difference": difference.median(), "wilcoxon_statistic": np.nan,
                      "wilcoxon_two_sided_p": np.nan,
                      "inference_note": "not estimated: runs share an effectively unique feasible geographic partition"})
    pd.DataFrame(tests).to_csv(ROOT / "results/tables/q1_archaeology_paired_tests.csv", index=False)


def water_geometry() -> None:
    data = pd.read_csv(ROOT / "data/private/tanks/tank_features_30m.csv")
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    data = data.merge(manifest[["sample_id", "latitude", "longitude"]], on="sample_id", validate="one_to_one")
    exclude = {"label", "sample_id", "state", "reference_source", "spatial_block_50km", "latitude", "longitude", "system:index", ".geo"}
    features = [c for c in data.select_dtypes(include=np.number) if c not in exclude]
    data[features] = data[features].replace([-9999, np.inf, -np.inf], np.nan)
    data[features] = SimpleImputer().fit_transform(data[features])
    y = data.label.to_numpy(int); coords = data[["latitude", "longitude"]].to_numpy(); index = np.arange(len(data))
    rows = []
    for seed in SEEDS:
        tr, te = train_test_split(index, test_size=.25, stratify=y, random_state=seed)
        designs = [("random", "random", 0, tr, te)]
        for fold, (tr, te) in enumerate(GroupKFold(5).split(index, y, data.spatial_block_50km)):
            designs.append(("spatial_block", f"fold_{fold}", fold, tr, te))
            designs.append(("buffered_25km", f"fold_{fold}", fold, buffered_train(tr, te, coords, 25), te))
        for state in sorted(data.state.unique()):
            designs.append(("leave_one_state_out", state, 0, index[data.state.ne(state)], index[data.state.eq(state)]))
        for design, held, fold, train, test in designs:
            if y[train].sum() < 2 or (y[train] == 0).sum() < 2: continue
            fitted = HistGradientBoostingClassifier(max_iter=200, l2_regularization=1, random_state=seed).fit(data.iloc[train][features], y[train])
            p = fitted.predict_proba(data.iloc[test][features])[:, 1]
            rows.append(pd.DataFrame({"design": design, "held_out": held, "fold": fold, "seed": seed,
                "sample_id": data.iloc[test].sample_id, "state": data.iloc[test].state, "block": data.iloc[test].spatial_block_50km,
                "reference_source": data.iloc[test].reference_source, "y": y[test], "p": p}))
    pred = pd.concat(rows, ignore_index=True)
    pred.to_csv(ROOT / "data/private/q1_water_geometry_predictions_private.csv", index=False)
    out = []
    for keys, group in pred.groupby(["design", "held_out", "seed"]):
        design, held, seed = keys
        low, high = block_bootstrap(group)
        prevalence = group.y.mean(); ap = average_precision_score(group.y, group.p)
        out.append({"design": design, "held_out": held, "seed": seed, "test_n": len(group), "test_positive_n": int(group.y.sum()),
                    "prevalence": prevalence, "pooled_pr_auc": ap, "lift_over_prevalence": ap / prevalence,
                    "block_bootstrap_ci_low": low, "block_bootstrap_ci_high": high,
                    "reliable_n_ge_20": int(group.y.sum()) >= 20})
    pd.DataFrame(out).to_csv(ROOT / "results/tables/q1_water_validation_geometry.csv", index=False)
    # Documentary positives are an independent-source stress test, not a full PR-AUC dataset.
    independent = pred[(pred.design.eq("buffered_25km")) & pred.reference_source.isin(["ASI-Bhuvan-WLM2018", "Wikidata"])]
    independent.groupby("seed").agg(independent_positive_n=("y", "sum"), median_score=("p", "median"), min_score=("p", "min"), max_score=("p", "max")).reset_index().to_csv(
        ROOT / "results/tables/q1_water_independent_source_stress_test.csv", index=False)


def main() -> None:
    inventory_audit()
    archaeology_repeated_cv()
    water_geometry()
    metadata = {"generated_at": "2026-12-12", "revision_seed": REVISION_SEED, "seeds": list(SEEDS),
                "notes": "No labels duplicated, oversampled, synthesized or reweighted. Exact coordinates and row predictions remain private."}
    (ROOT / "results/tables/q1_revision_run_metadata.json").write_text(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
