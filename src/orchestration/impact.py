"""R03. Incident lifetimes and affected commitments, independent of protection logic."""

from dataclasses import dataclass, field
from .agents import AISLES, STEP

SHARED = {"cross", "out", "dock"}


def dependencies(twin, truck=None, cell=None, order=None, shipment=None, fleet=False):
    """Capture before releases. Keep the affected jobs even after the original owner changes."""
    edges = list(twin.edges.values())
    jobs = {**twin.pending, **{e.order.key: e.order for e in edges if e.order}}
    linked = set()
    locks = dict(twin.zone.locks)
    trucks = {truck} if truck else set()
    affected = {order} if order else set()
    cells = {cell} if cell else set()
    groups = {shipment} if shipment else set()
    for name in list(trucks):
        e = twin.edges[name]
        if e.order:
            affected.add(e.order.key)
            if e.position in SHARED or e.position in AISLES:
                cells.add(e.position)
    if order in jobs:
        cells.add(jobs[order].aisle)
    if fleet or cells & SHARED:
        affected.update(jobs)
        trucks.update(e.name for e in edges if e.order or fleet)
    for k, j in jobs.items():
        if j.aisle in cells:
            affected.add(k)
    for e in edges:
        if e.position in cells or e.approach in cells or e.bay in cells:
            trucks.add(e.name)
        if e.order and (e.name in trucks or e.order.key in affected):
            trucks.add(e.name)
            affected.add(e.order.key)
            linked.add(("truck:" + e.name, "cell:" + e.position))
            if locks.get(e.order.aisle) == e.name:
                linked.add(("truck:" + e.name, "lock:" + e.order.aisle))
            linked.add(("truck:" + e.name, "order:" + e.order.key))
    for key in affected:
        if key in jobs:
            linked.add(("lock:" + jobs[key].aisle, "order:" + key))
        if key in twin.ledger.by_order:
            groups.add(twin.ledger.by_order[key].shipment)
    docks = {twin.ledger.shipments[s].dock for s in groups}
    # Include indirect competition for the loading slot and for all required pallets.
    for s in twin.ledger.shipments.values():
        if s.dock in docks and not s.closed:
            groups.add(s.shipment)
    for sid in sorted(groups):
        s = twin.ledger.shipments[sid]
        linked.add(("shipment:" + sid, "dock:" + s.dock))
        for key, p in s.required.items():
            affected.add(key)
            linked.update([("order:" + key, "pallet:" + p), ("pallet:" + p, "shipment:" + sid)])
    return dict(
        trucks=sorted(trucks),
        cells=sorted(cells),
        jobs=sorted(affected),
        shipments=sorted(groups),
        docks=sorted(docks),
        links=sorted(linked),
        held={e.name: e.order.key for e in edges if e.name in trucks and e.loaded and e.order},
        locks={a: k for a, k in locks.items() if k in trucks or a in cells},
    )


def classify(twin, graph, local):
    level = 0 if local else 1
    if len(graph["trucks"]) > 1 or set(graph["cells"]) & SHARED:
        level = 2
    threatened = []
    for sid in graph["shipments"]:
        s = twin.ledger.shipments[sid]
        if s.closed or len(s.loaded) == len(s.required):
            continue
        # Conservative screening horizon, not a probability or a new contractual deadline.
        if s.cutoff - twin.now <= 60 * STEP or (s.eta is not None and s.eta > s.cutoff):
            threatened.append(sid)
    return ("L3" if threatened else f"L{level}"), threatened


@dataclass
class Incidents:
    serial: int = 0
    open: dict = field(default_factory=dict)
    seen: dict = field(default_factory=dict)

    def accept(self, twin, kind, data):
        source = data.get("source_id")
        if source is None:
            return True
        key = (kind, source)
        if key in self.seen:
            twin.emit(
                "duplicate_input" if self.seen[key] == data else "rejected_input",
                reason="source_id",
                source_id=source,
            )
            return False
        self.seen[key] = dict(data)
        return True

    def record(
        self, twin, cause, subject, active=True, safety=False, source=None, instant=False, **seed
    ):
        key = (cause, subject)
        prior = self.open.get(key)
        if not active:
            if prior:
                self.open.pop(key)
                twin.emit("incident_closed", incident_id=prior["incident_id"], cause=cause)
            return
        if prior:
            return
        graph = dependencies(twin, **seed)
        level, threatened = classify(twin, graph, "truck" in seed)
        self.serial += 1
        row = dict(
            incident_id=f"I{self.serial:06d}",
            source_id=source,
            cause=cause,
            subject=subject,
            safety_stop=safety,
            level=level,
            threatened=threatened,
            graph=graph,
            needs_confirmation=level == "L3",
            plan_version=getattr(twin, "plan_version", 0),
        )
        if not instant:
            self.open[key] = row
        # Published rows are immutable snapshots. The gate never writes cutoffs.
        twin.emit(
            "interrupt",
            **row,
            scope={"L0": "local", "L1": "local", "L2": "fleet", "L3": "dock"}[level],
        )

    def review(self, twin):
        for key, row in list(self.open.items()):
            cause, subject = key
            seed = (
                {"truck": subject}
                if cause in ("fault", "unstable", "obstacle")
                else {"cell": subject}
                if cause in ("block", "manual_vehicle")
                else {"fleet": True}
            )
            graph = dependencies(twin, **seed)
            for field_name, values in row["graph"].items():
                if field_name in ("locks", "held"):
                    continue
                graph[field_name] = sorted(set(graph[field_name]) | set(values))
            level, risk = classify(twin, graph, "truck" in seed)
            if level > row["level"] or graph != row["graph"] or risk != row["threatened"]:
                level = max(row["level"], level)
                update = dict(
                    row, graph=graph, level=level, threatened=risk, needs_confirmation=level == "L3"
                )
                self.open[key] = update
                twin.emit("impact_update", **update)

    def observe(self, twin, kind, data):
        source = data.get("source_id")
        if kind == "sensor":
            for flag in ("fault", "unstable", "obstacle"):
                if flag in data:
                    self.record(
                        twin, flag, data["truck"], data[flag], True, source, truck=data["truck"]
                    )
        elif kind == "block":
            cell = data["cell"]
            reason = data.get("reason", "block")
            self.record(
                twin,
                reason,
                cell,
                data["active"],
                safety=reason == "manual_vehicle",
                source=source,
                cell=cell,
            )
        elif kind in ("emergency", "network"):
            active = data["active"] if kind == "emergency" else not data["online"]
            self.record(twin, kind, "fleet", active, kind == "emergency", source, fleet=True)
        elif kind == "order" and data.get("urgent"):
            self.record(twin, "urgent", data["key"], instant=True, source=source, order=data["key"])
        elif kind == "eta":
            self.record(
                twin,
                "eta",
                data["shipment"],
                instant=True,
                source=source,
                shipment=data["shipment"],
            )
