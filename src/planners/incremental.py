"""D* Lite for a unit-cost floor with changing blocked cells."""
from heapq import heappop, heappush
from math import inf

from src.core.heuristics import manhattan


class DStarLite:
    def __init__(self, grid, start, goal, blocked=(), *, on_expand=None):
        self.on_expand = on_expand
        if not grid.is_walkable(start) or not grid.is_walkable(goal):
            raise ValueError("Endpoints must lie on the floor")
        self.grid, self.start, self.goal = grid, start, goal
        self.blocked = frozenset(blocked)
        self.km = 0
        self.g, self.rhs = {}, {}
        self.heap, self.active = [], {}
        self.expansions = 0
        self._update(goal)

    def _key(self, u):
        value = min(self.g.get(u, inf), self.rhs.get(u, inf))
        return value + manhattan(self.start, u) + self.km, value

    def _queue(self, u):
        key = self._key(u)
        self.active[u] = key
        heappush(self.heap, (key, u))

    def _update(self, u):
        rhs = inf
        if u not in self.blocked:
            if u == self.goal:
                rhs = 0
            else:
                rhs = min((1 + self.g.get(v, inf) for v in self.grid.get_neighbors(u)
                           if v not in self.blocked), default=inf)
        self.rhs[u] = rhs
        self.active.pop(u, None)
        if rhs != self.g.get(u, inf):
            self._queue(u)

    def _repair(self):
        while self.heap:
            old, u = self.heap[0]
            if self.active.get(u) != old:
                heappop(self.heap)
                continue
            if old >= self._key(self.start) and (
                    self.g.get(self.start, inf) == self.rhs.get(self.start, inf)):
                break
            heappop(self.heap)
            del self.active[u]
            if old < self._key(u):
                self._queue(u)
                continue
            self.expansions += 1
            if self.on_expand is not None:
                self.on_expand(u)
            if self.g.get(u, inf) > self.rhs[u]:
                self.g[u] = self.rhs[u]
            else:
                self.g[u] = inf
                self._update(u)
            for neighbor in self.grid.get_neighbors(u):
                self._update(neighbor)

    def path(self, start, blocked):
        self.km += manhattan(self.start, start)
        self.start = start
        changed = self.blocked.symmetric_difference(blocked)
        self.blocked = frozenset(blocked)
        affected = set()
        for p in changed:
            if self.grid.is_walkable(p):
                affected.add(p)
                affected.update(self.grid.get_neighbors(p))
        for u in affected:
            self._update(u)
        self._repair()
        if start in self.blocked or self.g.get(start, inf) == inf:
            return None
        path = [start]
        while path[-1] != self.goal:
            p = path[-1]
            q = min((v for v in self.grid.get_neighbors(p) if v not in self.blocked),
                    key=lambda v: self.g.get(v, inf))
            if self.g.get(q, inf) != self.g[p] - 1:
                raise RuntimeError("Inconsistent distance after incremental repair")
            path.append(q)
        return path
