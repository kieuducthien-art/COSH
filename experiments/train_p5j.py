"""Fine-tune 5I, protecting the weaker of four objectives on validation."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from experiments.run_p5f import replay
from experiments.run_p5i import deployed
from experiments.run_p5i import evaluate as reference
from experiments.train_p5i import (
    HEADS,
    ROOT,
    DeliveryVehicle,
    DoubleDQN,
    Station,
    make_case,
    rollout,
    train_loop,
)
from experiments.train_p5i import (
    WEIGHTS as PREVIOUS,
)
from src.planners.rl_dqn.balanced import POLICY, BalancedDispatch

PARAMS = ROOT / "configs/p5j_balanced.json"
HISTORY = ROOT / "results/p5j_training.csv"
VALID = ROOT / "results/p5j_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/balanced_{k}.npz" for k in HEADS}


@lru_cache
def settings(count=1):
    cfg = json.loads(PARAMS.read_text(encoding="utf8"))
    return {**deployed(count), **cfg, **cfg["fleets"][str(count)]}


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=46)
    new.online[0][:40] = old.online[0]
    new.online[0][40:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def episode(job):
    i, zone, seed, mixed, n, eps, models = job
    hp = settings(n)
    explore = (np.random.default_rng(seed), eps) if eps else None
    agent = BalancedDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, n, POLICY, agent, DeliveryVehicle)
    return row, agent.streams if eps else {}


CONTROL = ROOT / "results/p5j_control.csv"


def baseline_job(job):
    i, z, s, n = job
    return reference(make_case(i, z, s, True), z, n)["metrics"]


def controls():
    hp = settings()
    jobs = [
        (i, z, hp["validation_start"] + k, n)
        for k in range(hp["validation_seeds"])
        for i in range(2)
        for z in ("near", "far")
        for n in (1, 3)
    ]
    with ProcessPoolExecutor(hp["workers"]) as pool:
        pd.DataFrame(pool.map(baseline_job, jobs)).to_csv(CONTROL, index=False)


def ranking(valid):
    # Worst relative gain across both flows and both sizes. No compensation
    # between them until ties, and safety always outranks the four gains.
    metrics = ["delivered", "fills"]
    base = pd.read_csv(CONTROL).groupby("robots")[metrics].mean()
    rows = []
    for episode, sample in valid.groupby("episode"):
        gains = sample[sample.mixed].groupby("robots")[metrics].mean() / base - 1
        rows.append(
            dict(
                episode=episode,
                losses=(sample.burned + sample.zero).sum(),
                worst=gains.to_numpy().min(),
                mean=gains.to_numpy().mean(),
                total=sample.total.mean(),
            )
        )
    return (
        pd.DataFrame(rows)
        .set_index("episode")
        .sort_values(["losses", "worst", "mean", "total"], ascending=[True, False, False, False])
    )


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


def evaluate(case, zone, count, hp):
    agent = BalancedDispatch(models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, DeliveryVehicle)
    run = replay(case, row, agent, fleet)
    run["capacityQ"] = agent.capacity_q
    run["fireRecalls"] = agent.fire_recalls
    run["safety"] = agent.safety
    options = {(t, i): b for t, i, b in agent.bundles}
    run["bundles"] = [[t, i, *options[t, i][slot]] for t, i, slot, *_ in run["assignments"] if slot]
    return run


if __name__ == "__main__":
    controls()
    train_loop(settings(), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
