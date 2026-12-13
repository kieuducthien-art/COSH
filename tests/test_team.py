"""Shared Double-DQN, assignment, door capacity and held-out comparisons."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from experiments.run_p4_fire_benchmark import settings
from experiments.run_p5c import HISTORY, PARAMS, RESULTS, SELECTED, WEIGHTS, evaluate_team
from experiments.tune_p5c import VALIDATION
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.team import AUTO, MATCH, TEAM_FEATURES, allocation, door_limit
from src.simulation.fleet import shift_case


def test_joint_allocation_saves_contested_slot_for_second_robot():
    a = SimpleNamespace(slot=(1, 1, 1), face=(1, 2))
    b = SimpleNamespace(slot=(9, 1, 1), face=(9, 2))
    home = SimpleNamespace(slot=None)
    offers = [[(a, 5, 0), (b, 4, 1)], [(a, 7, 0), (home, 0, 1)]]
    assert [action for action, _, _ in allocation(offers, .18)] == [b, a]


def test_door_limit_at_each_threshold():
    edges = [7, 13, 19]
    for d, cap in [(0, 0), (7, 0), (8, 1), (13, 1), (14, 2), (19, 2), (20, 3)]:
        assert door_limit(d, 3, edges) == cap
        assert door_limit(d, 1, edges) == min(1, cap)


def test_training_and_selection_are_separate_from_evaluation():
    train, valid, test = map(pd.read_csv, (HISTORY, VALIDATION, RESULTS))
    assert train.seed.is_unique and set(train.robots) == {3}
    assert train.updates.iloc[-1] > 0 and train.transitions.sum() >= train.updates.iloc[-1]
    assert set(train.seed).isdisjoint(valid.seed)
    assert set(test.seed).isdisjoint(set(train.seed) | set(valid.seed))
    cfg = json.loads(PARAMS.read_text(encoding="utf8"))
    hp = json.loads(SELECTED.read_text(encoding="utf8"))
    for policy, grid, choice in [(MATCH, "assignment_grid", [hp["productivity"], hp["crowding"]]),
                                 (AUTO, "limit_grid", hp["door_distances"])]:
        scores = valid[valid.policy == policy].groupby("candidate").net.mean()
        assert cfg[grid][scores.idxmax()] == choice


@pytest.mark.parametrize("zone,seed", [("far", 4), ("near", 7)])
def test_reproduce_fleet_from_checkpoint(zone, seed):
    cfg, layouts = settings()
    hp = json.loads(SELECTED.read_text(encoding="utf8"))
    model = DoubleDQN.load(WEIGHTS)
    assert model.online[0].shape == (len(TEAM_FEATURES), 64)
    case = shift_case(layouts[0], cfg, seed, zone, 120)
    result = evaluate_team(case, zone, AUTO, model, hp, 3)
    records = pd.read_csv(RESULTS).set_index(["width", "fire", "seed", "robots", "policy"])
    row = records.loc[(60, zone, seed, 3, AUTO)]
    assert all(row[k] == result["metrics"][k] for k in row.index if k != "delta_vs_4c")
    if zone == "near":
        assert result["limits"][18] == [13, 1, [0]]
    else:
        assert result["metrics"]["limited_ticks"] == 0
