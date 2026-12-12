
from typing import List, Tuple, Optional
from collections import deque
from typing import Dict, List, Tuple, Optional

Position = Tuple[int, int]


class GridMap:
    """
    Represents a warehouse as a 2D grid.

    0 = Free cell
    1 = Obstacle
    """

    def __init__(
        self,
        rows: int,
        cols: int,
        obstacles: Optional[List[Position]] = None
        
    ):
        self.rows = rows
        self.cols = cols

        self.obstacles = set(obstacles) if obstacles else set()

        self.distance_lookup: Dict[
            Tuple[Position, Position], int
        ] = {}

        self._distances_precomputed = False

    def is_within_bounds(self, position: Position) -> bool:
        """Check whether a position is inside the grid."""
        row, col = position

        return (
            0 <= row < self.rows
            and 0 <= col < self.cols
        )

    def is_walkable(self, position: Position) -> bool:
        """Check whether a cell can be traversed."""
        return (
            self.is_within_bounds(position)
            and position not in self.obstacles
        )

    def get_neighbors(self, position: Position) -> List[Position]:
        """Return all walkable neighboring cells."""

        row, col = position

        directions = [
            (-1, 0),  # Up
            (1, 0),   # Down
            (0, -1),  # Left
            (0, 1)    # Right
        ]

        neighbors = []

        for dr, dc in directions:
            next_position = (row + dr, col + dc)

            if self.is_walkable(next_position):
                neighbors.append(next_position)

        return neighbors
    
    def precompute_distances(self) -> None:
        """
        Precompute shortest distances between all walkable cells
        using BFS.
        """

        self.distance_lookup.clear()

        for source_row in range(self.rows):
            for source_col in range(self.cols):

                source = (source_row, source_col)

                if not self.is_walkable(source):
                    continue

                queue = deque([source])
                distances = {source: 0}

                while queue:
                    current = queue.popleft()

                    for neighbor in self.get_neighbors(current):
                        if neighbor not in distances:
                            distances[neighbor] = (
                                distances[current] + 1
                            )
                            queue.append(neighbor)

                # Store distances from this source
                for target, distance in distances.items():
                    self.distance_lookup[(source, target)] = distance

        self._distances_precomputed = True

    def get_distance(
        self,
        start: Position,
        goal: Position
    ) -> Optional[int]:
        """
        Get precomputed shortest distance in O(1) average time.
        Return None if the positions are invalid or unreachable.
        """

        if not self._distances_precomputed:
            raise RuntimeError(
                "Call precompute_distances() before get_distance()."
            )

        return self.distance_lookup.get((start, goal))

