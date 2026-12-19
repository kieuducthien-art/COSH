"""Append 5O, 5S and 5AC.16 traces to the matched 5AB and 5AC.17 replay."""

import json
from concurrent.futures import ProcessPoolExecutor

from experiments import select_tour_p5ac as gate
from experiments import tour_p5ac as trial
import pandas as pd
from experiments.controls_p5ac import measure, old, run_p5s, trip_counts
from experiments.replay_cadence_p5ac import pack

DEST = trial.OUT.parent / "docs" / "tour-cost-runs.js"
PREFIX = "const cadenceRuns = "


def compare(seed):
    case = trial.training.make_case(seed)
    data = {}
    for mode in ("mixed", "pick"):
        if mode == "pick":
            case.incoming = {}
        data[mode] = {}
        for ref in (old, run_p5s, trial.previous):
            result = ref.evaluate(case)
            if ref is old:
                measure(case, result)
            if ref in (old, run_p5s):
                result["metrics"] = trip_counts(result, case.layout.floor.exit)
            key = result["metrics"]["policy"].split()[0]
            data[mode][key] = pack(result, handoffs=ref is trial.previous)
    stop = min(
        case.limit + 1,
        max(
            len(r["pos"]) for arms in data.values() for arm in arms.values() for r in arm["robots"]
        ),
    )
    cells = set()
    waves = []
    for t in range(stop):
        on = case.frame(t)
        waves.append(sorted(on - cells))
        cells = on
    return seed, data, waves, case.people[:stop]


def extend():
    d = json.loads(DEST.read_text(encoding="utf8").removeprefix(PREFIX).strip().removesuffix(";"))
    expected = pd.read_csv(trial.OUT / "p5ac_tour_fresh_selected.csv").set_index(
        ["seed", "mixed", "name"]
    )
    with ProcessPoolExecutor(8) as pool:
        for seed, data, waves, people in pool.map(compare, gate.TEST):
            scene = d["runs"][str(seed)]
            for mode, arms in data.items():
                for name, arm in arms.items():
                    ref = expected.loc[seed, mode == "mixed", name]
                    for k, v in arm["results"].items():
                        if abs(ref[k] - v) > 1e-6:
                            raise ValueError((seed, mode, name, k, v, ref[k]))
                scene[mode].update(arms)
            n = min(len(waves), len(scene["fire"]))
            if json.loads(json.dumps([waves[:n], people[:n]])) != [
                scene["fire"][:n],
                scene["people"][:n],
            ]:
                raise ValueError(("Scenario mismatch", seed))
            if n < len(waves):
                scene.update(fire=waves, people=people)
    DEST.write_text(
        PREFIX + json.dumps(d, allow_nan=False, separators=(",", ":")) + ";\n", encoding="utf8"
    )
    print("Matched replays", len(d["runs"]), DEST.stat().st_size)


if __name__ == "__main__":
    extend()
