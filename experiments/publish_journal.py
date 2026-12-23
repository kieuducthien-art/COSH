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
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag == "h3":
            token.attrSet("id", tokens[i + 1].content)
        if token.type == "paragraph_open" and re.match(r"\[\d{2}/\d{2}\]\(#", tokens[i + 1].content):
            token.attrSet("class", "dates")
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
    return md.renderer.render(tokens, md.options, {})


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
main,header,footer{margin:auto;width:min(94%,920px);overflow-wrap:anywhere}
header,footer,nav{display:flex;gap:8px 20px;align-items:center;flex-wrap:wrap;font-size:14px}
header,footer{padding:18px 0;justify-content:space-between;border-bottom:1px solid #c9d7d1}
footer{border-top:1px solid #c9d7d1;margin-top:3rem;padding-bottom:3rem}
a{color:#00685a;font-weight:600;text-underline-offset:3px}
a:hover{color:#933b13}
header a{text-decoration:none}
header>a{font-size:22px;font-weight:800;letter-spacing:-1px}
h1,h2,h3,h4{line-height:1.22;text-wrap:balance}
h1{font-size:clamp(32px,5vw,52px);letter-spacing:-.04em}
h2{font-size:clamp(23px,3vw,30px);margin:1.6em 0 .6em}
h3{font-size:24px;color:#00685a;border-top:2px solid;padding-top:16px;margin:2em 0 0;scroll-margin-top:78px}
h4{font-size:20px;margin:1.6em 0 .6em}
li+li{margin-top:.6em}
ul{padding-left:1.35em}
li::marker{color:#08776d}
code{font-size:.9em;background:#eaf0ec}
table{border-collapse:collapse;width:100%;font-size:15px;background:white}
th,td{padding:12px 15px;border-bottom:1px solid #d4dfdb;vertical-align:top;text-align:left}
th{background:#173e41;color:white}
table:first-of-type td:first-child{width:18%;color:#00685a}
.dates{padding:.7em 0;position:sticky;top:0;background:#f5f7f5;border-bottom:1px solid #c9d7d1;color:#93a7a0}
.dates a{display:inline-block;padding:0 .5em;text-decoration:none}
.dates a:hover{text-decoration:underline}
@media(max-width:720px){
main,header,footer{width:91%}
.dates{position:static}
h3{scroll-margin-top:12px}
table:first-of-type :is(tbody,tr,td){display:block}
table:first-of-type thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
table:first-of-type td:first-child{width:100%;background:#e2f2eb}
table:not(:first-of-type){display:block;overflow:auto}
th,td{padding:10px}
table:not(:first-of-type) :is(th,td){min-width:5em}
table:nth-of-type(2) td:last-child{min-width:13em}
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
