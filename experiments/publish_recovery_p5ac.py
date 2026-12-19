"""Compare five policies in both modes using identical fresh warehouse pairs."""

import json
from functools import partial
from experiments.replay_cadence_p5ac import replay as scene
from concurrent.futures import ProcessPoolExecutor
from experiments import approach_recovery_p5ac as trial
import pandas as pd

prior = trial.lock.earlier.first.previous.prior
ORDER = ["5O", "5S", "5AB", "5AC.20", "5AC.21"]
FRESH = range(1063000, 1063240)
path = trial.path
DOC = prior.DOC


def replay(seed):
    return prior.replay(seed, trial, trial.baseline)


def pilot_run(seed):
    return prior.replay(seed, trial.lock.earlier.first, trial.baseline)


def review_run(seed):
    return prior.replay(seed, trial.lock.earlier, trial.baseline)


def stress_run(seed):
    return prior.replay(seed, trial.lock, trial.baseline)


def stress():
    log_run(stress_run, trial.STRESS, "stress")


def review():
    log_run(review_run, trial.lock.REVIEW, "review")


def pilot():
    log_run(pilot_run, trial.lock.earlier.PILOT, "pilot")


def log_run(fn, seeds, tag):
    rows, events = [], []
    with ProcessPoolExecutor(7) as pool:
        for _, _, batch, moves in pool.map(fn, seeds):
            rows.extend(batch)
            events.extend(moves)
    pd.DataFrame(rows).to_csv(path(tag), index=False)
    pd.DataFrame(events).to_csv(path(tag + "_events"), index=False)


def without_screen(seed):
    c = trial.base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        row, _ = trial.base.audit(c, trial.lock.evaluate(c))
        rows.append(row)
    return rows


def ablation():
    # Fixed holdout and checkpoints. Change only the final east-lane screen.
    with ProcessPoolExecutor(7) as pool:
        rows = [row for batch in pool.map(without_screen, FRESH) for row in batch]
    table = pd.DataFrame(rows)
    table.to_csv(path("without"), index=False)
    trial.lock.earlier.first.limited.expanded.report(table)


def cohorts():
    archive = trial.lock.earlier.first.previous
    source = archive.cohorts()
    controls = pd.concat([source["focus"], source["fresh"]], ignore_index=True)
    controls = controls[controls.name.isin(ORDER[:-1])]
    pilot_data = pd.read_csv(path("pilot"))
    plus = pd.concat([controls, pilot_data[pilot_data.policy != trial.LABEL]], ignore_index=True)
    review_data = pd.read_csv(path("review"))
    complete = pd.concat([plus, review_data[review_data.policy != trial.LABEL]], ignore_index=True)
    stress_data = pd.read_csv(path("stress"))
    full = pd.concat([complete, stress_data[stress_data.policy != trial.LABEL]], ignore_index=True)
    data = {}
    for tag in [
        "expanded",
        "limited",
        "selected",
        "pilot",
        "guarded",
        "review",
        "closed",
        "stress",
        "approach",
        "fresh",
    ]:
        seeds = trial.lock.earlier.first.KNOWN
        if tag in ("fresh", "pilot", "review", "stress"):
            seeds = {
                "fresh": FRESH,
                "pilot": trial.lock.earlier.PILOT,
                "review": trial.lock.REVIEW,
                "stress": trial.STRESS,
            }[tag]
            df = pd.read_csv(path(tag))
        else:
            if tag == "guarded":
                seeds = trial.lock.earlier.KNOWN
            if tag == "closed":
                seeds = trial.lock.KNOWN
            if tag == "approach":
                seeds = trial.KNOWN
            df = pd.concat(
                [
                    full
                    if tag == "approach"
                    else complete
                    if tag == "closed"
                    else plus
                    if tag == "guarded"
                    else controls,
                    pd.read_csv(path(tag)),
                ],
                ignore_index=True,
            )
        table = prior.compare(df, seeds, order=ORDER, label=trial.LABEL)
        if tag in ("selected", "guarded", "closed", "approach", "fresh"):
            prior.previous.validate(table[table.policy == trial.LABEL])
        data[tag] = table
    frozen = pd.read_csv(path("fresh"))
    no_screen = pd.concat(
        [frozen[frozen.policy != trial.LABEL], pd.read_csv(path("without"))], ignore_index=True
    )
    data["without"] = prior.compare(no_screen, FRESH, order=ORDER, label=trial.LABEL)
    return data


def dashboard():
    stats, rows = prior.build(cohorts(), ORDER, trial.LABEL)
    rows.to_csv(path("comparison"), index=False)
    (DOC / "recovery-data.js").write_text(
        "const recoveryData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )


# These are paired replays of historical revisions, never policy inputs.
INCIDENTS = {
    1053045: (trial.lock.evaluate, "mixed"),
    1053061: (trial.lock.evaluate, "pick"),
    1053114: (trial.lock.evaluate, "mixed"),
    1053132: (trial.lock.evaluate, "pick"),
    1043143: (trial.lock.earlier.evaluate, "mixed"),
    1043149: (trial.lock.earlier.evaluate, "pick"),
    894028: (trial.lock.earlier.first.limited.expanded.evaluate, "pick"),
    903034: (trial.lock.earlier.first.limited.expanded.evaluate, "mixed"),
    933094: (trial.lock.earlier.first.limited.evaluate, "pick"),
    1033003: (trial.lock.earlier.first.evaluate, "pick"),
}


def pair(c, *, before, pilot=False):
    return (before if pilot else trial.evaluate)(c)


def incidents():
    runs = {}
    for seed, (before, mode) in INCIDENTS.items():
        _, case = scene(seed, algorithm=partial(pair, before=before), label=ORDER[-1], pilot=True)
        view = case[mode]
        if (
            view[ORDER[-1] + "-pilot"]["results"]["burned"] < 1
            or view[ORDER[-1]]["results"]["burned"]
        ):
            raise ValueError("Missing incident")
        case["incidentMode"] = mode
        runs[seed] = case
    floor = trial.base.training.make_case(next(iter(runs))).layout.floor
    payload = dict(shelves=sorted(floor.shelves), runs=runs)
    (DOC / "recovery-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(payload, allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


def publish():
    known = pd.read_csv(path("approach"))
    prior.previous.validate(known)
    if set(known.seed) != set(trial.KNOWN):
        raise ValueError("Incomplete regression")
    for tag in ("training", "validation"):
        if not set(FRESH).isdisjoint(pd.read_csv(trial.lock.earlier.first.previous.path(tag)).seed):
            raise ValueError("Training leak")
    prior.export_fresh(trial, FRESH, ORDER, path, replay, "recovery")
    ablation()
    dashboard()
    incidents()


if __name__ == "__main__":
    publish()
