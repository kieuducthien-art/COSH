"""Independent 5AC.9 comparison and the paired, archived incident at 810136."""

import json
import pandas as pd
from experiments import boundary_p5ac as trial, publish_lane_p5ac as lane
from experiments import publish_window_p5ac as window, short_p5ac as screen

ORDER = ["5O", "5S", "5AB", "5AC.8", "5AC.9"]
WEB = trial.lane.training.ROOT / "docs/boundary-data.js"
TABLE = trial.OUT / "p5ac_boundary_summary.csv"
INTERVALS = trial.OUT / "p5ac_boundary_intervals.csv"


def archive(path, replay, ledger=None):
    """Check the first run without erasing failures that motivated a repair."""
    raw = pd.read_csv(path)
    raw["name"] = raw.policy.str.split().str[0]
    keys = [*screen.KEY, "name"]
    ref = replay.set_index(keys).sort_index()
    actual = raw.set_index(keys).sort_index()
    if not ref.index.equals(actual.index) or actual.index.has_duplicates:
        raise ValueError("Unpaired archive")
    pd.testing.assert_frame_equal(
        actual[["blasts", "distance", "chain"]],
        ref[["blasts", "distance", "chain"]],
        check_dtype=False,
    )
    controls = actual.index.get_level_values("name") != ORDER[-1]
    pd.testing.assert_frame_equal(
        actual.loc[controls, screen.MEASURES], ref.loc[controls, screen.MEASURES], check_dtype=False
    )
    if ledger is not None:
        audit_transfers(raw, ledger)
    return raw


def audit_transfers(data, path):
    current = data[data.policy == trial.LABEL]
    checked = window.reconcile(current.drop(columns="recovered"), pd.read_csv(path))
    pd.testing.assert_series_equal(
        checked.set_index(screen.KEY).recovered.sort_index(),
        current.set_index(screen.KEY).recovered.sort_index(),
        check_dtype=False,
    )


def cohorts():
    frames = lane.cohorts()
    pilot = pd.read_csv(trial.PILOT_FILE)
    pilot["name"] = pilot.policy.str.split().str[0]
    if (
        set(pilot.seed) != set(trial.PILOT)
        or set(pilot.name) != set(ORDER)
        or len(pilot) != 2 * len(ORDER) * len(trial.PILOT)
        or pilot.duplicated([*screen.KEY, "name"]).any()
    ):
        raise ValueError("Incomplete pilot comparison")
    # These incidents led to a new rule. Include all four original controls,
    # then use the re-run candidate, never the failed pilot, for the paired totals.
    frames["pilot"] = pilot[pilot.name != ORDER[-1]]
    checked = window.matched_cohorts(trial, ORDER, frames)
    checked["repair"] = checked.pop("fresh")
    checked["retest"] = window.previous.validate(
        pd.read_csv(trial.RETEST), trial.EXTERNAL, ORDER, trial.LABEL
    )
    audit_transfers(checked["retest"], trial.RETEST_EVENTS)
    checked["fresh"] = archive(trial.ARCHIVE, checked["retest"], trial.ARCHIVE_EVENTS)
    archive(trial.BLIND, checked["repair"])
    flags = pd.concat(
        [pd.read_csv(trial.CHECK), pd.read_csv(trial.TEST), pd.read_csv(trial.RETEST)]
    )
    flags = flags[flags.policy == trial.LABEL]
    if (
        flags.boundary.isna().any()
        or not flags.groupby("seed").boundary.nunique().eq(1).all()
        or not flags.minimum.gt(0).all()
        or not flags.departures.eq(flags.returns).all()
        or not flags.fulfilled.le(flags.transfers).all()
        or not flags.recovered.le(flags.delivered).all()
    ):
        raise ValueError("Invalid boundary policy, trip, energy or handoff ledger")
    used = set(trial.KNOWN) | set(trial.GUARDS) | set(trial.FRESH)
    if used.intersection(trial.EXTERNAL):
        raise ValueError("External sample reused")
    used.update(trial.EXTERNAL)
    for source in (trial.lane.training.HISTORY, trial.lane.training.VALID):
        if used.intersection(pd.read_csv(source).seed):
            raise ValueError("Overlap with training or validation")
    return checked


def build(data):
    combined = pd.concat([data[key] for key in ("known", "repair", "retest")], ignore_index=True)
    if combined.duplicated([*screen.KEY, "name"]).any():
        raise ValueError("Repeated run in combined comparison")
    data = {**data, "combined": combined}
    report, table = window.previous.build(data, ORDER, trial.LABEL)
    blind = pd.read_csv(trial.BLIND)
    for key, frame in data.items():
        current = frame[frame.policy == trial.LABEL]
        for gap, part in [("all", current), *current.groupby("distance")]:
            target = report[key][str(gap)]
            target["edge"] = int(part[part.boundary.eq(True)].seed.nunique())
            target["warehouses"] = int(part.seed.nunique())
            if key == "retest":
                target["seeds"] = sorted(map(int, part.seed.unique()))
            if key in ("repair", "retest"):
                raw = blind if key == "repair" else data["fresh"]
                old = raw[(raw.policy == trial.LABEL) & raw.seed.isin(part.seed)]
                for mode, group in (
                    ("both", old),
                    ("pick", old[~old.mixed]),
                    ("mixed", old[old.mixed]),
                ):
                    target[mode]["blind"] = (
                        group[["burned", "delivered", "fills", "empty_returns", "mana_used"]]
                        .sum()
                        .to_dict()
                    )
    return report, table


def paired(frame):
    return window.previous.paired(frame, ORDER[-1], ORDER[-2])


if __name__ == "__main__":
    data = cohorts()
    report, table = build(data)
    table.to_csv(TABLE, index=False)
    stats = paired(data["fresh"])
    stats.to_csv(INTERVALS, index=False)
    WEB.write_text(
        "const boundaryData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table[(table.distance == "all") & (table["mode"] == "both")].to_string(index=False))
    print(stats.to_string(index=False))
