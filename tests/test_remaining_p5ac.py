"""5AC.25 regression, accounting, paired samples and dashboard consistency."""

import json
from experiments import east_remaining_p5ac as east
import numpy as np
import pandas as pd
import pytest

from experiments import verify_remaining_p5ac as report, final_remaining_p5ac as final
from src.planners.rl_dqn.remaining_trip import service_window

revised = report.revised
trial = report.bench.trial


@pytest.mark.parametrize(
    "primary,gap,near,time,ok",
    [
        (2, 6, 5, 1, False),
        (3, 3, 4, 1, False),
        (3, 4, 3, 8, True),
        (3, 4, 3, 9, False),
        (8, 4, 2, 11, False),
        (8, 4, 4, 11, True),
    ],
)
def test_finish_window(primary, gap, near, time, ok):
    assert service_window(primary, gap, near, time) == ok


def test_loaded_crossing():
    origin = (5, 109)
    assert not revised.north_reserve(origin, (9, 99), 5, 27, 7)
    assert revised.north_reserve(origin, (9, 99), 5, 15, 7)
    assert revised.north_reserve(origin, (9, 111), 5, 27, 7)


def test_north_incident():
    case = trial.base.training.make_case(1113170)
    first = trial.evaluate(case)
    second = revised.evaluate(case)
    assert first["metrics"]["burned"] == 1
    assert first["assignments"][:6] == second["assignments"][:6]
    assert first["assignments"][6][:3] == [21, 1, (10, 99, 1)]
    assert second["assignments"][6][:3] == [21, 1, None]
    row, _ = trial.base.audit(case, second)
    assert row["returns"] == row["departures"] == 3
    assert row["delivered"] > first["metrics"]["delivered"]
    assert row["mana_used"] < first["metrics"]["mana_used"]
    assert not any(
        row[k] for k in ["burned", "zero", "depleted", "midpoint_conflicts", "conflicts", "swaps"]
    )


@pytest.mark.parametrize("seed", [1103062, 1083120, 1113170, 1123000])
def test_saved_episode(seed):
    raw = pd.read_csv(report.path("blind" if seed in report.BLIND else "retest"))
    for row in revised.run(seed):
        actual = raw[
            (raw.seed == seed) & (raw.mixed == row["mixed"]) & (raw.policy == revised.LABEL)
        ]
        assert len(actual) == 1
        for key in report.study.reference.FIELDS:
            assert actual.iloc[0][key] == pytest.approx(row[key])


def payload(name):
    text = (report.bench.DOC / name).read_text(encoding="utf8")
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))


def test_panel():
    groups = east.data()
    panel = payload("remaining-data.js")
    table = pd.read_csv(report.path("panel"))
    assert panel["rows"] == json.loads(table.to_json(orient="records"))
    assert len(table) == (8 + 8 + 7 + 6) * 21
    assert not table.duplicated(["name", "distance", "mode", "cohort"]).any()
    for tag, frame in groups.items():
        z = table[table.cohort == tag].reset_index(drop=True)
        pd.testing.assert_frame_equal(
            z.drop(columns=["cohort"]), report.study.reference.summarize(frame), check_dtype=False
        )
        for name in ("5AC.25R", "5AC.25S", "5AC.25T"):
            arm = frame[frame.name == name]
            assert arm.departures.eq(arm.returns + arm.unfinished).all()
            assert arm.mana_used.eq(arm.active_ticks + arm.turn_cost + arm.boosts).all()
            for gap, rows in arm.groupby("distance"):
                assert 13 <= gap <= 18
                assert len(rows) == (320 if tag == "dev" else 80)
            burns = [d for d in panel["incidents"] if d["sample"] == tag and d["name"] == name]
            assert sum(row["burned"] for row in burns) == arm.burned.sum()
    for record in panel["intervals"]:
        frame = groups[record["cohort"]]
        key = record["metric"]
        sums = frame.groupby("name")[key].sum()
        assert record["delta"] == sums[record["name"]] - sums[record["control"]]
        assert record["more"] + record["less"] + record["tie"] == 240
        assert record["low"] <= record["high"]


def test_replay():
    runs = payload("remaining-b-runs.js")["runs"]
    assert set(map(int, runs)) == set(report.BLIND) | {1113170}
    raw = pd.read_csv(report.path("blind"))
    raw["name"] = raw.policy.str.split().str[0]
    raw = raw.set_index(["seed", "mixed", "name"])
    for seed in report.BLIND:
        scene = runs[str(seed)]
        assert len(scene["people"][0]) == 5
        for mode in ["pick", "mixed"]:
            assert list(scene[mode])[:2] == ["5AB", "5AC.25R"]
            assert set(scene[mode]) == set(report.ORDER)
            for name, item in scene[mode].items():
                assert len(item["robots"]) == 3
                row = raw.loc[seed, mode == "mixed", name]
                for key in ["delivered", "fills", "mana_used"]:
                    assert np.isclose(row[key], item["results"][key])
    incident = runs["1113170"]["mixed"]
    assert incident["5AC.25"]["robots"][1]["burns"]
    assert not any(b["burns"] for b in incident["5AC.25R"]["robots"])


def test_flash_crossing():
    crossing = final.monitor.crossing_open
    assert not crossing(8, 5, 6, 3, 10)
    assert crossing(8, 5, 6, 3, 4)
    assert crossing(8, 5, 10, 3, 10)
    assert crossing(8, 6, 6, 3, 10)
    assert crossing(8, 5, 6, 7, 10)


def test_cutoff_before_flash():
    c = trial.base.training.make_case(1123068, False)
    assert revised.evaluate(c)["metrics"]["burned"] == 1
    saved = final.monitor.evaluate(c)
    assert saved["safety"][0][0] < c.fire.blasts[0][0]
    metrics = saved["metrics"]
    assert metrics["burned"] == metrics["zero"] == 0
    assert metrics["departures"] == metrics["returns"] == 1
    assert metrics["empty_returns"] == 1
    assert metrics["minimum"] == 181


def test_final_scene_ledger():
    runs = payload("remaining-runs.js")["runs"]
    assert set(map(int, runs)) == set(final.FINAL) | {1113170, 1123068}
    raw = pd.read_csv(report.path("final"))
    raw["name"] = raw.policy.str.split().str[0]
    records = raw.set_index(["seed", "mixed", "name"]).to_dict("index")
    for seed in final.FINAL:
        scene = runs[str(seed)]
        for mode in ["pick", "mixed"]:
            assert list(scene[mode])[:2] == ["5AB", "5AC.25S"]
            assert set(scene[mode]) == set(final.ORDER)
            for name, item in scene[mode].items():
                row = records[seed, mode == "mixed", name]
                for key in ["delivered", "fills", "mana_used"]:
                    assert item["results"][key] == row[key]
    incident = runs["1123068"]["pick"]
    assert incident["5AC.25R"]["robots"][0]["burns"]
    assert not any(b["burns"] for b in incident["5AC.25S"]["robots"])


@pytest.mark.parametrize("seed,mixed", [(1133064, False), (1133166, True)])
def test_east(seed, mixed):
    c = trial.base.training.make_case(seed, mixed)
    before = final.monitor.evaluate(c)
    assert before["metrics"]["burned"] == 1
    z = east.evaluate(c)
    row, _ = trial.base.audit(c, z)
    assert row["departures"] == row["returns"] > 0
    assert not any(
        row[k] for k in ["burned", "zero", "depleted", "midpoint_conflicts", "conflicts", "swaps"]
    )
    scene = payload("remaining-east.js")["runs"][str(seed)]["mixed" if mixed else "pick"]
    assert scene["5AC.25T"]["results"]["mana_used"] == row["mana_used"]
    assert any(b["burns"] for b in scene["5AC.25S"]["robots"])
    assert not any(b["burns"] for b in scene["5AC.25T"]["robots"])
