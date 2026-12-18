"""Summarize the five policies on identical scenes, retaining zeros and failures."""

import json
import pandas as pd

from experiments.cadence_p5ac import OUT, ROOT, TEST, FRESH, LABEL
from experiments.compare_p5w import paired_effects

PAIRS = OUT / "p5ac_cadence_paired.csv"
SCRIPT = ROOT / "docs/cadence-data.js"
ORDER = ["5O", "5S", "5AB", "5AC", "5AC.2"]
METRICS = [
    "delivered",
    "fills",
    "empty_returns",
    "mana_used",
    "total",
    "burned",
    "zero",
    "reroutes",
]


def summary(data, label=LABEL, order=ORDER):
    output = {}
    for mode, frame in (("both", data), ("pick", data[~data.mixed]), ("mixed", data[data.mixed])):
        totals = frame.groupby(frame.policy.str.split().str[0])[METRICS].sum().loc[order]
        candidate = frame[frame.policy == label]
        output[mode] = dict(
            rows=totals.to_dict("index"),
            n=len(candidate),
            minimum=candidate.minimum.min(),
            conflicts=int(candidate.conflicts.sum() + candidate.swaps.sum()),
            transfers=int(candidate.transfers.sum()),
            fulfilled=int(candidate.fulfilled.sum()),
            recovered=int(candidate.recovered.sum()),
        )
    return output


def compare(data):
    # The legacy bootstrap helper expects four arms. Keep exactly the
    # three historical objectives plus 5AC.2 for its paired differences.
    current = data[~data.policy.str.startswith("5AC ")]
    return paired_effects(current, FRESH, set(current.policy), LABEL)


if __name__ == "__main__":
    data = pd.read_csv(TEST)
    compare(data).to_csv(PAIRS, index=False)
    SCRIPT.write_text(
        "const cadenceData = " + json.dumps(summary(data), allow_nan=False, indent=2) + ";\n",
        encoding="utf8",
    )
