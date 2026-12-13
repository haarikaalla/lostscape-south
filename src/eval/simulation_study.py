"""Seeded spatial simulation and mechanism baselines for the reality-check paper.

Gaussian random-field predictors drive a known presence surface. A separate
road-access process controls recording probability. Only aggregate diagnostics
are saved; real coordinates and row-level predictions remain private.
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist
from scipy.special import expit
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.eval.reality_check_benchmark import ROOT, buffered_train

MODELS = ("logistic_regression", "random_forest", "gradient_boosting", "pu_bagging")
MECHANISMS = ("coordinates_only", "nearest_training_positive")


def configure_log(path: Path) -> logging.Logger:
    path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(path, mode="w"), logging.StreamHandler()],
    )
    return logging.getLogger("simulation")


def random_field(rng: np.random.Generator, side: int, range_km: float, cell_km: float) -> np.ndarray:
    sigma_cells = max(range_km / (2.8 * cell_km), 0.35)
    value = gaussian_filter(rng.normal(size=(side, side)), sigma=sigma_cells, mode="reflect")
    return ((value - value.mean()) / max(value.std(), 1e-9)).ravel()


def make_landscape(cfg: dict, range_km: float, bias_strength: float, positives: int, seed: int):
    rng = np.random.default_rng(seed)
    side, cell_km = int(cfg["grid_cells_per_side"]), float(cfg["cell_size_km"])
    gx, gy = np.meshgrid(np.arange(side) * cell_km, np.arange(side) * cell_km)
    coordinates = np.column_stack([gx.ravel(), gy.ravel()])
    n_features = 3 + seed % 3
    x = np.column_stack([random_field(rng, side, range_km, cell_km) for _ in range(n_features)])
    beta = np.array([1.25, -0.95, 0.70, 0.0, 0.0])[:n_features]
    truth = expit(-1.0 + x @ beta + 0.35 * x[:, 0] * x[:, 1])

    # Roads are independent of feature fields and influence recording, not truth.
    road_x = rng.choice(np.arange(4, side - 4), size=3, replace=False) * cell_km
    road_y = rng.choice(np.arange(4, side - 4), size=2, replace=False) * cell_km
    road_distance = np.minimum(
        np.min(np.abs(coordinates[:, 0, None] - road_x[None, :]), axis=1),
        np.min(np.abs(coordinates[:, 1, None] - road_y[None, :]), axis=1),
    )
    road_z = (road_distance - road_distance.mean()) / max(road_distance.std(), 1e-9)
    recording = expit(1.5 - bias_strength * road_z)
    weight = truth * recording + 1e-12
    positive_idx = rng.choice(len(weight), size=positives, replace=False, p=weight / weight.sum())
    available = np.setdiff1d(np.arange(len(weight)), positive_idx)
    controls = rng.choice(available, size=positives * int(cfg["control_ratio"]), replace=False)
    sample = np.concatenate([positive_idx, controls])
    y = np.concatenate([np.ones(positives, dtype=int), np.zeros(len(controls), dtype=int)])
    order = rng.permutation(len(sample))
    return x[sample][order], y[order], coordinates[sample][order], n_features


def split_indices(y: np.ndarray, coords: np.ndarray, cfg: dict, seed: int):
    idx = np.arange(len(y))
    train, test = train_test_split(idx, test_size=float(cfg["test_fraction"]), stratify=y, random_state=seed)
    yield "random", train, test
    block = float(cfg["block_size_km"])
    nx = int(np.ceil((coords[:, 0].max() + 1) / block))
    groups = (coords[:, 0] // block).astype(int) + nx * (coords[:, 1] // block).astype(int)
    train, test = next(GroupShuffleSplit(n_splits=1, test_size=float(cfg["test_fraction"]), random_state=seed).split(idx, y, groups))
    yield "spatial_blocks", train, test
    kept = train[cdist(coords[train], coords[test]).min(axis=1) > float(cfg["buffer_km"])]
    yield "blocks_plus_buffer", kept, test


def fit_predict(name: str, x: np.ndarray, y: np.ndarray, train: np.ndarray, test: np.ndarray, seed: int, cfg: dict):
    if name == "logistic_regression":
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed))
    elif name == "random_forest":
        model = RandomForestClassifier(
            n_estimators=int(cfg["random_forest_trees"]), min_samples_leaf=3,
            class_weight="balanced_subsample", n_jobs=1, random_state=seed,
        )
    elif name == "gradient_boosting":
        model = HistGradientBoostingClassifier(max_iter=80, l2_regularization=1.0, random_state=seed)
    else:
        rng, pos, unl, predictions = np.random.default_rng(seed), train[y[train] == 1], train[y[train] == 0], []
        for bag in range(int(cfg["pu_bags"])):
            chosen = rng.choice(unl, size=min(len(unl), len(pos)), replace=len(unl) < len(pos))
            bag_train = np.concatenate([pos, chosen])
            bag_model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed + bag))
            bag_model.fit(x[bag_train], y[bag_train])
            predictions.append(bag_model.predict_proba(x[test])[:, 1])
        return np.mean(predictions, axis=0)
    model.fit(x[train], y[train])
    return model.predict_proba(x[test])[:, 1]


def mechanism_score(name: str, coords: np.ndarray, y: np.ndarray, train: np.ndarray, test: np.ndarray, seed: int):
    if name == "coordinates_only":
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed))
        model.fit(coords[train], y[train])
        return model.predict_proba(coords[test])[:, 1]
    return -cdist(coords[test], coords[train[y[train] == 1]]).min(axis=1)


def nearest_distances(coords: np.ndarray, y: np.ndarray, train: np.ndarray, test: np.ndarray):
    return (
        float(np.median(cdist(coords[test], coords[train]).min(axis=1))),
        float(np.median(cdist(coords[test], coords[train[y[train] == 1]]).min(axis=1))),
    )


def score_rows(x, y, coords, train, test, design, seed, metadata, cfg):
    near_all, near_pos = nearest_distances(coords, y, train, test)
    rows = []
    for model in MODELS + MECHANISMS:
        p = fit_predict(model, x, y, train, test, seed, cfg) if model in MODELS else mechanism_score(model, coords, y, train, test, seed)
        prevalence = float(y[test].mean())
        ap = float(average_precision_score(y[test], p))
        rows.append({**metadata, "design": design, "model": model, "test_n": len(test),
                     "test_positive_n": int(y[test].sum()), "prevalence": prevalence,
                     "pr_auc": ap, "lift": ap / prevalence,
                     "median_nearest_train_km": near_all,
                     "median_nearest_train_positive_km": near_pos})
    return rows


def run_simulation(cfg: dict, logger: logging.Logger) -> pd.DataFrame:
    rows, setting, base_seed = [], 0, int(cfg["master_seed"])
    for range_km in cfg["autocorrelation_ranges_km"]:
        for bias_name, bias_strength in cfg["bias_strengths"].items():
            for positives in cfg["positive_counts"]:
                for replicate in range(int(cfg["replicates_per_setting"])):
                    seed = base_seed + setting * 1000 + replicate
                    x, y, coords, n_features = make_landscape(cfg, float(range_km), float(bias_strength), int(positives), seed)
                    meta = {"setting": setting, "replicate": replicate, "seed": seed, "range_km": float(range_km),
                            "block_km": float(cfg["block_size_km"]), "range_block_ratio": float(range_km) / float(cfg["block_size_km"]),
                            "bias": bias_name, "bias_strength": float(bias_strength), "positive_n": int(positives), "feature_n": n_features}
                    for design, train, test in split_indices(y, coords, cfg, seed):
                        if len(train) < 20 or y[train].sum() < 3 or (y[train] == 0).sum() < 3:
                            logger.warning("skipped seed=%s design=%s after buffer", seed, design)
                            continue
                        rows.extend(score_rows(x, y, coords, train, test, design, seed, meta, cfg))
                    if replicate % 10 == 0:
                        logger.info("setting=%s range=%s bias=%s positives=%s replicate=%s", setting, range_km, bias_name, positives, replicate)
                setting += 1
    return pd.DataFrame(rows)


def real_mechanism_baselines(logger: logging.Logger) -> pd.DataFrame:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    y, ids, blocks = archive["labels"].astype(int), archive["sample_ids"].astype(str), archive["spatial_blocks"].astype(str)
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    latlon = manifest[["latitude", "longitude"]].to_numpy()
    lat0 = np.radians(latlon[:, 0].mean())
    coords = np.column_stack([latlon[:, 1] * 111.32 * np.cos(lat0), latlon[:, 0] * 110.57])
    rows, idx = [], np.arange(len(y))
    for seed in (11, 29, 47, 71, 101):
        train, test = train_test_split(idx, test_size=0.25, stratify=y, random_state=seed)
        splits = [("random", 0, train, test)]
        for fold, (train, test) in enumerate(GroupKFold(n_splits=3).split(idx, y, blocks)):
            splits.extend([("spatial_blocks", fold, train, test), ("blocks_plus_buffer", fold, buffered_train(train, test, latlon, 25.0), test)])
        for design, fold, train, test in splits:
            near_all, near_pos = nearest_distances(coords, y, train, test)
            for model in MECHANISMS:
                p = mechanism_score(model, coords, y, train, test, seed)
                prevalence, ap = float(y[test].mean()), float(average_precision_score(y[test], p))
                rows.append({"seed": seed, "fold": fold, "design": design, "model": model, "test_n": len(test),
                             "test_positive_n": int(y[test].sum()), "prevalence": prevalence, "pr_auc": ap, "lift": ap / prevalence,
                             "median_nearest_train_km": near_all, "median_nearest_train_positive_km": near_pos})
    logger.info("real mechanism baselines complete; only aggregates saved")
    return pd.DataFrame(rows)


def audit_existing():
    summary = pd.read_csv(ROOT / "results/tables/reality_check_model_summary.csv")
    sweep = pd.read_csv(ROOT / "results/tables/paper_buffer_sweep_runs.csv")
    pooled = float(summary[(summary.design == "spatial_block_25km_buffer") & (summary.model == "logistic_regression")].iloc[0].pr_auc)
    fold_mean = float(sweep[sweep.buffer_km == 25].pr_auc.mean())
    audit = pd.DataFrame([
        {"quantity": "Table 1 buffered logistic PR-AUC", "value": pooled, "aggregation": "pool three held-out folds within each seed, compute PR-AUC, then average seeds"},
        {"quantity": "25-km sweep logistic PR-AUC", "value": fold_mean, "aggregation": "unweighted mean of 15 fold-by-seed PR-AUC values"},
        {"quantity": "difference", "value": pooled - fold_mean, "aggregation": "expected from nonlinear PR-AUC and unequal fold prevalence; not different predictions"},
    ])
    fold = sweep[sweep.buffer_km == 25].groupby("fold").agg(test_n=("test_n", "first"), test_positive_n=("test_positive_n", "first"), prevalence=("prevalence", "first"), fold_pr_auc=("pr_auc", "mean")).reset_index()
    return audit, fold


def flatten_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame.columns = ["_".join([str(x) for x in c if str(x)]) if isinstance(c, tuple) else c for c in frame.columns]
    return frame


def save_figure(fig: plt.Figure, path: Path):
    for ext in ("png", "pdf", "svg"):
        fig.savefig(path.with_suffix(f".{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def summarize_and_plot(sim: pd.DataFrame, real: pd.DataFrame):
    tables, figures = ROOT / "results/tables", ROOT / "results/figures"
    keys = ["setting", "replicate", "seed", "range_km", "range_block_ratio", "bias", "bias_strength", "positive_n", "model"]
    wide = flatten_columns(sim.pivot_table(index=keys, columns="design", values=["pr_auc", "lift", "median_nearest_train_km", "median_nearest_train_positive_km"]).reset_index())
    wide["inflation"] = wide.pr_auc_random - wide.pr_auc_blocks_plus_buffer
    wide["buffer_gain"] = wide.pr_auc_spatial_blocks - wide.pr_auc_blocks_plus_buffer
    wide["distance_increase_km"] = wide.median_nearest_train_km_blocks_plus_buffer - wide.median_nearest_train_km_random
    wide.to_csv(tables / "simulation_inflation_runs.csv", index=False)
    summary = wide.groupby(["range_km", "range_block_ratio", "bias", "bias_strength", "positive_n", "model"]).agg(
        replicate_n=("replicate", "count"), inflation_mean=("inflation", "mean"), inflation_sd=("inflation", "std"),
        buffered_pr_auc_mean=("pr_auc_blocks_plus_buffer", "mean"), buffered_lift_mean=("lift_blocks_plus_buffer", "mean"),
        distance_increase_km=("distance_increase_km", "mean")).reset_index()
    margin = 1.96 * summary.inflation_sd / np.sqrt(summary.replicate_n)
    summary["inflation_ci_low"], summary["inflation_ci_high"] = summary.inflation_mean - margin, summary.inflation_mean + margin
    summary.to_csv(tables / "simulation_summary.csv", index=False)

    regressions = []
    for model in MODELS:
        part = wide[wide.model == model]
        z = np.column_stack([part.range_block_ratio, part.bias_strength])
        fitted = LinearRegression().fit(z, part.inflation)
        regressions.append({"model": model, "intercept": fitted.intercept_, "range_block_coefficient": fitted.coef_[0],
                            "bias_strength_coefficient": fitted.coef_[1], "r_squared": fitted.score(z, part.inflation), "n": len(part)})
    pd.DataFrame(regressions).to_csv(tables / "simulation_inflation_regression.csv", index=False)
    correlations = [{"dataset": "synthetic", "model": model, "n": len(part), "pearson_r": part[["inflation", "distance_increase_km"]].corr().iloc[0, 1]}
                    for model, part in wide.groupby("model")]
    pd.DataFrame(correlations).to_csv(tables / "inflation_distance_relationship.csv", index=False)

    real_inflation = pd.read_csv(tables / "split_inflation.csv").set_index("model")
    comparison = []
    for model in MODELS:
        values = wide.loc[wide.model == model, "inflation"]
        observed = float(real_inflation.loc[model, "random_minus_buffered_spatial"])
        low, high = values.quantile([0.025, 0.975])
        comparison.append({
            "model": model,
            "synthetic_mean_inflation": values.mean(),
            "synthetic_2_5_percentile": low,
            "synthetic_97_5_percentile": high,
            "real_inflation": observed,
            "real_within_simulated_95_percent_range": bool(low <= observed <= high),
        })
    pd.DataFrame(comparison).to_csv(tables / "simulation_real_overlay.csv", index=False)

    real_summary = real.groupby(["model", "design"]).agg(
        run_n=("pr_auc", "count"), pr_auc_mean=("pr_auc", "mean"), pr_auc_sd=("pr_auc", "std"),
        prevalence_mean=("prevalence", "mean"), lift_mean=("lift", "mean"),
        median_nearest_train_km_mean=("median_nearest_train_km", "mean"),
        median_nearest_train_positive_km_mean=("median_nearest_train_positive_km", "mean"),
    ).reset_index()
    real_summary.to_csv(tables / "real_mechanism_summary.csv", index=False)
    real_low, real_high = 87.5 / 225.0, 212.5 / 225.0
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True, sharey=True, layout="constrained")
    for ax, model in zip(axes.ravel(), MODELS):
        part = summary[summary.model == model].groupby(["bias", "range_block_ratio"]).inflation_mean.mean().unstack("range_block_ratio").reindex(["none", "low", "high"])
        im = ax.imshow(part.values, aspect="auto", origin="lower", cmap="coolwarm", vmin=-.15, vmax=.65,
                       extent=[part.columns.min()-.15, part.columns.max()+.15, -.5, 2.5])
        ax.axvspan(real_low, real_high, facecolor="none", edgecolor="black", hatch="///", linewidth=.8)
        rv = real_inflation.loc[model, "random_minus_buffered_spatial"]
        ax.set_title(f"{model.replace('_',' ')}\nreal inflation={rv:.3f}")
        ax.set_yticks([0, 1, 2], ["none", "low", "high"]); ax.set_xlabel("range / block size")
    axes[0, 0].set_ylabel("recording bias"); axes[1, 0].set_ylabel("recording bias")
    fig.colorbar(im, ax=axes.ravel().tolist(), label="mean PR-AUC inflation", shrink=.78, pad=.02)
    fig.suptitle("Synthetic split inflation\nHatched band: real feature-range / 225-km block")
    save_figure(fig, figures / "simulation_inflation_heatmap")

    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True, sharey=True)
    for ax, model in zip(axes.ravel(), MODELS):
        part = summary[summary.model == model].groupby("positive_n").agg(mean=("inflation_mean", "mean"), sd=("inflation_mean", "std")).reset_index()
        ax.errorbar(part.positive_n, part["mean"], yerr=part.sd, marker="o", capsize=3, label="synthetic")
        ax.scatter([174], [real_inflation.loc[model, "random_minus_buffered_spatial"]], marker="*", s=140, color="#b22222", label="real")
        ax.axhline(0, color="black", linewidth=.7); ax.set_title(model.replace("_", " "))
        ax.set_xlabel("recorded positives"); ax.set_ylabel("PR-AUC inflation")
    axes[0, 0].legend(fontsize=8); fig.tight_layout()
    save_figure(fig, figures / "simulation_inflation_by_positive_n")

    fig, axes = plt.subplots(2, 3, figsize=(12, 7), sharex=True, sharey=True)
    for ax, model in zip(axes.ravel(), MODELS + MECHANISMS):
        part = wide[wide.model == model]
        ax.hexbin(part.distance_increase_km, part.inflation, gridsize=28, mincnt=1, cmap="viridis")
        fit = LinearRegression().fit(part[["distance_increase_km"]], part.inflation)
        xx = np.linspace(part.distance_increase_km.min(), part.distance_increase_km.max(), 100)
        prediction_frame = pd.DataFrame({"distance_increase_km": xx})
        ax.plot(xx, fit.predict(prediction_frame), color="#b22222", linewidth=1.4)
        r = part[["inflation", "distance_increase_km"]].corr().iloc[0, 1]
        ax.set_title(f"{model.replace('_',' ')}\nr={r:.03f}")
        ax.axhline(0, color="black", linewidth=.6)
        ax.set_xlabel("increase in median separation (km)")
        ax.set_ylabel("PR-AUC inflation")
    fig.suptitle("Synthetic inflation did not track train-test separation")
    fig.tight_layout()
    save_figure(fig, figures / "simulation_inflation_vs_distance")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/simulation_study.yaml")
    parser.add_argument("--reuse", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load((ROOT / args.config).read_text())
    logger = configure_log(ROOT / "results/logs/simulation_study.log")
    (ROOT / "results/configs").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/configs/simulation_study_resolved.json").write_text(json.dumps(cfg, indent=2) + "\n")
    audit, folds = audit_existing()
    audit.to_csv(ROOT / "results/tables/paper_number_audit.csv", index=False)
    folds.to_csv(ROOT / "results/tables/paper_number_audit_fold_detail.csv", index=False)
    raw_path = ROOT / "results/tables/simulation_raw_runs.csv"
    sim = pd.read_csv(raw_path) if args.reuse and raw_path.exists() else run_simulation(cfg, logger)
    if not (args.reuse and raw_path.exists()):
        sim.to_csv(raw_path, index=False)
    real = real_mechanism_baselines(logger)
    real.to_csv(ROOT / "results/tables/real_mechanism_baselines.csv", index=False)
    summarize_and_plot(sim, real)
    logger.info("resolved_config=%s", json.dumps(cfg, sort_keys=True))
    logger.info("settings=%s replicates=%s rows=%s failed_rows=%s",
                sim.setting.nunique(), sim[["setting", "replicate"]].drop_duplicates().shape[0],
                len(sim), int(sim.isna().any(axis=1).sum()))
    logger.info("complete rows=%s", len(sim))


if __name__ == "__main__":
    main()
