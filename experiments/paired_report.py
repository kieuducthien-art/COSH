"""Render the two checked R07 releases as a self-contained, script-free review."""

import csv
from html import escape
from pathlib import Path
from collections import defaultdict

from .verify_paired import verify
from .paired_shipments import PROTOCOL


def fmt(value):
    return f"{float(value):.3f}".replace(".", ",")


def section(folder, title, ident):
    report = verify(folder)
    pairs = defaultdict(dict)
    with (folder / "paired.csv").open(encoding="utf8", newline="") as source:
        for r in csv.DictReader(source):
            if r["split"] == "holdout":
                pairs[(int(r["day"]), r["shock"])][r["arm"]] = r
    labels = {"normal": "Bình thường", "failure": "Hỏng xe", "vna": "Khóa VNA"}
    rows = []
    for (day, shock), pair in sorted(pairs.items()):
        a, b = pair["B1"], pair["B3"]
        delta = float(a["cost"]) - float(b["cost"])
        changed = delta != 0 or any(a[k] != b[k] for k in ("otif_A", "otif_B", "outstanding"))

        def compare(k):
            x, y = int(a[k]), int(b[k])
            return str(x) if x == y else f"<strong>{x} → {y}</strong>"

        rows.append(
            f'<tr class="{"change" if changed else "same"}"><td>{day}</td><td>{labels[shock]}</td><td>{fmt(a["cost"])}</td><td>{fmt(b["cost"])}</td><td>{fmt(delta)}</td><td>{compare("outstanding")}</td><td>{compare("otif_A")}</td><td>{compare("otif_B")}</td></tr>'
        )
    cards = []
    for arm, label in (("B1", "Mốc theo pallet"), ("B3", title)):
        x = report["arms"][arm]
        bars = ""
        for customer in ("A", "B"):
            value = x["otif_" + customer] * 100
            bars += f"<div>Khách {customer} <b>{value:.1f}%</b></div>".replace(".", ",")
            bars += f'<div class="track"><div style="width:{value:.4f}%"></div></div>'
        cards.append(
            f"<article><small>{label}</small><h3>{fmt(x['cost'])} <em>/ ca</em></h3>{bars}<p>Tồn {fmt(x['outstanding'])} pallet/ca · p99 {fmt(x['p99_ms'])} ms</p></article>"
        )
    lo, hi = report["ci95"]
    reasons = {
        "lower_bound": "Cận dưới chưa dương",
        "extra_backlog": "Tồn tăng trong ít nhất một cặp",
        "service_otif_B": "OTIF của B giảm",
    }
    flags = " · ".join(escape(reasons.get(k, k)) for k in report["blockers"])
    return f"""<section><small>Đợt {ident} · {report["clusters"]} ngày · {report["pairs"]} cặp</small>
    <h2>{title}</h2><div class="cards">{"".join(cards)}</div>
    <p class="result">Tiết kiệm <b>{fmt(report["savings"])}</b> / ca &nbsp; · &nbsp; Khoảng 95% [{fmt(lo)}, {fmt(hi)}]<br>{flags}</p>
    <details><summary>Xem các cặp ca · Đợt {ident}</summary>
    <p>Cột tồn và OTIF ghi mốc → thử nghiệm khi có thay đổi. OTIF bằng 1 khi giao đúng hạn và đủ hàng, bằng 0 khi không đạt.</p>
    <input type="checkbox" id="c{ident}"><label for="c{ident}"> Chỉ hiện thay đổi về chi phí, tồn hoặc OTIF</label>
    <div class="scroll"><table><thead><tr><th>Ngày</th><th>Biến cố</th><th>Mốc</th><th>Thử</th><th>Tiết kiệm</th><th>Tồn</th><th>OTIF A</th><th>OTIF B</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
    <p class="empty">Không có cặp nào thay đổi.</p></div></details></section>"""


STYLE = """
*{box-sizing:border-box}body{background:#f6f5ef;color:#193838;font:16px/1.55 system-ui,sans-serif;margin:auto;max-width:1020px;padding:36px 5%;font-variant-numeric:tabular-nums}
header,section{border-bottom:1px solid #c5d2ca;padding:22px 0}h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(30px,5vw,49px);line-height:1.14;letter-spacing:-1px}small{font-weight:700;letter-spacing:1.4px;text-transform:uppercase;color:#356561}h3{font-size:32px}em{font-size:16px;font-style:normal;font-weight:400}.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}
article{background:#fff;padding:20px;border-radius:9px;border:1px solid #d7e2dc}article b{float:right}article p{font-size:14px;margin-bottom:0}.track{background:#e7eeea;margin:5px 0 14px;border-radius:5px;overflow:hidden}.track div{height:10px;background:#227368}article+article .track div{background:#3467a4}.result{background:#153f3d;color:white;padding:16px 19px;margin:14px 0;border-radius:8px}.result b{color:#ffdb88}summary,label{cursor:pointer}summary{font-weight:bold}details p{margin:12px 0}.scroll{overflow:auto;max-height:420px}table{background:white;border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}th,td{padding:9px;text-align:right;border-bottom:1px solid #e3e5df}th{position:sticky;top:0;background:#e1eae4}td:nth-child(2),th:nth-child(2){text-align:left}strong{color:#933c22}input:checked~div .same,.empty{display:none}input:checked~div:not(:has(.change)) .empty{display:block}footer{margin-top:24px}a{color:#175b50}@media(max-width:680px){.cards{grid-template-columns:1fr}}
"""


def render(dest: Path):
    root = PROTOCOL.parent
    body = section(root, "Theo chuyến", 1) + section(
        root / "sensitivity", "Theo chuyến có bảo vệ từng khách", 2
    )
    dest.write_text(
        f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>COSH202 · Đối chứng R07</title><style>{STYLE}</style>
    <header><small>COSH202 · R07 · Mô phỏng ba xe</small><h1>Giữ cách tính theo pallet</h1>
    <p>Chi phí trung bình chưa giảm. Trong đợt đầu, tỷ lệ giao đúng và đủ (OTIF) của A tăng trong khi B giảm. Đợt hai thử thêm điều kiện bảo vệ khách trên các ngày mới. Chỉ so hai cột trong cùng một đợt.</p>
    <p>Ngày 71003, ca bình thường có cùng chi phí ở cả hai nhánh. Cách tính theo chuyến chuyển phần giao trễ hoặc thiếu từ A sang B. Mở bảng để kiểm tra từng khách.</p></header>
    {body}<footer>Đơn vị chi phí mô phỏng. Tiết kiệm bằng chi phí mốc trừ chi phí thử. Khoảng 95% lấy mẫu lại theo ngày, 5.000 lần. <a href="evidence/R07/decision.md">Biên bản</a> · <a href="evidence/R07/paired.csv">CSV gốc</a> · <a href="evidence/R07/sensitivity/paired.csv">CSV đợt hai</a></footer></html>""",
        encoding="utf8",
    )


if __name__ == "__main__":
    render(PROTOCOL.parents[2] / "R07.html")
