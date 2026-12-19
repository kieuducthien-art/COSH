"""Three-robot assignment with calibrated cost and accelerated return."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import train_balance_p5ac as training, external_slack_p5ac as last
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import MEASURES, FAULTS
from src.planners.rl_dqn.balance_guard import PilotPick, PilotMixed
from src.planners.rl_dqn.balance import BalanceDispatch

prior = training.prior
LABEL = training.LABEL
OUT = prior.OUT
MATCHED = (*last.SEEDS, *prior.MATCHED)
GUARDS = prior.prior.GUARDS
ALL = (*MATCHED, *GUARDS)
CHECK = OUT / "p5ac_balance_check.csv"
EVENTS = OUT / "p5ac_balance_events.csv"
ABLATION = OUT / "p5ac_balance_frozen.csv"


def use_prior(case):
    return prior.prior.use_prior(case) if case.incoming else prior.use_prior(case)


@lru_cache
def frozen():
    return training.initial()


def evaluate(case, *, control=False):
    if use_prior(case):
        data = prior.evaluate(case)
    else:
        mixed = bool(case.incoming)
        cfg = training.settings(mixed)
        data, _ = training.run(
            case,
            cfg,
            frozen() if control else training.models(),
            dispatcher=BalanceDispatch,
            vehicle=PilotMixed if mixed else PilotPick,
        )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed):
    c = training.make_case(seed)
    rows, events, before = [], [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        data = evaluate(c)
        row, moves = audit(c, data)
        row["fallback"] = use_prior(c)
        rows.append(row)
        events.extend(moves)
        if seed in last.SEEDS:
            base = evaluate(c, control=True) if not row["fallback"] else data
            before.append(audit(c, base)[0])
    return rows, events, before


def generate():
    rows, events, before = [], [], []
    with ProcessPoolExecutor(9) as pool:
        for i, (part, moves, control) in enumerate(pool.map(trial, ALL), 1):
            rows.extend(part)
            events.extend(moves)
            before.extend(control)
            if i % 200 == 0 or i == len(ALL):
                df = pd.DataFrame(rows)
                print(
                    i,
                    df[MEASURES[:6]].sum().tolist(),
                    [(r["seed"], r["mixed"]) for r in rows if any(r[k] for k in FAULTS)],
                    flush=True,
                )
                df.to_csv(CHECK, index=False)
                pd.DataFrame(events).to_csv(EVENTS, index=False)
                pd.DataFrame(before).to_csv(ABLATION, index=False)
    print(df[df.seed.isin(MATCHED)].groupby("mixed")[MEASURES].sum())
    # Pilot failures stay in the archive. The release check runs on the final policy.


if __name__ == "__main__":
    generate()
