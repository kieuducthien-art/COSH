
from src.core.grid_map import GridMap
from src.core.memory_map import MemoryMap
from src.core.environment import WarehouseEnvironment

grid = GridMap(5, 5)
memory = MemoryMap()

env = WarehouseEnvironment(grid, memory)

env.add_human((1, 1))
env.add_fire((3, 3))

print("Humans:", env.humans)
print("Fire:", env.fire_cells)

env.step()

print("Tick:", env.tick)
print("Humans after moving:", env.humans)
print("Fire after spreading:", env.fire_cells)

# Check burning cell status
from src.core.memory_map import CellStatus

print(
    "Fire status:",
    memory.get_cell((3, 3)).status
)

# Check dynamic obstacles
print(
    "Dynamic obstacles:",
    env.get_dynamic_obstacles()
)