
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple


Position = Tuple[int, int]


class CellStatus(Enum):
    EMPTY = "EMPTY"
    OCCUPIED = "OCCUPIED"
    BLOCKED = "BLOCKED"
    BURNING = "BURNING"


@dataclass
class ShelfCell:
    status: CellStatus = CellStatus.EMPTY
    sku_label: Optional[str] = None
    quantity: int = 0
    timestamp: Optional[datetime] = None


class MemoryMap:
    """Manage dynamic inventory information in the warehouse."""

    def __init__(self):
        self.cells: Dict[Position, ShelfCell] = {}

    def get_cell(self, position: Position) -> ShelfCell:
        """Get a cell. Create an empty cell if it does not exist."""
        if position not in self.cells:
            self.cells[position] = ShelfCell()

        return self.cells[position]

    def find_sku(self, sku_label: str) -> List[Position]:
        """Find all occupied cells containing the requested SKU."""
        locations = []

        for position, cell in self.cells.items():
            if (
                cell.status == CellStatus.OCCUPIED
                and cell.sku_label == sku_label
                and cell.quantity > 0
            ):
                locations.append(position)

        return locations

    def find_empty_cells(self) -> List[Position]:
        """Find all empty cells available for replenishment."""
        return [
            position
            for position, cell in self.cells.items()
            if cell.status == CellStatus.EMPTY
        ]

    def commit_pick(self, position: Position, quantity: int) -> bool:
        """Commit a picking transaction."""
        cell = self.get_cell(position)

        if cell.status != CellStatus.OCCUPIED:
            return False

        if quantity <= 0 or quantity > cell.quantity:
            return False

        cell.quantity -= quantity

        if cell.quantity == 0:
            cell.status = CellStatus.EMPTY
            cell.sku_label = None

        cell.timestamp = datetime.now()

        return True

    def commit_fill(
        self,
        position: Position,
        sku_label: str,
        quantity: int
    ) -> bool:
        """Commit a replenishment transaction."""
        cell = self.get_cell(position)

        if cell.status != CellStatus.EMPTY:
            return False

        if not sku_label or quantity <= 0:
            return False

        cell.status = CellStatus.OCCUPIED
        cell.sku_label = sku_label
        cell.quantity = quantity
        cell.timestamp = datetime.now()

        return True

    def set_status(
        self,
        position: Position,
        status: CellStatus
    ) -> None:
        """Update a cell status, for example BLOCKED or BURNING."""
        cell = self.get_cell(position)
        cell.status = status
        cell.timestamp = datetime.now()
