"""Pair the two escape runs with their four historical controls without reusing any warehouses."""

import json
from experiments import external_escape_p5ac as external
import pandas as pd
from experiments import escape_p5ac as trial, publish_boundary_p5ac as boundary
from experiments import publish_crossing_p5ac as checks, short_p5ac as screen
from experiments.short_events_p5ac import reconcile

ORDER = ["5O", "5S", "5AB", "5AC.9", "5AC.10"]
OUT = trial.prior.OUT
DOC = trial.training.ROOT / "docs"
SUMMARY = OUT / "p5ac_escape_summary.csv"
INTERVALS = OUT / "p5ac_escape_intervals.csv"
PILOT = OUT / "p5ac_escape_pilot.csv"


def check_rows(path, ledger):
    df = pd.read_csv(path)
    ids = set(trial.MATCHED) | set(trial.GUARDS)
    if (
        set(df.seed) != ids
        or set(df.policy) != {trial.LABEL}
        or len(df) != 2 * len(ids)
        or df.duplicated(screen.KEY).any()
        or set(df.mixed) != {True, False}
        or df[screen.MEASURES + screen.FAULTS].isna().any().any()
    ):
        raise ValueError("Incomplete escape run")
    verified = reconcile(df.drop(columns="recovered"), pd.read_csv(ledger))
    pd.testing.assert_series_equal(
        verified.set_index(screen.KEY).recovered.sort_index(),
        df.set_index(screen.KEY).recovered.sort_index(),
        check_dtype=False,
    )
    return df


def cohorts():
    archive = boundary.cohorts()
    last = pd.concat([archive[k] for k in ("known", "repair", "retest")], ignore_index=True)
    base = last[last.name.isin(ORDER[:-1])]
    final = check_rows(trial.CHECK, trial.EVENTS)
    pilot = check_rows(PILOT, OUT / "p5ac_escape_pilot_events.csv")
    if set(trial.MATCHED) & set(trial.GUARDS) or any(
        set(final.seed) & set(pd.read_csv(f).seed)
        for f in (trial.training.HISTORY, trial.training.VALID)
    ):
        raise ValueError("Training, guard or validation overlap")
    screen.check_safety(final)
    if (
        not final.minimum.gt(0).all()
        or not final.departures.eq(final.returns).all()
        or final.fallback.isna().any()
    ):
        raise ValueError("Check return and energy ledger")

    def ordered(df):
        return df.set_index(screen.KEY).sort_index()

    env = ["blasts", "chain", "distance"]
    pd.testing.assert_frame_equal(ordered(pilot)[env], ordered(final)[env])
    pair = final[final.seed.isin(trial.MATCHED)]
    combined = checks.validate(
        pd.concat([base, pair], ignore_index=True), trial.MATCHED, ORDER, trial.LABEL
    )
    held = ordered(pair[pair.fallback])
    pd.testing.assert_frame_equal(
        held[screen.MEASURES],
        ordered(base[base.name == "5AC.9"]).loc[held.index, screen.MEASURES],
        check_dtype=False,
        check_exact=False,
    )
    new = pd.read_csv(external.RETEST)
    if set(external.SEEDS).intersection(final.seed) or any(
        set(external.SEEDS).intersection(pd.read_csv(f).seed)
        for f in (trial.training.HISTORY, trial.training.VALID)
    ):
        raise ValueError("Reused external warehouse")
    candidate = new[new.policy == trial.LABEL]
    audited = reconcile(candidate.drop(columns="recovered"), pd.read_csv(external.REVIEW_EVENTS))
    pd.testing.assert_series_equal(
        ordered(audited).recovered, ordered(candidate).recovered, check_dtype=False
    )
    fresh = checks.validate(new, external.SEEDS, ORDER, trial.LABEL)
    blind = pd.read_csv(external.TEST)
    blind["name"] = blind.policy.str.split().str[0]
    keys = [*screen.KEY, "name"]
    before = blind.set_index(keys).sort_index()
    after = fresh.set_index(keys).sort_index()
    pd.testing.assert_frame_equal(before[env], after[env], check_dtype=False)
    controls = before.index.get_level_values("name") != ORDER[-1]
    pd.testing.assert_frame_equal(
        before.loc[controls, screen.MEASURES],
        after.loc[controls, screen.MEASURES],
        check_dtype=False,
    )
    first = blind[blind.policy == trial.LABEL]
    audited = reconcile(first.drop(columns="recovered"), pd.read_csv(external.LEDGER))
    pd.testing.assert_series_equal(
        ordered(audited).recovered, ordered(first).recovered, check_dtype=False
    )
    raw = pilot[pilot.seed.isin(trial.MATCHED)].assign(name=ORDER[-1])
    return {
        "all": pd.concat([combined, fresh], ignore_index=True),
        "combined": combined,
        "retest": fresh,
        "fresh": blind,
        "pilot": pd.concat([base, raw], ignore_index=True),
    }


def build(data):
    report, table = checks.build(data, ORDER, trial.LABEL)
    for key, frame in data.items():
        current = frame[frame.policy == trial.LABEL]
        for gap, part in [("all", current), *current.groupby("distance")]:
            target = report[key][str(gap)]
            if key == "retest":
                target["seeds"] = sorted(map(int, part.seed.unique()))
            for mode, group in (
                ("both", part),
                ("pick", part[~part.mixed]),
                ("mixed", part[part.mixed]),
            ):
                target[mode]["fallback"] = (
                    int(group.fallback.eq(True).sum()) if key != "pilot" else 0
                )
    return report, table


def publish():
    data = cohorts()
    report, table = build(data)
    table.to_csv(SUMMARY, index=False)
    checks.paired(data["fresh"], ORDER[-1], ORDER[-2]).to_csv(INTERVALS, index=False)
    (DOC / "escape-data.js").write_text(
        "const escapeData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table.query("cohort=='combined' and distance=='all' and mode=='both'").to_string())
    return data


if __name__ == "__main__":
    from experiments.replay_cadence_p5ac import export

    data = publish()
    export(external.RETEST, external.SEEDS, trial.LABEL, trial.evaluate, DOC / "escape-runs.js")
