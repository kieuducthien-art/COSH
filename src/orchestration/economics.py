"""R05. Paired, local rollouts with a common contract ledger and endogenous reservations."""

from copy import deepcopy
from dataclasses import asdict, dataclass
from math import isfinite
from statistics import fmean
from time import monotonic

from .agents import DISPATCH, STEP
from .recovery import WAIT, Assignment, Plan, changed_trucks, jobs, path, reject


@dataclass(frozen=True)
class Shock:
    clearance_ms: int
    service_ms: int

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in vars(self).values()):
            raise ValueError("Invalid duration")


def shocks(t):
    # Use pairs of recent *closed* observations. Pad each missing signal with a
    # transparent simulation prior. Never inspect the future event schedule.
    clears = list(getattr(t, "clearance_samples", ()))[-3:]
    service = list(getattr(t, "service_samples", ()))[-3:]
    return tuple(
        Shock(c, s)
        for c, s in zip(([2000, 5000, 10000] + clears)[-3:], ([1000, 1000, 2000] + service)[-3:])
    )


def enact(t, plan):
    """Use after validation on a disposable copy or inside the transaction boundary."""
    if plan == WAIT:
        return 0.0
    fees = 0.0
    for name in sorted(changed_trucks(t, plan)):
        e = t.edges[name]
        if e.order:
            t.cancel(e, "recovery")
            fees += 0.25  # simulated reservation release, sunk energy is already booked
            e.no_switch_until = t.now + DISPATCH
    if plan.defer:
        s = t.ledger.shipments[plan.defer]
        fees += 0.5  # simulated rebooking, in addition to the unchanged original settlement
        t.deferred[plan.defer] = dict(
            customer=s.customer,
            makeup=s.makeup,
            original=s.cutoff,
            required=s.required.copy(),
            owner="bridge",
            handling_fee=0.5,
        )
        t.emit("makeup_required", shipment=plan.defer, **t.deferred[plan.defer])
    for a in plan.changes:
        e = t.edges[a.truck]
        job = t.pending.pop(a.job)
        e.order = job
        t.zone.locks[job.aisle] = e.name
        if job.aisle in t.bridge.stock:
            t.bridge.stock[job.aisle] -= 1
        e.detour = a.detour
        e.last_move = t.now
        e.planned_steps = len(path(e, job, a.detour))
        e.eta = t.now + STEP * e.planned_steps
        policy = t.policy_for(job)
        e.predicted_usage = (
            0.4 * e.efficiency * e.planned_steps * (policy.cold if job.aisle == "COLD" else 1)
        )
        e.quote = e.predicted_usage * (t.bridge.tariff + policy.wear)
        e.alerted = False
        t.emit(
            "award",
            truck=e.name,
            job=job.key,
            aisle=job.aisle,
            price=e.quote,
            delay=t.bridge.delay(job, e.eta),
            eta=e.eta,
            planned_usage=e.predicted_usage,
            policy=asdict(policy),
            recovery=True,
            detour=a.detour,
        )
    t.cost += fees
    return fees


def dock_times(ledger, now, service):
    """Single FIFO server per dock. Estimate loading times, never synthesize a Bridge ACK."""
    free = {}
    result = {}
    queue = []
    for sid, s in ledger.shipments.items():
        if s.closed:
            continue
        result[sid] = dict(s.loaded)
        for p, at in s.staged.items():
            if p not in s.loaded:
                queue.append((max(at, now, s.eta or 0), sid, p))
    for ready, sid, p in sorted(queue):
        dock = ledger.shipments[sid].dock
        free[dock] = max(ready, free.get(dock, 0)) + service
        result[sid][p] = free[dock]
    return result


def fifo_projection(ledger, now, service):
    """Keep elapsed service and the last actual ACK. Expired work cannot occupy later slots."""
    free = {}
    queue = []
    times = {}
    for sid, s in ledger.shipments.items():
        if s.loaded:
            free[s.dock] = max(free.get(s.dock, 0), max(s.loaded.values()))
        if not s.closed:
            times[sid] = dict(s.loaded)
            for p, at in s.staged.items():
                if p not in s.loaded:
                    queue.append((max(at, s.eta or 0), sid, p))
    for ready, sid, p in sorted(queue):
        s = ledger.shipments[sid]
        ack = max(now, max(ready, free.get(s.dock, 0)) + service)
        if ack <= s.cutoff:
            times[sid][p] = ack
            free[s.dock] = ack
    return times


def score_contracts(ledger, times, mode="shipment"):
    """Identical information and actions. Only the loss function changes between B1 and B3."""
    fees = {}
    for sid, s in ledger.shipments.items():
        if s.closed:
            continue
        confirmed = {
            p for p, at in times.get(sid, {}).items() if at <= s.cutoff and p in s.required.values()
        }
        if mode == "shipment":
            fees[sid] = s.tariff(confirmed)[1]
        elif mode == "pallet":
            fees[sid] = s.miss_fee * (1 - len(confirmed) / len(s.required))
        else:
            raise ValueError("Unknown pricing arm")
    return fees


def follow_on(sim):
    """Common earliest-due recourse after a truck returns, without reading future orders."""
    for job in sorted(list(sim.pending.values()), key=lambda x: (x.due, x.key)):
        if not sim.active_job(job) or job.aisle in sim.zone.locks:
            continue
        for e in sorted(sim.edges.values(), key=lambda x: (x.efficiency, x.name)):
            if e.order or e.position != e.bay:
                continue
            next_plan = Plan("assign", (Assignment(e.name, job.key),))
            if not reject(sim, next_plan):
                enact(sim, next_plan)
                break


def project_motion(t, plan, shock, horizon):
    """Compare interventions followed by the same feasible queue discipline."""
    if reject(t, plan):
        raise ValueError("Infeasible plan")
    sim = deepcopy(t)
    fee = enact(sim, plan)
    end = t.now + horizon
    start = max(STEP, ((t.now + STEP - 1) // STEP) * STEP)
    # Slot conflicts and travel depend on this plan, not on a baseline ETA.
    for time in range(start, end + 1, STEP):
        sim.now = time
        if time >= t.now + shock.clearance_ms:
            sim.zone.blocked.clear()
            for e in sim.edges.values():
                if e.alarm in ("obstacle", "fault", "unstable"):
                    e.alarm = ""
                    e.fault = e.unstable = e.obstacle = False
        active_before = sum(bool(e.order) for e in sim.edges.values())
        sim.movement(forecast=True)
        if sum(bool(e.order) for e in sim.edges.values()) < active_before and time < end:
            follow_on(sim)
        if not any(e.order or e.position != e.bay for e in sim.edges.values()):
            break
    if sim.violations != t.violations:
        raise ValueError("Unsafe rollout")
    return sim, fee


def rollout(t, plan, shock, mode, horizon=15000, *, motion=None):
    sim, fee = motion if motion is not None else project_motion(t, plan, shock, horizon)
    end = t.now + horizon
    times = dock_times(sim.ledger, t.now, shock.service_ms)
    guarded = mode == "guarded"
    frontier = mode == "frontier"
    fees = score_contracts(
        sim.ledger, times, "pallet" if frontier else "shipment" if guarded else mode
    )
    control = score_contracts(sim.ledger, times, "pallet") if guarded else {}
    misses = {}
    known = jobs(t)
    # Apply approved economic weights only to the forecast. Actual settlement
    # always uses the unmodified tariff and measured battery consumption.
    for sid in fees:
        shipment = sim.ledger.shipments[sid]
        if shipment.cutoff > end:
            fees[sid] = 0
            if guarded:
                control[sid] = 0
            continue
        factors = [
            t.policy_for(known[k]).sla for k in sim.ledger.shipments[sid].required if k in known
        ]
        factor = fmean(factors) if factors else t.policy.sla
        fees[sid] *= factor
        if guarded:
            customer = shipment.customer or sid
            misses[customer] = misses.get(customer, 0) + int(
                any(
                    times.get(sid, {}).get(p, end + 1) > shipment.cutoff
                    for p in shipment.required.values()
                )
            )
            control[sid] *= factor
    missing = {
        key
        for sid, s in sim.ledger.shipments.items()
        for key, p in s.required.items()
        if p not in s.loaded and (times.get(sid, {}).get(p, end + 1) > min(s.cutoff, end))
    }
    remaining = jobs(sim)
    uncontracted = [j for j in remaining.values() if j.key not in sim.ledger.by_order]
    exposure = sum(sim.bridge.late(j, end) for j in uncontracted)
    independent = sim.loss - t.loss + exposure
    backlog = 12 * sum(
        t.policy_for(known[k]).congestion if k in known else t.policy.congestion
        for k in missing | {j.key for j in uncontracted}
    )
    operating = sim.cost - t.cost - fee - (sim.loss - t.loss)
    diagnostic = {}
    if frontier:
        bounds = []
        for duration in sorted({1000, 1500, 2000, shock.service_ms}):
            projected = fifo_projection(sim.ledger, t.now, duration)
            outstanding = {
                sid: len(sim.ledger.shipments[sid].required) - len(ack)
                for sid, ack in projected.items()
            }
            loss = sum(score_contracts(sim.ledger, projected).values()) + 12 * sum(
                outstanding.values()
            )
            bounds.append((outstanding, loss + operating + fee + independent))
        diagnostic["bounds"] = bounds
    return dict(
        **diagnostic,
        **(
            dict(
                control=sum(control.values()) + independent + operating + fee + backlog,
                misses=misses,
                outstanding=len(missing) + len(uncontracted),
            )
            if guarded
            else {}
        ),
        contract=sum(fees.values()),
        independent=independent,
        operation=operating,
        switch=fee,
        backlog=backlog,
        by_shipment=fees,
        total=sum(fees.values()) + independent + operating + fee + backlog,
    )


PARTS = ("contract", "independent", "operation", "switch", "backlog", "total")


def paired(t, plans, scenarios, mode="shipment", deadline=float("inf")):
    if not scenarios or not plans or plans[0] != WAIT:
        raise ValueError("Missing common control or samples")
    baseline = None
    results = []
    disturbed = bool(t.zone.blocked) or any(e.alarm for e in t.edges.values())
    if mode == "frontier" and not disturbed:
        mode = "pallet"
    for plan in plans:
        samples = []
        # The dock does not change routes in this model. Reuse a displacement
        # trace only when opening time cannot distinguish physical trajectories.
        motion = None
        for shock in scenarios:
            if monotonic() >= deadline:
                return results
            if motion is None or disturbed:
                motion = project_motion(t, plan, shock, 15000)
            samples.append(rollout(t, plan, shock, mode, motion=motion))
        if monotonic() >= deadline:
            return results
        if not all(isfinite(s[k]) for s in samples for k in PARTS):
            raise ValueError("Invalid score")
        costs = {k: fmean(s[k] for s in samples) for k in PARTS}
        if baseline is None:
            baseline = samples
        delta = {k: fmean(s[k] - b[k] for s, b in zip(samples, baseline)) for k in PARTS}
        clients = {}
        for sid in samples[0]["by_shipment"]:
            customer = t.ledger.shipments[sid].customer or sid
            effect = fmean(
                s["by_shipment"][sid] - b["by_shipment"][sid] for s, b in zip(samples, baseline)
            )
            clients[customer] = clients.get(customer, 0) + effect
        results.append(
            dict(
                plan=asdict(plan),
                expected=costs,
                delta=delta,
                customers=clients,
                recovery_value=-delta["total"],
                scenario_totals=[s["total"] for s in samples],
            )
        )
        if mode == "frontier":
            results[-1]["bounds"] = [v for s in samples for v in s["bounds"]]
        if mode == "guarded":
            results[-1].update(
                control=fmean(s["control"] for s in samples),
                service=[(s["outstanding"], s["misses"]) for s in samples],
            )
    return results


def protects(row, reference):
    return all(
        n <= old and all(misses[k] <= prior[k] for k in prior)
        for (n, misses), (old, prior) in zip(row["service"], reference["service"], strict=True)
    )


def choose(t, plans, results):
    """Only a complete paired evaluation may win. Never issue actions on an empty set."""
    if not results:
        return None
    eligible = []
    controls = []
    for plan, row in zip(plans, results):
        if row["plan"] != asdict(plan) or reject(t, plan):
            continue
        threshold = sum(
            t.policy_for(t.edges[name].order).theta * t.edges[name].spent
            for name in changed_trucks(t, plan)
            if t.edges[name].order
        )
        if plan == WAIT or row["recovery_value"] > threshold + 1e-9:
            eligible.append((plan, row))
        if "control" in row and (
            plan == WAIT or results[0]["control"] - row["control"] > threshold + 1e-9
        ):
            controls.append((plan, row))
    if controls:
        _, ref = min(controls, key=lambda item: item[1]["control"])
        eligible = [(p, r) for p, r in eligible if protects(r, ref)]
    if not eligible:
        return None
    baseline, ref = min(eligible, key=lambda x: x[1]["expected"]["total"])
    if "bounds" not in ref:
        return baseline
    # Compare like-for-like routings, against an executable B1 fallback.
    # Preserve even partial service at shipment granularity on every common sample.
    best = baseline
    saving = 0
    for p, r in eligible:
        diffs = []
        for (left, cost), (right, control) in zip(r["bounds"], ref["bounds"], strict=True):
            if any(left.values()) or cost > control + 1e-8:
                break
            diffs.append(control - cost)
        else:
            if fmean(diffs) > saving + 1e-8:
                best, saving = p, fmean(diffs)
    ref["reference"] = True
    results[plans.index(best)]["improvement"] = saving
    return best
