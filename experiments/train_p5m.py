"""Train a three-vehicle specialist starting from the deployed 5L networks."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import numpy as np
import pandas as pd

from experiments import run_p5l as previous
from experiments.train_p5l import (
    HEADS,
    ROOT,
    DoubleDQN,
    Station,
    make_case,
    rollout,
    train_loop,
    replay,
)
from experiments.train_p5l import WEIGHTS as PREVIOUS
from src.planners.rl_dqn.relay import POLICY, RelayDispatch
from src.planners.rl_dqn.reserve import ReserveVehicle

PARAMS = ROOT / "configs/p5m_relay.json"
HISTORY = ROOT / "results/p5m_training.csv"
VALID = ROOT / "results/p5m_validation.csv"
CONTROL = ROOT / "results/p5m_control.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/relay_{k}.npz" for k in HEADS}


@lru_cache
def settings(z="far", m=True, width=60):
    case = make_case(int(width == 120), z, 0, m)
    hp = previous.parameters(case, z, 3)
    return {
        **hp,
        **json.loads(PARAMS.read_text(encoding="utf8")),
        "buffer_ticks": 20 if z == "far" else 19,
    }


def initial():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    old = models["assignment"]
    new = DoubleDQN(settings()["seed"], hidden=64, inputs=64)
    new.online[0][:56] = old.online[0]
    new.online[0][56:] = 0
    new.online[1:] = old.online[1:]
    new.sync()
    models["assignment"] = new
    return models


def completion(robots, limit):
    ticks = sorted(t for r in robots for t in r.fill_positions)
    return ticks[-1] if len(ticks) == 6 else limit


def episode(job):
    i, z, s, m, n, eps, models = job
    hp = settings(z, m, 60 * (i + 1))
    explore = (np.random.default_rng(s), eps) if eps else None
    agent = RelayDispatch(models, hp, Station(hp["rate"]), explore)
    row, fleet = rollout(make_case(i, z, s, m), z, n, POLICY, agent, ReserveVehicle)
    row["fill_end"] = completion(fleet, 360) if m else 0
    return row, agent.streams if eps else {}


def fill_end(run):
    ticks = [e[0] for r in run["robots"] for e in r["events"] if e[1] == "fill"]
    return max(ticks) if len(ticks) == 6 else 360


def baseline_job(job):
    i, z, s, m = job
    run = previous.evaluate(make_case(i, z, s, m), z, 3)
    return dict(**run["metrics"], fill_end=fill_end(run) if m else 0)


def controls():
    hp = settings()
    start = hp["validation_start"]
    jobs = product(
        range(2), ("near", "far"), range(start, start + hp["validation_seeds"]), (False, True)
    )
    with ProcessPoolExecutor(hp["workers"]) as pool:
        pd.DataFrame(pool.map(baseline_job, jobs)).to_csv(CONTROL, index=False)


def goals(df):
    far = df[df.fire == "far"]
    return np.array(
        [
            far[~far.mixed].delivered.mean(),
            far[far.mixed].delivered.mean(),
            far[far.mixed].fills.mean(),
            df[~df.mixed].delivered.mean(),
            df[df.mixed].delivered.mean(),
            df[df.mixed].fills.mean(),
        ]
    )


def ranking(valid):
    base = goals(pd.read_csv(CONTROL))
    rows = []
    for step, sample in valid.groupby("episode"):
        gains = goals(sample) / base - 1
        rows.append(
            dict(
                episode=step,
                losses=(sample.burned + sample.zero).sum(),
                deficit=max(0, 18 - sample.minimum.min()),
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


def evaluate(case, zone, hp, networks=None, vehicle=ReserveVehicle):
    agent = RelayDispatch(networks or models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, 3, POLICY, agent, vehicle)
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
