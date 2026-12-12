"""Clock, forklift position, inventory and event ordering for layer-three scenarios."""
from dataclasses import dataclass

from src.handlers.post_movement import clearance, commit_service, escape_step
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.pipelines import FillPipeline, PickPipeline
from src.warehouse.racks_3d import RackMemory
from src.warehouse.sku_manager import Basket, SKUOrder


@dataclass(frozen=True)
class ServiceResult:
    status: str
    ticks: int
    position: tuple


class WarehouseRun:
    def __init__(self, layout, config, demand, *, start=None, batch=None, probability=0, memory=None):
        self.layout, self.config = layout, config
        self.position = layout.floor.inbound if start is None else start
        if not layout.floor.grid.is_walkable(self.position):
            raise ValueError("Forklift must start on the floor")
        self.memory = memory if memory is not None else RackMemory(layout.slots, config["slot_capacity"])
        self.pick = PickPipeline(self.memory, Basket(config["capacity"]), SKUOrder(demand),
                                 exit_node=layout.floor.exit)
        self.fill = FillPipeline(self.memory, Basket(config["capacity"], batch))
        self.fire = FireDynamics(layout.floor, self.memory, probability, seed=17)
        self.humans = set()
        self.tick = 0

    @property
    def blocked(self):
        return self.humans | self.fire.burned

    def advance(self, event=None):
        self.tick += 1
        self.fire.step(self.tick)
        if event:
            event(self)

    def drive(self, path, event=None):
        if not path or path[0] != self.position:
            raise ValueError("Path must start at current position")
        for q in path[1:]:
            p = self.position
            if q != p and q not in self.layout.floor.grid.get_neighbors(p):
                raise ValueError("Invalid driving step")
            previous_humans = set(self.humans)
            self.advance(event)
            if q in self.blocked or (q in previous_humans and p in self.humans):
                raise ValueError("Next movement conflicts with hazard or pedestrian")
            self.position = q

    def service(self, operation, slot, sku, qty=1, event=None):
        duration = self.layout.service_ticks(slot, operation, qty, self.config)
        if self.position not in self.layout.faces(slot):
            raise ValueError("Lift must be adjacent to the rack")
        started = self.tick
        for elapsed in range(duration + 1):
            if elapsed:
                self.advance(event)
            if clearance(self.position, self.fire, self.humans) <= 1:
                q = escape_step(self.layout.floor.grid, self.position, self.fire, self.humans)
                if q is not None:
                    # The evasive move occupies one additional driving tick.
                    self.advance(event)
                    q = escape_step(self.layout.floor.grid, self.position, self.fire, self.humans)
                    if q is not None:
                        self.position = q
                status = "escaped" if q is not None else "halted"
                return ServiceResult(status, self.tick - started, self.position)
        pipeline = self.pick if operation == "pick" else self.fill
        commit_service(operation, pipeline, slot, sku, qty, self.tick)
        return ServiceResult("committed", self.tick - started, self.position)
