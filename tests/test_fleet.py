"""Joint moves, multiple trips, conservation and independent replay verification."""
import json
from collections import Counter

import pandas as pd
import pytest

from experiments.run_p4_fire_benchmark import settings
from experiments.run_p5_fleet import CONFIG, RESULTS, WEB, summarize
from experiments.run_p5c import RESULTS as TEAM_RESULTS, WEB as TEAM_WEB
from src.simulation.fleet import reserve_moves, shift_case, simulate


def test_two_vehicles_cannot_swap_or_enter_the_same_cell():
    start = {0: (0, 0), 1: (0, 1)}
    # The robot in front must use the side aisle to let its peer advance.
    options = {0: [(0, 1), (0, 0)], 1: [(0, 0), (0, 1), (1, 1)]}
    assert reserve_moves(start, options, [0, 1]) == {0: (0, 1), 1: (1, 1)}
    options[1].pop()
    assert reserve_moves(start, options, [0, 1]) == start
    with pytest.raises(RuntimeError):
        reserve_moves(start, {0: [(0, 1)], 1: [(0, 0)]}, [0, 1])


def test_shared_aisle_and_following():
    start = {0: (1, 0), 1: (0, 1)}
    options = {k: [(1, 1), v] for k, v in start.items()}
    assert reserve_moves(start, options, [1, 0]) == {1: (1, 1), 0: (1, 0)}
    assert reserve_moves({0: (0, 0), 1: (0, 1)}, {0: [(0, 1)], 1: [(1, 1)]}, [0, 1])[0] == (0, 1)


@pytest.mark.parametrize("seed,fire", [(0, "far"), (4, "far"), (0, "near")])
def test_real_fleet(seed, fire):
    cfg, layouts = settings()
    case = shift_case(layouts[0], cfg, seed, fire, 120)
    team = simulate(case, "D* Lite", None, 3)
    assert len({id(r.run.memory) for r in team}) == 1
    assert len({id(r.run.pick.basket) for r in team}) == 3
    row = summarize(case, team, fire, "D* Lite")
    if fire == "far" and seed == 4:
        assert row["repeaters"] == 3 and row["trips"] == 6 and row["units"] == 12
        assert row["yields"] > 0
    if fire == "far" and seed == 0:
        assert all(r.trips for r in team)  # regression against the narrow-aisle oscillation
    frame = pd.read_csv(RESULTS)
    actual = frame[(frame.width == 60) & (frame.seed == seed) & (frame.fire == fire)
                   & (frame.robots == 3) & (frame.policy == "D* Lite")].iloc[0].to_dict()
    assert row == actual


@pytest.mark.parametrize("team", [False, True])
def test_every_fleet_timeline(team):
    config = json.loads(CONFIG.read_text(encoding="utf8"))
    payload = WEB.read_text(encoding="utf8").removeprefix("const fleetData = ").strip().removesuffix(";")
    data = json.loads(payload)
    assert config == data["config"]
    if team:
        replay = TEAM_WEB.read_text(encoding="utf8").removeprefix("const teamData = ")
        extra = json.loads(replay.strip().removesuffix(";"))
        data["policies"] = extra["policies"]
    rows = []
    for layout in data["maps"]:
        for case in layout["cases"]:
            for count, group in case["runs"].items():
                if team:
                    reference = group["DQN 4C"]["metrics"]["net"]
                    group = extra["cases"][f'{layout["width"]}/{case["fire"]}/{case["seed"]}/{count}']
                assert set(group) == set(data["policies"])
                for run in group.values():
                    robots = run["robots"]
                    assert len(robots) == int(count)
                    row = run["metrics"]
                    if team:
                        assert row["delta_vs_4c"] == pytest.approx(row["net"]-reference)
                        assert len(run["limits"]) == config["ticks"]
                        assert row["recalled"] == sum(len(step[2]) for step in run["limits"])
                    rows.append(row)
                    picked, delivered = set(), 0
                    modes = Counter()
                    for r in robots:
                        assert len(r["frames"]) == config["ticks"]+1
                        cargo = []
                        for t, event, arg, value in r["events"]:
                            if event == "pick":
                                assert tuple(arg) not in picked
                                picked.add(tuple(arg))
                                cargo.append(value)
                                assert len(cargo) <= 3
                            if event == "drop":
                                assert r["frames"][t][0] == layout["exit"]
                                assert arg == len(cargo) and value == sum(cargo)
                                delivered += value
                                cargo.clear()
                    burned = set()
                    for t, human in enumerate(case["human"]):
                        burned.update(map(tuple, case["waves"][t]))
                        positions, edges, claims = set(), set(), set()
                        for r in robots:
                            p, mode, _, _, _, slot = r["frames"][t]
                            modes[mode] += 1
                            if slot:
                                assert tuple(slot) not in claims
                                claims.add(tuple(slot))
                            if p is None:
                                continue
                            assert tuple(p) not in positions and p != human
                            positions.add(tuple(p))
                            assert mode == "burn" or tuple(p) not in burned
                            prev = r["frames"][t-1][0] if t else None
                            if prev:
                                assert (tuple(p), tuple(prev)) not in edges
                                assert not (p == case["human"][t-1] and prev == human)
                                edges.add((tuple(prev), tuple(p)))
                        if team and t < config["ticks"]:
                            distance, cap, called = run["limits"][t]
                            assert distance == min(sum(abs(a-b) for a, b in zip(layout["exit"], p))
                                                   for p in burned)
                            assert len(claims) <= cap <= int(count)
                            for i in called:
                                assert robots[i]["frames"][t][0] and robots[i]["frames"][t][5] is None
                    assert row["delivered"] == delivered
                    assert row["trips"] == modes["drop"] and row["yields"] == modes["yield"]
                    assert row["net"] == pytest.approx(delivered - 100*modes["burn"] - .1*row["active_ticks"])
    assert len(rows) == (240 if team else 560)
    pd.testing.assert_frame_equal(pd.DataFrame(rows), pd.read_csv(TEAM_RESULTS if team else RESULTS))
