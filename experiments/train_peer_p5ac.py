"""Warm-start the three 5AC.18 Double-DQN heads and select on held-out warehouse pairs."""

from copy import deepcopy
from functools import lru_cache

from experiments import east_return_p5ac as previous
from experiments.train_p5ac import ROOT, make_case, run, train
from src.planners.rl_dqn.horizon import corner, manhattan
from experiments import select_tour_p5ac as gate
from src.planners.rl_dqn.peer_cost import PeerDispatch, EastPeerDispatch, CrossingReserve

LABEL = "5AC.18 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/peer_cost_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_peer_training.csv"
VALID = ROOT / "results/p5ac_peer_validation.csv"


def settings(mixed):
    return dict(
        previous.training.settings(mixed),
        train_start=991000,
        validation_start=992000,
        seed=61859,
        episodes=512,
        validate_every=128,
        validation_seeds=64,
        workers=8,
        lr=0.00033,
        screen="local",
        exchange18=True,
        q_v2=0.29,
    )


def initial():
    nets = deepcopy(previous.training.models())
    old = nets["assignment"]
    net = train.DoubleDQN(61859, inputs=260, hidden=64)
    net.online[0][:252] = old.online[0]
    net.online[0][252:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


@lru_cache
def screened(vehicle, local):
    from src.planners.rl_dqn.peer_cost import LocalReserve

    guard = LocalReserve if local else CrossingReserve

    class Screened(guard, vehicle):
        pass

    return Screened


def rollout(
    c,
    nets,
    eps=0,
    *,
    exchange=True,
    reserve=False,
    dispatchers=(PeerDispatch, EastPeerDispatch),
    guard=None,
):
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
    cfg["exchange18"] = exchange
    if east:
        m = bool(c.incoming)
        price = 1.34 if m else 1.08
        cfg.update(
            price3=price,
            tail3=0.94 if m else 0.64,
            credit3=price * 46,
            pace16=5.35,
            gain16=3,
            max4=40,
            delay3=8,
            team4=0.82 if m else 0.51,
            saving3=11,
        )
        vehicle = previous.ScreenedEast
    elif gate.exposed(c):
        vehicle = gate.SafeNarrow if exposed else gate.SafeDock
    else:
        vehicle = previous.ScreenedNarrow if exposed else previous.ScreenedDock
    if reserve:
        vehicle = screened(vehicle, reserve == "local")
    if guard is not None:
        vehicle = guard(vehicle)
    data, agent = run(c, cfg, nets, eps, vehicle=vehicle, dispatcher=dispatchers[int(east)])
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def rank(df):
    scores = df.assign(
        faults=df.burned + df.zero + df.unfinished + df.depleted,
        reward=df.delivered + 40 * df.fills - 0.87 * df.mana_used - 17 * df.empty_returns,
    )
    return (
        scores.groupby("episode")[["faults", "reward"]]
        .sum()
        .sort_values(["faults", "reward"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
