"""Replay every independent 5S shift. Verify movement and audit planned stops."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.run_p5s import HOLDOUT, ROOT, POLICY, KEY, CHECK, make_case, evaluate

AUDIT = ROOT / "results/p5s_audit.csv"


def trip_end(frames, t, dock=None):
    """A vehicle may return and receive a new order in the same recorded tick."""
    for k in range(t + 1, len(frames)):
        p, mode = frames[k][:2]
        if mode in ("queue", "drop", "charge", "plug_wait", "off", "empty", "burn"):
            return k
        if dock is not None and p == dock and frames[k - 1][0] != dock:
            return k
    return len(frames) - 1


def audit(case, data):
    robots = data["robots"]
    conflicts = swaps = 0
    for t, people in enumerate(case.people[: case.limit + 1]):
        positions = [r["frames"][t][0] for r in robots]
        for i, p in enumerate(positions):
            if p is None:
                continue
            conflicts += int(p in people or p in positions[:i])
            if t:
                old = robots[i]["frames"][t - 1][0]
                if old is None:
                    continue
                swaps += int(any(p == a and old == b for a, b in zip(case.people[t - 1], people)))
                swaps += int(
                    any(p == r["frames"][t - 1][0] and old == r["frames"][t][0] for r in robots[:i])
                )
    followed = complete = 0
    for t, i, first, tail in data["bundlesS"]:
        robot = robots[i]
        # End at the next arrival, never credit a pick on a later trip.
        end = trip_end(robot["frames"], t, data.get("dock"))
        done = [
            slot
            for when, kind, slot, _ in robot["events"]
            if t < when <= end and kind in ("pick", "fill")
        ]
        if robot["frames"][end][1] == "drop":
            plan = [first, *tail]
            followed += int(done[:2] == plan[:2])
            complete += int(done[: len(plan)] == plan)
    return {
        **data["metrics"],
        "conflicts": conflicts,
        "swaps": swaps,
        "planned": len(data["bundlesS"]),
        "followed": followed,
        "completed": complete,
    }


def both(seed):
    case = make_case(seed)
    mixed = audit(case, evaluate(case))
    case.incoming = {}
    return mixed, audit(case, evaluate(case))


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        d = pd.DataFrame([row for group in pool.map(both, HOLDOUT) for row in group])
    columns = ["conflicts", "swaps", "planned", "followed", "completed"]
    print(d.groupby("mixed")[columns + ["burned", "zero"]].sum().to_string())
    print(d[d.burned + d.zero > 0][KEY])
    assert not d[["conflicts", "swaps"]].to_numpy().any()
    if CHECK.exists():
        results = pd.read_csv(CHECK)
        ref = results[results.policy == POLICY].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(
            d.set_index(KEY).sort_index()[ref.columns], ref, check_dtype=False
        )
    d[KEY + columns].to_csv(AUDIT, index=False)
