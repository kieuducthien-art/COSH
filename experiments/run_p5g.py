"""Reproduce 5G, join frozen 5E/5F controls, and compare on untouched scenarios."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments.run_p5d import read_web
from experiments.tune_p5g import calibrated
from experiments.run_p5f import (BASE, LEARN, SAFE, WEB as LEGACY_WEB, RESULTS as LEGACY,
                                  evaluate as baseline, replay)
from experiments.train_p5g import (BudgetDispatch, BudgetVehicle, DoubleDQN, HISTORY, POLICY, ROOT,
                                   Station, VALID, WEIGHTS, inputs, make_case, ranking, rollout, settings)

RESULTS = ROOT / "results/p5g_budget.csv"
STRESS = ROOT / "results/p5g_unseen.csv"
PILOT = ROOT / "results/p5g_before_corridor.csv"
RECHECK = ROOT / "results/p5g_recheck.csv"
WEB = {False: ROOT / "docs/budget-pick.js", True: ROOT / "docs/budget-mixed.js"}
KEY = ["mixed","width","fire","seed","robots","policy"]


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k,path in WEIGHTS.items()}


def evaluate(case, zone, count):
    hp = calibrated()
    agent = BudgetDispatch(models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, BudgetVehicle)
    run = replay(case, row, agent, fleet)
    run["capacityQ"] = agent.capacity_q
    run["fireRecalls"] = agent.fire_recalls
    return run


def trial(job):
    i, zone, seed, mixed, n, name = job
    case = make_case(i, zone, seed, mixed)
    if name == POLICY:
        return evaluate(case, zone, n)
    return baseline(case, zone, n, name)


def unseen(job):
    return trial(job)["metrics"]


def compare(df):
    print(df.groupby(["mixed","robots","policy"]).agg(
        total=("total","mean"), delivered=("delivered","mean"), fills=("fills","mean"),
        burned=("burned","sum"), idle=("idle","sum"), zero=("zero","sum"),
        minimum=("minimum","min"), guards=("overrides","sum")).to_string(), flush=True)
    assert not df.duplicated(KEY).any() and df.groupby(KEY[:-1]).size().eq(3).all()


def generate():
    hp, env = calibrated(), inputs()[1]
    history, valid = pd.read_csv(HISTORY), pd.read_csv(VALID)
    assert len(history) == valid.episode.max() == hp["episodes"]
    selected = int(ranking(valid).index[0])
    old = pd.read_csv(LEGACY)
    controls = old[old.policy.isin([BASE,LEARN,SAFE])]
    seeds = range(hp["stress_start"], hp["stress_start"]+hp["stress_seeds"])
    assert set(history.seed).isdisjoint(valid.seed)
    assert set(seeds).isdisjoint(old.seed)
    assert (set(old.seed)|set(seeds)).isdisjoint(set(history.seed)|set(valid.seed))
    rows, payloads = [], {}
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for mixed in (False, True):
            original = read_web(LEGACY_WEB[mixed])
            jobs = [(i,c["fire"],c["seed"],mixed,n,POLICY) for i,m in enumerate(original["maps"])
                    for c in m["cases"] for n in env["robot_counts"]]
            runs = {}
            for (i,z,seed,_,n,_), run in zip(jobs,pool.map(trial,jobs),strict=True):
                r = run["metrics"]
                assert r["width"] == original["maps"][i]["width"]
                runs[f"{r['width']}/{z}/{seed}/{n}"] = run
                rows.append(r)
            payloads[mixed] = dict(policy=POLICY, runs=runs, selected=selected,
                                   interval=hp["interval"], episodes=len(history),
                                   buffer=hp["buffer_ticks"], weight=hp["q_weight"], gate=hp["gate"],
                                   pace=hp.get("pace"))
            print("Matched", len(rows), flush=True)
        main = pd.concat([controls,pd.DataFrame(rows)],ignore_index=True).sort_values(KEY)
        main.to_csv(RESULTS,index=False)
        compare(main)
        pilot = pd.read_csv(PILOT)
        previous = pilot[~pilot.seed.isin(old.seed)]
        assert set(previous.seed).isdisjoint(seeds)
        jobs = [(i,z,s,m,n,POLICY) for s in sorted(map(int,previous.seed.unique()))
                for i in range(2) for m in (False,True) for z in env["fires"]
                for n in env["robot_counts"]]
        repeated = pd.DataFrame(pool.map(unseen,jobs))
        check = pd.concat([previous[previous.policy != POLICY],repeated],ignore_index=True).sort_values(KEY)
        check.to_csv(RECHECK,index=False)
        compare(check)
        jobs = [(i,z,s,m,n,p) for s in seeds for i in range(2) for m in (False,True)
                for z in env["fires"] for n in env["robot_counts"]
                for p in (BASE if m else LEARN, SAFE, POLICY)]
        extra = []
        for row in pool.map(unseen,jobs):
            extra.append(row)
            if len(extra)%48==0:
                print("New",len(extra),flush=True)
        stress = pd.DataFrame(extra).sort_values(KEY)
        stress.to_csv(STRESS,index=False)
        compare(stress)
    for mixed,data in payloads.items():
        cols = KEY + ["total","zero","minimum","idle","burned","fills","delivered"]
        data["unseen"] = stress.loc[stress.mixed==mixed,cols].to_dict("records")
        data["recheck"] = check.loc[check.mixed==mixed,cols].to_dict("records")
        WEB[mixed].write_text("const budgetData = "+json.dumps(data,separators=(",",":"))+";\n",
                              encoding="utf8")


if __name__ == "__main__":
    generate()
