"""Independent block-level paired analysis, summaries and study integrity checks."""

from pathlib import Path
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import numpy as np
from .runner import sources, check_panel
from .calibrate import DOCS
from .stats import paired_stats, holm
from .plant import (
    CFG,
    KEYS,
    ARMS,
    PAID,
    FEE,
    OPEN,
    ONTIME,
    ORDERS,
    PICKED,
    CHARGES,
    POWER,
    INTERRUPTS,
    SWITCH,
    QUEUE,
    WAIT,
    INVALID,
    DEADLINE,
    LATEST,
    MAE,
    BRIER,
    NFORECAST,
    LOSS_A,
    LOSS_C,
    N_A,
    N_C,
    TRAINED,
    VETO,
    BYTES,
    OPERATIONS,
    REPAIRED,
    ADAPT,
    PREDICTED,
    COMPLETIONS,
    FULL,
    LOCAL,
    NO_CRITIC,
    FEDAVG,
    NO_HYST,
    NO_INTERRUPT,
)
from .scale import quantile


def write(name, rows):
    with (DOCS / name).open("x", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def safe(value):
    if not value:
        raise ValueError("Panel evidence failed")


def summarize(x, h):
    den = x[:, ORDERS].sum()
    costs = x[:, PAID]
    tail = np.sort(costs)[-int(np.ceil(0.05 * len(x))) :]
    return dict(
        n=len(x),
        mean=costs.mean(),
        sd=costs.std(ddof=1),
        cvar95=tail.mean(),
        cost_per_pallet=costs.sum() / x[:, COMPLETIONS].sum(),
        penalty=x[:, FEE].mean(),
        otif=x[:, ONTIME].sum() / den,
        outstanding=x[:, OPEN].mean(),
        min_completed=x[:, COMPLETIONS].min(),
        **{
            f"otif_{k}": 1 - x[:, LOSS_A + i].sum() / x[:, N_A + i].sum()
            for i, k in enumerate("ABC")
        },
        p95_ms=quantile(h, 0.95),
        p99_ms=quantile(h, 0.99),
        max_ms=x[:, LATEST].max(),
        timeouts=x[:, DEADLINE].sum(),
        violations=x[:, INVALID].sum(),
        charges=x[:, CHARGES].mean(),
        energy=x[:, POWER].mean(),
        faults=x[:, INTERRUPTS].mean(),
        switches=x[:, SWITCH].mean(),
        wait=x[:, WAIT].sum() / x[:, PICKED].sum(),
        max_queue=x[:, QUEUE].max(),
        recovery=x[:, REPAIRED].sum() / max(1, x[:, INTERRUPTS].sum()),
        mae=x[:, MAE].sum() / x[:, NFORECAST].sum(),
        brier=x[:, BRIER].sum() / x[:, PREDICTED].sum(),
        updates=x[:, ADAPT].mean(),
        vetoes=x[:, VETO].mean(),
        bytes=x[:, BYTES].mean(),
    )


def analyze(folder):
    lock = json.loads((folder / "run.json").read_bytes())
    safe(
        lock["mode"] == "locked"
        and lock["sources"] == sources()
        and lock["count"] == 30
        and lock["arms"] == ARMS
    )
    allx = []
    keys = []
    runs = []
    curves = np.zeros((12, 60, 9))
    hists = np.zeros((12, 12, 1025), dtype=np.int64)
    veto = negative = accepted = 0
    paths = list(folder.glob("*.npz"))
    safe(len(paths) == 360)
    with (
        gzip.GzipFile(str(DOCS / "panel.csv.gz"), "xb", mtime=0, compresslevel=6) as packed,
        io.TextIOWrapper(packed, encoding="utf8", newline="") as stream,
    ):
        writer = csv.writer(stream)
        writer.writerow(
            [
                "seed",
                "fleet",
                "stress",
                "method",
                "site",
                "inputs_sha256",
                "p95_ms",
                "p99_ms",
                *KEYS,
            ]
        )
        for d, fleet, shock in itertools.product(range(30), CFG["trucks"], range(4)):
            seed = CFG["holdout_first"] + d
            path = folder / f"{seed}-{fleet}-{shock}.npz"
            with np.load(path) as zipdata:
                x = zipdata["out"]
                log = zipdata["log"]
                hist = zipdata["hist"]
                fingerprint = str(zipdata["fingerprint"])
                order = zipdata["order"].tolist()
            check_panel(x, hist)
            safe(
                x.shape == (12, 12, len(KEYS))
                and log.shape == (12, 60, 12, 9)
                and sorted(order) == list(range(12))
            )
            safe(
                np.array_equal(log[:, -1, :, 1], x[:, :, COMPLETIONS])
                and np.all(np.diff(log[:, :, :, 1], axis=1) >= 0)
            )
            safe(np.all(x[FULL, :, ADAPT] == 60) and np.all(x[FULL, :, BYTES] == 17280))
            safe(np.all(x[:, :, INTERRUPTS] == x[0, :, INTERRUPTS]))
            safe(np.all(x[:, :, N_A : N_C + 1] == x[0, :, N_A : N_C + 1]))
            recomputed = (
                x[:, :, FEE]
                + x[:, :, OPERATIONS]
                + 12 * x[:, :, OPEN]
                + 0.000001 * x[:, :, BYTES]
                + 0.00005 * x[:, :, TRAINED]
            )
            safe(np.allclose(recomputed, x[:, :, PAID], rtol=0, atol=1e-7))
            worse = log[FULL, :, :, 6] > log[FULL, :, :, 5]
            blocked = log[FULL, :, :, 7].astype(bool)
            negative += int(worse.sum())
            veto += int(blocked.sum())
            accepted += int((worse & ~blocked).sum())
            curves += log.sum(axis=2)
            hists[:, CFG["trucks"].index(fleet) * 4 + shock] += hist.sum(axis=1)
            runs.append(
                dict(
                    seed=seed,
                    fleet=fleet,
                    stress=shock,
                    inputs=fingerprint,
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    order="-".join(map(str, order)),
                )
            )
            allx.append(x)
            keys.append((seed, fleet, shock))
            for arm, method in enumerate(ARMS):
                for site, name in enumerate(CFG["sites"]):
                    h = hist[arm, site]
                    writer.writerow(
                        [
                            seed,
                            fleet,
                            shock,
                            method,
                            name,
                            fingerprint,
                            quantile(h, 0.95),
                            quantile(h, 0.99),
                            *x[arm, site],
                        ]
                    )
    safe(accepted == 0)
    cube = np.stack(allx).reshape(30, 3, 4, 12, 12, len(KEYS))
    safe(np.all(cube[:, :, :, FULL, :, INVALID] == 0))
    averages = cube[:, :, :, :, :, PAID].mean(axis=(1, 2, 4))
    family = holm(
        {
            method: paired_stats(averages[:, arm], averages[:, FULL])
            for arm, method in enumerate(ARMS)
            if arm != FULL
        }
    )
    reviews = {}
    for arm, name in enumerate(ARMS):
        if arm == FULL:
            continue
        base = cube[:, :, :, arm]
        policy = cube[:, :, :, FULL]
        per_site = (base[..., PAID] - policy[..., PAID]).mean(axis=(0, 1, 2))
        losses = (policy[..., LOSS_A : LOSS_C + 1] - base[..., LOSS_A : LOSS_C + 1]).sum(
            axis=(0, 1, 2)
        )
        reviews[name] = dict(
            worst_site=CFG["sites"][int(per_site.argmin())],
            worst_savings=float(per_site.min()),
            sites_worse=int((per_site < 0).sum()),
            extra_backlog_pairs=int((policy[..., OPEN] > base[..., OPEN]).sum()),
            worse_site_customers=int((losses > 0).sum()),
            saving_fraction=float(1 - policy[..., PAID].mean() / base[..., PAID].mean()),
        )
    summaries = []
    cells = []
    for arm, method in enumerate(ARMS):
        base = cube[:, :, :, arm].reshape(-1, len(KEYS))
        summaries.append(dict(method=method, **summarize(base, hists[arm].sum(axis=0))))
        for i, fleet in enumerate(CFG["trucks"]):
            for j, shock in enumerate(CFG["scenarios"]):
                cells.append(
                    dict(
                        method=method,
                        fleet=fleet,
                        scenario=shock,
                        **summarize(
                            cube[:, i, j, arm].reshape(-1, len(KEYS)), hists[arm, i * 4 + j]
                        ),
                    )
                )
    detail = []
    for arm in range(len(ARMS)):
        for i, site in enumerate(CFG["sites"]):
            x = cube[:, :, :, arm, i]
            detail.append(
                dict(
                    site=site,
                    method=ARMS[arm],
                    episodes=x[..., PAID].size,
                    mean_cost=x[..., PAID].mean(),
                    mean_completed=x[..., COMPLETIONS].mean(),
                    min_completed=x[..., COMPLETIONS].min(),
                    otif=x[..., ONTIME].sum() / x[..., ORDERS].sum(),
                    **{
                        f"otif_{k}": 1 - x[..., LOSS_A + j].sum() / x[..., N_A + j].sum()
                        for j, k in enumerate("ABC")
                    },
                )
            )
    curve = []
    for arm in [FULL, NO_CRITIC, LOCAL, FEDAVG, NO_HYST, NO_INTERRUPT]:
        for r in range(60):
            v = curves[arm, r] / 4320.0
            curve.append(
                dict(
                    method=ARMS[arm],
                    round=r + 1,
                    hour=(r + 1) * 2,
                    operation=v[0],
                    ack=v[1],
                    switch=v[2],
                    faults=v[3],
                    n=v[4],
                    local_loss=v[5],
                    candidate_loss=v[6],
                    veto_rate=v[7],
                    active_loss=v[8],
                )
            )
    write("runs.csv", runs)
    write("summary.csv", summaries)
    write("cells.csv", cells)
    write("sites.csv", detail)
    write("convergence.csv", curve)
    write(
        "seed_means.csv",
        [
            dict(seed=d + CFG["holdout_first"], **dict(zip(ARMS, v.tolist())))
            for d, v in enumerate(averages)
        ],
    )
    summary = dict(
        lock=lock,
        episodes=int(cube[..., PAID].size),
        arrivals=int(18000 * cube[..., PAID].size),
        unique_site_streams=4320,
        min_completed=int(cube[..., COMPLETIONS].min()),
        max_completed=int(cube[..., COMPLETIONS].max()),
        under_15000=int((cube[..., COMPLETIONS] < 15000).sum()),
        minimum_site_mean=float(min(row["mean_completed"] for row in detail)),
        completed=int(cube[..., COMPLETIONS].sum()),
        observed_violations=int(cube[..., INVALID].sum()),
        timeouts=int(cube[..., DEADLINE].sum()),
        comparisons=family,
        guardrails=reviews,
        negative=negative,
        blocked=veto,
        harmful_accepted=accepted,
        deploy=False,
    )
    (DOCS / "inference.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False), encoding="utf8"
    )
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k not in ["lock", "comparisons", "guardrails"]}
        )
    )
    print("full vs local", family["local"], reviews["local"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    analyze(parser.parse_args().folder)
