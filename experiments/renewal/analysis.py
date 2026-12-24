"""Paired economic evidence and immutable acceptance rules for continued training."""

from pathlib import Path
import csv
import gzip
import io
import json
import numpy as np

from ..study import plant as s
from ..study.scale import quantile
from ..study.stats import paired_stats, holm
from .run import ARMS, PLAN, cases, hash_file, locked, require, validate
from .transfer import read_transfer


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def table_summary(x):
    return dict(
        cost=float(x[..., s.PAID].mean()),
        otif=float(x[..., s.ONTIME].sum() / x[..., s.ORDERS].sum()),
        backlog=float(x[..., s.OPEN].mean()),
        switches=float(x[..., s.SWITCH].mean()),
        penalty=float(x[..., s.FEE].mean()),
        min_completed=int(x[..., s.COMPLETIONS].min()),
        queue_max=int(x[..., s.QUEUE].max()),
        max_ms=float(x[..., s.LATEST].max()),
        max_wait=float(x[..., s.MAXWAIT].max()),
        bytes=float(x[..., s.BYTES].mean()),
    )


def inference(cube):
    # seed, fleet, shock, method, client, metric
    require(cube.shape == (30, 3, 4, 12, 12, len(s.KEYS)), "Missing matched outcomes")
    seed_cost = cube[..., s.PAID].mean(axis=(1, 2, 4))
    estimates = {}
    test = cube[:, :, :, 0]
    for i, name in enumerate(ARMS[1:], 1):
        base = cube[:, :, :, i]
        require(
            np.array_equal(test[..., s.N_A : s.N_C + 1], base[..., s.N_A : s.N_C + 1]),
            "OTIF cohort",
        )
        effects = (base[..., s.PAID] - test[..., s.PAID]).mean(axis=(0, 1, 2))
        worse = test[..., s.LOSS_A : s.LOSS_C + 1] - base[..., s.LOSS_A : s.LOSS_C + 1]
        series = paired_stats(seed_cost[:, i], seed_cost[:, 0])
        risk = test[:, :, 3, :, s.FEE] - base[:, :, 3, :, s.FEE]
        estimates[name] = dict(
            **series,
            percent=100 * series["savings"] / series["control"],
            extra_backlog=int((test[..., s.OPEN] > base[..., s.OPEN]).sum()),
            max_extra=int(np.maximum(test[..., s.OPEN] - base[..., s.OPEN], 0).max()),
            worse_customers=int((worse.sum(axis=(0, 1, 2)) > 0).sum()),
            worse_customers_stress=int((worse[:, :, 3].sum(axis=(0, 1)) > 0).sum()),
            stress_sla_delta=float(risk.mean()),
            worst_sla_delta=float(test[:, :, 3, :, s.FEE].max() - base[:, :, 3, :, s.FEE].max()),
            worse_sla_pairs=int((test[..., s.FEE] > base[..., s.FEE]).sum()),
            worst_savings=float(effects.min()),
            worst_site=s.CFG["sites"][int(effects.argmin())],
            site_savings=effects.tolist(),
        )
    holm(estimates)
    return estimates, seed_cost


def gate(comparisons, transfer, quality):
    # No training branch has access to the actuator or the live policy gate.
    blockers = []
    if quality["episodes"] != 51840 or quality["min_completed"] < 15000 or quality["rounds"] != 60:
        blockers.append("Thiếu mẫu hoặc vòng đồng bộ")
    if (
        any(quality[k] for k in ("violations", "timeouts", "harmful_updates"))
        or quality["max_ms"] > 500
    ):
        blockers.append("Vi phạm ràng buộc mô phỏng, độ trễ hoặc dự báo")
    for name in ("time_only", "full", "local", "time_wide"):
        v = comparisons[name]
        if v["n"] != 30 or not (
            v["percent"] > 3 and v["ci95"][0] > 0 and v["p_holm"] is not None and v["p_holm"] < 0.05
        ):
            blockers.append(f"{name} · chưa vượt ngưỡng kinh tế và thống kê")
        if v["extra_backlog"]:
            blockers.append(f"{name} · tăng tồn ở {v['extra_backlog']} cặp")
        if v["worse_customers"] or v["worse_customers_stress"]:
            blockers.append(f"{name} · có nhóm khách giảm OTIF")
        if (
            v["worst_savings"] < 0
            or v["worst_sla_delta"] > 0
            or v["stress_sla_delta"] > 0
            or v["worse_sla_pairs"]
        ):
            blockers.append(f"{name} · có kho thiệt hoặc cặp tăng phạt SLA")
    if (
        transfer["n"] != 10
        or transfer["syncs"] != 80
        or transfer["sites"] != 12
        or transfer["worst_savings"] < 0
        or transfer["errors"]
        or transfer["worse_customers"]
        or transfer["extra_backlog"]
        or transfer["ci95"][0] <= 0
        or transfer["p"] is None
        or transfer["p"] >= 0.05
        or transfer["savings"] <= 0.03 * transfer["control"]
    ):
        blockers.append("FL · chưa đạt khi giữ ngoài từng kho")
    return blockers


def summarize(cube, transfer, harmful):
    estimates, means = inference(cube)
    quality = dict(
        episodes=int(cube[..., s.OPEN].size),
        rounds=int(cube[:, :, :, 0, :, s.ADAPT].min()),
        min_completed=int(cube[..., s.COMPLETIONS].min()),
        max_ms=float(cube[..., s.LATEST].max()),
        harmful_updates=int(harmful),
        violations=int(cube[..., s.INVALID].sum()),
        timeouts=int(cube[..., s.DEADLINE].sum()),
    )
    blockers = gate(estimates, transfer, quality)
    cells = [
        dict(method=name, fleet=fleet, stress=shock, **table_summary(cube[:, i, j, a]))
        for a, name in enumerate(ARMS)
        for i, fleet in enumerate(PLAN["fleets"])
        for j, shock in enumerate(PLAN["stress"])
    ]
    report = dict(
        **quality,
        seeds=30,
        sites=12,
        days=5,
        deploy=False,
        comparisons=estimates,
        transfer=transfer,
        blockers=blockers,
        decision="hold" if blockers else "continue",
        summary={name: table_summary(cube[:, :, :, a]) for a, name in enumerate(ARMS)},
    )
    return report, means, cells


def future_test(seed, fleet, shock, models):
    """Day six proxy on a disjoint exogenous schedule, after training has stopped."""
    for j, site in enumerate(s.CFG["sites"]):
        sample_seed = seed + 240000
        (rows, travel, delay, _, _), _ = s.schedule(sample_seed, j, shock, fleet, days=1)
        valid = np.arange(3)[None, :] < rows[:, 1:2]
        realized = travel + delay
        result = dict(
            seed=seed, test_seed=sample_seed, fleet=fleet, stress=PLAN["stress"][shock], site=site
        )
        for arm in ("candidate", "local", "full", "time_only"):
            model = models[ARMS.index(arm), j, rows[:, 3].astype(int)]
            pred = rows[:, 5] * np.exp(model[:, 0] + 0.5 * model[:, 1]) + model[:, 2] * model[:, 3]
            result[arm] = float(np.abs(pred[:, None] - realized)[valid].mean())
        yield result


def analyze(directory, cycle, output):
    output.mkdir(parents=True, exist_ok=True)
    lock = json.loads((directory / "lock.json").read_bytes())
    require(all(lock[k] == v for k, v in locked(cycle).items()), "source drift")
    require(len(list(directory.glob("*.npz"))) == 360, "incomplete grid")
    all_out = []
    runs = []
    log_sum = np.zeros((60, 13))
    screened = np.zeros(60)
    changed = np.zeros(60)
    harmful = 0
    final = []
    future = []
    with (
        (output / "panel.csv.gz").open("wb") as buffer,
        gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as zipfile,
        io.TextIOWrapper(zipfile, encoding="utf8", newline="") as f,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["seed", "fleet", "stress", "method", "site", "inputs", "p95_ms", "p99_ms", *s.KEYS]
        )
        for seed, fleet, shock in cases(cycle):
            path = directory / f"{seed}-{fleet}-{shock}.npz"
            with np.load(path, allow_pickle=False) as raw:
                x, hist, log, order = [raw[n] for n in ("out", "hist", "logs", "order")]
                fingerprint = str(raw["inputs"])
                models = raw["models"]
                final.append(models[0])
                future.extend(future_test(seed, fleet, shock, models))
            validate(x, hist, log, order)
            require(np.isfinite(final[-1]).all(), "nonfinite FL")
            trace = log[0]
            log_sum += trace.sum(axis=1)
            screened += np.count_nonzero(trace[:, :, 10] > trace[:, :, 6] + 1e-12, axis=1)
            changed += np.count_nonzero(trace[:, :, 12] > 1e-12, axis=1)
            harmful += int((trace[:, :, 8] > trace[:, :, 5] + 1e-10).sum())
            all_out.append(x)
            runs.append(
                dict(
                    seed=seed,
                    fleet=fleet,
                    stress=PLAN["stress"][shock],
                    inputs=fingerprint,
                    sha256=hash_file(path),
                    order="-".join(map(str, order)),
                )
            )
            for i, name in enumerate(ARMS):
                for j, site in enumerate(s.CFG["sites"]):
                    h = hist[i, j]
                    writer.writerow(
                        [
                            seed,
                            fleet,
                            PLAN["stress"][shock],
                            name,
                            site,
                            fingerprint,
                            quantile(h, 0.95),
                            quantile(h, 0.99),
                            *x[i, j],
                        ]
                    )
    curve = [
        dict(
            round=i + 1,
            local=r[5],
            active=r[8],
            veto=r[7],
            proposal=r[10],
            past_model=r[9],
            theta=r[11],
            screened=screened[i] / 4320,
            transferred=changed[i] / 4320,
            ack=r[1],
            switches=r[2],
        )
        for i, r in enumerate(log_sum / 4320)
    ]
    transfer = read_transfer(directory / "transfer.csv", cycle)
    cube = np.stack(all_out).reshape(30, 3, 4, 12, 12, -1)
    report, means, cells = summarize(cube, transfer, harmful)
    report["lock"] = lock
    require(len(future) == 4320, "missing exogenous forecast check")
    report["independent_mae_s"] = {
        a: float(np.mean([m[a] for m in future]))
        for a in ("candidate", "local", "full", "time_only")
    }
    write_table(output / "forecast.csv", future)
    report["analysis"] = {f.name: hash_file(f) for f in sorted(Path(__file__).parent.glob("*.py"))}
    write_table(output / "runs.csv", runs)
    write_table(
        output / "seed_means.csv",
        [
            dict(seed=lock["first"] + j, **dict(zip(ARMS, row.tolist())))
            for j, row in enumerate(means)
        ],
    )
    write_table(output / "cells.csv", cells)
    write_table(output / "convergence.csv", curve)
    (output / "transfer.csv").write_bytes(
        (directory / "transfer.csv").read_bytes().replace(b"\r\n", b"\n")
    )
    (output / "report.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    )
    dashboard = {
        k: report[k]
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
    }
    dashboard.update(cells=cells, curve=curve)
    (output / "results.js").write_bytes(
        (
            "window.COSH_RESULTS="
            + json.dumps(dashboard, ensure_ascii=False, allow_nan=False)
            + ";\n"
        ).encode()
    )
    return report, np.mean(final, axis=0)
