"""Deployment for 5AC.14. Yield into a side aisle instead of backing up indefinitely."""

from src.planners.rl_dqn.horizon import ConvoyGuard, HorizonDispatch, travel_ticks, straight
from src.planners.rl_dqn.passage_cost import PassageGuard, PassageDispatch
from src.simulation.pedestrians import nearby


class SideAisle(PassageGuard):
    """Protect commitments at crossings. Stop acceleration while making room for two people."""

    def propose(self, policy, forbidden):
        self.pocket = None
        self.refresh()
        if (
            self.plan_config["bay"]
            and (
                not self.plan_config["repair"]
                or not any(
                    q[0] <= 4 and q[1] <= self.exit[1] - 10 and q != self.position
                    for q in self.neighbors
                )
            )
            and self.goal
            and not self.goal.slot
            and self.position[0] <= 2
            and self.position[1] <= self.exit[1] - 10
            and not self.cut
        ):
            y, x = self.position
            tracks = self.case.people[self.tick]
            ids = nearby(self.position, tracks)
            pair = [tracks[j] for j in ids if tracks[j][0] <= 1 and tracks[j][1] >= x - 1]
            if len(pair) >= 2 and (max(q[1] for q in pair) - min(q[1] for q in pair)) <= (
                0 if self.plan_config["repair"] else 2
            ):
                if y == 2:
                    dest = (2, x + 1) if self.grid.is_walkable((2, x + 1)) else (2, x)
                elif self.grid.is_walkable((2, x)) and (y + 1, x) not in forbidden:
                    dest = (y + 1, x)
                else:
                    dest = (y, x - 1)
                if (
                    dest not in forbidden
                    and dest not in self.neighbors
                    and self.grid.is_walkable(dest)
                    and dest not in self.danger
                    and self.front.field[dest] >= 4
                ):
                    self.pocket = dest
                    direct = straight(self.grid, self.position, self.exit, self.heading)[2][0]
                    if direct != dest:
                        self.avoidance.append([self.tick, self.number, ids, direct, dest, [dest]])
                    self.path = None
                    return dest, "home" if dest != self.position else "wait"
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        result = super().extra_step(mid, mode, blocked)
        if self.pocket is not None:
            return None
        return result

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        h = self.home[face]
        if not active:
            y, x = self.origin
            g = self.plan_config["initial_gap"]
            east = self.exit[1] - x
            when = (
                self.tick
                + travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2]))
                + lift
                + travel_ticks(h)
            )
            if self.plan_config["repair"]:
                # A long trip leaves too little time to get past two walkers at the top.
                if face[1] < x and h >= 27 and when - travel_ticks(east) > 4.35 * y:
                    return -1000
                # A late extension below the ignition must still clear the east wall.
                if face[0] > y:
                    if east <= 5 and when - travel_ticks(y) >= 3 * east:
                        return -1000
                    if self.tick >= 10 and h >= 20 and when - travel_ticks(y) > 3.8 * east:
                        return -1000
            if face[1] < x:
                cross = when - travel_ticks(east) + self.congestion(1, x)
                if self.tick > 0 and y <= 7 and h >= 24 and cross > 4.4 * y:
                    return -1000
                if self.tick >= 2 and y <= 6 and h >= 16 and cross > 4.55 * y:
                    return -1000
                if g <= 5 and cross > 4 * y:
                    return -1000
                if self.tick >= 15 and h >= 24 and cross > 4.4 * y:
                    return -1000
            if face[0] > y:
                if (
                    east <= 5
                    and min(s[0] for s in self.case.goods) <= 4
                    and when - travel_ticks(y) >= 3 * east
                ):
                    return -1000
                if g <= 5 and h >= 22 and y <= 6:
                    return -1000
            if self.plan_config["compact"] and (
                self.plan_config["repair"] or g <= 6 or self.plan_config["choke"]
            ):
                if self.plan_config["choke"] and (
                    when > 3 * (self.rack_gap - 1) + 3
                    or (self.mode == "queue" and self.neighbors and h >= 10)
                ):
                    return -1000
                for sy, sx in self.case.goods:
                    if (
                        sy <= 4
                        and face[1] < sx
                        and when - travel_ticks(self.exit[1] - sx) > 3.2 * (self.rack_gap - 1)
                    ):
                        return -1000
                if face[0] >= y and when - travel_ticks(y) > 3 * self.gap:
                    return -1000
        m = ConvoyGuard.margin(self, face, lift)
        if m >= 2 or self.mode == "queue" or active or self.door < 7:
            return m
        if h > self.home[self.position] or h > 18 or self.distance_to_fire(face) < 4:
            return m
        path = straight(self.grid, self.position, face, self.heading)[2]
        if h + len(path) + lift > self.home[self.position] + 8 or self.danger.intersection(path):
            return m
        if self.depart(face) - travel_ticks(len(path)) - lift < 3 or any(
            self.front.field[q] < 3 for q in path
        ):
            return m
        if self.crossing_slack(face, lift) < 1:
            return m
        return min(6, self.depart(face) - travel_ticks(len(path)) - lift)

    def on_return(self, a):
        return super().on_return(a) or (
            a.slot in self.case.items
            and self.margins[a.slot] >= 3
            and a.steps + a.lift + a.home - self.home[self.position] <= min(8, a.value * 0.5)
        )


class SideDispatch(PassageDispatch):
    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = HorizonDispatch.adjust_bids(self, r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            g = r.plans[a.slot]
            cost = r.costs[a.slot][1] - r.costs[None][1]
            if r.mode == "queue":
                if fill:
                    if a.home >= 15 and a.fire <= 4:
                        result[i] -= 5
                    if a.home <= 9:
                        result[i] += 3
                    if g.tail:
                        result[i] += 2
                else:
                    if not g.tail and r.tick < 9 and a.home <= 12:
                        result[i] -= 20
                    elif not g.tail and a.home <= 14 and r.tick >= 8:
                        result[i] += 3
                    if g.tail:
                        result[i] += min(6, 4 * x[i, 238])
            elif cost <= 10:
                result[i] += 4 + 6 * x[i, 240]
        return result
