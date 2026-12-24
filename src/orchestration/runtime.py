"""Single-writer Digital Twin. Live timers and replay use the same transitions."""

from collections import defaultdict, deque
from dataclasses import asdict
from math import isfinite
from queue import SimpleQueue
from .ledger import Ledger, identifier, validate_contract
from .impact import Incidents
from .commit import check as check_transaction, orchestrate
from .recovery import changed_trucks

from .agents import (
    AISLES,
    DISPATCH,
    HEARTBEAT,
    HORIZON,
    REFLEX,
    STEP,
    WATCH,
    Bridge,
    Edge,
    Order,
    Policy,
    Zone,
    auction,
    watchdog,
)


class EventBus:
    def __init__(self):
        self.routes = defaultdict(list)
        self.tap = deque(maxlen=50000)
        self.outbox = SimpleQueue()
        self.sequence = 0

    def publish(self, t, topic, **data):
        self.sequence += 1
        event = dict(seq=self.sequence, t=t, topic=topic, **data)
        self.tap.append(event)
        self.outbox.put(event)
        for handler in self.routes[topic]:
            handler(event)


class Twin:
    def __init__(
        self,
        policy=Policy(),
        cold_factor=1.9,
        *,
        bypass=False,
        pricing="pallet",
        auto_ack=True,
        budget_ms=500,
    ):
        self.now = 0
        self.policy = policy
        self.trial = None
        self.cold_factor = cold_factor
        self.edges = {
            e.name: e
            for e in (
                Edge("A", efficiency=0.82),
                Edge("B", 1600, ("standard", "long"), efficiency=1.12),
                Edge("C", battery=54),
            )
        }
        self.zone, self.bridge = Zone(), Bridge()
        self.ledger = Ledger()
        self.incidents = Incidents()
        self.bypass = bypass
        self.wan = True
        self.deferred = {}
        if pricing not in ("legacy", "shipment", "pallet", "guarded", "frontier"):
            raise ValueError("Invalid dispatch mode")
        self.pricing = pricing
        self.auto_ack = auto_ack
        self.budget_ms = budget_ms
        self.plan_version = self.nonce = 0
        self.forecast_version = "physical-v1"
        self.tx = None
        self.holds = {}
        self.resolved = set()
        self.recent_incidents = []
        self.async_solve = None
        self.block_start = {}
        self.blockers = set()
        self.service_samples = deque(maxlen=100)
        self.clearance_samples = deque(maxlen=100)
        self.awaiting_load = {}
        self.pending, self.seen = {}, set()
        self.online = True
        self.link_deadline = None
        self.stop = False
        self.dirty = True
        self.cost = self.loss = 0.0
        self.done = self.violations = 0
        self.connect()

    def connect(self):
        self.bus = EventBus()
        for topic in (
            "order",
            "sensor",
            "block",
            "network",
            "wan",
            "supply",
            "emergency",
            "contract",
            "eta",
            "loaded",
        ):
            self.bus.routes[topic].append(self.receive)
        self.bus.routes["interrupt"].append(self.invalidate)
        self.bus.routes["heartbeat"].append(self.observe)
        self.telemetry = {}

    def __getstate__(self):
        return {k: v for k, v in vars(self).items() if k not in ("bus", "telemetry", "async_solve")}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.async_solve = None
        self.connect()

    def emit(self, topic, **data):
        self.bus.publish(self.now, topic, **data)

    def observe(self, event):
        self.telemetry[event["truck"]] = event
        edge = self.edges[event["truck"]]
        if (
            edge.order
            and not edge.alerted
            and (
                self.now > edge.eta + STEP
                or (
                    edge.steps >= 2
                    and edge.energy > 1.2 * edge.predicted_usage * edge.steps / edge.planned_steps
                )
            )
        ):
            edge.alerted = True
            self.incidents.record(self, "deviation", edge.name, instant=True, truck=edge.name)
            self.emit(
                "deviation_details",
                truck=edge.name,
                overdue_ms=max(0, self.now - edge.eta),
                energy=edge.energy,
                planned=edge.predicted_usage,
            )

    def invalidate(self, event):
        if "incident_id" in event:
            self.recent_incidents.append(event["incident_id"])
        self.dirty = True

    def receive(self, event):
        kind = event["topic"]
        data = event["payload"]
        if not self.incidents.accept(self, kind, data):
            return
        if kind not in ("order", "eta"):
            self.incidents.observe(self, kind, data)
        data = {k: v for k, v in data.items() if k != "source_id"}
        if kind in ("contract", "eta", "loaded"):
            if (
                kind == "contract" and self.seen.intersection(data["required"])
            ) or not self.ledger.receive(kind, data, self.now):
                self.emit("rejected_input", reason="contract_state")
                return
            if kind == "loaded":
                row = self.awaiting_load.pop(data["pallet"])
                s = self.ledger.shipments[data["shipment"]]
                self.service_samples.append(max(1, self.now - s.staged[data["pallet"]]))
                self.done += 1
                self.emit("complete", **row, confirmed_at=self.now)
        elif kind == "order":
            s = self.ledger.by_order.get(data["key"])
            if s:
                if s.closed or data.get("dock", s.dock) != s.dock:
                    self.emit("rejected_input", reason="contract_closed_or_wrong_dock")
                    return
                data = dict(data, dock=s.dock, due=s.cutoff)
            job = Order(**data)
            if job.key in self.seen:
                return
            self.seen.add(job.key)
            self.pending[job.key] = job
        elif kind == "supply":
            price = data.get("tariff", self.bridge.tariff)
            if not isfinite(price) or price <= 0:
                raise ValueError("Invalid tariff")
            self.bridge.tariff = price
            self.bridge.stock.update(data.get("stock", {}))
            self.bridge.docks.update(data.get("docks", {}))
        elif kind == "wan":
            self.wan = data["online"]
        elif kind == "network":
            self.online = data["online"]
            self.link_deadline = (
                self.now + data["lease_ms"] if self.online and "lease_ms" in data else None
            )
            if not self.online and not self.tx and not self.economic():
                for e in self.edges.values():
                    if e.order and not e.loaded:
                        self.cancel(e, "offline")
        elif kind == "block":
            cell = data["cell"]
            cause = (cell, data.get("reason", "block"))
            if data["active"]:
                self.blockers.add(cause)
                self.block_start.setdefault(cell, self.now)
            else:
                self.blockers.discard(cause)
                if any(c == cell for c, _ in self.blockers):
                    return
                if cell in self.block_start:
                    self.clearance_samples.append(max(1, self.now - self.block_start.pop(cell)))
            (self.zone.blocked.add if data["active"] else self.zone.blocked.discard)(cell)
            for e in self.edges.values():
                if (
                    data["active"]
                    and e.order
                    and e.order.aisle == cell
                    and not e.loaded
                    and not self.tx
                    and not self.economic()
                ):
                    self.cancel(e, "blocked")
        else:
            targets = self.edges.values() if kind == "emergency" else [self.edges[data["truck"]]]
            for e in targets:
                if kind == "emergency":
                    self.stop = data["active"]
                else:
                    for key in ("fault", "unstable", "obstacle", "reverse_clear"):
                        if key in data:
                            setattr(e, key, data[key])
                if (
                    e.fault
                    and e.order
                    and not e.loaded
                    and e.position in (e.bay, e.approach)
                    and not self.tx
                    and not self.economic()
                ):
                    self.cancel(e, "fault")
        self.bridge.horizon(self.now, self.pending.values())
        if kind in ("order", "eta"):
            self.incidents.observe(self, kind, event["payload"])
        self.dirty = True

    def cancel(self, e, reason):
        if e.loaded:
            raise RuntimeError("Cannot release a carried pallet")
        job = e.order
        self.zone.release(e)
        self.pending[job.key] = job
        if job.aisle in self.bridge.stock:
            self.bridge.stock[job.aisle] += 1
        self.emit("cancel", truck=e.name, job=job.key, reason=reason, waste=e.spent)
        e.order = None
        e.detour = False
        e.steps = e.spent = e.energy = 0
        self.dirty = True

    def policy_for(self, job):
        aisle = getattr(self, "trial_aisle", "COLD")
        return self.trial if self.trial and job.aisle == aisle else self.policy

    def economic(self):
        return self.pricing != "legacy" and bool(self.ledger.shipments)

    def dispatch(self):
        self.dirty = False
        if not self.online or self.stop or self.tx:
            return
        for e in self.edges.values():
            if e.position == e.bay and not e.order and not e.alarm and not e.charging:
                if e.battery < 22 or (
                    self.bridge.tariff < 0.7 and e.battery < 65 and not self.bridge.surge
                ):
                    e.charging = True
                    self.emit("charge", truck=e.name, tariff=self.bridge.tariff)
        jobs = list(self.pending.values()) + [e.order for e in self.edges.values() if e.order]
        self.zone.waits = {a: max(0, sum(j.aisle == a for j in jobs) - 1) for a in AISLES}
        if self.economic():
            if any(self.active_job(j) for j in jobs):
                (self.async_solve or orchestrate)(self)
            elif not jobs:
                self.recent_incidents.clear()
            return
        self.recent_incidents.clear()
        jobs = [j for j in jobs if self.active_job(j)]
        winners = auction(
            self.edges.values(), jobs, self.now, self.bridge, self.zone, self.policy_for
        )
        for bid in winners:
            e = self.edges[bid.truck]
            j = bid.job
            if j == e.order:
                continue
            if e.order:
                self.cancel(e, "preempt")
                e.no_switch_until = self.now + DISPATCH
            self.zone.locks[j.aisle] = e.name
            e.order = self.pending.pop(j.key)
            if j.aisle in self.bridge.stock:
                self.bridge.stock[j.aisle] -= 1
            e.last_move = self.now
            e.quote = bid.price
            e.planned_steps = (bid.eta - self.now) // STEP
            e.eta, e.predicted_usage, e.alerted = bid.eta, bid.use, False
            self.emit(
                "award",
                truck=e.name,
                job=j.key,
                aisle=j.aisle,
                price=bid.price,
                delay=bid.delay,
                eta=bid.eta,
                planned_usage=bid.use,
                policy=asdict(self.policy_for(j)),
            )

    def active_job(self, job):
        s = self.ledger.by_order.get(job.key)
        return not s or (not s.closed and s.cutoff > self.now and s.shipment not in self.deferred)

    def stalled(self):
        return [
            (e.name, e.last_move, self.bridge.delay(e.order, self.now))
            for e in self.edges.values()
            if e.order and e.position == e.approach
        ]

    def retreat(self, name):
        if self.tx:
            return
        if not name or name != watchdog(self.now, self.stalled()):
            return
        e = self.edges[name]
        if (
            e.alarm
            or not e.reverse_clear
            or e.bay in self.zone.blocked
            or e.position in self.zone.blocked
        ):
            self.emit("hold", truck=name, reason="bay_not_clear")
            return
        self.cancel(e, "watchdog")
        e.cooldown = self.now + 5000
        self.emit("yield", truck=name, bay=e.bay)

    def movement(self, *, forecast=False):
        fleet = list(self.edges.values())
        held = changed_trucks(self, self.tx.plan) if self.tx else set()
        if self.economic() and not self.online:
            held.update(e.name for e in fleet if not e.loaded and e.order)
        moves = self.zone.reserve(fleet, held)
        charging = next((e for e in fleet if e.charging and not e.alarm), None)
        for e in fleet:
            e.speed = 0
            if e.name in held:
                continue
            if e == charging:
                e.battery = min(100, e.battery + 2)
                if e.battery >= 90:
                    e.charging = False
                    self.dirty = True
            dest = moves[e.name]
            if (
                not e.order
                and e.position == e.approach
                and not e.alarm
                and e.reverse_clear
                and e.bay not in self.zone.blocked
                and e.position not in self.zone.blocked
            ):
                dest = e.bay
            if dest == e.position:
                continue
            if (
                e.alarm
                or dest in self.zone.blocked
                or (dest in AISLES and self.zone.locks.get(dest) != e.name)
            ):
                self.violations += 1
                raise RuntimeError("Invalid movement")
            e.position = dest
            e.last_move = self.now
            e.speed = 1
            cold = e.order and e.order.aisle == "COLD"
            policy = self.policy_for(e.order) if forecast and e.order else None
            factor = policy.cold if policy else self.cold_factor
            use = 0.4 * e.efficiency * (factor if cold else 1.0)
            wear = (1 + max(0, 35 - e.battery) / 5) * (policy.wear if policy else 1)
            expense = use * (self.bridge.tariff + wear)
            e.battery -= use
            self.cost += expense
            if not e.order:
                self.emit("park" if dest == e.bay else "return", truck=e.name, cost=expense)
                continue
            e.energy += use
            e.steps += 1
            e.spent += expense
            if dest in AISLES:
                e.loaded = True
                self.emit("pickup", truck=e.name, job=e.order.key)
            if dest == e.bay:
                j = e.order
                shipment = self.ledger.by_order.get(j.key)
                late = 0 if shipment else self.bridge.late(j, self.now)
                self.loss += late
                self.cost += late
                row = dict(
                    truck=e.name,
                    job=j.key,
                    aisle=j.aisle,
                    cost=e.spent + late,
                    late=late,
                    energy=e.energy,
                    base=0.4 * e.steps * e.efficiency,
                    forecast=e.quote,
                    battery=e.battery,
                    offline=not self.online,
                )
                if shipment:
                    pallet = shipment.required[j.key]
                    row.update(pallet=pallet, shipment=shipment.shipment, dock=shipment.dock)
                    shipment.staged[pallet] = self.now
                    self.awaiting_load[pallet] = row
                    self.emit("staged", **row)
                else:
                    self.done += 1
                    self.emit("complete", **row)
                self.zone.release(e)
                e.loaded = False
                e.detour = False
                e.order = None
                e.steps = e.spent = e.energy = 0
                self.dirty = True

    def tick(self, inputs=(), monitor=None):
        for kind, data in inputs:
            try:
                validate(kind, data)
            except (TypeError, ValueError, KeyError, OverflowError):
                self.emit("rejected_input", reason="schema")
                continue
            self.emit(kind, payload=data)
        if self.link_deadline is not None and self.now >= self.link_deadline:
            self.emit("network", payload={"online": False})
        if self.tx:
            check_transaction(self)
        for e in self.edges.values():
            reason = "emergency" if self.stop else e.reflex()
            if reason != e.alarm:
                e.alarm = reason
                e.speed = 0
                self.emit("brake" if reason else "clear", truck=e.name, reason=reason)
                self.dirty = True
        if self.now % WATCH == 0:
            self.incidents.review(self)
            if monitor is None:
                self.retreat(watchdog(self.now, self.stalled()))
            else:
                monitor(self)
        if self.now % HORIZON == 0:
            self.bridge.horizon(self.now, self.pending.values())
            self.emit(
                "horizon",
                surge=self.bridge.surge,
                tariff=self.bridge.tariff,
                docks=dict(self.bridge.docks),
            )
            self.dirty = True
        if self.dirty or self.now % DISPATCH == 0:
            self.dispatch()
        if self.now and self.now % STEP == 0:
            self.movement()
        for charge in self.ledger.close_due(self.now):
            self.loss += charge["fee"]
            self.cost += charge["fee"]
            self.emit("settled", **charge)
        if self.now % HEARTBEAT == 0:
            for e in self.edges.values():
                self.emit(
                    "heartbeat",
                    truck=e.name,
                    cell=e.position,
                    battery=e.battery,
                    speed=e.speed,
                    load=e.order.kg if e.loaded else 0,
                    used=e.energy,
                    alarm=e.alarm,
                    mode="central" if self.online else "local",
                )
        self.now += REFLEX


def validate(kind, data):
    """Check the simulation input boundary before mutating or recording state."""
    schemas = {
        "sensor": {"truck", "fault", "obstacle", "unstable", "reverse_clear"},
        "supply": {"docks", "stock", "tariff"},
        "emergency": {"active"},
        "network": {"online", "lease_ms"},
        "wan": {"online"},
        "block": {"active", "cell", "reason"},
    }
    if type(data) is not dict:
        raise ValueError
    if "source_id" in data:
        if kind not in (
            "sensor",
            "block",
            "order",
            "network",
            "emergency",
            "eta",
        ) or not identifier(data["source_id"]):
            raise ValueError
        data = {k: v for k, v in data.items() if k != "source_id"}
    if kind in ("contract", "eta", "loaded"):
        return validate_contract(kind, data)
    if kind == "order":
        j = Order(**data)
        if not (
            all(type(k) is str for k in (j.key, j.dock, j.fork))
            and type(j.kg) is int
            and type(j.urgent) is bool
            and 0 < j.penalty <= 1e9
            and abs(j.due) < 10**15
        ):
            raise ValueError
        return
    if kind not in schemas or data.keys() - schemas[kind]:
        raise ValueError
    if kind == "sensor" and data["truck"] not in ("A", "B", "C"):
        raise ValueError
    if kind == "block" and (
        not identifier(data["cell"])
        or data.get("reason", "block") not in ("block", "manual_vehicle")
    ):
        raise ValueError
    if kind == "network" and (
        type(data.get("lease_ms", 1)) is not int or data.get("lease_ms", 1) <= 0
    ):
        raise ValueError
    if kind == "supply":
        if not 0 < data.get("tariff", 1) <= 1e6:
            raise ValueError
        for key in ("docks", "stock"):
            if not isinstance(data.get(key, {}), dict):
                raise ValueError
            for k, n in data.get(key, {}).items():
                if type(k) is not str or type(n) is not int or n < 0 or n > 10**15:
                    raise ValueError
                if key == "stock" and k not in AISLES:
                    raise ValueError
    if kind in ("block", "emergency", "network", "wan"):
        if type(data["online" if kind in ("network", "wan") else "active"]) is not bool:
            raise ValueError
    if kind == "sensor" and any(type(v) is not bool for k, v in data.items() if k != "truck"):
        raise ValueError
