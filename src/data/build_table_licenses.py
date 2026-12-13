"""Write a per-table source/licence obligations register."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def classify(name: str) -> tuple[str, str]:
    lower = name.lower()
    if any(token in lower for token in ("tank", "water", "cascade", "osm")):
        return "OSM ODbL 1.0 plus applicable Earth Engine upstream terms", "Attribution and share-alike may apply to OSM-derived database content"
    if any(token in lower for token in ("gee", "landsat", "sentinel", "damage", "worldcover", "macrostrat", "geology")):
        return "Upstream dataset-specific terms; no additional data licence asserted", "See docs/DATA_SOURCES.md"
    if any(token in lower for token in ("label", "inventory", "source", "historical", "settlement", "hampi")):
        return "Mixed-source table; no unified relicensing", "OSM ODbL, Wikidata CC0 and source-specific government terms may apply"
    return "Project-produced aggregate; MIT covers code only", "No additional dataset licence asserted"


def main() -> None:
    paths = (sorted((ROOT / "results/tables").glob("*.csv"))
             + sorted((ROOT / "results/tables_v3").glob("*.csv"))
             + sorted((ROOT / "results/tables_v4").glob("*.csv")))
    rows = []
    for path in paths:
        licence, note = classify(path.name)
        rows.append({"table": str(path.relative_to(ROOT)), "licence_or_terms": licence, "note": note})
    pd.DataFrame(rows).to_csv(ROOT / "results/TABLE_LICENSES.csv", index=False)


if __name__ == "__main__":
    main()
