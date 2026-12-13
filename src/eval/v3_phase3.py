"""V3 Phase 3: preregistered matched archaeology--water contrast."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.eval.reality_check_benchmark import ROOT, buffered_train, terrain_features
from src.models.cnn_experiment import _patch_statistics

OUT = ROOT / "results/tables_v3"
PRIVATE = ROOT / "data/private/v3"
DRAW_SEEDS = range(20261212, 20261312)
MODEL_SEEDS = (11, 29, 47, 71, 101)


def archaeology() -> tuple[pd.DataFrame, np.ndarray]:
    z = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    ids = z["sample_ids"].astype(str)
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    frame = pd.DataFrame({"sample_id": ids, "y": z["labels"].astype(int),
                          "latitude": manifest.latitude.to_numpy(), "longitude": manifest.longitude.to_numpy(),
                          "state": z["states"].astype(str)})
    x = np.concatenate([_patch_statistics(z["patches"]), terrain_features(ids)], axis=1)
    return frame, x


def water() -> tuple[pd.DataFrame, np.ndarray]:
    data = pd.read_csv(ROOT / "data/private/tanks/tank_features_30m.csv")
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    data = data.merge(manifest[["sample_id", "latitude", "longitude"]], on="sample_id", validate="one_to_one")
    exclude = {"label", "sample_id", "state", "reference_source", "spatial_block_50km", "latitude", "longitude", "system:index", ".geo"}
    features = [c for c in data.select_dtypes(include=np.number) if c not in exclude]
    x = SimpleImputer().fit_transform(data[features].replace([-9999, np.inf, -np.inf], np.nan))
    return data.rename(columns={"label": "y"}), x


def choose(frame: pd.DataFrame, seed: int, ratio: int, task: str) -> np.ndarray:
    rng = np.random.default_rng(seed)
    pos = np.flatnonzero(frame.y.to_numpy() == 1)
    neg = np.flatnonzero(frame.y.to_numpy() == 0)
    selected_pos = pos if task == "archaeology" else rng.choice(pos, 174, replace=False)
    selected_neg = rng.choice(neg, ratio * 174, replace=False)
    return np.r_[selected_pos, selected_neg]


def model_score(model: str, x: np.ndarray, y: np.ndarray, tr: np.ndarray, te: np.ndarray, seed: int) -> np.ndarray:
    if model == "logistic_regression":
        fitted = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1500, class_weight="balanced", random_state=seed))
    else:
        fitted = HistGradientBoostingClassifier(max_iter=50, l2_regularization=1, random_state=seed)
    fitted.fit(x[tr], y[tr])
    return fitted.predict_proba(x[te])[:, 1]


def block_ids(coords: np.ndarray, size_km: int) -> np.ndarray:
    lat0 = np.radians(coords[:, 0].mean())
    xx = coords[:, 1] * 111.32 * np.cos(lat0)
    yy = coords[:, 0] * 110.57
    return np.array([f"{int(np.floor(a/size_km))}_{int(np.floor(b/size_km))}" for a, b in zip(xx, yy)])


def run_task(task: str, frame: pd.DataFrame, x: np.ndarray) -> list[pd.DataFrame]:
    outputs: list[pd.DataFrame] = []
    for draw, sample_seed in enumerate(DRAW_SEEDS):
        for ratio in (3, 1):
            picked = choose(frame, sample_seed, ratio, task)
            sub = frame.iloc[picked].reset_index(drop=True); xx = x[picked]
            y = sub.y.to_numpy(int); coords = sub[["latitude", "longitude"]].to_numpy(); local = np.arange(len(sub))
            for size in (50, 225):
                blocks = block_ids(coords, size)
                rng = np.random.default_rng(sample_seed + size); unique = np.unique(blocks); rng.shuffle(unique)
                mapping = {block: i % 3 for i, block in enumerate(unique)}
                designs = []
                tr, te = train_test_split(local, test_size=.25, stratify=y, random_state=sample_seed)
                designs.append(("random", 0, tr, te))
                for fold in range(3):
                    te = local[np.array([mapping[b] == fold for b in blocks])]
                    tr = local[np.array([mapping[b] != fold for b in blocks])]
                    designs.append(("buffered", fold, buffered_train(tr, te, coords, 25), te))
                for design, fold, tr, te in designs:
                    if len(te) == 0 or y[te].sum() == 0 or y[tr].sum() < 2 or (y[tr] == 0).sum() < 2:
                        continue
                    for model in ("logistic_regression", "gradient_boosting"):
                        p = model_score(model, xx, y, tr, te, MODEL_SEEDS[draw % 5])
                        outputs.append(pd.DataFrame({"task": task, "draw": draw, "ratio": f"1:{ratio}", "block_km": size,
                            "design": design, "fold": fold, "model": model, "sample_id": sub.iloc[te].sample_id.to_numpy(),
                            "block": blocks[te], "y": y[te], "p": p}))
    return outputs


def summarize(pred: pd.DataFrame) -> None:
    rows = []
    for keys, group in pred.groupby(["task", "draw", "ratio", "block_km", "design", "model"]):
        if group.y.nunique() < 2:
            continue
        fold_ap = [average_precision_score(part.y, part.p) for _, part in group.groupby("fold") if part.y.nunique() == 2]
        ap = average_precision_score(group.y, group.p); prev = group.y.mean(); positives = int(group.y.sum())
        rows.append({"task": keys[0], "draw": keys[1], "ratio": keys[2], "block_km": keys[3], "design": keys[4],
                     "model": keys[5], "pooled_pr_auc": ap, "mean_fold_pr_auc": np.mean(fold_ap), "prevalence": prev,
                     "lift": ap / prev, "test_n": len(group), "test_positive_n": positives,
                     "valid_ge_20_each_fold": all(int(part.y.sum()) >= 20 for _, part in group.groupby("fold"))})
    runs = pd.DataFrame(rows); runs.to_csv(OUT / "phase3_matched_contrast_runs.csv", index=False)
    summary = runs.groupby(["task", "ratio", "block_km", "design", "model"]).agg(
        draws=("draw", "nunique"), pooled_pr_auc_mean=("pooled_pr_auc", "mean"), pooled_pr_auc_sd=("pooled_pr_auc", "std"),
        lift_mean=("lift", "mean"), prevalence_mean=("prevalence", "mean"),
        valid_draw_fraction=("valid_ge_20_each_fold", "mean")).reset_index()
    valid = runs[runs.valid_ge_20_each_fold].groupby(["task", "ratio", "block_km", "design", "model"]).agg(
        valid_draw_n=("draw", "nunique"), valid_pooled_pr_auc_mean=("pooled_pr_auc", "mean"),
        valid_pooled_pr_auc_sd=("pooled_pr_auc", "std"), valid_lift_mean=("lift", "mean")).reset_index()
    summary = summary.merge(valid, how="left", on=["task", "ratio", "block_km", "design", "model"])
    summary.to_csv(OUT / "phase3_matched_contrast_summary.csv", index=False)


def main() -> None:
    frames = {"archaeology": archaeology(), "water": water()}; pieces = []
    for task, (frame, x) in frames.items(): pieces.extend(run_task(task, frame, x))
    pred = pd.concat(pieces, ignore_index=True); pred.to_csv(PRIVATE / "phase3_predictions.csv", index=False); summarize(pred)
    blocked = pd.DataFrame([{"task": "fort_town_ruins", "status": "BLOCKED",
        "reason": "No approved matched 10 m patch archive meeting the preregistered per-state/design positive threshold."}])
    blocked.to_csv(OUT / "phase3_blocked_tasks.csv", index=False)
    (OUT / "phase3_metadata.json").write_text(json.dumps({"draws": 100, "positive_n": 174, "ratios": ["1:3", "1:1"],
        "block_km": [50, 225], "buffer_km": 25, "models": ["logistic_regression", "gradient_boosting"]}, indent=2))


if __name__ == "__main__":
    main()
