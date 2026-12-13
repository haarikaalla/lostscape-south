"""Quantify state/source concentration and out-of-source transfer."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

from src.eval.reality_check_benchmark import terrain_features
from src.models.cnn_experiment import _patch_statistics

ROOT = Path(__file__).resolve().parents[2]
SEEDS = [11, 29, 47, 71, 101]


def source_name(value: str) -> str:
    if value.startswith("ASI-"):
        return "ASI-Bhuvan-WLM2018"
    if value.startswith(("node/", "way/", "relation/")):
        return "OpenStreetMap"
    if value.startswith("Q"):
        return "Wikidata"
    return "other"


def main() -> None:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    ids = archive["sample_ids"].astype(str)
    labels = archive["labels"].astype(int)
    patches = archive["patches"]
    manifest = pd.read_csv(ROOT / "data/private/fine_sample_manifest.csv").set_index("sample_id").loc[ids]
    source = manifest.source_record.fillna("").map(source_name).to_numpy()
    states = manifest.state.to_numpy()
    x = np.concatenate([_patch_statistics(patches), terrain_features(ids)], axis=1)

    counts = (
        pd.DataFrame({"state": states[labels == 1], "source": source[labels == 1]})
        .value_counts().rename("positive_n").reset_index()
    )
    total = counts.positive_n.sum()
    counts["share_of_all_positives"] = counts.positive_n / total
    counts.to_csv(ROOT / "results/tables/source_bias_counts.csv", index=False)

    rows = []
    unlabeled = np.flatnonzero(labels == 0)
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        shuffled = unlabeled.copy(); rng.shuffle(shuffled)
        held_unlabeled = shuffled[: max(1, len(shuffled) // 4)]
        train_unlabeled = shuffled[max(1, len(shuffled) // 4):]
        for held_source in sorted(set(source[labels == 1])):
            test_positive = np.flatnonzero((labels == 1) & (source == held_source))
            train_positive = np.flatnonzero((labels == 1) & (source != held_source))
            train = np.concatenate([train_positive, train_unlabeled])
            test = np.concatenate([test_positive, held_unlabeled])
            if len(train_positive) < 2:
                continue
            model = HistGradientBoostingClassifier(max_iter=150, l2_regularization=1.0, random_state=seed)
            model.fit(x[train], labels[train])
            probability = model.predict_proba(x[test])[:, 1]
            prevalence = labels[test].mean()
            pr_auc = average_precision_score(labels[test], probability)
            rows.append(
                {"design": "leave_one_source_out", "held_out": held_source, "seed": seed,
                 "test_n": len(test), "positive_n": len(test_positive),
                 "statistically_reliable": len(test_positive) >= 20,
                 "prevalence": prevalence, "pr_auc": pr_auc, "lift_over_random": pr_auc / prevalence}
            )

        test = np.flatnonzero(states == "Tamil Nadu")
        train = np.flatnonzero(states != "Tamil Nadu")
        model = HistGradientBoostingClassifier(max_iter=150, l2_regularization=1.0, random_state=seed)
        model.fit(x[train], labels[train])
        probability = model.predict_proba(x[test])[:, 1]
        prevalence = labels[test].mean()
        pr_auc = average_precision_score(labels[test], probability)
        rows.append(
            {"design": "tamil_nadu_labels_removed", "held_out": "Tamil Nadu", "seed": seed,
             "test_n": len(test), "positive_n": int(labels[test].sum()),
             "statistically_reliable": True, "prevalence": prevalence,
             "pr_auc": pr_auc, "lift_over_random": pr_auc / prevalence}
        )
    results = pd.DataFrame(rows)
    results.to_csv(ROOT / "results/tables/source_bias_transfer_runs.csv", index=False)
    summary = results.groupby(["design", "held_out"]).agg(
        positive_n=("positive_n", "first"), prevalence=("prevalence", "mean"),
        pr_auc_mean=("pr_auc", "mean"), pr_auc_std=("pr_auc", "std"),
        lift_mean=("lift_over_random", "mean"), reliable=("statistically_reliable", "first")
    ).reset_index()
    rng = np.random.default_rng(20261112)
    intervals = []
    for keys, group in results.groupby(["design", "held_out"]):
        pr = group.pr_auc.to_numpy(); lift = group.lift_over_random.to_numpy()
        pr_boot = rng.choice(pr, size=(2000, len(pr)), replace=True).mean(axis=1)
        lift_boot = rng.choice(lift, size=(2000, len(lift)), replace=True).mean(axis=1)
        intervals.append({"design": keys[0], "held_out": keys[1],
                          "pr_auc_ci_low": np.quantile(pr_boot, .025), "pr_auc_ci_high": np.quantile(pr_boot, .975),
                          "lift_ci_low": np.quantile(lift_boot, .025), "lift_ci_high": np.quantile(lift_boot, .975)})
    summary = summary.merge(pd.DataFrame(intervals), on=["design", "held_out"])
    summary.to_csv(ROOT / "results/tables/source_bias_transfer_summary.csv", index=False)
    print(counts.to_string(index=False)); print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
