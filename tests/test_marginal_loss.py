from dataclasses import replace
from time import monotonic
import pytest
from src.orchestration.agents import Policy
from src.orchestration.cases import initial, learn
from src.orchestration.controls import examples
from src.orchestration.economics import (
    dock_times,
    score_contracts,
    rollout,
    paired,
    shocks,
    choose,
    Shock,
)
from src.orchestration.governance import gate, measure, Metrics
from src.orchestration.recovery import options, WAIT
from src.orchestration.runtime import Twin
from src.orchestration.__main__ import order


def setup():
    t = Twin(bypass=True)
    for sid, key, fee in [("S1", "a", 50), ("S2", "b", 120)]:
        t.emit(
            "contract",
            payload=dict(
                shipment=sid,
                dock="D",
                customer=sid,
                required={key: sid},
                cutoff=9000,
                partial=False,
                miss_fee=fee,
                short_fee=0,
            ),
        )
        t.emit("order", payload=order(key, "DRY" if key == "a" else "VNA", 20000)[1])
    return t


def test_four_choices_and_reversals():
    first, *others = examples()
    assert first["costs"] == {"wait": 0.85, "detour": 0.65, "transfer": 0.73, "defer": 3.1}
    assert [r["best"] for r in [first, *others]] == [
        "detour",
        "transfer",
        "wait",
        "defer",
        "transfer",
    ]


def test_shared_dock_and_same_shocks():
    t = setup()
    for s in t.ledger.shipments.values():
        s.staged[s.shipment] = 7000
    times = dock_times(t.ledger, 0, 2000)
    assert times == {"S1": {"S1": 9000}, "S2": {"S2": 11000}}
    assert score_contracts(t.ledger, times) == {"S1": 0, "S2": 120}
    assert all(not s.loaded for s in t.ledger.shipments.values())
    t = setup()
    plans, _ = options(t, monotonic() + 2)
    vals = paired(t, plans, shocks(t))
    assert len(vals) == len(plans) > 4
    assert vals[0]["expected"]["backlog"] == 24
    assert all(len(v["scenario_totals"]) == 3 for v in vals)
    assert any(v["customers"]["S2"] < 0 for v in vals)
    for v in vals:
        assert sum(v["customers"].values()) == pytest.approx(v["delta"]["contract"])
        assert sum(
            v["delta"][k] for k in ("contract", "operation", "independent", "switch", "backlog")
        ) == pytest.approx(-v["recovery_value"])
    assert choose(t, plans, vals) != WAIT
    assert paired(t, plans, shocks(t), deadline=0) == []
    assert choose(t, plans, []) is None
    assert not t.zone.locks and t.cost == 0


def test_partial_contract_and_unreleased_work_are_not_lost():
    t = Twin()
    t.tick(
        [
            (
                "contract",
                dict(
                    shipment="S",
                    dock="D",
                    required={"x": "a", "y": "b", "z": "c"},
                    cutoff=8000,
                    partial=True,
                    miss_fee=50,
                    short_fee=5,
                ),
            ),
            order("x", "DRY", 1000),
        ]
    )
    assert measure(t, Twin()).outstanding == 3
    assert score_contracts(t.ledger, {"S": {"a": 7000}}) == {"S": 10}
    assert score_contracts(t.ledger, {"S": {}}) == {"S": 50}
    assert rollout(t, WAIT, Shock(5000, 1000), "shipment")["contract"] == 10
    assert rollout(t, WAIT, Shock(5000, 3000), "shipment")["contract"] == 50


def test_contract_learning_and_global_gate():
    s = initial("sme-ecom-brown")
    rows = [dict(topic="complete", shipment="S", battery=45, late=0, aisle="DRY")] * 3
    assert learn(s, rows)["evidence"]["sla"] == 0
    u = learn(s, rows + [dict(topic="settled", reason="partial")])
    assert u["factors"]["sla"] > 1.09 and u["evidence"]["sla"] == 1
    b = Metrics(100, 0, 0, 3, 0)
    assert gate(Policy(sla=1.25), Policy(sla=1.35), b, replace(b, cost=92), [(b, b)]) == "bounds"
    assert gate(Policy(), Policy(sla=1.05), b, replace(b, cost=92, completed=2), [(b, b)]) == "risk"


def test_shared_aisle_later_fee_not_booked_as_current_loss():
    t = Twin()
    batch = []
    for key, due, fee in (("soon", 8500, 100), ("later", 50000, 300)):
        batch.extend(
            [
                (
                    "contract",
                    dict(
                        shipment=key,
                        dock="D",
                        required={key: key},
                        cutoff=due,
                        partial=False,
                        miss_fee=fee,
                        short_fee=1,
                    ),
                ),
                order(key, "DRY", due),
            ]
        )
    t.tick(batch)
    assert t.edges["A"].order.key == "soon"
    assert all(
        s["customers"]["later"] == 0
        for e in t.bus.tap
        if e["topic"] == "decision"
        for s in e["scores"]
    )


def test_approved_forecast_no_ground_truth_leak():
    t = Twin()
    t.emit("order", payload=order("c", "COLD", 10000)[1])
    plans, _ = options(t, monotonic() + 1)
    base = paired(t, plans, shocks(t))
    t.cold_factor = 1.1
    assert paired(t, plans, shocks(t)) == base
    t.policy = Policy(cold=1.51, wear=1.1)
    assert paired(t, plans, shocks(t)) != base
