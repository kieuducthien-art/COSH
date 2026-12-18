"""Boundary clearance, net assignment prices and real shift regressions."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments import boundary_p5ac as trial
from src.planners.rl_dqn.boundary import (
    BoundaryDispatch,
    BoundaryVehicle,
    clear_edge,
    within_window,
)
from src.planners.rl_dqn.lane_value import LaneDispatch, DockLaneVehicle


def test_both_substeps_and_remaining_service_count():
    dock, mid, end = (0, 3), (0, 1), (0, 2)
    path = (mid, end, dock)
    field = {mid: 4, end: 3}
    # At a pace of three ticks per cell, the second position has a
    # nine-tick forecast. Six service ticks, two movement ticks, one in reserve.
    assert within_window(field, set(), path, dock, 3, 6)
    assert not within_window(field, set(), path, dock, 3, 7)
    assert not within_window(field, {mid}, path, dock, 3, 0)
    assert not within_window(field, set(), None, dock, 3, 0)
    assert within_window(field, set(), (), dock, 3, 0)
    field[mid] = 2
    assert not within_window(field, set(), path, dock, 9, 0)


def test_primary_front_and_secondary_blast_have_separate_deadlines():
    r = SimpleNamespace(
        exit=(0, 119), gap=10, top=9, origin=(9, 109), rack_gap=4, case=SimpleNamespace(goods=[])
    )
    face = (12, 104)
    assert clear_edge(r, face, 24, 5, True)
    assert clear_edge(r, face, 24, 5, False)
    r.case.goods = [(5, 111), (2, 111)]
    assert not clear_edge(r, face, 24, 5, True)
    assert clear_edge(r, face, 24, 5, False)
    r.case.goods = [(7, 117)]
    assert not clear_edge(r, face, 24, 5, False)
    assert clear_edge(r, face, 24, 5, True)
    r.case.goods = []
    r.gap = 3
    assert not clear_edge(r, face, 24, 5, False)


@pytest.mark.parametrize(
    "face,home,tick,goods",
    [
        ((11, 108), 22, 0, [(2, 107), (3, 107), (5, 107)]),
        ((10, 116), 13, 14, [(2, 115), (3, 115)]),
    ],
)
def test_guard_before_departure(monkeypatch, face, home, tick, goods):
    monkeypatch.setattr(DockLaneVehicle, "margin", lambda *args: 40)
    r = object.__new__(BoundaryVehicle)
    r.__dict__.update(
        run=SimpleNamespace(tick=tick, position=(0, 119)),
        exit=(0, 119),
        home={face: home},
        plan_config={},
        events=[],
        top=8,
        goal=None,
        mode="queue",
        case=SimpleNamespace(incoming=True, goods=goods),
        gap=7,
        rack_gap=6,
        origin=(8, 112),
        refresh=lambda: None,
    )
    assert r.margin(face, 2) < 2
    r.rack_gap = 12
    assert r.margin(face, 2) == 40


def test_bundle_costs_are_incremental_and_return_bid_is_untouched(monkeypatch):
    monkeypatch.setattr(LaneDispatch, "adjust_bids", lambda *args: np.array([0.0, 0.0, 1.0]))
    d = object.__new__(BoundaryDispatch)
    d.cfg = trial.profile(True)
    r = SimpleNamespace(
        mode="queue",
        case=SimpleNamespace(incoming={"first", "second"}, items={"p": ("A", 40)}),
        plans={"first": SimpleNamespace(tail=("p",)), "second": SimpleNamespace(tail=())},
        costs={"first": (1, 34), "second": (1, 39), None: (1, 3)},
    )
    a = [SimpleNamespace(slot=s) for s in ("first", "second", None)]
    scores = d.adjust_bids(r, a, None, None, None, 15)
    assert scores[0] == 40 * d.cfg["fbonus"]
    assert scores[1] == -10 * d.cfg["solo9"]
    assert scores[2] == 1


@pytest.mark.parametrize("seed", [640028, 640050, 790032, 790069, 790106, 790108, 790191])
def test_both_modes_on_prior_incidents(seed):
    rows, _ = trial.trial(seed)
    assert {r["mixed"] for r in rows} == {False, True}
    data = pd.DataFrame(rows)
    assert data[trial.previous.FAULTS].eq(0).all().all()
    assert data.minimum.gt(0).all()
    assert data.departures.eq(data.returns).all()
    np.testing.assert_allclose(data.mana_used, data.active_ticks + data.turn_cost + data.boosts)


def test_select_branch_from_observed_geometry_only():
    def warehouse(goods):
        return SimpleNamespace(
            goods=goods, frame=lambda t: {(8, 110)} if t == 0 else pytest.fail("future frame")
        )

    assert not trial.use_boundary(warehouse([(4, 107)]))
    assert not trial.use_boundary(warehouse([(5, 108)]))
    assert trial.use_boundary(warehouse([(5, 107)]))


@pytest.mark.parametrize("seed,mixed", [(830006, False), (830112, True), (830132, False)])
def test_archived_and_corrected_critical_routes(seed, mixed):
    case = trial.lane.training.make_case(seed, mixed)
    for pre, path in [(True, trial.ARCHIVE), (False, trial.RETEST)]:
        data = trial.evaluate(case, pre_review=pre)
        row, _ = trial.base.audit(case, data)
        stored = (
            pd.read_csv(path).set_index(["seed", "mixed", "policy"]).loc[seed, mixed, trial.LABEL]
        )
        assert row["burned"] == int(pre)
        for name in trial.previous.MEASURES + ["transfers", "fulfilled", "recovered"]:
            assert row[name] == pytest.approx(stored[name])


def test_dashboard_matches_all_four_cohorts():
    import json
    from experiments import publish_boundary_p5ac as export

    data = export.cohorts()
    assert {k: len(v) for k, v in data.items()} == {
        "known": 19600,
        "repair": 4000,
        "retest": 2000,
        "fresh": 2000,
    }
    current = pd.concat([data[k] for k in ("known", "repair", "retest")])
    current = current[current.policy == trial.LABEL]
    assert len(current) == 5120
    assert not current.duplicated(trial.previous.KEY).any()
    assert current[trial.previous.FAULTS].eq(0).all().all()
    assert current.recovered.sum() > 0 and current.reroutes.sum() > 0
    report, table = export.build(data)
    assert report == json.loads(
        export.WEB.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )
    pd.testing.assert_frame_equal(
        table, pd.read_csv(export.TABLE, dtype={"distance": str}), check_dtype=False
    )
    pd.testing.assert_frame_equal(
        export.paired(data["fresh"]), pd.read_csv(export.INTERVALS), check_dtype=False
    )
    assert report["combined"]["all"]["both"]["n"] == len(current)
    assert (
        report["combined"]["all"]["both"]["rows"]["5AC.9"]["delivered"] == current.delivered.sum()
    )
    assert report["repair"]["all"]["both"]["blind"]["burned"] == 5
    assert report["retest"]["all"]["both"]["blind"]["burned"] == 3


def test_public_replays():
    import json

    doc = trial.lane.training.ROOT / "docs"

    def scenes(key):
        script = (doc / f"boundary-{key}.js").read_text(encoding="utf8")
        return json.loads(script.split("=", 1)[1].strip().rstrip(";"))["runs"]

    runs = scenes("runs")
    assert set(map(int, runs)) == set(trial.EXTERNAL)
    data = pd.read_csv(trial.RETEST).set_index(["seed", "mixed", "policy"])
    for seed, scene in runs.items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == {"5AB", "5AC.9"}
            for name, arm in scene[mode].items():
                row = data.loc[int(seed), mode == "mixed", name + " Double-DQN"]
                assert all(row[k] == pytest.approx(v) for k, v in arm["results"].items())
                if name == "5AC.9":
                    assert len(arm["transfers"]) == row.transfers
                    assert sum(move[4] for move in arm["transfers"]) == row.recovered
    incident = scenes("incident")["810136"]["mixed"]
    assert incident["5AC.9-pilot"]["results"]["burned"] == 1
    assert incident["5AC.9"]["results"]["burned"] == 0
    assert incident["5AC.9"]["robots"][0]["pos"][24] == [9, 115]
