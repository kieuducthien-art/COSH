"""Extra reserve for a two-lane approach when the east escape route is narrow."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import select_recovery_p5ac as first
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances

LABEL = first.LABEL
path = first.path
base = first.base
PILOT = range(1033000, 1033120)
KNOWN = (*first.KNOWN, *PILOT)
baseline = first.baseline


def narrow_detour(c):
    if c.incoming:
        return False
    (origin,) = c.frame(0)
    floor = c.layout.floor
    if floor.exit[1] - origin[1] > 6:
        return False
    home = exit_distances(floor.grid, floor.exit)
    return any(
        s[0] <= 4 and s[1] < origin[1] and 19 <= min(home[q] for q in c.layout.faces(s)) <= 33
        for s in c.items
    )


def evaluate(c):
    if not narrow_detour(c):
        return first.evaluate(c)
    data = baseline.evaluate(c)
    data["metrics"]["policy"] = LABEL
    return data


def flag(seed):
    return narrow_detour(initial_case(seed, False))


def select():
    pilot = pd.read_csv(path("pilot"))
    old = pd.concat([first.reference(), pilot[pilot.policy == baseline.LABEL]], ignore_index=True)
    candidate = pd.concat(
        [pd.read_csv(path("selected")), pilot[pilot.policy == LABEL]], ignore_index=True
    )
    with ProcessPoolExecutor(6) as pool:
        keep = [s for s, held in zip(KNOWN, pool.map(flag, KNOWN)) if held]
    table = first.combine(candidate, old, keep, KNOWN)
    table = table.rename(columns={"held": "narrow_detour"})
    first.limited.expanded.report(table)
    first.previous.prior.previous.validate(table)
    table.to_csv(path("guarded"), index=False)
    return table
