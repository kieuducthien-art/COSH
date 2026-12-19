"""5AC.28R. Safety regression after observing F. Never counted as independent."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import sys
import pandas as pd
from experiments import publish_relay_p5ac as study


prior = study.candidate
LABEL = "5AC.28R Double-DQN"
SEEDS = (*study.F, *prior.SEEDS)


class ChainCrossing:
    """Reserve the north crossing before a volatile rack cuts off the route."""

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if (
            slack >= 2
            and self.mode != "queue"
            and self.tick >= 16
            and self.gap <= 4
            and self.rack_gap <= 5
            and self.home[face] >= 20
            and any(y <= 2 and x - face[1] >= 4 for y, x in self.case.goods)
        ):
            return -1000
        return slack


@lru_cache
def prices(p):
    return tuple(type("ShorterLaunch", (cls,), {"relay_limit": 50}) for cls in prior.prices(p))


@lru_cache
def vehicle(cls, pace):
    return type("Shielded", (ChainCrossing, prior.vehicle(cls, pace)), {})


def evaluate(c):
    fit = prior.fit
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    d, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=prices(p),
    )
    d["metrics"]["policy"] = LABEL
    return d


def run(seed):
    return prior.fit.trial.run(seed, evaluate)


def replay():
    study.check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, SEEDS), 1):
            rows.extend(batch)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d[
                        [
                            "delivered",
                            "fills",
                            "empty_returns",
                            "mana_used",
                            "burned",
                            "zero",
                            "conflicts",
                            "midpoint_conflicts",
                            "swaps",
                            "unfinished",
                        ]
                    ]
                    .sum()
                    .to_dict(),
                    flush=True,
                )
                print(d[d.burned > 0][["seed", "mixed"]].to_dict("records"), flush=True)
                d.to_csv(study.path("retest"), index=False)


def publish():
    groups = study.data()
    new = pd.read_csv(study.path("retest"))
    order = (*study.ORDER, "5AC.28R")
    frames = {}
    for name, g in groups.items():
        seeds = study.F if name == "independent" else prior.SEEDS
        full = study.validation.shared.compare(
            pd.concat([g, new[new.seed.isin(seeds)]], ignore_index=True),
            seeds,
            order=order,
            label=LABEL,
        )
        mask = full.policy.eq(LABEL)
        full.loc[mask, "conflicts"] -= full.loc[mask, "midpoint_conflicts"]
        frames["review" if name == "independent" else "retest"] = full
    frames["combined"] = pd.concat(frames.values(), ignore_index=True)
    panel = pd.concat(
        [
            study.validation.study.reference.summarize(frame).assign(cohort=k)
            for k, frame in frames.items()
        ],
        ignore_index=True,
    )
    panel.to_csv(study.path("revised"), index=False)
    raw = pd.concat(
        [frame.assign(sample=k) for k, frame in frames.items() if k != "combined"],
        ignore_index=True,
    )
    failed = raw[raw.name.isin(order[-3:]) & raw.burned.gt(0)]
    payload = dict(
        rows=json.loads(panel.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    )
    (study.validation.bench.DOC / "relay-revision.js").write_text(
        "const relayRevision = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    runs = {}
    for seed in sorted(set(failed.seed)):
        _, scene, _, _ = study.validation.shared.replay(seed, sys.modules[__name__], prior)
        runs[seed] = scene
    study.validation.export(runs, "relay-incident.js")
    print(panel[panel["mode"].eq("both") & panel.distance.eq("all")].to_string(index=False))


if __name__ == "__main__":
    replay()
    publish()
