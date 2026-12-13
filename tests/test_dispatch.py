"""Physical accounting, decision provenance and independent transfer checks for 5D."""
import json

import numpy as np
import pandas as pd
import pytest

from experiments.run_p5d import (AUTO, FIXED, LEARNED, REPLICATION, RESULTS, WEB,
                                 evaluate, inputs, read_web)
from experiments.train_p5d import HISTORY, VALID
from src.simulation.fleet import MANA, Vehicle, shift_case, simulate


def test_depletion_after_200_waits(monkeypatch):
    _, _, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[1], cfg, 0, "far", 210)
    monkeypatch.setattr(Vehicle, "propose", lambda self, policy, forbidden: (self.position, "wait"))
    robot, = simulate(case, "A*", None, 1)
    assert robot.busy == MANA == 200
    assert robot.energy == list(range(200, 0, -1))+[0]*11
    assert robot.delivered == 0 and robot.goal is None
    assert all(f[:2] == [None, "empty"] for f in robot.frames[200:])


def test_disjoint_experiments_and_validation_choice():
    train, val, test = map(pd.read_csv, (HISTORY, VALID, RESULTS))
    assert train.seed.is_unique and set(train.seed).isdisjoint(val.seed)
    assert set(test.seed).isdisjoint(set(train.seed) | set(val.seed))
    data = read_web(WEB)
    assert val.groupby("episode").net.mean().idxmax() == data["selected"]
    assert train.transitions.sum() == len(train)*12
    scores = test.pivot(index=["width", "seed", "fire", "robots"], columns="policy", values="net")
    assert scores.shape == (120, 4) and not scores.isna().any(axis=None)
    pd.testing.assert_frame_equal(pd.DataFrame(data["replication"]),
                                  test[test.seed >= REPLICATION].reset_index(drop=True))


@pytest.mark.parametrize("policy", [FIXED, LEARNED])
def test_reproduce_checkpoint_and_control_trace(policy):
    _, env, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[0], cfg, 3, "near", env["ticks"])
    result = evaluate(case, "near", 3, policy)
    ref = read_web(WEB)["cases"]["60/near/3/3"][policy]
    assert result["metrics"] == ref["metrics"]
    assert result["limits"] == ref["limits"]
    assert json.loads(json.dumps(result["robots"])) == ref["robots"]
    if policy == LEARNED:
        for actual, saved in zip(result["control"], ref["control"], strict=True):
            np.testing.assert_allclose(actual[2], saved[2])
        assert result["limits"][40][2] == [1, 2]
    else:
        assert not result["control"]


def test_all_energy_bars_and_capacity_choices():
    data = read_web(WEB)
    df = pd.read_csv(RESULTS)
    rows = []
    for policies in data["cases"].values():
        for name, run in policies.items():
            row = run["metrics"]
            rows.append(row)
            total = 0
            for robot in run["robots"]:
                left = MANA
                for frame, mana in zip(robot["frames"], robot["energy"], strict=True):
                    assert mana == left
                    if frame[0] and frame[1] not in ("burn", "drop"):
                        left -= 1
                total += MANA-robot["energy"][-1]
            assert row["active_ticks"] == row["mana_used"] == total
            assert row["net"] == pytest.approx(row["delivered"]-100*row["burned"]-.1*total)
            if name == LEARNED:
                assert [s[0] for s in run["control"]] == list(range(0, 120, data["interval"]))
            for t, (distance, cap, recalls) in enumerate(run["limits"]):
                if name == LEARNED:
                    _, choice, values = run["control"][t//data["interval"]]
                    assert cap == choice == np.argmax(values)
                    assert not recalls or t % data["interval"] == 0
                else:
                    assert cap == min(row["robots"], sum(distance > edge for edge in (7, 13, 19)))
                frames = [r["frames"][t] for r in run["robots"]]
                assert sum(bool(f[5]) for f in frames) <= cap
                assert all(frames[i][0] and not frames[i][5] for i in recalls)
    expected = df[(df.seed < REPLICATION) & ~df.policy.isin(["Utility", AUTO])]
    pd.testing.assert_frame_equal(pd.DataFrame(rows), expected.reset_index(drop=True))
