"""Render NHAT_KY.md for Pages with python -m experiments.publish_journal (markdown-it-py)."""
from pathlib import Path
import re

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/kieuducthien-art/COSH/blob/main/"
SITE = "https://kieuducthien-art.github.io/COSH/"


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
main,header,footer{margin:auto;width:min(94%,1280px);overflow-wrap:anywhere}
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
table:first-of-type td:first-child{width:18%;color:#00685a}
.dates{gap:6px 12px;margin:1.2rem 0}
.dates a{padding:5px 12px;border:1px solid #bdd6ce;border-radius:5px;background:white;text-decoration:none}
.dates a:hover,.dates a:focus-visible{background:#e2f2eb}
.journal{line-height:1.55}
.journal th{position:sticky;top:0;z-index:1}
.journal :is(td,th){padding:12px}
.journal th:first-child{width:7.5rem}
.journal th:nth-child(2){width:7rem}
.journal th:nth-child(3){width:21%}
.journal th:nth-child(4){width:26%}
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
</head>
<body id="top">
<header><a href="index.html">COSH</a>
<nav aria-label="Điều hướng"><a href="guide.html">Bài toán</a><a href="tree.html">Cây thuật toán</a>
<a href="charts.html">Biểu đồ</a><a href="https://github.com/kieuducthien-art/COSH/blob/main/NHAT_KY.md">Bản Markdown ↗</a></nav>
</header>
<main>
<!-- journal -->
</main>
<footer><a href="#top">Lên đầu trang ↑</a><a href="index.html">Kho 3D</a></footer>
</body>
</html>
"""


if __name__ == "__main__":
    journal = (ROOT / "NHAT_KY.md").read_text(encoding="utf-8")
    (ROOT / "docs/NHAT_KY.html").write_text(
        PAGE.replace("<!-- journal -->", render_journal(journal)), encoding="utf-8", newline="\n"
    )
