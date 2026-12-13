"""Build a blinded, coordinate-free expert-review package from private patches."""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def stretch(image: np.ndarray) -> np.ndarray:
    low, high = np.nanpercentile(image, [2, 98])
    return np.clip((image - low) / max(high - low, 1e-6), 0, 1)


def main() -> None:
    archive = np.load(ROOT / "data/private/patches_10m_64x64.npz")
    ids = archive["sample_ids"].astype(str)
    labels = archive["labels"].astype(int)
    patches = archive["patches"]
    predictions = pd.read_csv(ROOT / "data/private/fine_pu_predictions_private.csv")
    score = predictions.groupby("sample_id").p.mean().reindex(ids).to_numpy()
    rng = np.random.default_rng(20261112)
    unlabeled = np.flatnonzero(labels == 0)
    ranked = unlabeled[np.argsort(-score[unlabeled])]
    top = ranked[:30]
    middle_pool = ranked[len(ranked) // 2 - 50 : len(ranked) // 2 + 50]
    low_pool = ranked[-100:]
    known_pool = np.flatnonzero(labels == 1)
    selected = np.concatenate(
        [
            top,
            rng.choice(middle_pool, 10, replace=False),
            rng.choice(low_pool, 10, replace=False),
            rng.choice(known_pool, 10, replace=False),
        ]
    )
    rng.shuffle(selected)
    destination = ROOT / "data/private/review_package/chips"
    destination.mkdir(parents=True, exist_ok=True)
    sheet_rows = []
    key_rows = []
    for index in selected:
        review_id = "LS-" + hashlib.sha256(ids[index].encode()).hexdigest()[:10].upper()
        patch = patches[index]
        dry_rgb = np.moveaxis(patch[[2, 1, 0]], 0, -1)
        post_rgb = np.moveaxis(patch[[6, 5, 4]], 0, -1)
        ndvi = (patch[3] - patch[2]) / (patch[3] + patch[2] + 1e-6)
        radar = patch[9] - patch[8]
        figure, axes = plt.subplots(1, 4, figsize=(11, 3))
        axes[0].imshow(stretch(dry_rgb)); axes[0].set_title("Dry-season RGB")
        axes[1].imshow(stretch(post_rgb)); axes[1].set_title("Post-monsoon RGB")
        axes[2].imshow(ndvi, cmap="RdYlGn", vmin=-0.4, vmax=0.8); axes[2].set_title("NDVI")
        axes[3].imshow(radar, cmap="gray"); axes[3].set_title("Sentinel-1 VH−VV")
        for axis in axes:
            axis.axis("off")
        figure.suptitle(review_id)
        figure.tight_layout()
        figure.savefig(destination / f"{review_id}.png", dpi=200)
        plt.close(figure)
        sheet_rows.append(
            {
                "review_id": review_id,
                "classification": "",
                "confidence_1_to_5": "",
                "visible_feature": "",
                "modern_disturbance": "",
                "notes": "",
            }
        )
        stratum = "known-control" if labels[index] else (
            "top-ranked" if index in top else ("middle-control" if index in middle_pool else "low-control")
        )
        key_rows.append(
            {
                "review_id": review_id,
                "sample_id": ids[index],
                "hidden_inventory_label": labels[index],
                "selection_stratum": stratum,
                "model_probability": score[index],
            }
        )
    package = destination.parent
    pd.DataFrame(sheet_rows).to_csv(package / "review_sheet.csv", index=False)
    pd.DataFrame(key_rows).to_csv(package / "blinding_key_private.csv", index=False)
    public = pd.DataFrame(
        [
            {"selection_stratum": "top-ranked candidate", "n": 30},
            {"selection_stratum": "middle-ranked blind control", "n": 10},
            {"selection_stratum": "low-ranked blind control", "n": 10},
            {"selection_stratum": "known-site blind control", "n": 10},
        ]
    )
    public.to_csv(ROOT / "results/candidate_review/review_package_manifest.csv", index=False)
    print(f"Created {len(selected)} private blinded chips at {package}")


if __name__ == "__main__":
    main()
