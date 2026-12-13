"""Compare three charging policies on matched long shifts and publish replay data."""
from concurrent.futures import ProcessPoolExecutor
import json

import pandas as pd

from experiments.train_p5e import HISTORY, ROOT, VALID, evaluate, inputs, shift_case
from experiments.tune_p5e import CALIBRATION, SELECTED, network
from src.planners.rl_dqn.charging import FIXED, LEARN, RULE
from src.simulation.fleet import MANA

RESULTS = ROOT / "results/p5e_charge.csv"
WEB = ROOT / "docs/charge-data.js"
REPEAT = 62000
NAMES = (FIXED, RULE, LEARN)


def suite(job):
    index, zone, seed = job
    hp, env, (cfg, layouts), _ = inputs()
    case = shift_case(layouts[index], cfg, seed, zone, hp["ticks"])
    runs, rows = {}, []
    bias = json.loads(SELECTED.read_text(encoding="utf8"))["bias"]
    for count in env["robot_counts"]:
        group = runs[count] = {}
        for name in NAMES:
            row, team, fleet = evaluate(case, zone, count, name, network(), bias=bias)
            rows.append(row)
            events = team.station.events if name != FIXED else []
            cancelled = {(t, i) for t, i, kind, _ in events if kind == "request"}
            group[name] = dict(metrics=row, limits=team.trace, station=events,
                               reviews=getattr(team, "reviews", []),
                               assignments=[a for a in team.decisions if tuple(a[:2]) not in cancelled],
                               robots=[dict(frames=r.frames, events=r.events, energy=r.energy) for r in fleet])
    waves = [sorted(case.frame(t)-(case.frame(t-1) if t else set())) for t in range(case.limit+1)]
    return rows, dict(seed=seed, fire=zone, items=list(case.items.items()),
                      human=[case.human(t) for t in range(case.limit+1)], waves=waves,
                      stock=[case.when, case.stockout], runs=runs)


def generate():
    hp, env, (_, layouts), _ = inputs()
    train, valid = pd.read_csv(HISTORY), pd.read_csv(VALID)
    assert len(train) == hp["episodes"] and valid.episode.max() == len(train)
    best = int(valid.groupby("episode").net.mean().idxmax())
    jobs = [(i, zone, s+offset) for offset in (0, REPEAT) for i in range(len(layouts))
            for zone in env["fires"] for s in range(env["seeds"])]
    assert set(j[2] for j in jobs).isdisjoint(set(train.seed) | set(valid.seed) |
                                             set(pd.read_csv(CALIBRATION).seed))
    rows, maps = [], []
    for layout in layouts:
        floor = layout.floor
        maps.append(dict(width=floor.grid.cols, height=floor.grid.rows, exit=floor.exit,
                         walls=sorted(floor.grid.obstacles-floor.shelves), shelves=sorted(floor.shelves),
                         openings=sorted(layout.underpasses), cases=[]))
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for (i, zone, seed), (records, case) in zip(jobs, pool.map(suite, jobs), strict=True):
            rows.extend(records)
            if case:
                maps[i]["cases"].append(case)
            if seed % env["seeds"] == env["seeds"]-1:
                print(i, zone, seed, len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS, index=False)
    payload = dict(config={**env, "ticks": hp["ticks"], "repeat": REPEAT}, policies=NAMES, maps=maps,
                   bias=json.loads(SELECTED.read_text(encoding="utf8"))["bias"],
                   mana=MANA, rate=hp["rate"], reserve=hp["reserve"], review=hp["review"],
                   thresholds=hp["door_distances"], selected=best, episodes=len(train))
    WEB.write_text("const chargeData = "+json.dumps(payload, separators=(",", ":"))+";\n", encoding="utf8")
    for name in NAMES:
        sample = df[(df.robots == 3) & (df.policy == name)]
        print(ascii(name), sample.groupby(sample.seed >= REPEAT).net.mean().to_list())


if __name__ == "__main__":
    generate()
