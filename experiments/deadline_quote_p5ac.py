"""Post-D regression. Keep the independent results of 5AC.26 unchanged."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import publish_quote_p5ac as study

trial = study.candidate
LABEL = "5AC.26R Double-DQN"
SEEDS = (*study.D, *trial.SEEDS)


class Deadline:
    revised_quote = True

    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or self.tick < 10 or self.mode == "queue":
            return old
        # Do not start a second long excursion with a load when the short
        # northern path is already narrow and the east crossing is far away.
        if (
            self.value
            and self.top <= 4
            and self.gap <= 8
            and face[0] > self.origin[0]
            and self.home[face] > max(25, self.home[self.position] + 6)
        ):
            return -1000
        return old


@lru_cache
def vehicle(cls, pace):
    return type("DeadlineVehicle", (Deadline, trial.vehicle(cls, pace)), {})


def evaluate(c):
    fit = trial.fit
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    d, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=trial.prices(p),
    )
    d["metrics"]["policy"] = LABEL
    return d


def run(seed):
    return trial.fit.trial.run(seed, evaluate)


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
    import sys
    import json

    groups = study.data()
    base = pd.concat(groups.values(), ignore_index=True)
    retest = pd.read_csv(study.path("retest"))
    order = (*study.ORDER, "5AC.26R")
    combined = pd.concat([base, retest], ignore_index=True)
    full = study.validation.shared.compare(combined, SEEDS, order=order, label=LABEL)
    mask = full.policy.eq(LABEL)
    full.loc[mask, "conflicts"] -= full.loc[mask, "midpoint_conflicts"]
    panel = pd.concat(
        [
            study.validation.study.reference.summarize(frame).assign(cohort=tag)
            for tag, frame in [("retest", full), ("review", full[full.seed.isin(study.D)])]
        ],
        ignore_index=True,
    )
    panel.to_csv(study.path("revised"), index=False)
    failed = full[full.name.isin(order[-3:]) & full.burned.gt(0)]
    payload = dict(
        rows=json.loads(panel.to_json(orient="records")),
        incidents=failed[["name", "seed", "mixed", "distance", "burned"]].to_dict("records"),
    )
    (study.validation.bench.DOC / "quote-revision.js").write_text(
        "const quoteRevision = " + json.dumps(payload, allow_nan=False) + ";\n", encoding="utf8"
    )
    seed, scene, _, _ = study.validation.shared.replay(1143102, sys.modules[__name__], trial)
    study.validation.export({seed: scene}, "quote-incident.js")
    print(
        panel[panel["mode"].eq("both") & panel.distance.eq("all")][
            [
                "cohort",
                "name",
                "delivered",
                "fills",
                "empty_returns",
                "mana_used",
                "burned",
                "zero",
                "returns",
                "departures",
                "transfers",
                "fulfilled",
                "reroutes",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    replay()
    publish()
