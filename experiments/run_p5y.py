"""Matched policy trials. Use cached controls only after matching each key."""

from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from experiments.compare_p5w import paired_effects

import pandas as pd
from experiments.controls_p5y import DEV, HOLDOUT, STRESS, REFERENCES, CONTROL, prev
from experiments.run_p5v import audit as verify
from experiments.run_p5x import annotate
from experiments.run_p5v import AUDIT_FIELDS
from experiments.fit_p5y import OBS, TRAIN
from experiments.train_p5y import HP, ROOT, POLICY, VALID, initial, ranking, run, make_case
from experiments.tune_p5y import variants
from experiments.publish_bundles import publish

RESULTS = ROOT / "results/p5y_probability.csv"
CHECK = ROOT / "results/p5y_holdout.csv"
ABLATION = ROOT / "results/p5y_ablation.csv"
REGRESSION = ROOT / "results/p5y_regression.csv"
AUDIT = ROOT / "results/p5y_audit.csv"
KEY, TRIPS, overview = prev.KEY, prev.TRIPS, prev.overview
PAIR = {prev.POLICY, POLICY}
POLICIES = REFERENCES | {POLICY}
REPLAY = DEV[:20]
FRESH = DEV[:30]


def profile(c):
    """Choose at ignition, before any movement and without access to future fire."""
    y, x = c.layout.floor.exit
    distance = min((abs(y - i) + abs(x - j) for i, j in c.frame(0)), default=float("inf"))
    if c.incoming and distance <= HP["close_limit"]:
        return HP["close_mixed"]
    return HP["selected_y"][int(bool(c.incoming))]


def evaluate(c, networks=None):
    return run(c, variants(bool(c.incoming))[profile(c)], networks)[0]


def audit_orders(data):
    """After the trip, compare each decision with its own label, including mid-trip jobs."""
    counts = annotate(data)
    orders = []
    for a, e, outcome in zip(
        data["admissions"], data["probabilities"], data["outcomes"], strict=True
    ):
        assert a[:3] == e[:3]
        orders.append(
            dict(
                seed=data["metrics"]["seed"],
                mixed=data["metrics"]["mixed"],
                tick=a[0],
                robot=a[1],
                slot=str(tuple(a[2])),
                launch=a[9],
                probability=e[3],
                index=a[4],
                peers=e[5] - 1,
                done=int(outcome[1]),
                paired=bool(a[3]),
                completed=int(outcome[2]),
                end=outcome[0],
            )
        )
    return counts, orders


def calibration():
    train = pd.read_csv(OBS)
    constant = train[train.seed.isin(TRAIN)].done.mean()
    d = pd.read_csv(ORDERS)
    d["brier"] = (d.probability - d.done) ** 2
    d["constant"] = (constant - d.done) ** 2
    d["raw"] = (d["index"] - d.done) ** 2
    d["band"] = (d.probability * 5).astype(int).clip(upper=4)
    result = []
    for label, sample in [("all", d), ("pick", d[~d.mixed]), ("mixed", d[d.mixed])]:
        for band, group in [(-1, sample), *list(sample.groupby("band"))]:
            result.append(
                dict(
                    mode=label,
                    band=int(band),
                    count=len(group),
                    done=int(group.done.sum()),
                    predicted=group.probability.mean(),
                    observed=group.done.mean(),
                    brier=group.brier.mean(),
                    constant=group.constant.mean(),
                    raw=group.raw.mean(),
                )
            )
    return pd.DataFrame(result).round(7)


ORDERS = ROOT / "results/p5y_predictions.csv"


def simulate(seed, preset="final"):
    c = make_case(seed)
    rows, ab, web, audit, logs = [], [], [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        if preset == "final":
            data = evaluate(c)
        else:
            # Archived stress trials, before applying the close-fire safeguard.
            k = 2 if preset == "profile2" else HP["selected_y"][int(m)]
            data = run(c, variants(m)[k])[0]
        counts, orders = audit_orders(data)
        rows.append(data["metrics"])
        if seed in HOLDOUT:
            logs.extend(orders)
            record = verify(c, data)
            audit.append({k: record[k] for k in KEY + AUDIT_FIELDS} | counts)
        if seed in FRESH:
            frozen = evaluate(c, initial())["metrics"]
            ab.extend([data["metrics"], dict(frozen, policy="5Y frozen 5X")])
        if seed in REPLAY:
            scene = dict(
                seed=seed,
                fire="near",
                items=list(c.items.items()),
                incoming=list(c.incoming.items()),
                people=c.people,
                waves=[
                    sorted(c.frame(t) - (c.frame(t - 1) if t else set()))
                    for t in range(c.limit + 1)
                ],
                stock=[c.when, c.stockout],
            )
            base = prev.evaluate(c)
            annotate(base)
            web.append((m, scene, base, data))
    return rows, ab, web, audit, logs


def generate(seeds, source, path, preset="final"):
    from functools import partial

    columns = [[], [], [], [], []]
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for n, part in enumerate(pool.map(partial(simulate, preset=preset), seeds), 1):
            for field, values in zip(columns, part):
                field.extend(values)
            if n % 50 == 0:
                print(path.name, n, flush=True)
    rows, ab, web, audit, logs = columns
    data = pd.DataFrame(rows)
    controls = pd.read_csv(source)
    ref = controls[controls.policy.isin(REFERENCES) & controls.seed.isin(seeds)]
    assert set(ref.policy) == REFERENCES and len(ref) == 6 * len(seeds)
    full = pd.concat([data, ref[data.columns]], ignore_index=True)
    assert not full.duplicated(KEY).any() and full.groupby(KEY[:2]).distance.nunique().eq(1).all()
    full.to_csv(path, index=False)
    if ab:
        pd.DataFrame(ab).to_csv(ABLATION, index=False)
    if audit:
        pd.DataFrame(logs).to_csv(ORDERS, index=False)
        pd.DataFrame(audit).to_csv(AUDIT, index=False)
    print(
        data.groupby("mixed")[
            ["delivered", "fills", "mana_used", "total", "empty_returns", "burned", "zero"]
        ]
        .sum()
        .to_string()
    )
    print(
        data.loc[data.burned + data.zero > 0, ["seed", "mixed", "distance", "burned", "zero"]],
        flush=True,
    )
    return web


def publish_web(web):
    import sys

    report = calibration()
    report.to_csv(ROOT / "results/p5y_calibration.csv", index=False)
    effects = paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY)
    effects.to_csv(ROOT / "results/p5y_paired.csv", index=False)
    (ROOT / "docs/probability-stats.js").write_text(
        "const probabilityStats = "
        + json.dumps(effects.to_dict("records"), allow_nan=False)
        + ";\nconst probabilityCalibration = "
        + report.to_json(orient="records")
        + ";\n",
        encoding="utf8",
    )
    publish(
        pd.read_csv(RESULTS),
        pd.read_csv(CHECK),
        pd.read_csv(ABLATION),
        web,
        pd.read_csv(REGRESSION),
        stage=sys.modules[__name__],
        audit_path=AUDIT,
        prefix="probability",
        selected=int(ranking(pd.read_csv(VALID)).index[0]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "phase",
        choices=["stress", "dev", "test", "publish", "all", "trial", "profile2"],
        default="all",
        nargs="?",
    )
    phase = parser.parse_args().phase
    assert set(HOLDOUT).isdisjoint(set(DEV) | set(STRESS))
    if phase in ("trial", "profile2"):
        generate(STRESS, prev.REGRESSION, ROOT / f"results/p5y_{phase}.csv", phase)
    if phase in ("stress", "all"):
        generate(STRESS, prev.REGRESSION, REGRESSION)
    if phase in ("dev", "all"):
        web = generate(DEV, prev.CHECK, RESULTS)
    if phase in ("test", "all"):
        for path in (REGRESSION, RESULTS):
            frame = pd.read_csv(path)
            assert (
                not frame.loc[frame.policy == POLICY, ["burned", "zero", "depleted"]]
                .to_numpy()
                .any()
            )
        generate(HOLDOUT, CONTROL, CHECK)
    if phase == "publish":
        with ProcessPoolExecutor(HP["workers"]) as pool:
            web = [entry for _, _, batch, _, _ in pool.map(simulate, REPLAY) for entry in batch]
    if phase in ("publish", "all"):
        publish_web(web)
