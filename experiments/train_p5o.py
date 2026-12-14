"""Fine-tune the three 5N estimators on near-door shifts only."""

from functools import lru_cache
import json
import numpy as np
import pandas as pd
from experiments import run_p5n as prev
from experiments.train_p5n import WEIGHTS as ORIGINAL, ROOT, train
from src.planners.rl_dqn.gate import GateDispatch, GateVehicle, POLICY

HP = json.loads((ROOT / "configs/p5o_gate.json").read_text(encoding="utf8"))
HISTORY = ROOT / "results/p5o_training.csv"
VALID = ROOT / "results/p5o_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/gate_{k}.npz" for k in train.HEADS}


def parameters(m):
    return {**prev.profile("near", m, 4 if m else 2), **HP}


def initial():
    nets = {k: train.DoubleDQN.load(v) for k, v in ORIGINAL.items()}
    before = nets["assignment"]
    net = train.DoubleDQN(HP["seed"], hidden=64, inputs=78)
    net.online[0][:70] = before.online[0]
    net.online[0][70:] = 0
    net.online[1:] = before.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(v) for k, v in WEIGHTS.items()}


def run(case, hp, nets=None, eps=0):
    explore = (np.random.default_rng(case.seed), eps) if eps else None
    agent = GateDispatch(nets or models(), hp, train.Station(hp["rate"]), explore)
    row, fleet = train.rollout(case, "near", 3, POLICY, agent, GateVehicle)
    data = train.replay(case, row, agent, fleet)
    data.update(
        capacityQ=agent.capacity_q,
        fireRecalls=agent.fire_recalls,
        safety=agent.safety,
        corridors=sorted(e for r in fleet for e in r.corridors),
        forecasts=agent.forecasts,
        reserve=hp["buffer_ticks"],
    )
    return data, agent


def episode(job):
    i, z, s, m, n, eps, nets = job
    data, agent = run(train.make_case(i, z, s, m), parameters(m), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def ranking(df):
    rows = []
    for step, d in df.groupby("episode"):
        rows.append(
            dict(
                episode=step,
                losses=(d.burned + d.zero).sum(),
                deficit=max(0, 19 - d.minimum.min()),
                score=(d.delivered + 28 * d.fills - 0.32 * d.mana_used).mean(),
            )
        )
    return (
        pd.DataFrame(rows)
        .set_index("episode")
        .sort_values(["losses", "deficit", "score"], ascending=[True, True, False])
    )


if __name__ == "__main__":
    train.train_loop(parameters(True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
