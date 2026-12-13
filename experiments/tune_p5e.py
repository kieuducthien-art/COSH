"""Choose a dock and in-aisle offset on fresh validation shifts, before testing."""
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from experiments.train_p5e import ROOT, WEIGHTS, evaluate, inputs, shift_case
from src.planners.rl_dqn.charging import LEARN
from src.planners.rl_dqn.model import DoubleDQN

CALIBRATION = ROOT / "results/p5e_calibration.csv"
SELECTED = ROOT / "configs/p5e_selected.json"
GRID = [(0., 0.), (.10, -.08), (.20, 0.), (.15, .06)]


@lru_cache
def network():
    return DoubleDQN.load(WEIGHTS)


def score(job):
    index, zone, seed = job
    hp, _, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[index], cfg, seed, zone, hp["ticks"])
    rows = []
    for n, bias in enumerate(GRID):
        row, _, _ = evaluate(case, zone, 3, LEARN, network(), bias=bias)
        rows.append(dict(candidate=n, dock=bias[0], road=bias[1], **row))
    return rows


def tune():
    hp, env, _, _ = inputs()
    start = hp["validation_start"]+hp["validation_seeds"]
    jobs = [(i, fire, seed) for i in range(2) for fire in env["fires"] for seed in range(start, start+8)]
    with ProcessPoolExecutor(hp["workers"]) as pool:
        df = pd.DataFrame([r for group in pool.map(score, jobs) for r in group])
    df.to_csv(CALIBRATION, index=False)
    means = df.groupby("candidate")[["net", "depleted", "sessions", "charged"]].mean()
    print(means.to_string(), flush=True)
    winner = GRID[means.net.idxmax()]
    SELECTED.write_text(json.dumps({"bias": winner})+"\n", encoding="utf8")


if __name__ == "__main__":
    tune()
