"""Create a blinded single-rater tank validation sample with repeats."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def review_id(sample_id: str, suffix: str) -> str:
    return "TW-" + hashlib.sha256(f"{sample_id}-{suffix}".encode()).hexdigest()[:10].upper()


def stratified_pick(pool: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    pieces = []
    states = sorted(pool.state.unique())
    for state in states:
        group = pool[pool.state.eq(state)]
        take = min(len(group), n // len(states))
        pieces.append(group.sample(take, random_state=int(rng.integers(2**31))))
    selected = pd.concat(pieces).drop_duplicates("sample_id")
    remaining = pool[~pool.sample_id.isin(selected.sample_id)]
    if len(selected) < n:
        selected = pd.concat([selected, remaining.sample(n - len(selected), random_state=int(rng.integers(2**31)))])
    return selected.head(n)


def main() -> None:
    predictions = pd.read_csv(ROOT / "data/private/tanks/tank_detector_predictions_private.csv")
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    score = predictions[predictions.variant.eq("gradient_boosting")].groupby("sample_id").score.mean().rename("score")
    data = manifest.merge(score, on="sample_id", how="inner")
    detected = data[data.score.ge(.5)].copy()
    nondetected = data[data.score.lt(.5)].copy()
    rng = np.random.default_rng(20261112)

    # Balance source-referenced and unlabeled cases inside the detection set.
    known_detected = stratified_pick(detected[detected.label.eq(1)], 100, rng)
    unlabeled_detected = stratified_pick(detected[detected.label.eq(0)], 100, rng)
    detection_sample = pd.concat([known_detected, unlabeled_detected])
    nondetection_sample = stratified_pick(nondetected, 100, rng)
    base = pd.concat([detection_sample, nondetection_sample]).drop_duplicates("sample_id")
    if len(base) < 300:
        remaining = data[~data.sample_id.isin(base.sample_id)]
        base = pd.concat([base, remaining.nlargest(300-len(base), "score")])
    base = base.head(300).copy()
    base["selection_group"] = np.where(base.sample_id.isin(detection_sample.sample_id), "model_detection", "model_nondetection")
    repeat_ids = set(rng.choice(base.sample_id, size=30, replace=False))

    sheet_rows = []; key_rows = []
    for row in base.itertuples(index=False):
        aliases = ["A", "B"] if row.sample_id in repeat_ids else ["A"]
        for alias in aliases:
            rid = review_id(row.sample_id, alias)
            sheet_rows.append({"review_id":rid, "chip_file":f"{rid}.png", "classification":"",
                               "confidence_1_to_5":"", "visible_bund":"", "water_persistence":"",
                               "modern_or_natural_indicator":"", "notes":""})
            key_rows.append({"review_id":rid, "sample_id":row.sample_id, "repeat_pair":row.sample_id if row.sample_id in repeat_ids else "",
                             "selection_group":row.selection_group, "model_score":row.score,
                             "hidden_reference_label":row.label, "state":row.state,
                             "latitude":row.latitude, "longitude":row.longitude})
    package = ROOT / "data/private/tanks/review_package"; package.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(sheet_rows).sample(frac=1, random_state=20261112).to_csv(package / "tank_review_sheet.csv", index=False)
    pd.DataFrame(key_rows).to_csv(package / "tank_review_key_private.csv", index=False)
    base.to_csv(package / "tank_review_unique_samples_private.csv", index=False)
    pd.DataFrame([{"unique_chips":300, "model_detection_cases":int((base.selection_group=="model_detection").sum()),
                   "model_nondetection_cases":int((base.selection_group=="model_nondetection").sum()),
                   "blinded_repeat_cases":30, "sheet_rows":330, "review_status":"unreviewed",
                   "evidence_label":"author-labeled single rater after completion"}]).to_csv(
        ROOT / "results/candidate_review/tank_review_manifest.csv", index=False)
    print(pd.Series({"detections_available":len(detected), "nondetections_available":len(nondetected), "unique":len(base), "sheet_rows":len(sheet_rows)}))


if __name__ == "__main__":
    main()
