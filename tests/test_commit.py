from copy import deepcopy
from dataclasses import asdict
from time import monotonic
import pytest

from src.orchestration.__main__ import order
from src.orchestration.commit import ack, check, prepare, reconcile, revision
from src.orchestration.recovery import Plan, Assignment, options
from src.orchestration.runtime import Twin
from src.orchestration.governance import Window, measure, replay, gate, PolicyGate, Metrics
from src.orchestration.agents import Policy


def fixture():
    t = Twin()
    t.tick(
        [
            (
                "contract",
                dict(
                    shipment="A",
                    customer="tea",
                    dock="D",
                    cutoff=15000,
                    required={"x": "p"},
                    partial=False,
                    miss_fee=55,
                    short_fee=2,
                    makeup=26000,
                ),
            ),
            order("x", "DRY", 15000),
        ]
    )
    assert t.zone.locks == {"DRY": "A"}
    return t, Plan("transfer", (Assignment("B", "x"),))


def simulate(kind):
    t, plan = fixture()
    state = revision(t)
    if kind == "stale":
        t.bridge.tariff = 2
        assert prepare(t, plan, state, 10) is None
        return t
    if kind == "wan":
        t.tick([("wan", {"online": False})])
        state = revision(t)
    key = prepare(t, plan, state, 10)
    assert key and t.holds == {"DRY": "B"} and t.zone.locks == {"DRY": "A"}
    assert ack(t, key, "unknown") == "invalid"
    assert ack(t, key, "accept:B") == "pending" and ack(t, key, "accept:B") == "duplicate"
    assert ack(t, key, "bridge") == "pending"
    assert not t.edges["B"].order and t.edges["A"].order.key == "x"
    if kind in ("late", "lost", "lan", "change"):
        if kind == "change":
            t.tick([("sensor", dict(truck="B", obstacle=True))])
        elif kind == "lan":
            t.tick([("network", dict(online=False))])
        else:
            while t.now <= 1000:
                t.tick()
        assert check(t) == "uncertain"
        if kind != "lost":
            assert ack(t, key, "cancel:A") == "uncertain"
        assert t.zone.locks == {"DRY": "A"} and t.holds == {"DRY": "B"}
        assert t.edges["A"].position == "bay-A"
        assert reconcile(t, key, {}, t.zone.locks, []) == "rejected"
        if kind == "lan":
            assert reconcile(t, key, {"A": "x"}, t.zone.locks, t.tx.required) == "rejected"
            t.tick([("network", {"online": True})])
        assert reconcile(t, key, {"A": "x"}, t.zone.locks, t.tx.required) == "rollback"
        assert not t.holds and not t.tx and t.edges["A"].order.key == "x"
    else:
        assert ack(t, key, "cancel:A") == "committed"
        assert ack(t, key, "cancel:A") == "duplicate"
        assert not t.edges["A"].order and t.edges["B"].order.key == "x"
        assert t.zone.locks == {"DRY": "B"} and not t.holds and not t.tx
        assert sum(e["topic"] == "cancel" for e in t.bus.tap) == 1
    return t


@pytest.mark.parametrize("kind", ["ok", "wan", "lan", "lost", "late", "change", "stale"])
def test_ack(kind):
    t = simulate(kind)
    assert sum(bool(e.order and e.order.key == "x") for e in t.edges.values()) == 1
    assert "x" not in t.pending and not t.violations


def test_unrelated_completion_cannot_prevent_reconciliation():
    t, plan = fixture()
    t.emit("order", payload=order("y", "VNA", 15000)[1])
    other = Plan("assign", (Assignment("C", "y"),))
    key = prepare(t, other, revision(t), 9)
    for token in sorted(t.tx.required):
        ack(t, key, token)
    key = prepare(t, plan, revision(t), 10)
    while t.now <= 6000:
        t.tick()
    assert t.tx.uncertain and t.done == 1 and t.zone.locks == {"DRY": "A"}
    assert reconcile(t, key, {"A": "x"}, t.zone.locks, t.tx.required) == "rollback"


def test_transfer_after_fault_only_before_pickup():
    t, plan = fixture()
    t.auto_ack = False
    t.tick([("sensor", dict(truck="A", fault=True))])
    if not t.tx:
        assert prepare(t, plan, revision(t), 20)
    assert "cancel:A" in t.tx.required
    for token in sorted(t.tx.required):
        ack(t, t.tx.key, token)
    assert t.zone.locks["DRY"] != "A" and t.edges["A"].alarm == "fault"


def test_unauthorised_defer_and_missing_reservation():
    t, _ = fixture()
    t.emit("order", payload=order("y", "VNA", 1000)[1])
    moves = (Assignment("A", "y"),)
    assert prepare(t, Plan("assign", moves), revision(t), 10) is None
    key = prepare(t, Plan("defer", moves, "A"), revision(t), 10)
    t.holds.clear()
    assert ack(t, key, "bridge") == "uncertain" and t.zone.locks == {"DRY": "A"}


def test_makeup_only_after_bridge_and_cooldown():
    t, _ = fixture()
    t.emit("order", payload=order("y", "VNA", 1000)[1])
    p = Plan("defer", (Assignment("A", "y"),), "A")
    t.edges["A"].spent = 10
    assert prepare(t, p, revision(t), 1.5) is None
    key = prepare(t, p, revision(t), 5)
    assert ack(t, key, "cancel:A") == "pending"
    assert ack(t, key, "accept:A") == "pending" and not t.deferred
    assert ack(t, key, "bridge") == "committed"
    assert t.deferred["A"]["makeup"] == 26000 and t.ledger.shipments["A"].cutoff == 15000
    assert "x" in t.pending and not t.active_job(t.pending["x"])
    assert not any(a.job == "x" for p in options(t, monotonic() + 1)[0] for a in p.changes)
    assert t.edges["A"].no_switch_until > t.now


def test_trace_dispatch_and_counterfactual():
    events = {
        0: [
            (
                "contract",
                dict(
                    shipment="trip",
                    required={"x": "p"},
                    dock="D",
                    cutoff=8500,
                    partial=False,
                    short_fee=0,
                    miss_fee=200,
                ),
            ),
            order("x", "VNA", 8500),
            ("block", dict(cell="cross", active=True)),
        ],
        8000: [("loaded", dict(shipment="trip", pallet="p"))],
    }
    for bypass in (False, True):
        t = Twin(bypass=bypass)
        start = deepcopy(t)
        while t.now < 10000:
            t.tick(events.get(t.now, ()))
        assert t.done == int(bypass) and t.loss == (0 if bypass else 200)
        assert t.violations == 0
        w = Window(start, t.now, events, list(t.bus.tap), measure(t, start))
        assert replay(w, t.policy) == w.observed


def test_closed_work_not_reissued_and_timeout():
    t = Twin(budget_ms=0)
    t.tick(
        [
            (
                "contract",
                dict(
                    shipment="A",
                    required={"x": "p"},
                    dock="D",
                    cutoff=2000,
                    partial=False,
                    short_fee=0,
                    miss_fee=20,
                ),
            ),
            order("x", "DRY", 2000),
        ]
    )
    assert any(e["topic"] == "decision" and e["timed_out"] and not e["plan"] for e in t.bus.tap)
    t.budget_ms = 500
    while t.now < 5000:
        t.tick()
    assert t.loss == 20 and not t.zone.locks and "x" in t.pending
    assert measure(t, Twin()).outstanding == 1


def test_gate_requires_case_confirmation_at_boundary():
    t = Twin()
    g = PolicyGate()
    base = Metrics(100, 0, 0, 3, 0)
    trial = Metrics(90, 0, 0, 3, 0)
    s = [dict(failed=p, before=asdict(base), after=asdict(trial)) for p in ("AB", "AC", "BC")]
    assert gate(Policy(), Policy(sla=1.01), base, trial, [(base, trial)]) == "canary"
    report = dict(
        decision="canary",
        candidate=asdict(Policy(sla=1.01)),
        trial_aisle="DRY",
        tickets=[],
        stress=s,
        base=asdict(base),
        shadow=asdict(trial),
    )
    assert g.apply(t, report, 0) == "canary"
    t.now = 900000
    assert g.apply(t, dict(report, decision="promote", exposure=3), 1) == "rejected"
    assert (
        g.apply(
            t,
            dict(report, decision="promote", exposure=3, full=asdict(trial), confirmation="canary"),
            1,
        )
        == "promote"
    )
