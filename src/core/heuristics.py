"""Checks for a fixed goal in a unit-cost grid."""
from math import inf


def manhattan(position, goal):
    return abs(position[0] - goal[0]) + abs(position[1] - goal[1])


def is_admissible(grid, goal, lookup, heuristic=manhattan):
    if not grid.is_walkable(goal) or lookup.grid != grid:
        raise ValueError("Goal and table must belong to this topology")
    for node in grid.nodes():
        distance = lookup.distance(node, goal)
        if not 0 <= heuristic(node, goal) <= (inf if distance is None else distance):
            return False
    return True


def is_consistent(grid, goal, heuristic=manhattan):
    if not grid.is_walkable(goal):
        raise ValueError("Goal is not walkable")
    return heuristic(goal, goal) == 0 and all(
        heuristic(u, goal) <= edge.cost + heuristic(edge.target, goal)
        for u in grid.nodes() for edge in grid.edges_from(u)
    )
