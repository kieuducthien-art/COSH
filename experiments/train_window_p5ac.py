"""Train the 5AC.15 dispatch, fleet-size and charge networks with separate validation warehouses."""

from copy import deepcopy
from functools import lru_cache

from experiments import train_passage_p5ac as prior
from experiments.train_p5ac import ROOT, make_case, run, train
from src.core.heuristics import manhattan
from src.planners.rl_dqn.horizon import corner
from src.planners.rl_dqn.return_window import DockWindow, ReturnWindow, WindowDispatch

LABEL = "5AC.15 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/return_window_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_window_training.csv"
VALID = ROOT / "results/p5ac_window_validation.csv"


def settings(mixed):
    price = 1.20 if mixed else 0.963
    return dict(
        prior.settings(mixed),
        train_start=911000,
        validation_start=912000,
        seed=61471,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        lr=0.00031,
        workers=8,
        price3=price,
        credit3=price * 48,
        tail3=0.76 if mixed else 0.65,
        team4=0.92 if mixed else 0.55,
        q_v2=0.20,
        triple=1,
        repair=True,
        bay=True,
        pace15=4.5 if mixed else 5.3,
        max15=18 if mixed else 23,
    )


def initial():
    nets = deepcopy(prior.models())
    old = nets["assignment"]
    net = train.DoubleDQN(61471, inputs=252, hidden=64)
    net.online[0][:244] = old.online[0]
    net.online[0][244:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(case, nets, eps=0, *, protected=False):
    cfg = settings(bool(case.incoming))
    (pt,) = case.frame(0)
    dock = case.layout.floor.exit
    cfg.update(
        initial_gap=min(manhattan(pt, s) for s in case.goods),
        choke=any(y <= 2 and dock[1] - x <= 4 for y, x in case.goods),
        compact=corner(case),
    )
    if cfg["compact"]:
        cfg.update(pace15=4.3, max15=17)
    data, agent = run(
        case,
        cfg,
        nets,
        eps,
        vehicle=DockWindow if protected else ReturnWindow,
        dispatcher=WindowDispatch,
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
        reward=df.delivered + 40 * df.fills - 0.90 * df.mana_used - 16 * df.empty_returns,
    )
    return (
        scores.groupby("episode")[["faults", "reward"]]
        .sum()
        .sort_values(["faults", "reward"], ascending=[True, False])
    )


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, rank, WEIGHTS, HISTORY, VALID)
