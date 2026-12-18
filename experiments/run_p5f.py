"""Matched pick-only and mixed pick/putaway experiments with raw and protected policies."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments.run_p5e import REPEAT, RESULTS as REFERENCE
from experiments.train_p5f import HISTORY, ROOT, VALID, WEIGHTS, inputs, make_case, rollout
from experiments.tune_p5e import SELECTED, network
from src.planners.rl_dqn.charging import Charging, LEARN
from src.planners.rl_dqn.joint import BASE, RAW, SAFE, Joint
from src.planners.rl_dqn.model import DoubleDQN
from src.simulation.dock_priority import ProtectedJoint
from src.simulation.fleet import MANA
from src.simulation.station import Station

RESULTS = ROOT / "results/p5f_joint.csv"
WEB = {False: ROOT / "docs/joint-pick.js", True: ROOT / "docs/joint-mixed.js"}


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


def evaluate(case, zone, count, name):
    hp, _, _, picker = inputs()
    station = Station(hp["rate"])
    if name in (LEARN, BASE):
        bias = json.loads(SELECTED.read_text(encoding="utf8"))["bias"]
        agent = Charging(picker, {**hp, "bias": bias}, station, LEARN, network())
    elif name == RAW:
        agent = Joint(models(), hp, station, guard=False)
    elif name == SAFE:
        agent = ProtectedJoint(models(), hp, station)
    else:
        raise ValueError(name)
    row, fleet = rollout(case, zone, count, name, agent)
    return replay(case, row, agent, fleet)


def replay(case, row, agent, fleet):
    station = agent.station
    boosts = sum(len(getattr(r, "boosts", ())) for r in fleet)
    turns = sum(getattr(r, "turn_cost", 0) for r in fleet)
    if hasattr(fleet[0], "turns"):
        row["turn_cost"] = turns
        row["net"] = round(row["delivered"] - 100 * row["burned"]
                           - (row["active_ticks"] + turns + boosts) * case.cfg["time_cost"], 4)
        row["total"] = round(row["net"] + row["fill_value"], 4)
    row.update(mana_used=row["active_ticks"] + turns + boosts, clearance=len(getattr(agent,"clearances",[])),
               full=sum(e[2]=="full" for e in station.events),
               charge_ticks=sum(f[1]=="charge" for r in fleet for f in r.frames[:-1]),
               idle=row["active_ticks"] == 0, mean_cap=sum(s[1] for s in agent.trace)/case.limit)
    assert sum(MANA-r.mana for r in fleet)+row["charged"] == row["mana_used"]
    complete = set()
    for r in fleet:
        for t, kind, slot, value in r.events:
            if kind == "fill":
                assert slot not in complete and slot not in case.items
                assert slot[:2] not in case.frame(t) and value == case.incoming[slot][1]
                assert r.fill_positions[t] in case.layout.faces(slot)
                assert r.job_frames[t-1] == slot
                complete.add(slot)
    assert len(complete) == row["fills"]
    cancelled = {(t,i) for t,i,k,_ in station.events if k == "request"}
    return dict(metrics=row, limits=agent.trace, station=station.events,
                reviews=agent.reviews, control=agent.log, guards=getattr(agent,"guards",[]),
                clearance=getattr(agent,"clearances",[]),
                assignments=[a for a in agent.decisions if tuple(a[:2]) not in cancelled],
                robots=[dict(frames=r.frames, events=r.events, energy=r.energy,
                             **({"turns": r.turns} if hasattr(r, "turns") else {}),
                             inbound=[[t,p] for t,p in enumerate(r.job_frames)
                                      if p != (r.job_frames[t-1] if t else None)]) for r in fleet])


def suite(job):
    i, zone, seed, mixed = job
    case = make_case(i, zone, seed, mixed)
    names = (BASE if mixed else LEARN, RAW, SAFE)
    runs = {}
    for count in inputs()[1]["robot_counts"]:
        runs[count] = {}
        for name in names:
            try:
                runs[count][name] = evaluate(case,zone,count,name)
            except Exception:
                print("Failed", job, count, ascii(name), flush=True)
                raise
    waves = [sorted(case.frame(t)-(case.frame(t-1) if t else set())) for t in range(case.limit+1)]
    return dict(seed=seed, fire=zone, items=list(case.items.items()), incoming=list(case.incoming.items()),
                human=[case.human(t) for t in range(case.limit+1)], waves=waves,
                stock=[case.when, case.stockout], runs=runs)


def generate():
    hp, env, (_, layouts), _ = inputs()
    train, valid = pd.read_csv(HISTORY), pd.read_csv(VALID)
    assert len(train) == hp["episodes"] and valid.episode.max() == len(train)
    ranking = valid.groupby("episode").agg(zero=("zero","sum"), total=("total","mean"))
    best = int(ranking.sort_values(["zero","total"],ascending=[True,False]).index[0])
    reference = pd.read_csv(REFERENCE)
    old = reference[reference.policy == LEARN].set_index(["width","fire","seed","robots"])
    rows = []
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for mixed in (False, True):
            maps = []
            for layout in layouts:
                floor = layout.floor
                maps.append(dict(width=floor.grid.cols, height=floor.grid.rows, exit=floor.exit,
                                 walls=sorted(floor.grid.obstacles-floor.shelves), shelves=sorted(floor.shelves),
                                 openings=sorted(layout.underpasses), cases=[]))
            jobs = [(i,z,s+offset,mixed) for offset in (0, REPEAT) for i in range(len(layouts))
                    for z in env["fires"] for s in range(env["seeds"])]
            assert set(j[2] for j in jobs).isdisjoint(set(train.seed) | set(valid.seed))
            for (i,z,seed,_),case in zip(jobs,pool.map(suite,jobs),strict=True):
                maps[i]["cases"].append(case)
                for count,group in case["runs"].items():
                    if not mixed:
                        ref = old.loc[(maps[i]["width"], z, seed, count)]
                        assert all(group[LEARN]["metrics"][k] == ref[k] for k in ref.index)
                    rows.extend(run["metrics"] for run in group.values())
                if seed % 10 == 9:
                    print(mixed, i, z, seed, len(rows), flush=True)
            payload = dict(config={**env,"ticks":hp["ticks"],"repeat":REPEAT},
                           policies=[BASE if mixed else LEARN,RAW,SAFE], maps=maps, mixed=mixed,
                           mana=MANA, rate=hp["rate"], reserve=hp["reserve"], review=hp["review"],
                           thresholds=hp["door_distances"], selected=best, episodes=len(train),
                           bias=[0,0], buffer=hp["buffer_ticks"], interval=hp["interval"],
                           fillValue=hp["fill_value"])
            WEB[mixed].write_text("const chargeData = "+json.dumps(payload,separators=(",", ":"))+";\n",encoding="utf8")
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS,index=False)
    print(df.groupby(["robots","mixed","policy"])[
        ["net","total","fills","zero","burned","minimum","overrides","idle"]].mean().to_string())


if __name__ == "__main__":
    generate()
