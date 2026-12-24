"""Execute the locked panel, without pooling repeated treatments as separate seeds."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
from pathlib import Path
import sys
import time
import numpy as np
import numba
from .calibrate import DOCS
from .plant import (
    CFG,
    ARMS,
    FULL,
    run_panel,
    scenario,
    DEADLINE,
    COMPLETIONS,
    OPEN,
    PICKED,
    RESERVATIONS,
    N_A,
    N_B,
    N_C,
    LOSS_A,
    LOSS_B,
    LOSS_C,
    ORDERS,
    ONTIME,
    INTERRUPTS,
)


def digest(data):
    h = hashlib.sha256()
    for x in data:
        h.update(x.tobytes())
    return h.hexdigest()


def sources():
    src = Path(__file__).parent
    paths = [src / f for f in ("plant.py", "forecast.py", "calibrate.py", "runner.py")]
    paths += [DOCS / "design.json", DOCS / "calibration.json", DOCS / "r07-v3.json"]
    return {
        p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in paths
    }


def verify_release():
    from src.orchestration.loop import inspect, read

    b = read()
    assert inspect(b)["comparisons"][-1]["verdict"] == "supported_in_simulation"
    if b["tasks"][7]["status"] != "done" or b["tasks"][8]["status"] != "done":
        raise ValueError("Earlier gate is still open")


def check_panel(out, hist, pallets=18000):
    if not np.isfinite(out).all() or (out < 0).any():
        raise ValueError("invalid metrics")
    if np.any(out[..., COMPLETIONS] + out[..., OPEN] != pallets) or np.any(
        out[..., PICKED] * 2 != out[..., RESERVATIONS]
    ):
        raise ValueError("inventory mismatch")
    if not np.array_equal(hist.sum(axis=-1), out[..., PICKED] + out[..., DEADLINE]):
        raise ValueError("timing coverage")
    if not np.array_equal(out[..., [N_A, N_B, N_C]].sum(axis=-1), out[..., ORDERS]):
        raise ValueError("order mismatch")
    if not np.array_equal(
        out[..., [LOSS_A, LOSS_B, LOSS_C]].sum(axis=-1) + out[..., ONTIME], out[..., ORDERS]
    ):
        raise ValueError("settlement mismatch")


def run_cell(job):
    seed, fleet, stress, dest = job
    path = dest / f"{seed}-{fleet}-{stress}.npz"
    if path.exists():
        with np.load(path) as z:
            check_panel(z["out"], z["hist"])
        return
    data = scenario(seed, stress, fleet)
    fingerprint = digest(data)
    order = np.random.default_rng([seed, fleet, stress, 73]).permutation(len(ARMS))
    results = [None] * len(ARMS)
    for arm in order:
        results[arm] = run_panel(*data, int(arm))
    if digest(data) != fingerprint:
        raise RuntimeError("Improper mutation of matched input")
    out, log, hist, weights = [np.stack(x) for x in zip(*results)]
    check_panel(out, hist)
    if not np.all(
        out[:, :, INTERRUPTS] == np.count_nonzero(data[4], axis=(1, 2))
    ) or not np.array_equal(log[:, -1, :, 1], out[:, :, COMPLETIONS]):
        raise ValueError("lost incident or early acknowledgement")
    tmp = path.with_suffix(".partial")
    with tmp.open("wb") as f:
        np.savez_compressed(
            f, out=out, log=log, hist=hist, weights=weights, fingerprint=fingerprint, order=order
        )
    tmp.replace(path)


def run(dest, workers, dev):
    if not __debug__:
        raise RuntimeError("Python assertions required")
    verify_release()
    first = CFG["development_first"] if dev else CFG["holdout_first"]
    count = 1 if dev else CFG["holdout_seeds"]
    plan = dict(
        sources=sources(),
        first=first,
        count=count,
        arms=ARMS,
        mode="development" if dev else "locked",
        versions=[sys.version, np.__version__, numba.__version__],
    )
    dest.mkdir(exist_ok=True, parents=True)
    lock = dest / "run.json"
    if lock.exists():
        if json.loads(lock.read_bytes()) != plan:
            raise ValueError("Use a new run directory. Code or design changed.")
    else:
        with lock.open("x", encoding="utf8") as f:
            json.dump(plan, f, indent=2)
    run_panel(*scenario(123, 0, 10, 1, 2), FULL)
    jobs = list(itertools.product(range(first, first + count), CFG["trucks"], range(4), [dest]))
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, _ in enumerate(pool.map(run_cell, jobs), 1):
            if i % 6 == 0:
                print(i, len(jobs), round(time.monotonic() - start, 2), flush=True)
    if sources() != plan["sources"]:
        raise RuntimeError("Source changed during run")
    print("completed", len(jobs), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--development", action="store_true")
    args = p.parse_args()
    run(args.directory, args.workers, args.development)
