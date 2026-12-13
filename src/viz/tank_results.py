"""Public-safe tank-pilot agreement tables, candidates and figures."""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[2]


def save(figure: plt.Figure, name: str) -> None:
    figure.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        figure.savefig(ROOT / f"results/figures/{name}.{suffix}", dpi=300)
    plt.close(figure)


def main() -> None:
    summary = pd.read_csv(ROOT / "results/tables/tank_detector_spatial_cv_summary.csv")
    predictions = pd.read_csv(ROOT / "data/private/tanks/tank_detector_predictions_private.csv")
    features = pd.read_csv(ROOT / "data/private/tanks/tank_features_30m.csv")
    manifest = pd.read_csv(ROOT / "data/private/tanks/tank_sample_manifest.csv")
    averaged = predictions.groupby(["sample_id", "variant"]).agg(score=("score","mean"), threshold=("threshold","mean"), label=("label","first"), state=("state","first")).reset_index()
    wide = averaged.pivot(index="sample_id", columns="variant", values="score")
    labels = averaged.drop_duplicates("sample_id").set_index("sample_id").label
    decisions = pd.DataFrame(index=wide.index)
    decisions["osm_reference"] = labels
    decisions["model"] = wide.gradient_boosting.ge(.5).astype(int)
    decisions["jrc"] = wide.jrc_occurrence.ge(50).astype(int)
    decisions["ndwi"] = wide.ndwi_threshold.ge(0).astype(int)
    agreement = []
    for left in decisions.columns:
        for right in decisions.columns:
            agreement.append({"layer_a":left,"layer_b":right,"agreement":float((decisions[left]==decisions[right]).mean()),
                              "cohen_kappa":float(cohen_kappa_score(decisions[left], decisions[right]))})
    pd.DataFrame(agreement).to_csv(ROOT / "results/tables/tank_multisource_agreement.csv", index=False)

    model_score = wide.gradient_boosting.rename("model_score")
    model_sd = predictions[predictions.variant.eq("gradient_boosting")].groupby("sample_id").score.std().rename("model_sd")
    candidates = manifest[manifest.label.eq(0)].merge(model_score, on="sample_id").merge(model_sd, on="sample_id").merge(
        features[["sample_id","jrc_occurrence","post_mndwi"]], on="sample_id", how="left")
    candidates["latitude_10km"] = (candidates.latitude / .1).round() * .1
    candidates["longitude_10km"] = (candidates.longitude / .1).round() * .1
    candidates["cell_id_10km"] = [hashlib.sha256(f"{s}-{lat:.1f}-{lon:.1f}".encode()).hexdigest()[:12] for s,lat,lon in zip(candidates.state,candidates.latitude_10km,candidates.longitude_10km)]
    public = candidates.groupby(["state","cell_id_10km","latitude_10km","longitude_10km"]).agg(
        model_score=("model_score","max"), uncertainty_sd=("model_sd","mean"),
        jrc_occurrence=("jrc_occurrence","max"), post_mndwi=("post_mndwi","max"), sampled_points=("sample_id","count")).reset_index()
    public["scope"] = "pilot sampled controls only; not statewide detection"
    public.sort_values("model_score",ascending=False).head(200).to_csv(ROOT / "results/tables/tank_pilot_candidates_generalized.csv", index=False)

    figure, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    plot = summary.sort_values("f1")
    axes[0].barh(plot.variant.str.replace("_"," "), plot.f1, color="#297a78")
    axes[0].set_xlim(0,1); axes[0].set_xlabel("Mean F1 across spatial folds")
    axes[0].set_title("Reference classification (not antiquity)")
    matrix = pd.DataFrame(agreement).pivot(index="layer_a",columns="layer_b",values="agreement")
    image = axes[1].imshow(matrix, vmin=0, vmax=1, cmap="Blues")
    axes[1].set_xticks(range(len(matrix)), matrix.columns, rotation=35, ha="right")
    axes[1].set_yticks(range(len(matrix)), matrix.index)
    axes[1].set_title("Pairwise multi-source agreement")
    figure.colorbar(image, ax=axes[1], fraction=.046)
    save(figure, "tank_detector_and_agreement")


if __name__ == "__main__":
    main()
