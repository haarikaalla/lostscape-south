"""Retrieve a reproducible pilot of already-approved OSM water way geometries.

Raw IDs and coordinates remain private. Public outputs contain aggregate counts only.
The downloader is resumable and deliberately rate-limited.
"""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data/private/tanks"
SOURCE = PRIVATE / "osm_tank_references_state_assigned_private.csv"
OUT = PRIVATE / "osm_water_way_geometries_pilot.jsonl"
ENDPOINTS = (
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
)
HEADERS = {"User-Agent": "LostScape-South/1.0 (+https://github.com/haarikaalla/lostscape-south)"}
PER_STATE = 200
SEED = 20261213


def fetch(ids: list[int]) -> list[dict]:
    """Fetch way geometry from the main read-only OSM API in bounded batches."""
    ways_response = requests.get(
        "https://api.openstreetmap.org/api/0.6/ways",
        params={"ways": ",".join(map(str, ids))}, headers=HEADERS, timeout=120,
    )
    ways_response.raise_for_status()
    root = ET.fromstring(ways_response.content)
    ways: dict[int, dict] = {}
    node_ids: set[int] = set()
    for way in root.findall("way"):
        refs = [int(node.attrib["ref"]) for node in way.findall("nd")]
        node_ids.update(refs)
        ways[int(way.attrib["id"])] = {
            "id": int(way.attrib["id"]), "refs": refs,
            "tags": {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")},
        }
    coordinates: dict[int, tuple[float, float]] = {}
    ordered_nodes = sorted(node_ids)
    for start in range(0, len(ordered_nodes), 400):
        response = requests.get(
            "https://api.openstreetmap.org/api/0.6/nodes",
            params={"nodes": ",".join(map(str, ordered_nodes[start:start + 400]))},
            headers=HEADERS, timeout=120,
        )
        response.raise_for_status()
        for node in ET.fromstring(response.content).findall("node"):
            coordinates[int(node.attrib["id"])] = (float(node.attrib["lon"]), float(node.attrib["lat"]))
    elements = []
    for way in ways.values():
        if all(ref in coordinates for ref in way["refs"]):
            way["geometry"] = [{"lon": coordinates[ref][0], "lat": coordinates[ref][1]} for ref in way["refs"]]
        else:
            way["geometry"] = []
        elements.append(way)
    return elements


def fetch_overpass(ids: list[int]) -> list[dict]:
    query = f'[out:json][timeout:180];way(id:{",".join(map(str, ids))});out geom tags qt;'
    for attempt in range(6):
        try:
            endpoint = ENDPOINTS[attempt % len(ENDPOINTS)]
            response = requests.post(endpoint, data={"data": query}, headers=HEADERS, timeout=240)
            if response.status_code == 200:
                return response.json().get("elements", [])
        except requests.RequestException:
            pass
        time.sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"Overpass failed for batch of {len(ids)} way IDs")


def valid_polygon(element: dict) -> tuple[bool, str, float | None]:
    geometry = element.get("geometry") or []
    if len(geometry) < 4:
        return False, "fewer_than_4_vertices", None
    coords = [(point["lon"], point["lat"]) for point in geometry]
    if coords[0] != coords[-1]:
        return False, "not_closed", None
    polygon = Polygon(coords)
    if not polygon.is_valid:
        return False, "invalid_polygon", None
    if polygon.area <= 0:
        return False, "zero_area", None
    return True, "verified_closed", float(polygon.area)


def main() -> None:
    refs = pd.read_csv(SOURCE)
    ways = refs.loc[refs.osm_type.eq("way"), ["state", "osm_id"]]
    selected = pd.concat([
        group.sample(n=min(PER_STATE, len(group)), random_state=SEED)
        for _, group in ways.groupby("state")
    ], ignore_index=True)
    done: set[int] = set()
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            done.add(int(json.loads(line)["osm_id"]))
    pending = selected.loc[~selected.osm_id.isin(done)]
    state_lookup = dict(zip(selected.osm_id.astype(int), selected.state))
    with OUT.open("a") as handle:
        for start in range(0, len(pending), 50):
            batch = pending.iloc[start : start + 50].osm_id.astype(int).tolist()
            elements = fetch(batch)
            returned = set()
            for element in elements:
                osm_id = int(element["id"]); returned.add(osm_id)
                valid, status, area_degrees2 = valid_polygon(element)
                record = {
                    "osm_id": osm_id,
                    "state": state_lookup[osm_id],
                    "geometry": element.get("geometry", []),
                    "tags": element.get("tags", {}),
                    "closed_polygon_verified": valid,
                    "geometry_status": status,
                    "area_degrees2": area_degrees2,
                    "source": "OpenStreetMap",
                    "license": "ODbL 1.0",
                    "access_date": date.today().isoformat(),
                }
                handle.write(json.dumps(record) + "\n")
            for osm_id in set(batch) - returned:
                handle.write(json.dumps({"osm_id": osm_id, "state": state_lookup[osm_id],
                    "geometry": [], "closed_polygon_verified": False,
                    "geometry_status": "not_returned", "access_date": date.today().isoformat()}) + "\n")
            handle.flush(); print(start, len(batch), flush=True)
            time.sleep(2)


if __name__ == "__main__":
    main()
