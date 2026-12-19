"""Fine tune three Double-DQN heads with 12 crossing and handoff features."""

from copy import deepcopy
from functools import lru_cache
from experiments import train_balance_p5ac as prior
from experiments.train_p5ac import ROOT, train, make_case, run
from src.core.heuristics import manhattan
from src.planners.rl_dqn.passage_cost import PassageGuard, PassageDispatch

LABEL = "5AC.14 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/passage_cost_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_passage_training.csv"
VALID = ROOT / "results/p5ac_passage_validation.csv"


def settings(mixed):
    price = 1.23 if mixed else 0.95
    return dict(
        prior.settings(mixed),
        train_start=901000,
        validation_start=902000,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        seed=58173,
        workers=7,
        lr=0.00035,
        extend13=True,
        pace13=6.3,
        blast13=4.35,
        price3=price,
        tail3=0.78 if mixed else 0.65,
        credit3=price * 43,
        solo3=65,
        couple3=2,
        team4=0.78 if mixed else 0.60,
        single4=0,
        delay3=7,
        triple=2,
        hot4=1,
        pad11=2,
        q_v2=0.28,
    )


def initial():
    nets = deepcopy(prior.models())
    old = nets["assignment"]
    net = train.DoubleDQN(58173, inputs=244, hidden=64)
    net.online[0][:232] = old.online[0]
    net.online[0][232:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(case, cfg, nets, eps=0):
    (point,) = case.frame(0)
    dock = case.layout.floor.exit
    cfg = dict(
        cfg,
        initial_gap=min(manhattan(point, s) for s in case.goods),
        choke=any(y <= 2 and dock[1] - x <= 4 for y, x in case.goods),
    )
    data, agent = run(case, cfg, nets, eps, dispatcher=PassageDispatch, vehicle=PassageGuard)
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), settings(mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(df):
    values = df.assign(
        faults=df.burned + df.zero,
        reward=df.delivered + 40 * df.fills - df.mana_used - 14 * df.empty_returns,
    )
    return (
        values.groupby("episode")[["faults", "reward"]]
        .sum()
        .sort_values(["faults", "reward"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
