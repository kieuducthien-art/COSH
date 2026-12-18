"""Publish the third matched experiment and validate every displayed replay."""

import json
import pandas as pd

from experiments.packing_p5ac import ROOT, OUT, TEST, FRESH, LABEL, candidate, previous
from experiments.publish_cadence_p5ac import summary as aggregate
from experiments.replay_cadence_p5ac import export
from experiments.compare_p5w import paired_effects

PAIRS = OUT / "p5ac_packing_paired.csv"
SCRIPT = ROOT / "docs/packing-data.js"
ORDER = ["5O", "5S", "5AB", "5AC.2", "5AC.3"]


def summary(data):
    return aggregate(data, LABEL, ORDER)


def compare(data):
    current = data[data.policy != previous.LABEL]
    return paired_effects(current, FRESH, set(current.policy), LABEL)


if __name__ == "__main__":
    data = pd.read_csv(TEST)
    compare(data).to_csv(PAIRS, index=False)
    SCRIPT.write_text(
        "const packingData = " + json.dumps(summary(data), allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
    export(TEST, FRESH, LABEL, candidate, ROOT / "docs/packing-runs.js")
