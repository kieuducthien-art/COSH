"""Fine-tune 5G with four delivery features and safety-first model selection."""

from functools import lru_cache
import json

import numpy as np

from experiments.train_p5g import (
    HEADS,
    ROOT,
    WEIGHTS as PREVIOUS,
    inputs,
    make_case,
    rollout,
    DoubleDQN,
    Station,
    train_loop,
)
from src.planners.rl_dqn.delivery import DeliveryDispatch, DeliveryVehicle, POLICY

PARAMS = ROOT / "configs/p5h_delivery.json"
HISTORY = ROOT / "results/p5h_training.csv"
VALID = ROOT / "results/p5h_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/delivery_{k}.npz" for k in HEADS}


@lru_cache
def settings():
    return {**inputs()[0], **json.loads(PARAMS.read_text(encoding="utf8"))}


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=37)
    new.online[0][:33] = old.online[0]
    new.online[0][33:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def episode(job):
    i, zone, seed, mixed, n, eps, models = job
    hp = settings()
    explore = (np.random.default_rng(seed), eps) if eps else None
    agent = DeliveryDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, n, POLICY, agent, DeliveryVehicle)
    return row, agent.streams if eps else {}


def ranking(valid):
    board = valid.groupby("episode").agg(
        burned=("burned", "sum"),
        zero=("zero", "sum"),
        delivered=("delivered", "mean"),
        total=("total", "mean"),
    )
    board["losses"] = board.burned + board.zero
    return board.sort_values(["losses", "delivered", "total"], ascending=[True, False, False])


if __name__ == "__main__":
    train_loop(settings(), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
