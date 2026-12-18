"""Replay pickup-only cases. Mixed dispatch is unchanged and has its own audited ledger."""

from concurrent.futures import ProcessPoolExecutor
from src.core.heuristics import manhattan
import pandas as pd
from experiments import escape_p5ac as prior, external_escape_p5ac as external
from src.planners.rl_dqn.slack import SlackVehicle, SlackDispatch

LABEL = "5AC.11 Double-DQN"
OUT = prior.prior.OUT
MATCHED = (*external.SEEDS, *prior.MATCHED)
ALL = (*MATCHED, *prior.GUARDS)
CHECK = OUT / "p5ac_slack_pick.csv"
EVENTS = OUT / "p5ac_slack_pick_events.csv"


def profile():
    return dict(
        prior.profile(False),
        price3=1.065,
        pad11=2,
        tail3=0.64,
        fast8=44,
        rate11=5.85,
        bonus11=5,
        disc11=0.26,
    )


def use_prior(case):
    """Keep the established guard where a nearby blast can close a constrained edge."""
    if case.incoming:
        return True
    (origin,) = case.frame(0)
    east = case.layout.floor.exit[1] - origin[1]
    distance = min(manhattan(p, origin) for p in case.goods)
    return distance <= 6 and (east <= 6 or any(y <= 4 for y, x in case.goods))


def evaluate(case, *, initial=False):
    if case.incoming or (not initial and use_prior(case)):
        data = prior.evaluate(case)
    else:
        data, _ = prior.training.run(
            case, profile(), prior.training.models(), vehicle=SlackVehicle, dispatcher=SlackDispatch
        )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed, *, initial=False):
    c = prior.training.make_case(seed, False)
    row, moves = prior.prior.base.audit(c, evaluate(c, initial=initial))
    if not initial:
        row["fallback"] = use_prior(c)
    return row, moves


REVIEW = OUT / "p5ac_slack_review.csv"
REVIEW_EVENTS = OUT / "p5ac_slack_review_events.csv"


def generate(initial=False):
    from functools import partial
    from experiments.external_slack_p5ac import SEEDS

    seeds = ALL if initial else (*ALL, *SEEDS)
    rows, events = [], []
    with ProcessPoolExecutor(10) as pool:
        for i, (row, moves) in enumerate(pool.map(partial(trial, initial=initial), seeds), 1):
            rows.append(row)
            events.extend(moves)
            if i % 400 == 0 or i == len(seeds):
                print(i, [r["seed"] for r in rows if any(r[k] for k in prior.FAULTS)], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(CHECK if initial else REVIEW, index=False)
    pd.DataFrame(events).to_csv(EVENTS if initial else REVIEW_EVENTS, index=False)
    print(df[df.seed.isin(MATCHED)][prior.MEASURES].sum())
    if not initial:
        prior.prior.previous.check_safety(df)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--initial", action="store_true")
    generate(parser.parse_args().initial)
