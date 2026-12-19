"""Price a pickup by the time left at the crossing and the work it saves another robot."""

import numpy as np
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.passage_recovery import RecoveryDock, RecoveryEast


def crossing_time(origin, exit_cell, face, finish):
    y, x = origin
    east = exit_cell[1] - x
    north = finish - travel_ticks(max(0, east - 2)) if face[1] < x else 0
    south = finish - travel_ticks(max(0, y - 2)) if face[0] > y else 0
    return north, south


class Clearance:
    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 8))
        queue = r.mode == "queue"
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            finish = r.tick + travel_ticks(a.steps) + a.lift + travel_ticks(a.home)
            north, south = crossing_time(r.origin, r.exit, a.face, finish)
            cost = r.costs[a.slot][1] - r.costs[None][1]
            chain = r.plans[a.slot]
            tail = sum(r.case.items[s][1] for s in chain.tail)
            saving = base[i, 253] * 40 if base[i, 252] else 0.0
            extra[i] = [
                north / (4 * r.origin[0]),
                south / (4 * (r.exit[1] - r.origin[1])),
                (finish - r.tick) / max(4, 4 * r.rack_gap),
                (a.value + tail * 0.8) / (20 + cost + max(0, chain.detour)),
                float(fill) * (tail - chain.detour) / 60,
                (1 - base[i, 260]) * (a.value - 0.65 * cost) / 40,
                float(not queue) * (a.value - cost - saving) / 45,
                float(queue) * max(0, 20 - a.home) / 20,
            ]
        return np.column_stack((base, np.clip(extra, -2, 2)))

    def reward_state(self, r):
        return (
            60 * r.delivered
            + 116 * r.filled
            + 105 * r.extra_units
            + 96 * r.relay_units
            - 46 * (r.busy + r.turn_cost + len(r.boosts))
            - 1300 * r.empty_count
            - 32000 * (r.mode in ("burn", "empty", "off"))
        )


class ClearanceDock(Clearance, RecoveryDock):
    pass


class ClearanceEast(Clearance, RecoveryEast):
    pass
