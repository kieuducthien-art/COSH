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
    def __init__(self, grid, goal):
        self.grid, self.goal = grid, goal
        self.expansions = 0

    def path(self, start, blocked):
        path, count = astar_path(self.grid, start, self.goal, blocked)
        self.expansions += count
        return path
