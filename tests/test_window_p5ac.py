"""5AC.7: guard late dispatches and reconcile every published run."""

import json
from types import SimpleNamespace
import pandas as pd
import pytest
from experiments import window_p5ac as trial, publish_window_p5ac as export, short_p5ac as screen
from src.planners.rl_dqn import window


@pytest.mark.parametrize(
    "tick,home,position,goods",
    [
        (0, 27, 0, [(4, 110)]),
        (8, 24, 10, [(15, 109)]),
        (27, 15, 20, [(16, 111)]),
    ],
)
def test_prevent_deep_extension(monkeypatch, tick, home, position, goods):
    r = object.__new__(window.WindowVehicle)
    end = (12, 116)
    r.__dict__.update(
        goal=None,
        plan_config={},
        run=SimpleNamespace(position=(0, 119), tick=tick),
        exit=(0, 119),
        case=SimpleNamespace(goods=goods),
        origin=(8, 110),
        home={end: home, (0, 119): position},
        gap=7,
        grid=None,
        heading=None,
    )
    monkeypatch.setattr(window.ShortVehicle, "margin", lambda *args: 99)
    monkeypatch.setattr(window, "straight", lambda *args: (0, None, [(0, 118)] * 10))
    assert r.margin(end, 2) < 2


@pytest.mark.parametrize(
    "seed", [710099, 730100, 740074, 740199, 760047, 760060, 760141, 770015, 770175]
)
def test_previous_burn_cases(seed):
    actual = pd.DataFrame(trial.trial(seed)[0])
    expected = pd.read_csv(trial.CHECK)
    cols = [
        *screen.KEY,
        *screen.MEASURES,
        *screen.FAULTS[2:],
        "minimum",
        "boosts",
        "transfers",
        "fulfilled",
        "recovered",
    ]
    assert actual[screen.FAULTS].eq(0).all().all()
    pd.testing.assert_frame_equal(
        actual[cols],
        expected[expected.seed == seed][cols].reset_index(drop=True),
        check_dtype=False,
    )


def test_release():
    cohorts = export.cohorts()
    assert {k: len(v) for k, v in cohorts.items()} == {"known": 13600, "fresh": 2000}
    for frame in cohorts.values():
        current = frame[frame.policy == trial.LABEL]
        assert current[screen.FAULTS].eq(0).all().all()
        assert current.minimum.min() > 0
        assert current.transfers.sum() >= current.fulfilled.sum() > 0
        assert current.reroutes.sum() > 0
    data, table = export.build(cohorts)
    assert data == json.loads(
        export.WEB.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )
    pd.testing.assert_frame_equal(
        table, pd.read_csv(export.TABLE, dtype={"distance": str}), check_dtype=False
    )
    stats = export.paired(cohorts["fresh"])
    pd.testing.assert_frame_equal(stats, pd.read_csv(export.INTERVALS), check_dtype=False)
    duplicate = cohorts["fresh"].copy()
    duplicate.loc[duplicate.policy == trial.LABEL, "mana_used"] += 1
    with pytest.raises(ValueError, match="Energy"):
        export.previous.validate(duplicate, trial.FRESH, export.ORDER, trial.LABEL)


def test_pair_replays():
    runs = json.loads(
        (export.WEB.parent / "window-runs.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )["runs"]
    assert set(map(int, runs)) == set(trial.FRESH)
    data = pd.read_csv(trial.TEST).set_index(["seed", "mixed", "policy"])
    for seed, scene in runs.items():
        for mode in ["pick", "mixed"]:
            assert set(scene[mode]) == {"5AB", "5AC.7"}
            for name, arm in scene[mode].items():
                row = data.loc[int(seed), mode == "mixed", name + " Double-DQN"]
                assert all(row[k] == pytest.approx(v) for k, v in arm["results"].items())
                if name == "5AC.7":
                    assert len(arm["transfers"]) == row.transfers
                    assert sum(move[4] for move in arm["transfers"]) == row.recovered
