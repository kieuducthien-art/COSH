"""Choose 5AC.17 or the established 5AC.16 at alarm time, before the first bid.

The selector consumes only the origin, dock and volatile rack coordinates.
Run each branch once per shift. Replay, audits and all training streams remain
separate. Cached outcomes are joined only after deciding the branch.
"""

from experiments import tour_p5ac as trial
from src.core.heuristics import manhattan
from src.simulation.cascade import initial_case


def allow_tour(origin, dock, racks):
    east = dock[1] - origin[1]
    if east <= 8 or origin[0] <= 5:
        return False
    gap = min(manhattan(origin, s) for s in racks)
    if gap <= 6 or any(dock[1] - x <= 4 or y <= 3 for y, x in racks):
        return False
    return True


def select(case):
    (origin,) = case.frame(0)
    return allow_tour(origin, case.layout.floor.exit, case.goods)


def decision(seed):
    case = initial_case(seed)
    return select(case)


TEST = range(983000, 983120)
RECHECK = (*trial.KNOWN, *trial.FRESH)


class RackGuard:
    """A two-cell flare beside the east aisle can trap a returning picker."""

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active:
            y, x = self.origin
            h = self.home[face]
            if face[0] > y and h >= 14:
                return -1000
            if face[1] < x and self.tick >= 8 and h >= self.home[self.position] + 2:
                return -1000
        return super().margin(face, lift)


class SafeDock(RackGuard, trial.previous.ScreenedDock):
    pass


class SafeNarrow(RackGuard, trial.previous.ScreenedNarrow):
    pass


def exposed(case):
    (origin,) = case.frame(0)
    dock = case.layout.floor.exit
    return (
        not case.incoming
        and dock[1] - origin[1] <= 8
        and min(manhattan(origin, s) for s in case.goods) <= 7
        and any(dock[1] - x <= 4 for y, x in case.goods)
    )


def evaluate(case):
    if select(case):
        return trial.evaluate(case)
    if exposed(case):
        data = trial.previous.evaluate(case, dock_types=(SafeNarrow, SafeDock))
    else:
        data = trial.previous.evaluate(case)
    data["metrics"]["policy"] = trial.LABEL
    return data


def simulate(seed, *, test):
    c = trial.training.make_case(seed)
    rows, events = [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        if not test and not exposed(c):
            continue
        row, moves = trial.audit(c, evaluate(c))
        rows.append(dict(row, tour=select(c), guard=exposed(c)))
        events.extend(moves)
        if test:
            rows.append(trial.audit(c, trial.previous.evaluate(c))[0])
    if test:
        rows.extend(trial.references(seed)[0])
    return rows, events


def candidates():
    for seed in RECHECK:
        case = initial_case(seed)
        case.incoming = {}
        if exposed(case):
            yield seed


def generate(test):
    from concurrent.futures import ProcessPoolExecutor
    from functools import partial
    import pandas as pd

    tag = "test" if test else "guard"
    seeds = TEST if test else list(candidates())
    print(tag, len(seeds), flush=True)
    rows, events = [], []
    with ProcessPoolExecutor(8) as pool:
        for batch, moves in pool.map(partial(simulate, test=test), seeds):
            rows.extend(batch)
            events.extend(moves)
    d = pd.DataFrame(rows)
    print(d.groupby("policy")[trial.MEASURES[:6]].sum().to_string(), flush=True)
    print(
        d[(d.policy == trial.LABEL) & d[trial.FAULTS].gt(0).any(axis=1)][
            ["seed", "mixed"]
        ].values.tolist(),
        flush=True,
    )
    d.to_csv(trial.OUT / f"p5ac_tour_{tag}.csv", index=False)
    pd.DataFrame(events).to_csv(trial.OUT / f"p5ac_tour_{tag}_events.csv", index=False)


if __name__ == "__main__":
    generate(False)
    generate(True)
