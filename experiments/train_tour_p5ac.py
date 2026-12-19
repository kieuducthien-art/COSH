"""Warm-start the three 5AC.17 Double-DQN heads and select on held-out warehouse pairs."""

from copy import deepcopy
from functools import lru_cache

from experiments import east_return_p5ac as previous
from experiments.train_p5ac import ROOT, make_case, run, train
from src.planners.rl_dqn.horizon import corner, manhattan
from src.planners.rl_dqn.tour_cost import (
    DockLane,
    EastTourDispatch,
    NorthLane,
    OpenLane,
    TourDispatch,
)

LABEL = "5AC.17 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/tour_cost_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_tour_training.csv"
VALID = ROOT / "results/p5ac_tour_validation.csv"


def settings(mixed):
    price = 1.36 if mixed else 1.08
    return dict(
        previous.training.settings(mixed),
        train_start=971000,
        validation_start=972000,
        seed=61783,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        workers=8,
        lr=0.00038,
        screen="local",
        cost17=1.18,
        trim17=1.0,
        credit17=1.2,
        pace17=5.75,
        pace16=5.35,
        gain16=3,
        price3=price,
        credit3=price * 47,
        tail3=0.87 if mixed else 0.61,
        max4=39,
        saving3=10,
        team4=0.82 if mixed else 0.56,
        q_v2=0.30,
    )


def initial():
    nets = deepcopy(previous.training.models())
    old = nets["assignment"]
    net = train.DoubleDQN(61783, inputs=260, hidden=64)
    net.online[0][:252] = old.online[0]
    net.online[0][252:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(c, nets, eps=0):
    cfg = settings(bool(c.incoming))
    (pt,) = c.frame(0)
    dock = c.layout.floor.exit
    cfg.update(
        initial_gap=min(manhattan(pt, s) for s in c.goods),
        choke=any(y <= 2 and dock[1] - x <= 4 for y, x in c.goods),
        compact=corner(c),
    )
    if cfg["compact"]:
        cfg.update(pace15=4.3, max15=17)
    east = previous.use_east(pt, dock, cfg["initial_gap"], cfg["compact"])
    exposed = cfg["initial_gap"] <= 7 and any(y <= 4 for y, x in c.goods)
    if east:
        cfg.update(delay3=8)
    data, agent = run(
        c,
        cfg,
        nets,
        eps,
        vehicle=OpenLane if east else NorthLane if exposed else DockLane,
        dispatcher=EastTourDispatch if east else TourDispatch,
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(df):
    scores = df.assign(
        faults=df.burned + df.zero + df.unfinished,
        reward=df.delivered + 40 * df.fills - 0.87 * df.mana_used - 17 * df.empty_returns,
    )
    return (
        scores.groupby("episode")[["faults", "reward"]]
        .sum()
        .sort_values(["faults", "reward"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
