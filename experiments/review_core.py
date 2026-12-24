"""Reproduce R03–R06 evidence on fresh twins, isolated from previous paper results."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import runpy
import sys
import subprocess

from src.orchestration.controls import examples
from src.orchestration.economics import choose, paired, shocks
from src.orchestration.recovery import options
from src.orchestration.runtime import Twin
from src.orchestration.governance import measure

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/orchestration"
CASES = {
    "R03": "test_impact",
    "R04": "test_recovery_options",
    "R05": "test_marginal_loss",
    "R06": "test_commit",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False, sort_keys=True), file=out)


def read(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines()]


def evidence(task, folder):
    f = runpy.run_path(str(ROOT / "tests" / (CASES[task] + ".py")))
    rows = []
    if task == "R03":
        schedule = f["trace"]()
        for label, inputs in [
            ("incident", schedule),
            ("control", {t: b for t, b in schedule.items() if b[0][0] not in ("block", "sensor")}),
        ]:
            t = f["replay"](inputs)
            for e in t.bus.tap:
                if e["topic"] in (
                    "interrupt",
                    "duplicate_input",
                    "brake",
                    "impact_update",
                    "incident_closed",
                    "pickup",
                    "staged",
                    "settled",
                ):
                    rows.append(dict(arm=label, **e))
            metrics = asdict(measure(t, Twin()))
            print(label, metrics, [(r["job"], r["t"]) for r in t.bus.tap if r["topic"] == "staged"])
            rows.append(dict(arm=label, metrics=metrics))
        name = "incidents.jsonl"
    elif task == "R04":
        rows = list(f["catalogue"]())
        for r in rows:
            print(r["condition"], len(r["proposals"]))
        name = "options.jsonl"
    elif task == "R05":
        t = f["setup"]()
        plans, _ = options(t, float("inf"))
        rows = examples()
        for arm in ("pallet", "shipment"):
            scores = paired(t, plans, shocks(t), arm)
            best = choose(t, plans, scores)
            rows.append(
                dict(
                    unit="twin",
                    arm=arm,
                    scenarios=[asdict(s) for s in shocks(t)],
                    best=asdict(best),
                    candidates=scores,
                )
            )
            print(arm, len(scores), best, scores[plans.index(best)]["expected"])
        name = "decision.jsonl"
    else:
        for case in ("ok", "wan", "lan", "late", "lost", "change", "stale"):
            t = f["simulate"](case)
            for e in t.bus.tap:
                if e["topic"] in (
                    "commit",
                    "eta_proposal",
                    "award",
                    "cancel",
                    "network",
                    "wan",
                    "sensor",
                ):
                    rows.append(dict(case=case, **e))
            rows.append(
                dict(
                    case=case,
                    topic="review",
                    locks=t.zone.locks,
                    version=t.plan_version,
                    owner=[e.name for e in t.edges.values() if e.order],
                    violations=t.violations,
                )
            )
        name = "commit_log.jsonl"
    return name, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=CASES)
    parser.add_argument("--out", type=Path, required=True, help="New evidence directory")
    args = parser.parse_args()
    require(sys.flags.optimize == 0, "Do not disable fixture assertions")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    case = args.task
    cmd = [
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-q",
        "tests/" + CASES[case] + ".py",
        "tests/test_shipment_ledger.py",
        "tests/test_orchestration.py",
        "tests/test_orchestration_cases.py",
        "tests/test_orchestration_stream.py",
    ]
    run = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    (out / "pytest.txt").write_text(run.stdout + run.stderr, encoding="utf8")
    require(run.returncode == 0, "Regression failed. See pytest.txt")
    name, rows = evidence(case, out)
    write(out / name, rows)
    old = DOCS / "evidence" / case / name
    status = "NEW" if not old.exists() else ("PASS" if read(old) == read(out / name) else "REVISE")
    inputs = [
        *sorted((ROOT / "src/orchestration").glob("*.py")),
        ROOT / "tests" / (CASES[case] + ".py"),
        DOCS / "evidence/R03/input.jsonl",
        Path(__file__).resolve(),
    ]
    write(
        out / "review.jsonl",
        [
            dict(
                task=case,
                status=status,
                rows=len(rows),
                regression=run.stdout.strip().splitlines()[-1],
                sha256={
                    f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in inputs
                },
            )
        ],
    )
    print(case, status)
    require(status != "REVISE", "Investigate changed evidence before updating the baseline")


if __name__ == "__main__":
    main()
