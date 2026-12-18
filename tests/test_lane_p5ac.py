"""5AC.8: the new Q inputs, deployment rules, matched controls and public replay."""

import json
import numpy as np
import pandas as pd
import pytest

from experiments import lane_p5ac as trial, publish_lane_p5ac as export, short_p5ac as screen
from src.planners.rl_dqn.lane_value import ProtectedLaneVehicle, LaneVehicle
from types import SimpleNamespace


def test_compatible_initialization_and_training():
    before = trial.frozen()
    after = trial.training.models()
    original = trial.prior.base.group.models()["assignment"]
    x = np.random.default_rng(42).normal(size=(4, 208))
    np.testing.assert_allclose(before["assignment"].scores(x), original.scores(x[:, :196]))
    assert np.count_nonzero(after["assignment"].online[0][196:]) > 0
    for k, net in after.items():
        assert not np.array_equal(net.online[0], before[k].online[0])
        np.testing.assert_array_equal(net.target[0], net.online[0])
    h = pd.read_csv(trial.training.HISTORY)
    checks = pd.read_csv(trial.training.VALID)
    assert set(h.seed) == set(range(802000, 802384))
    assert all(h[k].sum() > 0 for k in after)
    assert set(checks.seed) == set(range(803000, 803048))
    assert checks.groupby("episode").size().to_dict() == {128: 96, 256: 96, 384: 96}
    assert not checks.duplicated(["episode", "seed", "mixed"]).any()


def test_cancel_a_new_leg_before_losing_the_top_aisle(monkeypatch):
    monkeypatch.setattr(LaneVehicle, "margin", lambda *args: 40)
    p = (0, 103)
    q = (3, 116)
    r = object.__new__(ProtectedLaneVehicle)
    r.__dict__.update(
        run=SimpleNamespace(position=p, tick=19),
        goal=None,
        home={p: 16, q: 6},
        origin=(5, 106),
        top=3,
    )
    assert r.margin(q, 1) < 2
    r.top = 7
    assert r.margin(q, 1) == 40


@pytest.mark.parametrize(
    "seed", [620003, 640050, 640057, 740020, 740150, 750148, 750177, 750188, 760169, 770015, 780113]
)
def test_replay_regressions(seed):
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


def test_control_and_release():
    pairs = export.cohorts()
    assert {k: len(v) for k, v in pairs.items()} == {"known": 15600, "fresh": 2000}
    data, table = export.build(pairs)
    fresh = pairs["fresh"]
    effect = export.paired(fresh)
    ref = export.controls(fresh).set_index(screen.KEY)
    new = fresh[fresh.policy == trial.LABEL].set_index(screen.KEY)
    assert new[screen.FAULTS].eq(0).all().all() and new.minimum.min() > 0
    assert new.transfers.sum() >= new.fulfilled.sum() > 0 and new.reroutes.sum() > 0
    same = new[(~new.exposed.astype(bool)) & new.index.get_level_values("mixed")]
    assert len(same)
    pd.testing.assert_frame_equal(
        same[screen.MEASURES], ref.loc[same.index, screen.MEASURES], check_dtype=False
    )
    assert effect[effect.reference == trial.BEFORE].metric.tolist() == ["delivered", "fills"]
    pd.testing.assert_frame_equal(effect, pd.read_csv(export.INTERVALS), check_dtype=False)
    assert data == json.loads(
        export.WEB.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )
    pd.testing.assert_frame_equal(
        table, pd.read_csv(export.TABLE, dtype={"distance": str}), check_dtype=False
    )
    assert data["fresh"]["all"]["both"]["before"]["mana_used"] == ref.mana_used.sum()
    bad = fresh.copy()
    bad.loc[bad.policy == trial.LABEL, "distance"] = 0
    with pytest.raises(ValueError, match="frozen"):
        export.controls(bad)


def test_replay_values():
    runs = json.loads(
        (export.WEB.parent / "lane-runs.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )["runs"]
    assert set(map(int, runs)) == set(trial.FRESH)
    data = pd.read_csv(trial.TEST).set_index(["seed", "mixed", "policy"])
    for seed, scene in runs.items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == {"5AB", "5AC.8"}
            for name, arm in scene[mode].items():
                row = data.loc[int(seed), mode == "mixed", name + " Double-DQN"]
                assert all(row[k] == pytest.approx(v) for k, v in arm["results"].items())
                if name == "5AC.8":
                    assert len(arm["transfers"]) == row.transfers
                    assert sum(move[4] for move in arm["transfers"]) == row.recovered
