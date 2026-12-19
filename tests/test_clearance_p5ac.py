"""Verify checkpoint selection, safety regression cases and the paired 5AC.22 data."""

import json

import numpy as np
import pandas as pd
import pytest

from experiments import clearance_p5ac as trial, publish_clearance_p5ac as pub
from src.planners.rl_dqn.clearance_price import crossing_time


def replay_data(tag):
    js = (pub.DOC / f"clearance-{tag}.js").read_text(encoding="utf8")
    return json.loads(js.split(" = ", 1)[1].strip().removesuffix(";"))["runs"]


def test_clearance_training():
    pub.check_seeds()
    d = pd.read_csv(trial.path("training"))
    assert set(d.seed) == set(range(1071000, 1071512))
    v = pd.read_csv(trial.path("validation"))
    assert trial.fit.rank(v).index[0] == 256
    assert set(v.seed) == set(trial.VALID)
    assert (v.groupby(["episode", "seed"]).mixed.nunique() == 2).all()
    initial = trial.fit.initial()
    actual = trial.fit.models()
    for k in initial:
        assert not np.array_equal(initial[k].online[0], actual[k].online[0])
    assert not initial["assignment"].online[0][268:].any()
    assert actual["assignment"].online[0][268:].shape == (8, 64)
    assert actual["assignment"].online[0][268:].any()


def test_crossing_precedes_arrival():
    assert crossing_time((7, 110), (0, 119), (6, 109), 30) == (25, 0)
    assert crossing_time((7, 110), (0, 119), (13, 112), 30) == (0, 26)
    assert crossing_time((7, 110), (0, 119), (13, 109), 30) == (25, 26)
    assert crossing_time((7, 110), (0, 119), (5, 111), 30) == (0, 0)


@pytest.mark.parametrize("seed,mixed", [(893005, True), (893005, False), (895098, True)])
def test_retreat_does_not_alternate(seed, mixed):
    c = trial.base.training.make_case(seed, mixed)
    before = trial.evaluate(c, trial.RepeatedRetreat)
    after = trial.evaluate(c)
    assert before["metrics"]["burned"] > 0
    assert after["metrics"]["burned"] == 0
    assert after["metrics"]["returns"] == after["metrics"]["departures"]


def test_southbound_step_keeps_the_pickup():
    c = trial.base.training.make_case(1072059)
    assert trial.baseline.evaluate(c)["metrics"]["burned"] == 1
    assert trial.evaluate(c, trial.Detour)["metrics"]["burned"] == 1
    d = trial.evaluate(c)
    assert [f[0] for f in d["robots"][0]["frames"][20:23]] == [(14, 112), (15, 112), (15, 113)]
    assert d["metrics"]["delivered"] == 51
    assert d["metrics"]["burned"] == 0
    logs = replay_data("incident")["1072059"]["mixed"]
    assert logs["5AC.22"]["results"]["delivered"] == 51
    assert logs["5AC.22-pilot"]["results"]["burned"] == 1


def test_matched_results_and_dashboard():
    data = pub.cohorts()
    assert set(data) == {"pilot", "review", "delay", "blind", "known", "fresh"}
    assert len(data["known"]) == 38400
    assert len(data["fresh"]) == 2400
    expected = pub.shared.build(data, pub.ORDER, trial.LABEL)[1]
    pd.testing.assert_frame_equal(
        pd.read_csv(trial.path("comparison")), expected, check_dtype=False
    )
    errors = trial.base.FAULTS + ["depleted"]
    trial_rows = data["fresh"].loc[data["fresh"].name == trial.LABEL.split()[0]]
    assert len(trial_rows) == 480
    assert not trial_rows[errors].any().any()
    pub.shared.checked(trial_rows, trial.path("events"))
    expected = pub.shared.paired(data["fresh"], pub.ORDER[-1], pub.ORDER[-2])
    pd.testing.assert_frame_equal(pd.read_csv(trial.path("paired")), expected, check_dtype=False)


def test_all_fresh_replays():
    df = pd.read_csv(trial.path("fresh"))
    assert df.groupby("distance").size().to_dict() == dict.fromkeys(range(13, 19), 400)
    df["name"] = df.policy.str.split().str[0]
    expected = df.set_index(["seed", "mixed", "name"])
    assert expected.index.is_unique
    runs = replay_data("runs")
    assert set(map(int, runs)) == set(pub.FRESH)
    for seed, scene in runs.items():
        assert all(len(group) == 5 for group in scene["people"])
        for mode in ("mixed", "pick"):
            assert set(scene[mode]) == set(pub.ORDER)
            for name, item in scene[mode].items():
                row = expected.loc[int(seed), mode == "mixed", name]
                assert all(v == pytest.approx(row[k]) for k, v in item["results"].items())


def test_protect_putaways_only_in_narrow_corners():
    protection = pub.trial.previous.prev
    c = trial.base.training.make_case(1073028)
    assert trial.evaluate(c)["metrics"]["burned"] == 1
    assert protection.evaluate(c)["metrics"]["burned"] == 0
    assert (3, 103, 1) in protection.risky(c)
    c = trial.base.training.make_case(923114)
    assert protection.evaluate(c, wide=True)["metrics"]["burned"] == 1
    assert protection.evaluate(c)["metrics"]["burned"] == 0
    d = pd.read_csv(trial.path("selected"))
    assert not d.loc[~d.mixed, "rechecked_fill"].any()
    assert d.rechecked_fill.sum() == 166
    assert d.burned.sum() == 0
    for seed in (1073028, 923114, 1072059):
        for mixed in (True, False):
            c = trial.base.training.make_case(seed, mixed)
            r = protection.evaluate(c)["metrics"]
            old = d[(d.seed == seed) & (d.mixed == mixed)].iloc[0]
            for key in ("delivered", "fills", "burned", "mana_used", "departures", "returns"):
                assert r[key] == old[key]


def test_deep_pick_reserve_and_incident_view():
    policy = pub.trial.previous
    c = trial.base.training.make_case(1083063, False)
    assert (26, 115, 3) in policy.deep(c)
    assert policy.prev.evaluate(c)["metrics"]["burned"] == 1
    assert policy.evaluate(c)["metrics"]["burned"] == 0
    assert not policy.deep(trial.base.training.make_case(1083063, True))
    d = pd.read_csv(trial.path("deep"))
    assert not d.loc[d.mixed, "rechecked_pick"].any()
    assert not d[trial.base.FAULTS + ["depleted"]].any().any()
    runs = replay_data("incident")
    for seed, mode in [(1073028, "mixed"), (1083063, "pick")]:
        scene = runs[str(seed)]
        assert scene["incidentMode"] == mode
        assert scene[mode]["5AC.22-pilot"]["results"]["burned"] == 1
        assert scene[mode]["5AC.22"]["results"]["burned"] == 0


def test_late_north_pick_after_fill():
    policy = pub.trial
    c = trial.base.training.make_case(1093041)
    assert policy.previous.evaluate(c)["metrics"]["burned"] == 1
    assert policy.evaluate(c)["metrics"]["burned"] == 0
    assert not policy.exposed(trial.base.training.make_case(1093041, False))
    data = pd.read_csv(trial.path("final"))
    assert len(data) == 7808
    assert not data.loc[~data.mixed, "rechecked_delay"].any()
    assert not data[trial.base.FAULTS + ["depleted"]].any().any()
    assert data.returns.sum() == data.departures.sum() == 13831


def test_blind_results_remain_separate_from_retest():
    blind = pd.read_csv(trial.path("blind"))
    repeated = pd.read_csv(trial.path("fresh"))
    for d, failures in [(blind, 2), (repeated, 0)]:
        assert d.loc[d.policy == trial.LABEL, "burned"].sum() == failures
    assert set(blind.seed) == set(repeated.seed) == set(pub.amended.BLIND)
    pd.testing.assert_frame_equal(
        blind[blind.policy != trial.LABEL], repeated[repeated.policy != trial.LABEL]
    )
    audit = pd.read_csv(trial.path("retest"))
    assert len(audit) == 8288
    assert not audit[trial.base.FAULTS + ["depleted"]].any().any()
    for seed in (1103023, 1103213):
        c = trial.base.training.make_case(seed)
        assert pub.trial.evaluate(c)["metrics"]["burned"] == 1
        assert pub.amended.evaluate(c)["metrics"]["burned"] == 0
