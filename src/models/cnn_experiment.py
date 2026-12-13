"""Leakage-controlled CNN and patch-statistics baseline on private 10 m patches."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11, 29, 47, 71, 101]
EPOCHS = 8
BATCH_SIZE = 32


class SmallCNN(nn.Module):
    def __init__(self, channels: int):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(channels, 16, 3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 48, 3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
        )
        self.classifier = nn.Sequential(nn.Flatten(), nn.Dropout(0.25), nn.Linear(48, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x)).squeeze(1)


def _seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


def _normalize(train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mean = train.mean(axis=(0, 2, 3), keepdims=True)
    std = train.std(axis=(0, 2, 3), keepdims=True)
    std = np.where(std < 1e-6, 1.0, std)
    return ((train - mean) / std).astype(np.float32), ((test - mean) / std).astype(np.float32)


def _cnn_predict(
    patches: np.ndarray,
    labels: np.ndarray,
    train: np.ndarray,
    test: np.ndarray,
    seed: int,
) -> np.ndarray:
    _seed(seed)
    x_train, x_test = _normalize(patches[train], patches[test])
    y_train = labels[train].astype(np.float32)
    dataset = TensorDataset(torch.from_numpy(x_train), torch.from_numpy(y_train))
    generator = torch.Generator().manual_seed(seed)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True, generator=generator)
    network = SmallCNN(patches.shape[1])
    positive = max(float(y_train.sum()), 1.0)
    negative = max(float(len(y_train) - positive), 1.0)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(negative / positive))
    optimizer = torch.optim.AdamW(network.parameters(), lr=1e-3, weight_decay=1e-4)
    network.train()
    for _ in range(EPOCHS):
        for x_batch, y_batch in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(network(x_batch), y_batch)
            loss.backward()
            optimizer.step()
    network.eval()
    with torch.no_grad():
        return torch.sigmoid(network(torch.from_numpy(x_test))).numpy()


def _patch_statistics(patches: np.ndarray) -> np.ndarray:
    mean = patches.mean(axis=(2, 3))
    std = patches.std(axis=(2, 3))
    q10 = np.quantile(patches, 0.1, axis=(2, 3))
    q90 = np.quantile(patches, 0.9, axis=(2, 3))
    return np.concatenate([mean, std, q10, q90], axis=1)


def _bootstrap(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261111)
    prevalence = float(group[group["seed"].eq(SEEDS[0])]["y"].mean())
    per_seed = [average_precision_score(run.y, run.p) for _, run in group.groupby("seed")]
    values = []
    for _ in range(iterations):
        run = group[group["seed"].eq(rng.choice(SEEDS))]
        positive = run[run.y.eq(1)]
        negative = run[run.y.eq(0)]
        sample = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ]
        )
        values.append(average_precision_score(sample.y, sample.p))
    low, high = np.quantile(values, [0.025, 0.975])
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
    archive = np.load(ROOT / "data" / "private" / "patches_10m_64x64.npz")
    patches = archive["patches"]
    labels = archive["labels"].astype(int)
    states = archive["states"].astype(str)
    blocks = archive["spatial_blocks"].astype(str)
    sample_ids = archive["sample_ids"].astype(str)
    statistics = _patch_statistics(patches)
    predictions = []

    def evaluate(train: np.ndarray, test: np.ndarray, seed: int, design: str, state: str, fold: int):
        cnn_probability = _cnn_predict(patches, labels, train, test, seed)
        hgb = HistGradientBoostingClassifier(max_iter=300, l2_regularization=1.0, random_state=seed)
        hgb.fit(statistics[train], labels[train])
        hgb_probability = hgb.predict_proba(statistics[test])[:, 1]
        for variant, probability in (("small_cnn", cnn_probability), ("patch_statistics_hgb", hgb_probability)):
            predictions.append(
                pd.DataFrame(
                    {
                        "design": design,
                        "held_out_state": state,
                        "fold": fold,
                        "variant": variant,
                        "seed": seed,
                        "sample_id": sample_ids[test],
                        "y": labels[test],
                        "p": probability,
                    }
                )
            )

    for seed in SEEDS:
        for state in sorted(np.unique(states)):
            test = np.flatnonzero(states == state)
            train = np.flatnonzero(states != state)
            evaluate(train, test, seed, "leave_one_state_out", state, 0)

        tamil = np.flatnonzero(states == "Tamil Nadu")
        splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
        for fold, (train_local, test_local) in enumerate(
            splitter.split(tamil, labels[tamil], blocks[tamil])
        ):
            evaluate(
                tamil[train_local],
                tamil[test_local],
                seed,
                "tamil_nadu_spatial_blocks",
                "Tamil Nadu",
                fold,
            )

    private = pd.concat(predictions, ignore_index=True)
    private.to_csv(ROOT / "data" / "private" / "cnn_predictions_private.csv", index=False)
    rows = []
    for keys, group in private.groupby(["design", "held_out_state", "variant"]):
        design, state, variant = keys
        first = group[group.seed.eq(SEEDS[0])]
        positives = int(first.y.sum())
        rows.append(
            {
                "design": design,
                "held_out_state": state,
                "variant": variant,
                "test_n": int(first.sample_id.nunique()),
                "positive_n": positives,
                "statistical_reliability": "not reliable: fewer than 20 positives" if positives < 20 else "adequate for pilot comparison",
                "epochs_fixed_no_test_tuning": EPOCHS,
                **_bootstrap(group),
            }
        )
    output = pd.DataFrame(rows)
    output.to_csv(ROOT / "results" / "tables" / "cnn_patch_model_comparison.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
