from copy import deepcopy
from pathlib import Path
import json
import pytest
from experiments.paired_shipments import PROTOCOL, shift
from src.orchestration.economics import fifo_projection, paired, rollout, shocks
from src.orchestration.ledger import Ledger
from src.orchestration.recovery import options
from src.orchestration.runtime import Twin

V3 = Path(__file__).resolve().parents[1] / "docs/orchestration/study/r07-v3.json"


def test_gate_parity_and_anchor():
    v = json.loads(V3.read_bytes())
    for protocol in (PROTOCOL, PROTOCOL.parent / "sensitivity/protocol.json"):
        old = json.loads(protocol.read_bytes())
        for k in (
            "shocks",
            "budget_ms",
            "duration_ms",
            "terminal_per_pallet",
            "min_customer_otif_delta",
            "max_extra_backlog_per_pair",
            "max_violations",
            "bootstrap",
            "rule",
        ):
            assert v[k] == old[k]
        assert v["holdout"]["first"] >= old["holdout"]["first"] + old["holdout"]["days"]
    assert v["arms"]["B1"] == "pallet" and Twin().pricing == "pallet"


def test_elapsed_service_and_expired_load():
    l = Ledger()
    for i, deadline in enumerate((4800, 5500, 7500)):
        l.receive(
            "contract",
            dict(
                shipment=str(i),
                required={str(i): str(i)},
                cutoff=deadline,
                dock="D",
                partial=False,
                miss_fee=50,
                short_fee=2,
            ),
            0,
        )
        l.shipments[str(i)].staged[str(i)] = 3000 + 100 * i
    assert fifo_projection(l, 4000, 2000) == {"0": {}, "1": {"1": 5100}, "2": {"2": 7100}}
    assert l.receive("loaded", dict(shipment="1", pallet="1"), 5100)
    assert fifo_projection(l, 6000, 2000)["2"] == {"2": 7100}


@pytest.mark.parametrize("case", ["failure", "vna", "normal"])
def test_confirmed_diagnostic_day_only(case):
    v = json.loads(V3.read_bytes())
    a, b = [shift(v, "holdout", 71006, case, k)[0] for k in ("B1", "B3")]
    assert a["inputs"] == b["inputs"]
    assert b["cost"] <= a["cost"] and b["outstanding"] <= a["outstanding"]
    assert b["otif_A"] >= a["otif_A"] and b["otif_B"] >= a["otif_B"]
    if case == "failure":
        assert b["cost"] < a["cost"]


def test_equivalence_with_independent_rollouts_and_budget_veto():
    from experiments.paired_shipments import schedule

    t = Twin(bypass=True, pricing="frontier", budget_ms=0)
    t.tick(schedule(71001, "normal")[0][0])
    assert not t.zone.locks and any(
        e["topic"] == "decision" and not e["plan"] and e["timed_out"] for e in t.bus.tap
    )
    t = deepcopy(t)
    plans, _ = options(t, float("inf"))
    sample = shocks(t)
    result = paired(t, plans, sample, "pallet")
    for p, r in zip(plans, result, strict=True):
        assert r["scenario_totals"] == [rollout(t, p, s, "pallet")["total"] for s in sample]
