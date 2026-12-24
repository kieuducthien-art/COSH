import csv
import json
import numpy as np
from experiments.study.forecast import DOCS, sample, predict, evaluate, estimate, BASE
from experiments.study.stats import confirmation, paired_stats, holm


def test_no_future_labels_and_fallback():
    r = sample(2, 88, 1200)
    theta, n = estimate(r)
    assert n.min() >= 24 and n.sum() == 1200 - r["cancel"].sum()
    x = {k: v.copy() for k, v in r.items()}
    x["trip"] *= 100
    x["wait"] += 200
    np.testing.assert_equal(predict(r, theta)[0], predict(x, theta)[0])
    x["base"][0] = 200
    assert (
        predict(x, theta)[3][0]
        and predict(x, theta)[0][0] == predict(x, np.tile(BASE, (4, 1)))[0][0]
    )


def test_confirmation_statistic():
    results = confirmation(DOCS / "confirmation")
    assert not results["promotion"] and not results["verified"]["blockers"]
    assert results["paired_t"]["n"] == 120 and results["paired_t"]["p"] < 0.05
    assert holm({"a": paired_stats([2, 2, 2], [2, 2, 2])})["a"]["p_holm"] == 1


def test_local_control_and_separated_evaluation():
    models = json.loads((DOCS / "local_model.json").read_bytes())["models"]
    rows = list(csv.DictReader((DOCS / "calibration.csv").open()))
    assert len(models) == 12 and len(rows) == 144
    for i, (site, states) in enumerate(models.items()):
        assert set(states) == {"0", "1", "5", "20"}
        history = sample(i, 320001 + 100 * i, 24000)
        for shifts, entry in states.items():
            fitted, n = estimate({k: v[: 1200 * int(shifts)] for k, v in history.items()})
            np.testing.assert_allclose(entry["weights"], fitted)
            if not int(shifts):
                assert not entry["enabled_in_shadow"]
            if entry["enabled_in_shadow"]:
                v, c = entry["validation"], entry["control"]
                assert v["cost"] < 0.97 * c["cost"] and v["brier"] < c["brier"]
                assert all(v[f"otif_{k}"] >= c[f"otif_{k}"] for k in range(3))
    for row in rows:
        entry = models[row["site"]][row["shifts"]]
        active = row["arm"] == "local" or row["arm"] == "gated" and entry["enabled_in_shadow"]
        weights = np.array(entry["weights"]) if active else np.tile(BASE, (4, 1))
        seed = int(row["test_seed"])
        i = list(models).index(row["site"])
        assert seed == 320003 + i * 100
        res = evaluate(sample(i, seed, 1200), weights)
        for k, v in res.items():
            assert abs(v - float(row[k])) < 1e-8
