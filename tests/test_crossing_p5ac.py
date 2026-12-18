"""Check the gate, transfer prices, paired cohorts and independent dashboard."""

import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments import crossing_p5ac as trial, publish_crossing_p5ac as export
from experiments import short_p5ac as previous
from src.planners.rl_dqn import crossing_time as crossing


def test_edge_is_observable_before_the_first_move():
    assert trial.exposed(SimpleNamespace(goods=[(4, 111), (3, 108)]))
    assert not trial.exposed(SimpleNamespace(goods=[(4, 111)]))


def test_long_launch_blocked_even_with_positive_base(monkeypatch):
    face = (13, 105)
    robot = object.__new__(crossing.CrossingVehicle)
    robot.goal, robot.plan_config, robot.home, robot.origin = None, {}, {face: 27}, (8, 112)
    monkeypatch.setattr(crossing.ShortVehicle, "margin", lambda *args: 100)
    assert crossing.CrossingVehicle.margin(robot, face, 1) < 2


def test_handoff_prices_the_remaining_leg(monkeypatch):
    slot = (5, 115, 1)
    donor = SimpleNamespace(
        goal=SimpleNamespace(slot=(4, 115, 1), face=(4, 116)),
        intended=[slot],
        run=SimpleNamespace(pick=SimpleNamespace(basket=SimpleNamespace(free=1))),
    )
    peer = SimpleNamespace(
        number=1,
        mode="go",
        layout=SimpleNamespace(faces=lambda s: [(5, 116)]),
        grid=None,
        home={(4, 116): 7, (5, 116): 8},
        costs={None: (0, 5), slot: (0, 6)},
    )
    agent = object.__new__(crossing.DetourDispatch)
    agent.__dict__.update(
        board={slot: (0, 5, "tail")}, fleet=[donor, peer], cfg={"relay6": 0.52}, retiring=[]
    )
    monkeypatch.setattr(crossing, "straight", lambda *args: (0, 0, [(5, 116)]))
    monkeypatch.setattr(crossing.ShortDispatch, "adjust_bids", lambda *args: np.zeros(1))

    def bid():
        return crossing.DetourDispatch.adjust_bids(
            agent, peer, [SimpleNamespace(slot=slot, lift=1)], None, None, None, 13
        )[0]

    assert bid() == pytest.approx(1.04)
    peer.costs[slot] = (0, 11)
    assert bid() < 0
    agent.retiring.append(donor)
    assert bid() == 0


def test_matched_release():
    data = export.cohorts()
    assert len(data["known"]) == 11600 and len(data["fresh"]) == 2000
    for frame in data.values():
        new = frame[frame.policy == trial.LABEL]
        assert new.minimum.min() > 0 and new.reroutes.sum() > 0
        assert new.transfers.sum() >= new.fulfilled.sum() > 0
        assert new.exposed.nunique() == 2
        assert new[previous.FAULTS].eq(0).all().all()
        assert set(new.distance) == set(range(13, 19))
    report, table = export.build(data)
    assert (
        json.loads(export.WEB.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
        == report
    )
    pd.testing.assert_frame_equal(
        table, pd.read_csv(export.TABLE, dtype={"distance": str}), check_dtype=False
    )
    stats = export.paired(data["fresh"])
    assert stats.n.eq(200).all()
    pd.testing.assert_frame_equal(stats, pd.read_csv(export.INTERVALS), check_dtype=False)
    with pytest.raises(ValueError):
        export.validate(data["fresh"].iloc[1:], trial.FRESH)
    mixed = data["fresh"].copy()
    mixed.loc[mixed.index[0], "blasts"] += 1
    with pytest.raises(ValueError):
        export.validate(mixed, trial.FRESH)


@pytest.mark.parametrize(
    "seed", [630013, 630068, 640012, 680005, 690037, 730054, 730173, 740074, 740150]
)
def test_replay_previous_failures(seed):
    actual = pd.DataFrame(trial.trial(seed)[0])
    expected = pd.read_csv(trial.CHECK)
    columns = [
        *previous.KEY,
        *previous.MEASURES,
        *previous.FAULTS[2:],
        "minimum",
        "boosts",
        "transfers",
        "fulfilled",
        "recovered",
    ]
    assert actual[previous.FAULTS].eq(0).all().all()
    pd.testing.assert_frame_equal(
        actual[columns],
        expected[expected.seed == seed][columns].reset_index(drop=True),
        check_dtype=False,
    )


def test_replay_pairs_match():
    path = trial.group.ROOT / "docs/crossing-runs.js"
    payload = json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
    table = pd.read_csv(trial.TEST).set_index(["seed", "mixed", "policy"])
    assert set(map(int, payload["runs"])) == set(trial.FRESH)
    for seed, scene in payload["runs"].items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == {"5AB", "5AC.6"}
            for name, arm in scene[mode].items():
                row = table.loc[int(seed), mode == "mixed", name + " Double-DQN"]
                assert all(row[k] == pytest.approx(v) for k, v in arm["results"].items())
                if name == "5AC.6":
                    assert len(arm["transfers"]) == row.transfers
                    assert sum(move[4] for move in arm["transfers"]) == row.recovered


def test_repaired_burst_and_convoy():
    pilot = pd.read_csv(trial.PILOT_FILE)
    assert len(pilot) == 800
    assert set(trial.PILOT).isdisjoint(set(trial.KNOWN) | set(trial.FRESH))
    assert set(pilot.seed) == set(trial.PILOT)
    assert not pilot.duplicated([*previous.KEY, "policy"]).any()
    assert pilot.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    assert set(pilot.policy) == {trial.LABEL, "5AC.6-pilot Double-DQN"}
    early = pilot[pilot.policy != trial.LABEL]
    assert set(early.loc[early.burned.gt(0), "seed"]) == {750183, 750188}
    repaired = pilot[pilot.policy == trial.LABEL]
    assert repaired[previous.FAULTS].eq(0).all().all()
    for seed, mixed in ((750183, False), (750188, True)):
        c = trial.group.make_case(seed, mixed)
        early = trial.evaluate(c, pilot=True)
        corrected = trial.evaluate(c)
        assert early["metrics"]["burned"] == 1
        row = trial.audit(c, corrected)[0]
        assert all(row[k] == 0 for k in previous.FAULTS)
        expected = repaired[(repaired.seed == seed) & (repaired.mixed == mixed)].iloc[0]
        assert all(row[k] == pytest.approx(expected[k]) for k in previous.MEASURES)


def test_burst_filter_keeps_return_open_and_yields_to_people(monkeypatch):
    vehicle = object.__new__(crossing.EdgeVehicle)
    near = (6, 112)
    free = (7, 113)
    occupied = (7, 111)
    origin = (7, 112)
    # Every alternative is an adjacent walkable cell on the dock side.
    vehicle.run = SimpleNamespace(position=origin)
    vehicle.grid = SimpleNamespace(get_neighbors=lambda _: [near, free, occupied])
    vehicle.home = {free: 13, occupied: 15}
    vehicle.case = SimpleNamespace(goods=[(5, 111)])
    vehicle.goal = SimpleNamespace(face=(2, 114))
    vehicle.rack_gap = 2
    vehicle.neighbors = set()
    vehicle.danger = {near}
    monkeypatch.setattr(crossing.ShortVehicle, "propose", lambda *args: (near, "go"))
    monkeypatch.setattr(vehicle, "refresh", lambda: None)
    monkeypatch.setattr(vehicle, "distance_to_fire", lambda p: 4)
    monkeypatch.setattr(crossing, "straight", lambda *args: (0, 0, [free]))
    assert vehicle.propose(None, {occupied}) == (free, "go")
    assert vehicle.propose(None, {occupied, free}) == (origin, "wait")
    monkeypatch.setattr(crossing.ShortVehicle, "propose", lambda *args: (near, "home"))
    assert vehicle.propose(None, {occupied, free}) == (near, "home")


def test_incident_comparison_is_synchronized():
    path = trial.group.ROOT / "docs/crossing-incidents.js"
    runs = json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))["runs"]
    for seed, mode, robot, tick in (("750183", "pick", 0, 19), ("750188", "mixed", 1, 25)):
        scene = runs[seed]
        assert scene[mode]["5AC.6-pilot"]["robots"][robot]["burns"] == [tick]
        assert all(not r["burns"] for r in scene[mode]["5AC.6"]["robots"])
        assert len(scene["people"]) == len(scene["fire"])
        assert len(scene["people"][tick]) == 5
    assert [blast[1] for blast in runs["750183"]["blasts"] if blast[0] == 19] == [0, 1, 1]


def test_escape_timing_and_validation():
    validation = pd.read_csv(trial.GUARDS)
    assert set(validation.seed) == set(trial.VALIDATION)
    assert set(trial.VALIDATION).isdisjoint(set(trial.KNOWN) | set(trial.FRESH) | set(trial.PILOT))
    assert len(validation) == 800 and not validation.duplicated([*previous.KEY, "policy"]).any()
    assert validation.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    failures = validation[validation.burned > 0]
    assert set(failures.seed) == {760004, 760047, 760169}
    assert failures.policy.eq("5AC.6-intermediate Double-DQN").all()
    fixed = validation[validation.policy == trial.LABEL]
    assert len(fixed) == 400 and fixed[previous.FAULTS].eq(0).all().all()
    for event in failures.itertuples():
        case = trial.group.make_case(event.seed, event.mixed)
        data = trial.evaluate(case)
        audited = trial.audit(case, data)[0]
        expected = fixed[(fixed.seed == event.seed) & (fixed.mixed == event.mixed)].iloc[0]
        assert all(
            audited[k] == pytest.approx(expected[k]) for k in [*previous.MEASURES, *previous.FAULTS]
        )
