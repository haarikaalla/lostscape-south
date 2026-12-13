"""Merge completed private tank-feature exports with row-count QA."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    directory = ROOT / "data/private/tanks/corrected"
    frames = []
    qa = []
    for state in ("andhra_pradesh", "karnataka", "kerala", "tamil_nadu"):
        corrected = directory / f"tank_features_30m_{state}_corrected.csv"
        regular = directory / f"tank_features_30m_{state}.csv"
        path = corrected if corrected.exists() else regular
        frame = pd.read_csv(path)
        complete = len(frame) >= 300
        qa.append({"state": state.replace("_", " ").title(), "rows": len(frame), "complete": complete, "file": path.name})
        if complete:
            frames.append(frame)
    pd.DataFrame(qa).to_csv(ROOT / "results/tables/tank_feature_export_qa.csv", index=False)
    output = pd.concat(frames, ignore_index=True)
    output.to_csv(ROOT / "data/private/tanks/tank_features_30m.csv", index=False)
    print(pd.DataFrame(qa).to_string(index=False))


if __name__ == "__main__":
    main()
