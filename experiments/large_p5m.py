"""Calibrate the long trips on the 120-column layout independently."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.train_p5m import ROOT, make_case, previous, evaluate, fill_end
from experiments.tune_p5m import parameters as base, rank

LARGE = ROOT / "results/p5m_large.csv"


def variants(case):
    cfg = base(case, "far")
    original = previous.parameters(case, "far", 3)
    return [
        cfg,
        {
            **cfg,
            "buffer_ticks": 19,
            "separate": 0.08,
            "prefix": 0.65,
            "early": 0.3,
            "priority": 0.12,
        },
        {
            **cfg,
            **original,
            "separate": 0.05,
            "prefix": 0.45,
            "on_way": 0.8,
            "fill_by": 40,
            "backlog": 9,
        },
        {
            **cfg,
            "buffer_ticks": 19,
            "overhead": 45,
            "advance": 1.55,
            "skip": 0.38,
            "separate": 0.1,
            "prefix": 0.9,
            "on_way": 1.1,
            "q_weight": 0.33,
            "priority": 0.28,
            "early": 0.5,
        },
    ]


def trial(s):
    case = make_case(1, "far", s, True)
    rows = []
    for m in [True, False]:
        if not m:
            case.incoming = {}
        ref = previous.evaluate(case, "far", 3)
        rows.append(dict(profile=-1, **ref["metrics"], fill_end=fill_end(ref) if m else 0))
        for k, hp in enumerate(variants(case)):
            run = evaluate(case, "far", hp)
            rows.append(dict(profile=k, **run["metrics"], fill_end=fill_end(run) if m else 0))
    return rows


@lru_cache
def choice(mixed):
    d = pd.read_csv(LARGE)
    return int(rank(d[d.mixed == mixed]).index[0])


def parameters(case, z):
    if z == "far" and case.layout.floor.grid.cols == 120:
        # The 19-mana joint profile fell to 17 on dock contention.
        # Keep the first calibration (20) for putaways in this layout.
        if case.incoming:
            return base(case, z)
        return variants(case)[choice(False)]
    return base(case, z)


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        data = pd.DataFrame(
            row for batch in pool.map(trial, range(143000, 143024)) for row in batch
        )
    data.to_csv(LARGE, index=False)
    for m, g in data.groupby("mixed"):
        print(m, rank(g).round(3))
