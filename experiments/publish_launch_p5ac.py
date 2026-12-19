"""Use the same five-way ledger and replay checks as 5AC.19."""

from functools import partial
import pandas as pd
from experiments import north_launch_p5ac as trial
from experiments import publish_departures_p5ac as prior

ORDER = ["5O", "5S", "5AB", "5AC.19", "5AC.20"]
FRESH = range(1023000, 1023120)
path = trial.trial.path
DOC = prior.DOC


def replay(seed):
    return prior.replay(seed, trial, trial.trial.previous)


def cohorts():
    """Use the original matched controls, never regenerate a historical test split."""
    root = trial.base.OUT
    refs = pd.concat(
        [
            pd.read_csv(root / f"p5ac_{name}.csv", low_memory=False)
            for name in [
                "tour_release_selected",
                "tour_fresh_selected",
                "peer_fresh",
                "departure_fresh",
            ]
        ],
        ignore_index=True,
    )
    refs = refs[refs.policy.str.split().str[0].isin(ORDER[:3])]
    controls = pd.concat([refs, trial.trial.reference()], ignore_index=True)
    development = pd.read_csv(path("dev"))
    pilot = pd.read_csv(path("pilot"))
    complete = pd.concat([controls, pilot[pilot.policy != trial.LABEL]], ignore_index=True)
    result = {}
    for key, new, seeds in [
        ("bundle", pd.read_csv(path("regression")), trial.first.KNOWN),
        ("warm", development[development.warm], trial.first.DEV),
        ("after", development[~development.warm], trial.first.DEV),
        ("candidate", pd.read_csv(path("candidate")), trial.first.KNOWN),
        ("selected", pd.read_csv(path("selected")), trial.first.KNOWN),
        ("pilot", pilot, trial.PILOT),
        (
            "north",
            pd.concat([complete, pd.read_csv(path("north"))], ignore_index=True),
            trial.KNOWN,
        ),
        (
            "focus",
            pd.concat([complete, pd.read_csv(path("focus"))], ignore_index=True),
            trial.KNOWN,
        ),
        ("fresh", pd.read_csv(path("fresh")), FRESH),
    ]:
        if key not in ("fresh", "pilot", "north", "focus"):
            new = pd.concat([controls[controls.seed.isin(seeds)], new], ignore_index=True)
        table = prior.compare(new, seeds, order=ORDER, label=trial.LABEL)
        if key in ("fresh", "selected", "focus"):
            prior.previous.validate(table[table.policy == trial.LABEL])
        result[key] = table
    return result


# Replay metadata only. Choose a historical revision before constructing the case.

INCIDENTS = {
    894013: trial.first.test.candidate,
    933067: trial.first.test.candidate,
    1013067: trial.first.evaluate,
    1013101: trial.first.evaluate,
    923114: partial(trial.evaluate, broad=True),
}


def incident_case(c, *, before, pilot=False):
    return (before if pilot else trial.evaluate)(c)


def incidents():
    import json
    from experiments.replay_cadence_p5ac import replay as scene

    runs = {}
    for seed, before in INCIDENTS.items():
        _, case = scene(
            seed, algorithm=partial(incident_case, before=before), label=ORDER[-1], pilot=True
        )
        pair = case["pick" if seed == 1013067 else "mixed"]
        if pair["5AC.20-pilot"]["results"]["burned"] != 1 or pair["5AC.20"]["results"]["burned"]:
            raise ValueError(f"Expected before and after for {seed}")
        runs[seed] = case
    floor = trial.base.training.make_case(894013).layout.floor
    payload = dict(shelves=sorted(floor.shelves), runs=runs)
    (DOC / "launch-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(payload, allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


def dashboard():
    import json

    stats, summary = prior.build(cohorts(), ORDER, trial.LABEL)
    summary.to_csv(path("comparison"), index=False)
    (DOC / "launch-data.js").write_text(
        "const launchData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )


def pilot_run(seed):
    return prior.replay(seed, trial.first, trial.trial.previous)


def pilot():
    # An earlier prospective test became part of development after two losses.
    from concurrent.futures import ProcessPoolExecutor

    rows, events = [], []
    with ProcessPoolExecutor(7) as pool:
        for seed, _, batch, moves in pool.map(pilot_run, trial.PILOT):
            rows.extend(batch)
            events.extend(moves)
    pd.DataFrame(rows).to_csv(path("pilot"), index=False)
    pd.DataFrame(events).to_csv(path("pilot_events"), index=False)


def publish():
    known = pd.read_csv(path("focus"))
    prior.previous.validate(known)
    batches = [set(pd.read_csv(path(tag)).seed) for tag in ("training", "validation")]
    batches.extend([set(trial.KNOWN), set(FRESH)])
    if len(set.union(*batches)) != sum(map(len, batches)):
        raise ValueError("Overlapping cohorts")
    prior.export_fresh(trial, FRESH, ORDER, path, replay, "launch")
    dashboard()
    incidents()


if __name__ == "__main__":
    publish()
