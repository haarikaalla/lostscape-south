"""Acquire approved Macrostrat tiles and attach small-scale lithology privately.

Macrostrat's currently available coverage for southern India is source 154,
Generalized Geology of the World (scale ``tiny``). It is a sensitivity layer,
not a substitute for GSI 1:50,000 mapping.
"""

from __future__ import annotations

import hashlib
import json
import math
import unicodedata
from datetime import date
from pathlib import Path

import geopandas as gpd
import mercantile
import pandas as pd
import requests
from mapbox_vector_tile import decode
from shapely.geometry import Point, shape
from shapely.ops import transform


ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "data" / "private" / "geology" / "macrostrat"
TABLE = ROOT / "data" / "private" / "model_table.csv"
OUT_TABLE = ROOT / "data" / "private" / "model_table_macrostrat.csv"
PUBLIC_SUMMARY = ROOT / "results" / "tables" / "macrostrat_coverage.csv"
POLYGON_SUMMARY = ROOT / "results" / "tables" / "macrostrat_polygon_resolution.csv"
BOUNDARIES = ROOT / "data" / "raw" / "boundaries_ind_adm1.geojson"
ZOOM = 5
BOUNDS = (73.3, 7.5, 85.6, 20.6)
TILE_TEMPLATE = "https://tiles.macrostrat.org/carto/{z}/{x}/{y}.mvt"
API_DOC = "https://macrostrat.org/api/v2/geologic_units/map"
SOURCE_API = "https://macrostrat.org/api/v2/defs/sources?lat=15.3&lng=76.5"


def _tile_transform(tile: mercantile.Tile, extent: int):
    n = 2**tile.z

    def convert(x: float, y: float, z: float | None = None):
        world_x = (tile.x + x / extent) / n
        # Decoder uses a bottom-left origin by default; Web Mercator tiles use top-left.
        world_y = (tile.y + (extent - y) / extent) / n
        lon = world_x * 360.0 - 180.0
        lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * world_y))))
        return (lon, lat) if z is None else (lon, lat, z)

    return convert


def _download(url: str, path: Path) -> dict[str, object]:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    path.write_bytes(response.content)
    return {
        "url": url,
        "bytes": len(response.content),
        "sha256": hashlib.sha256(response.content).hexdigest(),
    }


def acquire() -> list[dict[str, object]]:
    PRIVATE.mkdir(parents=True, exist_ok=True)
    metadata_path = PRIVATE / "metadata.json"
    cached_tiles = sorted(PRIVATE.glob("tile_*.mvt"))
    if metadata_path.exists() and cached_tiles:
        return json.loads(metadata_path.read_text()).get("tiles", [])
    records: list[dict[str, object]] = []
    for tile in mercantile.tiles(*BOUNDS, zooms=ZOOM):
        url = TILE_TEMPLATE.format(z=tile.z, x=tile.x, y=tile.y)
        path = PRIVATE / f"tile_{tile.z}_{tile.x}_{tile.y}.mvt"
        record = _download(url, path) if not path.exists() else {
            "url": url,
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        records.append({"z": tile.z, "x": tile.x, "y": tile.y, **record})

    api_metadata = requests.get(API_DOC, timeout=60).json()
    source_metadata = requests.get(SOURCE_API, timeout=60).json()
    metadata = {
        "access_date": date.today().isoformat(),
        "license": "CC-BY 4.0",
        "terms_url": "https://www.macrostrat.org/docs/data-services",
        "api_metadata": api_metadata,
        "source_metadata": source_metadata,
        "bounds": BOUNDS,
        "zoom": ZOOM,
        "tiles": records,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2))
    return records


def polygons() -> gpd.GeoDataFrame:
    features: list[dict[str, object]] = []
    for path in sorted(PRIVATE.glob("tile_*.mvt")):
        _, z, x, y = path.stem.split("_")
        tile = mercantile.Tile(int(x), int(y), int(z))
        decoded = decode(path.read_bytes())
        layer = decoded.get("units", {})
        extent = int(layer.get("extent", 4096))
        converter = _tile_transform(tile, extent)
        for item in layer.get("features", []):
            geom = transform(converter, shape(item["geometry"]))
            props = dict(item.get("properties", {}))
            features.append({**props, "geometry": geom})
    if not features:
        raise RuntimeError("Macrostrat returned no unit polygons for the study bounds")
    frame = gpd.GeoDataFrame(features, crs="EPSG:4326")
    if "scale" not in frame:
        frame["scale"] = "tiny"
    # A single map unit is clipped into several vector tiles; retain every tile
    # fragment so coverage is not lost at tile boundaries.
    return frame


def attach() -> pd.DataFrame:
    data = pd.read_csv(TABLE)
    points = gpd.GeoDataFrame(
        data.copy(),
        geometry=[Point(xy) for xy in zip(data["longitude"], data["latitude"])],
        crs="EPSG:4326",
    )
    units = polygons()[
        ["map_id", "source_id", "lith_class1", "lith_type1", "lith", "name", "scale", "geometry"]
    ]
    joined = gpd.sjoin(points, units, how="left", predicate="within")
    joined = joined.sort_index().groupby(level=0, sort=False).first()
    joined = joined.drop(columns=["geometry", "index_right"])
    joined.to_csv(OUT_TABLE, index=False)

    summary = []
    for state_file, group in joined.groupby("feature_file"):
        known = group["lith_class1"].notna()
        summary.append(
            {
                "state": state_file.replace("features_5km_", "").replace(".csv", ""),
                "cells": len(group),
                "cells_with_macrostrat": int(known.sum()),
                "coverage_fraction": float(known.mean()),
                "source_ids": ";".join(map(str, sorted(group.loc[known, "source_id"].dropna().unique()))),
                "reported_scale": ";".join(sorted(group.loc[known, "scale"].dropna().astype(str).unique())),
                "reliability_note": "small-scale sensitivity layer; not local site geology",
            }
        )
    result = pd.DataFrame(summary)
    PUBLIC_SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(PUBLIC_SUMMARY, index=False)
    return result


def polygon_resolution() -> pd.DataFrame:
    units = polygons().dissolve(
        by="map_id",
        aggfunc={"lith_class1": "first", "source_id": "first", "name": "first"},
        as_index=False,
    )
    states = gpd.read_file(BOUNDARIES)
    name_column = next(
        column for column in ("shapeName", "NAME_1", "name") if column in states.columns
    )
    wanted = ["Karnataka", "Andhra Pradesh", "Tamil Nadu", "Kerala"]
    normalized_names = states[name_column].astype(str).map(
        lambda value: "".join(
            character
            for character in unicodedata.normalize("NFKD", value)
            if not unicodedata.combining(character)
        )
    )
    rows: list[dict[str, object]] = []
    for state_name in wanted:
        boundary = states.loc[normalized_names.eq(state_name), "geometry"].union_all()
        subset = units[units.intersects(boundary)].copy()
        clipped = gpd.GeoDataFrame(
            subset.drop(columns="geometry"),
            geometry=subset.geometry.intersection(boundary),
            crs="EPSG:4326",
        )
        clipped = clipped[~clipped.geometry.is_empty].to_crs("EPSG:6933")
        areas = clipped.geometry.area / 1_000_000
        rows.append(
            {
                "state": state_name,
                "polygon_fragments": len(clipped),
                "distinct_map_units": int(clipped["map_id"].nunique()),
                "distinct_lithology_classes": int(clipped["lith_class1"].nunique()),
                "lithology_classes": ";".join(sorted(clipped["lith_class1"].dropna().unique())),
                "median_intersection_area_km2": float(areas.median()),
                "min_intersection_area_km2": float(areas.min()),
                "max_intersection_area_km2": float(areas.max()),
                "source_id": "154",
                "source_scale": "tiny",
            }
        )
    output = pd.DataFrame(rows)
    output.to_csv(POLYGON_SUMMARY, index=False)
    return output


if __name__ == "__main__":
    acquire()
    print(attach().to_string(index=False))
    print(polygon_resolution().to_string(index=False))
