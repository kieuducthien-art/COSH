
from src.core.grid_map import GridMap
from src.algorithms.classical import dfs, bfs

# Create a 5x5 warehouse
grid = GridMap(
    rows=5,
    cols=5,
    obstacles=[
        (1, 1),
        (1, 2),
        (3, 2)
    ]
)

start = (0, 0)
goal = (4, 4)

# Run DFS
dfs_path, dfs_expanded = dfs(grid, start, goal)

# Run BFS
bfs_path, bfs_expanded = bfs(grid, start, goal)

print("===== DFS =====")
print("Path:", dfs_path)
print("Path length:", len(dfs_path) - 1 if dfs_path else None)
print("Expanded nodes:", dfs_expanded)

print("\n===== BFS =====")
print("Path:", bfs_path)
print("Path length:", len(bfs_path) - 1 if bfs_path else None)
print("Expanded nodes:", bfs_expanded)

from src.algorithms.classical import ucs

ucs_path, ucs_expanded = ucs(grid, start, goal)

print("\n===== UCS =====")
print("Path:", ucs_path)
print("Path length:", len(ucs_path) - 1 if ucs_path else None)
print("Expanded nodes:", ucs_expanded)

from src.algorithms.classical import gbfs

gbfs_path, gbfs_expanded = gbfs(grid, start, goal)

print("\n===== GBFS =====")
print("Path:", gbfs_path)
print("Path length:", len(gbfs_path) - 1 if gbfs_path else None)
print("Expanded nodes:", gbfs_expanded)

from src.algorithms.classical import astar

astar_path, astar_expanded = astar(grid, start, goal)

print("\n===== A* =====")
print("Path:", astar_path)
print("Path length:", len(astar_path) - 1 if astar_path else None)
print("Expanded nodes:", astar_expanded)