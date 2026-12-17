"""5S: reproducible splits, paired accounting and pedestrian interlocks."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5s import (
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
from experiments.train_p5s import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5s import TUNING
from src.simulation.pedestrians import nearby


def test_bundles_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    assert len(history) == HP["episodes"] == 192
    assert ranking(valid).index[0] == 192
    assert set(history.seed).isdisjoint(valid.seed)
    assert set(HOLDOUT).isdisjoint(
        set(history.seed) | set(valid.seed) | set(tune.seed) | set(DEV) | set(STRESS)
    )
    assert set(DEV).isdisjoint(STRESS)
    assert set(DEV) <= set(tune.seed) <= set(DEV) | set(STRESS)
    for head, net in initial().items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert initial()["assignment"].online[0].shape == (110, 64)
    assert not initial()["assignment"].online[0][100:].any()
    assert models()["assignment"].online[0][100:].any()
    main = pd.read_csv(RESULTS)
    ref = pd.read_csv(prev.CHECK)
    ref = ref[ref.policy != prev.prev.POLICY]

    def keyed(df):
        return df[df.seed.isin(DEV)].set_index(KEY).sort_index()

    control = keyed(main[main.policy != POLICY])
    pd.testing.assert_frame_equal(keyed(ref), control[ref.columns.drop(KEY)], check_dtype=False)
    chosen = pd.concat(
        [tune[(tune.mixed == m) & (tune.policy == HP["selected_s"][int(m)])] for m in (False, True)]
    )
    # The final gate guard was added after the calibration sweep. Reproduce
    # both versions from their own parameters, rather than conflating them.
    from experiments.tune_p5s import variants, run

    for m in (True, False):
        seed = DEV[0]
        configs = variants(m)
        h = configs[HP["selected_s"][int(m)]]
        pilot = run(make_case(seed, m), h)[0]["metrics"]
        final = evaluate(make_case(seed, m))["metrics"]
        for expected, observed in [
            (chosen[(chosen.mixed == m) & (chosen.seed == seed)].iloc[0], pilot),
            (keyed(main).loc[(seed, m, POLICY)], final),
        ]:
            for col in ["delivered", "mana_used", "fills", "empty_returns", "burned"]:
                assert expected[col] == observed[col]


def test_pilot_is_retained_after_guard_changes():
    pilot = pd.read_csv(ROOT / "results/p5s_pilot.csv")
    regression = pd.read_csv(REGRESSION)
    assert set(pilot.seed) == set(range(260000, 260200)) <= set(STRESS)
    assert not set(pilot.seed).intersection(HOLDOUT)
    assert set(pilot[(pilot.policy == POLICY) & (pilot.burned > 0)].seed) == {260130, 260167}
    controls = pilot[pilot.policy != POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(
        controls, regression.set_index(KEY).loc[controls.index], check_dtype=False
    )
    for seed, mixed in [(260130, True), (260167, True), (260167, False)]:
        result = evaluate(make_case(seed, mixed))["metrics"]
        assert not result["burned"] and not result["zero"]


@pytest.mark.parametrize(
    "file,seeds", [(RESULTS, DEV), (CHECK, HOLDOUT), (REGRESSION, STRESS), (ABLATION, FRESH)]
)
def test_bundles_pairs(file, seeds):
    d = pd.read_csv(file)
    assert set(d.seed) == set(seeds) and not d.duplicated(KEY).any()
    policies = (
        {POLICY, "5S frozen 5R"}
        if file == ABLATION
        else {POLICY, prev.POLICY, prev.prev.prev.POLICY, old.POLICY}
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
def test_bundles_replay(mode):
    src = (ROOT / f"docs/bundles-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    full = overview(main, check, stress)
    for key, historic in [("history", True), ("overview", False)]:
        assert data[key] == [
            r for r in full if (r["policy"] in {old.POLICY, prev.prev.prev.POLICY}) == historic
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


def test_count_completed_work_only():
    from src.planners.rl_dqn.bundles import trip_counts

    dock = (0, 119)
    p = (0, 118)
    bot = dict(
        frames=[
            [dock, "go"],
            [p, "go"],
            [None, "queue"],
            [p, "fill"],
            [p, "lift"],
            [dock, "drop"],
            [p, "lift"],
            [p, "lift"],
            [dock, "drop"],
            [p, "fill"],
            [None, "charge"],
            [p, "go"],
            [p, "burn"],
        ],
        events=[
            [3, "fill"],
            [4, "pick"],
            [5, "drop"],
            [6, "pick"],
            [7, "pick"],
            [8, "drop"],
            [9, "fill"],
        ],
    )
    assert trip_counts(dict(robots=[bot], metrics={}), dock) == dict(
        departures=5, returns=4, empty_returns=1, multi=2, paired=1, unfinished=1
    )


def test_optional_stops_respect_capacity_peers_and_slack(monkeypatch):
    from types import SimpleNamespace as Obj
    import src.planners.rl_dqn.bundles as planner

    monkeypatch.setattr(planner, "steps", lambda grid, p: [abs(j - p[1]) for j in range(grid.cols)])
    basket = Obj(free=2)
    r = Obj(
        mode="queue",
        tick=0,
        limit=80,
        grid=Obj(cols=12),
        plan_config=dict(buffer_ticks=22, radius=16, max_extra=30, cross_pace=7, fire_buffer=3),
        run=Obj(pick=Obj(basket=basket)),
        case=Obj(items={"a", "b"}),
        margins={"fill": 32, "a": 32, "b": 32},
    )

    def stop(slot, d, v):
        return Obj(slot=slot, face=(0, d), home=d, lift=1, value=v, steps=d, fire=10)

    actions = [stop("fill", 8, 20), stop("a", 6, 16), stop("b", 4, 22)]

    def plan(peers=()):
        return planner.bundle_plans(r, actions, peers)["fill"]

    assert plan().tail == ("a", "b")
    assert plan({"b"}).tail == ("a",)
    basket.free = 1
    assert plan().tail == ("b",)
    r.margins["b"] = 1
    assert plan().tail == ("a",)
    r.mode = "home"
    r.mana = 39
    assert not plan().tail


def test_independent_routes():
    from experiments.audit_p5s import AUDIT

    data = pd.read_csv(AUDIT)
    assert len(data) == len(HOLDOUT) * 2 and not data.duplicated(KEY).any()
    assert set(data.seed) == set(HOLDOUT) and set(data.policy) == {POLICY}
    assert data.groupby("seed").mixed.nunique().eq(2).all()
    assert not data[["conflicts", "swaps"]].to_numpy().any()
    assert data.completed.sum() > 0
    assert (data.completed <= data.followed).all() and (data.followed <= data.planned).all()
