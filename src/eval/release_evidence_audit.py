"""Build a machine-readable evidence scorecard and result-integrity manifest."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
STATES = {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}

ROWS = [
    ("Four-state archaeological ranking", "implemented", 3,
     "Equal-n, macro/state transfer and buffered spatial validation; ranks documented-site susceptibility, not archaeological identity."),
    ("Spatial-validation reality check", "implemented", 3,
     "Random, blocks, buffers, states, clusters, proximity controls and synthetic mechanism tests."),
    ("Survey blind spots", "provisional", 2,
     "Documentation propensity is a proxy; measured survey coverage is unavailable."),
    ("2025–2030 pressure ranking", "provisional", 2,
     "Ranking is backtested; magnitude does not beat persistence and is not actual damage probability."),
    ("Water-reference screening", "implemented", 2,
     "Detects mapped/image-visible water references; does not date tanks."),
    ("DEM cascade proxy", "evidence_level_1", 1,
     "Flow-direction connectivity proxy without gauge or field validation."),
    ("Water segmentation", "limited_pilot", 1,
     "302 OSM-derived Sentinel-2 masks; single-seed LOSO U-Net generally did not beat NDWI; Kerala unreliable."),
    ("Archaeology-water association", "four_state_broad", 2,
     "Broad class passes n>=20 in all states; KA/TN associations and AP/KL nulls. Narrow class remains sparse."),
    ("Cross-sensor water disagreement", "implemented_diagnostic", 2,
     "JRC, Sentinel-2, MNDWI and SAR agreement by state; no layer is independent truth."),
    ("Retrospective cluster recovery", "implemented", 2,
     "Twelve known dense clusters withheld; not prospective discovery."),
    ("Trade/paleo-river reconstruction", "unavailable", 0,
     "No independent verified route or paleo-channel layer ingested."),
    ("Burial cluster-size modelling", "unavailable", 0,
     "No reliable cluster-size labels."),
    ("Prospective discovery verification", "unavailable", 0,
     "No field, expert or independent high-resolution confirmation."),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_four_states() -> None:
    assignment = pd.read_csv(RESULTS / "tables_v3/phase2_assignment_counts.csv")
    if set(assignment.state) != STATES:
        raise RuntimeError(f"Four-state assignment failure: {set(assignment.state)}")
    water = pd.read_csv(RESULTS / "tables/q1_water_validation_geometry.csv")
    observed = set(water.loc[water.design.eq("leave_one_state_out"), "held_out"])
    if observed != STATES:
        raise RuntimeError(f"Four-state water transfer failure: {observed}")


def main() -> None:
    plt.rcParams["svg.hashsalt"] = "lostscape-south-release"
    verify_four_states()
    table = pd.DataFrame(ROWS, columns=["module", "status", "evidence_strength_0_to_3", "evidence_boundary"])
    table["audit_date"] = date.today().isoformat()
    table.to_csv(RESULTS / "tables/release_evidence_scorecard.csv", index=False)

    public_files = sorted(
        path for folder in (ROOT / "data/processed", RESULTS / "tables", RESULTS / "tables_v3", RESULTS / "tables_v4", RESULTS / "figures", RESULTS / "maps")
        for path in folder.glob("*") if path.is_file()
    )
    manifest = {
        "generated": date.today().isoformat(),
        "four_state_gate": "passed",
        "state_names": sorted(STATES),
        "file_n": len(public_files),
        "files": [
            {"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in public_files
        ],
    }
    (RESULTS / "RESULT_INTEGRITY_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")

    colors = {0: "#9ca3af", 1: "#f59e0b", 2: "#0ea5e9", 3: "#047857"}
    plot = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(plot.module, plot.evidence_strength_0_to_3,
            color=[colors[v] for v in plot.evidence_strength_0_to_3])
    ax.set_xlim(0, 3.2); ax.set_xlabel("Evidence strength (0 unavailable – 3 strongest internal validation)")
    ax.set_title("LostScape-South evidence scorecard: capability is not the same as verification")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        metadata = {"CreationDate": None, "ModDate": None} if suffix == "pdf" else ({"Date": None} if suffix == "svg" else {})
        fig.savefig(RESULTS / f"figures/release_evidence_scorecard.{suffix}", dpi=300,
                    bbox_inches="tight", metadata=metadata)
    plt.close(fig)
    print(f"Four-state gate passed; indexed {len(public_files)} public result files")


if __name__ == "__main__":
    main()
