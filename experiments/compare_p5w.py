"""Seed-paired effects on the locked 5W holdout. The two modes share an external history."""

import json
import numpy as np
import pandas as pd

from experiments.run_p5w import CHECK, HOLDOUT, KEY, POLICY, POLICIES, ROOT, RESULTS, HP
from experiments.tune_p5w import TUNING

FILE = ROOT / "results/p5w_paired.csv"
JS = ROOT / "docs/finish-stats.js"
METRICS = ("delivered", "fills", "empty_returns", "mana_used", "total")


def compare(data):
    return paired_effects(data, HOLDOUT, POLICIES, POLICY)


def paired_effects(data, seeds, policies, policy):
    if (
        data.duplicated(KEY).any()
        or set(data.seed) != set(seeds)
        or set(data.policy) != policies
        or len(data) != 8 * len(seeds)
        or set(data.mixed) != {True, False}
        or not data.groupby(KEY[:-1]).distance.nunique().eq(1).all()
    ):
        raise ValueError("Expected a complete matched holdout")
    # Resample entire seed pairs so both work modes stay together.
    n = len(seeds)
    sample = np.random.default_rng(507).integers(0, n, size=(10000, n))
    rows = []
    for metric in METRICS:
        wide = data.pivot(index=["seed", "mixed"], columns="policy", values=metric)
        if not np.isfinite(wide.to_numpy()).all():
            raise ValueError(metric)
        for baseline in sorted(policies - {policy}):
            diff = (wide[policy] - wide[baseline]).unstack().sort_index()
            for mode, values in [
                ("pick", diff[False]),
                ("mixed", diff[True]),
                ("both", diff.mean(axis=1)),
            ]:
                if mode == "pick" and metric == "fills":
                    continue
                x = values.to_numpy()
                lo, hi = np.quantile(x[sample].mean(axis=1), [0.025, 0.975])
                sign = -1 if metric in ("empty_returns", "mana_used") else 1
                rows.append(
                    dict(
                        mode=mode,
                        metric=metric,
                        reference=baseline.split()[0],
                        delta=x.mean(),
                        lo=lo,
                        hi=hi,
                        better=int((sign * x > 0).sum()),
                        equal=int((x == 0).sum()),
                        worse=int((sign * x < 0).sum()),
                    )
                )
    return pd.DataFrame(rows).round(6)


def calibration():
    """Report the effect of the closing-aisle check on development data, never holdout."""
    before = pd.read_csv(TUNING)
    after = pd.read_csv(RESULTS)
    keep = before.policy == before.mixed.map(
        {False: HP["selected_w"][0], True: HP["selected_w"][1]}
    )
    subset = [
        "seed",
        "mixed",
        "distance",
        "burned",
        "zero",
        "delivered",
        "fills",
        "mana_used",
        "empty_returns",
        "total",
    ]
    frame = before.loc[keep, subset].merge(
        after.loc[after.policy == POLICY, subset],
        on=["seed", "mixed", "distance"],
        suffixes=("_trial", "_final"),
        validate="one_to_one",
    )
    assert len(frame) == len(before.loc[keep])
    return frame


def build():
    calibration().to_csv(ROOT / "results/p5w_calibration.csv", index=False)
    result = compare(pd.read_csv(CHECK))
    result.to_csv(FILE, index=False)
    JS.write_text(
        "const finishStats = " + json.dumps(result.to_dict("records"), allow_nan=False) + ";\n",
        encoding="utf8",
    )
    print(result[(result.reference == "5V") & (result["mode"] == "both")].to_string(index=False))


if __name__ == "__main__":
    build()
