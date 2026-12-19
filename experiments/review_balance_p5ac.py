"""Recheck all 3,360 warehouses after replacing the greedy return override.
Preserve the pilot ledger and the matching frozen control.
"""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import balance_p5ac as pilot
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import MEASURES, FAULTS
from src.planners.rl_dqn.balance_guard import BlastGuard
from src.planners.rl_dqn.balance import BundlePick, BundleMixed, BalanceDispatch
from src.simulation.cascade import initial_case, add_pedestrians

training = pilot.training
LABEL = pilot.LABEL
OUT = pilot.OUT
CHECK = OUT / "p5ac_balance_retest.csv"
EVENTS = OUT / "p5ac_balance_retest_events.csv"
ABLATION = OUT / "p5ac_balance_retest_frozen.csv"


class ReturnPick(BlastGuard, BundlePick):
    pass


class ReturnMixed(BlastGuard, BundleMixed):
    pass


def evaluate(case, *, control=False):
    if pilot.use_prior(case):
        return pilot.evaluate(case)
    mixed = bool(case.incoming)
    cfg = training.settings(mixed)
    data, _ = training.run(
        case,
        cfg,
        pilot.frozen() if control else training.models(),
        dispatcher=BalanceDispatch,
        vehicle=ReturnMixed if mixed else ReturnPick,
    )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed):
    c = initial_case(seed)
    rows, events, before = [], [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        if pilot.use_prior(c):
            continue
        if not hasattr(c, "people"):
            add_pedestrians(c)
        row, moves = audit(c, evaluate(c))
        row["fallback"] = False
        rows.append(row)
        events.extend(moves)
        if seed in pilot.last.SEEDS:
            before.append(audit(c, evaluate(c, control=True))[0])
    return rows, events, before


def generate():
    # A launch using the identical 5AC.11 path is already audited by the pilot.
    initial = pd.read_csv(pilot.CHECK)
    keep = initial[initial.fallback]
    if keep[FAULTS].to_numpy().any():
        raise ValueError("Unsafe fallback")

    def unchanged(path):
        return (
            pd.read_csv(path)
            .merge(keep[["seed", "mixed"]], on=["seed", "mixed"], validate="m:1")
            .to_dict("records")
        )

    rows, events, before = (
        keep.to_dict("records"),
        unchanged(pilot.EVENTS),
        unchanged(pilot.ABLATION),
    )
    with ProcessPoolExecutor(9) as pool:
        for i, (part, moves, control) in enumerate(pool.map(trial, pilot.ALL), 1):
            rows.extend(part)
            events.extend(moves)
            before.extend(control)
            if i % 400 == 0 or i == len(pilot.ALL):
                df = pd.DataFrame(rows)
                print(
                    i,
                    len(df),
                    [(r["seed"], r["mixed"]) for r in rows if any(r[k] for k in FAULTS)],
                    flush=True,
                )
                df.to_csv(CHECK, index=False)
                pd.DataFrame(events).to_csv(EVENTS, index=False)
                pd.DataFrame(before).to_csv(ABLATION, index=False)
    print(df[df.seed.isin(pilot.MATCHED)].groupby("mixed")[MEASURES].sum().to_string())


if __name__ == "__main__":
    generate()
