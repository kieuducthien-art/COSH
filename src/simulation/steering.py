"""Heading and actual steering work for the large-warehouse trial."""

from src.core.graph import DIRECTIONS
from src.planners.rl_dqn.relay import RelayVehicle


def change(old, new):
    if old is None:
        return 0
    delta = abs(old - new)
    return min(delta, 4 - delta)


def direction(start, end):
    return DIRECTIONS.index((end[0] - start[0], end[1] - start[1]))


class MeteredVehicle(RelayVehicle):
    """Charge the executed move, including yields. Preserve heading across idle periods."""

    def __init__(self, *args):
        super().__init__(*args)
        self.heading = None
        self.turns = []
        self.turn_cost = 0.0

    def commit(self, dest, mode):
        if dest != self.position:
            new = direction(self.position, dest)
            quarters = change(self.heading, new)
            if quarters:
                debit = min(self.mana, quarters * 0.5)
                self.turn_cost += debit
                self.mana -= debit
                self.turns.append([self.tick, quarters, debit])
            self.heading = new
        super().commit(dest, mode)
