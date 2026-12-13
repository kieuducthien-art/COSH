"""Paired 5G results, energy floor, no future observations and published traces."""
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from experiments.run_p5d import read_web
from experiments.run_p5g import (BASE, HISTORY, KEY, LEARN, LEGACY, POLICY, RECHECK, RESULTS,
                                SAFE, STRESS, VALID, WEB, evaluate, make_case, models, ranking)
from experiments.train_p5g import PREVIOUS, DoubleDQN
from experiments.tune_p5g import CALIBRATION, CORRIDOR, OPTIONS, calibrated
from src.planners.rl_dqn.budget import BudgetVehicle, distances
from src.warehouse.racks_3d import RackMemory


def test_selection_does_not_mix_seeds():
    train,val,gate,route,main,repeat,fresh = map(pd.read_csv, (
        HISTORY,VALID,CALIBRATION,CORRIDOR,RESULTS,RECHECK,STRESS))
    for a,b in combinations((train,val,gate,route,main,repeat,fresh),2):
        assert set(a.seed).isdisjoint(b.seed)
    assert set(fresh.seed) == set(range(83000,83010))
    assert train.groupby(["robots","mixed"]).size().eq(60).all()
    assert ranking(val).index[0] == 160
    for k, path in PREVIOUS.items():
        assert train[k].sum()>3000
        assert not np.array_equal(models()[k].online[0],DoubleDQN.load(path).online[0])
    for df,k in [(gate,"option"),(route,"pace")]:
        score = df.groupby(k).agg(zero=("zero","sum"),total=("total","mean"))
        choice = score.sort_values(["zero","total"],ascending=[True,False]).index[0]
        if k=="pace":
            assert calibrated()["pace"] == choice
        else:
            assert calibrated()["gate"] == list(OPTIONS[choice])


def test_controls_and_energy_across_populations():
    original, primary, repeat, fresh = map(pd.read_csv,(LEGACY,RESULTS,RECHECK,STRESS))
    old = original[original.policy.isin((BASE,LEARN,SAFE))].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(primary[primary.policy!=POLICY].set_index(KEY).sort_index(),old)
    for table,n in ((primary,960),(repeat,480),(fresh,480)):
        assert len(table)==n and not table.duplicated(KEY).any()
        assert table.groupby(KEY[:-1]).size().eq(3).all()
        g = table[table.policy==POLICY]
        assert g.minimum.min()>0 and g.zero.sum()==0 and g.depleted.sum()==0
        assert (g.total-g.net-g.fills*20).abs().max()<1e-6
        assert (g.mana_used==g.active_ticks).all() and g.idle.mean()<.1
    for (mixed,_),group in primary.groupby(["mixed","robots"]):
        scores=group.groupby("policy").total.mean()
        assert scores[POLICY]>max(scores[BASE if mixed else LEARN],scores[SAFE])


def test_corridor_uses_only_current_fire_and_static_aisles(monkeypatch):
    case=make_case(0,"near",81000,True)
    r=BudgetVehicle(case,RackMemory(case.layout.slots,case.cfg["slot_capacity"]),0)
    r.plan_config=calibrated()
    seen=case.frame(0)
    def now(t):
        assert t==0
        return seen
    monkeypatch.setattr(case,"frame",now)
    r.actions()
    p=next(p for p,d in r.home.items() if d==6)
    assert distances(r.grid,p)[r.exit] == 6
    monkeypatch.setattr(r,"distance_to_fire",lambda cell: 100 if cell==p else 1)
    assert not r.corridor_margin(p,6,1,5)
    monkeypatch.setattr(r,"distance_to_fire",lambda cell: 10)
    assert r.corridor_margin(p,6,1,5)


@pytest.mark.parametrize("mixed",[False,True])
def test_budget_web(mixed):
    data=read_web(WEB[mixed])
    assert len(data["runs"])==160 and data["policy"]==POLICY
    main=pd.read_csv(RESULTS).set_index(KEY)
    for name,file in [("recheck",RECHECK),("unseen",STRESS)]:
        df=pd.read_csv(file)
        web=pd.DataFrame(data[name])
        pd.testing.assert_frame_equal(df.loc[df.mixed==mixed,web.columns].reset_index(drop=True),web)
    for key,run in data["runs"].items():
        width,z,seed,n=key.split("/")
        row=main.loc[(mixed,int(width),z,int(seed),int(n),POLICY)]
        for k,v in row.items():
            assert run["metrics"][k]==pytest.approx(v)
        assert len(run["capacityQ"])==len(run["control"])==360//data["interval"]
        for (t,cap,scores),q in zip(run["control"],run["capacityQ"]):
            assert cap==np.argmax(scores) and len(scores)==len(q)
            assert run["limits"][t][1]==cap
        assert all(a==np.argmax(scores) for _,_,a,scores,*_ in run["reviews"])
        assert all(m<=d+data["buffer"] for _,_,m,d in run["guards"])
        assert min(min(r["energy"]) for r in run["robots"])==row.minimum
        assert sum(200-r["energy"][-1] for r in run["robots"])+row.charged==row.mana_used
        for r in run["robots"]:
            assert len(r["energy"])==361 and r["energy"][0]==200
            for start,end,frame in zip(r["energy"],r["energy"][1:],r["frames"]):
                active=frame[0] is not None and frame[1] not in ("drop","burn")
                assert end==(min(200,start+10) if frame[1]=="charge" else start-int(active))
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1]=="charge" for f in frames)<=1
            slots=[tuple(f[5]) for f in frames if f[5]]
            assert len(set(slots))==len(slots)


@pytest.mark.parametrize("i,z,s,m,n",[(0,"far",2,True,3),(1,"near",5,True,3),
                                       (0,"far",62006,False,3),(1,"near",62003,False,1)])
def test_reproduce_saved_run(i,z,s,m,n):
    case=make_case(i,z,s,m)
    data=read_web(WEB[m])["runs"][f"{case.layout.floor.grid.cols}/{z}/{s}/{n}"]
    run=evaluate(case,z,n)
    assert data["metrics"]==run["metrics"]
    assert data["fireRecalls"]==run["fireRecalls"]
    assert data["guards"]==run["guards"]
    for a,b in zip(data["robots"],run["robots"]):
        assert a["energy"]==b["energy"]
