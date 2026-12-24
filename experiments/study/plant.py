"""R10 event-driven resource twin. One server per truck, aisle, charger and dock.
It cannot issue commands. A release means one shipment of 1--3 pallets.
"""

import ctypes
import os
import json
import numpy as np
from numba import njit
from .calibrate import DOCS
from .forecast import parameters, hours, BASE

CFG = json.loads((DOCS / "design.json").read_bytes())
ARMS = CFG["methods"]
(
    FULL,
    NO_CRITIC,
    LOCAL,
    DIST,
    FIFO,
    EDF,
    FEDAVG,
    PHYSICAL,
    PALLET,
    NO_HYST,
    NO_INTERRUPT,
    FED_PALLET,
) = range(12)
(
    PAID,
    FEE,
    OPEN,
    ONTIME,
    ORDERS,
    PICKED,
    CHARGES,
    POWER,
    INTERRUPTS,
    DOWN,
    SWITCH,
    QUEUE,
    WAIT,
    MAXWAIT,
    INVALID,
    DEADLINE,
    LATEST,
    MAE,
    BRIER,
    NFORECAST,
    LOSS_A,
    LOSS_B,
    LOSS_C,
    N_A,
    N_B,
    N_C,
    CYCLES,
    TRAINED,
    VETO,
    BYTES,
    OPERATIONS,
    TAIL,
    PEAK,
    USED,
    RESERVATIONS,
    DEFERRED,
    REPAIRED,
    ADAPT,
    PREDICTED,
    NOTIFIED,
    COMPLETIONS,
    NOT_DUE,
) = range(42)
KEYS = "cost penalty outstanding ontime shipments dispatched charges energy faults outage_s switches max_queue wait_s max_wait_s violations timeouts max_ms abs_error brier forecasts miss_A miss_B miss_C orders_A orders_B orders_C battery_cycles train_n vetoes bytes operation last_completion peak_load served reservations censored recovery_s updates predicted_events interrupts completions".split()
KEYS.append("not_due")
assert len(KEYS) == 42
WINDOW = 7200
# Monotone QPC wall time in Windows. Linux clock_gettime on CLOCK_MONOTONIC.
if os.name == "nt":
    TIMER = ctypes.CDLL("kernel32").QueryPerformanceCounter
    TIMER.argtypes = [ctypes.c_void_p]
    TIMER.restype = ctypes.c_int
    freq = ctypes.c_longlong()
    if not ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(freq)):
        raise OSError("QPC clock unavailable")
    RATE = 1e6 / freq.value

    @njit(inline="always")
    def stamp(buf):
        TIMER(buf.ctypes)
        return buf[0] * RATE
else:
    TIMER = ctypes.CDLL(None).clock_gettime
    TIMER.argtypes = [ctypes.c_int, ctypes.c_void_p]
    TIMER.restype = ctypes.c_int

    @njit(inline="always")
    def stamp(buf):
        TIMER(1, buf.ctypes)
        return buf[0] * 1e6 + buf[1] * 0.001


def schedule(seed, site, stress, fleet, days=5, sector=None, brown=None, relief=2):
    """Independent latent streams per site and seed, held constant across algorithms."""
    rng = np.random.default_rng([seed, site])
    cfg = parameters(site, sector, brown)
    load = hours(site, seed % 7, days, sector, brown)
    demand = CFG["pallets_per_day"] * days
    sizes = rng.choice([1, 2, 3], size=demand, p=[0.49, 0.34, 0.17])
    n = np.searchsorted(sizes.cumsum(), demand) + 1
    sizes = sizes[:n]
    sizes[-1] -= sizes.sum() - demand
    times = np.sort(rng.random(n))
    cdf = load.cumsum() / load.sum()
    at = np.interp(times, np.r_[0, cdf], np.arange(0, days * 24 + 1) * 3600)
    tight = cfg["layout"] > 1
    lane_count = max(3, fleet // (5 if tight else 3))
    lanes = rng.integers(lane_count, size=n)
    narrow = rng.random(n) < (0.48 if tight else 0.22)
    lanes[narrow] = 0
    if tight and relief:
        # Mirror fast-moving inventory in a second narrow aisle. Deterministic
        # partitioning leaves every draw for orders and service unchanged.
        lanes[narrow] = np.nonzero(narrow)[0] % 2
    cell = narrow.astype(int) + 2 * (load[(at / 3600).astype(int)] > 1.25)
    clients = rng.integers(0, 3, n)
    urg = rng.random(n) < 0.09 * CFG["rush_factor"][stress]
    dist = rng.uniform(65, 117, n) * cfg["layout"]
    if relief == 2 and tight:
        # Fast movers staged closer to the dock, identical for all arms.
        dist[narrow] *= 0.76
    sector = cfg["sector"]
    # FEFO expiry lots, thermal exposure budget and JIT depletion deadline, in seconds.
    shelf = rng.uniform(120, 900, n)
    due = at + np.where(urg, rng.uniform(125, 300, n), rng.uniform(360, 1020, n))
    if sector == 3:
        due = np.minimum(due, at + shelf)
    if sector == 4:
        due = at + np.where(urg, 150.0, 310.0)
    if sector == 0:
        due = np.minimum(due, at + 600.0)
    price = (
        cfg["priority"] * rng.choice([90.0, 120.0, 180.0, 240.0], size=n) * np.where(urg, 2.0, 1.0)
    )
    raw = rng.random((n, 3, 3))
    # All innovations indexed by shipment and pallet, not the policy's draw order.
    service = dist[:, None] * np.exp(
        cfg["pace"] + 0.045 * (cell % 2)[:, None] + cfg["variability"] * rng.normal(size=(n, 3))
    )
    hinder = (
        raw[:, :, 0]
        < (cfg["risk"] + 0.10 * (cell // 2) + 0.07 * (cell % 2) + stress * 0.015)[:, None]
    )
    delay = hinder * cfg["wait"] * (0.5 + raw[:, :, 1]) * (1 + stress * 0.12)
    dock = 9 + raw[:, :, 2] * 6
    fault = np.zeros((days * 3, fleet), np.float64)
    share = CFG["failure_fraction"][stress]
    for shift in range(days * 3):
        # Stochastic rounding keeps the expected 5% for a ten-truck fleet.
        k = int(np.floor(fleet * share + rng.random()))
        selected = rng.permutation(fleet)[:k]
        fault[shift, selected] = shift * 28800 + rng.integers(3600, 23000, size=k)
    return (
        np.ascontiguousarray(
            np.column_stack([at, sizes, lanes, cell, clients, dist, due, price, shelf])
        ),
        service,
        delay,
        dock,
        fault,
    ), np.array([cfg["energy"], lane_count, max(2 if relief else 1, fleet // 9), sector, stress])


def scenario(seed, stress, fleet, days=5, sites=12, sector=None, brown=None, relief=2):
    schedule_rows = [
        schedule(seed, i, stress, fleet, days, sector, brown, relief) for i in range(sites)
    ]
    size = max(len(x[0][0]) for x in schedule_rows)
    inputs = [np.zeros((sites, size, 9))] + [np.zeros((sites, size, 3)) for _ in range(3)]
    inputs[0][:, :, 0] = 1e20
    for s, (values, _) in enumerate(schedule_rows):
        for out, mat in zip(inputs, values[:4]):
            out[s, : len(mat)] = mat
    return (
        *inputs,
        np.stack([x[0][4] for x in schedule_rows]),
        np.stack([x[1] for x in schedule_rows]),
    )


@njit(cache=True)
def model_fit(stats, base):
    result = base.copy()
    for j in range(4):
        n, s, sq, count, seconds = stats[j]
        if n >= 24:
            result[j, 0] = s / n
            result[j, 1] = max(0.0025, sq / n - (s / n) ** 2)
            result[j, 2] = count / n
            result[j, 3] = seconds / count if count else base[j, 3]
    return result


@njit(cache=True, inline="always")
def forecast(model, cell, dist):
    mu, var, prob, wait = model[cell]
    pace = dist * np.exp(mu + var * 0.5)
    return pace + prob * wait


@njit(cache=True)
def shortlist(rows, remaining, head, last, now, lane_free, dock_ready, model, arm, sector, theta):
    """Compare the marginal exposure to one more dispatch slot, up to 8 open groups."""
    best = head
    top = -1e30
    i = head
    seen = 0
    first = 0.0
    while i <= last and seen < 8:
        if remaining[i] > 0:
            at, num, lane, cell, client, base, due, price, shelf = rows[i]
            eta = forecast(model, int(cell), base)
            wait = max(0.0, lane_free[int(lane)] - now)
            # A hot aisle and a nearly finished group make another delay expensive.
            count = remaining[i]
            finish = max(dock_ready, now + wait + eta + 12.0) + (count - 1) * (eta * 0.26 + 12.0)
            if arm == FIFO:
                return head
            if arm == EDF:
                score = -due
            elif arm == DIST:
                score = -eta - wait
            else:
                if arm == PALLET or arm == FED_PALLET:
                    price /= num
                    finish = max(dock_ready, now + wait + eta + 12.0)
                width = max(10.0, eta * 0.17)
                p = 1.0 / (1.0 + np.exp(min(40.0, (due - finish) / width)))
                postponed = 1.0 / (1.0 + np.exp(min(40.0, (due - finish - eta * 0.5) / width)))
                score = (postponed - p) * price + 0.006 * (now - at) - 0.01 * (eta + wait)
                if sector == 4:
                    score += 0.02 * max(0.0, finish - due)
                if sector == 3:
                    score += 3000.0 - (at + shelf - now)
            if seen == 0:
                first = score
            if score > top:
                best, top = i, score
            seen += 1
        i += 1
    if (
        arm != DIST
        and arm != EDF
        and arm != NO_HYST
        and best != head
        and top - first <= theta * max(1.0, abs(first))
    ):
        return head
    return best


@njit(cache=True)
def evaluate_loss(pars, obs):
    err = 0.0
    for j in range(4):
        n, s, sq, count, seconds = obs[j]
        mu, var, prob, wait = pars[j]
        err += sq - 2 * s * mu + n * mu * mu + 0.2 * (n * prob * prob + count * (1.0 - 2 * prob))
        if count:
            err += 0.05 * count * ((wait - seconds / count) / 25.0) ** 2
    return err


@njit(cache=True)
def settle(rows, finish, results, sector, horizon):
    # Settle an entire shipment exactly once, including jobs never released to a truck.
    for i in range(len(rows)):
        if rows[i, 0] >= horizon:
            break
        n = int(rows[i, 1])
        client = int(rows[i, 4])
        due = rows[i, 6]
        latest = 0.0
        for j in range(n):
            ack = finish[i, j]
            if ack <= 0 or ack > horizon:
                results[OPEN] += 1
                ack = max(due + 1.0, horizon)
            else:
                results[COMPLETIONS] += 1
            latest = max(latest, ack)
        # Same deadline cohort in both arms. A future cutoff creates no fee.
        if due > horizon:
            results[NOT_DUE] += 1
            continue
        results[ORDERS] += 1
        results[N_A + client] += 1
        if latest <= due:
            results[ONTIME] += 1
        else:
            results[LOSS_A + client] += 1
            # Separate contractual regimes. No duplicate per-pallet penalty.
            results[FEE] += rows[i, 7] if sector != 4 else 0.3 * (latest - due)
    results[PAID] = (
        results[FEE]
        + results[OPERATIONS]
        + 12 * results[OPEN]
        + results[BYTES] * 0.000001
        + results[TRAINED] * 0.00005
    )


@njit(nogil=True)
def run_panel(rows, travel, delay, service, events, params, arm, leave_out=-1, prior=None):
    sites, n = rows.shape[:2]
    fleet = events.shape[2]
    rounds = events.shape[1] * 4
    horizon = rounds * WINDOW
    out = np.zeros((sites, 42))
    log = np.zeros((rounds, sites, 9))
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
        or arm == FEDAVG
        or arm == NO_INTERRUPT
        or arm == NO_HYST
        or arm == FED_PALLET
    )
    critic = arm != NO_CRITIC and arm != FEDAVG
    learn = federated or arm == LOCAL or arm == PALLET or prior is not None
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
                k = shortlist(
                    rows[s],
                    left[s],
                    i,
                    last_idx,
                    t,
                    plan_lane[s],
                    plan_dock[s, door],
                    model[s],
                    arm,
                    sector,
                    theta[s],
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
            if critic and arm != NO_HYST and calls > 0 and revs / calls > 0.1:
                # In-study adaptation of provisional switching only, clipped at +25%.
                theta[s] = min(0.1875, theta[s] * 1.10)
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
                alpha = 0.0 if arm == FEDAVG else 0.75
                proposed = alpha * local[s] + (1.0 - alpha) * aggregated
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
            model[s] = proposed
            out[s, ADAPT] += 1
            log[r, s, 8] = evaluate_loss(proposed, validation[r, s]) / max(1.0, nval)
    for s in range(sites):
        settle(rows[s], done[s], out[s], int(params[s, 3]), horizon)
    return out, log, lat, model
