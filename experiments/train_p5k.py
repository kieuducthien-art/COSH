"""Fine-tune 5J, protecting five objectives on validation."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from experiments.near_p5j import settings_near
from experiments.run_p5f import replay
from experiments.run_p5j import evaluate as reference
from experiments.train_p5j import (
    HEADS,
    ROOT,
    DoubleDQN,
    Station,
    make_case,
    rollout,
    train_loop,
)
from experiments.train_p5j import (
    WEIGHTS as PREVIOUS,
)
from experiments.tune_p5j import calibrated
from src.planners.rl_dqn.corridor import POLICY, CorridorDispatch, CorridorVehicle

PARAMS = ROOT / "configs/p5k_corridor.json"
HISTORY = ROOT / "results/p5k_training.csv"
VALID = ROOT / "results/p5k_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/corridor_{k}.npz" for k in HEADS}


@lru_cache
def settings(count=1, zone="far", mixed=True):
    baseline = (
        settings_near() if count == 3 and zone == "near" and mixed else calibrated(count, zone)
    )
    cfg = json.loads(PARAMS.read_text(encoding="utf8"))
    return {**baseline, **cfg, **cfg[zone]}


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=50)
    new.online[0][:46] = old.online[0]
    new.online[0][46:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def episode(job):
    i, zone, seed, mixed, n, eps, models = job
    hp = settings(n, zone, mixed)
    explore = (np.random.default_rng(seed), eps) if eps else None
    agent = CorridorDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, n, POLICY, agent, CorridorVehicle)
    return row, agent.streams if eps else {}


CONTROL = ROOT / "results/p5k_control.csv"


def baseline_job(job):
    i, z, s, n, m = job
    return reference(make_case(i, z, s, m), z, n)["metrics"]


def controls():
    hp = settings()
    jobs = [
        (i, z, hp["validation_start"] + k, n, m)
        for k in range(hp["validation_seeds"])
        for i in range(2)
        for z in ("near", "far")
        for n in (1, 3)
        for m in ((True, False) if n == 3 else (True,))
    ]
    with ProcessPoolExecutor(hp["workers"]) as pool:
        pd.DataFrame(pool.map(baseline_job, jobs)).to_csv(CONTROL, index=False)


def ranking(valid):
    # Worst relative gain across both flows, fleet sizes and three-robot picking. No compensation
    # between them until ties, and safety always outranks the five gains.
    def goals(df):
        groups = df.groupby(["robots", "mixed"])[["delivered", "fills"]].mean()
        return np.array(
            [groups.loc[(3, False), "delivered"], *groups.loc[(1, True)], *groups.loc[(3, True)]]
        )

    base = goals(pd.read_csv(CONTROL))
    rows = []
    for episode, sample in valid.groupby("episode"):
        gains = goals(sample) / base - 1
        rows.append(
            dict(
                episode=episode,
                losses=(sample.burned + sample.zero).sum(),
                worst=gains.min(),
                mean=gains.mean(),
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
    agent = CorridorDispatch(models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, CorridorVehicle)
    run = replay(case, row, agent, fleet)
    run["capacityQ"] = agent.capacity_q
    run["fireRecalls"] = agent.fire_recalls
    run["safety"] = agent.safety
    run["corridors"] = sorted(entry for r in fleet for entry in r.corridors)
    options = {(t, i): b for t, i, b in agent.bundles}
    run["bundles"] = [[t, i, *options[t, i][slot]] for t, i, slot, *_ in run["assignments"] if slot]
    return run


if __name__ == "__main__":
    controls()
    train_loop(settings(), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
