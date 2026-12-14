"""Paired three-vehicle benchmark and timeline export for stage 5M."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from src.planners.rl_dqn.relay import RelayVehicle
from experiments.train_p5m import (
    ROOT,
    POLICY,
    HISTORY,
    VALID,
    CONTROL,
    initial,
    make_case,
    ranking,
    settings,
    previous,
)
from experiments.train_p5m import evaluate as simulate
from experiments.tune_p5m import TABLE
from experiments.large_p5m import LARGE, parameters

KEY = previous.KEY
RESULTS = ROOT / "results/p5m_relay.csv"
REGRESSION = ROOT / "results/p5m_regressions.csv"
STRESS = ROOT / "results/p5m_unseen.csv"
AUDIT = ROOT / "results/p5m_audit.csv"
ABLATION = ROOT / "results/p5m_ablation.csv"
FROZEN = "5M frozen 5L"
WEB = {m: ROOT / f"docs/relay-{label}.js" for m, label in [(True, "mixed"), (False, "pick")]}
frozen = lru_cache(maxsize=1)(initial)


def evaluate(case, z):
    return simulate(case, z, parameters(case, z), vehicle=RelayVehicle)


def probe(case, z):
    run = simulate(case, z, parameters(case, z), frozen(), RelayVehicle)
    run["metrics"]["policy"] = FROZEN
    return run


def timing(run):
    ticks = sorted(e[0] for r in run["robots"] for e in r["events"] if e[1] == "fill")
    assert len(ticks) == run["metrics"]["fills"]
    return dict(fill_end=ticks[-1] if len(ticks) == 6 else 360, half=sum(t <= 180 for t in ticks))


def shift(job):
    i, z, s, new = job
    case = make_case(i, z, s, True)
    cartons = case.incoming
    rows, runs, frozen_rows = [], [], []
    for m in (False, True):
        case.incoming = cartons if m else {}
        data = evaluate(case, z)
        row = data["metrics"].copy()
        ref = previous.evaluate(case, z, 3) if new or (z == "far" and m) else None
        if z == "far" and m:
            row.update(timing(data))
        rows.append(row)
        if ref:
            control = ref["metrics"].copy()
            if z == "far" and m:
                control.update(timing(ref))
            rows.append(control)
        if new and s >= settings()["stress_start"]:
            frozen_rows.extend([probe(case, z)["metrics"], row])
        elif s < 82000:
            runs.append(data)
    return rows, runs, frozen_rows


def overview(dashboard):
    rows = []
    for scope, part in [
        ("all", dashboard),
        ("new", dashboard[dashboard.seed >= settings()["stress_start"]]),
    ]:
        for (policy, m), group in part.groupby(["policy", "mixed"]):
            for fire in ["far", "near", "all"]:
                sample = group if fire == "all" else group[group.fire == fire]
                record = dict(
                    scope=scope,
                    policy=policy,
                    mixed=bool(m),
                    fire=fire,
                    count=len(sample),
                    g=float(sample.delivered.mean()),
                    f=float(sample.fills.mean()),
                    cartons=int(sample.fills.sum()),
                    burned=int(sample.burned.sum()),
                    minimum=int(sample.minimum.min()),
                    zero=int(sample.zero.sum()),
                    total=float(sample.total.mean()),
                )
                if fire == "far" and m:
                    record.update(
                        end=float(sample.fill_end.mean()),
                        half=float(sample.half.mean()),
                        complete=int(sample.fills.eq(6).sum()),
                    )
                rows.append(record)
    return rows


def publish(dashboard, runs, ablation):
    hp = settings()
    selected = int(ranking(pd.read_csv(VALID)).index[0])
    cols = KEY + ["total", "zero", "minimum", "idle", "burned", "fills", "delivered", "mana_used"]
    network = ablation.groupby(["fire", "mixed", "policy"], as_index=False)[
        ["delivered", "fills"]
    ].mean()
    for mixed in (True, False):
        archive = dashboard[(dashboard.mixed == mixed) & (dashboard.seed >= 82000)]
        fresh = archive.seed >= hp["stress_start"]
        payload = dict(
            policy=POLICY,
            runs=runs[mixed],
            selected=selected,
            overview=overview(dashboard),
            network=network.to_dict("records"),
            buffer=hp["buffer_ticks"],
            interval=hp["interval"],
            episodes=hp["episodes"],
            archive=archive.loc[~fresh, cols].to_dict("records"),
            unseen=archive.loc[fresh, cols].to_dict("records"),
        )
        WEB[mixed].write_text(
            "const relayData = "
            + json.dumps(payload, separators=(",", ":"), allow_nan=False)
            + ";\n",
            encoding="utf8",
        )


def controls():
    old = pd.concat([pd.read_csv(p) for p in (previous.RESULTS, previous.STRESS)])
    return old[(old.policy == previous.POLICY) & (old.robots == 3)]


def audit_shift(job):
    i, s, m = job
    return evaluate(make_case(i, "near", s, m), "near")["metrics"]


def merge(base, data):
    timed = data[data.policy == previous.POLICY].set_index(KEY).sort_index()
    reference = base.set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(reference.loc[timed.index], timed[reference.columns])
    enriched = reference.join(timed[["fill_end", "half"]]).reset_index()
    return pd.concat([enriched, data[data.policy == POLICY]], ignore_index=True).sort_values(KEY)


def generate(pilot=False):
    hp = settings()
    base = controls()
    seeds = sorted(map(int, base.seed.unique()))
    fresh = (
        [] if pilot else list(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    )
    regression = [] if pilot else list(range(hp["regression_start"], hp["regression_start"] + 30))
    assert set(seeds).isdisjoint(regression + fresh)
    assert set(regression).isdisjoint(fresh)
    for path in [HISTORY, VALID, CONTROL, TABLE, LARGE]:
        assert set(seeds + regression + fresh).isdisjoint(pd.read_csv(path).seed)
    jobs = [
        (i, z, s, s not in seeds)
        for s, i, z in product(seeds + regression + fresh, range(2), ("near", "far"))
    ]
    old, extra, ablation = [], [], []
    runs = {False: {}, True: {}}
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for job, (rows, replays, pairs) in zip(jobs, pool.map(shift, jobs)):
            for data in replays:
                row = data["metrics"]
                key = "/".join(str(row[k]) for k in ("width", "fire", "seed", "robots"))
                runs[row["mixed"]][key] = data
            (extra if job[-1] else old).extend(rows)
            if job[2] in fresh:
                ablation.extend(pairs)
            for row in rows:
                if row["burned"] or row["zero"] or row["minimum"] < 18:
                    print("Review", *[row[k] for k in KEY + ["burned", "minimum"]], flush=True)
            if (len(old) + len(extra)) % 160 == 0:
                print("Processed", len(old), len(extra), flush=True)
        if not pilot:
            start = hp["audit_start"]
            audit = product(range(2), range(start, start + hp["audit_seeds"]), (False, True))
            pd.DataFrame(pool.map(audit_shift, audit)).to_csv(AUDIT, index=False)
    main = merge(base, pd.DataFrame(old))
    main.to_csv(RESULTS, index=False)
    if pilot:
        return
    expanded = pd.DataFrame(extra).sort_values(KEY)
    again = expanded[expanded.seed.isin(regression)]
    again.to_csv(REGRESSION, index=False)
    unseen = expanded[expanded.seed.isin(fresh)]
    dashboard = pd.concat([main, again, unseen])
    assert not dashboard.duplicated(KEY).any()
    assert dashboard.groupby(KEY[:-1]).size().eq(2).all()
    unseen.to_csv(STRESS, index=False)
    ab = pd.DataFrame(ablation)[
        KEY + ["delivered", "fills", "total", "burned", "zero", "minimum"]
    ].sort_values(KEY)
    ab.to_csv(ABLATION, index=False)
    publish(dashboard, runs, ab)
    print(pd.DataFrame(overview(dashboard)).round(3).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true")
    generate(parser.parse_args().pilot)
