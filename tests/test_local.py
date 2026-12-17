"""5U · Local turns, emergency override, matched results and replay accounting."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5u import (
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
from experiments.train_p5u import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5u import TUNING
from experiments.compare_turns import TRIAL, FILE
from src.planners.turns import turn_term, turn_path
from src.core.graph import GridMap
from src.simulation.pedestrians import nearby


def test_turn_boundary():
    assert turn_term((0, 0), (1, 2), 1, 0) == 0.5
    assert turn_term((0, 0), (2, 2), 1, 0) == 0
    assert turn_term((0, 0), (1, 1), None, 1) == 0
    assert turn_term((0, 0), (0, 0), 1, 3) == 1
    assert turn_term((0, 0), (0, 0), 1, 3, False) == 0
    assert turn_term((0, 0), (0, 0), 1, 3, True, {(7, 7)}) == 0


def test_turn_changes_path_and_fire_has_priority():
    grid = GridMap(8, 8)
    args = (grid, (4, 1), (1, 4), 1)
    path, g, t, _ = turn_path(*args)
    off, g0, t0, _ = turn_path(*args, enabled=False)
    assert path[0] == (4, 2) and off[0] == (3, 1) and g == g0 == 6
    assert t == 0.5 and t0 == 0
    assert turn_path(*args, fire={(7, 7)})[:3] == (off, g0, t0)
    path, _, t, _ = turn_path(*args, fire={(3, 1)})
    assert t == 0 and (3, 1) not in path
    assert turn_path(grid, (0, 0), (0, 0), 1)[0] == ()
    assert turn_path(grid, (1, 1), (0, 0), 1, blocked={(0, 1), (1, 0)})[0] == ()


def test_reanchor_and_pedestrian_wait():
    grid = GridMap(7, 7)
    assert turn_term((1, 1), (1, 5), 1, 2) == 0
    assert turn_term((1, 2), (1, 5), 1, 2) == 0.5
    intent = (((1, 2),), ((1, 2),), ((1, 3),))
    path, _, t, _ = turn_path(grid, (1, 1), (1, 4), 1, intent=intent, fire={(4, 4)})
    assert path[0] != (1, 2) and t == 0
    for i, p in enumerate(path):
        assert p not in intent[i] and p not in intent[i + 1]


def test_training_and_separation():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    assert len(history) == HP["episodes"] == 192 and ranking(valid).index[0] == 64
    groups = list(map(set, [history.seed, valid.seed, DEV, HOLDOUT, STRESS, TRIAL]))
    assert sum(map(len, groups)) == len(set.union(*groups))
    assert set(tune.seed) == set(DEV)
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert models()["assignment"].online[0].shape == (124, 64)
    assert models()["assignment"].online[0][118:].any()
    assert not initial()["assignment"].online[0][118:].any()
    data = pd.read_csv(RESULTS)
    for m in [True, False]:
        expected = tune[(tune.policy == HP["selected_u"][int(m)]) & (tune.mixed == m)]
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
    versions = POLICIES if file != ABLATION else {POLICY, "5U frozen 5T"}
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
    assert (d.completed <= d.followed).all() and (d.followed <= d.planned).all()


def test_turn_experiment():
    d = pd.read_csv(FILE)
    assert set(d.seed) == set(TRIAL) and len(d) == 4 * len(TRIAL)
    assert d.groupby(["seed", "mixed"]).turn_enabled.nunique().eq(2).all()
    assert (d.turn_cost > 0).all() and (d.mana_used == d.active_ticks + d.turn_cost).all()
    assert not d[["zero", "burned", "depleted", "swaps", "conflicts"]].to_numpy().any()
    for mode in ["mixed", "pick"]:
        src = (ROOT / f"docs/turns-{mode}.js").read_text(encoding="utf8")
        dry = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
        assert not any(dry["waves"])
        a, b = dry["settings"].values()
        assert (
            a["robots"] != b["robots"]
            and a["metrics"]["turn_enabled"] != b["metrics"]["turn_enabled"]
        )
        for run in [a, b]:
            assert (
                sum(e[2] for r in run["robots"] for e in r["turns"]) == run["metrics"]["turn_cost"]
            )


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
    from experiments.train_p5u import run
    from experiments.tune_p5u import variants

    c = make_case(310025, False)
    hp = variants(False)[HP["selected_u"][0]]
    on = evaluate(c)
    off = run(c, {**hp, "turn_enabled": False})[0]
    assert on["robots"] == off["robots"] and on["metrics"]["turn_cost"] > 0
    assert on["metrics"]["burned"] == 0


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_local_replay(mode):
    src = (ROOT / f"docs/local-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    full = overview(main, check, stress)
    for key, historic in [("history", True), ("overview", False)]:
        assert data[key] == [
            r for r in full if (r["policy"] in {prev.old.POLICY, prev.prev.POLICY}) == historic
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
