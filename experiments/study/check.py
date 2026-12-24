"""Verify the published, offline experiment with the standard library alone."""

import csv
import gzip
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/orchestration/study"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def get(name):
    return json.loads((DOCS / name).read_bytes())


def rows(name):
    with (DOCS / name).open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream)


def digest(path):
    raw = path.read_bytes()
    return hashlib.sha256(raw if path.suffix == ".gz" else raw.replace(b"\r\n", b"\n")).hexdigest()


def verify_study(book):
    manifest = get("manifest.json")
    check(manifest["version"] == 1, "Unknown panel version")
    for name, expected in manifest["files"].items():
        path = (ROOT / name).resolve()
        check(path.is_relative_to(ROOT) and digest(path) == expected, "Changed study file " + name)
    for k in (8, 9, 10):
        paths = set(book["tasks"][k]["evidence"])
        check(
            paths == set(manifest["evidence"][str(k)]) and paths <= manifest["files"].keys(),
            "Study evidence omitted",
        )
    model = get("local_model.json")
    check(model["scope"] == "shadow_only" and len(model["models"]) == 12, "R08 scope")
    enabled = 0
    for records in model["models"].values():
        for shift in ("0", "1", "5", "20"):
            fit = records[shift]
            v, c = fit["validation"], fit["control"]
            allow = (
                min(fit["supported_counts"]) >= 24
                and v["brier"] < c["brier"]
                and v["cost"] < 0.97 * c["cost"]
                and all(v[f"otif_{i}"] >= c[f"otif_{i}"] for i in range(3))
            )
            check(allow == fit["enabled_in_shadow"], "R08 validation")
            enabled += int(allow and shift == "20")
    transfer, panel = get("commissioning.json"), get("inference.json")
    check(
        not transfer["deploy"] and not panel["deploy"] and not get("ablation.json")["deploy"],
        "No promotion",
    )
    check(
        transfer["seeds"] == 10 and transfer["controls"]["local"]["worst_savings"] < 0,
        "R09 veto required",
    )
    check(
        panel["episodes"] == 51840
        and panel["unique_site_streams"] == 4320
        and panel["min_completed"] >= 15000
        and panel["harmful_accepted"] == 0
        and panel["observed_violations"] == panel["timeouts"] == 0,
        "R10 integrity",
    )
    check(
        len(get("case_coverage.json")) == 16 and get("ablation.json")["full_replayed"] == 360,
        "R10 coverage",
    )
    return dict(
        files=len(manifest["files"]),
        shadow_sites=enabled,
        episodes=panel["episodes"],
        decision="retain_local",
    )


def accounting(r):
    def v(k):
        return float(r[k])

    check(
        v("completions") + v("outstanding") == 18000
        and v("completions") == v("served")
        and v("reservations") == 2 * v("dispatched"),
        "Inventory",
    )
    check(
        sum(v("orders_" + c) for c in "ABC")
        == v("shipments")
        == v("ontime") + sum(v("miss_" + c) for c in "ABC"),
        "OTIF",
    )
    paid = (
        v("penalty")
        + v("operation")
        + 12 * v("outstanding")
        + 1e-6 * v("bytes")
        + 5e-5 * v("train_n")
    )
    check(math.isclose(paid, v("cost"), rel_tol=0, abs_tol=1e-7), "Cost")


def panel_check():
    cfg = get("design.json")
    stats = get("inference.json")
    expected = itertools.product(
        range(410001, 410031), (10, 30, 60), range(4), cfg["methods"], cfg["sites"]
    )
    runs = {
        (int(r["seed"]), int(r["fleet"]), int(r["stress"])): r["inputs"] for r in rows("runs.csv")
    }
    check(len(runs) == 360, "Missing run")
    totals = defaultdict(list)
    complete = 0
    cohort = {}
    with gzip.open(DOCS / "panel.csv.gz", "rt", newline="", encoding="utf8") as stream:
        for key, r in zip(expected, csv.DictReader(stream), strict=True):
            check(
                key == (int(r["seed"]), int(r["fleet"]), int(r["stress"]), r["method"], r["site"])
                and r["inputs_sha256"] == runs[key[:3]],
                "Unmatched schedule",
            )
            accounting(r)
            sig = tuple(r[k] for k in ("faults", "orders_A", "orders_B", "orders_C", "not_due"))
            if key[3] == "full":
                cohort[key[4]] = sig
                check(float(r["updates"]) == 60 and float(r["bytes"]) == 17280, "FL rounds")
            check(sig == cohort[key[4]], "Unmatched faults or cohort")
            totals[key[0], key[3]].append(float(r["cost"]))
            complete += int(float(r["completions"]))
    check(complete == stats["completed"], "ACK total")
    for arm, result in stats["comparisons"].items():
        delta = [fmean(totals[s, arm]) - fmean(totals[s, "full"]) for s in range(410001, 410031)]
        check(
            math.isclose(fmean(delta), result["savings"], abs_tol=1e-7)
            and math.isclose(stdev(delta), result["sd"], abs_tol=1e-7),
            "Seed statistics",
        )
    for name, n in (
        ("time_only", 4320),
        ("scale", 640),
        ("transfer", 480),
        ("convergence", 360),
        ("calibration", 144),
    ):
        data = list(rows(name + ".csv"))
        check(len(data) == n, "Missing data " + name)
        if name in ("time_only", "scale"):
            for r in data:
                accounting(r)
        elif name == "transfer":
            expected = set(
                itertools.product(
                    range(610001, 610011),
                    cfg["sites"],
                    ("local", "pretrain_tune", "personalized", "fedavg"),
                )
            )
            check(
                expected == {(int(r["seed"]), r["site"], r["arm"]) for r in data},
                "Transfer mismatch",
            )
            check(
                all(
                    float(r["bytes"]) == 10240
                    for r in data
                    if r["arm"] in ("fedavg", "personalized")
                ),
                "Target sent data",
            )
    print("PASS panel, cohorts, accounting, transfer and seed statistics", complete)


if __name__ == "__main__":
    print(verify_study(json.loads((DOCS.parent / "case_backlog.json").read_bytes())))
    panel_check()
