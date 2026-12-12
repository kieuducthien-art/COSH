"""Handle events relative to the robot's current floor position."""
from collections import deque

from .pre_movement import live_target, route


def yield_in_bay(grid, start, bays, human_path, blocked=()):
    """Reserve a path to a bay, then stay until the forecast pedestrian has passed."""
    blocked = set(blocked)
    if not human_path or start == human_path[0] or start in blocked:
        return None
    horizon = len(human_path) - 1
    queue = deque([(start, 0)])
    parent = {(start, 0): None}
    while queue:
        p, t = queue.popleft()
        if p in bays and p not in human_path[t:]:
            key, path = (p, t), []
            while key is not None:
                path.append(key[0])
                key = parent[key]
            return path[::-1] + [p] * (horizon - t)
        if t == horizon:
            continue
        for q in [*grid.get_neighbors(p), p]:
            key = (q, t + 1)
            swap = q == human_path[t] and p == human_path[t + 1]
            if key not in parent and q not in blocked and q != human_path[t + 1] and not swap:
                parent[key] = (p, t)
                queue.append(key)
    return None


def repair_bottleneck(planner, position, humans, fire, careful=False):
    blocked = set(humans) | fire.burned
    if careful:
        for p in fire.burned:
            blocked.update(planner.grid.adjacent(p))
    return planner.path(position, blocked)


def stockout_interrupt(layout, pick, current, target, sku, blocked=()):
    """Keep a feasible target or switch to the nearest reachable same-SKU face."""
    candidates = pick.targets(sku)
    if target in candidates and live_target(pick.memory, target, sku):
        path = route(layout.floor.grid, current, layout.faces(target), blocked)
        if path:
            return target, path
    best = None
    for slot in candidates:
        path = route(layout.floor.grid, current, layout.faces(slot), blocked)
        if path:
            option = (len(path), slot, path)
            if best is None or option < best:
                best = option
    return (best[1], best[2]) if best else None
