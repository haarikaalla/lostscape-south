import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def test_scorecard_preserves_unavailable_evidence() -> None:
    table = pd.read_csv(ROOT / "results/tables/release_evidence_scorecard.csv")
    assert {"implemented", "provisional", "unavailable"}.issubset(set(table.status))
    assert table.evidence_strength_0_to_3.between(0, 3).all()
    unavailable = table[table.status.eq("unavailable")]
    assert (unavailable.evidence_strength_0_to_3 == 0).all()


def test_integrity_manifest_has_four_state_gate() -> None:
    manifest = json.loads((ROOT / "results/RESULT_INTEGRITY_MANIFEST.json").read_text())
    assert manifest["four_state_gate"] == "passed"
    assert manifest["state_names"] == ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]
    assert manifest["file_n"] > 100
