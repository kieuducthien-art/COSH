"""Learn assignment and fleet decisions from a 260-input warm start on disjoint shifts."""

from copy import deepcopy
from functools import lru_cache

import pandas as pd

from experiments import launch_bundle_p5ac as trial
from src.planners.rl_dqn.launch_bundle import ServiceDock, ServiceEast

source = trial.base.training
train = source.train
WEIGHTS = {k: source.ROOT / f"data/checkpoints/launch_bundle_{k}.npz" for k in train.HEADS}
HISTORY = trial.path("training")
VALID = trial.path("validation")


def settings():
    return dict(
        source.settings(True),
        seed=62093,
        train_start=1011000,
        validation_start=1012000,
        episodes=512,
        validate_every=128,
        validation_seeds=64,
        lr=0.00028,
    )


def initial():
    nets = deepcopy(source.models())
    old = nets["assignment"]
    net = train.DoubleDQN(settings()["seed"], inputs=268, hidden=64)
    net.online[0][:260] = old.online[0]
    net.online[0][260:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache(maxsize=1)
def models():
    return {k: train.DoubleDQN.load(v) for k, v in WEIGHTS.items()}


def rollout(c, nets, eps=0):
    d, a = source.rollout(c, nets, eps, reserve="local", dispatchers=(ServiceDock, ServiceEast))
    d["metrics"]["policy"] = trial.LABEL
    return d, a


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    d, a = rollout(source.make_case(seed, mixed), nets, eps)
    return d["metrics"], a.streams if eps else {}


def rank(d):
    z = d.assign(
        fail=d.burned + d.zero + d.unfinished + d.depleted,
        score=d.delivered + 37 * d.fills - 0.92 * d.mana_used - 17 * d.empty_returns,
    )
    return (
        z.groupby("episode")[["fail", "score"]]
        .sum()
        .sort_values(["fail", "score"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
    print(pd.read_csv(VALID).groupby("episode")[trial.base.MEASURES[:6]].sum().to_string())
