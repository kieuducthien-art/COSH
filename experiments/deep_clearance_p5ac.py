"""Reserve time before a long pick-only sortie behind the eastern crossing."""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from experiments import putaway_clearance_p5ac as prev
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances

base = prev.base
path = prev.path
baseline = prev.baseline
LABEL = prev.LABEL
PILOT = prev.PILOT
REVIEW = range(1083000, 1083240)
KNOWN = (*prev.KNOWN, *REVIEW)
VALID = prev.VALID


def deep(c):
    (origin,) = c.frame(0)
    y, x = origin
    floor = c.layout.floor
    east = floor.exit[1] - x
    if c.incoming or east > 9:
        return set()
    home = exit_distances(floor.grid, floor.exit)
    blocked = set()
    for slot in c.items:
        if slot[0] <= y or slot[1] <= x or slot[0] > 40:
            continue
        h = min(home[v] for v in c.layout.faces(slot))
        lift = c.layout.service_ticks(slot, "pick", 1, c.cfg)
        crossing = 2 * prev.trial.T(h) + lift - prev.trial.T(max(0, y - 2))
        if h >= 27 and crossing + 4 > 4.25 * east:
            blocked.add(slot)
    return blocked


def evaluate(c):
    blocked = deep(c)
    if not blocked:
        return prev.evaluate(c)

    class ShortPick(prev.trial.OuterLane):
        def actions(self, claimed=()):
            if self.mode == "queue":
                claimed = set(claimed) | blocked
            return super().actions(claimed)

    return prev.trial.evaluate(c, ShortPick)


def run(seed):
    if not deep(initial_case(seed, False)):
        return None
    c = base.training.make_case(seed, False)
    return base.audit(c, evaluate(c))[0]


def verify():
    old = pd.read_csv(path("selected")).drop(columns=["rechecked_fill"])
    pilot = pd.read_csv(path("review"))
    ref = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(run, (*VALID, *KNOWN)) if r is not None]
    changed = pd.DataFrame(rows)
    mask = ~ref.mixed & ref.seed.isin(changed.seed)
    df = pd.concat([ref[~mask], changed], ignore_index=True)
    if len(df) != 2 * (len(VALID) + len(KNOWN)) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Missing pair")
    df["rechecked_pick"] = ~df.mixed & df.seed.isin(changed.seed)
    df.to_csv(path("deep"), index=False)
    prev.trial.fit.limited.expanded.report(df)
    prev.trial.prior.prior.previous.validate(df)


if __name__ == "__main__":
    verify()
