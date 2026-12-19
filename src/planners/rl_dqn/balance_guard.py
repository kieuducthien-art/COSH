"""Separate the rejected single-step escape heuristic from the shared admission filter."""

from src.planners.rl_dqn.balance import BundlePick, BundleMixed
from src.core.heuristics import manhattan
from src.planners.rl_dqn.flow import straight


class BlastGuard:
    """Treat a pending shelf burst as a blocked approach, including the second substep."""

    def margin(self, face, lift):
        self.refresh()
        if self.rack_gap <= 4:
            path = straight(self.grid, self.position, face, self.heading)[2]
            if not self.danger.isdisjoint(path):
                return -1000
            if self.rack_gap <= 3 and self.mode != "queue" and self.goal is None:
                if any(manhattan(p, face) <= 4 for p in self.case.goods):
                    return -1000
        return super().margin(face, lift)

    def extra_step(self, mid, mode, blocked):
        return super().extra_step(mid, mode, blocked | self.danger)


class GreedyReturn:
    """Reproduce the pilot for comparison only. Can oscillate at a closed edge."""

    def propose(self, policy, forbidden):
        self.refresh()
        if self.rack_gap <= 4 and self.danger and self.goal and not self.goal.slot:
            p = self.position
            if (
                p != self.exit
                and self.rack_gap <= 3
                and any(manhattan(p, s) <= 6 for s in self.case.goods)
            ):
                options = []
                for q in self.grid.get_neighbors(p):
                    if (
                        q in forbidden
                        or q in self.neighbors
                        or q in self.danger
                        or q in self.burned
                    ):
                        continue
                    gap = min(manhattan(q, s) for s in self.case.goods)
                    fire = self.distance_to_fire(q)
                    options.append((self.home[q] + 2 * max(0, 4 - gap) + 4 * max(0, 4 - fire), q))
                if options:
                    self.path = None
                    return min(options)[1], "home"
        return super().propose(policy, forbidden)


class PilotPick(GreedyReturn, BlastGuard, BundlePick):
    pass


class PilotMixed(GreedyReturn, BlastGuard, BundleMixed):
    pass
