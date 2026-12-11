
from src.core.grid_map import GridMap
from src.algorithms.classical import astar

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
goal = (9, 14)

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
