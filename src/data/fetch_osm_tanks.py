"""Fetch OSM tank/reservoir reference centroids under ODbL 1.0."""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
HEADERS = {"User-Agent": "LostScape-South/1.0 (+https://github.com/haarikaalla/lostscape-south)"}


def request(query: str) -> dict:
    for attempt in range(4):
        try:
            response = requests.post(ENDPOINTS[attempt % 2], data={"data": query}, headers=HEADERS, timeout=300)
            if response.status_code == 200:
                return response.json()
        except requests.RequestException:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError("Overpass failed after four attempts")


def main() -> None:
    grid = pd.read_csv(ROOT / "data/private/model_table.csv")
    rows = []
    coverage = []
    for state_file, group in grid.groupby("feature_file"):
        state = state_file.removeprefix("features_5km_").removesuffix(".csv").replace("_", " ").title()
        south, west, north, east = group.latitude.min()-.05, group.longitude.min()-.05, group.latitude.max()+.05, group.longitude.max()+.05
        query = f'''[out:json][timeout:240];(
          nwr[water=reservoir]({south},{west},{north},{east});
          nwr[landuse=reservoir]({south},{west},{north},{east});
          nwr[natural=water][name~"(tank|eri|kere|kulam|cheruvu|samudram)",i]({south},{west},{north},{east});
          nwr[man_made~"^(reservoir_covered|water_works)$"]({south},{west},{north},{east});
        );out center tags qt;'''
        data = request(query)
        count = 0
        for item in data["elements"]:
            center = item.get("center", item)
            if "lat" not in center:
                continue
            tags = item.get("tags", {})
            rows.append({"osm_type": item["type"], "osm_id": item["id"], "state_bbox": state,
                         "lat": center["lat"], "lon": center["lon"], "name": tags.get("name", ""),
                         "water": tags.get("water", ""), "landuse": tags.get("landuse", ""),
                         "natural": tags.get("natural", ""), "man_made": tags.get("man_made", ""),
                         "source": "OpenStreetMap", "age_status": "unknown age"})
            count += 1
        coverage.append({"state": state, "osm_reference_objects": count, "access_date": date.today().isoformat()})
        print(state, count, flush=True)
    references = pd.DataFrame(rows).drop_duplicates(["osm_type", "osm_id"])
    private = ROOT / "data/private/tanks"; private.mkdir(parents=True, exist_ok=True)
    references.to_csv(private / "osm_tank_references_private.csv", index=False)
    pd.DataFrame(coverage).to_csv(ROOT / "results/tables/tank_reference_coverage.csv", index=False)
    (private / "osm_metadata.json").write_text(json.dumps({"source":"OpenStreetMap via Overpass API", "license":"ODbL 1.0",
        "access_date":date.today().isoformat(), "query_scope":"reservoir tags plus tank/eri/kere/kulam/cheruvu/samudram names",
        "records":len(references), "public_coordinates":"not released pending privacy/licence decision"}, indent=2))
    print({"unique_references": len(references)})


if __name__ == "__main__":
    main()
