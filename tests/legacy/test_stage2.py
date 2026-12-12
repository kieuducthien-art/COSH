
from src.core.grid_map import GridMap
from src.algorithms.classical import astar
from src.algorithms.classical import astar_pruning
from src.algorithms.classical import astar_tiebreaking

# Create a 10x15 warehouse with obstacles
obstacles = []

# Vertical walls with openings
for row in range(1, 9):
    if row != 4:
        obstacles.append((row, 4))

for row in range(1, 9):
    if row != 7:
        obstacles.append((row, 9))

# Create a U-shaped dead-end
obstacles.extend([
    (2, 11), (3, 11), (4, 11),
    (5, 11), (6, 11),
    (6, 12), (6, 13),
    (2, 13), (3, 13), (4, 13),
    (5, 13)
])

grid = GridMap(
    rows=10,
    cols=15,
    obstacles=obstacles
)

start = (0, 0)
goal = (9, 13)

path, expanded = astar(grid, start, goal)

print("===== STAGE 2: TRAP SCENARIO =====")
print("Path:", path)
print("Path length:", len(path) - 1 if path else None)
print("Expanded nodes:", expanded)

# Display the map
for row in range(grid.rows):
    line = ""

    for col in range(grid.cols):
        position = (row, col)

        if position == start:
            line += "S "
        elif position == goal:
            line += "G "
        elif position in grid.obstacles:
            line += "# "
        elif path and position in path:
            line += "* "
        else:
            line += ". "

    print(line)

print("Path found:", path is not None)
print("Path length:", len(path) - 1 if path else None)
print("Expanded nodes:", expanded)

print("\n===== BASELINE RESULT =====")

baseline_result = {
    "algorithm": "A*",
    "path_length": len(path) - 1 if path else None,
    "expanded_nodes": expanded
}

print(baseline_result)


# Run A* with pruning
pruned_path, pruned_expanded, pruned_count = astar_pruning(
    grid, start, goal
)

print("\n===== A* WITH PRUNING =====")
print("Path found:", pruned_path is not None)
print("Path length:", len(pruned_path) - 1 if pruned_path else None)
print("Expanded nodes:", pruned_expanded)
print("Pruned nodes:", pruned_count)

# Run A* with tie-breaking
tie_path, tie_expanded = astar_tiebreaking(
    grid, start, goal
)

print("\n===== A* WITH TIE-BREAKING =====")
print("Path found:", tie_path is not None)
print("Path length:", len(tie_path) - 1 if tie_path else None)
print("Expanded nodes:", tie_expanded)

grid.precompute_distances()

print(
    "Lookup distance:",
    grid.get_distance(start, goal)
)

from src.algorithms.classical import astar_lookup

lookup_path, lookup_expanded = astar_lookup(grid, start, goal)

print("\n===== A* WITH LOOKUP =====")
print("Path length:", len(lookup_path) - 1 if lookup_path else None)
print("Expanded nodes:", lookup_expanded)