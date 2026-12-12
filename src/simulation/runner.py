"""Layer 5. A shared episode loop for scoring, traces and reproducible comparisons."""
from time import perf_counter

from src.planners.return_guard import guarded_choice
from src.planners.trip import GUARDED, PLANNERS
from .env_warehouse_fire import FireTrip


def evaluate(case, policy, model, trip_class=FireTrip):
    env = trip_class(case)
    env.guard_events = []
    strategy = PLANNERS[policy]
    started = perf_counter()
    while actions := env.actions():
        ranked = strategy.rank(env, actions, model)
        action = guarded_choice(env, ranked) if policy == GUARDED else ranked[0][0]
        env.execute(action, policy)
    return env, (perf_counter() - started) * 1000


def paired_runs(case, models):
    """All controllers see the same external events, each with a fresh vehicle and inventory."""
    case.frame(case.limit)
    for policy, model in models.items():
        trip, ms = evaluate(case, policy, model)
        yield dict(map=f"{trip.grid.cols}×{trip.grid.rows}×3", seed=case.seed, policy=policy,
                   status=trip.status, delivered=trip.delivered, ticks=trip.tick,
                   net=round(trip.score, 4), replans=trip.replans, expanded=trip.expanded,
                   guard_nodes=sum(e["nodes"] for e in trip.guard_events),
                   checks=sum(e["checks"] for e in trip.guard_events),
                   changes=sum(e["changed"] for e in trip.guard_events), ms=round(ms, 3))
