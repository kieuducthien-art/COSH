"""Matched inference at the independent seed level. Repeated episodes are not independent."""

import csv
import json
import math
from collections import defaultdict
from statistics import fmean, stdev
import numpy as np
from scipy import stats
from .calibrate import DOCS
from ..verify_paired import verify


def paired_stats(control, test):
    x = np.array(control, dtype=float)
    y = np.array(test, dtype=float)
    if x.shape != y.shape or x.ndim != 1 or len(x) < 2 or not np.isfinite(x + y).all():
        raise ValueError("unmatched samples")
    d = x - y
    rng = np.random.default_rng(123115)
    draws = rng.choice(d, size=(5000, len(d))).mean(axis=1)
    p = (
        float(stats.ttest_rel(x, y).pvalue)
        if np.std(d) > 1e-12
        else (1.0 if not np.any(d) else None)
    )
    return dict(
        n=len(x),
        control=fmean(x),
        control_sd=stdev(x),
        test=fmean(y),
        test_sd=stdev(y),
        savings=fmean(d),
        sd=stdev(d),
        ci95=np.quantile(draws, [0.025, 0.975]).tolist(),
        p=p,
        wins=int((d > 1e-8).sum()),
        losses=int((d < -1e-8).sum()),
    )


def holm(table):
    ranked = sorted(table, key=lambda k: table[k]["p"] if table[k]["p"] is not None else 1)
    previous = 0
    for j, k in enumerate(ranked):
        p = table[k]["p"]
        if p is None:
            table[k]["p_holm"] = None
        else:
            previous = max(previous, min(1.0, p * (len(ranked) - j)))
            table[k]["p_holm"] = previous
    return table


def confirmation(folder):
    verified = verify(folder)
    config = json.loads((folder / "protocol.json").read_bytes())
    days = defaultdict(lambda: defaultdict(list))
    with (folder / "paired.csv").open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            if row["split"] == "holdout":
                days[int(row["day"])][row["arm"]].append(float(row["cost"]))
    comp = paired_stats(*[[fmean(d[a]) for d in days.values()] for a in ("B1", "B3")])
    if not math.isclose(comp["savings"], verified["savings"], abs_tol=1e-9):
        raise ValueError("unreconciled cost")
    return dict(
        verified=verified, paired_t=comp, protocol_version=config["version"], promotion=False
    )


if __name__ == "__main__":
    report = confirmation(DOCS / "confirmation")
    print(json.dumps(report, indent=2, allow_nan=False))
