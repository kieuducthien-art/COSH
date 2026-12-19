"""Report the complete first observations and the post-fix regressions separately."""

import json
from tempfile import TemporaryDirectory
from pathlib import Path
import pandas as pd
import numpy as np
from experiments import (
    horizon_p5ac as h,
    recheck_horizon_p5ac as review,
    corner_horizon_p5ac as corner,
)
from experiments import publish_balance_p5ac as prior
from experiments.publish_crossing_p5ac import build, paired
from experiments.short_p5ac import KEY, MEASURES, FAULTS
from experiments.publish_slack_p5ac import checked

ORDER = ["5O", "5S", "5AB", "5AC.12", "5AC.13"]
SUMMARY = h.OUT / "p5ac_horizon_summary.csv"
INTERVALS = h.OUT / "p5ac_horizon_intervals.csv"
SELECTION = h.OUT / "p5ac_horizon_choices.csv"
DOC = prior.DOC


def decisions(predictions, seeds):
    if (
        set(predictions.seed) != set(seeds)
        or set(predictions.mixed) != {True, False}
        or len(predictions) != len(seeds) * 12
        or predictions.isna().any().any()
    ):
        raise ValueError("Missing forecast")
    selected = []
    for seed, pair in predictions.groupby("seed"):
        scene = h.initial_case(seed)
        allowed = h.eligible(scene)
        for mixed in (True, False):
            rows = pair[pair.mixed == mixed].to_dict("records")
            selected.append(
                dict(
                    seed=seed,
                    mixed=mixed,
                    version=h.choose(rows, allowed),
                    allowed="".join(sorted(allowed)),
                    compact=h.corner(scene),
                )
            )
    return pd.DataFrame(selected)


def paired_sample(frame, seeds, arms):
    d = frame.copy()
    d["name"] = d.policy.str.split().str[0]
    if (
        set(d.seed) != set(seeds)
        or set(d.name) != set(ORDER)
        or set(d.mixed) != {True, False}
        or len(d) != len(seeds) * 10
        or d.duplicated([*KEY, "name"]).any()
        or d[MEASURES + ["chain", "blasts", "distance"]].isna().any().any()
        or not d.groupby("seed")[["chain", "blasts", "distance"]].nunique().eq(1).all().all()
        or not d.distance.eq(13 + d.seed % 6).all()
    ):
        raise ValueError("Missing or unmatched control")
    mask = d.policy == h.LABEL
    r = d[mask]
    if (
        r[FAULTS + ["version", "minimum", "transfers", "fulfilled", "recovered", "reroutes"]]
        .isna()
        .any()
        .any()
        or not r.mana_used.eq(r.active_ticks + r.turn_cost + r.boosts).all()
        or not r.departures.eq(r.returns + r.unfinished).all()
        or not np.allclose(r.total, r.delivered + 20 * r.fills - 0.1 * r.mana_used - 100 * r.burned)
    ):
        raise ValueError("Inconsistent trial accounting")
    pd.testing.assert_frame_equal(
        prior.ordered(r, ["version", "allowed"]),
        prior.ordered(arms, ["version", "allowed"]),
        check_dtype=False,
    )
    old = prior.ordered(d[d.name == "5AC.12"], MEASURES)
    retained = prior.ordered(r[r.version == "o"], MEASURES)
    pd.testing.assert_frame_equal(
        retained, old.loc[retained.index], check_dtype=False, check_exact=False
    )
    d.loc[mask, "conflicts"] += r.midpoint_conflicts
    return d


def cohorts():
    paths = [
        (h.PRED, h.DEV),
        (h.TEST_PRED, h.FRESH),
        (h.CONFIRM_PRED, h.BLIND),
        (h.LAST_PRED, h.INDEPENDENT),
    ]
    used = set()
    for path in (h.training.HISTORY, h.training.VALID):
        used.update(pd.read_csv(path).seed)
    selection = []
    for path, seeds in paths:
        if used.intersection(seeds):
            raise ValueError("Overlapping samples")
        used.update(seeds)
        selection.append(decisions(pd.read_csv(path), seeds))
    legacy = prior.cohorts()["all"]
    controls = legacy[legacy.seed.isin(h.DEV) & legacy.name.isin(ORDER[:-1])]
    base = pd.read_csv(h.BRANCHES)
    if (
        len(base) != 6 * len(h.DEV)
        or base.duplicated([*KEY, "version"]).any()
        or set(base.version) != set(h.ARMS)
        or set(base.seed) != set(h.DEV)
        or not base.groupby(KEY).version.nunique().eq(3).all()
    ):
        raise ValueError("Missing comparison branch")
    pilot = selection[0].merge(base, on=[*KEY, "version"], validate="1:1").assign(policy=h.LABEL)
    reviewed = pd.read_csv(review.FINAL)
    checked(reviewed, review.EVENTS)
    convoy = pd.read_csv(review.CONVOY)
    checked(convoy, review.CONVOY_EVENTS)
    independent = pd.read_csv(h.LAST)
    checked(independent[independent.policy == h.LABEL], h.LAST_EVENTS)
    tests = pd.read_csv(h.TEST)
    blind = pd.read_csv(h.CONFIRM)
    checked(tests[tests.policy == h.LABEL], h.EVENTS)
    checked(blind[blind.policy == h.LABEL], h.CONFIRM_EVENTS)

    def combine(control, actual):
        return pd.concat([control[control.policy != h.LABEL], actual], ignore_index=True)

    compact = pd.read_csv(corner.CHECK)
    checked(compact, corner.LEDGER)
    expected = pd.concat(selection, ignore_index=True)
    keys = expected[expected.compact].set_index(KEY).index.sort_values()
    if not compact.set_index(KEY).index.sort_values().equals(keys):
        raise ValueError("Corner condition does not match replays")

    def protect(arms):
        result = arms.copy()
        result.loc[result.compact, ["allowed", "version"]] = "compact"
        return result

    def dispatch(control, actual, seeds):
        arms = pd.concat(
            [
                actual[actual.seed.isin(seeds) & ~actual.seed.isin(compact.seed)],
                compact[compact.seed.isin(seeds)],
            ],
            ignore_index=True,
        )
        return combine(control, arms)

    holdout = pd.read_csv(h.HOLDOUT)
    checked(holdout[holdout.policy == h.LABEL], h.HOLDOUT_EVENTS)
    new = decisions(pd.read_csv(h.HOLDOUT_PRED), h.FINAL_SAMPLE)
    if set(h.FINAL_SAMPLE).intersection(used):
        raise ValueError("Reused holdout")
    result = {}
    for key, data, seeds, arms in [
        ("pilot", combine(controls, pilot), h.DEV, selection[0]),
        ("timing", combine(controls, reviewed[reviewed.seed.isin(h.DEV)]), h.DEV, selection[0]),
        ("fresh", tests, h.FRESH, selection[1]),
        ("retry", combine(tests, reviewed[reviewed.seed.isin(h.FRESH)]), h.FRESH, selection[1]),
        ("confirm", blind, h.BLIND, selection[2]),
        ("independent", holdout, h.FINAL_SAMPLE, protect(new)),
        ("first_edge", independent, h.INDEPENDENT, selection[3]),
        ("convoy", combine(blind, convoy[convoy.seed.isin(h.BLIND)]), h.BLIND, selection[2]),
        ("development", dispatch(controls, convoy, h.DEV), h.DEV, protect(selection[0])),
        ("retest", dispatch(tests, convoy, h.FRESH), h.FRESH, protect(selection[1])),
        ("validated", dispatch(blind, convoy, h.BLIND), h.BLIND, protect(selection[2])),
        (
            "repaired",
            dispatch(independent, independent[independent.policy == h.LABEL], h.INDEPENDENT),
            h.INDEPENDENT,
            protect(selection[3]),
        ),
    ]:
        result[key] = paired_sample(data, seeds, arms)
    return result


def reports(data):
    report, table = build(data, ORDER, h.LABEL)
    for key, frame in data.items():
        current = frame[frame.policy == h.LABEL]
        for gap, part in [("all", current), *current.groupby("distance")]:
            target = report[key][str(gap)]
            if key in ("retest", "independent"):
                target["seeds"] = sorted(map(int, part.seed.unique()))
            for mode, g in [
                ("both", part),
                ("mixed", part[part.mixed]),
                ("pick", part[~part.mixed]),
            ]:
                target[mode]["choices"] = {
                    k: int((g.version == k).sum()) for k in (*h.ARMS, "compact")
                }
    return report, table


def publish():
    data = cohorts()
    report, table = reports(data)
    table.to_csv(SUMMARY, index=False)
    paired(data["independent"], ORDER[-1], ORDER[-2]).to_csv(INTERVALS, index=False)
    sets = [
        part[part.policy == h.LABEL][KEY + ["allowed", "version"]]
        for key, part in data.items()
        if key in ("development", "retest", "validated", "repaired", "independent")
    ]
    pd.concat(sets, ignore_index=True).to_csv(SELECTION, index=False)
    release = pd.concat(
        [data[k] for k in ("development", "retest", "validated", "repaired", "independent")],
        ignore_index=True,
    )
    release = release[release.policy == h.LABEL].copy()
    release["conflicts"] -= release.midpoint_conflicts
    if release.duplicated(KEY).any() or len(release) != 1440:
        raise ValueError("Incorrect release cohort")
    events = pd.concat(
        [pd.read_csv(p) for p in (review.CONVOY_EVENTS, h.LAST_EVENTS)], ignore_index=True
    )
    compact = pd.read_csv(corner.CHECK)
    moves = pd.concat(
        [
            events[~events.seed.isin(compact.seed)],
            pd.read_csv(corner.LEDGER),
            pd.read_csv(h.HOLDOUT_EVENTS),
        ],
        ignore_index=True,
    )
    from experiments.short_events_p5ac import reconcile

    checked_frame = reconcile(release.drop(columns="recovered"), moves)
    pd.testing.assert_frame_equal(
        prior.ordered(checked_frame, ["recovered"]),
        prior.ordered(release, ["recovered"]),
        check_dtype=False,
    )
    release.to_csv(h.OUT / "p5ac_horizon_release.csv", index=False)
    moves.to_csv(h.OUT / "p5ac_horizon_release_events.csv", index=False)
    (DOC / "horizon-data.js").write_text(
        "const horizonData = " + json.dumps(report, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(table.query("distance=='all' and mode=='both'").to_string(index=False))
    return data


def incident_case(scene, *, pilot=False):
    return h.evaluate(scene, guarded=False if pilot else "convoy")


def incident():
    from experiments.replay_cadence_p5ac import replay

    seed, scene = replay(892009, incident_case, ORDER[-1], pilot=True)
    for path, arm in [(h.TEST, ORDER[-1] + "-pilot"), (review.CONVOY, ORDER[-1])]:
        frame = pd.read_csv(path)
        ledger = frame[(frame.policy == h.LABEL) & (frame.seed == seed)].set_index("mixed")
        for mode in ("mixed", "pick"):
            for metric, value in scene[mode][arm]["results"].items():
                if abs(value - ledger.at[mode == "mixed", metric]) > 1e-6:
                    raise ValueError("Incorrect incident")
    item = dict(shelves=sorted(h.initial_case(seed).layout.floor.shelves), runs={seed: scene})
    (DOC / "horizon-incident.js").write_text(
        "const cadenceRuns = " + json.dumps(item, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )
    print(scene["mixed"][ORDER[-1] + "-pilot"]["robots"][0]["burns"])


def replay_selected(scene):
    # Replay a recorded launch decision only after all six forecasts were checked.
    choices = pd.read_csv(SELECTION).set_index(KEY)
    name = choices.at[(scene.seed, bool(scene.incoming)), "version"]
    return h.branch(scene, name, guarded="convoy")


def playback(data):
    from experiments.replay_cadence_p5ac import export

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "horizon.csv"
        data["retest"].to_csv(path, index=False)
        export(path, h.FRESH, h.LABEL, replay_selected, DOC / "horizon-runs.js")
    export(h.HOLDOUT, h.FINAL_SAMPLE, h.LABEL, replay_selected, DOC / "horizon-holdout.js")
    incident()


if __name__ == "__main__":
    playback(publish())
