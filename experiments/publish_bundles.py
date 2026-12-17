"""Validate and export matched replay pairs and audited metrics from 5T onward."""

import json
import pandas as pd


def publish(d, check, ab, web, stress, *, stage, audit_path, prefix, selected):
    DEV, HOLDOUT, STRESS = stage.DEV, stage.HOLDOUT, stage.STRESS
    POLICIES, KEY, POLICY = stage.POLICIES, stage.KEY, stage.POLICY
    overview = stage.overview
    ROOT, REPLAY, prev, HP, PAIR, TRIPS = (
        stage.ROOT,
        stage.REPLAY,
        stage.prev,
        stage.HP,
        stage.PAIR,
        stage.TRIPS,
    )
    for frame, seeds in ((d, DEV), (check, HOLDOUT), (stress, STRESS)):
        assert set(frame.seed) == set(seeds)
        assert set(frame.policy) == POLICIES
        assert not frame.duplicated(KEY).any() and len(frame) == 8 * len(seeds)
        assert frame.groupby(KEY[:-1]).distance.nunique().eq(1).all()
        assert (
            not frame.loc[frame.policy == POLICY, ["burned", "depleted", "zero"]].to_numpy().any()
        ), "Investigate safety failures before refreshing the dashboard"

    inspected = pd.read_csv(audit_path)
    assert set(inspected.seed) == set(HOLDOUT) and len(inspected) == 2 * len(HOLDOUT)
    assert not inspected[["conflicts", "swaps"]].to_numpy().any()
    summary = overview(d, check, stress)
    cols = (
        KEY
        + TRIPS
        + [
            "robots",
            "width",
            "fire",
            "distance",
            "delivered",
            "fills",
            "total",
            "burned",
            "zero",
            "minimum",
            "idle",
            "mana_used",
        ]
    )
    for m, mode in [(True, "mixed"), (False, "pick")]:
        source = (ROOT / f"docs/gate-{mode}.js").read_text(encoding="utf8")
        scene = json.loads(source.split("=", 1)[1].strip().rstrip(";"))["scene"]
        scene["config"].update(seeds=len(REPLAY), fires=["near"])
        scene.update(
            policies=[prev.POLICY, POLICY], selected=selected, episodes=HP["episodes"], buffer=22
        )
        cases = scene["maps"][0]["cases"] = []
        base, new = {}, {}
        for mixed, s, a, b in web:
            if mixed != m:
                continue
            cases.append(s)
            k = f"120/near/{s['seed']}/3"
            base[k], new[k] = a, b
        example = max(
            (r["metrics"] for r in new.values()),
            key=lambda r: (
                bool(r["delivered"] and (r["fills"] or not m)),
                bool(r["reroutes"] and r["multi"] and new[f"120/near/{r['seed']}/3"]["bundlesS"]),
                r["reroutes"],
                r["delivered"],
            ),
        )
        assert len(new) == len(REPLAY)
        reference = d.set_index(KEY)
        for replay in [*base.values(), *new.values()]:
            r = replay["metrics"]
            entry = reference.loc[tuple(r[k] for k in KEY)]
            assert all(
                entry[k] == r[k]
                for k in ["delivered", "fills", "mana_used", "burned", "minimum", "total"]
            )
        data = dict(
            scene=scene,
            example=example["seed"],
            holdout=len(HOLDOUT),
            stress=len(STRESS),
            independentNote=f"Seed {HOLDOUT[0]}–{HOLDOUT[-1]} được giữ riêng. Không dùng các ca này để học hay điều chỉnh luật. Kết quả an toàn chỉ áp dụng cho mô phỏng đã chạy.",
            policy=POLICY,
            audit=inspected.groupby("mixed", as_index=False)[
                ["conflicts", "swaps", "planned", "followed", "completed"]
            ]
            .sum()
            .to_dict("records"),
            runs=new,
            baseline=dict(policy=prev.POLICY, runs=base),
            interval=HP.get("interval", 10),
            episodes=HP["episodes"],
            selected=selected,
            overview=[r for r in summary if r["policy"] in PAIR],
            history=[r for r in summary if r["policy"] not in PAIR],
            network=ab.groupby(["mixed", "policy"], as_index=False)[
                ["delivered", "fills", "mana_used"]
            ]
            .mean()
            .to_dict("records"),
            archive=d.loc[
                (d.mixed == m) & ~d.seed.isin(REPLAY) & d.policy.isin(PAIR), cols
            ].to_dict("records"),
            unseen=check.loc[(check.mixed == m) & check.policy.isin(PAIR), cols].to_dict("records"),
        )
        if "accepted" in inspected:
            data["admissionAudit"] = inspected.groupby("mixed",as_index=False)[
                ["accepted","fulfilled","high","high_done","low","low_done"]
            ].sum().to_dict("records")
        if "extensions" in inspected:
            data["finishAudit"] = inspected.groupby("mixed", as_index=False)[
                ["extensions","retained","served","productive","recalls","recalls_5v"]
            ].sum().to_dict("records")
        if "predictions" in inspected:
            data["forecastAudit"] = inspected.groupby("mixed", as_index=False)[
                ["predictions", "early_fire", "blocked_path"]
            ].sum().to_dict("records")
        js = json.dumps(data, allow_nan=False, separators=(",", ":"))
        outfile = ROOT / f"docs/{prefix}-{mode}.js"
        temp = outfile.with_suffix(".js.tmp")
        temp.write_text(f"const gateData = {js};\n", encoding="utf8")
        temp.replace(outfile)
