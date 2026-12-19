"""Run each of five controllers on the same fire, orders and five pedestrians."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments import check_departures_p5ac as trial
from experiments import publish_peer_p5ac as previous
from experiments.publish_crossing_p5ac import build, paired
from experiments.publish_east_return_p5ac import compare
from experiments.publish_slack_p5ac import checked
from experiments.replay_cadence_p5ac import pack
from experiments.controls_p5ac import measure, old, run_p5s, prev, trip_counts

ORDER = ["5O", "5S", "5AB", "5AC.18", "5AC.19"]
FRESH = range(1003000, 1003120)
DOC = previous.DOC


def path(tag):
    return trial.base.OUT / f"p5ac_departure_{tag}.csv"


def replay(seed, candidate=trial, baseline=trial.base):
    case = trial.base.training.make_case(seed)
    scenes = {}
    rows = []
    events = []
    for mode in ("mixed", "pick"):
        if mode == "pick":
            case.incoming = {}
        arms = {}
        for ref in (prev, candidate, old, run_p5s, baseline):
            result = (
                trial.base.evaluate(case, group="fresh")
                if ref is trial.base
                else ref.evaluate(case)
            )
            if ref is old:
                measure(case, result)
            if ref in (old, run_p5s, prev):
                row = trip_counts(result, case.layout.floor.exit)
                row.update(
                    boosts=0,
                    blasts=len(case.fire.blasts),
                    chain=sum(b[1] > 0 for b in case.fire.blasts),
                )
            else:
                row, moves = trial.base.audit(case, result)
                if ref is candidate:
                    events.extend(moves)
            name = row["policy"].split()[0]
            arms[name] = pack(result, handoffs=ref not in (old, run_p5s))
            rows.append(row)
        scenes[mode] = arms
    last = max(
        len(r["pos"]) for arms in scenes.values() for arm in arms.values() for r in arm["robots"]
    )
    stop = min(case.limit + 1, max(last, max((b[0] + 1 for b in case.fire.blasts), default=1)))
    cells = set()
    waves = []
    for t in range(stop):
        on = case.frame(t)
        waves.append(sorted(on - cells))
        cells = on
    scenes.update(
        people=case.people[:stop],
        fire=waves,
        goods=case.goods,
        blasts=[e[:3] for e in case.fire.blasts],
    )
    return seed, scenes, rows, events


def publish():
    known = trial.selected()
    previous.validate(known)
    known.to_csv(path("selected"), index=False)
    print(known.groupby("mixed")[trial.base.MEASURES].sum().to_string(), flush=True)
    export_fresh(trial, FRESH, ORDER, path, replay, "departure")


def export_fresh(experiment, seeds, order, ledger, simulate, prefix):
    if set(seeds) & set(experiment.KNOWN):
        raise ValueError("Repeated warehouse")
    runs = {}
    rows = []
    events = []
    with ProcessPoolExecutor(7) as pool:
        for seed, scene, batch, moves in pool.map(simulate, seeds):
            runs[seed] = scene
            rows.extend(batch)
            events.extend(moves)
            if len(runs) % 30 == 0:
                print(len(runs), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(ledger("fresh"), index=False)
    pd.DataFrame(events).to_csv(ledger("events"), index=False)
    print(d.groupby("policy")[experiment.base.MEASURES].sum().to_string())
    print(
        d[
            (d.policy == experiment.LABEL)
            & d[experiment.base.FAULTS + ["depleted"]].gt(0).any(axis=1)
        ][["seed", "mixed"]]
    )
    a = d[d.policy == experiment.LABEL]
    previous.validate(a)
    checked(a, ledger("events"))
    fresh = compare(d, seeds, order=order, label=experiment.LABEL)
    stats, summary = build({"fresh": fresh}, order, experiment.LABEL)
    summary.to_csv(ledger("comparison"), index=False)
    paired(fresh, order[-1], order[-2]).to_csv(ledger("paired"), index=False)
    floor = experiment.base.training.make_case(seeds[0]).layout.floor
    scene = dict(shelves=sorted(floor.shelves), runs=runs)
    (DOC / f"{prefix}-runs.js").write_text(
        "const cadenceRuns = " + json.dumps(scene, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )
    (DOC / f"{prefix}-data.js").write_text(
        f"const {prefix}Data = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    publish()
