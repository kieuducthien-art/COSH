"""Compare 5K with the same planner and frozen 5J networks on all new seeds."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from experiments.run_p5k import POLICY, ROOT, STRESS, make_case, parameters, settings
from experiments.train_p5k import CorridorDispatch, CorridorVehicle, Station, initial, rollout

OUTPUT = ROOT / "results/p5k_ablation.csv"
FROZEN = "5K frozen 5J"
frozen = lru_cache(maxsize=1)(initial)


def probe(job):
    i, z, s, m, n = job
    case = make_case(i, z, s, m)
    hp = parameters(case, z, n)
    agent = CorridorDispatch(frozen(), hp, Station(hp["rate"]))
    row, _ = rollout(case, z, n, FROZEN, agent, CorridorVehicle)
    return row


if __name__ == "__main__":
    test = pd.read_csv(STRESS)
    current = test[test.policy == POLICY]
    jobs = [(int(r.width == 120), r.fire, r.seed, r.mixed, r.robots) for r in current.itertuples()]
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        data = pd.DataFrame(pool.map(probe, jobs))
    cols = [
        "width",
        "fire",
        "seed",
        "robots",
        "mixed",
        "policy",
        "delivered",
        "fills",
        "total",
        "burned",
        "zero",
        "minimum",
    ]
    pairs = pd.concat([data[cols], current[cols]], ignore_index=True).sort_values(cols[:6])
    pairs.to_csv(OUTPUT, index=False)
    print(
        pairs.groupby(["robots", "mixed", "policy"])[
            ["delivered", "fills", "total", "burned", "zero"]
        ]
        .mean()
        .round(4)
    )
