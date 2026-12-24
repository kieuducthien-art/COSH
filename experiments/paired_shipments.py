"""R07. Matched synthetic 3PL shifts. Estimate on held-out days, cluster by day."""

import argparse
import csv
import hashlib
import json
from math import ceil
from pathlib import Path
from random import Random
from statistics import fmean

from src.orchestration.runtime import Twin
from src.orchestration.governance import measure

PROTOCOL = Path(__file__).resolve().parents[1] / "docs/orchestration/evidence/R07/protocol.json"


def schedule(seed, shock):
    rng = Random(seed)
    arrivals = {}

    def add(at, topic, **payload):
        arrivals.setdefault(at, []).append((topic, payload))

    # A needs two pallets, B one. Both clients use D and compete for VNA.
    for group, keys in (("A", ["a", "c"]), ("B", ["b"])):
        due = rng.choice([9500, 10500, 12500, 14500, 16500, 18500])
        fee = rng.choice([90, 120, 180, 240])
        add(
            0,
            "contract",
            shipment=group,
            customer=group,
            dock="D",
            cutoff=due,
            required={k: "P" + k for k in keys},
            partial=False,
            miss_fee=fee,
            short_fee=10,
        )
        for key in keys:
            add(
                0,
                "order",
                key=key,
                aisle="DRY" if key == "c" else "VNA",
                due=due,
                penalty=fee / len(keys),
            )
    release = rng.choice([3500, 4500, 5500])
    if shock == "vna":
        add(500, "block", cell="VNA", active=True, reason="manual_vehicle")
        add(release, "block", cell="VNA", active=False, reason="manual_vehicle")
    elif shock == "failure":
        add(500, "sensor", truck="A", fault=True)
        add(release, "sensor", truck="A", fault=False)
    elif shock != "normal":
        raise ValueError(shock)
    return arrivals, rng.choice([1000, 1500, 2000])


def quantile(values, q):
    return sorted(values)[max(0, ceil(len(values) * q) - 1)]


def shift(protocol, split, seed, shock, arm):
    inputs, service = schedule(seed, shock)
    bypass = protocol[split]["bypass"]
    twin = Twin(bypass=bypass, pricing=protocol["arms"][arm], budget_ms=protocol["budget_ms"])
    fingerprint = hashlib.sha256(
        json.dumps([inputs, service, bypass, twin.budget_ms], sort_keys=True).encode()
    ).hexdigest()
    next_slot = 0
    while twin.now < protocol["duration_ms"]:
        batch = list(inputs.get(twin.now, ()))
        # Endogenous FIFO service. Do not give either solver future loading times.
        if twin.now >= next_slot:
            queue = [
                (at, s.shipment, p)
                for s in twin.ledger.shipments.values()
                if not s.closed
                for p, at in s.staged.items()
                if p not in s.loaded and at + service <= twin.now
            ]
            if queue:
                _, sid, pallet = min(queue)
                batch.append(("loaded", dict(shipment=sid, pallet=pallet)))
                next_slot = twin.now + service
        twin.tick(batch)
        if len({e.position for e in twin.edges.values()}) != 3:
            raise ValueError("collision")
        if any(
            e.order and twin.zone.locks.get(e.order.aisle) != e.name for e in twin.edges.values()
        ):
            raise ValueError("reservation lost")
    actual = measure(twin, Twin())
    decisions = [e for e in twin.bus.tap if e["topic"] == "decision"]
    settled = {e["shipment"]: e for e in twin.bus.tap if e["topic"] == "settled"}
    if set(settled) != {"A", "B"} or any(
        e["topic"] in ("rejected_input", "worker_error") for e in twin.bus.tap
    ):
        raise ValueError("Incomplete ledger")
    if abs(actual.cost - twin.cost - actual.outstanding * protocol["terminal_per_pallet"]) > 1e-7:
        raise ValueError("Cost reconciliation failed")
    latency = [d["wall_ms"] for d in decisions]
    row = dict(
        split=split,
        day=seed,
        shock=shock,
        arm=arm,
        inputs=fingerprint,
        service_ms=service,
        cost=round(actual.cost, 8),
        sla=actual.sla,
        terminal=12 * actual.outstanding,
        outstanding=actual.outstanding,
        completed=actual.completed,
        violations=actual.violations,
        otif_A=int(settled["A"]["reason"] == "full"),
        otif_B=int(settled["B"]["reason"] == "full"),
        calls=len(decisions),
        timeouts=sum(d["timed_out"] for d in decisions),
        releases=sum(e["topic"] == "cancel" for e in twin.bus.tap),
        p95_ms=round(quantile(latency, 0.95), 4),
        p99_ms=round(quantile(latency, 0.99), 4),
    )
    return row, latency


def summarize(protocol, rows, latencies):
    pairs = {}
    for r in rows:
        if r["split"] != "holdout":
            continue
        pair = pairs.setdefault((r["day"], r["shock"]), {})
        if r["arm"] in pair:
            raise ValueError("Duplicate arm")
        pair[r["arm"]] = r
    h = protocol["holdout"]
    if set(pairs) != {
        (d, s) for d in range(h["first"], h["first"] + h["days"]) for s in protocol["shocks"]
    }:
        raise ValueError("Missing holdout cell")
    daily = {}
    blockers = set()
    for (day, shock), pair in pairs.items():
        if set(pair) != {"B1", "B3"} or pair["B1"]["inputs"] != pair["B3"]["inputs"]:
            raise ValueError("Unmatched controls")
        a, b = pair["B1"], pair["B3"]
        daily.setdefault(day, []).append(a["cost"] - b["cost"])
        if b["outstanding"] - a["outstanding"] > protocol["max_extra_backlog_per_pair"]:
            blockers.add("extra_backlog")
        if max(a["violations"], b["violations"]) > protocol["max_violations"]:
            blockers.add("safety")
        if a["timeouts"] + b["timeouts"]:
            blockers.add("incomplete_search")
    config = protocol["bootstrap"]
    rng = Random(config["seed"])
    values = [fmean(v) for v in daily.values()]
    boot = [fmean(rng.choices(values, k=len(values))) for _ in range(config["draws"])]
    ci = [quantile(boot, q) for q in config["percentiles"]]
    if ci[0] <= 0:
        blockers.add("lower_bound")
    summary = {}
    for arm in ("B1", "B3"):
        data = [p[arm] for p in pairs.values()]
        costs = sorted(r["cost"] for r in data)
        summary[arm] = {
            k: fmean(r[k] for r in data)
            for k in ("cost", "sla", "outstanding", "otif_A", "otif_B", "releases")
        }
        summary[arm].update(
            tail_5_mean=fmean(costs[-ceil(len(costs) * 0.05) :]),
            p95_ms=quantile(latencies[arm], 0.95),
            p99_ms=quantile(latencies[arm], 0.99),
            violations=sum(r["violations"] for r in data),
            timeouts=sum(r["timeouts"] for r in data),
        )
        if summary[arm]["p99_ms"] > protocol["budget_ms"]:
            blockers.add("latency")
    for key in ("otif_A", "otif_B"):
        if summary["B3"][key] - summary["B1"][key] < protocol["min_customer_otif_delta"]:
            blockers.add("service_" + key)
    by_shock = {
        s: fmean(p["B1"]["cost"] - p["B3"]["cost"] for (_, k), p in pairs.items() if k == s)
        for s in protocol["shocks"]
    }
    return dict(
        arms=summary,
        pairs=len(pairs),
        clusters=len(daily),
        savings=fmean(values),
        ci95=ci,
        by_shock=by_shock,
        blockers=sorted(blockers),
        verdict="inconclusive" if blockers else "supported_in_simulation",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    raw = args.protocol.read_bytes()
    config = json.loads(raw)
    all_rows = []
    latencies = {arm: [] for arm in config["arms"]}
    with (args.out / "paired.csv").open("x", newline="", encoding="utf8") as stream:
        for split in ("development", "holdout"):
            s = config[split]
            for seed in range(s["first"], s["first"] + s["days"]):
                for shock in config["shocks"]:
                    arms = list(config["arms"])
                    if seed % 2:
                        arms.reverse()
                    for arm in arms:
                        row, times = shift(config, split, seed, shock, arm)
                        if not all_rows:
                            writer = csv.DictWriter(stream, fieldnames=row.keys())
                            writer.writeheader()
                        writer.writerow(row)
                        all_rows.append(row)
                        if split == "holdout":
                            latencies[arm].extend(times)
                stream.flush()
                print(split, seed, len(all_rows), flush=True)
    summary = summarize(config, all_rows, latencies)
    summary["protocol_sha256"] = hashlib.sha256(raw).hexdigest()
    (args.out / "protocol.json").write_bytes(raw)
    for k, report in [("summary", summary), ("latency", latencies)]:
        (args.out / (k + ".json")).write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
