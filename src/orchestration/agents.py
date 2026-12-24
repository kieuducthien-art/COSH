"""Decision domains for the three-truck COSH discrete-event twin. Time in ms."""

from dataclasses import dataclass, field
from itertools import product
from math import isfinite

from src.simulation.fleet import reserve_moves

AISLES = ("VNA", "COLD", "DRY")
FLOOR = 15.0
STEP = 1000
REFLEX = 50
HEARTBEAT = 500
DISPATCH = 2000
HORIZON = 600000
SHIFT = 28800000
WATCH = 500
T_MAX = 5000


@dataclass(frozen=True)
class Policy:
    theta: float = 0.15
    wear: float = 1.0
    sla: float = 1.0
    cold: float = 1.4
    congestion: float = 1.0

    def __post_init__(self):
        for value in vars(self).values():
            if type(value) not in (float, int) or not isfinite(value) or not 0 < value <= 10:
                raise ValueError("Invalid economic weight")


@dataclass(frozen=True)
class Order:
    key: str
    aisle: str
    due: int
    penalty: float
    kg: int = 600
    fork: str = "standard"
    urgent: bool = False
    dock: str = ""

    def __post_init__(self):
        if (
            not self.key
            or self.aisle not in AISLES
            or self.kg <= 0
            or self.penalty <= 0
            or not isfinite(self.penalty)
            or type(self.due) is not int
        ):
            raise ValueError("Invalid order")


@dataclass
class Bridge:
    tariff: float = 1.0
    docks: dict = field(default_factory=dict)
    stock: dict = field(default_factory=dict)
    reserve: bool = False
    surge: bool = False

    def deadline(self, order):
        return min(order.due, self.docks.get(order.dock, order.due))

    def horizon(self, now, orders):
        self.surge = self.reserve or any(
            j.urgent or self.deadline(j) - now <= 60000 for j in orders
        )

    def late(self, order, at):
        return order.penalty * max(0, at - self.deadline(order)) / 60000

    def delay(self, order, eta):
        # Incremental price of waiting another minute, including a holding cost.
        return (
            (self.late(order, eta + 60000) - self.late(order, eta) + 12)
            * (3 if order.urgent else 1)
            * (1.25 if self.surge else 1)
        )


@dataclass
class Edge:
    name: str
    capacity: int = 1200
    forks: tuple = ("standard",)
    battery: float = 90.0
    efficiency: float = 1.0
    position: str = ""
    order: Order | None = None
    loaded: bool = False
    fault: bool = False
    obstacle: bool = False
    unstable: bool = False
    reverse_clear: bool = True
    charging: bool = False
    last_move: int = 0
    cooldown: int = 0
    spent: float = 0.0
    energy: float = 0.0
    steps: int = 0
    quote: float = 0.0
    eta: int = 0
    predicted_usage: float = 0.0
    planned_steps: int = 6
    alerted: bool = False
    no_switch_until: int = 0
    speed: int = 0
    alarm: str = ""
    detour: bool = False

    @property
    def bay(self):
        return "bay-" + self.name

    @property
    def approach(self):
        return "wait-" + self.name

    def __post_init__(self):
        self.position = self.position or self.bay

    def reflex(self):
        for condition, reason in (
            (self.fault, "fault"),
            (self.obstacle, "obstacle"),
            (self.unstable, "unstable"),
            (self.battery <= FLOOR, "reserve"),
            (self.order and self.order.kg > self.capacity, "overload"),
        ):
            if condition:
                self.speed = 0
                return reason
        return ""

    def bid(self, job, now, bridge, zone, policy):
        if self.alarm or self.loaded or self.charging or self.cooldown > now:
            return None
        if self.position not in (self.bay, self.approach):
            return None
        if (
            job.kg > self.capacity
            or job.fork not in self.forks
            or not zone.available(job.aisle, self.name)
        ):
            return None
        if bridge.stock.get(job.aisle, 1) <= 0 and self.order != job:
            return None
        steps = 6 - int(self.position == self.approach)
        # Fixed conservative check is outside the economic policy.
        if (
            self.battery - steps * self.efficiency * 0.4 * (2 if job.aisle == "COLD" else 1)
            <= FLOOR
        ):
            return None
        use = steps * self.efficiency * 0.4 * (policy.cold if job.aisle == "COLD" else 1)
        wear = use * (1 + max(0, 35 - self.battery) / 5)
        eta = now + steps * STEP
        price = (
            use * bridge.tariff + wear * policy.wear + policy.congestion * zone.pressure(job.aisle)
        )
        value = policy.sla * bridge.delay(job, eta)
        return Bid(self.name, job, price, value, eta, use)

    def next_cell(self):
        if self.alarm:
            return self.position
        if not self.order:
            return {
                "cross": "out",
                "bypass-in": "bypass-out",
                "bypass-out": "out",
                "out": "dock",
                "dock": self.bay,
            }.get(self.position, self.position)
        return {
            self.bay: self.approach,
            self.approach: "bypass-in" if self.detour else "cross",
            "bypass-in": "bypass-out",
            "bypass-out": self.order.aisle,
            "cross": self.order.aisle,
            self.order.aisle: "out",
            "out": "dock",
            "dock": self.bay,
        }[self.position]


@dataclass(frozen=True)
class Bid:
    truck: str
    job: Order
    price: float
    delay: float
    eta: int
    use: float

    @property
    def surplus(self):
        return self.delay - self.price


@dataclass
class Zone:
    locks: dict = field(default_factory=dict)
    blocked: set = field(default_factory=set)
    waits: dict = field(default_factory=dict)

    def available(self, aisle, name):
        return aisle not in self.blocked and self.locks.get(aisle, name) == name

    def pressure(self, aisle):
        return self.waits.get(aisle, 0) + (2 if aisle == "VNA" else 0)

    def release(self, edge):
        if edge.order and self.locks.get(edge.order.aisle) == edge.name:
            del self.locks[edge.order.aisle]

    def reserve(self, fleet, held=()):
        # Intersections use the same joint reservation solver as COSH 5AC.
        positions = {e.name: e.position for e in fleet}
        options = {}
        for e in fleet:
            dest = e.position if e.name in held else e.next_cell()
            if (
                dest in self.blocked
                or e.position in self.blocked
                or (dest in AISLES and self.locks.get(dest) != e.name)
            ):
                dest = e.position
            options[e.name] = list(dict.fromkeys([dest, e.position]))
        priority = [
            e.name for e in sorted(fleet, key=lambda e: (not e.loaded, e.last_move, e.name))
        ]
        return reserve_moves(positions, options, priority)


def watchdog(now, observations):
    """Read-only detector. Only Zone may validate and grant a retreat."""
    stalled = [o for o in observations if now - o[1] >= T_MAX]
    if len(stalled) >= 2:
        return min(stalled, key=lambda o: (o[2], o[0]))[0]


def auction(edges, jobs, now, bridge, zone, policy_for):
    """Exact joint selection over the three bid books, including the idle option."""
    books = []
    for e in edges:
        options = [b for j in jobs if (b := e.bid(j, now, bridge, zone, policy_for(j))) is not None]
        if e.order:
            # The incumbent is retained unless an eligible replacement pays for diversion.
            current = next((b for b in options if b.job == e.order), None)
            if not current:
                continue
            options = [
                b
                for b in options
                if b == current
                or (
                    now >= e.no_switch_until
                    and b.surplus - current.surplus > (1 + policy_for(b.job).theta) * e.spent
                )
            ]
        # Only one truck can win any given aisle, so dominated offers are redundant.
        top = {}
        for bid in options:
            aisle = bid.job.aisle
            if aisle not in top or bid.surplus > top[aisle].surplus:
                top[aisle] = bid
        books.append(list(top.values()) + ([] if e.order else [None]))
    best, score = (), float("-inf")
    for row in product(*books):
        chosen = [b for b in row if b]
        if len({b.job.aisle for b in chosen}) != len(chosen):
            continue
        gain = sum(b.surplus for b in chosen)
        if gain > score:
            best, score = chosen, gain
    return best
