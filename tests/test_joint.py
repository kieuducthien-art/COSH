"""Joint dispatch, finite putaway jobs, energy conservation and paired comparisons."""
from itertools import combinations
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from experiments.run_p5d import read_web
from experiments.run_p5f import (BASE, HISTORY, LEARN, RAW, REFERENCE, RESULTS, ROOT, SAFE,
                                 VALID, WEB, evaluate, inputs, make_case, models)
from experiments.train_p5f import initial
from src.planners.rl_dqn.joint import Joint
from src.simulation.dock_priority import ProtectedJoint
from src.simulation.replenishment import MixedVehicle
from src.warehouse.racks_3d import RackMemory


def test_selection_and_unseen_shifts():
    train, valid, main, extra = map(pd.read_csv, (HISTORY, VALID, RESULTS, ROOT/"results/p5f_stress.csv"))
    for a, b in combinations((train, valid, main, extra), 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert len(train) == 384 and len(main) == 960 and len(extra) == 80
    assert (train[["capacity","assignment","charge"]].sum() > 6000).all()
    for k, old in initial().items():
        assert not np.array_equal(old.online[0], models()[k].online[0])
    rank = valid.groupby("episode").agg(zero=("zero","sum"), total=("total","mean"))
    assert rank.sort_values(["zero","total"], ascending=[True,False]).index[0] == 192
    safe = pd.concat([main[main.policy == SAFE], extra])
    assert len(safe) == 400 and safe.minimum.min() > 0 and safe.zero.sum() == 0
    assert safe.overrides.sum() and safe.clearance.sum() and safe.sessions.sum()
    assert main[main.policy == RAW].zero.sum() > 0


def test_5e_matches_original():
    old, new = map(pd.read_csv, (REFERENCE, RESULTS))
    keys = ["width","seed","fire","robots"]
    a, b = [df[df.policy == LEARN].set_index(keys).sort_index() for df in (old,new)]
    pd.testing.assert_frame_equal(a,b[a.columns])


def test_abort_returns_carton_only_at_dock():
    case = make_case(1,"far",2,True)
    memory = RackMemory(case.layout.slots, case.cfg["slot_capacity"])
    r, peer = [MixedVehicle(case,memory,i) for i in range(2)]
    job = next(a for a in r.actions() if a.slot in case.incoming)
    from src.planners.trip import PLANNERS, HYBRID
    r.assign(job, PLANNERS[HYBRID])
    r.mode = "go"
    r.release()
    assert job.slot not in {a.slot for a in peer.actions()}
    assert not memory[job.slot].qty
    r.mode = "queue"
    r.release()
    assert job.slot in {a.slot for a in peer.actions()}
    assert not r.run.fill.basket.contents


def test_gate_yield_only_for_nearby_return(monkeypatch):
    monkeypatch.setattr(Joint,"step",lambda *args: None)
    team = ProtectedJoint(models(), inputs()[0], None)
    r = SimpleNamespace(position=(0,0), exit=(0,0), mode="yield", goal=SimpleNamespace(slot=(1,1,1)),
                        assign=Mock(), return_action=Mock(), number=1)
    peer = SimpleNamespace(position=(0,1), exit=r.exit, home={(0,1):4}, goal=SimpleNamespace(slot=None))
    fleet = [r,peer]
    case = SimpleNamespace(limit=360)
    team.step(case,10,fleet,fleet,None)
    r.assign.assert_not_called()
    peer.home[peer.position] = 1
    team.step(case,11,fleet,fleet,None)
    r.assign.assert_called_once()
    assert team.clearances == [[11,1]]


@pytest.mark.parametrize("mixed", [False,True])
def test_published_replays(mixed):
    web = read_web(WEB[mixed])
    df = pd.read_csv(RESULTS)
    df = df[df.mixed == mixed].set_index(["width","fire","seed","robots","policy"])
    assert df.index.is_unique and len(df) == 480 and web["selected"] == 192
    checked = set()
    for m in web["maps"]:
        for case in m["cases"]:
            slots = {tuple(slot) for slot,_ in case["incoming"]}
            assert len(slots) == (6 if mixed else 0)
            assert slots.isdisjoint(tuple(s) for s,_ in case["items"])
            for n, runs in case["runs"].items():
                for name, run in runs.items():
                    key = m["width"], case["fire"], case["seed"], int(n), name
                    checked.add(key)
                    row = run["metrics"]
                    for k,v in df.loc[key].items():
                        assert row[k] == pytest.approx(v)
                    assert row["total"] == pytest.approx(row["net"] + row["fills"] * web["fillValue"])
                    if name in (SAFE, RAW):
                        assert len(run["control"]) == 360//web["interval"]
                        assert all(c == np.argmax(q) for _,c,q in run["control"])
                    assert all(a == np.argmax(q) for _,_,a,q,*_ in run["reviews"])
                    assert all(mana <= d + web["buffer"] for _,_,mana,d in run["guards"])
                    assert not run["guards"] or name == SAFE
                    fills = []
                    for r in run["robots"]:
                        energy = r["energy"]
                        assert len(energy) == 361 and energy[0] == 200
                        assert 0 <= min(energy) <= max(energy) <= 200
                        for before,after,f in zip(energy,energy[1:],r["frames"]):
                            cost = int(f[0] is not None and f[1] not in ("drop","burn"))
                            assert after == (min(200,before+10) if f[1]=="charge" else before-cost)
                        for t,kind,slot,v in r["events"]:
                            if kind == "fill":
                                assert tuple(slot) in slots and v == web["fillValue"]
                                assert [s for at,s in r["inbound"] if at < t][-1] == slot
                                fills.append(tuple(slot))
                    assert len(fills) == len(set(fills)) == row["fills"]
                    assert row["zero"] == sum(0 in r["energy"] for r in run["robots"])
                    assert all(sum(f[1]=="charge" for f in frames)<=1
                               for frames in zip(*(r["frames"] for r in run["robots"])))
    assert checked == set(df.index)


@pytest.mark.parametrize("seed,mixed,name", [(62000,False,SAFE),(62004,False,SAFE),
                                             (2,True,BASE),(2,True,RAW),(2,True,SAFE)])
def test_saved_weights_reproduce_shift(seed,mixed,name):
    run = evaluate(make_case(1,"far",seed,mixed),"far",3,name)
    df = pd.read_csv(RESULTS)
    row = df[(df.seed==seed)&(df.width==120)&(df.fire=="far")&(df.robots==3)&
             (df.mixed==mixed)&(df.policy==name)].iloc[0]
    for k in ("zero","minimum","delivered","fills","overrides","sessions","total"):
        assert run["metrics"][k] == row[k]


def test_validation_gate_regression():
    run = evaluate(make_case(0,"far",71002,False),"far",3,SAFE)
    assert run["clearance"]
    assert run["metrics"]["minimum"] > 0
