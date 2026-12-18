"""Publish matched estimates and separate the effect of the Double-DQN update."""

import json
import pandas as pd
import numpy as np

from experiments import lane_p5ac as trial, publish_window_p5ac as prior, short_p5ac as screen

ORDER = ["5O", "5S", "5AB", "5AC.7", "5AC.8"]
WEB = trial.training.ROOT / "docs/lane-data.js"
TABLE = trial.OUT / "p5ac_lane_summary.csv"
INTERVALS = trial.OUT / "p5ac_lane_intervals.csv"


def cohorts():
    training = pd.read_csv(trial.training.HISTORY)
    validation = pd.read_csv(trial.training.VALID)
    used = set(trial.KNOWN) | set(trial.GUARDS) | set(trial.FRESH)
    if (
        set(training.seed) & set(validation.seed)
        or used.intersection(training.seed)
        or used.intersection(validation.seed)
    ):
        raise ValueError("Training or validation leak")
    return prior.matched_cohorts(trial, ORDER, prior.cohorts())


def controls(fresh):
    ref = pd.read_csv(trial.ABLATION)
    new = fresh[fresh.policy == trial.LABEL].set_index(screen.KEY).sort_index()
    data = ref.set_index(screen.KEY).sort_index()
    if (
        not data.index.equals(new.index)
        or not data.policy.eq(trial.BEFORE).all()
        or data[screen.MEASURES + screen.FAULTS].isna().any().any()
        or not np.allclose(data.mana_used, data.active_ticks + data.turn_cost + data.boosts)
        or not data[["distance", "chain", "blasts"]]
        .eq(new[["distance", "chain", "blasts"]])
        .all()
        .all()
    ):
        raise ValueError("Missing or misaligned frozen comparison")
    return ref


def build(data):
    report, table = prior.previous.build(data, ORDER, trial.LABEL)
    ref = controls(data["fresh"])
    for gap, part in [("all", ref), *ref.groupby("distance")]:
        for mode, group in [
            ("both", part),
            ("mixed", part[part.mixed]),
            ("pick", part[~part.mixed]),
        ]:
            item = report["fresh"][str(gap)][mode]
            item["before"] = group[list(item["rows"][ORDER[-1]])].sum().to_dict()
    return report, table


def paired(frame):
    base = prior.previous.paired(frame, ORDER[-1], ORDER[-2])
    ref = controls(frame).assign(name=trial.BEFORE)
    extra = prior.previous.paired(pd.concat([frame, ref]), ORDER[-1], trial.BEFORE)
    return pd.concat([base, extra[extra.reference == trial.BEFORE]], ignore_index=True)


if __name__ == "__main__":
    data = cohorts()
    report, table = build(data)
    table.to_csv(TABLE, index=False)
    stats = paired(data["fresh"])
    stats.to_csv(INTERVALS, index=False)
    WEB.write_text(
        "const laneData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n", encoding="utf8"
    )
    print(table[(table.distance == "all") & (table["mode"] == "both")].to_string(index=False))
    print(stats.to_string(index=False))
