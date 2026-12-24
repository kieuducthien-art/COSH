"""Paper controls. Synthetic fees in millions, kept separate from Twin units."""

from statistics import fmean
from .ledger import Ledger
from .economics import score_contracts

# Frequency per 100 common uniform draws and incremental operation expense.
ASSUMPTIONS = {
    "wait": (35, 5, 0.0),
    "detour": (20, 5, 0.10),
    "transfer": (10, 15, 0.08),
    "defer": (3, 100, 0.04),
}


def reference(detour=True, doomed=False, fee=2, allow_defer=True):
    ledger = Ledger()
    for name, price in (("A", fee), ("B", 3)):
        required = {name: name}
        if name == "A":
            required["other"] = "other"
        ledger.receive(
            "contract",
            dict(
                shipment=name,
                dock="out",
                cutoff=60,
                required=required,
                partial=False,
                miss_fee=price,
                short_fee=0,
            ),
            0,
        )
    costs = {}
    for action, (p, q, extra) in ASSUMPTIONS.items():
        if (action == "detour" and not detour) or (action == "defer" and not allow_defer):
            continue
        losses = []
        for i in range(100):
            cases = {
                "A": {"A": 61 if i < p else 60, "other": 61 if doomed else 60},
                "B": {"B": 61 if i < q else 60},
            }
            losses.append(sum(score_contracts(ledger, cases).values()) + extra)
        costs[action] = round(fmean(losses), 8)
    return dict(
        unit="synthetic_million",
        detour=detour,
        doomed=doomed,
        fee=fee,
        costs=costs,
        best=min(costs, key=costs.get),
    )


def examples():
    return [
        reference(),
        reference(detour=False),
        reference(doomed=True),
        reference(fee=36),
        reference(fee=36, allow_defer=False),
    ]
