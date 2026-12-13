"""Clear an outbound vehicle that was forced back into the single dock."""
from src.planners.rl_dqn.joint import Joint
from src.planners.trip import HYBRID, PLANNERS


class ProtectedJoint(Joint):
    """Inference-only interlock, independent of the learned capacity and charge scores."""
    def __init__(self, models, config, station):
        super().__init__(models, config, station)
        self.clearances = []

    def step(self, case, t, fleet, live, entering):
        super().step(case, t, fleet, live, entering)
        if t >= case.limit:
            return
        for r in live:
            if r.position != r.exit or r.mode != "yield" or not r.goal or not r.goal.slot:
                continue
            if any(p is not r and p.goal and not p.goal.slot and p.home[p.position] <= 3 for p in live):
                # Complete a real home step before requeuing. Do not remove a vehicle mid-aisle.
                r.assign(r.return_action(), PLANNERS[HYBRID])
                self.clearances.append([t, r.number])
