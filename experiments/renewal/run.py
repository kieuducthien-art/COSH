"""Reproducible, resumable evaluation. Raw samples stay outside the web site."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import itertools
import json
import os
import platform
import time

import numba
import numpy as np
from ..study import plant as s
from ..study.ablate import technical
from ..study.runner import check_panel, digest, sources, verify_release
from .kernel import simulate
from .policy import HEAD_ONLY

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "design.json").read_bytes())
ARMS = PLAN["arms"]
PARAMS = tuple(PLAN["policy"][k] for k in ("price_weight", "wait_weight", "max_share"))
MODERN = {
    "candidate": s.FULL,
    "local": s.LOCAL,
    "time_wide": s.DIST,
    "head_only": HEAD_ONLY,
    "no_critic": s.NO_CRITIC,
    "no_hysteresis": s.NO_HYST,
    "no_interrupt": s.NO_INTERRUPT,
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def hash_file(path):
    data = path.read_bytes()
    if path.suffix in {".json", ".py", ".csv", ".js", ".md"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def locked(cycle):
    files = [HERE / x for x in ("policy.py", "kernel.py", "design.json", "run.py")]
    files += [
        HERE.parent / "study" / x for x in ("ablate.py", "stats.py", "analyze.py", "scale.py")
    ]
    return dict(
        protocol=PLAN,
        cycle=cycle,
        first=PLAN["first"] + cycle * PLAN["seeds"],
        sources={
            **sources(),
            **{str(f.relative_to(HERE.parent).as_posix()): hash_file(f) for f in files},
        },
        versions=[platform.python_version(), np.__version__, numba.__version__],
    )


def cases(cycle):
    first = PLAN["first"] + cycle * PLAN["seeds"]
    return itertools.product(range(first, first + PLAN["seeds"]), PLAN["fleets"], range(4))


def run_arm(data, name, prior=None):
    if name == "time_only":
        return technical(*data, s.FULL)
    if name in MODERN:
        if prior is None:
            return simulate(*data, MODERN[name], *PARAMS)
        return simulate(*data, MODERN[name], *PARAMS, -1, prior)
    return s.run_panel(*data, s.ARMS.index(name))


def validate(out, hist, logs, order):
    check_panel(out, hist)
    require(
        sorted(order) == list(range(len(ARMS))) and out.shape == (12, 12, len(s.KEYS)),
        "arm coverage",
    )
    require(logs.shape == (len(ARMS), 60, 12, 13) and np.isfinite(logs).all(), "round coverage")
    require(
        np.all(logs[:, -1, :, 1] == out[:, :, s.COMPLETIONS])
        and np.all(np.diff(logs[:, :, :, 1], axis=1) >= 0),
        "ACK",
    )
    require(np.all(out[:, :, s.INTERRUPTS] == out[0, :, s.INTERRUPTS]), "unmatched fault")
    require(np.all(out[:, :, s.N_A : s.N_C + 1] == out[0, :, s.N_A : s.N_C + 1]), "unmatched OTIF")
    require(
        np.all(out[0, :, s.ADAPT] == 60) and np.all(out[0, :, s.BYTES] == 60 * 288), "round count"
    )
    actual = (
        out[:, :, s.FEE]
        + out[:, :, s.OPERATIONS]
        + 12 * out[:, :, s.OPEN]
        + out[:, :, s.TRAINED] * 0.00005
        + out[:, :, s.BYTES] * 0.000001
    )
    require(np.allclose(actual, out[:, :, s.PAID], rtol=0, atol=1e-7), "economic settlement")


def run_cell(directory, key, prior=None):
    seed, fleet, shock = key
    filename = directory / f"{seed}-{fleet}-{shock}.npz"
    data = s.scenario(seed, shock, fleet)
    fingerprint = digest(data)
    order = np.random.default_rng([seed, fleet, shock, 271]).permutation(len(ARMS))
    if filename.exists():
        with np.load(filename, allow_pickle=False) as z:
            require(
                str(z["inputs"]) == fingerprint and np.array_equal(z["order"], order), "bad resume"
            )
            validate(z["out"], z["hist"], z["logs"], z["order"])
        return
    logs = np.zeros((len(ARMS), 60, 12, 13))
    results = [None] * len(ARMS)
    for i in order:
        out, log, hist, model = run_arm(data, ARMS[i], prior)
        logs[i, :, :, : log.shape[-1]] = log
        results[i] = (out, hist, model)
    require(fingerprint == digest(data), "mutated schedule")
    out, hist, models = map(np.stack, zip(*results))
    validate(out, hist, logs, order)
    require(
        np.array_equal(out[0, :, s.INTERRUPTS], np.count_nonzero(data[4], axis=(1, 2))),
        "incident loss",
    )
    partial = filename.with_suffix(".partial")
    with partial.open("wb") as f:
        np.savez_compressed(
            f, inputs=fingerprint, order=order, out=out, hist=hist, logs=logs, models=models
        )
    os.replace(partial, filename)


def evaluate(directory, cycle, workers, prior=None):
    require(__debug__ and 1 <= workers <= 6 and cycle >= 0, "invalid runtime")
    require((cycle == 0) == (prior is None), "missing or premature warm start")
    verify_release()
    directory.mkdir(parents=True, exist_ok=True)
    spec = locked(cycle)
    spec["prior"] = None if prior is None else digest([prior])
    lock = directory / "lock.json"
    if lock.exists():
        require(json.loads(lock.read_bytes()) == spec, "source or prior drift")
    else:
        require(not list(directory.glob("*.npz")), "unlocked archive")
        with lock.open("x", encoding="utf8") as f:
            json.dump(spec, f, indent=2)
    jobs = list(cases(cycle))
    t = time.monotonic()
    missing = [k for k in jobs if not (directory / ("%s-%s-%s.npz" % k)).exists()]
    if missing:
        print("compiling", len(missing), "remaining", flush=True)
        warm = s.scenario(90009, 1, 10, days=1, sites=12)
        for method in ("time_only", "full", "candidate"):
            run_arm(warm, method, prior)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, _ in enumerate(pool.map(lambda key: run_cell(directory, key, prior), jobs), 1):
            if i % 12 == 0:
                print("cycle", cycle, i, "/", len(jobs), round(time.monotonic() - t, 1), flush=True)
    require(locked(cycle)["sources"] == spec["sources"], "changed during run")
    return spec
