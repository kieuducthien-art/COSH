"""Build empty-return labels for real trips. Keep queue observations separate from outcomes."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from experiments import peer_p5ac as previous
from src.planners.rl_dqn.departure import launch_features
from src.planners.rl_dqn.peer_cost import EastPeerDispatch, PeerDispatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "p5ac_departures.csv"
TRAIN = previous.KNOWN[240:1440]
VALID = previous.KNOWN[1440:1680]


class Record:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        if not hasattr(self, "observed"):
            self.observed = {}
        if r.mode == "queue":
            for a in actions:
                if a.slot:
                    self.observed[r.tick, r.number, a.slot] = launch_features(r, a)
        return scores


class RecordDock(Record, PeerDispatch):
    pass


class RecordEast(Record, EastPeerDispatch):
    pass


def departures(bot, number, dock, observed):
    """Attach the last dock decision to the first cell beyond the exit, even after yielding."""
    events = {tick: kind for tick, kind, *_ in bot["events"]}
    pending = None
    filled = False
    trip = None
    for tick, frame in enumerate(bot["frames"]):
        pos, mode = frame[:2]
        if mode in ("burn", "off", "empty"):
            raise ValueError("Training data must consist of fully returned trips")
        if pos is None or tuple(pos) == tuple(dock):
            if trip is not None:
                yield dict(trip, empty=int(not (filled or events.get(tick) == "drop")))
                trip = None
            if pos is None or mode == "drop":
                pending = None
            elif frame[5]:
                pending = observed.get((tick, number, tuple(frame[5])), pending)
            continue
        if trip is None:
            if pending is None:
                raise ValueError(f"Missing launch for robot {number} at {tick}")
            trip = pending
            pending = None
            filled = False
        filled = filled or events.get(tick) == "fill"
    if trip is not None:
        raise ValueError("Unfinished trip")


def collect(seed):
    c = previous.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        data, agent = previous.training.rollout(
            c, previous.training.models(), reserve="local", dispatchers=(RecordDock, RecordEast)
        )
        observations = getattr(agent, "observed", {})
        shifts = [
            dict(seed=seed, mixed=mixed, **row)
            for j, b in enumerate(data["robots"])
            for row in departures(b, j, data["dock"], observations)
        ]
        scores = data["metrics"]
        if (len(shifts), sum(r["empty"] for r in shifts)) != (
            scores["departures"],
            scores["empty_returns"],
        ):
            raise ValueError((seed, mixed, "Trip audit mismatch"))
        rows.extend(shifts)
    return rows


def audit_labels(df):
    ref = pd.read_csv(previous.path("release"))
    actual = df.groupby(["seed", "mixed"])["empty"].agg(["size", "sum"])
    ref = ref[ref.seed.isin((*TRAIN, *VALID))].set_index(["seed", "mixed"])
    counts = actual.reindex(ref.index, fill_value=0)
    if not (counts.to_numpy() == ref[["departures", "empty_returns"]].to_numpy()).all():
        raise ValueError("Departure counts differ from the released baseline")


if __name__ == "__main__":
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, items in enumerate(pool.map(collect, (*TRAIN, *VALID)), 1):
            rows.extend(items)
            if i % 240 == 0:
                print(i, len(rows), sum(r["empty"] for r in rows), flush=True)
    df = pd.DataFrame(rows)
    audit_labels(df)
    df.to_csv(OUT, index=False)
