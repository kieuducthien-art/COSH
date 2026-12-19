"""Train only on completed 5AC.18 departures; hold out entire warehouse pairs."""

import json

import numpy as np
import pandas as pd

from experiments.label_departures_p5ac import OUT, TRAIN, VALID, audit_labels
from src.planners.rl_dqn.departure import MODEL, predict_empty


def export(model, columns, rate):
    forest = []
    for member in model.estimators_[:, 0]:
        t = member.tree_
        forest.append(
            [
                [
                    int(t.feature[i]),
                    float(t.threshold[i]),
                    int(t.children_left[i]),
                    int(t.children_right[i]),
                    float(t.value[i, 0, 0]) * model.learning_rate,
                ]
                for i in range(t.node_count)
            ]
        )
    return dict(columns=list(columns), forest=forest, intercept=float(np.log(rate / (1 - rate))))


def fit(d):
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.metrics import brier_score_loss, roc_auc_score

    audit_labels(d)
    train = d.seed.isin(TRAIN)
    valid = d.seed.isin(VALID)
    if (train & valid).any() or not (train | valid).all():
        raise ValueError("Invalid warehouse split")
    features = d.drop(columns=["seed", "mixed", "empty"])
    y = d["empty"]
    rate = y[train].mean()
    model = GradientBoostingClassifier(
        random_state=91878, n_estimators=72, learning_rate=0.08, max_depth=3, min_samples_leaf=18
    )
    model.fit(features[train], y[train])
    out = export(model, features.columns, rate)
    probabilities = np.array([predict_empty(out, row) for row in features.to_dict("records")])
    np.testing.assert_allclose(
        probabilities, model.predict_proba(features)[:, 1], atol=1e-10, rtol=0
    )
    scores = []
    for name, idx in (("train", train), ("validation", valid)):
        truth = y[idx]
        p = probabilities[idx]
        scores.append(
            dict(
                split=name,
                trips=len(p),
                empty=int(truth.sum()),
                auc=roc_auc_score(truth, p),
                brier=brier_score_loss(truth, p),
                constant_brier=brier_score_loss(truth, np.full(len(p), rate)),
            )
        )
    return out, pd.DataFrame(scores)


if __name__ == "__main__":
    model, report = fit(pd.read_csv(OUT))
    print(report.to_string(index=False))
    MODEL.write_text(json.dumps(model, separators=(",", ":")) + "\n", encoding="utf8")
    report.to_csv(OUT.with_name("p5ac_departure_fit.csv"), index=False)
