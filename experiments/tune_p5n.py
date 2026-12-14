"""Calibration on separate shifts. Score priorities are independent of test seeds."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
import pandas as pd
from experiments.train_p5n import ROOT, parameters, run, train, models
from experiments.baseline_p5n import baseline

TUNING = ROOT / "results/p5n_calibration.csv"


def profile(z, m, index):
    hp = parameters(z, m)
    if index == 4:
        if z == "near":
            return {
                **hp,
                "short": 0.6,
                "window": 0.4,
                "gate": [4, 5, 6],
                "parallel": 0.6,
                "open": 7,
                "pair_bonus": 4.0,
            }
        return {**profile(z, m, 2), "stretch": True, "turn_allowance": 3, "buffer_ticks": 22}
    if index == 0:
        return hp
    if z == "near":
        return {
            **hp,
            **[
                dict(short=6, quick=4, peer_fill=2),
                dict(short=2, q_weight=0.55, pair_bonus=1.6, quick=2),
                dict(short=0, q_weight=0.15, pair_bonus=2.8, quick=3),
            ][index - 1],
        }
    pack = dict(
        pack=True,
        worth=1.4,
        delay=0.45,
        fill_reward=36,
        turn_allowance=6,
        network_mix=6,
        buffer_ticks=21,
    )
    return {
        **hp,
        **pack,
        **[
            {},
            dict(worth=0.8, delay=0.15, fill_reward=56, turn_allowance=4, network_mix=3),
            dict(worth=2.1, delay=0.8, fill_reward=40, turn_allowance=5, network_mix=8),
        ][index - 1],
    }


def trial(job):
    z, s = job
    c = train.make_case(1, z, s, True)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        rows.append(dict(variant=-1, **baseline(c, z)["metrics"]))
        for v in range(4):
            d, _, _ = run(c, z, models(), profile(z, m, v))
            rows.append(dict(variant=v, **d["metrics"]))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as pool:
        rows = []
        for batch in pool.map(trial, product(("far", "near"), range(152000, 152020))):
            rows.extend(batch)
            if len(rows) % 50 == 0:
                pd.DataFrame(rows).to_csv(TUNING, index=False)
                print(len(rows), flush=True)
