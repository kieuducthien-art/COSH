"""Regression tests for trip scoring, Double-DQN separation and paired evaluation."""
import numpy as np
import pandas as pd
import pytest

from experiments.run_p4_fire_benchmark import CHECKPOINT, RESULTS, POLICIES, evaluate, settings
from src.planners.rl_dqn.features import encode
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.env_warehouse_fire import FireTrip, Scenario


def test_online_selects_and_target_evaluates():
    model = DoubleDQN(hidden=2)
    for p in model.online:
        p.fill(0)
    model.online[0][:2] = np.eye(2)
    model.online[2][:] = [1, 2]
    model.sync()
    model.target[2][:] = [10, 4]
    x = np.eye(21)[:2]
    assert model.bootstrap(x) == 4
    assert model.bootstrap([]) == 0
    model.learn([(x[0], 1, x)], .99, .001)
    assert model.scores(x)[0] > 1
    assert list(model.scores(x, target=True)) == [10, 4]


def test_paired_outcomes():
    frame = pd.read_csv(RESULTS)
    cfg, _ = settings()
    assert len(frame) == len(POLICIES) * 2 * cfg["test_seeds"]
    assert frame.seed.max() < cfg["train_start"]
    assert frame.groupby(["map", "seed"]).policy.apply(set).eq(set(POLICIES)).all()
    assert (frame[frame.status != "delivered"].delivered == 0).all()
    assert np.allclose(frame.net, frame.delivered - 100 * (frame.status == "burned")
                       - cfg["time_cost"] * frame.ticks)


@pytest.mark.parametrize("index", [0, 1])
def test_replay_on_real_layout(index):
    cfg, layouts = settings()
    model = DoubleDQN.load(CHECKPOINT)
    case = Scenario(layouts[index], cfg, 7)
    env = FireTrip(case)
    assert encode(env, env.actions()).shape[1] == 21
    assert {slot[2] for slot in case.items} == {1, 2, 3}
    expected = pd.read_csv(RESULTS)
    grid = env.grid
    key = f"{grid.cols}×{grid.rows}×3"
    for name in POLICIES:
        result, _ = evaluate(case, name, model)
        row = expected[(expected["map"] == key) & (expected.seed == 7)
                       & (expected.policy == name)].iloc[0]
        assert result.score == pytest.approx(row.net)
        assert result.tick == row.ticks and result.expanded == row.expanded
        assert result.status == row.status
        assert all(grid.is_walkable(p) and p != case.human(t) for t, p in enumerate(result.trace))
        assert all(a == b or b in grid.get_neighbors(a)
                   for a, b in zip(result.trace, result.trace[1:]))
        if result.delivered:
            assert result.position == result.exit and result.run.pick.basket.free == 3
        assert result.run.memory[case.stockout].qty == 0
