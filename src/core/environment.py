
import random
from typing import List, Tuple, Set

from src.core.grid_map import GridMap, Position
from src.core.memory_map import MemoryMap, CellStatus


class WarehouseEnvironment:
    """Simulate a dynamic warehouse environment."""

    def __init__(self, grid_map: GridMap, memory_map: MemoryMap):
        self.grid_map = grid_map
        self.memory_map = memory_map

        self.humans: Set[Position] = set()
        self.fire_cells: Set[Position] = set()

        self.tick = 0

    def add_human(self, position: Position) -> bool:
        """Add a human obstacle to the warehouse."""
        if not self.grid_map.is_walkable(position):
            return False

        self.humans.add(position)
        return True

    def remove_human(self, position: Position) -> None:
        """Remove a human obstacle."""
        self.humans.discard(position)

    def get_dynamic_obstacles(self) -> Set[Position]:
        """Return all currently blocked positions."""
        return self.humans | self.fire_cells

    def move_humans(self) -> None:
        """Move humans randomly to neighboring walkable cells."""
        new_positions = set()

        for position in self.humans:
            neighbors = self.grid_map.get_neighbors(position)

            available = [
                p for p in neighbors
                if p not in self.humans
                and p not in self.fire_cells
            ]

            if available:
                new_positions.add(random.choice(available))
            else:
                new_positions.add(position)

        self.humans = new_positions

    def add_fire(self, position: Position) -> bool:
        """Start a fire at a given position."""
        if not self.grid_map.is_walkable(position):
            return False

        self.fire_cells.add(position)
        self.memory_map.set_status(position, CellStatus.BURNING)

        return True

    def spread_fire(self, probability: float = 0.2) -> None:
        """Spread fire to neighboring cells probabilistically."""
        new_fire = set()

        for position in self.fire_cells:
            for neighbor in self.grid_map.get_neighbors(position):
                if neighbor in self.fire_cells:
                    continue

                if random.random() < probability:
                    new_fire.add(neighbor)

        for position in new_fire:
            self.add_fire(position)

    def step(self) -> None:
        """Advance the warehouse simulation by one tick."""
        self.tick += 1

        self.move_humans()
        self.spread_fire()
