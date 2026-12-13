"""Evaluate frozen dispatch on the paired 5B/5C suite and a fresh replication."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments.run_p5_fleet import ROOT, WEB as OLD, summarize
from experiments.run_p5c import WEB as OLD_TEAM
from experiments.train_p5d import HISTORY, VALID, WEIGHTS, inputs
from src.planners.rl_dqn.dispatch import Dispatch, FIXED, LEARNED
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.team import AUTO, Team
from src.simulation.fleet import MANA, TICK_COST, shift_case, simulate

RESULTS = ROOT / "results/p5d_fleet.csv"
WEB = ROOT / "docs/dispatch-data.js"
REPLICATION = 50000


@lru_cache
def control():
    return DoubleDQN.load(WEIGHTS)


def evaluate(case, zone, count, name):
    hp, _, _, picker = inputs()
    dispatcher = None
    if name == AUTO:
        dispatcher = Team(picker, hp, AUTO)
    elif name in (LEARNED, FIXED):
        dispatcher = Dispatch(picker, hp, control(), name)
    fleet = simulate(case, name, picker, count, dispatcher=dispatcher)
    row = summarize(case, fleet, zone, name)
    trace = dispatcher.trace if dispatcher else []
    energy = sum(MANA-r.mana for r in fleet)
    assert energy == TICK_COST*row["active_ticks"]
    row.update(mana_used=energy, recalled=sum(len(s[2]) for s in trace),
               idle=not energy, total_cap=sum(s[1] for s in trace) if trace else count*case.limit)
    return dict(metrics=row, limits=trace, assignments=dispatcher.decisions if dispatcher else [],
                control=getattr(dispatcher, "log", []),
                robots=[dict(frames=r.frames, events=r.events, energy=r.energy) for r in fleet])


def suite(job):
    idx, zone, seed = job
    _, env, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[idx], cfg, seed, zone, env["ticks"])
    groups = {}
    for count in ([3] if seed >= REPLICATION else env["robot_counts"]):
        groups[count] = {name: evaluate(case, zone, count, name)
                         for name in ("Utility", AUTO, FIXED, LEARNED)}
    return groups


def read_web(path):
    return json.loads(path.read_text(encoding="utf8").split(" = ", 1)[1].strip().removesuffix(";"))


def generate():
    hp, env, _, _ = inputs()
    archived = read_web(OLD)
    older = read_web(OLD_TEAM)["cases"]
    assert archived["config"] == env
    train, valid = pd.read_csv(HISTORY), pd.read_csv(VALID)
    assert len(train) == hp["episodes"] and valid.episode.max() == len(train)
    best = int(valid.groupby("episode").net.mean().idxmax())
    jobs = [(i, zone, start+seed) for start in (0, REPLICATION) for i in range(2)
            for zone in env["fires"] for seed in range(env["seeds"])]
    assert set(j[2] for j in jobs).isdisjoint(set(train.seed) | set(valid.seed))
    rows, cases = [], {}
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for (idx, zone, seed), groups in zip(jobs, pool.map(suite, jobs), strict=True):
            layout = archived["maps"][idx]
            for count, group in groups.items():
                rows.extend(run["metrics"] for run in group.values())
                if seed >= REPLICATION:
                    continue
                key = f'{layout["width"]}/{zone}/{seed}/{count}'
                s = next(s for s in layout["cases"] if s["fire"] == zone and s["seed"] == seed)
                for name, ref in [("Utility", s["runs"][str(count)]["Utility"]), (AUTO, older[key][AUTO])]:
                    for k, v in group[name]["metrics"].items():
                        if k in ref["metrics"]:
                            assert v == ref["metrics"][k], (key, name, k)
                    for old, new in zip(ref["robots"], group[name]["robots"], strict=True):
                        assert old["frames"] == json.loads(json.dumps(new["frames"]))
                cases[key] = {p: group[p] for p in (FIXED, LEARNED)}
            if seed % 10 == 9:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS, index=False)
    payload = dict(policies=[FIXED, LEARNED], cases=cases, mana=MANA, cost=TICK_COST,
                   replication=df[df.seed >= REPLICATION].to_dict("records"),
                   episodes=len(train), selected=best, interval=hp["interval"])
    WEB.write_text("const dispatchData = "+json.dumps(payload, separators=(",", ":"))+";\n", encoding="utf8")
    for name in ("Utility", AUTO, FIXED, LEARNED):
        sample = df[(df.robots == 3) & (df.policy == name)]
        print(ascii(name), sample.groupby(sample.seed >= REPLICATION).net.mean().to_list())


if __name__ == "__main__":
    generate()
