"""Read the frozen supplementary contrast. Never simulate, fit or select a policy."""

import argparse
import csv
import gzip
import io
import itertools
from collections import defaultdict
from math import isclose, isfinite
from statistics import fmean, stdev

from .study.check import DOCS, ROOT, accounting, check, digest, get, rows


OUTPUT = ROOT / "docs/research"
KEY = ("seed", "fleet", "stress", "site")
EPS = 1e-7


def keyed(records):
    by_key = {}
    for row in records:
        key = tuple(int(row[k]) if k != "site" else row[k] for k in KEY)
        check(key not in by_key, f"Repeated input {key}")
        accounting(row)
        by_key[key] = row
    return by_key


def metrics(r):
    """Each observation is one five-day site episode. Decompose actual payment."""
    v = {k: float(x) for k, x in r.items() if k not in (*KEY, "method", "inputs", "inputs_sha256")}
    check(all(isfinite(x) and x >= 0 for x in v.values()), "Invalid measurement")
    check(v["violations"] == v["timeouts"] == 0, "Unresolved failure")
    switch_fee = 0.25 * v["switches"]
    return dict(
        cost=v["cost"],
        penalty=v["penalty"],
        switch_fee=switch_fee,
        operation_other=v["operation"] - switch_fee,
        backlog_cost=12 * v["outstanding"],
        training_cost=0.00005 * v["train_n"],
        communication_cost=0.000001 * v["bytes"],
        outstanding=v["outstanding"],
        switches=v["switches"],
        switch_pct=100 * v["switches"] / v["dispatched"],
        wait_s=v["wait_s"] / v["dispatched"],
        peak_queue=v["max_queue"],
        otif_pct=100 * v["ontime"] / v["shipments"],
        misses=v["shipments"] - v["ontime"],
        **{f"otif_{c}_pct": 100 * (1 - v["miss_" + c] / v["orders_" + c]) for c in "ABC"},
        mae_s=v["abs_error"] / v["forecasts"],
        brier=v["brier"] / v["predicted_events"],
        vetoes=v["vetoes"],
    )


def pairs():
    manifest = get("manifest.json")["files"]
    for name in ("panel.csv.gz", "time_only.csv", "ablation.json", "design.json", "runs.csv"):
        path = DOCS / name
        check(digest(path) == manifest[path.relative_to(ROOT).as_posix()], "Changed " + name)
    cfg = get("design.json")
    expected = list(
        itertools.product(
            range(cfg["holdout_first"], cfg["holdout_first"] + cfg["holdout_seeds"]),
            cfg["trucks"],
            range(len(cfg["scenarios"])),
            cfg["sites"],
        )
    )
    with gzip.open(DOCS / "panel.csv.gz", "rt", encoding="utf8", newline="") as stream:
        full = keyed(r for r in csv.DictReader(stream) if r["method"] == "full")
    time = keyed(rows("time_only.csv"))
    runs = {tuple(int(r[k]) for k in KEY[:3]): r["inputs"] for r in rows("runs.csv")}
    check(len(expected) == 4320 and set(expected) == full.keys() == time.keys(), "Unpaired")
    cohort = ("orders_A", "orders_B", "orders_C", "not_due", "faults", "updates", "bytes")
    for key in expected:
        a, b = full[key], time[key]
        check(a["inputs_sha256"] == runs[key[:3]] == b["inputs"], f"Trace mismatch {key}")
        check(all(a[k] == b[k] for k in cohort), f"Different cohort {key}")
        yield key, metrics(a), metrics(b)


def summarize(key, group):
    scope, seed, fleet, shock, site = key
    seeds = defaultdict(list)
    for k, a, b in group:
        seeds[k[0]].append(a["cost"] - b["cost"])
    gaps = [fmean(ds) for ds in seeds.values()]
    row = dict(
        scope=scope,
        seed=seed,
        fleet=fleet,
        scenario=shock,
        site=site,
        pairs=len(group),
        seeds=len(seeds),
        seeds_full_costlier=sum(d > EPS for d in gaps),
        seeds_full_cheaper=sum(d < -EPS for d in gaps),
        sd_seed_gap=stdev(gaps) if len(gaps) > 1 else "",
        pairs_full_costlier=sum(a["cost"] > b["cost"] + EPS for _, a, b in group),
        pairs_full_cheaper=sum(a["cost"] < b["cost"] - EPS for _, a, b in group),
        pairs_full_more_open=sum(a["outstanding"] > b["outstanding"] for _, a, b in group),
        pairs_time_more_open=sum(a["outstanding"] < b["outstanding"] for _, a, b in group),
    )
    for metric in group[0][1]:
        row["full_" + metric] = fmean(a[metric] for _, a, _ in group)
        row["time_only_" + metric] = fmean(b[metric] for _, _, b in group)
        row["gap_" + metric] = fmean(a[metric] - b[metric] for _, a, b in group)
    parts = (
        "penalty",
        "switch_fee",
        "operation_other",
        "backlog_cost",
        "training_cost",
        "communication_cost",
    )
    check(abs(sum(row["gap_" + k] for k in parts) - row["gap_cost"]) < EPS, "Cost decomposition")
    check(abs(fmean(gaps) - row["gap_cost"]) < EPS, "Unbalanced blocks")
    return row


def analyze():
    panels = defaultdict(list)
    scenarios = get("design.json")["scenarios"]
    for item in pairs():
        (seed, fleet, shock, site), _, _ = item
        scenario = scenarios[shock]
        for key in (
            ("all", "", "", "", ""),
            ("seed", seed, "", "", ""),
            ("fleet", "", fleet, "", ""),
            ("shock", "", "", scenario, ""),
            ("fleet_shock", "", fleet, scenario, ""),
            ("site", "", "", "", site),
            ("cell", "", fleet, scenario, site),
        ):
            panels[key].append(item)
    result = [summarize(key, panels[key]) for key in sorted(panels)]
    ablation = get("ablation.json")
    summary = result[0]
    for actual, expected in (
        (summary["full_cost"], ablation["effect"]["test"]),
        (summary["time_only_cost"], ablation["effect"]["control"]),
        (summary["gap_cost"], -ablation["effect"]["savings"]),
        (summary["sd_seed_gap"], ablation["effect"]["sd"]),
        (summary["pairs_full_more_open"], ablation["extra_backlog"]),
        (summary["seeds_full_costlier"], ablation["effect"]["losses"]),
    ):
        check(isclose(actual, expected, rel_tol=0, abs_tol=EPS), "Ablation mismatch")
    return result


def vn(x, digits=1):
    return f"{x:,.{digits}f}".translate(str.maketrans(",.", " ,"))


def table(data, fields):
    lines = []
    for r in data:
        cells = [str(r[f]) for f in fields]
        cells += [
            vn(r["gap_" + k], d)
            for k, d in (
                ("cost", 1),
                ("penalty", 1),
                ("wait_s", 1),
                ("peak_queue", 1),
                ("switches", 1),
                ("outstanding", 3),
                ("otif_pct", 3),
            )
        ]
        cells.append(str(r["seeds_full_costlier"]))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def report(data):
    def select(scope):
        return [r for r in data if r["scope"] == scope]

    g = select("all")[0]
    fleet = select("fleet")
    seeds = [r["gap_cost"] for r in select("seed")]
    share = 100 * fleet[0]["gap_cost"] * fleet[0]["pairs"] / (g["gap_cost"] * g["pairs"])
    cells = select("cell")
    worst = max(cells, key=lambda r: r["gap_cost"])
    better = min(select("site"), key=lambda r: r["gap_cost"])
    large = next(
        r for r in select("fleet_shock") if r["fleet"] == 60 and r["scenario"] == "stress20"
    )
    ci = get("ablation.json")["effect"]["ci95"]
    return f"""# Vì sao điểm kinh tế v1 thua tiêu chí thời gian?

**Đội 10 xe chiếm {vn(share)}% chênh lệch chi phí ròng** dù chỉ chiếm một phần ba số cặp. So với `time_only`, nhánh `full` tốn thêm **{vn(g["gap_cost"], 2)} điểm** trung bình cho một kho trong năm ngày. Khoản phạt trễ tăng mạnh hơn phần phí tiết kiệm được khi ít đổi lựa chọn ban đầu.

[Dữ liệu phân rã](diagnosis.csv) · [Thiết kế gốc](../orchestration/study/design.json) · [Đối chứng bổ sung](../orchestration/study/ablation.json) · [Mã kiểm tra](../../experiments/diagnose_v1.py)

## Đọc kết quả

Ở đây **Δ = full − time_only**. Δ chi phí dương nghĩa là `full` đắt hơn. Dấu đảo so với chỉ tiêu tiết kiệm của nghiên cứu gốc. Mỗi seed gộp đều 12 kho × 3 quy mô × 4 mức gián đoạn. Cả {g["seeds_full_costlier"]}/{g["seeds"]} seed có Δ dương, từ {vn(min(seeds))} đến {vn(max(seeds))} điểm. Khoảng 95% lấy mẫu lại theo seed trong đối chứng gốc, sau khi đảo dấu, là [{vn(-ci[1])} đến {vn(-ci[0])}].

Đây là chẩn đoán khám phá sau khi đã xem kết quả v1. 4.320 cặp không phải 4.320 quan sát độc lập. Xét từng cặp, `full` đắt hơn {vn(g["pairs_full_costlier"], 0)} lần, rẻ hơn {vn(g["pairs_full_cheaper"], 0)} lần và hòa {g["pairs"] - g["pairs_full_costlier"] - g["pairs_full_cheaper"]} lần trong sai số 10⁻⁷ điểm. Các ô con dùng để nhận diện nơi cần kiểm tra tiếp.

## Đối soát chi phí mỗi lượt kho

| Thành phần, điểm mô phỏng | full | time_only | Δ |
|---|---:|---:|---:|
{cost_rows(g)}

Phí chọn khác FIFO là 0,25 điểm/lần, đã tách khỏi chi phí vận hành để tránh cộng hai lần. Phí tồn là 12 điểm/pallet. Chuyến chưa tới hạn không bị phạt trễ. `full` có thêm {vn(g["gap_misses"])} chuyến trễ mỗi lượt và tồn cao hơn trong {g["pairs_full_more_open"]} cặp. Chiều ngược lại, `time_only` cũng làm tăng tồn ở {g["pairs_time_more_open"]} cặp. Kết quả không cho phép tự động thay chính sách.

## Hàng đợi và cam kết giao hàng

Trung bình trên toàn bộ cặp, `full` làm đỉnh hàng đợi cao hơn {vn(g["gap_peak_queue"])} chuyến và tồn cuối kỳ cao hơn {vn(g["gap_outstanding"])} pallet. Tỷ lệ giao đủ và đúng hạn (OTIF) là {vn(g["full_otif_pct"], 2)}% với `full` và {vn(g["time_only_otif_pct"], 2)}% với `time_only`. Mức giảm lần lượt ở ba nhóm khách A, B, C là {vn(-g["gap_otif_A_pct"], 3)}, {vn(-g["gap_otif_B_pct"], 3)} và {vn(-g["gap_otif_C_pct"], 3)} điểm phần trăm.

Phần lớn chênh lệch tập trung ở đội nhỏ. Tuy nhiên, với 60 xe và `stress20`, `full` rẻ hơn trung bình {vn(-large["gap_cost"])} điểm dù thua {large["seeds_full_costlier"]}/30 seed. Dấu của hiệu ứng chung không áp dụng cho mọi tổ hợp.

Mỗi hàng dưới đây có 360 cặp. Cột cuối đếm seed mà chi phí trung bình của `full` cao hơn trong riêng hàng đó. Cú sốc kết hợp tỷ lệ xe hỏng kỳ vọng 0/5/10/20% mỗi ca với đơn gấp và cản trở, nên không tách được riêng tác động hỏng xe.

| Xe | Kịch bản | Δ điểm | Δ phạt | Δ chờ (s) | Δ đỉnh hàng đợi | Δ đổi | Δ tồn | Δ OTIF (đpt) | Thua / 30 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
{table(select("fleet_shock"), ("fleet", "scenario"))}

Chờ tính từ lúc phát đơn tới lúc bắt đầu dùng lối, trung bình trên pallet đã điều phối trong mỗi lượt. Đỉnh hàng đợi đếm chuyến chưa phân hết pallet tại thời điểm điều phối. Đổi là lượt bỏ qua đầu hàng FIFO trước khi lấy hàng, không đo số lần hủy lệnh xe đang mang tải. OTIF là tỷ lệ chuyến đúng hạn và đủ pallet trên số chuyến đến hạn. Các tỷ lệ trong bảng là trung bình đều theo lượt, khác với gộp toàn bộ mẫu số. Đpt là điểm phần trăm.

| Kho | Δ điểm | Δ phạt | Δ chờ (s) | Δ đỉnh hàng đợi | Δ đổi | Δ tồn | Δ OTIF (đpt) | Thua / 30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{table(select("site"), ("site",))}

Ô bất lợi nhất theo trung bình 30 seed là `{worst["site"]}`, {worst["fleet"]} xe, `{worst["scenario"]}`. Chi phí tăng {vn(worst["gap_cost"])} điểm, chờ tăng {vn(worst["gap_wait_s"])} giây và OTIF giảm {vn(-worst["gap_otif_pct"], 2)} điểm phần trăm. Ngược lại, ở `{better["site"]}` tính trên mọi quy mô và cú sốc, `full` chờ lâu hơn {vn(better["gap_wait_s"])} giây nhưng rẻ hơn {vn(-better["gap_cost"])} điểm. Chờ ngắn không bảo đảm chi phí thấp cho mọi kho.

## Từ cơ chế đến giả thuyết kiểm tra

1. Hai bộ chọn nhìn tối đa tám chuyến mở. [Điểm kinh tế](../../experiments/study/plant.py) ước lượng mức tăng xác suất lỡ chuyến nếu chậm thêm nửa thời gian phục vụ, nhân biểu phí, cộng 0,006 điểm mỗi giây tuổi đơn và trừ 0,01 điểm mỗi giây đi và chờ lối. Khi nhiều chuyến đã chắc lỡ, hai xác suất cùng tiến tới 1. Lợi ích cứu chuyến tiến tới 0, còn tuổi đơn có thể giữ chuyến cũ ở đầu hàng. Chi phí chờ gây ra cho các chuyến ngoài tám ứng viên không được cộng trực tiếp vào điểm.
2. [Nhánh thời gian](../../experiments/study/ablate.py) chỉ lấy âm của dự báo thời gian đi và chờ lối. Cả hai dùng cùng quy tắc chống đổi, nhưng ngưỡng phụ thuộc độ lớn của điểm đầu hàng. Cùng hệ số chưa chắc tạo cùng mức cản. Tỷ lệ chọn khác FIFO là {vn(g["full_switch_pct"], 2)}% với `full` và {vn(g["time_only_switch_pct"], 2)}% với `time_only`. Nhật ký gộp không cho biết hai nhánh chọn cùng một mã đơn bao nhiêu lần.
3. Hai nhánh dùng cùng cơ chế học, chia sẻ tham số và phản biện. Dữ liệu đã hoàn tất đi vào các vòng học sau có thể khác do lịch phục vụ khác. MAE dự báo đi và cản trở là {vn(g["full_mae_s"], 4)} so với {vn(g["time_only_mae_s"], 4)} giây, trong khi chờ từ lúc phát đơn chênh {vn(g["gap_wait_s"])} giây. Đây là hai đại lượng khác nhau. Chưa thể quy kết thất bại cho FL hoặc riêng hàm phạt.

**Phép thử tiếp theo.** Khóa một bộ seed mới trước khi so sánh. Giữ dự báo cố định ở một nhánh đối chứng, ghi thứ hạng tám ứng viên, điểm trước và sau ngưỡng đổi, hàng đợi lối và cửa xuất. Thay từng yếu tố, kiểm lại số đơn trễ của từng khách, tồn từng cặp, thời gian tính và chi phí toàn kỳ. Dùng cả kho có dấu ngược để thử bác bỏ giả thuyết nghẽn lối. Không dùng 30 seed này để xác nhận phương án đã hiệu chỉnh.

## Tái lập

Từ gốc kho mã, chạy `python -B -m experiments.diagnose_v1 --check` để kiểm tra hai tệp, hoặc bỏ `--check` để tạo lại. Công cụ đọc [panel](../orchestration/study/panel.csv.gz) và [time_only](../orchestration/study/time_only.csv), kiểm dấu băm, cặp đầu vào, số sự cố, mẫu số từng khách, sổ chi phí và số liệu cấp seed. Không chạy mô phỏng mới.

Trong CSV, `scope` chọn một trong các mức tổng, seed, đội xe, cú sốc, đội xe × cú sốc, kho hoặc từng tổ hợp kho × đội xe × cú sốc. Không cộng các mức chồng lặp. Tiền tố `gap_` luôn lấy `full_` trừ `time_only_`. Các tỷ lệ `_pct` ghi theo phần trăm, chênh lệch theo điểm phần trăm. `sd_seed_gap` để trống nếu chỉ có một seed. Tất cả chi phí dùng đơn vị giả lập.
"""


def cost_rows(g):
    parts = (
        ("Phạt theo chuyến", "penalty"),
        ("Chọn khác FIFO", "switch_fee"),
        ("Vận hành còn lại", "operation_other"),
        ("Tồn cuối kỳ", "backlog_cost"),
        ("Huấn luyện", "training_cost"),
        ("Truyền tham số", "communication_cost"),
        ("**Tổng**", "cost"),
    )
    return "\n".join(
        f"| {name} | " + " | ".join(vn(g[p + k], 4) for p in ("full_", "time_only_", "gap_")) + " |"
        for name, k in parts
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = analyze()
    csv_text = io.StringIO()
    writer = csv.DictWriter(csv_text, fieldnames=list(data[0]), lineterminator="\n")
    writer.writeheader()
    for r in data:
        writer.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in r.items()})
    for name, body in (("diagnosis.csv", csv_text.getvalue()), ("diagnosis.md", report(data))):
        path = OUTPUT / name
        if args.check:
            check(path.read_text(encoding="utf8") == body, "Stale report " + name)
        else:
            OUTPUT.mkdir(exist_ok=True)
            path.write_text(body, encoding="utf8", newline="\n")
    print("PASS", data[0]["pairs"], "pairs", len(data), "rows")


if __name__ == "__main__":
    main()
