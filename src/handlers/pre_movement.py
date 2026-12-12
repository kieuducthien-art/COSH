"""Checks made before driving: trip selection, current stock, escape time."""
from collections import Counter, deque
from dataclasses import dataclass
from math import inf

from src.warehouse.memory_map import CellStatus


def route(grid, start, goals, blocked=(), allowed=None):
    """Earliest four-neighbor route, optionally enforcing arrival-time constraints."""
    goals, blocked = set(goals), set(blocked)
    if not goals or not grid.is_walkable(start) or start in blocked:
        return None
    if allowed and not allowed(start, 0):
        return None
    parent = {start: None}
    queue = deque([(start, 0)])
    while queue:
        p, t = queue.popleft()
        if p in goals:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            return path[::-1]
        for q in grid.get_neighbors(p):
            if q not in parent and q not in blocked and (not allowed or allowed(q, t + 1)):
                parent[q] = p
                queue.append((q, t + 1))
    return None


def live_target(memory, slot, sku, qty=1):
    state = memory[slot]
    return state.status == CellStatus.OCCUPIED and state.sku == sku and state.qty >= qty


@dataclass(frozen=True)
class Stop:
    slot: tuple
    sku: str
    face: tuple


@dataclass(frozen=True)
class Trip:
    ticks: int
    stops: tuple


def plan_trip(layout, memory, start, demand, capacity, config, *, greedy=False, blocked=()):
    """Small exact trip search, maximizing fulfilled units then minimizing total ticks.

    Includes per-unit lifting and the final drive to outbound. The greedy baseline
    takes the nearest available face at each step. Intended for short basket-sized trips.
    """
    grid = layout.floor.grid
    snapshot = memory.snapshot()
    candidates = [(s, v) for s, v in snapshot.items()
                  if v.sku in demand and v.status == CellStatus.OCCUPIED]
    distances = {}

    def distance(a, b):
        if (a, b) not in distances:
            path = route(grid, a, [b], blocked)
            d = inf if path is None else len(path) - 1
            distances[a, b] = distances[b, a] = d
        return distances[a, b]

    best_key, best = (1, inf), None

    def visit(p, stops, picked, used, elapsed):
        nonlocal best_key, best
        finish = elapsed + distance(p, layout.floor.exit)
        key = (-len(stops), finish)
        if finish < inf and key < best_key:
            best_key, best = key, Trip(finish, tuple(stops))
        if len(stops) >= capacity:
            return
        choices = []
        for slot, cell in candidates:
            if picked[cell.sku] >= demand[cell.sku] or used[slot] >= cell.qty:
                continue
            for face in layout.faces(slot):
                walk = distance(p, face)
                if walk < inf:
                    choices.append((walk, slot, cell.sku, face))
        if greedy:
            choices = sorted(choices)[:1]
        for walk, slot, sku, face in choices:
            lift = layout.service_ticks(slot, "pick", 1, config)
            picked[sku] += 1
            used[slot] += 1
            visit(face, stops + [Stop(slot, sku, face)], picked, used, elapsed + walk + lift)
            picked[sku] -= 1
            used[slot] -= 1

    visit(start, [], Counter(), Counter(), 0)
    return best


def safe_route(grid, start, goals, fire, delay=0, blocked=(), reserve=0):
    """Earliest route that stays ahead of the fastest possible fire front."""
    return route(grid, start, goals, blocked,
                 lambda p, t: fire.fire_dist(p) > delay + t + reserve)


def safe_pick_return(layout, start, slot, fire, service_ticks, blocked=(), reserve=0):
    """Find an approach and escape with positive slack at each occupied tick."""
    grid = layout.floor.grid
    best = None
    for face in layout.faces(slot):
        approach = safe_route(grid, start, [face], fire, blocked=blocked, reserve=reserve)
        if approach is None:
            continue
        finish = len(approach) - 1 + service_ticks
        # Service aborts when the nearest flame is already one step from the lift.
        if (fire.fire_dist(face) <= finish + max(1, reserve)
                or fire.fire_dist(slot[:2]) <= finish + reserve):
            continue
        escape = safe_route(grid, face, [layout.floor.exit], fire, finish, blocked, reserve)
        if escape:
            total = finish + len(escape) - 1
            if best is None or total < best[0]:
                best = (total, approach, escape)
    return best
