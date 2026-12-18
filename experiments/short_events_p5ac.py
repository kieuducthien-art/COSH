"""Recreate the ledger for previously measured handoffs and verify the totals."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import short_p5ac as screen
from experiments.groups_p5ac import OUT, make_case, review

EVENTS = OUT / "p5ac_short_events.csv"


def collect(job):
    seed, modes = job
    case = make_case(seed)
    moves = []
    for mixed, expected in modes:
        if not mixed:
            case.incoming = {}
        data = screen.evaluate(case)
        for key in screen.MEASURES:
            if abs(expected[key] - data["metrics"][key]) > 1e-6:
                raise ValueError((seed, mixed, key))
        moves.extend(review(data)[1])
    return moves


def ledger():
    frame = pd.concat([pd.read_csv(screen.CHECK), pd.read_csv(screen.EXTENDED)], ignore_index=True)
    jobs = [
        (
            seed,
            [
                (bool(r["mixed"]), r)
                for r in group.sort_values("mixed", ascending=False).to_dict("records")
            ],
        )
        for seed, group in frame[frame.transfers > 0].groupby("seed")
    ]
    moves = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(collect, jobs), 1):
            moves.extend(batch)
            if i % 100 == 0:
                print(i, flush=True)
    return pd.DataFrame(moves)


def reconcile(frame, events):
    if (
        not events.net.gt(0).all()
        or events[events.delivered.gt(0)].duplicated([*screen.KEY, "slot"]).any()
    ):
        raise ValueError("Invalid transfer or repeated delivery")
    counts = events.groupby(screen.KEY).agg(
        count=("delivered", "size"),
        done=("delivered", lambda s: s.gt(0).sum()),
        recovered=("delivered", "sum"),
    )
    checked = frame.merge(counts, on=screen.KEY, how="outer", validate="1:1")
    if not (
        checked.transfers.eq(checked["count"].fillna(0))
        & checked.fulfilled.eq(checked.done.fillna(0))
    ).all():
        raise ValueError("Transfer counts disagree")
    checked["recovered"] = checked["recovered"].fillna(0)
    if checked.recovered.gt(checked.delivered).any():
        raise ValueError("Recovered cargo exceeds total delivery")
    return checked.drop(columns=["count", "done"])


if __name__ == "__main__":
    events = ledger()
    reconcile(pd.concat([pd.read_csv(screen.CHECK), pd.read_csv(screen.EXTENDED)]), events)
    events.to_csv(EVENTS, index=False)
    print(len(events), events.delivered.sum())
