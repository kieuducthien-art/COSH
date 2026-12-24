"""Run consecutive training and evaluation cycles under a fail-closed research gate."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import numpy as np
from .run import evaluate, require, hash_file
from .analysis import analyze
from .transfer import run_challenge


def bounded(prior, fitted, anchor):
    """Max 10% per cycle and 25% from the first learned checkpoint, even for log pace."""
    require(prior.shape == fitted.shape == anchor.shape == (12, 4, 4), "invalid model shape")
    require(all(np.isfinite(m).all() for m in (prior, fitted, anchor)), "invalid model")
    low = np.maximum(prior - 0.1 * np.abs(prior), anchor - 0.25 * np.abs(anchor))
    high = np.minimum(prior + 0.1 * np.abs(prior), anchor + 0.25 * np.abs(anchor))
    require(np.all(low <= high), "drift")
    return np.clip(fitted, low, high)


def record(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(
        (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    )
    os.replace(tmp, path)


def verify_receipt(path):
    receipt = json.loads((path / "receipt.json").read_bytes())
    for file, expected in receipt["outputs"].items():
        require(Path(file).name == file and hash_file(path / file) == expected, "changed output")
    return receipt


def stage(directory, cycle, workers, prior):
    raw = directory / f"cycle-{cycle:03d}"
    output = raw / "published"
    # Recompute from locked raw data on resume. A stored decision alone cannot start a cycle.
    if output.exists():
        previous = verify_receipt(output)
    raw.mkdir(exist_ok=True, parents=True)
    sources = {p.name: hash_file(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    pin = raw / "controller.json"
    if pin.exists():
        require(json.loads(pin.read_bytes()) == sources, "changed controller")
    else:
        record(pin, sources)
    evaluate(raw, cycle, workers, prior)
    run_challenge(raw, cycle, workers)
    with tempfile.TemporaryDirectory(dir=raw) as scratch:
        tmp = Path(scratch)
        report, learned = analyze(raw, cycle, tmp)
        require(report["analysis"] == sources, "controller drift")
        manifest = dict(
            cycle=cycle,
            decision=report["decision"],
            deploy=False,
            outputs={f.name: hash_file(f) for f in sorted(tmp.iterdir())},
        )
        if output.exists():
            require(previous == manifest, "session changed, choose an independent run directory")
        else:
            record(tmp / "receipt.json", manifest)
            os.replace(tmp, output)
    verify_receipt(output)
    return report, learned


def train(directory, max_cycles, workers):
    require(1 <= max_cycles <= 100 and 1 <= workers <= 6, "invalid run budget")
    prior = anchor = None
    for cycle in range(max_cycles):
        report, learned = stage(directory, cycle, workers, prior)
        require(report["deploy"] is False, "no equipment access")
        print("cycle", cycle, report["decision"], report["blockers"], flush=True)
        if report["decision"] != "continue" or report["blockers"]:
            return "hold"
        if cycle == 0:
            anchor = learned.copy()
            prior = anchor.copy()
        else:
            prior = bounded(prior, learned, anchor)
        np.save(directory / f"accepted-{cycle:03d}.npy", prior, allow_pickle=False)
    return "budget"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--max-cycles", type=int, default=3)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--require-pass", action="store_true")
    args = p.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    lock = args.directory / "training.lock"
    # The lock is process-local to this run directory, including its raw archives.
    with lock.open("x") as f:
        f.write(str(os.getpid()))
    try:
        status = train(args.directory, args.max_cycles, args.workers)
    finally:
        lock.unlink()
    if status == "hold" and args.require_pass:
        p.exit(2, "HOLD\n")


if __name__ == "__main__":
    main()
