"""Fine-tune 5H and select on safe shifts, weighting solo dispatch twice."""

import json
from functools import lru_cache

import numpy as np

from experiments.run_p5f import replay
from experiments.run_p5h import deployed
from experiments.train_p5h import (
    HEADS,
    ROOT,
    DeliveryVehicle,
    DoubleDQN,
    Station,
    make_case,
    rollout,
    train_loop,
)
from experiments.train_p5h import (
    WEIGHTS as PREVIOUS,
)
from src.planners.rl_dqn.paired import POLICY, PairedDispatch

PARAMS = ROOT / "configs/p5i_paired.json"
HISTORY = ROOT / "results/p5i_training.csv"
VALID = ROOT / "results/p5i_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/paired_{k}.npz" for k in HEADS}


@lru_cache
def settings(count=1):
    return {**deployed(count), **json.loads(PARAMS.read_text(encoding="utf8"))}


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=40)
    new.online[0][:37] = old.online[0]
    new.online[0][37:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def episode(job):
    i, zone, seed, mixed, n, eps, models = job
    hp = settings(n)
    explore = (np.random.default_rng(seed), eps) if eps else None
    agent = PairedDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, n, POLICY, agent, DeliveryVehicle)
    return row, agent.streams if eps else {}


def ranking(valid):
    board = (
        valid.assign(
            objective=(valid.delivered + 20 * valid.fills) * (1 + (valid.robots == 1).astype(int))
        )
        .groupby("episode")
        .agg(
            burned=("burned", "sum"),
            zero=("zero", "sum"),
            delivered=("delivered", "mean"),
            fills=("fills", "mean"),
            score=("objective", "mean"),
        )
    )
    board["losses"] = board.burned + board.zero
    return board.sort_values(["losses", "score"], ascending=[True, False])


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


def evaluate(case, zone, count, hp):
    agent = PairedDispatch(models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, DeliveryVehicle)
    run = replay(case, row, agent, fleet)
    run["capacityQ"] = agent.capacity_q
    run["fireRecalls"] = agent.fire_recalls
    run["safety"] = agent.safety
    options = {(t, i): b for t, i, b in agent.bundles}
    run["bundles"] = [[t, i, *options[t, i][slot]] for t, i, slot, *_ in run["assignments"] if slot]
    return run


if __name__ == "__main__":
    train_loop(settings(), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
