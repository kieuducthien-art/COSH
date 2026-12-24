"""Read-only research queue. This module cannot edit policies or send commands."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/orchestration"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read():
    return json.loads((DOCS / "case_backlog.json").read_bytes())


def select(book):
    require(book["schema"] == 2 and book["scope"] == "simulation_only", "Invalid scope")
    tasks = book["tasks"]
    require(
        [t["id"] for t in tasks] == [f"R{i:02}" for i in range(13)], "Missing or reordered task"
    )
    active = []
    ready = []
    done = set()
    dependencies = [[], *[["R%02d" % i] for i in range(9)], ["R07"], ["R08"], ["R08", "R10"]]
    for t, deps in zip(tasks, dependencies, strict=True):
        idx = t["id"]
        require(
            deps == t["depends_on"] and t["optional"] == (idx in ("R09", "R11")),
            idx + " dependencies",
        )
        require(
            all(
                t.get(k)
                for k in (
                    "acceptance",
                    "hypothesis",
                    "control",
                    "critic",
                    "falsifier",
                    "artifact",
                    "owner",
                    "work",
                    "input",
                )
            ),
            idx + " incomplete protocol",
        )
        state = t["status"]
        require(state in ("todo", "blocked", "doing", "done"), idx + " invalid state")
        allowed = set(deps) <= done and (not t["optional"] or t.get("data_ready") is True)
        if state in ("doing", "done"):
            require(allowed, idx + " premature")
        if state == "done":
            require(t["review"] == "PASS" and t["evidence"], idx + " missing approval")
            done.add(idx)
        elif state == "doing":
            active.append(t)
        elif state == "todo" and allowed and not t["optional"]:
            ready.append(t)
    require(len(active) <= 1, "Only one task per cycle")
    return next(iter(active or ready), None)


def inspect(book):
    selected = select(book)
    hashes = json.loads((DOCS / "evidence/manifest.json").read_bytes())
    checked = set()
    for task in book["tasks"]:
        for path in task["evidence"]:
            f = (ROOT / path).resolve()
            require(
                f.is_relative_to(ROOT) and f.is_file() and f.stat().st_size > 0,
                "Missing evidence " + path,
            )
            if f.is_relative_to(DOCS / "evidence"):
                value = hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                require(hashes.get(path) == value, "Changed evidence " + path)
                checked.add(path)
    require(checked == set(hashes), "Evidence omitted")
    results = []
    if book["tasks"][7]["evidence"]:
        from experiments.verify_paired import verify

        for folder in ("R07", "R07/sensitivity"):
            r = verify(DOCS / "evidence" / folder)
            results.append({k: r[k] for k in ("pairs", "savings", "ci95", "verdict", "blockers")})
        # Keep the adverse findings for v1 and v2. Only a separate, locked
        # confirmation with the original rejection thresholds can clear v3.
        candidate = book["tasks"][7]
        if candidate.get("confirmation") == 3:
            folder = DOCS / "study/confirmation"
            r = verify(folder)
            config = json.loads((folder / "protocol.json").read_bytes())
            require(
                config["version"] == 3 and r["pairs"] == 360 and r["clusters"] == 120,
                "R07 sample size",
            )
            require(
                all(
                    hashlib.sha256((ROOT / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == d
                    for f, d in config["code"].items()
                ),
                "R07 code changed",
            )
            results.append({k: r[k] for k in ("pairs", "savings", "ci95", "verdict", "blockers")})
        require(
            candidate["status"] != "done"
            or (
                candidate.get("confirmation") == 3
                and not results[-1]["blockers"]
                and results[-1]["ci95"][0] > 0
            ),
            "R07 veto",
        )
    study = {}
    if any(t["status"] == "done" for t in book["tasks"][8:11]):
        from experiments.study.check import verify_study

        study = verify_study(book)
    return dict(
        scope=book["scope"],
        study=study,
        verified_files=len(checked),
        core_closed=book["tasks"][6]["status"] == "done",
        comparisons=results,
        task=selected,
        deploy=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-done",
        help="Fail if checkpoint is still open",
        choices=[f"R{i:02}" for i in range(13)],
    )
    args = parser.parse_args()
    book = read()
    report = inspect(book)
    # Windows pipes can be cp1252 even when the terminal itself supports Unicode.
    ascii_only = (sys.stdout.encoding or "").lower() not in ("utf-8", "utf8")
    print(json.dumps(report, indent=2, ensure_ascii=ascii_only))
    if args.require_done and book["tasks"][int(args.require_done[1:])]["status"] != "done":
        parser.exit(2, "OPEN " + args.require_done + "\n")


if __name__ == "__main__":
    main()
