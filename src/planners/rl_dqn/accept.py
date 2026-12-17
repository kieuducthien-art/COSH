"""5X. Choose a feasible first stop and discount uncertain connections."""

from dataclasses import replace
import numpy as np

from src.planners.rl_dqn.finish import FinishVehicle, FinishDispatch
from src.planners.rl_dqn.delivery import path_to, steps
from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.flow import forecast
from src.simulation.pedestrians import nearby
from src.simulation.replenishment import MixedVehicle
from src.core.heuristics import manhattan

POLICY = "5X Double-DQN"


def confidence(slack, duration, delays):
    """Bounded feasibility index, not a calibrated success probability."""
    return min(1.0, max(0.0, (slack - delays) / (6 + 0.22 * duration)))


class AcceptanceVehicle(FinishVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.admissions = []
        self.offered = {}

    def margin(self, face, lift):
        if not self.burned:
            return 1000
        self.refresh()
        cfg = self.plan_config
        if cfg.get("witness_x"):
            return super().margin(face, lift)
        work = len(path_to(self.grid, self.position, face)) + lift
        slack, _, _, _, path = self.forecast(face, lift)
        if self.door <= 4 or self.distance_to_fire(face) < 3 or slack < 2:
            return -1000
        # Near a threatened crossing, price time to pass the fire front,
        # not time to the dock. Re-evaluate even during service.
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        local = (
            cfg.get("local_x")
            and work <= cfg["local_x"]
            and self.door >= 8
            and self.distance_to_fire(face) >= 4
            and self.gap >= 7
            and not self.fast
            and (
                (face[1] > self.right and self.position[1] > self.right)
                or (
                    self.top >= 6
                    and self.home[face] <= 18
                    and max(face[0], self.position[0]) < self.top
                )
            )
        )
        if cfg.get("crosscheck_x"):
            # Concurrent losses of the north and east exits invalidate a
            # single, optimistic witness even when the rack itself is clear.
            if north or east:
                frontier = self.top < y or self.right > x
                if (
                    east
                    and frontier
                    and self.fast
                    and self.distance_to_fire(face) <= 4
                    and self.gap <= 7
                    and self.top <= 6
                ):
                    return -1000
                if north and self.top < y:
                    cross = work + face[0] + max(0, self.right - face[1]) + 2
                    if cross > 3.1 * self.top and (
                        self.gap <= 6
                        and (self.tick >= 16 or y - self.top >= 2)
                        or y - self.top >= 3
                        or self.top <= 4
                        and self.right >= x + 2
                        or self.tick >= 24
                        and self.home[face] >= 22
                    ):
                        return -1000
                if east and frontier:
                    cross = work + max(0, self.home[face] - y)
                    if cross > 3 * self.gap and (
                        self.top <= 3
                        and self.home[face] >= 22
                        or self.gap <= 6
                        and self.top <= 5
                        or self.gap <= 8
                        and self.right >= x + 2
                        and self.top < y
                    ):
                        return -1000
                    if self.gap <= 6 and self.top <= 3 and cross > 2.25 * self.gap:
                        return -1000
        if north and not local:
            cross = work + face[0] + max(0, self.right - face[1]) + 2
            if self.top <= 5 or self.gap < 7 or self.fast:
                if cross > (3.6 if self.top <= 5 else 4.6) * self.top:
                    return -1000
        if east and not local:
            cross = work + max(0, self.home[face] - y)
            if self.gap <= 6 or self.top <= 4 or self.fast:
                if cross > (3.6 if self.gap <= 6 else 4.6) * self.gap:
                    return -1000
        if self.door <= 8 and work + self.home[face] > 3.5 * self.door:
            return -1000
        if self.tick >= 10 and self.growth >= cfg["rapid_x"] and work > 5:
            slack = min(
                slack,
                min(
                    (
                        4.6 * int(self.front.field[p]) - work - i
                        for i, p in enumerate((face,) + path[:-1])
                    ),
                    default=0,
                ),
            )
        return slack

    def actions(self, claimed=()):
        self.refresh()
        cfg = self.plan_config
        queue = self.mode == "queue"
        self.costs = {None: self.estimate(self.exit, 0)}
        self.margins = {}
        self.delays = {}
        available = min(self.limit - self.tick, self.mana - cfg["buffer_ticks"])
        if (
            self.parcel
            or self.door <= 5
            or available < self.home[self.position]
            or (queue and self.tick > cfg["depart_x"])
        ):
            return [self.return_action()]
        dist = steps(self.grid, self.position)
        seen = nearby(self.position, self.case.people[self.tick])
        intent = forecast(self.case, self.tick, seen) if seen else ()
        options = []
        for a in MixedVehicle.actions(self, claimed):
            if not a.slot or queue and a.slot in self.cancelled:
                continue
            fill = a.slot in self.case.incoming
            best = None
            for face in self.layout.faces(a.slot):
                home = self.home[face]
                walk = dist[face[0] * self.grid.cols + face[1]]
                work = walk + a.lift
                duration = work + home
                fire = self.distance_to_fire(face)
                if (
                    home > cfg["reach_x"]
                    or duration > min(available, self.door * cfg["pace_v"])
                    or fire < 3
                    or work > fire * 5
                ):
                    continue
                if queue:
                    if cfg.get("screen_x") and not fill and home >= 20:
                        # Crossing a shallow front with a long way back is fragile.
                        if face[1] < self.origin[1] and self.top < 8 and duration > 5 * self.top:
                            continue
                        if face[0] > self.origin[0] and self.gap < 8 and duration > 5 * self.gap:
                            continue
                    if self.tick >= 12 and home >= 15 and (self.fast or self.door <= 11):
                        continue
                    if not fill and any(
                        manhattan(p, face) + home + a.lift <= self.home[p] + cfg["hold"]
                        for p in self.claimed_by.get(a.slot, ())
                    ):
                        continue
                extra = duration - self.home[self.position]
                if not queue and extra > 8 and a.value < cfg["extra_x"] * extra:
                    continue
                slack = self.margin(face, a.lift)
                if slack < cfg["fire_buffer"]:
                    continue
                route = path_to(self.grid, self.position, face)
                if face[0] < self.origin[0] and face[1] < self.position[1]:
                    route = reverse_path(self.grid, self.position, face)
                delay = sum(
                    any(manhattan(p, q) <= 1 for q in agents)
                    for p, agents in zip(route, intent[1:])
                )
                threshold = cfg["fire_buffer"] + delay
                if queue:
                    threshold += (cfg["enter_x"] if not fill else 0) + max(0, self.tick - 9) * 0.2
                if slack < threshold:
                    continue
                cost = self.estimate(face, a.lift)
                if cost[1] + delay > available:
                    continue
                quality = cost[1] + delay - 0.17 * min(slack, 24)
                if best is None or quality < best[0]:
                    best = (
                        quality,
                        slack,
                        cost,
                        delay,
                        replace(
                            a,
                            face=face,
                            steps=walk,
                            home=home,
                            fire=fire,
                            slack=self.limit - self.tick - duration,
                        ),
                    )
            if best:
                _, slack, cost, delay, job = best
                self.margins[job.slot] = slack
                self.costs[job.slot] = cost
                self.delays[job.slot] = delay
                if getattr(self, "intercept", -1) != self.tick or self.on_return(job):
                    options.append(job)
        if queue:
            # Require a credible first stop even when a lucrative tail is advertised.
            ready = []
            for a in options:
                fill = a.slot in self.case.incoming
                need = self.costs[a.slot][1]
                # A second departure can strand a loaded shuttle even after
                # a quiet first wave. Require a credible round trip before
                # entering the southern aisles through a narrow eastern gap.
                if (
                    cfg.get("late_guard_x")
                    and self.tick >= 12
                    and self.gap <= 8
                    and a.face[0] > self.origin[0]
                    and a.home >= 15
                    and confidence(self.margins[a.slot], need, self.delays[a.slot]) < 0.8
                ):
                    continue
                if not fill:
                    bonus = max(
                        (
                            b.value
                            for b in options
                            if b.slot in self.case.items
                            and b != a
                            and manhattan(b.face, a.face) <= 7
                        ),
                        default=0,
                    )
                    if a.value + 0.42 * bonus < cfg["floor_x"] * need:
                        continue
                ready.append(a)
            options = ready
        # Keep one short shuttle available when another carton fits a second trip.
        if (
            self.mode == "fill"
            and cfg.get("shuttle_x")
            and self.home[self.position] <= 14
            and self.tick <= 21
            and self.door >= 10
        ):
            pending = [
                self.home[p]
                for s in self.run.memory.cartons
                for p in self.layout.faces(s)
                if self.distance_to_fire(p) >= 4
            ]
            if (
                pending
                and min(pending) <= 15
                and self.tick + self.home[self.position] + 1 <= cfg["depart_x"]
            ):
                options = [
                    a
                    for a in options
                    if a.value
                    >= cfg["shuttle_x"] * (self.costs[a.slot][1] - self.home[self.position])
                ]
        if self.value or not options:
            options.append(self.return_action())
        return options

    def assign(self, a, strategy):
        if a.slot and (self.tick, a.slot) in self.offered:
            self.admissions.append(
                [self.tick, self.number, a.slot, *self.offered[self.tick, a.slot]]
            )
        super().assign(a, strategy)


class AcceptanceDispatch(FinishDispatch):
    def reward_state(self, r):
        return (
            17 * r.delivered
            + 26 * r.filled
            - 2 * (r.busy + r.turn_cost)
            - 1.5 * r.waits
            - 200 * r.empty_count
            - 5500 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        rows = []
        for a in actions:
            chain = r.plans[a.slot]
            delay = r.delays.get(a.slot, 0)
            need = r.costs[a.slot][1]
            extra = max(0, need - r.home[r.position])
            slack = r.margins.get(a.slot, 0)
            first = confidence(slack, need, delay)
            tail = confidence(chain.buffer, need + chain.detour, delay + len(chain.tail))
            gain = sum(r.case.items[s][1] for s in chain.tail)
            value = first * a.value + min(first, tail) * gain
            efficiency = value / (10 + extra + chain.detour)
            fill = a.slot in r.case.incoming
            rows.append(
                [
                    first,
                    tail,
                    delay / 5,
                    efficiency,
                    value / 100,
                    (1 - first) * extra / 50,
                    fill * tail,
                    int(a.slot in self.claims),
                ]
            )
            if a.slot:
                r.offered[r.tick, a.slot] = [
                    chain.tail,
                    round(first, 3),
                    round(tail, 3),
                    delay,
                    round(need + chain.detour, 1),
                    round(value, 1),
                    r.mode == "queue",
                ]
        return np.column_stack((base, rows))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x[:, :140], bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            first, tail, delay, eff, value, waste, paired, claimed = x[i, 140:]
            bids[i] += (
                self.cfg["benefit_x"] * (eff + value + paired)
                - self.cfg["waste_x"] * (waste + delay)
                - 4 * claimed
            )
            if a.slot in r.case.incoming and self.cfg.get("priority_x"):
                # Leave the shortest feasible carton for a later shuttle.
                pressure = min(1, a.home / 15) * min(1, first * 2)
                bids[i] += self.cfg["priority_x"] * pressure / (1 + max(0, delay))
            if r.intended and r.intended[0] == a.slot:
                bids[i] += first * 2
        return bids
