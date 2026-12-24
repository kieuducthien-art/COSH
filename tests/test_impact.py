from copy import deepcopy
import json
from pathlib import Path

from src.orchestration.runtime import Twin
from src.orchestration.__main__ import order

SOURCE = Path(__file__).resolve().parents[1] / "docs/orchestration/evidence/R03/input.jsonl"


def trace():
    batches = {}
    for line in SOURCE.read_text("utf8").splitlines():
        r = json.loads(line)
        batches.setdefault(r["t"], []).append((r["topic"], r["payload"]))
    return batches


def replay(events, end=24000):
    t = Twin()
    while t.now < end:
        t.tick(events.get(t.now, ()))
    return t


def rows(t, topic):
    return [r for r in t.bus.tap if r["topic"] == topic]


def test_source_dedup_before_cancel_and_conflicting_id():
    t = Twin()
    t.tick([order("x", "VNA", 15000)])
    b = ("block", dict(active=True, cell="VNA", source_id="ticket-9"))
    t.tick([b, b, ("block", dict(b[1], active=False))])
    assert len(rows(t, "interrupt")) == len(rows(t, "cancel")) == 1
    assert rows(t, "interrupt")[0]["graph"]["locks"] == {"VNA": "A"}
    assert rows(t, "rejected_input") and "VNA" in t.zone.blocked
    t.tick([("block", dict(active=False, cell="VNA"))])
    t.tick([("block", dict(active=True, cell="VNA"))])
    assert len({r["incident_id"] for r in rows(t, "interrupt")}) == 2


def test_fault_loaded_no_reissue_dock_propagation_and_ack():
    state = replay(trace(), 16000)
    e = state.edges["A"]
    assert e.loaded and e.alarm == "fault" and state.zone.locks["VNA"] == "A"
    assert "a" not in state.pending and sum(r["job"] == "a" for r in rows(state, "award")) == 1
    hits = rows(state, "interrupt")
    assert {r["cause"] for r in hits} >= {"fault", "block", "manual_vehicle", "unstable", "urgent"}
    assert sum(r["cause"] == "block" for r in hits) == 1
    first = hits[0]
    assert first["graph"]["held"] == {"A": "a"} and first["safety_stop"]
    assert ("truck:A", "lock:VNA") in first["graph"]["links"]
    assert ("shipment:S1", "dock:D1") in first["graph"]["links"]
    assert first["level"] != "L3" and any(
        r["level"] == "L3" and r["incident_id"] == first["incident_id"]
        for r in rows(state, "impact_update")
    )
    t = replay(trace())
    assert t.ledger.shipments["S1"].cutoff == 75000 and t.ledger.shipments["S1"].eta == 90000
    assert t.done == 2 and t.violations == 0

    def decisions(twin):
        return [{k: v for k, v in row.items() if k != "wall_ms"} for row in twin.bus.tap]

    assert decisions(t) == decisions(replay(deepcopy(trace())))


def test_protection_not_derived_from_logistics_level():
    t = Twin()
    t.tick([("sensor", dict(truck="C", unstable=True))])
    event = rows(t, "interrupt")[0]
    assert event["level"] == "L0" and event["safety_stop"] and t.edges["C"].alarm == "unstable"
    t.tick([("block", dict(cell="VNA", active=True)), ("block", dict(cell="cross", active=True))])
    assert [r["level"] for r in rows(t, "interrupt")] == ["L0", "L1", "L2"]
    assert not rows(t, "interrupt")[1]["safety_stop"]


def test_incident_vs_matched_control():
    events = trace()
    control = {k: v for k, v in events.items() if v[0][0] not in ("sensor", "block")}
    affected = replay(events)
    base = replay(control)
    assert base.done == affected.done == 2
    assert rows(base, "staged")[0]["t"] < rows(affected, "staged")[-1]["t"]
    assert rows(base, "settled")[0]["fee"] == rows(affected, "settled")[0]["fee"] == 0


def test_distinct_blockers_need_independent_clearance():
    t = Twin()
    t.tick(
        [
            ("block", dict(active=True, cell="VNA")),
            ("block", dict(active=True, cell="VNA", reason="manual_vehicle")),
        ]
    )
    assert [e["safety_stop"] for e in rows(t, "interrupt")] == [False, True]
    t.tick([("block", dict(active=False, cell="VNA"))])
    assert "VNA" in t.zone.blocked
    t.tick([("block", dict(active=False, cell="VNA", reason="manual_vehicle"))])
    assert not t.zone.blocked and not t.incidents.open
