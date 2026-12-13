"""Train and select a shared binary charging policy on disjoint shifts."""
import json
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from experiments.run_p5_fleet import ROOT, summarize
from experiments.train_p5d import inputs as base
from src.planners.rl_dqn.charging import Charging, FIXED, INPUTS, LEARN
from src.planners.rl_dqn.dispatch import Dispatch
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.fleet import MANA, shift_case, simulate
from src.simulation.station import Station

PARAMS = ROOT / "configs/p5e_charge.json"
WEIGHTS = ROOT / "data/checkpoints/charge_dqn.npz"
HISTORY = ROOT / "results/p5e_training.csv"
VALID = ROOT / "results/p5e_validation.csv"


@lru_cache
def inputs():
    hp, env, world, picker = base()
    return {**hp, **json.loads(PARAMS.read_text(encoding="utf8"))}, env, world, picker


def evaluate(case, zone, count, name, network=None, exploration=None, bias=(0., 0.)):
    hp, _, _, picker = inputs()
    station = None if name == FIXED else Station(hp["rate"])
    team = (Dispatch(picker, hp, None, FIXED) if not station else
            Charging(picker, {**hp, "bias": bias}, station, name, network, exploration))
    fleet = simulate(case, name, picker, count, dispatcher=team, station=station)
    row = summarize(case, fleet, zone, name)
    events = station.events if station else []
    charged = sum(max(0, b-a) for r in fleet for a,b in zip(r.energy, r.energy[1:]))
    assert sum(MANA-r.mana for r in fleet)+charged == row["active_ticks"]
    row.update(mana_used=row["active_ticks"], charged=charged,
               sessions=sum(e[2]=="charge" and e[0]<case.limit for e in events),
               full=sum(e[2]=="full" for e in events),
               depleted=sum(r.mode=="empty" for r in fleet),
               charge_ticks=sum(f[1]=="charge" for r in fleet for f in r.frames[:-1]),
               queued=sum(f[1]=="plug_wait" for r in fleet for f in r.frames[:-1]))
    return row, team, fleet


def episode(job):
    index, zone, seed, eps, net = job
    hp, _, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[index], cfg, seed, zone, hp["ticks"])
    explore = (np.random.default_rng(seed), eps) if eps else None
    row, team, _ = evaluate(case, zone, 3, LEARN, net, explore)
    return row, team.samples


def train():
    hp, env, _, _ = inputs()
    assert hp["validation_start"] >= hp["train_start"]+hp["episodes"]
    net = DoubleDQN(hp["seed"], hidden=48, inputs=INPUTS)
    rng = np.random.default_rng(hp["seed"])
    memory = deque(maxlen=6000)
    best, history, checks = -np.inf, [], []
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for start in range(0, hp["episodes"], hp["block"]):
            end = min(start+hp["block"], hp["episodes"])
            eps = max(.05, .55-.65*start/hp["episodes"])
            jobs = [(i%2, "near" if i%8 in (6,7) else "far", hp["train_start"]+i, eps, net)
                    for i in range(start, end)]
            for i, (row, samples) in enumerate(pool.map(episode, jobs), start+1):
                memory.extend(samples)
                history.append(dict(episode=i, epsilon=eps, transitions=len(samples), **row))
            if len(memory) >= hp["batch"]:
                for _ in range(10*len(jobs)):
                    batch = [memory[j] for j in rng.integers(len(memory), size=hp["batch"])]
                    net.learn(batch, hp["gamma"], hp["lr"])
                    if net.updates % hp["sync"] == 0:
                        net.sync()
            print(end, net.updates, len(memory), flush=True)
            if end % hp["validate_every"] == 0 or end == hp["episodes"]:
                jobs = [(i, zone, hp["validation_start"]+s, 0, net) for i in range(2)
                        for zone in env["fires"] for s in range(hp["validation_seeds"])]
                rows = [dict(episode=end, updates=net.updates, **r) for r,_ in pool.map(episode, jobs)]
                checks.extend(rows)
                score = np.mean([r["net"] for r in rows])
                if score > best:
                    best = score
                    net.save(WEIGHTS)
                pd.DataFrame(history).to_csv(HISTORY, index=False)
                pd.DataFrame(checks).to_csv(VALID, index=False)
                print("Validation", end, score, best, flush=True)


if __name__ == "__main__":
    train()
