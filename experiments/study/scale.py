"""Fixed-layout scaling and industry-specific R10 stress probes. Separate from primary panel."""

import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import numpy as np
from .plant import (
    CFG,
    PHYSICAL,
    LOCAL,
    ARMS,
    KEYS,
    run_panel,
    scenario,
    OPEN,
    INVALID,
    DEADLINE,
    COMPLETIONS,
)
from .calibrate import DOCS
from .runner import check_panel, verify_release

SECTORS = {"cold": 0, "ecom": 1, "fmcg": 3, "jit": 4}


def quantile(hist, f):
    n = hist.sum()
    if n == 0:
        raise ValueError("Empty time histogram")
    i = np.searchsorted(hist.cumsum(), np.ceil(f * n))
    if i >= 1024:
        raise ValueError("Overflow in latency quantile")
    return (int(i) + 1) * 0.0001


def requests():
    for seed in range(530001, 530011):
        for fleet in sorted(CFG["trucks"] + CFG["additional_scale"]):
            for stress in (0, 3):
                yield seed, fleet, stress, "anchor", 1, True
        for size, industry, layout in product(("sme", "large"), SECTORS, ("brown", "green")):
            yield (
                seed,
                10 if size == "sme" else 60,
                3,
                f"{size}-{industry}-{layout}",
                SECTORS[industry],
                layout == "brown",
            )


def probe(job):
    seed, fleet, shock, name, sector, tight = job
    data = scenario(seed, shock, fleet, sites=1, sector=sector, brown=tight)
    for_arm = []
    for arm in (PHYSICAL, LOCAL):
        out, _, lat, _ = run_panel(*data, arm)
        check_panel(out, lat)
        x = out[0]
        if x[OPEN] + x[COMPLETIONS] != 18000:
            raise RuntimeError("inventory")
        row = dict(
            seed=seed,
            fleet=fleet,
            stress=shock,
            case=name,
            arm=ARMS[arm],
            p95_ms=quantile(lat[0], 0.95),
            p99_ms=quantile(lat[0], 0.99),
            **dict(zip(KEYS, x.tolist())),
        )
        row["mechanics"] = (
            "unsupported" if x[INVALID] + x[DEADLINE] or x[COMPLETIONS] < 15000 else "supported"
        )
        for_arm.append(row)
    return for_arm


def main():
    import json

    verify_release()
    probe((320004, 10, 1, "warm", 1, True))
    with ThreadPoolExecutor(max_workers=2) as pool:
        data = [row for runs in pool.map(probe, requests()) for row in runs]
    with (DOCS / "scale.csv").open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)
    summary = {}
    for key in sorted({r["case"] for r in data}):
        if key == "anchor":
            continue
        subset = [r for r in data if r["case"] == key]
        summary[key] = dict(
            episodes=len(subset),
            fleet=subset[0]["fleet"],
            min_completed=min(r["completions"] for r in subset),
            max_p99_ms=max(r["p99_ms"] for r in subset),
            max_queue=max(r["max_queue"] for r in subset),
            status="supported"
            if all(r["mechanics"] == "supported" for r in subset)
            else "unsupported",
            scope="resource simulation only",
            production=False,
        )
    (DOCS / "case_coverage.json").write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    print(len(data), len(summary), sum(x["status"] == "supported" for x in summary.values()))


if __name__ == "__main__":
    main()
