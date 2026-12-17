"""5V · Return forecasts, paired experiments and replay integrity."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5v import (
    ROOT,
    RESULTS,
    CHECK,
    REGRESSION,
    ABLATION,
    AUDIT,
    STRESS,
    KEY,
    POLICY,
    DEV,
    HOLDOUT,
    FRESH,
    POLICIES,
    overview,
    evaluate,
    make_case,
    prev,
)
from experiments.train_p5v import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5v import TUNING
from src.planners.rl_dqn.passage import pace_from_history, witness
from src.simulation.pedestrians import nearby


def test_recall_before_crossing_closes():
    # A previously burned vehicle was caught returning from its first lift.
    trial = pd.read_csv(ROOT / "results/p5v_stress_trial.csv")
    assert trial[(trial.seed == 181130) & (~trial.mixed)].burned.sum() == 1
    data = evaluate(make_case(181130, False))
    assert data["safety"] and not data["metrics"]["burned"]
    assert data["metrics"]["minimum"] >= 22


def test_fire_sequence_unchanged_by_geometry_cache():
    import hashlib

    # Hash generated with the original uncached FireDynamics, in tick order.
    c = make_case(330031)
    timeline = str([sorted(c.frame(t)) for t in range(c.limit + 1)]).encode()
    assert (
        hashlib.sha256(timeline).hexdigest()
        == "71262f6feb919dcdcb171d913078f1ac7da26da9164d1c63f864d46e860e3ce9"
    )


def test_growth_and_motion_shorten_deadline():
    start = {(7, 112)}
    assert pace_from_history(start, set(), 7) == 7
    assert pace_from_history(start, start, 7) == 7
    assert pace_from_history(start | {(5, 112)}, start, 7) < 7
    assert pace_from_history({(3, x) for x in range(100)}, start, 7) == 3.8


def test_lift_and_crossing_times():
    # The protected dock is excluded even if its distance bound is zero.
    field = np.array([[4, 1, 2, 0]])
    path = ((0, 1), (0, 2), (0, 3))
    assert witness(field, (0, 0), path, 2, 5) == (2, (0, 1), 5, 3)
    assert witness(field, (0, 0), path, 5, 5) == (-1, (0, 1), 5, 6)


def test_forecast_never_reads_future_fire(monkeypatch):
    from src.planners.rl_dqn.passage import ForecastVehicle

    c = make_case(330000, True)
    original = ForecastVehicle.forecast
    frame = c.frame
    calls = []

    def observed(self, face, lift):
        def checked(t):
            assert t <= self.tick
            return frame(t)

        calls.append(self.tick)
        with monkeypatch.context() as patch:
            patch.setattr(c, "frame", checked)
            return original(self, face, lift)

    monkeypatch.setattr(ForecastVehicle, "forecast", observed)
    data = evaluate(c)
    assert calls and data["deadlines"]


def test_training_and_separation():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    assert len(history) == HP["episodes"] == 192 and ranking(valid).index[0] == 64
    groups = list(map(set, [history.seed, valid.seed, DEV, HOLDOUT, STRESS]))
    assert sum(map(len, groups)) == len(set.union(*groups))
    assert set(tune.seed) == set(DEV)
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert models()["assignment"].online[0].shape == (132, 64)
    assert models()["assignment"].online[0][124:].any()
    assert not initial()["assignment"].online[0][124:].any()
    data = pd.read_csv(RESULTS)
    for m in [True, False]:
        expected = tune[(tune.policy == HP["selected_v"][int(m)]) & (tune.mixed == m)]
        actual = data[(data.policy == POLICY) & (data.mixed == m)]
        pd.testing.assert_frame_equal(
            actual.reset_index(drop=True),
            expected.assign(policy=POLICY).reset_index(drop=True),
            check_dtype=False,
        )


@pytest.mark.parametrize(
    "file,seeds", [(CHECK, HOLDOUT), (REGRESSION, STRESS), (RESULTS, DEV), (ABLATION, FRESH)]
)
def test_paired_results(file, seeds):
    d = pd.read_csv(file)
    versions = POLICIES if file != ABLATION else {POLICY, "5V frozen 5U"}
    assert not d.duplicated(KEY).any() and set(d.seed) == set(seeds)
    assert set(d.policy) == versions and len(d) == 2 * len(seeds) * len(versions)
    assert d.groupby(KEY[:-1]).distance.nunique().eq(1).all()
    assert (d.departures == d.returns + d.unfinished).all()
    assert (d.mana_used == d.active_ticks + d.turn_cost).all()
    np.testing.assert_allclose(
        d.total, d.delivered + 20 * d.fills - 100 * d.burned - 0.1 * d.mana_used
    )
    q = d[d.policy == POLICY]
    assert not q[["zero", "depleted", "burned"]].to_numpy().any()
    assert q.reroutes.sum() and q.minimum.min() >= 22
    if file in (RESULTS, REGRESSION):
        ref = pd.read_csv(prev.CHECK if file == RESULTS else prev.REGRESSION)
        source = ref[ref.policy.isin(versions)].set_index(KEY).sort_index()
        cached = d[d.policy != POLICY].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(source, cached, check_dtype=False)


def test_holdout_audit():
    d = pd.read_csv(AUDIT)
    assert not d.duplicated(KEY).any() and len(d) == 2 * len(HOLDOUT)
    assert set(d.seed) == set(HOLDOUT) and not d[["swaps", "conflicts"]].to_numpy().any()
    assert 0 < d.predictions.sum() and (d.predictions >= d.early_fire).all()
    assert (d.predictions >= d.blocked_path).all()
    assert (d.completed <= d.followed).all() and (d.followed <= d.planned).all()


def test_delayed_alarm_overrides_turns(monkeypatch):
    from src.planners.rl_dqn.local import LocalVehicle
    from src.simulation.pedestrians import add_pedestrians
    from experiments.audit_p5s import audit

    case = make_case(322000)
    case.frames = [frozenset()] * 12 + case.frames[:-12]
    add_pedestrians(case)
    observed = {}
    original = LocalVehicle.propose

    def record(self, policy, forbidden):
        observed[self.tick] = self.turn_enabled
        return original(self, policy, forbidden)

    monkeypatch.setattr(LocalVehicle, "propose", record)
    data = evaluate(case)
    assert observed[11] and not observed[12]
    assert not any(active for tick, active in observed.items() if tick >= 12)
    row = audit(case, data)
    assert not any(row[k] for k in ("swaps", "conflicts", "burned", "zero"))


def test_fire_override_same_replay():
    from experiments.train_p5v import run
    from experiments.tune_p5v import variants

    c = make_case(310025, False)
    hp = variants(False)[HP["selected_v"][0]]
    on = evaluate(c)
    off = run(c, {**hp, "turn_enabled": False})[0]
    assert on["robots"] == off["robots"] and on["metrics"]["turn_cost"] > 0
    assert on["metrics"]["burned"] == 0


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_passage_replay(mode):
    src = (ROOT / f"docs/passage-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    audit = pd.read_csv(AUDIT)
    assert data["forecastAudit"] == audit.groupby("mixed", as_index=False)[
        ["predictions", "early_fire", "blocked_path"]
    ].sum().to_dict("records")
    full = overview(main, check, stress)
    for key, historic in [("history", True), ("overview", False)]:
        assert data[key] == [
            r for r in full if (r["policy"] in {prev.old.POLICY, prev.prev.prev.POLICY}) == historic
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
            for t, i, face, cell, eta, arrival, margin, path in replay.get("deadlines", []):
                assert cell in [face, *path[:-1]] and path[-1] == data["scene"]["maps"][0]["exit"]
                assert margin <= eta - arrival + 1e-6 and t + arrival <= 360
                assert all(
                    abs(y - a) + abs(x - b) == 1 for (y, x), (a, b) in zip([face, *path], path)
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
