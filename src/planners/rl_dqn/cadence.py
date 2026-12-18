"""Cadence-aware 5AC follow-up, preserving gate, assignment and charging checkpoints."""

from src.planners.rl_dqn.sprint import SprintDispatch, SprintVehicle
from src.planners.rl_dqn.flow import straight
from src.simulation.pedestrians import nearby
from src.planners.rl_dqn.delivery import path_to
from src.core.heuristics import manhattan


def travel_ticks(steps):
    """Clear alternating 1,2 cadence. Service and moves use different clocks."""
    return (2 * steps + 2) // 3


class CadenceVehicle(SprintVehicle):
    # Only reuse the direct path when it is clear and the pedestrian
    # sensor is quiet. Otherwise use the risk-aware search from 5AC.
    def egress(self, forbidden):
        back = straight(self.grid, self.position, self.exit, None)[2]
        if (
            back[0] not in forbidden
            and back[0] not in self.neighbors
            and not nearby(self.position, self.case.people[self.tick])
            and self.danger.isdisjoint(back)
            and all(self.front.field[p] >= 4 for p in back[:-1])
        ):
            return back[0]
        return super().egress(forbidden)

    def propose(self, policy, forbidden):
        a = self.goal
        # Let the reservation solver yield to an incoming walker without
        # cancelling the carton. The next tick rechecks the fire margin.
        if (
            a
            and a.slot
            and self.position == a.face
            and self.position in forbidden
            and self.distance_to_fire(self.position) > 2
        ):
            return self.position, "wait"
        if (
            a
            and a.slot
            and self.position != a.face
            and not self.cut
            and not nearby(self.position, self.case.people[self.tick])
        ):
            self.refresh()
            out = straight(self.grid, self.position, a.face, None)[2]
            if (
                self.front.halo.isdisjoint(out)
                and self.danger.isdisjoint(out)
                and out[0] not in forbidden
                and out[0] not in self.neighbors
            ):
                self.path = None
                return out[0], "go"
        return super().propose(policy, forbidden)

    def margin(self, face, lift):
        self.refresh()
        c = self.plan_config
        if self.door <= 4 or self.distance_to_fire(face) < 3:
            return -1000
        # Avoid counting on a second step across a narrow north aisle.
        if face[1] < self.origin[1] and (
            self.top <= 5 or (self.home[face] >= 20 and self.top <= 8) or self.tick > 7
        ):
            if (
                (not self.goal or self.goal.face != face)
                and self.tick >= 8
                and self.home[face] > self.home[self.position] + 5
                and self.home[face] > 14
            ):
                return -1000
            return super().margin(face, lift)
        if (
            (not self.goal or self.goal.face != face)
            and self.tick >= 6
            and self.home[face] > max(self.home[self.position] + 3, 22)
        ):
            return -1000
        slack, _, _, _, back = self.forecast(face, lift)
        out = path_to(self.grid, self.position, face)
        speed = c["guard_v2"]
        new = not self.goal or self.goal.face != face
        work = travel_ticks(len(out)) + lift
        full = work + travel_ticks(self.home[face])
        if new and self.tick > 7 and self.home[face] > max(24, self.home[self.position] + 2):
            return -1000
        if new and self.tick >= 12 and self.home[face] > max(19, self.home[self.position] + 3):
            return -1000
        if self.danger and not self.danger.isdisjoint(out + (face,) + back[:-1]):
            if new or self.rack_gap <= 3 or work > 4:
                return -1000
        if new and work > 5.4 * (self.distance_to_fire(face) - 2) and self.home[face] >= 10:
            return -1000
        if new and self.mode == "queue" and self.tick > 8 and self.home[face] > 18:
            return -1000
        if (
            new
            and self.tick >= 5
            and self.rack_gap <= 7
            and any(manhattan(face, s) <= 3 for s in self.case.goods)
            and work > 3 * (self.rack_gap - 2)
        ):
            return -1000
        if (
            face[1] < self.right
            and work + 0.7 * (face[0] + self.right - face[1]) > speed * self.top
        ):
            return -1000
        if face[0] > self.origin[0] and full - 0.67 * self.origin[0] > speed * self.gap:
            return -1000
        # A fast front can close the east aisle before the cart reaches
        # the crossing, even while the destination is still clear.
        if face[0] > self.origin[0] and self.gap <= 6:
            previous = self.case.frame(max(0, self.tick - 6))
            advance = self.right - max(p[1] for p in previous)
            if advance >= 2 and full - 0.67 * self.origin[0] > 3 * self.gap:
                return -1000
        if new and self.rack_gap <= 10:
            for y, x in self.case.goods:
                if (
                    y <= 4
                    and face[1] < x
                    and work + 0.7 * (face[0] + x - face[1]) > 3.6 * (self.rack_gap - 1)
                ):
                    return -1000
                if x >= 115 and face[0] > y and full - 0.67 * y > 3.6 * (self.rack_gap - 1):
                    return -1000
        # Discount less than a full third to leave room for missed boosts.
        # Keep the hard rejection sentinel from the route forecast.
        return slack if slack < -200 else slack + 0.27 * (len(out) + self.home[face])


class CadenceDispatch(SprintDispatch):
    def adjust_bids(self, r, actions, est, x, bids, distance):
        cfg = self.cfg
        # Start with the learned Q. Replace the accumulated legacy bonuses
        # with one incremental cost per stop. NetDispatch still masks transfers.
        q = self.model.scores(x)
        result = q * cfg["q_v2"]
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            queue = r.mode == "queue"
            fill = a.slot in r.case.incoming
            chain = r.plans[a.slot]
            bonus = chain.gain if not fill else 0.6 * chain.gain
            cost = max(1, r.costs[a.slot][1] - r.costs[None][1])
            p = x[i, 148]
            gain = (a.value if not fill else cfg["credit_v2"]) + 0.6 * bonus
            roi = gain * (0.72 + 0.28 * p) - cfg["cost_v2"] * cost
            relay = 0.25 * x[i, 168] * x[i, 178] * 100
            if queue:
                if not fill and a.slot in self.claims:
                    roi -= 25
                if fill:
                    roi += cfg["favor_v2"] * min(1, bonus / 30)
                    if cost > cfg["cap_v2"] and bonus < 22:
                        roi = -50
                if not fill and r.case.incoming:
                    roi -= cfg["long_v2"]
                result[i] += roi + relay + (0.3 if fill else 0) * gain / (cost + 2)
            else:
                result[i] += a.value + 0.4 * bonus - cfg["tail_v2"] * cost + relay
        return result
