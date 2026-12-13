"""End-to-end checks on the paired fill and delivery experiment."""

from itertools import combinations
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments.run_p5d import read_web
from experiments.run_p5i import (
    HISTORY,
    KEY,
    POLICY,
    RESULTS,
    STRESS,
    VALID,
    WEB,
    deployed,
    evaluate,
    make_case,
    previous,
    ranking,
)
from experiments.solo_p5i import OUTPUT, options, profiles, select
from experiments.train_p5i import initial, models, settings
from experiments.tune_p5i import TABLE, rank
from src.planners.rl_dqn.paired import routes, tours


def test_full_basket_and_putaway_deadlines(monkeypatch):
    # Straight aisle, one putaway along the route, three picks, one tick per lift.
    monkeypatch.setattr(
        "src.planners.rl_dqn.paired.steps", lambda grid, p: [abs(i - p[1]) for i in range(5)]
    )

    def stop(i):
        return SimpleNamespace(
            face=(0, i), slot=i, steps=i, lift=1, home=i, value=20 if i == 1 else 40
        )

    jobs = list(map(stop, range(1, 5)))
    basket = SimpleNamespace(free=3)
    r = SimpleNamespace(
        grid=SimpleNamespace(cols=5),
        plan_config=settings(),
        tick=0,
        limit=12,
        case=SimpleNamespace(items={2, 3, 4}, incoming={1}),
        home={0: 0},
        position=0,
        mode="queue",
        margins={2: 100, 3: 100, 4: 100},
        run=SimpleNamespace(pick=SimpleNamespace(basket=basket)),
    )
    assert tours(r, jobs)[0][1:] == (140, 12, 3, 1)
    r.limit = 11
    assert tours(r, jobs)[0][3] == 2
    r.limit = 12
    r.margins[2] = settings()["fire_buffer"]
    assert tours(r, jobs)[0][3] == 2
    basket.free = 1
    assert max(e[3] for e in tours(r, jobs)) == 1
    assert tours(r, jobs[:1])[0][1:] == (20, 3, 0, 3)
    assert routes(20, 3).shape == (3, 20 + 20 * 19 + 20 * 19 * 18)


def test_independent_seeds_and_weights():
    train, val, main, extra = map(pd.read_csv, (HISTORY, VALID, RESULTS, STRESS))
    solo = pd.read_csv(OUTPUT)
    for key, group in solo.groupby(["width", "fire"]):
        assert profiles()[key] == options[select(group)]
    tune = pd.read_csv(TABLE)
    assert rank(tune).index[0] == deployed(1)["detour_penalty"]
    for a, b in combinations((train, val, main, extra, tune, solo), 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert set(extra.seed) == set(range(104000, 104010))
    assert train.groupby(["robots", "mixed"]).size().eq(60).all()
    assert ranking(val).index[0] == 240
    for key, net in initial().items():
        assert train[key].sum() > 0
        assert not np.array_equal(models()[key].online[0], net.online[0])
    assert np.any(models()["assignment"].online[0][37:] != 0)


def test_comparison():
    main, extra = map(pd.read_csv, (RESULTS, STRESS))
    prior = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])

    def baseline(df):
        return df[df.policy == previous.POLICY].set_index(KEY).sort_index()

    pd.testing.assert_frame_equal(baseline(main), baseline(prior))
    for df, count in [(main, 960), (extra, 160)]:
        assert len(df) == 2 * count and not df.duplicated(KEY).any()
        assert df.groupby(KEY[:-1]).size().eq(2).all()
        active = df[df.policy == POLICY]
        assert active.minimum.min() > 0
        assert active.burned.sum() == active.zero.sum() == active.depleted.sum() == 0
        assert active.idle.mean() < 0.15
        assert active.fills.between(0, 6).all()
        np.testing.assert_allclose(
            active.total, active.delivered + 20 * active.fills - 0.1 * active.mana_used
        )
    mixed = pd.concat([main, extra]).query("mixed")
    solo = mixed[mixed.robots == 1].groupby("policy")[["fills", "delivered"]].mean()
    assert (solo.loc[POLICY] > solo.loc[previous.POLICY]).all()


@pytest.mark.parametrize("mixed", [False, True])
def test_web(mixed):
    d = read_web(WEB[mixed])
    main = pd.read_csv(RESULTS)
    assert len(d["runs"]) == 160 and d["selected"] == 240
    for group, src in [("unseen", pd.read_csv(STRESS)), ("archive", main[main.seed >= 82000])]:
        web = pd.DataFrame(d[group]).set_index(KEY).sort_index()
        expected = src[src.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    frame = main.set_index(KEY)
    for key, run in d["runs"].items():
        w, z, s, n = key.split("/")
        row = frame.loc[(mixed, int(w), z, int(s), int(n), POLICY)]
        for k, v in row.items():
            assert run["metrics"][k] == pytest.approx(v)
        assert min(min(r["energy"]) for r in run["robots"]) == row.minimum
        assert sum(200 - r["energy"][-1] for r in run["robots"]) + row.charged == row.mana_used
        assert all(0 <= a[5] <= 3 and 0 <= a[6] <= a[4] for a in run["bundles"])
        events = [e for r in run["robots"] for e in r["events"]]
        assert sum(v for _, kind, _, v in events if kind == "drop") == row.delivered
        slots = [tuple(slot) for _, kind, slot, v in events if kind == "fill"]
        assert len(slots) == len(set(slots)) == row.fills
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1] == "charge" for f in frames) <= 1
            claims = [tuple(f[5]) for f in frames if f[5]]
            assert len(claims) == len(set(claims))
    for i, zone, s, n in [(0, "far", 2, 1), (1, "near", 62002, 3)]:
        run = evaluate(make_case(i, zone, s, mixed), zone, n)
        saved = d["runs"][f"{run['metrics']['width']}/{zone}/{s}/{n}"]
        assert saved["metrics"] == run["metrics"]
        assert saved["bundles"] == run["bundles"]
