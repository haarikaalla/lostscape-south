"""Create a private, leakage-aware positive/unlabeled fine-scale sample manifest."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SEED = 20261111
UNLABELED_PER_POSITIVE = 3


def _sample_id(state: str, latitude: float, longitude: float, label: int) -> str:
    value = f"{state}|{latitude:.7f}|{longitude:.7f}|{label}|lostscape-private"
    return hashlib.sha256(value.encode()).hexdigest()[:20]


def main() -> None:
    rng = np.random.default_rng(SEED)
    inventory = pd.read_csv(ROOT / "data" / "private" / "master_inventory_precise.csv")
    positives = inventory[
        inventory["class"].eq("megalithic_burial")
    ].dropna(subset=["lat", "lon", "state"]).copy()
    grid = pd.read_csv(ROOT / "data" / "private" / "model_table.csv")
    grid["state"] = (
        grid["feature_file"]
        .str.removeprefix("features_5km_")
        .str.removesuffix(".csv")
        .str.replace("_", " ")
        .str.title()
    )
    candidates = grid[
        grid["label_positive"].eq(0)
        & grid["distance_to_known_megalith_km"].ge(10)
    ].copy()

    records: list[dict[str, object]] = []
    used_candidates: set[int] = set()
    for state, state_positives in positives.groupby("state"):
        pool = candidates[candidates["state"].eq(state)].copy()
        if pool.empty:
            raise RuntimeError(f"No buffered unlabeled candidates for {state}")
        elevation_scale = max(float(pool["elevation_m"].std()), 1.0)
        rainfall_scale = max(float(pool["rain_daily_mean_mm"].std()), 0.01)
        for _, positive in state_positives.iterrows():
            # Match each positive to the coarse context of its nearest grid cell,
            # then select unused unlabeled cells with similar land cover/elevation/rainfall.
            distance = (pool["latitude"] - positive["lat"]) ** 2 + (
                pool["longitude"] - positive["lon"]
            ) ** 2
            context = pool.loc[distance.idxmin()]
            eligible = pool[~pool.index.isin(used_candidates)].copy()
            same_land = eligible[eligible["worldcover"].eq(context["worldcover"])]
            if len(same_land) >= UNLABELED_PER_POSITIVE:
                eligible = same_land
            score = (
                (eligible["elevation_m"] - context["elevation_m"]).abs() / elevation_scale
                + (eligible["rain_daily_mean_mm"] - context["rain_daily_mean_mm"]).abs()
                / rainfall_scale
                + rng.uniform(0, 0.05, len(eligible))
            )
            chosen = eligible.loc[score.nsmallest(UNLABELED_PER_POSITIVE).index]
            used_candidates.update(chosen.index)
            records.append(
                {
                    "sample_id": _sample_id(state, positive["lat"], positive["lon"], 1),
                    "state": state,
                    "latitude": float(positive["lat"]),
                    "longitude": float(positive["lon"]),
                    "label_positive": 1,
                    "sample_role": "known_megalith",
                    "source_record": positive["source_id"],
                }
            )
            for _, row in chosen.iterrows():
                records.append(
                    {
                        "sample_id": _sample_id(state, row["latitude"], row["longitude"], 0),
                        "state": state,
                        "latitude": float(row["latitude"]),
                        "longitude": float(row["longitude"]),
                        "label_positive": 0,
                        "sample_role": "buffered_matched_unlabeled",
                        "source_record": "",
                    }
                )

    manifest = pd.DataFrame(records).drop_duplicates("sample_id")
    block_km = 225.0
    manifest["block_y"] = (manifest["latitude"] * 111.32 // block_km).astype(int)
    manifest["block_x"] = (
        manifest["longitude"]
        * 111.32
        * np.cos(np.radians(manifest["latitude"]))
        // block_km
    ).astype(int)
    manifest["spatial_block"] = (
        manifest["block_x"].astype(str) + "_" + manifest["block_y"].astype(str)
    )
    output = ROOT / "data" / "private" / "fine_sample_manifest.csv"
    manifest.to_csv(output, index=False)
    print(manifest.groupby(["state", "label_positive"]).size().unstack(fill_value=0))
    print(f"Wrote {len(manifest)} private samples to {output}")


if __name__ == "__main__":
    main()
