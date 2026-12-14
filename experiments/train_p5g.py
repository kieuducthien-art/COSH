"""Fine-tune all three 5F networks on one- and three-robot decisions."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import numpy as np
import pandas as pd

from experiments.train_p5f import HEADS, ROOT, WEIGHTS as PREVIOUS, inputs, make_case, rollout
from src.planners.rl_dqn.budget import BudgetDispatch, BudgetVehicle, POLICY
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.station import Station

PARAMS = ROOT / "configs/p5g_budget.json"
HISTORY = ROOT / "results/p5g_training.csv"
VALID = ROOT / "results/p5g_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/budget_{k}.npz" for k in HEADS}


@lru_cache
def settings():
    return {**inputs()[0], **json.loads(PARAMS.read_text(encoding="utf8"))}


def episode(job):
    i, zone, seed, mixed, n, eps, models = job
    hp = settings()
    explore = (np.random.default_rng(seed), eps) if eps else None
    agent = BudgetDispatch(models, hp, Station(hp["rate"]), explore)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, n, POLICY, agent, BudgetVehicle)
    return row, agent.streams if eps else {}


def ranking(valid):
    return valid.groupby("episode").agg(zero=("zero", "sum"), score=("total", "mean")).sort_values(
        ["zero", "score"], ascending=[True, False])


def train():
    models = {k: DoubleDQN.load(path) for k, path in PREVIOUS.items()}
    train_loop(settings(),models,episode,ranking,WEIGHTS,HISTORY,VALID)


def train_loop(hp, models, simulate_episode, rank, weights, history_path, validation_path):
    """Shared minibatch loop. Each stage provides its own model, rollout and ranking."""
    env = inputs()[1]
    fires = hp.get("training_fires", env["fires"])
    layouts = hp.get("training_layouts", [0, 1])
    counts = hp.get("training_counts", env["robot_counts"])
    memory = {k: deque(maxlen=6000) for k in HEADS}
    history, checks = [], []
    rng = np.random.default_rng(hp["seed"])
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for start in range(0, hp["episodes"], hp["block"]):
            end = min(start+hp["block"], hp["episodes"])
            eps = max(.02, .22-.25*start/hp["episodes"])
            jobs = [(layouts[i%len(layouts)], fires[(i//2)%len(fires)], hp["train_start"]+i, i%8<4,
                     counts[(i//8)%len(counts)], eps, models) for i in range(start,end)]
            for i,(row, samples) in enumerate(pool.map(simulate_episode,jobs), start+1):
                history.append(dict(episode=i, epsilon=eps, **{k:len(v) for k,v in samples.items()}, **row))
                for k in HEADS:
                    memory[k].extend(samples[k])
            for k, net in models.items():
                buf = memory[k]
                if len(buf) < hp["batch"]:
                    continue
                for _ in range(len(jobs)*5):
                    batch = [buf[j] for j in rng.integers(len(buf),size=hp["batch"])]
                    net.learn(batch, hp["gamma"], hp["lr"])
                    if net.updates % hp["sync"] == 0:
                        net.sync()
            print(end, [m.updates for m in models.values()], flush=True)
            if end % hp["validate_every"] == 0 or end == hp["episodes"]:
                jobs = [(i,z,hp["validation_start"]+s,m,n,0,models) for i in layouts
                        for z in fires for m in (False,True) for n in counts
                        for s in range(hp["validation_seeds"])]
                checks.extend(dict(episode=end, **row) for row,_ in pool.map(simulate_episode,jobs))
                valid = pd.DataFrame(checks)
                board = rank(valid)
                if board.index[0] == end:
                    for k, net in models.items():
                        net.save(weights[k])
                print(board, flush=True)
                valid.to_csv(validation_path,index=False)
                pd.DataFrame(history).to_csv(history_path,index=False)


if __name__ == "__main__":
    train()
