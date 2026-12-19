"""Audit trained tour bids against identical rules with pre-training weights."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd
from experiments import train_tour_value_p5ac as fit
from experiments import publish_rolling_p5ac as reference

base = fit.base
path = fit.path
LABEL = fit.LABEL
PILOT = tuple(fit.trial.DEVELOPMENT)
REVIEW = tuple(fit.trial.REVIEW)
DEV = (*PILOT, *REVIEW)
COLD = "5AC.24-before"
evaluate = fit.evaluate


def check_split():
    cfg = fit.settings()
    sets = [set(fit.trial.KNOWN)]
    for key, length in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        sets.append(set(range(cfg[key], cfg[key] + cfg[length])))
    if len(set.union(*sets)) != sum(map(len, sets)):
        raise ValueError("Training overlaps a previous warehouse or a validation warehouse")
    if not set(DEV) <= sets[0] or len(set(DEV)) != len(DEV):
        raise ValueError("Development is limited to unique known warehouses")


@lru_cache
def before():
    return fit.initial()


def audit(seed, cold=True):
    c = base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        for trained in (True, False) if cold else (True,):
            d = fit.rollout(c, fit.models() if trained else before())[0]
            row, _ = base.audit(c, d)
            if not trained:
                row["policy"] = COLD
            rows.append(row)
    return rows


def run(seed):
    return audit(seed, seed in PILOT)


def replay():
    check_split()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, DEV), 1):
            rows.extend(batch)
            if i % 240 == 0 or i == len(DEV):
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby(["policy", "mixed"])[
                        [
                            "delivered",
                            "fills",
                            "empty_returns",
                            "mana_used",
                            "burned",
                            "zero",
                            "conflicts",
                            "transfers",
                            "fulfilled",
                        ]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                print(
                    d.loc[d.burned.gt(0), ["seed", "policy", "mixed"]].to_dict("records"),
                    flush=True,
                )
                d.to_csv(path("dev"), index=False)
    return d


def comparison():
    check_split()
    refs = reference.paired()
    refs = refs[refs.name.isin(["5O", "5S", "5AB", "5AC.22", "reserve"])].copy()
    refs.loc[refs.name == "reserve", "name"] = "5AC.23"
    rows = pd.read_csv(path("dev"))
    out = []
    for tag, seeds in [("pilot", PILOT), ("review", REVIEW), ("dev", DEV)]:
        part = refs[refs.seed.isin(seeds)]
        data = [part]
        for name in [LABEL, COLD] if tag == "pilot" else [LABEL]:
            matched = rows[rows.seed.isin(seeds) & (rows.policy == name)]
            keys = ["seed", "mixed", "distance", "blasts", "chain"]
            joined = matched.merge(
                part[part.name == "5AB"][keys],
                on=keys,
                how="outer",
                indicator=True,
                validate="one_to_one",
            )
            if not joined._merge.eq("both").all() or len(matched) != 2 * len(seeds):
                raise ValueError("Incomplete or unmatched episodes")
            if matched[list(reference.FIELDS)].isna().any().any():
                raise ValueError("Incomplete audit")
            data.append(matched.assign(name=name.split()[0]))
        out.append(reference.summarize(pd.concat(data, ignore_index=True)).assign(cohort=tag))
    result = pd.concat(out, ignore_index=True)
    result.to_csv(path("comparison"), index=False)
    return result


if __name__ == "__main__":
    replay()
    comparison()
