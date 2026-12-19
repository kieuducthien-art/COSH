"""Paired policy checks with the same frozen 5AC.18 Double-DQN networks."""

from concurrent.futures import ProcessPoolExecutor
from functools import partial

import pandas as pd

from experiments import peer_p5ac as previous
from src.planners.rl_dqn.departure import variants

OPTIONS = {"screen": (False, False), "opportunity": (True, False), "economy": (True, True)}


def evaluate(case, option):
    return previous.training.rollout(
        case, previous.training.models(), reserve="local", dispatchers=variants(*OPTIONS[option])
    )[0]


def simulate(seed, options):
    c = previous.training.make_case(seed)
    for_mixed = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        for option in options:
            data = evaluate(c, option)
            row, _ = previous.audit(c, data)
            for_mixed.append(dict(row, policy=option))
    return for_mixed


def run(seeds, options, path):
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(partial(simulate, options=options), seeds), 1):
            rows.extend(batch)
            if i % 60 == 0 or i == len(seeds):
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby(["mixed", "policy"])[
                        ["delivered", "fills", "empty_returns", "mana_used", "burned", "depleted"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
    d.to_csv(path, index=False)


if __name__ == "__main__":
    run(previous.DEV, list(OPTIONS), previous.OUT / "p5ac_departure_dev.csv")
