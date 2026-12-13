import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "LostScape_South_Results_Explorer.ipynb"


def test_results_notebook_is_valid_and_code_compiles() -> None:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    assert code_cells
    for index, cell in enumerate(code_cells):
        compile("".join(cell["source"]), f"notebook-code-cell-{index}", "exec")


def test_results_notebook_references_committed_evidence() -> None:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    source = "\n".join(
        "".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code"
    )
    required_tables = {
        "split_inflation.csv",
        "simulation_real_overlay.csv",
        "source_bias_counts.csv",
        "site_damage_forecast_model_comparison.csv",
        "survey_efficiency_accessibility_summary.csv",
        "tank_detector_spatial_cv_summary.csv",
        "tank_cascade_robustness.csv",
        "negative_results_summary.csv",
    }
    for name in required_tables:
        assert name in source
        assert (ROOT / "results" / "tables" / name).exists()


def test_notebook_has_no_saved_outputs() -> None:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell.get("outputs", []) == []
            assert cell.get("execution_count") is None
