"""R06. Single-writer two-phase simulation, no physical interface."""

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from math import isfinite
from time import monotonic
from .agents import STEP

from .economics import choose, enact, paired, shocks
from .recovery import changed_trucks, jobs, options, partition, reject, WAIT


def revision(t):
    """Snapshot comparison includes model, bridge, stock, locks, loads and plan."""
    return deepcopy(
        (
            t.plan_version,
            t.policy,
            t.trial,
            getattr(t, "trial_aisle", None),
            t.edges,
            t.pending,
            t.zone,
            t.bridge,
            t.stop,
            t.online,
            t.wan,
            t.ledger.shipments,
            t.deferred,
            t.bypass,
            t.pricing,
            t.forecast_version,
            tuple(t.clearance_samples),
            tuple(t.service_samples),
            t.blockers,
            max(STEP, ((t.now + STEP - 1) // STEP) * STEP),
        )
    )


@dataclass
class Transaction:
    key: str
    plan: object
    version: int
    state: tuple
    deadline: int
    required: set
    received: set = field(default_factory=set)
    uncertain: bool = False


def record(t, tx, status, **data):
    t.emit("commit", tx=tx.key, version=tx.version, status=status, **data)
    return status


def prepare(t, plan, snapshot, gain, ttl=500):
    if t.tx or plan == WAIT or snapshot != revision(t) or reject(t, plan) or ttl <= 0:
        return None
    moving = changed_trucks(t, plan)
    threshold = sum(
        t.policy_for(t.edges[n].order).theta * t.edges[n].spent for n in moving if t.edges[n].order
    )
    if not isfinite(gain) or gain <= threshold + 1e-9:
        return None
    t.nonce += 1
    required = {"accept:" + a.truck for a in plan.changes}
    required.update("cancel:" + n for n in moving if t.edges[n].order)
    required.add("bridge")  # the local Bridge, independent of WAN except for rebooking
    tx = Transaction(
        f"v{t.plan_version}-{t.nonce}", plan, t.plan_version, snapshot, t.now + ttl, required
    )
    t.tx = tx
    # One pending writer. Reserve the new resources before requesting cancellations.
    t.holds = {jobs(t)[a.job].aisle: a.truck for a in plan.changes}
    record(
        t,
        tx,
        "prepared",
        holds=dict(t.holds),
        old=dict(t.zone.locks),
        required=sorted(required),
        expires=tx.deadline,
        plan=asdict(plan),
    )
    return tx.key


def check(t):
    tx = t.tx
    if not tx:
        return "idle"
    if tx.uncertain:
        return "uncertain"
    if (
        t.now >= tx.deadline
        or revision(t) != tx.state
        or reject(t, tx.plan)
        or t.holds != {jobs(t)[a.job].aisle: a.truck for a in tx.plan.changes}
    ):
        tx.uncertain = True
        return record(t, tx, "uncertain", missing=sorted(tx.required - tx.received))
    return "pending"


def ack(t, key, source):
    tx = t.tx
    if not tx or tx.key != key:
        return "duplicate" if key in t.resolved else "stale"
    if check(t) != "pending":
        return "uncertain"
    if source not in tx.required:
        return "invalid"
    if source in tx.received:
        return "duplicate"
    tx.received.add(source)
    record(t, tx, "ack", source=source)
    if tx.received != tx.required:
        return "pending"
    # Stage events on a copy. Publish only after ownership and reservation checks.
    clone = deepcopy(t)
    enact(clone, tx.plan)
    owners = [e.order.key for e in clone.edges.values() if e.order]
    if (
        len(owners) != len(set(owners))
        or set(owners) & clone.pending.keys()
        or any(
            e.order and clone.zone.locks.get(e.order.aisle) != e.name for e in clone.edges.values()
        )
    ):
        tx.uncertain = True
        return record(t, tx, "uncertain", reason="ownership")
    for attr in ("edges", "pending", "zone", "bridge", "cost", "deferred"):
        setattr(t, attr, getattr(clone, attr))
    t.plan_version += 1
    t.resolved.add(key)
    t.tx = None
    t.holds = {}
    for event in clone.bus.tap:
        t.emit(event["topic"], **{k: v for k, v in event.items() if k not in ("seq", "t", "topic")})
    for a in tx.plan.changes:
        edge = t.edges[a.truck]
        t.emit(
            "eta_proposal",
            version=t.plan_version,
            job=a.job,
            truck=a.truck,
            eta=edge.eta,
            destination="local_bridge",
            wan=t.wan,
        )
    return record(t, tx, "committed", new_version=t.plan_version, locks=dict(t.zone.locks))


def reconcile(t, key, owners, locks, confirmed):
    """Abort only with explicit evidence of the unchanged old ownership and occupancy."""
    tx = t.tx
    if not tx or tx.key != key or not t.online or not tx.uncertain:
        return "rejected"
    current = {n: e.order.key for n, e in t.edges.items() if e.order}
    previous = {n: e.order.key for n, e in tx.state[4].items() if e.order}
    moving = changed_trucks(t, tx.plan)
    if (
        owners != current
        or locks != t.zone.locks
        or set(confirmed) != tx.required
        or any(
            current.get(k) != previous.get(k)
            or t.edges[k].position != tx.state[4][k].position
            or t.edges[k].loaded != tx.state[4][k].loaded
            for k in moving
        )
        or any(locks.get(k) != v for k, v in tx.state[6].locks.items() if v in moving)
    ):
        return "rejected"
    t.holds = {}
    t.tx = None
    t.resolved.add(key)
    t.dirty = True
    return record(t, tx, "rollback", owners=current, locks=dict(locks))


def solve(t):
    """Read-only solver, also used on an isolated snapshot during live simulation."""
    start = monotonic()
    deadline = start + t.budget_ms / 1000
    state = revision(t)
    plans, reasons = options(t, deadline)
    scenarios = shocks(t)
    scores = paired(t, plans, scenarios, t.pricing, deadline) if plans else []
    selected = choose(t, plans, scores)
    elapsed = (monotonic() - start) * 1000
    incomplete = len(scores) < len(plans) or "budget" in reasons or elapsed > t.budget_ms
    if incomplete and t.pricing == "frontier":
        selected = None
    report = dict(
        simulated_ack=t.auto_ack,
        version=t.plan_version,
        pricing=t.pricing,
        model=t.forecast_version,
        incidents=list(t.recent_incidents),
        partition=partition(t),
        scenarios=[asdict(x) for x in scenarios],
        scores=scores,
        rejected=reasons,
        plan=asdict(selected) if selected else None,
        wall_ms=elapsed,
        timed_out=incomplete,
        reason="validated" if selected else "hold_escalate",
    )
    gain = scores[plans.index(selected)]["recovery_value"] if selected else 0
    return state, selected, gain, report


def publish(t, solution):
    state, selected, gain, report = solution
    if state != revision(t):
        t.emit("commit_refused", reason="stale_snapshot")
        t.dirty = True
        return
    t.emit("decision", **report)
    t.recent_incidents.clear()
    if not selected or selected == WAIT:
        return
    key = prepare(t, selected, state, gain)
    if key is None:
        t.emit("commit_refused", reason="stale_or_infeasible")
        return
    if t.auto_ack:
        for source in sorted(t.tx.required):
            ack(t, key, source)


def orchestrate(t):
    publish(t, solve(t))
