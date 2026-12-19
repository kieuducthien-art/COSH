"""A relaxation of dispatch using only the initial action list. Diagnostic only."""

from concurrent.futures import ProcessPoolExecutor
from itertools import permutations, product

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from experiments import launch_bundle_p5ac as t
from src.planners.rl_dqn.delivery import steps
from src.planners.rl_dqn.peer_cost import EastPeerDispatch, PeerDispatch
from src.simulation.cascade import initial_case


class Snapshot(Exception):
    pass


class BeforeMove:
    def step(self, case, tick, fleet, live, entering):
        jobs = []
        if entering:
            current = entering.actions

            def first(*args, **kwargs):
                allowed = current(*args, **kwargs)
                jobs.extend(a for a in allowed if a.slot)
                return allowed

            entering.actions = first
        super().step(case, tick, fleet, live, entering)
        raise Snapshot(jobs)


class Dock(BeforeMove, PeerDispatch):
    pass


class East(BeforeMove, EastPeerDispatch):
    pass


def initial_jobs(c):
    try:
        t.base.training.rollout(
            c, t.base.training.models(), reserve="local", dispatchers=(Dock, East)
        )
    except Snapshot as result:
        return result.args[0]
    raise RuntimeError("Initial dispatch missing")


def tours(c, jobs):
    """For each subset use the shortest route across all faces, no waits or turns."""
    grid = c.layout.floor.grid
    dock = c.layout.floor.exit
    first = [a for a in jobs if a.slot in c.incoming]
    pickups = [a for a in jobs if a.slot in c.items]
    faces = {a.slot: c.layout.faces(a.slot) for a in jobs}

    def leg(a, b):
        return steps(grid, b)[a[0] * grid.cols + a[1]]

    best = {}
    for prefix in [(), *((a,) for a in first)]:
        for k in range(4):
            for suffix in permutations(pickups, k):
                sequence = prefix + suffix
                if not sequence:
                    continue
                key = tuple(sorted(a.slot for a in sequence))
                work = sum(a.lift for a in sequence)
                for visits in product(*(faces[a.slot] for a in sequence)):
                    path = (dock, *visits, dock)
                    cost = sum(leg(a, b) for a, b in zip(path, path[1:])) + work
                    if key not in best or cost < best[key][0]:
                        best[key] = (cost, len(prefix), sum(a.value for a in suffix))
    return best


def collect(seed):
    c = initial_case(seed)
    # Initial state only, stop before requesting the first pedestrian move.
    c.people = [()]
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        jobs = initial_jobs(c)
        rows.append((seed, m, tours(c, jobs)))
    return rows


def bound(results, energy, fills, limit):
    constraints = {}
    ii, jj, val = [], [], []
    rewards = []
    for s, m, all_tours in results:
        for key, (e, f, v) in all_tours.items():
            if len(key) - f > limit:
                continue
            n = len(rewards)
            for slot in key:
                row = constraints.setdefault((s, m, slot), len(constraints) + 2)
                ii.append(row)
                jj.append(n)
                val.append(1)
            ii.extend([0, 1])
            jj.extend([n, n])
            val.extend([e, -f])
            rewards.append(-v)
    A = coo_matrix((val, (ii, jj)), shape=(len(constraints) + 2, len(rewards))).tocsr()
    b = np.ones(A.shape[0])
    b[:2] = [energy, -fills]
    fit = linprog(rewards, A_ub=A, b_ub=b, method="highs")
    if not fit.success:
        raise ValueError(fit.message)
    used = A @ fit.x
    return dict(
        max_picks=limit,
        columns=len(rewards),
        slots=len(constraints),
        budget=energy,
        fills_min=fills,
        energy=used[0],
        fills=-used[1],
        relaxed_value=-fit.fun,
        value_per_mana=-fit.ineqlin.marginals[0],
        value_per_fill=-fit.ineqlin.marginals[1],
    )


if __name__ == "__main__":
    # Frozen development controls. A half unit is the smallest positive mana difference.
    data = pd.read_csv(t.base.OUT / "p5ac_tour_release_selected.csv", low_memory=False)
    ref = data[data.seed.isin(t.DEV)].groupby("policy")[["delivered", "mana_used", "fills"]].sum()
    energy = ref.loc["5AB Double-DQN", "mana_used"] - 0.5
    fills = ref.loc["5S Double-DQN", "fills"] + 1
    with ProcessPoolExecutor(4) as pool:
        results = [r for batch in pool.map(collect, t.DEV) for r in batch]
    d = pd.DataFrame([bound(results, energy, fills, k) for k in (1, 2, 3)])
    d["target"] = ref.loc["5O Double-DQN", "delivered"] + 1
    print(d.to_string(index=False))
    d.to_csv(t.path("relaxation"), index=False)
