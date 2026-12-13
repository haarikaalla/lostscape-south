from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_generalized_benchmark_is_fixed_four_state_and_coordinate_free() -> None:
    table = pd.read_csv(ROOT / "data/processed/generalized_5km_benchmark.csv.gz")
    assert len(table) == 21732
    assert set(table.state) == {"Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"}
    assert table.public_cell_id.is_unique
    assert set(table.split_random_5fold) == {0, 1, 2, 3, 4}
    required = {"split_block_50km", "split_block_100km", "split_block_225km", "split_state_holdout"}
    assert required.issubset(table.columns)
    forbidden = {"lat", "latitude", "lon", "longitude", "geometry", "wkt", "name", "source_id"}
    assert not forbidden.intersection(column.lower() for column in table.columns)
