"""R04. Bounded local neighbourhood on the three-truck graph, never a vehicle command."""

from dataclasses import dataclass
from itertools import combinations, product
from time import monotonic

from .agents import FLOOR

BYPASS = ("bypass-in", "bypass-out")


@dataclass(frozen=True, order=True)
class Assignment:
    truck: str
    job: str
    detour: bool = False


@dataclass(frozen=True)
class Plan:
    action: str
    changes: tuple[Assignment, ...] = ()
    defer: str = ""  # shipment with a previously authorised replacement slot


WAIT = Plan("wait")


def partition(t):
    frozen = {}
    flexible = {}
    for name, e in t.edges.items():
        if not e.order:
            continue
        if (
            e.loaded
            or e.position not in (e.bay, e.approach)
            or (e.alarm and not e.fault)
            or e.no_switch_until > t.now
            or e.position in t.zone.blocked
        ):
            frozen[name] = e.order.key
        else:
            flexible[name] = e.order.key
    return dict(
        frozen=frozen,
        flexible=flexible,
        open=sorted(t.pending),
        occupied={e.position: e.name for e in t.edges.values()},
    )


def jobs(t):
    return {**t.pending, **{e.order.key: e.order for e in t.edges.values() if e.order}}


def path(edge, job, detour):
    prefix = () if edge.position == edge.approach else (edge.approach,)
    return prefix + (BYPASS if detour else ("cross",)) + (job.aisle, "out", "dock", edge.bay)


def changed_trucks(t, plan):
    keys = {a.job for a in plan.changes}
    return {a.truck for a in plan.changes} | {
        e.name for e in t.edges.values() if e.order and e.order.key in keys
    }


def reject(t, plan):
    """Check the complete proposed ownership map. Existing locks may only move atomically."""
    if t.stop or not t.online:
        return "protected_or_offline"
    if plan == WAIT:
        return ""
    known = jobs(t)
    parts = partition(t)
    moving = changed_trucks(t, plan)
    if not plan.changes or len(plan.changes) > 2 or parts["frozen"].keys() & moving:
        return "frozen"
    if len(set(a.job for a in plan.changes)) != len(plan.changes) or len(
        {a.truck for a in plan.changes}
    ) != len(plan.changes):
        return "duplicate"
    if plan.defer:
        s = t.ledger.shipments.get(plan.defer)
        if (
            not s
            or s.closed
            or s.makeup is None
            or s.makeup <= s.cutoff
            or not t.wan
            or s.staged
            or s.loaded
            or plan.defer in t.deferred
            or not any(
                t.edges[name].order and t.edges[name].order.key in s.required for name in moving
            )
        ):
            return "unconfirmed_makeup"
        if any(
            e.order and e.order.key in s.required and e.name not in moving for e in t.edges.values()
        ):
            return "frozen"
        if any(a.job in s.required for a in plan.changes):
            return "deferred_job"
    for name in moving:
        old = t.edges[name].order if name in t.edges else None
        if old and all(a.job != old.key for a in plan.changes):
            s = t.ledger.by_order.get(old.key)
            if s and s.makeup is not None and s.shipment != plan.defer:
                return "makeup_required"
    reserved = set()
    for a in plan.changes:
        e = t.edges.get(a.truck)
        j = known.get(a.job)
        if e is None or j is None:
            return "unknown"
        s = t.ledger.by_order.get(j.key)
        if s and (s.closed or t.now >= s.cutoff or s.shipment in t.deferred):
            return "closed"
        if (
            e.position not in (e.bay, e.approach)
            or e.loaded
            or e.alarm
            or e.charging
            or e.cooldown > t.now
            or e.fault
            or e.unstable
            or e.obstacle
        ):
            return "unavailable"
        if e.position in t.zone.blocked or j.kg > e.capacity or j.fork not in e.forks:
            return "equipment"
        owner = t.zone.locks.get(j.aisle)
        if j.aisle in reserved or (
            owner is not None
            and (
                owner not in moving
                or not t.edges[owner].order
                or t.edges[owner].order.aisle != j.aisle
            )
        ):
            return "reservation"
        reserved.add(j.aisle)
        if j.key in t.pending and t.bridge.stock.get(j.aisle, 1) <= 0 and owner is None:
            return "stock"
        if a.detour and not t.bypass:
            return "no_alternate"
        route = path(e, j, a.detour)
        if t.zone.blocked.intersection(route):
            return "blocked"
        if any(
            other.name != e.name and other.position in route and other.alarm
            for other in t.edges.values()
        ):
            return "occupied"
        usage = len(route) * e.efficiency * 0.4 * (2 if j.aisle == "COLD" else 1)
        if e.battery - usage <= FLOOR:
            return "battery"
    for name in moving:
        e = t.edges[name]
        if e.position == e.approach and not any(a.truck == name for a in plan.changes):
            if not e.reverse_clear or e.bay in t.zone.blocked:
                return "no_exit"
    return ""


def options(t, deadline, limit=96):
    """Always consider hold first. Stop expanding on deadline, leaving only checked plans."""
    if reject(t, WAIT):
        return [], {"protected_or_offline": 1}
    candidates = [WAIT]
    rejected = {}
    parts = partition(t)
    known = jobs(t)
    eligible = [k for k in known if k not in parts["frozen"].values() and t.active_job(known[k])]
    owners = {v: k for k, v in parts["flexible"].items()}
    edges = [e for e in t.edges.values() if e.name not in parts["frozen"]]
    eligible.sort(key=lambda k: (not known[k].urgent, known[k].due, k))

    def proposals():
        for n in (1, 2):
            for keys in combinations(eligible, n):
                for names in product([e.name for e in edges], repeat=n):
                    if len(set(names)) != n:
                        continue
                    for routes in product((False, True) if t.bypass else (False,), repeat=n):
                        moves = tuple(
                            Assignment(name, key, route)
                            for key, name, route in zip(keys, names, routes)
                        )
                        if any(
                            owners.get(a.job) == a.truck and t.edges[a.truck].detour == a.detour
                            for a in moves
                        ):
                            continue
                        action = (
                            "swap"
                            if n == 2
                            else "detour"
                            if any(routes)
                            else "transfer"
                            if keys[0] in owners
                            else "assign"
                        )
                        yield Plan(action, moves)
                        if n == 1 and names[0] in parts["flexible"]:
                            old = t.ledger.by_order.get(parts["flexible"][names[0]])
                            if old and old.makeup is not None:
                                yield Plan("defer", moves, old.shipment)

    for p in proposals():
        if monotonic() >= deadline or len(candidates) >= limit:
            rejected["budget"] = 1
            break
        reason = reject(t, p)
        if reason:
            rejected[reason] = rejected.get(reason, 0) + 1
        else:
            candidates.append(p)
    return candidates, rejected
