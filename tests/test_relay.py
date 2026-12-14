"""Stage 5M: safety, paired shifts, exact carton counts and holdout controls."""

from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from experiments.large_p5m import LARGE, choice
from experiments.run_p5d import read_web
from experiments.run_p5m import (
    KEY,
    POLICY,
    RESULTS,
    REGRESSION,
    STRESS,
    ABLATION,
    AUDIT,
    FROZEN,
    WEB,
    controls,
    evaluate,
    make_case,
    previous,
    probe,
    timing,
    overview,
)
from experiments.train_p5m import CONTROL, HISTORY, VALID, initial, models, ranking, settings, goals
from experiments.tune_p5m import TABLE, rank


def test_three_vehicle_training_and_selection():
    train, valid, ref, tune, large, old, new = map(
        pd.read_csv, [HISTORY, VALID, CONTROL, TABLE, LARGE, RESULTS, STRESS]
    )
    for a, b in combinations([train, valid, tune, large, old, new], 2):
        assert set(a.seed).isdisjoint(b.seed)
    hp = settings()
    assert set(new.seed) == set(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    assert train.robots.eq(3).all() and len(train) == 192
    for _, group in valid.groupby("episode"):
        assert set(group.set_index(KEY[:-1]).index) == set(ref.set_index(KEY[:-1]).index)
    assert ranking(valid).index[0] == 192
    assert valid[valid.episode == 192].burned.sum() == 0
    for m in [True, False]:
        assert choice(m) == rank(large[large.mixed == m]).index[0]
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert np.all(initial()["assignment"].online[0][56:] == 0)
    assert np.all(np.any(models()["assignment"].online[0][56:] != 0, axis=1))


def test_archive_and_paired_safety():
    old, new = map(pd.read_csv, [RESULTS, STRESS])
    base = controls().set_index(KEY).sort_index()
    actual = old[old.policy == previous.POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(base, actual[base.columns])
    again = pd.read_csv(REGRESSION)
    assert len(old) == 2560 and len(again) == len(new) == 480
    assert set(again.seed) == set(range(144000, 144030))
    df = pd.concat([old, again, new])
    assert df.robots.eq(3).all()
    assert not df.duplicated(KEY).any() and df.groupby(KEY[:-1]).size().eq(2).all()
    active = df[df.policy == POLICY]
    assert active.minimum.min() >= 18
    assert active.burned.sum() == active.zero.sum() == active.depleted.sum() == 0
    assert active.fills.between(0, 6).all() and not active[~active.mixed].fills.any()
    assert active.mana_used.eq(active.active_ticks).all()
    np.testing.assert_allclose(
        active.total, active.delivered + 20 * active.fills - 0.1 * active.mana_used
    )
    assert (goals(active) > goals(df[df.policy == previous.POLICY])).all()
    far = df[df.mixed & (df.fire == "far")]
    assert len(far) == 880 and far.half.le(far.fills).all() and far.fill_end.between(1, 360).all()
    assert far[far.fills < 6].fill_end.eq(360).all()


def test_hot_dock_after_fill_and_validation():
    for seed in [94001, 141001, 144006, 145006]:
        run = evaluate(make_case(0, "near", seed, True), "near")
        assert run["metrics"]["burned"] == run["metrics"]["zero"] == 0
        assert all(r["frames"][-1][1] == "queue" for r in run["robots"])


def test_separate_hot_dock_audit():
    sample = pd.read_csv(AUDIT)
    assert len(sample) == 80 and sample.fire.eq("near").all()
    assert set(sample.seed) == set(range(146000, 146020))
    assert sample.burned.sum() == sample.zero.sum() == 0
    assert sample.minimum.min() >= 18
    assert not sample.duplicated(KEY).any()
    case = make_case(1, "near", 146012, True)
    actual = evaluate(case, "near")["metrics"]
    assert not actual["burned"] and actual["minimum"] >= 18


def test_network_ablation():
    data = pd.read_csv(ABLATION)
    test = pd.read_csv(STRESS)
    assert set(data.policy) == {FROZEN, POLICY}
    assert not data.duplicated(KEY).any() and data.groupby(KEY[:-1]).size().eq(2).all()
    observed = data[data.policy == POLICY].set_index(KEY).sort_index()
    actual = test[test.policy == POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(observed, actual[observed.columns])
    sample = probe(make_case(0, "far", settings()["stress_start"], True), "far")["metrics"]
    row = data.set_index(KEY).loc[tuple(sample[name] for name in KEY)]
    for name, value in row.items():
        assert sample[name] == pytest.approx(value)


@pytest.mark.parametrize("mixed", [True, False])
def test_replays_and_dashboard(mixed):
    data = read_web(WEB[mixed])
    assert data["selected"] == 192 and len(data["runs"]) == 80
    main, extra = map(pd.read_csv, [RESULTS, STRESS])
    main = pd.concat([main, pd.read_csv(REGRESSION)])
    table = pd.concat([main, extra])
    pd.testing.assert_frame_equal(pd.DataFrame(data["overview"]), pd.DataFrame(overview(table)))
    for name, source in [("archive", main[main.seed >= 82000]), ("unseen", extra)]:
        web = pd.DataFrame(data[name]).set_index(KEY).sort_index()
        expected = source[source.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    frame = main.set_index(KEY)
    for key, run in data["runs"].items():
        w, z, s, n = key.split("/")
        assert n == "3" and len(run["robots"]) == 3
        row = frame.loc[(mixed, int(w), z, int(s), 3, POLICY)]
        for k, v in run["metrics"].items():
            if k not in KEY:
                assert v == pytest.approx(row[k])
        if mixed and z == "far":
            assert timing(run) == {"fill_end": row.fill_end, "half": row.half}
        assert run["reserve"] == (20 if z == "far" and (w == "60" or mixed) else 19)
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
    for i, z, s in [(0, "far", 2), (0, "near", 2), (1, "far", 62007)]:
        run = evaluate(make_case(i, z, s, mixed), z)
        saved = data["runs"][f"{run['metrics']['width']}/{z}/{s}/3"]
        assert run["metrics"] == saved["metrics"] and run["forecasts"] == saved["forecasts"]
