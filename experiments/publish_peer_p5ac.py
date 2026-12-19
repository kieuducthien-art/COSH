"""Verify 5AC.18 ledgers, paired results, incremental decisions and dashboard."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments import peer_p5ac as trial
from experiments import publish_tour_p5ac as previous
from experiments.publish_crossing_p5ac import build, paired
from experiments.publish_east_return_p5ac import compare
from experiments.publish_slack_p5ac import checked
from experiments.replay_cadence_p5ac import pack
from experiments.controls_p5ac import measure, old, run_p5s, prev, trip_counts
from experiments.short_p5ac import KEY, FAULTS
from experiments.peer_p5ac import path

DOC = previous.DOC
ORDER = ["5O", "5S", "5AB", "5AC.17", "5AC.18"]
TAGS = ("warm", "solo", "after", "regression", "reserve", "release", "fresh")
WATCH = DOC / "peer-cost-runs.js"
DATA = DOC / "peer-cost-data.js"
METRICS = [
    "delivered",
    "fills",
    "empty_returns",
    "mana_used",
    "burned",
    "depleted",
    "transfers",
    "fulfilled",
    "recovered",
]


def load(tag):
    return pd.read_csv(path(tag), low_memory=False)


def validate(frame):
    if (
        frame[FAULTS + ["depleted"]].isna().any().any()
        or frame[FAULTS + ["depleted"]].ne(0).any().any()
    ):
        raise ValueError("Unresolved safety incident")
    if not frame.minimum.ge(1).all() or not frame.returns.eq(frame.departures).all():
        raise ValueError("Energy or trip not accounted for")


def cohorts():
    train, valid = load("training"), load("validation")
    groups = list(map(set, (train.seed, valid.seed, trial.KNOWN, trial.FRESH)))
    if sum(map(len, groups)) != len(set.union(*groups)):
        raise ValueError("Overlapping training, development or evaluation")
    prior = pd.concat([previous.load(tag + "_selected") for tag in ("release", "fresh")])
    prior = prior[prior.name.isin(ORDER[:-1])]
    out = {}
    for tag in TAGS:
        frame = load(tag)
        candidates = frame[frame.policy == trial.LABEL]
        checked(candidates, path(tag + "_events"))
        seeds = trial.GROUPS[tag]
        if tag != "fresh":
            frame = pd.concat([prior[prior.seed.isin(seeds)], frame], ignore_index=True)
        if tag in ("release", "fresh"):
            validate(candidates)
        out[tag] = compare(frame, seeds, order=ORDER, label=trial.LABEL)
    out["known"] = pd.concat([out["after"], out["regression"]], ignore_index=True)
    return out


def effects(tables):
    """Change per matched pair. Keep the same warehouses for each ablation."""
    rows = []
    for src, dst in [
        ("warm", "after"),
        ("solo", "after"),
        ("known", "reserve"),
        ("known", "release"),
        ("reserve", "release"),
    ]:

        def selected(k):
            t = tables[k]
            return t[t.name == ORDER[-1]].set_index(KEY)[METRICS].sort_index()

        a, b = selected(src), selected(dst)
        if not a.index.equals(b.index):
            raise ValueError("Mismatched intervention")
        delta = b - a
        for mode in ("both", "pick", "mixed"):
            d = delta if mode == "both" else delta.xs(mode == "mixed", level="mixed")
            rows.append(
                dict(
                    before=src,
                    after=dst,
                    mode=mode,
                    n=len(d),
                    changed=int(d.ne(0).any(axis=1).sum()),
                    **d.sum().to_dict(),
                )
            )
    return pd.DataFrame(rows)


def replay(seed):
    case = trial.training.make_case(seed)
    scenes = {}
    for mode in ("mixed", "pick"):
        if mode == "pick":
            case.incoming = {}
        arms = {}
        for ref in (prev, trial, old, run_p5s, trial.previous):
            result = trial.evaluate(case, group="fresh") if ref is trial else ref.evaluate(case)
            if ref is old:
                measure(case, result)
            if ref in (old, run_p5s, prev):
                result["metrics"] = trip_counts(result, case.layout.floor.exit)
            name = result["metrics"]["policy"].split()[0]
            arms[name] = pack(result, handoffs=ref not in (old, run_p5s))
        scenes[mode] = arms
    last = max(
        len(r["pos"]) for arms in scenes.values() for arm in arms.values() for r in arm["robots"]
    )
    stop = min(case.limit + 1, max(last, max((b[0] + 1 for b in case.fire.blasts), default=1)))
    cells = set()
    waves = []
    for t in range(stop):
        on = case.frame(t)
        waves.append(sorted(on - cells))
        cells = on
    scenes.update(
        people=case.people[:stop],
        fire=waves,
        goods=case.goods,
        blasts=[e[:3] for e in case.fire.blasts],
    )
    return seed, scenes


def export(frame):
    expected = frame.set_index(KEY + ["name"])
    runs = {}
    with ProcessPoolExecutor(8) as pool:
        for seed, scene in pool.map(replay, trial.FRESH):
            for mode in ("mixed", "pick"):
                arms = scene[mode]
                if set(arms) != set(ORDER):
                    raise ValueError("Missing replay policy")
                for name, item in arms.items():
                    ref = expected.loc[seed, mode == "mixed", name]
                    if any(abs(ref[k] - v) > 1e-6 for k, v in item["results"].items()):
                        raise ValueError((seed, mode, name))
            runs[seed] = scene
    floor = trial.training.make_case(trial.FRESH[0]).layout.floor
    result = dict(shelves=sorted(floor.shelves), runs=runs)
    WATCH.write_text(
        "const cadenceRuns = " + json.dumps(result, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )


def incident_version(case, *, pilot=False):
    return trial.evaluate(case, group="after" if pilot else "release")


def incidents():
    from experiments.replay_cadence_p5ac import replay as pair

    selected = {903034: "pick", 973045: "mixed", 992063: "mixed"}
    scenes = {}
    for seed, mode in selected.items():
        _, scene = pair(seed, algorithm=incident_version, label=ORDER[-1], pilot=True)
        if (
            not scene[mode]["5AC.18-pilot"]["results"]["burned"]
            or scene[mode]["5AC.18"]["results"]["burned"]
        ):
            raise ValueError(("Incident mismatch", seed))
        scenes[seed] = scene
    floor = trial.training.make_case(next(iter(selected))).layout.floor
    result = dict(shelves=sorted(floor.shelves), runs=scenes)
    (DOC / "peer-cost-incident.js").write_text(
        "const cadenceRuns = " + json.dumps(result, allow_nan=False, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )


def publish():
    frames = cohorts()
    stats, summary = build(frames, ORDER, trial.LABEL)
    summary.to_csv(path("comparison"), index=False)
    effects(frames).to_csv(path("effects"), index=False)
    paired(frames["fresh"], ORDER[-1], ORDER[-2]).to_csv(path("paired"), index=False)
    DATA.write_text(
        "const peerCostData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    incidents()
    export(frames["fresh"])


if __name__ == "__main__":
    publish()
