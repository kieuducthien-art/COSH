"""5V · estimate the latest safe departure from each rack, then bid for bundles."""

from dataclasses import replace
import numpy as np
from src.planners.rl_dqn.local import LocalVehicle, LocalDispatch
from src.planners.rl_dqn.delivery import path_to, steps
from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.routes import escape
from src.simulation.replenishment import MixedVehicle
from src.core.heuristics import manhattan

POLICY = "5V Double-DQN"


def pace_from_history(burning, previous, nominal):
    """Ticks per cell. Growth and motion toward either bottleneck shorten the forecast."""
    if not previous:
        return nominal
    gain = len(burning) - len(previous)
    north = min(y for y, x in previous) - min(y for y, x in burning)
    east = max(x for y, x in burning) - max(x for y, x in previous)
    return max(3.8, nominal - 0.17 * max(0, gain - 4) - 0.45 * max(0, max(north, east) - 1))


def witness(field, face, path, work, pace):
    """Danger point on the way home. The dock itself cannot ignite."""
    eta, arrival, cell = min(
        ((pace * int(field[p]), work + i, p) for i, p in enumerate((face,) + path[:-1])),
        key=lambda e: e[0] - e[1],
    )
    return eta - arrival, cell, eta, arrival


class ForecastVehicle(LocalVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.predictions = []
        self.projected = {}

    def refresh(self):
        if self.last_tick == self.tick:
            return
        super().refresh()
        self.projected = {}
        self.speed = pace_from_history(
            self.burned, self.case.frame(max(0, self.tick - 8)), self.plan_config["pace_v"]
        )

    def forecast(self, face, lift):
        self.refresh()
        key = (face, lift)
        if key not in self.projected:
            out = path_to(self.grid, self.position, face)
            work = len(out) + lift
            field = self.front.field
            pace = self.speed
            _, _, path = escape(self, face, None, pace)
            slack, cell, eta, arrival = witness(field, face, path, work, pace)
            # Check both approaches, reject an outbound trip through the fire buffer.
            approach = max(
                min(
                    (
                        pace * int(field[p]) - k if field[p] >= 3 else -1000
                        for k, p in enumerate(trail, 1)
                    ),
                    default=1000,
                )
                for trail in (out, reverse_path(self.grid, self.position, face))
            )
            self.projected[key] = (min(slack, approach), cell, eta, arrival, path)
        return self.projected[key]

    def margin(self, face, lift):
        if not self.burned:
            return 1000
        self.refresh()
        if self.wide_access():
            # Price longer bundles using 5U's corridor guard and require
            # a valid deadline on the actual return route as well.
            limit = super().margin(face, lift)
            if limit < self.plan_config["fire_buffer"]:
                return limit
            return min(limit, self.forecast(face, lift)[0])
        slack, _, _, _, _ = self.forecast(face, lift)
        if slack < 2 or self.distance_to_fire(face) < 3:
            return -1000
        y, x = self.origin
        walk = len(path_to(self.grid, self.position, face)) + lift
        if self.plan_config.get("crossing_v"):
            # Include uncertainty while crossing the northern/eastern bottleneck.
            # Require a wider time reserve before leaving the dock or starting
            # an extra stop than when finishing service at the current rack.
            new_stop = self.mode == "queue" or not self.goal or self.goal.face != face
            if face[1] < x:
                crossing = walk + face[0] + max(0, self.right - face[1]) + 2
                if self.top <= 5 and crossing > 4.6 * self.top:
                    return -1000
                if new_stop and crossing > 5.4 * self.top and self.top <= 8:
                    return -1000
            if face[0] > y:
                crossing = walk + self.home[face] - y
                if self.top <= 3 and self.gap <= 7 and crossing > 3 * self.gap:
                    return -1000
                if self.gap <= 7 and crossing > 4.45 * self.gap:
                    return -1000
                if (
                    self.tick >= 24
                    and self.top <= 5
                    and face[1] <= self.right + 3
                    and crossing > 2.5 * self.gap
                ):
                    return -1000
            if new_stop and self.tick >= 20 and slack < 6:
                return -1000
        # Protect the critical northern and eastern crossings even when
        # the fastest lane today could be unavailable during the return.
        if face[1] < x:
            cross = walk + face[0] + max(0, self.right - face[1]) + 2
            if self.top <= 3 and (self.top < y or self.gap <= 6) and cross > 2.7 * self.top:
                return -1000
            if (
                self.tick >= 8
                and self.top < y
                and (self.top <= 5 or self.right >= x + 2 or self.fast)
            ):
                if cross > 3.25 * self.top and (self.top <= 5 or self.tick >= 16):
                    return -1000
            if self.gap <= 5 and self.top <= 5 and cross > 3 * self.top:
                return -1000
        if face[0] > y:
            east = walk + self.home[face] - y
            if self.gap <= 6 and self.top <= 4 and east > 3 * self.gap:
                return -1000
            if (
                self.gap <= 8
                and self.top < y
                and (self.right >= x + 2 or self.fast)
                and east > 3.35 * self.gap
            ):
                return -1000
        if self.door <= 6 and walk + self.home[face] > 2.5 * self.door:
            return -1000
        return slack

    def wide_access(self):
        return (
            self.plan_config.get("wide_v")
            and manhattan(self.exit, self.origin) >= self.plan_config["wide_v"]
        )

    def actions(self, claimed=()):
        if not self.burned:
            return super().actions(claimed)
        self.refresh()
        if self.wide_access():
            return super().actions(claimed)
        cfg = self.plan_config
        queue = self.mode == "queue"
        self.costs = {None: self.estimate(self.exit, 0)}
        self.margins = {}
        budget = min(self.limit - self.tick, (200 if queue else self.mana) - cfg["buffer_ticks"])
        here = self.home[self.position]
        if (
            self.parcel
            or self.door <= 4
            or budget < here
            or (queue and self.tick > cfg["depart_v"])
        ):
            return [self.return_action()]
        dist = steps(self.grid, self.position)
        options = []
        for a in MixedVehicle.actions(self, claimed):
            if not a.slot or (queue and a.slot in self.cancelled):
                continue
            fill = a.slot in self.case.incoming
            best = None
            for face in self.layout.faces(a.slot):
                walk = dist[face[0] * self.grid.cols + face[1]]
                home = self.home[face]
                work = walk + a.lift
                duration = work + home
                extra = duration - here
                fire = int(self.front.field[face])
                if (
                    duration > min(budget, self.door * cfg["pace_v"])
                    or fire < 3
                    or work > fire * cfg.get("service_v", 4.5)
                    or home > cfg["reach_v"]
                ):
                    continue
                if queue:
                    if not fill and any(
                        manhattan(p, face) + home + a.lift <= self.home[p] + cfg["hold"]
                        for p in self.claimed_by.get(a.slot, ())
                    ):
                        continue
                    if not fill and self.tick >= cfg.get("cut_v", 9) and home >= 15:
                        continue
                    urgent_fill = (
                        fill
                        and cfg.get("restock_v")
                        and self.door >= 8
                        and (self.gap >= 6 or self.top >= 6)
                    )
                    if self.tick >= 8 and self.fast and home >= 12 and not urgent_fill:
                        continue
                    if self.tick >= 12 and self.door < 9 and home > 8:
                        continue
                elif a.value < cfg["extra_v"] * extra and extra > 7:
                    continue
                margin = self.margin(face, a.lift)
                threshold = cfg["fire_buffer"]
                if queue:
                    if fill and cfg.get("restock_v"):
                        threshold += max(0, self.tick - 12) * 0.12
                    else:
                        threshold += cfg["launch_v"] + max(0, self.tick - 6) * 0.25
                if margin < threshold:
                    continue
                cost = self.estimate(face, a.lift)
                if cost[1] > budget:
                    continue
                score = cost[1] - 0.21 * min(margin, 22)
                if best is None or score < best[0]:
                    best = (
                        score,
                        margin,
                        cost,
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
                _, margin, cost, job = best
                self.margins[job.slot] = margin
                self.costs[job.slot] = cost
                if getattr(self, "intercept", -1) != self.tick or self.on_return(job):
                    options.append(job)
        if queue:
            # Keep inexpensive connections for a teammate instead of sending out an extra car.
            eligible = []
            for a in options:
                if a.slot in self.case.items:
                    bonus = max(
                        (
                            b.value
                            for b in options
                            if b.slot in self.case.items
                            and b.slot != a.slot
                            and manhattan(a.face, b.face) <= 6
                        ),
                        default=0,
                    )
                    if a.value + 0.46 * bonus < cfg["price_v"] * self.costs[a.slot][1]:
                        continue
                eligible.append(a)
            options = eligible
        if self.value or not options:
            options.append(self.return_action())
        return options

    def record(self):
        super().record()
        a = self.goal
        if self.burned and a and a.slot and self.tick < self.limit:
            lift = max(0, a.lift - self.lifting)
            margin, cell, eta, arrival, path = self.forecast(a.face, lift)
            self.predictions.append(
                [
                    self.tick,
                    self.number,
                    a.face,
                    cell,
                    round(eta, 2),
                    arrival,
                    round(margin, 2),
                    path,
                ]
            )


class ForecastDispatch(LocalDispatch):
    def reward_state(self, r):
        return (
            11 * r.delivered
            + 12 * r.filled
            - 2.1 * (r.busy + r.turn_cost)
            - r.waits
            - 135 * r.empty_count
            - 3000 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        feat = []
        for a in actions:
            chain = r.plans[a.slot]
            need = r.costs[a.slot][1]
            extra = max(0, need - r.home[r.position])
            gap = r.margins.get(a.slot, 0)
            bonus = sum(r.case.items[s][1] for s in chain.tail)
            rate = (a.value + bonus) / (10 + extra + chain.detour)
            protection = min(1, max(0, chain.buffer) / (8 + chain.detour))
            if a.slot and r.burned:
                _, cell, eta, arrival, _ = r.forecast(a.face, a.lift)
                east = cell[1] > r.right
            else:
                eta = arrival = east = 0
            feat.append(
                [
                    r.speed / 8,
                    min(1, eta / 80),
                    arrival / 80,
                    int(east),
                    min(1, gap / 30),
                    protection,
                    rate * protection,
                    bonus * protection / 100,
                ]
            )
        return np.column_stack((base, feat))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            fill = a.slot in r.case.incoming
            margin = r.margins[a.slot]
            opportunity = x[i, -2] + 0.5 * x[i, -1]
            bids[i] += self.cfg["join_v"] * opportunity + self.cfg["rate_v"] * (
                a.value / (9 + extra) - extra / 85
            )
            bids[i] += self.cfg["value_v"] * a.value / 45 + min(margin, 18) / 15
            if fill:
                bids[i] += self.cfg["fill_v"] + 3 * 10 / (5 + a.lift + a.steps)
            elif a.slot in self.claims and r.mode == "queue":
                bids[i] -= 2
            if r.intended and r.intended[0] == a.slot and margin >= 5:
                bids[i] += 0.85
        return bids
