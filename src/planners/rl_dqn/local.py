"""5U · value per additional tick and an explicit fire override for steering."""

import numpy as np
from src.planners.rl_dqn.routes import RouteVehicle, RouteDispatch, escape
from src.planners.rl_dqn.delivery import DeliveryVehicle, path_to
from src.planners.rl_dqn.flow import forecast
from src.simulation.pedestrians import nearby
from src.planners.turns import turn_path
from src.core.heuristics import manhattan
from src.planners.rl_dqn.corridor import reverse_path

POLICY = "5U Double-DQN"


class LocalVehicle(RouteVehicle):
    @property
    def turn_enabled(self):
        return self.plan_config["turn_enabled"] and not self.burned

    def refresh(self):
        if self.burned:
            if self.case.frame(0):
                return super().refresh()
            # A delayed alarm has no initial ignition cell for the legacy guards.
            if self.last_tick != self.tick:
                self.last_tick = self.tick
                self.escape_cache = {}
                self.origin = min(self.burned, key=lambda p: (manhattan(p, self.exit), p))
                self.top = min(y for y, _ in self.burned)
                self.right = max(x for _, x in self.burned)
                self.gap = self.exit[1] - self.right
                self.door = self.distance_to_fire(self.exit)
                self.growth = len(self.burned) - len(self.case.frame(max(0, self.tick - 8)))
                self.fast = self.growth >= 7
            return
        self.escape_cache = {}
        self.growth = 0
        self.door = self.top = self.gap = 1000
        self.origin = (1000, -1)
        self.right = -1
        self.fast = False
        self.last_tick = self.tick

    def propose(self, policy, forbidden):
        a, p, t = self.goal, self.position, self.tick
        seen = nearby(p, self.case.people[t])
        intent = forecast(self.case, t, seen) if seen else ()
        if self.cut or p == a.face:
            if (
                a.slot
                and intent
                and p not in forbidden
                and any(manhattan(p, b) <= 1 for b in intent[1])
            ):
                return p, "wait"
            return DeliveryVehicle.propose(self, policy, forbidden)
        self.refresh()
        blocked = self.front.halo if a.slot else self.front.narrow
        occupied = (self.neighbors - {p}) if self.age else set()
        direct = path_to(self.grid, p, a.face)
        if self.plan_config.get("pace_u") and a.slot:
            # Prefer the upper aisle for western stops. Keep the east aisle for southern stops.
            if a.face[0] < self.origin[0] and a.face[1] < p[1]:
                direct = reverse_path(self.grid, p, a.face)
        if not a.slot and self.burned:
            safe = escape(self, p, None, self.plan_config["fast_t"])[2]
            if self.plan_config.get("pace_u"):
                via_east = reverse_path(self.grid, p, self.exit)
                if p[1] >= self.right and p[0] >= self.top and self.front.halo.isdisjoint(via_east):
                    safe = via_east
            if (
                safe
                and safe[0] not in forbidden
                and safe[0] not in self.neighbors
                and safe[0] not in blocked
            ):
                if not seen and safe[0] != direct[0]:
                    self.diversions.append([t, self.number, direct[0], safe[0], safe])
                direct = safe
        # Preserve a clear escape even when the local pedestrian search overrides it.
        if self.plan_config.get("pace_u") and not a.slot and self.front.halo.isdisjoint(direct):
            blocked = self.front.halo
        plan = direct
        if (
            intent
            or self.turn_enabled
            or direct[0] in occupied
            or direct[0] in forbidden
            or not blocked.isdisjoint(direct)
        ):
            plan, _, _, n = turn_path(
                self.grid,
                p,
                a.face,
                self.heading,
                enabled=self.turn_enabled,
                fire=self.burned,
                blocked=blocked,
                occupied=occupied | forbidden,
                intent=intent,
                penalty=self.plan_config["personal_space"],
            )
            self.expanded += n
            self.replans += 1
        if not plan or plan[0] in forbidden:
            return DeliveryVehicle.propose(self, policy, forbidden)
        if (
            seen
            and self.plan_config.get("pace_u")
            and not a.slot
            and p not in forbidden
            and self.home[plan[0]] > self.home[p]
            and self.distance_to_fire(p) >= 5
            and plan[0] not in self.neighbors
        ):
            # Avoid oscillating behind a slower walker. Wait only on a safe cell.
            if (
                any(q[0] == p[0] and q[1] > p[1] for q in intent[0])
                and p[0] <= 1
                and self.home[p] > 8
            ):
                plan = (p,)
        if seen and plan[0] != direct[0]:
            self.avoidance.append([t, self.number, seen, direct[0], plan[0], plan])
        self.path = None
        return plan[0], "wait" if plan[0] == p else ("go" if a.slot else "home")

    def corridor_slack(self, face, lift):
        """Re-test a route along a real aisle instead of the fire bounding box."""
        cfg = self.plan_config
        y, x = self.origin
        f = self.front.field
        distance = self.home[face]
        walk = path_to(self.grid, self.position, face)
        duration = len(walk) + lift
        crossing = face[1] < self.right
        if (
            duration <= cfg["service_u"]
            and self.mode != "queue"
            and self.door >= 8
            and int(f[face]) >= 3
        ):
            # Finish nearby service only with a concrete fire-clear egress.
            slack = escape(self, face, None, 5.5)[0] - duration
            if (
                self.top >= 5
                and self.gap >= 5
                or face[1] > self.right
                and self.gap >= 7
                and self.top >= 3
            ):
                if slack >= 5 and self.growth < 9 and all(int(f[q]) >= 3 for q in walk):
                    return slack
        if self.door < 7 or int(f[face]) < 3 or (self.fast and self.growth >= 9 and duration >= 7):
            return -1000
        # Place a hard deadline on a crossing that will be difficult to reverse.
        if crossing:
            needed = duration + face[0] + self.right - face[1] + 2
            if (
                self.top <= 3
                or (self.top <= 4 and self.top < y)
                or needed > cfg["pace_u"] * self.top
            ):
                return -1000
            if self.gap <= 4 and (self.top < y or self.tick >= 12):
                return -1000
            if face[0] > y and self.tick > 8 and self.top < y and self.gap <= 7:
                return -1000
        elif face[0] > y:
            needed = duration + distance - y
            if self.gap <= 5 or needed > cfg["pace_u"] * (self.gap - 1):
                return -1000
            if self.top <= 3 and self.right > x and (self.gap <= 8 or self.growth >= 6):
                return -1000
        if self.mode == "queue" and self.tick >= 8 and distance >= 14:
            return -1000
        if (
            self.tick >= 12
            and self.gap <= 6
            and self.top <= 5
            and duration + distance > 3 * self.door
        ):
            return -1000
        pace = cfg["pace_u"] if not self.fast else 4.5
        slack = escape(self, face, None, pace)[0] - duration
        if slack < 4:
            return -1000
        out = max(
            min(
                (pace * int(f[p]) - i if int(f[p]) >= 3 else -1000 for i, p in enumerate(path, 1)),
                default=1000,
            )
            for path in (walk, reverse_path(self.grid, self.position, face))
        )
        return min(slack, out)

    def margin(self, face, lift):
        if not self.burned:
            return 1000
        self.refresh()
        cfg = self.plan_config
        if cfg.get("pace_u"):
            y, x = self.origin
            walk = len(path_to(self.grid, self.position, face)) + lift
            if face[1] < x:
                # Time to pass the northern crossing, including the return from the rack.
                cross = walk + face[0] + self.right - face[1] + 2
                if y <= 5 and self.gap <= 6 and cross > 3 * self.top:
                    return -1000
                if self.tick >= 4 and self.top <= 4 and self.top < y and cross > 2.6 * self.top:
                    return -1000
                if (
                    self.tick >= 12
                    and self.top <= y - 2
                    and self.right >= x + 2
                    and cross > 3.2 * self.top
                ):
                    return -1000
                if (
                    self.tick >= 18
                    and self.top < y
                    and self.home[face] >= 24
                    and cross > 3.35 * self.top
                ):
                    return -1000
            if face[0] >= y + 6 and self.tick >= 12 and self.gap <= 8 and self.top <= y - 1:
                if walk + self.home[face] - y > 3.5 * self.gap and (
                    self.right >= x + 2 or self.fast
                ):
                    return -1000
        if not self.case.frame(0):
            return self.training_margin(face, lift)
        base = super().margin(face, lift)
        if cfg.get("pace_u") and base < cfg["fire_buffer"]:
            return max(base, self.corridor_slack(face, lift))
        if base >= cfg["fire_buffer"] or self.door < 8 or self.distance_to_fire(face) < 3:
            return base
        out = path_to(self.grid, self.position, face)
        work = len(out) + lift
        side = face[1] > self.right and self.position[1] > self.right and self.gap >= 6
        north = (
            face[0] < self.top and self.position[0] < self.top and self.top >= 5 and self.gap >= 5
        )
        if not (side or north) or work > cfg["finish_u"] or self.growth >= 8:
            return base
        if side and self.top <= 3 and face[0] > self.origin[0] + 7:
            return base
        if self.mode == "queue" and (not self.case.incoming or self.tick > 22):
            return base
        slack = escape(self, face, None, 5)[0] - work
        if slack >= 5 and all(int(self.front.field[q]) >= 3 for q in out):
            return slack
        return base

    def actions(self, claimed=()):
        self.refresh()
        if self.door <= 4:
            self.margins = {}
            self.costs = {None: self.estimate(self.exit, 0)}
            return [self.return_action()]
        if not self.case.frame(0):
            # Reserve up to half a return leg for delays behind slower pedestrians.
            choices = self.training_actions(claimed)
            budget = (200 if self.mode == "queue" else self.mana) - self.plan_config["buffer_ticks"]
            return [
                a for a in choices if not a.slot or self.costs[a.slot][1] + a.home * 0.5 <= budget
            ] or [self.return_action()]
        options = super().actions(claimed)
        if self.mode != "queue":
            return options
        kept = []
        y, x = self.origin
        for a in options:
            if not a.slot:
                kept.append(a)
                continue
            cross = self.top if a.face[1] < x else self.gap
            exposure = (
                a.steps
                + a.lift
                + (a.face[0] + x - a.face[1] if a.face[1] < x else max(0, a.home - y))
            )
            if (
                self.plan_config.get("pace_u")
                and a.slot in self.case.incoming
                and a.home >= 11
                and self.tick >= 9
                and self.margins[a.slot] < 10
            ):
                continue
            if self.plan_config.get("pace_u") and a.slot in self.case.items and a.home >= 14:
                cfg = self.plan_config
                if self.tick >= cfg["last_u"] or (self.tick >= 4 and self.growth >= 5):
                    continue
                if a.steps + a.lift > cfg["front_u"] * a.fire:
                    continue
            if (
                a.home >= 14
                and exposure > self.plan_config["cross_u"] * cross
                and (self.tick >= 6 or cross <= 6)
            ):
                continue
            kept.append(a)
        return kept or [self.return_action()]


class LocalDispatch(RouteDispatch):
    def reward_state(self, r):
        return (
            9 * r.delivered
            + 9 * r.filled
            - 1.75 * (r.busy + r.turn_cost)
            - r.waits
            - 110 * r.empty_count
            - 2200 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        features = []
        for a in actions:
            chain = r.plans[a.slot]
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            gain = sum(r.case.items[s][1] for s in chain.tail)
            survival = min(1, max(0, r.margins.get(a.slot, 0)) / (8 + a.steps + a.lift))
            rate = (a.value + gain * survival) / (8 + extra + chain.detour)
            features.append(
                [
                    rate,
                    rate * survival,
                    a.value / (6 + a.steps + a.lift),
                    (a.slot in r.case.incoming) * rate,
                    extra / 60,
                    survival,
                ]
            )
        return np.column_stack((base, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            rate, safe, quick, paired, cost, survival = x[i, -6:]
            bids[i] += (
                self.cfg["rate_u"] * (rate + 0.6 * safe + 0.4 * quick - cost)
                + self.cfg["risk_u"] * survival
            )
            if a.slot in r.case.incoming:
                bids[i] += self.cfg["pair_u"] * paired
        return bids
