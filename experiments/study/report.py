"""Render offline Vietnamese scorecards and the 60-round learning curves."""

from html import escape
from .check import DOCS, get, rows, verify_study
import json


def number(x, decimals=0):
    return f"{float(x):,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def table(head, data):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join(f'<th scope="col">{escape(s)}</th>' for s in head.split("|"))
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in row) + "</tr>"
            for row in data
        )
        + "</tbody></table></div>"
    )


def curves():
    data = [r for r in rows("convergence.csv") if r["method"] == "full"]
    colors = ["#a6471d", "#586880", "#007566"]
    series = ["candidate_loss", "local_loss", "active_loss"]
    values = [float(r[k]) for r in data for k in series]
    lo = min(values) - 0.0002
    hi = max(values) + 0.0002

    def x(i):
        return 86 + 790 * i / 59

    def y(v):
        return 24 + 224 * (hi - v) / (hi - lo)

    svg = [
        '<svg viewBox="0 0 900 304" role="img" aria-label="Tổn thất kiểm tra qua 60 vòng. Đề xuất trước cổng cao hơn mô hình tại chỗ ở cuối kỳ.">'
    ]
    for i in range(5):
        v = lo + (hi - lo) * i / 4
        svg.append(
            f'<path d="M86 {y(v)} H876" stroke="#d2dddf"/><text x="74" y="{y(v) + 5}" text-anchor="end">{number(v, 4)}</text>'
        )
    for i in (1, 10, 20, 30, 40, 50, 60):
        svg.append(f'<text x="{x(i - 1)}" y="273" text-anchor="middle">{i}</text>')
    for j, k in enumerate(series):
        pts = " ".join(f"{x(i):.1f},{y(float(r[k])):.2f}" for i, r in enumerate(data))
        dash = ["", "6 4", ""][j]
        svg.append(
            f'<polyline points="{pts}" fill="none" stroke="{colors[j]}" stroke-width="2.4" stroke-dasharray="{dash}"/>'
        )
    svg.append('<text x="485" y="299" text-anchor="middle">Vòng đồng bộ · mỗi 2 giờ</text></svg>')
    return "".join(svg)


def render():
    panel = get("inference.json")
    transfer = get("commissioning.json")["controls"]["local"]
    stats = panel["comparisons"]
    labels = dict(
        fifo="FIFO",
        edf="Hạn sớm nhất",
        fedavg="FedAvg",
        distance="Thời gian thuần, dự báo cố định",
        physical="Dự báo vật lý",
        local="Không FL",
        no_critic="Không Critic",
        pallet="Pallet và local",
        fed_pallet="Pallet và FL",
        no_hysteresis="Không chống đổi",
        no_interrupt="Cập nhật mỗi 120 giây",
    )

    def comparison(k, v):
        lower, upper = v["ci95"]
        return [
            labels[k],
            number(v["control"]) + " ± " + number(v["control_sd"]),
            number(v["savings"]),
            f"{number(lower)} … {number(upper)}",
            "< 0,001" if v["p_holm"] < 0.001 else number(v["p_holm"], 3),
            str(panel["guardrails"][k]["extra_backlog_pairs"]),
        ]

    estimates = table(
        "Đối chứng|Điểm ± SD|Tiết kiệm|CI 95%|p Holm|Cặp tăng tồn",
        [comparison(k, stats[k]) for k in labels],
    )
    cells = [r for r in rows("cells.csv") if r["method"] == "full"]
    stress = table(
        "Đội xe|Bình thường|5% · ×1,5|10% · ×2|20% · ×3",
        [
            [str(n) + " xe"]
            + [number(float(r["otif"]) * 100, 2) + "%" for r in cells if int(r["fleet"]) == n]
            for n in (10, 30, 60)
        ],
    )
    sites = table(
        "Kho đích|Tiết kiệm so local|Kết quả trung bình",
        [
            (site, number(v, 2), "Chi phí tăng" if v < 0 else "Chi phí giảm")
            for site, v in zip(get("design.json")["sites"], transfer["sites_savings"], strict=True)
        ],
    )
    scale = list(rows("scale.csv"))

    def size(n):
        s = [r for r in scale if r["case"] == "anchor" and int(r["fleet"]) == n]
        return [
            n,
            number(min(float(r["completions"]) for r in s)),
            number(max(float(r["max_queue"]) for r in s)),
            number(max(float(r["p99_ms"]) for r in s) * 1000, 1),
            "Đạt mẫu" if all(r["mechanics"] == "supported" for r in s) else "Thiếu công suất",
        ]

    capacity = table(
        "Xe|Ít nhất hoàn tất|Hàng chờ đỉnh|p99 lớn nhất (µs)|Phạm vi",
        [size(n) for n in (5, 10, 15, 30, 50, 60, 100, 200)],
    )
    return f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>COSH202 · Kiểm chứng R07–R10</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f5;color:#153244;font:16px/1.58 system-ui,sans-serif}}
main{{max-width:1060px;margin:auto;padding:30px 20px 60px}}h1,h2{{line-height:1.22;letter-spacing:-.03em}}
h1{{font-size:clamp(30px,5vw,48px);margin:.4em 0}}h2{{margin-top:0}}header,section{{padding:clamp(18px,4vw,38px);border-radius:14px}}
header{{background:#123448;color:white}}header p{{max-width:740px}}small{{letter-spacing:.09em;font-weight:650;color:#91e1d0}}
nav{{display:flex;flex-wrap:wrap;gap:18px;padding:16px 0}}a{{color:#00685b;font-weight:600;text-underline-offset:3px}}
section{{background:white;border:1px solid #dce6e6;margin-bottom:18px}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 11px;text-align:right;border-bottom:1px solid #deebec}}tr>:first-child{{text-align:left}}th{{background:#edf5f3}}
aside{{padding:12px 16px;background:#fff4e6;border-left:4px solid #ac551b}}svg{{width:100%;min-width:565px}}text{{font:15px system-ui;fill:#385666}}
p:last-child{{margin-bottom:0}}@media print{{main{{padding:0}}section{{break-inside:avoid}}nav{{display:none}}header{{color:#123448;background:white}}}}
</style><main><header><small>COSH202 &nbsp; / &nbsp; NGHIÊN CỨU MÔ PHỎNG &nbsp; / &nbsp; R07–R10</small>
<h1>Giữ B1 và học tại từng kho</h1><p>B3 v3 giảm chi phí khi xe hỏng. Lợi ích trung bình chỉ đạt 0,047%. Chưa đủ căn cứ thay chính sách hoặc triển khai FL.</p>
<b>12 kho &nbsp; · &nbsp; 30 seed &nbsp; · &nbsp; 5 ngày &nbsp; · &nbsp; 51.840 lượt</b></header>
<nav><a href="#r07">B3 và B1</a><a href="#full">Đối chứng</a><a href="#stress">Sự cố</a><a href="#fl">60 vòng FL</a><a href="#capacity">Quy mô</a><a href="README.md">Phương pháp</a></nav>
<section id="r07"><h2>R07 · B3 có lợi khi xe hỏng</h2>
<p>360 cặp giữ ngoài theo 120 ngày. B1 đạt 89,917 điểm, B3 đạt 89,875. Mỗi ngày lấy trung bình ba kịch bản. Tiết kiệm 0,04199 điểm, CI 95% từ 0,03127 đến 0,05319. Có 41 ngày thắng, 79 hòa, 0 thua.</p>
<p>Bình thường và tắc VNA đều hòa. Khi xe hỏng, B3 tiết kiệm 0,12597 điểm mỗi ca. OTIF và tồn giữ nguyên. Số lần giải phóng tăng từ 0,72 lên 0,82. <a href="confirmation/paired.csv">Dữ liệu R07</a></p>
<aside>Qua ngưỡng nghiên cứu. Chưa vượt 3% để thăng cấp. R07 dùng ba xe và bộ điều phối theo chuyển động. Các bảng tiếp theo dùng mô phỏng tài nguyên riêng.</aside></section>
<section id="full"><h2>Hệ đầy đủ thắng FIFO, chưa vượt học tại chỗ</h2>
<p>653.014 ± 7.533 điểm mỗi kho trong 5 ngày. Tiết kiệm bằng chi phí đối chứng trừ hệ đầy đủ. Số âm nghĩa là hệ đầy đủ tốn hơn. SD và CI dùng 30 seed ghép cặp.</p>
{estimates}
<p>Thêm đối chứng sau phân tích, chỉ đổi mục tiêu sang thời gian di chuyển và chờ. Hệ đầy đủ tốn thêm 28.028 điểm và thua cả 30 seed. Số lần chọn khác FIFO giảm từ 3.575 xuống 1.317. <a href="ablation.json">Chi tiết bổ sung</a></p>
<a href="inference.json">Kiểm định và điều kiện bác bỏ</a> · <a href="seed_means.csv">30 seed</a> · <a href="panel.csv.gz">Bảng gốc nén</a></section>
<section id="stress"><h2>Đội 10 xe có tỷ lệ giao đúng hạn thấp nhất</h2>
<p>Tỷ lệ giao đủ và đúng hạn của hệ đầy đủ. Mỗi ô gồm 360 lượt. Các mức kết hợp tỷ lệ xe gặp sự cố mỗi ca và hệ số xác suất đơn gấp.</p>{stress}
<p>Ở mức 20%, đội 10 xe chỉ giao đúng và đủ 37,70%. Việc đạt số pallet hoàn tất không bảo đảm SLA. <a href="cells.csv">Tất cả kịch bản</a></p></section>
<section id="fl"><h2>R08–R09 · Dự báo tốt hơn chưa đủ để chuyển giao</h2>
<p>R08 sau 20 ca, 7/12 kho qua kiểm tra shadow. Sai số tuyệt đối trung bình giảm từ 19,12 còn 14,23 giây. Năm kho giữ dự báo vật lý. <a href="calibration.csv">Hiệu chuẩn</a></p>
<h3>Diễn biến tổn thất dự báo của hệ đầy đủ</h3>
<b style="color:#a6471d">━ Đề xuất</b> &nbsp; <b style="color:#586880">┄ Tại chỗ</b> &nbsp; <b style="color:#007566">━ Sau kiểm tra</b>
<div class="scroll">{curves()}</div>
<p>Giá trị thấp hơn tốt hơn. Đây là dữ liệu duyệt cùng vòng, trục đứng đã thu hẹp. Không suy ra hội tụ trên dữ liệu tương lai. Critic chặn 205.190/259.200 đề xuất. <a href="convergence.csv">Dữ liệu 60 vòng</a></p>
<h3>Luân phiên giữ ngoài từng kho</h3><p>Thí nghiệm độc lập gồm 10 seed mới, 80 vòng, 20 ca. Năm kho thiệt khi cá nhân hóa. CI 95% của lợi ích trung bình chứa 0.</p>{sites}
<p><a href="commissioning.md">Quyết định chuyển giao</a> · <a href="transfer.csv">480 lượt</a></p></section>
<section id="capacity"><h2>R10 · Kiểm tra công suất trên một bố trí neo</h2>{capacity}
<p>40 lượt mỗi mức. p99 chỉ đo bước lựa chọn đã biên dịch. Hàng chờ tính theo chuyến còn pallet chưa phân. Thử riêng 16 cấu hình ngành với 10 hoặc 60 xe. <a href="scale.csv">640 phép thử</a> · <a href="case_coverage.json">Phạm vi</a></p>
<aside>Nguồn <a href="https://archive.ics.uci.edu/dataset/352/online+retail">UCI Online Retail</a> chỉ hiệu chuẩn nhịp đơn. Điểm chi phí, kho, xe, sự cố và pin đều giả lập. <a href="pilot_review.md">R12 chưa mở thử tại cơ sở</a>.</aside></section></main></html>"""


if __name__ == "__main__":
    verify_study(json.loads((DOCS.parent / "case_backlog.json").read_bytes()))
    (DOCS / "index.html").write_bytes(render().encode())
