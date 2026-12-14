"""Static, four-connected warehouse topology. Coordinates are (row, column)."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
from typing import NamedTuple

DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1))


class Node(NamedTuple):
    row: int
    col: int


class Edge(NamedTuple):
    source: Node
    target: Node

    @property
    def cost(self):
        return 1


@dataclass(frozen=True)
class GridMap:
    rows: int
    cols: int
    obstacles: frozenset[Node] = frozenset()

    def __post_init__(self):
        object.__setattr__(self, "obstacles", frozenset(self.obstacles))
        if self.rows < 1 or self.cols < 1:
            raise ValueError("Grid dimensions must be positive")
        if any(not self.is_within_bounds(p) for p in self.obstacles):
            raise ValueError("Obstacle outside grid")

    def is_within_bounds(self, p):
        return 0 <= p[0] < self.rows and 0 <= p[1] < self.cols

    def is_walkable(self, p):
        return self.is_within_bounds(p) and p not in self.obstacles

    def adjacent(self, p):
        for dr, dc in DIRECTIONS:
            q = Node(p[0] + dr, p[1] + dc)
            if self.is_within_bounds(q):
                yield q

    @lru_cache(maxsize=16384)
    def _neighbors(self, p):
        if not self.is_walkable(p):
            return ()
        return tuple(q for q in self.adjacent(p) if self.is_walkable(q))

    def get_neighbors(self, p):
        # Keep the public result independent of the immutable cache.
        return list(self._neighbors(tuple(p)))

    def edges_from(self, p):
        return (Edge(p, q) for q in self.get_neighbors(p))

    def nodes(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.is_walkable((r, c)):
                    yield Node(r, c)


@dataclass(frozen=True)
class Layout:
    grid: GridMap
    shelves: frozenset[Node]
    inbound: Node
    exit: Node

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        shelves = frozenset((r, c) for c, first, last in data["shelf_runs"]
                            for r in range(first, last + 1))
        walls = frozenset(map(tuple, data["walls"]))
        if walls & shelves:
            raise ValueError("Wall and shelf overlap")
        grid = GridMap(data["height"], data["width"], walls | shelves)
        layout = cls(grid, shelves, tuple(data["inbound"]), tuple(data["exit"]))
        if not all(grid.is_walkable(p) for p in (layout.inbound, layout.exit)):
            raise ValueError("Stations must be on walkable cells")
        return layout

    def access_cells(self, shelf):
        if shelf not in self.shelves:
            raise KeyError(shelf)
        return [p for p in self.grid.adjacent(shelf) if self.grid.is_walkable(p)]


def route_cost(grid, path, quarter_turn=0.5, initial_direction=None):
    """Cost of a specified route, optionally including its first turn."""
    if not path or any(not grid.is_walkable(p) for p in path):
        raise ValueError("Route must contain only walkable cells")
    if quarter_turn < 0:
        raise ValueError("Turn cost must be nonnegative")
    previous = None if initial_direction is None else DIRECTIONS.index(initial_direction)
    cost = 0.0
    for a, b in zip(path, path[1:]):
        direction = DIRECTIONS.index((b[0] - a[0], b[1] - a[1]))
        turns = 0 if previous is None else abs(direction - previous)
        cost += 1 + min(turns, 4 - turns) * quarter_turn
        previous = direction
    return cost
