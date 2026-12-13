"""Choose a gate restriction on separate near-fire shifts before final evaluation."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments.train_p5g import (BudgetDispatch, BudgetVehicle, DoubleDQN, POLICY, ROOT,
                                   Station, WEIGHTS, make_case, rollout, settings)

OPTIONS = [(4,0,0), (4,25,25), (7,15,25), (8,25,25)]
PACES = (None, 4, 5, 6)
CORRIDOR = ROOT / "results/p5g_corridor.csv"
CALIBRATION = ROOT / "results/p5g_gate.csv"
SELECTED = ROOT / "configs/p5g_gate.json"


@lru_cache
def calibrated():
    return {**settings(), **json.loads(SELECTED.read_text(encoding="utf8"))}


def trial(job):
    option, i, seed, mixed, n, pace = job
    models = {k: DoubleDQN.load(path) for k,path in WEIGHTS.items()}
    hp = {**settings(), "gate": OPTIONS[option], "pace": pace}
    agent = BudgetDispatch(models,hp,Station(hp["rate"]))
    case = make_case(i,"near",seed,mixed)
    row, _ = rollout(case, "near", n, POLICY, agent, BudgetVehicle)
    return dict(option=option,pace=pace or 0,**row)


def tune():
    jobs = [(a,i,s,m,3,None) for a in range(len(OPTIONS)) for i in range(2)
            for s in range(81500,81508) for m in (False,True)]
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        frame = pd.DataFrame(pool.map(trial,jobs))
    frame.to_csv(CALIBRATION,index=False)
    scores = frame.groupby("option").agg(zero=("zero","sum"), total=("total","mean"),
                                          burned=("burned","sum"))
    print(scores)
    choice = int(scores.sort_values(["zero","total"],ascending=[True,False]).index[0])
    jobs = [(choice,i,s,m,n,pace) for i in range(2) for s in range(81600,81606)
            for m in (False,True) for n in (1,3) for pace in PACES]
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        frame = pd.DataFrame(pool.map(trial,jobs))
    frame.to_csv(CORRIDOR,index=False)
    scores = frame.groupby("pace").agg(zero=("zero","sum"), total=("total","mean"),
                                        burned=("burned","sum"))
    print(scores, flush=True)
    pace = int(scores.sort_values(["zero","total"],ascending=[True,False]).index[0])
    SELECTED.write_text(json.dumps(dict(gate=OPTIONS[choice], pace=pace or None))+"\n",encoding="utf8")


if __name__ == "__main__":
    tune()
