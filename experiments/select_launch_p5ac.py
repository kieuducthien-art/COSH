"""Freeze the controller using only the initial fire and the job type."""

from src.simulation.cascade import initial_case
from experiments import check_launch_p5ac as test
import pandas as pd
from concurrent.futures import ProcessPoolExecutor

trial = test.trial
LABEL = test.LABEL
KNOWN = test.KNOWN
base = test.base
DEV = trial.DEV


def narrow(origin, dock, mixed):
    return bool(mixed) and origin[0] <= 7 and dock[1] - origin[1] <= 8


def retain(c):
    (origin,) = c.frame(0)
    return narrow(origin, c.layout.floor.exit, bool(c.incoming))


def evaluate(c):
    data = trial.previous.evaluate(c) if retain(c) else test.candidate(c)
    data["metrics"]["policy"] = LABEL
    return data


def use_previous(seed):
    return retain(initial_case(seed))


def select(ref, raw, held):
    key = ["seed", "mixed"]
    expected = pd.MultiIndex.from_product([KNOWN, [True, False]], names=key)
    frames = []
    for d in (ref, raw):
        if (
            d.duplicated(key).any()
            or len(d) != len(expected)
            or len(expected.difference(d.set_index(key).index))
        ):
            raise ValueError("Mismatched warehouses")
        frames.append(d.set_index(key).loc[expected].reset_index())
    ref, raw = frames
    mask = raw.mixed & raw.seed.isin(held)
    out = pd.concat([ref[mask], raw[~mask]], ignore_index=True)
    out["policy"] = LABEL
    out["retained"] = out.mixed & out.seed.isin(held)
    return out.sort_values(key)


def selected():
    with ProcessPoolExecutor(6) as pool:
        held = {s for s, x in zip(KNOWN, pool.map(use_previous, KNOWN)) if x}
    return select(trial.reference(), pd.read_csv(trial.path("candidate")), held)


if __name__ == "__main__":
    d = selected()
    d.to_csv(trial.path("selected"), index=False)
    for x in [d[d.seed.isin(DEV)], d]:
        print(x.groupby("mixed")[base.MEASURES].sum().to_string())
        print(
            "min",
            x.minimum.min(),
            "retained",
            x.retained.sum(),
            x[x[base.FAULTS + ["depleted"]].gt(0).any(axis=1)][["seed", "mixed"]].values.tolist(),
        )
