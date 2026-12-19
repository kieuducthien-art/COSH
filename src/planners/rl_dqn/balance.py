"""5AC.12. Include the real cost of a bundle and proximity of other vehicles in the auction."""

import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.escape import EscapeDispatch, GuardedEscape
from src.planners.rl_dqn.flow import straight, forecast, nearby, graph
from src.planners.rl_dqn.slack import SlackDispatch, SlackVehicle
from src.simulation.steering import direction, change


class BundlePick(SlackVehicle):
    def margin(self, face, lift):
        self.refresh()
        # A late western launch must cross the exposed top lane twice.
        if (
            self.mode == "queue"
            and self.tick > 0
            and self.home[face] >= 24
            and face[1] < self.origin[1]
            and self.top <= 7
        ):
            return -1000
        return super().margin(face, lift)


class BundleMixed(GuardedEscape):
    def extra_step(self, mid, mode, blocked):
        end = super().extra_step(mid, mode, blocked)
        if end is None:
            return None
        goal = self.goal.face
        h = direction(self.position, mid)
        _, _, path = straight(self.grid, mid, goal, h)
        seen = nearby(self.position, self.case.people[self.tick])
        tracks = forecast(self.case, self.tick, seen) if seen else ()
        best = None
        for q in graph(self.grid)[mid]:
            if q in blocked or q in self.danger or int(self.front.field[q]) < 3:
                continue
            h1 = direction(mid, q)
            angle, _, tail = straight(self.grid, q, goal, h1)
            if len(tail) >= len(path):
                continue
            risk = 0
            if q != self.exit:
                risk = max(0, 5 - int(self.front.field[q])) * 0.7
                if any(z in self.front.halo or z in self.danger for z in tail[:4]):
                    risk += 3
            work = angle + 0.5 * change(h, h1)
            if seen:
                if any(manhattan(q, person) <= 1 for person in tracks[0]):
                    continue
                if any(manhattan(q, person) <= 1 for person in tracks[1]):
                    work += 0.35
                for i, z in enumerate(tail[:3]):
                    tick = 2 + i
                    if z in tracks[tick] or z in tracks[tick - 1]:
                        work += 1.3 / (i + 1)
            key = (work + risk, change(h, h1), q != path[0], q)
            if best is None or key < best:
                best = key
        return best[-1] if best else end


class BalanceDispatch(SlackDispatch):
    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 12))
        queue = r.mode == "queue"
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            plan = r.plans[a.slot]
            fill = a.slot in r.case.incoming
            cost = r.costs[a.slot][1] - r.costs[None][1]
            route = max(1, cost + plan.detour)
            value = sum(r.case.items[s][1] for s in plan.tail) + (0 if fill else a.value)
            across = a.face[1] < r.origin[1] and r.top <= 7
            lateral = a.face[0] > r.origin[0] and r.gap <= 7
            distance = min((manhattan(q, a.face) for q in self.peers), default=15)
            extra[i] = [
                route / 100,
                value / 120,
                min(2, value / route),
                float(fill and not plan.tail),
                float(queue) * max(0, cost - 28) / 30,
                float(queue and bool(plan.tail)),
                min(1, distance / 15),
                float(across) * a.home / 40,
                float(lateral) * a.home / 40,
                float(queue and r.tick > 0 and a.home >= 24),
                min(1, r.tick / 25) * float(a.home > r.home[r.position]),
                float(not queue and cost <= 10),
            ]
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        if not r.case.incoming:
            return super().adjust_bids(r, actions, est, x, bids, distance)
        score = EscapeDispatch.adjust_bids(self, r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            plan = r.plans[a.slot]
            if r.mode == "queue" and a.slot in r.case.incoming:
                score[i] += self.cfg["credit12"] - self.cfg["weight12"] * max(0, cost - 28)
                if plan.tail:
                    score[i] += 8 + max(0, 12 - plan.detour) * 0.25
                if a.home >= 15 and a.fire <= 4:
                    score[i] -= 6
            elif r.mode != "queue":
                score[i] -= 0.10 * max(0, cost - 8)
                if plan.tail:
                    score[i] += 7
        return score

    def reward_state(self, r):
        energy = r.busy + r.turn_cost + len(r.boosts)
        return (
            36 * r.delivered
            + 72 * r.filled
            + 80 * r.extra_units
            + 20 * r.relay_units
            - 31 * energy
            - 500 * r.empty_count
            - 18000 * (r.mode in ("burn", "empty", "off"))
        )
