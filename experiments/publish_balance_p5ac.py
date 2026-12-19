"""Publish three stages and a matched, frozen-weight comparison on 200 warehouses."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import pandas as pd
from experiments import release_balance_p5ac as final, publish_slack_p5ac as previous
from experiments import external_balance_p5ac as external
from experiments.short_p5ac import KEY, MEASURES, FAULTS, check_safety
from experiments.publish_crossing_p5ac import build, validate, paired
from experiments.publish_cadence_p5ac import METRICS

pilot = final.pilot
review = final.review
DOC = pilot.training.ROOT / "docs"
ORDER = ["5O", "5S", "5AB", "5AC.11", "5AC.12"]
SUMMARY = pilot.OUT / "p5ac_balance_summary.csv"
INTERVALS = pilot.OUT / "p5ac_balance_intervals.csv"
SEEDS = pilot.last.SEEDS


def ordered(df, cols):
    if df.duplicated(KEY).any():
        raise ValueError("Duplicate seed and mode")
    return df.set_index(KEY)[cols].sort_index()


def audit(path, ledger):
    df = pd.read_csv(path)
    if (
        set(df.seed) != set(pilot.ALL)
        or len(df) != 2 * len(pilot.ALL)
        or set(df.policy) != {pilot.LABEL}
        or df.duplicated(KEY).any()
        or set(df.mixed) != {True, False}
        or df[MEASURES + FAULTS + ["fallback", "minimum"]].isna().any().any()
    ):
        raise ValueError("Incomplete controller ledger")
    previous.checked(df, ledger)
    if not df.mana_used.eq(df.active_ticks + df.turn_cost + df.boosts).all():
        raise ValueError("Bad energy accounting")
    return df


def cohorts():
    base = previous.cohorts()["combined"]
    controls = base[base.name.isin(ORDER[:-1])]
    if set(pilot.MATCHED) & set(pilot.GUARDS) or any(
        set(pilot.ALL) & set(pd.read_csv(path).seed)
        for path in (pilot.training.HISTORY, pilot.training.VALID)
    ):
        raise ValueError("Training, comparison or safety overlap")
    deployed = audit(final.CHECK, final.EVENTS)
    check_safety(deployed)
    if not deployed.minimum.gt(0).all() or not deployed.returns.eq(deployed.departures).all():
        raise ValueError("Missing returns or battery")
    snapshot, events = final.compose(pd.read_csv(final.MASK))
    pd.testing.assert_frame_equal(
        ordered(deployed, MEASURES + ["fallback"]),
        ordered(snapshot, MEASURES + ["fallback"]),
        check_dtype=False,
        check_exact=False,
    )
    pd.testing.assert_frame_equal(
        events, pd.read_csv(final.EVENTS), check_dtype=False, check_exact=False
    )
    pair = deployed[deployed.seed.isin(pilot.MATCHED)]
    all_rows = validate(
        pd.concat([controls, pair], ignore_index=True), pilot.MATCHED, ORDER, pilot.LABEL
    )

    def raw(module):
        arm = audit(module.CHECK, module.EVENTS)
        env = ["blasts", "chain", "distance"]
        pd.testing.assert_frame_equal(ordered(arm, env), ordered(deployed, env))
        arm["name"] = ORDER[-1]
        arm["conflicts"] += arm.midpoint_conflicts
        return pd.concat([controls, arm[arm.seed.isin(pilot.MATCHED)]], ignore_index=True)

    def outside(path, ledger, seeds, first=False):
        df = pd.read_csv(path)
        arm = df[df.policy == pilot.LABEL]
        previous.checked(arm, ledger)
        if not first:
            return validate(df, seeds, ORDER, pilot.LABEL)
        df["name"] = df.policy.str.split().str[0]
        if (
            df.duplicated([*KEY, "name"]).any()
            or set(df.seed) != set(seeds)
            or set(df.name) != set(ORDER)
            or len(df) != 2 * len(ORDER) * len(seeds)
            or set(df.mixed) != {True, False}
            or not arm.mana_used.eq(arm.active_ticks + arm.turn_cost + arm.boosts).all()
        ):
            raise ValueError("Incomplete first pass")
        df.loc[arm.index, "conflicts"] += arm.midpoint_conflicts
        return df

    known = (
        set(pilot.ALL)
        | set(pd.read_csv(pilot.training.HISTORY).seed)
        | set(pd.read_csv(pilot.training.VALID).seed)
    )
    if known.intersection(external.SEEDS) or (known | set(external.SEEDS)).intersection(
        external.BLIND
    ):
        raise ValueError("Repeated external case")
    fresh = outside(external.TEST, external.LEDGER, external.SEEDS, True)
    recheck = outside(external.RECHECK, external.RECHECK_EVENTS, external.SEEDS)
    confirm = outside(external.CONFIRM, external.CONFIRM_EVENTS, external.BLIND)

    def aligned(df):
        return df.set_index([*KEY, "name"]).sort_index()

    a, b = aligned(fresh), aligned(recheck)
    pd.testing.assert_frame_equal(
        a[["distance", "chain", "blasts"]], b[["distance", "chain", "blasts"]]
    )
    fixed = (a.index.get_level_values("name") != ORDER[-1]) | a.index.get_level_values("mixed")
    pd.testing.assert_frame_equal(a.loc[fixed, MEASURES], b.loc[fixed, MEASURES], check_dtype=False)
    return dict(
        fresh=fresh,
        recheck=recheck,
        confirm=confirm,
        all=all_rows,
        pilot=raw(pilot),
        review=raw(review),
        retest=all_rows[all_rows.seed.isin(SEEDS)],
    )


def frozen(part):
    model = part[part.name == ORDER[-1]]
    before = pd.read_csv(review.ABLATION)
    if (
        len(before) != 2 * len(SEEDS)
        or set(before.seed) != set(SEEDS)
        or before.duplicated(KEY).any()
    ):
        raise ValueError("Missing frozen-weight control")
    fallback = ordered(model, ["fallback"]).fallback
    old = before.set_index(KEY).sort_index()
    new = model.set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(
        old[["distance", "chain", "blasts"]],
        new[["distance", "chain", "blasts"]],
        check_dtype=False,
    )
    edge = pd.read_csv(final.EDGE_FROZEN).set_index(KEY)
    old.loc[edge.index, METRICS] = edge[METRICS]
    old.loc[fallback, METRICS] = new.loc[fallback, METRICS]
    return old.reset_index()


def reports(data):
    report, table = build(data, ORDER, pilot.LABEL)
    before = frozen(data["retest"])
    for key, frame in data.items():
        current = frame[frame.policy == pilot.LABEL]
        for gap, part in [("all", current), *current.groupby("distance")]:
            target = report[key][str(gap)]
            if key == "retest":
                target["seeds"] = sorted(map(int, part.seed.unique()))
            for mode, group in (
                ("both", part),
                ("mixed", part[part.mixed]),
                ("pick", part[~part.mixed]),
            ):
                target[mode]["fallback"] = int(group.fallback.sum())
                if key == "retest":
                    old = before.merge(group[KEY], on=KEY, validate="1:1")
                    target[mode]["untrained"] = old[METRICS].sum().to_dict()
    return report, table


def incident_controller(case, *, pilot=False):
    return final.evaluate(case, original=pilot)


def incident():
    from experiments.replay_cadence_p5ac import replay

    seed, scene = replay(890096, incident_controller, ORDER[-1], pilot=True)
    for path, arm in [(external.TEST, ORDER[-1] + "-pilot"), (external.RECHECK, ORDER[-1])]:
        df = pd.read_csv(path)
        ledger = df[(df.policy == pilot.LABEL) & (df.seed == seed)].set_index("mixed")
        for key in ("pick", "mixed"):
            for metric, value in scene[key][arm]["results"].items():
                if abs(value - ledger.at[key == "mixed", metric]) > 1e-6:
                    raise ValueError("Incident replay differs from ledger")
    data = dict(
        shelves=sorted(pilot.training.make_case(seed).layout.floor.shelves), runs={seed: scene}
    )
    (DOC / "balance-incident.js").write_text(
        "const cadenceRuns = " + json.dumps(data, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )


def publish():
    data = cohorts()
    report, table = reports(data)
    table.to_csv(SUMMARY, index=False)
    paired(data["all"], ORDER[-1], ORDER[-2]).to_csv(INTERVALS, index=False)
    (DOC / "balance-data.js").write_text(
        "const balanceData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table.query("distance=='all' and mode=='both' and cohort=='all'").to_string(index=False))
    return data


if __name__ == "__main__":
    from experiments.replay_cadence_p5ac import export

    data = publish()
    incident()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "balance.csv"
        data["retest"].to_csv(path, index=False)
        export(path, SEEDS, pilot.LABEL, final.evaluate, DOC / "balance-runs.js")
