"""5AC.25. Estimate remaining work and price compatible jobs for the three robots."""

from src.core.heuristics import manhattan
from src.planners.rl_dqn.rolling_return import straight, travel_ticks
from src.simulation.pedestrians import nearby
from src.simulation.steering import direction


def service_window(primary, stock_gap, stock_distance, elapsed):
    """Conservative local projection from observed cells. Never an ignition guarantee."""
    if primary < 3 or stock_gap < 4:
        return False
    secondary = 3.4 * (stock_gap - 1) + 3.7 * max(0, stock_distance - 3)
    return elapsed <= min(4.2 * (primary - 1), secondary)


def finish_nearby(r, face, lift):
    # An active lift and a new order must not use the same admission rule.
    if r.door < 8 or r.home[face] > 18 or r.rack_gap <= 3 or r.distance_to_fire(r.position) <= 2:
        return False
    path = straight(r.grid, r.position, face, r.heading)[2]
    work = travel_ticks(len(path)) + lift
    if work > 6 or any(r.front.field[p] < 3 for p in path):
        return False
    route = straight(r.grid, face, r.exit, None)[2]
    for i, q in enumerate((face,) + route):
        near = min(manhattan(q, g) for g in r.case.goods)
        if not service_window(r.front.field[q], r.rack_gap, near, work + travel_ticks(i)):
            return False
    return True


def on_the_way(r, face, lift):
    """Take a short return pickup only with six ticks of clearance."""
    if r.mode == "queue" or r.parcel or r.door < 9 or not 18 <= r.tick <= 46 or r.cut:
        return False
    n, here = r.home[face], r.home[r.position]
    if n > min(here + 2, 24) or r.distance_to_fire(face) < 4 or face in r.danger:
        return False
    out = straight(r.grid, r.position, face, r.heading)[2]
    if len(out) + lift + n > here + 14 or len(out) + lift > 17:
        return False
    if (face[1] < r.origin[1] and r.top <= 5) or (face[0] > r.origin[0] and r.gap <= 6):
        return False
    if r.rack_gap <= 6 and min(manhattan(face, p) for p in r.case.goods) <= 5:
        return False
    if any(r.limit_cell(q) < travel_ticks(i) + 4 for i, q in enumerate(out, 1)):
        return False
    return r.safe_time(face) - travel_ticks(len(out)) - lift >= 6


class RemainingTrip:
    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old >= 2:
            return old
        if self.goal and self.goal.slot and self.goal.face == face:
            return 2 if finish_nearby(self, face, lift) else old
        if on_the_way(self, face, lift):
            return (
                self.safe_time(face)
                - travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2]))
                - lift
            )
        return old

    def clear_leg(self, path):
        return self.danger.isdisjoint(path) and all(self.front.field[q] >= 4 for q in path)

    def propose(self, policy, forbidden):
        q, mode = super().propose(policy, forbidden)
        if (
            not self.goal
            or self.cut
            or self.detouring
            or self.position == self.goal.face
            or mode not in ("go", "home")
        ):
            return q, mode
        seen = self.case.people[self.tick]
        if self.front.field[self.position] < 5 or self.door < 8 or nearby(self.position, seen):
            return q, mode
        path = straight(self.grid, self.position, self.goal.face, self.heading)[2]
        v = path[0]
        if (
            v == q
            or v in self.neighbors
            or v in forbidden
            or not self.clear_leg(path)
            or len(path) > 1
            and path[1] in forbidden
        ):
            return q, mode
        self.path = None
        return v, mode

    def extra_step(self, mid, mode, blocked):
        end = super().extra_step(mid, mode, blocked)
        if not end or self.detouring or self.cut or not self.goal or mid == self.goal.face:
            return end
        path = straight(self.grid, mid, self.goal.face, direction(self.position, mid))[2]
        v = path[0]
        if (
            end != v
            and v not in blocked
            and self.clear_leg(path)
            and self.door >= 8
            and all(manhattan(v, p) > 1 for p in self.case.people[self.tick])
        ):
            return v
        return end


class CourierPricing:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            plan = r.plans[a.slot]
            cost = r.costs[a.slot][1] - r.costs[None][1]
            risk = x[i, 260]
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    if cost >= 39 and not plan.tail and risk > 0.12:
                        z[i] = min(z[i], wait - 1)
                    elif z[i] > wait:
                        delta = 2.1 * (33 - cost) - 32 * risk - 0.5 * max(0, plan.detour - 7)
                        z[i] = max(wait + 0.1, z[i] + delta)
                elif not r.case.incoming:
                    gain = sum(r.case.items[s][1] for s in plan.tail)
                    if cost <= 39 and a.value >= cost * 0.84 and risk <= 0.34 and r.tick < 6:
                        z[i] = max(z[i], wait + 4 + 0.55 * (a.value - cost * 0.84))
                    if (
                        a.home >= 25
                        and (r.number > 0 or risk > 0.22)
                        and (a.value + 0.78 * gain) * (1 - risk * 0.6) < 1.15 * (cost + plan.detour)
                    ):
                        z[i] = min(z[i], wait - 1)
            else:
                if cost <= 9 and a.value > 1.2 * cost:
                    z[i] = max(z[i], wait + 0.4 * a.value)
                # A peer will become available soon and can save >4.8 mana.
                if cost > 8 and x[i, 252] and x[i, 253] > 0.12 and x[i, 258] >= 0.4:
                    z[i] -= 18 if r.case.incoming and cost > 14 else 8
                if not r.case.incoming and cost <= 20 and a.value >= max(14, cost) and a.fire >= 4:
                    z[i] = max(z[i], wait + 0.5 * (a.value - cost) + 2)
        return z
