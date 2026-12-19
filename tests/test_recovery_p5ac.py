"""Paired evaluation, recalls and east-lane deadlines for the 5AC.21 study."""

import json
import pandas as pd
import pytest
from experiments import publish_recovery_p5ac as pub
from experiments import approach_recovery_p5ac as trial
from experiments import select_recovery_p5ac as select
from src.planners.rl_dqn.passage_recovery import crosses_too_late


def test_lane_deadlines():
    dock = (0, 119)
    assert crosses_too_late((7, 111), dock, [], 8, (3, 109), 18, 12)
    assert not crosses_too_late((8, 111), dock, [], 8, (3, 109), 18, 12)
    assert crosses_too_late((8, 111), dock, [(4, 115)], 6, (3, 109), 16, 25)
    assert not select.late_lane(9, 8, 25, 2)
    assert select.late_lane(9, 8, 25, 3)
    assert not select.late_lane(9, 8, 21, 2)
    assert trial.miss((4, 107), dock, [(3, 115)], 8, (11, 116), 14, 24)
    assert not trial.miss((4, 107), dock, [(3, 115)], 8, (11, 116), 14, 20)
    assert trial.miss((9, 114), dock, [], 7, (3, 106), 16, 30)
    assert not trial.miss((9, 114), dock, [], 7, (3, 106), 16, 29)


def test_recall_lock_is_synchronous():
    c = trial.base.training.make_case(1043149, False)
    before = trial.lock.earlier.evaluate(c)
    after = trial.evaluate(c)
    for simulation in [before, after]:
        assert [4, 0] in simulation["fireRecalls"]
    assert any(t == 4 and n == 1 and s == (11, 115, 1) for t, n, s, *_ in before["assignments"])
    assert not any(t >= 4 and s == (11, 115, 1) for t, _, s, *_ in after["assignments"])
    assert after["metrics"]["mana_used"] < before["metrics"]["mana_used"]


def replay_data(tag):
    js = (pub.DOC / f"recovery-{tag}.js").read_text(encoding="utf8")
    return json.loads(js.split(" = ", 1)[1].strip().removesuffix(";"))["runs"]


def test_incident_outcomes():
    traces = replay_data("incident")
    assert set(map(int, traces)) == set(pub.INCIDENTS)
    for seed, (before, mode) in pub.INCIDENTS.items():
        c = trial.base.training.make_case(seed, mode == "mixed")
        pair = traces[str(seed)]
        assert pair["incidentMode"] == mode
        for label, fn in [("5AC.21-pilot", before), ("5AC.21", trial.evaluate)]:
            replay = pair[mode][label]["results"]
            actual = fn(c)["metrics"]
            for field in ("delivered", "fills", "mana_used", "burned", "zero"):
                assert replay[field] == actual[field]
            assert actual["burned"] == (0 if label == "5AC.21" else 3 if seed == 1053045 else 1)


def test_recovery_splits_and_replays():
    assert set(trial.KNOWN).isdisjoint(pub.FRESH)
    assert len(set(trial.KNOWN)) == 2880
    for tag in ("training", "validation"):
        seeds = set(pd.read_csv(trial.lock.earlier.first.previous.path(tag)).seed)
        assert seeds.isdisjoint(pub.FRESH)
    df = pd.read_csv(trial.path("fresh"))
    assert df.groupby("policy").size().to_dict() == dict.fromkeys(df.policy.unique(), 480)
    assert df.groupby("distance").size().to_dict() == dict.fromkeys(range(13, 19), 400)
    pub.prior.previous.validate(df[df.policy == trial.LABEL])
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


def test_dashboard_and_frozen_arms():
    data = pub.cohorts()
    assert len(data) == 11
    actual = pd.read_csv(trial.path("comparison"))
    _, expected = pub.prior.build(data, pub.ORDER, trial.LABEL)
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False)
    for tag, loss in [
        ("expanded", 14),
        ("limited", 2),
        ("pilot", 1),
        ("review", 3),
        ("stress", 8),
        ("approach", 0),
        ("fresh", 0),
    ]:
        d = data[tag]
        assert d[d.policy == trial.LABEL].burned.sum() == loss

    def controls(tag):
        d = data[tag]
        return (
            d[d.policy != trial.LABEL]
            .sort_values(["seed", "mixed", "policy"])
            .reset_index(drop=True)
        )

    pd.testing.assert_frame_equal(controls("fresh"), controls("without"), check_dtype=False)
