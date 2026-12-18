"""Independent three-robot experiments and browser data for stage 5AC."""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

from experiments.compare_p5w import paired_effects
from experiments.controls_p5ac import DEV, HOLDOUT, STRESS, REFERENCES, CONTROL, prev
from experiments.controls_p5ac import BASE_MOVES, REFERENCE
from experiments.run_p5v import AUDIT_FIELDS, audit as verify
from experiments.train_p5ac import HP, ROOT, POLICY, VALID, initial, ranking, run, make_case
from experiments.tune_p5ac import variants
from experiments.publish_bundles import publish

RESULTS = ROOT / "results/p5ac_handoff.csv"
CHECK = ROOT / "results/p5ac_holdout.csv"
ABLATION = ROOT / "results/p5ac_ablation.csv"
REGRESSION = ROOT / "results/p5ac_regression.csv"
AUDIT = ROOT / "results/p5ac_audit.csv"
ORDERS = ROOT / "results/p5ac_orders.csv"
TRANSFERS = ROOT / "results/p5ac_transfers.csv"
KEY, TRIPS, overview = prev.KEY, prev.TRIPS, prev.overview
PAIR = {prev.POLICY, POLICY}
POLICIES = REFERENCES | {POLICY}
REPLAY = DEV[:20]
FRESH = DEV[:30]


def profile(c):
    return HP["selected_ac"][int(bool(c.incoming))]


def evaluate(c, networks=None):
    hp = dict(variants(bool(c.incoming))[profile(c)], guard_ac=True)
    return run(c, hp, networks)[0]


def review(data):
    rows, logs = prev.review(data)
    for move in logs:
        assert move["eligible"] and move["net"] > 0
    return rows, logs


def simulate(seed):
    c = make_case(seed)
    rows, ab, web, audits, orders, logs = [], [], [], [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        rows.append(data["metrics"])
        if seed in HOLDOUT or seed in REPLAY:
            entries, moves = review(data)
            if seed in HOLDOUT:
                record = verify(c, data)
                audits.append(
                    {k: record[k] for k in KEY + AUDIT_FIELDS}
                    | dict(
                        rejected=len(data["rejected"]),
                        transfers=len(moves),
                        fulfilled=sum(x["delivered"] > 0 for x in moves),
                        recovered=sum(x["delivered"] for x in moves),
                    )
                )
                orders.extend(entries)
                logs.extend(moves)
        if seed in FRESH:
            hp = dict(variants(m)[profile(c)], guard_ac=True, boost_ac=False)
            ab.append(dict(run(c, hp)[0]["metrics"], policy="5AC no boost"))
            ab.extend(
                [data["metrics"], dict(evaluate(c, initial())["metrics"], policy="5AC frozen 5AB")]
            )
        if seed in REPLAY:
            scene = dict(
                seed=seed,
                fire="near",
                goods=c.goods,
                blasts=c.fire.blasts,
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
            prev.review(base)
            web.append((m, scene, base, data))
    return rows, ab, web, audits, orders, logs


def generate(seeds, source, path):
    columns = [[] for _ in range(6)]
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for n, batch in enumerate(pool.map(simulate, seeds), 1):
            for out, values in zip(columns, batch, strict=True):
                out.extend(values)
            if n % 50 == 0:
                print(path.name, n, flush=True)
    rows, ab, web, audits, orders, logs = columns
    df = pd.DataFrame(rows)
    src = pd.read_csv(source)
    ref = src[src.policy.isin(REFERENCES) & src.seed.isin(seeds)]
    full = pd.concat([df, ref[df.columns]], ignore_index=True)
    assert (
        set(ref.policy) == REFERENCES
        and len(full) == 8 * len(seeds)
        and not full.duplicated(KEY).any()
    )
    assert full.groupby(KEY[:2]).distance.nunique().eq(1).all()
    assert full.groupby("seed")[["blasts", "chain"]].nunique().eq(1).all().all()
    assert full.distance.between(13, 18).all()
    full.to_csv(path, index=False)
    if ab:
        pd.DataFrame(ab).to_csv(ABLATION, index=False)
    if audits:
        pd.DataFrame(audits).to_csv(AUDIT, index=False)
        pd.DataFrame(orders).to_csv(ORDERS, index=False)
        pd.DataFrame(logs).to_csv(TRANSFERS, index=False)
    print(
        df.groupby("mixed")[
            ["delivered", "fills", "mana_used", "total", "empty_returns", "burned", "zero"]
        ]
        .sum()
        .to_string()
    )
    failures = df.loc[
        (df.burned + df.zero + df.unfinished) > 0,
        ["seed", "mixed", "distance", "burned", "zero", "unfinished"],
    ]
    assert failures.empty, failures
    return web


def publish_web(web):
    effects = paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY)
    effects.to_csv(ROOT / "results/p5ac_paired.csv", index=False)
    comparison = compare(pd.read_csv(ORDERS))
    comparison.to_csv(ROOT / "results/p5ac_chains.csv", index=False)
    audit = pd.read_csv(AUDIT)
    baseline = pd.read_csv(BASE_MOVES)
    stats = []
    for mode, d in (("all", audit), ("pick", audit[~audit.mixed]), ("mixed", audit[audit.mixed])):
        b = baseline if mode == "all" else baseline[baseline.mixed == (mode == "mixed")]
        stats.append(
            dict(
                mode=mode,
                before=len(b),
                completed=int(b.delivered.gt(0).sum()),
                points=int(b.delivered.sum()),
                rejected=int(d.rejected.sum()),
                **{k: int(d[k].sum()) for k in ("transfers", "fulfilled", "recovered")},
            )
        )
    output = {
        "handoffStats": effects.to_dict("records"),
        "handoffComparison": comparison.to_dict("records"),
        "handoffCounts": stats,
    }
    (ROOT / "docs/sprint-stats.js").write_text(
        "".join(
            f"const {key} = {json.dumps(value, allow_nan=False)};\n"
            for key, value in output.items()
        ),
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
        prefix="sprint",
        selected=int(ranking(pd.read_csv(VALID)).index[0]),
    )


def compare(df):
    base = pd.read_csv(REFERENCE)
    rows = []
    for policy, d in (("5AB", base), ("5AC", df)):
        for mode, subset in [("all", d), ("pick", d[~d.mixed]), ("mixed", d[d.mixed])]:
            for length in (0, 2, 3):
                x = subset[subset.length == length] if length else subset[subset.length > 1]
                rows.append(
                    dict(
                        policy=policy,
                        mode=mode,
                        length=length,
                        plans=len(x),
                        first=int(x.prefix.gt(0).sum()),
                        partial=int(((x.prefix > 0) & (x.prefix < x.length)).sum()),
                        complete=int(x.prefix.eq(x.length).sum()),
                    )
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "phase", choices=["dev", "stress", "test", "publish", "all"], default="all", nargs="?"
    )
    phase = parser.parse_args().phase
    if phase in ("dev", "all"):
        web = generate(DEV, CONTROL, RESULTS)
    if phase in ("stress", "all"):
        generate(STRESS, CONTROL, REGRESSION)
    if phase in ("test", "all"):
        generate(HOLDOUT, CONTROL, CHECK)
    if phase == "publish":
        with ProcessPoolExecutor(HP["workers"]) as pool:
            web = [item for batch in pool.map(simulate, REPLAY) for item in batch[2]]
    if phase in ("publish", "all"):
        publish_web(web)
