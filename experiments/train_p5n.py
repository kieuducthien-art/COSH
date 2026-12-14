"""Specialize three 5M double estimators for 120 x 60 and billed steering."""

from functools import lru_cache
import json
import numpy as np
import pandas as pd
from experiments.baseline_p5n import ROOT, CONTROL, old
from experiments import train_p5m as train
from src.planners.rl_dqn.eco import POLICY, EcoDispatch, EcoVehicle

HP = json.loads((ROOT / "configs/p5n_eco.json").read_text(encoding="utf8"))
HISTORY = ROOT / "results/p5n_training.csv"
VALID = ROOT / "results/p5n_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/eco_{k}.npz" for k in train.HEADS}


@lru_cache
def parameters(z, m):
    return {**old.parameters(train.make_case(1, z, 0, m), z), **HP}


def initial():
    models = {k: train.DoubleDQN.load(path) for k, path in train.WEIGHTS.items()}
    old_net = models["assignment"]
    new = train.DoubleDQN(HP["seed"], hidden=64, inputs=70)
    new.online[0][:64] = old_net.online[0]
    new.online[0][64:] = 0
    new.online[1:] = old_net.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def run(case, z, models, hp, eps=0):
    explore = (np.random.default_rng(case.seed), eps) if eps else None
    agent = EcoDispatch(models, hp, train.Station(hp["rate"]), explore)
    row, fleet = train.rollout(case, z, 3, POLICY, agent, EcoVehicle)
    data = train.replay(case, row, agent, fleet)
    return data, agent, fleet


def episode(job):
    i, z, s, m, n, eps, models = job
    data, agent, _ = run(train.make_case(i, z, s, m), z, models, parameters(z, m), eps)
    return data["metrics"], agent.streams if eps else {}


def ranking(valid):
    base = pd.read_csv(CONTROL)

    def objective(d):
        return (d.delivered + 24 * d.fills - 0.2 * d.mana_used).mean()

    rows = []
    for step, d in valid.groupby("episode"):
        rows.append(
            dict(
                episode=step,
                losses=(d.zero + d.burned).sum(),
                deficit=max(0, 18 - d.minimum.min()),
                gain=objective(d) - objective(base),
            )
        )
    return (
        pd.DataFrame(rows)
        .set_index("episode")
        .sort_values(["losses", "deficit", "gain"], ascending=[True, True, False])
    )


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


if __name__ == "__main__":
    train.train_loop(parameters("far", True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
