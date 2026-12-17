"""A single rescue trip, from the outbound station back to the same station."""
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from math import inf
from random import Random

from src.core.heuristics import manhattan
from src.planners.trip import PLANNERS
from src.warehouse.dynamic_agents import report_stockout
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.racks_3d import RackMemory
from .env_warehouse import WarehouseRun


@dataclass(frozen=True)
class Action:
    slot: tuple | None
    sku: str
    value: int
    face: tuple
    steps: int
    home: int
    lift: int
    fire: float
    slack: float


@lru_cache(maxsize=4)
def exit_distances(grid, goal):
    distances = {goal: 0}
    queue = deque([goal])
    while queue:
        p = queue.popleft()
        for q in grid.get_neighbors(p):
            if q not in distances:
                distances[q] = distances[p] + 1
                queue.append(q)
    return distances


class Scenario:
    """One independent, seeded external timeline shared by the four policies."""
    def __init__(self, layout, cfg, seed):
        self.layout, self.cfg, self.seed = layout, cfg, seed
        rng = Random(seed)
        width = layout.floor.grid.cols
        self.limit = width + 35
        # Stratify near and far racks and include all three lift heights.
        pool = sorted(s for s in layout.slots if layout.faces(s))
        near = [s for s in pool if manhattan(s[:2], layout.floor.exit) <= width // 3]
        self.items = {}
        for i in range(cfg["items"]):
            choices = near if i < 6 else pool
            z = 1 + i % 3
            slot = rng.choice([s for s in choices if s[2] == z and s not in self.items])
            self.items[slot] = ("ABC"[(i // 3 + i) % 3], rng.randint(8, 50))
        self.stockout = rng.choice(list(self.items)[:6])
        self.when = rng.randint(4, 12)
        fire = FireDynamics(layout.floor, RackMemory(layout.slots), cfg["spread_probability"], seed)
        fire.ignite((rng.randint(3, 10), width - rng.randint(4, 16)))
        self.fire = fire
        self.frames = [fire.burned]
        self.offset = rng.randrange(12)

    def frame(self, tick):
        while tick >= len(self.frames):
            self.fire.step(len(self.frames))
            self.frames.append(self.fire.burned)
        return self.frames[tick]

    def human(self, tick):
        # Patrol a clear horizontal cross-aisle, reversing after six cells.
        offset = abs((self.offset + tick // 2) % 12 - 6)
        return (7, self.layout.floor.grid.cols - 10 + offset)


class FireTrip:
    def __init__(self, scenario, on_plan=None, *, shared_memory=None):
        self.on_plan = on_plan
        self.case = scenario
        self.layout = scenario.layout
        self.grid = self.layout.floor.grid
        self.exit = self.layout.floor.exit
        self.limit = scenario.limit
        demand = 3 if shared_memory is None else len(scenario.items)
        self.run = WarehouseRun(self.layout, scenario.cfg, dict.fromkeys("ABC", demand),
                                start=self.exit, memory=shared_memory)
        self.home = exit_distances(self.grid, self.exit)
        if shared_memory is None:
            for slot, (sku, _) in scenario.items.items():
                self.run.memory.commit_fill(slot, sku, 1, 0)
            self.run.memory.burn(scenario.frame(0), 0)
        self.value = self.delivered = self.expanded = self.replans = 0
        self.status = "active"
        self.excluded = set()
        self.trace = [self.exit]
        self.decisions = []

    @property
    def tick(self):
        return self.run.tick

    @property
    def position(self):
        return self.run.position

    @property
    def burned(self):
        return self.case.frame(self.tick)

    @property
    def score(self):
        return self.delivered - 100 * (self.status == "burned") - self.case.cfg["time_cost"] * self.tick

    def home_distance(self, p):
        return self.home[p]

    def distance_to_fire(self, p):
        # A lower bound through walls, used as a conservative proximity estimate.
        return min((manhattan(p, q) for q in self.burned), default=float("inf"))

    def return_action(self):
        home = self.home[self.position]
        return Action(None, "", 0, self.exit, home, 0, 0, inf, self.limit-self.tick-home)

    def actions(self, claimed=()):
        if self.status != "active":
            return []
        choices = []
        if self.run.pick.basket.free:
            for slot, (sku, value) in self.case.items.items():
                if slot in claimed or slot in self.excluded or not self.run.memory[slot].qty:
                    continue
                available = [p for p in self.layout.faces(slot) if p not in self.burned]
                if not available:
                    continue
                face = min(available, key=lambda p: (manhattan(p, self.position), self.home[p]))
                steps = manhattan(self.position, face)
                lift = self.layout.service_ticks(slot, "pick", 1, self.case.cfg)
                remaining = self.limit - self.tick - steps - lift - self.home[face]
                if remaining < 0:
                    continue
                fire = self.distance_to_fire(face)
                # Expected propagation along a single path, not a guaranteed deadline.
                slack = min(remaining, fire / max(1e-12, self.case.cfg["spread_probability"]) - steps - lift)
                choices.append(Action(slot, sku, value, face, steps, self.home[face], lift, fire, slack))
        if self.value or not choices:
            choices.append(self.return_action())
        return choices

    def _step(self, destination):
        old = self.burned
        self.run.tick += 1
        self.run.memory.burn(self.burned - old, self.tick)
        if self.tick == self.case.when:
            report_stockout(self.run.memory, self.case.stockout, self.tick)
        if self.position in self.burned:
            self.status = "burned"
        elif destination not in self.burned and destination != self.case.human(self.tick):
            self.run.position = destination
        if self.position == self.case.human(self.tick) and self.status == "active":
            self.status = "conflict"
        self.trace.append(self.position)
        if self.tick >= self.limit and self.status == "active" and self.position != self.exit:
            self.status = "timeout"

    def execute(self, action, policy):
        self.interruption = None
        self.decisions.append((self.tick, action.slot, action.value))
        goal = action.face
        path = None
        last = None
        visited = []
        observer = visited.append if self.on_plan is not None else None
        strategy = PLANNERS[policy]
        planner = strategy.navigator(self.grid, self.position, goal, observer)
        while self.position != goal:
            if self.status != "active":
                return
            if action.slot and not self.run.memory[action.slot].qty:
                self.interruption = "fire" if action.slot[:2] in self.burned else "stock"
                return
            if self.tick >= self.limit:
                self.status = "timeout"
                return
            blocked = set(self.burned)
            if strategy.selector == "utility":
                for p in self.burned:
                    blocked.update(self.grid.adjacent(p))
                blocked.discard(self.exit)
            blocked.update((self.case.human(self.tick), self.case.human(self.tick + 1)))
            # A pedestrian about to enter the current cell may be vacated this tick.
            blocked.discard(self.position)
            if blocked != last or not path or path[0] != self.position:
                self.replans += 1
                previous = planner.expansions
                path = planner.path(self.position, blocked)
                self.expanded += planner.expansions - previous
                if self.on_plan is not None:
                    self.on_plan(self.tick, visited, path)
                    visited.clear()
                last = blocked
            if not path:
                if action.slot:
                    self.interruption = "blocked"
                    self.excluded.add(action.slot)
                    return
                self.status = "stranded"
                return
            self._step(path[1])
            path = path[1:]
        if self.status != "active":
            return
        if action.slot is None:
            self.run.pick.deliver(self.position)
            self.delivered = self.value
            self.status = "delivered"
            return
        for _ in range(action.lift):
            if self.tick >= self.limit:
                self.status = "timeout"
                return
            if manhattan(self.position, self.case.human(self.tick + 1)) <= 1:
                self.interruption = "human"
                self.excluded.add(action.slot)
                return
            self._step(self.position)
            if self.status != "active" or not self.run.memory[action.slot].qty:
                self.interruption = "fire" if action.slot[:2] in self.burned else "stock"
                return
            if self.distance_to_fire(self.position) <= 1:
                self.interruption = "fire"
                self.excluded.add(action.slot)
                return
        self.run.pick.commit_pick(action.slot, action.sku, 1, self.tick)
        self.value += action.value
