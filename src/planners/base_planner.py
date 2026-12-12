"""Common floor planner protocol used between consecutive trip decisions."""
from typing import Protocol

from src.core.graph import Node
from .utility_search import astar_path


class FloorPlanner(Protocol):
    expansions: int

    def path(self, start: Node, blocked: set) -> list[Node] | None:
        """Find or repair a route to this planner's fixed goal."""
        ...


class FreshAStar:
    def __init__(self, grid, goal, on_expand=None):
        self.on_expand = on_expand
        self.grid, self.goal = grid, goal
        self.expansions = 0

    def path(self, start, blocked):
        path, count = astar_path(self.grid, start, self.goal, blocked, on_expand=self.on_expand)
        self.expansions += count
        return path
