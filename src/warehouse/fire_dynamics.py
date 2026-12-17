"""Synchronous spread. Each new wave spreads only from cells burning at the start of the tick."""
from collections import deque
from functools import lru_cache
from math import inf
from random import Random


@lru_cache(maxsize=16384)
def _spread_neighbors(layout, p):
    """Cache immutable geometry only. Preserve the order of all random draws."""
    return tuple(q for q in layout.grid.adjacent(p)
                 if q != layout.exit and (layout.grid.is_walkable(q) or q in layout.shelves))


class FireDynamics:
    def __init__(self, layout, memory, probability=0.06, seed=0):
        if not 0 <= probability <= 1:
            raise ValueError("Probability must be in [0,1]")
        self.layout, self.memory = layout, memory
        self.probability = probability
        self._random = Random(seed)
        self._burned = set()
        self._front = set()
        self._distances = None
        self.tick = 0

    @property
    def burned(self):
        return frozenset(self._burned)

    def _flammable(self, p):
        return p != self.layout.exit and (self.layout.grid.is_walkable(p)
                                          or p in self.layout.shelves)

    def _record(self, cells, tick):
        self.memory.burn(cells, tick)
        self._burned.update(cells)
        self._front.update(cells)
        self._distances = None

    def ignite(self, p, tick=0):
        if not self._flammable(p) or type(tick) is not int or tick < self.tick:
            raise ValueError("Invalid ignition cell or tick")
        self._record({p}, tick)
        self.tick = tick

    def step(self, tick):
        if type(tick) is not int or tick != self.tick + 1:
            raise ValueError("Advance exactly one tick")
        new = set()
        # Retire surrounded cells. They can never draw a random number again.
        for p in sorted(self._front):
            active = False
            for q in _spread_neighbors(self.layout, p):
                if q not in self._burned:
                    active = True
                    if self._random.random() < self.probability:
                        new.add(q)
            if not active:
                self._front.remove(p)
        self._record(new, tick)
        self.tick = tick
        return frozenset(new)

    def fire_dist(self, p):
        """Minimum number of flammable edges from fire. Protected cells have infinity."""
        if self._distances is None:
            distances = dict.fromkeys(self._burned, 0)
            queue = deque(self._burned)
            while queue:
                cell = queue.popleft()
                for q in self.layout.grid.adjacent(cell):
                    if q not in distances and self._flammable(q):
                        distances[q] = distances[cell] + 1
                        queue.append(q)
            self._distances = distances
        return self._distances.get(p, inf)

    def is_walkable(self, p):
        return self.layout.grid.is_walkable(p) and p not in self._burned
