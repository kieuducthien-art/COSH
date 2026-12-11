
from typing import List, Tuple, Optional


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
