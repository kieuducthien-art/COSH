"""5AC.6: time a new dispatch against both crossings and price the donor's detour."""

from src.planners.rl_dqn.flow import straight
from src.core.heuristics import manhattan
from src.planners.rl_dqn.short_route import ShortVehicle, ShortDispatch
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.corridor import reverse_path


class RetryRoute:
    """Try the opposite route round the shelves before dismissing a short job."""

    cross_limit = 12

    def retry_route(self, face, lift, existing, active):
        cfg = self.plan_config
        home = self.home[face]
        y, x = self.origin
        north, east = face[1] < x, face[0] > y
        if (
            self.tick >= 14
            and not active
            and home >= 16
            and home > self.home[self.position] - 3
            and (self.top <= 4 or self.gap <= 5 or self.growth >= 9)
        ):
            return existing
        if self.tick > 25 and home > 16 and not active:
            return existing
        if (
            self.tick >= 12
            and self.home[self.position] > 18
            and home > self.home[self.position] + 8
            and not active
        ):
            return existing
        out = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(out)) + lift
        budget = work + travel_ticks(home)
        if home > 18 and self.tick > 4 and not active and self.mode == "queue":
            return existing
        if self.rack_gap <= 10:
            for py, px in self.case.goods:
                if (
                    py <= 3
                    and face[1] < px
                    and budget - travel_ticks(self.exit[1] - px) > 3.7 * (self.rack_gap - 1)
                ):
                    return existing
                if (
                    px >= self.exit[1] - 4
                    and face[0] > py
                    and budget - travel_ticks(py) > 3.7 * (self.rack_gap - 1)
                ):
                    return existing
                if manhattan((py, px), face) <= 3 and work > 4.5 * (self.rack_gap - 1):
                    return existing
        if (
            self.tick >= self.cross_limit
            and not active
            and east
            and self.position[1] < x
            and self.position[0] < y
        ):
            return existing
        pace = cfg["pace6"] + (0.5 if active else 0) - (0.9 if self.growth >= 9 else 0)
        gate = cfg["gate6"] + (0.35 if active else 0)
        if east and self.gap <= 7 and home >= 16:
            gate = min(gate, 3.4)
        if north and self.top <= 4 and home >= 16:
            gate = min(gate, 3.4)
        if east and budget - travel_ticks(y) > gate * self.gap:
            return existing
        if north and budget - travel_ticks(self.gap) > gate * self.top:
            return existing
        # A single complete path must pass the observed hazard check.
        if any(self.front.field[p] < 3 for p in out):
            alt = reverse_path(self.grid, self.position, face)
            if not alt or any(self.front.field[p] < 3 for p in alt):
                return existing
            out = alt
        back = self.forecast(face, lift)[-1]
        if not back or back[-1] != self.exit:
            return existing
        if not self.danger.isdisjoint(out + back + (face,)):
            return existing
        slack = min(
            pace * self.front.field[q] - work - travel_ticks(i)
            for i, q in enumerate((face,) + back[:-1])
        )
        return slack if slack >= 2 else existing


class CrossingVehicle(RetryRoute, ShortVehicle):
    def margin(self, face, lift):
        existing = super().margin(face, lift)
        home = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        # Enforce absolute limits before accepting even an inherited positive margin.
        if not active:
            if home > 26:
                return -1000
            # A new departure can miss a crossing that was safe in the first wave.
            if (
                self.mode == "queue"
                and self.tick >= 8
                and home >= 12
                and ((north and self.top <= 6) or (east and self.gap <= 6))
            ):
                return -1000
            if (
                self.tick >= 12
                and self.home[self.position] >= 18
                and (self.top <= 4 and north or self.gap <= 4 and east)
                and home > 10
            ):
                return -1000
        if existing >= 2 or home > 26:
            return existing
        if self.door < 7 or self.distance_to_fire(face) < 3:
            return existing
        if (
            not active
            and home > 16
            and self.tick >= 12
            and not self.case.incoming
            and (
                (self.home[self.position] > 17 and home > self.home[self.position] - 3)
                or (east and north and self.position[1] < x and self.position[0] < y)
            )
        ):
            return existing
        return self.retry_route(face, lift, existing, active)


class BurstClearance:
    """Do not enter the predicted flash zone on a routine first step."""

    def propose(self, policy, forbidden):
        target, mode = super().propose(policy, forbidden)
        self.refresh()
        p = self.position
        # Keep an escape across the top lane open to robots already west
        # of the cluster. Apply the extra check only on the dock side.
        if mode != "go" or self.rack_gap > 2 or target not in self.danger or p in self.danger:
            return target, mode
        edge = max(q[1] for q in self.case.goods)
        if p[1] <= edge or self.goal.face[1] <= edge:
            return target, mode
        # On the boundary, take a parallel aisle outside the burst. The common
        # traffic resolver still reserves both ends of the pedestrian move.
        safe = [
            q
            for q in self.grid.get_neighbors(p)
            if q not in forbidden
            and q not in self.neighbors
            and q not in self.danger
            and self.distance_to_fire(q) >= 3
        ]
        if safe:
            self.path = None
            return min(
                safe,
                key=lambda q: (
                    len(straight(self.grid, q, self.goal.face, None)[2]),
                    self.home[q],
                    -self.distance_to_fire(q),
                ),
            ), mode
        return p, "wait"


class EdgeVehicle(BurstClearance, ShortVehicle):
    pass


class GuardedVehicle(BurstClearance, CrossingVehicle):
    pass


class DetourDispatch(ShortDispatch):
    def assignment_features(self, r, actions, est, x):
        features = super().assignment_features(r, actions, est, x)
        if self.cfg.get("prevent_convoy") and r.mode != "queue" and r.tick >= 5 and r.gap <= 7:
            y, col = r.origin
            for a in actions:
                if not a.slot or a.home < 16 or a.face[0] <= y or a.face[1] > col + 2:
                    continue
                if r.position[0] < y and any(manhattan(p, a.face) <= 3 for p in self.peers):
                    r.utilities[a.slot] -= 1000
        return features

    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode == "queue":
            return scores
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            # Compare the extra energy with the donor's remaining detour.
            # Only compare against active vehicles able to carry the pick.
            quote = self.board.get(a.slot)
            if not quote or quote[0] == r.number or quote[2] != "tail":
                continue
            donor = self.fleet[quote[0]]
            if not donor.goal or not donor.goal.slot or donor in self.retiring:
                continue
            if a.slot not in donor.intended or not donor.run.pick.basket.free:
                continue
            start = donor.goal.face
            saved = (
                min(
                    len(straight(r.grid, start, q, None)[2]) + r.home[q]
                    for q in r.layout.faces(a.slot)
                )
                - r.home[start]
                + a.lift
            )
            added = r.costs[a.slot][1] - r.costs[None][1]
            scores[i] += self.cfg["relay6"] * max(-18, min(18, saved - added))
        return scores


class EscapeTime:
    """Keep a margin for entering the top corridor and escaping side pockets."""

    def margin(self, face, lift):
        prior = super().margin(face, lift)
        if prior < 2:
            return prior
        y, x = self.origin
        home = self.home[face]
        if face[1] < x and self.top <= 5 and home >= 11:
            walk = len(straight(self.grid, self.position, face, self.heading)[2])
            clear = travel_ticks(walk) + lift + travel_ticks(max(0, home - self.gap))
            if clear + 2 > 3.15 * self.top:
                return -1000
        # A wave can leave a small aisle open but burn both of its exits.
        # Avoid lifting near that cluster when it is about to ignite.
        if (
            self.tick >= 15
            and self.rack_gap <= 4
            and any(manhattan(face, g) <= 4 for g in self.case.goods)
        ):
            return -1000
        return prior


class EscapeEdgeVehicle(EscapeTime, EdgeVehicle):
    pass


class EscapeVehicle(EscapeTime, GuardedVehicle):
    pass
