"""5T: reproducible splits, paired accounting and pedestrian interlocks."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5t import (
    ABLATION,
    CHECK,
    HOLDOUT,
    KEY,
    POLICY,
    RESULTS,
    REGRESSION,
    STRESS,
    ROOT,
    DEV,
    FRESH,
    evaluate,
    overview,
    old,
    prev,
    make_case,
)
from experiments.train_p5t import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5t import TUNING
from src.simulation.pedestrians import nearby


def test_routes_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    assert len(history) == HP["episodes"] == 192
    assert ranking(valid).index[0] == 128
    assert set(history.seed).isdisjoint(valid.seed)
    assert set(HOLDOUT).isdisjoint(
        set(history.seed) | set(valid.seed) | set(tune.seed) | set(DEV) | set(STRESS)
    )
    assert set(DEV).isdisjoint(STRESS)
    assert set(DEV) <= set(tune.seed) <= set(DEV) | set(STRESS)
    for head, net in initial().items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert initial()["assignment"].online[0].shape == (118, 64)
    assert not initial()["assignment"].online[0][110:].any()
    assert models()["assignment"].online[0][110:].any()
    main = pd.read_csv(RESULTS)
    ref = pd.read_csv(prev.CHECK)
    ref = ref[ref.policy != prev.prev.prev.prev.POLICY]

    def keyed(df):
        return df[df.seed.isin(DEV)].set_index(KEY).sort_index()

    control = keyed(main[main.policy != POLICY])
    pd.testing.assert_frame_equal(keyed(ref), control[ref.columns.drop(KEY)], check_dtype=False)
    chosen = pd.concat(
        [tune[(tune.mixed == m) & (tune.policy == HP["selected_t"][int(m)])] for m in (False, True)]
    )
    actual = keyed(main[main.policy == POLICY])
    pd.testing.assert_frame_equal(keyed(chosen.assign(policy=POLICY)), actual, check_dtype=False)


@pytest.mark.parametrize(
    "file,seeds", [(RESULTS, DEV), (CHECK, HOLDOUT), (REGRESSION, STRESS), (ABLATION, FRESH)]
)
def test_routes_pairs(file, seeds):
    d = pd.read_csv(file)
    assert set(d.seed) == set(seeds) and not d.duplicated(KEY).any()
    policies = (
        {POLICY, "5T frozen 5S"}
        if file == ABLATION
        else {POLICY, prev.POLICY, prev.prev.POLICY, old.POLICY}
    )
    assert set(d.policy) == policies and len(d) == len(seeds) * 2 * len(policies)
    assert d.groupby(KEY[:-1]).distance.nunique().eq(1).all()
    assert (d.width.eq(120) & d.robots.eq(3) & d.fire.eq("near")).all()
    assert d.fills.between(0, 6).all() and not d.loc[~d.mixed, "fills"].any()
    assert d.mana_used.eq(d.active_ticks + d.turn_cost).all()
    np.testing.assert_allclose(
        d.total, d.delivered + 20 * d.fills - 100 * d.burned - 0.1 * d.mana_used
    )
    assert (d.departures == d.returns + d.unfinished).all()
    assert (d.returns >= d.multi + d.empty_returns).all()
    assert (d.paired <= d.multi).all() and (d.paired <= d.fills).all()
    q = d[d.policy == POLICY]
    assert q.minimum.min() >= 22
    assert not q[["burned", "zero", "depleted"]].to_numpy().any()
    assert q.reroutes.sum() > 0 and q.detections.ge(q.close).all()


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_routes_replay(mode):
    src = (ROOT / f"docs/routes-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    full = overview(main, check, stress)
    for key, historic in [("history", True), ("overview", False)]:
        assert data[key] == [
            r for r in full if (r["policy"] in {old.POLICY, prev.prev.POLICY}) == historic
        ]
    assert len(data["archive"]) == 160 and len(data["unseen"]) == 2 * len(HOLDOUT)
    mixed = mode == "mixed"
    ref = (
        check[(check.mixed == mixed) & check.policy.isin([POLICY, prev.POLICY])]
        .set_index(KEY)
        .sort_index()
    )
    web = pd.DataFrame(data["unseen"]).set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(web, ref[web.columns], check_dtype=False)
    rows = main.set_index(KEY)
    for scene in data["scene"]["maps"][0]["cases"]:
        seed = scene["seed"]
        people = scene["people"]
        assert all(len(group) == 5 for group in people)
        for view in [data, data["baseline"]]:
            replay = view["runs"][f"120/near/{seed}/3"]
            metrics = replay["metrics"]
            expected = rows.loc[(seed, mixed, view["policy"])]
            assert all(
                metrics[k] == expected[k]
                for k in [
                    "delivered",
                    "fills",
                    "mana_used",
                    "total",
                    "reroutes",
                    "empty_returns",
                    "multi",
                    "paired",
                ]
            )
            for i, bot in enumerate(replay["robots"]):
                assert len(bot["energy"]) == 361 and min(bot["energy"]) >= 22
                for t, frame in enumerate(bot["frames"]):
                    pos = frame[0]
                    if pos is None:
                        continue
                    assert pos not in people[t]
                    assert all(pos != other["frames"][t][0] for other in replay["robots"][:i])
                    if t:
                        assert not any(
                            pos == a and bot["frames"][t - 1][0] == b
                            for a, b in zip(people[t - 1], people[t])
                        )
            for t, i, original, chosen, path in replay.get("diversions", []):
                frames = replay["robots"][i]["frames"]
                assert original != chosen == path[0] == frames[t + 1][0]
                assert path[-1] == data["scene"]["maps"][0]["exit"]
                assert not nearby(frames[t][0], people[t])
            for t, i, first, tail in replay.get("bundlesS", []):
                assert 1 <= len(tail) <= 2
                assert len({tuple(p) for p in [first, *tail]}) == 1 + len(tail)
                assert 0 <= t < 360 and 0 <= i < 3
            for t, i, old_face, new_face in replay.get("faceChanges", []):
                assert old_face != new_face
                assert 0 < t < 360 and 0 <= i < 3
            for t, i, seen, before, step, path in replay["avoidance"]:
                frames = replay["robots"][i]["frames"]
                assert nearby(frames[t][0], people[t]) == tuple(seen)
                assert step == path[0] == frames[t + 1][0] and step != before
    assert evaluate(make_case(data["example"], mixed))["metrics"]["reroutes"] > 0


def test_escape_chooses_clearer_shortest_path(monkeypatch):
    from types import SimpleNamespace as Obj
    import src.planners.rl_dqn.routes as planner

    start, unsafe, safe, end = (1, 0), (1, 1), (0, 0), (0, 1)
    monkeypatch.setattr(
        planner, "graph", lambda _: {start: [unsafe, safe], unsafe: [end], safe: [end]}
    )
    r = Obj(
        grid=None,
        exit=end,
        home={start: 2, unsafe: 1, safe: 1, end: 0},
        escape_cache={},
        front=Obj(field={start: 6, safe: 5, unsafe: 1}),
    )
    slack, fee, path = planner.escape(r, start, None, 5)
    assert path == (safe, end) and slack == 24 and fee == 0.5
    assert planner.escape(r, start, None, 4)[0] == 19


def test_failed_pilot_retained_in_regression():
    from experiments.run_p5t import PILOT

    pilot = pd.read_csv(PILOT)
    assert set(pilot.seed) == set(range(290000, 290100)) <= set(STRESS)
    failed = pilot[(pilot.policy == POLICY) & (pilot.burned > 0)]
    assert set(failed.seed) == {290075} and len(failed) == 2
    controls = pilot[pilot.policy != POLICY].set_index(KEY).sort_index()
    repeat = pd.read_csv(REGRESSION).set_index(KEY)
    pd.testing.assert_frame_equal(controls, repeat.loc[controls.index], check_dtype=False)
    for m in [False, True]:
        metrics = evaluate(make_case(290075, m))["metrics"]
        assert metrics["burned"] == metrics["zero"] == 0


def test_second_evaluation_also_in_regression():
    from experiments.run_p5t import INTERIM

    old_results = pd.read_csv(INTERIM)
    assert set(old_results.seed) == set(range(300000, 300100)) <= set(STRESS)
    assert not set(old_results.seed).intersection(HOLDOUT)
    baseline = old_results[old_results.policy != POLICY].set_index(KEY).sort_index()
    regression = pd.read_csv(REGRESSION).set_index(KEY)
    pd.testing.assert_frame_equal(baseline, regression.loc[baseline.index], check_dtype=False)


def test_independent_routes():
    from experiments.audit_p5t import AUDIT

    data = pd.read_csv(AUDIT)
    assert len(data) == len(HOLDOUT) * 2 and not data.duplicated(KEY).any()
    assert set(data.seed) == set(HOLDOUT) and set(data.policy) == {POLICY}
    assert data.groupby("seed").mixed.nunique().eq(2).all()
    assert not data[["conflicts", "swaps"]].to_numpy().any()
    assert data.completed.sum() > 0
    assert (data.completed <= data.followed).all() and (data.followed <= data.planned).all()
