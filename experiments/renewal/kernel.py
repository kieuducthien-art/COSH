"""Versioned R10 kernel derived from the locked event simulator.

Keep settlement, ACK, battery, faults and latency accounting identical. The new
shortlist, residual transfer and feedback rules are isolated in policy.py.
"""

import numpy as np
from numba import njit
from ..study.plant import (
    ADAPT,
    BASE,
    BRIER,
    BYTES,
    CHARGES,
    CYCLES,
    DEADLINE,
    DEFERRED,
    DIST,
    DOWN,
    FULL,
    INTERRUPTS,
    INVALID,
    LATEST,
    LOCAL,
    MAE,
    MAXWAIT,
    NFORECAST,
    NOTIFIED,
    NO_CRITIC,
    NO_HYST,
    NO_INTERRUPT,
    OPERATIONS,
    PEAK,
    PICKED,
    POWER,
    PREDICTED,
    QUEUE,
    REPAIRED,
    RESERVATIONS,
    SWITCH,
    TAIL,
    TRAINED,
    USED,
    VETO,
    WAIT,
    WINDOW,
    evaluate_loss,
    forecast,
    model_fit,
    settle,
    stamp,
)
from .policy import HEAD_ONLY, choose, residual_transfer, screen


@njit(nogil=True)
def simulate(
    rows,
    travel,
    delay,
    service,
    events,
    params,
    arm,
    price_weight,
    wait_weight,
    max_share,
    leave_out=-1,
    prior=None,
):
    sites, n = rows.shape[:2]
    fleet = events.shape[2]
    rounds = events.shape[1] * 4
    horizon = rounds * WINDOW
    out = np.zeros((sites, 42))
    log = np.zeros((rounds, sites, 13))
    lat = np.zeros((sites, 1025), np.int64)
    clockbuf = np.zeros(2, dtype=np.int64)
    ready = np.zeros((sites, fleet))
    battery = np.full((sites, fleet), 100.0)
    charger = np.zeros((sites, max(1, fleet // 8)))
    lane = np.zeros((sites, 1 + fleet))
    dock = np.zeros((sites, int(params[0, 2])))
    plan_lane = lane.copy()
    plan_dock = dock.copy()
    completed_orders = np.zeros(sites, dtype=np.int64)
    done = np.zeros((sites, n, 3))
    head = np.zeros(sites, dtype=np.int64)
    last = np.zeros(sites, dtype=np.int64) - 1
    left = rows[:, :, 1].astype(np.int64)
    # Merge per-truck faults into the site event stream, including incidents
    # on busy trucks. Finish already committed movement before repair.
    faults = events.reshape((sites, -1))
    queue = np.zeros(faults.shape, dtype=np.int64)
    incident = np.zeros(sites, dtype=np.int64)
    for s in range(sites):
        queue[s] = np.argsort(faults[s])
        incident[s] = np.sum(faults[s] == 0.0)
    total = np.zeros((sites, 4, 5))
    # Only completed observations enter later fits. Separate fifth held for Critic.
    observed = np.zeros((rounds + 1, sites, 4, 5))
    validation = np.zeros_like(observed)
    theta = np.full(sites, 0.15)
    baseline = np.empty((4, 4))
    for c in range(4):
        baseline[c] = BASE
    model = np.empty((sites, 4, 4))
    local = np.empty_like(model)
    for s in range(sites):
        model[s] = baseline if prior is None else prior[s]
    federated = (
        arm == FULL
        or arm == NO_CRITIC
        or arm == NO_INTERRUPT
        or arm == NO_HYST
        or arm == HEAD_ONLY
        or arm == DIST
    )
    critic = arm != NO_CRITIC
    learn = federated or arm == LOCAL or prior is not None
    # Each client has independent queues, clocks, labels and policies.
    for r in range(rounds):
        end = (r + 1) * WINDOW
        aggregated = np.zeros((4, 4))
        weight = np.zeros(4)
        for s in range(sites):
            result = out[s]
            energy_factor, lanes, doors, industry, stress = params[s]
            sector = int(industry)
            i = head[s]
            last_idx = last[s]
            revs = 0
            calls = 0
            while i < n or incident[s] < faults.shape[1]:
                first = stamp(clockbuf)
                truck = np.argmin(ready[s])
                t = max(rows[s, i, 0], ready[s, truck]) if i < n else 1.0e20
                idx = queue[s, incident[s]] if incident[s] < faults.shape[1] else -1
                if idx >= 0 and faults[s, idx] <= t and faults[s, idx] < end:
                    incident[s] += 1
                    t = faults[s, idx]
                    truck = idx % fleet
                    downtime = 600.0 + 600.0 * stress
                    result[INTERRUPTS] += 1
                    start_repair = max(t, ready[s, truck])
                    result[DOWN] += max(0.0, min(horizon - start_repair, downtime))
                    ready[s, truck] = start_repair + downtime
                    if arm != NO_INTERRUPT:
                        result[NOTIFIED] += 1
                    else:
                        # No event handler: keep ongoing trips and only release new
                        # work on the next 120 s polling boundary. No fictitious
                        # reservation of a lane or dock by the broken vehicle.
                        refresh = 120.0 * (1 + int(t // 120.0))
                        for u in range(fleet):
                            ready[s, u] = max(ready[s, u], refresh)
                    result[REPAIRED] += max(0.0, ready[s].min() - t)
                    continue
                if t >= end:
                    break
                if battery[s, truck] < 18.0:
                    c = np.argmin(charger[s])
                    charger[s, c] = max(charger[s, c], t, ready[s, truck]) + 2400.0
                    ready[s, truck] = charger[s, c]
                    battery[s, truck] = 100.0
                    result[CHARGES] += 1
                    continue
                while last_idx + 1 < n and rows[s, last_idx + 1, 0] <= t:
                    last_idx += 1
                # Physical FIFO for stock with an expiry constraint: a lot's expiration
                # is the absolute release plus shelf life, within an available batch.
                door = np.argmin(plan_dock[s])
                k = choose(
                    rows[s],
                    left[s],
                    i,
                    last_idx,
                    t,
                    plan_lane[s],
                    plan_dock[s, door],
                    model[s],
                    arm,
                    theta[s],
                    fleet,
                    price_weight,
                    wait_weight,
                )
                if sector == 3:
                    for z in range(i, last_idx + 1):
                        if (
                            left[s, z]
                            and rows[s, z, 0] + rows[s, z, 8] < rows[s, k, 0] + rows[s, k, 8]
                        ):
                            k = z
                at, qty, aisle, cell, client, nominal, due, tariff, shelf = rows[s, k]
                a = int(aisle)
                j = int(qty) - left[s, k]
                cate = int(cell)
                eta = forecast(model[s], cate, nominal)
                release = t
                estimate_start = max(release, plan_lane[s, a])
                projected = max(estimate_start + eta, plan_dock[s, door]) + 12.0
                elapsed = max(0.0, stamp(clockbuf) - first)
                lat[s, min(1024, int(elapsed * 10.0))] += 1
                result[LATEST] = max(result[LATEST], elapsed / 1000.0)
                if elapsed > 500000.0:
                    result[DEADLINE] += 1
                    # Discard the expired recommendation and recompute at the next time.
                    ready[s, truck] = t + 1.0
                    continue
                if k != i:
                    # Replacement of provisional FIFO before pickup, never of a carried load.
                    result[SWITCH] += 1
                    revs += 1
                    result[OPERATIONS] += 0.25
                calls += 1
                # Realizations are revealed after the decision. No sample is redrawn.
                plan_lane[s, a] = (
                    estimate_start + 0.18 * eta + model[s, cate, 2] * model[s, cate, 3]
                )
                plan_dock[s, door] = projected
                start = max(release, lane[s, a])
                trip = travel[s, k, j]
                extra = delay[s, k, j]
                end_lane = start + 0.18 * trip + extra
                arrive = start + trip + extra
                begin_dock = max(arrive, dock[s, door])
                ack = begin_dock + service[s, k, j]
                if (
                    start < lane[s, a]
                    or start < ready[s, truck]
                    or begin_dock < dock[s, door]
                    or done[s, k, j] > 0
                ):
                    result[INVALID] += 1
                lane[s, a] = end_lane
                dock[s, door] = ack
                ready[s, truck] = ack + 8.0
                done[s, k, j] = ack
                result[TAIL] = max(result[TAIL], ack)
                used = energy_factor * (0.17 + trip * 0.002 + 0.00025 * (ack - start))
                battery[s, truck] -= used
                if battery[s, truck] < 15.0:
                    result[INVALID] += 1
                result[POWER] += used
                result[PEAK] = max(result[PEAK], used)
                result[CYCLES] += used / 100.0
                result[OPERATIONS] += used * (
                    1.0 + (0.22 if 8 <= int(t // 3600) % 24 < 18 else 0.11)
                ) + 0.002 * (ack - start)
                if sector == 0 and ack - start > 360.0:
                    result[OPERATIONS] += 18.0  # additional cold handling
                if sector == 3 and ack > at + shelf:
                    result[OPERATIONS] += 9.0  # disposal
                result[PICKED] += 1
                result[RESERVATIONS] += 2
                result[WAIT] += start - at
                result[MAXWAIT] = max(result[MAXWAIT], start - at)
                result[QUEUE] = max(result[QUEUE], last_idx + 1 - completed_orders[s])
                result[USED] += int(ack <= horizon)
                if ack <= horizon:
                    block = min(rounds - 1, int(ack // WINDOW))
                    log[block, s, 1] += 1
                    result[MAE] += abs(eta - trip - extra)
                    result[NFORECAST] += 1
                    # Conditional probability of missing at last pallet dispatch.
                    if left[s, k] == 1 and due <= horizon:
                        p = 1.0 / (
                            1.0 + np.exp(min(40.0, (due - projected) / max(10.0, eta * 0.17)))
                        )
                        latest_ack = max(ack, done[s, k, 0], done[s, k, 1])
                        result[BRIER] += (p - int(latest_ack > due)) ** 2
                        result[PREDICTED] += 1
                    if learn:
                        obs = validation if (k + j) % 5 == 0 else observed
                        val = np.log(trip / nominal)
                        obs[block, s, cate, 0] += 1
                        obs[block, s, cate, 1] += val
                        obs[block, s, cate, 2] += val * val
                        obs[block, s, cate, 3] += int(extra > 0.0)
                        obs[block, s, cate, 4] += extra
                else:
                    result[DEFERRED] += 1
                left[s, k] -= 1
                completed_orders[s] += int(left[s, k] == 0)
                while i < n and left[s, i] == 0:
                    i += 1
            head[s], last[s] = i, last_idx
            log[r, s, 0] = result[OPERATIONS]
            if r > 0:
                log[r, s, 1] += log[r - 1, s, 1]
            log[r, s, 2] = result[SWITCH]
            log[r, s, 3] = result[INTERRUPTS]
            if not learn:
                continue
            if critic and arm != NO_HYST and calls > 0:
                # Only increase friction if switching is frequent AND delay is low.
                # Provisional swaps during congestion are productive queue relief.
                if revs / calls > 0.10 and last_idx - i < fleet:
                    theta[s] = min(0.1875, theta[s] * 1.10)
                else:
                    theta[s] = max(0.15, theta[s] * 0.90)
            total[s] = total[s] * 0.85 + observed[r, s]
            result[TRAINED] += observed[r, s, :, 0].sum()
            local[s] = model_fit(total[s], baseline if prior is None else prior[s])
            if federated and s != leave_out:
                for c in range(4):
                    m = total[s, c, 0]
                    if m >= 24.0:
                        # One local relaxation step from the last broadcast toward
                        # this client's closed-form residual fit.
                        aggregated[c] += m * (0.8 * local[s, c] + 0.2 * model[s, c])
                        weight[c] += m
                result[BYTES] += 4 * 5 * 8
        if not learn:
            continue
        for c in range(4):
            if weight[c] > 0:
                aggregated[c] /= weight[c]
            else:
                aggregated[c] = baseline[c]
        for s in range(sites):
            proposed = local[s].copy()
            if federated:
                out[s, BYTES] += 4 * 4 * 8
                proposed = residual_transfer(local[s], aggregated, total[s], max_share)
            nval = validation[r, s, :, 0].sum()
            log[r, s, 9] = evaluate_loss(model[s], validation[r, s]) / max(1.0, nval)
            log[r, s, 10] = evaluate_loss(proposed, validation[r, s]) / max(1.0, nval)
            if critic and federated:
                proposed = screen(local[s], proposed, validation[r, s])
            log[r, s, 11] = theta[s]
            ref = evaluate_loss(local[s], validation[r, s])
            trial = evaluate_loss(proposed, validation[r, s])
            nval = validation[r, s, :, 0].sum()
            log[r, s, 4] = nval
            log[r, s, 5] = ref / max(1.0, nval)
            log[r, s, 6] = trial / max(1.0, nval)
            if critic and federated and (nval < 12 or trial > ref):
                out[s, VETO] += 1
                proposed = local[s].copy()
                log[r, s, 7] = 1.0
            # Roll forward only on past samples. Out-of-support cells fall back to physics.
            for c in range(4):
                if total[s, c, 0] < 24.0 and (critic or not federated):
                    proposed[c] = baseline[c] if prior is None else prior[s, c]
            log[r, s, 12] = np.sum(np.abs(proposed - local[s]))
            model[s] = proposed
            out[s, ADAPT] += 1
            log[r, s, 8] = evaluate_loss(proposed, validation[r, s]) / max(1.0, nval)
    for s in range(sites):
        settle(rows[s], done[s], out[s], int(params[s, 3]), horizon)
    return out, log, lat, model
