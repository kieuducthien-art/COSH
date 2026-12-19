"""Evaluate frozen 5AC.25 and .24R on the first untouched block after training."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import numpy as np
from experiments import remaining_p5ac as trial

FRESH = tuple(range(1113000, 1113240))
ORDER = ("5O", "5S", "5AB", "5AC.24R", "5AC.25")
study = trial.study
shared = trial.fit.trial.prior.shared
DOC = trial.fit.trial.prior.DOC
path = trial.path


def check():
    study.check_split()
    cfg = trial.fit.settings()
    held = set(FRESH)
    if held.intersection(trial.fit.trial.KNOWN) or len(held) != 240:
        raise ValueError("Repeated evaluation warehouse")
    for key, n in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        if held.intersection(range(cfg[key], cfg[key] + cfg[n])):
            raise ValueError("Evaluation overlaps model selection")


def evaluate_seed(seed):
    return shared.replay(seed, trial, trial.previous)[2]


def benchmark():
    check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(evaluate_seed, FRESH), 1):
            rows.extend(batch)
            if i % 60 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby("policy")[
                        ["delivered", "fills", "mana_used", "empty_returns", "burned", "zero"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                d.to_csv(path("fresh"), index=False)
    return d


def matched():
    check()
    current = pd.read_csv(path("dev"))
    previous = pd.read_csv(study.path("revised"))
    refs = study.reference.paired()
    refs = refs[refs.name.isin(ORDER[:3])]
    data = {}
    for group, seeds, rows in [
        ("dev", study.DEV, pd.concat([refs, previous, current], ignore_index=True)),
        ("fresh", FRESH, pd.read_csv(path("fresh"))),
    ]:
        frame = shared.compare(rows, seeds, order=ORDER, label=trial.LABEL)
        # The older comparison API adds midpoint counts to final-position counts.
        # Keep the categories separate in this dashboard.
        mask = frame.name == "5AC.25"
        frame.loc[mask, "conflicts"] -= frame.loc[mask, "midpoint_conflicts"]
        for key in ORDER[-2:]:
            z = frame[frame.name == key]
            if (
                z[list(study.reference.FIELDS)].isna().any().any()
                or not z.departures.eq(z.returns + z.unfinished).all()
            ):
                raise ValueError("Missing audit data")
        data[group] = frame
    return data


def uncertainty(frame, policy):
    """Resample warehouses within distance, keeping both tasks and all arms together."""
    rng = np.random.default_rng(2501)
    fields = {"delivered": "5O", "fills": "5S", "mana_used": "5AB", "empty_returns": "5AB"}
    result = []
    for key, control in fields.items():
        a = frame.groupby(["distance", "seed", "name"])[key].sum().unstack()
        delta = a[policy] - a[control]
        boot = np.zeros(5000)
        for _, group in delta.groupby(level=0):
            boot += rng.choice(group.values, (len(boot), len(group))).sum(axis=1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        result.append(
            dict(
                metric=key,
                control=control,
                delta=delta.sum(),
                low=round(lo, 2),
                high=round(hi, 2),
                more=int(delta.gt(0).sum()),
                less=int(delta.lt(0).sum()),
                tie=int(delta.eq(0).sum()),
            )
        )
    return pd.DataFrame(result)


if __name__ == "__main__":
    benchmark()
