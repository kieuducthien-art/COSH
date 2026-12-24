"""Supplementary one-factor ablation. The original design and its family are frozen."""

from concurrent.futures import ThreadPoolExecutor
from types import FunctionType
from pathlib import Path
import csv
import hashlib
import json
import sys
import numpy as np
from numba import njit
from .plant import (
    forecast,
    run_panel,
    FULL,
    LATEST,
    KEYS,
    CFG,
    scenario,
    PAID,
    OPEN,
    LOSS_A,
    LOSS_C,
)
from .runner import check_panel, sources, digest
from .analyze import safe, write
from .stats import paired_stats
from .calibrate import DOCS
from .scale import quantile


@njit
def time_only(rows, remaining, head, last, now, lane_free, dock_ready, model, arm, sector, theta):
    # Same shortlist, forecast, hysteresis, FL, validation gate and physical costs.
    best = head
    top = -1e30
    first = 0.0
    seen = 0
    for i in range(head, last + 1):
        if remaining[i] <= 0:
            continue
        eta = forecast(model, int(rows[i, 3]), rows[i, 5])
        score = -eta - max(0.0, lane_free[int(rows[i, 2])] - now)
        if not seen:
            first = score
        if score > top:
            best, top = i, score
        seen += 1
        if seen == 8:
            break
    if best != head and top - first <= theta * max(1.0, abs(first)):
        return head
    return best


def with_score(score):
    # Give the identical event kernel an isolated global namespace. No mutation.
    fn = run_panel.py_func
    clone = FunctionType(
        fn.__code__,
        dict(fn.__globals__, shortlist=score),
        fn.__name__,
        fn.__defaults__,
        fn.__closure__,
    )
    return njit(nogil=True)(clone)


technical = with_score(time_only)


def compare(job):
    folder, row = job
    seed, fleet, stress = (int(row[k]) for k in ("seed", "fleet", "stress"))
    path = folder / f"{seed}-{fleet}-{stress}.npz"
    safe(hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"])
    data = scenario(seed, stress, fleet)
    safe(digest(data) == row["inputs"])
    base, log, hist, weights = run_panel(*data, FULL)
    check_panel(base, hist)
    with np.load(path, allow_pickle=False) as z:
        safe(np.array_equal(np.delete(base, LATEST, 1), np.delete(z["out"][FULL], LATEST, 1)))
        safe(np.array_equal(log, z["log"][FULL]) and np.array_equal(weights, z["weights"][FULL]))
    x, _, h, _ = technical(*data, FULL)
    check_panel(x, h)
    safe(digest(data) == row["inputs"])
    return (
        base,
        x,
        [
            dict(
                seed=seed,
                fleet=fleet,
                stress=stress,
                site=site,
                inputs=row["inputs"],
                p95_ms=quantile(h[i], 0.95),
                p99_ms=quantile(h[i], 0.99),
                **dict(zip(KEYS, x[i].tolist())),
            )
            for i, site in enumerate(CFG["sites"])
        ],
    )


def main(folder):
    safe(json.loads((folder / "run.json").read_bytes())["sources"] == sources())
    with (DOCS / "runs.csv").open() as f:
        jobs = [(folder, r) for r in csv.DictReader(f)]
    safe(len(jobs) == 360)
    compare(jobs[0])
    with ThreadPoolExecutor(max_workers=3) as pool:
        base, x, rows = zip(*pool.map(compare, jobs))
    base, x = np.stack(base), np.stack(x)
    write("time_only.csv", [row for group in rows for row in group])

    def means(y):
        return y[:, :, PAID].reshape(30, -1).mean(axis=1)

    effect = paired_stats(means(x), means(base))
    result = dict(
        kind="exploratory",
        full_replayed=len(jobs),
        timing_excluded=["max_ms", "hist"],
        extra_backlog=int((base[..., OPEN] > x[..., OPEN]).sum()),
        worse_site_customers=int(
            ((base[..., LOSS_A : LOSS_C + 1] - x[..., LOSS_A : LOSS_C + 1]).sum(axis=0) > 0).sum()
        ),
        effect=effect,
        deploy=False,
    )
    (DOCS / "ablation.json").write_bytes(
        (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
    )
    print(result)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
