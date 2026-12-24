"""Independent, held-out domain challenge. No target contributes to the federation."""

import csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from ..study import plant as s
from ..study.stats import paired_stats
from .run import require, PARAMS, simulate, digest


def challenge(seed):
    x = s.scenario(seed, 2, 30, days=7)
    data = (*x[:4], x[4][:, :20].copy(), x[5])
    inputs = digest(data)

    def run(arm, site):
        # Cold start is mandatory here even after a successful warm-start cycle.
        return simulate(*data, arm, *PARAMS, site)

    local, _, _, _ = run(s.LOCAL, -1)
    pairs = []
    for site in range(12):
        out, log, _, _ = run(s.FULL, site)
        require(
            out[site, s.BYTES] == 80 * 128 and np.all(np.delete(out[:, s.BYTES], site) == 80 * 288),
            "target contributed to global model",
        )
        require(np.all(log[:, site, 8] <= log[:, site, 5] + 1e-10), "transfer loss")
        require(
            np.array_equal(out[site, s.N_A : s.N_C + 1], local[site, s.N_A : s.N_C + 1]),
            "target cohort",
        )
        for arm, z in (("local", local[site]), ("candidate", out[site])):
            require(np.isfinite(z).all() and z[s.ADAPT] == 80, "target coverage")
            pairs.append(
                dict(
                    seed=seed,
                    site=s.CFG["sites"][site],
                    arm=arm,
                    inputs=inputs,
                    **dict(zip(s.KEYS, z.tolist())),
                )
            )
    require(inputs == digest(data), "changed target schedule")
    return pairs


def run_challenge(directory: Path, cycle, workers):
    first = 870001 + cycle * 10
    path = directory / "transfer.csv"
    # Only a complete set can enter inference. Recompute if no receipt exists.
    if not path.exists():
        initial = challenge(first)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            data = initial + [
                r for group in pool.map(challenge, range(first + 1, first + 10)) for r in group
            ]
        temp = path.with_suffix(".part")
        with temp.open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, list(data[0]))
            w.writeheader()
            w.writerows(data)
        temp.replace(path)
    return read_transfer(path, cycle)


def read_transfer(path, cycle):
    with path.open(encoding="utf8") as f:
        data = list(csv.DictReader(f))
    first = 870001 + cycle * 10
    require(
        [(int(r["seed"]), r["site"], r["arm"]) for r in data]
        == [
            (seed, site, method)
            for seed in range(first, first + 10)
            for site in s.CFG["sites"]
            for method in ("local", "candidate")
        ],
        "transfer coverage",
    )
    require(
        all(len({r["inputs"] for r in data[n : n + 24]}) == 1 for n in range(0, len(data), 24)),
        "transfer fingerprint",
    )
    x = np.array([[float(r[k]) for k in s.KEYS] for r in data]).reshape(10, 12, 2, -1)
    base, test = x[:, :, 0], x[:, :, 1]
    require(
        np.isfinite(x).all()
        and np.all(x >= 0)
        and np.all(x[..., s.ADAPT] == 80)
        and np.all(test[..., s.BYTES] == 80 * 128)
        and np.all(base[..., s.BYTES] == 0)
        and np.array_equal(base[..., s.N_A : s.N_C + 1], test[..., s.N_A : s.N_C + 1]),
        "transfer data",
    )
    effects = (base[:, :, s.PAID] - test[:, :, s.PAID]).mean(axis=0)
    stats = paired_stats(base[:, :, s.PAID].mean(axis=1), test[:, :, s.PAID].mean(axis=1))
    return dict(
        **stats,
        sites=12,
        syncs=80,
        site_savings=effects.tolist(),
        worst_site=s.CFG["sites"][int(effects.argmin())],
        worst_savings=float(effects.min()),
        extra_backlog=int((test[..., s.OPEN] > base[..., s.OPEN]).sum()),
        worse_customers=int(
            (
                (test[..., s.LOSS_A : s.LOSS_C + 1] - base[..., s.LOSS_A : s.LOSS_C + 1]).sum(
                    axis=0
                )
                > 0
            ).sum()
        ),
        errors=int(x[..., s.INVALID].sum() + x[..., s.DEADLINE].sum()),
    )
