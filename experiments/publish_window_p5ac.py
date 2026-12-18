"""Validate warehouse pairs, energy, transfer outcomes and independent effects for 5AC.7."""

import json
import pandas as pd
from experiments import window_p5ac as trial, publish_crossing_p5ac as previous
from experiments.short_events_p5ac import reconcile
from experiments import short_p5ac as screen

ORDER = ["5O", "5S", "5AB", "5AC.6", "5AC.7"]
WEB = trial.base.group.ROOT / "docs/window-data.js"
TABLE = trial.OUT / "p5ac_window_summary.csv"
INTERVALS = trial.OUT / "p5ac_window_intervals.csv"


def cohorts():
    return matched_cohorts(trial, ORDER, previous.cohorts())


def matched_cohorts(study, order, reference):
    known, guard, fresh = map(set, (study.KNOWN, study.GUARDS, study.FRESH))
    if known & fresh or guard & (known | fresh):
        raise ValueError("Seed cohorts overlap")
    historic = pd.concat(reference.values(), ignore_index=True)
    current = pd.read_csv(study.CHECK)
    if (
        set(current.seed) != known | guard
        or set(current.policy) != {study.LABEL}
        or len(current) != 2 * len(guard | known)
        or current.duplicated(screen.KEY).any()
        or current[screen.FAULTS].isna().any().any()
    ):
        raise ValueError("Missing safety checks")
    screen.check_safety(current)
    matched = pd.concat(
        [historic[historic.name.isin(order[:-1])], current[current.seed.isin(known)]],
        ignore_index=True,
    )
    result = {
        "known": previous.validate(matched, known, order, study.LABEL),
        "fresh": previous.validate(pd.read_csv(study.TEST), fresh, order, study.LABEL),
    }
    independent = result["fresh"]
    new = independent[independent.policy == study.LABEL]
    key = screen.KEY
    checked = reconcile(new.drop(columns="recovered"), pd.read_csv(study.EVENTS))
    pd.testing.assert_series_equal(
        checked.set_index(key).recovered.sort_index(),
        new.set_index(key).recovered.sort_index(),
        check_dtype=False,
    )
    return result


def build(data):
    return previous.build(data, ORDER, trial.LABEL)


def paired(frame):
    return previous.paired(frame, ORDER[-1], ORDER[-2])


if __name__ == "__main__":
    data = cohorts()
    report, table = build(data)
    table.to_csv(TABLE, index=False)
    intervals = paired(data["fresh"])
    intervals.to_csv(INTERVALS, index=False)
    WEB.write_text(
        "const windowData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table[(table.distance == "all") & (table["mode"] == "both")].to_string(index=False))
    print(intervals.to_string(index=False))
