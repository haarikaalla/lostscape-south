"""Download the materialized private Kerala tank-feature EE asset."""

from pathlib import Path

import ee
import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
ASSET = "projects/lostscape-south-123456/assets/tank_features_kerala_corrected"


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    ee.Initialize(project=cfg["gee"]["project"])
    url = ee.FeatureCollection(ASSET).getDownloadURL(
        filetype="CSV", filename="tank_features_30m_kerala_corrected"
    )
    response = requests.get(url, timeout=300)
    response.raise_for_status()
    destination = ROOT / "data/private/tanks/corrected/tank_features_30m_kerala_corrected.csv"
    destination.write_bytes(response.content)
    print(destination, len(response.content))


if __name__ == "__main__":
    main()
