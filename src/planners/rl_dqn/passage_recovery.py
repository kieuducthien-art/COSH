"""Recheck declined trips against a feasible return path in the observed fire field."""

from src.core.heuristics import manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.launch_bundle import ServiceDock, ServiceEast


def crosses_too_late(origin, dock, goods, gap, face, home, done):
    """Keep the old veto if either return lane can be cut by the original or secondary fires."""
    y, x = origin
    east = dock[1] - x
    if (
        face[1] < x
        and y <= 7
        and (home >= 18 or done - travel_ticks(max(0, east - 2)) + 3 > 3.9 * y)
    ):
        return True
    if face[0] > y and east <= 6 and home >= 18:
        return True
    if gap <= 6:
        for py, px in goods:
            west = dock[1] - px
            north_deadline = 3.4 * (gap - 1) + 3 * max(0, py - 2)
            east_deadline = 3.4 * (gap - 1) + 3 * max(0, west - 2)
            if py <= 4 and face[1] < px and done - travel_ticks(west) + 3 > north_deadline:
                return True
            if west <= 4 and face[0] > py and done - travel_ticks(py) + 3 > east_deadline:
                return True
    return False


class PassageRecovery:
    def margin(self, face, lift):
        normal = super().margin(face, lift)
        if normal >= 2 or self.door < 7 or face in self.danger or self.distance_to_fire(face) < 3:
            return normal
        active = self.goal and self.goal.slot and self.goal.face == face
        h = self.home[face]
        y, x = self.origin
        east = self.exit[1] - x
        if not active and (
            self.tick > 34 or h > 33 or self.tick > 10 and h > max(17, self.home[self.position] + 9)
        ):
            return normal
        path = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(path)) + lift
        total = work + travel_ticks(h)
        done = self.tick + total
        if crosses_too_late(
            self.origin, self.exit, self.case.goods, self.plan_config["initial_gap"], face, h, done
        ):
            return normal
        if not active:
            if self.tick > 10 and total > travel_ticks(self.home[self.position]) + 20:
                return normal
            if done > 54 or self.plan_config["choke"] or self.plan_config["compact"]:
                return normal
            if face[1] < x and done - travel_ticks(east) + self.congestion(1, x) > 5.5 * y:
                return normal
            if face[0] > y and done - travel_ticks(y) + self.congestion(0, y) > 5.5 * east:
                return normal
        if not self.danger.isdisjoint(path):
            return normal
        if (
            self.rack_gap <= 7
            and min(manhattan(face, g) for g in self.case.goods) <= 3
            and work >= 3 * (self.rack_gap - 1)
        ):
            return normal
        if any(self.passage_deadline(q) < travel_ticks(i) + 2 for i, q in enumerate(path, 1)):
            return normal
        # latest_return applies a backwards recursion along all decreasing BFS paths.
        budget = self.latest_return(face) - work
        if budget < (1 if active else 2):
            return normal
        return max(2, budget)


class RecoveryPricing:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            margin = r.margins[a.slot]
            chain = r.plans[a.slot]
            head = a.value
            tail = sum(r.case.items[s][1] for s in chain.tail)
            extra = max(0, chain.detour)
            risk = x[i, 260]
            if r.mode == "queue":
                if a.slot in self.claims:
                    continue
                if a.slot in r.case.incoming:
                    if risk >= 0.42:
                        z[i] = min(z[i], wait - 30)
                    elif risk < 0.25 and cost <= 39 and margin >= 3:
                        z[i] = max(z[i], wait + 2)
                elif not r.case.incoming:
                    if risk < 0.27 and r.tick <= 5 and a.fire >= 5 and margin >= 3:
                        raw = (1 - risk) * (head + 0.84 * tail) - 0.75 * (cost + extra)
                        z[i] = max(z[i], wait + raw)
                    if risk >= 0.42 or (head + 0.74 * tail) * (1 - risk) < 0.56 * (cost + extra):
                        z[i] = min(wait - 3, z[i])
            elif margin >= 2 and a.fire >= 3 and cost <= 28:
                z[i] = max(z[i], wait + (head + 0.35 * tail - 0.64 * cost))
        return z


class RecoveryDock(RecoveryPricing, ServiceDock):
    pass


class RecoveryEast(RecoveryPricing, ServiceEast):
    pass
