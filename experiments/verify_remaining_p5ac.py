"""Freeze 5AC.25R before a second independent set. Retain the original failed episode."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments import north_remaining_p5ac as revised

bench = revised.bench
study = bench.study
shared = bench.shared
path = bench.path
BLIND = tuple(range(1123000, 1123240))
ORDER = (*bench.ORDER[:3], "5AC.25", "5AC.25R")


def check():
    bench.check()
    cfg = bench.trial.fit.settings()
    seen = set(bench.FRESH).union(bench.trial.fit.trial.KNOWN)
    for key, n in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        seen.update(range(cfg[key], cfg[key] + cfg[n]))
    if seen.intersection(BLIND) or len(set(BLIND)) != 240:
        raise ValueError("Overlapping final evaluation")


def run(seed):
    return shared.replay(seed, revised, bench.trial)


def export(runs, filename="remaining-runs.js"):
    floor = bench.trial.base.training.make_case(BLIND[0]).layout.floor
    payload = dict(shelves=sorted(floor.shelves), runs=runs)
    (bench.DOC / filename).write_text(
        "const cadenceRuns = "
        + json.dumps(payload, allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


def benchmark():
    check()
    rows = []
    runs = {}
    with ProcessPoolExecutor(8) as pool:
        for i, (seed, scene, batch, _) in enumerate(pool.map(run, BLIND), 1):
            runs[seed] = scene
            rows.extend(batch)
            if i % 60 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby("policy")[
                        ["delivered", "fills", "mana_used", "empty_returns", "burned", "zero"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                d.to_csv(path("blind"), index=False)
        seed, scene, _, _ = pool.submit(run, 1113170).result()
        runs[seed] = scene
    export(runs, "remaining-b-runs.js")


def data():
    check()
    retest = pd.read_csv(path("retest"))
    if not retest.policy.eq(revised.LABEL).all() or set(retest.seed) != set(
        (*study.DEV, *bench.FRESH)
    ):
        raise ValueError("Incomplete retest")
    groups = bench.matched()
    groups["blind"] = pd.read_csv(path("blind"))
    for tag, seeds in [("dev", study.DEV), ("fresh", bench.FRESH), ("blind", BLIND)]:
        frame = groups[tag]
        order = ORDER
        if tag != "blind":
            frame = pd.concat([frame, retest[retest.seed.isin(seeds)]], ignore_index=True)
            order = (*bench.ORDER, "5AC.25R")
        for label in (bench.trial.LABEL, revised.LABEL):
            shared.compare(frame, seeds, order=order, label=label)
        frame["name"] = frame.policy.str.split().str[0]
        groups[tag] = frame
    return groups


def dashboard(groups):
    samples = [("fresh", "5AC.25"), ("blind", "5AC.25R"), ("final", "5AC.25S")]
    table = pd.concat(
        [study.reference.summarize(frame).assign(cohort=k) for k, frame in groups.items()],
        ignore_index=True,
    )
    table.to_csv(path("panel"), index=False)
    intervals = pd.concat(
        [bench.uncertainty(groups[k], key).assign(cohort=k, name=key) for k, key in samples],
        ignore_index=True,
    )
    intervals.to_csv(path("intervals"), index=False)
    allrows = pd.concat([frame.assign(sample=k) for k, frame in groups.items()], ignore_index=True)
    failed = allrows[allrows.name.str.startswith("5AC.") & allrows.burned.gt(0)]
    payload = dict(
        rows=json.loads(table.to_json(orient="records")),
        intervals=json.loads(intervals.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    )
    (bench.DOC / "remaining-data.js").write_text(
        "const remainingData = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    print(
        table[(table["mode"] == "both") & (table.distance == "all")][
            [
                "cohort",
                "name",
                "delivered",
                "fills",
                "empty_returns",
                "mana_used",
                "burned",
                "zero",
                "transfers",
                "fulfilled",
                "departures",
                "returns",
                "reroutes",
                "total",
            ]
        ].to_string(index=False)
    )
    print(intervals.to_string(index=False))
    print(payload["incidents"])


if __name__ == "__main__":
    benchmark()
