"""Development screen for 5AC.5. Run on previously published scenarios only."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import groups_p5ac as prior
from experiments.controls_p5ac import CONTROL, DEV, STRESS, HOLDOUT
from experiments.train_p5ac import run
from src.planners.rl_dqn.short_route import ShortDispatch, ShortVehicle

LABEL = "5AC.5 Double-DQN"
CHECK = prior.OUT / "p5ac_short_check.csv"
SUMMARY = prior.OUT / "p5ac_short_summary.csv"
EXTENDED = prior.OUT / "p5ac_short_extended.csv"
STAGES = {"development": (*DEV, *STRESS[:60]), "regression": (*STRESS[60:], *HOLDOUT)}
KEY = ["seed", "mixed"]
MEASURES = [
    "delivered",
    "fills",
    "empty_returns",
    "mana_used",
    "burned",
    "zero",
    "departures",
    "units",
    "paired",
    "total",
]
FAULTS = ["burned", "zero", "unfinished", "swaps", "conflicts", "midpoint_conflicts"]


def profile(mixed):
    cfg = prior.profile(mixed)
    if mixed:
        return dict(cfg, pace5=4.85)
    return dict(cfg, pace5=4.85, price3=0.78, team4=0.37, tail3=0.46, delay3=9)


def evaluate(case):
    cfg = profile(bool(case.incoming))
    nets = prior.models() if case.incoming else prior.frozen()
    data, _ = run(case, cfg, nets, dispatcher=ShortDispatch, vehicle=ShortVehicle)
    data["metrics"]["policy"] = LABEL
    return data


def intermediate_conflicts(case, data):
    """Interior boost cells must be free in both adjacent pedestrian frames."""
    robots = data["robots"]
    midpoints = set()
    conflicts = 0
    for t, i, mid, end in data["sprints"]:
        key = t, tuple(mid)
        occupied = [r["frames"][t][0] for j, r in enumerate(robots) if j != i]
        conflicts += int(
            key in midpoints
            or mid in occupied
            or mid in case.people[t - 1]
            or mid in case.people[t]
            or mid in case.frame(t)
        )
        midpoints.add(key)
    return conflicts


def trial(seed):
    case = prior.make_case(seed)
    records = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        data = evaluate(case)
        audited = prior.verify(case, data)
        moves = prior.review(data)[1]
        records.append(
            dict(
                data["metrics"],
                conflicts=audited["conflicts"],
                swaps=audited["swaps"],
                midpoint_conflicts=intermediate_conflicts(case, data),
                transfers=len(moves),
                fulfilled=sum(m["delivered"] > 0 for m in moves),
            )
        )
    return records


def matched(candidate):
    control = pd.read_csv(CONTROL)
    previous = pd.read_csv(prior.SAFETY)
    frame = pd.concat(
        [control, previous[previous.seed.isin(control.seed)], candidate], ignore_index=True
    )
    frame["name"] = frame.policy.str.split().str[0]
    if set(frame.name) != {"5O", "5S", "5AB", "5AC.4", "5AC.5"}:
        raise ValueError("Missing control")
    if frame.duplicated(KEY + ["name"]).any() or not frame.groupby(KEY).size().eq(5).all():
        raise ValueError("Incomplete pairing")
    if (
        set(frame.seed) != set().union(*STAGES.values())
        or set(frame.mixed) != {True, False}
        or len(frame) != 10 * len(set(frame.seed))
    ):
        raise ValueError("Scenario grid changed")
    if not frame.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all():
        raise ValueError("Fire timelines differ")
    return frame


def summarize(data):
    all_runs = matched(data)
    rows = []
    for stage, seeds in STAGES.items():
        frame = all_runs[all_runs.seed.isin(seeds)]
        for mode, group in (
            ("both", frame),
            ("pick", frame[~frame.mixed]),
            ("mixed", frame[frame.mixed]),
        ):
            for gap, part in [("all", group), *group.groupby("distance")]:
                for name, arm in part.groupby("name"):
                    rows.append(
                        dict(
                            stage=stage,
                            mode=mode,
                            gap=str(gap),
                            policy=name,
                            n=len(arm),
                            **arm[MEASURES].sum().to_dict(),
                        )
                    )
    return pd.DataFrame(rows).round(3)


def execute(seeds):
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, records in enumerate(pool.map(trial, seeds), 1):
            rows.extend(records)
            if i % 50 == 0:
                print(i, flush=True)
    return pd.DataFrame(rows)


def check_safety(check):
    issues = check[check[FAULTS].gt(0).any(axis=1)]
    if len(issues):
        print(issues[[*KEY, *FAULTS]])
        raise RuntimeError("Candidate failed safety audit")


def extended_seeds():
    seen = set().union(*STAGES.values())
    return [seed for seed in (*prior.KNOWN, *prior.FRESH) if seed not in seen]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--extended", action="store_true")
    if parser.parse_args().extended:
        check = execute(extended_seeds())
        check.to_csv(EXTENDED, index=False)
        print(check.groupby("mixed")[MEASURES].sum().to_string())
    else:
        check = execute([s for group in STAGES.values() for s in group])
        summary = summarize(check)
        check.to_csv(CHECK, index=False)
        summary.to_csv(SUMMARY, index=False)
        print(summary[(summary["mode"] == "both") & (summary.gap == "all")].to_string(index=False))
    check_safety(check)
