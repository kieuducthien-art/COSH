"""Finite inbound consignments staged beside the common dock."""
from random import Random

from src.core.heuristics import manhattan
from src.warehouse.memory_map import CellStatus
from .env_warehouse_fire import Action
from .fleet import Vehicle


def putaway_orders(case, count, value):
    """Each carton has a unique destination disjoint from the original pick list."""
    rng = Random(900000 + case.seed)
    dock = case.layout.floor.exit
    pool = sorted(s for s in case.layout.slots if s not in case.items and
                  4 <= manhattan(s[:2], dock) <= 22 and case.layout.faces(s))
    case.incoming = {}
    for i in range(count):
        slot = rng.choice([s for s in pool if s[2] == 1+i%3 and s not in case.incoming])
        case.incoming[slot] = ("DEF"[i%3], value)


class MixedVehicle(Vehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.parcel = None
        if not hasattr(self.run.memory, "cartons"):
            self.run.memory.cartons = set(self.case.incoming)
        self.filled = 0
        self.fill_positions = {}
        self.job_frames = []

    def actions(self, claimed=()):
        if self.parcel:
            return [self.return_action()]
        choices = super().actions(claimed)
        if self.mode != "queue":
            return choices
        for slot, (sku, value) in self.case.incoming.items():
            if (slot not in self.run.memory.cartons or slot in claimed or slot in self.excluded or
                    self.run.memory[slot].status != CellStatus.EMPTY):
                continue
            faces = [p for p in self.layout.faces(slot) if p not in self.burned]
            if not faces:
                continue
            face = min(faces, key=self.home.get)
            steps = self.home[face]
            lift = self.layout.service_ticks(slot, "fill", 1, self.case.cfg)
            slack = self.limit-self.tick-2*steps-lift
            if slack < 0:
                continue
            choices.append(Action(slot, sku, value, face, steps, steps, lift,
                                  self.distance_to_fire(face), slack))
        if any(a.slot for a in choices):
            choices = [a for a in choices if a.slot]
        return choices

    def unload(self):
        self.run.memory.cartons.add(self.parcel)
        self.run.fill.basket.release(self.case.incoming[self.parcel][0], 1)
        self.parcel = None

    def assign(self, a, strategy):
        if a.slot in self.case.incoming:
            assert self.position == self.exit and self.mode == "queue" and not self.parcel
            assert not self.run.pick.basket.contents
            self.run.memory.cartons.remove(a.slot)
            self.run.fill.basket.receive(a.sku, 1)
            self.parcel = a.slot
        super().assign(a, strategy)

    def release(self):
        if self.parcel and self.mode == "queue" and self.position == self.exit:
            self.unload()
        super().release()

    def commit(self, dest, mode):
        a = self.goal
        if not a or a.slot not in self.case.incoming or mode == "burn":
            super().commit(dest, mode)
            return
        self.run.position, self.mode = dest, mode
        if self.run.memory[a.slot].status != CellStatus.EMPTY:
            self.events.append([self.tick, "lost", a.slot, 0])
            self.release()
            return
        if mode != "lift":
            self.lifting = 0
            if self.path and self.path[1:2] == [dest]:
                self.path = self.path[1:]
            return
        if self.distance_to_fire(dest) <= 1:
            self.excluded.add(a.slot)
            self.release()
            return
        self.lifting += 1
        self.mode = "fill"
        if self.lifting == a.lift:
            assert self.parcel == a.slot and dest in self.layout.faces(a.slot)
            self.run.fill.commit_fill(a.slot, a.sku, 1, self.tick)
            self.parcel = None
            self.filled += a.value
            self.fill_positions[self.tick] = dest
            self.events.append([self.tick, "fill", a.slot, a.value])
            self.release()

    def record(self):
        self.job_frames.append(self.parcel)
        super().record()
