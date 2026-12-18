"""Fine-tune three 5AB policies on shifts with five pedestrians."""

import json
from functools import lru_cache
import numpy as np
import pandas as pd
from experiments.baseline_p5p import ROOT, measure, old
from src.planners.rl_dqn.bundles import trip_counts
from src.planners.rl_dqn.sprint import SprintDispatch, POLICY, SprintVehicle
from src.simulation.cascade import make_case
from experiments.tune_p5ab import variants

train = old.train
HP = json.loads((ROOT / "configs/p5ac_sprint.json").read_text())
HISTORY = ROOT / "results/p5ac_training.csv"
VALID = ROOT / "results/p5ac_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/sprint_{k}.npz" for k in train.HEADS}


@lru_cache
def parameters(m):
    return dict(variants(m)[1 if m else 5], **HP)


@lru_cache
def initial():
    from experiments.train_p5ab import WEIGHTS as PREVIOUS

    nets = {k: train.DoubleDQN.load(v) for k, v in PREVIOUS.items()}
    before = nets["assignment"]
    net = train.DoubleDQN(HP["seed"], hidden=64, inputs=188)
    net.online[0][:180] = before.online[0]
    net.online[0][180:] = 0
    net.online[1:] = before.online[1:]
    net.sync()
    nets["assignment"] = net
    return nets


@lru_cache
def models():
    return {k: train.DoubleDQN.load(v) for k, v in WEIGHTS.items()}


def run(case, hp, nets=None, eps=0, *, dispatcher=SprintDispatch, vehicle=SprintVehicle):
    explore = (np.random.default_rng(case.seed), eps) if eps else None
    agent = dispatcher(nets or models(), hp, train.Station(hp["rate"]), explore)
    row, fleet = train.rollout(case, "near", 3, POLICY, agent, vehicle)
    data = train.replay(case, row, agent, fleet)
    row.update(
        boosts=sum(len(r.boosts) for r in fleet),
        blasts=len(case.fire.blasts),
        chain=sum(b[1] > 0 for b in case.fire.blasts),
    )
    data.update(
        sprints=sorted([t, r.number, *pair] for r in fleet for t, pair in r.boosts.items()),
        transfers=agent.transfers,
        prices=[agent.quotes[t, j, s] for t, _, j, s, *_ in agent.transfers],
        rejected=agent.rejected,
        dock=case.layout.floor.exit,
        probabilities=sorted(e for r in fleet for e in r.chosen if r.frames[e[0]][5] == e[2]),
        admissions=sorted(e for r in fleet for e in r.admissions if r.frames[e[0]][5] == e[2]),
        extensions=sorted(e for r in fleet for e in r.kept if r.frames[e[0]][5] == e[2]),
        deadlines=sorted(e for r in fleet for e in r.predictions),
        diversions=sorted(e for r in fleet for e in r.diversions if r.frames[e[0] + 1][0] == e[3]),
        faceChanges=getattr(agent, "changes", []),
        bundlesS=sorted(e for r in fleet for e in r.bundles_log),
        capacityQ=agent.capacity_q,
        fireRecalls=agent.fire_recalls,
        safety=agent.safety,
        corridors=sorted(e for r in fleet for e in r.corridors),
        forecasts=agent.forecasts,
        reserve=hp["buffer_ticks"],
        avoidance=sorted(e for r in fleet for e in r.avoidance if r.frames[e[0] + 1][0] == e[4]),
    )
    measure(case, data)
    trip_counts(data, case.layout.floor.exit)
    return data, agent


def episode(job):
    i, z, s, m, n, eps, nets = job
    data, agent = run(make_case(s, m), parameters(m), nets, eps)
    return data["metrics"], agent.streams if eps else {}


def ranking(df):
    rows = []
    for step, d in df.groupby("episode"):
        rows.append(
            dict(
                episode=step,
                losses=(d.burned + d.zero).sum(),
                deficit=max(0, 22 - d.minimum.min()),
                score=(
                    d.delivered
                    + 40 * d.fills
                    - 0.3 * d.mana_used
                    - 0.3 * d.close
                    - 30 * d.empty_returns
                ).mean(),
            )
        )
    return (
        pd.DataFrame(rows)
        .set_index("episode")
        .sort_values(["losses", "deficit", "score"], ascending=[True, True, False])
    )


if __name__ == "__main__":
    train.train_loop(parameters(True), initial(), episode, ranking, WEIGHTS, HISTORY, VALID)
