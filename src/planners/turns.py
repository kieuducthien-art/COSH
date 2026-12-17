"""5U · A* with an optional local turn term, re-anchored after each move."""

from heapq import heappop, heappush
from itertools import count
from src.core.heuristics import manhattan
from src.simulation.steering import change, direction
from src.planners.rl_dqn.delivery import graph, steps

TURN_RADIUS = 3


def turn_term(start, pivot, before, after, enabled=True, fire=()):
    """The turn occurs at the pivot, before entering the next cell."""
    if not enabled or fire or manhattan(start, pivot) > TURN_RADIUS:
        return 0.0
    return 0.5 * change(before, after)


def turn_path(
    grid,
    start,
    end,
    heading=None,
    *,
    enabled=True,
    fire=(),
    blocked=(),
    occupied=(),
    intent=(),
    penalty=0.65,
):
    """A* on (cell, heading, forecast index). No access to future fire.
    Return a path without the origin, g, accumulated t, and expansions.
    With pedestrian intent, use the static distance as terminal cost at the horizon.
    """
    adj, depth = graph(grid), steps(grid, end)

    def h(p):
        return depth[p[0] * grid.cols + p[1]]

    active = enabled and not fire
    serial = count()
    queue = [(h(start), h(start), next(serial), start, heading, (), 0.0, 0.0)]
    best = {}
    n = 0
    while queue:
        _, _, _, p, face, path, g, turns = heappop(queue)
        k = len(path)
        key = (p, face if active else None, k if intent else int(k > 0))
        if best.get(key, float("inf")) <= g + turns:
            continue
        best[key] = g + turns
        n += 1
        if p == end or (intent and k == len(intent) - 1):
            return path, g, turns, n
        for q in (*adj[p], p) if intent else adj[p]:
            if q in fire or q in blocked or (not k and q in occupied):
                continue
            if intent and (q in intent[k] or q in intent[k + 1]):
                continue
            new = direction(p, q) if p != q else face
            t = turns + (turn_term(start, p, face, new) if active and p != q else 0)
            cost = g + 1
            if intent:
                near = min((manhattan(q, b) for b in intent[k + 1]), default=4)
                cost += penalty * (1 if near == 1 else 0.08 if near == 2 else 0) + 0.65 * (q == p)
            heappush(queue, (cost + h(q) + t, h(q), next(serial), q, new, path + (q,), cost, t))
    return (), float("inf"), 0.0, n
