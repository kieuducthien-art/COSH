"""Check route choice, current observations, transfer accounting and the published cohorts."""

from types import SimpleNamespace
import pandas as pd
import pytest
from experiments import slack_p5ac as study, publish_slack_p5ac as publication
from src.planners.rl_dqn import slack


def test_latest_departure_keeps_one_whole_corridor(monkeypatch):
    # Two shortest routes. A cannot escape past C. Route B-D remains open.
    edges = {"start": "AB", "A": "C", "B": "D", "C": "X", "D": "X"}
    r = object.__new__(slack.SlackVehicle)
    r.__dict__.update(
        clear_cache={},
        exit="X",
        grid=None,
        home=dict(start=3, A=2, B=2, C=1, D=1, X=0),
        deadline=dict(start=19, A=30, B=9, C=-1, D=15).__getitem__,
    )
    monkeypatch.setattr(slack, "graph", lambda grid: edges)
    assert r.depart("start") == pytest.approx(9 - 0.74)
    assert r.depart("A") < 0
    assert r.depart("B") == 9


def test_cluster_deadline_and_protected_exit():
    r = object.__new__(slack.SlackVehicle)
    r.__dict__.update(
        values={},
        front=SimpleNamespace(field={(4, 6): 8, (4, 7): 2, (0, 10): 1}),
        plan_config=study.profile(),
        case=SimpleNamespace(goods=[(4, 4)]),
        top=6,
        gap=8,
        rack_gap=5,
        exit=(0, 10),
        origin=(6, 2),
    )
    assert r.deadline((4, 6)) == 14
    assert r.deadline((4, 7)) < 0
    assert r.deadline(r.exit) > 360


@pytest.mark.parametrize("seed", [820193, 820348, 740199, 770150, 760141, 760169, 870115])
def test_replacement_pickup_and_return(seed):
    row, events = study.trial(seed)
    assert not any(row[k] for k in study.prior.FAULTS)
    assert row["departures"] == row["returns"]
    assert row["minimum"] > 0
    assert all(m["net"] > 0 for m in events)
    expected = pd.read_csv(study.REVIEW).set_index("seed").loc[seed]
    for key in study.prior.MEASURES:
        assert row[key] == pytest.approx(expected[key])


def test_verified_tables():
    d = publication.cohorts()
    report, table = publication.build_reports(d)
    pd.testing.assert_frame_equal(table, pd.read_csv(publication.SUMMARY), check_dtype=False)
    assert report["fresh"]["all"]["both"]["rows"]["5AC.11"]["burned"] == 1
    assert pd.read_csv(study.CHECK).burned.sum() == 2
    for k, n in [("all", 5520), ("retest", 400), ("combined", 5920)]:
        row = report[k]["all"]["both"]
        assert row["n"] == n and row["fulfilled"] <= row["transfers"]
        assert row["rows"]["5AC.11"]["burned"] == row["rows"]["5AC.11"]["zero"] == 0
        assert (
            report[k]["all"]["mixed"]["rows"]["5AC.11"]
            == report[k]["all"]["mixed"]["rows"]["5AC.10"]
        )
