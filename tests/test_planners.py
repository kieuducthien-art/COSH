"""Core invariants, independently checked against the original COSH BFS."""
from pathlib import Path

import pytest

from src.planners.informed import astar, astar_lookup, astar_pruning, astar_tiebreaking, gbfs
from src.planners.uninformed import bfs, dfs, ucs
from src.core.apsp_lookup import DistanceLookup
from src.core.graph import GridMap, Layout, route_cost
from src.core.heap import PriorityQueue
from src.core.heuristics import is_admissible, is_consistent, manhattan


def test_all_pairs_including_disconnected_cells():
    grid = GridMap(4, 5, {(r, 2) for r in range(4)})
    table = DistanceLookup(grid)
    for start in grid.nodes():
        for goal in grid.nodes():
            path, _ = bfs(grid, start, goal)
            assert table.distance(start, goal) == (len(path) - 1 if path else None)
    assert table.distance((0, 2), (0, 0)) is None
    assert table.path((0, 0), (0, 4)) is None
    assert table.path((0, 0), (0, 0)) == [(0, 0)]


@pytest.mark.parametrize("width,height", [(60, 30), (120, 60)])
def test_full_lookup_on_delivered_layout(width, height):
    maps = Path(__file__).resolve().parents[1] / "data/maps"
    layout = Layout.load(maps / f"{width}x{height}.json")
    grid = layout.grid
    assert (grid.cols, grid.rows) == (width, height)
    assert all(layout.access_cells(p) for p in layout.shelves)
    table = DistanceLookup(grid)
    start, goal = (4, 2), (4, width - 2)
    path = table.path(start, goal)
    expected, _ = bfs(grid, start, goal)
    assert len(path) == len(expected) > manhattan(start, goal) + 1
    assert all(q in grid.get_neighbors(p) for p, q in zip(path, path[1:]))
    assert is_admissible(grid, goal, table) and is_consistent(grid, goal)
    assert not is_admissible(grid, goal, table, lambda p, g: 2 * manhattan(p, g))
    assert not is_consistent(grid, goal, lambda p, g: 2 * manhattan(p, g))


def test_heap_ties_and_rotation():
    q = PriorityQueue()
    items = [object() for _ in range(4)]
    for item, (f, tie) in zip(items, [(2, 0), (1, 0), (1, -2), (1, 0)]):
        q.push(item, f, tie)
    assert [q.pop() for _ in range(4)] == [items[i] for i in [2, 1, 3, 0]]
    grid = GridMap(3, 3)
    path = [(0, 0), (0, 1), (1, 1), (0, 1)]
    assert route_cost(grid, path, 0.75) == 3 + 3 * 0.75
    assert route_cost(grid, path, 0.5, (0, -1)) == 3 + 5 * 0.5


def test_routing_with_a_snapshot_of_humans_and_burned_cells():
    from src.warehouse.dynamic_agents import Humans
    from src.warehouse.fire_dynamics import FireDynamics
    from src.warehouse.memory_map import StatefulMemoryMap

    layout = Layout(GridMap(4, 6), frozenset(), (0, 0), (0, 5))
    humans = Humans(layout.grid, [(1, 2)])
    fire = FireDynamics(layout, StatefulMemoryMap([]))
    fire.ignite((0, 2))
    blocked = layout.grid.obstacles | humans.positions | fire.burned
    snapshot = GridMap(layout.grid.rows, layout.grid.cols, blocked)
    route, _ = bfs(snapshot, layout.inbound, layout.exit)
    assert route and len(route) - 1 == 9
    assert all(fire.is_walkable(p) and humans.extra_cost(p) != float("inf") for p in route)


@pytest.mark.parametrize("search", [dfs, bfs, ucs, gbfs, astar, astar_pruning, astar_tiebreaking, astar_lookup])
def test_classical_paths_on_shared_grid(search):
    grid = GridMap(5, 5, {(1, 1), (1, 2), (3, 2)})
    start, goal = (0, 0), (4, 4)
    result = search(grid, start, goal)
    path, expanded = result[:2]
    assert path[0] == start and path[-1] == goal
    if search is astar_pruning:
        # DFS already matches the Manhattan bound, so A* can prune the root.
        assert expanded == 0 and result[2] == 1
    else:
        assert expanded > 0
    assert all(q in grid.get_neighbors(p) for p, q in zip(path, path[1:]))
    if search not in (dfs, gbfs):
        assert len(path) - 1 == 8
    assert search(grid, start, (1, 1))[0] is None


def test_astar_reuses_only_a_matching_distance_table():
    grid = GridMap(3, 3, {(0, 1), (1, 1)})
    lookup = DistanceLookup(grid)
    path, _ = astar_lookup(grid, (0, 0), (0, 2), lookup=lookup)
    assert len(path) - 1 == 6
    with pytest.raises(ValueError):
        astar_lookup(GridMap(3, 3), (0, 0), (0, 2), lookup=lookup)
