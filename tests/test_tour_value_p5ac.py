"""Check the rolling 5AC.24 policy against the same scenarios and frozen start."""

from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from experiments import tour_value_p5ac as study
from src.planners.rl_dqn.tour_value import clear_east, wide_lane, TourValue, N_EXTRA

fit = study.fit


@pytest.mark.parametrize(
    "face,gap,allowed",
    [((10, 115), 7, True), ((10, 115), 6, False), ((9, 115), 9, False), ((10, 108), 11, False)],
)
def test_lane(face, gap, allowed):
    assert wide_lane((9, 109), face, gap) == allowed


def test_escape_reserve(monkeypatch):
    from src.planners.rl_dqn import tour_value

    point = (20, 116)
    monkeypatch.setattr(tour_value, "straight", lambda *args: (None, None, [point]))
    r = SimpleNamespace(
        home={point: 23},
        origin=(4, 106),
        gap=11,
        door=13,
        tick=8,
        danger=set(),
        distance_to_fire=lambda _: 10,
        grid=None,
        position=None,
        heading=None,
        rack_gap=10,
        limit_cell=lambda _: 20,
        safe_time=lambda _: 8,
        exit=(0, 119),
    )
    assert clear_east(r, point, 1)
    r.safe_time = lambda _: 2
    assert not clear_east(r, point, 1)
    r.safe_time = lambda _: 8
    r.case = SimpleNamespace(goods=[(3, 115)])
    r.rack_gap = 4
    assert not clear_east(r, point, 1)
    r.rack_gap = 10
    r.danger = {point}
    assert not clear_east(r, point, 1)


def test_expansion():
    old = fit.warm.models()["assignment"]
    warm = study.before()["assignment"]
    data = np.random.default_rng(13).normal(size=(10, 288))
    np.testing.assert_allclose(warm.scores(data), old.scores(data[:, :-N_EXTRA]))
    assert (warm.online[0][-N_EXTRA:] == 0).all()
    assert np.all(np.linalg.norm(fit.models()["assignment"].online[0][-N_EXTRA:], axis=1) > 0)
    for key, model in fit.models().items():
        assert not np.array_equal(model.online[0], study.before()[key].online[0])


def test_selection():
    study.check_split()
    settings = fit.settings()
    d = pd.read_csv(study.path("training"))
    assert d.seed.to_list() == list(
        range(settings["train_start"], settings["train_start"] + settings["episodes"])
    )
    valid = pd.read_csv(study.path("validation"))
    assert not valid.duplicated(["seed", "mixed", "episode"]).any()
    assert set(valid.seed) == set(
        range(
            settings["validation_start"],
            settings["validation_start"] + settings["validation_seeds"],
        )
    )
    assert len(valid) == 2 * settings["validation_seeds"] * 4
    best = fit.rank(valid).index[0]
    for mixed in (True, False):
        c = study.base.training.make_case(settings["validation_start"], mixed)
        actual = study.evaluate(c)["metrics"]
        expected = valid[
            (valid.episode == best) & (valid.seed == c.seed) & (valid.mixed == mixed)
        ].iloc[0]
        for key in ["delivered", "fills", "mana_used", "burned", "empty_returns", "zero"]:
            assert expected[key] == actual[key]


def test_reward():
    r = SimpleNamespace(
        busy=6,
        turn_cost=1.5,
        boosts=[],
        delivered=0,
        filled=0,
        extra_units=0,
        relay_units=0,
        mode="go",
        empty_count=0,
    )
    agent = TourValue()
    base = agent.reward_state(r)
    r.boosts = [1]
    assert agent.reward_state(r) == base - 59
    r.relay_units = 1
    assert agent.reward_state(r) == base + 41
    r.mode = "burn"
    assert agent.reward_state(r) < base - 39000


def test_replay():
    data = pd.read_csv(study.path("dev"))
    for seed in [study.PILOT[0], study.REVIEW[0]]:
        for row in study.run(seed):
            saved = data[
                (data.seed == seed) & (data.mixed == row["mixed"]) & (data.policy == row["policy"])
            ]
            assert len(saved) == 1
            for key in study.reference.FIELDS:
                assert row[key] == pytest.approx(saved.iloc[0][key])


def test_comparisons():
    data = pd.read_csv(study.path("comparison"))
    assert len(data) == (7 + 6 + 6) * 3 * 7
    assert not data.duplicated(["cohort", "mode", "distance", "name"]).any()
    for group, n in [("pilot", 240), ("review", 720), ("dev", 960)]:
        z = data[(data["mode"] == "both") & (data.cohort == group)]
        assert z[z.distance == "all"].runs.eq(n * 2).all()
        assert z[z.distance != "all"].runs.eq(n // 3).all()
        assert ("5AC.24-before" in z.name.values) == (group == "pilot")


def test_loaded_guard():
    from experiments.guard_tour_value_p5ac import detour_allowed

    args = ((7, 109), 119, 9, 3, [(2, 111), (4, 111)], (27, 116))
    assert not detour_allowed(*args, 30)
    assert detour_allowed(*args, 12)
    assert not detour_allowed((5, 111), 119, 7, 8, [(10, 115)], (20, 108), 32)


@pytest.mark.parametrize("seed", [1103062, 1083120])
def test_late_extension_regression(seed):
    from experiments import guard_tour_value_p5ac as revised

    case = study.base.training.make_case(seed, False)
    assert study.evaluate(case)["metrics"]["burned"] == 1
    row, _ = study.base.audit(case, revised.evaluate(case))
    assert row["departures"] == row["returns"] > 0
    assert row["delivered"] > 0
    assert all(
        row[k] == 0
        for k in ["burned", "zero", "depleted", "conflicts", "swaps", "midpoint_conflicts"]
    )


def test_panel():
    import json
    from experiments import publish_tour_value_p5ac as pub

    data = json.loads(
        (pub.DOC / "tour-value-data.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )
    table = pd.read_csv(study.path("panel"))
    assert data["rows"] == json.loads(table.to_json(orient="records"))
    assert len(table) == (7 + 7 + 8) * 21
    assert len(data["incidents"]) >= 3
    for name, tag in [("5AC.24", "dev"), ("5AC.24R", "revised")]:
        raw = pd.read_csv(study.path(tag))
        raw = raw[raw.policy.str.split().str[0] == name]
        assert len(raw) == 1920 and not raw.duplicated(["seed", "mixed"]).any()
        assert raw.seed.nunique() == 960
        assert raw.returns.add(raw.unfinished).eq(raw.departures).all()
        take = table[
            (table.name == name)
            & (table.cohort == "dev")
            & (table.distance == "all")
            & (table["mode"] == "both")
        ]
        for key in study.reference.FIELDS:
            assert raw[key].sum() == pytest.approx(take.iloc[0][key])
