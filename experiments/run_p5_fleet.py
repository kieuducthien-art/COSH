"""Paired multi-trip shifts and a lossless timeline for the fleet dashboard."""
import json
from collections import Counter

import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from experiments.run_p5_suite import controllers
from src.simulation.pedestrians import pedestrians
from src.simulation.fleet import shift_case, simulate

CONFIG = ROOT / "configs/p5_fleet.json"
RESULTS = ROOT / "results/p5_fleet.csv"
WEB = ROOT / "docs/fleet-data.js"


def audit(case, fleet):
    """Check recorded states independently of the reservation algorithm."""
    picked = set()
    for r in fleet:
        assert len(r.frames) == case.limit+1
        cargo = []
        for t, kind, slot, value in r.events:
            if kind == "pick":
                assert slot not in picked and slot in case.items and case.items[slot][1] == value
                position = r.pick_positions[t]
                assert position in case.layout.faces(slot)
                if r.frames[t][1] == "empty":
                    # The last mana paid for the lift. Withdrawal precedes frame capture.
                    assert r.energy[t] == 0 and r.frames[t-1][0] == position
                else:
                    assert r.frames[t][0] == position
                assert slot[:2] not in case.frame(t)
                assert slot != case.stockout or t < case.when
                picked.add(slot)
                cargo.append(value)
                assert len(cargo) <= case.cfg["capacity"]
            elif kind == "drop":
                assert r.frames[t][0] == case.layout.floor.exit and len(cargo) == slot
                assert sum(cargo) == value
                cargo.clear()
    for t in range(case.limit+1):
        positions, edges, claims = set(), set(), set()
        for r in fleet:
            p, mode, _, _, _, slot = r.frames[t]
            prev = r.frames[t-1][0] if t else None
            if slot is not None:
                assert slot not in claims
                claims.add(slot)
            if p is None:
                continue
            assert p not in positions and p not in pedestrians(case, t)
            assert mode == "burn" or p not in case.frame(t)
            positions.add(p)
            if prev is None:
                assert p == r.exit
            else:
                assert (p, prev) not in edges
                boost = getattr(r, "boosts", {}).get(t)
                if boost:
                    mid, end = boost
                    assert mid in r.grid.get_neighbors(prev) and end in r.grid.get_neighbors(mid)
                    assert end == p and mid not in case.frame(t)
                    for k in (t-1,t):
                        assert mid not in pedestrians(case,k) and end not in pedestrians(case,k)
                        assert all(b is r or b.frames[k][0] != end or (k==t-1 and b.frames[k][1]=="drop") for b in fleet)
                    assert all(b is r or b.frames[t][0] != mid for b in fleet)
                    assert all(b is r or b.frames[t-1][0] != mid or
                               getattr(b,"boosts",{}).get(t,(b.frames[t][0],))[0] != prev for b in fleet)
                    assert all(b is r or getattr(b,"boosts",{}).get(t,(None,))[0] not in (mid,end) for b in fleet)
                else:
                    assert p == prev or p in r.grid.get_neighbors(prev)
                assert not any(p == a and prev == b for a, b in zip(
                    pedestrians(case, t-1), pedestrians(case, t)))
                edges.add((prev, p))


def summarize(case, fleet, fire, policy):
    audit(case, fleet)
    modes = Counter(frame[1] for r in fleet for frame in r.frames)
    delivered = sum(r.delivered for r in fleet)
    busy = sum(r.busy for r in fleet)
    return dict(width=case.layout.floor.grid.cols, fire=fire, seed=case.seed, robots=len(fleet),
                policy=policy, trips=sum(r.trips for r in fleet), units=sum(r.units for r in fleet),
                delivered=delivered, burned=modes["burn"], yields=modes["yield"], waits=modes["wait"],
                active_ticks=busy, repeaters=sum(r.trips >= 2 for r in fleet),
                expanded=sum(r.expanded+sum(e["nodes"] for e in r.guard_events) for r in fleet),
                net=round(delivered-100*modes["burn"]-busy*case.cfg["time_cost"], 4))


def generate():
    cfg, layouts = settings()
    params = json.loads(CONFIG.read_text(encoding="utf8"))
    models = controllers()
    rows, maps = [], []
    for layout in layouts:
        grid = layout.floor.grid
        scenarios = []
        maps.append(dict(width=grid.cols, height=grid.rows, shelves=sorted(layout.floor.shelves),
                         walls=sorted(grid.obstacles-layout.floor.shelves), exit=layout.floor.exit,
                         openings=sorted(layout.underpasses), cases=scenarios))
        for fire in params["fires"]:
            for seed in range(params["seeds"]):
                case = shift_case(layout, cfg, seed, fire, params["ticks"])
                waves = [sorted(case.frame(t)-(case.frame(t-1) if t else set()))
                         for t in range(case.limit+1)]
                runs = {}
                scenarios.append(dict(fire=fire, seed=seed, waves=waves,
                                      human=[case.human(t) for t in range(case.limit+1)],
                                      stock=[case.when, case.stockout], items=list(case.items.items()),
                                      runs=runs))
                for count in params["robot_counts"]:
                    runs[count] = {}
                    for policy, model in models.items():
                        try:
                            fleet = simulate(case, policy, model, count)
                            row = summarize(case, fleet, fire, policy)
                        except Exception:
                            print("Failed:", grid.cols, fire, seed, count, policy, flush=True)
                            raise
                        rows.append(row)
                        runs[count][policy] = dict(metrics=row, robots=[
                            dict(frames=r.frames, events=r.events) for r in fleet])
                print(grid.cols, fire, seed, len(rows), flush=True)
    output = pd.DataFrame(rows)
    output.to_csv(RESULTS, index=False)
    payload = json.dumps(dict(config=params, maps=maps, policies=list(models)), separators=(",", ":"))
    WEB.write_text("const fleetData = "+payload+";\n", encoding="utf8")


if __name__ == "__main__":
    generate()
