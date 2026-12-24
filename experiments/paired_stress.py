"""Post-hoc SLA contrasts across matched seeds, preserving the locked primary analysis."""

import csv
import gzip
import statistics as st
from collections import defaultdict
from itertools import product
from .study.check import DOCS, get, verify_study
from .study.stats import paired_stats, holm
import json


def compare():
    verify_study(json.loads((DOCS.parent / "case_backlog.json").read_bytes()))
    metrics = ("otif_pp", "cost", "switches")
    cfg = get("design.json")
    observations = defaultdict(list)
    with gzip.open(DOCS / "panel.csv.gz", "rt", encoding="utf8") as f:
        for row in csv.DictReader(f):
            if row["method"] not in ("full", "no_interrupt", "no_hysteresis"):
                continue
            key = (int(row["fleet"]), int(row["stress"]), row["method"], int(row["seed"]))
            score = 100 * float(row["ontime"]) / float(row["shipments"])
            for metric, value in zip(
                metrics, (score, float(row["cost"]), float(row["switches"])), strict=True
            ):
                observations[key + (metric,)].append(value)
    assert len(observations) == 3 * 4 * 3 * 30 * 3
    assert all(len(values) == 12 for values in observations.values())
    report = {}
    for fleet, idx, arm, metric in product(
        cfg["trucks"], range(4), ("no_interrupt", "no_hysteresis"), metrics
    ):

        def seed_means(method):
            return [
                st.fmean(observations[fleet, idx, method, seed, metric])
                for seed in range(410001, 410031)
            ]

        full, off = seed_means("full"), seed_means(arm)
        effect = paired_stats(full, off) if metric == "otif_pp" else paired_stats(off, full)
        report[fleet, idx, arm, metric] = effect
    # Include even the all-zero contrasts in the multiplicity correction.
    holm(report)
    return [
        dict(
            fleet=k[0],
            scenario=cfg["scenarios"][k[1]],
            removed=k[2],
            metric=k[3],
            n=v["n"],
            benefit_full=v["savings"],
            sd=v["sd"],
            low=v["ci95"][0],
            high=v["ci95"][1],
            p=v["p"],
            p_holm=v["p_holm"],
            wins=v["wins"],
            losses=v["losses"],
        )
        for k, v in report.items()
    ]


if __name__ == "__main__":
    result = compare()
    dest = DOCS.parent / "analysis" / "stress.csv"
    with dest.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
    print("Contrasts", len(result))
    for r in result:
        if r["metric"] == "otif_pp":
            print(
                r["fleet"],
                r["scenario"],
                r["removed"],
                *(round(r[k], 5) for k in ("benefit_full", "low", "high", "p_holm")),
            )
