"""Check the follow-up replay, risk gates and reported cohort without tuning thresholds."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.cadence_p5ac import (
    candidate,
    FRESH,
    LABEL,
    TEST,
    SAFETY,
    EVENTS,
    make_case,
    trial,
    DEV,
    STRESS,
    HOLDOUT,
)
from experiments.publish_cadence_p5ac import PAIRS, SCRIPT, summary, compare, ORDER
from src.planners.rl_dqn.cadence import travel_ticks
from experiments import (
    groups_p5ac as groups,
    train_groups_p5ac as learning,
    publish_groups_p5ac as groups_web,
)
from experiments import packing_p5ac as pack, publish_packing_p5ac as publication


def test_uninterrupted_movement_and_service():
    assert [travel_ticks(i) for i in range(10)] == [0, 1, 2, 2, 3, 4, 4, 5, 6, 6]
    assert travel_ticks(3) + 2 + travel_ticks(3) == 6


def test_coverage():
    check = pd.read_csv(SAFETY)
    assert set(check.seed) == set(DEV) | set(STRESS) | set(HOLDOUT)
    assert not set(FRESH) & set(check.seed)
    test = pd.read_csv(TEST)
    assert set(test.seed) == set(FRESH)
    assert set(test.policy.str.split().str[0]) == set(ORDER)
    assert len(test) == 1000 and len(check) == 920
    for df in (test, check):
        assert df.distance.between(13, 18).all()
        assert set(df.mixed) == {True, False}
        assert not df.duplicated(["seed", "mixed", "policy"]).any()
        assert df.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
        x = df[df.policy == LABEL]
        assert len(x) == 2 * df.seed.nunique()
        assert x.boosts.sum() > 0 and x.reroutes.sum() > 0
        assert np.allclose(x.mana_used, x.turn_cost + x.active_ticks + x.boosts)
        assert np.allclose(x.total, x.delivered + 20 * x.fills - 100 * x.burned - 0.1 * x.mana_used)
        assert x[["swaps", "conflicts", "zero", "burned", "unfinished"]].eq(0).all().all()
        assert x.minimum.min() >= 22


def test_transfer_accounting_and_comparison():
    test = pd.read_csv(TEST)
    x = test[test.policy == LABEL]
    logs = pd.read_csv(EVENTS)
    assert logs.net.gt(0).all() and logs.donor.ne(logs.receiver).all()
    assert not logs[logs.delivered > 0].duplicated(["seed", "mixed", "slot"]).any()
    assert x.recovered.sum() == logs.delivered.sum()
    assert x.transfers.sum() == len(logs) and x.fulfilled.sum() == logs.delivered.gt(0).sum()
    pd.testing.assert_frame_equal(compare(test), pd.read_csv(PAIRS), check_dtype=False)
    web = json.loads(SCRIPT.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
    assert summary(test) == web


@pytest.mark.parametrize(
    "seed,mixed", [(640010, False), (660075, False), (660069, True), (620041, True), (660018, True)]
)
def test_return_when_fire_advances(seed, mixed):
    data = candidate(make_case(seed, mixed))
    m = data["metrics"]
    assert not (m["burned"] or m["zero"] or m["unfinished"])
    if seed == 660018:
        assert any(t <= 11 and bot == 2 for t, bot, *_ in data["safety"])


def test_reproduce_followup():
    d = pd.read_csv(TEST)
    seed = int(d.loc[d[d.policy == LABEL].boosts.idxmax(), "seed"])
    actual = pd.DataFrame(trial(seed)[0])
    keys = ["mixed", "policy"]
    for col in (
        "delivered",
        "fills",
        "empty_returns",
        "mana_used",
        "total",
        "burned",
        "zero",
        "boosts",
        "reroutes",
    ):
        pd.testing.assert_series_equal(
            actual.set_index(keys)[col].sort_index(),
            d[d.seed == seed].set_index(keys)[col].sort_index(),
            check_dtype=False,
        )


def test_matched_browser_replays():
    check_replays(SCRIPT.parent / "cadence-runs.js", TEST, FRESH)


def check_replays(path, test, seeds):
    data = json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))["runs"]
    rows = pd.read_csv(test).set_index(["seed", "mixed", "policy"])
    assert set(map(int, data)) == set(seeds)
    for seed, scene in data.items():
        for mixed in (False, True):
            for label, run in scene["mixed" if mixed else "pick"].items():
                row = rows.loc[(int(seed), mixed, label + " Double-DQN")]
                assert all(row[k] == pytest.approx(v) for k, v in run["results"].items())
                assert len(run["robots"]) == 3 and len(run["boost"]) == row.boosts
                assert (
                    sum(e[2] for bot in run["robots"] for e in bot["events"] if e[1] == "drop")
                    == row.delivered
                )
                assert (
                    sum(e[1] == "fill" for bot in run["robots"] for e in bot["events"]) == row.fills
                )
                assert sum(len(bot["burns"]) for bot in run["robots"]) == row.burned
                if label in ("5AC.3", "5AC.4"):
                    check_substeps(scene, run)
                for t, i, mid in run["boost"]:
                    assert mid not in scene["people"][t]
                    r = run["robots"][i]
                    assert r["energy"][t - 1] - r["energy"][t] >= 2
                assert all(
                    0 <= t <= end < len(scene["fire"]) for t, _, _, end, *_ in run["transfers"]
                )


def test_packing_coverage():
    check = pd.read_csv(pack.SAFETY)
    test = pd.read_csv(pack.TEST)
    assert set(check.seed) == set(DEV) | set(STRESS) | set(HOLDOUT) | set(FRESH) | set(pack.PILOT)
    assert set(test.seed) == set(pack.FRESH) and set(test.seed).isdisjoint(check.seed)
    assert len(test) == 1000 and len(check) == 1320
    assert set(test.policy.str.split().str[0]) == set(publication.ORDER)
    assert test.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    df = pd.concat([check, test[test.policy == pack.LABEL]])
    assert not df.duplicated(["seed", "mixed"]).any() and df.distance.between(13, 18).all()
    assert np.allclose(df.mana_used, df.turn_cost + df.active_ticks + df.boosts)
    assert np.allclose(
        df.total, df.delivered + 20 * df.fills - 100 * df.burned - 0.1 * df.mana_used
    )
    assert df[["swaps", "conflicts", "zero", "burned", "unfinished"]].eq(0).all().all()
    assert df.minimum.min() > 0 and df.reroutes.sum() > 0


def test_packing_publication():
    test = pd.read_csv(pack.TEST)
    x = test[test.policy == pack.LABEL]
    logs = pd.read_csv(pack.EVENTS)
    assert logs.net.gt(0).all() and logs.donor.ne(logs.receiver).all()
    assert not logs[logs.delivered > 0].duplicated(["seed", "mixed", "slot"]).any()
    assert x.recovered.sum() == logs.delivered.sum()
    assert x.transfers.sum() == len(logs) and x.fulfilled.sum() == logs.delivered.gt(0).sum()
    pd.testing.assert_frame_equal(
        publication.compare(test), pd.read_csv(publication.PAIRS), check_dtype=False
    )
    web = json.loads(
        publication.SCRIPT.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )
    assert publication.summary(test) == web
    check_replays(publication.SCRIPT.parent / "packing-runs.js", pack.TEST, pack.FRESH)


@pytest.mark.parametrize(
    "seed,mixed",
    [(640028, False), (700069, False), (690058, False), (660075, False), (640050, True)],
)
def test_packing_return(seed, mixed):
    data = pack.candidate(make_case(seed, mixed))
    row = data["metrics"]
    assert not (row["unfinished"] or row["zero"] or row["burned"])
    assert all(
        v == 0
        for k, v in pack.verify(make_case(seed, mixed), data).items()
        if k in ("conflicts", "swaps")
    )


def test_packing_reproduces_live_case():
    test = pd.read_csv(pack.TEST)
    seed = int(test.loc[test[test.policy == pack.LABEL].boosts.idxmax(), "seed"])
    actual = pd.DataFrame(pack.trial(seed)[0])
    keys = ["mixed", "policy"]
    pd.testing.assert_frame_equal(
        actual.set_index(keys)[pack.FEATURES].sort_index(),
        test[test.seed == seed].set_index(keys)[pack.FEATURES].sort_index(),
        check_dtype=False,
    )


def check_substeps(scene, run):
    # Independent replay audit, including the intermediate cells omitted from
    # the final frame on a two-cell tick.
    from src.core.heuristics import manhattan

    robots = run["robots"]
    extra = {(t, i): tuple(mid) for t, i, mid in run["boost"]}
    fire = set()
    starts = {}
    for t, wave in enumerate(scene["fire"]):
        fire.update(map(tuple, wave))
        people = set(map(tuple, scene["people"][t]))
        if t:
            people.update(map(tuple, scene["people"][t - 1]))
        ends = {
            i: tuple(r["pos"][t]) for i, r in enumerate(robots) if t < len(r["pos"]) and r["pos"][t]
        }
        # Empty returns immediately leave the floor. Reconstruct the final
        # substep to the dock before clearing them from the next frame.
        # A queued launch at t is recorded after arrivals at t, including
        # vehicles already unloaded at t-1. It does not occupy a substep.
        active = {
            i: q
            for i, q in ends.items()
            if q != (0, 119) or not any(e[0] == t and e[1] == "drop" for e in robots[i]["events"])
        }
        for i in list(ends):
            if ends[i] == (0, 119) and i not in starts:
                del ends[i]
        for i in starts.keys() - ends.keys():
            if starts[i] != (0, 119):
                ends[i] = (0, 119)
        mids = {i: extra.get((t, i), p) for i, p in ends.items()}
        for positions in (mids, ends):
            assert len(set(positions.values())) == len(positions)
            assert people.isdisjoint(positions.values())
            assert fire.isdisjoint(positions.values())
        for i, mid in mids.items():
            if i in starts:
                assert manhattan(starts[i], mid) <= 1
                assert all(
                    j == i or starts.get(j) != mid or q != starts[i] for j, q in mids.items()
                )
            if (t, i) in extra:
                assert manhattan(starts[i], mid) == manhattan(mid, ends[i]) == 1
                assert ends[i] not in starts.values() and ends[i] not in mids.values()
        starts = active


def test_group_training_and_splits():
    history = pd.read_csv(learning.HISTORY)
    valid = pd.read_csv(learning.VALID)
    assert len(history) == 256 and set(history.seed) == set(range(720000, 720256))
    assert len(valid) == 128 and set(valid.seed) == set(range(721000, 721032))
    assert set(valid.episode) == {128, 256}
    assert set(groups.FRESH).isdisjoint(history.seed)
    assert set(groups.FRESH).isdisjoint(set(valid.seed) | set(groups.KNOWN))
    before = learning.initial()
    assert not before["assignment"].online[0][-8:].any()
    for head, net in learning.models().items():
        assert any(not np.array_equal(a, b) for a, b in zip(net.online, before[head].online))
        assert all(np.isfinite(layer).all() for layer in net.online)
    assert learning.models()["assignment"].online[0].shape == (196, 64)
    assert np.linalg.norm(learning.models()["assignment"].online[0][-8:]) > 0


def test_group_paired_rollouts():
    check = pd.read_csv(groups.SAFETY)
    test = pd.read_csv(groups.TEST)
    assert len(check) == 2 * len(groups.KNOWN) and set(check.seed) == set(groups.KNOWN)
    assert len(test) == 10 * len(groups.FRESH) and set(test.seed) == set(groups.FRESH)
    assert set(test.policy.str.split().str[0]) == set(groups_web.ORDER)
    for data in (check, test):
        assert not data.duplicated(["seed", "mixed", "policy"]).any()
        assert data.distance.between(13, 18).all()
        assert data.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
        trial = data[data.policy == groups.LABEL]
        assert set(trial.mixed) == {True, False}
        assert trial.minimum.min() > 0 and trial.reroutes.sum() > 0
        assert trial[["burned", "zero", "conflicts", "swaps", "unfinished"]].eq(0).all().all()
        assert np.allclose(trial.mana_used, trial.turn_cost + trial.active_ticks + trial.boosts)
        assert np.allclose(trial.total, trial.delivered + 20 * trial.fills - 0.1 * trial.mana_used)
    logs = pd.read_csv(groups.EVENTS)
    assert logs.net.gt(0).all() and logs.donor.ne(logs.receiver).all()
    assert not logs[logs.delivered > 0].duplicated(["seed", "mixed", "slot"]).any()
    assert trial.transfers.sum() == len(logs)
    assert trial.recovered.sum() == logs.delivered.sum()
    assert trial.fulfilled.sum() == logs.delivered.gt(0).sum()


def test_group_dashboard_and_ablation():
    df = pd.read_csv(groups.TEST)
    ab = pd.read_csv(groups.ABLATION)
    assert len(ab) == 4 * len(groups.FRESH)
    assert ab.groupby(["seed", "mixed"]).policy.nunique().eq(2).all()
    assert set(ab.policy) == {groups.LABEL, groups.FROZEN}
    assert set(ab.seed) == set(groups.FRESH)
    keys = ["seed", "mixed"]

    def current(data):
        return data[data.policy == groups.LABEL].set_index(keys)[pack.FEATURES].sort_index()

    pd.testing.assert_frame_equal(current(ab), current(df), check_dtype=False)
    web = json.loads(
        groups_web.SCRIPT.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )
    assert groups_web.summary(df, ab) == web
    assert set(web["distances"]) == set(map(str, range(13, 19)))
    assert sum(s["both"]["n"] for s in web["distances"].values()) == 2 * len(groups.FRESH)
    pd.testing.assert_frame_equal(
        groups_web.compare(df), pd.read_csv(groups_web.PAIRS), check_dtype=False
    )
    check_replays(groups_web.SCRIPT.parent / "group-runs.js", groups.TEST, groups.FRESH)


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (630068, True),
        (730060, False),
        (730100, False),
        (680005, True),
        (690044, True),
        (640028, False),
        (690003, True),
        (660095, True),
        (630013, False),
        (710099, False),
    ],
)
def test_group_escape(seed, mixed):
    case = groups.make_case(seed, mixed)
    data = groups.candidate(case)
    assert not any(data["metrics"][k] for k in ("burned", "zero", "unfinished"))
    assert not any(groups.verify(case, data)[k] for k in ("conflicts", "swaps"))


def test_group_reproduce():
    for seed in groups.FRESH[:1]:
        result, _, control = groups.trial(seed)
        for rows, file in [(result, groups.TEST), (control, groups.ABLATION)]:
            df = pd.read_csv(file)
            keys = ["mixed", "policy"]
            pd.testing.assert_frame_equal(
                pd.DataFrame(rows).set_index(keys)[pack.FEATURES].sort_index(),
                df[df.seed == seed].set_index(keys)[pack.FEATURES].sort_index(),
                check_dtype=False,
            )


def test_group_pilot_failures_remain_in_regression():
    pilot = pd.read_csv(groups.OUT / "p5ac_group_pilot.csv")
    trial = pilot[pilot.policy == groups.LABEL]
    assert set(trial.seed) == set(groups.PILOT)
    assert set(groups.PILOT).issubset(groups.KNOWN)
    assert set(groups.PILOT).isdisjoint(groups.FRESH)
    failed = trial[trial.burned > 0]
    assert set(failed.seed) == {730060, 730100} and not failed.mixed.any()
    regression = pd.read_csv(groups.SAFETY)
    keys = ["seed", "mixed", "distance", "chain", "blasts"]
    assert len(trial.merge(regression, on=keys, validate="1:1")) == len(trial)
    assert not regression[regression.seed.isin(failed.seed)].burned.any()
