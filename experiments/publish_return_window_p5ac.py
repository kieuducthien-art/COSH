"""Verify paired comparisons, costs and transfer ledgers for 5AC.15."""

import json

import numpy as np
import pandas as pd

from experiments import publish_passage_p5ac as previous
from experiments import return_window_p5ac as trial
from experiments.publish_crossing_p5ac import build, paired
from experiments.publish_slack_p5ac import checked
from experiments.replay_cadence_p5ac import export
from experiments.short_p5ac import FAULTS, KEY, MEASURES

DOC = previous.DOC
OUT = trial.OUT
ORDER = ["5O", "5S", "5AB", "5AC.14", "5AC.15"]


def file(tag):
    return OUT / f"p5ac_window_{tag}.csv"


def load(tag):
    return pd.read_csv(file(tag))


def compare(data, seeds):
    d = data.copy()
    d["name"] = d.policy.str.split().str[0]
    if (
        len(d) != len(seeds) * 2 * len(ORDER)
        or set(d.seed) != set(seeds)
        or set(d.name) != set(ORDER)
        or set(d.mixed) != {True, False}
        or d.duplicated(KEY + ["name"]).any()
        or d[MEASURES + ["distance", "blasts", "chain"]].isna().any().any()
        or not d.distance.eq(13 + d.seed % 6).all()
        or not d.groupby("seed")[["blasts", "chain", "distance"]].nunique().eq(1).all().all()
    ):
        raise ValueError("Unpaired scenarios or missing metrics")
    mask = d.policy == trial.LABEL
    a = d[mask]
    if (
        len(a) != 2 * len(seeds)
        or a[FAULTS + ["transfers", "fulfilled", "recovered", "minimum"]].isna().any().any()
        or not a.departures.eq(a.returns + a.unfinished).all()
        or not a.mana_used.eq(a.active_ticks + a.turn_cost + a.boosts).all()
        or not np.allclose(a.total, a.delivered + 20 * a.fills - 0.1 * a.mana_used - 100 * a.burned)
    ):
        raise ValueError("Inconsistent 5AC.15 energy or trip ledger")
    d.loc[mask, "conflicts"] += a.midpoint_conflicts
    return d


def cohorts():
    train, valid = load("training"), load("validation")
    used = [set(z) for z in (train.seed, valid.seed, trial.KNOWN, trial.FRESH)]
    if sum(map(len, used)) != len(set.union(*used)):
        raise ValueError("Training and test overlap")
    retest = load("validation_retest")
    if (
        set(retest.seed) != used[1]
        or len(retest) != 2 * len(used[1])
        or retest.duplicated(KEY).any()
    ):
        raise ValueError("Missing validation replay")
    checked(retest, file("validation_retest_events"))
    refs = pd.concat(
        [previous.controls(), previous.load("repair"), previous.load("fresh")], ignore_index=True
    )
    refs = refs[refs.policy.str.split().str[0].isin(ORDER[:-1])]
    tables = {}
    for tag in ("before", "known", "release", "fresh"):
        seeds = trial.GROUPS[tag]
        data = load(tag)
        checked(data[data.policy == trial.LABEL], file(tag + "_events"))
        if tag != "fresh":
            data = pd.concat([refs[refs.seed.isin(seeds)], data], ignore_index=True)
        tables[tag] = compare(data, seeds)
    tables["after"] = tables["known"][tables["known"].seed.isin(trial.GROUPS["before"])]
    return tables


def publish():
    tables = cohorts()
    stats, summary = build(tables, ORDER, trial.LABEL)
    summary.to_csv(file("comparison"), index=False)
    paired(tables["fresh"], ORDER[-1], ORDER[-2]).to_csv(file("paired"), index=False)
    (DOC / "return-window-data.js").write_text(
        "const returnWindowData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(summary.query("distance=='all' and mode=='both'").to_string(index=False), flush=True)


if __name__ == "__main__":
    publish()
    export(file("fresh"), trial.FRESH, trial.LABEL, trial.evaluate, DOC / "return-window-runs.js")
