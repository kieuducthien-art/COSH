"""Choose at the initial alarm. Compose ONLY whole, previously simulated trajectories.

The two branches use the same warehouse, clock and task order. A deployment can
call evaluate directly. The ledger builder reuses an entire row and every event
from the selected branch, with checks against the reference and the trace export.
"""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import review_balance_p5ac as review
from experiments import escape_p5ac as escape, external_escape_p5ac as external
from experiments.short_p5ac import KEY, check_safety
from src.simulation.cascade import initial_case
from src.core.heuristics import manhattan
from experiments.crossing_p5ac import audit

pilot = review.pilot
prior = pilot.prior
LABEL = pilot.LABEL
OUT = pilot.OUT
CHECK = OUT / "p5ac_balance_final.csv"
EVENTS = OUT / "p5ac_balance_final_events.csv"
MASK = OUT / "p5ac_balance_selection.csv"


def protected(case):
    (origin,) = case.frame(0)
    # A radius-two burst plus a one-cell clearance can close the top aisle.
    top = min(y for y, x in case.goods)
    reach = min(manhattan(origin, s) for s in case.goods)
    return top <= 3 or reach <= 6


def use_prior(case):
    return protected(case) or pilot.use_prior(case)


EDGE = OUT / "p5ac_balance_edge.csv"
EDGE_EVENTS = OUT / "p5ac_balance_edge_events.csv"
EDGE_FROZEN = OUT / "p5ac_balance_edge_frozen.csv"


def exposed_edge(case):
    return not case.incoming and any(case.layout.floor.exit[1] - x <= 4 for y, x in case.goods)


class EdgePick(review.ReturnPick):
    """Do not extend a trip away from the door behind a threatened right aisle."""

    def margin(self, face, lift):
        self.refresh()
        if (
            self.mode != "queue"
            and not (self.goal and self.goal.slot and self.goal.face == face)
            and self.rack_gap <= 6
            and self.home[face] > self.home[self.position]
            and any(face[0] > y and self.exit[1] - x <= 4 for y, x in self.case.goods)
        ):
            return -1000
        return super().margin(face, lift)


def evaluate(case, *, control=False, original=False):
    if use_prior(case):
        data = prior.evaluate(case)
        data["metrics"]["policy"] = LABEL
        return data
    if not original and exposed_edge(case):
        data, _ = review.training.run(
            case,
            review.training.settings(False),
            pilot.frozen() if control else review.training.models(),
            dispatcher=review.BalanceDispatch,
            vehicle=EdgePick,
        )
        data["metrics"]["policy"] = LABEL
        return data
    return review.evaluate(case, control=control)


def edge_trial(seed):
    case = initial_case(seed, False)
    if not exposed_edge(case) or use_prior(case):
        return None
    review.add_pedestrians(case)
    row, events = audit(case, evaluate(case))
    row["fallback"] = False
    frozen = audit(case, evaluate(case, control=True))[0] if seed in pilot.last.SEEDS else None
    return row, events, frozen


def edge_runs():
    rows, events, before = [], [], []
    flags = pd.read_csv(MASK)
    eligible = flags[~flags.mixed & ~flags.fallback]
    with ProcessPoolExecutor(7) as pool:
        for result in pool.map(edge_trial, eligible.seed, chunksize=4):
            if result is not None:
                row, moves, control = result
                rows.append(row)
                events.extend(moves)
                if control is not None:
                    before.append(control)
    frame = pd.DataFrame(rows)
    print(len(rows), frame[review.FAULTS].sum())
    frame.to_csv(EDGE, index=False)
    pd.DataFrame(events).to_csv(EDGE_EVENTS, index=False)
    pd.DataFrame(before).to_csv(EDGE_FROZEN, index=False)


def selection(seed):
    case = initial_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        rows.append(dict(seed=seed, mixed=mixed, fallback=use_prior(case)))
    return rows


def mask():
    with ProcessPoolExecutor(5) as pool:
        flags = pd.DataFrame(
            row for batch in pool.map(selection, pilot.ALL, chunksize=24) for row in batch
        )
    flags.to_csv(MASK, index=False)


def old_records():
    ledgers = [
        (prior.REVIEW, prior.REVIEW_EVENTS, False),
        (escape.CHECK, escape.EVENTS, True),
        (external.RETEST, external.REVIEW_EVENTS, True),
        (pilot.last.TEST, pilot.last.LEDGER, True),
    ]
    rows, events = [], []
    for path, ledger, mixed in ledgers:
        d = pd.read_csv(path)
        target = escape.LABEL if mixed and path != pilot.last.TEST else prior.LABEL
        rows.append(d[(d.policy == target) & (d.mixed == mixed)])
        moves = pd.read_csv(ledger)
        events.append(moves[moves.mixed == mixed])
    return pd.concat(rows, ignore_index=True), pd.concat(events, ignore_index=True)


def compose(flags):
    old, old_events = old_records()
    frame = pd.read_csv(review.CHECK)
    choices = flags.set_index(KEY).fallback.sort_index()
    if (
        not choices.index.is_unique
        or len(choices) != 2 * len(pilot.ALL)
        or set(flags.seed) != set(pilot.ALL)
        or choices.isna().any()
    ):
        raise ValueError("Missing initial dispatch decision")
    edge = pd.read_csv(EDGE)
    keys = edge.set_index(KEY).index
    if not keys.is_unique or edge.mixed.any() or choices.loc[keys].any():
        raise ValueError("Invalid right aisle sample")
    parts = []
    moves = []
    for origin, events, decision in (
        (old, old_events, True),
        (frame, pd.read_csv(review.EVENTS), False),
    ):
        source = origin.set_index(KEY).sort_index()
        if not source.index.equals(choices.index):
            raise ValueError("Warehouse/mode pairs do not match")
        keys = choices[choices == decision].index
        if not decision:
            keys = keys.difference(edge.set_index(KEY).index)
        parts.append(source.loc[keys].assign(fallback=decision, policy=LABEL))
        moves.append(events.merge(keys.to_frame(index=False), on=KEY, validate="m:1"))
    parts.append(edge.set_index(KEY))
    moves.append(pd.read_csv(EDGE_EVENTS))
    return pd.concat(parts).sort_index().reset_index()[frame.columns], pd.concat(
        moves, ignore_index=True
    )


def generate():
    df, events = compose(pd.read_csv(MASK))
    check_safety(df)
    df.to_csv(CHECK, index=False)
    events.to_csv(EVENTS, index=False)
    print(df[df.seed.isin(pilot.MATCHED)].groupby("mixed")[review.MEASURES].sum().to_string())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--mask", action="store_true")
    parser.add_argument("--edge", action="store_true")
    args = parser.parse_args()
    if args.edge:
        edge_runs()
    elif args.mask:
        mask()
    else:
        generate()
