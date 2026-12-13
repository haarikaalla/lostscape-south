"""Early-stopped PyTorch CNN on the real private 10 m patch archive.

The experiment is deliberately limited to the narrow Tamil Nadu benchmark,
where enough positives exist for three spatial folds. Learning rate, stopping
epoch and checkpoint are selected using a held-in spatial validation block;
the outer test fold is never used for model selection.
"""
from __future__ import annotations

import copy
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from src.models.cnn_experiment import SmallCNN
from src.models.fine_pu_experiment import _validation_block

ROOT = Path(__file__).resolve().parents[2]
SEEDS = (11, 29, 47, 71, 101)
LEARNING_RATES = (3e-4, 1e-3)
MAX_EPOCHS = 12
PATIENCE = 3
BATCH_SIZE = 64


def seed_all(seed: int) -> None:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


def normalize_from_fit(fit: np.ndarray, *others: np.ndarray) -> tuple[np.ndarray, ...]:
    mean = fit.mean(axis=(0, 2, 3), keepdims=True)
    std = fit.std(axis=(0, 2, 3), keepdims=True)
    std = np.where(std < 1e-6, 1.0, std)
    return tuple(((array - mean) / std).astype(np.float32) for array in (fit, *others))


def augment(batch: torch.Tensor, generator: torch.Generator) -> torch.Tensor:
    result = batch.clone()
    horizontal = torch.rand(len(result), generator=generator) < 0.5
    vertical = torch.rand(len(result), generator=generator) < 0.5
    result[horizontal] = torch.flip(result[horizontal], dims=(3,))
    result[vertical] = torch.flip(result[vertical], dims=(2,))
    return result


def train_candidate(
    fit_x: np.ndarray,
    fit_y: np.ndarray,
    val_x: np.ndarray,
    val_y: np.ndarray,
    learning_rate: float,
    seed: int,
) -> tuple[SmallCNN, int, float, list[dict[str, float]]]:
    seed_all(seed)
    model = SmallCNN(fit_x.shape[1])
    positive = max(float(fit_y.sum()), 1.0); negative = max(float(len(fit_y) - positive), 1.0)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(negative / positive))
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
    loader_generator = torch.Generator().manual_seed(seed)
    augmentation_generator = torch.Generator().manual_seed(seed + 1000)
    loader = DataLoader(TensorDataset(torch.from_numpy(fit_x), torch.from_numpy(fit_y.astype(np.float32))),
                        batch_size=BATCH_SIZE, shuffle=True, generator=loader_generator)
    val_tensor = torch.from_numpy(val_x)
    best_score = -np.inf; best_epoch = 0; best_state = copy.deepcopy(model.state_dict()); stale = 0; history = []
    for epoch in range(1, MAX_EPOCHS + 1):
        model.train(); losses = []
        for x_batch, y_batch in loader:
            x_batch = augment(x_batch, augmentation_generator)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(x_batch), y_batch); loss.backward(); optimizer.step(); losses.append(float(loss.detach()))
        model.eval()
        with torch.no_grad(): probability = torch.sigmoid(model(val_tensor)).numpy()
        score = float(average_precision_score(val_y, probability)) if np.unique(val_y).size == 2 else float("nan")
        history.append({"epoch": epoch, "train_loss": float(np.mean(losses)), "validation_pr_auc": score})
        if np.isfinite(score) and score > best_score + 1e-5:
            best_score = score; best_epoch = epoch; best_state = copy.deepcopy(model.state_dict()); stale = 0
        else:
            stale += 1
        if stale >= PATIENCE: break
    model.load_state_dict(best_state)
    return model, best_epoch, float(best_score), history


def main() -> None:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    patches = archive["patches"].astype(np.float32); labels = archive["labels"].astype(int)
    states = archive["states"].astype(str); blocks = archive["spatial_blocks"].astype(str); ids = archive["sample_ids"].astype(str)
    tamil = np.flatnonzero(states == "Tamil Nadu"); predictions = []; selections = []; logs = []
    for seed in SEEDS:
        splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
        for fold, (outer_train_local, test_local) in enumerate(splitter.split(tamil, labels[tamil], blocks[tamil])):
            outer_train = tamil[outer_train_local]; test = tamil[test_local]
            fit, validation = _validation_block(outer_train, labels, blocks)
            fit_x, val_x, test_x = normalize_from_fit(patches[fit], patches[validation], patches[test])
            candidates = []
            for candidate_index, learning_rate in enumerate(LEARNING_RATES):
                model, epoch, score, history = train_candidate(
                    fit_x, labels[fit], val_x, labels[validation], learning_rate, seed + candidate_index * 10000
                )
                candidates.append((score, learning_rate, epoch, model))
                for row in history:
                    logs.append({"design": "tamil_nadu_spatial_blocks", "held_out_state": "Tamil Nadu",
                                 "seed": seed, "fold": fold, "learning_rate": learning_rate, **row})
            score, learning_rate, epoch, model = max(candidates, key=lambda item: item[0])
            model.eval()
            with torch.no_grad(): probability = torch.sigmoid(model(torch.from_numpy(test_x))).numpy()
            selections.append({"design": "tamil_nadu_spatial_blocks", "held_out_state": "Tamil Nadu",
                               "seed": seed, "fold": fold, "selected_learning_rate": learning_rate,
                               "selected_epoch": epoch, "inner_validation_pr_auc": score,
                               "fit_n": len(fit), "validation_n": len(validation),
                               "validation_positive_n": int(labels[validation].sum()), "test_n": len(test),
                               "test_positive_n": int(labels[test].sum())})
            predictions.append(pd.DataFrame({"design": "tamil_nadu_spatial_blocks", "held_out_state": "Tamil Nadu",
                                             "seed": seed, "fold": fold, "sample_id": ids[test],
                                             "block": blocks[test], "y": labels[test], "p": probability}))
    # All four states are shown under leave-one-state-out transfer. Thin-state
    # test sets are retained and flagged, never pooled into a reliable claim.
    for seed in SEEDS:
        for state_index, state in enumerate(sorted(np.unique(states))):
            test = np.flatnonzero(states == state); outer_train = np.flatnonzero(states != state)
            fit, validation = _validation_block(outer_train, labels, blocks)
            fit_x, val_x, test_x = normalize_from_fit(patches[fit], patches[validation], patches[test])
            candidates = []
            for candidate_index, learning_rate in enumerate(LEARNING_RATES):
                model, epoch, score, history = train_candidate(
                    fit_x, labels[fit], val_x, labels[validation], learning_rate,
                    seed + state_index * 100000 + candidate_index * 10000,
                )
                candidates.append((score, learning_rate, epoch, model))
                for row in history:
                    logs.append({"design": "leave_one_state_out", "held_out_state": state,
                                 "seed": seed, "fold": 0, "learning_rate": learning_rate, **row})
            score, learning_rate, epoch, model = max(candidates, key=lambda item: item[0])
            model.eval()
            with torch.no_grad(): probability = torch.sigmoid(model(torch.from_numpy(test_x))).numpy()
            selections.append({"design": "leave_one_state_out", "held_out_state": state,
                               "seed": seed, "fold": 0, "selected_learning_rate": learning_rate,
                               "selected_epoch": epoch, "inner_validation_pr_auc": score,
                               "fit_n": len(fit), "validation_n": len(validation),
                               "validation_positive_n": int(labels[validation].sum()), "test_n": len(test),
                               "test_positive_n": int(labels[test].sum())})
            predictions.append(pd.DataFrame({"design": "leave_one_state_out", "held_out_state": state,
                                             "seed": seed, "fold": 0, "sample_id": ids[test],
                                             "block": blocks[test], "y": labels[test], "p": probability}))
    private = pd.concat(predictions, ignore_index=True)
    private.to_csv(ROOT / "data/private/converged_cnn_predictions.csv", index=False)
    pd.DataFrame(logs).to_csv(ROOT / "data/private/converged_cnn_training_log.csv", index=False)
    selection = pd.DataFrame(selections); selection.to_csv(ROOT / "results/tables/converged_cnn_training_summary.csv", index=False)
    runs = []
    for keys, group in private.groupby(["design", "held_out_state", "seed"]):
        prevalence = float(group.y.mean()); ap = float(average_precision_score(group.y, group.p))
        runs.append({"design": keys[0], "held_out_state": keys[1], "seed": keys[2],
                     "pooled_pr_auc": ap, "prevalence": prevalence, "lift": ap / prevalence,
                     "test_n": len(group), "test_positive_n": int(group.y.sum()),
                     "reliable_n_ge_20": int(group.y.sum()) >= 20})
    runs = pd.DataFrame(runs); runs.to_csv(ROOT / "results/tables/converged_cnn_spatial_cv_runs.csv", index=False)
    rng = np.random.default_rng(20261213); summaries = []
    for keys, group in runs.groupby(["design", "held_out_state"]):
        values = group.pooled_pr_auc.to_numpy(); boot = rng.choice(values, (2000, len(values)), replace=True).mean(1)
        selections_group = selection[(selection.design == keys[0]) & (selection.held_out_state == keys[1])]
        summaries.append({"model": "small_cnn_early_stopped", "design": keys[0], "held_out_state": keys[1],
            "scope": "narrow megalith patch benchmark", "seed_n": len(group), "mean_pr_auc": float(values.mean()),
            "pr_auc_ci_low": float(np.quantile(boot, .025)), "pr_auc_ci_high": float(np.quantile(boot, .975)),
            "mean_prevalence": float(group.prevalence.mean()), "mean_lift": float(group.lift.mean()),
            "test_positive_n": int(group.test_positive_n.min()),
            "reliable_n_ge_20": bool(group.reliable_n_ge_20.all()),
            "median_selected_epoch": float(selections_group.selected_epoch.median()),
            "training_rule": "inner spatial validation; LR grid; max 12 epochs; patience 3; flips; no test tuning"})
    pd.DataFrame(summaries).to_csv(ROOT / "results/tables/converged_cnn_spatial_cv_summary.csv", index=False)
    (ROOT / "results/tables/converged_cnn_metadata.json").write_text(json.dumps({"seeds": SEEDS, "learning_rates": LEARNING_RATES,
        "max_epochs": MAX_EPOCHS, "patience": PATIENCE, "augmentation": ["horizontal_flip", "vertical_flip"]}, indent=2))
    print(pd.DataFrame(summaries).to_string(index=False))


if __name__ == "__main__":
    torch.set_num_threads(4); main()
