"""Train one fleet-level Q function. Select checkpoints only on held-out shifts."""
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from experiments.run_p5_fleet import CONFIG, summarize
from experiments.train_p5c import WEIGHTS as PICKER
from experiments.tune_p5c import SELECTED
from src.planners.rl_dqn.dispatch import Dispatch, INPUTS, LEARNED
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.fleet import shift_case, simulate

PARAMS = ROOT / "configs/p5d_dispatch.json"
WEIGHTS = ROOT / "data/checkpoints/dispatch_dqn.npz"
HISTORY = ROOT / "results/p5d_training.csv"
VALID = ROOT / "results/p5d_validation.csv"


@lru_cache
def inputs():
    hp = json.loads(PARAMS.read_text(encoding="utf8"))
    hp.update(json.loads(SELECTED.read_text(encoding="utf8")))
    params = json.loads(CONFIG.read_text(encoding="utf8"))
    return hp, params, settings(), DoubleDQN.load(PICKER)


def episode(job):
    idx, fire, seed, epsilon, model = job
    hp, params, (cfg, layouts), picker = inputs()
    case = shift_case(layouts[idx], cfg, seed, fire, params["ticks"])
    dispatch = Dispatch(picker, hp, model, explore=(np.random.default_rng(seed), epsilon))
    fleet = simulate(case, LEARNED, picker, 3, dispatcher=dispatch)
    row = summarize(case, fleet, fire, LEARNED)
    row.update(epsilon=epsilon, mean_cap=np.mean([e[1] for e in dispatch.log]),
               recalls=sum(len(e[2]) for e in dispatch.trace))
    return row, dispatch.samples


def train():
    hp, env, _, _ = inputs()
    rng = np.random.default_rng(hp["seed"])
    model = DoubleDQN(hp["seed"], hidden=48, inputs=INPUTS)
    best = -np.inf
    block = hp["block"]
    first = hp["validation_start"]
    assert first >= hp["train_start"]+hp["episodes"] and hp["train_start"] >= env["seeds"]
    history, validation, replay = [], [], []
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for start in range(0, hp["episodes"], block):
            end = min(start+block, hp["episodes"])
            eps = max(.06, .8-start/hp["episodes"])
            jobs = [(i%2, env["fires"][(i//2)%2], hp["train_start"]+i, eps, model)
                    for i in range(start, end)]
            results = list(pool.map(episode, jobs))
            for i, (row, transitions) in enumerate(results, start+1):
                history.append(dict(episode=i, transitions=len(transitions), **row))
                replay.extend(transitions)
            replay = replay[-hp["window"]:]
            for _ in range(5*len(results)):
                batch = [replay[i] for i in rng.integers(len(replay), size=hp["batch"])]
                model.learn(batch, hp["gamma"], hp["rate"])
                if model.updates % hp["sync"] == 0:
                    model.sync()
            print(end, model.updates, round(np.mean([r[0]["net"] for r in results]), 2), flush=True)
            if end % hp["validate_every"] == 0 or end == hp["episodes"]:
                jobs = [(i, f, first+s, 0, model) for i in range(2) for f in env["fires"]
                        for s in range(hp["validation_seeds"])]
                rows = [dict(episode=end, updates=model.updates, **r) for r, _ in pool.map(episode, jobs)]
                validation.extend(rows)
                score = np.mean([r["net"] for r in rows])
                if score > best:
                    best = score
                    model.save(WEIGHTS)
                pd.DataFrame(history).to_csv(HISTORY, index=False)
                pd.DataFrame(validation).to_csv(VALID, index=False)
                print("Validation", end, score, best, flush=True)
    print("Selected", best)


if __name__ == "__main__":
    train()
