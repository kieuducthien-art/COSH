"""Compare 5AC.6 against aligned controls, clustering both modes by warehouse seed."""

import json
import numpy as np
import pandas as pd

from experiments import crossing_p5ac as trial
from experiments import short_p5ac as screen
from experiments.publish_cadence_p5ac import summary
from experiments.publish_short_p5ac import combined
from experiments.short_events_p5ac import reconcile

ORDER = ["5O", "5S", "5AB", "5AC.5", "5AC.6"]
WEB = trial.group.ROOT / "docs/crossing-data.js"
TABLE = trial.OUT / "p5ac_crossing_summary.csv"
INTERVALS = trial.OUT / "p5ac_crossing_intervals.csv"


def validate(data, seeds, order=ORDER, label=trial.LABEL):
    frame = data.copy()
    frame["name"] = frame.policy.str.split().str[0]
    if (
        set(frame.seed) != set(seeds)
        or set(frame["name"]) != set(order)
        or set(frame.mixed) != {True, False}
        or frame.duplicated([*screen.KEY, "name"]).any()
        or len(frame) != len(seeds) * len(order) * 2
    ):
        raise ValueError("Incomplete matched experiment")
    if (
        frame[screen.MEASURES + ["distance", "chain", "blasts"]].isna().any().any()
        or not frame.distance.between(13, 18).all()
        or not frame.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    ):
        raise ValueError("Different fire conditions or missing metrics")
    mask = frame.policy == label
    current = frame[mask]
    if (
        len(current) != 2 * len(seeds)
        or current[screen.FAULTS + ["recovered", "transfers", "fulfilled", "minimum", "exposed"]]
        .isna()
        .any()
        .any()
    ):
        raise ValueError("Missing audit")
    screen.check_safety(current)
    if not np.allclose(
        current.mana_used, current.active_ticks + current.turn_cost + current.boosts
    ):
        raise ValueError("Energy ledger mismatch")
    if not np.allclose(
        current.total, current.delivered + 20 * current.fills - 0.1 * current.mana_used
    ):
        raise ValueError("Score ledger mismatch")
    if not current.groupby("seed").exposed.nunique().eq(1).all():
        raise ValueError("Hazard classification differs by mode")
    frame.loc[mask, "conflicts"] += current.midpoint_conflicts
    return frame


def cohorts():
    if set((*trial.KNOWN, *trial.PILOT, *trial.VALIDATION)).intersection(trial.FRESH):
        raise ValueError("Evaluation overlap")
    historic = combined()
    baseline = historic[historic.name.isin(ORDER[:-1])]
    known = validate(
        pd.concat([baseline, pd.read_csv(trial.CHECK)], ignore_index=True), trial.KNOWN
    )
    fresh = validate(pd.read_csv(trial.TEST), trial.FRESH)
    current = fresh[fresh.policy == trial.LABEL]
    checked = reconcile(current.drop(columns="recovered"), pd.read_csv(trial.EVENTS))
    pd.testing.assert_series_equal(
        checked.set_index(screen.KEY).recovered.sort_index(),
        current.set_index(screen.KEY).recovered.sort_index(),
        check_dtype=False,
    )
    return {"fresh": fresh, "known": known}


def paired(frame, candidate="5AC.6", previous="5AC.5"):
    # Sample whole scenes. Preserve correlations between modes and methods.
    data = frame.groupby(["seed", "name"])[screen.MEASURES].sum()
    new = data.xs(candidate, level="name")
    rng = np.random.default_rng(564)
    indices = rng.integers(0, len(new), (5000, len(new)))
    rows = []
    for key, reference in (
        ("delivered", "5O"),
        ("fills", "5S"),
        ("empty_returns", "5AB"),
        ("mana_used", "5AB"),
        ("total", "5AB"),
        ("delivered", previous),
        ("fills", previous),
    ):
        delta = new[key] - data.xs(reference, level="name")[key]
        bounds = np.quantile(delta.to_numpy()[indices].mean(axis=1), [0.025, 0.975])
        rows.append(
            dict(
                metric=key,
                reference=reference,
                n=len(delta),
                mean=delta.mean(),
                lower=bounds[0],
                upper=bounds[1],
                higher=int((delta > 0).sum()),
                equal=int((delta == 0).sum()),
                lower_count=int((delta < 0).sum()),
            )
        )
    return pd.DataFrame(rows).round(4)


def build(data, order=ORDER, label=trial.LABEL):
    report = {}
    totals = []
    for key, frame in data.items():
        report[key] = {}
        for gap, part in [("all", frame), *frame.groupby("distance")]:
            result = summary(part, label, order)
            if key == "fresh":
                result["seeds"] = sorted(map(int, part.seed.unique()))
            report[key][str(gap)] = result
            for mode in ("both", "pick", "mixed"):
                record = result[mode]
                for name, row in record["rows"].items():
                    totals.append(
                        dict(
                            cohort=key,
                            distance=str(gap),
                            mode=mode,
                            n=record["n"],
                            policy=name,
                            **row,
                        )
                    )
    return report, pd.DataFrame(totals).round(4)


if __name__ == "__main__":
    data = cohorts()
    report, table = build(data)
    table.to_csv(TABLE, index=False)
    intervals = paired(data["fresh"])
    intervals.to_csv(INTERVALS, index=False)
    WEB.write_text(
        "const crossingData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table[(table.distance == "all") & (table["mode"] == "both")].to_string(index=False))
    print(intervals.to_string(index=False))
