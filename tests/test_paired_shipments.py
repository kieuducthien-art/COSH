import json

import pytest

from experiments.paired_shipments import PROTOCOL, schedule, shift, summarize
from src.orchestration.economics import protects
from src.orchestration.runtime import Twin


def test_customer_guard_applies_to_each_shock_and_backlog():
    assert Twin().pricing == "pallet"
    ref = {"service": [(1, {"A": 1, "B": 0}), (0, {"A": 0, "B": 0})]}
    assert protects(ref, ref)
    for first in [(1, {"A": 0, "B": 1}), (2, {"A": 0, "B": 0})]:
        assert not protects({"service": [first, ref["service"][1]]}, ref)


def test_matched_information_and_held_layout():
    protocol = json.loads(PROTOCOL.read_text("utf8"))
    assert protocol["development"]["bypass"] != protocol["holdout"]["bypass"]
    seed = protocol["development"]["first"]
    a, b = [shift(protocol, "development", seed, "normal", arm)[0] for arm in ("B1", "B3")]
    assert a["inputs"] == b["inputs"]
    assert schedule(seed, "normal")[0][0] == schedule(seed, "vna")[0][0]
    for r in (a, b):
        assert r["completed"] + r["outstanding"] == 3
        assert r["terminal"] == 12 * r["outstanding"] and not r["violations"]


def test_block_claim_for_shifted_loss_and_missing_controls():
    p = json.loads(PROTOCOL.read_text("utf8"))
    p["holdout"].update(first=1, days=2)
    p["bootstrap"]["draws"] = 100
    times = {"B1": [1], "B3": [2]}
    rows = [
        dict(
            split="holdout",
            arm=arm,
            day=d,
            shock=s,
            cost=100 if arm == "B1" else 70,
            inputs=str((d, s)),
            violations=0,
            otif_A=1,
            otif_B=1,
            outstanding=0,
            sla=0,
            timeouts=0,
            releases=0,
        )
        for d in range(1, 3)
        for s in p["shocks"]
        for arm in times
    ]
    assert summarize(p, rows, times)["ci95"] == [30, 30]
    with pytest.raises(ValueError):
        summarize(p, rows[1:], times)
    rows[-1].update(otif_A=0, outstanding=1)
    result = summarize(p, rows, times)
    assert result["verdict"] == "inconclusive"
    assert set(result["blockers"]) == {"extra_backlog", "service_otif_A"}
    rows[-1]["inputs"] = "other"
    with pytest.raises(ValueError):
        summarize(p, rows, times)
