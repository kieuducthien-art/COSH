"""Independent sample D. Compare complete controllers with identical fire and order streams."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments import fleet_quote_p5ac as candidate

prior = candidate.prior
validation = prior.final.validation
D = tuple(range(1143000, 1143240))
ORDER = ("5O", "5S", "5AB", "5AC.25T", "5AC.26")
path = candidate.path


def check():
    prior.final.check()
    cfg = candidate.fit.settings()
    seen = set(candidate.SEEDS).union(candidate.fit.trial.KNOWN)
    for key, n in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        seen.update(range(cfg[key], cfg[key] + cfg[n]))
    if seen.intersection(D) or len(set(D)) != 240:
        raise ValueError("Overlapping independent warehouses")


def run(seed):
    return validation.shared.replay(seed, candidate, prior)


def benchmark():
    check()
    rows = []
    runs = {}
    with ProcessPoolExecutor(8) as pool:
        for i, (seed, scene, batch, _) in enumerate(pool.map(run, D), 1):
            runs[seed] = scene
            rows.extend(batch)
            if i % 60 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby("policy")[
                        ["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                d.to_csv(path("independent"), index=False)
    validation.export(runs, "quote-runs.js")


def data():
    check()
    known = pd.concat(prior.data().values(), ignore_index=True)
    old = known[known.name.isin(ORDER[:-1])]
    rows = pd.read_csv(path("dev"))
    if set(rows.policy) != {candidate.LABEL}:
        raise ValueError("Unexpected policy")
    groups = {}
    for key, seeds, raw in [
        ("known", candidate.SEEDS, pd.concat([old, rows], ignore_index=True)),
        ("independent", D, pd.read_csv(path("independent"))),
    ]:
        validation.shared.compare(raw, seeds, order=ORDER, label=prior.LABEL)
        frame = validation.shared.compare(raw, seeds, order=ORDER, label=candidate.LABEL)
        mask = frame.policy.eq(candidate.LABEL)
        frame.loc[mask, "conflicts"] -= frame.loc[mask, "midpoint_conflicts"]
        groups[key] = frame
    return groups


def publish():
    groups = data()
    panel = pd.concat(
        [
            validation.study.reference.summarize(frame).assign(cohort=tag)
            for tag, frame in groups.items()
        ],
        ignore_index=True,
    )
    panel.to_csv(path("panel"), index=False)
    intervals = pd.concat(
        [
            validation.bench.uncertainty(groups["independent"], name).assign(
                cohort="independent", name=name
            )
            for name in ORDER[-2:]
        ],
        ignore_index=True,
    )
    intervals.to_csv(path("intervals"), index=False)
    allrows = pd.concat([frame.assign(sample=k) for k, frame in groups.items()], ignore_index=True)
    failed = allrows[allrows.name.isin(ORDER[-2:]) & allrows.burned.gt(0)]
    payload = dict(
        rows=json.loads(panel.to_json(orient="records")),
        intervals=json.loads(intervals.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    )
    (validation.bench.DOC / "quote-data.js").write_text(
        "const quoteData = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    print(panel[panel["mode"].eq("both") & panel.distance.eq("all")].to_string(index=False))
    print(payload["incidents"])


if __name__ == "__main__":
    benchmark()
    publish()
