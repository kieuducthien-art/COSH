"""Shared, timestamped shelf state. A timestamp is a simulation tick."""
from dataclasses import dataclass
from enum import Enum
from threading import RLock


class CellStatus(Enum):
    EMPTY = "EMPTY"
    OCCUPIED = "OCCUPIED"
    BLOCKED = "BLOCKED"
    BURNING = "BURNING"


def positive_quantity(value):
    if type(value) is not int or value <= 0:
        raise ValueError("Expected a positive integer quantity")


@dataclass(frozen=True)
class ShelfState:
    status: CellStatus = CellStatus.EMPTY
    sku: str | None = None
    qty: int = 0
    timestamp: int = 0


class StatefulMemoryMap:
    def __init__(self, shelves, shelf_capacity=6):
        positive_quantity(shelf_capacity)
        self.capacity = shelf_capacity
        self._cells = dict.fromkeys(shelves, ShelfState())
        self.lock = RLock()

    def __getitem__(self, position):
        with self.lock:
            return self._cells[position]

    def snapshot(self):
        with self.lock:
            return self._cells.copy()

    def find_sku(self, sku):
        return sorted(p for p, cell in self.snapshot().items()
                      if cell.status == CellStatus.OCCUPIED and cell.sku == sku)

    def fill_targets(self, sku):
        return sorted(p for p, cell in self.snapshot().items()
                      if cell.status == CellStatus.EMPTY or
                      (cell.status == CellStatus.OCCUPIED and cell.sku == sku
                       and cell.qty < self.capacity))

    def _current(self, p, tick):
        cell = self._cells[p]
        if type(tick) is not int or tick < cell.timestamp:
            raise ValueError("Timestamp must be a current or later integer tick")
        return cell

    def commit_fill(self, p, sku, qty, tick):
        positive_quantity(qty)
        if not isinstance(sku, str) or not sku.strip():
            raise ValueError("Expected a SKU label")
        with self.lock:
            cell = self._current(p, tick)
            if cell.status not in (CellStatus.EMPTY, CellStatus.OCCUPIED):
                raise ValueError("Shelf unavailable")
            if cell.sku not in (None, sku) or cell.qty + qty > self.capacity:
                raise ValueError("Wrong SKU or shelf capacity exceeded")
            self._cells[p] = ShelfState(CellStatus.OCCUPIED, sku, cell.qty + qty, tick)

    def commit_pick(self, p, sku, qty, tick):
        positive_quantity(qty)
        with self.lock:
            cell = self._current(p, tick)
            if cell.status != CellStatus.OCCUPIED or cell.sku != sku or cell.qty < qty:
                raise ValueError("Requested stock unavailable")
            balance = cell.qty - qty
            self._cells[p] = (ShelfState(CellStatus.OCCUPIED, sku, balance, tick)
                              if balance else ShelfState(timestamp=tick))

    def stockout(self, p, tick):
        with self.lock:
            cell = self._current(p, tick)
            if cell.status in (CellStatus.OCCUPIED, CellStatus.EMPTY):
                self._cells[p] = ShelfState(timestamp=tick)

    def burn(self, positions, tick):
        with self.lock:
            shelves = self._cells.keys() & positions
            for p in shelves:
                self._current(p, tick)
            for p in shelves:
                self._cells[p] = ShelfState(CellStatus.BURNING, timestamp=tick)
