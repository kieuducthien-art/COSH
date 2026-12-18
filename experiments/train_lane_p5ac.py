"""Train three Double-DQN heads, reserving a disjoint set of warehouses for validation."""

from functools import lru_cache
from copy import deepcopy
from experiments import window_p5ac as prior
from experiments.train_p5ac import ROOT, run, train, ranking, make_case
from src.planners.rl_dqn.lane_value import LaneDispatch, LaneVehicle

WEIGHTS = {k: ROOT / f"data/checkpoints/lane_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_lane_training.csv"
VALID = ROOT / "results/p5ac_lane_validation.csv"
LABEL = "5AC.8 Double-DQN"


def settings(mixed):
    return dict(
        prior.profile(mixed),
        edge=4.85,
        reach8=24,
        pace8=7.5,
        price3=1.38 if mixed else 0.83,
        fast8=24,
        solo3=30,
        tail3=0.61 if mixed else 0.69,
        credit3=58,
        space4=4,
        cut8=1.2,
        cheap8=0.55,
        team4=0.48,
        q_v2=0.26,
        train_start=802000,
        validation_start=803000,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        workers=6,
        seed=8614,
        lr=0.00045,
    )


def initial():
    nets = deepcopy(prior.base.group.models())
    old = nets["assignment"]
    net = train.DoubleDQN(8614, inputs=208, hidden=64)
    net.online[0][:196] = old.online[0]
    net.online[0][196:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(case, nets, eps=0):
    data, agent = run(
        case, settings(bool(case.incoming)), nets, eps, dispatcher=LaneDispatch, vehicle=LaneVehicle
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
