"""Audit the distributed aggregate and site rows without simulation hardware."""

import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np
from .run import ARMS, PLAN, locked, hash_file, cases, s, require
from .analysis import summarize
from .transfer import read_transfer
from .orchestrator import verify_receipt

PUBLIC = Path(__file__).resolve().parents[2] / "docs/research"


def audit(folder):
    receipt = verify_receipt(folder)
    report = json.loads((folder / "report.json").read_bytes())
    cycle = report["lock"]["cycle"]
    lock = locked(cycle)
    require(
        cycle == receipt["cycle"]
        and report["lock"]["sources"] == lock["sources"]
        and report["lock"]["protocol"] == PLAN
        and report["lock"]["first"] == lock["first"],
        "protocol changed",
    )
    for name, sha in report["analysis"].items():
        require(
            Path(name).name == name and hash_file(Path(__file__).parent / name) == sha,
            "analysis changed",
        )
    with (folder / "runs.csv").open(encoding="utf8") as f:
        runs = list(csv.DictReader(f))
    cube = np.empty((360, 12, 12, len(s.KEYS)))
    with gzip.open(folder / "panel.csv.gz", "rt", encoding="utf8") as f:
        rows = csv.DictReader(f)
        for r, (job, entry) in enumerate(zip(cases(cycle), runs, strict=True)):
            seed, fleet, idx = job
            expected = (seed, fleet, PLAN["stress"][idx])
            require(
                expected == tuple(int(entry[k]) for k in ("seed", "fleet", "stress")),
                "missing case",
            )
            require(sorted(map(int, entry["order"].split("-"))) == list(range(12)), "arm order")
            for i, arm in enumerate(ARMS):
                for j, site in enumerate(s.CFG["sites"]):
                    x = next(rows)
                    require(
                        expected == tuple(int(x[k]) for k in ("seed", "fleet", "stress"))
                        and x["site"] == site
                        and x["method"] == arm
                        and x["inputs"] == entry["inputs"],
                        "unpaired",
                    )
                    cube[r, i, j] = [float(x[k]) for k in s.KEYS]
        require(next(rows, None) is None, "extra rows")
    require(np.isfinite(cube).all() and np.all(cube >= 0), "invalid metrics")
    require(
        np.all(cube[..., s.COMPLETIONS] + cube[..., s.OPEN] == 18000)
        and np.all(cube[..., s.PICKED] * 2 == cube[..., s.RESERVATIONS])
        and np.all(cube[..., s.COMPLETIONS] == cube[..., s.USED]),
        "inventory",
    )
    require(np.all(cube[..., s.INTERRUPTS] == cube[:, 0:1, :, s.INTERRUPTS]), "fault mismatch")
    require(
        np.all(
            cube[..., s.ONTIME] + cube[..., s.LOSS_A : s.LOSS_C + 1].sum(axis=-1)
            == cube[..., s.ORDERS]
        )
        and np.all(cube[..., s.N_A : s.N_C + 1].sum(axis=-1) == cube[..., s.ORDERS]),
        "OTIF",
    )
    require(
        np.all(cube[:, 0, :, s.ADAPT] == 60) and np.all(cube[:, 0, :, s.BYTES] == 60 * 288),
        "missing training rounds",
    )
    actual = (
        cube[..., s.FEE]
        + cube[..., s.OPERATIONS]
        + 12 * cube[..., s.OPEN]
        + 0.00005 * cube[..., s.TRAINED]
        + 0.000001 * cube[..., s.BYTES]
    )
    require(np.allclose(actual, cube[..., s.PAID], atol=1e-7, rtol=0), "ledger drift")
    with (folder / "convergence.csv").open() as f:
        curve = [
            {k: int(v) if k == "round" else float(v) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    require(
        [row["round"] for row in curve] == list(range(1, 61))
        and all(
            row["active"] <= row["local"] + 1e-10 and 0.15 - 1e-12 <= row["theta"] <= 0.1875 + 1e-12
            for row in curve
        ),
        "invalid gate curve",
    )
    with (folder / "forecast.csv").open() as f:
        future = list(csv.DictReader(f))
    require(
        [
            (int(r["seed"]), int(r["test_seed"]), int(r["fleet"]), int(r["stress"]), r["site"])
            for r in future
        ]
        == [
            (seed, seed + 240000, fleet, PLAN["stress"][shock], site)
            for seed, fleet, shock in cases(cycle)
            for site in s.CFG["sites"]
        ],
        "test cohort",
    )
    same(
        report["independent_mae_s"],
        {
            k: float(np.mean([float(x[k]) for x in future]))
            for k in ("candidate", "local", "full", "time_only")
        },
    )
    transfer = read_transfer(folder / "transfer.csv", cycle)
    result, means, cells = summarize(
        cube.reshape(30, 3, 4, 12, 12, -1), transfer, report["harmful_updates"]
    )
    same(result, {k: report[k] for k in result})
    require(receipt["decision"] == result["decision"] and not receipt["deploy"], "receipt")
    with (folder / "seed_means.csv").open() as f:
        for i, (row, expected) in enumerate(zip(csv.DictReader(f), means, strict=True)):
            require(
                int(row["seed"]) == lock["first"] + i
                and np.allclose([float(row[a]) for a in ARMS], expected, rtol=0, atol=1e-7),
                "seed means",
            )
    with (folder / "cells.csv").open() as f:
        for row, expected in zip(csv.DictReader(f), cells, strict=True):
            same({k: v if k == "method" else float(v) for k, v in row.items()}, expected)
    js = (folder / "results.js").read_text("utf8").strip()
    require(js.startswith("window.COSH_RESULTS=") and js.endswith(";"), "dashboard")
    dashboard = json.loads(js.split("=", 1)[1][:-1])
    same(
        dashboard,
        dict(
            cells=cells,
            curve=curve,
            **{
                k: result[k]
                for k in (
                    "episodes",
                    "sites",
                    "days",
                    "rounds",
                    "seeds",
                    "decision",
                    "blockers",
                    "comparisons",
                )
            },
        ),
    )
    return result


def same(a, b):
    if isinstance(a, dict):
        require(a.keys() == b.keys(), "field set")
        for k, v in a.items():
            same(v, b[k])
    elif isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            same(x, y)
    elif isinstance(a, float):
        require(np.isclose(a, b, rtol=1e-9, atol=1e-10), "mismatched statistic")
    else:
        require(a == b, "mismatched data")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=PUBLIC)
    r = audit(p.parse_args().folder)
    print("Verified", r["episodes"], "episodes. Training:", r["decision"], "deploy:", r["deploy"])
