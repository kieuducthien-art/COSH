"""Protect northern putaways that must cross behind an early fire."""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from experiments import clearance_p5ac as trial
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances

base = trial.base
path = trial.path
baseline = trial.baseline
LABEL = trial.LABEL
PILOT = range(1073000, 1073240)
KNOWN = (*trial.KNOWN, *PILOT)
VALID = trial.VALID


def risky(c):
    (origin,) = c.frame(0)
    y, x = origin
    if y > 6 or not c.incoming:
        return set()
    floor = c.layout.floor
    home = exit_distances(floor.grid, floor.exit)
    east = floor.exit[1] - x
    declined = set()
    for slot in c.incoming:
        if slot[1] >= x or slot[0] > y:
            continue
        h = min(home[v] for v in c.layout.faces(slot))
        lift = c.layout.service_ticks(slot, "fill", 1, c.cfg)
        crossing = 2 * trial.T(h) + lift - trial.T(max(0, east - 2))
        # Allow five ticks to yield to pedestrians in the two northern lanes.
        if h >= 17 and crossing + 5 > 3.9 * y:
            declined.add(slot)
    return declined


def evaluate(c, *, wide=False):
    # Away from a confined corner, the original dispatcher can use the
    # extra aisle space. Rejecting an order can instead congest a shared face.
    if not wide and not trial.baseline.lock.tight(c):
        return trial.evaluate(c)
    blocked = risky(c)
    if not blocked:
        return trial.evaluate(c)

    class Putaway(trial.OuterLane):
        def actions(self, claimed=()):
            if self.mode == "queue":
                claimed = set(claimed) | blocked
            return super().actions(claimed)

    return trial.evaluate(c, Putaway)


def run(seed):
    if not risky(initial_case(seed)):
        return None
    c = base.training.make_case(seed)
    return base.audit(c, evaluate(c, wide=True))[0]


def verify():
    old = pd.read_csv(path("safe"))
    pilot = pd.read_csv(path("pilot"))
    all_rows = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(run, (*VALID, *KNOWN)) if r is not None]
    changed = pd.DataFrame(rows)
    mask = all_rows.mixed & all_rows.seed.isin(changed.seed)
    df = pd.concat([all_rows[~mask], changed], ignore_index=True)
    if len(df) != 2 * (len(VALID) + len(KNOWN)) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Missing pair")
    df["rechecked_fill"] = df.mixed & df.seed.isin(changed.seed)
    df.to_csv(path("north"), index=False)
    trial.fit.limited.expanded.report(df)
    return select()


def select():
    wide = pd.read_csv(path("north"))
    previous = pd.read_csv(path("safe"))
    pilot = pd.read_csv(path("pilot"))
    ref = pd.concat([previous, pilot[pilot.policy == LABEL][previous.columns]], ignore_index=True)
    changed = {
        int(s)
        for s in wide.loc[wide.rechecked_fill, "seed"]
        if trial.baseline.lock.tight(initial_case(int(s)))
    }
    selected = wide[wide.mixed & wide.seed.isin(changed)]
    df = pd.concat(
        [ref[~(ref.mixed & ref.seed.isin(changed))], selected[ref.columns]], ignore_index=True
    )
    df["rechecked_fill"] = df.mixed & df.seed.isin(changed)
    if len(df) != len(ref) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Incomplete selection")
    trial.fit.limited.expanded.report(df)
    trial.prior.prior.previous.validate(df)
    df.to_csv(path("selected"), index=False)


if __name__ == "__main__":
    verify()
