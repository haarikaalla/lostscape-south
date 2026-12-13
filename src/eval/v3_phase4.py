"""V3 Phase 4: block-bootstrap headline CIs and feasibility audit."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.eval.reality_check_benchmark import ROOT

OUT = ROOT / "results/tables_v3"
PRIVATE = ROOT / "data/private/v3"
BOOTSTRAPS = 2000
SEED = 20261212


def block_ci(group: pd.DataFrame, rng: np.random.Generator) -> tuple[float, float]:
    grouped = [(part.y.to_numpy(dtype=np.int8), part.p.to_numpy(dtype=float)) for _, part in group.groupby("block")]
    if len(grouped) < 2:
        return np.nan, np.nan
    values = []
    for _ in range(BOOTSTRAPS):
        pieces = [grouped[i] for i in rng.integers(0, len(grouped), len(grouped))]
        yy = np.concatenate([piece[0] for piece in pieces]); pp = np.concatenate([piece[1] for piece in pieces])
        if np.unique(yy).size == 2:
            values.append(average_precision_score(yy, pp))
    return tuple(np.quantile(values, [.025, .975])) if values else (np.nan, np.nan)


def phase1_ci(rng: np.random.Generator) -> pd.DataFrame:
    data = pd.read_csv(PRIVATE / "phase1_predictions.csv")
    data = data[(data.scenario == "deduplicated_full") & data.design.isin(["random", "buffered_225km_25km"])]
    rows = []
    for keys, group in data.groupby(["design", "model", "seed"]):
        low, high = block_ci(group, rng); ap = average_precision_score(group.y, group.p)
        rows.append({"phase": 1, "design": keys[0], "model": keys[1], "seed_or_draw": keys[2],
                     "pr_auc": ap, "block_bootstrap_ci_low": low, "block_bootstrap_ci_high": high,
                     "bootstrap_n": BOOTSTRAPS, "block_n": group.block.nunique()})
    return pd.DataFrame(rows)


def phase2_ci(rng: np.random.Generator) -> pd.DataFrame:
    data = pd.read_csv(PRIVATE / "phase2_predictions.csv")
    data = data[(data.draw < 0) & data.design.isin(["random", "buffered_100km_25km"])]
    data["unit"] = "pooled"
    rows = []
    for keys, group in data.groupby(["draw", "design", "model"]):
        low, high = block_ci(group, rng); ap = average_precision_score(group.y, group.p)
        rows.append({"phase": 2, "design": keys[1], "model": keys[2], "seed_or_draw": keys[0],
                     "pr_auc": ap, "block_bootstrap_ci_low": low, "block_bootstrap_ci_high": high,
                     "bootstrap_n": BOOTSTRAPS, "block_n": group.block.nunique()})
    return pd.DataFrame(rows)


def phase3_draw_intervals() -> pd.DataFrame:
    runs = pd.read_csv(OUT / "phase3_matched_contrast_runs.csv")
    rows = []
    for keys, group in runs.groupby(["task", "ratio", "block_km", "design", "model"]):
        values = group.pooled_pr_auc.to_numpy()
        rows.append({"task": keys[0], "ratio": keys[1], "block_km": keys[2], "design": keys[3], "model": keys[4],
                     "draw_n": len(values), "pr_auc_mean": values.mean(), "draw_interval_low": np.quantile(values, .025),
                     "draw_interval_high": np.quantile(values, .975),
                     "interval_note": "across preregistered draws; not a spatial-block bootstrap CI"})
    return pd.DataFrame(rows)


def feasibility() -> pd.DataFrame:
    modules = {"torch": "PyTorch", "torchgeo": "TorchGeo", "terratorch": "TerraTorch",
               "timm": "timm/DINOv2", "segmentation_models_pytorch": "segmentation_models_pytorch"}
    rows = []
    broad_patches = ROOT / "data/private/v3/broad_documented_site_patches_10m.npz"
    water_masks = ROOT / "data/private/tanks/water_polygon_masks_10m.npz"
    for module, label in modules.items():
        installed = importlib.util.find_spec(module) is not None
        rows.append({"component": label, "software_available": installed,
                     "matched_input_available": broad_patches.exists() if label != "segmentation_models_pytorch" else water_masks.exists(),
                     "status": "BLOCKED" if (not installed or (not broad_patches.exists() if label != "segmentation_models_pytorch" else not water_masks.exists())) else "AVAILABLE",
                     "reason": "No approved matched broad-site 10 m patches" if label != "segmentation_models_pytorch" else "Centroid water references do not provide segmentation masks"})
    rows.append({"component": "Scratch CNN/ResNet broad-task comparison", "software_available": True,
                 "matched_input_available": broad_patches.exists(), "status": "BLOCKED" if not broad_patches.exists() else "AVAILABLE",
                 "reason": "Existing 10 m patch archive contains narrow megalith positives, not the broad four-state task"})
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    pd.concat([phase1_ci(rng), phase2_ci(rng)], ignore_index=True).to_csv(OUT / "phase4_spatial_block_bootstrap_cis.csv", index=False)
    phase3_draw_intervals().to_csv(OUT / "phase4_phase3_draw_intervals.csv", index=False)
    feasibility().to_csv(OUT / "phase4_dl_feasibility.csv", index=False)
    (OUT / "phase4_metadata.json").write_text(json.dumps({"bootstrap_n": BOOTSTRAPS, "seed": SEED,
        "scope": "headline Phase 1 and full-sample Phase 2 random/buffered results"}, indent=2))


if __name__ == "__main__":
    main()
