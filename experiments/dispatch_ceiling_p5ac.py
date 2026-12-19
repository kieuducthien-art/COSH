"""Offline upper bound on delivery attainable by switching whole-shift policies.

This diagnostic deliberately lets a hypothetical selector see every final
outcome. The selector is never deployed, and it cannot bound new routes or
a policy that changes course within a shift. Only compare identical pairs of
(seed, order mode). Upper bounds are certificates, not achieved scores.
"""

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

from experiments import publish_east_return_p5ac as previous
from experiments import tour_p5ac as trial
from experiments.publish_slack_p5ac import checked
from experiments.short_p5ac import FAULTS, KEY

COSTS = ["fills", "mana_used", "empty_returns"]
CONDITIONS = ["distance", "blasts", "chain", "robots", "width", "fire"]


def ceiling(controls, candidates):
    arms = []
    keys = None
    for label, frame in {**controls, **candidates}.items():
        if frame.empty or frame.duplicated(KEY).any():
            raise ValueError("Each shift must occur exactly once per policy")
        data = frame.set_index(KEY).sort_index()
        required = CONDITIONS + ["delivered", *COSTS]
        if label in candidates:
            required.extend(FAULTS)
        if data[required].isna().any().any():
            raise ValueError("Missing outcomes")
        if keys is None:
            keys = data[CONDITIONS]
        if not keys.equals(data[CONDITIONS]):
            raise ValueError("Unmatched warehouse or hazard")
        if label in candidates:
            arms.append(data[~data[FAULTS].ne(0).any(axis=1)])
    if not arms or set(controls) != set(("5O", "5S", "5AB")) or set(controls) & set(candidates):
        raise ValueError("Invalid policy list")
    data = pd.concat(arms).reset_index()
    groups = data.groupby(KEY, sort=True).ngroup().to_numpy()
    if len(np.unique(groups)) != len(keys):
        raise ValueError("No safe option for a shift")
    for frame in [*controls.values(), *candidates.values()]:
        counts = frame[["delivered", "fills", "empty_returns"]].to_numpy()
        if (
            not np.isfinite(counts).all()
            or not np.equal(counts, np.floor(counts)).all()
            or (counts < 0).any()
        ):
            raise ValueError("Invalid count or delivery")
        if not np.isfinite(frame.mana_used).all() or not (frame.mana_used * 2).mod(1).eq(0).all():
            raise ValueError("Costs must use half units")
    # Strictly beat each reference. Use positive cost for mana and empty trips,
    # negative cost for fills. Solve the continuous relaxation only for prices.
    target = int(controls["5O"].delivered.sum()) + 1
    limits = np.array(
        [
            -controls["5S"].fills.sum() - 1,
            controls["5AB"].mana_used.sum() - 0.5,
            controls["5AB"].empty_returns.sum() - 1,
        ]
    )
    cost = data[COSTS].to_numpy() * [-1, 1, 1]
    equality = csr_matrix(
        (np.ones(len(data)), (groups, np.arange(len(data)))), shape=(len(keys), len(data))
    )
    lp = linprog(-data.delivered, cost.T, limits, equality, np.ones(len(keys)), bounds=(0, None))
    if not lp.success:
        raise ValueError("No feasible relaxation or solver failure: " + lp.message)
    # For any nonnegative prices p and feasible selection x:
    # delivery(x) <= p * limits + sum_i max_j (delivery_ij - p * cost_ij).
    # Recalculate in exact integer half-mana units so numerical tolerances in
    # HiGHS cannot turn a shortfall of one point into an apparent success.
    scale = 10000
    prices = np.maximum(0, np.rint(-lp.ineqlin.marginals * scale)).astype(np.int64)
    adjusted = (
        2 * scale * data.delivered.to_numpy(dtype=np.int64) - (cost * 2).astype(np.int64) @ prices
    )
    best = pd.Series(adjusted).groupby(groups).max()
    numerator = int(best.sum()) + int(np.rint(2 * limits).astype(np.int64) @ prices)
    cap = numerator // (2 * scale)
    return dict(
        shifts=len(keys),
        policies=len(candidates),
        target_delivery=target,
        min_fill=-int(limits[0]),
        max_energy=limits[1],
        max_empty=int(limits[2]),
        delivery_cap=cap,
        shortfall=max(0, target - cap),
        **{f"price_{k}": v / scale for k, v in zip(COSTS, prices)},
    )


def development():
    seeds = trial.GROUPS["after"]
    dev = previous.cohorts()["matched"]
    dev = dev[dev.seed.isin(seeds)]
    controls = {k: dev[dev.name == k] for k in ("5O", "5S", "5AB")}
    candidates = {k: dev[dev.name == k] for k in ("5AC.15", "5AC.16")}
    for k in ("before", "after"):
        source = trial.OUT / f"p5ac_tour_{k}.csv"
        data = pd.read_csv(source)
        checked(data, source.with_name(source.stem + "_events.csv"))
        candidates[k] = data
    return controls, candidates


def summary():
    refs, options = development()
    rows = []
    for count in (2, 3, 4):
        portfolio = dict(list(options.items())[:count])
        rows.append(dict(options=" + ".join(portfolio), **ceiling(refs, portfolio)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    report = summary()
    report.to_csv(trial.OUT / "p5ac_tour_ceiling.csv", index=False)
    print(report.to_string(index=False))
