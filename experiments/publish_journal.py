"""Render NHAT_KY.md for Pages with python -m experiments.publish_journal (markdown-it-py)."""
import csv
import json
from collections import Counter
from pathlib import Path
import re

from markdown_it import MarkdownIt

from experiments.journal_results import results

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/kieuducthien-art/COSH/blob/main/"
SITE = "https://kieuducthien-art.github.io/COSH/"


# Each CSV belongs to one family. Match the most specific suffix first:
# a retest_events file is an event log, not another set of evaluation runs.
FAMILIES = [
    ("Huấn luyện", r"training"),
    ("Kiểm định và hiệu chỉnh", r"validation|calibration"),
    ("Bộ thử và kho mới", r"holdout|independent|unseen|fresh|blind|external|test"),
    ("Hồi quy và chạy lại", r"regressions?|recheck|retest|revised|check|known"),
    ("Đơn, chuyến và sự kiện", r"events|orders|chains|transfers|departures|turns"),
    ("Đối chứng và tổng hợp", r"paired|comparison|controls?|ablation|frozen|untrained|baseline|intervals|summary|panel|audit|effects|pooled"),
    ("Lựa chọn và dự báo", r"selection|choices|fit|predictions|ceiling|relaxation"),
    ("Kết quả chạy khác", r".*"),
]
GROUPS = ["Tầng 1 – 5B", "5C – 5O", "5P – 5AB", "5AC và các bản tiếp theo"]
FIELDS = {
    "width": ("Kích thước kho", {"60": "60 × 30", "120": "120 × 60"}),
    "robots": ("Quy mô đội", {"1": "Một xe", "3": "Ba xe"}),
    "mixed": ("Nhiệm vụ", {"False": "Chỉ lấy", "True": "Lấy kèm fill"}),
    "fire": ("Lửa so với cửa", {"near": "Gần", "far": "Xa"}),
}


def file_group(stem):
    if stem.startswith("p5ac_"):
        return 3
    if re.match(r"p5(?:[p-z]|aa|ab)_", stem):
        return 2
    if re.match(r"p5[c-o]_", stem):
        return 1
    return 0


def inventory(folder):
    files = []
    for path in sorted(folder.glob("*.csv")):
        kind = next(i for i, (_, pattern) in enumerate(FAMILIES)
                    if re.search(rf"_(?:{pattern})$", path.stem) or pattern == ".*")
        counts = {}
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader)
            if kind == 0:
                rows = [row for row in reader if row]
                size = len(rows)
                for key, (_, labels) in FIELDS.items():
                    idx = header.index(key) if key in header else None
                    totals = Counter(row[idx] for row in rows) if idx is not None else Counter()
                    values = [totals[item] for item in labels]
                    counts[key] = values + [size - sum(values)]
            else:
                size = sum(1 for row in reader if row)
        files.append([path.name, file_group(path.stem), kind, size, counts])
    return {
        "files": files, "groups": GROUPS, "repo": REPO + "results/",
        "kinds": [label for label, _ in FAMILIES],
        "fields": {key: [title, *labels.values(), "Chưa ghi"] for key, (title, labels) in FIELDS.items()},
    }


COMPARISON = """
<section id="ket-qua" aria-labelledby="trend-title">
<div class="trend-heading">
<h2 id="trend-title">So sánh thuật toán theo thời gian</h2>
<div class="trend-pager"><a href="#xep-hang">Xếp hạng ↓</a><button type="button" id="tr-reset">Đặt lại</button></div>
</div>
<p>Mỗi mốc là một phiên bản theo thứ tự nhật ký. Đường đối chứng chỉ hiện khi hai thuật toán chạy trên cùng tập kịch bản tại mốc đó.</p>
<div class="trend-filters">
<label>Loại dữ liệu<select id="tr-split">
<option value="fresh">Kho mới · lần thử đầu</option>
<option value="known">Bộ chính và phát triển</option>
<option value="replay">Hồi quy và chạy lại</option>
<option value="train">Huấn luyện</option>
<option value="validation">Kiểm định</option>
</select></label>
<label>Từ phiên bản<select id="tr-start"></select></label>
<label>Đến phiên bản<select id="tr-end"></select></label>
<label>Đối chứng<select id="tr-ref"></select></label>
<label>Chế độ<select id="tr-mode">
<option value="all">Tất cả</option><option value="pick">Chỉ lấy</option><option value="mixed">Lấy kèm fill</option>
</select></label>
<label>Cách tính<select id="tr-scale">
<option value="rate">Trên 100 lượt</option><option value="sum">Tổng số</option></select></label>
<label>Xe cạn pin<select id="tr-battery">
<option value="zero">Chạm 0 mana</option><option value="depleted">Dừng vì thiếu pin</option></select></label>
</div>
<div class="trend-key"><strong id="tr-count"></strong><span>Phiên bản tại mỗi mốc</span><span id="tr-base"></span></div>
<div id="tr-charts"></div>
<div id="tr-match" class="trend-detail" tabindex="-1">
<div class="trend-heading"><h3>Đối chiếu cùng kịch bản</h3>
<div class="trend-pager"><button id="tr-prev" aria-label="Phiên bản trước">←</button>
<label>Phiên bản <select id="tr-point"></select></label>
<button id="tr-next" aria-label="Phiên bản sau">→</button></div></div>
<p id="tr-info" aria-live="polite"></p>
<div id="tr-details"></div>
<p id="tr-files"></p>
</div>
<p class="trend-note">Chọn một điểm trên biểu đồ để xem đúng phiên bản và tệp nguồn. Dấu “—” chỉ số liệu chưa được ghi. Một lượt là một lần chạy một thuật toán trên một kịch bản. Điểm giao hàng chỉ tính giá trị hàng đã giao. Số xe sự cố được cộng theo lượt chạy.</p>
<details><summary>Phạm vi và cách đọc kết quả</summary>
<p>Các mốc cách đều theo phiên bản, ngày lấy từ nhật ký. Quy mô đội, kích thước kho và điều kiện cháy có thể thay đổi giữa các mốc. Dùng bảng đối chiếu cùng kịch bản để so sánh trực tiếp. Mỗi loại dữ liệu chỉ hiện phiên bản có tệp kết quả tương ứng. Các bản 1–3 chỉ có kiểm thử nền tảng.</p>
<p>“Trên 100 lượt” bằng tổng của chỉ số chia số lượt rồi nhân 100. Tùy chọn “Tổng số” giữ nguyên số liệu cộng từ CSV. Một kho chạy cả hai chế độ tạo ra hai lượt. Bộ lọc chế độ chỉ xét các tệp có ghi trường <code>mixed</code>.</p>
<p>“Kho mới” dùng lần đánh giá đầu trên nhóm kho được chọn, trước khi dùng sự cố của nhóm đó để sửa luật. “Hồi quy và chạy lại” dùng kho đã biết. Không cộng hai tập này với nhau. Huấn luyện và kiểm định có thể gồm nhiều mốc trọng số và các lần lặp cùng seed.</p>
<p>“Chạm 0 mana” đếm xe từng hết pin (<code>zero</code>), còn “Dừng vì thiếu pin” đếm xe kết thúc ở trạng thái thiếu năng lượng (<code>depleted</code>), kể cả khi pin còn ít hơn chi phí một bước.</p>
</details>
<section id="xep-hang" aria-labelledby="rank-title">
<div class="trend-heading">
<h2 id="rank-title">Xếp hạng phiên bản</h2>
<a href="#ket-qua">Chỉnh bộ lọc ↑</a>
</div>
<p id="tr-rank-scope"></p>
<div id="tr-metrics" role="group" aria-label="Chọn chỉ số xếp hạng"></div>
<p id="tr-rank-info" role="status"></p>
<div id="tr-ranking" tabindex="0" role="region" aria-label="Bảng xếp hạng theo chỉ số"></div>
<p class="rank-note">Màu xanh đánh dấu tất cả các bản đứng đầu. Chọn mã phiên bản để xem đối chiếu cùng kịch bản.</p>
<details><summary>Cách xếp hạng và tính % cải thiện</summary>
<p>Điểm giao hàng và số kiện fill càng cao càng tốt. Chuyến rỗng, mana tiêu hao, xe cháy và xe cạn pin càng thấp càng tốt. Bảng dùng giá trị trước khi làm tròn. Các kết quả bằng nhau có cùng hạng, ví dụ 1, 1, 3.</p>
<p>“Bản trước” là phiên bản liền trước theo thời gian trong bộ lọc hiện tại. Với chỉ số cần tăng, lấy giá trị mới trừ giá trị trước. Với chỉ số cần giảm, lấy giá trị trước trừ giá trị mới. Chia chênh lệch cho giá trị trước rồi nhân 100. Số dương là cải thiện.</p>
<p>Không tính tỷ lệ nếu thiếu dữ liệu hoặc giá trị trước bằng 0. Hai kết quả cùng bằng 0 được ghi là “Không đổi”. Phiên bản thiếu chỉ số sẽ không có hạng. Số lượt và độ khó của kho có thể khác nhau giữa các mốc. Cột đối chứng chỉ dùng kết quả trên cùng kịch bản với phiên bản ở dòng đó.</p>
</details>
</section>
</section>
"""


DASHBOARD = """
<section id="du-lieu" aria-labelledby="data-title">
<div class="data-heading">
<h2 id="data-title">Thống kê dữ liệu thực nghiệm</h2>
<label>Nhóm phiên bản <select id="group"><option value="-1">Tất cả phiên bản</option></select></label>
</div>
<div id="totals" aria-live="polite"></div>
<div class="plots">
<div class="plot">
<div class="data-heading"><h3>Loại dữ liệu</h3>
<div class="units" role="group" aria-label="Đơn vị thống kê">
<button type="button" data-unit="files" aria-pressed="true">Số tệp</button>
<button type="button" data-unit="rows" aria-pressed="false">Số dòng</button>
</div></div>
<div id="bars"></div>
<p>Chọn một loại để xem các tệp nguồn.</p>
</div>
<div class="plot">
<h3>Đặc điểm các ca train</h3>
<div id="mix"></div>
<p>“Chưa ghi” là các ca có trường trống hoặc thiếu cột tương ứng.</p>
</div>
</div>
<details id="sources">
<summary id="summary">Tra cứu tệp CSV</summary>
<div class="tools">
<label>Loại dữ liệu <select id="kind"><option value="-1">Tất cả loại</option></select></label>
<label>Tìm tên tệp <input type="search" id="query" placeholder="Ví dụ p5ac_relay"></label>
<button type="button" id="reset">Xóa bộ lọc</button>
</div>
<p id="found" role="status"></p>
<ul id="csv-list"></ul>
</details>
<p class="explain">Mỗi tệp CSV trong <a href="https://github.com/kieuducthien-art/COSH/tree/main/results">results/</a> được xếp một lần theo hậu tố tên tệp. Nhóm “Kết quả chạy khác” gồm các bảng mô phỏng và đo hiệu năng còn lại. Các bảng sự kiện, đối chứng và tổng hợp có thể mô tả lại cùng một ca. Số dòng bỏ qua tiêu đề và dòng trống. Số ca train chỉ tính các dòng trong <code>*_training.csv</code>. 240 chuyến đầu tiên của tầng 4 và các mẫu học dự báo lưu riêng không nằm trong số này.</p>
</section>
"""


def render_journal(source):
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(source)
    days = {}
    headers = []
    for i, token in enumerate(tokens):
        if token.type == "table_open":
            headers = []
            if tokens[i + 4].content == "Ngày":
                token.attrSet("class", "journal")
        elif token.type == "th_open":
            headers.append(tokens[i + 1].content)
        elif token.type == "tr_open":
            column = 0
            first_cell = tokens[i + 2].content
            if re.fullmatch(r"\d{2}/\d{2}/\d{4}", first_cell) and first_cell not in days:
                days[first_cell] = first_cell.replace("/", "-")
                token.attrSet("id", days[first_cell])
        elif token.type == "td_open":
            token.attrSet("data-label", headers[column])
            column += 1
        for child in token.children or []:
            if child.type != "link_open":
                continue
            href = child.attrGet("href")
            if href.startswith(SITE):
                href = href[len(SITE):] or "index.html"
            elif href.startswith("docs/"):
                href = href[len("docs/"):]
            elif not href.startswith(("#", "https://", "http://")):
                href = REPO + href
            child.attrSet("href", href)
    body = md.renderer.render(tokens, md.options, {})
    links = " ".join(f'<a href="#{anchor}">{day[:5]}</a>' for day, anchor in days.items())
    nav = f'<nav class="dates" aria-label="Chọn ngày">{links}</nav>'
    body = re.sub(r'<p><a href="NHAT_KY.html#du-lieu">[^<]+</a></p>', DASHBOARD, body).replace('<h2>Nhật ký thực nghiệm</h2>', '<h2 id="nhat-ky">Nhật ký thực nghiệm</h2>')
    body = re.sub(r'<p><a href="NHAT_KY.html#ket-qua">[^<]+</a></p>', COMPARISON, body)
    return body.replace('<table class="journal">', nav + '\n<table class="journal">')


PAGE = """<!doctype html>
<!-- Generated from NHAT_KY.md with python -m experiments.publish_journal -->
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nhật ký dự án COSH</title>
<style>
*{box-sizing:border-box}
body{margin:0;color:#173339;background:#f5f7f5;font:16px/1.65 "Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main,header,footer{margin:auto;width:min(95%,1480px);overflow-wrap:anywhere}
header,footer,nav{display:flex;gap:8px 20px;align-items:center;flex-wrap:wrap;font-size:14px}
header,footer{padding:18px 0;justify-content:space-between;border-bottom:1px solid #c9d7d1}
footer{border-top:1px solid #c9d7d1;margin-top:3rem;padding-bottom:3rem}
a{color:#00685a;font-weight:600;text-underline-offset:3px}
a:hover{color:#933b13}
header a{text-decoration:none}
header>a{font-size:22px;font-weight:800;letter-spacing:-1px}
h1,h2{line-height:1.22;text-wrap:balance}
h1{font-size:clamp(32px,5vw,52px);letter-spacing:-.04em}
h2{font-size:clamp(23px,3vw,30px);margin:1.6em 0 .6em}
main>p{max-width:95ch}
code{font-size:.9em;background:#eaf0ec}
table{border-collapse:collapse;width:100%;font-size:15px;background:white}
th,td{padding:12px 15px;border-bottom:1px solid #d4dfdb;vertical-align:top;text-align:left}
th{background:#173e41;color:white}
table:first-of-type td:first-child{width:14%;color:#00685a}
.dates{gap:6px 12px;margin:1.2rem 0}
.dates a{padding:5px 12px;border:1px solid #bdd6ce;border-radius:5px;background:white;text-decoration:none}
.dates a:hover,.dates a:focus-visible{background:#e2f2eb}
.journal{line-height:1.55}
.journal th{position:sticky;top:0;z-index:1}
.journal :is(td,th){padding:12px}
.journal th:first-child{width:7.5rem}
.journal th:nth-child(2){width:7rem}
.journal th:nth-child(3){width:22%}
.journal th:nth-child(4){width:16%}
.journal th:nth-child(5){width:19%}
.journal td:nth-child(3){color:#174e48}
@media(min-width:961px) and (max-width:1200px){
.journal{font-size:14px}
.journal :is(td,th){padding:9px}
.journal th:nth-child(-n+2){width:6.2rem}
}
.journal tr:nth-child(even){background:#f5f9f7}
.journal tr[id]{scroll-margin-top:60px;border-top:2px solid #72a398}
.journal tr:target,.journal tbody tr:hover{background:#e2f2eb}
.journal td:nth-child(-n+2){white-space:nowrap}
@media(max-width:960px){
main,header,footer{width:91%}
.dates{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;gap:6px}
.dates a{padding:6px 0}
table,tbody,tr,td{display:block}
thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
table:first-of-type td:first-child{width:100%;background:#e2f2eb}
.journal tr{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid #a5c5ba}
.journal tr[id]{scroll-margin-top:10px}
.journal td{border:0;padding:8px 12px 12px}
.journal td:nth-child(-n+2){background:#e2f2eb;font-weight:650;padding:10px 12px}
.journal td:nth-child(2){text-align:right}
.journal td:nth-child(n+3){grid-column:1/-1}
.journal td:nth-child(n+3)::before{content:attr(data-label);display:block;font-size:13px;font-weight:700;color:#00685a}
}
</style>
<link rel="stylesheet" href="journal.css">
<link rel="stylesheet" href="journal-results.css?v=2">
</head>
<body id="top">
<header><a href="index.html">COSH</a>
<nav aria-label="Điều hướng"><a href="#du-lieu">Thống kê dữ liệu</a><a href="#ket-qua">So sánh kết quả</a><a href="#xep-hang">Xếp hạng</a><a href="#nhat-ky">Nhật ký</a><a href="guide.html">Bài toán</a><a href="tree.html">Cây thuật toán</a>
<a href="charts.html">Biểu đồ</a><a href="https://github.com/kieuducthien-art/COSH/blob/main/NHAT_KY.md">Bản Markdown ↗</a></nav>
</header>
<main>
<!-- journal -->
</main>
<footer><a href="#top">Lên đầu trang ↑</a><a href="index.html">Kho 3D</a></footer>
<script type="application/json" id="inventory"><!-- inventory --></script>
<script src="journal.js"></script>
<script type="application/json" id="tr-data"><!-- series --></script>
<script src="journal-results.js?v=2"></script>
</body>
</html>
"""


if __name__ == "__main__":
    journal = (ROOT / "NHAT_KY.md").read_text(encoding="utf-8")
    stats = json.dumps(inventory(ROOT / "results"), ensure_ascii=False, separators=(",", ":"))
    html = PAGE.replace("<!-- journal -->", render_journal(journal))
    html = html.replace("<!-- inventory -->", stats.replace("<", r"\u003c"))
    series = json.dumps(results(ROOT / "results", journal), ensure_ascii=False, separators=(",", ":"))
    html = html.replace("<!-- series -->", series.replace("<", r"\u003c"))
    (ROOT / "docs/NHAT_KY.html").write_text(html, encoding="utf-8", newline="\n")
