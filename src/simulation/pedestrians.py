"""Five registered pedestrians. Only expose the current frame and next-step intent to the planner."""

from random import Random
from src.core.heuristics import manhattan

RADIUS = 3
# Disjoint full-width cross aisles. Keep the dock and its only access free.
LANES = ((0, 97, 107), (1, 107, 116), (7, 108, 117), (9, 96, 106), (15, 107, 117))


def add_pedestrians(case):
    """Build exogenous, fire-free tracks once for both arms of the experiment.

    Each lane has a western escape route. Compute the last safe departure
    at each column for the *scenario generator*, before running either policy.
    Do not expose these deadlines or future fire frames to the robots.
    """
    rng = Random(501900 + case.seed)
    grid = case.layout.floor.grid
    assert grid.cols == 120
    deadlines = {y: [case.limit + grid.cols + 10] * grid.cols for y, _, _ in LANES}
    previous = frozenset()
    for t in range(case.limit + 1):
        fire = case.frame(t)
        for y, x in fire - previous:
            if y in deadlines:
                deadlines[y][x] = t - 2
        previous = fire
    tracks = []
    for i, (y, lo, hi) in enumerate(LANES):
        last = deadlines[y]
        for x in range(1, grid.cols):
            last[x] = min(last[x], last[x - 1] - 1)
        x = rng.randint(lo, hi)
        while x > 0 and last[x] < 0:
            x -= 1
        direction = rng.choice([-1, 1])
        track = []
        for t in range(case.limit + 1):
            if t:
                limit = min(hi, x + 1)
                while limit >= 0 and last[limit] < t:
                    limit -= 1
                if limit < 0:
                    raise ValueError("No clear cross aisle")
                if x > limit:
                    x -= 1
                    direction = -1
                elif (t + i) % 2 == 0:
                    if x >= limit:
                        direction = -1
                    elif x <= max(24, min(lo, limit - 9)):
                        direction = 1
                    x = max(0, min(limit, x + direction))
            assert grid.is_walkable((y, x)) and (y, x) not in case.frame(t)
            track.append((y, x))
        tracks.append(track)
    case.people = list(zip(*tracks))
    return case


def pedestrians(case, t):
    return case.people[t] if hasattr(case, "people") else (case.human(t),)


def nearby(position, people):
    return tuple(i for i, p in enumerate(people) if manhattan(position, p) <= RADIUS)
