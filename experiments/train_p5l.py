"""Tune all three Double-DQN heads against the 5K reference."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import numpy as np
import pandas as pd

from experiments import run_p5k as previous
from experiments.train_p5k import (
    HEADS,
    ROOT,
    WEIGHTS as PREVIOUS,
    DoubleDQN,
    Station,
    make_case,
    rollout,
    train_loop,
    CorridorVehicle,
    replay,
)
from src.planners.rl_dqn.reserve import POLICY, ReserveDispatch

PARAMS = ROOT / "configs/p5l_reserve.json"
HISTORY = ROOT / "results/p5l_training.csv"
VALID = ROOT / "results/p5l_validation.csv"
CONTROL = ROOT / "results/p5l_control.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/reserve_{k}.npz" for k in HEADS}


@lru_cache
def settings(n=1, z="far", m=True, width=60):
    base = previous.tuned(width) if n == 1 and z == "far" and m else previous.calibrated(n, z, m)
    return {**base, **json.loads(PARAMS.read_text(encoding="utf8")), "solo": n == 1}


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=56)
    new.online[0][:50] = old.online[0]
    new.online[0][50:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def episode(job):
    i, z, s, m, n, eps, models = job
    hp = settings(n, z, m, 60 * (i + 1))
    explore = (np.random.default_rng(s), eps) if eps else None
    agent = ReserveDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, z, s, m), z, n, POLICY, agent, CorridorVehicle)
    return row, agent.streams if eps else {}


def baseline_job(job):
    i, z, s, n, m = job
    return previous.evaluate(make_case(i, z, s, m), z, n)["metrics"]


def controls():
    hp = settings()
    start = hp["validation_start"]
    jobs = product(
        range(2),
        ("near", "far"),
        range(start, start + hp["validation_seeds"]),
        (1, 3),
        (False, True),
    )
    with ProcessPoolExecutor(hp["workers"]) as pool:
        pd.DataFrame(pool.map(baseline_job, jobs)).to_csv(CONTROL, index=False)


def goals(df):
    g = df.groupby(["robots", "mixed"])[["delivered", "fills"]].mean()
    return np.append(g.delivered.to_numpy(), g.loc[(1, True), "fills"])


def ranking(valid):
    base = goals(pd.read_csv(CONTROL))
    rows = []
    for step, sample in valid.groupby("episode"):
        gains = goals(sample) / base - 1
        rows.append(
            dict(
                episode=step,
                losses=(sample.burned + sample.zero).sum(),
                deficit=max(0, 15 - sample.minimum.min()),
                worst=gains.min(),
                mean=gains.mean(),
                total=sample.total.mean(),
            )
        )
    return (
        pd.DataFrame(rows)
        .set_index("episode")
        .sort_values(
            ["losses", "deficit", "worst", "mean", "total"],
            ascending=[True, True, False, False, False],
        )
    )


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


def evaluate(case, zone, count, hp, vehicle=CorridorVehicle):
    agent = ReserveDispatch(models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, vehicle)
    run = replay(case, row, agent, fleet)
    run.update(
        capacityQ=agent.capacity_q,
        fireRecalls=agent.fire_recalls,
        safety=agent.safety,
        corridors=sorted(entry for r in fleet for entry in r.corridors),
        forecasts=agent.forecasts,
        reserve=hp["buffer_ticks"],
    )
    options = {(t, i): b for t, i, b in agent.bundles}
    run["bundles"] = [[t, i, *options[t, i][slot]] for t, i, slot, *_ in run["assignments"] if slot]
    return run


if __name__ == "__main__":
    controls()
    train_loop(settings(), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
