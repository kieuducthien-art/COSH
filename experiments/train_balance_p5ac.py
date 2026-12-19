"""Warm-start three Double-DQN heads. Fit 12 new assignment features on distinct seeds."""

from copy import deepcopy
from functools import lru_cache
from experiments import slack_p5ac as prior
from experiments.train_p5ac import ROOT, train, make_case, run
from src.planners.rl_dqn.balance import BundlePick, BundleMixed, BalanceDispatch

LABEL = "5AC.12 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/balance_{k}.npz" for k in train.HEADS}
HISTORY = prior.OUT / "p5ac_balance_training.csv"
VALID = prior.OUT / "p5ac_balance_validation.csv"


def settings(mixed):
    cfg = prior.prior.profile(True) if mixed else prior.profile()
    return dict(
        cfg,
        train_start=880000,
        validation_start=881000,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        workers=8,
        seed=47136,
        lr=0.00038,
        credit12=7,
        weight12=1.1,
        team4=0.8 if mixed else 0.62,
        cheap8=3.6,
        price3=1.29 if mixed else 1.03,
        tail3=0.65 if mixed else 0.60,
        q_v2=0.22,
    )


def initial():
    nets = deepcopy(prior.prior.training.models())
    old = nets["assignment"]
    net = train.DoubleDQN(47136, inputs=232, hidden=64)
    net.online[0][:220] = old.online[0]
    net.online[0][220:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(case, cfg, nets, eps=0):
    data, agent = run(
        case,
        cfg,
        nets,
        eps,
        dispatcher=BalanceDispatch,
        vehicle=BundleMixed if case.incoming else BundlePick,
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), settings(mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(df):
    values = df.assign(
        faults=df.burned + df.zero,
        reward=df.delivered + 38 * df.fills - 0.86 * df.mana_used - 10 * df.empty_returns,
    )
    return (
        values.groupby("episode")[["faults", "reward"]]
        .sum()
        .sort_values(["faults", "reward"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
