"""Retrospective guard after two incidents in the final blinded comparison."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import north_clearance_p5ac as trial
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances
from src.core.heuristics import manhattan

base = trial.base
path = trial.path
baseline = trial.baseline
LABEL = trial.LABEL
KNOWN = trial.KNOWN
VALID = trial.VALID
BLIND = range(1103000, 1103240)


def block(c):
    if not c.incoming:
        return set()
    (origin,) = c.frame(0)
    y, x = origin
    floor = c.layout.floor
    gap = min(manhattan(origin, g) for g in c.goods)
    home = exit_distances(floor.grid, floor.exit)
    banned = set()
    for s in c.incoming:
        faces = c.layout.faces(s)
        h = min(home[q] for q in faces)
        lift = c.layout.service_ticks(s, "fill", 1, c.cfg)
        if (
            gap <= 6
            and min(manhattan(q, g) for q in faces for g in c.goods) <= 2
            and trial.previous.prev.trial.T(h) + lift + 4 >= 3 * (gap - 1)
        ):
            banned.add(s)
        east = floor.exit[1] - x
        if east <= 7 and s[0] > y and h >= 20:
            banned.add(s)
    return banned


def touches_north(c):
    # A two-cell blast may close the top lane completely.
    return any(y <= 2 for y, _ in c.goods)


def evaluate(c, *, wide=False):
    if not wide and not touches_north(c):
        return trial.evaluate(c)
    blocked = block(c)
    if not blocked:
        return trial.evaluate(c)
    return trial.evaluate(c, extra=blocked)


def run(seed):
    if not block(initial_case(seed)):
        return None
    c = base.training.make_case(seed)
    return base.audit(c, evaluate(c, wide=True))[0]


def verify():
    old = pd.read_csv(path("final")).drop(columns=["rechecked_delay"])
    pilot = pd.read_csv(path("blind"))
    ref = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(run, (*VALID, *KNOWN, *BLIND)) if r is not None]
    changed = pd.DataFrame(rows)
    mask = ref.mixed & ref.seed.isin(changed.seed)
    df = pd.concat([ref[~mask], changed], ignore_index=True)
    if (
        len(df) != 2 * (len(VALID) + len(KNOWN) + len(BLIND))
        or df.duplicated(["seed", "mixed"]).any()
    ):
        raise ValueError("Missing pair")
    df["rechecked_blast"] = df.mixed & df.seed.isin(changed.seed)
    df.to_csv(path("blast"), index=False)
    trial.previous.prev.trial.fit.limited.expanded.report(df)
    select()


def select():
    wide = pd.read_csv(path("blast"))
    retained = {
        int(k)
        for k in wide.loc[wide.rechecked_blast, "seed"]
        if touches_north(initial_case(int(k)))
    }
    old = pd.read_csv(path("final")).drop(columns=["rechecked_delay"])
    pilot = pd.read_csv(path("blind"))
    ref = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    df = pd.concat(
        [
            ref[~(ref.mixed & ref.seed.isin(retained))],
            wide[wide.mixed & wide.seed.isin(retained)][ref.columns],
        ],
        ignore_index=True,
    )
    df["rechecked_blast"] = df.mixed & df.seed.isin(retained)
    if len(df) != len(ref) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Missing pair")
    trial.previous.prev.trial.fit.limited.expanded.report(df)
    trial.previous.prev.trial.prior.prior.previous.validate(df)
    df.to_csv(path("retest"), index=False)


if __name__ == "__main__":
    verify()
