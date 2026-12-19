"""Paired validation on previously unused warehouses F. Publish both samples."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments import relay_quote_p5ac as candidate

prior = candidate.prior
validation = prior.study.validation
F = tuple(range(1163000, 1163240))
ORDER = ("5O", "5S", "5AB", "5AC.27R", "5AC.28")
path = candidate.path


def check():
    prior.study.check()
    cfg = candidate.fit.settings()
    used = set(candidate.SEEDS).union(candidate.fit.trial.KNOWN)
    for start, count in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        used.update(range(cfg[start], cfg[start] + cfg[count]))
    if used.intersection(F) or len(set(F)) != 240:
        raise ValueError("Overlapping test data")


def run(seed):
    return validation.shared.replay(seed, candidate, prior)


def benchmark():
    check()
    runs = {}
    rows = []
    with ProcessPoolExecutor(4) as pool:
        for i, (seed, scene, batch, _) in enumerate(pool.map(run, F), 1):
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
    validation.export(runs, "relay-runs.js")


def data():
    check()
    old = pd.concat(prior.study.data().values(), ignore_index=True)
    known = pd.concat(
        [
            old[old.name.isin(ORDER[:3])],
            pd.read_csv(prior.study.path("retest")),
            pd.read_csv(path("dev")),
        ],
        ignore_index=True,
    )
    groups = {}
    for tag, seeds, raw in [
        ("known", candidate.SEEDS, known),
        ("independent", F, pd.read_csv(path("independent"))),
    ]:
        validation.shared.compare(raw, seeds, order=ORDER, label=prior.LABEL)
        frame = validation.shared.compare(raw, seeds, order=ORDER, label=candidate.LABEL)
        mask = frame.policy.eq(candidate.LABEL)
        frame.loc[mask, "conflicts"] -= frame.loc[mask, "midpoint_conflicts"]
        groups[tag] = frame
    return groups


def publish():
    groups = data()
    panel = pd.concat(
        [validation.study.reference.summarize(g).assign(cohort=key) for key, g in groups.items()],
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
    # Keep event links in sync with the exact frames served by the player.
    text = (validation.bench.DOC / "relay-runs.js").read_text(encoding="utf8")
    scenes = json.loads(text.split("=", 1)[1].strip().rstrip(";"))["runs"]
    events = [
        [int(seed), mode, *move]
        for seed, scene in scenes.items()
        for mode in ["mixed", "pick"]
        for move in scene[mode]["5AC.28"]["transfers"]
    ]
    payload = dict(
        events=events,
        rows=json.loads(panel.to_json(orient="records")),
        intervals=json.loads(intervals.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    )
    (validation.bench.DOC / "relay-data.js").write_text(
        "const relayData = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    print(panel[panel["mode"].eq("both") & panel.distance.eq("all")].to_string(index=False))
    print(payload["incidents"])


if __name__ == "__main__":
    benchmark()
    publish()
