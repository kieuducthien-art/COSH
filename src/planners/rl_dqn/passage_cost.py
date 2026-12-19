"""5AC.14: dispatch by time at a shared crossing and by incremental cargo yield."""

import numpy as np

from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.horizon import ConvoyGuard, HorizonDispatch


class PassageGuard(ConvoyGuard):
    """Estimate when the cart actually clears each exposed crossing, including peers."""

    def crossing_slack(self, face, lift):
        self.refresh()
        y, x = self.origin
        east = self.exit[1] - x
        route = straight(self.grid, self.position, face, self.heading)[2]
        finish = self.tick + travel_ticks(len(route)) + lift + travel_ticks(self.home[face])
        gap = self.plan_config["initial_gap"]
        limits = [60 - finish]
        if face[1] < x:
            pace = 4.05 if gap <= 5 or y <= 5 else 5.1
            limits.append(pace * y + travel_ticks(east) - finish - self.congestion(1, x))
        if face[0] > y:
            pace = 3.3 if east <= 5 else 4.4
            limits.append(pace * east + travel_ticks(y) - finish - self.congestion(0, y))
        for sy, sx in self.case.goods:
            if sy <= 4 and face[1] < sx:
                limits.append(
                    4 * (gap - 1)
                    + max(0, sy - 2) * 3
                    + travel_ticks(self.exit[1] - sx)
                    - finish
                    - self.congestion(1, sx)
                )
            if self.exit[1] - sx <= 4 and face[0] > sy:
                limits.append(
                    4 * (gap - 1)
                    + max(0, self.exit[1] - sx - 2) * 3
                    + travel_ticks(sy)
                    - finish
                    - self.congestion(0, sy)
                )
            if sy <= 2 and self.exit[1] - sx <= 4:
                limits.append(3 * (gap - 1) + 3 - finish)
        return min(limits)

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active:
            if self.crossing_slack(face, lift) < 0:
                return -1000
            if (
                self.mode == "queue"
                and self.neighbors
                and self.home[face] >= 10
                and self.plan_config["choke"]
            ):
                return -1000
        return super().margin(face, lift)


class PassageDispatch(HorizonDispatch):
    """Price the first leg, the optional pickup and a positive-net handoff separately."""

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 12))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            queued = r.mode == "queue"
            slack = r.crossing_slack(a.face, a.lift)
            plan = r.plans[a.slot]
            cost = max(1, r.costs[a.slot][1] - r.costs[None][1])
            tail = sum(r.case.items[s][1] for s in plan.tail)
            expected = tail * base[i, 156] + (0 if fill else a.value) * base[i, 148]
            spare = slack - travel_ticks(max(0, plan.detour))
            extra[i] = [
                min(1, slack / 30),
                max(-1, min(1, spare / 30)),
                float(queued and slack <= 5),
                float(fill and slack <= 5),
                float(queued and not fill and not plan.tail),
                float(fill and cost <= 30),
                min(2, expected / (cost + max(0, plan.detour))),
                min(2, tail / (6 + max(0, plan.detour))),
                base[i, 168] * base[i, 178] * float(cost <= 12),
                float(a.slot in r.intended and cost <= 10),
                float(self.cfg["choke"]),
                float(queued) * max(0, 5 - a.fire) / 4,
            ]
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            group = r.plans[a.slot]
            if r.mode == "queue":
                if fill:
                    result[i] += 1.75 * x[i, 237] - max(0, a.home - 14) * 0.35
                    if group.tail:
                        result[i] += 3
                elif not group.tail and a.home <= 15 and r.tick >= 7:
                    result[i] += 2
                result[i] -= max(0, 6 - 30 * x[i, 232]) * 0.7
                result[i] -= max(0, -30 * x[i, 233]) * 0.65
            else:
                result[i] += 3 * x[i, 241] + 7 * x[i, 240]
        return result

    def reward_state(self, r):
        mana = r.busy + r.turn_cost + len(r.boosts)
        return (
            36 * r.delivered
            + 72 * r.filled
            + 54 * r.extra_units
            + 45 * r.relay_units
            - 36 * mana
            - 590 * r.empty_count
            - 21000 * (r.mode in ("burn", "empty", "off"))
        )
