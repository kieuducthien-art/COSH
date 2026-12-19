"""Check a bundle again before leaving the dock idle. Never unblock an unsafe job."""

import numpy as np
from src.planners.rl_dqn.flow import straight

from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.departure import launch_features, load_model, predict_empty
from src.planners.rl_dqn.peer_cost import EastPeerDispatch, PeerDispatch


def second_bid(wait, *, margin, fire, risk, first, tail, energy):
    if not tail or margin < 3 or fire < 5 or risk >= 0.27:
        return None
    value = first + 0.83 * tail
    if value < 0.55 * energy:
        return None
    return wait + 1 + 0.1 * value * (1 - risk)


class Launch:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode != "queue" or r.tick > 4 or r.neighbors or r.number != 0 or r.case.incoming:
            return scores
        wait = max((scores[i] for i, a in enumerate(actions) if not a.slot), default=float("-inf"))
        if max(scores) > wait:
            return scores
        y, x = r.origin
        if r.exit[1] - x <= 8 and y <= 6:
            return scores
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            chain = r.plans[a.slot]
            if not chain.tail:
                continue
            offer = second_bid(
                wait,
                margin=r.margins[a.slot],
                fire=a.fire,
                risk=predict_empty(load_model(), launch_features(r, a)),
                first=a.value,
                tail=sum(r.case.items[p][1] for p in chain.tail),
                energy=r.costs[a.slot][1] + max(0, chain.detour),
            )
            if offer is not None:
                scores[i] = max(scores[i], offer)
        return scores


class LaunchDock(Launch, PeerDispatch):
    pass


class LaunchEast(Launch, EastPeerDispatch):
    pass


class Service:
    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 8))
        queue = r.mode == "queue"
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            chain = r.plans[a.slot]
            energy = r.costs[a.slot][1] - r.costs[None][1]
            fill = a.slot in r.case.incoming
            risk = predict_empty(load_model(), launch_features(r, a)) if queue else 0.0
            tail = sum(r.case.items[s][1] for s in chain.tail)
            gain = a.value + 0.83 * tail
            cost = energy + max(0, chain.detour)
            service = travel_ticks(a.steps) + a.lift
            danger = max(0, service - 3 * (a.fire - 2))
            extra[i] = [
                risk,
                risk * energy / 40,
                float(fill) * (1 - risk),
                max(-1, min(1, ((1 - risk) * gain - cost) / 60)),
                float(not queue) * danger / 15,
                float(fill) * tail / (2 * cost + 10),
                float(not queue) * a.value / (15 + energy),
                float(chain.tail != ()) * base[i, 168] * base[i, 178],
            ]
        return np.column_stack([base, extra])

    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        queue = r.mode == "queue"
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            risk = x[i, 260]
            if queue and a.slot in r.case.incoming:
                if risk >= 0.44:
                    z[i] = min(z[i], -120.0)
                elif risk <= 0.14 and r.tick <= 6 and r.margins[a.slot] >= 5 and a.home <= 14:
                    z[i] = max(z[i], 5.0)
            elif not queue:
                charge = r.costs[a.slot][1] - r.costs[None][1]
                if charge >= 11 and x[i, 264] > 0:
                    z[i] -= min(22, charge) * min(1, 2 * x[i, 264])
                if charge <= 8 and r.margins[a.slot] >= 4 and a.fire >= 4:
                    z[i] += min(12, 0.45 * a.value)
        return z

    def reward_state(self, r):
        return (
            54 * r.delivered
            + 96 * r.filled
            + 75 * r.extra_units
            + 65 * r.relay_units
            - 52 * (r.busy + r.turn_cost + len(r.boosts))
            - 960 * r.empty_count
            - 28000 * (r.mode in ("burn", "empty", "off"))
        )


class ServiceDock(Service, LaunchDock):
    pass


class ServiceEast(Service, LaunchEast):
    pass


def exposed_crossing(origin, face, home):
    """A pickup or putaway behind the northern crossing, including an alternate rack face."""
    y, x = origin
    return y <= 7 and face[0] <= y and face[1] < x and home >= 19


def late_crossing(origin, dock, tick, walk, lift, home):
    # Allow three ticks to yield in the two pedestrian lanes. Force an early return
    # if missed boosts put an existing trip behind the same deadline.
    y, x = origin
    clear = (
        tick
        + travel_ticks(walk)
        + lift
        + travel_ticks(home)
        - travel_ticks(max(0, dock[1] - x - 2))
    )
    return clear + 3 > 3.9 * y


class NorthReserve:
    top_only = False

    def margin(self, face, lift):
        old = super().margin(face, lift)
        if self.top_only and face[0] > 3:
            return old
        if old < 2 or not exposed_crossing(self.origin, face, self.home[face]):
            return old
        path = straight(self.grid, self.position, face, self.heading)[2]
        if late_crossing(self.origin, self.exit, self.tick, len(path), lift, self.home[face]):
            return -1000
        return old
