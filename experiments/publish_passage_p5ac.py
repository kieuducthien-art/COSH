"""5AC.14 audit, paired comparisons and playback data. Keep failures on record."""

import json
import numpy as np
import pandas as pd
from experiments import side_aisle_p5ac as trial
from experiments import passage_p5ac as pilot
from experiments.short_p5ac import KEY, MEASURES, FAULTS
from experiments.publish_slack_p5ac import checked
from experiments.publish_crossing_p5ac import build, paired
from experiments.replay_cadence_p5ac import export, replay

OUT = trial.OUT
DOC = trial.training.ROOT / "docs"
ORDER = ["5O", "5S", "5AB", "5AC.13", "5AC.14"]


def load(group):
    return pd.read_csv(OUT / f"p5ac_passage_{group}.csv")


def controls():
    frames = [pd.read_csv(OUT / "p5ac_boundary_blind.csv")]
    for suffix in ["external", "confirm", "independent", "holdout"]:
        frames.append(pd.read_csv(OUT / f"p5ac_horizon_{suffix}.csv"))
    data = pd.concat(frames, ignore_index=True)
    mask = data.seed.isin(trial.KNOWN) & data.policy.str.split().str[0].isin(ORDER[:3])
    return pd.concat([data[mask], pd.read_csv(OUT / "p5ac_horizon_release.csv")], ignore_index=True)


def compare(data, seeds):
    d = data.copy()
    d["name"] = d.policy.str.split().str[0]
    if (
        set(d.seed) != set(seeds)
        or set(d.name) != set(ORDER)
        or set(d.mixed) != {True, False}
        or len(d) != len(seeds) * 2 * len(ORDER)
        or d.duplicated(KEY + ["name"]).any()
        or d[MEASURES + ["chain", "blasts", "distance"]].isna().any().any()
        or not d.distance.eq(13 + d.seed % 6).all()
        or not d.groupby("seed")[["blasts", "chain", "distance"]].nunique().eq(1).all().all()
    ):
        raise ValueError("Incomplete or unmatched comparisons")
    mask = d.policy == trial.LABEL
    arm = d[mask]
    if (
        len(arm) != len(seeds) * 2
        or arm[FAULTS + ["minimum", "transfers", "fulfilled", "recovered"]].isna().any().any()
        or not arm.departures.eq(arm.returns + arm.unfinished).all()
        or not arm.mana_used.eq(arm.active_ticks + arm.turn_cost + arm.boosts).all()
        or not np.allclose(
            arm.total, arm.delivered + 20 * arm.fills - 0.1 * arm.mana_used - 100 * arm.burned
        )
    ):
        raise ValueError("Incorrect accounting")
    d.loc[mask, "conflicts"] += arm.midpoint_conflicts
    return d


def cohorts():
    history, valid = load("training"), load("validation")
    used = set(history.seed) | set(valid.seed)
    if used.intersection(trial.KNOWN) or (used | set(trial.KNOWN)).intersection(trial.FRESH):
        raise ValueError("Training and test overlap")
    refs = controls()
    tables = {}
    for key, seeds in [
        ("pilot", pilot.DEV),
        ("untrained", pilot.DEV),
        ("known", trial.KNOWN),
        ("repair", trial.KNOWN),
        ("fresh", trial.FRESH),
    ]:
        data = load(key)
        arm = data[data.policy == trial.LABEL]
        if key != "untrained":
            checked(arm, OUT / f"p5ac_passage_{key}_events.csv")
        if key != "fresh":
            data = pd.concat([refs[refs.seed.isin(seeds)], arm], ignore_index=True)
        tables[key] = compare(data, seeds)
    for key, seeds in (("development", pilot.DEV), ("retest", pilot.REVIEW)):
        tables[key] = tables["repair"][tables["repair"].seed.isin(seeds)]
    return tables


def publish():
    tables = cohorts()
    report, table = build(tables, ORDER, trial.LABEL)
    table.to_csv(OUT / "p5ac_passage_summary.csv", index=False)
    paired(tables["fresh"], ORDER[-1], ORDER[-2]).to_csv(
        OUT / "p5ac_passage_intervals.csv", index=False
    )
    (DOC / "passage-data.js").write_text(
        "const passageData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(
        table.query("distance=='all' and mode=='both' and policy=='5AC.14'").to_string(index=False)
    )
    return tables


def incident_case(case, pilot=False):
    return trial.evaluate(case, repair=not pilot)


def incident():
    runs = {}
    before, after = [load(k).set_index(KEY) for k in ("known", "repair")]
    for seed in (892009, 893029, 893064, 894031, 894108):
        _, scene = replay(seed, incident_case, ORDER[-1], pilot=True)
        for mode in ("pick", "mixed"):
            for label, row in scene[mode].items():
                index = (seed, mode == "mixed")
                ledger = before if label.endswith("-pilot") else after
                for field, value in row["results"].items():
                    if abs(ledger.at[index, field] - value) > 1e-6:
                        raise ValueError("Incident cannot be reproduced")
        runs[seed] = scene
    shelves = sorted(trial.training.make_case(892009).layout.floor.shelves)
    (DOC / "passage-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(dict(shelves=shelves, runs=runs), allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    publish()
    export(
        OUT / "p5ac_passage_fresh.csv",
        trial.FRESH,
        trial.LABEL,
        trial.evaluate,
        DOC / "passage-runs.js",
    )
    incident()
