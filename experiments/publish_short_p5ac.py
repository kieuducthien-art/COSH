"""Pool previously run references once, without substituting failed pilot policies."""

import json
import pandas as pd
from experiments import short_p5ac as screen
from experiments.short_events_p5ac import EVENTS, reconcile
from experiments.groups_p5ac import OUT, ROOT, SAFETY, TEST, LABEL as released
from experiments.publish_cadence_p5ac import summary

ORDER = ["5O", "5S", "5AB", "5AC.4", "5AC.5"]
ARCHIVES = (
    "controls",
    "cadence_test",
    "packing_pilot",
    "packing_test",
    "group_pilot",
    "group_test",
)
WEB = ROOT / "docs/short-data.js"
TOTALS = OUT / "p5ac_short_pooled.csv"


def combined():
    control = pd.concat(
        [pd.read_csv(OUT / f"p5ac_{name}.csv") for name in ARCHIVES], ignore_index=True
    )
    control = control[control.policy.str.split().str[0].isin(ORDER[:3])]
    # 730000–730199 contain an earlier, failed 5AC.4 in group_pilot. Use
    # the rerun from the final checkpoint and route guards for this arm.
    incumbent = pd.concat([pd.read_csv(SAFETY), pd.read_csv(TEST)], ignore_index=True)
    incumbent = incumbent[incumbent.policy == released]
    current = pd.concat(
        [pd.read_csv(screen.CHECK), pd.read_csv(screen.EXTENDED)], ignore_index=True
    )
    screen.check_safety(current)
    current = reconcile(current, pd.read_csv(EVENTS))
    current["conflicts"] += current["midpoint_conflicts"]
    all_runs = pd.concat([control, incumbent, current], ignore_index=True)
    all_runs["name"] = all_runs.policy.str.split().str[0]
    seeds = set(screen.extended_seeds()).union(*screen.STAGES.values())
    if set(all_runs.seed) != seeds or set(all_runs.name) != set(ORDER):
        raise ValueError("Unexpected seeds or policies")
    if (
        len(all_runs) != len(seeds) * 10
        or set(all_runs.mixed) != {True, False}
        or all_runs.duplicated(["seed", "mixed", "name"]).any()
    ):
        raise ValueError("Unpaired arms")
    if not all_runs.groupby("seed")[["distance", "chain", "blasts"]].nunique().eq(1).all().all():
        raise ValueError("Inconsistent conditions")
    if all_runs[screen.MEASURES].isna().any().any():
        raise ValueError("Missing values")
    return all_runs


def build(data):
    totals = []
    result = {}
    cohorts = {
        "all": data,
        "development": data[data.seed.isin(screen.STAGES["development"])],
        "rest": data[~data.seed.isin(screen.STAGES["development"])],
    }
    for key, frame in cohorts.items():
        result[key] = {}
        for gap, part in [("all", frame), *frame.groupby("distance")]:
            groups = summary(part, screen.LABEL, ORDER)
            result[key][str(gap)] = groups
            for mode, record in groups.items():
                for name, row in record["rows"].items():
                    totals.append(
                        dict(
                            cohort=key,
                            distance=str(gap),
                            mode=mode,
                            n=record["n"],
                            policy=name,
                            **row,
                        )
                    )
    return result, pd.DataFrame(totals).round(4)


if __name__ == "__main__":
    data = combined()
    result, table = build(data)
    WEB.write_text(
        "const shortData = " + json.dumps(result, indent=2, allow_nan=False) + ";\n",
        encoding="utf8",
    )
    table.to_csv(TOTALS, index=False)
    print(data.groupby("name")[screen.MEASURES].sum().to_string())
    print(data[data.distance == 18].groupby("name")[screen.MEASURES].sum().to_string())
