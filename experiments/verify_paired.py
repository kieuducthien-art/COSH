"""Reconcile R07 source pairs, configuration, latency samples and decisions without new draws."""

import csv
import hashlib
import json
import math
import argparse
from pathlib import Path

from .paired_shipments import PROTOCOL, schedule, summarize, quantile, shift

LOCKS = {
    3: "9984afb3de87745682c19559951be88b1506bd42b78b88d1528829be44531262",
    1: "65786b9b9550cdbd569d8038f4f6a97175ff905259e08ea5974675484e499e30",
    2: "dd8dd163b693516c5c84a2e5bfcdd16a46ee92baa98d2a7220e3fa36b50bc0bc",
}


def check(condition, why):
    if not condition:
        raise ValueError(why)


def verify(folder, replay=False):
    raw = (folder / "protocol.json").read_bytes()
    config = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    check(digest == LOCKS.get(config["version"]), "Protocol changed")
    times = json.loads((folder / "latency.json").read_bytes())
    check(
        set(times) == set(config["arms"])
        and all(math.isfinite(t) and t >= 0 for v in times.values() for t in v),
        "Invalid timing data",
    )
    pending = {
        (split, day, shock, arm)
        for split in ("development", "holdout")
        for day in range(config[split]["first"], config[split]["first"] + config[split]["days"])
        for shock in config["shocks"]
        for arm in times
    }
    offsets = {arm: 0 for arm in times}
    rows = []
    with (folder / "paired.csv").open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            for k, v in row.items():
                if k not in ("split", "arm", "shock", "inputs"):
                    row[k] = float(v) if k in ("cost", "sla", "p95_ms", "p99_ms") else int(v)
                    check(math.isfinite(row[k]) and row[k] >= 0, "Invalid row")
            key = tuple(row[k] for k in ("split", "day", "shock", "arm"))
            check(key in pending, "Unexpected or duplicate cell")
            pending.remove(key)
            split, day, shock, arm = key
            inputs, service = schedule(day, shock)
            info = [inputs, service, config[split]["bypass"], config["budget_ms"]]
            check(
                row["inputs"]
                == hashlib.sha256(json.dumps(info, sort_keys=True).encode()).hexdigest()
                and service == row["service_ms"],
                "Inputs changed",
            )
            check(
                row["completed"] + row["outstanding"] == 3
                and row["calls"] > 0
                and row["terminal"] == 12 * row["outstanding"]
                and row["sla"] + row["terminal"] <= row["cost"]
                and max(row["otif_A"], row["otif_B"]) <= 1,
                "Inconsistent accounting",
            )
            if split == "holdout":
                start = offsets[arm]
                offsets[arm] += row["calls"]
                values = times[arm][start : offsets[arm]]
                check(
                    len(values) == row["calls"]
                    and all(
                        round(quantile(values, q / 100), 4) == row[f"p{q}_ms"] for q in (95, 99)
                    ),
                    "Unmatched timing",
                )
            if replay:
                other, _ = shift(config, *key)
                check(
                    all(other[k] == row[k] for k in row if k not in ("p95_ms", "p99_ms")),
                    f"Different replay {key}",
                )
            rows.append(row)
    check(
        not pending and all(len(times[k]) == n for k, n in offsets.items()),
        "Missing rows or surplus samples",
    )
    report = summarize(config, rows, times)
    report["protocol_sha256"] = digest
    stored = json.loads((folder / "summary.json").read_bytes())
    check(
        json.dumps(stored, sort_keys=True) == json.dumps(report, sort_keys=True)
        or close(stored, report),
        "Summary disagrees with observations",
    )
    return report


def close(a, b):
    # Python 3.12 changed floating-point summation. Keep categorical gates exact.
    if isinstance(b, dict):
        return (
            isinstance(a, dict)
            and a.keys() == b.keys()
            and all(close(a[k], v) for k, v in b.items())
        )
    if isinstance(b, list):
        return isinstance(a, list) and len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(b, float):
        return isinstance(a, (float, int)) and math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-12)
    return a == b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=PROTOCOL.parent)
    parser.add_argument(
        "--replay", action="store_true", help="Recompute all non-timing values on fresh twins"
    )
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.replay), indent=2))
