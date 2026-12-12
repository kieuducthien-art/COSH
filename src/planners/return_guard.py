"""Check a proposed pick against a snapshot of the outbound and return corridors."""
from dataclasses import dataclass

from src.core.heuristics import manhattan
from .utility_search import astar_path


@dataclass(frozen=True)
class Assessment:
    reason: str
    margin: float | None
    bottleneck: tuple | None
    expanded: int


def assess(grid, start, face, exit_cell, burned, lift, remaining, speed, reserve):
    """Estimate the smallest time margin on one route. Never read future fire frames."""
    out, nodes = astar_path(grid, start, face, burned)
    if not out:
        return Assessment("approach", None, face, nodes)
    back, count = astar_path(grid, face, exit_cell, burned)
    nodes += count
    if not back:
        return Assessment("cut", None, face, nodes)
    path = out + [face] * lift + back[1:]
    margin = remaining - (len(path) - 1) - reserve
    reason, critical = "deadline", exit_cell
    # A burning cell is checked before the vehicle can leave it on the next tick.
    if speed > 0 and burned:
        for t, cell in enumerate(path[:-1], 1):
            if cell == exit_cell:
                continue
            distance = min(manhattan(cell, fire) for fire in burned)
            slack = distance / speed - t - reserve
            if slack < margin:
                margin, critical, reason = slack, cell, "spread"
    return Assessment(reason if margin <= 0 else "pass", round(margin, 3), critical, nodes)


def guarded_choice(env, ranked):
    """Keep the first feasible Q choice, or return with cargo if it is threatened."""
    best = ranked[0][0]
    if best.slot is None:
        return best
    params = env.case.cfg["return_guard"]
    speed = env.case.fire.probability * params["spread_multiplier"]
    home = next((a for a, _ in ranked if a.slot is None), None)
    selected = best
    first = None
    checks = nodes = 0
    for action, _ in ranked:
        report = assess(env.grid, env.position, action.face, env.exit, env.burned,
                        action.lift, env.limit-env.tick, speed, params["reserve_ticks"])
        checks += 1
        nodes += report.expanded
        first = first or report
        if report.reason == "pass":
            selected = action
            break
        if home is not None:
            selected = home
            break
    # An empty basket cannot elect Exit. If all candidates fail, retain the Q choice.
    env.guard_events.append(dict(tick=env.tick, target=best.slot, chosen=selected.slot,
                                 reason=first.reason, margin=first.margin, cell=first.bottleneck,
                                 changed=selected != best, checks=checks, nodes=nodes))
    return selected
