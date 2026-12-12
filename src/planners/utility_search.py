"""Fresh A* with deeper-first ties, and a fire-aware trip utility."""
from heapq import heappop, heappush

from src.core.heuristics import manhattan


def astar_path(grid, start, goal, blocked, *, on_expand=None):
    if start in blocked or goal in blocked:
        return None, 0
    heap = [(manhattan(start, goal), 0, start)]
    parent = {start: None}
    cost = {start: 0}
    expanded = 0
    while heap:
        _, neg_g, p = heappop(heap)
        if cost[p] != -neg_g:
            continue
        expanded += 1
        if on_expand is not None:
            on_expand(p)
        if p == goal:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            return path[::-1], expanded
        for q in grid.get_neighbors(p):
            g = 1 - neg_g
            if q in blocked or g >= cost.get(q, float("inf")):
                continue
            parent[q], cost[q] = p, g
            heappush(heap, (g + manhattan(q, goal), -g, q))
    return None, expanded


def utility(action):
    if action.slot is None:
        return 0.
    if action.fire <= 1 or action.slack <= 0:
        return -1.
    risk = min(1., (action.fire - 1) / 9) * min(1., action.slack / 20)
    return action.value * risk / (1 + action.steps + action.lift)
