"""Publish matched development comparisons, including failed runs, separately from deployment."""

import json
import pandas as pd

from experiments import rolling_p5ac as trial
from experiments import recheck_rolling_p5ac as check

CONTROLS = ("5O", "5S", "5AB", "5AC.22")
TRIALS = ("admission", "guard", "recheck", "reserve")
FIELDS = (
    "delivered",
    "fills",
    "empty_returns",
    "mana_used",
    "burned",
    "zero",
    "depleted",
    "conflicts",
    "midpoint_conflicts",
    "swaps",
    "departures",
    "returns",
    "transfers",
    "fulfilled",
    "total",
    "turn_cost",
    "boosts",
    "detections",
    "reroutes",
    "unfinished",
)


def paired():
    groups = trial.prior.cohorts()
    controls = pd.concat([groups["known"], groups["fresh"]], ignore_index=True)
    controls = controls[controls.seed.isin(check.DEV) & controls.name.isin(CONTROLS)]
    expected = pd.MultiIndex.from_product([check.DEV, [True, False]], names=["seed", "mixed"])
    frames = []
    for name in (*CONTROLS, *TRIALS):
        if name in CONTROLS:
            data = controls[controls.name == name].copy()
        else:
            data = pd.read_csv(trial.path(name))
            if not data.policy.eq(trial.LABEL).all():
                raise ValueError("Incorrect controller")
        data = data.set_index(["seed", "mixed"]).sort_index()
        if not data.index.equals(expected.sort_values()) or not data.distance.between(13, 18).all():
            raise ValueError("Missing or duplicate warehouse pair")
        if frames and not data[["distance", "blasts", "chain"]].equals(
            frames[0][["distance", "blasts", "chain"]]
        ):
            raise ValueError("Different fire scenarios")
        if name in TRIALS and data[list(FIELDS)].isna().any().any():
            raise ValueError("Incomplete audit")
        frames.append(data.assign(name=name))
    return pd.concat(frames).reset_index()


def summarize(frame):
    rows = []
    for mode in ("both", "pick", "mixed"):
        sample = frame if mode == "both" else frame[frame.mixed == (mode == "mixed")]
        for gap in ("all", *range(13, 19)):
            part = sample if gap == "all" else sample[sample.distance == gap]
            for name, group in part.groupby("name", sort=False):
                rows.append(
                    dict(
                        mode=mode,
                        distance=str(gap),
                        name=name,
                        runs=len(group),
                        **group[list(FIELDS)].sum(min_count=1).round(2).to_dict(),
                    )
                )
    return pd.DataFrame(rows)


def dashboard():
    frame = paired()
    summary = summarize(frame)
    summary.to_csv(trial.path("comparison"), index=False)
    incidents = frame[frame.name.isin(TRIALS) & (frame.burned > 0)]
    payload = dict(
        rows=json.loads(summary.to_json(orient="records")),
        incidents=incidents[["name", "seed", "mixed", "distance", "burned"]].to_dict("records"),
    )
    (trial.prior.DOC / "rolling-data.js").write_text(
        "const rollingData = " + json.dumps(payload, allow_nan=False, ensure_ascii=False) + ";\n",
        encoding="utf8",
    )
    print(summary.iloc[:7].to_string(index=False))


if __name__ == "__main__":
    dashboard()
