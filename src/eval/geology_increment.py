"""Paired bootstrap estimates of incremental Macrostrat value."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score


ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data" / "private"
OUT = ROOT / "results" / "tables" / "geology_increment.csv"


def paired_summary(
    left: pd.DataFrame,
    right: pd.DataFrame,
    left_name: str,
    right_name: str,
    iterations: int = 1000,
) -> dict[str, float | str]:
    merged = left.merge(
        right,
        on=["seed", "row_id", "y"],
        suffixes=("_left", "_right"),
        validate="one_to_one",
    )
    seed_deltas = []
    for _, run in merged.groupby("seed"):
        seed_deltas.append(
            average_precision_score(run["y"], run["p_left"])
            - average_precision_score(run["y"], run["p_right"])
        )
    rng = np.random.default_rng(20261111)
    values = []
    seeds = merged["seed"].unique()
    for _ in range(iterations):
        run = merged[merged["seed"].eq(rng.choice(seeds))]
        positive = run[run["y"].eq(1)]
        negative = run[run["y"].eq(0)]
        sample = pd.concat(
            [
                positive.sample(len(positive), replace=True, random_state=int(rng.integers(2**31))),
                negative.sample(len(negative), replace=True, random_state=int(rng.integers(2**31))),
            ],
            ignore_index=True,
        )
        values.append(
            average_precision_score(sample["y"], sample["p_left"])
            - average_precision_score(sample["y"], sample["p_right"])
        )
    low, high = np.quantile(values, [0.025, 0.975])
    return {
        "comparison": f"{left_name} minus {right_name}",
        "mean_pr_auc_difference": float(np.mean(seed_deltas)),
        "difference_ci_low": float(low),
        "difference_ci_high": float(high),
        "bootstrap_iterations": iterations,
    }


def main() -> None:
    rows = []
    state = pd.read_csv(PRIVATE / "geology_predictions_private.csv")
    for (scope, held_out), group in state.groupby(["label_scope", "held_out_state"]):
        left = group[group["geology_variant"].eq("macrostrat_tiny")]
        right = group[group["geology_variant"].eq("without_geology")]
        rows.append(
            {
                "design": "leave_one_state_out",
                "state": held_out,
                "label_scope": scope,
                **paired_summary(left, right, "macrostrat_tiny", "without_geology"),
            }
        )

    proxy = pd.read_csv(PRIVATE / "geology_proxy_predictions_private.csv")
    comparisons = [
        ("state_plus_geology", "state_only"),
        ("remote_plus_geology", "remote_only"),
        ("remote_plus_state_geology", "remote_plus_state"),
    ]
    for (design, state_name, scope), group in proxy.groupby(["design", "state", "label_scope"]):
        available = set(group["variant"])
        for left_name, right_name in comparisons:
            if left_name not in available or right_name not in available:
                continue
            rows.append(
                {
                    "design": design,
                    "state": state_name,
                    "label_scope": scope,
                    **paired_summary(
                        group[group["variant"].eq(left_name)],
                        group[group["variant"].eq(right_name)],
                        left_name,
                        right_name,
                    ),
                }
            )
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
