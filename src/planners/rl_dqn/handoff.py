"""5AA. Credit usable prefixes and re-auction only uncollected picks."""

from math import sqrt
import numpy as np
from src.planners.rl_dqn.chain import ChainDispatch
from src.planners.rl_dqn.probability import ProbabilityVehicle

POLICY = "5AA Double-DQN"


def prefix_value(first, whole, values):
    """Use equal conditional factors for the two optional legs if both are present."""
    if len(values) == 3:
        second = sqrt(first * whole)
        return second, first * values[0] + second * values[1] + whole * values[2]
    if len(values) == 2:
        return whole, first * values[0] + whole * values[1]
    return first, first * values[0]


class HandoffVehicle(ProbabilityVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.recovered = set()
        self.extra_units = 0
        self.relay_units = 0
        self.picked = []
        self.put = False

    def commit(self, dest, mode):
        n = len(self.events)
        super().commit(dest, mode)
        for _, kind, slot, _ in self.events[n:]:
            if kind == "pick":
                self.picked.append(slot)
            elif kind == "fill":
                self.put = True
            elif kind == "drop":
                self.extra_units += max(0, len(self.picked) - int(not self.put))
                self.relay_units += sum(s in self.recovered for s in self.picked)
                self.picked.clear()
        if self.mode in ("queue", "drop"):
            self.put = False
            self.recovered.clear()


class HandoffDispatch(ChainDispatch):
    def __init__(self, *args):
        super().__init__(*args)
        self.board = {}
        self.transfers = []
        self.last_jobs = {}
        self.bids_aa = {}

    def step(self, case, t, fleet, live, entering):
        if self.cfg.get("disable_handoff"):
            self.fleet = fleet
            return super().step(case, t, fleet, live, entering)
        # Soft reservations never override the allocator's set of active goals.
        for slot, (owner, at, reason) in list(self.board.items()):
            if t - at > self.cfg["ttl_aa"] or not fleet[0].run.memory[slot].qty:
                del self.board[slot]
        for r in fleet:
            old = self.last_jobs.get(r.number)
            current = r.goal.slot if r.goal else None
            if old and current != old and r.run.memory[old].qty:
                self.board[old] = (r.number, t, "released")
        self.fleet = fleet
        super().step(case, t, fleet, live, entering)
        self.release_recalled(t)
        active = {r.goal.slot: r for r in fleet if r.goal and r.goal.slot}
        for slot, r in active.items():
            previous = self.board.pop(slot, None)
            if previous and previous[0] != r.number and (t, r.number, slot) in self.bids_aa:
                owner, since, reason = previous
                donor = fleet[owner]
                donor.intended = tuple(s for s in donor.intended if s != slot)
                donor.planned = tuple(s for s in donor.planned if s != slot)
                r.recovered.add(slot)
                self.transfers.append([t, owner, r.number, slot, since, reason])
        for r in fleet:
            goal = r.goal.slot if r.goal else None
            self.last_jobs[r.number] = goal if goal in case.items else None
            if goal and (t, r.number, goal) in self.bids_aa:
                for s in r.intended:
                    if s not in active and r.run.memory[s].qty:
                        self.board.setdefault(s, (r.number, t, "tail"))

    def release_recalled(self, t):
        # Fire and energy guards can cancel jobs inside the parent step.
        for r in self.fleet:
            old = self.last_jobs.get(r.number)
            if old and not (r.goal and r.goal.slot == old) and r.run.memory[old].qty:
                self.board.setdefault(old, (r.number, t, "released"))

    def offers_for(self, r, actions, live, distance):
        self.release_recalled(r.tick)
        return super().offers_for(r, actions, live, distance)

    def reward_state(self, r):
        return (
            29 * r.delivered
            + 41 * r.filled
            + 65 * r.extra_units
            + 45 * r.relay_units
            - 3.1 * (r.busy + r.turn_cost)
            - 3 * r.waits
            - 385 * r.empty_count
            - 9500 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        rows = np.zeros((len(actions), 8))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            values = [a.value] + [r.case.items[s][1] for s in r.plans[a.slot].tail]
            p, whole = x[i, 148], x[i, 156]
            second, expected = prefix_value(p, whole, values)
            additional = max(0, r.costs[a.slot][1] - r.home[r.position])
            offer = self.board.get(a.slot)
            relay = bool(offer and offer[0] != r.number)
            age = r.tick - offer[1] if relay else 0
            yield_rate = expected / (9 + additional + whole * r.plans[a.slot].detour)
            rows[i] = [
                second,
                expected / 100,
                max(0, expected / 100 - x[i, 159] / 2),
                yield_rate,
                int(relay),
                age / 30,
                p * int(relay) / (1 + additional / 12),
                int(r.working and not r.productive and not r.value) * p,
            ]
            self.bids_aa[r.tick, r.number, a.slot] = bool(relay)
            r.projections[r.tick, a.slot].extend(
                [round(float(second), 6), round(float(expected), 3)]
            )
        return np.column_stack((x, rows))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x[:, :164], bids, distance)
        cfg = self.cfg
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            p2, expected, increment, rate, relay, age, recovery, empty = x[i, 164:]
            bids[i] += cfg["prefix_aa"] * (expected + 3 * increment) + cfg["rate_aa"] * rate
            bids[i] += cfg["relay_aa"] * (recovery + 0.15 * age) + cfg["empty_aa"] * empty
            if a.slot in r.case.incoming:
                bids[i] += cfg["paired_aa"] * p2 * bool(r.plans[a.slot].tail)
            elif r.mode == "queue":
                bids[i] -= cfg["launch_aa"] * (1 - x[i, 148]) * r.costs[a.slot][1]
        return bids
