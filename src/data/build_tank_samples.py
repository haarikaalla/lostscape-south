"""Create private spatially blocked OSM/JRC tank training samples."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[2]
EARTH_KM = 6371.0088


def main() -> None:
    rng = np.random.default_rng(20261112)
    references = pd.read_csv(ROOT / "data/private/tanks/osm_tank_references_private.csv")
    grid = pd.read_csv(ROOT / "data/private/model_table.csv")
    grid["state"] = grid.feature_file.str.removeprefix("features_5km_").str.removesuffix(".csv").str.replace("_", " ").str.title()
    state_tree = BallTree(np.radians(grid[["latitude", "longitude"]]), metric="haversine")
    _, nearest = state_tree.query(np.radians(references[["lat", "lon"]]), k=1)
    references["state"] = grid.iloc[nearest[:, 0]].state.to_numpy()
    references.to_csv(ROOT / "data/private/tanks/osm_tank_references_state_assigned_private.csv", index=False)

    positives = []
    for state, group in references.groupby("state"):
        positives.append(group.sample(min(300, len(group)), random_state=20261112))
    positive = pd.concat(positives, ignore_index=True)
    positive = positive.rename(columns={"lat": "latitude", "lon": "longitude"})
    positive["label"] = 1; positive["reference_source"] = "OpenStreetMap"; positive["age_status"] = "unknown age"

    inventory = pd.read_csv(ROOT / "data/private/master_inventory_precise.csv")
    historic = inventory[inventory["class"].eq("ancient_tank")].copy()
    historic = historic.rename(columns={"lat": "latitude", "lon": "longitude"})
    historic["label"] = 1; historic["reference_source"] = historic.source; historic["age_status"] = "documented historic inventory"
    positive = pd.concat([positive, historic], ignore_index=True, sort=False)

    tree = BallTree(np.radians(positive[["latitude", "longitude"]]), metric="haversine")
    negatives = []
    for state, group in grid.groupby("state"):
        candidate = group.sample(frac=1, random_state=20261112).copy()
        distance, _ = tree.query(np.radians(candidate[["latitude", "longitude"]]), k=1)
        candidate = candidate[distance[:, 0] * EARTH_KM > 3.0].head(300)
        candidate = candidate.rename(columns={"latitude": "latitude", "longitude": "longitude"})
        candidate["label"] = 0; candidate["reference_source"] = "spatially sampled unlabeled"; candidate["age_status"] = "not applicable"
        negatives.append(candidate)
    negative = pd.concat(negatives, ignore_index=True)
    columns = ["state", "latitude", "longitude", "label", "reference_source", "age_status"]
    samples = pd.concat([positive[columns], negative[columns]], ignore_index=True)
    samples["sample_id"] = [hashlib.sha256(f"tank-{i}-{r.latitude:.6f}-{r.longitude:.6f}".encode()).hexdigest()[:20] for i, r in samples.iterrows()]
    samples["spatial_block_50km"] = (samples.longitude / .5).astype(int).astype(str) + "_" + (samples.latitude / .45).astype(int).astype(str)
    samples.to_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv", index=False)
    summary = samples.groupby(["state", "label", "reference_source"]).size().rename("n").reset_index()
    summary.to_csv(ROOT / "results/tables/tank_sample_counts.csv", index=False)
    coverage = references.groupby("state").size().rename("osm_reference_objects_unique").reset_index()
    historic_counts = historic.groupby("state").size().rename("documented_historic_records").reset_index()
    coverage = coverage.merge(historic_counts, on="state", how="outer").fillna(0)
    coverage[["osm_reference_objects_unique", "documented_historic_records"]] = coverage[["osm_reference_objects_unique", "documented_historic_records"]].astype(int)
    coverage.to_csv(ROOT / "results/tables/tank_reference_coverage_unique.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
