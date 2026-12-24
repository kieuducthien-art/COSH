from copy import deepcopy

from src.orchestration.runtime import Twin
from src.orchestration.governance import measure, Window, replay

BASE = dict(
    shipment="S1",
    dock="D1",
    cutoff=10000,
    required={"a": "P1", "b": "P2", "c": "P3"},
    partial=False,
    miss_fee=100,
    short_fee=12,
)
JOB = ("order", dict(key="a", aisle="DRY", due=1000, penalty=900))
LOAD = ("loaded", dict(shipment="S1", pallet="P1"))


def simulate(events, until=11000):
    t = Twin()
    while t.now < until:
        t.tick(events.get(t.now, ()))
    return t


def test_single_fixed_charge_and_no_automatic_extension():
    events = {
        0: [("contract", BASE)],
        100: [("eta", dict(shipment="S1", eta=40000, version=2))],
        200: [("eta", dict(shipment="S1", eta=5000, version=1))],
    }
    t = simulate(events)
    assert t.loss == 100 and t.cost == 100
    settled = [r for r in t.bus.tap if r["topic"] == "settled"]
    assert len(settled) == 1 and settled[0]["missing"] == ["P1", "P2", "P3"]
    assert settled[0]["cutoff"] == 10000 and settled[0]["eta"] == 40000


def test_staged_is_not_delivery_and_partial_tariff_replays():
    events = {0: [("contract", dict(BASE, partial=True)), JOB, LOAD], 7000: [LOAD, LOAD]}
    before = simulate(events, 6500)
    assert before.done == 0 and "P1" in before.awaiting_load
    t = simulate(events)
    assert t.done == 1 and t.loss == 24
    initial = Twin()
    w = Window(initial, t.now, deepcopy(events), list(t.bus.tap), measure(t, initial))
    assert replay(w, t.policy) == w.observed
    assert w.observed.sla == 24
    assert sum(r["topic"] == "complete" for r in t.bus.tap) == 1


def test_late_confirmation_is_not_delivery():
    t = simulate({0: [("contract", BASE), JOB], 10100: [LOAD]})
    assert t.loss == 100 and t.done == 0 and "P1" in t.awaiting_load


def test_full_delivery_on_cutoff():
    t = simulate({0: [("contract", dict(BASE, required={"a": "P1"})), JOB], 10000: [LOAD]})
    assert t.loss == 0 and t.done == 1


def test_old_tariff_and_invalid_contract():
    t = simulate({0: [JOB, ("contract", BASE), ("contract", dict(BASE, miss_fee=-1))]})
    assert t.done == 1 and t.loss == 75 and not t.ledger.shipments
