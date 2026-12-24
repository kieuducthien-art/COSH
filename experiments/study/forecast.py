"""R08. Per-site causal residual model. X = [route, congestion] -> four cells.
An independent validation block decides which cells, if any, to use.
"""

import numpy as np
import json
import csv
from scipy.special import ndtr
from .calibrate import DOCS

# log pace, log variance, wait incidence and conditional duration, by exposure.
BASE = np.array([0.0, 0.0144, 0.12, 22.0])
POLICY_VERSION = "log-time-hurdle-1"


def parameters(site, sector=None, brown=None):
    g = site // 4 if sector is None else sector
    v = site % 4
    tight = g == 1 if brown is None else brown
    return dict(
        energy=1.3 if g == 0 else 1.0,
        layout=1.15 if tight else 1.0,
        phase=[-1, 0, 1, 2][v],
        sector=g,
        variability=[0.10, 0.14, 0.08, 0.12][v],
        pace=[0.09, 0.14, -0.12, 0.04, 0.08][g] + 0.035 * (v - 1.5),
        risk=[0.13, 0.24, 0.06, 0.12, 0.09][g] + 0.013 * v + 0.04 * tight,
        wait=15 + v * 4 + 10 * tight,
        peak=[0.32, 0.48, 0.24, 0.34, 0.3][g] + 0.025 * v,
        priority=[1.1, 1, 1.3, 1.05, 1.6][g],
    )


def hours(site, weekday, days=5, sector=None, brown=None):
    profile = parameters(site, sector, brown)
    src = json.loads((DOCS / "calibration.json").read_bytes())
    hour = np.array(src["hourly"], dtype=float)
    week = np.array(src["weekday_monday_first"], dtype=float)
    # Shrink gift-shop hours towards continuous operation, retain weekday differences.
    hour = 1 - profile["peak"] + profile["peak"] * np.roll(hour / hour.mean(), profile["phase"])
    dayscale = 0.82 + 0.18 * week / np.mean(week)
    return np.concatenate([hour * dayscale[(weekday + d) % 7] for d in range(days)])


def sample(site, seed, n):
    """Causal synthetic route log including canceled reservations. No buyer attributes."""
    cfg = parameters(site)
    rng = np.random.default_rng(seed)
    hr = hours(site, seed % 7, 7)
    i = rng.choice(len(hr), n, p=hr / hr.sum())
    cell = 2 * (hr[i] > 1.25).astype(int) + rng.binomial(1, 0.25 + 0.055 * (site % 4), n)
    base = (65 + rng.uniform(0, 52, n)) * cfg["layout"]
    trip = base * np.exp(cfg["pace"] + 0.045 * (cell % 2) + cfg["variability"] * rng.normal(size=n))
    wait = (
        (rng.random(n) < cfg["risk"] + 0.10 * (cell // 2) + 0.07 * (cell % 2))
        * cfg["wait"]
        * (0.5 + rng.random(n))
    )
    slack = base * rng.uniform(0.88, 1.85, n)
    return dict(
        base=base,
        cell=cell,
        trip=trip,
        wait=wait,
        slack=slack,
        client=rng.integers(0, 3, n),
        cancel=rng.random(n) < 0.018,
        price=rng.choice([90, 120, 180, 240], n),
    )


def estimate(train):
    theta = np.tile(BASE, (4, 1))
    n = np.zeros(4, dtype=int)
    z = np.log(train["trip"] / train["base"])
    for i in range(4):
        use = (train["cell"] == i) & ~train["cancel"]
        n[i] = use.sum()
        if n[i] >= 24:
            w = train["wait"][use]
            theta[i] = (
                z[use].mean(),
                max(0.0025, z[use].var()),
                (w > 0).mean(),
                w[w > 0].mean() if np.any(w > 0) else BASE[3],
            )
    return theta, n


def predict(x, theta):
    ok = (x["cell"] >= 0) & (x["cell"] < 4) & (x["base"] >= 45) & (x["base"] <= 160)
    pars = np.where(ok[:, None], theta[x["cell"].clip(0, 3)], BASE)
    mu, var, prob, wait = pars.T
    mean = x["base"] * np.exp(mu + var / 2)
    sigma = np.sqrt(mean**2 * np.expm1(var) + prob * (1 - prob + 1 / 12) * wait**2)
    expected = mean + prob * wait
    return expected, expected + 1.281551566 * sigma, ndtr((expected - x["slack"]) / sigma), ~ok


def evaluate(x, theta):
    expected, hi, p, ood = predict(x, theta)
    total = x["trip"] + x["wait"]
    actual = total > x["slack"]
    # Binary recovery decision in this offline fixture. A reserved fast lane
    # has fixed duration and premium. Actual observations never enter the quote.
    express = 0.95 * x["base"]
    premium = 12.0
    reroute = p * x["price"] > premium + (express > x["slack"]) * x["price"]
    delivered = (np.where(reroute, express, total) <= x["slack"]) & ~x["cancel"]
    cost = reroute * ~x["cancel"] * premium + (~delivered) * x["price"] + 12 * x["cancel"]
    valid = ~x["cancel"]
    return dict(
        n=len(cost),
        cancelled=int(x["cancel"].sum()),
        ood=int(ood.sum()),
        mae=float(np.mean(abs(expected - total)[valid])),
        coverage90=float(np.mean((total <= hi)[valid])),
        brier=float(np.mean(((p - actual) ** 2)[valid])),
        cost=float(cost.sum()),
        **{f"otif_{k}": float(delivered[x["client"] == k].mean()) for k in range(3)},
    )


def train():
    cfg = json.loads((DOCS / "design.json").read_bytes())
    models = {}
    log = []
    for site, name in enumerate(cfg["sites"]):
        index = cfg["development_first"] + 100 * site
        history = sample(site, index, 24000)
        validation = sample(site, index + 1, 1200)
        test = sample(site, index + 2, 1200)
        physical = np.tile(BASE, (4, 1))
        control = evaluate(validation, physical)
        for shifts in cfg["calibration_shifts"]:
            theta, n = estimate({k: v[: 1200 * shifts] for k, v in history.items()})
            val = evaluate(validation, theta)
            enable = bool(
                n.min() >= 24
                and val["brier"] < control["brier"]
                and val["cost"] < control["cost"] * 0.97
                and all(val[f"otif_{j}"] >= control[f"otif_{j}"] for j in range(3))
            )
            models.setdefault(name, {})[str(shifts)] = dict(
                weights=theta.tolist(),
                supported_counts=n.tolist(),
                enabled_in_shadow=enable,
                validation=val,
                control=control,
            )
            for arm, model in (
                ("physical", physical),
                ("local", theta),
                ("gated", theta if enable else physical),
            ):
                log.append(
                    dict(
                        site=name,
                        shifts=shifts,
                        arm=arm,
                        test_seed=index + 2,
                        **evaluate(test, model),
                    )
                )
    with (DOCS / "calibration.csv").open("x", encoding="utf8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=log[0])
        w.writeheader()
        w.writerows(log)
    artifact = dict(version=POLICY_VERSION, scope="shadow_only", models=models, base=BASE.tolist())
    (DOCS / "local_model.json").write_bytes(
        (json.dumps(artifact, indent=2, allow_nan=False) + "\n").encode()
    )
    for arm in ("physical", "local", "gated"):
        print(
            arm,
            {
                k: np.mean([r[k] for r in log if r["shifts"] == 20 and r["arm"] == arm]).item()
                for k in ("mae", "coverage90", "brier", "cost")
            },
        )
    print("enabled within validation", sum(s["20"]["enabled_in_shadow"] for s in models.values()))


if __name__ == "__main__":
    train()
