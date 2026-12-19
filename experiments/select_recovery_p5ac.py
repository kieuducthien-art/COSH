"""Keep original bids on exposed long northern pickups, before scoring any job."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import limit_recovery_p5ac as limited
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances
from src.planners.rl_dqn.cadence import travel_ticks

base = limited.base
KNOWN = limited.KNOWN
DEV = limited.DEV
LABEL = limited.LABEL
path = limited.path
baseline = limited.expanded.before
previous = limited.expanded.prior


def late_lane(y, east, home, lift):
    """Allow five ticks for pedestrian delays through the two northern lanes."""
    return 23 <= home <= 33 and 2 * travel_ticks(home) + lift - travel_ticks(east) + 5 > 3.9 * y


def hold(c):
    if c.incoming or limited.corner(c):
        return False
    (origin,) = c.frame(0)
    y, x = origin
    if y < 8:
        return False
    floor = c.layout.floor
    east = floor.exit[1] - x
    home = exit_distances(floor.grid, floor.exit)
    for s in c.items:
        if s[0] > 4 or s[1] >= x or floor.exit[1] - s[1] > 33:
            continue
        h = min(home[face] for face in c.layout.faces(s))
        lift = c.layout.service_ticks(s, "pick", 1, c.cfg)
        if late_lane(y, east, h, lift):
            return True
    return False


def evaluate(c):
    if not hold(c):
        return limited.evaluate(c)
    d = baseline.evaluate(c)
    d["metrics"]["policy"] = LABEL
    return d


def flag(seed):
    return hold(initial_case(seed, False))


def reference():
    b = pd.concat(
        [pd.read_csv(previous.path(tag)) for tag in ("focus", "fresh")], ignore_index=True
    )
    return b[b.policy == baseline.LABEL].copy()


def combine(current, old, held, seeds=KNOWN):
    for table in (current, old):
        if (
            set(table.seed) != set(seeds)
            or len(table) != 2 * len(seeds)
            or table.duplicated(["seed", "mixed"]).any()
        ):
            raise ValueError("Expected exactly one matched pair per warehouse")
    selected = pd.concat(
        [current[current.mixed | ~current.seed.isin(held)], old[~old.mixed & old.seed.isin(held)]],
        ignore_index=True,
    )
    selected["policy"] = LABEL
    selected["held"] = ~selected.mixed & selected.seed.isin(held)
    return selected.sort_values(["seed", "mixed"])


def select():
    with ProcessPoolExecutor(6) as pool:
        held = [s for s, keep in zip(KNOWN, pool.map(flag, KNOWN)) if keep]
    print("Retained pick-only", len(held), flush=True)
    table = combine(pd.read_csv(path("limited")), reference(), held)
    limited.expanded.report(table)
    previous.prior.previous.validate(table)
    table.to_csv(path("selected"), index=False)
    return table


if __name__ == "__main__":
    select()
