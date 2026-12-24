from pickle import dumps
from dataclasses import asdict
from time import monotonic

from src.orchestration.__main__ import order
from src.orchestration.runtime import Twin
from src.orchestration.recovery import Assignment, Plan, partition, reject, options, WAIT


def scene(bypass=True):
    # Pin the original R04 two-incumbent snapshot, independent of R05 rankings.
    t = Twin(bypass=bypass, pricing="legacy")
    t.tick(
        [
            (
                "contract",
                dict(
                    shipment="S",
                    dock="D",
                    customer="K",
                    cutoff=20000,
                    required={"x": "P"},
                    partial=False,
                    miss_fee=100,
                    short_fee=5,
                    makeup=50000,
                ),
            ),
            order("x", "DRY", 20000),
            order("y", "VNA", 21000),
        ]
    )
    t.emit("order", payload=order("z", "COLD", 8000, urgent=True)[1])
    return t


def catalogue():
    for condition in ("standard", "no_bypass", "cross_blocked", "emergency", "timeout"):
        t = scene(condition != "no_bypass")
        if condition == "cross_blocked":
            t.zone.blocked.add("cross")
        if condition == "emergency":
            t.stop = True
        proposals, reasons = options(t, monotonic() + (-1 if condition == "timeout" else 1))
        yield dict(
            condition=condition,
            parts=partition(t),
            proposals=[asdict(p) for p in proposals],
            rejected=reasons,
        )


def test_enumeration_controls_and_no_side_effects():
    t = scene()
    prev = dumps(t)
    plans, reasons = options(t, monotonic() + 1)
    assert prev == dumps(t)
    assert {p.action for p in plans} >= {"wait", "assign", "transfer", "swap", "defer", "detour"}
    assert all(not reject(t, p) for p in plans)
    t.emit("order", payload=order("competes", "DRY", 22000)[1])
    assert options(t, monotonic() + 1)[1]["reservation"] > 0
    assert any(p.action == "swap" and {a.job for a in p.changes} == {"x", "y"} for p in plans)
    t.wan = False
    assert reject(t, next(p for p in plans if p.defer)) == "unconfirmed_makeup"


def test_path_exists_and_deadline_controls():
    normal, linear, cross, stop, timeout = catalogue()
    assert not any(a["detour"] for p in linear["proposals"] for a in p["changes"])
    assert all(a["detour"] for p in cross["proposals"] for a in p["changes"])
    assert len(cross["proposals"]) > 1
    assert stop["proposals"] == [] and stop["rejected"] == {"protected_or_offline": 1}
    assert timeout["proposals"] == [asdict(WAIT)] and timeout["rejected"]["budget"] == 1
    assert normal["parts"]["open"] == ["z"]


def test_frozen_loaded_lock_and_no_exit():
    t = scene()
    name = t.zone.locks["DRY"]
    e = t.edges[name]
    e.position = e.approach
    e.reverse_clear = False
    other = next(k for k, v in t.edges.items() if not v.order)
    plan = Plan("transfer", (Assignment(other, "x"),))
    assert reject(t, plan) == "no_exit"
    e.loaded = True
    assert reject(t, plan) == "frozen"
    assert partition(t)["frozen"][name] == "x"
    assert all(not any(a.job == "x" for a in p.changes) for p in options(t, monotonic() + 1)[0])


def test_battery_load_stock_and_incompatible_fork():
    t = scene()
    e = next(e for e in t.edges.values() if not e.order)
    p = Plan("assign", (Assignment(e.name, "z"),))
    e.battery = 19
    assert reject(t, p) == "battery"
    e.battery = 90
    e.capacity = 500
    assert reject(t, p) == "equipment"
    e.capacity = 1000
    e.forks = ("long",)
    assert reject(t, p) == "equipment"
    e.forks = ("standard",)
    t.bridge.stock["COLD"] = 0
    assert reject(t, p) == "stock"
    t.zone.blocked.add("out")
    t.bridge.stock["COLD"] = 1
    assert reject(t, p) == "blocked"
