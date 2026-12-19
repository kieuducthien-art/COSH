"""Build an auditable development-only panel for 5AC.24 and its revised policy."""

import json
import pandas as pd
from experiments import guard_tour_value_p5ac as revised

study = revised.study
path = study.path
DOC = study.fit.trial.prior.DOC


def panel():
    summary = study.comparison()
    dev = pd.read_csv(path("dev"))
    patch = pd.read_csv(path("revised"))
    if (
        not patch.policy.eq(revised.LABEL).all()
        or patch[list(study.reference.FIELDS)].isna().any().any()
    ):
        raise ValueError("Incomplete revised data")
    trained = dev[dev.policy == study.LABEL]
    keys = ["seed", "mixed", "distance", "blasts", "chain"]
    pairs = trained.merge(patch, on=keys, how="outer", indicator=True, validate="one_to_one")
    if not pairs._merge.eq("both").all() or len(pairs) != 2 * len(study.DEV):
        raise ValueError("Changed scene")
    extra = []
    for tag, seeds in [("pilot", study.PILOT), ("review", study.REVIEW), ("dev", study.DEV)]:
        extra.append(
            study.reference.summarize(patch[patch.seed.isin(seeds)].assign(name="5AC.24R")).assign(
                cohort=tag
            )
        )
    result = pd.concat([summary, *extra], ignore_index=True)
    result.to_csv(path("panel"), index=False)
    all_runs = pd.concat([dev, patch], ignore_index=True)
    incidents = all_runs[all_runs.burned.gt(0)].copy()
    incidents["name"] = incidents.policy.str.split().str[0]
    incidents["sample"] = incidents.seed.isin(study.PILOT).map({True: "pilot", False: "review"})
    payload = {
        "rows": json.loads(result.to_json(orient="records")),
        "incidents": incidents[["name", "seed", "mixed", "distance", "burned", "sample"]].to_dict(
            "records"
        ),
    }
    return payload


if __name__ == "__main__":
    (DOC / "tour-value-data.js").write_text(
        "const tourData = " + json.dumps(panel(), allow_nan=False) + ";\n", encoding="utf8"
    )
