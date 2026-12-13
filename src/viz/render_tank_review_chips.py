"""Parse private EE patch arrays and render blinded author-review panels."""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from tfrecord.reader import example_loader

ROOT = Path(__file__).resolve().parents[2]
BANDS = ["b2", "b3", "b4", "b8", "ndvi", "hillshade"]


def text(value) -> str:
    value = np.asarray(value).item()
    return value.decode() if isinstance(value, bytes) else str(value)


def stretch(image: np.ndarray) -> np.ndarray:
    valid = image[image > -9000]
    if not len(valid):
        return np.zeros_like(image)
    low, high = np.percentile(valid, [2, 98])
    return np.clip((image-low)/max(high-low, 1e-6), 0, 1)


def main() -> None:
    source = ROOT / "data/private/tanks/tank_review_chips_20261112.tfrecord.gz"
    records = {}
    for example in example_loader(str(source), None, compression_type="gzip"):
        sample_id = text(example["sample_id"])
        records[sample_id] = {band:np.asarray(example[band],dtype=np.float32).reshape(64,64) for band in BANDS}
    key = pd.read_csv(ROOT / "data/private/tanks/review_package/tank_review_key_private.csv")
    destination = ROOT / "data/private/tanks/review_package/chips"; destination.mkdir(parents=True, exist_ok=True)
    first_file = {}
    for row in key.itertuples(index=False):
        if row.sample_id in first_file:
            shutil.copy2(first_file[row.sample_id], destination / f"{row.review_id}.png")
            continue
        patch = records[row.sample_id]
        rgb = np.moveaxis(np.stack([patch["b4"],patch["b3"],patch["b2"]]),0,-1)
        figure, axes = plt.subplots(1,3,figsize=(9,3.2))
        axes[0].imshow(stretch(rgb)); axes[0].set_title("Sentinel-2 true colour")
        axes[1].imshow(patch["ndvi"],cmap="RdYlGn",vmin=-.4,vmax=.8); axes[1].set_title("NDVI")
        axes[2].imshow(patch["hillshade"],cmap="gray",vmin=0,vmax=1); axes[2].set_title("Hillshade")
        for axis in axes: axis.axis("off")
        figure.suptitle(row.review_id); figure.tight_layout()
        path = destination / f"{row.review_id}.png"; figure.savefig(path,dpi=180); plt.close(figure)
        first_file[row.sample_id] = path
    print({"tfrecord_samples":len(records),"review_rows":len(key),"chips":len(list(destination.glob('*.png')))})


if __name__ == "__main__":
    main()
