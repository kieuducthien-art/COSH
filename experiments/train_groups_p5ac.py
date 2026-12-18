"""Fine-tune the three 5AC heads on disjoint bundles and route-level mana costs."""

from functools import lru_cache

from experiments import packing_p5ac as previous
from experiments.train_p5ac import ROOT, ranking, train, models as original, run, make_case
from src.planners.rl_dqn.groups import GroupDispatch, GroupVehicle

LABEL = "5AC.4 Double-DQN"
WEIGHTS = {k: ROOT / f"data/checkpoints/group_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_group_training.csv"
VALID = ROOT / "results/p5ac_group_validation.csv"


def settings(mixed):
    return dict(
        previous.settings(mixed),
        price3=1.16 if mixed else 0.925,
        credit3=41,
        tail3=0.7,
        solo3=13,
        couple3=2,
        delay3=10,
        team4=0.30,
        single4=1,
        hot4=4,
        long4=8,
        max4=29,
        urgent4=0.04,
        passage=6.75,
        lift4=0.12,
        sort4=1,
        early4=0.12,
        danger4=3.2 if mixed else 1.5,
        triple=1.5 if mixed else 4,
        alone=0,
        reverse=2,
        flash4=4.65,
        space4=3,
        common4=4,
        crowd4=1.6 if mixed else 0,
        train_start=720000,
        validation_start=721000,
        episodes=256,
        validate_every=128,
        validation_seeds=32,
        training_layouts=[1],
        training_fires=["near"],
        training_counts=[3],
        lr=0.0004,
        seed=9407,
    )


def initial():
    from copy import deepcopy

    nets = deepcopy(original())
    net = train.DoubleDQN(9407, hidden=64, inputs=196)
    old = nets["assignment"]
    net.online[0][:188] = old.online[0]
    net.online[0][188:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(c, hp, nets, eps=0):
    data, agent = run(c, hp, nets, eps, dispatcher=GroupDispatch, vehicle=GroupVehicle)
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), settings(mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
