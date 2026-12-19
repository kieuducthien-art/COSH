"""Final gate. Rerun both modes wherever the initial alarm constrains both edges."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import horizon_p5ac as h
from experiments.crossing_p5ac import audit

SEEDS = (*h.DEV, *h.FRESH, *h.BLIND, *h.INDEPENDENT)
CHECK = h.OUT / "p5ac_horizon_corner.csv"
LEDGER = h.OUT / "p5ac_horizon_corner_events.csv"


def trial(seed):
    scene = h.initial_case(seed)
    if not h.corner(scene):
        return [], []
    h.add_pedestrians(scene)
    rows = []
    moves = []
    for mixed in (True, False):
        if not mixed:
            scene.incoming = {}
        data = h.branch(scene, "compact")
        row, events = audit(scene, data)
        rows.append(dict(row, policy=h.LABEL, version="compact", allowed="compact"))
        moves.extend(events)
    return rows, moves


if __name__ == "__main__":
    rows = []
    events = []
    with ProcessPoolExecutor(4) as pool:
        for pair, moves in pool.map(trial, SEEDS, chunksize=6):
            rows.extend(pair)
            events.extend(moves)
    data = pd.DataFrame(rows)
    data.to_csv(CHECK, index=False)
    pd.DataFrame(events).to_csv(LEDGER, index=False)
    print(
        len(data),
        data.groupby("mixed")[["delivered", "fills", "burned", "zero", "mana_used"]].sum(),
    )
