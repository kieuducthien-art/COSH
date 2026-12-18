"""5AB. Price the handoff against keeping the task and the receiver's best alternative."""

import numpy as np
from src.planners.rl_dqn.handoff import HandoffDispatch, HandoffVehicle
from src.planners.rl_dqn.delivery import path_to

POLICY = "5AB Double-DQN"
FIELDS = ("gain", "extra_mana", "energy", "risk", "retained", "alternative", "net", "eligible")


def marginal_cost(job, direct, continuation, detour):
    # Both path estimates already include turns. Never charge the turns a second time.
    return max(0, job[1] - direct[1]) + continuation * max(0, detour)


def price(gain, mana, energy_price, risk, retained, alternative, floor):
    energy = energy_price * mana
    net = gain - energy - risk - retained - alternative
    return [gain, mana, energy, risk, retained, alternative, net, int(net > floor)]


class ExitGuardVehicle(HandoffVehicle):
    """Check the time to cross the fire row on the narrow side of the dock."""

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if self.mode == "queue" and self.burned and self.gap <= 6 and face[0] > self.origin[0]:
            work = len(path_to(self.grid, self.position, face)) + lift
            cross = work + max(0, self.home[face] - self.origin[0])
            # Apply the 5X narrow-gap bound even when using the witness route.
            if cross > 3.6 * self.gap:
                return -1000
        return slack


class NetDispatch(HandoffDispatch):
    def __init__(self, *args):
        super().__init__(*args)
        self.quotes = {}
        self.keep_value = {}
        self.rejected = []

    def reward_state(self, r):
        # Pay for actual cargo only once. The realized costs apply also to failed relays.
        return (
            30 * r.delivered
            + 52 * r.filled
            + 58 * r.extra_units
            - 4.2 * (r.busy + r.turn_cost)
            - 3 * r.waits
            - 465 * r.empty_count
            - 10000 * (r.mode in ("burn", "off", "empty"))
        )

    def retained(self, r, slot):
        owner, since, reason = self.board[slot]
        donor = self.fleet[owner]
        if reason == "released" or slot not in donor.intended or donor in self.retiring:
            return 0
        # The original bid becomes less informative as the reservation grows stale.
        decay = 1 - (r.tick - since) / (1 + self.cfg["ttl_aa"])
        return decay * self.keep_value.get((owner, slot), 0)

    def step(self, case, t, fleet, live, entering):
        super().step(case, t, fleet, live, entering)
        for r in fleet:
            if not r.goal or (t, r.goal.slot) not in r.projections:
                continue
            row = r.projections[t, r.goal.slot]
            for s, p in zip(r.plans[r.goal.slot].tail, (row[5], row[3])):
                self.keep_value[r.number, s] = p * case.items[s][1]

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        cfg = self.cfg
        new = np.zeros((len(actions), 8))
        alternative = 0
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            p, p2, gain = x[i, 148], x[i, 164], x[i, 165] * 100
            mana = marginal_cost(r.costs[a.slot], r.costs[None], p2, r.plans[a.slot].detour)
            empty = not (r.productive or r.value)
            risk = cfg["risk_ab"] * (1 - p) * (1 + 2 * empty) + 0.5 * r.delays[a.slot]
            relay = x[i, 168]
            retained = self.retained(r, a.slot) if relay else 0
            new[i] = price(gain, mana, cfg["cost_ab"], risk, retained, 0, cfg["floor_ab"])
            if not relay:
                alternative = max(alternative, new[i, 6])
        for i, a in enumerate(actions):
            if not x[i, 168]:
                continue
            gain, mana, _, risk, retained = new[i, :5]
            quote = price(gain, mana, cfg["cost_ab"], risk, retained, alternative, cfg["floor_ab"])
            new[i] = quote
            self.quotes[r.tick, r.number, a.slot] = [float(v) for v in quote]
        return np.column_stack((x, new / [100, 50, 20, 20, 50, 100, 100, 1]))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x[:, :172], bids, distance)
        if not self.cfg.get("disable_net"):
            bids += self.cfg["weight_ab"] * x[:, 168] * x[:, 178] * 100
        return bids

    def offers_for(self, r, actions, live, distance):
        x, q, bids = super().offers_for(r, actions, live, distance)
        if self.cfg.get("disable_net"):
            return x, q, bids
        # Remove inadmissible bids before epsilon exploration and Bellman updates.
        keep = (x[:, 168] == 0) | (x[:, 179] == 1)
        for i in np.flatnonzero(~keep):
            s = actions[i].slot
            self.rejected.append(
                [r.tick, self.board[s][0], r.number, s, *self.quotes[r.tick, r.number, s]]
            )
        if keep.all():
            return x, q, bids
        actions[:] = [a for a, ok in zip(actions, keep) if ok]
        if not actions:
            actions.append(r.return_action())
            return super().offers_for(r, actions, live, distance)
        return x[keep], q[keep], bids[keep]
