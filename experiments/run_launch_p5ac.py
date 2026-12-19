"""Evaluate the same assignment features before and after Double-DQN training."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import train_launch_p5ac as learn

t = learn.trial
initial = lru_cache(maxsize=1)(learn.initial)


def evaluate(c, warm=False):
    return learn.rollout(c, initial() if warm else learn.models())[0]


def run(seed):
    c = learn.source.make_case(seed)
    rows = []
    for m in [True, False]:
        if not m:
            c.incoming = {}
        for warm in (True, False):
            d = evaluate(c, warm)
            a = t.base.audit(c, d)[0]
            rows.append(dict(a, warm=warm))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as pool:
        rows = []
        for i, r in enumerate(pool.map(run, t.DEV), 1):
            rows.extend(r)
            if i % 120 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby(["warm", "mixed"])[t.base.MEASURES[:6]].sum().to_string(),
                    flush=True,
                )
                print(
                    d[d[t.base.FAULTS + ["depleted"]].gt(0).any(axis=1)][
                        ["seed", "mixed", "warm"]
                    ].values.tolist(),
                    flush=True,
                )
    d.to_csv(t.path("dev"), index=False)
