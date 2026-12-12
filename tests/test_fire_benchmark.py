"""Regression tests for trip scoring, Double-DQN separation and paired evaluation."""
import json

import numpy as np
import pandas as pd
import pytest

from experiments.run_p4_fire_benchmark import CHECKPOINT, RESULTS, HYBRID_RESULTS, POLICIES, evaluate, settings
from src.planners.trip import HYBRID, PLANNERS
from src.planners.incremental import DStarLite
from src.planners.base_planner import FreshAStar
from src.planners.rl_dqn.features import encode
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.env_warehouse_fire import FireTrip, Scenario


def test_dashboard_traces_and_decisions():
    payload = (RESULTS.parents[1] / "docs/replays.js").read_text(encoding="utf-8")
    data = json.loads(payload.removeprefix("const warehouseData = ").strip().removesuffix(";"))
    original = pd.read_csv(RESULTS)
    pair = pd.read_csv(HYBRID_RESULTS)
    assert len(pair) == 200
    assert pair.groupby(["map", "seed"]).policy.apply(set).eq({"Double-DQN", HYBRID}).all()

    def control(df):
        return df[df.policy == "Double-DQN"].drop(columns="ms").reset_index(drop=True)
    pd.testing.assert_frame_equal(control(original), control(pair))
    expected = pd.concat([original, pair[pair.policy == HYBRID]]).set_index(
        ["map", "seed", "policy"])
    assert expected.index.is_unique
    assert len(data["traps"]) == 9
    compared = set()
    for layout in data["maps"]:
        assert len(layout["cases"]) == 59
        for index, case in enumerate(layout["cases"]):
            assert set(case["runs"]) == set(POLICIES)
            # The optional sixth entry records a later abort, not the initial choice.
            assert case["hybrid"]["choices"][0][:5] == case["runs"]["Double-DQN"]["choices"][0][:5]
            for policy, run in {**case["runs"], HYBRID: case["hybrid"]}.items():
                ticks = len(run["path"]) - 1
                assert ticks == len(run["modes"]) < len(case["human"])
                assert sum(a["nodes"] for a in run["analysis"]) == run["expanded"]
                assert run["net"] == pytest.approx(run["delivered"] - .1 * ticks
                                                   - 100 * (run["status"] == "burned"))
                for choice, info in zip(run["choices"], run["analysis"], strict=True):
                    assert choice[0] <= info["end"] <= ticks
                    assert ("reason" in info) == (len(choice) == 6)
                    assert ("next" in info) == (info["count"] > 1)
                    if "next" in info:
                        other = info["next"][1]
                        if policy in ("A*", "D* Lite"):
                            assert choice[3] <= other
                        else:
                            assert choice[3] >= other
                if index >= len(data["traps"]):
                    key = (layout["name"], index - len(data["traps"]), policy)
                    compared.add(key)
                    row = expected.loc[key]
                    assert row.ticks == ticks
                    for col in ("net", "expanded", "replans", "delivered", "status"):
                        assert row[col] == run[col]
    assert compared == set(expected.index)


@pytest.mark.parametrize("index,seed", [(0, 15), (1, 47)])
def test_hybrid_changes_only_navigation(index, seed):
    cfg, layouts = settings()
    model = DoubleDQN.load(CHECKPOINT)
    case = Scenario(layouts[index], cfg, seed)
    start = FireTrip(case)
    candidates = start.actions()
    baseline = PLANNERS["Double-DQN"]
    hybrid = PLANNERS[HYBRID]
    ranked = hybrid.rank(start, candidates, model)
    assert ranked == baseline.rank(start, candidates, model)
    goal = ranked[0][0].face
    assert isinstance(baseline.navigator(start.grid, start.position, goal), FreshAStar)
    assert isinstance(hybrid.navigator(start.grid, start.position, goal), DStarLite)
    trip, _ = evaluate(case, HYBRID, model)
    frame = pd.read_csv(HYBRID_RESULTS)
    key = f"{start.grid.cols}×{start.grid.rows}×3"
    row = frame[(frame["map"] == key) & (frame.seed == seed) & (frame.policy == HYBRID)].iloc[0]
    assert trip.score == pytest.approx(row.net)
    assert (trip.status, trip.expanded, trip.tick) == (row.status, row.expanded, row.ticks)
    assert all(p != case.human(t) and start.grid.is_walkable(p) for t, p in enumerate(trip.trace))
    assert all(p == q or q in start.grid.get_neighbors(p) for p, q in zip(trip.trace, trip.trace[1:]))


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
