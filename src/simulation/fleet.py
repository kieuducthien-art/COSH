"""Synchronous warehouse shifts. Robots share a clock, stock, a single dock and traffic."""
from src.core.heuristics import manhattan
from .pedestrians import pedestrians
from src.planners.return_guard import guarded_choice
from src.planners.trip import GUARDED, PLANNERS
from src.warehouse.dynamic_agents import report_stockout
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.racks_3d import RackMemory
from .env_warehouse_fire import FireTrip, Scenario


MANA = 200
TICK_COST = 1


def shift_case(layout, cfg, seed, fire, ticks):
    case = Scenario(layout, cfg, seed)
    case.limit = ticks
    if fire == "far":
        case.fire = FireDynamics(layout.floor, RackMemory(layout.slots), cfg["spread_probability"], seed)
        case.fire.ignite((layout.floor.grid.rows-1, 0))
        case.frames = [case.fire.burned]
    elif fire != "near":
        raise ValueError("Unknown ignition zone")
    return case


def reserve_moves(positions, options, priority):
    """Lexicographic one-tick joint move. Backtrack on a vertex conflict or head-on swap."""
    assigned = {}

    def visit(i):
        if i == len(priority):
            return True
        key = priority[i]
        for dest in options[key]:
            if dest in assigned.values():
                continue
            if any(positions[k] == dest and target == positions[key] for k, target in assigned.items()):
                continue
            assigned[key] = dest
            if visit(i+1):
                return True
            del assigned[key]
        return False

    if not visit(0):
        raise RuntimeError("No conflict-free joint movement")
    return assigned


class Vehicle(FireTrip):
    def __init__(self, case, memory, number):
        super().__init__(case, shared_memory=memory)
        self.number = number
        self.guard_events = []
        self.goal = None
        self.cut = False
        self.mode = "queue"
        self.waits = self.age = self.busy = self.trips = self.units = 0
        self.events = []
        self.pick_positions = {}
        self.frames = []
        self.mana = MANA
        self.energy = []

    def release(self):
        self.goal = None
        self.lifting = 0
        self.path = None

    def select(self, policy, model, claims):
        if self.goal:
            return
        available = self.actions(claims)
        strategy = PLANNERS[policy]
        ranked = strategy.rank(self, available, model)
        a = guarded_choice(self, ranked) if policy == GUARDED else ranked[0][0]
        if a.slot:
            claims.add(a.slot)
        self.assign(a, strategy)

    def assign(self, a, strategy):
        self.goal = a
        self.planner = strategy.navigator(self.grid, self.position, a.face)
        self.path = None
        self.lifting = 0

    def propose(self, policy, forbidden):
        a = self.goal
        if self.cut:
            return self.position, "wait"
        if self.position == a.face:
            if a.slot and (self.distance_to_fire(self.position) <= 1 or
                           any(manhattan(self.position, p) <= 1 for p in pedestrians(self.case, self.tick+1))):
                self.excluded.add(a.slot)
                self.release()
                return self.position, "wait"
            return self.position, "lift" if a.slot else "home"
        blocked = set(self.burned)
        if policy == "Utility":
            for cell in self.burned:
                blocked.update(self.grid.adjacent(cell))
            blocked.discard(self.exit)
        blocked.discard(self.position)
        hazards = blocked.copy()
        blocked.update(forbidden)
        blocked.discard(self.position)
        if not self.path or self.path[0] != self.position or self.blocked != blocked:
            before = self.planner.expansions
            self.path = self.planner.path(self.position, blocked)
            self.replans += 1
            self.expanded += self.planner.expansions-before
            self.blocked = blocked
        if not self.path:
            if a.slot:
                self.excluded.add(a.slot)
                self.release()
            else:
                # Distinguish a temporary pedestrian obstruction from a permanent cut.
                before = self.planner.expansions
                self.cut = not self.planner.path(self.position, hazards)
                self.expanded += self.planner.expansions-before
                self.replans += 1
            return self.position, "wait"
        return self.path[1], "go" if a.slot else "home"

    def commit(self, dest, mode):
        self.run.position = dest
        self.mode = mode
        a = self.goal
        if mode == "burn":
            self.release()
            return
        if a and a.slot and not self.run.memory[a.slot].qty:
            self.events.append([self.tick, "lost", a.slot, 0])
            self.release()
            return
        if mode == "lift":
            if self.distance_to_fire(dest) <= 1:
                self.excluded.add(a.slot)
                self.release()
                return
            self.lifting += 1
            if self.lifting == a.lift:
                self.run.pick.commit_pick(a.slot, a.sku, 1, self.tick)
                self.value += a.value
                self.pick_positions[self.tick] = dest
                self.events.append([self.tick, "pick", a.slot, a.value])
                self.release()
        else:
            self.lifting = 0
        if a and a.slot is None and dest == self.exit:
            cargo = self.run.pick.deliver(dest)
            if cargo:
                self.units += sum(cargo.values())
                self.trips += 1
                self.delivered += self.value
                self.events.append([self.tick, "drop", sum(cargo.values()), self.value])
            self.mode = "drop" if cargo else "queue"
            self.value = 0
            self.excluded.clear()
            self.release()
        elif self.path and self.path[1:2] == [dest]:
            self.path = self.path[1:]

    def record(self):
        self.energy.append(self.mana)
        pos = None if self.mode in ("queue", "off", "empty", "charge", "plug_wait") else self.position
        self.frames.append([pos, self.mode, self.value, self.delivered, self.trips,
                            self.goal.slot if self.goal else None])


def simulate(case, policy, model, count, *, dispatcher=None, station=None, vehicle_type=Vehicle):
    """Hold claims until pick, cancellation or fire. Admit at most one robot per tick."""
    memory = RackMemory(case.layout.slots, case.cfg["slot_capacity"])
    for slot, (sku, _) in case.items.items():
        memory.commit_fill(slot, sku, 1, 0)
    memory.burn(case.frame(0), 0)
    fleet = [vehicle_type(case, memory, i) for i in range(count)]
    dock = case.layout.floor.exit
    for t in range(case.limit+1):
        if station:
            station.arrivals(fleet, t)
        for r in fleet:
            if r.mana < TICK_COST and r.mode not in ("drop", "burn", "off", "empty", "charge", "plug_wait"):
                # Withdraw exhausted vehicles without credit for any stranded cargo.
                r.release()
                r.mode = "empty"
        live = [r for r in fleet if r.mode not in ("queue", "drop", "burn", "off", "empty", "charge", "plug_wait")]
        if dispatcher is None and t < case.limit:
            claims = {r.goal.slot for r in live if r.goal and r.goal.slot}
            for r in live:
                r.select(policy, model, claims)
        dock_free = any(p not in case.frame(t) for p in case.layout.floor.grid.get_neighbors(dock))
        dock_free = dock_free and not any(r.position == dock or (r.goal and not r.goal.slot and
                            manhattan(r.position, dock) <= 2) for r in live)
        entering = None
        if t < case.limit and dock_free and not any(r.mode == "drop" for r in fleet):
            queue = sorted((r for r in fleet if r.mode == "queue"), key=lambda r: (r.busy, r.number))
            entering = queue[0] if queue else None
        if dispatcher is not None:
            dispatcher.step(case, t, fleet, live, entering)
        elif entering:
            entering.select(policy, model, claims)
        if entering:
            if entering.goal and entering.goal.slot:
                entering.mode = "go"
                live.append(entering)
            else:
                entering.release()
        for r in fleet:
            r.record()
        if t == case.limit:
            break
        for r in fleet:
            if r not in live:
                r.run.tick = t+1
                if r.mode in ("burn", "off"):
                    r.mode = "off"
                # Exhaustion away from the dock is terminal, even with an
                # outstanding charge request or a fractional mana balance.
                elif r.mode not in ("charge", "plug_wait", "empty"):
                    r.mode = "queue" if r.mana or (station and r in station.inbound) else "empty"
        if station:
            station.advance(t+1)
        current_people = pedestrians(case, t)
        next_people = pedestrians(case, t+1)
        forbidden = set(current_people) | set(next_people)
        wanted = {r: r.propose(policy, forbidden) for r in live}
        burning = case.frame(t+1)
        memory.burn(burning-case.frame(t), t+1)
        if t+1 == case.when:
            report_stockout(memory, case.stockout, t+1)
        priority = sorted(live, key=lambda r: (wanted[r][1] != "lift", r.goal is None or
                          r.goal.slot is not None, -(r.age//5), (r.number-t//8) % count))
        options = {}
        for r in live:
            pos = r.position
            if pos in burning:
                options[r] = [pos]
                wanted[r] = pos, "burn"
                continue
            target, mode = wanted[r]
            targets = {q for q, _ in wanted.values()}
            neighbors = sorted(r.grid.get_neighbors(pos), key=lambda p: (p in targets, manhattan(p, target)))
            # A stalled robot can yield into a side aisle. A moving person has priority.
            moves = [target, pos, *neighbors] if r.age < 2 else [target, *neighbors, pos]
            options[r] = list(dict.fromkeys(p for p in moves if p not in burning and
                              p not in next_people and (p not in current_people or p == pos)))
        positions = {r: r.position for r in live}
        assigned = reserve_moves(positions, options, priority)
        # The optional second substep cannot enter another vehicle's start,
        # intermediate or final cell, or either end of a pedestrian move.
        fast = {}
        if live and hasattr(live[0], "extra_step"):
            blocked = forbidden | set(positions.values()) | set(assigned.values())
            for r, mid in assigned.items():
                target, mode = wanted[r]
                end = r.extra_step(mid, mode if mid == target else "yield", blocked)
                if end is not None and end not in burning and end not in blocked:
                    assert end in r.grid.get_neighbors(mid)
                    fast[r] = end
                    blocked.add(end)
        for r, dest in assigned.items():
            r.run.tick = t+1
            r.busy += 1
            r.mana -= TICK_COST
            target, mode = wanted[r]
            if dest != target:
                mode = "wait" if target in burning else "yield"
            r.age = r.age+1 if mode == "yield" else 0
            r.waits += mode == "yield"
            r.commit(dest, mode)
            if r in fast:
                r.mana -= TICK_COST
                r.boosts[t+1] = (dest, fast[r])
                r.commit(fast[r], mode)
    return fleet
