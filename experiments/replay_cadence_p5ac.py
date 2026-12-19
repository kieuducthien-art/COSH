"""Compact matched 5AB and 5AC.2 traces. Regenerate from the locked test cases."""

import json
from functools import partial
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

from experiments.cadence_p5ac import (
    ROOT,
    FRESH,
    TEST,
    LABEL,
    FEATURES,
    candidate,
    make_case,
    review,
)
from experiments.run_p5ac import prev

REPLAY = ROOT / "docs/cadence-runs.js"


def pack(data, *, handoffs=True):
    robots = []
    for r in data["robots"]:
        last = max(
            (t for t, f in enumerate(r["frames"]) if f[0] is not None or f[1] == "burn"), default=0
        )
        # Keep the first sample back in the dock, even on an empty return.
        stop = last + 2
        robots.append(
            dict(
                pos=[f[0] for f in r["frames"][:stop]],
                energy=r["energy"][:stop],
                events=[event[:2] + [event[3]] for event in r["events"]],
                burns=[t for t, f in enumerate(r["frames"]) if f[1] == "burn"],
            )
        )
    return dict(
        robots=robots,
        boost=[b[:3] for b in data.get("sprints", [])],
        transfers=[
            [e["tick"], e["donor"], e["receiver"], e["end"], e["delivered"], round(e["net"], 2)]
            for e in (review(data)[1] if handoffs else ())
        ],
        results={k: data["metrics"][k] for k in FEATURES},
    )


def replay(seed, algorithm=candidate, label="5AC.2", *, pilot=False):
    c = make_case(seed)
    cases = {}
    for key in ("mixed", "pick"):
        if key == "pick":
            c.incoming = {}
        comparison = (
            {label + "-pilot": pack(algorithm(c, pilot=True))}
            if pilot
            else {"5AB": pack(prev.evaluate(c))}
        )
        cases[key] = {**comparison, label: pack(algorithm(c))}
    stop = max(
        len(r["pos"]) for scene in cases.values() for arm in scene.values() for r in arm["robots"]
    )
    stop = min(c.limit + 1, max(stop, max([b[0] + 1 for b in c.fire.blasts] + [1])))
    cells = set()
    waves = []
    for t in range(stop):
        on = c.frame(t)
        waves.append(sorted(on - cells))
        cells = on
    cases.update(
        people=c.people[:stop], fire=waves, goods=c.goods, blasts=[e[:3] for e in c.fire.blasts]
    )
    return seed, cases


def export(test, seeds, label, algorithm, destination, *, pilot=False):
    job = partial(replay, algorithm=algorithm, label=label.split()[0], pilot=pilot)
    expected = pd.read_csv(test).set_index(["seed", "mixed", "policy"])
    with ProcessPoolExecutor(8) as pool:
        runs = {}
        for seed, scene in pool.map(job, seeds):
            for mixed in (True, False):
                for name, item in scene["mixed" if mixed else "pick"].items():
                    ref = expected.loc[(seed, mixed, name + " Double-DQN")]
                    assert all(abs(ref[k] - v) < 1e-6 for k, v in item["results"].items())
            runs[seed] = scene
    floor = make_case(seeds[0]).layout.floor
    data = dict(shelves=sorted(floor.shelves), runs=runs)
    destination.write_text(
        "const cadenceRuns = " + json.dumps(data, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )
    print(len(runs), destination.stat().st_size)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--crossing", action="store_true")
    parser.add_argument("--incidents", action="store_true")
    args = parser.parse_args()
    if args.incidents:
        from experiments import crossing_p5ac as crossing

        export(
            crossing.PILOT_FILE,
            [750183, 750188],
            crossing.LABEL,
            crossing.evaluate,
            ROOT / "docs/crossing-incidents.js",
            pilot=True,
        )
    elif args.crossing:
        from experiments import crossing_p5ac as crossing

        export(
            crossing.TEST,
            crossing.FRESH,
            crossing.LABEL,
            crossing.evaluate,
            ROOT / "docs/crossing-runs.js",
        )
    else:
        export(TEST, FRESH, LABEL, candidate, REPLAY)
