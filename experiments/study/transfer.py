"""R09 commissioning. Twelve leave-one-site-out rotations with distinct seeds.
Only predictions are transferred, never event or customer records.
"""

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import json
import numpy as np
from .calibrate import DOCS
from .plant import (
    CFG,
    FULL,
    FEDAVG,
    LOCAL,
    KEYS,
    run_panel,
    scenario,
    BYTES,
    PAID,
    OPEN,
    N_A,
    N_C,
    LOSS_A,
    LOSS_C,
    TRAINED,
)
from .runner import verify_release
from .analyze import write
from .stats import paired_stats, holm


def history(seed):
    data = scenario(seed, 2, 30, days=7)
    # 20 complete shifts, across 6 days and 16 hours.
    return (*data[:4], data[4][:, :20].copy(), data[5])


def client_runs(seed):
    data = history(seed)
    rows = []
    first = perf_counter()
    out, _, _, _ = run_panel(*data, LOCAL)
    duration = perf_counter() - first
    priors = np.empty((12, 4, 4))
    # Independent synthetic pretraining, only from other domains.
    train = scenario(330000 + seed % 1000, 1, 30, days=5)
    train_out, _, _, source_weights = run_panel(*train, LOCAL)
    for s in range(12):
        priors[s] = np.delete(source_weights, s, axis=0).mean(axis=0)
        rows.append(
            dict(
                seed=seed,
                site=CFG["sites"][s],
                arm="local",
                seconds=duration,
                **dict(zip(KEYS, out[s].tolist())),
            )
        )
    first = perf_counter()
    tuned, _, _, _ = run_panel(*data, LOCAL, -1, priors)
    for s in range(12):
        tuned[s, BYTES] += 128
        tuned[s, PAID] += 128e-6 + np.delete(train_out[:, TRAINED], s).sum() * 0.00005 / 11
        rows.append(
            dict(
                seed=seed,
                site=CFG["sites"][s],
                arm="pretrain_tune",
                seconds=perf_counter() - first,
                **dict(zip(KEYS, tuned[s].tolist())),
            )
        )
    for s in range(12):
        for arm, label in ((FULL, "personalized"), (FEDAVG, "fedavg")):
            t = perf_counter()
            x, log, _, _ = run_panel(*data, arm, s)
            duration = perf_counter() - t
            if x[s, BYTES] != 80 * 128 or not np.all(np.delete(x[:, BYTES], s) == 80 * 288):
                raise ValueError("Target participated in aggregation")
            if arm == FULL and np.any((log[:, s, 6] > log[:, s, 5]) & (log[:, s, 7] == 0)):
                raise ValueError("Negative transfer not vetoed")
            rows.append(
                dict(
                    seed=seed,
                    site=CFG["sites"][s],
                    arm=label,
                    seconds=duration,
                    **dict(zip(KEYS, x[s].tolist())),
                )
            )
    return rows


def main():
    verify_release()
    if not (DOCS / "inference.json").is_file():
        raise RuntimeError("Missing panel results")
    warm = scenario(17, 1, 10, 1, 2)
    _, _, _, model = run_panel(*warm, LOCAL)
    run_panel(*warm, FULL, 0)
    run_panel(*warm, LOCAL, -1, model)
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = [r for result in pool.map(client_runs, range(610001, 610011)) for r in result]
    write("transfer.csv", rows)
    pair = {}
    for arm in ("local", "pretrain_tune", "personalized", "fedavg"):
        pair[arm] = np.array([[r[k] for k in KEYS] for r in rows if r["arm"] == arm]).reshape(
            10, 12, len(KEYS)
        )
    report = {}
    test = pair["personalized"]
    for arm, control in pair.items():
        if arm == "personalized":
            continue
        effect = (control[:, :, PAID] - test[:, :, PAID]).mean(axis=0)
        stats = paired_stats(control[:, :, PAID].mean(axis=1), test[:, :, PAID].mean(axis=1))
        if not np.array_equal(control[:, :, N_A : N_C + 1], test[:, :, N_A : N_C + 1]):
            raise ValueError("Unmatched OTIF denominator")
        report[arm] = dict(
            **stats,
            sites_savings=effect.tolist(),
            worst_site=CFG["sites"][effect.argmin()],
            worst_savings=float(effect.min()),
            worse_site_customers=int(
                (
                    (test[:, :, LOSS_A : LOSS_C + 1] - control[:, :, LOSS_A : LOSS_C + 1]).sum(
                        axis=0
                    )
                    > 0
                ).sum()
            ),
            extra_backlog=int((test[:, :, OPEN] > control[:, :, OPEN]).sum()),
        )
    holm(report)
    (DOCS / "commissioning.json").write_bytes(
        (
            json.dumps(
                dict(seeds=10, shifts=20, syncs=80, controls=report, deploy=False),
                indent=2,
                allow_nan=False,
            )
            + "\n"
        ).encode()
    )
    print(len(rows), report["local"])


if __name__ == "__main__":
    main()
