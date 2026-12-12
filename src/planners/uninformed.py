import heapq
from collections import deque
from typing import Dict, List, Optional, Tuple

from src.core.graph import GridMap

Position = Tuple[int, int]


def reconstruct_path(
    parent: Dict[Position, Optional[Position]],
    start: Position,
    goal: Position
) -> List[Position]:
    """Reconstruct the path from start to goal."""
    path = []
    current = goal

    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()
    return path


def dfs(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """Depth-First Search."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    stack = [start]
    visited = {start}
    parent = {start: None}
    expanded_nodes = 0

    while stack:
        current = stack.pop()
        expanded_nodes += 1

        if current == goal:
            return reconstruct_path(parent, start, goal), expanded_nodes

        neighbors = grid.get_neighbors(current)

        # Reverse to preserve the original neighbor order
        for neighbor in reversed(neighbors):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                stack.append(neighbor)

    return None, expanded_nodes


def bfs(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """Breadth-First Search."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    queue = deque([start])
    visited = {start}
    parent = {start: None}
    expanded_nodes = 0

    while queue:
        current = queue.popleft()
        expanded_nodes += 1

        if current == goal:
            return reconstruct_path(parent, start, goal), expanded_nodes

        for neighbor in grid.get_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                queue.append(neighbor)

    return None, expanded_nodes




def ucs(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """Uniform Cost Search."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    priority_queue = []
    heapq.heappush(priority_queue, (0, start))

    parent = {start: None}
    cost_so_far = {start: 0}
    expanded_nodes = 0

    while priority_queue:
        current_cost, current = heapq.heappop(priority_queue)

        if current_cost > cost_so_far[current]:
            continue

        expanded_nodes += 1

        if current == goal:
            return reconstruct_path(parent, start, goal), expanded_nodes

        for neighbor in grid.get_neighbors(current):
            new_cost = current_cost + 1

            if (
                neighbor not in cost_so_far
                or new_cost < cost_so_far[neighbor]
            ):
                cost_so_far[neighbor] = new_cost
                parent[neighbor] = current

                heapq.heappush(
                    priority_queue,
                    (new_cost, neighbor)
                )

    return None, expanded_nodes
