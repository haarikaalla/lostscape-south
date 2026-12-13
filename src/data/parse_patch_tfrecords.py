"""Parse private Earth Engine TFRecords into a compact CNN-ready archive."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from tfrecord.reader import example_loader


ROOT = Path(__file__).resolve().parents[2]
BANDS = [
    "dry_b2",
    "dry_b3",
    "dry_b4",
    "dry_b8",
    "post_b2",
    "post_b3",
    "post_b4",
    "post_b8",
    "vv_med",
    "vh_med",
]
PATCH_SIZE = 64


def _text(value: bytes | np.ndarray) -> str:
    if isinstance(value, bytes):
        return value.decode()
    if isinstance(value, np.ndarray) and value.size == 1:
        item = value.item()
        return item.decode() if isinstance(item, bytes) else str(item)
    return str(value)


def main() -> None:
    paths = sorted((ROOT / "data" / "private").glob("patches_10m_*.tfrecord.gz"))
    if not paths:
        raise FileNotFoundError("No private patch TFRecords found")
    records = []
    for path in paths:
        for example in example_loader(str(path), None, compression_type="gzip"):
            arrays = []
            for band in BANDS:
                values = np.asarray(example[band], dtype=np.float32)
                if values.size != PATCH_SIZE * PATCH_SIZE:
                    raise ValueError(f"{path.name} {band}: expected 4096 values, got {values.size}")
                arrays.append(values.reshape(PATCH_SIZE, PATCH_SIZE))
            records.append(
                {
                    "sample_id": _text(example["sample_id"]),
                    "state": _text(example["state"]),
                    "spatial_block": _text(example["spatial_block"]),
                    "label": int(np.asarray(example["label_positive"]).item()),
                    "patch": np.stack(arrays),
                }
            )
    # Sharded exports are deterministic but protect against accidental duplicates.
    unique = {record["sample_id"]: record for record in records}
    records = list(unique.values())
    patches = np.stack([record["patch"] for record in records]).astype(np.float32)
    output = ROOT / "data" / "private" / "patches_10m_64x64.npz"
    np.savez_compressed(
        output,
        patches=patches,
        labels=np.array([record["label"] for record in records], dtype=np.int8),
        sample_ids=np.array([record["sample_id"] for record in records]),
        states=np.array([record["state"] for record in records]),
        spatial_blocks=np.array([record["spatial_block"] for record in records]),
        bands=np.array(BANDS),
    )
    print(
        {
            "files": len(paths),
            "samples": len(records),
            "shape": patches.shape,
            "finite_fraction": float(np.isfinite(patches).mean()),
            "output": str(output),
        }
    )


if __name__ == "__main__":
    main()
