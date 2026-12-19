"""5AC.27R. Safety regression after observing E. Never counted as independent."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import sys
import pandas as pd
from experiments import publish_timed_p5ac as study
from src.planners.rl_dqn.fleet_quote import near_dock_stock

prior = study.candidate
LABEL = "5AC.27R Double-DQN"
SEEDS = (*study.E, *prior.SEEDS)


class Shield:
    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or self.mode == "queue" or self.tick < 4:
            return old
        h = self.home[face]
        fy, fx = self.origin
        n = len(self.case.frame(self.tick))
        # Recheck the upper crossing when a nearby source grows north.
        if (
            face[1] <= fx - 6
            and h >= 15
            and self.top <= 5
            and self.door <= 12
            and self.tick >= 8
            and n >= 5
            and fy >= 6
            and fy + self.exit[1] - fx <= 14
        ):
            return -1000
        if near_dock_stock(self.exit, self.case.goods):
            if self.gap <= 4 and n >= 3 and self.rack_gap <= 4 and h >= 9:
                return -1000
            # Do not begin a long southern extension past stock at the dock.
            if (
                self.tick >= 12
                and n >= 8
                and self.top <= 5
                and face[0] > fy
                and h >= 18
                and self.rack_gap <= 6
                and (not self.goal or self.goal.face != face)
            ):
                return -1000
        if (
            self.tick >= 9
            and n >= 8
            and self.gap <= 6
            and self.exit[1] - fx - self.gap >= 3
            and h >= 23
            and face[0] > fy
        ):
            return -1000
        return old


@lru_cache
def vehicle(cls, pace):
    return type("Shielded", (Shield, prior.vehicle(cls, pace)), {})


def evaluate(c):
    fit = prior.fit
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    d, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=prior.prices(p),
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
    order = (*study.ORDER, "5AC.27R")
    frames = {}
    for name, g in groups.items():
        seeds = study.E if name == "independent" else prior.SEEDS
        full = study.validation.shared.compare(
            pd.concat([g, new[new.seed.isin(seeds)]], ignore_index=True),
            seeds,
            order=order,
            label=LABEL,
        )
        mask = full.policy.eq(LABEL)
        full.loc[mask, "conflicts"] -= full.loc[mask, "midpoint_conflicts"]
        frames["review" if name == "independent" else "retest"] = full
    panel = pd.concat(
        [
            study.validation.study.reference.summarize(frame).assign(cohort=k)
            for k, frame in frames.items()
        ],
        ignore_index=True,
    )
    panel.to_csv(study.path("revised"), index=False)
    raw = pd.concat([frame.assign(sample=k) for k, frame in frames.items()], ignore_index=True)
    failed = raw[raw.name.isin(order[-3:]) & raw.burned.gt(0)]
    payload = dict(
        rows=json.loads(panel.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    )
    (study.validation.bench.DOC / "timed-revision.js").write_text(
        "const timedRevision = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    runs = {}
    for seed in sorted(set(failed.seed)):
        _, scene, _, _ = study.validation.shared.replay(seed, sys.modules[__name__], prior)
        runs[seed] = scene
    study.validation.export(runs, "timed-incident.js")
    print(panel[panel["mode"].eq("both") & panel.distance.eq("all")].to_string(index=False))


if __name__ == "__main__":
    replay()
    publish()
