"""Audit whether the approved OSM water archive can support segmentation.

This script emits aggregates only. It never publishes object IDs or coordinates and
does not claim that OSM ways/relations are valid closed water polygons until their
geometries have been retrieved and checked.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data/private/tanks/osm_tank_references_state_assigned_private.csv"
TABLE = ROOT / "results/tables/water_segmentation_readiness.csv"
FIGURE = ROOT / "results/figures/water_segmentation_readiness"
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
    out["closed_geometry_verified_n"] = 0
    out["raster_mask_n"] = 0
    out["segmentation_status"] = "blocked: centroid archive has no boundary geometry"
    out["required_next_gate"] = (
        "retrieve approved OSM geometries; validate closed polygons; remove overlaps; "
        "create spatially separated train/validation/test masks"
    )
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLE, index=False)

    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.bar(out.state, out.potential_polygon_objects, label="Way/relation objects")
    ax.bar(out.state, out.node, bottom=out.potential_polygon_objects, label="Node objects")
    for i, row in out.iterrows():
        ax.text(i, row.total_objects + max(out.total_objects) * .015,
                f"{row.potential_polygon_share:.1%} potential", ha="center", fontsize=9)
    ax.set_ylabel("OSM reference objects")
    ax.set_title("Water-segmentation readiness: geometry type, not verified masks")
    ax.legend(frameon=False)
    ax.text(.01, -.23,
            "Ways/relations are candidates for boundary retrieval; they are not assumed to be closed polygons.\n"
            "Current segmentation IoU: unavailable. Stored references contain centroids only.",
            transform=ax.transAxes, fontsize=9)
    fig.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(FIGURE.with_suffix(f".{suffix}"), dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
