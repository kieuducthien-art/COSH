"""Verify paired comparisons, costs and transfer ledgers for 5AC.16."""

import json

import numpy as np
import pandas as pd

from experiments import east_return_p5ac as trial
from experiments import publish_return_window_p5ac as previous
from experiments.publish_crossing_p5ac import build, paired
from experiments.publish_slack_p5ac import checked
from experiments.replay_cadence_p5ac import export, replay
from experiments.short_p5ac import FAULTS, KEY, MEASURES

DOC = previous.DOC
OUT = trial.OUT
ORDER = ["5O", "5S", "5AB", "5AC.15", "5AC.16"]


def file(tag):
    return OUT / f"p5ac_east_{tag}.csv"


def load(tag):
    return pd.read_csv(file(tag))


def compare(data, seeds, *, order=ORDER, label=trial.LABEL):
    d = data.copy()
    d["name"] = d.policy.str.split().str[0]
    if (
        len(d) != len(seeds) * 2 * len(order)
        or set(d.seed) != set(seeds)
        or set(d.name) != set(order)
        or set(d.mixed) != {True, False}
        or not d.robots.eq(3).all()
        or not d.width.eq(120).all()
        or not d.fire.eq("near").all()
        or not d.loc[~d.mixed, "fills"].eq(0).all()
        or d.duplicated(KEY + ["name"]).any()
        or d[MEASURES + ["distance", "blasts", "chain"]].isna().any().any()
        or not d.distance.eq(13 + d.seed % 6).all()
        or not d.groupby("seed")[["blasts", "chain", "distance"]].nunique().eq(1).all().all()
    ):
        raise ValueError("Unpaired scenarios or missing metrics")
    mask = d.policy == label
    a = d[mask]
    if (
        len(a) != 2 * len(seeds)
        or a[FAULTS + ["transfers", "fulfilled", "recovered", "minimum"]].isna().any().any()
        or not a.departures.eq(a.returns + a.unfinished).all()
        or not a.minimum.between(0, 200).all()
        or not a.fulfilled.between(0, a.transfers).all()
        or not a.recovered.between(0, a.delivered).all()
        or not a.empty_returns.between(0, a.returns).all()
        or not a.mana_used.eq(a.active_ticks + a.turn_cost + a.boosts).all()
        or not np.allclose(a.total, a.delivered + 20 * a.fills - 0.1 * a.mana_used - 100 * a.burned)
    ):
        raise ValueError(f"Inconsistent {label} energy or trip ledger")
    d.loc[mask, "conflicts"] += a.midpoint_conflicts
    return d


def cohorts():
    train, valid = previous.load("training"), previous.load("validation")
    used = [
        set(z)
        for z in (
            train.seed,
            valid.seed,
            trial.KNOWN,
            trial.FIRST,
            trial.SECOND,
            trial.THIRD,
            trial.FOURTH,
            trial.FRESH,
        )
    ]
    if sum(map(len, used)) != len(set.union(*used)):
        raise ValueError("Training and test overlap")
    older = previous.previous
    refs = pd.concat(
        [
            older.controls(),
            older.load("fresh"),
            previous.load("release"),
            load("first"),
            load("second"),
            load("third"),
            load("fourth"),
            previous.load("fresh"),
        ],
        ignore_index=True,
    )
    refs = refs[refs.policy.str.split().str[0].isin(ORDER[:-1])]
    tables = {}
    for tag in trial.GROUPS:
        seeds = trial.GROUPS[tag]
        data = load(tag)
        checked(data[data.policy == trial.LABEL], file(tag + "_events"))
        if tag not in ("first", "second", "third", "parallel", "fourth", "fresh"):
            data = pd.concat([refs[refs.seed.isin(seeds)], data], ignore_index=True)
        tables[tag] = compare(data, seeds)
    # Only compare the original 960 warehouses when measuring the repair.
    tables["matched"] = tables["release"][tables["release"].seed.isin(trial.KNOWN)]
    return tables


def publish():
    tables = cohorts()
    stats, summary = build(tables, ORDER, trial.LABEL)
    summary.to_csv(file("comparison"), index=False)
    paired(tables["fresh"], ORDER[-1], ORDER[-2]).to_csv(file("paired"), index=False)
    (DOC / "east-return-data.js").write_text(
        "const eastReturnData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(summary.query("distance=='all' and mode=='both'").to_string(index=False), flush=True)


def incident_case(case, pilot=False):
    return trial.evaluate(case, original=pilot)


def incident():
    seed = 923022
    _, scene = replay(seed, incident_case, ORDER[-1], pilot=True)
    for label, tag in [(ORDER[-1] + "-pilot", "first"), (ORDER[-1], "release")]:
        rows = load(tag)
        rows = rows[rows.policy == trial.LABEL].set_index(KEY)
        for mode in ("mixed", "pick"):
            ref = rows.loc[seed, mode == "mixed"]
            if any(abs(ref[k] - v) > 1e-6 for k, v in scene[mode][label]["results"].items()):
                raise ValueError("Incident replay mismatch")
    shelves = sorted(trial.training.make_case(seed).layout.floor.shelves)
    (DOC / "east-return-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(
            dict(shelves=shelves, runs={seed: scene}), allow_nan=False, separators=(",", ":")
        )
        + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    incident()
    publish()
    export(file("fresh"), trial.FRESH, trial.LABEL, trial.evaluate, DOC / "east-return-runs.js")
