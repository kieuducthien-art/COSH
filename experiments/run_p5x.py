"""Matched policy trials. Use cached controls only after matching each key."""

from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from experiments.compare_p5w import paired_effects

import pandas as pd
from experiments.controls_p5x import DEV, HOLDOUT, STRESS, REFERENCES, CONTROL, prev
from experiments.run_p5v import audit as verify
from experiments.audit_p5s import trip_end
from experiments.train_p5x import HP, ROOT, POLICY, VALID, initial, ranking, run, make_case
from experiments.tune_p5x import variants
from experiments.publish_bundles import publish

RESULTS = ROOT / "results/p5x_accept.csv"
CHECK = ROOT / "results/p5x_holdout.csv"
ABLATION = ROOT / "results/p5x_ablation.csv"
REGRESSION = ROOT / "results/p5x_regression.csv"
AUDIT = ROOT / "results/p5x_audit.csv"
KEY, TRIPS, overview = prev.KEY, prev.TRIPS, prev.overview
PAIR = {prev.POLICY, POLICY}
POLICIES = REFERENCES | {POLICY}
REPLAY = DEV[:20]
FRESH = DEV[:30]


def evaluate(c, networks=None, profile="final"):
    m = bool(c.incoming)
    # Reproduce historical safety trials without changing the production checkpoint.
    selected = HP["selected_x"] if profile in ("final", "witness") else [5, 11]
    hp = dict(
        variants(m)[selected[int(m)]],
        crosscheck_x=profile != "trial",
        late_guard_x=profile == "final" and m,
    )
    return run(c, hp, networks)[0]


def annotate(data):
    """Credit a stop only in this trip. Fill earns credit at the shelf, pick at drop."""
    counts = dict(accepted=0, fulfilled=0, high=0, high_done=0, low=0, low_done=0)
    outcomes = []
    for t, i, slot, tail, first, connection, delay, cost, value, launch in data["admissions"]:
        bot = data["robots"][i]
        frames = bot["frames"]
        end = trip_end(frames, t, data.get("dock"))
        delivered = frames[end][1] == "drop"
        done = [
            p
            for u, kind, p, _ in bot["events"]
            if t < u <= end and (kind == "fill" or kind == "pick" and delivered)
        ]
        success = done[:1] == [slot]
        outcomes.append([end, success, done[: 1 + len(tail)] == [slot, *tail]])
        if launch:
            counts["accepted"] += 1
            counts["fulfilled"] += int(success)
            band = "high" if first >= 0.8 else "low"
            counts[band] += 1
            counts[band + "_done"] += int(success)
    data["outcomes"] = outcomes
    return counts


def safety_trial(job):
    seed, profile = job
    case = make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        rows.append(evaluate(case, profile=profile)["metrics"])
    return rows


def repeat_trials():
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for profile in ("trial", "crossing", "witness"):
            for group, seeds in (("accept", DEV), ("regression", STRESS)):
                jobs = [(s, profile) for s in seeds]
                data = pd.DataFrame(row for rows in pool.map(safety_trial, jobs) for row in rows)
                data.to_csv(ROOT / f"results/p5x_{group}_{profile}.csv", index=False)


def simulate(seed):
    c = make_case(seed)
    rows, ab, web, audit = [], [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        counts = annotate(data)
        rows.append(data["metrics"])
        if seed in HOLDOUT:
            record = verify(c, data)
            audit.append({k: record[k] for k in KEY + prev.PREVIOUS_FIELDS} | counts)
        if seed in FRESH:
            frozen = evaluate(c, initial())["metrics"]
            ab.extend([data["metrics"], dict(frozen, policy="5X frozen 5W")])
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
            web.append((m, scene, prev.evaluate(c), data))
    return rows, ab, web, audit


def generate(seeds, source, path):
    columns = [[], [], [], []]
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for n, part in enumerate(pool.map(simulate, seeds), 1):
            for field, values in zip(columns, part):
                field.extend(values)
            if n % 50 == 0:
                print(path.name, n, flush=True)
    rows, ab, web, audit = columns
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

    effects = paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY)
    effects.to_csv(ROOT / "results/p5x_paired.csv", index=False)
    (ROOT / "docs/accept-stats.js").write_text(
        "const acceptStats = " + json.dumps(effects.to_dict("records"), allow_nan=False) + ";\n",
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
        prefix="accept",
        selected=int(ranking(pd.read_csv(VALID)).index[0]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "phase",
        choices=["trials", "stress", "dev", "test", "publish", "all"],
        default="all",
        nargs="?",
    )
    phase = parser.parse_args().phase
    assert set(HOLDOUT).isdisjoint(set(DEV) | set(STRESS))
    if phase == "trials":
        repeat_trials()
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
            web = [entry for _, _, batch, _ in pool.map(simulate, REPLAY) for entry in batch]
    if phase in ("publish", "all"):
        publish_web(web)
