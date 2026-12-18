"""Verify disjoint samples, trip ledgers and identical mixed-mode controls before publication."""

import json
import pandas as pd
from experiments import external_slack_p5ac as external, slack_p5ac as trial
from experiments import publish_escape_p5ac as archive
from experiments.publish_crossing_p5ac import build, validate, paired
from experiments.short_p5ac import KEY, MEASURES, check_safety
from experiments.short_events_p5ac import reconcile

ORDER = ["5O", "5S", "5AB", "5AC.10", "5AC.11"]
SUMMARY = trial.OUT / "p5ac_slack_summary.csv"
INTERVALS = trial.OUT / "p5ac_slack_intervals.csv"


def checked(frame, ledger):
    audited = reconcile(frame.drop(columns="recovered"), pd.read_csv(ledger))
    pd.testing.assert_series_equal(
        audited.set_index(KEY).recovered.sort_index(),
        frame.set_index(KEY).recovered.sort_index(),
        check_dtype=False,
    )


def cohorts():
    initial = pd.read_csv(trial.CHECK)
    pick = pd.read_csv(trial.REVIEW)
    for frame, ledger, seeds in (
        (initial, trial.EVENTS, trial.ALL),
        (pick, trial.REVIEW_EVENTS, (*trial.ALL, *external.SEEDS)),
    ):
        if (
            set(frame.seed) != set(seeds)
            or len(frame) != len(seeds)
            or frame.mixed.any()
            or set(frame.policy) != {trial.LABEL}
        ):
            raise ValueError("Incomplete pickup regression")
        checked(frame, ledger)
    if (
        not pick.minimum.gt(0).all()
        or not pick.departures.eq(pick.returns).all()
        or pick.fallback.isna().any()
    ):
        raise ValueError("Incomplete trip or energy ledger")
    check_safety(pick)
    for path in (trial.prior.training.HISTORY, trial.prior.training.VALID):
        if set(pd.read_csv(path).seed).intersection([*trial.ALL, *external.SEEDS]):
            raise ValueError("Overlapping training data")
    if set(trial.ALL) & set(external.SEEDS):
        raise ValueError("Reused warehouse")
    first = pd.read_csv(external.TEST)
    first["name"] = first.policy.str.split().str[0]
    checked(first[first.policy == trial.LABEL], external.LEDGER)

    def ordered(df):
        return df.set_index(KEY)[MEASURES].sort_index()

    def assemble(old, seeds):
        controls = old[old.name.isin(ORDER[:-1])]
        mixed = controls[(controls.name == "5AC.10") & controls.mixed].assign(policy=trial.LABEL)
        actual = pick[pick.seed.isin(seeds)]
        fallback = ordered(actual[actual.fallback])
        pd.testing.assert_frame_equal(
            fallback,
            ordered(controls[controls.name == "5AC.10"]).loc[fallback.index],
            check_dtype=False,
            check_exact=False,
        )
        return validate(
            pd.concat([controls, mixed, actual], ignore_index=True), seeds, ORDER, trial.LABEL
        )

    base = assemble(archive.cohorts()["all"], trial.MATCHED)
    review = assemble(first, external.SEEDS)
    if len(first) != len(review) or first.duplicated([*KEY, "name"]).any():
        raise ValueError("Incomplete first pass")
    columns = ["distance", "blasts", "chain"]

    def env(df):
        return df.set_index([*KEY, "name"])[columns].sort_index()

    pd.testing.assert_frame_equal(env(first), env(review), check_dtype=False)
    previous = pd.concat([initial, first[(first.policy == trial.LABEL) & ~first.mixed]])
    fixed = ordered(pick[~pick.fallback])
    pd.testing.assert_frame_equal(
        fixed, ordered(previous).loc[fixed.index], check_dtype=False, check_exact=False
    )
    for df in (first, review):
        mixed = df[df.mixed]
        pd.testing.assert_frame_equal(
            ordered(mixed[mixed.name == ORDER[-1]]),
            ordered(mixed[mixed.name == ORDER[-2]]),
            check_dtype=False,
        )
    return {
        "all": base,
        "fresh": first,
        "retest": review,
        "combined": pd.concat([base, review], ignore_index=True),
    }


def build_reports(data):
    report, table = build(data, ORDER, trial.LABEL)
    for gap, row in report["retest"].items():
        row["seeds"] = report["fresh"][gap]["seeds"]
    return report, table


def publish():
    data = cohorts()
    report, table = build_reports(data)
    table.to_csv(SUMMARY, index=False)
    paired(data["fresh"], ORDER[-1], ORDER[-2]).to_csv(INTERVALS, index=False)
    (archive.DOC / "slack-data.js").write_text(
        "const slackData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table.query("distance=='all' and mode=='both'").to_string(index=False))
    return data


if __name__ == "__main__":
    from experiments.replay_cadence_p5ac import export
    from tempfile import TemporaryDirectory
    from pathlib import Path

    data = publish()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "review.csv"
        data["retest"].to_csv(path, index=False)
        export(path, external.SEEDS, trial.LABEL, trial.evaluate, archive.DOC / "slack-runs.js")
