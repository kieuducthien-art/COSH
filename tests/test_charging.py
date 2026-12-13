"""Station queue, seed isolation, energy conservation, learned decisions and replays."""
from itertools import combinations
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments.run_p5d import read_web
from experiments.run_p5e import (CALIBRATION, FIXED, HISTORY, LEARN, RESULTS, RULE, SELECTED,
                                 VALID, WEB, evaluate, inputs, network, shift_case)
from src.simulation.station import Station


class Customer(SimpleNamespace):
    __hash__ = object.__hash__


def test_single_plug_arrival_order_and_last_partial_tick():
    s = Station(10)
    a, b = [Customer(exit=(0, 1), position=(0, 1), number=i, value=0, mode="queue", mana=189)
            for i in (1, 0)]
    s.request(a, 0)
    s.request(b, 0)
    assert (a.mode, b.mode) == ("charge", "plug_wait")
    s.advance(1)
    assert (a.mana, b.mana) == (199, 189)
    s.advance(2)
    assert (a.mana, b.mana) == (200, 189)
    assert (a.mode, b.mode) == ("queue", "charge")
    s.advance(3)
    s.advance(4)
    assert not s.line and b.mana == 200
    with pytest.raises(ValueError):
        Station(0)


def test_no_wireless_charging_or_rescue_for_stranded_vehicle():
    s = Station(10)
    a = Customer(exit=(0, 1), position=(4, 1), number=0, value=70, mode="go", mana=1)
    s.request(a, 0)
    s.advance(1)
    assert a.mana == 1 and not s.line
    a.mana = 0
    s.arrivals([a], 1)
    assert not s.inbound and not s.line and s.events[-1][2] == "failed"


@pytest.fixture(scope="module")
def web():
    return read_web(WEB)


def test_selection_uses_disjoint_scenarios(web):
    train, val, calib, test = map(pd.read_csv, (HISTORY, VALID, CALIBRATION, RESULTS))
    for a, b in combinations((train, val, calib, test), 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert web["selected"] == val.groupby("episode").net.mean().idxmax()
    chosen = calib.groupby("candidate").net.mean().idxmax()
    assert web["bias"] == calib[calib.candidate == chosen].iloc[0][["dock", "road"]].tolist()
    assert set(test.policy) == {FIXED, LEARN, RULE}
    assert test.groupby(["width","seed","robots","fire"]).size().eq(3).all()


@pytest.mark.parametrize("seed,policy", [(2, LEARN), (62000, LEARN), (2, RULE), (0, FIXED)])
def test_replay_from_saved_model(web, seed, policy):
    hp, _, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[1], cfg, seed, "far", hp["ticks"])
    bias = json.loads(SELECTED.read_text(encoding="utf8"))["bias"]
    row, team, fleet = evaluate(case, "far", 3, policy, network(), bias=bias)
    scenario = next(s for s in web["maps"][1]["cases"] if s["seed"] == seed and s["fire"] == "far")
    replay = scenario["runs"]["3"][policy]
    assert row == replay["metrics"]
    assert [r.energy for r in fleet] == [r["energy"] for r in replay["robots"]]
    assert json.loads(json.dumps([r.frames for r in fleet])) == [r["frames"] for r in replay["robots"]]
    if policy == LEARN:
        assert team.station.events == replay["station"]
        if seed == 2:
            assert row["queued"] == 7 and row["full"] == 3
        else:
            assert fleet[0].frames[308][1] == "empty"


def test_all_long_shift_replays(web):
    rows = []
    for layout in web["maps"]:
        for scenario in layout["cases"]:
            for group in scenario["runs"].values():
                for policy, run in group.items():
                    row = run["metrics"]
                    rows.append(row)
                    robots = run["robots"]
                    used = charged = queued = ticks = 0
                    for r in robots:
                        energy = r["energy"]
                        assert len(energy) == len(r["frames"]) == 361 and energy[0] == 200
                        for t, (a, b) in enumerate(zip(energy, energy[1:])):
                            pos, mode = r["frames"][t][:2]
                            assert 0 <= b <= 200
                            if mode == "charge":
                                assert pos is None and b == min(200, a+web["rate"])
                                ticks += 1
                                charged += b-a
                            elif pos and mode not in ("burn", "drop"):
                                assert a-b == 1
                                used += 1
                            else:
                                assert a == b
                                queued += mode == "plug_wait"
                    for t, human in enumerate(scenario["human"]):
                        frames = [r["frames"][t] for r in robots]
                        assert sum(f[1] == "charge" for f in frames) <= 1
                        pos = [tuple(f[0]) for f in frames if f[0]]
                        assert tuple(human) not in pos and len(pos) == len(set(pos))
                    assert used == row["mana_used"] == row["active_ticks"]
                    assert (charged, queued, ticks) == (row["charged"], row["queued"], row["charge_ticks"])
                    assert row["net"] == pytest.approx(row["delivered"]-100*row["burned"]-.1*used)
                    assert row["depleted"] == sum(r["frames"][-1][1] == "empty" for r in robots)
                    for t, i, action, q, mana, home in run["reviews"]:
                        assert mana == robots[i]["energy"][t]
                        assert action == (int(np.argmax(q)) if policy == LEARN else int(mana <= web["reserve"]))
                        if action and home:
                            assert robots[i]["frames"][t][5] is None
    assert len(rows) == 480
    keys = ["width","seed","robots","fire","policy"]
    pd.testing.assert_frame_equal(pd.DataFrame(rows).set_index(keys).sort_index(),
                                  pd.read_csv(RESULTS).set_index(keys).sort_index())
