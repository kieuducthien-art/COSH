"""Three storage levels above a four-connected driving floor."""
from dataclasses import dataclass
import json
from pathlib import Path

from src.core.graph import GridMap, Layout
from .memory_map import StatefulMemoryMap, positive_quantity


@dataclass(frozen=True)
class RackLayout:
    floor: Layout
    slots: frozenset
    underpasses: frozenset
    bays: frozenset

    @classmethod
    def load(cls, path):
        path = Path(path)
        spec = json.loads(path.read_text(encoding="utf-8"))
        base = Layout.load(path.parent / spec["floor_map"])
        openings = frozenset(map(tuple, spec["underpasses"]))
        if spec["levels"] != 3 or not openings <= base.shelves:
            raise ValueError("Expected three levels and openings under known racks")
        walls = frozenset(map(tuple, spec["extra_walls"]))
        if walls & base.shelves:
            raise ValueError("Wall overlaps a rack")
        grid = GridMap(base.grid.rows, base.grid.cols, (base.grid.obstacles - openings) | walls)
        bays = frozenset(map(tuple, spec["passing_bays"]))
        if not all(grid.is_walkable(p) for p in (*bays, base.exit, base.inbound)):
            raise ValueError("A station or passing bay is blocked")
        slots = frozenset((r, c, z) for r, c in base.shelves for z in (1, 2, 3)
                          if z > 1 or (r, c) not in openings)
        return cls(Layout(grid, base.shelves, base.inbound, base.exit), slots, openings, bays)

    def faces(self, slot):
        if slot not in self.slots:
            raise KeyError(slot)
        return self.floor.access_cells(slot[:2])

    def service_ticks(self, slot, operation, qty, config):
        if slot not in self.slots:
            raise KeyError(slot)
        if operation not in ("pick", "fill"):
            raise ValueError("Unknown forklift operation")
        positive_quantity(qty)
        base = config[f"{operation}_base_ticks"]
        positive_quantity(base)
        return base * slot[2] * qty


class RackMemory(StatefulMemoryMap):
    """One stock record per slot. A footprint fire affects its entire stack."""
    def burn(self, positions, tick):
        slots = {(r, c, z) for r, c in positions for z in (1, 2, 3)}
        super().burn(slots, tick)
