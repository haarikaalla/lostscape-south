"""Fetch OSM major-road vertices and named settlements for accessibility baselines."""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
USER_AGENT = "LostScape-South/1.0 (+https://github.com/haarikaalla/lostscape-south)"


def request(query: str) -> dict:
    error = ""
    for attempt in range(4):
        endpoint = ENDPOINTS[attempt % len(ENDPOINTS)]
        try:
            response = requests.post(
                endpoint,
                data={"data": query},
                headers={"User-Agent": USER_AGENT},
                timeout=300,
            )
            if response.status_code == 200:
                return response.json()
            error = f"{endpoint}: HTTP {response.status_code}"
        except requests.RequestException as exception:
            error = f"{endpoint}: {exception}"
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(error)


def main() -> None:
    table = pd.read_csv(ROOT / "data/private/model_table.csv")
    bboxes = {}
    for state_file, group in table.groupby("feature_file"):
        state = state_file.removeprefix("features_5km_").removesuffix(".csv")
        state = state.replace("_", " ").title()
        bboxes[state] = tuple(
            float(value)
            for value in (
                group.latitude.min() - 0.05,
                group.longitude.min() - 0.05,
                group.latitude.max() + 0.05,
                group.longitude.max() + 0.05,
            )
        )
    road_nodes: dict[int, tuple[float, float]] = {}
    settlements: dict[int, tuple[float, float, str]] = {}
    metadata = []
    for state, (south, west, north, east) in bboxes.items():
        road_query = (
            f'[out:json][timeout:240];(way[highway~"^(motorway|trunk|primary)$"]'
            f"({south},{west},{north},{east});>;);out skel qt;"
        )
        road_data = request(road_query)
        before = len(road_nodes)
        for item in road_data["elements"]:
            if item.get("type") == "node" and "lat" in item:
                road_nodes[int(item["id"])] = (float(item["lat"]), float(item["lon"]))
        settlement_query = (
            f'[out:json][timeout:180];node[place~"^(city|town|village)$"]'
            f"({south},{west},{north},{east});out body qt;"
        )
        settlement_data = request(settlement_query)
        for item in settlement_data["elements"]:
            tags = item.get("tags", {})
            settlements[int(item["id"])] = (
                float(item["lat"]),
                float(item["lon"]),
                str(tags.get("place", "unknown")),
            )
        metadata.append(
            {
                "state_bbox": state,
                "south": south,
                "west": west,
                "north": north,
                "east": east,
                "road_vertices_added": len(road_nodes) - before,
                "settlements_in_response": len(settlement_data["elements"]),
                "access_date": date.today().isoformat(),
            }
        )
        print(state, metadata[-1], flush=True)
    private = ROOT / "data/private/osm_accessibility"
    private.mkdir(parents=True, exist_ok=True)
    road_array = np.asarray(list(road_nodes.values()), dtype=np.float32)
    settlement_array = np.asarray([(x[0], x[1]) for x in settlements.values()], dtype=np.float32)
    np.savez_compressed(private / "osm_accessibility_points.npz", roads=road_array, settlements=settlement_array)
    pd.DataFrame(metadata).to_csv(ROOT / "results/tables/osm_accessibility_coverage.csv", index=False)
    (private / "metadata.json").write_text(
        json.dumps(
            {
                "source": "OpenStreetMap via Overpass API",
                "license": "ODbL 1.0",
                "access_date": date.today().isoformat(),
                "road_filter": "highway=motorway|trunk|primary; vertices approximate road geometry",
                "settlement_filter": "place=city|town|village",
                "road_vertex_count": len(road_nodes),
                "settlement_count": len(settlements),
            },
            indent=2,
        )
    )
    print({"road_vertices": len(road_nodes), "settlements": len(settlements)})


if __name__ == "__main__":
    main()
