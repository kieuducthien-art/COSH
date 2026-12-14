"""Reproduce reservation decisions, safety margins, model selection and paired statistics."""

from itertools import combinations
import numpy as np
import pandas as pd
import pytest

from experiments.run_p5l import (
    KEY,
    POLICY,
    RESULTS,
    STRESS,
    ABLATION,
    FROZEN,
    WEB,
    read_web,
    evaluate,
    make_case,
    previous,
    probe,
)
from experiments.train_p5l import CONTROL, HISTORY, VALID, initial, models, ranking, settings, goals
from experiments.tune_p5l import TABLE, selected, rank


def test_selection_and_weights():
    train, valid, controls, tune, archive, new = map(
        pd.read_csv, [HISTORY, VALID, CONTROL, TABLE, RESULTS, STRESS]
    )
    for a, b in combinations([train, valid, tune, archive, new], 2):
        assert set(a.seed).isdisjoint(b.seed)
    hp = settings()
    assert set(new.seed) == set(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    assert train.groupby(["robots", "mixed"]).size().eq(60).all()
    for _, sample in valid.groupby("episode"):
        assert set(sample.set_index(KEY[:-1]).index) == set(controls.set_index(KEY[:-1]).index)
    chosen = ranking(valid).index[0]
    assert chosen == 240
    valid.loc[valid.episode == chosen, "burned"] = 1
    assert ranking(valid).index[0] != chosen
    for (n, m), sample in tune.groupby(["robots", "mixed"]):
        best = rank(sample).iloc[0]
        assert selected(n, m) == {z: int(best[z]) for z in ("near", "far")}
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert np.all(initial()["assignment"].online[0][50:] == 0)
    assert np.all(np.any(models()["assignment"].online[0][50:] != 0, axis=1))


def test_paired_metrics_and_reserve():
    old = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])
    main, extra = map(pd.read_csv, [RESULTS, STRESS])

    def controls(data):
        return data[data.policy == previous.POLICY].set_index(KEY).sort_index()

    pd.testing.assert_frame_equal(controls(old), controls(main))
    assert len(main) == 4160 and len(extra) == 960
    data = pd.concat([main, extra])
    assert not data.duplicated(KEY).any() and data.groupby(KEY[:-1]).size().eq(2).all()
    active = data[data.policy == POLICY]
    before = controls(data).reset_index()
    assert active.minimum.min() > before.minimum.min()
    assert (active.minimum < 15).sum() < (before.minimum < 15).sum()
    assert active.burned.sum() == active.zero.sum() == active.depleted.sum() == 0
    assert active.fills.between(0, 6).all() and not active[~active.mixed].fills.any()
    assert active.mana_used.eq(active.active_ticks).all()
    np.testing.assert_allclose(
        active.total, active.delivered + 20 * active.fills - 0.1 * active.mana_used
    )
    assert (goals(active) > goals(before)).all()


def test_frozen_weights():
    data = pd.read_csv(ABLATION)
    test = pd.read_csv(STRESS)
    assert set(data.policy) == {FROZEN, POLICY}
    assert not data.duplicated(KEY).any() and data.groupby(KEY[:-1]).size().eq(2).all()
    observed = data[data.policy == POLICY].set_index(KEY).sort_index()
    actual = test[test.policy == POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(observed, actual[observed.columns])
    sample = probe(make_case(0, "far", settings()["stress_start"], True), "far", 1)
    row = data.set_index(KEY).loc[tuple(sample[name] for name in KEY)]
    for name, value in row.items():
        assert sample[name] == pytest.approx(value)


def test_pilot_failures_rechecked():
    cases = pd.read_csv(RESULTS.parent / "p5l_regressions.csv")
    assert len(cases) == cases.pilot_burned.sum() == 22
    assert cases.burned.sum() == 0 and cases.minimum.min() > 0
    main = pd.read_csv(RESULTS)
    rows = main[main.policy == POLICY].set_index(KEY[:-1])
    for r in cases.itertuples():
        if r.seed >= 134000:
            actual = evaluate(
                make_case(int(r.width == 120), r.fire, r.seed, r.mixed), r.fire, r.robots
            )["metrics"]
        else:
            actual = rows.loc[tuple(getattr(r, k) for k in KEY[:-1])]
        assert actual["burned"] == r.burned and actual["minimum"] == r.minimum


def test_putaway_does_not_strand_vehicle():
    case = make_case(1, "near", 62002, True)
    run = evaluate(case, "near", 1)
    assert run["metrics"]["fills"] > 0 and run["metrics"]["burned"] == 0
    assert run["robots"][0]["frames"][-1][1] == "queue"


@pytest.mark.parametrize("mixed", [True, False])
def test_replays(mixed):
    data = read_web(WEB[mixed])
    assert data["selected"] == 240 and len(data["runs"]) == 160
    main, extra = map(pd.read_csv, [RESULTS, STRESS])
    table = pd.concat([main, extra])
    assert len(data["objectives"]) == 8
    for item in data["objectives"]:
        group = table[
            (table.robots == item["robots"])
            & (table.mixed == item["mixed"])
            & (table.policy == item["policy"])
        ]
        assert len(group) == item["count"] == 640
        for key in ("delivered", "fills"):
            assert group[key].mean() == pytest.approx(item[key])
    for name, source in [("archive", main[main.seed >= 82000]), ("unseen", extra)]:
        web = pd.DataFrame(data[name]).set_index(KEY).sort_index()
        expected = source[source.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    frame = main.set_index(KEY)
    for key, run in data["runs"].items():
        w, z, s, n = key.split("/")
        row = frame.loc[(mixed, int(w), z, int(s), int(n), POLICY)]
        for k, v in row.items():
            assert run["metrics"][k] == pytest.approx(v)
        assert run["reserve"] == data["buffer"] == 19
        for t, i, mana, cost, wait, slack in run["forecasts"]:
            assert mana == run["robots"][i]["energy"][t]
            assert slack == 360 - t - cost - wait
            assert (wait > 0) == (mana < cost + run["reserve"])
        assert min(min(r["energy"]) for r in run["robots"]) == row.minimum
        assert sum(200 - r["energy"][-1] for r in run["robots"]) + row.charged == row.mana_used
        events = [e for r in run["robots"] for e in r["events"]]
        assert sum(e[3] for e in events if e[1] == "drop") == row.delivered
        filled = [tuple(e[2]) for e in events if e[1] == "fill"]
        assert len(filled) == len(set(filled)) == row.fills
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1] == "charge" for f in frames) <= 1
            positions = [tuple(f[0]) for f in frames if f[0]]
            assert len(positions) == len(set(positions))
    for i, z, s, n in [(0, "far", 2, 1), (0, "near", 2, 3), (1, "far", 62007, 3)]:
        run = evaluate(make_case(i, z, s, mixed), z, n)
        saved = data["runs"][f"{run['metrics']['width']}/{z}/{s}/{n}"]
        assert run["metrics"] == saved["metrics"] and run["forecasts"] == saved["forecasts"]
