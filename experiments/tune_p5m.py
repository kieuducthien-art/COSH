"""Calibrate early departures on shifts outside the training and test pools."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd
from experiments.train_p5m import ROOT, evaluate, fill_end, make_case, previous, settings

TABLE = ROOT / "results/p5m_calibration.csv"


def profiles(zone, mixed):
    if zone == "near":
        return (
            [
                {},
                dict(quick=1.8, peer_fill=2.6, pair_bonus=3.3, q_weight=0.3),
                dict(quick=0.35, peer_fill=1.4, pair_bonus=2.7, overhead=25),
            ]
            if mixed
            else [{}]
        )
    return [
        {},
        dict(
            urgent=3.8,
            prefix=0.18,
            on_way=0.75,
            fill_by=60,
            backlog=9,
            separate=0.4,
            early=0.8,
            priority=0.7,
            overhead=55,
            q_weight=0.28,
        ),
        dict(
            urgent=0.55,
            prefix=1.3,
            on_way=1.2,
            fill_by=45,
            backlog=10,
            separate=0.1,
            early=0.27,
            priority=0.2,
            overhead=35,
            q_weight=0.38,
        ),
        dict(
            urgent=2.8,
            prefix=0.8,
            on_way=1,
            fill_by=40,
            backlog=10,
            separate=0.16,
            early=0.36,
            priority=0.15,
            overhead=42,
            q_weight=0.15,
            advance=1.6,
            skip=0.5,
        ),
    ]


def trial(job):
    i, z, s = job
    case = make_case(i, z, s, True)
    cartons = case.incoming
    rows = []
    for m in [False, True]:
        case.incoming = cartons if m else {}
        base = settings(z, m, 60 * (1 + i))
        ref = previous.evaluate(case, z, 3)
        rows.append(dict(profile=-1, **ref["metrics"], fill_end=fill_end(ref) if m else 0))
        for k, opt in enumerate(profiles(z, m)):
            run = evaluate(case, z, {**base, **opt})
            rows.append(dict(profile=k, **run["metrics"], fill_end=fill_end(run) if m else 0))
    return rows


def rank(sample):
    table = sample.groupby("profile").agg(
        losses=("burned", "sum"),
        zero=("zero", "sum"),
        minimum=("minimum", "min"),
        g=("delivered", "mean"),
        f=("fills", "mean"),
        t=("fill_end", "mean"),
    )
    ref = table.loc[-1]
    table = table.drop(-1)
    table["deficit"] = (18 - table.minimum).clip(lower=0)
    table["losses"] += table.zero
    far = sample.fire.iloc[0] == "far"
    table["missed"] = (6 - table.f) if far and ref.f else 0
    # The last carton has a deadline; value still matters more than raw speed.
    table["score"] = (
        table.g - ref.g + ((0 if far else 24) * (table.f - ref.f)) + 0.03 * (ref.t - table.t)
    )
    return table.sort_values(
        ["losses", "deficit", "missed", "score"], ascending=[True, True, True, False]
    )


@lru_cache
def selected(width, z, m):
    d = pd.read_csv(TABLE)
    group = d[(d.fire == z) & (d.mixed == m)]
    if z == "far":
        group = group[group.width == width]
    return int(rank(group).index[0])


def parameters(case, z):
    width = case.layout.floor.grid.cols
    m = bool(case.incoming)
    return {**settings(z, m, width), **profiles(z, m)[selected(width, z, m)]}


if __name__ == "__main__":
    jobs = product(range(2), ("near", "far"), range(142000, 142012))
    rows = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for batch in pool.map(trial, jobs):
            rows.extend(batch)
            if len(rows) % 16 == 0:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(TABLE, index=False)
    for (z, m), group in df.groupby(["fire", "mixed"]):
        if z == "near":
            print(z, m, rank(group).round(3))
        else:
            for w, g in group.groupby("width"):
                print(z, m, w, rank(g).round(3))
