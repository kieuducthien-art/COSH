"""5T: route-aware bids and maximum-clearance shortest paths back to the dock."""

from dataclasses import replace
import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.bundles import BundleVehicle, BundleDispatch
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.delivery import graph, steps
from src.simulation.replenishment import MixedVehicle
from src.simulation.pedestrians import nearby
from src.simulation.steering import direction, change
from src.simulation.fleet import MANA

POLICY = "5T Double-DQN"


def escape(r, cell, heading, pace, *, steering=None):
    """Return (latest departure tick offset, steering cost, path).
    Each edge reduces BFS distance by one. Reuse suffixes for this observation only.
    """
    cache = r.escape_cache
    # In emergency mode every incoming heading has the same zero turn cost.
    if steering is None:
        steering = getattr(r, "turn_enabled", True)
    key = cell, heading if steering else None, pace
    if key in cache:
        return cache[key]
    if cell == r.exit:
        return 10000, 0, ()
    local = pace * int(r.front.field[cell])
    choices = []
    for q in graph(r.grid)[cell]:
        if r.home[q] != r.home[cell] - 1:
            continue
        h = direction(cell, q) if steering else None
        slack, cost, tail = escape(r, q, h, pace, steering=steering)
        turns = cost + (0.5 * change(heading, h) if steering else 0)
        choices.append((min(local, slack - 1), turns, (q,) + tail))
    best = max(choices, key=lambda z: (min(65, z[0]), -z[1], z[0]))
    cache[key] = best
    return best


class RouteVehicle(BundleVehicle):
    last_tick = -1

    def refresh(self):
        if self.last_tick == self.tick:
            return
        self.last_tick = self.tick
        self.escape_cache = {}
        self.right = max(x for y, x in self.burned)
        self.top = min(y for y, x in self.burned)
        self.gap = self.exit[1] - self.right
        self.origin = next(iter(self.case.frame(0)))
        self.door = self.distance_to_fire(self.exit)
        self.growth = len(self.burned) - len(self.case.frame(max(0, self.tick - 8)))
        self.fast = self.growth >= 7 or self.tick >= 10 and len(self.burned) >= self.tick

    def margin(self, face, lift):
        if not self.plan_config.get("deploy_t"):
            return self.training_margin(face, lift)
        self.refresh()
        y, x = self.origin
        if (
            self.tick >= 14
            and face[1] < x
            and self.top < y
            and self.gap <= 6
            and self.right >= x + 2
        ):
            remaining = len(straight(self.grid, self.position, face, self.heading)[2]) + lift
            cross = remaining + face[0] + self.right - face[1] + 2
            if cross > 3 * self.top and (self.growth >= 6 or self.top <= 5):
                return -1000
        if (
            self.value
            and self.tick >= 22
            and face[0] >= y + 6
            and self.gap <= 8
            and self.top <= y - 2
        ):
            if self.home[face] > self.home[self.position] and (
                self.growth >= 6 or self.home[face] >= 25
            ):
                return -1000
        base = super().margin(face, lift)
        # If the observed front has barely moved, score the two real legs
        # instead of combining unrelated extreme cells of the front.
        if self.plan_config.get("edge_t") and self.door >= 9 and self.distance_to_fire(face) >= 4:
            # Keep a stop when the return stays in the wide corridor on the
            # dock side of the flame. Budget the crossing, including the lift.
            east = face[1] > self.right and self.position[1] > self.right and self.gap >= 8
            north = (
                face[0] < self.top
                and self.position[0] < self.top
                and self.top >= 6
                and self.gap >= 6
            )
            if (east or north) and self.growth <= 7 and not (self.top <= 2 and self.gap <= 9):
                _, h, path = straight(self.grid, self.position, face, self.heading)
                work = len(path) + lift
                slack = escape(self, face, h, 5.5)[0] - work
                cross = work + (
                    self.home[face] - y if east else face[0] + max(0, self.right - face[1])
                )
                if (
                    slack >= 4
                    and cross <= self.plan_config["edge_t"] * (self.gap if east else self.top)
                    and all(int(self.front.field[p]) >= 3 for p in path)
                ):
                    return max(base, slack)
        if base >= self.plan_config["fire_buffer"]:
            return base
        # An alternative shortest return can preserve a stop. Never reopen
        # a closing approach at a shallow or narrow ignition.
        if (
            self.plan_config.get("finish_fill")
            and self.parcel
            and self.goal
            and self.goal.slot
            and self.distance_to_fire(face) >= 3
            and self.door >= 8
            and self.growth <= 6
        ):
            _, h, path = straight(self.grid, self.position, face, self.heading)
            needed = len(path) + lift
            if needed <= 6 and (
                (face[1] > self.right and self.gap >= 7 and self.top >= 3)
                or (face[0] < self.top and self.top >= 5 and self.gap >= 5)
            ):
                slack = escape(self, face, h, 5)[0] - needed
                if slack >= 4 and all(int(self.front.field[p]) >= 3 for p in path):
                    return slack
        if (
            self.plan_config.get("return_t")
            and self.door >= 9
            and self.top >= 3
            and self.gap >= 6
            and self.distance_to_fire(face) >= 4
        ):
            # Finish a short service while the vehicle still has a clear path on its side.
            _, h, path = straight(self.grid, self.position, face, self.heading)
            limit = self.plan_config["return_t"]
            needed = len(path) + lift
            if (
                needed <= limit
                and (face[0] < self.top and self.top >= 5 or face[1] > self.right and self.gap >= 8)
                and self.growth <= 7
            ):
                slack = escape(self, face, h, 5.25)[0] - needed
                if slack >= 5 and all(int(self.front.field[p]) >= 3 for p in path):
                    return slack
        if self.door < 10 or self.gap <= 5 or self.fast or self.distance_to_fire(face) < 4:
            return base
        if self.top <= 4 and (face[1] <= self.right or self.gap < 9 or self.right > x + 1):
            return base
        if face[1] <= self.right and (self.top <= 5 or face[0] >= self.top + 3):
            return base
        if self.tick >= 16 and self.growth >= 5 and self.top < y - 1:
            return base
        if self.home[face] > self.plan_config["reach_t"]:
            return base
        return self.training_margin(face, lift)

    def training_margin(self, face, lift):
        self.refresh()
        cfg = self.plan_config
        y, x = self.origin
        out, heading, path = straight(self.grid, self.position, face, self.heading)
        work = len(path) + lift
        duration = work + self.home[face]
        t = self.tick
        if self.distance_to_fire(face) < 3 or duration > cfg["pace_t"] * self.door:
            return -1000
        # A narrowing approach is the bottleneck, even if the item is distant from fire.
        if (
            cfg.get("deploy_t")
            and self.gap >= 10
            and self.growth <= 4
            and self.top >= y - 1
            and face[1] > self.right
        ):
            return (
                escape(self, face, heading, cfg["pace_t"])[0] - work
                if all(int(self.front.field[p]) >= 3 for p in path)
                else -1000
            )
        if (
            y <= 5
            and face[0] >= y + 10
            and self.home[face] >= 26
            and (self.fast or self.top < y or duration - y > 4.5 * self.gap)
        ):
            return -1000
        if face[1] < x:
            cross = work + face[0] + max(0, self.right - face[1]) + 2
            if (
                self.top <= 4
                and (self.top < y or self.right > x or self.gap <= 6)
                and cross > 3.6 * self.top
                and t >= 6
            ):
                return -1000
            if self.gap <= 4 and t >= 12 and self.top < y and cross > 3 * self.top:
                return -1000
            if (
                t >= 14
                and self.home[face] > self.home[self.position]
                and self.top < y
                and cross > 3.8 * self.top
                and (self.fast or self.value)
            ):
                return -1000
        if face[0] > y and t >= 7 and self.right > x and self.gap <= 8:
            if duration - y > 3.5 * self.gap and (self.fast or self.gap <= 5 or self.top <= 3):
                return -1000
        if self.door <= 7 and duration > 3 * self.door:
            return -1000
        pace = cfg["pace_t"] if not self.fast else cfg["fast_t"]
        deadline = escape(self, face, heading, pace)[0] - work
        if deadline < cfg["fire_buffer"]:
            return deadline
        return min(
            deadline,
            min((pace * int(self.front.field[p]) - i for i, p in enumerate(path, 1)), default=1000),
        )

    def actions(self, claimed=()):
        if self.plan_config.get("deploy_t"):
            options = super().actions(claimed)
            if self.plan_config.get("select_t") and self.mode == "queue":
                self.refresh()
                y, x = self.origin
                filtered = []
                for a in options:
                    if a.slot in self.case.items:
                        # Price a near-certain early recall before launching.
                        if a.home >= 19 and a.face[1] < x and y <= 6 and self.gap <= 9:
                            continue
                        if (
                            self.tick >= 9
                            and a.home >= 11
                            and (self.fast or self.margins[a.slot] < 13)
                        ):
                            continue
                        if (
                            self.tick < 8
                            and a.home > 18
                            and a.value < self.plan_config["select_t"] * self.costs[a.slot][1]
                        ):
                            continue
                    filtered.append(a)
                if not filtered:
                    self.costs[None] = self.estimate(self.exit, 0)
                    return [self.return_action()]
                options = filtered
            if self.plan_config.get("min_t") and self.mode == "queue":
                # Avoid dispatching a distant new trip across a shrinking lane
                # if an immediate return from that lane will already be late.
                self.refresh()
                y, x = self.origin
                valid = []
                for a in options:
                    if a.slot and a.home >= 17:
                        if (
                            self.tick >= 6
                            and a.face[1] < x
                            and self.gap <= 6
                            and self.top < y
                            and a.home > 2.5 * self.top
                        ):
                            continue
                        if (
                            a.face[0] > y
                            and y <= 5
                            and self.gap <= 7
                            and a.home * 2 - y > 4 * self.gap
                        ):
                            continue
                        if (
                            a.face[1] < x
                            and y <= 4
                            and a.steps + a.lift + a.face[0] + x - a.face[1] > 5 * y
                        ):
                            continue
                    valid.append(a)
                if not valid:
                    self.costs[None] = self.estimate(self.exit, 0)
                    return [self.return_action()]
                options = valid
            return options
        return self.training_actions(claimed)

    def training_actions(self, claimed=()):
        self.refresh()
        cfg = self.plan_config
        queue = self.mode == "queue"
        budget = min(self.limit - self.tick, (MANA if queue else self.mana) - cfg["buffer_ticks"])
        self.costs = {None: self.estimate(self.exit, 0)}
        self.margins = {}
        choices = []
        if not self.parcel and self.door >= 5 and budget >= self.home[self.position]:
            dist = steps(self.grid, self.position)
            for a in MixedVehicle.actions(self, claimed):
                if not a.slot:
                    continue
                fill = a.slot in self.case.incoming
                if queue and a.slot in self.cancelled:
                    continue
                best = None
                for p in self.layout.faces(a.slot):
                    walk = dist[p[0] * self.grid.cols + p[1]]
                    work = walk + a.lift
                    fire = self.distance_to_fire(p)
                    cost = work + self.home[p]
                    if cost > min(budget, cfg["pace_t"] * self.door) or fire < 3 or work > fire * 4:
                        continue
                    if queue and not fill and a.value < cfg["launch_t"] * cost:
                        continue
                    if (
                        not queue
                        and self.value
                        and a.value < cfg["extra_t"] * (cost - self.home[self.position])
                    ):
                        continue
                    if (
                        queue
                        and not fill
                        and any(
                            manhattan(face, p) + a.lift + self.home[p]
                            <= self.home[face] + cfg["hold"]
                            for face in self.claimed_by.get(a.slot, ())
                        )
                    ):
                        continue
                    margin = self.margin(p, a.lift)
                    cutoff = cfg["fire_buffer"]
                    if queue and self.tick > 7 and cost > 23:
                        cutoff = cfg["late_t"]
                    if margin < cutoff:
                        continue
                    turns, need = self.estimate(p, a.lift)
                    if need > budget:
                        continue
                    score = need - 0.20 * min(margin, 18)
                    if best is None or score < best[0]:
                        best = (
                            score,
                            margin,
                            turns,
                            need,
                            replace(
                                a,
                                face=p,
                                steps=walk,
                                home=self.home[p],
                                fire=fire,
                                slack=self.limit - self.tick - cost,
                            ),
                        )
                if best:
                    _, margin, turns, need, order = best
                    self.costs[a.slot] = (turns, need)
                    self.margins[a.slot] = margin
                    if getattr(self, "intercept", -1) != self.tick or self.on_return(order):
                        choices.append(order)
        if self.value or not choices:
            choices.append(self.return_action())
        return choices

    def propose(self, policy, forbidden):
        self.refresh()
        if (
            not self.goal.slot
            and not self.cut
            and self.position != self.exit
            and not nearby(self.position, self.case.people[self.tick])
        ):
            direct = straight(self.grid, self.position, self.exit, self.heading)[2]
            slack, _, path = escape(self, self.position, self.heading, self.plan_config["fast_t"])
            if (
                path
                and path[0] not in forbidden
                and path[0] not in self.neighbors
                and path[0] not in self.front.narrow
            ):
                if path[0] != direct[0] and slack > min(
                    (
                        self.plan_config["fast_t"] * int(self.front.field[p]) - k
                        for k, p in enumerate(direct[:-1], 1)
                    ),
                    default=1000,
                ):
                    self.path = None
                    self.diversions.append([self.tick, self.number, direct[0], path[0], path])
                    return path[0], "home"
        return super().propose(policy, forbidden)


class RouteDispatch(BundleDispatch):
    def step(self, case, t, fleet, live, entering):
        if not t:
            for r in fleet:
                r.diversions = []
        super().step(case, t, fleet, live, entering)

    def reward_state(self, r):
        return (
            7 * r.delivered
            + 5 * r.filled
            - 1.1 * (r.busy + r.turn_cost)
            - 0.7 * r.waits
            - 65 * r.empty_count
            - 1800 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = []
        for a in actions:
            b = r.plans[a.slot]
            turns, need = r.costs[a.slot]
            added = max(0, need - r.home[r.position])
            margin = r.margins.get(a.slot, 0)
            planned = sum(r.case.items[s][1] for s in b.tail)
            extra.append(
                [
                    r.growth / 16,
                    min(1, r.gap / 12),
                    min(1, r.top / 12),
                    min(1, margin / 20),
                    (a.value + planned) / (added + b.detour + 10),
                    planned / 120,
                    (a.value + planned) / (10 + need + b.detour + turns),
                    int(a.slot in r.case.incoming) * planned / 100,
                ]
            )
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            bids[i] += (
                self.cfg["gain_t"] * (x[i, 114] + x[i, 116] + x[i, 117])
                + self.cfg["safe_t"] * x[i, 113]
            )
            if self.cfg.get("efficient_t") and a.slot in r.case.items:
                extra = max(0, r.costs[a.slot][1] - r.home[r.position])
                bids[i] += self.cfg["efficient_t"] * (a.value / (extra + 10) - extra / 75)
            if a.slot in r.case.items:
                bids[i] += self.cfg["value_t"] * a.value / 50
        return bids
