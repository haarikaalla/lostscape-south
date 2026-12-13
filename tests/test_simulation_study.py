from __future__ import annotations

import yaml

from src.eval.simulation_study import make_landscape, split_indices


def test_simulation_is_seeded_and_preserves_one_to_three_ratio():
    cfg = yaml.safe_load(open("config/simulation_study.yaml"))
    first = make_landscape(cfg, 80.0, 0.8, 100, 12345)
    second = make_landscape(cfg, 80.0, 0.8, 100, 12345)
    assert (first[0] == second[0]).all()
    assert (first[1] == second[1]).all()
    assert first[1].sum() == 100
    assert len(first[1]) == 400


def test_buffer_increases_minimum_train_test_separation():
    cfg = yaml.safe_load(open("config/simulation_study.yaml"))
    x, y, coordinates, _ = make_landscape(cfg, 80.0, 0.0, 100, 99)
    splits = {name: (train, test) for name, train, test in split_indices(y, coordinates, cfg, 99)}
    train, test = splits["blocks_plus_buffer"]
    from scipy.spatial.distance import cdist
    assert cdist(coordinates[train], coordinates[test]).min() > cfg["buffer_km"]
