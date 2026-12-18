"""Train the three heads on new warehouses and select a checkpoint on a disjoint set."""

from copy import deepcopy
from functools import lru_cache
from experiments import boundary_p5ac as prior
from experiments.train_p5ac import ROOT, train, ranking, make_case, run
from src.planners.rl_dqn.escape import EscapeVehicle, EscapeDispatch

WEIGHTS = {k: ROOT / f"data/checkpoints/escape_{k}.npz" for k in train.HEADS}
HISTORY = ROOT / "results/p5ac_escape_training.csv"
VALID = ROOT / "results/p5ac_escape_validation.csv"
LABEL = "5AC.10 Double-DQN"


def settings(mixed):
    return dict(
        prior.profile(mixed),
        credit3=65,
        rate10=5.2,
        price3=1.25 if mixed else 0.88,
        fast8=48,
        cheap8=4.5,
        solo9=1,
        deep9=0.18,
        solo3=54,
        fbonus=0.26,
        cut8=2.2,
        team4=0.52,
        tail3=0.6,
        extra10=3,
        q_v2=0.25,
        train_start=850000,
        validation_start=851000,
        episodes=384,
        validate_every=128,
        validation_seeds=48,
        workers=7,
        seed=9621,
        lr=0.0004,
    )


def initial():
    nets = deepcopy(prior.lane.training.models())
    old = nets["assignment"]
    net = train.DoubleDQN(9621, inputs=220, hidden=64)
    net.online[0][:208] = old.online[0]
    net.online[0][208:] = 0
    net.online[1:] = old.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(p) for k, p in WEIGHTS.items()}


def rollout(case, nets, eps=0):
    data, agent = run(
        case,
        settings(bool(case.incoming)),
        nets,
        eps,
        dispatcher=EscapeDispatch,
        vehicle=EscapeVehicle,
    )
    data["metrics"]["policy"] = LABEL
    return data, agent


def episode(job):
    _, _, seed, mixed, _, eps, nets = job
    data, agent = rollout(make_case(seed, mixed), nets, eps)
    return data["metrics"], agent.streams if eps else {}


if __name__ == "__main__":
    train.train_loop(settings(True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
