from copy import deepcopy

from src.orchestration.__main__ import order
from src.orchestration.runtime import Twin
from src.orchestration.governance import Window, audit, measure


def test_dispatcher_lease_and_reconnect():
    t = Twin()
    t.tick([("network", dict(online=True, lease_ms=500))])
    for _ in range(10):
        t.tick()
    assert not t.online
    t.tick([order("x", "COLD", 2000)])
    assert "x" in t.pending
    t.tick([("network", dict(online=True))])
    assert t.online and not t.pending


def test_untrusted_commands_are_not_accepted():
    t = Twin()
    t.tick(
        [
            ("award", dict(truck="A")),
            ("policy", dict(sla=2)),
            ("sensor", dict(truck="A", speed=5)),
            ("supply", dict(tariff=float("nan"))),
            ("network", dict(online="true")),
            ("order", dict(key="x")),
            ("emergency", dict(active=True)),
        ]
    )
    assert len([e for e in t.bus.tap if e["topic"] == "rejected_input"]) == 6
    assert t.stop and t.policy.sla == 1 and t.bridge.tariff == 1


def test_deviation_alert_and_economic_ticket():
    t = Twin()
    t.edges["A"].battery = 26
    t.edges["B"].fault = t.edges["C"].fault = True
    initial = deepcopy(t)
    batches = {0: [order("a", "COLD", 1000)]}
    while t.now < 8000:
        t.tick(batches.get(t.now, ()))
    assert any(r.get("cause") == "deviation" for r in t.bus.tap)
    report = audit(Window(initial, t.now, batches, list(t.bus.tap), measure(t, initial)))
    assert any(r["critic"] == "economic" for r in report["tickets"])
    assert report["decision"] != "canary"
