"""Human occupancy and observed inventory discrepancies."""
from math import inf
from random import Random

from src.core.heuristics import manhattan


class Humans:
    def __init__(self, grid, positions, radius=1, penalty=2.0, period=1, seed=0):
        self.grid = grid
        self.positions = frozenset(positions)
        if not all(grid.is_walkable(p) for p in self.positions):
            raise ValueError("Human outside the walking graph")
        if radius < 0 or penalty < 0 or type(period) is not int or period < 1:
            raise ValueError("Invalid bubble or movement period")
        self.radius, self.penalty, self.period = radius, penalty, period
        self._random = Random(seed)

    def extra_cost(self, p):
        distance = min((manhattan(p, q) for q in self.positions), default=inf)
        if distance == 0:
            return inf
        return self.penalty if distance <= self.radius else 0

    def step(self, tick, blocked=()):
        if tick % self.period:
            return self.positions
        reserved = set(self.positions) | set(blocked)
        moved = set()
        for p in sorted(self.positions):
            choices = [q for q in self.grid.get_neighbors(p) if q not in reserved]
            q = self._random.choice(choices) if choices else p
            moved.add(q)
            reserved.add(q)
        self.positions = frozenset(moved)
        return self.positions


def report_stockout(memory, shelf, tick):
    """Return currently known alternate shelves for the depleted SKU."""
    with memory.lock:
        sku = memory[shelf].sku
        memory.stockout(shelf, tick)
        return memory.find_sku(sku) if sku is not None else []
