"""Replay 5X to learn an order completion model, selecting epochs on separate seeds."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import numpy as np
from experiments import run_p5x as prev
from experiments.train_p5x import train, models, AcceptanceVehicle
from src.planners.rl_dqn.completion import FIELDS, MODEL, RecordDispatch, predict

OBS = prev.ROOT / "results/p5y_orders.csv"
BOARD = prev.ROOT / "results/p5y_fit.csv"
TRAIN = range(400000, 400200)
VALID = range(401000, 401050)


def samples(seed):
    c = prev.make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        hp = dict(
            prev.variants(m)[prev.HP["selected_x"][int(m)]], crosscheck_x=True, late_guard_x=m
        )
        agent = RecordDispatch(models(), hp, train.Station(hp["rate"]))
        row, fleet = train.rollout(c, "near", 3, prev.POLICY, agent, AcceptanceVehicle)
        data = train.replay(c, row, agent, fleet)
        data["dock"] = c.layout.floor.exit
        data["admissions"] = sorted(
            e for r in fleet for e in r.admissions if r.frames[e[0]][5] == e[2]
        )
        prev.annotate(data)
        for (t, i, s, *_), (_, success, _) in zip(data["admissions"], data["outcomes"]):
            inputs = fleet[i].snapshots[t, s]
            rows.append(
                dict(
                    seed=seed,
                    mixed=m,
                    robot=i,
                    at=t,
                    done=int(success),
                    **dict(zip(FIELDS, inputs)),
                )
            )
    return rows


def fit(df):
    train = df[df.seed.isin(TRAIN)]
    valid = df[df.seed.isin(VALID)]
    x = train[list(FIELDS)].to_numpy()
    y = train.done.to_numpy()
    rng = np.random.default_rng(513)
    p = dict(
        mean=x.mean(0),
        scale=np.maximum(x.std(0), 0.1),
        w=rng.normal(0, 0.18, (len(FIELDS), 12)),
        b=np.zeros(12),
        v=rng.normal(0, 0.15, 12),
        c=np.zeros(1),
    )
    scaled = np.clip((x - p["mean"]) / p["scale"], -4, 4)
    best, score, history = None, np.inf, []
    for epoch in range(1, 81):
        order = rng.permutation(len(x))
        for start in range(0, len(order), 48):
            ix = order[start : start + 48]
            h = np.tanh(scaled[ix] @ p["w"] + p["b"])
            error = (predict(x[ix], p) - y[ix]) / len(ix)
            hidden = error[:, None] * p["v"] * (1 - h * h)
            p["v"] -= 0.06 * (h.T @ error + 0.002 * p["v"])
            p["c"] -= 0.06 * error.sum()
            p["w"] -= 0.06 * (scaled[ix].T @ hidden + 0.002 * p["w"])
            p["b"] -= 0.06 * hidden.sum(0)
        pred = predict(valid[list(FIELDS)], p)
        brier = np.mean((valid.done.to_numpy() - pred) ** 2)
        history.append(
            dict(
                epoch=epoch,
                brier=brier,
                constant=np.mean((valid.done - y.mean()) ** 2),
                index_score=np.mean((valid.done - valid["index"]) ** 2),
            )
        )
        if brier < score:
            best = {k: v.copy() for k, v in p.items()}
            score = brier
    return best, pd.DataFrame(history)


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as pool:
        rows = []
        for i, batch in enumerate(pool.map(samples, (*TRAIN, *VALID)), 1):
            rows.extend(batch)
            if i % 50 == 0:
                print(i, len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OBS, index=False)
    params, board = fit(df)
    np.savez(MODEL, **params)
    board.to_csv(BOARD, index=False)
    print(board.nsmallest(1, "brier"))
