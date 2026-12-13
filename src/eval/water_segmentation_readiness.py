"""Audit whether the approved OSM water archive can support segmentation.

This script emits aggregates only. It never publishes object IDs or coordinates and
does not claim that OSM ways/relations are valid closed water polygons until their
geometries have been retrieved and checked.
"""

from __future__ import annotations

from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data/private/tanks/osm_tank_references_state_assigned_private.csv"
TABLE = ROOT / "results/tables/water_segmentation_readiness.csv"
FIGURE = ROOT / "results/figures/water_segmentation_readiness"
GEOMETRIES = ROOT / "data/private/tanks/osm_water_way_geometries_pilot.jsonl"
STATES = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]


def main() -> None:
    data = pd.read_csv(PRIVATE)
    counts = (
        data.groupby(["state", "osm_type"]).size().unstack(fill_value=0)
        .reindex(index=STATES, columns=["node", "way", "relation"], fill_value=0)
    )
    out = counts.reset_index()
    out["total_objects"] = out[["node", "way", "relation"]].sum(axis=1)
    out["potential_polygon_objects"] = out["way"] + out["relation"]
    out["potential_polygon_share"] = out["potential_polygon_objects"] / out["total_objects"]
    verified = pd.DataFrame(json.loads(line) for line in GEOMETRIES.read_text().splitlines())
    verified_counts = verified.groupby("state").closed_polygon_verified.sum()
    out["geometry_pilot_n"] = out.state.map(verified.groupby("state").size()).fillna(0).astype(int)
    out["closed_geometry_verified_n"] = out.state.map(verified_counts).fillna(0).astype(int)
    patches=np.load(ROOT/"data/private/tanks/water_segmentation_patches_64px.npz",allow_pickle=True)
    patch_counts=pd.Series(patches["state"]).value_counts()
    out["raster_mask_n"] = out.state.map(patch_counts).fillna(0).astype(int)
    out["segmentation_status"] = "pilot executed; mapped-water boundaries only"
    out["required_next_gate"] = "independent non-OSM polygon labels and more cloud-free Kerala patches"
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLE, index=False)
    out.to_csv(ROOT / "results/tables_v4/water_segmentation_geometry_audit.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.bar(out.state, out.potential_polygon_objects, label="Way/relation objects")
    ax.bar(out.state, out.node, bottom=out.potential_polygon_objects, label="Node objects")
    for i, row in out.iterrows():
        ax.text(i, row.total_objects + max(out.total_objects) * .015,
                f"{row.potential_polygon_share:.1%} potential", ha="center", fontsize=9)
    ax.set_ylabel("OSM reference objects")
    ax.scatter(range(len(out)),out.closed_geometry_verified_n,color="#0f766e",zorder=3,label="Verified pilot polygons")
    ax.set_title("Water-segmentation evidence: verified OSM boundary pilot")
    ax.legend(frameon=False)
    ax.text(.01, -.23,
            "798/800 sampled way geometries were valid closed polygons; 302 passed imagery/mask gates.\n"
            "These are mapped-water labels of unknown age, not independent archaeological tank labels.",
            transform=ax.transAxes, fontsize=9)
    fig.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(FIGURE.with_suffix(f".{suffix}"), dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
