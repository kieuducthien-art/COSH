"""Guard the split between simulated forecasts, branch choice and realized outcomes."""

from types import SimpleNamespace
import pandas as pd
import pytest
from experiments import horizon_p5ac as h
from experiments import publish_horizon_p5ac as publish
from experiments import recheck_horizon_p5ac as review
from experiments.short_p5ac import KEY, FAULTS, MEASURES
from experiments.crossing_p5ac import audit


def test_forecast_requires_only_initial_alarm():
    scene = h.initial_case(820055)
    visible = {k: getattr(scene, k) for k in ("cfg", "layout", "items", "incoming", "goods")}

    def alarm(t):
        assert t == 0
        return scene.frame(0)

    state = SimpleNamespace(**visible, frame=alarm)
    first = h.imagine(state, 0)
    second = h.imagine(state, 1)
    assert first.items == second.items == scene.items and first.incoming == scene.incoming
    assert first.frame(0) == second.frame(0) == alarm(0)
    assert first.fire is not scene.fire and first.fire is not second.fire
    assert first.people != second.people and first.frame(45) != second.frame(45)
    assert first.when in range(4, 13) and first.stockout in list(scene.items)[:6]
    assert len(scene.frames) == 1 and not hasattr(scene, "people")
    assert h.eligible(state) == h.eligible(scene)
    assert h.corner(state) == h.corner(scene)


def test_paired_chooser_rejects_incomplete_and_unsafe_forecasts():
    data = pd.read_csv(h.PRED)
    rows = data[(data.seed == 820000) & data.mixed].to_dict("records")
    for r in rows:
        r.update(
            burned=int(r["version"] == "c"),
            delivered=50 if r["version"] == "c" else 0,
            empty_returns=0,
            unfinished=0,
            fills=0,
            mana_used=0,
        )
    assert h.choose(rows, {"a", "o", "c"}) == "o"
    assert h.choose(rows, {"a"}) == "a"
    with pytest.raises(ValueError):
        h.choose(rows[:-1], {"o"})
    with pytest.raises(ValueError):
        h.choose(rows + [rows[-1]], {"o"})


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (820045, False),
        (820113, False),
        (820146, True),
        (820200, True),
        (892009, True),
        (893064, True),
        (893064, False),
        (894086, True),
        (894086, False),
    ],
)
def test_selected_run(seed, mixed):
    case = h.training.make_case(seed, mixed)
    data = h.evaluate(case)
    row, moves = audit(case, data)
    assert row["policy"] == h.LABEL and not any(row[k] for k in FAULTS)
    assert row["minimum"] > 0 and row["departures"] == row["returns"]
    assert row["mana_used"] == row["active_ticks"] + row["boosts"] + row["turn_cost"]
    assert all(m["net"] > 0 for m in moves)
    assert len(data["forecast13"]) == (0 if h.corner(case) else 6)
    expected = (
        pd.read_csv(publish.corner.CHECK if h.corner(case) else review.CONVOY)
        .set_index(KEY)
        .loc[seed, mixed]
    )
    assert data["arm"] == expected.version
    for k in MEASURES:
        assert row[k] == pytest.approx(expected[k])


def test_deep_pick_replays_failure_at_lift_and_shared_crossing():
    c = h.training.make_case(892009)
    assert h.branch(c, "a")["metrics"]["burned"] == 1
    assert h.branch(c, "a", guarded=True)["metrics"]["burned"] == 1
    after = h.branch(c, "a", guarded="convoy")["metrics"]
    assert (after["burned"], after["fills"], after["mana_used"]) == (0, 3, 135)


def test_publication():
    data = publish.cohorts()
    report, table = publish.reports(data)
    pd.testing.assert_frame_equal(table, pd.read_csv(publish.SUMMARY), check_dtype=False)
    assert report["fresh"]["all"]["both"]["rows"]["5AC.13"]["burned"] == 1
    assert report["confirm"]["all"]["both"]["rows"]["5AC.13"]["burned"] == 2
    for cohort in ("development", "validated", "retest", "repaired", "independent"):
        part = data[cohort].query("policy==@h.LABEL")
        assert part[FAULTS].sum().sum() == 0
        assert part.departures.eq(part.returns).all()
        assert set(part.version) <= set((*h.ARMS, "compact"))
        assert len(part) == (480 if cohort == "development" else 240)
    fixed = pd.read_csv(publish.SELECTION)
    assert not fixed.duplicated(KEY).any()
    assert len(fixed) == 1440
    pd.testing.assert_frame_equal(
        publish.paired(data["independent"], "5AC.13", "5AC.12"),
        pd.read_csv(publish.INTERVALS),
        check_dtype=False,
    )


def test_independent_breakdown_and_playback_sources():
    data = pd.read_csv(h.HOLDOUT)
    mixed = data[data.mixed]
    compact = mixed[mixed.version == "compact"].seed
    assert len(compact) == 14

    def diff(group, field, reference):
        table = group.pivot(index="seed", columns="policy", values=field)
        return (table[h.LABEL] - table[reference + " Double-DQN"]).sum()

    assert diff(data[~data.mixed], "delivered", "5O") == -1032
    assert diff(mixed[mixed.seed.isin(compact)], "fills", "5S") == -18
    assert diff(mixed[~mixed.seed.isin(compact)], "fills", "5S") == 3
    assert diff(mixed[mixed.seed == 895036], "fills", "5AB") == -2
    import json

    for path, seeds in (("horizon-holdout.js", h.FINAL_SAMPLE), ("horizon-runs.js", h.FRESH)):
        source = (publish.DOC / path).read_text(encoding="utf8")
        runs = json.loads(source.removeprefix("const cadenceRuns = ").strip().removesuffix(";"))[
            "runs"
        ]
        assert set(map(int, runs)) == set(seeds)
        final = pd.read_csv(h.OUT / "p5ac_horizon_release.csv").set_index(KEY)
        controls = pd.read_csv(h.TEST if seeds == h.FRESH else h.HOLDOUT)
        controls = controls[controls.policy == "5AB Double-DQN"].set_index(KEY)
        for seed, scene in runs.items():
            assert {"mixed", "pick", "people", "fire", "goods", "blasts"} == set(scene)
            for mode in ("mixed", "pick"):
                key = (int(seed), mode == "mixed")
                assert set(scene[mode]) == {"5AB", "5AC.13"}
                for arm, ledger in (("5AB", controls), ("5AC.13", final)):
                    results = scene[mode][arm]["results"]
                    assert results
                    for metric, value in results.items():
                        assert ledger.at[key, metric] == pytest.approx(value)
