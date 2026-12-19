"""Train the three 5AC.24 heads on a new warehouse block, separate from comparisons."""

from copy import deepcopy
from functools import lru_cache
from experiments import reserve_rolling_p5ac as previous
from src.planners.rl_dqn.tour_value import TourValue, ReturnTrip, N_EXTRA

trial = previous.trial
warm = trial.warm.fit
train = warm.train
base = trial.base
LABEL = "5AC.24 Double-DQN"
WEIGHTS = {k: warm.warm.source.ROOT / f"data/checkpoints/tour_value_{k}.npz" for k in train.HEADS}


def path(tag):
    return base.OUT / f"p5ac_tour_value_{tag}.csv"


def settings():
    return dict(
        warm.settings(), seed=63017, train_start=1111000, validation_start=1112000, lr=0.00029
    )


def initial():
    nets = deepcopy(warm.models())
    old = nets["assignment"]
    width, hidden = old.online[0].shape
    net = train.DoubleDQN(settings()["seed"], inputs=width + N_EXTRA, hidden=hidden)
    net.online[0][:width] = old.online[0]
    net.online[0][width:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(v) for k, v in WEIGHTS.items()}


@lru_cache
def vehicle(cls, pace):
    return type("Extended", (ReturnTrip, previous.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("Bids", (TourValue, cl), {}) for cl in previous.prices(p))


def rollout(c, nets, eps=0):
    p = trial.MIXED if c.incoming else trial.PICK
    data, agent = warm.warm.source.rollout(
        c, nets, eps, reserve="local", guard=lambda cls: vehicle(cls, p.pace), dispatchers=prices(p)
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def evaluate(c):
    return rollout(c, models())[0]


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(base.training.make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(d):
    z = d.assign(
        fail=d.burned + d.zero + d.unfinished + d.depleted,
        utility=d.delivered + 44 * d.fills - 0.96 * d.mana_used - 9 * d.empty_returns,
    )
    return (
        z.groupby("episode")[["fail", "utility"]]
        .sum()
        .sort_values(["fail", "utility"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(
        settings(), initial(), episode, rank, WEIGHTS, path("training"), path("validation")
    )
