import heapq
from typing import List, Optional, Tuple

from src.core.apsp_lookup import DistanceLookup
from src.core.graph import GridMap
from src.core.heuristics import manhattan as manhattan_distance
from .uninformed import dfs, reconstruct_path

Position = Tuple[int, int]


def gbfs(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """Greedy Best-First Search."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    priority_queue = []
    heapq.heappush(
        priority_queue,
        (manhattan_distance(start, goal), start)
    )

    parent = {start: None}
    visited = {start}
    expanded_nodes = 0

    while priority_queue:
        _, current = heapq.heappop(priority_queue)
        expanded_nodes += 1

        if current == goal:
            return reconstruct_path(parent, start, goal), expanded_nodes

        for neighbor in grid.get_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current

                heuristic = manhattan_distance(neighbor, goal)

                heapq.heappush(
                    priority_queue,
                    (heuristic, neighbor)
                )

    return None, expanded_nodes


def astar(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """A* Search."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    priority_queue = []

    heapq.heappush(
        priority_queue,
        (manhattan_distance(start, goal), 0, start)
    )

    parent = {start: None}
    cost_so_far = {start: 0}
    expanded_nodes = 0

    while priority_queue:
        _, current_cost, current = heapq.heappop(priority_queue)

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

                heuristic = manhattan_distance(neighbor, goal)
                priority = new_cost + heuristic

                heapq.heappush(
                    priority_queue,
                    (priority, new_cost, neighbor)
                )

    return None, expanded_nodes

def astar_pruning(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int, int]:
    """A* with Upper Bound Pruning."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0, 0

    # Step 1: Find an initial feasible path using DFS
    initial_path, _ = dfs(grid, start, goal)

    if initial_path is None:
        return None, 0, 0

    # The initial path gives us an upper bound
    upper_bound = len(initial_path) - 1
    best_path = initial_path

    # Step 2: Initialize A*
    priority_queue = []
    heapq.heappush(
        priority_queue,
        (manhattan_distance(start, goal), 0, start)
    )

    parent = {start: None}
    cost_so_far = {start: 0}

    expanded_nodes = 0
    pruned_nodes = 0

    # Step 3: Search with pruning
    while priority_queue:
        _, current_cost, current = heapq.heappop(priority_queue)

        if current_cost > cost_so_far[current]:
            continue

        current_f = current_cost + manhattan_distance(current, goal)

        # Prune nodes that cannot improve the current solution
        if current_f >= upper_bound:
            pruned_nodes += 1
            continue

        expanded_nodes += 1

        if current == goal:
            upper_bound = current_cost
            best_path = reconstruct_path(parent, start, goal)
            break

        for neighbor in grid.get_neighbors(current):
            new_cost = current_cost + 1
            new_f = new_cost + manhattan_distance(neighbor, goal)

            # Do not explore paths that cannot beat the upper bound
            if new_f >= upper_bound:
                pruned_nodes += 1
                continue

            if (
                neighbor not in cost_so_far
                or new_cost < cost_so_far[neighbor]
            ):
                cost_so_far[neighbor] = new_cost
                parent[neighbor] = current

                heapq.heappush(
                    priority_queue,
                    (new_f, new_cost, neighbor)
                )

    return best_path, expanded_nodes, pruned_nodes


def astar_tiebreaking(
    grid: GridMap,
    start: Position,
    goal: Position
) -> Tuple[Optional[List[Position]], int]:
    """A* with tie-breaking in favor of lower heuristic values."""

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    priority_queue = []

    start_h = manhattan_distance(start, goal)

    # Priority: (f, h, position)
    heapq.heappush(
        priority_queue,
        (start_h, start_h, start)
    )

    parent = {start: None}
    cost_so_far = {start: 0}
    expanded_nodes = 0

    while priority_queue:
        _, _, current = heapq.heappop(priority_queue)

        current_cost = cost_so_far[current]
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

                h = manhattan_distance(neighbor, goal)
                f = new_cost + h

                heapq.heappush(
                    priority_queue,
                    (f, h, neighbor)
                )

    return None, expanded_nodes


def astar_lookup(
    grid: GridMap,
    start: Position,
    goal: Position,
    *,
    lookup: DistanceLookup | None = None,
) -> Tuple[Optional[List[Position]], int]:

    if not grid.is_walkable(start) or not grid.is_walkable(goal):
        return None, 0

    if lookup is None:
        lookup = DistanceLookup(grid)
    elif lookup.grid != grid:
        raise ValueError("Distance table belongs to a different grid")

    start_h = lookup.distance(start, goal)

    if start_h is None:
        return None, 0

    priority_queue = []

    heapq.heappush(
        priority_queue,
        (start_h, start_h, 0, start)
    )

    parent = {start: None}
    cost_so_far = {start: 0}
    expanded_nodes = 0

    while priority_queue:
        _, _, current_cost, current = heapq.heappop(priority_queue)

        if current_cost != cost_so_far[current]:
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
                heuristic = lookup.distance(neighbor, goal)

                if heuristic is None:
                    continue

                cost_so_far[neighbor] = new_cost
                parent[neighbor] = current

                f = new_cost + heuristic

                heapq.heappush(
                    priority_queue,
                    (f, heuristic, new_cost, neighbor)
                )

    return None, expanded_nodes
