
from src.core.grid_map import GridMap

warehouse = GridMap(
    rows=5,
    cols=5,
    obstacles=[(1, 1), (2, 2)]
)

print(warehouse.is_walkable((0, 0)))
print(warehouse.is_walkable((1, 1)))
print(warehouse.get_neighbors((0, 0)))
