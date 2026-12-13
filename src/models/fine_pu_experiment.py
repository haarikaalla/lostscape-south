"""Fine-scale PU bagging and nnPU pilot on reliable Tamil Nadu spatial folds."""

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

from src.models.cnn_experiment import SmallCNN, _normalize, _patch_statistics


ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11, 29, 47, 71, 101]
PRIORS = [0.10, 0.25, 0.40]
RATIOS = [1, 3, 5]


def _seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


def _nnpu_fit_predict(
    train_x: np.ndarray,
    train_y: np.ndarray,
    test_x: np.ndarray,
    prior: float,
    seed: int,
    epochs: int,
) -> np.ndarray:
    _seed(seed)
    network = SmallCNN(train_x.shape[1])
    optimizer = torch.optim.AdamW(network.parameters(), lr=1e-3, weight_decay=1e-4)
    positive = torch.from_numpy(train_x[train_y == 1])
    unlabeled = torch.from_numpy(train_x[train_y == 0])
    for _ in range(epochs):
        network.train()
        optimizer.zero_grad(set_to_none=True)
        pos_logits = network(positive)
        unl_logits = network(unlabeled)
        positive_risk = prior * torch.nn.functional.softplus(-pos_logits).mean()
        negative_risk = (
            torch.nn.functional.softplus(unl_logits).mean()
            - prior * torch.nn.functional.softplus(pos_logits).mean()
        )
        risk = positive_risk + torch.clamp(negative_risk, min=0)
        risk.backward()
        optimizer.step()
    network.eval()
    with torch.no_grad():
        return torch.sigmoid(network(torch.from_numpy(test_x))).numpy()


def _pu_bagging(
    train_x: np.ndarray,
    train_y: np.ndarray,
    test_x: np.ndarray,
    ratio: int,
    seed: int,
    bags: int,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    positive = np.flatnonzero(train_y == 1)
    unlabeled = np.flatnonzero(train_y == 0)
    predictions = []
    for bag in range(bags):
        count = min(len(unlabeled), ratio * len(positive))
        sampled = rng.choice(unlabeled, count, replace=count > len(unlabeled))
        indices = np.concatenate([positive, sampled])
        y = np.concatenate([np.ones(len(positive)), np.zeros(len(sampled))])
        model = HistGradientBoostingClassifier(
            max_iter=200, l2_regularization=1.0, random_state=seed + bag
        )
        model.fit(train_x[indices], y)
        predictions.append(model.predict_proba(test_x)[:, 1])
    return np.mean(predictions, axis=0)


def _validation_block(indices: np.ndarray, labels: np.ndarray, blocks: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    candidates = []
    for block in np.unique(blocks[indices]):
        mask = indices[blocks[indices] == block]
        candidates.append((int(labels[mask].sum()), len(mask), block, mask))
    # Prefer a geographically separate validation block, but never consume all
    # positive or all unlabeled training observations. Sparse spatial folds can
    # contain only one informative block, so fall back to a deterministic
    # within-training stratified split in that case.
    candidates.sort(reverse=True, key=lambda item: (item[0], -item[1]))
    for _, _, _, validation in candidates:
        fit = indices[~np.isin(indices, validation)]
        if len(fit) and labels[fit].sum() and (labels[fit] == 0).sum() and labels[validation].sum():
            return fit, validation
    rng = np.random.default_rng(20261111)
    selected = []
    for value in (0, 1):
        class_indices = indices[labels[indices] == value].copy()
        rng.shuffle(class_indices)
        selected.extend(class_indices[: max(1, len(class_indices) // 5)])
    validation = np.asarray(selected, dtype=int)
    fit = indices[~np.isin(indices, validation)]
    return fit, validation


def _summary(group: pd.DataFrame, iterations: int = 1000) -> dict[str, float]:
    rng = np.random.default_rng(20261111)
    prevalence = float(group[group.seed.eq(SEEDS[0])].y.mean())
    per_seed = [average_precision_score(run.y, run.p) for _, run in group.groupby("seed")]
    values = []
    for _ in range(iterations):
        run = group[group.seed.eq(rng.choice(SEEDS))]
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
    ids = archive["sample_ids"].astype(str)
    tamil = np.flatnonzero(states == "Tamil Nadu")
    statistics = _patch_statistics(patches)
    rows = []
    selections = []

    for seed in SEEDS:
        splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed)
        for fold, (outer_train_local, test_local) in enumerate(
            splitter.split(tamil, labels[tamil], blocks[tamil])
        ):
            outer_train = tamil[outer_train_local]
            test = tamil[test_local]
            fit, validation = _validation_block(outer_train, labels, blocks)

            # PU-bagging ratio is selected only on a held-in training block.
            ratio_scores = {}
            for ratio in RATIOS:
                probability = _pu_bagging(
                    statistics[fit], labels[fit], statistics[validation], ratio, seed, 10
                )
                ratio_scores[ratio] = average_precision_score(labels[validation], probability)
            selected_ratio = max(ratio_scores, key=ratio_scores.get)
            val_raw = _pu_bagging(
                statistics[fit], labels[fit], statistics[validation], selected_ratio, seed, 20
            )
            c = float(np.clip(val_raw[labels[validation] == 1].mean(), 0.05, 1.0))
            test_raw = _pu_bagging(
                statistics[outer_train], labels[outer_train], statistics[test], selected_ratio, seed, 20
            )
            bag_probability = np.clip(test_raw / c, 0, 1)

            # nnPU class prior is also selected only on the held-in block.
            fit_x, val_x = _normalize(patches[fit], patches[validation])
            prior_scores = {}
            for prior in PRIORS:
                probability = _nnpu_fit_predict(
                    fit_x, labels[fit], val_x, prior, seed, epochs=4
                )
                prior_scores[prior] = average_precision_score(labels[validation], probability)
            selected_prior = max(prior_scores, key=prior_scores.get)
            train_x, test_x = _normalize(patches[outer_train], patches[test])
            nnpu_probability = _nnpu_fit_predict(
                train_x, labels[outer_train], test_x, selected_prior, seed, epochs=6
            )

            selections.append(
                {
                    "seed": seed,
                    "fold": fold,
                    "selected_unlabeled_ratio": selected_ratio,
                    "elkan_noto_c": c,
                    "selected_nnpu_prior": selected_prior,
                    "validation_positive_n": int(labels[validation].sum()),
                    "validation_n": len(validation),
                }
            )
            for variant, probability in (
                ("pu_bagging_patch_statistics", bag_probability),
                ("nnpu_cnn", nnpu_probability),
            ):
                rows.append(
                    pd.DataFrame(
                        {
                            "variant": variant,
                            "seed": seed,
                            "fold": fold,
                            "sample_id": ids[test],
                            "y": labels[test],
                            "p": probability,
                        }
                    )
                )

    private = pd.concat(rows, ignore_index=True)
    private.to_csv(ROOT / "data" / "private" / "fine_pu_predictions_private.csv", index=False)
    pd.DataFrame(selections).to_csv(
        ROOT / "results" / "tables" / "fine_pu_training_selections.csv", index=False
    )
    summaries = []
    for variant, group in private.groupby("variant"):
        first = group[group.seed.eq(SEEDS[0])]
        summaries.append(
            {
                "design": "tamil_nadu_spatial_blocks",
                "variant": variant,
                "test_n": int(first.sample_id.nunique()),
                "positive_n": int(first.y.sum()),
                "statistical_reliability": "adequate for pilot comparison",
                **_summary(group),
            }
        )
    output = pd.DataFrame(summaries)
    output.to_csv(ROOT / "results" / "tables" / "fine_pu_model_comparison.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
