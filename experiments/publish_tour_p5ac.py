"""Publish development, safety regression and matched test data for 5AC.17."""

import json

import pandas as pd

from experiments import dispatch_ceiling_p5ac as bound
from experiments import publish_east_return_p5ac as previous
from experiments import select_tour_p5ac as gate
from experiments import tour_p5ac as trial
from experiments.publish_crossing_p5ac import build, paired
from experiments.publish_slack_p5ac import checked
from experiments.replay_cadence_p5ac import export
from experiments.short_p5ac import KEY

DOC = previous.DOC
ORDER = ["5O", "5S", "5AB", "5AC.16", "5AC.17"]


def file(tag):
    return trial.OUT / f"p5ac_tour_{tag}.csv"


def load(tag):
    return pd.read_csv(file(tag), low_memory=False)


def cohorts():
    groups = [
        set(a)
        for a in (
            load("training").seed,
            load("validation").seed,
            trial.KNOWN,
            trial.FRESH,
            gate.TEST,
        )
    ]
    if sum(map(len, groups)) != len(set.union(*groups)):
        raise ValueError("Overlapping warehouses")
    past = previous.cohorts()
    refs = pd.concat([past["release"], past["fresh"]], ignore_index=True)
    refs = refs[refs.name.isin(ORDER[:-1])]
    tables = {}
    for tag, seeds in trial.GROUPS.items():
        data = load(tag)
        checked(data[data.policy == trial.LABEL], file(tag + "_events"))
        if tag != "fresh":
            data = pd.concat([refs[refs.seed.isin(seeds)], data], ignore_index=True)
        tables[tag] = previous.compare(data, seeds, order=ORDER, label=trial.LABEL)
    tables["known"] = pd.concat([tables["after"], tables["regression"]], ignore_index=True)
    tables["raw"] = tables.pop("fresh")
    return tables


def select_rows(data, choices):
    use = data.seed.map(choices)
    if use.isna().any():
        raise ValueError("Missing routing decision")
    selected = data[((data.name == "5AC.17") & use) | ((data.name == "5AC.16") & ~use)].copy()
    if selected.duplicated(KEY).any() or len(selected) != 2 * data.seed.nunique():
        raise ValueError("Unpaired shift routing")
    selected["name"] = "5AC.17"
    selected["policy"] = trial.LABEL
    selected["tour"] = selected.seed.map(choices)
    return selected


def apply_selector(tables):
    # Reuse a branch only if the geometry selects that exact simulation.
    from concurrent.futures import ProcessPoolExecutor

    seeds = (*gate.RECHECK, *gate.TEST)
    with ProcessPoolExecutor(8) as pool:
        choices = dict(zip(seeds, pool.map(gate.decision, seeds, chunksize=8)))
    if not file("control_events").exists():
        raw_events()
    control = load("fresh")
    checked(control[control.policy == trial.previous.LABEL], file("control_events"))
    pd.DataFrame(list(choices.items()), columns=["seed", "tour"]).to_csv(
        file("selection"), index=False
    )
    d = pd.concat([tables["known"], tables["raw"]], ignore_index=True)
    selected = select_rows(d, choices)
    selected["guard"] = False
    guard = load("guard")
    if (
        guard.mixed.any()
        or guard.seed.duplicated().any()
        or not guard.guard.all()
        or guard.tour.any()
    ):
        raise ValueError("Invalid guard assignments")

    def keep(frame):
        return frame.mixed | ~frame.seed.isin(guard.seed)

    guard["name"] = "5AC.17"
    selected = pd.concat([selected[keep(selected)], guard], ignore_index=True)
    prior_events = pd.concat(
        [previous.load("release_events"), previous.load("fresh_events"), load("control_events")]
    )
    events = pd.concat([load("after_events"), load("regression_events"), load("fresh_events")])
    filtered = pd.concat(
        [events[events.seed.map(choices)], prior_events[~prior_events.seed.map(choices)]],
        ignore_index=True,
    )
    pd.concat([filtered[keep(filtered)], load("guard_events")], ignore_index=True).to_csv(
        file("release_selected_events"), index=False
    )
    tables["release"] = previous.compare(
        pd.concat([d[d.name != "5AC.17"], selected], ignore_index=True),
        gate.RECHECK,
        order=ORDER,
        label=trial.LABEL,
    )
    tables["fresh"] = previous.compare(load("test"), gate.TEST, order=ORDER, label=trial.LABEL)
    load("test_events").to_csv(file("fresh_selected_events"), index=False)
    for tag in ("release", "fresh"):
        dataset = tables[tag]
        selected = dataset[dataset.name == "5AC.17"]
        if not selected.tour.eq(selected.seed.map(choices)).all():
            raise ValueError("Inconsistent alarm routing")
        checked(selected, file(tag + "_selected_events"))
        dataset.to_csv(file(tag + "_selected"), index=False)
    return tables


def raw_events():
    # The matched 5AC.16 metrics are available for every warehouse, but
    # trial.simulate records handoffs only for the new agent. Reproduce the
    # previous policy on the new group for an independent ledger check.
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(8) as pool:
        batches = list(pool.map(previous_events, trial.FRESH))
    prior = pd.DataFrame([e for batch in batches for e in batch])
    prior.to_csv(file("control_events"), index=False)
    fresh = load("fresh")
    checked(fresh[fresh.policy == trial.previous.LABEL], file("control_events"))
    return prior, load("fresh_events")


def previous_events(seed):
    c = trial.training.make_case(seed)
    out = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        out.extend(trial.audit(c, trial.previous.evaluate(c))[1])
    return out


def publish():
    tables = apply_selector(cohorts())
    stats, summary = build(tables, ORDER, trial.LABEL)
    summary.to_csv(file("comparison"), index=False)
    paired(tables["fresh"], ORDER[-1], ORDER[-2]).to_csv(file("paired"), index=False)
    bound.summary().to_csv(file("ceiling"), index=False)
    (DOC / "tour-cost-data.js").write_text(
        "const tourCostData = " + json.dumps(stats, allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    print(summary.query("distance=='all' and mode=='both'").to_string(index=False), flush=True)


if __name__ == "__main__":
    from experiments.replay_tour_p5ac import extend

    publish()
    export(file("fresh_selected"), gate.TEST, trial.LABEL, gate.evaluate, DOC / "tour-cost-runs.js")
    extend()
