"""Match the 5AC.22 fleet against four frozen controllers. Keep development separate."""

import json

import pandas as pd

from experiments import blast_clearance_p5ac as amended

trial = amended.trial

prior = trial.previous.prev.trial.prior
shared = prior.prior
ORDER = ["5O", "5S", "5AB", "5AC.21", "5AC.22"]
# The replay API uses the "fresh" key for seed selection. This is a
# paired *retest* on BLIND, never a second independent sample.
FRESH = amended.BLIND
DOC = prior.DOC
path = trial.path


def replay(seed):
    return shared.replay(seed, amended, trial.baseline)


def check_seeds():
    cfg = trial.previous.prev.trial.fit.settings()
    training = range(cfg["train_start"], cfg["train_start"] + cfg["episodes"])
    sets = [set(group) for group in (training, trial.VALID, trial.KNOWN, FRESH)]
    if sum(map(len, sets)) != len(set.union(*sets)):
        raise ValueError("Repeated warehouse")
    if len(trial.KNOWN) != len(set(trial.KNOWN)):
        raise ValueError("Repeated development warehouse")


def cohorts():
    check_seeds()
    historic = prior.cohorts()
    earlier = pd.concat([historic["approach"], historic["fresh"]], ignore_index=True)
    controls = earlier[earlier.name.isin(ORDER[:-1])]
    pilot = pd.read_csv(path("pilot"))
    controls = pd.concat([controls, pilot[pilot.policy != trial.LABEL]], ignore_index=True)
    review = pd.read_csv(path("review"))
    controls = pd.concat([controls, review[review.policy != trial.LABEL]], ignore_index=True)
    delay = pd.read_csv(path("delay"))
    controls = pd.concat([controls, delay[delay.policy != trial.LABEL]], ignore_index=True)
    current = pd.read_csv(path("retest"))
    current = current[~current.seed.isin(FRESH)]
    before = current[current.seed.isin(trial.KNOWN)]
    if (
        set(current.seed) != set((*trial.VALID, *trial.KNOWN))
        or current.duplicated(["seed", "mixed"]).any()
        or len(current) != 2 * (len(trial.VALID) + len(trial.KNOWN))
    ):
        raise ValueError("Incomplete development pairs")
    shared.previous.validate(current)
    groups = {
        "pilot": (pilot, trial.PILOT),
        "review": (review, trial.REVIEW),
        "delay": (delay, trial.DELAY),
        "known": (pd.concat([controls, before], ignore_index=True), trial.KNOWN),
        "blind": (pd.read_csv(path("blind")), FRESH),
        "fresh": (pd.read_csv(path("fresh")), FRESH),
    }
    out = {}
    for tag, (data, seeds) in groups.items():
        frame = shared.compare(data, seeds, order=ORDER, label=trial.LABEL)
        if tag in ("known", "fresh"):
            shared.previous.validate(frame[frame.policy == trial.LABEL])
        out[tag] = frame
    return out


def dashboard():
    data = cohorts()
    stats, summary = shared.build(data, ORDER, trial.LABEL)
    shared.paired(data["blind"], ORDER[-1], ORDER[-2]).to_csv(path("blind_paired"), index=False)
    summary.to_csv(path("comparison"), index=False)
    (DOC / "clearance-data.js").write_text(
        "const clearanceData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )


def trial_run(seed):
    return shared.replay(seed, trial.previous.prev.trial, trial.baseline)


def review_run(seed):
    return shared.replay(seed, trial.previous.prev, trial.baseline)


def delay_run(seed):
    return shared.replay(seed, trial.previous, trial.baseline)


def blind_run(seed):
    return shared.replay(seed, trial, trial.baseline)


def pilot(tag="pilot"):
    from concurrent.futures import ProcessPoolExecutor

    rows, events = [], []
    with ProcessPoolExecutor(7) as pool:
        for _, _, batch, moves in pool.map(
            {"blind": blind_run, "pilot": trial_run, "review": review_run, "delay": delay_run}[tag],
            {"blind": FRESH, "pilot": trial.PILOT, "review": trial.REVIEW, "delay": trial.DELAY}[
                tag
            ],
        ):
            rows.extend(batch)
            events.extend(moves)
    pd.DataFrame(rows).to_csv(path(tag), index=False)
    pd.DataFrame(events).to_csv(path(tag + "_events"), index=False)


def retest():
    check_seeds()
    shared.export_fresh(amended, FRESH, ORDER, path, replay, "clearance")


def demo(c, pilot=False):
    return trial.baseline.evaluate(c) if pilot else amended.evaluate(c)


def incident():
    seed, scene = prior.scene(1072059, algorithm=demo, label=ORDER[-1], pilot=True)
    scene["incidentMode"] = "mixed"
    other, second = prior.scene(1073028, algorithm=demo, label=ORDER[-1], pilot=True)
    second["incidentMode"] = "mixed"
    last, third = prior.scene(1083063, algorithm=demo, label=ORDER[-1], pilot=True)
    third["incidentMode"] = "pick"
    slow, fourth = prior.scene(1093041, algorithm=demo, label=ORDER[-1], pilot=True)
    fourth["incidentMode"] = "mixed"
    south, fifth = prior.scene(1103023, algorithm=demo, label=ORDER[-1], pilot=True)
    fifth["incidentMode"] = "mixed"
    flash, sixth = prior.scene(1103213, algorithm=demo, label=ORDER[-1], pilot=True)
    sixth["incidentMode"] = "mixed"
    floor = trial.base.training.make_case(seed).layout.floor
    payload = dict(
        shelves=sorted(floor.shelves),
        runs={seed: scene, other: second, last: third, slow: fourth, south: fifth, flash: sixth},
    )
    (DOC / "clearance-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(payload, allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    retest()
    dashboard()
    incident()
