
from src.core.grid_map import GridMap

grid = GridMap(
    rows=5,
    cols=5,
    obstacles=[
        (1, 1),
        (1, 2),
        (3, 2)
    ]
)

# Precompute all distances
grid.precompute_distances()

# Query distances
print("Distance 1:", grid.get_distance((0, 0), (4, 4)))
print("Distance 2:", grid.get_distance((0, 0), (0, 4)))
print("Distance 3:", grid.get_distance((1, 1), (4, 4)))
