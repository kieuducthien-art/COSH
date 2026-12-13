"""Fine-tune three Double-DQN heads on the same pick, putaway and recharge trajectories."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import numpy as np
import pandas as pd

from experiments.run_p5_fleet import ROOT, summarize
from experiments.train_p5d import WEIGHTS as CAPACITY, PICKER
from experiments.train_p5e import WEIGHTS as CHARGE, inputs as base
from src.planners.rl_dqn.joint import HEADS, Joint, SAFE
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.fleet import shift_case, simulate
from src.simulation.replenishment import MixedVehicle, putaway_orders
from src.simulation.station import Station

PARAMS = ROOT / "configs/p5f_joint.json"
HISTORY = ROOT / "results/p5f_training.csv"
VALID = ROOT / "results/p5f_validation.csv"
WEIGHTS = {k: ROOT / f"data/checkpoints/joint_{k}.npz" for k in HEADS}


@lru_cache
def inputs():
    hp, env, world, picker = base()
    return {**hp, **json.loads(PARAMS.read_text(encoding="utf8"))}, env, world, picker


def initial():
    cap = DoubleDQN.load(CAPACITY)
    old = DoubleDQN.load(PICKER)
    jobs = DoubleDQN(141, hidden=64, inputs=33)
    jobs.online[0][:29] = old.online[0]
    jobs.online[1:] = old.online[1:]
    jobs.sync()
    return dict(capacity=cap, assignment=jobs, charge=DoubleDQN.load(CHARGE))


def make_case(index, zone, seed, mixed):
    hp, _, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[index], cfg, seed, zone, hp["ticks"])
    putaway_orders(case, hp["fill_count"] if mixed else 0, hp["fill_value"])
    return case


def rollout(case, zone, count, name, agent, vehicle_type=MixedVehicle):
    fleet = simulate(case, name, agent.model, count, dispatcher=agent,
                     station=agent.station, vehicle_type=vehicle_type)
    row = summarize(case, fleet, zone, name)
    filled = sum(r.filled for r in fleet)
    row.update(mixed=bool(case.incoming), fill_value=filled,
               fills=sum(len(r.fill_positions) for r in fleet), total=round(row["net"]+filled, 4),
               depleted=sum(r.mode == "empty" for r in fleet),
               zero=sum(min(r.energy) == 0 for r in fleet),
               minimum=min(min(r.energy) for r in fleet),
               overrides=len(getattr(agent, "guards", [])),
               charged=sum(max(0,b-a) for r in fleet for a,b in zip(r.energy,r.energy[1:])),
               sessions=sum(e[2]=="charge" and e[0]<case.limit for e in agent.station.events),
               queued=sum(f[1]=="plug_wait" for r in fleet for f in r.frames[:-1]))
    return row, fleet


def episode(job):
    i, zone, seed, mixed, eps, models = job
    hp = inputs()[0]
    agent = Joint(models, hp, Station(hp["rate"]), exploration=(np.random.default_rng(seed),eps) if eps else None)
    row, _ = rollout(make_case(i, zone, seed, mixed), zone, 3, SAFE, agent)
    return row, agent.streams if eps else {}


def train():
    hp, env, _, _ = inputs()
    assert hp["validation_start"] >= hp["train_start"]+hp["episodes"]
    models = initial()
    replay = {k: deque(maxlen=6000) for k in HEADS}
    history, checks, best = [], [], None
    rng = np.random.default_rng(hp["seed"])
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for start in range(0, hp["episodes"], hp["block"]):
            end = min(start+hp["block"],hp["episodes"])
            eps = max(.03,.32-.36*start/hp["episodes"])
            jobs = [(i%2,env["fires"][(i//2)%2],hp["train_start"]+i,i%8<4,eps,models)
                    for i in range(start,end)]
            for i,(row, samples) in enumerate(pool.map(episode,jobs),start+1):
                history.append(dict(episode=i, epsilon=eps, **{k:len(v) for k,v in samples.items()}, **row))
                for k in HEADS:
                    replay[k].extend(samples[k])
            for k, net in models.items():
                buf = replay[k]
                if len(buf) < hp["batch"]:
                    continue
                for _ in range(len(jobs)*5):
                    batch = [buf[j] for j in rng.integers(len(buf),size=hp["batch"])]
                    net.learn(batch, hp["gamma"], hp["lr"])
                    if net.updates % hp["sync"] == 0:
                        net.sync()
            print(end,[m.updates for m in models.values()],flush=True)
            if end % hp["validate_every"] == 0 or end == hp["episodes"]:
                jobs = [(i,z,hp["validation_start"]+s,m,0,models) for i in range(2)
                        for z in env["fires"] for m in (False,True) for s in range(hp["validation_seeds"])]
                rows = [dict(episode=end, **row) for row,_ in pool.map(episode,jobs)]
                checks.extend(rows)
                score = (-sum(r["zero"] for r in rows), np.mean([r["total"] for r in rows]))
                if best is None or score > best:
                    for k, net in models.items():
                        net.save(WEIGHTS[k])
                    best = score
                print("Validation",score,best,flush=True)
                pd.DataFrame(checks).to_csv(VALID,index=False)
                pd.DataFrame(history).to_csv(HISTORY,index=False)


if __name__ == "__main__":
    train()
