"""Hold back the updated charge network on mixed shifts. Test all known warehouse pairs."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import run_launch_p5ac as run

trial = run.t
base = trial.base
KNOWN = trial.KNOWN
LABEL = trial.LABEL


@lru_cache
def heads(mixed):
    nets = dict(run.learn.models())
    if mixed:
        nets["charge"] = run.learn.source.models()["charge"]
    return nets


def candidate(c):
    return run.learn.rollout(c, heads(bool(c.incoming)))[0]


def pair(seed):
    c = base.training.make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        row, _ = base.audit(c, candidate(c))
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(pair, KNOWN), 1):
            rows.extend(batch)
            if i % 240 == 0 or i == len(KNOWN):
                d = pd.DataFrame(rows)
                print(
                    i,
                    d[base.MEASURES[:6]].sum().tolist(),
                    d[d[base.FAULTS + ["depleted"]].gt(0).any(axis=1)][
                        ["seed", "mixed"]
                    ].values.tolist(),
                    flush=True,
                )
                d.to_csv(trial.path("candidate"), index=False)
    print(d.groupby("mixed")[base.MEASURES].sum().to_string())
