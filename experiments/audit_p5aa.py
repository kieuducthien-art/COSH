"""Cross-check real events after rollout. No outcome data is visible to dispatch."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.controls_p5aa import CONTROL, HOLDOUT, prev, ROOT, make_case
from experiments.run_p5x import annotate

REFERENCE = ROOT / "results/p5aa_baseline_orders.csv"


def prefix_events(data):
    annotate(data)
    results = []
    for (t, i, s, tail, *_), (end, first, whole) in zip(
        data["admissions"], data["outcomes"], strict=True
    ):
        r = data["robots"][i]
        delivered = r["frames"][end][1] == "drop"
        events = [
            (slot, value)
            for k, kind, slot, value in r["events"]
            if t < k <= end and (kind == "fill" or kind == "pick" and delivered)
        ]
        prefix = value = 0
        for wanted, (done, points) in zip([s, *tail], events):
            if wanted != done:
                break
            value += points
            prefix += 1
        assert (prefix >= 1) == first and (prefix == len(tail) + 1) == whole
        results.append([prefix, value])
    data["prefixes"] = results
    return results


def transfers(data):
    """A delivery must belong to the recipient's current assignment, not a later retry."""
    decisions = {
        (a[0], a[1], a[2]): (o[0], o[1])
        for a, o in zip(data["admissions"], data["outcomes"], strict=True)
    }
    credited = set()
    logs = []
    for t, owner, receiver, slot, since, reason in data["transfers"]:
        assert owner != receiver and since <= t
        end, first = decisions[t, receiver, slot]
        r = data["robots"][receiver]
        value = 0
        for k, kind, item, points in r["events"]:
            if t < k <= end and kind == "pick" and slot == item and first:
                if all(frame[5] == slot for frame in r["frames"][t:k]):
                    assert slot not in credited and r["frames"][end][1] == "drop"
                    value = points
                    credited.add(slot)
                break
        logs.append([t, owner, receiver, slot, since, reason, end, value])
    data["handoffs"] = logs
    return logs


def reference(seed):
    c = make_case(seed)
    records = []
    checks = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = prev.evaluate(c)
        checks.append(data["metrics"])
        for a, (prefix, value) in zip(data["admissions"], prefix_events(data), strict=True):
            records.append(
                dict(
                    seed=seed,
                    mixed=m,
                    tick=a[0],
                    robot=a[1],
                    length=1 + len(a[3]),
                    prefix=prefix,
                    points=value,
                )
            )
    return checks, records


def compare(df):
    base = pd.read_csv(REFERENCE)
    rows = []
    for policy, d in (("5Z", base), ("5AA", df)):
        for mode, subset in [("all", d), ("pick", d[~d.mixed]), ("mixed", d[d.mixed])]:
            for length in (0, 2, 3):
                x = subset[subset.length == length] if length else subset[subset.length > 1]
                rows.append(
                    dict(
                        policy=policy,
                        mode=mode,
                        length=length,
                        plans=len(x),
                        first=int(x.prefix.gt(0).sum()),
                        partial=int(((x.prefix > 0) & (x.prefix < x.length)).sum()),
                        complete=int(x.prefix.eq(x.length).sum()),
                    )
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    rows, metrics = [], []
    with ProcessPoolExecutor(6) as pool:
        for checks, records in pool.map(reference, HOLDOUT):
            rows.extend(records)
            metrics.extend(checks)
    src = pd.read_csv(CONTROL)

    def index(d):
        return d.set_index(["seed", "mixed", "policy"])[
            ["delivered", "fills", "total", "mana_used", "empty_returns", "burned", "zero"]
        ].sort_index()

    pd.testing.assert_frame_equal(
        index(src[src.policy == prev.POLICY]), index(pd.DataFrame(metrics)), check_dtype=False
    )
    pd.DataFrame(rows).to_csv(REFERENCE, index=False)
    print(len(rows))
