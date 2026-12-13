"""Check paired objectives, energy, replay integrity, and validation isolation."""

from itertools import combinations
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments.near_p5j import OPTIONS, rank, settings_near
from experiments.run_p5d import read_web
from experiments.run_p5j import (
    KEY,
    NEAR,
    POLICY,
    RESULTS,
    STRESS,
    WEB,
    evaluate,
    make_case,
    previous,
)
from experiments.train_p5j import CONTROL, HISTORY, VALID, initial, models, ranking, settings
from experiments.tune_p5j import TABLE, calibrated, candidates, ranks
from src.planners.rl_dqn.balanced import BalancedDispatch


def test_basket_opportunity_and_peer_fill():
    cfg = settings_near()
    robot = SimpleNamespace(
        case=SimpleNamespace(items={1}, incoming={2}),
        mana=120,
        tick=60,
        limit=360,
        delivered=30,
        filled=20,
        mode="queue",
    )
    jobs = [SimpleNamespace(slot=k, steps=8, lift=2) for k in (1, 2)]
    est = [(1, 90, 66, 3, 0), (1, 100, 76, 3, 10)]
    agent = BalancedDispatch(models(), cfg, None)
    x = agent.assignment_features(robot, jobs, est, np.zeros((2, 40)))
    assert x.shape == (2, 46)
    np.testing.assert_allclose(x[1, 40:], [-10 / 150, 10 / 200, 44 / 200, 1, 1, 20 / 120])
    alone = agent.adjust_bids(robot, jobs, est, x, np.zeros(2), 10)
    x[:, 21] = 0.5
    shared = agent.adjust_bids(robot, jobs, est, x, np.zeros(2), 10)
    assert shared[0] == alone[0]
    assert shared[1] - alone[1] == pytest.approx(cfg["peer_fill"] * 12 / 22)


def test_disjoint_samples_and_selection():
    train, valid, control, tune, near, archive, new = map(
        pd.read_csv, [HISTORY, VALID, CONTROL, TABLE, NEAR, RESULTS, STRESS]
    )
    for a, b in combinations([train, valid, tune, near, archive, new], 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert set(new.seed) == set(range(114000, 114030))
    assert train.groupby(["robots", "mixed"]).size().eq(60).all()
    for _, sample in valid[valid.mixed].groupby("episode"):
        assert set(sample.set_index(KEY[:-1]).index) == set(control.set_index(KEY[:-1]).index)
    assert ranking(valid).index[0] == 160
    corrupt = valid.copy()
    corrupt.loc[corrupt.episode == 160, "burned"] = 1
    assert ranking(corrupt).index[0] != 160
    for n, group in tune.groupby("robots"):
        best = ranks(group).iloc[0]
        for zone in ["near", "far"]:
            assert calibrated(n, zone) == {**settings(n), **candidates(n, zone)[int(best[zone])]}
    assert settings_near() == {**calibrated(3, "near"), **OPTIONS[int(rank(near).index[0])]}
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert np.all(np.any(models()["assignment"].online[0][40:] != 0, axis=1))


def test_5i_unchanged_and_joint_gains():
    old = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])
    main, extra = map(pd.read_csv, [RESULTS, STRESS])

    def controls(data):
        return data[data.policy == previous.POLICY].set_index(KEY).sort_index()

    pd.testing.assert_frame_equal(controls(old), controls(main))
    assert len(main) == 2240 and len(extra) == 960
    df = pd.concat([main, extra])
    assert not df.duplicated(KEY).any() and df.groupby(KEY[:-1]).size().eq(2).all()
    active = df[df.policy == POLICY]
    assert active.minimum.min() > 0
    assert active.burned.sum() == active.zero.sum() == active.depleted.sum() == 0
    assert active.fills.between(0, 6).all() and not active[~active.mixed].fills.any()
    np.testing.assert_allclose(
        active.total, active.delivered + 20 * active.fills - 0.1 * active.mana_used
    )
    for n in (1, 3):
        group = df[df.mixed & (df.robots == n)]
        assert len(group) == 800
        means = group.groupby("policy")[["fills", "delivered"]].mean()
        assert (means.loc[POLICY] > means.loc[previous.POLICY]).all()


@pytest.mark.parametrize("mixed", [True, False])
def test_web_and_real_shifts(mixed):
    data = read_web(WEB[mixed])
    assert data["selected"] == 160 and len(data["runs"]) == 160
    assert data["scene"]["policies"] == [previous.POLICY, POLICY]
    main = pd.read_csv(RESULTS)
    for name, source in [("archive", main[main.seed >= 82000]), ("unseen", pd.read_csv(STRESS))]:
        web = pd.DataFrame(data[name]).set_index(KEY).sort_index()
        expected = source[source.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    frame = main.set_index(KEY)
    for key, run in data["runs"].items():
        w, z, s, n = key.split("/")
        row = frame.loc[(mixed, int(w), z, int(s), int(n), POLICY)]
        for k, v in row.items():
            assert run["metrics"][k] == pytest.approx(v)
        assert min(min(r["energy"]) for r in run["robots"]) == row.minimum
        assert sum(200 - r["energy"][-1] for r in run["robots"]) + row.charged == row.mana_used
        events = [e for r in run["robots"] for e in r["events"]]
        assert sum(e[3] for e in events if e[1] == "drop") == row.delivered
        filled = [tuple(e[2]) for e in events if e[1] == "fill"]
        assert len(filled) == len(set(filled)) == row.fills
        assert run["fireRecalls"] == [s[:2] for s in run["safety"]]
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1] == "charge" for f in frames) <= 1
            claims = [tuple(f[5]) for f in frames if f[5]]
            assert len(claims) == len(set(claims))
    for i, z, s, n in [(0, "far", 2, 1), (0, "near", 2, 3), (1, "far", 62007, 3)]:
        run = evaluate(make_case(i, z, s, mixed), z, n)
        saved = data["runs"][f"{run['metrics']['width']}/{z}/{s}/{n}"]
        assert run["metrics"] == saved["metrics"] and run["bundles"] == saved["bundles"]
