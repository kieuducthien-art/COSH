"""Preselected group C. Evaluate the shelf monitor without changing the weights or thresholds."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import monitor_remaining_p5ac as monitor

validation = monitor.validation
path = monitor.path
FINAL = tuple(range(1133000, 1133240))
ORDER = (*validation.ORDER[:3], "5AC.25R", "5AC.25S")


def check():
    validation.check()
    cfg = monitor.trial.fit.settings()
    seen = set(monitor.RETEST).union(monitor.trial.fit.trial.KNOWN)
    for key, n in [("train_start", "episodes"), ("validation_start", "validation_seeds")]:
        seen.update(range(cfg[key], cfg[key] + cfg[n]))
    if seen.intersection(FINAL) or len(set(FINAL)) != 240:
        raise ValueError("Repeated warehouse")


def run(seed):
    return validation.shared.replay(seed, monitor, monitor.revised)


def benchmark():
    check()
    rows = []
    runs = {}
    with ProcessPoolExecutor(8) as pool:
        for i, (seed, scene, batch, _) in enumerate(pool.map(run, FINAL), 1):
            rows.extend(batch)
            runs[seed] = scene
            if i % 60 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby("policy")[
                        ["delivered", "fills", "mana_used", "empty_returns", "burned", "zero"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                d.to_csv(path("final"), index=False)
        for seed, scene, _, _ in pool.map(run, [1113170, 1123068]):
            runs[seed] = scene
    validation.export(runs)


def data():
    check()
    groups = validation.data()
    safety = pd.read_csv(path("safety"))
    if not safety.policy.eq(monitor.LABEL).all() or set(safety.seed) != set(monitor.RETEST):
        raise ValueError("Incomplete safety retest")
    for tag, seeds in [
        ("dev", validation.study.DEV),
        ("fresh", validation.bench.FRESH),
        ("blind", validation.BLIND),
        ("final", FINAL),
    ]:
        if tag == "final":
            rows = pd.read_csv(path("final"))
            order = ORDER
        else:
            rows = pd.concat([groups[tag], safety[safety.seed.isin(seeds)]], ignore_index=True)
            order = (
                (*validation.ORDER, "5AC.25S")
                if tag == "blind"
                else (*validation.bench.ORDER, "5AC.25R", "5AC.25S")
            )
        validation.shared.compare(rows, seeds, order=order, label=monitor.LABEL)
        rows["name"] = rows.policy.str.split().str[0]
        groups[tag] = rows
    return groups


if __name__ == "__main__":
    benchmark()
    validation.dashboard(data())
