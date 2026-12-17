"""5W · Return forecasts, paired experiments and replay integrity."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5w import (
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
from experiments.train_p5w import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5w import TUNING
from src.planners.rl_dqn.passage import pace_from_history, witness
from src.simulation.pedestrians import nearby


def test_bfs_matches_grid():
    from src.planners.rl_dqn.delivery import steps
    from src.simulation.env_warehouse_fire import exit_distances
    from src.core.graph import GridMap

    grid = GridMap(12, 10, {(i, 3) for i in range(12)} | {(6, 4), (6, 5)})
    origin = (3, 9)
    want = exit_distances(grid, origin)
    result = steps(grid, origin)
    for p in grid.nodes():
        assert result[p[0] * grid.cols + p[1]] == want.get(p, 10**6)


def test_extension_guard():
    from types import SimpleNamespace
    from src.planners.rl_dqn.finish import continuation
    from src.core.graph import GridMap

    grid = GridMap(6, 10)
    field = np.full((6, 10), 9)
    r = SimpleNamespace(
        grid=grid,
        position=(1, 8),
        exit=(0, 9),
        mode="go",
        door=11,
        growth=2,
        front=SimpleNamespace(field=field, halo=set()),
        gap=8,
        top=5,
        right=1,
        speed=7,
        tick=8,
        limit=360,
        mana=100,
        plan_config=dict(finish_w=10, growth_w=8, pace_w=4.5, reserve_w=4, buffer_ticks=22),
        distance_to_fire=lambda _: 9,
        estimate=lambda *_: (0, 6),
        forecast=lambda *_: (26, (0, 8), 32, 6, ((0, 8), (0, 9))),
    )
    assert continuation(r, (1, 8), 2)[1] == 2
    assert continuation(r, (1, 8), 11) is None
    r.mana = 29
    assert continuation(r, (1, 8), 2) is None
    r.mana = 100
    field[0, 8] = 1
    assert continuation(r, (1, 8), 2) is None
    field[0, 8] = 9
    r.growth = 11
    assert continuation(r, (1, 8), 2) is None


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
    assert len(history) == HP["episodes"] == 96 and ranking(valid).index[0] == 96
    groups = list(map(set, [history.seed, valid.seed, DEV, HOLDOUT, STRESS]))
    assert sum(map(len, groups)) == len(set.union(*groups))
    assert set(tune.seed) == set(DEV)
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert models()["assignment"].online[0].shape == (140, 64)
    assert models()["assignment"].online[0][132:].any()
    assert not initial()["assignment"].online[0][132:].any()
    from experiments.compare_p5w import calibration

    assert not tune.duplicated(KEY).any() and len(tune) == len(DEV) * 2 * 4
    pd.testing.assert_frame_equal(
        calibration(), pd.read_csv(ROOT / "results/p5w_calibration.csv"), check_dtype=False
    )


def test_western_bottlenecks():
    trial = pd.read_csv(ROOT / "results/p5w_stress_trial.csv")
    assert set(trial[trial.burned > 0].seed) == {188108, 260130}
    for seed in (188108, 260130):
        data = evaluate(make_case(seed))
        assert not data["metrics"]["burned"] and not data["metrics"]["zero"]


def test_bootstrap():
    from experiments.compare_p5w import compare, FILE, JS

    frame = pd.read_csv(CHECK)
    grouped = compare(frame)
    with pytest.raises(ValueError):
        compare(frame.iloc[1:])
    pd.testing.assert_frame_equal(grouped, pd.read_csv(FILE), check_dtype=False)
    assert (grouped.better + grouped.equal + grouped.worse).eq(len(HOLDOUT)).all()
    assert json.loads(JS.read_text().split("=", 1)[1].strip().rstrip(";")) == grouped.to_dict(
        "records"
    )
    for row in grouped[grouped["mode"] == "both"].itertuples():
        baseline = frame[frame.policy.str.startswith(row.reference)][row.metric]
        actual = frame[frame.policy == POLICY][row.metric]
        assert row.delta == pytest.approx(actual.mean() - baseline.mean(), abs=1e-6)


@pytest.mark.parametrize(
    "file,seeds", [(CHECK, HOLDOUT), (REGRESSION, STRESS), (RESULTS, DEV), (ABLATION, FRESH)]
)
def test_paired_results(file, seeds):
    d = pd.read_csv(file)
    versions = POLICIES if file != ABLATION else {POLICY, "5W frozen 5V"}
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
    assert (d.productive <= d.served).all() and (d.served <= d.retained).all()
    assert (d.retained <= d.extensions).all()
    assert (d.recalls_5v >= 0).all()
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
    from experiments.train_p5w import run
    from experiments.tune_p5w import variants

    c = make_case(310025, False)
    hp = variants(False)[HP["selected_w"][0]]
    on = evaluate(c)
    off = run(c, {**hp, "turn_enabled": False})[0]
    assert on["robots"] == off["robots"] and on["metrics"]["turn_cost"] > 0
    assert on["metrics"]["burned"] == 0


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_finish_replay(mode):
    src = (ROOT / f"docs/finish-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    audit = pd.read_csv(AUDIT)
    assert data["forecastAudit"] == audit.groupby("mixed", as_index=False)[
        ["predictions", "early_fire", "blocked_path"]
    ].sum().to_dict("records")
    assert data["finishAudit"] == audit.groupby("mixed", as_index=False)[
        ["extensions", "retained", "served", "productive", "recalls", "recalls_5v"]
    ].sum().to_dict("records")
    full = overview(main, check, stress)
    for key, historic in [("history", True), ("overview", False)]:
        assert data[key] == [
            r
            for r in full
            if (r["policy"] in {prev.old.POLICY, prev.prev.prev.prev.POLICY}) == historic
        ]
    assert len(data["archive"]) == 160 and len(data["unseen"]) == 2 * len(HOLDOUT)
    assert any(r["extensions"] for r in data["runs"].values())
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
            for t, i, slot, work, margin, cell in replay.get("extensions", []):
                assert replay["robots"][i]["frames"][t][5] == slot
                assert 0 <= work <= 13 and margin >= 4 and cell
                assert any(e[:2] == [t, i] for e in replay["deadlines"])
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


def test_published_case_matches_both_independent_runs():
    from experiments.example_p5w import example

    script = (ROOT / "docs/finish-example.js").read_text(encoding="utf8")
    data = json.loads(script.removeprefix("const finishExample = ").rstrip(";\n"))
    assert data == json.loads(json.dumps(example()))
    assert (data["seed"], data["start"], data["end"]) == (370078, 37, 80)
    assert [track["frames"][-1][3] for track in data["tracks"]] == [0, 34]
