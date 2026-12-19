"""Learn clearance-aware assignment, fleet size and recharge on a separate seed block."""

from copy import deepcopy
from functools import lru_cache
from experiments import train_launch_p5ac as warm
from experiments import approach_recovery_p5ac as previous
from src.planners.rl_dqn.clearance_price import ClearanceDock, ClearanceEast

train = warm.train
base = previous.base
limited = previous.lock.earlier.first.limited
LABEL = "5AC.22 Double-DQN"
WEIGHTS = {k: warm.source.ROOT / f"data/checkpoints/clearance_price_{k}.npz" for k in train.HEADS}


def path(tag):
    return base.OUT / f"p5ac_clearance_{tag}.csv"


def settings():
    return dict(
        warm.settings(), seed=62771, train_start=1071000, validation_start=1072000, lr=0.00023
    )


def initial():
    nets = deepcopy(warm.models())
    old = nets["assignment"]
    net = train.DoubleDQN(settings()["seed"], inputs=276, hidden=64)
    net.online[0][:268] = old.online[0]
    net.online[0][268:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache(maxsize=1)
def models():
    return {k: train.DoubleDQN.load(v) for k, v in WEIGHTS.items()}


def rollout(c, nets, eps=0, guard=limited.guarded):
    data, agent = warm.source.rollout(
        c, nets, eps, reserve="local", guard=guard, dispatchers=(ClearanceDock, ClearanceEast)
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(warm.source.make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(d):
    z = d.assign(
        fail=d.burned + d.zero + d.unfinished + d.depleted,
        score=d.delivered + 39 * d.fills - 0.77 * d.mana_used - 22 * d.empty_returns,
    )
    return (
        z.groupby("episode")[["fail", "score"]]
        .sum()
        .sort_values(["fail", "score"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(
        settings(), initial(), episode, rank, WEIGHTS, path("training"), path("validation")
    )
