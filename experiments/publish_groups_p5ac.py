"""Publish the fourth matched experiment and validate every displayed replay."""

import json
import pandas as pd

from experiments.groups_p5ac import ROOT, OUT, TEST, FRESH, LABEL, candidate, old, ABLATION, FROZEN
from experiments.publish_cadence_p5ac import summary as aggregate
from experiments.replay_cadence_p5ac import export
from experiments.compare_p5w import paired_effects

PAIRS = OUT / "p5ac_group_paired.csv"
SCRIPT = ROOT / "docs/group-data.js"
ORDER = ["5O", "5S", "5AB", "5AC.3", "5AC.4"]


def summary(data, ablation):
    """Same modes and distances in each policy, including the frozen checkpoint."""
    data = data.copy()
    frozen = ablation[ablation.policy == FROZEN].copy()
    frozen["policy"] = "Frozen"
    all_runs = pd.concat([data, frozen], ignore_index=True)
    assert not all_runs.duplicated(["seed", "mixed", "policy"]).any()

    def modes(df):
        result = aggregate(df, LABEL, [*ORDER, "Frozen"])
        for sample in result.values():
            sample["frozen"] = sample["rows"].pop("Frozen")
        return result

    output = modes(all_runs)
    output["distances"] = {str(d): modes(df) for d, df in all_runs.groupby("distance")}
    # Each browser row links to both synchronized traces from this seed.
    cases = []
    for (seed, mixed), df in data.groupby(["seed", "mixed"]):
        arms = df.set_index(df.policy.str.split().str[0])
        row = arms.loc["5AC.4"]
        cases.append(
            dict(
                seed=int(seed),
                distance=int(row.distance),
                mode="mixed" if mixed else "pick",
                delivery=int(row.delivered - arms.at["5O", "delivered"]),
                fill=int(row.fills - arms.at["5S", "fills"]),
                empty=int(row.empty_returns - arms.at["5AB", "empty_returns"]),
                energy=float(row.mana_used - arms.at["5AB", "mana_used"]),
                moves=int(row.transfers),
                fulfilled=int(row.fulfilled),
                blasts=int(row.blasts),
            )
        )
    output["cases"] = cases
    return output


def compare(data):
    current = data[data.policy != old.LABEL]
    return paired_effects(current, FRESH, set(current.policy), LABEL)


if __name__ == "__main__":
    data = pd.read_csv(TEST)
    compare(data).to_csv(PAIRS, index=False)
    SCRIPT.write_text(
        "const groupData = "
        + json.dumps(summary(data, pd.read_csv(ABLATION)), allow_nan=False, indent=2)
        + ";\n",
        encoding="utf8",
    )
    export(TEST, FRESH, LABEL, candidate, ROOT / "docs/group-runs.js")
