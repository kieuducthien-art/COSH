"""Paired evaluation against archived 5B on exactly the same externally generated events."""
import json

import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from experiments.run_p5_fleet import CONFIG, RESULTS as BASE, WEB as REPLAY, summarize
from experiments.train_p5c import HISTORY, PARAMS, WEIGHTS
from experiments.tune_p5c import SELECTED
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.team import POLICIES, Team
from src.simulation.fleet import shift_case, simulate

RESULTS = ROOT / "results/p5c_team.csv"
WEB = ROOT / "docs/team-data.js"
KEYS = ["width", "fire", "seed", "robots"]


def evaluate_team(case, zone, policy, model, hp, count):
    team = Team(model, hp, policy)
    robots = simulate(case, policy, model, count, dispatcher=team)
    row = summarize(case, robots, zone, policy)
    row.update(recalled=sum(len(step[2]) for step in team.trace),
               limited_ticks=sum(step[1] < count for step in team.trace),
               joint_ticks=len({d[0] for d in team.decisions if d[5] > 1}),
               changed=sum(d[6] for d in team.decisions))
    return dict(metrics=row, limits=team.trace, assignments=team.decisions,
                robots=[dict(frames=r.frames, events=r.events) for r in robots])


def generate():
    cfg, layouts = settings()
    params = json.loads(PARAMS.read_text(encoding="utf8"))
    params.update(json.loads(SELECTED.read_text(encoding="utf8")))
    conf = json.loads(CONFIG.read_text(encoding="utf8"))
    model = DoubleDQN.load(WEIGHTS)
    history = pd.read_csv(HISTORY)
    assert set(history.seed).isdisjoint(range(conf["seeds"]))
    ref = json.loads(REPLAY.read_text(encoding="utf8").removeprefix("const fleetData = ").strip().removesuffix(";"))
    if conf != ref["config"]:
        raise ValueError("Rebuild the reference 5B data first")
    baseline = pd.read_csv(BASE)
    lookup = baseline[baseline.policy == "DQN 4C"].set_index(KEYS)
    rows, cases = [], {}
    for layout, orig in zip(layouts, ref["maps"], strict=True):
        width = layout.floor.grid.cols
        assert width == orig["width"]
        for old in orig["cases"]:
            zone, seed = old["fire"], old["seed"]
            case = shift_case(layout, cfg, seed, zone, conf["ticks"])
            assert old["items"] == [[list(s), list(item)] for s, item in case.items.items()]
            assert old["stock"] == [case.when, list(case.stockout)]
            for t in range(case.limit+1):
                assert list(case.human(t)) == old["human"][t]
                assert case.frame(t)-(case.frame(t-1) if t else set()) == set(map(tuple, old["waves"][t]))
            for count in conf["robot_counts"]:
                runs = {}
                for policy in POLICIES:
                    result = evaluate_team(case, zone, policy, model, params, count)
                    row = result["metrics"]
                    control = lookup.loc[(width, zone, seed, count)]
                    row["delta_vs_4c"] = round(row["net"] - float(control.net), 4)
                    rows.append(row)
                    runs[policy] = result
                cases[f"{width}/{zone}/{seed}/{count}"] = runs
            if seed == conf["seeds"]-1:
                print(width, zone, len(rows), flush=True)
    output = pd.DataFrame(rows)
    output.to_csv(RESULTS, index=False)
    payload = dict(cases=cases, policies=POLICIES, thresholds=params["door_distances"],
                   productivity=params["productivity"], crowding=params["crowding"],
                   episodes=len(history), updates=int(history.updates.iloc[-1]))
    WEB.write_text("const teamData = "+json.dumps(payload, separators=(",", ":"))+";\n", encoding="utf8")
    print(output.groupby(["robots", "fire", "policy"])[
        ["net", "delivered", "trips", "burned", "changed", "recalled"]].mean().to_string())


if __name__ == "__main__":
    generate()
