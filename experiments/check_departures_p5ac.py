"""Freeze the fill-specific screen. Reuse previous runs only for unchanged pick-only shifts."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import departures_p5ac as trial

base = trial.previous
LABEL = "5AC.19 Double-DQN"
KNOWN = (*base.KNOWN, *base.FRESH)
CHECK = base.OUT / "p5ac_departure_regression.csv"


def tight_corner(origin, dock):
    """North and east crossings both have little room for a delayed replacement."""
    return origin[0] <= 6 and dock[1] - origin[1] <= 8


def use_screen(case):
    (origin,) = case.frame(0)
    return bool(case.incoming) and not tight_corner(origin, case.layout.floor.exit)


def selected():
    """Join cached paired runs by the same initial geometry as evaluate(), never by outcome."""
    from src.simulation.cascade import initial_case

    ref = reference()
    prior = pd.read_csv(CHECK)
    active = {s for s in KNOWN if use_screen(initial_case(s))}
    new = prior.mixed & prior.seed.isin(active)
    out = pd.concat([prior[new], ref[~(ref.mixed & ref.seed.isin(active))]], ignore_index=True)
    out["policy"] = LABEL
    if out.duplicated(["seed", "mixed"]).any() or len(out) != 2 * len(KNOWN):
        raise ValueError("Incomplete matched regression")
    return out.sort_values(["seed", "mixed"])


def evaluate(case):
    data = (
        trial.evaluate(case, "screen") if use_screen(case) else base.evaluate(case, group="release")
    )
    data["metrics"]["policy"] = LABEL
    return data


def one(seed):
    c = base.training.make_case(seed)
    return base.audit(c, evaluate(c))[0]


def reference():
    d = pd.concat(
        [pd.read_csv(base.path(group)) for group in ("release", "fresh")], ignore_index=True
    )
    return d[d.policy == base.LABEL].copy()


def check():
    ref = reference()
    dev = pd.read_csv(base.OUT / "p5ac_departure_dev.csv")
    keep = dev[(dev.policy == "screen") & dev.mixed]
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, row in enumerate(pool.map(one, KNOWN[len(base.DEV) :]), 1):
            rows.append(row)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d[base.MEASURES[:6]].sum().tolist(),
                    d[d[base.FAULTS + ["depleted"]].gt(0).any(axis=1)].seed.tolist(),
                    flush=True,
                )
    current = pd.concat([keep, pd.DataFrame(rows), ref[~ref.mixed]], ignore_index=True)
    current["policy"] = LABEL
    assert len(current) == 2 * len(KNOWN) and not current.duplicated(["seed", "mixed"]).any()
    current.sort_values(["seed", "mixed"]).to_csv(CHECK, index=False)
    for group in (ref, current):
        print(group.groupby("mixed")[base.MEASURES].sum().to_string())


if __name__ == "__main__":
    check()
