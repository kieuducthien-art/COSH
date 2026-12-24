import json
from copy import deepcopy
from dataclasses import asdict, replace
from itertools import combinations

import pytest
from cryptography.fernet import Fernet

from src.orchestration.__main__ import demo, order
from src.orchestration.agents import Edge, Policy, Zone, Bridge, auction, Order
from src.orchestration.governance import (
    WINDOW,
    Metrics,
    Window,
    PolicyGate,
    audit,
    gate,
    measure,
    replay,
    local_fit,
    federated,
)
from src.orchestration.runtime import Twin


def run(twin, end, stream=None):
    while twin.now < end:
        twin.tick((stream or {}).get(twin.now, ()))
        cells = [e.position for e in twin.edges.values()]
        assert len(set(cells)) == 3
        assert all(
            not e.order or twin.zone.locks[e.order.aisle] == e.name for e in twin.edges.values()
        )
    return twin


def records(t, kind):
    return [e for e in t.bus.tap if e["topic"] == kind]


def test_joint_assignment_beats_cheapest_single_bid():
    t = Twin()
    t.edges["C"].fault = True
    t.edges["B"].efficiency = 0.75
    t.tick([order("a", "DRY", 1000), order("b", "VNA", 1000, fork="long")])
    assert t.zone.locks == {"DRY": "A", "VNA": "B"}


def test_exclusion_duplicate_inventory_and_limits():
    t = Twin()
    a = order("a", "VNA", 10000)
    t.tick(
        [
            a,
            a,
            order("b", "VNA", 10000),
            order("c", "DRY", 10000, kg=1800),
            ("supply", dict(stock={"VNA": 1})),
        ]
    )
    run(t, 15000)
    assert t.done == 1 and len(t.pending) == 2
    assert len(records(t, "heartbeat")) == 90
    assert len(records(t, "award")) == 1


@pytest.mark.parametrize("extra,winner", [(1.14, "a"), (1.16, "b")])
def test_preempt_requires_net_gain(extra, winner):
    e = Edge("A")
    e.order = Order("a", "DRY", 0, 10)
    e.spent = 1
    challenger = Order("b", "DRY", 0, 10 + extra)
    assert (
        auction([e], [e.order, challenger], 0, Bridge(), Zone(), lambda j: Policy())[0].job.key
        == winner
    )


def test_reflex_stops_before_movement_and_emergency_clear_preserves_obstacle():
    t = run(Twin(), 1000, {0: [order("a", "DRY", 5000)]})
    t.tick([("sensor", dict(truck="A", obstacle=True)), ("emergency", dict(active=True))])
    t.tick([("emergency", dict(active=False))])
    run(t, 3000)
    assert t.edges["A"].alarm == "obstacle" and t.edges["A"].position == "bay-A"
    t.tick([("sensor", dict(truck="A", obstacle=False))])
    run(t, 10000)
    assert t.done == 1


@pytest.mark.parametrize("at,delivered", [(1050, 0), (2050, 0), (3050, 1)])
def test_network_loss(at, delivered):
    t = run(
        Twin(),
        11000,
        {
            0: [order("a", "DRY", 20000)],
            at: [("network", dict(online=False))],
            4000: [order("b", "VNA", 5000, urgent=True)],
        },
    )
    assert t.done == delivered and not t.zone.locks
    assert all(e.position == e.bay for e in t.edges.values())
    assert len(records(t, "award")) == 1
    t.tick([("network", dict(online=True))])
    run(t, 22000)
    assert t.done == 2


def test_guard_does_not_reverse_when_bay_blocked():
    t = Twin()
    stream = {
        0: [order("a", "DRY", 50000), order("b", "VNA", 2000, urgent=True)],
        1200: [("block", dict(cell="cross", active=True))],
    }
    run(t, 2000, stream)
    truck = t.zone.locks["DRY"]
    t.tick([("sensor", dict(truck=truck, reverse_clear=False))])
    run(t, 6500)
    assert records(t, "hold") and not records(t, "yield")
    t.tick([("sensor", dict(truck=truck, reverse_clear=True))])
    run(t, 7100)
    assert records(t, "yield")[0]["truck"] == truck
    assert t.edges[truck].position == t.edges[truck].bay


def test_fault_reassigns_and_loaded_fault_preserves_lock():
    t = run(Twin(), 1500, {0: [order("a", "COLD", 10000)]})
    t.tick([("sensor", dict(truck="A", fault=True))])
    assert t.zone.locks["COLD"] != "A"
    run(t, 4500)
    name = t.zone.locks["COLD"]
    t.tick([("sensor", dict(truck=name, fault=True))])
    run(t, 10000)
    assert t.edges[name].loaded and t.zone.locks["COLD"] == name and not t.done


def test_charge_and_supply():
    t = Twin()
    t.tick([("supply", dict(tariff=0.5))])
    assert records(t, "charge")[0]["truck"] == "C"
    run(t, 20000)
    assert t.edges["C"].battery >= 90


def test_snapshot_replay_and_stress():
    initial = Twin()
    inputs = {k: v for k, v in demo().items() if k < 100000}
    t = run(deepcopy(initial), 100000, inputs)
    window = Window(initial, t.now, inputs, list(t.bus.tap), measure(t, initial))
    assert replay(window, Policy()) == window.observed
    assert replay(window, Policy(), ("A", "B")).sla > window.observed.sla
    result = audit(window, dict(before=0, after=1, personalized=1.8))
    assert result["decision"] == "veto" and result["contingency"]
    assert not initial.pending and initial.now == 0
    window.observed = replace(window.observed, cost=1)
    assert audit(window)["decision"] == "replay_mismatch"


def test_local_fit_and_negative_transfer():
    def site(x):
        return [dict(aisle="COLD", truck="sensitive", base=2, energy=2 * x) for _ in range(10)]

    key = Fernet(Fernet.generate_key())
    assert json.loads(key.decrypt(local_fit(site(1), key))) == [10, 1]
    assert federated(site(1), [], 1) is None
    result = federated(site(1), [site(2)], 1)
    assert result["after"] > result["before"]
    assert 1 < result["personalized"] < result["global_mean"]


BASE = Metrics(100, 5, 0, 8, 0)
BETTER = replace(BASE, cost=96)
OLD = Policy()
NEW = replace(OLD, wear=1.1)


def test_gate_constraints():
    assert gate(OLD, NEW, BASE, BETTER, [(BASE, BASE)]) == "canary"
    assert gate(OLD, NEW, BASE, replace(BASE, cost=97), [(BASE, BASE)]) == "gain"
    assert gate(OLD, NEW, BASE, BETTER, [(BASE, replace(BASE, sla=6))]) == "risk"
    assert gate(OLD, NEW, BASE, replace(BETTER, violations=1), [(BASE, BASE)]) == "risk"
    assert gate(OLD, replace(OLD, sla=0.89), BASE, BETTER, [(BASE, BASE)]) == "bounds"
    assert gate(OLD, NEW, BASE, BETTER, [], True) == "veto"
    assert gate(OLD, NEW, BASE, replace(BASE, cost=float("nan")), [(BASE, BASE)]) == "invalid"
    with pytest.raises(TypeError):
        Policy(brake=False)


@pytest.mark.parametrize("action", ["rollback", "promote"])
def test_gated_canary_and_stale_report(action):
    t = Twin()
    t.tick([order("a", "DRY", 30000)])
    assigned = t.edges["A"].order
    controller = PolicyGate()
    report = dict(
        decision="canary",
        candidate=asdict(NEW),
        base=asdict(BASE),
        shadow=asdict(BETTER),
        tickets=[],
        stress=[
            dict(failed=p, before=asdict(BASE), after=asdict(BASE))
            for p in combinations(t.edges, 2)
        ],
    )
    assert controller.apply(t, report, 0) == "canary"
    assert t.policy_for(assigned) == OLD and t.policy_for(replace(assigned, aisle="COLD")) == NEW
    assert controller.apply(t, report, 0) == "stale"
    assert controller.apply(t, dict(decision=action), 1) == "pending"
    t.now += WINDOW
    assert controller.apply(t, dict(decision="promote"), 1) == "rejected"
    assert (
        controller.apply(
            t, dict(decision=action, exposure=4, base=asdict(BASE), shadow=asdict(BETTER)), 1
        )
        == action
    )
    assert t.trial is None and t.policy == (NEW if action == "promote" else OLD)
    assert t.edges["A"].order == assigned


def test_canary_replay_rolls_back_regression():
    initial = Twin()
    initial.trial = NEW
    stream = {i * 8000: [order(str(i), "COLD", 100000)] for i in range(3)}
    t = run(deepcopy(initial), 30000, stream)
    window = Window(initial, t.now, stream, list(t.bus.tap), measure(t, initial))
    assert audit(window)["decision"] == "promote"
    window.observed = replace(window.observed, cost=999)
    assert audit(window)["decision"] == "rollback"
