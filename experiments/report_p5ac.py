"""Rebuild the Vietnamese report from repository CSVs, then print via Chromium."""

import json
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright
from experiments.publish_short_p5ac import combined, ORDER as short_names

from experiments import publish_escape_p5ac as escape, publish_slack_p5ac as slack
from experiments import publish_balance_p5ac as balance
from experiments import publish_boundary_p5ac as boundary
from experiments import publish_window_p5ac as windows, publish_lane_p5ac as lanes
from experiments.publish_crossing_p5ac import cohorts, paired, ORDER as labels6

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"
BASE = "https://kieuducthien-art.github.io/COSH/"
REPO = "https://github.com/kieuducthien-art/COSH/blob/main/"


def csv(name):
    return pd.read_csv(ROOT / "results" / (name + ".csv"))


def ac(name):
    return csv("p5ac_" + name)


tree = json.loads(
    (DOC / "tree-data.js").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
)


def num(v):
    if isinstance(v, str):
        return v
    return f"{v:,.2f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))


def table(header, rows):
    return (
        "<table><thead><tr>"
        + "".join("<th>" + v + "</th>" for v in header.split("|"))
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + num(x) + "</td>" for x in row) + "</tr>" for row in rows
        )
        + "</tbody></table>"
    )


pages = []


def page(section, title, body):
    idx = len(pages) + 1
    pages.append(
        f"<section><header>COSH &nbsp; / &nbsp; NGHIÊN CỨU ĐIỀU PHỐI ROBOT <span>{section.upper()}</span></header><h1>{title}</h1>{body}<footer>Kho tự động · Từ tìm đường đến đội ba xe <span>5AC &nbsp; / &nbsp; {idx:02d}</span></footer></section>"
    )


def bars(labels, values):
    return "".join(
        f'<div class="bar"><b>{k}</b><div><i style="width:{100 * v / max(values):.2f}%"></i></div><strong>{num(v)}</strong></div>'
        for k, v in zip(labels, values)
    )


def link(p, t):
    return f'<a href="{REPO + p}">{t}</a>'


d = ac("holdout")
d["v"] = d.policy.str.split().str[0]
keys = ["5O", "5S", "5AB", "5AC"]
fields = ["delivered", "fills", "empty_returns", "mana_used", "total", "burned", "zero"]
scores = d.groupby("v")[fields].sum().loc[keys]
a, b = scores.loc["5AC"], scores.loc["5AB"]
x = d[d.v == "5AC"]
assert len(x) == 200 and not x[["burned", "zero", "unfinished"]].to_numpy().any()
audit = ac("audit")
assert not audit[["conflicts", "swaps"]].to_numpy().any()
group_df = ac("group_test")
group_df["v"] = group_df.policy.str.split().str[0]
labels4 = ["5O", "5S", "5AB", "5AC.3", "5AC.4"]
totals4 = group_df.groupby("v")[fields].sum().loc[labels4]
round6 = cohorts()
fresh6 = round6["fresh"]
stats6 = paired(fresh6)
totals6 = fresh6.groupby("name")[fields].sum().loc[labels6]
seen6 = round6["known"].groupby("name")[fields].sum().loc[labels6]
new6 = totals6.loc["5AC.6"]
change6 = new6 - totals6.loc["5AB"]
data6 = fresh6[fresh6.name == "5AC.6"]
round7 = windows.cohorts()
fresh7 = round7["fresh"]
data7 = fresh7[fresh7.name == "5AC.7"]
stats7 = windows.paired(fresh7)
totals7 = fresh7.groupby("name")[fields].sum().loc[windows.ORDER]
seen7 = round7["known"].groupby("name")[fields].sum().loc[windows.ORDER]
new7 = totals7.loc["5AC.7"]
change7 = new7 - totals7.loc["5AB"]
round8 = lanes.cohorts()
fresh8 = round8["fresh"]
stats8 = lanes.paired(fresh8)
totals8 = fresh8.groupby("name")[fields].sum().loc[lanes.ORDER]
seen8 = round8["known"].groupby("name")[fields].sum().loc[lanes.ORDER]
new8 = totals8.loc["5AC.8"]
change8 = new8 - totals8.loc["5AB"]
data8 = fresh8[fresh8.name == "5AC.8"]

round10 = escape.cohorts()
all10 = round10["combined"]
fresh10 = round10["retest"]


def totals10(frame):
    return frame.groupby("name")[fields].sum().loc[escape.ORDER]


total10 = totals10(all10)
external10 = totals10(fresh10)
data10 = all10[all10.name == "5AC.10"]
test10 = fresh10[fresh10.name == "5AC.10"]
new10 = total10.loc["5AC.10"]
aggregate10 = total10 + external10
final10 = aggregate10.loc["5AC.10"]
change10 = final10 - aggregate10.loc["5AB"]
valid10 = ac("escape_validation")
unseen10 = escape.checks.paired(round10["fresh"], "5AC.10", "5AC.9")

round9 = boundary.cohorts()
all9 = pd.concat([round9[key] for key in ("known", "repair", "retest")], ignore_index=True)
assert len(all9) == 25600 and not all9.duplicated(["seed", "mixed", "name"]).any()
stats9 = boundary.paired(round9["fresh"])
totals9 = all9.groupby("name")[fields].sum().loc[boundary.ORDER]
data9 = all9[all9.name == "5AC.9"]
new9 = totals9.loc["5AC.9"]
change9 = new9 - totals9.loc["5AB"]
first9 = round9["fresh"].groupby("name")[fields].sum().loc[boundary.ORDER]
last9 = round9["retest"].groupby("name")[fields].sum().loc[boundary.ORDER]
archives9 = [
    (str(start), ac("boundary_" + k).query("policy=='5AC.9 Double-DQN'"))
    for start, k in [(810000, "pilot"), (820000, "blind"), (830000, "external")]
]
round11 = slack.cohorts()


def aggregate11(key):
    return round11[key].groupby("name")[fields].sum().loc[slack.ORDER]


totals11 = aggregate11("all")
combined11 = aggregate11("combined")
final11 = totals11.loc["5AC.11"]
delta11 = final11 - totals11.loc["5AC.10"]
against11 = final11 - totals11.loc["5AB"]
new11 = round11["combined"].query("name=='5AC.11'")
stat11 = slack.paired(round11["fresh"], "5AC.11", "5AC.10")
review11 = ac("slack_review")
round12 = balance.cohorts()


def aggregate12(df):
    return df.groupby("name")[fields].sum().loc[balance.ORDER]


totals12 = aggregate12(round12["all"])
final12 = totals12.loc["5AC.12"]
against12 = final12 - totals12.loc["5AB"]
view12, _ = balance.reports(round12)
observed12 = view12["retest"]["all"]["both"]
totals_fresh12 = aggregate12(round12["fresh"])
new12 = round12["all"].query("name=='5AC.12'")
stats12 = balance.paired(round12["all"], "5AC.12", "5AC.11")
names13 = ["5O", "5S", "5AB", "5AC.12", "5AC.13"]
summary13 = ac("horizon_summary")


def rows13(key, mode="both"):
    part = summary13[
        (summary13.cohort == key) & (summary13.distance == "all") & (summary13["mode"] == mode)
    ]
    return part.set_index("policy").loc[names13, fields]


def signed13(n):
    return ("+" if n > 0 else "") + num(n)


totals13 = rows13("independent")
final13 = totals13.loc["5AC.13"]
delta13 = final13 - totals13.loc["5AB"]
last13 = ac("horizon_holdout")
last13["name"] = last13.policy.str.split().str[0]
selected13 = last13[last13.name == "5AC.13"]
stats13 = ac("horizon_intervals")
names14 = ["5O", "5S", "5AB", "5AC.13", "5AC.14"]
summary14 = ac("passage_summary")


def rows14(key, mode="both"):
    part = summary14[
        (summary14.cohort == key) & (summary14.distance == "all") & (summary14["mode"] == mode)
    ]
    return part.set_index("policy").loc[names14, fields]


totals14 = rows14("fresh")
final14 = totals14.loc["5AC.14"]
validation14 = ac("passage_validation")
last14 = ac("passage_fresh")
last14["name"] = last14.policy.str.split().str[0]
selected14 = last14[last14.name == "5AC.14"]
stats14 = ac("passage_intervals")
names15 = ["5O", "5S", "5AB", "5AC.14", "5AC.15"]
summary15 = ac("window_comparison")


def rows15(key, mode="both"):
    part = summary15[
        (summary15.cohort == key) & (summary15.distance == "all") & (summary15["mode"] == mode)
    ]
    return part.set_index("policy").loc[names15, fields]


totals15 = rows15("fresh")
final15 = totals15.loc["5AC.15"]
last15 = ac("window_fresh")
last15["name"] = last15.policy.str.split().str[0]
stats15 = ac("window_paired")
far15 = last15[last15.distance >= 16].set_index(["seed", "mixed"])
active15 = far15[far15.name == "5AC.15"].copy()
active15["difference"] = active15.delivered - far15[far15.name == "5O"].delivered
assert active15[active15.departures.gt(0)].difference.sum() == -1447
assert active15[active15.departures.eq(0)].difference.sum() == -437
names16 = ["5O", "5S", "5AB", "5AC.15", "5AC.16"]
summary16 = ac("east_comparison")
last16 = ac("east_fresh")
last16["name"] = last16.policy.str.split().str[0]
stats16 = ac("east_paired")
cars16 = last16[last16.name == "5AC.16"]


def delta16(value, unit):
    if value == 0:
        return f"bằng nhau về {unit}"
    return f"{'tăng' if value > 0 else 'giảm'} {num(abs(value))} {unit}"


def rows16(key, mode="both"):
    data = summary16[
        (summary16.cohort == key) & (summary16.distance == "all") & (summary16["mode"] == mode)
    ]
    return data.set_index("policy").loc[names16, fields]


totals16 = rows16("fresh")
final16 = totals16.loc["5AC.16"]
ref16 = totals16.loc["5AB"]
prev16 = totals16.loc["5AC.15"]
names17 = ["5O", "5S", "5AB", "5AC.16", "5AC.17"]
summary17 = ac("tour_comparison")
last17 = ac("tour_fresh_selected")
stats17 = ac("tour_paired")
cars17 = last17[last17.name == "5AC.17"]


def rows17(key, mode="both"):
    data = summary17[
        (summary17.cohort == key) & (summary17.distance == "all") & (summary17["mode"] == mode)
    ]
    return data.set_index("policy").loc[names17, fields]


totals17 = rows17("fresh")
final17 = totals17.loc["5AC.17"]
ref17 = totals17.loc["5AB"]
assert cars17.returns.sum() == cars17.departures.sum() == 439
assert cars17.minimum.min() == 108 and not cars17.depleted.sum()
assert final17.delivered == 8624 and final17.fills == 325
names18 = ["5O", "5S", "5AB", "5AC.17", "5AC.18"]
summary18 = ac("peer_comparison")
last18 = ac("peer_fresh")
last18["name"] = last18.policy.str.split().str[0]
stats18 = ac("peer_paired")
cars18 = last18[last18.name == "5AC.18"]


def rows18(key, mode="both"):
    data = summary18[
        (summary18.cohort == key) & (summary18.distance == "all") & (summary18["mode"] == mode)
    ]
    return data.set_index("policy").loc[names18, fields]


totals18 = rows18("fresh")
final18 = totals18.loc["5AC.18"]
assert cars18.returns.sum() == cars18.departures.sum() == 479
assert cars18.minimum.min() == 114 and not cars18.depleted.sum()
assert final18.delivered == 10191 and final18.fills == 338
names19 = ["5O", "5S", "5AB", "5AC.18", "5AC.19"]
summary19 = ac("departure_comparison")
last19 = ac("departure_fresh")
cars19 = last19[last19.policy.str.startswith("5AC.19")]
stats19 = ac("departure_paired")


def rows19(mode="both", gap="all"):
    data = summary19[(summary19.distance == gap) & (summary19["mode"] == mode)]
    return data.set_index("policy").loc[names19, fields]


totals19 = rows19()
final19 = totals19.loc["5AC.19"]
assert cars19.returns.sum() == cars19.departures.sum() == 427
assert cars19.minimum.min() == 107 and not cars19.depleted.sum()
assert final19.delivered == 8388 and final19.fills == 313 and final19.mana_used == 15211
names20 = ["5O", "5S", "5AB", "5AC.19", "5AC.20"]
summary20 = ac("launch_comparison")
last20 = ac("launch_fresh")
cars20 = last20[last20.policy.str.startswith("5AC.20")]
stats20 = ac("launch_paired")


def rows20(mode="both", gap="all", cohort="fresh"):
    data = summary20[
        (summary20.distance == gap) & (summary20["mode"] == mode) & (summary20.cohort == cohort)
    ]
    return data.set_index("policy").loc[names20, fields]


totals20 = rows20()
final20 = totals20.loc["5AC.20"]
assert cars20.returns.sum() == cars20.departures.sum() == 433
assert cars20.minimum.min() == 116 and not cars20.depleted.sum()
assert final20.delivered == 7998 and final20.fills == 313 and final20.mana_used == 15769
names21 = ["5O", "5S", "5AB", "5AC.20", "5AC.21"]
summary21 = ac("recovery_comparison")
last21 = ac("recovery_fresh")
cars21 = last21[last21.policy.str.startswith("5AC.21")]
stats21 = ac("recovery_paired")


def rows21(mode="both", gap="all", cohort="fresh"):
    d = summary21[
        (summary21.distance == gap) & (summary21["mode"] == mode) & (summary21.cohort == cohort)
    ]
    return d.set_index("policy").loc[names21, fields]


totals21 = rows21()
final21 = totals21.loc["5AC.21"]
assert cars21.returns.sum() == cars21.departures.sum() == 822
assert cars21.minimum.min() == 100 and not cars21.depleted.sum()
assert final21.delivered == 16823 and final21.fills == 594 and final21.mana_used == 29069
names22 = ["5O", "5S", "5AB", "5AC.21", "5AC.22"]
summary22 = ac("clearance_comparison")
last22 = ac("clearance_fresh")
cars22 = last22[last22.policy.str.startswith("5AC.22")]
stats22 = ac("clearance_paired")


def rows22(mode="both", gap="all", cohort="fresh"):
    d = summary22[
        (summary22.distance == gap) & (summary22["mode"] == mode) & (summary22.cohort == cohort)
    ]
    return d.set_index("policy").loc[names22, fields]


def signed22(value):
    return ("+" if value > 0 else "") + num(value)


def delta22(reference, key):
    return signed22(final22[key] - totals22.loc[reference, key])


totals22 = rows22()
final22 = totals22.loc["5AC.22"]
assert len(cars22) == 480 and cars22.returns.sum() == cars22.departures.sum()
assert (
    not cars22[["burned", "zero", "depleted", "conflicts", "midpoint_conflicts", "swaps"]]
    .any()
    .any()
)
quote26 = ac("quote_panel")
interval26 = ac("quote_intervals")


def rows26(cohort, mode="both", gap="all"):
    z = quote26[(quote26.cohort == cohort) & (quote26["mode"] == mode) & (quote26.distance == gap)]
    return z.set_index("name").loc[["5O", "5S", "5AB", "5AC.25T", "5AC.26"]]


def comparison26(frame):
    return table(
        "Bản|Giao|Fill|Về rỗng|Mana|Cháy|Pin 0|Điểm tổng",
        [
            [k, r.delivered, r.fills, r.empty_returns, r.mana_used, r.burned, r.zero, r.total]
            for k, r in frame.iterrows()
        ],
    )


def diff26(frame):
    v = frame.loc["5AC.26"]
    return [
        signed22(v.delivered - frame.loc["5O"].delivered),
        signed22(v.fills - frame.loc["5S"].fills),
        signed22(v.empty_returns - frame.loc["5AB"].empty_returns),
        signed22(v.mana_used - frame.loc["5AB"].mana_used),
    ]


def safety26(v):
    return f"Xe về cửa {num(v.returns)}/{num(v.departures)} chuyến, đổi đường tránh người {num(v.reroutes)} lần và hoàn tất {num(v.fulfilled)}/{num(v.transfers)} lượt chuyển việc. Ghi nhận {num(v.conflicts + v.midpoint_conflicts + v.swaps)} xung đột, {num(v.burned)} xe cháy và {num(v.zero)} xe chạm 0 mana."


known26 = rows26("known")
hold26 = rows26("independent")
k26 = known26.loc["5AC.26"]
d26 = hold26.loc["5AC.26"]


def statement26(v):
    ref = v.loc["5AB"]
    now = v.loc["5AC.26"]
    return f"So với 5AB, chênh {signed22(now.delivered - ref.delivered)} điểm giao, {signed22(now.fills - ref.fills)} kiện fill, {signed22(now.empty_returns - ref.empty_returns)} lượt về rỗng và {signed22(now.mana_used - ref.mana_used)} mana."


panel27 = ac("timed_panel")


def rows27(cohort, mode="both", distance="all"):
    frame = panel27[
        (panel27.cohort == cohort) & (panel27["mode"] == mode) & (panel27.distance == str(distance))
    ]
    return frame.set_index("name").loc[["5O", "5S", "5AB", "5AC.26R", "5AC.27"]]


def diff27(frame):
    v = frame.loc["5AC.27"]
    return [
        signed22(v[key] - frame.loc[ref, key])
        for key, ref in [
            ("delivered", "5O"),
            ("fills", "5S"),
            ("empty_returns", "5AB"),
            ("mana_used", "5AB"),
        ]
    ]


def delta27(frame, ref):
    v = frame.loc["5AC.27"]
    return [
        signed22(v[k] - frame.loc[ref, k])
        for k in ["delivered", "fills", "empty_returns", "mana_used"]
    ]


def verdict27(frame):
    v = frame.loc["5AC.27"]
    b = frame.loc["5AB"]
    n = sum(
        [
            v.delivered > frame.loc["5O", "delivered"],
            v.fills > frame.loc["5S", "fills"],
            v.mana_used < b.mana_used,
            v.empty_returns < b.empty_returns,
        ]
    )
    return f"Đạt {n}/4 mục tiêu về sản lượng và chi phí."


hold27 = rows27("independent")
known27 = rows27("known")
d27 = hold27.loc["5AC.27"]
k27 = known27.loc["5AC.27"]

panel28 = ac("relay_panel")


def rows28(cohort, mode="both", distance="all"):
    frame = panel28[
        (panel28.cohort == cohort) & (panel28["mode"] == mode) & (panel28.distance == str(distance))
    ]
    return frame.set_index("name").loc[["5O", "5S", "5AB", "5AC.27R", "5AC.28"]]


def diff28(frame):
    v = frame.loc["5AC.28"]
    return [
        signed22(v[key] - frame.loc[ref, key])
        for key, ref in [
            ("delivered", "5O"),
            ("fills", "5S"),
            ("empty_returns", "5AB"),
            ("mana_used", "5AB"),
        ]
    ]


def delta28(frame, ref):
    v = frame.loc["5AC.28"]
    return [
        signed22(v[k] - frame.loc[ref, k])
        for k in ["delivered", "fills", "empty_returns", "mana_used"]
    ]


def verdict28(frame):
    v = frame.loc["5AC.28"]
    b = frame.loc["5AB"]
    n = sum(
        [
            v.delivered > frame.loc["5O", "delivered"],
            v.fills > frame.loc["5S", "fills"],
            v.mana_used < b.mana_used,
            v.empty_returns < b.empty_returns,
        ]
    )
    return f"Đạt {n}/4 mục tiêu về sản lượng và chi phí."


hold28 = rows28("independent")
known28 = rows28("known")
d28 = hold28.loc["5AC.28"]
k28 = known28.loc["5AC.28"]


revision28 = ac("relay_revised")


def review28(sample="combined", mode="both", distance="all"):
    rows = revision28[
        (revision28.cohort == sample)
        & (revision28["mode"] == mode)
        & (revision28.distance == str(distance))
    ]
    return rows.set_index("name").loc[["5O", "5S", "5AB", "5AC.27R", "5AC.28", "5AC.28R"]]


def change28(frame):
    v = frame.loc["5AC.28R"]
    return [
        signed22(v[k] - frame.loc[ref, k])
        for k, ref in [
            ("delivered", "5O"),
            ("fills", "5S"),
            ("empty_returns", "5AB"),
            ("mana_used", "5AB"),
        ]
    ]


all28 = review28()
last28 = all28.loc["5AC.28R"]
page(
    "Tổng quan · 5AC.28R",
    "Ba xe chia việc khi lửa lan",
    f"""
<p class="lead">Ba xe lấy hàng, bổ sung hàng lên kệ và tránh năm người đi bộ. Lửa cách hàng dễ cháy tối đa một ô Manhattan kích hoạt vùng cháy bán kính hai ô. Khi lối đi trống, xe tăng tốc 1,5× bằng cách đi luân phiên một và hai ô. Nhịp hai ô tốn 2 mana, cộng chi phí xoay.</p>
<div class="kpi"><div><b>{num(last28.delivered)}</b>điểm giao</div><div><b>{num(last28.fills)}</b>kiện fill</div><div><b>{num(last28.empty_returns)}</b>chuyến rỗng</div></div>
<h2>Điểm giao · Chạy lại 2.400 kho × hai chế độ · Lửa cách cửa 13–18 ô</h2>
{bars(all28.index, all28.delivered.tolist())}
<aside>{safety26(last28)}</aside>
<h2>Chênh lệch với các mốc</h2>
{table("Phiên bản và mẫu|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", [["5AC.28R · Chạy lại", *change28(all28)], ["5AC.28 · F độc lập", *diff28(hold28)]])}
<p>Hai cột đầu cần dương, hai cột cuối cần âm. Nhóm F có 240 kho mới ở lần thử 5AC.28. Sau hai vụ cháy cùng kho, nhóm này đã được dùng để sửa thuật toán. Kết quả 5AC.28R là số đo trên kho đã biết.</p>
<h2>Cách đọc báo cáo</h2>
<p>Trang 2–14 giải thích luật, thuật toán và học liên kết. Trang 15–116 theo dõi các đợt 2–27R. Trang 117–120 phân tích 5AC.28. Trang 121–122 trình bày sự cố và kết quả sau sửa.</p>
<p><a href="{BASE}rolling.html?stage=28&amp;sample=combined">Dashboard</a> · <a href="{BASE}cadence.html?version=28r&amp;tick=18">Mô phỏng sự cố</a> · {link("results/p5ac_relay_revised.csv", "Bảng số liệu")}</p>""",
)

page(
    "01 · Đề bài",
    "Từ ô lưới tới lệnh lấy và bổ sung hàng",
    f"""
<p class="lead">Tại mỗi thời điểm, đội phải quyết định cho bao nhiêu xe hoạt động, xe nào nhận việc, đi theo đường nào, lúc nào nên quay về hoặc sạc.</p>
<h2>Không gian và trạng thái</h2>
<p>Lưới thực hành ban đầu có 10 × 10 ô. Kho mở rộng có hai kích thước 60 × 30 và 120 × 60. 5AC dùng kho lớn. Tọa độ (y, x) bắt đầu từ 0 ở góc trên trái, cửa ở (0, 119). Mỗi bước nối hai ô kề cạnh, không đi chéo. Khoảng cách Manhattan là |Δy| + |Δx|.</p>
<p>Trạng thái của ngăn là (y, x, z), với z từ 1 tới 3. Xe chạy trên mặt sàn, dừng ở mặt phục vụ của kệ rồi nâng hàng. Tường và thân kệ cản di chuyển, lối xuyên cho phép đi qua tại các vị trí đã đánh dấu. Tầng kệ ảnh hưởng tới thời gian phục vụ.</p>
{
        table(
            "Thành phần|Quy tắc trong 5AC",
            [
                [
                    "Tồn kho",
                    "20 ngăn lấy, mỗi ngăn một món A, B hoặc C trị giá 8–50. Sức chứa ngăn là 6.",
                ],
                [
                    "Lấy hàng",
                    "Giỏ tối đa 3 món. Lấy thành công giữ hàng trên xe. Chỉ giao tại cửa mới có điểm.",
                ],
                [
                    "Fill",
                    "6 kiện D, E, F ở chế độ hỗn hợp. Nhận tại cửa, đặt đúng ngăn trống được 20 điểm ngay.",
                ],
                [
                    "Thiếu hàng",
                    "Một trong sáu mục tiêu gần có thể hết hàng ở tick 4–12. Kiểm tra lại khi tới kệ.",
                ],
                ["Cửa", "Mỗi tick cho tối đa một xe ra. Xe chờ và sạc ở ngoài mặt sàn hoạt động."],
                [
                    "Bộ nhớ",
                    "Ba xe dùng chung tồn kho. Một ngăn chỉ có một mục tiêu đang được nhận.",
                ],
            ],
        )
    }
<aside>Ví dụ, xe fill tầng 2 rồi lấy tầng 3 cần 5 tick thao tác. Nếu phải bỏ dở trước khi về cửa, 20 điểm fill vẫn giữ, món lấy chưa giao chưa sinh điểm.</aside>
<p>{link("src/warehouse/racks_3d.py", "Kệ và thời gian phục vụ")} · {
        link("src/simulation/replenishment.py", "Quản lý kiện fill")
    } · {link("data/maps/120x60x3.json", "Bản đồ")}</p>""",
)


def diagram():
    return (
        '<div class="diamond">'
        + "".join(
            f'<i class="d{min(abs(i) + abs(j), 3)}">{"!" if i == j == 0 else ""}</i>'
            for i in range(-3, 4)
            for j in range(-3, 4)
        )
        + "</div>"
    )


page(
    "02 · Môi trường",
    "Một nguồn lửa có thể kích hoạt nhiều kệ",
    f"""
<div class="split">{diagram()}<div><h2>Hình thoi Manhattan</h2><p><b>Ô !</b> là hàng dễ cháy. Lửa ở tâm hoặc một trong bốn ô kề cạnh kích hoạt kiện. Vùng bùng cháy gồm tâm và tất cả ô có khoảng cách không quá 2, tối đa 13 ô trước khi loại tường, cửa và ô ngoài kho.</p></div></div>
<h2>Hai quá trình trong cùng tick</h2>
<p>Ngọn lửa thường thử lan từ mỗi ô biên sang từng ô hợp lệ kề cạnh với xác suất 0,06 trên mỗi cạnh. Sau đó, mỗi kiện mới bị kích hoạt tạo ra một vùng lửa. Các vùng được hợp nhất, xét tiếp kiện chưa bùng cho đến khi không còn kích hoạt mới. Mỗi kiện chỉ bùng một lần. Sóng ngẫu nhiên tiếp theo phải chờ tick sau.</p>
<p>5AC đánh dấu tối đa ba vị trí hàng nguy hiểm cố định tách khỏi danh sách đơn, cách điểm cháy ban đầu 5–11 ô. Các vị trí sau được chọn gần cụm đã có. Nhờ vậy lấy hàng không làm thay đổi lịch lửa giữa các đối chứng. Mô hình chưa xét việc dời nguồn cháy khi mang hàng nguy hiểm.</p>
<h2>Người và va chạm</h2>
<p>Năm người đi trong các làn ngang riêng. Bộ sinh ca dựng quỹ đạo tránh vùng cháy. Robot dùng vùng nhận biết ba ô, vị trí hiện tại và ý định bước tới. Lớp giữ chỗ cấm trùng ô và đổi chỗ trực diện. Xe có thể chờ, nhường hoặc đổi lối. Lượt cách người tối đa một ô là lượt sát người, khác với va chạm.</p>
<aside>Lửa lan trước khi xác nhận bước đi. Xe đang đứng ở ô vừa cháy bị loại dù đang định rời ô đó. Cửa được bảo vệ, nhưng những ô dẫn tới cửa vẫn có thể cháy.</aside>
<p>{link("src/simulation/cascade.py", "Mô hình lửa")} · {link("src/simulation/pedestrians.py", "Năm người")} · {link("src/simulation/fleet.py", "Giữ chỗ")}</p>""",
)
page(
    "03 · Baseline",
    "Đo riêng độ dài đường và công tìm kiếm",
    f"""
<p class="lead">Một đường ngắn chưa chắc dễ tìm. Độ dài tính theo cạnh. Số đỉnh mở rộng phản ánh lượng công tìm kiếm trên cùng bản đồ.</p>
{table("Thuật toán trên lưới tĩnh|Độ dài|Đỉnh mở", [[k, *v] for k, v in tree["static"].items()])}
<h2>Tìm kiếm không dùng ước lượng</h2>
<p><b>DFS</b> dùng ngăn xếp, theo sâu một nhánh rồi quay lui. Thứ tự duyệt thay đổi đường đầu tiên tìm thấy. <b>BFS</b> dùng hàng đợi, mở theo từng lớp nên trả đường ít bước nhất khi mọi cạnh đồng giá. BFS hai chiều bắt đầu từ hai đầu và ghép tại điểm gặp. Dijkstra dùng chi phí tích lũy g thay cho độ sâu khi giá cạnh không đều và không âm.</p>
<h2>Tìm kiếm có hướng</h2>
<p><b>A*</b> mở trạng thái có f = g + h nhỏ nhất. Với lưới bốn hướng, Manhattan là cận dưới số bước còn lại. Weighted A* tăng hệ số h lên 2 để ưu tiên hướng tới đích, có thể mất tối ưu. IDA* tăng dần ngưỡng f trong các vòng duyệt sâu, tiết kiệm bộ nhớ nhưng lặp lại việc mở đỉnh.</p>
<aside>Trên bẫy của bộ thử riêng, A* gốc mở 115 đỉnh. Phá hòa và tra bảng còn 23, cùng độ dài 22. Trên hành lang, chỉ phá hòa lại tăng từ 85 lên 99, còn kết hợp cả hai giảm xuống 31.</aside>
<p>{link("results/stage2_performance_results.csv", "Kết quả lưới tĩnh")} · {link("results/stage2_benchmark.csv", "Bẫy, hành lang và lưới mở")}</p>""",
)

suite = csv("p5_suite")
rows = []
for k, g in suite.groupby("policy", sort=False):
    rows.append(
        [
            k,
            len(g),
            g.status.eq("delivered").sum(),
            g.status.eq("burned").sum(),
            g.net.mean(),
            g.expanded.mean(),
        ]
    )
page(
    "04 · Bản đồ thay đổi",
    "Tách việc chọn đích khỏi việc tìm lối đi",
    f"""
<h2>A* và D* Lite</h2>
<p>A* tính lại từ vị trí hiện tại khi bản đồ thay đổi. D* Lite giữ chi phí g và giá trị cập nhật một bước rhs của mỗi đỉnh. Khi cạnh đổi giá, các đỉnh có g khác rhs được đưa lại vào hàng đợi để sửa đường từ đích về xe. Cả hai có thể chọn kệ theo số bước cộng thời gian nâng.</p>
<h2>Utility và học tăng cường</h2>
<p>Utility xếp hạng từng ngăn bằng giá trị nhân hệ số an toàn, chia cho 1 cộng bước đi và thời gian nâng. Hệ số là tích của hai tỷ lệ có trần 1, tính từ khoảng cách lửa trừ 1 chia 9 và thời gian dư chia 20. Hành động quá sát lửa hoặc hết thời gian nhận điểm âm. Trở về có điểm 0.</p>
<p>Double-DQN dự báo giá trị dài hạn cho từng lựa chọn. Bản đầu dùng A*. 4B thay dẫn đường bằng D* Lite và giữ mạng cũ. 4C học lại với D* Lite. Guard sàng lọc đường đi, lúc nâng và đường về trước khi chấp nhận hành động.</p>
{table("Chính sách|Ca|Giao xong|Cháy|Ròng/ca|Đỉnh/ca", rows)}
<p>Hai kho × 50 seed × 7 chính sách tạo 700 lượt. Đỉnh/ca là trường expanded trong bảng gốc. Utility dẫn điểm ròng, trong khi 4C + Guard có nhiều ca giao xong nhất. Xếp hạng thay đổi theo mục tiêu.</p>
<aside>126 lượt thử riêng gồm chín bẫy trên hai kho và bảy chính sách. Các bẫy gồm tham kệ gần, tồn kho cũ, lối thoát bị cắt, nhường người, cháy lối xuyên, hết hàng giữa đường, nguy hiểm khi nâng, ghi tồn kho và lựa chọn lấy thêm hay về.</aside>
<p>{link("results/p5_suite.csv", "Bảng 700 lượt")} · <a href="{BASE}guide.html#bay">Mở chín bẫy</a> · {link("src/planners/trip.py", "Ghép bộ chọn và dẫn đường")}</p>""",
)


def phase(key):
    row = tree[key]
    score = row["values"]["net"]
    return [key.upper(), row["count"], *score, *row["values"]["burned"]]


page(
    "05 · Phối hợp",
    "Từ một chuyến đến điều phối ba xe",
    f"""
<p class="lead">Khi nhiều xe chia sẻ một cửa và cùng tồn kho, việc chọn tuyến tốt cho từng xe riêng lẻ có thể dẫn đến tranh ngăn, tắc cửa hoặc bỏ lỡ chuyến về.</p>
{table("Mốc|Cặp ca|Ròng cũ/ca|Ròng mới/ca|Cháy cũ|Cháy mới", [phase(k) for k in ("5b", "5c", "5d", "5e")])}
<h2>Bốn thay đổi đầu tiên</h2>
<p><b>5B.</b> Mở ca nhiều chuyến 120 tick. So một và ba xe dùng Utility. Nhiều xe giao được nhiều hàng hơn, nhưng tăng số xe cháy. Đặt chỗ theo tick loại các bước xung đột, kể cả hai xe đổi vị trí.</p>
<p><b>5C.</b> Ghép các lựa chọn của xe rảnh thành tổ hợp. Loại tổ hợp trùng ngăn, cộng điểm và phạt mục tiêu quá gần. Chọn tổ hợp có điểm cao nhất. So 4C chạy theo đội với điều phối linh hoạt.</p>
<p><b>5D.</b> Chọn giới hạn xe nhận việc từ 0 đến 3 mỗi 10 tick. Khi cần giảm số xe, ưu tiên thu xe đã có hàng. So với điều phối linh hoạt 5C.</p>
<p><b>5E.</b> Kéo dài ca tới 360 tick và mở một cổng sạc. Mạng học lúc cần trở về. So với ngưỡng 5D chạy cùng thời lượng, số xe cạn giảm từ 89 xuống 2 trên 80 cặp ca.</p>
<h2>5F đến 5M</h2>
<p>5F học ba mạng cùng ca và bổ sung fill. 5G kiểm tra dự phòng pin. 5H tính biên an toàn dọc tuyến. 5I tìm cơ hội lấy sau fill. 5J so chi phí cơ hội giữa giỏ lấy và fill. 5K thử hai hướng dựng đường. 5L dự trù pin cho cả giỏ và thời gian đợi sạc. 5M phân tán ba xe tới các cụm kệ khác nhau.</p>
<aside>Các dòng dùng đối chứng riêng. Ca dài hơn cho phép nhiều chuyến hơn. Không lấy hiệu hai dòng khác thời lượng làm mức tiến bộ.</aside>""",
)
page(
    "06 · Học tăng cường",
    "Double-DQN quyết định gì trong 5AC?",
    f"""
<h2>Mạng trực tuyến chọn, mạng đích đánh giá</h2>
<p>Với trạng thái s, hành động a và phần thưởng r, mạng học điểm Q(s,a) cho một ứng viên. Sau khi quan sát trạng thái tiếp, mạng trực tuyến chọn hành động có điểm lớn nhất. Mạng đích giữ cố định trong một số lần cập nhật để định giá lựa chọn đó.</p>
<aside>a* = argmax Q<sub>trực tuyến</sub>(s’, a) &nbsp; · &nbsp; y = r + γ Q<sub>đích</sub>(s’, a*)<br>Khi không còn ứng viên, y = r. Sai số cập nhật được giới hạn trước khi tối ưu bằng Adam.</aside>
{
        table(
            "Mạng|Đầu vào và quyết định",
            [
                [
                    "Số xe",
                    "Quan sát khoảng cách cửa, lượng hàng đang chở, số xe sống, pin, tồn kho và hạn mức trước. Xét 0–3 xe, cộng điểm song song và phạt tắc cửa.",
                ],
                [
                    "Phân công",
                    "188 đầu vào, 64 nút ẩn ReLU. Chấm ngăn lấy, fill hoặc đường về. Tám biến mới xét cụm cháy, cửa, độ dài, khả năng xuất xe, chuyển việc và fill.",
                ],
                [
                    "Sạc",
                    "So tiếp tục với yêu cầu sạc. Kiểm tra ngân sách pin và dự phòng 22 mana. Một cổng có tốc độ 10 mana/tick, giới hạn pin 200.",
                ],
            ],
        )
    }
<h2>Điểm giao, điểm học và phí di chuyển</h2>
<p>Điểm so sánh = giao + 20 × fill − 100 × xe cháy − 0,1 × mana. Mana = tick hoạt động + số tick tăng tốc + 0,5 × số góc 90° đã xoay. Tick chờ trên sàn và nâng hàng cũng tốn một mana. 5U cho phép thêm t(n) vào g(n) + h(n) trong ba ô. Khi có lửa, ưu tiên xoay cục bộ tắt, chi phí thực thi vẫn tính.</p>
<p>Hàm thưởng của xe trong 5AC dùng biến thiên giá trị trạng thái. Cộng 42 lần điểm giao, 76 lần điểm fill và 58 mỗi kiện ghép thêm. Trừ 4,2 lần mana, 3 mỗi lượt nhường, 575 mỗi chuyến rỗng và 10.000 khi xe bị mất. Mạng hạn mức còn dùng thế năng hàng đang chở. Đây là tín hiệu học, không dùng để xếp hạng thực nghiệm.</p>
<p>{link("src/planners/rl_dqn/model.py", "Mạng Q")} · {
        link("experiments/train_p5ac.py", "Quy trình học")
    } · {link("src/planners/rl_dqn/sprint.py", "Bộ điều phối")}</p>""",
)
page(
    "07 · Quyết định theo thời gian",
    "Từ nhận đơn đến chuyển việc và tăng tốc",
    """
<h2>5N–5U · Chi phí thật và dự phòng</h2>
<p>5N ghi phí xoay. 5O theo dõi mặt lửa gần cửa. 5P nhận biết năm người, dự đoán cục bộ và tìm lại đường. 5Q xét thêm điểm ghé trên đường về. 5R đổi mặt phục vụ của kệ. 5S ghép đơn và phạt tay không. 5T so hành lang thoát trên những đường ngắn. 5U cho phép bật hoặc tắt phí ưu tiên xoay.</p>
<h2>5V–5AB · Số điểm có thể giữ lại</h2>
<p>5V dự báo lúc lửa tới đoạn nguy hiểm. 5W xét hoàn thành việc gần trước khi thu xe. 5X lọc việc đầu và điểm ghép. 5Y ước lượng xác suất hoàn thành việc đầu, 5Z thêm xác suất có điều kiện để xong cả chuỗi. 5AA cộng kỳ vọng theo thứ tự. Với ba việc, p₂ xấp xỉ căn bậc hai của p₁ nhân p₃. Xe khác có thể nhận phần chưa lấy trong tối đa 28 tick.</p>
<aside>5AB và 5AC chỉ xét chuyển nếu B = Σ pᵢvᵢ − chi phí mana tăng thêm quy đổi − rủi ro − phần xe giao có thể làm − phương án khác của xe nhận &gt; 0.</aside>
<p>Việc chuyển chỉ thành công khi xe nhận lấy đúng ngăn và giao trong chuyến đó. Hàng đã ở trên xe không đổi chủ. Điểm kỳ vọng của cả chuỗi và điểm thực giao của một kiện là hai đại lượng khác nhau.</p>
<h2>5AC · Xử lý trước khi lửa khép lối về</h2>
<p>Kiểm tra kệ nguy hiểm gần biên kho và thời gian qua hành lang. Khi về, A* dùng số bước ngắn nhất tới cửa làm cận dưới, phạt ô sát lửa, vùng có thể bùng và bước đầu bị xe khác cản. Kiểm tra lại mỗi tick theo quan sát hiện tại.</p>
<p>Trên đoạn trống, xe đi một ô rồi hai ô, tức ba ô trong hai tick. Tick hai ô dùng 2 mana tổng cộng trước phí xoay. Khi gần người, thiếu dự phòng, hết đường, gặp vùng nguy hiểm hoặc ô đã giữ chỗ, bỏ bước phụ. Ô trung gian được ghi riêng để kiểm tra cạnh, vị trí và vẽ đường thực.</p>""",
)


def milestones():
    stages = ["5" + k for k in (*"fghijklmnopqrstuvwxyz", "aa", "ab", "ac")]
    names = [
        "Học phối hợp",
        "Dự phòng",
        "Biên lửa",
        "Gom hàng",
        "Cân bằng fill",
        "Hai lối về",
        "Pin cả giỏ",
        "Tách xe",
        "Phí xoay",
        "Lửa gần",
        "Né người",
        "Ghé thêm",
        "Mặt kệ",
        "Ghép đơn",
        "Tuyến về",
        "Xoay cục bộ",
        "Dự báo",
        "Thu xe",
        "Nhận đơn",
        "Xác suất",
        "Xác suất chuỗi",
        "Từng phần",
        "Chuyển việc",
        "Lửa dây chuyền",
    ]
    for k, n in zip(stages, names, strict=True):
        p, m = tree[k]["pick"], tree[k]["mixed"]
        yield [
            k.upper(),
            n,
            m["count"],
            p["values"]["total"][1],
            m["values"]["total"][1],
            m["values"]["fills"][1],
            sum(t["values"]["burned"][1] for t in (p, m)),
        ]


page(
    "08 · Lịch sử",
    "Hiệu quả theo từng thế hệ điều phối",
    f"""
<p>Bảng ghi kết quả của phiên bản mới trong từng cặp đo tại thời điểm phát triển. N là số ca mỗi chế độ. Hai cột điểm là bình quân/ca. Fill là tổng kiện trong chế độ hỗn hợp. Cháy gộp cả hai chế độ.</p>
{table("Bản|Thay đổi chính|N|Điểm lấy|Điểm hỗn hợp|Fill|Cháy", milestones())}
<p class="fine">Các bộ seed, kích thước kho, số người, phí xoay và luật cháy thay đổi qua từng mốc. Để so công bằng, dùng cặp cùng ca tại <a href="{BASE}tree.html#tong-hop">bảng tổng hợp</a>. Số ở 5AB lịch sử không thay cho đối chứng chạy lại ở trang kế tiếp.</p>""",
)


def summary(df):
    g = df.groupby("v")[fields].sum().loc[keys]
    return table(
        "Bản|Giao|Fill|Tay không|Mana|Điểm tổng|Cháy|Cạn", [[k, *r] for k, r in g.iterrows()]
    )


effect = ac("paired")
page(
    "09 · Đối chứng",
    "Bốn chính sách trên cùng hiện trường",
    f"""
<p>100 seed {d.seed.min()}–{
        d.seed.max()
    } × 2 chế độ × 4 chính sách = 800 lượt. Tất cả có cùng vị trí lửa ban đầu cách cửa 13–18 ô, cùng chuỗi kích hoạt, năm người, đơn và thiếu hàng trong từng cặp. Giữ cả ca không xuất xe. Mỗi ô trong hai bảng là tổng.</p>
<h2>Chỉ lấy hàng</h2>{summary(d[~d.mixed])}
<h2>Lấy và fill</h2>{summary(d[d.mixed])}
<h2>So với đích tối ưu</h2>
{
        table(
            "Chỉ số|Đối chứng|5AC|Chênh lệch|Kết luận",
            [
                [title, base, v, v - base, "Đạt" if sign * (v - base) > 0 else "Chưa đạt"]
                for title, base, v, sign in [
                    ("Giao so với 5O", scores.loc["5O", "delivered"], a.delivered, 1),
                    ("Fill so với 5S", scores.loc["5S", "fills"], a.fills, 1),
                    ("Tay không so với 5AB", b.empty_returns, a.empty_returns, -1),
                    ("Mana so với 5AB", b.mana_used, a.mana_used, -1),
                    ("Điểm so với 5AB", b.total, a.total, 1),
                ]
            ],
        )
    }
<aside>Chính sách trước giữ cách di chuyển cũ. Chỉ 5AC có bước phụ. So sánh này đo toàn bộ thay đổi khi triển khai. Thử nghiệm tắt bước phụ ở trang sau giúp phân biệt tác động của tăng tốc.</aside>
<p>{link("results/p5ac_holdout.csv", "800 lượt")} · {
        link("results/p5ac_paired.csv", "Chênh lệch theo seed")
    } · {link("results/p5ac_audit.csv", "Kiểm tra từng ca")}</p>""",
)
tr = ac("training")
val = ac("validation")
ab = ac("ablation")
abrows = ab.groupby("policy")[fields].sum()
cfg = json.loads((ROOT / "configs/p5ac_sprint.json").read_text())


def paired():
    for k, label in zip(fields[:5], ["Giao", "Fill", "Tay không", "Mana", "Điểm tổng"]):
        e = effect[
            (effect.reference == "5AB")
            & (effect.metric == k)
            & (effect["mode"] == ("mixed" if k == "fills" else "both"))
        ].iloc[0]
        yield [label, e.delta, e.lo, e.hi, e.better, e.equal, e.worse]


page(
    "10 · Kiểm chứng",
    "Huấn luyện, kiểm định và độ bất định",
    f"""
<p>Khởi tạo từ 5AB, giữ 180 hàng trọng số đầu, tám hàng mới bằng 0. Học {len(tr)} ca từ seed 600000, cập nhật theo khối 16. Bộ nhớ phát lại 6.000 mẫu mỗi mạng, lô 48, γ = 0,97, tốc độ học 0,00045. Đồng bộ mạng đích sau 80 cập nhật. Mỗi mạng có 640 lượt cập nhật khi kết thúc huấn luyện.</p>
<h2>Quy trình chọn cấu hình</h2>
<p>Kiểm định tại mốc 64 và 128, mỗi mốc dùng 16 seed × 2 chế độ từ 610000. Ưu tiên ít xe mất, đủ dự phòng, sau đó điểm xác thực. Chọn mốc 64 (83,05 so với 82,40). Thử 10 cấu hình trên 60 seed phát triển × 2 chế độ, tổng 1.200 lượt, trước bước bổ sung kiểm tra lối thoát. Dùng cấu hình {cfg["selected_ac"][0]} khi chỉ lấy và {cfg["selected_ac"][1]} khi có fill.</p>
<h2>So từng thành phần trên 30 seed phát triển × 2</h2>
{table("Cấu hình|Giao|Fill|Tay không|Mana|Tổng|Cháy|Cạn", [[k, *r] for k, r in abrows.iterrows()])}
<p>Frozen giữ mạng 5AB với luật mới. No boost tắt bước phụ và giữ mạng 5AC. Double-DQN dùng đầy đủ. Các thử nghiệm thành phần dùng ca phát triển, tách khỏi kết quả độc lập.</p>
<h2>5AC trừ 5AB trên ca độc lập</h2>
{table("Chỉ số|Δ/ca|Cận 2,5%|Cận 97,5%|Tốt|Bằng|Kém", paired())}
<p class="fine">Lấy mẫu lại 10.000 lần theo seed, giữ hai chế độ của cùng seed đi cùng nhau. Riêng fill dùng chế độ hỗn hợp. Ba cột cuối đếm seed. Khoảng chứa 0 cho thấy chưa có đủ bằng chứng về hướng thay đổi ổn định.</p>""",
)
logs = ac("transfers")
before = ac("baseline_transfers")
chains = ac("chains")


def transferrows():
    for k, t in [("5AB", before), ("5AC", logs)]:
        yield [
            k,
            len(t),
            t.delivered.gt(0).sum(),
            100 * t.delivered.gt(0).mean(),
            t.delivered.sum(),
        ]


def distance_rows():
    for distance, w in d[d.v.isin(["5AB", "5AC"])].groupby("distance"):
        g = w.groupby("v")[fields].sum()
        delta = g.loc["5AC"] - g.loc["5AB"]
        yield [distance, len(w) // 2, *delta.iloc[:5]]


page(
    "11 · Phân tích",
    "Khoảng cách, chuyển việc và an toàn",
    f"""
<h2>Chênh lệch tổng 5AC trừ 5AB theo khoảng cách ban đầu</h2>
{table("Ô|Ca/bản|Giao|Fill|Tay không|Mana|Điểm tổng", distance_rows())}
<p>Mỗi khoảng cách có 16 hoặc 17 seed. Hãy xem số ca trước khi so tổng. Kệ nằm gần biên có thể làm mất cả hành lang, nên cùng khoảng cách tới cửa chưa chắc có cùng rủi ro.</p>
<h2>Chuyển việc có về đúng cửa?</h2>
{table("Bản|Lượt chuyển|Giao đúng|Tỷ lệ %|Giá trị đã giao", transferrows())}
<p>5AC loại {num(audit.rejected.sum())} đề nghị có lợi ích chưa đủ. Một ngăn có thể được xét lại nhiều lần. Giá trị chuyển đã nằm trong tổng giao. Lợi ích dự báo cho chuỗi không phải số điểm tăng thêm chắc chắn của cả đội.</p>
{table("Bản|Kế hoạch ghép|Xong phần đầu|Xong một phần|Xong toàn bộ", chains[(chains["mode"] == "all") & (chains.length == 0)][["policy", "plans", "first", "partial", "complete"]].values.tolist())}
<h2>Kiểm tra theo tick</h2>
<p>Trong 200 lượt, 5AC ghi {num(x.boosts.sum())} tick tăng tốc, {num(x.reroutes.sum())} lần chuyển hướng tránh người và {num(x.close.sum())} lượt sát người. Số ca có phản ứng lan từ kiện sang kiện là {num(x.chain.gt(0).sum())}. Mỗi seed có hai chế độ. Pin thấp nhất {num(x.minimum.min())}/200 mana. Kiểm toán ghi 0 va chạm, 0 đổi chỗ trực diện, 0 xe cháy và 0 xe cạn pin.</p>
<aside>Đây là kiểm tra trên ca mô phỏng. Xác suất lan lửa, thời gian thao tác và tốc độ không phải thông số vận hành kho thực.</aside>""",
)

page(
    "12 · Diễn giải",
    "Vì sao điểm tăng khi giao ít hàng hơn?",
    f"""
<p class="lead">Trên bộ độc lập, 5AC đạt 9.134,4 điểm tổng, tăng 525,55 điểm so với 5AB. Sáu xe cháy ở 5AB tạo ra chênh lệch 600 điểm phạt. Nếu bỏ riêng phần phạt này, 5AC thấp hơn 74,45 điểm.</p>
{
        table(
            "Thành phần|5AB|5AC|Đóng góp vào Δ điểm",
            [
                ["Giá trị giao", b.delivered, a.delivered, a.delivered - b.delivered],
                ["Fill × 20", 20 * b.fills, 20 * a.fills, 20 * (a.fills - b.fills)],
                [
                    "Phạt năng lượng",
                    -0.1 * b.mana_used,
                    -0.1 * a.mana_used,
                    0.1 * (b.mana_used - a.mana_used),
                ],
                ["Phạt xe cháy", -100 * b.burned, -100 * a.burned, 100 * (b.burned - a.burned)],
                ["Tổng", b.total, a.total, a.total - b.total],
            ],
        )
    }
<h2>Chế độ hỗn hợp tạo ra phần tăng</h2>
<p>Chỉ lấy giảm 95,2 điểm, tăng 5 chuyến tay không và dùng thêm 222 mana. Lấy + fill tăng 620,75 điểm, giảm 17 chuyến tay không và tiết kiệm 567,5 mana. So với 5O, đội xuất xe 388 thay vì 552 lần, giao ít hơn 3.664 điểm. 5O mất 43 xe. 5S fill nhiều hơn 5 kiện và mất 35 xe.</p>
<p>Trên 60 lượt phát triển, bật bước phụ tăng 270 điểm giao và 5 kiện fill, tốn thêm 306 mana. Khi giữ luật nhưng thay mạng đóng băng bằng trọng số học tiếp, giá trị giao giữ nguyên và fill giảm một. Không thể quy toàn bộ hiệu quả cho mạng mới.</p>
<h2>Hai ca buộc phải thay đổi cách đánh giá</h2>
<p>Ở đợt 640000–640099, ca 640010 và 640050 mất xe do hành lang bị cắt. Ở đợt 660000–660099, một xe cạn pin tại ca 660075 sau khi bị đẩy xa cửa. Các bộ này được chuyển sang hồi quy cùng 630000–630099. Bản sửa kiểm tra khoảng đi sâu khi nhận việc mới, thời gian vượt hàng lửa, vị trí kệ sát biên và vùng sắp bùng.</p>
<aside>Kết quả cuối dùng riêng 680000–680099. Khoảng 95% của chênh lệch điểm tổng mỗi ca so với 5AB là [−2,31 đến +7,45]. Chưa thể kết luận 5AC luôn tốt hơn.</aside>""",
)
page(
    "13 · Mở rộng",
    "Học liên kết và các bước kiểm chứng tiếp theo",
    f"""
<h2>Giữ quyết định an toàn tại kho</h2>
<p>Federated learning cho phép nhiều xe hoặc nhiều kho học tại chỗ rồi gửi cập nhật thay vì toàn bộ nhật ký. Một thí điểm nên bắt đầu với mạng ước lượng chờ người hoặc khả năng hoàn thành việc đầu. Giữ bộ kiểm tra pin, lửa và đặt chỗ đồng bộ trong kho.</p>
<aside>FedAvg · Trọng số vòng mới là trung bình có trọng số theo số mẫu của từng bên. Với tham số θᵢ và nᵢ mẫu ở bên i, tính θ = Σ nᵢθᵢ / Σ nᵢ.</aside>
<p>Thử chia dữ liệu theo kho hoặc theo xe, giữ riêng kho kiểm tra. So mạng tập trung, mạng riêng và FedAvg theo điểm giao, số kiện fill, mana, xe gặp sự cố, lưu lượng truyền và độ trễ. Quỹ đạo ba xe có tương quan, có thể thiên lệch khi một xe thường phải đi xa. Học liên kết chưa được triển khai hoặc đo ở 5AC. Việc tổng hợp mô hình không tự giải quyết xung đột theo tick.</p>
<h2>Thứ tự thử tiếp</h2>
<p><b>1.</b> Ước lượng thời gian cửa bị cắt theo từng hướng và cho phép ghép đơn gần tuyến về khi khoảng dự phòng đủ. Kiểm tra cả số lần xe không được xuất dù có đơn khả thi.</p>
<p><b>2.</b> Tách ngân sách năng lượng cho các ca chỉ lấy. Đo thêm mana trên 100 điểm hàng và số lần tăng tốc tránh được một chuyến rỗng. Không chỉ tối thiểu hóa tổng mana vì đội đứng yên cũng tiết kiệm pin.</p>
<p><b>3.</b> Thử nhiều cụm độc lập, hàng nguy hiểm có thể di dời, tắc cửa và lịch người chưa gặp. Khóa cấu hình trước khi sinh bộ kiểm tra mới. Đánh giá cả các ca thất bại.</p>
<h2>Tra cứu và tái lập</h2>
<p>{link("ARCHITECTURE.md#tai-lap-5ac", "Các lệnh tái lập")} · {link("CAY_THUAT_TOAN.md", "Cây thuật toán")} · {link("GIAI_PHAU.md#tang-5ac", "Phân tích 5AC")} · <a href="{BASE}fleet.html?stage=5ac&amp;seed=620000&amp;mode=mixed&amp;tick=41#cascade">Ca 620000 ở tick 41</a></p>
<p class="fine">Tham khảo cho hướng mở rộng · McMahan và cộng sự (2017), <a href="https://proceedings.mlr.press/v54/mcmahan17a.html">Communication-Efficient Learning of Deep Networks from Decentralized Data</a>, AISTATS, PMLR 54, 1273–1282. Số liệu thực nghiệm còn lại do COSH mô phỏng, xem các CSV liên kết trong báo cáo.</p>""",
)
fresh = ac("cadence_test")
fresh["v"] = fresh.policy.str.split().str[0]
new_keys = [*keys, "5AC.2"]
fresh_scores = fresh.groupby("v")[fields].sum().loc[new_keys]
new = fresh[fresh.v == "5AC.2"]
page(
    "Phụ lục 1 · Điều phối 5AC.2",
    "Xe có thể đi nhanh ở đoạn nào?",
    f"""
<p class="lead">5AC.2 giữ ba mạng Double-DQN của 5AC. Đợt hai thay cách ước tính thời gian và xếp hạng đơn khi chạy. Không huấn luyện lại mạng cho đợt này.</p>
<h2>Tách thời gian khỏi năng lượng</h2>
<p>Ở lối trống, quãng đường d ô cần ⌈2d/3⌉ nhịp với chu kỳ 1 rồi 2 ô. Chặng 9 ô đi và 9 ô về, nâng tầng 2, cần ít nhất 14 nhịp và 20 mana trước phí xoay. Khi người hoặc xe chắn lối, bước phụ có thể bị bỏ. Bộ điều phối chỉ cộng lại 0,27 nhịp mỗi ô vào dự phòng trên lối đủ thoáng. Đường phía bắc hẹp vẫn dùng chốt an toàn cũ.</p>
<h2>Đơn đầu và đơn ghép</h2>
<p>Điểm xếp hạng cơ sở gồm 0,45 × Q và một phần tư lợi ích ròng của lần chuyển hợp lệ. Gọi ΔE là mana tăng thêm so với về cửa ngay, B là lợi ích phần đuôi sau khi giảm trọng số cho fill. Ở cửa, cộng (V + 0,6B) × (0,72 + 0,28p) − 0,74ΔE với p là xác suất hoàn thành việc đầu. V dùng giá trị hàng hoặc ưu tiên fill 39 khi xếp hạng. Fill thực tế vẫn chỉ ghi 20 điểm.</p>
<p>Xe xét thêm chi phí trùng việc, khả năng lấy hàng sau fill và quãng đi xa. Khi xe đã rời cửa, phần tăng là giá trị món + 0,4B − 0,6ΔE. Nếu người sắp đi vào ô thao tác, xe nhường ô và giữ nhiệm vụ để xét lại ở nhịp sau.</p>
<h2>Ca 660018 · Lửa tiến sát cạnh đông</h2>
<p>Một bản thử mất xe ở nhịp 63. Xe về quá muộn dù mặt kệ ban đầu còn trống. Bản sửa theo dõi biên lửa sáu nhịp gần nhất. Khi hành lang chỉ còn tối đa sáu ô và lửa tiến ít nhất hai ô, xe phải qua điểm nghẽn trong ba nhịp trên mỗi ô còn lại. Lệnh thu xe chuyển từ nhịp 14 về nhịp 11.</p>
<aside>Kiểm tra lại 920 lượt đã biết gồm 120 lượt phát triển, 600 lượt hồi quy và 200 lượt độc lập của đợt trước. Không có xe cháy, cạn pin, xung đột hoặc chuyến dang dở. Tất cả các lượt này đều tách khỏi đợt hai ở trang sau.</aside>
<p>{link("src/planners/rl_dqn/cadence.py", "Mã điều phối")} · {link("results/p5ac_cadence_check.csv", "920 lượt kiểm tra")} · <a href="{BASE}cadence.html">Phát song song</a></p>""",
)
page(
    "Phụ lục 2 · Kiểm tra độc lập",
    "Fill vượt 5S, giá trị giao vẫn thấp hơn 5O",
    f"""
<p class="lead">Năm chính sách, mỗi bản chạy 100 seed mới từ 690000 đến 690099 ở cả hai chế độ. Chỉ đối chiếu các bản trên cùng tập. Bảng dùng tổng trên 200 lượt mỗi bản.</p>
{table("Bản|Giao|Fill|Tay không|Mana|Điểm tổng|Cháy|Cạn", fresh_scores.reset_index().values.tolist())}
<h2>5AC.2 so với 5AB</h2>
<p>Tăng 590 điểm giao và 14 kiện fill, giảm 25 chuyến rỗng và tiết kiệm 559,5 mana. Riêng chế độ chỉ lấy dùng thêm 7,5 mana. Chế độ hỗn hợp tiết kiệm 567 mana. Điểm tổng tăng 2.525,95, trong đó 1.600 điểm đến từ tránh phạt cháy.</p>
<p>So với 5AC trên chính bộ mới, 5AC.2 giao thêm 772 điểm, thêm 29 kiện fill, giảm 33 chuyến tay không nhưng dùng thêm 533 mana. Đội đổi hướng tránh người {num(new.reroutes.sum())} lần. Không có xung đột và pin thấp nhất còn {num(new.minimum.min())}/200.</p>
<h2>Khoảng tin cậy 95% của chênh lệch mỗi ca</h2>
<p>Bootstrap 10.000 lần theo seed, giữ cặp hai chế độ. Số kiện fill hơn 5S trung bình 0,04 trong chế độ hỗn hợp, khoảng từ −0,15 đến +0,23. Mức hơn 4 kiện trên mẫu này chưa đủ để khẳng định ưu thế ổn định. Giao thấp hơn 5O trung bình 7,315 điểm mỗi ca, khoảng từ −12,58 đến −2,14. Thiếu 584 điểm khi chỉ lấy và 879 khi lấy kèm fill.</p>
<h2>36 trong 40 lần chuyển việc giao được hàng</h2>
<p>1.048 điểm chuyển việc đã tính trong tổng giao. Ở <a href="{BASE}cadence.html?seed=690082&amp;tick=9">ca 690082</a>, R1 chuyển cho R2 ở nhịp 9, R2 giao 30 điểm ở nhịp 26. Ở <a href="{BASE}cadence.html?seed=690051&amp;tick=7">ca 690051</a>, lợi ích ròng dự báo +21,62 nhưng R3 không giao được món đã nhận. Đây là hai ví dụ được chọn để minh họa.</p>
<aside>Mục tiêu còn lại là tăng giá trị giao. Nên thử chọn đồng thời các điểm lấy có chung lối về trước khi xuất xe, với giới hạn mana cho toàn nhóm đơn.</aside>
<p><a href="{BASE}charts.html#kiem-tra-nhip">Biểu đồ</a> · {link("results/p5ac_cadence_test.csv", "1.000 lượt")} · {link("results/p5ac_cadence_paired.csv", "Khoảng tin cậy")} · {link("results/p5ac_cadence_events.csv", "40 lần chuyển")}</p>""",
)
packed = ac("packing_test")
packed["v"] = packed.policy.str.split().str[0]
labels3 = ["5O", "5S", "5AB", "5AC.2", "5AC.3"]
batch = packed.groupby("v")[fields].sum().loc[labels3]
trial3 = packed[packed.v == "5AC.3"]
pairs3 = ac("packing_paired")
hist3 = ac("packing_check")
pilot3 = ac("packing_pilot")
assert set(trial3.seed) == set(range(710000, 710100)) and len(trial3) == 200
assert set(hist3.seed).isdisjoint(trial3.seed)
assert len(hist3) == 1320 and len(pilot3) == 1000
assert (
    not pd.concat([trial3, hist3])[["conflicts", "swaps", "burned", "zero", "unfinished"]]
    .to_numpy()
    .any()
)
events3 = ac("packing_events")


def example3(success):
    r = events3[events3.mixed & (events3.delivered.gt(0) == success)].iloc[0]
    outcome = f"giao {int(r.delivered)} điểm" if success else "không giao được hàng"
    return f'<a href="{BASE}cadence.html?version=3&amp;seed={r.seed}&amp;tick={r.tick}">Ca {r.seed}</a> · R{r.donor + 1} → R{r.receiver + 1} ở nhịp {r.tick}. Lợi ích dự báo +{num(r.net)}. Đến nhịp {r.end}, xe nhận {outcome}.'


def confidence3():
    for mode, metric, ref, title in (
        ("both", "delivered", "5O", "Giao so với 5O"),
        ("mixed", "fills", "5S", "Fill so với 5S¹"),
        ("both", "empty_returns", "5AB", "Tay không so với 5AB"),
        ("both", "mana_used", "5AB", "Mana so với 5AB"),
        ("both", "total", "5AB", "Điểm so với 5AB"),
    ):
        r = pairs3[
            (pairs3["mode"] == mode) & (pairs3.metric == metric) & (pairs3.reference == ref)
        ].iloc[0]
        yield [title, r.delta, r.lo, r.hi, r.better, r.equal, r.worse]


def difference3(frame):
    b = frame.groupby("v")[fields].sum()
    return [
        b.at["5AC.3", k] - b.at[ref, k] for k, ref in zip(fields, ["5O", "5S", "5AB", "5AB", "5AB"])
    ]


def gains3(reference):
    g = batch.loc["5AC.3"] - batch.loc[reference]
    return [reference, g.delivered, g.fills, g.empty_returns, g.mana_used, g.total]


page(
    "Phụ lục 3 · Điều phối 5AC.3",
    "Khi nào nên để xe đang chạy ghé thêm kệ?",
    f"""
<p class="lead">Một xe đang về có thể ghé lấy món thứ hai. Nếu xuất thêm xe, đội phải trả cả chi phí đi và về, đồng thời hai xe có thể chặn nhau ở cửa.</p>
<h2>Lập danh sách điểm ghé</h2>
<p>Với mỗi điểm đầu hợp lệ, tìm kiếm theo chiều sâu thử thêm tối đa hai điểm lấy. Thứ tự ghé làm thay đổi hướng xe, phí xoay và thời gian còn lại khi tới kệ. Sức chứa vẫn là ba. Mỗi lượt xuất xe được mang tối đa một kiện fill. Các điểm sau là dự kiến và có thể chuyển giao. Chỉ ghi điểm giao khi hàng thật sự về cửa.</p>
<aside>U = giá trị các điểm lấy + 40 nếu có fill − λ × ΔE<br>ΔE là phần mana tăng thêm so với về cửa ngay, gồm đi, xoay và nâng. λ = 0,94 ở cửa khi chỉ lấy, 1,02 ở cửa khi có fill và 0,69 khi đã đi.</aside>
<p>Đội dùng lại ba mạng của 5AC. Điểm xếp hạng gồm 0,16 × Q, U và 0,18 × lợi ích ròng khi nhận việc. Xe ở cửa còn trừ 30% tổng lợi ích bị mất của các phương án fill bị trùng điểm lấy. Các điều chỉnh khác xét khoảng cách, khả năng hoàn thành và việc đi tay không. Chuyển giao phải qua kiểm tra lợi ích ròng của 5AB. Điểm fill khi chấm kết quả vẫn là 20.</p>
<h2>Vì sao đổi cách đi vòng?</h2>
<p>Trong đợt thử 700000–700099, R1 ở ca 700069 chỉ lấy đã gom 33 điểm nhưng dao động giữa hai ô. Tìm đường tránh lửa muốn đi vòng, còn quy tắc đi thẳng kéo xe ngược lại. Xe cháy ở nhịp 41. Khi phải đi xa cửa để vòng qua lửa, bản sửa ưu tiên đường tránh trong năm nhịp và ngắt bước phụ. Ca 640028 cho thấy xe còn có thể mắc kẹt khi vượt cả hai trục lửa. Xe từ chối đi sâu qua cả hai trục nếu lối đông còn tối đa bảy ô.</p>
<p>Ở lối bắc, xe xét những người trong bán kính ba ô, thử bước đi và chờ trong năm nhịp. Ca 660075 từng cạn pin vì phải lùi liên tục. Sau sửa, cả {num(len(hist3))} lượt hồi quy đều kết thúc an toàn.</p>
<p>{link("src/planners/rl_dqn/packing.py", "Mã điều phối")} · {link("results/p5ac_packing_pilot.csv", "Đợt thử có lỗi")} · {link("results/p5ac_packing_check.csv", "Hồi quy")}</p>""",
)

page(
    "Phụ lục 4 · Đối chiếu 5AC.3",
    "Kết quả trên 100 kịch bản mới",
    f"""
<p>Kho 120 × 60, lửa cách cửa 13–18 ô, ba xe và năm người. Dùng seed 710000–710099, mỗi seed chạy cả hai chế độ với năm chính sách. Mọi tổng đều tính cả lượt không xuất xe.</p>
{table("Bản|Giao|Fill|Tay không|Mana|Điểm tổng|Cháy|Cạn", batch.reset_index().values.tolist())}
<h2>5AC.3 trừ từng bản đối chiếu, gộp hai chế độ</h2>
{table("Mốc|Giao|Fill|Tay không|Mana|Điểm tổng", [gains3(v) for v in labels3[:-1]])}
<h2>Đạt mục tiêu nào trong từng chế độ?</h2>
{table("Chế độ|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Điểm − 5AB", [[label, *difference3(frame)] for label, frame in (("Chỉ lấy", packed[~packed.mixed]), ("Lấy + fill", packed[packed.mixed]), ("Cả hai", packed))])}
<p>5AC.3 còn thiếu 2.278 điểm giao để bằng 5O và 9 kiện fill để bằng 5S. So với 5AB, chế độ chỉ lấy phát sinh thêm 6 chuyến rỗng. Chế độ hỗn hợp giảm 8 chuyến rỗng và tạo toàn bộ mức tăng 179 điểm giao.</p>
<aside>5AC.3 ghi nhận {num(trial3.boosts.sum())} nhịp tăng tốc và {num(trial3.reroutes.sum())} lần đổi đường né người. Mức pin thấp nhất còn {num(trial3.minimum.min())}/200 mana. Không ghi nhận va chạm, đổi chỗ trực diện, cháy hoặc cạn pin trong 200 lượt của bản này.</aside>
<p><a href="{BASE}charts.html#kiem-tra-ghep">Đổi chế độ trên biểu đồ</a> · {link("results/p5ac_packing_test.csv", "Tải 1.000 lượt")}</p>""",
)

page(
    "Phụ lục 5 · Độ tin cậy",
    "Chênh lệch nào nhất quán qua nhiều ca?",
    f"""
<p class="lead">Mỗi seed tạo một cặp kịch bản dùng chung kho và lửa. Lấy mẫu lại 10.000 lần theo seed để tránh xem hai chế độ là độc lập.</p>
{table("Chỉ số|Δ/ca|Cận 2,5%|Cận 97,5%|Hơn|Hòa|Kém", list(confidence3()))}
<p>¹ Fill xét chế độ hỗn hợp. Ba cột cuối đếm seed. Khoảng 95% cho thấy 5AC.3 tốn ít mana hơn 5AB và giao thấp hơn 5O. Chênh lệch về fill, tay không và điểm tổng vẫn có thể bằng 0.</p>
<h2>Chuyển giao</h2>
<p>Trong {num(len(events3))} lần chuyển giữa hai xe, {num(trial3.fulfilled.sum())} lần giao được hàng. Tổng {num(events3.delivered.sum())} điểm của các món đó đã nằm trong giá trị giao. Đây là giá trị hàng do xe nhận mang về, không thể quy toàn bộ thành phần tăng nhờ chuyển giao.</p>
<p>{example3(True)}</p><p>{example3(False)}</p>
<h2>Giới hạn và bước thử kế tiếp</h2>
<p>Thay đổi lần này đồng thời tác động đến xuất xe, dự kiến điểm ghé và đường về. Muốn biết từng phần đóng góp bao nhiêu, cần tắt riêng từng phần và chạy lại trên cùng các seed. Chưa thể suy ra hiệu quả ở kho thật hoặc xác suất sự cố bằng không từ tập mô phỏng.</p>
<aside>Ưu tiên tiếp theo là dự báo chi phí chờ thực tế tại cửa và xác suất mất hàng khi ghé kệ kế tiếp. Dùng các dự báo để so các tập đơn không trùng nhau của cả ba xe ở cùng một thời điểm.</aside>
<p>{link("results/p5ac_packing_paired.csv", "Các khoảng 95%")} · {link("results/p5ac_packing_events.csv", "Từng lần chuyển")} · <a href="{BASE}cadence.html?version=3">Phát song song</a></p>""",
)

cur4 = group_df[group_df.v == "5AC.4"]
events4 = ac("group_events")
study = ac("group_ablation")
pair4 = ac("group_paired")
reg = ac("group_check")
training = ac("group_training")
valid4 = ac("group_validation")
pilot4 = ac("group_pilot")
before4 = pilot4[pilot4.policy == "5AC.4 Double-DQN"]
after4 = reg[reg.seed.isin(before4.seed)]
assert set(before4.seed) == set(range(730000, 730200))
assert len(before4) == len(after4) == 400
assert set(cur4.seed) == set(range(740000, 740200))
assert len(cur4) == 400 and len(group_df) == 2000 and len(study) == 800
assert not set(cur4.seed).intersection(set(reg.seed) | set(training.seed) | set(valid4.seed))
assert (
    not pd.concat([reg, cur4])[["conflicts", "swaps", "burned", "zero", "unfinished"]]
    .to_numpy()
    .any()
)


def shifts4():
    for key, label in [(False, "Chỉ lấy"), (True, "Lấy + fill"), (None, "Cả hai")]:
        df = group_df if key is None else group_df[group_df.mixed == key]
        s = df.groupby("v")[fields].sum()
        a = s.loc["5AC.4"]
        yield [
            label,
            a.delivered,
            a.fills,
            a.delivered - s.at["5O", "delivered"],
            a.fills - s.at["5S", "fills"],
            a.empty_returns - s.at["5AB", "empty_returns"],
            a.mana_used - s.at["5AB", "mana_used"],
        ]


def by_gap4():
    for gap, df in group_df.groupby("distance"):
        s = df.groupby("v")[fields].sum()
        a = s.loc["5AC.4"]
        yield [
            gap,
            len(df) // 5,
            a.delivered - s.at["5O", "delivered"],
            a.fills - s.at["5S", "fills"],
            a.empty_returns - s.at["5AB", "empty_returns"],
            a.mana_used - s.at["5AB", "mana_used"],
            a.total - s.at["5AB", "total"],
        ]


def example4(ok):
    r = events4[events4.mixed & (events4.delivered.gt(0) == ok)].iloc[0]
    end = f"giao {int(r.delivered)} điểm" if ok else "không giao được món hàng"
    return f'<a href="{BASE}cadence.html?version=4&amp;seed={r.seed}&amp;tick={r.tick}">Ca {r.seed}</a> · R{r.donor + 1} chuyển cho R{r.receiver + 1} lúc {r.tick}. Lợi ích ròng ước tính +{num(r.net)}. Đến nhịp {r.end}, xe nhận {end}.'


def intervals4():
    for metric, ref, mode, title in [
        ("delivered", "5O", "both", "Giao so với 5O"),
        ("fills", "5S", "mixed", "Fill so với 5S"),
        ("empty_returns", "5AB", "both", "Tay không so với 5AB"),
        ("mana_used", "5AB", "both", "Mana so với 5AB"),
        ("total", "5AB", "both", "Điểm so với 5AB"),
    ]:
        r = pair4[
            (pair4.metric == metric) & (pair4.reference == ref) & (pair4["mode"] == mode)
        ].iloc[0]
        yield [title, r.delta, r.lo, r.hi, r.better, r.equal, r.worse]


page(
    "Phụ lục 6 · 5AC.4",
    "Tính phần việc còn lại của hai xe khác",
    f"""
<p class="lead">Nếu cả hai xe đều dự kiến lấy cùng một món sau khi fill, cộng hai dự báo sẽ tính giá trị món đó hai lần. 5AC.4 thử các nhóm đơn không giao nhau trước khi cho xe ra cửa.</p>
<h2>Chi phí cơ hội</h2>
<p>Gọi U là điểm của nhóm đơn, T là tổng tốt nhất của tối đa hai xe còn lại và T′ là tổng tốt nhất khi loại các đơn xe đầu sẽ ghé. Bộ điều phối xếp hạng theo U − 0,42 × (T − T′), cộng 0,16 × Q và phần thưởng chuyển việc. Hệ số triển khai 0,42 phản ánh việc các điểm sau có thể thay đổi. T và T′ chỉ xét danh sách hiện có. Đội vẫn nhận từng xe qua một cửa.</p>
<p>Hai nhóm còn lại được xét theo thứ tự điểm giảm dần. Khi số xe còn trống nhân với điểm ứng viên không thể cải thiện phương án đang giữ, dừng duyệt nhánh đó. Mỗi đơn chuyển vẫn phải vượt chốt lợi ích ròng 5AB.</p>
<h2>Kiểm tra hành lang</h2>
<p>Trước khi nhận đơn, xe so các mặt kệ theo quãng đường, xoay và mức phơi nhiễm với lửa. Nếu hai ngả về có rủi ro khác nhau, kiểm tra cửa hẹp trên đường dự kiến, tốc độ lan quan sát được và nguy cơ bùng dây chuyền. Ở ca hồi quy 690044, xe từng đi lấy thêm hàng sau khi lửa đứng yên lâu. Từ nhịp 18, bản sửa hạn chế đi sâu khi lối bắc còn tối đa năm ô. Ca 680005 bổ sung kiểm tra chuyến sau qua cụm hàng dễ cháy sát lối bắc.</p>
<p>Trong <a href="{REPO}results/p5ac_group_pilot.csv">đợt thử 730000–730199</a>, xe cháy ở hai ca chỉ lấy 730060 và 730100. Bản sửa tính cả thời gian từ khi nâng xong tới khi qua hàng ngang của đám cháy, cộng 3–6 nhịp dự phòng ở lối đông hẹp. Chạy lại 400 lượt này, số xe cháy giảm từ {num(before4.burned.sum())} xuống {num(after4.burned.sum())}, giá trị giao từ {num(before4.delivered.sum())} còn {num(after4.delivered.sum())} điểm. Các ca này chỉ dùng để kiểm tra hồi quy.</p>
<h2>Học tiếp ba mạng</h2>
<p>256 tập từ 720000 đến 720255. Cập nhật theo lô 48 mẫu, γ = 0,97, tốc độ học 0,0004. Đồng bộ mạng đích sau 80 lần cập nhật. Mạng phân công tăng từ 188 lên 196 đầu vào, thêm lợi ích nhóm, chi phí cơ hội, dự phòng, độ dài chuỗi ở cửa, mật độ xe vừa xuất, cờ đi xa, gần lửa và fill kèm lấy.</p>
<p>Ở 64 lượt kiểm định từ 721000 đến 721031, mốc 256 giao 2.006 điểm, hơn mốc 128 đúng 40 điểm. Cả hai fill 79 kiện, không cháy và không cạn pin. Trong lúc khám phá, {num(training.burned.sum())} xe cháy. Các lượt huấn luyện tách khỏi đánh giá cuối.</p>
<p>{link("src/planners/rl_dqn/groups.py", "Mã điều phối")} · {link("results/p5ac_group_training.csv", "Nhật ký học")} · {link("results/p5ac_group_validation.csv", "Kiểm định")}</p>""",
)
page(
    "Phụ lục 7 · Kiểm tra độc lập",
    "Năm chính sách trên 200 kịch bản mới",
    f"""
<p>Seed 740000–740199, hai chế độ, 400 lượt mỗi bản. Dùng chung lửa, người, kệ và thông báo hết hàng. Bảng dưới tính tổng, kể cả khi không có xe xuất phát.</p>
{table("Bản|Giao|Fill|Rỗng|Mana|Điểm tổng|Cháy|Cạn", totals4.reset_index().values.tolist())}
<h2>5AC.4 và các mốc mục tiêu</h2>
{table("Chế độ|Giao|Fill|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", list(shifts4()))}
<p>5AC.4 giao hơn 5AB 2.646 điểm, bớt 18 chuyến rỗng và 1.033 mana. Fill bằng 5S. Khoảng thiếu 3.935 điểm giao so với 5O tập trung ở nhóm 18 ô (1.972 điểm). Đối chứng lịch sử 5O, 5S và 5AB giữ nguyên tốc độ gốc.</p>
<h2>Tách tác động của trọng số</h2>
<p>Chạy thêm 400 lượt với cùng bộ điều phối 5AC.4 và trọng số gốc 5AC, đặt trọng số cho tám đầu vào mới bằng 0. Hàng thứ hai là kết quả đã tính ở trên.</p>
{table("Mạng|Giao|Fill|Rỗng|Mana|Điểm tổng|Cháy|Cạn", [[label, *row] for label, row in zip(["Giữ nguyên", "Học tiếp"], study.groupby("policy")[fields].sum().loc[["5AC.4 frozen", "5AC.4 Double-DQN"]].values.tolist())])}
<aside>5AC.4 đã đổi đường né người {num(cur4.reroutes.sum())} lần và tăng tốc {num(cur4.boosts.sum())} nhịp. Pin thấp nhất còn {num(cur4.minimum.min())}/200. Không ghi nhận cháy, cạn pin, va chạm hoặc chuyến dang dở trên {num(len(reg))} lượt hồi quy và 400 lượt mới.</aside>
<p>{link("results/p5ac_group_test.csv", "2.000 lượt")} · {link("results/p5ac_group_ablation.csv", "Đối chứng trọng số")} · <a href="{BASE}charts.html#kiem-tra-nhom">Biểu đồ</a></p>""",
)
page(
    "Phụ lục 8 · Phân tích",
    "Khoảng cách nào làm thay đổi kết quả?",
    f"""
<p>Chênh lệch tổng của 5AC.4 so với từng mốc. Mỗi kịch bản có hai lượt cho mỗi chính sách. Giao, fill và điểm càng cao càng tốt. Rỗng và mana càng thấp càng tốt.</p>
{table("Ô|Lượt|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Điểm − 5AB", list(by_gap4()))}
<h2>Độ tin cậy của chênh lệch mỗi lượt</h2>
{table("Chỉ số|Δ/lượt|Cận 2,5%|Cận 97,5%|Hơn|Hòa|Kém", list(intervals4()))}
<p>Lấy mẫu lại 10.000 lần theo seed. Fill chỉ tính ở chế độ hỗn hợp. Ba cột cuối đếm kịch bản. Khoảng 95% của chênh lệch mana và chuyến rỗng so với 5AB đều chứa 0. Mức giảm quan sát được có thể thay đổi trên bộ khác.</p>
<h2>Xe nhận có giao được hàng?</h2>
<p>Giao thành công {num(cur4.fulfilled.sum())}/{num(cur4.transfers.sum())} lần chuyển việc. Giá trị đã nằm trong tổng giao là {num(cur4.recovered.sum())} điểm.</p>
<p>{example4(True)}</p><p>{example4(False)}</p>
<p>{link("results/p5ac_group_paired.csv", "Ước lượng ghép cặp")} · {link("results/p5ac_group_events.csv", "Nhật ký chuyển giao")} · <a href="{BASE}cadence.html?version=4">Phát lại</a></p>""",
)


def efficiency4():
    for name in labels4:
        sample = group_df[group_df.v == name]
        trips = sample.departures.sum()
        goods = sample.delivered.sum() + 20 * sample.fills.sum()
        yield [
            name,
            trips,
            sample.departures.eq(0).sum(),
            sample.multi.sum(),
            sample.paired.sum(),
            100 * sample.empty_returns.sum() / trips,
            100 * sample.mana_used.sum() / goods,
        ]


def split4():
    # All policies use the very same scenario set, including inactive runs.
    for key, label in [(False, "Chỉ lấy"), (True, "Lấy + fill")]:
        d = group_df[group_df.mixed == key]
        for name in ("5O", "5AB", "5AC.4"):
            sample = d[d.v == name]
            yield [
                label + " · " + name,
                sample.departures.sum(),
                sample.units.sum(),
                sample.delivered.sum(),
                sample.fills.sum(),
                sample.mana_used.sum(),
                sample.burned.sum(),
            ]


delta4 = totals4.loc["5AC.4"] - totals4.loc["5AB"]
q4 = study.groupby("policy")[fields].sum()
difference4 = q4.loc["5AC.4 Double-DQN"] - q4.loc["5AC.4 frozen"]
page(
    "Phụ lục 9 · Hiệu suất",
    "Ít chuyến rỗng có phải do ít xuất xe?",
    f"""
<p>So sánh cả số lần rời cửa và tỷ lệ về tay không. Một lượt mô phỏng có thể có nhiều chuyến hoặc cả ba xe cùng đứng yên. Cột đứng yên đếm lượt không có xe nào rời cửa.</p>
{table("Bản|Chuyến|Đứng yên|Nhiều việc|Ghép fill|Rỗng (%)|Mana/100 điểm", list(efficiency4()))}
<p>Chuyến nhiều việc hoàn thành ít nhất hai thao tác lấy được giao hoặc fill. Ghép fill là chuyến vừa fill vừa giao hàng. Hai cột có thể trùng nhau. Rỗng (%) chia số chuyến về tay không cho tổng số chuyến xuất phát, gồm cả chuyến có sự cố ở mẫu số.</p>
<p>Mana trên 100 điểm hàng = 100 × tổng mana / (giao + 20 × fill). Chỉ số này đo chi phí cho cùng một lượng điểm hàng. Cần đọc cùng tổng mana và số xe cháy ở trang 21.</p>
<h2>Chênh lệch đến từ chế độ nào?</h2>
{table("Chế độ · bản|Chuyến|Món giao|Giá trị giao|Fill|Mana|Cháy", list(split4()))}
<aside>So với 5AB, thay đổi tổng điểm là {num(delta4.total)}. Trong đó giao đóng góp {num(delta4.delivered)}, fill {num(20 * delta4.fills)}, tổn thất cháy {num(-100 * delta4.burned)}, tiêu hao mana {num(-0.1 * delta4.mana_used)} điểm.</aside>
<p>Đóng góp của ba mạng học tiếp cần đọc riêng. Giữ nguyên cách xét đường và điều phối, thay trọng số làm giá trị giao thay đổi {num(difference4.delivered)} điểm, fill {num(difference4.fills)} kiện và điểm tổng {num(difference4.total)}. Học tiếp tiết kiệm 1.221 mana nhưng mất 16 kiện fill. Chưa thể quy cải thiện so với 5AB cho việc huấn luyện thêm.</p>
<p><a href="{BASE}charts.html#kiem-tra-nhom">Lọc theo chế độ và khoảng cách</a> · {link("src/planners/rl_dqn/bundles.py", "Cách đếm chuyến")} · {link("results/p5ac_group_test.csv", "Bảng số liệu gốc")}</p>""",
)


# These cases have all been seen in earlier rounds. Keep the fresh 5AC.4
# comparison on the cover and display the new regression separately.

short = combined()
short_current = short[short.name == "5AC.5"]
assert len(short_current) == 2320 and len(short) == 11600
short_total = short.groupby("name")[fields].sum().loc[short_names]


def short_gaps():
    for gap, frame in short.groupby("distance"):
        sums = frame.groupby("name")[fields].sum()
        new = sums.loc["5AC.5"]
        yield [
            gap,
            len(frame) // 5,
            new.delivered - sums.at["5O", "delivered"],
            new.fills - sums.at["5S", "fills"],
            new.empty_returns - sums.at["5AB", "empty_returns"],
            new.mana_used - sums.at["5AB", "mana_used"],
            new.delivered - sums.at["5AC.4", "delivered"],
        ]


page(
    "Phụ lục 10 · 5AC.5",
    "Khi nào nên tiếp tục chuyến ngắn?",
    f"""
<p class="lead">Một vùng nguy hiểm bao quanh toàn bộ đám cháy có thể che mất lối đi vẫn thông. 5AC.5 xét lại từng ô cho các kệ cách cửa tối đa 15 bước khi phương án ban đầu bị từ chối.</p>
<h2>Thử hai đường ngắn</h2>
<p>Với từng chặng, xét đường ít xoay nhất trong số đường ngắn nhất và một đường tìm từ đầu đối diện. Chặng đi lẫn chặng về đều phải có một đường đạt yêu cầu trên tất cả các ô. Không ghép các phần rời nhau của hai đường.</p>
<aside>Gọi d là khoảng cách Manhattan từ ô đang xét tới lửa quan sát được, i là số bước từ đầu chặng. Từ chối đường nếu d &lt; 3, nếu ô nằm trong vùng bùng nguy hiểm hoặc nếu 4,85 × (d − 1) &lt; thời gian đã dùng + ⌈2i/3⌉ + 1.</aside>
<p>Trên chặng về, thời gian đã dùng gồm số nhịp đi và nâng. Hệ số 4,85 là ước lượng. Khi có người hoặc xe chắn đường, tăng tốc có thể bị ngắt. Hệ thống kiểm tra lại ở nhịp tiếp theo. Nếu lửa cách cửa ít nhất tám ô, bộ điều phối ưu tiên giữ số xe đang làm việc. Kiểm tra riêng về lửa và pin vẫn có thể thu xe.</p>
<h2>Chọn trọng số theo chế độ</h2>
<p>Chỉ lấy dùng bộ trọng số gốc 5AC với tám đầu vào mới có trọng số bằng 0. Hệ số chi phí khi xuất xe giảm từ 0,86 xuống 0,78 và khi đang trên sàn từ 0,61 xuống 0,46. Mốc ưu tiên chờ cho đơn gần giảm từ 10 xuống 9 nhịp. Khi có fill, giữ ba mạng đã học tiếp của 5AC.4. Đợt này không huấn luyện lại.</p>
<h2>Phạm vi kiểm tra</h2>
<p>Dùng 120 kịch bản chọn cấu hình và 1.040 kịch bản cũ còn lại để kiểm tra hồi quy. Mỗi bản chạy hai chế độ cho từng kịch bản. Ba bản đối chứng lịch sử giữ tốc độ gốc. Những bộ này đã xuất hiện trong nghiên cứu, vì vậy chỉ dùng để chẩn đoán. Đánh giá độc lập đợt bốn giữ riêng ở trang 21.</p>
<p>{link("src/planners/rl_dqn/short_route.py", "Kiểm tra đường")} · {link("experiments/short_p5ac.py", "Cấu hình")} · {link("experiments/publish_short_p5ac.py", "Ghép dữ liệu")}</p>""",
)
page(
    "Phụ lục 11 · 5AC.5",
    "So sánh trên 2.320 lượt mỗi chính sách",
    f"""
{table("Bản|Giao|Fill|Rỗng|Mana|Tổng điểm|Cháy|Cạn", short_total.reset_index().values.tolist())}
<p>5AC.5 giao hơn 5AB 14.524 điểm và thêm 63 kiện fill, giảm 97 chuyến tay không và 5.078,5 mana. So với 5AC.4, đội giao thêm 2.817 điểm và tám kiện fill, đồng thời tăng 12 chuyến rỗng và 4.635 mana.</p>
<h2>Lửa cách cửa bao xa lúc xuất phát?</h2>
{table("Ô|Lượt|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Giao − 5AC.4", list(short_gaps()))}
<p>Trong nhóm 18 ô, 5AC.5 giao thêm 651 điểm so với 5AC.4 và hơn 5AB 146 điểm. Tuy vậy, riêng nhóm này vẫn còn thiếu 6.938 điểm giao so với 5O. Ở nhóm 13 ô, 5AC.5 hơn 5S 12 kiện fill nhưng tiêu hao nhiều hơn 5AB 1.749,5 mana.</p>
<aside>Gộp cả sáu khoảng cách, 5AC.5 còn thiếu 19.840 điểm để ngang 5O và 65 kiện fill để ngang 5S. Chưa đạt hai mục tiêu vượt mốc. Cần thử trên bộ mới sau khi điều chỉnh chính sách.</aside>
<p>Giao thành công {num(short_current.fulfilled.sum())} trong {num(short_current.transfers.sum())} lần chuyển việc. Số hàng này trị giá {num(short_current.recovered.sum())} điểm, đã tính trong tổng giao. Xe đổi hướng tránh người {num(short_current.reroutes.sum())} lần. Pin thấp nhất còn {num(short_current.minimum.min())}/200. Không ghi nhận va chạm, cháy hay cạn pin trong các lượt của 5AC.5.</p>
<p><a href="{BASE}charts.html#kiem-tra-ngan">Bộ lọc đợt năm</a> · {link("results/p5ac_short_pooled.csv", "Bảng kết quả")} · {link("results/p5ac_short_events.csv", "Từng lượt chuyển")}</p>""",
)


def table6(df):
    return table(
        "Bản|Giao|Fill|Rỗng|Mana|Tổng điểm|Cháy|Cạn", [[k, *row] for k, row in df.iterrows()]
    )


page(
    "Phụ lục 12 · 5AC.6",
    "Xe nào nên đi tiếp?",
    f"""
<p class="lead">Cùng một khoảng cách lửa tới cửa, kệ dễ cháy cạnh lối về có thể khiến cả đội bị cô lập. Vị trí cụm kệ quyết định xe có được xét thêm đường hay không.</p>
<h2>Hai cách xét đường</h2>
<p>Khi có hàng dễ cháy ở hàng y ≤ 3, đội dùng quy tắc xuất xe 5AC.5 suốt ca. Lửa lan hai ô từ kệ ở hàng 3 có thể chạm hàng 1, chỉ chừa hàng 0. Nhánh này áp dụng ở {int(data6.exposed.sum() // 2)} trong 200 kho mới. Quyết định dùng thông tin có sẵn khi mở kho.</p>
<p>Ở các kho khác, không nhận việc mới cách cửa hơn 26 bước. Từ nhịp 8, xe chờ ở cửa bỏ qua kệ cách ít nhất 12 bước nếu cần vượt qua hành lang phía trên hoặc bên phải và lửa còn cách mép tương ứng tối đa 6 ô.</p>
<aside>Với chặng có s bước, thời gian đi thuận lợi là T(s) = ⌈2s/3⌉. Khi xét lại một chuyến từng bị từ chối, tại ô thứ i trên đường về, biên dự báo là α × khoảng cách tới lửa − T(đường đi) − nhịp nâng − T(i). Biên nhỏ nhất phải đạt 2 nhịp.</aside>
<p>Hệ số α khởi đầu ở 7,2, cộng 0,5 với công việc đang làm và trừ 0,9 khi lửa tăng nhanh. Xe còn kiểm tra lối qua hai mép và vùng có thể bùng cháy. Thực tế có thể chậm hơn do nhường đường. Xe xét lại khi lửa lan.</p>
<h2>Tính đường vòng của cả hai xe</h2>
<p>Nếu xe A còn khả năng lấy một món dự kiến sau kệ hiện tại, tính Dₐ bằng số bước vòng qua mặt kệ tốt nhất cộng nhịp nâng, trừ đường về thẳng. Với xe B đang chạy, Dᵦ là chi phí nhận thêm món so với về ngay, gồm cả xoay. Dₐ chỉ ước lượng theo quãng đường và nhịp nâng.</p>
<p>Cộng 0,52 × giới hạn(Dₐ − Dᵦ, −18, 18) vào điểm nhận của B. Quy tắc lợi ích ròng 5AB vẫn có quyền loại việc. Chỉ tính điểm khi hàng thực sự về cửa.</p>
<p class="fine">Dùng lại trọng số Double-DQN 5AC cho chỉ lấy và 5AC.4 cho lấy + fill. Đợt này chỉnh điều phối và xét đường, không huấn luyện thêm. {link("src/planners/rl_dqn/crossing_time.py", "Mã nguồn")} · {link("experiments/crossing_p5ac.py", "Cấu hình")}</p>""",
)

page(
    "Phụ lục 13 · 5AC.6",
    "Tách kiểm tra lỗi cũ và thử trên kho mới",
    f"""
<p class="lead">Mỗi bản gặp cùng bản đồ, tồn kho, dòng người và đám cháy cho từng cặp kịch bản và chế độ. Tất cả lượt của các bản đối chiếu đều được giữ lại, kể cả lượt có xe cháy.</p>
<h2>Hồi quy · 1.160 kho cũ × hai chế độ mỗi bản</h2>
{table6(seen6)}
<p>Đã dùng các ca này khi tìm lỗi và chọn cấu hình. Có trường hợp xe xuất chuyến thứ hai ở nhịp 12 khi lửa còn cách mép trên 5 ô. Xe tới kệ nhưng đường về bị cắt. Từ đó, trước khi xuất xe muộn, đội kiểm tra cả khoảng cách từ lửa tới mép kho.</p>
<h2>Độc lập · 200 kho mới × hai chế độ mỗi bản</h2>
{table6(totals6)}
<aside>Trong 400 lượt 5AC.6, xe đổi hướng tránh người {num(data6.reroutes.sum())} lần. Ghi nhận {num(data6.conflicts.sum() + data6.swaps.sum())} xung đột, kể cả ô trung gian khi tăng tốc. Pin thấp nhất còn {num(data6.minimum.min())}/200. Kết quả này chỉ áp dụng cho các lượt đã chạy.</aside>
<p>Có {num(data6.fulfilled.sum())} lượt giao thành công trong {num(data6.transfers.sum())} lần chuyển việc. Giá trị {num(data6.recovered.sum())} điểm đã tính trong cột giao. Chênh lệch tổng điểm so với 5AB là {num(change6.total)}, gồm giao, fill, phạt sự cố và chi phí mana.</p>
<p>{link("results/p5ac_crossing_events.csv", "Sổ chuyển việc")} · {link("results/p5ac_crossing_check.csv", "Hồi quy")} · {link("results/p5ac_crossing_test.csv", "Kết quả độc lập")}</p>""",
)


def gaps6(frame=fresh6, label="5AC.6"):
    for gap, part in frame.groupby("distance"):
        t = part.groupby("name")[fields].sum()
        r = t.loc[label]
        yield [
            int(gap),
            len(part) // 5,
            r.delivered - t.at["5O", "delivered"],
            r.fills - t.at["5S", "fills"],
            r.empty_returns - t.at["5AB", "empty_returns"],
            r.mana_used - t.at["5AB", "mana_used"],
            r.total - t.at["5AB", "total"],
        ]


def uncertainty6(stats=stats6):
    names = {
        "delivered": "Giao",
        "fills": "Fill",
        "empty_returns": "Rỗng",
        "mana_used": "Mana",
        "total": "Tổng",
    }
    for r in stats.itertuples():
        yield [
            names[r.metric] + " − " + r.reference,
            r.mean,
            r.lower,
            r.upper,
            r.higher,
            r.equal,
            r.lower_count,
        ]


page(
    "Phụ lục 14 · 5AC.6",
    "Kết quả ổn định đến đâu?",
    f"""
<p class="lead">Bảng đầu ghi chênh lệch tổng của 5AC.6 trên 200 kho mới. Số âm ở cột rỗng và mana là cải thiện. Giao, fill và tổng điểm càng cao càng tốt.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6()))}
<h2>Chênh lệch trung bình trên một kho, gộp hai chế độ</h2>
<p>Lấy mẫu lại 5.000 lần từ 200 kho, có hoàn lại. Mỗi lượt bốc chọn giữ cả hai chế độ và tất cả phiên bản cùng kho. Hai cận là phân vị 2,5% và 97,5% của chênh lệch trung bình. Ba cột cuối đếm số kho có giá trị cao hơn, bằng hoặc thấp hơn bản đối chiếu.</p>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6()))}
<aside>Khoảng chứa 0 nghĩa là dữ liệu còn phù hợp với cả khả năng không có chênh lệch trung bình. Các khoảng tính riêng cho từng chỉ tiêu. Không thể suy ra mọi kho đều có lợi từ một mức tăng tổng.</aside>
<p>Hướng tiếp theo là dự báo chi phí các chặng ghép sau khi fill, đối chiếu với đường về thẳng và kiểm tra trên kịch bản mới. Học liên kết là phương án mở rộng cho nhiều kho.</p>
<p><a href="{BASE}charts.html#kiem-tra-loi-ve">Lọc theo hai chế độ</a> · {link("results/p5ac_crossing_intervals.csv", "Khoảng tin cậy 95%")} · {link("experiments/publish_crossing_p5ac.py", "Cách tính")}</p>""",
)

pilot6 = ac("crossing_pilot")
before6 = pilot6[pilot6.policy.str.startswith("5AC.6-pilot")]
after6 = pilot6[pilot6.policy == "5AC.6 Double-DQN"]
assert len(before6) == len(after6) == 400
assert before6.burned.sum() == 2 and after6.burned.sum() == 0


def edge6():
    for title, data in [("Cũ", round6["known"]), ("Mới", fresh6)]:
        current = data[data.name == "5AC.6"]
        for edge in (True, False):
            seeds = current[current.exposed.eq(edge)].seed.unique()
            subset = data[data.seed.isin(seeds)]
            for mode, mixed in (("Lấy", False), ("Cả hai", True)):
                t = subset[subset.mixed == mixed].groupby("name")[fields].sum()
                row = t.loc["5AC.6"]
                yield [
                    title + " · " + ("sát" if edge else "xa"),
                    mode,
                    len(seeds),
                    row.delivered - t.at["5O", "delivered"],
                    row.fills - t.at["5S", "fills"] if mixed else "—",
                    row.empty_returns - t.at["5AB", "empty_returns"],
                    row.mana_used - t.at["5AB", "mana_used"],
                ]


page(
    "Phụ lục 15 · Phân tích sự cố",
    "Vì sao xe mắc kẹt khi lửa lan?",
    f"""
<p class="lead">Hai xe cháy trong đợt thử 750000–750199. Đợt này trở thành bộ kiểm tra lỗi sau khi xem hành trình. Đợt 760000–760199 phát hiện thêm ba lỗi ở trang 30. Đánh giá cuối dùng kho 770000–770199.</p>
<h2>Hai lỗi có nguyên nhân khác nhau</h2>
<p><a href="{BASE}cadence.html?version=incident&amp;seed=750183&amp;mode=pick&amp;tick=17">Kho 750183, chỉ lấy.</a> Xe đã lấy món trị giá 49 điểm. Trên đường nhận thêm việc, xe đi vào ô (6, 112) cạnh cụm kệ. Lửa bùng ở nhịp 19. Khi lửa còn cách hàng dễ cháy tối đa hai ô, xe đi nhận việc ở phía cửa nay ưu tiên lối song song bên ngoài vùng có thể bùng. Xe đã ở phía tây cụm kệ vẫn cần lối qua mép trên để về.</p>
<p><a href="{BASE}cadence.html?version=incident&amp;seed=750188&amp;mode=mixed&amp;tick=20">Kho 750188, lấy + fill.</a> Hai xe quay về qua cùng lối hẹp. Một xe phải nhường ở nhịp 22 rồi cháy ở nhịp 25. Ở nhánh xét đường dài, xe giảm mạnh điểm cho đơn sâu phía bên kia lửa nếu lối phía phải hẹp và một đồng đội cũng đang nhắm tới kệ cách đó tối đa ba ô.</p>
{table("Trên 400 lượt|Giao|Fill|Rỗng|Mana|Cháy|Cạn", [[title, *df[["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]].sum()] for title, df in [("Trước sửa", before6), ("Sau sửa", after6)]])}
<h2>Ảnh hưởng của vị trí hàng dễ cháy</h2>
<p>“Sát” là có kệ dễ cháy cách mép trên tối đa ba ô. “Xa” gồm các kho còn lại. Cột chế độ “Cả hai” là lấy + fill. Chênh lệch được tính trong từng nhóm kho.</p>
{table("Kho|Chế độ|Lượt|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", list(edge6()))}
<p class="fine">Các nhóm có số kho khác nhau. Bảng mô tả các ca đã quan sát, chưa tách được tác động riêng của từng quy tắc. {link("results/p5ac_crossing_pilot.csv", "Dữ liệu trước và sau sửa")}</p>""",
)

guards6 = ac("crossing_guards")
early_guards6 = guards6[guards6.policy.str.contains("intermediate")]
late_guards6 = guards6[guards6.policy == "5AC.6 Double-DQN"]
assert len(early_guards6) == len(late_guards6) == 400
assert early_guards6.burned.sum() == 3


def failures6():
    for seed in (760004, 760047, 760169):
        failed = early_guards6[(early_guards6.seed == seed) & (early_guards6.burned > 0)].iloc[0]
        fixed = late_guards6[
            (late_guards6.seed == seed) & (late_guards6.mixed == failed.mixed)
        ].iloc[0]
        yield [
            seed,
            "Lấy + fill" if failed.mixed else "Lấy",
            failed.delivered,
            fixed.delivered,
            fixed.fills - failed.fills,
            fixed.mana_used - failed.mana_used,
            fixed.burned,
        ]


page(
    "Phụ lục 16 · Thời gian thoát",
    "Lối đi còn mở được bao lâu?",
    f"""
<p class="lead">Sau khi sửa hai lỗi ở trang 29, phiên bản trung gian vẫn có ba xe cháy trên bộ 760000–760199. Bộ này được tách khỏi đánh giá độc lập sau cùng.</p>
<h2>Khoảng dự phòng cho hành lang trên</h2>
<p>Ở kho 760004 và 760047, xe về theo hàng y = 0 khi lửa chỉ còn cách một ô. Lúc nhận đơn, nếu kệ ở phía tây điểm phát lửa, cách cửa từ 11 bước và lửa cách mép trên tối đa 5 ô, xe kiểm tra một lần nữa. Quy tắc cũng áp dụng trong hành trình.</p>
<aside>Thời gian cần = T(số bước đi) + nhịp nâng còn lại + T(max(0, số bước về − khoảng cách lửa tới mép phải)). Cộng hai nhịp dự phòng. Nếu kết quả vượt 3,15 lần khoảng cách lửa tới mép trên thì từ chối hoặc thu xe.</aside>
<p>Ở kho 760169, sau khi nhặt hai món, xe dừng nâng món thứ ba rồi mắc kẹt. Vụ bùng ở nhịp 32 tạo ra một túi hẹp. Từ nhịp 15, nếu lửa còn cách hàng dễ cháy tối đa bốn ô, xe tránh phục vụ kệ có mặt nâng cách một điểm dễ cháy tối đa bốn ô.</p>
<h2>Đổi lại phải bỏ bao nhiêu hàng?</h2>
{table("Kho|Chế độ|Giao cũ|Giao mới|Δ fill|Δ mana|Cháy mới", list(failures6()))}
<p>Toàn bộ 400 lượt kiểm tra của đợt này, kể cả những ca ban đầu không có sự cố, cho kết quả sau.</p>
{table("Phiên bản|Giao|Fill|Rỗng|Mana|Cháy|Cạn", [[title, *df[["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]].sum()] for title, df in [("Trung gian", early_guards6), ("Sau sửa", late_guards6)]])}
<p class="fine">Các hệ số thời gian là ước lượng trong mô phỏng. Cần đánh giá lại nếu thay tốc độ cháy, mật độ người hoặc hình dạng lối đi. {link("results/p5ac_crossing_guards.csv", "Tải dữ liệu 800 lượt")}</p>""",
)


def modes7(frame=fresh7, labels=windows.ORDER):
    for mixed, mode in ((False, "Lấy"), (True, "Lấy + fill")):
        group = frame[frame.mixed == mixed].groupby("name")[fields].sum()
        for name, row in group.loc[labels].iterrows():
            points = row.delivered + 20 * row.fills
            yield [
                mode,
                name,
                row.delivered,
                row.fills,
                row.empty_returns,
                row.mana_used,
                row.mana_used * 100 / points,
                row.burned,
            ]


page(
    "Phụ lục 17 · 5AC.7",
    "Còn kịp lấy thêm một đơn không?",
    f"""
<p class="lead">Hết hàng giữa chuyến có thể khiến xe đi sâu hơn dự kiến. Một món còn gần xe nhưng ở phía bên kia đám cháy có thể kéo dài đường về qua hành lang hẹp.</p>
<h2>Từ quan sát đến hành động</h2>
<p><b>1. Xuất xe.</b> Giữ nguyên trọng số Double-DQN của đợt 6. Mạng gợi ý hạn mức đội xe và chấm phương án phân công. Khi chỉ lấy hàng, trừ 0,92 điểm mỗi mana tăng thêm lúc xuất phát. Khi có fill, mức trừ là 1,35. Điểm ưu tiên một chuyến fill là 55 khi xét đơn. Mỗi kiện đặt đúng ngăn vẫn chỉ được 20 điểm.</p>
<p><b>2. Tính thời gian.</b> Với d ô thông thoáng, T(d) = ⌈2d/3⌉ nhịp. Dự tính T(đi) + thời gian nâng + T(về). Trừ đoạn sau khi qua nút thắt để ước lượng lúc xe phải đi qua. Khi cửa hoặc mép kệ sắp bị chặn, hạn chế đi xa thêm. Kiểm tra lại theo lửa đang thấy mỗi nhịp.</p>
<p><b>3. Ghép và chuyển.</b> So sánh phần đi vòng của xe cho và xe nhận. Sau khi xuất phát, đánh giá chi phí tăng thêm với hệ số 0,72 khi chỉ lấy và 0,60 khi lấy + fill. Nếu đơn ở gần lửa hoặc tốn nhiều đường vòng, giảm điểm nhận. Giữ điều kiện lợi ích ròng dương khi đổi chủ.</p>
<p><b>4. Né người.</b> Nếu bước thẳng còn an toàn với vị trí hiện tại và ý định bước kế tiếp của người trong vùng cảm biến, xe có thể tiếp tục. Nếu bị chặn, bộ tìm đường cục bộ xét đường vòng hoặc chờ. Lúc tăng tốc vẫn kiểm tra cả ô trung gian.</p>
<aside>Kiểm tra lại {num(len(ac("window_check")))} lượt đã biết, gồm hai chế độ ở 1.360 kho có đủ đối chứng và 400 kho dùng để tìm sự cố. Dữ liệu này dùng để sửa thuật toán. Kiểm định riêng dùng kho 780000–780199.</aside>
<h2>Kiểm tra lại 1.360 kho đã biết, 2.720 lượt mỗi bản</h2>
{table6(seen7)}
<p>{link("src/planners/rl_dqn/window.py", "Quy tắc từng chặng")} · {link("experiments/window_p5ac.py", "Thử nghiệm")} · <a href="{BASE}cadence.html?version=7">Xem hai đội chạy cùng nhịp</a></p>""",
)
page(
    "Phụ lục 18 · 5AC.7",
    "Đơn giao, kiện fill và chi phí thực tế",
    f"""
<p class="lead">200 kho mới, mỗi kho có hai chế độ, năm phiên bản cùng gặp một chuỗi lửa và người đi bộ. Tổng cộng 2.000 lượt mô phỏng độc lập với bước chọn quy tắc.</p>
{table6(totals7)}
<h2>Mỗi chế độ có 200 lượt cho từng bản</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|M/100|Cháy", list(modes7()))}
<p>M/100 là số mana tiêu hao trên 100 điểm hàng, với điểm hàng = điểm giao + 20 × fill. Chi phí tính cả chờ, xoay, tăng tốc và chuyến rỗng. Đối chiếu thêm tổng mana để biết đội dùng bao nhiêu năng lượng.</p>
<aside>5AC.7 hoàn thành {num(data7.fulfilled.sum())}/{num(data7.transfers.sum())} lần chuyển, đóng góp {num(data7.recovered.sum())} điểm đã tính trong tổng giao. Xe đổi hướng tránh người {num(data7.reroutes.sum())} lần, ghi nhận {num(data7.conflicts.sum() + data7.swaps.sum())} xung đột. Pin thấp nhất còn {num(data7.minimum.min())}/200.</aside>
<p>{link("results/p5ac_window_test.csv", "Dữ liệu từng lượt")} · {link("results/p5ac_window_events.csv", "Chuyển việc")} · <a href="{BASE}charts.html#kiem-tra-thoi-gian">Lọc theo khoảng cách</a></p>""",
)
page(
    "Phụ lục 19 · 5AC.7",
    "Độ ổn định theo khoảng cách tới cửa",
    f"""
<p>Chênh lệch tổng của 5AC.7 ở 200 kho mới. Rỗng và mana thấp hơn là tốt hơn. Mỗi dòng gộp cả hai chế độ của cùng nhóm kho.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(fresh7, "5AC.7")))}
<h2>Mức thay đổi trung bình mỗi kho và khoảng 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats7)))}
<p>Lấy mẫu lại 5.000 lần theo kho như trang 28. 5AC.7 giảm cả mana lẫn chuyến rỗng so với 5AB. Giao còn thấp hơn 5O. Khoảng chênh lệch fill với 5S chứa 0, chưa thể kết luận bên nào tốt hơn. Ba cột cuối đếm số kho theo chiều thay đổi.</p>
<p class="fine">Chỉ kết luận trên các ca đã đo. Để kiểm tra khả năng áp dụng sang kho khác, cần thay hình học lối ra, tốc độ cháy và mật độ người. Sau đó có thể thử học liên kết giữa các kho như hướng mở rộng ở phần trước.</p>
<p>{link("results/p5ac_window_check.csv", "Kiểm tra lại")} · {link("results/p5ac_window_intervals.csv", "Khoảng tin cậy")} · {link("experiments/publish_window_p5ac.py", "Mã tổng hợp")}</p>""",
)

history8 = ac("lane_training")
validation8 = ac("lane_validation")
control8 = lanes.controls(fresh8)
check8 = ac("lane_check")
fixed8 = int((data8.mixed & ~data8.exposed.astype(bool)).sum())


def validation_stats():
    ranks = lanes.trial.training.ranking(validation8)
    for step, block in validation8.groupby("episode"):
        yield [
            step,
            len(block),
            block.delivered.sum(),
            block.fills.sum(),
            block.empty_returns.sum(),
            block.mana_used.sum(),
            block.burned.sum() + block.zero.sum(),
            ranks.loc[step, "score"],
        ]


page(
    "Phụ lục 20 · 5AC.8",
    "Học cách định giá một chuyến đi",
    f"""
<p class="lead">Một đơn gần cửa có thể đáng lấy ngay nếu giá trị đủ bù chuyến đi. Với đơn xa, xe phải tính xem khi nâng xong, lối về có còn đủ thời gian để đi qua hay không.</p>
<h2>Ba mạng cùng cập nhật</h2>
<p>Từ trọng số 5AC.4, mạng phân công tăng từ 196 lên 208 đầu vào, giữ 64 nút ẩn. Mười hai đặc trưng mới mô tả lợi ích sau chi phí, mật độ giá trị, đường đi tiết kiệm được, khoảng cách tới cụm kệ và lửa, chuyến đơn ngắn, hai lối hẹp, vị trí phục vụ, thời gian và đơn đã được xe khác dự kiến lấy. Trọng số nối từ 12 đầu vào này khởi tạo bằng 0 để bảo toàn dự đoán cũ.</p>
<p>384 ca huấn luyện từ 802000 đến 802383 tạo {num(history8.assignment.sum())} mẫu phân công, {num(history8.capacity.sum())} mẫu điều tiết số xe và {num(history8.charge.sum())} mẫu quyết định sạc. Double-DQN dùng mạng trực tuyến chọn việc tiếp, mạng đích định giá việc đó, đồng bộ mỗi 80 lần cập nhật. Hệ số chiết khấu 0,97. Mỗi lô có 48 mẫu.</p>
<aside>Giá trị trạng thái của một xe khi học = 36 × điểm giao + 72 × số kiện fill + 50 × số kiện ghép thêm − 24 × mana − 450 × chuyến rỗng − 15.000 khi mất xe. Dùng thay đổi giá trị của xe và cả đội làm tín hiệu học. Điểm tổng công bố vẫn theo công thức ở phần luật.</aside>
<h2>Chọn trọng số trên 48 kho xác thực riêng</h2>
{table("Mốc|Lượt|Giao|Fill|Rỗng|Mana|Mất xe|Điểm chọn", list(validation_stats()))}
<p>Ba mốc chạy cùng 48 kho 803000–803047, mỗi kho hai chế độ. Ưu tiên ít sự cố và không thiếu dự phòng pin, sau đó tối đa hóa trung bình giao + 40 × fill − 0,3 × mana − 0,3 × lượt sát người − 30 × chuyến rỗng. Chọn mốc {num(lanes.trial.training.ranking(validation8).index[0])}.</p>
<p class="fine">Tính cả 400 kho kiểm tra lỗi riêng, 5AC.8 chạy lại {num(len(check8))} lượt, ghi nhận {num(check8.burned.sum() + check8.zero.sum())} xe cháy hoặc cạn. Đây là số liệu mô phỏng. Tốc độ lan, hình học lối và mật độ người khác có thể làm thay đổi kết quả.</p>
<p>{link("experiments/train_lane_p5ac.py", "Huấn luyện")} · {link("results/p5ac_lane_training.csv", "Nhật ký")} · {link("results/p5ac_lane_validation.csv", "Xác thực")}</p>""",
)

page(
    "Phụ lục 21 · 5AC.8",
    "Kết quả trên 200 kho mới",
    f"""
<p>Kho 790000–790199, hai chế độ mỗi kho. Có 2.000 lượt cho năm phiên bản và 400 lượt bổ sung giữ nguyên trọng số ban đầu. Cùng kịch bản, mỗi bản tự chọn hành động.</p>
{table6(totals8)}
<h2>Chi phí và kết quả theo chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|M/100|Cháy", list(modes7(fresh8, lanes.ORDER)))}
<p>M/100 là lượng mana để tạo 100 điểm hàng, gồm cả 20 điểm mỗi kiện fill. Trong {fixed8} lượt lấy + fill có toàn bộ kệ dễ cháy cách mép trên hơn ba ô, cả bản mới và bản đối chứng dùng bộ điều phối 5AC.7. Các lượt còn lại dùng quy tắc 5AC.8.</p>
<aside>Xe nhận hoàn thành {num(data8.fulfilled.sum())}/{num(data8.transfers.sum())} lượt chuyển việc, đóng góp {num(data8.recovered.sum())} điểm đã ghi trong tổng giao. Xe đổi hướng tránh người {num(data8.reroutes.sum())} lần. Có {num(data8.conflicts.sum() + data8.swaps.sum())} xung đột. Pin thấp nhất còn {num(data8.minimum.min())}/200.</aside>
<p><a href="{BASE}cadence.html?version=8">Xem 5AB và 5AC.8 cùng nhịp</a> · <a href="{BASE}charts.html#kiem-tra-hanh-lang">Lọc theo khoảng cách</a> · {link("results/p5ac_lane_events.csv", "Sổ chuyển việc")}</p>""",
)

page(
    "Phụ lục 22 · 5AC.8",
    "Hiệu quả riêng của lần học thêm",
    f"""
<p>Hai bản dưới đây có cùng giới hạn nhận việc, cùng bộ lọc chuyển đơn và cùng cách xét lối thoát. Khi xe vừa fill, bộ lọc hạn chế đi sâu thêm nếu cụm kệ phía trên có thể chặn cửa. Xe đang chở hàng về qua lối hẹp tránh quay lại nhận việc xa.</p>
{table6(pd.DataFrame([control8[fields].sum(), new8], index=["Trước học", "Sau học"]))}
<h2>Chênh lệch trung bình mỗi kho và khoảng 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", [[r[0].replace("5AC.8 frozen", "trước học"), *r[1:]] for r in uncertainty6(stats8)])}
<p>Lấy mẫu lại 5.000 lần theo kho. Ba cột cuối đếm số kho có chỉ tiêu cao hơn, bằng hoặc thấp hơn đối chứng. Giá trị âm ở rỗng và mana là cải thiện. Khoảng chứa 0 chưa cho thấy chiều thay đổi rõ rệt.</p>
<h2>Hồi quy trên 1.560 kho đã biết</h2>
{table6(seen8)}

<p>{link("results/p5ac_lane_frozen.csv", "Trước học")} · {link("results/p5ac_lane_intervals.csv", "Khoảng tin cậy")} · {link("results/p5ac_lane_check.csv", "Hồi quy")} · {link("src/planners/rl_dqn/lane_value.py", "Mã điều phối")}</p>""",
)


def miss8():
    shifts = fresh8[~fresh8.mixed].pivot(index="seed", columns="name", values="delivered")
    launches = data8[~data8.mixed].set_index("seed").departures
    for count, part in shifts.groupby(launches):
        yield [
            int(count),
            len(part),
            part["5O"].sum(),
            part["5AC.8"].sum(),
            part["5AC.8"].sum() - part["5O"].sum(),
        ]


page(
    "Phụ lục 23 · 5AC.8",
    "Vì sao tổng điểm cao nhưng giao ít hơn 5O?",
    f"""
<p class="lead">5AC.8 đạt 21.525,8 điểm, cao nhất trong năm bản. Mỗi xe cháy bị trừ 100 điểm. 5O giao hơn 5.047 điểm và fill hơn 23 kiện nhưng mất 44 xe, dùng nhiều hơn 16.527,5 mana. Điểm tổng cao chưa đáp ứng mục tiêu vượt giá trị giao của 5O.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(fresh8, "5AC.8")))}
<h2>Chỉ lấy hàng, phân nhóm theo số chuyến 5AC.8 xuất phát</h2>
{table("Chuyến|Số kho|Giao 5O|Giao 5AC.8|Chênh lệch", list(miss8()))}
<p>Khi chỉ lấy, khoảng cách với 5O là 2.838 điểm. Đội có 44 chuyến rỗng so với 29 của 5AB. Khi lấy + fill, đội còn thiếu 2.209 điểm so với 5O nhưng giảm 24 chuyến rỗng so với 5AB. Không thể kết luận cứ xuất thêm xe sẽ giao nhiều hàng hơn vì các nhóm kho có rủi ro khác nhau.</p>
<aside>So với trước khi học, giao tăng 276 điểm ở cùng luật triển khai, với 11 kho tăng, 188 kho bằng và 1 kho giảm. Fill giữ nguyên ở cả 200 kho. Mức hơn 5S chín kiện không thể quy cho lần học thêm. Khoảng 95% cho chênh lệch fill so với 5S, mana và chuyến rỗng so với 5AB đều chứa 0.</aside>
<p class="fine">Ưu tiên tiếp theo là dự báo khả năng giao trọn chuyến và chi phí quay đầu trước khi nhận đơn. Cần đo lại trên kho độc lập và theo dõi riêng số xe bị lửa cô lập.</p>
<p>{link("results/p5ac_lane_test.csv", "Từng lượt độc lập")} · {link("results/p5ac_lane_summary.csv", "Tổng hợp theo khoảng cách")}</p>""",
)


page(
    "Phụ lục 24 · 5AC.9",
    "Qua lối hẹp trước khi kệ bùng cháy",
    f"""
<p class="lead">Một đơn hàng phía sau đám cháy có thể ở gần xe nhưng lại cách xa cửa. 5AC.9 kiểm tra lúc xe phải đi qua từng lối hẹp trên đường về.</p>
<h2>Định giá hành trình</h2>
<p>Đội dùng lại các mạng Double-DQN đã học. Nếu mọi kệ dễ cháy đều cách mép trên hơn 4 ô và cách điểm cháy ban đầu hơn 5 ô, đội xét thêm các đường biên. Những kho còn lại dùng các nhánh điều phối của 5AC.8. Mọi nhánh đều có bước kiểm tra mới trước khi nhận việc hoặc khi về cửa.</p>
<p>Ở nhánh đường biên, xe ước tính T(d) = ⌈2d/3⌉ khi đường thoáng. Thời điểm qua lối hẹp bằng thời gian đi, nâng hàng và trở về, trừ phần đường còn lại sau lối hẹp. Trước khi xuất xe ở ca hỗn hợp, xe cộng thêm hai nhịp dự phòng khi xét lối hẹp. Các ngưỡng lấy từ thử nghiệm, nên dự báo vẫn có thể sai khi lửa lan nhanh.</p>
<p>Điểm phân công dùng giá trị hành trình, điểm Q và chi phí tăng thêm. Một đơn fill được cộng 25% giá trị các kiện dự kiến lấy tiếp ở nhánh đường biên. Chi phí chuyến đơn tăng khi vượt 26 mana cho fill hoặc 23 mana cho chỉ lấy. Quy tắc chuyển giao vẫn yêu cầu lợi ích ròng dương.</p>
<h2>Kho 810136 · Lấy + fill</h2>
<p>R1 fill ở nhịp 13 và lấy kiện 8 điểm ở nhịp 20. Tại nhịp 23, xe ở hàng 9, cột 114. Trước sửa, xe đi lên và tới hàng 6 khi kệ bùng. Xe cháy ở nhịp 26. Sau sửa, xe rẽ phải sớm để cách vùng bùng thêm một ô rồi giao hàng ở nhịp 33.</p>
<aside>Khi có thể tiến gần cửa và giữ khoảng cách với người cùng xe khác, xe ưu tiên cột ngoài vùng bùng. Phạm vi lửa vẫn là Manhattan 1 → 2. Mỗi nhịp đi hai ô vẫn tiêu hao 2 mana, cộng riêng chi phí xoay.</aside>
<p><a href="{BASE}cadence.html?version=buffer&amp;mode=mixed&amp;tick=23">Xem hai đường về từ nhịp 23</a> · {link("src/planners/rl_dqn/boundary.py", "Mã điều phối")}</p>""",
)
page(
    "Phụ lục 25 · 5AC.9",
    "Ba đợt thử, ba lần phát hiện rủi ro",
    f"""
<p class="lead">Bảng đầu giữ nguyên kết quả lần đầu gặp từng nhóm kho. Sau mỗi đợt, nhóm đã xem trở thành dữ liệu để sửa và kiểm tra lại.</p>
{table("Kho đầu|Lượt|Giao|Fill|Rỗng|Mana|Cháy|Cạn", [[start, len(q), *[q[k].sum() for k in ("delivered", "fills", "empty_returns", "mana_used", "burned", "zero")]] for start, q in archives9])}
<p><b>810000–810199.</b> Một xe cháy sát cụm kệ ở kho 810136. Bổ sung cách rẽ ra phía ngoài trước khi đi dọc biên phải.</p>
<p><b>820000–820399.</b> Năm xe cháy sau khi fill. Hai lối thoát có thể cùng bị chặn. Xe kiểm tra khoảng thời gian cần thiết trước khi rời cửa. Điểm ưu tiên fill trong quyết định xuất xe tăng thêm 3. Một kiện đặt đúng kệ vẫn chỉ được tính 20 điểm.</p>
<p><b>830000–830199.</b> Xe nhận đơn thay thế sau khi hết hàng ở kho 830006, đi qua cụm kệ sát biên phải ở 830112 và đi sâu sau cả hai lối hẹp ở 830132. Bản sửa giới hạn ba kiểu nhận việc này theo thông tin tại chỗ.</p>
<h2>200 kho cuối trước khi xem kết quả</h2>
{table6(first9)}
<aside>Đợt này ghi nhận ba xe cháy và thiếu 4.077 điểm giao so với 5O. Mức tăng 403 điểm giao so với 5AC.8 chưa đủ để kết luận ưu thế trên kho mới.</aside>
<p>{link("results/p5ac_boundary_pilot.csv", "810000")} · {link("results/p5ac_boundary_blind.csv", "820000")} · {link("results/p5ac_boundary_external.csv", "830000")}</p>""",
)
page(
    "Phụ lục 26 · 5AC.9",
    "Kết quả khi chạy lại sau sửa",
    f"""
<p class="lead">Các bản chạy trên cùng kho, tồn kho, năm người đi lại và diễn biến lửa. Mỗi kho có hai chế độ. Chỉ cộng mỗi kho một lần cho từng chế độ và từng bản.</p>
<h2>200 kho cuối · 400 lượt mỗi bản</h2>
{table6(last9)}
<p>So với lượt đầu của 5AC.9 trên nhóm này, xe giảm 25 điểm giao, 3 kiện fill, 3 chuyến rỗng và 483,5 mana. Số xe cháy giảm từ 3 xuống 0. Đội còn thiếu 11 kiện fill so với 5S và 4.102 điểm giao so với 5O.</p>
<h2>Toàn bộ 2.560 kho đủ đối chứng · 5.120 lượt mỗi bản</h2>
{table6(totals9)}
<p>5AC.9 có {num(data9.reroutes.sum())} lần đổi hướng tránh người. Xe nhận giao được {num(data9.fulfilled.sum())}/{num(data9.transfers.sum())} lượt chuyển, đóng góp {num(data9.recovered.sum())} điểm đã tính trong tổng giao. Pin thấp nhất còn {num(data9.minimum.min())}/200.</p>
<aside>400 kho dùng riêng để tìm lỗi đưa tổng số lượt kiểm tra 5AC.9 sau sửa lên 5.920. Không cộng các kho này vào bảng đối chứng. Số sự cố bằng 0 trên tập đã chạy lại chưa chứng minh an toàn với mọi đám cháy.</aside>
<p><a href="{BASE}charts.html#kiem-tra-bien">Đổi bộ kho, chế độ và khoảng cách</a> · {link("results/p5ac_boundary_retest.csv", "Từng lượt sau sửa")}</p>""",
)
page(
    "Phụ lục 27 · 5AC.9",
    "Khoảng cách tới từng mục tiêu",
    f"""
<p class="lead">Chênh lệch trên 2.560 kho sau sửa. Giao và fill càng cao càng tốt. Chuyến rỗng và mana càng thấp càng tốt.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(all9, "5AC.9")))}
<h2>Khoảng 95% cho lần đầu trên 200 kho cuối</h2>
<p>Lấy mẫu lại 5.000 lần theo kho, giữ cả hai chế độ cùng nhau. Ba cột cuối đếm kho có giá trị cao hơn, bằng hoặc thấp hơn đối chứng. Bảng này dùng dữ liệu trước sửa.</p>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats9)))}
<aside>Riêng nhóm lửa cách cửa 17–18 ô thiếu 22.050 điểm giao so với 5O, chiếm 54% mức thiếu chung. Fill kém 5S 102 kiện ở nhóm này dù toàn bộ tập hơn 17 kiện. Cần kiểm tra các chuỗi đơn bị bỏ qua khi lửa còn xa cửa.</aside>
<p>{link("results/p5ac_boundary_intervals.csv", "Khoảng tin cậy")} · {link("results/p5ac_boundary_summary.csv", "Từng bộ kho")} · {link("experiments/boundary_p5ac.py", "Tái lập")}</p>""",
)


page(
    "Phụ lục 28 · 5AC.10",
    "Có đủ thời gian cho một điểm lấy nữa?",
    f"""
<p class="lead">Sau khi rời kệ, xe còn phải qua hàng hoặc cột của đám cháy. Lúc chọn thêm đơn, xe tính cả thời gian di chuyển, nâng hàng và đi qua từng ô đường về.</p>
<h2>Kiểm tra một đường về hoàn chỉnh</h2>
<p>Đi d ô trên đường trống cần ít nhất ⌈2d/3⌉ nhịp theo chu kỳ 1 rồi 2 ô. Cộng riêng thời gian nâng. Khi quy tắc cũ từ chối một điểm, xe có thể xét thêm hai đường ngắn nhất có thứ tự rẽ khác nhau. Từng đường phải đạt yêu cầu trên toàn tuyến.</p>
<p>Với t là số nhịp dự kiến từ hiện tại tới ô đang xét và D là khoảng cách tới mặt lửa, yêu cầu D ≥ 3 và kD ≥ t + 2. Hệ số k bằng 5,2 khi nhận đơn, tăng thêm 1,7 nếu đang thực hiện. Đây là ước lượng thực nghiệm. Khi cụm dễ cháy cách lửa tối đa 10 ô, xe còn kiểm tra thời gian trước khi lửa lan tới cụm và từ vùng bùng ra lối về.</p>
<h2>Nếu lối ngắn bị đe dọa</h2>
<p>Xe tìm đường theo chi phí di chuyển, thay đổi hướng và rủi ro tăng dần theo giờ tới ô. Điểm tìm đường cộng 0,4 cho mỗi góc vuông. Đồng hồ năng lượng vẫn trừ 0,5 mana cho mỗi góc vuông thực hiện. Xe kiểm tra cả vị trí người hiện tại và bước kế tiếp. Bộ đặt chỗ loại xung đột giữa ba xe ở cả bước tăng tốc.</p>
<aside>Ví dụ ở kho 851025, xe fill tại nhịp 10 nhưng đến nhịp 47 mới lấy được kiện tiếp theo. Đường về bị cắt. Với điểm cách cửa ít nhất 16 bước, bộ lọc sau huấn luyện loại phương án dự kiến về sau nhịp 53 và kiểm tra lại khi xe bị chậm.</aside>
<p>{link("src/planners/rl_dqn/escape.py", "Thuật toán và điều kiện chi tiết")} · {link("experiments/escape_p5ac.py", "Quyết định xuất xe")}</p>""",
)

page(
    "Phụ lục 29 · 5AC.10",
    "Học cách định giá việc chuyển đơn",
    f"""
<p class="lead">Ba mạng Double-DQN lần lượt giới hạn số xe, chấm điểm phân công và điều khiển sạc. Khởi tạo từ 5AC.8. Mạng phân công giữ 208 đầu vào cũ, thêm 12 đầu vào với trọng số ban đầu bằng 0.</p>
<h2>Đặc trưng mới và tín hiệu học</h2>
<p>Nhóm năng lượng đo chi phí về ngay và phần tăng thêm nếu ghé kệ. Nhóm an toàn đo biên thời gian, khoảng cách tới cụm hàng, mức phơi nhiễm và thời gian qua hai trục. Năm biến còn lại mô tả giá trị phần sau, chuyến đơn, cam kết cũ và việc đi xa thêm khi muộn.</p>
<p>Giá trị trạng thái xe là 36 × giao + 87 × điểm fill + 96 × kiện ghép thêm − 34 × mana − 525 × chuyến rỗng − 16.000 × chỉ báo mất xe. Học từ thay đổi kết quả cá nhân và cả đội. Khi vận hành, Q đóng góp với hệ số 0,20 cùng điểm ghép đơn. Đơn chuyển phải có lợi ích ròng dương, còn hàng đã lấy luôn thuộc xe đang chở.</p>
<h2>384 tập huấn luyện · 850000–850383</h2>
{table("Mốc|Lượt|Giao|Fill|Rỗng|Mana|Cháy|Cạn", [[step, len(g), *g[["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]].sum()] for step, g in valid10.groupby("episode")])}
<p>Bảng dùng lại 48 kho kiểm định 851000–851047 tại mỗi mốc. Cả ba mốc gặp sự cố ở cùng một kho. Mốc 384 có điểm chọn cao nhất sau khi xét số xe mất và biên pin. Tập kiểm định dùng để sửa quy tắc và chọn mô hình.</p>
<aside>Kết quả vận hành phản ánh đồng thời trọng số mới, cách chia nhóm và điều kiện an toàn. Chưa thể tách mức đóng góp của riêng mạng mới.</aside>
<p>{link("results/p5ac_escape_training.csv", "Lịch sử huấn luyện")} · {link("results/p5ac_escape_validation.csv", "Các lần kiểm định")}</p>""",
)

page(
    "Phụ lục 30 · 5AC.10",
    "Chọn bộ điều phối ngay khi mở kho",
    f"""
<p class="lead">Ở nhánh chỉ lấy, dùng 5AC.9 khi lửa cách mép phải tối đa 6 ô hoặc cụm dễ cháy đe dọa góc cửa. Góc này có kệ dễ cháy ở hàng y ≤ 4 và cách mép phải tối đa 8 ô.</p>
<h2>Đếm đơn fill cách cửa tối đa 13 ô</h2>
<p>Nếu góc cửa bị đe dọa, nhánh mới cần ít nhất hai đơn gần. Nếu góc cửa thoáng, thử nhánh mới khi có một hoặc hai đơn gần. Với ba đơn gần, chính sách cũ đã có thể phân việc cho đủ ba xe. Khi y của điểm cháy ≤ 6 và cách kệ dễ cháy tối đa 5 ô, giữ 5AC.9 cho chế độ fill.</p>
<p>Bộ chọn chỉ đọc trạng thái ban đầu. Trong 5.120 lượt, {num(data10.fallback.sum())} lượt dùng lại 5AC.9. Các ngưỡng này được chọn bằng dữ liệu hồi quy. Cả hai nhánh đều chịu cùng phí xoay, quy tắc sạc và giới hạn sức chứa.</p>
<h2>2.560 kho đã biết · hai chế độ</h2>
{table6(total10)}
<p>Trước sửa có 8 xe cháy trong tập đối chiếu và 2 xe cháy ở 400 kho kiểm tra riêng. Sau sửa, pin thấp nhất trên tập đối chiếu còn {num(data10.minimum.min())} mana. Xe đổi hướng tránh người {num(data10.reroutes.sum())} lần. Có {num(data10.fulfilled.sum())}/{num(data10.transfers.sum())} lượt chuyển thành công, đóng góp {num(data10.recovered.sum())} điểm đã nằm trong tổng giao.</p>
<aside>So với 5AC.9, thay đổi {num(new10.delivered - total10.at["5AC.9", "delivered"])} điểm giao, {num(new10.fills - total10.at["5AC.9", "fills"])} kiện fill và {num(new10.mana_used - total10.at["5AC.9", "mana_used"])} mana. Điểm tổng đã trừ năng lượng.</aside>
<p>{link("results/p5ac_escape_retest.csv", "Kết quả từng lượt")} · {link("results/p5ac_escape_retest_events.csv", "Đơn chuyển giữa các xe")}</p>""",
)

page(
    "Phụ lục 31 · 5AC.10",
    "Hiệu quả theo khoảng cách và chế độ",
    f"""
<p class="lead">Trên các kho đã biết, so sánh theo cùng điểm cháy ban đầu. Hai cột giao và fill cần dương. Chuyến rỗng và mana cần âm.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(all10, "5AC.10")))}
<h2>Chỉ lấy · 2.560 lượt mỗi bản</h2>
{table6(totals10(all10[~all10.mixed]))}
<h2>Lấy và fill · 2.560 lượt mỗi bản</h2>
{table6(totals10(all10[all10.mixed]))}
<aside>So với 5O, chế độ chỉ lấy còn thiếu 24.765 điểm và chế độ lấy kèm fill còn thiếu 7.789 điểm. Chế độ chỉ lấy chiếm 76% tổng mức thiếu.</aside>
<p><a href="{BASE}charts.html#kiem-tra-thoat">Lọc biểu đồ theo độ xa và loại đơn</a> · {link("results/p5ac_escape_summary.csv", "Bảng số liệu")}</p>""",
)

page(
    "Phụ lục 32 · 5AC.10",
    "Hai xe mắc kẹt trên bộ kho mới",
    f"""
<p class="lead">Mỗi kho từ 840000 đến 840199 chạy hai chế độ, cùng lửa, năm người và danh sách hàng cho cả năm phiên bản. Tách hẳn nhóm này khỏi 2.560 kho trước.</p>
<h2>Lần đầu · 400 lượt mỗi bản</h2>
{table6(totals10(round10["fresh"]))}
<p>Ở kho 840116, xe xuất lần nữa sau khi fill. Xe đến kệ trước khi lửa chặn lối trên, nhưng quay về quá muộn. Ở kho 840150, kệ sát cửa bùng ở nhịp 18 và cắt lối thoát. Từ đó bộ chọn giữ nhánh cũ khi cả lối trên và cụm hàng cùng gần lửa.</p>
<h2>Chạy lại cùng 200 kho sau sửa</h2>
{table6(external10)}
<p>Xe đã đổi hướng tránh người {num(test10.reroutes.sum())} lần và giao được {num(test10.fulfilled.sum())}/{num(test10.transfers.sum())} lượt chuyển. Thấp nhất còn {num(test10.minimum.min())} mana. So với 5AB, tổng mana chênh {num(external10.at["5AC.10", "mana_used"] - external10.at["5AB", "mana_used"])}. Chi phí cho 100 điểm hàng là {num(100 * external10.at["5AC.10", "mana_used"] / (external10.at["5AC.10", "delivered"] + 20 * external10.at["5AC.10", "fills"]))} mana.</p>
<aside>Chỉ lần đầu là độc lập. Kết quả sau sửa kiểm tra lại trên những kho đã biết và không bảo đảm an toàn cho mọi đám cháy.</aside>
<p><a href="{BASE}cadence.html?version=10&seed=840116&mode=mixed&tick=12">Xem lại kho 840116 sau sửa</a> · {link("results/p5ac_escape_external.csv", "Dữ liệu trước sửa")}</p>""",
)

page(
    "Phụ lục 33 · 5AC.10",
    "Độ chắc chắn của kết quả",
    f"""
<p class="lead">Lấy mẫu lại 5.000 lần từ 200 kho mới ở lần chạy đầu. Mỗi lần giữ chung hai chế độ và tất cả phiên bản trong cùng một kho. Bảng ghi chênh lệch trung bình mỗi kho, khoảng 95% và số kho cao hơn, bằng hoặc thấp hơn mốc.</p>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(unseen10)))}
<h2>Đọc các chênh lệch</h2>
<p>Thêm một đơn ghép có thể làm tăng cả điểm giao lẫn mana. Phải đọc riêng lượng mana toàn đội, số lượt về rỗng và giá trị giao. Hai xe mất ở lần đầu cũng được tính trong các chênh lệch này.</p>
<h2>Tổng sau sửa · chỉ tính từng kho một lần</h2>
{table6(total10 + external10)}
<p>2.760 kho có đủ đối chứng tương ứng 5.520 lượt mỗi phiên bản. 400 kho chỉ kiểm tra an toàn nâng tổng số lượt 5AC.10 sau sửa lên 6.320. Không cộng lại các lượt trước sửa, kiểm định hay huấn luyện.</p>
<aside>Ưu tiên tiếp theo là tìm thêm đơn giá trị cao trên đường về ở chế độ chỉ lấy. Khi thử học liên kết, giữ nguyên bộ kiểm tra va chạm và pin trên từng xe, đối chiếu cả chi phí truyền và tổng mana theo cách đo ở trên.</aside>
<p>{link("results/p5ac_escape_intervals.csv", "Khoảng 95%")} · {link("experiments/publish_escape_p5ac.py", "Mã kiểm tra và tổng hợp")}</p>""",
)

page(
    "Phụ lục 34 · 5AC.11",
    "Ước lượng thời gian còn lại trên từng lối về",
    f"""
<p class="lead">Đến được kệ mới hoàn thành nửa chuyến. Một lối ngắn có thể bị lửa chặn trong lúc xe nâng hàng. Xe cần biết mình còn bao nhiêu nhịp để rời kệ và qua các nút thắt.</p>
<h2>1 · Ước lượng hạn đi qua từng ô</h2>
<p>D(q) là khoảng cách từ ô q tới đám cháy gần nhất tại nhịp hiện tại. Ước lượng ban đầu là 5,85 × D(q). Khi cụm dễ cháy cách lửa r ≤ 10, lấy giá trị nhỏ hơn giữa ước lượng này và 3,5 × max(0, r − 1) + 4,7 × max(0, d − 2), trong đó d là khoảng cách từ q đến kệ dễ cháy gần nhất.</p>
<p>Xe siết hạn ở hai mép kho và loại ô cách lửa dưới ba bước khỏi phương án bổ sung. Những hệ số thời gian này là ước lượng thực nghiệm. Bán kính kích hoạt một ô và bùng cháy hai ô là luật mô phỏng.</p>
<h2>2 · Tìm đường có nhiều thời gian dự phòng</h2>
<p>Gọi H là số bước về cửa theo BFS. Từ q, chỉ xét các ô kề z có H(z) = H(q) − 1. Đặt L(cửa) rất lớn vì cửa được bảo vệ. Tính ngược từ cửa và ghi nhớ kết quả cho nhịp hiện tại.</p>
<aside>L(q) = min(hạn đi qua q, max L(z) − 0,74).<br>Nếu hai nhánh còn 3 và 9 nhịp, hạn tại q là 7, xe còn min(7, 9 − 0,74) = 7 nhịp. Nếu đi tới kệ và nâng mất 6 nhịp thì dư 1, dưới mức 2 để mở thêm đơn.</aside>
<h2>3 · Đấu giá và kiểm tra lại</h2>
<p>Giữ ba mạng Double-DQN của 5AC.10. Khi chỉ lấy, bộ điều phối cộng 5 điểm ưu tiên cho mỗi đơn ghép, trừ chi phí đi vòng trên 16 mana và giảm ưu tiên chuyến đơn xa. Mỗi lần chuyển việc vẫn phải có lợi ích ròng dương. Điểm ưu tiên không làm tăng giá trị giao.</p>
<p>Chế độ lấy + fill giữ nguyên. Khi lối mới không đủ biên, xe vẫn có thể dùng đường đã qua bộ lọc cũ. Trên đường về, xe cân nhắc chi phí xoay, người và khoảng cách đến lửa. {link("src/planners/rl_dqn/slack.py", "Mã tìm lối")}</p>""",
)
page(
    "Phụ lục 35 · 5AC.11",
    "Chi phí và lợi ích trên 2.760 kho đã biết",
    f"""
<p>Đối chiếu cùng 5.520 lượt ở trang 47, gồm một lượt chỉ lấy và một lượt lấy + fill mỗi kho. Mọi phiên bản dùng chung nguồn lửa, cụm dễ cháy và lịch đi bộ theo từng kho.</p>
{table6(totals11)}
<h2>Ảnh hưởng riêng của chính sách mới</h2>
<p>So với 5AC.10, đội tăng {num(delta11.delivered)} điểm giao, giảm {num(-delta11.empty_returns)} chuyến tay không và giảm {num(-delta11.mana_used)} mana. Các thay đổi đều đến từ chế độ chỉ lấy. Giữ nguyên số kiện fill giúp tách tác động của cách xét đường về.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(round11["all"], "5AC.11")))}
<p>Số âm ở cột rỗng và mana cho biết chi phí giảm. Số âm ở cột giao hay fill cho biết sản lượng còn thấp hơn mốc. Tổng điểm có phạt sự cố nên thứ tự có thể khác thứ tự theo giá trị giao.</p>
<aside>5O giao nhiều hơn, đồng thời có {num(totals11.at["5O", "burned"])} xe cháy. So sánh giữ nguyên cả các lượt thất bại. Không trừ giá trị hàng của 5O lần thứ hai khi xét mục tiêu giao.</aside>
<h2>Một chuyến tiêu hao 155 mana</h2>
<p>Kho 820029 cho thấy tổng mana có thể giảm trong khi mức pin thấp nhất cũng giảm. Xe lấy hai kiện, mỗi kiện 36 điểm, ở nhịp 18 và 30. Xe phải đi vòng đến cột 77 ở nhịp 72 rồi mới về cửa ở nhịp 104. Pin còn 45/200, thấp hơn mức thấp nhất 99/200 của đợt trước.</p>
<p>{link("results/p5ac_slack_review.csv", "Từng lượt chỉ lấy")} · {link("results/p5ac_slack_review_events.csv", "Chuyển giao")} · <a href="{BASE}charts.html#kiem-tra-du-phong">Lọc theo khoảng cách</a></p>""",
)
page(
    "Phụ lục 36 · 5AC.11",
    "Ba sự cố trước khi sửa điều kiện xuất xe",
    f"""
<p class="lead">Không có xe cháy trên 2.760 kho đối chiếu ban đầu. Hai xe cháy trong 400 kho kiểm tra an toàn và một xe cháy khi chạy lần đầu trên 200 kho mới. Cả ba đều ở chế độ chỉ lấy.</p>
{
        table(
            "Kho|Lửa cách cửa|Diễn biến",
            [
                [
                    760141,
                    14,
                    "Kệ hết hàng ở nhịp 7. Xe đổi sang đơn xa và đến nhịp 33 mới lấy xong.",
                ],
                [
                    760169,
                    18,
                    "Xe ghép thêm đơn sát vùng nổ. Kệ bùng cháy ở nhịp 32 khi xe đang quay về.",
                ],
                [
                    870115,
                    14,
                    "Xe quay lại nâng hàng gần cụm dễ cháy. Lửa lan dây chuyền ở nhịp 28.",
                ],
            ],
        )
    }
<h2>Lần đầu trên 200 kho 870000–870199</h2>
{table6(aggregate11("fresh"))}
<p>Sau sửa, đội giữ 5AC.10 khi nguồn lửa cách cụm kệ tối đa sáu ô và có thêm ít nhất một điều kiện về mép kho. Điều kiện thứ nhất là nguồn lửa cách mép phải tối đa sáu ô. Điều kiện thứ hai là cụm có kệ ở hàng 0–4.</p>
<aside>Dùng lại 5AC.10 cho {
        num(review11.fallback.sum())
    } trong 3.360 lượt chỉ lấy sau sửa. Việc chọn dựa vào sơ đồ và báo động ban đầu. Sau khi dùng ba sự cố để chỉnh điều kiện, các kho này trở thành tập kiểm tra lại.</aside>
<p>{link("results/p5ac_slack_external.csv", "Lần đầu trên 200 kho")} · {
        link("results/p5ac_slack_pick.csv", "Trước sửa trên 3.160 kho")
    } · <a href="{
        BASE
    }cadence.html?version=11&mode=pick&seed=870115&tick=16">Xem lại kho 870115 sau sửa</a></p>""",
)
page(
    "Phụ lục 37 · 5AC.11",
    "Độ bất định và kết quả sau sửa",
    f"""
<p>Khoảng 95% dưới đây chỉ dùng lần đầu trên 200 kho mới, gồm cả sự cố 870115. Lấy mẫu lại 5.000 lần theo kho, giữ cặp hai chế độ và năm phiên bản. Chênh lệch tính trung bình mỗi kho.</p>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stat11)))}
<h2>Gộp sau sửa · 2.960 kho có đối chứng</h2>
{table6(combined11)}
<p>5.920 lượt mỗi bản. 5AC.11 đổi hướng tránh người {num(new11.reroutes.sum())} lần, pin thấp nhất {num(new11.minimum.min())}/200. Trong {num(new11.transfers.sum())} lần chuyển giao, {num(new11.fulfilled.sum())} lần giao thành công. {num(new11.recovered.sum())} điểm chuyển giao đã nằm trong giá trị giao.</p>
<p>Tính thêm 400 kho an toàn riêng, 6.720 lượt sau sửa không ghi nhận cháy, cạn pin hoặc va chạm. Các lượt lấy + fill giữ kết quả đã kiểm tra của 5AC.10. Lần đầu và lần chạy lại không cộng dồn.</p>
<aside>Kết quả này chưa bảo đảm an toàn trên kho mới. Bước tiếp theo là giảm chi phí chuyến fill bằng cách phối hợp giờ xuất xe với đơn lấy gần tuyến về. So sánh với bộ điều phối tập trung trước khi thử học liên kết ở từng xe.</aside>
<p>{link("results/p5ac_slack_intervals.csv", "Khoảng tin cậy")} · {link("experiments/publish_slack_p5ac.py", "Kiểm tra và tổng hợp")}</p>""",
)

page(
    "Phụ lục 38 · 5AC.12",
    "Định giá cả chuyến trước khi xuất xe",
    f"""
<p class="lead">Nếu một xe phải đi thêm 18 ô để lấy kiện trị giá 12 điểm, lợi ích từ đơn mới có thể không đủ để bù quãng đường và rủi ro về muộn. Xe phải xét cả phần đường còn lại của những xe có thể nhận đơn đó.</p>
<h2>Từ 220 lên 232 đầu vào phân công</h2>
<p>Giữ các trọng số cũ và khởi tạo 12 hàng mới bằng 0. Vì vậy với cùng 220 đầu vào đầu tiên, điểm Q ban đầu vẫn giống 5AC.10. Ba mạng cập nhật từ 384 tập trên các kho 880000–880383. Cứ 128 tập, đánh giá hai chế độ trên 48 kho khác. Bộ chọn ưu tiên ít sự cố rồi mới so lợi ích.</p>
{
        table(
            "Nhóm|Thông tin đưa vào mạng",
            [
                [
                    "Tuyến và hàng",
                    "Chi phí tăng thêm, giá trị cả chuỗi, tỷ lệ giá trị trên mana, fill đứng riêng.",
                ],
                [
                    "Xuất xe",
                    "Phần chi phí trên 28 mana, có đơn ghép, khoảng cách tới xe khác, xuất muộn đi xa.",
                ],
                [
                    "Lối về",
                    "Vượt trục phía trên hoặc bên phải, đi xa cửa khi đã muộn, ghép gần khi đang chạy.",
                ],
            ],
        )
    }
<h2>Hai thước đo khác nhau</h2>
<p>Khi học, trạng thái thưởng cho giá trị giao, giá trị fill, kiện ghép và kiện chuyển giao. Mỗi mana tốn 31 đơn vị thưởng, mỗi chuyến rỗng mất 500 và trạng thái mất xe bị phạt 18.000. Khi báo cáo, mỗi kiện fill luôn có giá trị 20 và mỗi mana trừ 0,1 điểm như các bản đối chứng.</p>
<aside>Ba mốc 128, 256 và 384 đều mất hai xe tại kho kiểm định 881009, một xe mỗi chế độ. Mốc 384 có điểm chọn cao nhất. Sau khi sửa bộ kiểm tra lối về, hai lượt này đều an toàn. Kết quả kiểm định gốc vẫn được giữ.</aside>
<p>{link("results/p5ac_balance_training.csv", "384 tập học")} · {
        link("results/p5ac_balance_validation.csv", "288 lượt kiểm định")
    } · {link("src/planners/rl_dqn/balance.py", "Đặc trưng và thưởng")}</p>""",
)
page(
    "Phụ lục 39 · 5AC.12",
    "Khi né một vùng nổ lại làm xe kẹt",
    f"""
<p class="lead">Ở kho 840008, xe liên tục qua lại giữa cột 112 và 113. Mỗi bước giữ được khoảng cách với kệ, nhưng xe không tiến về cửa. Kệ bùng ở nhịp 40 và xe cháy ở nhịp 57.</p>
<h2>Ba lần kiểm tra trên cùng 3.360 kho</h2>
{table("Bản|Giao|Fill|Rỗng|Mana|Cháy ¹", [[label, *[view12[k]["all"]["both"]["rows"]["5AC.12"][v] for v in ["delivered", "fills", "empty_returns", "mana_used"]], ac(path).burned.sum()] for k, label, path in [("pilot", "Thử đầu", "balance_check"), ("review", "Sửa đường", "balance_retest"), ("all", "Sau chọn", "balance_final")]])}
<p class="fine">¹ Cột cháy tính cả 400 kho bảo vệ, tổng 6.720 lượt. Mọi cột sản lượng và chi phí chỉ dùng 5.920 lượt trên 2.960 kho có đủ năm phiên bản. Không cộng ba lần đo với nhau.</p>
<p>Bỏ quy tắc chọn ô ít nguy hiểm nhất tại từng bước, giữ bộ kiểm tra kệ sắp nổ và giới hạn bước tăng tốc. Còn một xe cháy ở kho 750182. Xe đi qua (0, 115) ở nhịp 18, đúng một nhịp trước vụ nổ của kệ (2, 115).</p>
<h2>Chọn chính sách trước khi xuất phát</h2>
<p>Giữ 5AC.11 khi có kệ dễ cháy ở hàng 0–3 hoặc khoảng cách nhỏ nhất từ đám cháy ban đầu tới cụm kệ không quá sáu ô. Các nhánh đã có điều kiện bảo vệ của 5AC.11 tiếp tục được giữ. Bộ chọn không đọc lịch lửa, hàng hết hay kết quả của bất kỳ xe nào.</p>
<aside>Trong 5.920 lượt, {num(new12.fallback.sum())} lượt dùng 5AC.11. Với mỗi nhánh đã chạy, chỉ lấy nguyên lượt cùng toàn bộ nhật ký chuyển giao tương ứng. 200 kho được mô phỏng lại để đối chiếu bản phát từng nhịp.</aside>
<p>{link("results/p5ac_balance_selection.csv", "Lựa chọn từng kho")} · {link("experiments/release_balance_p5ac.py", "Điều kiện xuất xe")}</p>""",
)
page(
    "Phụ lục 40 · 5AC.12",
    "Mức tăng giao đến từ chế độ chỉ lấy",
    f"""
{table6(totals12)}
<p>Trên 2.960 kho đã biết, so với 5AC.11, chế độ chỉ lấy tăng 483 điểm giao, tốn thêm 1.178 mana. Chế độ lấy + fill giảm 150 điểm giao và 15 kiện fill nhưng tiết kiệm 1.643 mana. Tổng chênh lệch là +333 điểm giao và −465 mana.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(round12["all"], "5AC.12")))}
<p>1.333 trong 1.500 lần chuyển giao hoàn thành, đóng góp 42.759 điểm trong tổng giao. Đội đổi hướng tránh người 3.886 lần, pin thấp nhất còn 45/200. Khi lửa cách cửa 18 ô, giá trị giao còn thấp hơn 5O 12.970 điểm.</p>
<aside>Trên 200 kho phát lại, giữ cùng bộ chọn và chỉ thay trọng số sau học, đội giao thêm 57 điểm, thêm một kiện fill và dùng thêm 63 mana. Kết quả này không đại diện cho toàn bộ thay đổi từ 5AC.11.</aside>
<p><a href="{BASE}charts.html#kiem-tra-chi-phi">Dashboard 5AC.12</a> · <a href="{BASE}cadence.html?version=12">Phát lại song song</a> · {link("results/p5ac_balance_final_events.csv", "Sổ chuyển giao")}</p>""",
)
page(
    "Phụ lục 41 · 5AC.12",
    "Kiểm tra khả năng áp dụng trên kho mới",
    f"""
<p class="lead">Đợt riêng gồm 120 kho 890000–890119. Mỗi khoảng cách từ 13 đến 18 ô có 20 kho, mỗi kho chạy hai chế độ. Bảng giữ nguyên kết quả trước khi sửa quy tắc nhận thêm đơn.</p>
{table6(totals_fresh12)}
<p>Lần đầu, 5AC.12 và 5AC.11 cùng mất một xe ở kho 890096. So với 5AB, 5AC.12 giao thêm 2.319 điểm và tiết kiệm 918,5 mana. Xe fill hơn 5S một kiện, vẫn kém 5O 1.811 điểm giao. Xem cách xử lý sự cố ở trang 56.</p>
<h2>Độ biến động trên 2.960 kho đã biết</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats12)))}
<p>Khoảng 95% từ 5.000 lần lấy mẫu lại theo kho, giữ đủ các phiên bản và hai chế độ. Khoảng cho giá trị giao so với 5O nằm hoàn toàn dưới 0. Các khoảng cho fill so với 5S, mana so với 5AB và giao so với 5AC.11 đều chứa 0. Mức cải thiện nhỏ trong tổng chưa chứng minh ưu thế ổn định trên kho khác.</p>
<aside>Ưu tiên kiểm tra cách chia việc cho hai tuyến xa ở phía trên và bên phải. Khi thử học liên kết, so chi phí giao tiếp với mức tiết kiệm thực tế của từng xe, giữ kiểm tra năng lượng và tránh người tại chỗ.</aside>
<p>{link("results/p5ac_balance_external.csv", "120 kho mới")} · {link("results/p5ac_balance_intervals.csv", "Khoảng 95%")} · {link("results/p5ac_balance_summary.csv", "Đối chiếu theo chế độ")}</p>""",
)

page(
    "Phụ lục 42 · 5AC.12",
    "Đường về qua cụm kệ sát mép phải",
    f"""
<p class="lead">Kho 890096 có ba kệ dễ cháy ở cột 115, các hàng 10, 12 và 14. Ở nhịp 14 xe mang 15 điểm, nhận thêm đơn ở hàng 19. Khi quay lại, xe đã có 49 điểm trên xe nhưng chưa về cửa.</p>
<h2>Vì sao từ chối đơn thứ hai?</h2>
<p>Ở nhịp 27, xe đến (14, 116). Một nhịp sau, lửa chạm vùng kích hoạt của cụm kệ và ba vùng nổ phủ lên đường về. Đội chỉ giao được 22 điểm. Sau sửa, đội giao 37 điểm và giảm tiêu hao từ 57,5 xuống 40 mana.</p>
<p>Ở nhánh chỉ lấy mới, nếu lửa còn cách cụm kệ tối đa sáu ô và có kệ sát mép phải trong bốn ô, xe đang chạy từ chối đơn mới nằm sâu hơn kệ và xa cửa hơn vị trí hiện tại. Giữ nguyên công việc đang thực hiện. Đã mô phỏng lại 266 lượt thuộc nhánh này trong nhóm 3.360 kho.</p>
<h2>Chạy lại 120 kho đã thấy sự cố</h2>
{table6(aggregate12(round12["recheck"]))}
<h2>120 kho độc lập sau sửa · 891000–891119</h2>
{table6(aggregate12(round12["confirm"]))}
<aside>Ở 120 kho cuối, 5AC.12 không mất xe, tiết kiệm 734,5 mana và giảm 5 chuyến rỗng so với 5AB. Giao còn thiếu 2.617 điểm so với 5O và fill kém 5S sáu kiện. Lợi thế fill ở nhóm cũ chưa lặp lại.</aside>
<p>{link("results/p5ac_balance_recheck.csv", "Chạy lại")} · {link("results/p5ac_balance_confirm.csv", "Kiểm tra độc lập sau sửa")} · {link("experiments/external_balance_p5ac.py", "Mã chạy ba nhóm")} · <a href="{BASE}cadence.html?version=edge">Xem nhịp 14–28</a></p>""",
)

page(
    "Phụ lục 43 · 5AC.13",
    "Thử ba phương án trước khi xuất xe",
    f"""
<p class="lead">Trong 2.960 kho cũ ở chế độ chỉ lấy, 5AC.12 không xuất xe tại 815 kho. Riêng ở các kho này 5O giao được 14.895 điểm. Đó là lý do thử dự báo lợi ích trước khi quyết định cho xe chờ.</p>
<h2>Dữ liệu tại nhịp 0</h2>
<p>Giữ bản đồ, đơn hàng, vị trí lửa và cụm kệ. Tạo hai ca giả lập 76 nhịp, lấy mẫu lại lửa, tuyến đi của năm người và sự cố hết hàng. Mỗi phương án gặp cùng một cặp ca dự báo. Hai ca này chỉ dùng để chọn cách điều phối cho lượt 360 nhịp. Mỗi quyết định trong lượt vẫn dùng cảm biến và bộ giữ chỗ chung.</p>
{
        table(
            "Phương án|Cách hoạt động",
            [
                [
                    "A · Chi phí",
                    "Kiểm tra thời điểm qua từng ô trên đường đi và đường về. Khi đường thẳng không đạt, tìm trong các tuyến ngắn nhất còn kịp giờ.",
                ],
                [
                    "C · Ghép đơn",
                    "Xét thêm các tuyến được chính sách cũ cho phép. Ưu tiên chuyến lấy nhiều kiện và ghép việc sau fill.",
                ],
                [
                    "O · Giữ 5AC.12",
                    "Dùng toàn bộ bộ điều phối trước. Vẫn tính đủ các lượt đội quyết định ở lại cửa.",
                ],
            ],
        )
    }
<h2>So sánh trước khi xuất xe</h2>
<p>Điểm dự báo = giao + 43 × fill − 0,91 × mana − 5 × chuyến rỗng − 90 × chuyến dở − 1.000 × xe cháy. Lấy trung bình hai ca, cộng 6 cho C hoặc 2 cho O. Chọn điểm cao nhất trong các phương án được phép. Ở góc kho dễ bị chặn cả hai phía, đội dùng giới hạn riêng ở trang sau.</p>
<aside>Giữ ba mạng Double-DQN đã học ở 5AC.12. Lần này thay cách dự báo và lọc quyết định. Điểm dự báo khác điểm báo cáo, trong đó fill vẫn trị giá 20. Sáu lượt mô phỏng ngắn làm tăng chi phí tính toán của điều phối viên.</aside>
<p>{link("experiments/horizon_p5ac.py", "Tạo kịch bản")} · {
        link("src/planners/rl_dqn/horizon.py", "Chọn đường")
    } · {link("results/p5ac_horizon_choices.csv", "Nhánh được chọn")}</p>""",
)
page(
    "Phụ lục 44 · 5AC.13",
    "Ba kho làm thay đổi cách kiểm tra lối về",
    f"""
<h2>892009 · Ba xe ở phía tây đám cháy</h2>
<p>Nhịp 16, R1 đã fill ở cột 103. Xe nhận thêm hai kiện ở cột 99 và cháy ở nhịp 72. Khi chỉ đặt hạn về, xe đổi sang kiện ở tầng thấp hơn và cháy ở nhịp 69. Dự phòng thêm hai nhịp cho mỗi xe cùng phía giúp đội hoàn thành ba kiện fill, dùng 135 mana và đưa cả đội về an toàn. Giá trị giao giảm từ 27 xuống 0 trong ca này.</p>
<p>Với đơn mới từ nhịp 10 và kệ cách cửa ít nhất 22 bước, ước tính giờ về bằng nhịp hiện tại cộng thời gian tới kệ, nâng, về cửa và nhường xe. Trừ thời gian từ giao điểm tới cửa. Bỏ đơn nếu thời điểm qua giao điểm muộn hơn năm lần khoảng cách từ lửa ban đầu tới mép tương ứng.</p>
<h2>893064 · Đường về bị thu hẹp ở hai mép</h2>
<p>Lửa bắt đầu ở (9, 115). Ba kệ cột 111 bùng ở nhịp 22. Cả hai chế độ đều mất xe. Khi lửa cách mép phải tối đa năm ô, kệ gần nhất tới mép trên cách tối đa bốn ô và lửa cách cụm kệ tối đa bảy ô, đội giới hạn chặng qua lối hẹp. Sau sửa, ca hỗn hợp hoàn thành hai kiện fill với 49 mana. Ca chỉ lấy giữ xe tại cửa.</p>
<h2>894086 · Bán kính hai ô có thể chạm hàng 0</h2>
<p>Ba kệ ở cột 115 bùng ở nhịp 19. Nếu kệ nằm cách mép trên tối đa hai ô và mép phải tối đa bốn ô, xe chờ không đi chuyến từ mười bước khi còn xe đang hoạt động. Đội cũng giới hạn giờ về theo khoảng cách lửa tới kệ. Ca hỗn hợp còn một kiện fill với 23 mana.</p>
<aside>Trên 600 kho đã khảo sát, 118 lượt thuộc hai dạng lối hẹp. Sau sửa, các lượt này giao 401 điểm, fill 48 kiện và dùng 1.504 mana. Không có xe cháy hoặc cạn pin trong 118 lượt.</aside>
<p><a href="{BASE}cadence.html?version=convoy">Xem kho 892009 trước và sau sửa</a> · {link("results/p5ac_horizon_corner.csv", "118 lượt lối hẹp")}</p>""",
)
page(
    "Phụ lục 45 · 5AC.13",
    "Đo lại sau mỗi lần sửa",
    f"""
<p class="lead">Một kho chạy hai chế độ. Mỗi dòng lấy đủ các lượt của một phiên bản, kể cả lượt cháy, cạn pin hoặc không xuất xe. Không cộng nhiều lần kết quả của cùng một kho.</p>
{
        table(
            "Kho|Lần đo|Giao|Fill|Rỗng|Mana|Cháy",
            [
                [
                    group,
                    stage,
                    *rows13(key).loc[
                        "5AC.13", ["delivered", "fills", "empty_returns", "mana_used", "burned"]
                    ],
                ]
                for group, stage, key in [
                    ("820…", "Ban đầu", "pilot"),
                    ("820…", "Hạn về", "timing"),
                    ("820…", "Sau sửa", "development"),
                    ("892…", "Ban đầu", "fresh"),
                    ("892…", "Hạn về", "retry"),
                    ("892…", "Sau sửa", "retest"),
                    ("893…", "Hạn về", "confirm"),
                    ("893…", "Nhường xe", "convoy"),
                    ("893…", "Sau sửa", "validated"),
                    ("894…", "Ban đầu", "first_edge"),
                    ("894…", "Sau sửa", "repaired"),
                    ("895…", "Độc lập", "independent"),
                ]
            ],
        )
    }
<p>Nhóm 820000–820239 gồm 240 kho phát triển. Các nhóm còn lại có 120 kho mỗi nhóm, bắt đầu lần lượt ở 892000, 893000, 894000 và 895000. Mỗi nhóm có số kho bằng nhau ở sáu khoảng cách ban đầu.</p>
<h2>Vì sao cần báo cáo riêng từng lần đo?</h2>
<p>Trên 240 kho phát triển, nếu luôn dùng C thì đội giao 22.837 điểm, vượt 5O 280 điểm và hơn 5S 25 kiện fill. Tuy nhiên đội mất ba xe và dùng nhiều hơn 5AB 2.839,5 mana. Sau khi bổ sung các quy tắc bảo vệ, mức tăng giao ban đầu đã mất.</p>
<aside>Chỉ nhóm 895000–895119 được dùng để đánh giá độc lập cấu hình cuối đợt 13. 600 kho trước đã phục vụ việc điều chỉnh. Trên dashboard có thể lọc từng khoảng cách và xem lại hai nhóm 892 và 895.</aside>
<p><a href="{BASE}charts.html#kiem-tra-du-bao">Đối chiếu từng lần đo</a> · {
        link("results/p5ac_horizon_summary.csv", "Bảng tổng hợp")
    } · {link("results/p5ac_horizon_release.csv", "Sổ cuối")}</p>""",
)
page(
    "Phụ lục 46 · 5AC.13",
    "Kiểm tra độc lập trên 120 kho mới",
    f"""
{table6(totals13)}
<p>Nhóm cuối chạy 240 lượt mỗi bản. Đội đổi hướng tránh người {num(selected13.reroutes.sum())} lần, hoàn thành {num(selected13.fulfilled.sum())}/{num(selected13.transfers.sum())} lượt chuyển giao với {num(selected13.recovered.sum())} điểm đã nằm trong tổng giao. Pin thấp nhất còn {num(selected13.minimum.min())}/200.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(last13, "5AC.13")))}
<h2>Chênh lệch mỗi kho và khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats13)))}
<p class="fine">Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ và đủ năm phiên bản trong mỗi lần lấy mẫu. Các cột cuối đếm số kho có giá trị cao hơn, bằng hoặc thấp hơn đối chứng. Với mana và chuyến rỗng, thấp hơn là tốt hơn.</p>
<aside>So với 5AC.12, đội tiết kiệm 514 mana và giảm 5 chuyến rỗng, đổi lại giảm 138 điểm giao và 1 kiện fill. Chưa vượt hai mốc sản lượng. Kết quả không mất xe chỉ áp dụng cho mẫu đã chạy.</aside>
<p>{link("results/p5ac_horizon_holdout.csv", "120 kho cuối")} · {link("results/p5ac_horizon_intervals.csv", "Khoảng tin cậy")} · <a href="{BASE}cadence.html?version=13test">Phát lại cùng 5AB</a></p>""",
)


page(
    "Phụ lục 47 · 5AC.14",
    "Học chi phí vượt lối hẹp",
    f"""
<p class="lead">Một chuyến ghép có thể đủ mana và vẫn về trễ. Xe cần qua được giao điểm trước khi lửa chặn hành lang. Đợt này huấn luyện tiếp cả ba mạng điều khiển số xe, phân công và sạc.</p>
<h2>12 đầu vào mới cho mạng phân công</h2>
<p>Mạng tăng từ 232 lên 244 đầu vào và giữ 64 nút ẩn. 12 hàng trọng số mới bắt đầu bằng 0. Xe ước lượng thời gian còn dư trước và sau khi ghép đơn, rủi ro xuất phát trễ, chi phí đơn lẻ, giá trị kỳ vọng trên mana, lợi ích chuyển giao và khoảng cách tới lửa. Mạng vẫn loại chuyển giao có lợi ích ròng không dương.</p>
<p>Với T(d) = ⌈2d/3⌉, giờ về ước tính bằng nhịp hiện tại cộng T(đường tới kệ), thời gian nâng và T(đường về). Để tính giờ qua điểm nguy hiểm, trừ thời gian từ đó về cửa rồi thêm hai nhịp cho mỗi xe cùng phía. So với giờ dự báo lửa tới, phần còn dư cho biết chuyến có thể trễ bao lâu.</p>
<h2>Chọn trọng số</h2>
{table("Mốc học|Lượt|Giao|Fill|Rỗng|Mana|Cháy|Điểm chọn", [[step, len(d), d.delivered.sum(), d.fills.sum(), d.empty_returns.sum(), d.mana_used.sum(), d.burned.sum(), (d.delivered + 40 * d.fills - d.mana_used - 14 * d.empty_returns).sum()] for step, d in validation14.groupby("episode")])}
<p>384 tập huấn luyện dùng kho 901000–901383. Khi thăm dò có hai xe cháy. Kiểm định tại mỗi mốc dùng cùng 48 kho 902000–902047, mỗi kho chạy hai chế độ. Xếp theo ít xe cháy và cạn pin trước, sau đó theo giao + 40 × fill − mana − 14 × rỗng. Mốc 256 đứng đầu.</p>
<aside>Trên 240 kho phát triển với cùng luật ban đầu, sau học giảm 7 chuyến rỗng và 551 mana nhưng cũng giảm 364 điểm giao và 3 kiện fill. Cả hai lần đều mất hai xe. Cần tách ảnh hưởng của học khỏi thay đổi luật ở trang sau.</aside>
<p>{link("experiments/train_passage_p5ac.py", "Huấn luyện")} · {link("results/p5ac_passage_training.csv", "384 tập")} · {link("results/p5ac_passage_validation.csv", "Kiểm định")}</p>""",
)
page(
    "Phụ lục 48 · 5AC.14",
    "Khi hai người đi cạnh nhau",
    f"""
<p class="lead">Hai người cùng đi ở hàng 0 và hàng 1 có thể buộc xe lùi liên tục. Xe có thể tách khỏi dòng người qua hàng 2. Nếu một xe khác cũng cần lối đó, rẽ sớm lại có thể khiến cả hai xe mất đường về.</p>
<h2>Năm kho làm mất sáu xe trước khi sửa</h2>
{table("Kho|Chế độ|Cháy trước|Giao sau|Fill sau|Mana sau", [[f'<a href="{BASE}cadence.html?version=aisle&amp;seed={seed}&amp;tick={tick}">{seed}</a>', "Chỉ lấy" if seed == 894031 else "Lấy + fill", loss, delivered, fills, mana] for seed, tick, loss, delivered, fills, mana in [(892009, 20, 2, 0, 3, 128), (893029, 12, 1, 79, 2, 84), (893064, 16, 1, 0, 2, 49), (894031, 16, 1, 15, 0, 50), (894108, 15, 1, 0, 3, 103)]])}
<p>Ở kho 892009, hai xe cùng về từ phía tây. Nhịp 20, R1 gặp người, còn R2 ở gần phía sau. Hai xe cháy lần lượt ở nhịp 68 và 72. Bản sửa chỉ rẽ riêng khi hai người cùng cột trong vùng cảm biến ba ô và không có xe khác ở đoạn hành lang này. Xe kiểm tra ô trống, khoảng cách lửa và ngừng tăng tốc khi nhường.</p>
<p>Ở kho 894031, nhận đơn sâu làm xe đến giao điểm quá trễ. Xe kiểm tra thêm chuyến dài từ 27 bước ở phía tây. Ở phía nam, xe kiểm tra cả đường qua mép phải khi lửa cách mép tối đa 5 ô và đơn nối dài từ nhịp 10. Ở kho 893064, giới hạn lại hành lang sát kệ làm giảm một kiện fill.</p>
<aside>Quyết định chỉ dựa trên báo động, hình học và trạng thái quan sát được. Các mốc cháy trong bảng phát lại được ghi sau khi chạy. Mở từng mã kho để so sánh cùng nhịp trước và sau sửa.</aside>
<p>{link("src/planners/rl_dqn/side_aisle.py", "Luật điều phối")} · {link("results/p5ac_passage_known.csv", "Trước sửa")} · {link("results/p5ac_passage_repair.csv", "Sau sửa")}</p>""",
)
page(
    "Phụ lục 49 · 5AC.14",
    "Sản lượng và chi phí trên 720 kho đã biết",
    f"""
<p>Có 240 kho phát triển và 480 kho kiểm tra lại từ đợt 13. Mỗi dòng dùng đủ 1.440 lượt kể cả khi xe nằm ở cửa. Các kho đã dùng để điều chỉnh không nằm trong mẫu độc lập trang sau.</p>
{table6(rows14("repair"))}
<h2>Kết quả của 5AC.14 theo từng nhóm</h2>
{table("Nhóm|Lượt|Giao|Fill|Rỗng|Mana|Cháy", [[title, n, *rows14(k).loc["5AC.14", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, n, k in [("Trước sửa", 1440, "known"), ("Phát triển", 480, "development"), ("Kiểm tra lại", 960, "retest"), ("Sau sửa", 1440, "repair")]])}
<p>So với trước sửa, đội tránh được sáu lần cháy và tiết kiệm 3.298 mana. Giá trị giao giảm 3.447 điểm và số kiện fill giảm 3. So với 5AB, đội giảm 79 chuyến rỗng và 4.655 mana. So với 5S, đội hơn 2 kiện fill. So với 5O, đội còn thiếu 10.502 điểm giao.</p>
<h2>Đối soát từng xe và từng lần chuyển giao</h2>
<p>2.695 chuyến xuất phát đều về cửa, pin thấp nhất 121/200. Có 832 lần đổi hướng tránh người, 21.691 lần tăng tốc, không ghi nhận xung đột. Đội hoàn tất 368/418 lần chuyển việc, đóng góp 12.274 điểm đã tính trong tổng giao.</p>
<aside>Chính sách 5AC.14 không chạy sáu ca dự báo ngắn của đợt 13. Xe chấm trực tiếp từng nhiệm vụ bằng mạng đã học, kiểm tra đường về rồi mới nhận việc. Chi phí tính toán và mana di chuyển là hai đại lượng riêng.</aside>
<p>{link("results/p5ac_passage_repair_events.csv", "Sổ chuyển giao")} · <a href="{BASE}charts.html#kiem-tra-giao-diem">Bộ lọc đối chứng</a></p>""",
)
page(
    "Phụ lục 50 · 5AC.14",
    "Kiểm tra độc lập trên 120 kho mới",
    f"""
{table6(totals14)}
<p>Nhóm cuối chạy 240 lượt mỗi bản. Đội đổi hướng tránh người {num(selected14.reroutes.sum())} lần, hoàn thành {num(selected14.fulfilled.sum())}/{num(selected14.transfers.sum())} lượt chuyển giao với {num(selected14.recovered.sum())} điểm đã nằm trong tổng giao. Pin thấp nhất còn {num(selected14.minimum.min())}/200.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(last14, "5AC.14")))}
<h2>Chênh lệch mỗi kho và khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats14)))}
<p class="fine">Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ và đủ năm phiên bản trong mỗi lần lấy mẫu. Các cột cuối đếm số kho có giá trị cao hơn, bằng hoặc thấp hơn đối chứng. Với mana và chuyến rỗng, thấp hơn là tốt hơn.</p>
<aside>So với 5AC.13, đội giảm hai xe cháy, giảm 167 điểm giao, tăng 8 chuyến rỗng và tốn thêm 299 mana. Tổng điểm chỉ tăng 3,1. Mẫu này chưa cho thấy ưu thế về sản lượng.</aside>
<p>{link("results/p5ac_passage_fresh.csv", "120 kho cuối")} · {link("results/p5ac_passage_intervals.csv", "Khoảng tin cậy")} · <a href="{BASE}cadence.html?version=14">Phát lại cùng 5AB</a></p>""",
)

page(
    "Phụ lục 51 · 5AC.15",
    "Xe còn bao nhiêu thời gian để qua cửa?",
    f"""
<p class="lead">Tại kho 912009, xe lấy được kiện trị giá 45 điểm ở nhịp 16. Cũng ở nhịp này, ba kệ bùng cháy. Đến nhịp 31, xe mắc lửa tại ô (0, 115). Giá trị giao bằng 0 vì kiện chưa tới cửa.</p>
<h2>Tính ngược từ cửa</h2>
<p>Khi cách xét cũ loại một điểm dừng, xe kiểm tra các đường về ngắn nhất. Gọi D(q) là thời điểm ước tính ô q trở nên nguy hiểm, tính từ nhịp hiện tại. Mỗi ô u kế tiếp phải gần cửa hơn q theo số bước BFS. Thời điểm muộn nhất xe còn có thể ở q được ước tính bằng</p>
<aside>L(q) = min[D(q), max L(u) − c(q)].<br>Đội chỉ xét thêm một đơn nếu L tại điểm lấy đủ bù thời gian đi tới, nâng hàng và dự phòng 2,5 nhịp. Đơn đang làm cần dự phòng một nhịp.</aside>
<p>Ở hai lối trên và hàng sát hai lối này, c bằng 0,82 nhịp mỗi ô. Các ô khác dùng 0,75. Có xe khác chiếm ô, cộng một nhịp. Đây là ước lượng khi lập kế hoạch. Đồng hồ thật vẫn chạy theo chu kỳ đi một rồi hai ô, mỗi nhịp tăng tốc tốn 2 mana.</p>
<h2>Nếu kệ bùng trước khi xe tới</h2>
<p>Xe so sánh thời gian lửa lan trực tiếp với thời gian lửa chạm vùng kích hoạt cách kệ một ô rồi lan từ vùng bùng bán kính hai ô. Để dự phòng phản ứng dây chuyền, xe giả định mọi kệ dễ cháy còn lại có thể bùng cùng đợt.</p>
<p>Khi kệ có chỉ số hàng y ≤ 4 và cách cột cửa tối đa bốn ô, xe còn phải qua cột kệ trước hạn tính từ báo động. Điều kiện áp dụng cả với đơn đã được bộ lọc cũ chấp nhận. Xe không biết trước diễn biến của lửa.</p>
<h2>Hạn qua cột kệ</h2>
<p>Gọi g là khoảng cách Manhattan ban đầu từ lửa tới kệ dễ cháy gần nhất và y là chỉ số hàng của kệ đang xét. Khi xe ở phía tây cột kệ tại điểm nhận đơn, hạn qua cột bằng 3,25 × (g − 1) + 3 × max(0, y − 2) nhịp. Ước lượng giờ qua cột cộng thêm hai nhịp cho mỗi xe khác đang ở phía tây cột đó. Các hệ số này là tham số điều phối thử nghiệm.</p>
<p>{link("src/planners/rl_dqn/return_window.py", "Mã tính hạn về")} · {link("tests/test_return_window_p5ac.py", "Kiểm thử sự cố")}</p>""",
)

page(
    "Phụ lục 52 · 5AC.15",
    "Tác động của trọng số và luật bảo vệ cửa",
    f"""
<p class="lead">Khởi tạo ba mạng từ 5AC.14 rồi huấn luyện thêm 384 tập. Mạng phân công có 252 đầu vào, thêm 8 biến mô tả thời gian dự phòng, lợi ích đơn ghép, vị trí xe và cơ hội chuyển việc.</p>
<h2>Chọn mốc học trên 48 kho × 2 chế độ</h2>
{table("Mốc|Giao|Fill|Rỗng|Mana|Cháy|Chưa về", [[step, *part[["delivered", "fills", "empty_returns", "mana_used", "burned", "unfinished"]].sum()] for step, part in ac("window_validation").groupby("episode")])}
<p>Ở cả ba mốc, cùng một xe cháy ở kho 912009 và không về được. Đây là một sự cố được ghi ở hai cột. Khi số lỗi bằng nhau, nhóm chọn mốc 384 có điểm giao + 40 × fill − 0,9 × mana − 16 × chuyến rỗng cao nhất. Một xe cũng đã cháy trong giai đoạn học có thăm dò.</p>
<h2>Giữ nguyên luật, chỉ đổi trọng số · 240 kho phát triển</h2>
{table("Trọng số|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows15(k).loc["5AC.15", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("Trước học", "before"), ("Sau học", "after")]])}
<p>Mạng sau học thêm 6 kiện fill, giảm 16 điểm giao, tăng 7 chuyến rỗng và tốn thêm 366 mana. Hiệu quả phụ thuộc vào cả luật điều phối và mạng.</p>
<aside>Sau khi bổ sung hạn qua cột kệ, kiểm tra lại 48 kho cho 3.868 điểm giao như trước, giảm một kiện fill, tốn ít hơn 86 mana và cả 189 chuyến về cửa. Nhóm này đã dùng để sửa luật.</aside>
<p>{link("results/p5ac_window_training.csv", "Lịch sử học")} · {link("results/p5ac_window_validation.csv", "Ba mốc")} · {link("results/p5ac_window_validation_retest.csv", "Chạy lại")}</p>""",
)

page(
    "Phụ lục 53 · 5AC.15",
    "Đối chiếu trên cùng kho, cùng đám cháy",
    f"""
<h2>840 kho đã biết · 1.680 lượt mỗi bản sau sửa</h2>
{table6(rows15("release"))}
<p>Ở các kho này, trước khi thêm hạn qua cột kệ, đội giao 63.187 điểm, fill 2.242 kiện và dùng 112.731 mana. Sau sửa, đội tiết kiệm 963 mana nhưng mất 936 điểm giao và 10 kiện fill. Cả hai lần đều không ghi nhận xe cháy.</p>
<h2>120 kho độc lập · 240 lượt mỗi bản</h2>
{table6(totals15)}
<p>Đội giao thêm 487 điểm khi chỉ lấy và 558 điểm khi lấy kèm fill so với 5AB. Chế độ chỉ lấy tiết kiệm 314,5 mana. Chế độ hỗn hợp tốn thêm 113 mana. Hai chế độ gộp lại tiết kiệm 201,5 mana.</p>
<aside>Xe tránh người 156 lần, không ghi nhận xung đột, cháy hoặc cạn pin. Mức pin thấp nhất là 124/200. Trong 70 lần chuyển giao, xe nhận hoàn tất 59 lần. Giá trị 1.877 điểm của các kiện này đã nằm trong tổng giao.</aside>
<p>{link("results/p5ac_window_fresh_events.csv", "Sổ chuyển việc")} · <a href="{BASE}cadence.html?version=15">Xem từng kho</a></p>""",
)

page(
    "Phụ lục 54 · 5AC.15",
    "Khoảng cách nào làm giảm giá trị giao?",
    f"""
<p class="lead">Mỗi khoảng cách gồm 20 kho mới với hai chế độ. Bảng ghi tổng của 5AC.15 trừ mốc so sánh. Số âm ở cột chuyến rỗng và mana là cải thiện.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(last15, "5AC.15")))}
<h2>Chênh lệch trung bình mỗi kho và khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats15)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ cả hai chế độ và năm phương án trong cùng một cụm. Ba cột cuối đếm số kho có chỉ tiêu cao hơn, bằng hoặc thấp hơn mốc so sánh.</p>
<aside>Số chuyến tay không giảm rõ so với 5AB. Khoảng tin cậy của chênh lệch fill so với 5S và mana so với 5AB vẫn chứa 0. Ở 17 ô, đội thiếu 736 điểm giao so với 5O, mức thiếu lớn nhất.</aside>
<p>Ở nhóm 16–18 ô, trong 120 lượt có 18 lượt không xuất xe, đều ở chế độ chỉ lấy. Nhóm này hụt 437 điểm. 102 lượt đã xuất xe hụt 1.447 điểm, gồm 584 khi chỉ lấy và 863 khi lấy kèm fill. Cần kiểm tra khả năng ghép thêm đơn trên đường về.</p>
<p>{link("results/p5ac_window_fresh.csv", "Từng lượt")} · {link("results/p5ac_window_paired.csv", "Khoảng tin cậy")} · <a href="{BASE}charts.html#kiem-tra-cua-kho">Dashboard</a></p>""",
)

page(
    "Phụ lục 55 · 5AC.16",
    "Khi nào nên mở thêm lối về phía đông?",
    f"""
<p class="lead">Với 5AC.15, riêng nhóm 16–18 ô đã hụt 1.884 điểm giao so với 5O. Trong số này, 1.447 điểm thuộc về các lượt đã xuất xe. Vì vậy, đợt 16 xét thêm đơn mà xe đang chạy có thể nhận dọc đường về.</p>
<h2>Quyết định tại thời điểm báo động</h2>
<p>Gọi y là hàng phát lửa, E là khoảng cách ngang từ lửa đến cột cửa và G là khoảng cách Manhattan đến kệ dễ cháy gần nhất. Xe chỉ xét thêm lối nếu góc kho không hẹp theo bộ lọc cũ, E ≥ 9 và thỏa một trong hai điều kiện dưới đây.</p>
{table("Vị trí ban đầu|Điều kiện mở lối", [["y ≥ 6", "Có khoảng trống phía bắc, giữ điều kiện E ≥ 9"], ["y ≤ 5", "Cần cả E ≥ 11 và G ≥ 7"]])}
<p>Ở góc hẹp, đội giữ 5AC.15 và kiểm tra thêm khi G ≤ 7 và có kệ dễ cháy ở hàng 0–4. Từ nhịp 4, nếu E ≤ 8, xe ở hàng 0–2 chỉ nhận đơn sâu phía nam cách cửa từ 14 bước khi kịp qua lối trước mốc 3,4E.</p>
<h2>Tính thời gian qua hàng có lửa</h2>
<p>Với s bước không bị cản, T(s) = ⌈2s/3⌉. Gọi F là thời gian tới mặt kệ, nâng và về cửa. Mốc cần kiểm tra là lúc xe đi qua hàng y, ước tính sau A = F − T(y) nhịp. Ở nhịp t, nếu lửa còn cách mép phải g ô, biên thời gian được tính như sau.</p>
<aside>B = min(αg − A, αE − t − A, 65 − t − F). Hệ số α tối đa 5,35 nhịp/ô, giảm khi lửa áp sát mép phải. Xe trừ thêm hai nhịp cho mỗi xe khác cùng qua lối. Nhiệm vụ mới cần dư ít nhất hai nhịp sau khi trừ.</aside>
<p>Kệ dễ cháy có thể rút ngắn hạn về. Khi lửa tới cách kệ một ô, vùng cháy mới vươn ra hai ô Manhattan và có thể kích hoạt kệ tiếp theo ngay trong nhịp đó. Xe kiểm tra lại khi lửa lan hoặc phải tránh người.</p>
<p>{link("src/planners/rl_dqn/east_return.py", "Mã kiểm tra đường")} · {link("experiments/east_return_p5ac.py", "Điều kiện xuất xe")}</p>""",
)
page(
    "Phụ lục 56 · 5AC.16",
    "Đổi đơn giữa chuyến có thể cắt đường về",
    f"""
<p>Ở 960 kho ban đầu, thử mở lối phía đông làm mất bốn xe tại ba kho. Xe gặp cháy dây chuyền ở 892071, bị chặn ở phía bắc tại 894031 và không kịp qua mép phải ở cả hai chế độ tại 894108.</p>
{table("Cùng 960 kho|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows16(k).loc["5AC.16", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("Bản thử", "pilot"), ("Chặn mọi lối hẹp", "broad"), ("Theo cụm kệ", "matched")]])}
<h2>Kho 923022 · quyết định ở nhịp 6</h2>
<p>Xe vừa hủy đơn phía bắc rồi nhận một kiện fill ở hàng 14. Nhịp 22, kệ hàng 2 bùng cháy. Xe fill xong ở nhịp 24 nhưng bị chặn trên đường về và cháy ở nhịp 58. <a href="{BASE}cadence.html?version=narrow&amp;tick=6">Phát lại hai quyết định cùng nhịp</a>.</p>
{table("Mỗi nhóm 120 kho|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows16(k).loc["5AC.16", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("923000 · lần đầu", "first"), ("923000 · kiểm tra lại", "retest"), ("933000 · lối hẹp", "second")]])}
<p>Kiểm tra mọi lối hẹp cứu được xe trong ca trên nhưng khiến xe chọn đường khác và cháy tại 820152 và 894013. Phép kiểm tra này được giới hạn theo vị trí kệ. Các lần thử tiếp theo ở trang 73. Bốn nhóm 120 kho đã kiểm tra đều tính vào nhóm đã biết.</p>
<h2>Chạy lại 1.440 kho · 2.880 lượt mỗi bản</h2>
{table6(rows16("release"))}
<aside>Giữ ba mạng Double-DQN của đợt 15, gồm mạng phân công 252 đầu vào, số xe và sạc. Đội ưu tiên fill gần cửa, trừ điểm đơn riêng tốn mana và thưởng tối đa 5 điểm cho chuyển giao có lợi trên đường. Chênh lệch đo cả việc chấm đơn lẫn kiểm tra lối về.</aside>
<p>{link("results/p5ac_east_pilot.csv", "Bản thử")} · {link("results/p5ac_east_release.csv", "Bản cuối")} · {link("tests/test_east_return_p5ac.py", "Kiểm thử hồi quy")}</p>""",
)
page(
    "Phụ lục 57 · 5AC.16",
    "Sản lượng, chi phí và hiệu suất trên 120 kho mới",
    f"""
<p>Kho 963000–963119 có 20 kho ở mỗi khoảng cách 13–18 ô. Năm phương án nhận cùng danh sách đơn, người đi bộ và diễn biến lửa trong từng kho. Mỗi phương án chạy 120 lượt chỉ lấy và 120 lượt lấy kèm fill.</p>
{table6(totals16)}
<h2>Tách riêng hai chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows16("fresh", k).iterrows()])}
<p>Chỉ số cuối tính giá trị giao trên 100 mana của cả nhóm. Fill được báo riêng vì chỉ chế độ thứ hai có đơn nhập. Tổng điểm tính cả hai loại nhiệm vụ, trừ 0,1 điểm mỗi mana và 100 điểm mỗi xe cháy.</p>
<aside>Đội 5AC.16 về cửa {num(cars16.returns.sum())}/{num(cars16.departures.sum())} chuyến, pin thấp nhất {num(cars16.minimum.min())}/200. Có {num(cars16.reroutes.sum())} lần đổi đường tránh người và {num(cars16.boosts.sum())} lần tăng tốc. Đội hoàn thành {num(cars16.fulfilled.sum())}/{num(cars16.transfers.sum())} chuyển giao, đóng góp {num(cars16.recovered.sum())} điểm đã tính trong tổng giao.</aside>
<p>{link("results/p5ac_east_fresh_events.csv", "Sổ chuyển giao")} · <a href="{BASE}cadence.html?version=16">Phát hai đội cùng nhịp</a></p>""",
)
page(
    "Phụ lục 58 · 5AC.16",
    "Chênh lệch theo khoảng cách từ lửa đến cửa",
    f"""
<p>Trong bảng đầu, số dương ở hai cột giao và fill là cải thiện. Chuyến rỗng và mana cần giảm. Mỗi hàng là tổng chênh lệch của 40 lượt chạy cùng điều kiện.</p>
{table("Ô|Lượt/bản|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", list(gaps6(last16, "5AC.16")))}
<h2>Chênh lệch trung bình mỗi kho và khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats16)))}
<p>Lấy mẫu lại 5.000 lần theo kho, luôn giữ cả hai chế độ và năm phương án trong cùng một cụm. Ba cột cuối đếm số kho có chỉ tiêu cao hơn, bằng hoặc thấp hơn mốc so sánh.</p>
<aside>Tổng điểm hơn 5AB trung bình 21,28 điểm mỗi kho. Khoảng tin cậy của chênh lệch tổng điểm nằm trên 0. Các khoảng của mana, chuyến rỗng và fill đều chứa 0, nên chưa thể khẳng định lợi thế ổn định về các chỉ tiêu này.</aside>
<p>Riêng nhóm 18 ô hụt 965 điểm, chiếm 40,5% khoảng cách với 5O. Nên kiểm tra việc ghép đơn vào chuyến đã xuất phát ở nhóm này, đồng thời đo riêng những kiện fill bị hủy do thiếu thời gian về cửa.</p>
<p>{link("results/p5ac_east_fresh.csv", "Từng lượt")} · {link("results/p5ac_east_paired.csv", "Khoảng tin cậy")} · <a href="{BASE}charts.html#kiem-tra-loi-dong">Dashboard</a></p>""",
)

page(
    "Phụ lục 59 · 5AC.16",
    "Vì sao không chặn mọi chuyến dài?",
    f"""
<p class="lead">Ở 120 kho bắt đầu từ 943000, hai xe mất lối phía đông khi có kệ gần lửa. Một xe khác nhận thêm việc quá sâu ở nhịp 21. Đội thử áp dụng cùng một hạn qua hàng phát lửa cho mọi chuyến xuống phía nam.</p>
<h2>So sánh hai thời điểm áp dụng giới hạn</h2>
<p>Bản sớm kiểm tra chuyến về từ 24 bước ngay từ lúc xuất xe, kiểm tra đơn nối dài từ nhịp 9. Bản muộn dời hai mốc tới nhịp 8 và 12. Bảng giữ cả chuyến không xuất xe, không cộng lặp hai lần chạy trên cùng một kho.</p>
{table("Nhóm kho|Quy tắc|Giao|Fill|Rỗng|Mana|Cháy", [[group, title, *rows16(k).loc["5AC.16", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for group, title, k in [("1.320 kho", "Sớm", "strict"), ("1.320 kho", "Muộn", "flex"), ("953000–953119", "Sớm", "fourth"), ("953000–953119", "Muộn", "parallel")]])}
<p>Ở kho 933094, cả hai bản đều chuyển sang đơn phía tây trị giá 47 điểm rồi mất lối về. Ở kho 953069, cả hai bản đều nhận đơn lúc gần đợt cháy của kệ và mất hàng ở nhịp 24. Hạn qua một lối có thể làm xe đổi sang một lối nguy hiểm khác.</p>
<h2>Áp dụng giới hạn theo rủi ro của từng đơn</h2>
<p>Ở lối hẹp E ≤ 7 và G ≤ 6, xe từ chối điểm dừng sâu hơn hàng lửa từ 3 ô hoặc qua hàng lửa sau mốc 2,3E. Ở lối rộng E ≥ 9, từ nhịp 12 xe kiểm tra đơn đi xa thêm trên 3 bước. Vị trí trung gian giữ quy tắc đường về tại trang 69.</p>
<aside>Từ nhịp 6, nếu G ≤ 7 và ô phục vụ cách kệ dễ cháy tối đa ba ô, xe cần hoàn tất thao tác và còn dư ba nhịp trước mốc 3,1(G − 1). Một ô dự phòng dành cho vị trí xe cạnh kệ. Bán kính bùng cháy vẫn là hai ô Manhattan.</aside>
<p>{link("results/p5ac_east_third.csv", "Lần ba")} · {link("results/p5ac_east_fourth.csv", "Lần bốn")} · {link("results/p5ac_east_parallel.csv", "Đối chiếu")} · {link("experiments/east_return_p5ac.py", "Tái lập")}</p>""",
)
page(
    "Phụ lục 60 · 5AC.17",
    "Lấy thêm hàng sau khi fill tốn bao nhiêu mana?",
    f"""
<p class="lead">Xe đang chờ ở cửa cân nhắc một nhiệm vụ đặt hàng vào kệ. Nếu lấy thêm hàng, xe phải xoay từ hướng vừa đến kệ, tới mặt lấy hàng, nâng kiện rồi đổi hướng về cửa.</p>
<h2>Tính phần đường tăng thêm</h2>
<p>Với mỗi mặt lấy hàng cách mặt fill tối đa 14 ô Manhattan, đội ước tính năng lượng toàn hành trình bằng số bước cộng thời gian nâng và chi phí xoay. Gọi ΔE là phần tăng so với chuyến chỉ fill rồi về. Xe loại phương án khi ΔE &gt; 21, thiếu pin dự phòng, sát lửa dưới 4 ô hoặc thiếu một nhịp dự phòng khi phục vụ.</p>
<aside>Lợi ích dự kiến = giá trị hàng lấy − 1,18 × ΔE. Ví dụ, kiện 30 điểm tốn thêm 10 mana còn 18,2 điểm. Đây là ước lượng khi chấm đơn. Xe chưa giữ chỗ và phải kiểm tra lại khi đến kệ.</aside>
<h2>Ba mạng Double-DQN</h2>
<p>Mạng chọn số xe, mạng phân công và mạng sạc cùng học tiếp từ bộ trọng số 5AC.15 dùng ở 5AC.16. Mạng phân công tăng từ 252 lên 260 đầu vào. Bốn biến đầu đo lợi ích, mana thêm, chi phí xoay và thời gian dự phòng. Bốn biến sau mô tả hiệu suất chuỗi, năng lượng, đơn gần và tương tác giữa hai tín hiệu cũ.</p>
<p>Huấn luyện 384 tập tại 971000–971383. Sau mỗi 128 tập, chạy hai chế độ ở 48 kho 972000–972047. Ưu tiên ít sự cố, sau đó tối đa hóa giao + 40 × fill − 0,87 × mana − 17 × rỗng.</p>
{table("Tập|Giao|Fill|Rỗng|Mana|Cháy", [[i, *r] for i, r in ac("tour_validation").groupby("episode")[["delivered", "fills", "empty_returns", "mana_used", "burned"]].sum().iterrows()])}
<p>Tập 384 tiết kiệm thêm 8 mana so với tập 256 ở cùng sản lượng. {link("src/planners/rl_dqn/tour_cost.py", "Mã ghép đơn")} · {link("experiments/train_tour_p5ac.py", "Huấn luyện")}</p>""",
)
page(
    "Phụ lục 61 · 5AC.17",
    "Những ca cháy khiến đội đổi cách nhận việc",
    f"""
<p>Ở 1.320 kho kiểm tra lại ngoài 240 kho phát triển, mạng mới chạy riêng làm cháy tám xe tại bảy kho. Cả tám ca đều nằm trong nhóm giữ cách điều phối 5AC.16 khi xét hình học lúc báo động.</p>
<h2>Khi nào dùng mạng mới?</h2>
<p>Gọi E là khoảng cách ngang từ lửa đến mép phải, G là khoảng cách Manhattan từ lửa đến kệ dễ cháy gần nhất. Dùng mạng mới khi E ≥ 9, hàng lửa y ≥ 6, G ≥ 7 và mọi kệ dễ cháy đều ở y ≥ 4, cách mép phải ít nhất 5 ô. Bộ chọn chỉ đọc trạng thái ban đầu.</p>
{table("Kho hiệu chỉnh 973000–973119|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows17("raw").loc[k, ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("5AC.16", "5AC.16"), ("Mạng mới chạy riêng", "5AC.17")]])}
<p>Trong ca chỉ lấy tại 973089, giữ 5AC.16 cứu được một xe. Hai bản đều cháy ở 973045 khi xe đã có hàng và đi tiếp về phía tây, và ở 973094 khi xe nhận đơn sâu phía nam. Cả 120 kho này chuyển vào nhóm đã biết.</p>
<aside>Khi chỉ lấy, E ≤ 8, G ≤ 7 và có kệ dễ cháy cách mép phải tối đa 4 ô, xe từ chối đơn mới phía nam hàng lửa nếu còn cách cửa ít nhất 14 bước tại điểm lấy. Từ nhịp 8, xe cũng từ chối đi về phía tây lửa nếu phải đi xa cửa thêm ít nhất 2 bước.</aside>
<h2>1.680 kho đã biết · 3.360 ca mỗi bản</h2>
{table6(rows17("release"))}
<p>90 kho dùng mạng mới. 192 ca chỉ lấy áp dụng quy tắc bổ sung. Cả 6.159 chuyến về cửa, đổi lại mất 312 điểm giao và 8 kiện fill so với 5AC.16. {link("experiments/select_tour_p5ac.py", "Bộ chọn")}</p>""",
)
page(
    "Phụ lục 62 · 5AC.17",
    "Chọn một chính sách cho cả ca có đủ không?",
    f"""
<p class="lead">Để phân biệt giá trị của việc học với tác động của quy tắc, hai bản dùng chung mã ghép đơn trên 240 kho phát triển. Bản trước học đặt trọng số của tám đầu vào mới bằng 0.</p>
{table("480 ca|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows17(k).loc["5AC.17", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("Trước học", "before"), ("Sau học", "after")]])}
<p>Sau học, giao tăng 32 điểm và tiết kiệm 242 mana, nhưng giảm 7 kiện fill và tăng một chuyến rỗng. Phần lớn thay đổi so với 5AC.16 đã xuất hiện trước khi cập nhật trọng số.</p>
<h2>Cho phép biết trước toàn bộ kết quả</h2>
<p>Ở mỗi cặp kho và chế độ, giả sử có thể chọn một trong các lượt đã chạy, loại lượt cháy, chạm 0 mana, chưa về hoặc xung đột. Tổng cần đạt ít nhất 22.558 điểm giao, 653 kiện fill, dùng tối đa 33.557 mana và có nhiều nhất 104 chuyến rỗng.</p>
{table("Phương án được phép chọn|Trần giao|Thiếu ít nhất", [[k, r.delivery_cap, r.shortfall] for k, r in zip(["5AC.15 và 5AC.16", "Thêm bản trước học", "Thêm cả bản sau học"], ac("tour_ceiling").itertuples())])}
<aside>Với chi phí c = (−fill, mana, rỗng), giới hạn b và giá p ≥ 0, tổng giao ≤ p·b + tổng các giá trị lớn nhất của (giao − p·c) ở từng ca. Cả ba giá đều bằng 0 trong phép thử này. Chỉ cần cộng mức giao cao nhất từng ca cũng cho trần 21.857 điểm.</aside>
<p>Khoảng thiếu ít nhất 701 điểm chỉ áp dụng cho bốn phương án trên nhóm phát triển. Đội vẫn có thể tìm hành trình mới bằng cách ghép hoặc chuyển việc sau khi quan sát lửa. Bộ chọn trực tuyến không được đọc kết quả tương lai.</p>
<p>{link("experiments/dispatch_ceiling_p5ac.py", "Cách tính")} · {link("results/p5ac_tour_ceiling.csv", "Dữ liệu giới hạn")}</p>""",
)
page(
    "Phụ lục 63 · 5AC.17",
    "Hai chế độ trong 120 kho độc lập",
    f"""
<p>Kho 983000–983119, mỗi khoảng cách có 20 kho. Mỗi chính sách chạy 240 ca với cùng đơn hàng, quỹ đạo năm người và diễn biến lửa. Mười kho dùng mạng 260 đầu vào. Trong 110 kho còn lại, mười ca chỉ lấy kích hoạt kiểm tra kệ gần lối về.</p>
{table6(totals17)}
<p class="fine">Cột cạn đếm xe chạm 0 mana. Riêng kho 983011, một xe 5O còn 0,5 mana và dừng vì không đủ 1 mana cho nhịp mới. Xe hết khả năng di chuyển bên ngoài cửa không được trở lại hàng chờ sạc. 5AC.17 không có xe nào dưới 108 mana.</p>
<h2>Giá trị giao trên 100 mana</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows17("fresh", k).iterrows()])}
<p>So với 5AC.16, ca chỉ lấy giảm 18 điểm giao. Ca hỗn hợp tăng 61 điểm, giảm hai kiện fill. Điểm chung = giao + 20 × fill − 0,1 × mana − 100 × số xe cháy. 5AC.17 cao hơn 5AC.16 đúng 13,2 điểm.</p>
<aside>53 trong 60 lần chuyển việc giúp xe nhận giao thành công. 1.946 điểm này đã tính trong tổng giao. Có 3.438 nhịp tăng tốc và 151 lần đổi đường tránh người. <a href="{BASE}cadence.html?version=17&amp;seed=983000&amp;tick=7">Xem chuyển việc ở nhịp 7</a>.</aside>""",
)
page(
    "Phụ lục 64 · 5AC.17",
    "Khoảng cách nào còn hụt nhiều nhất?",
    f"""
<p>Mỗi ô là 5AC.17 trừ mốc ghi ở đầu cột. Số âm ở cột rỗng và mana là tiết kiệm. Cột giao và fill cần dương để vượt mục tiêu.</p>
{table("Ô|Ca|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Điểm − 5AB", list(gaps6(last17, "5AC.17")))}
<p>Ở 15 ô, khoảng thiếu giao lớn nhất là 551 điểm. Hai nhóm 15 và 17 ô hụt tổng cộng 23 kiện fill. Các nhóm còn lại bù được 16 kiện. Không nhóm nào vượt 5O về giao.</p>
<h2>Chênh lệch trung bình mỗi kho · Khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats17)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ trong cùng cụm. Ba cột cuối đếm kho có kết quả cao hơn, bằng và thấp hơn mốc. Giao bằng 5AC.16 tại 114 kho. Khoảng tin cậy của mức tăng giao so với 5AC.16 và mức giảm mana so với 5AB đều chứa 0.</p>
<aside>Giảm chuyến rỗng so với 5AB có bằng chứng rõ hơn. Nên thử phối hợp lại ngay khi xe vừa fill hoặc mất mục tiêu, ưu tiên nhóm 15 và 17 ô. Kết quả an toàn trong mẫu chưa bảo đảm cho mọi kho mới.</aside>
<p>{link("results/p5ac_tour_fresh_selected.csv", "Từng lượt")} · {link("results/p5ac_tour_paired.csv", "Khoảng tin cậy")} · <a href="{BASE}charts.html#chi-phi-ghep-don">Dashboard</a></p>""",
)
page(
    "Phụ lục 65 · 5AC.18",
    "Chọn xe bằng chi phí tăng thêm",
    f"""
<p class="lead">R1 vừa fill xong và có thể lấy thêm một kiện. R2 vẫn bận nhưng sắp tới cùng dãy kệ. Quyết định cần tính quãng đường mà mỗi xe phải đi thêm so với về cửa ngay sau việc hiện tại.</p>
<h2>Ước lượng từ vị trí xe sắp rảnh</h2>
<p>Với xe i, gọi A là vị trí kết thúc việc, B là mặt kệ lấy hàng và C là cửa. Chi phí E gồm bước đi và góc xoay, giữ hướng cuối đoạn trước khi bắt đầu đoạn kế tiếp. Phần tăng ΔEᵢ = E(A,B) + thời gian nâng + E(B,C) − E(A,C).</p>
<p>Chỉ xét xe dự kiến rảnh trong sáu nhịp, còn chỗ, đủ pin dự phòng và chưa bị thu về hoặc gọi sạc. Thời gian đi s bước thông thoáng là ⌈2s/3⌉. Xe kiểm tra biên lửa, thời gian phục vụ và cả đường qua kệ có thể bùng trước khi chấm đơn.</p>
<aside>Trong ca hỗn hợp, nếu xe đang xét cần thêm ít nhất 7 mana, xe khác tiết kiệm hơn 5 mana, biên còn ít nhất 6 nhịp và mặt kệ cách lửa ít nhất 5 ô, giảm điểm nhận ngay theo mức tiết kiệm. Xe nhận vẫn phải qua bước kiểm tra lợi ích ròng của 5AB. Xe chỉ chuyển quyền lấy kiện chưa nhặt.</aside>
<h2>Huấn luyện và chọn trọng số</h2>
<p>Ba mạng Double-DQN cùng học trong 512 tập, kho 991000–991511. Mạng phân công khởi tạo từ 252 đầu vào của 5AC.15, thêm tám biến về chi phí, thời gian, dự phòng và lợi ích đơn gần. Mỗi mốc kiểm tra 64 kho 992000–992063 ở cả hai chế độ.</p>
{table("Tập|Giao|Fill|Rỗng|Mana|Cháy", [[i, *r] for i, r in ac("peer_validation").groupby("episode")[["delivered", "fills", "empty_returns", "mana_used", "burned"]].sum().iterrows()])}
<p>Cả bốn mốc gặp cùng sự cố. Chọn tập 128 theo điểm giao + 40 × fill − 0,87 × mana − 17 × rỗng. {link("src/planners/rl_dqn/peer_cost.py", "Chấm đơn")} · {link("experiments/train_peer_p5ac.py", "Huấn luyện")}</p>""",
)
page(
    "Phụ lục 66 · 5AC.18",
    "Ba quyết định từng làm mất xe",
    f"""
<p>Ba ca sau nằm trong nhóm xác thực hoặc hồi quy. Mỗi liên kết mở cùng kho trước và sau sửa. Vị trí người, hàng và diễn biến lửa giống nhau giữa hai bên.</p>
<h2>Kho 903034 · Có nên lấy kiện thứ ba?</h2>
<p>Nhịp 23, R2 có hai kiện tổng giá trị 62 điểm và đang ở phía nam đám cháy. Lấy thêm kiện 16 điểm khiến R2 mất đường về ở nhịp 45. Bản sửa trả R2 về sau kiện thứ hai, tăng tổng giao từ 50 lên 112 điểm, giảm 5,5 mana. <a href="{BASE}cadence.html?version=reserve&amp;seed=903034&amp;mode=pick&amp;tick=23">Xem nhịp 23</a>.</p>
<h2>Kho 973045 · Xuất lại sau khi kệ đã bùng</h2>
<p>Nhịp 12, ba kệ cùng cháy. R1 được cử đi fill ở phía tây rồi kẹt gần hàng trên cùng và cháy ở nhịp 51. Từ nhịp 8, khi cụm kệ đã cháy, đội từ chối xuất mới tới điểm có đường về từ 14 bước. Vẫn fill được hai kiện, năng lượng giảm từ 119,5 xuống 64 mana. <a href="{BASE}cadence.html?version=reserve&amp;seed=973045&amp;tick=12">Xem nhịp 12</a>.</p>
<h2>Kho 992063 · Kệ gần mép phải</h2>
<p>Sau khi fill ở nhịp 7, R1 nhận đơn 42 điểm phía nam. Nhịp 33, ba kệ bùng làm hẹp lối về. Xe cháy ở nhịp 45. Khi kiểm tra lại thời gian qua hàng kệ trước đơn dài, đội giữ bốn fill và giảm 47,5 mana. <a href="{BASE}cadence.html?version=reserve&amp;seed=992063&amp;tick=7">Xem nhịp 7</a>.</p>
<aside>G là khoảng cách ban đầu từ lửa tới kệ nguy hiểm gần nhất, D là khoảng cách ngang từ kệ đang xét tới mép phải. Với đơn dài có biên thấp, thời điểm qua hàng kệ cộng hai nhịp dự phòng phải không vượt 3,7(G − 1) + 3,45 × max(0, D − 2). Đây là dự báo theo vị trí ban đầu và trạng thái hiện tại.</aside>
<p>Với xe đã mang hàng từ nhịp 18, nếu lửa cách mép phải tối đa sáu ô, đội kiểm tra thêm thời gian vượt hàng lửa, tính cả nhịp nhường xe khác. {link("tests/test_peer_p5ac.py", "Kiểm thử từng ca")}</p>""",
)
page(
    "Phụ lục 67 · 5AC.18",
    "Tách tác động của học và nhường đơn",
    f"""
<p>Ở 240 kho phát triển, mỗi phương án chạy 480 ca. Bản tắt dự báo vẫn có thể chuyển việc theo 5AB. Bản bật ước lượng cả chi phí của xe khác sau khi hoàn thành nhiệm vụ. Các hàng dưới sử dụng cùng quy tắc đường về trước sửa.</p>
{table("Cấu hình|Giao|Fill|Rỗng|Mana|Chuyển|Đã giao", [[title, *ac("peer_" + k)[["delivered", "fills", "empty_returns", "mana_used", "transfers", "fulfilled"]].sum()] for title, k in [("Trước học", "warm"), ("Học, tắt dự báo", "solo"), ("Học, bật dự báo", "after")]])}
<p>Giữ nguyên trọng số rồi bật dự báo thay đổi kết quả 32 ca hỗn hợp. Đội chuyển ít hơn 28 lần, giao thêm 13 điểm và fill thêm 3 kiện. Tiết kiệm 249 mana nhưng tăng 2 chuyến rỗng. Các chỉ tiêu này không đổi trong chế độ chỉ lấy.</p>
<aside>So với trước học, bản học bật dự báo giảm 205 điểm giao, tăng 6 fill và dùng thêm 144 mana. Không thể quy toàn bộ lợi thế so với 5AC.17 cho việc học lại trọng số.</aside>
<h2>Kiểm tra trên 1.800 kho đã biết</h2>
{table("Kiểm tra lối về|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows18(k).loc["5AC.18", ["delivered", "fills", "empty_returns", "mana_used", "burned"]]] for title, k in [("Trước sửa", "known"), ("Áp dụng rộng", "reserve"), ("Theo vị trí", "release")]])}
<p>Quy tắc theo vị trí giữ thêm 4.479 điểm giao và 14 fill so với bản áp dụng rộng, dùng thêm 2.565 mana. Cả 6.816 chuyến của bản theo vị trí về cửa, thấp nhất còn 104 mana. So với 5O còn thiếu 29.254 điểm, vượt 5S 84 fill, giảm 226 chuyến rỗng và 9.336,5 mana so với 5AB.</p>
<p>{link("results/p5ac_peer_effects.csv", "Thay đổi theo chế độ")} · {link("results/p5ac_peer_release.csv", "Từng lượt chạy lại")} · {link("results/p5ac_peer_release_events.csv", "Chuyển giao")}</p>""",
)
page(
    "Phụ lục 68 · 5AC.18",
    "Hai chế độ trên 120 kho độc lập",
    f"""
<p>Kho 993000–993119 chưa dùng để huấn luyện, chọn trọng số hay sửa ba sự cố. Mỗi khoảng cách có 20 kho, mỗi kho chạy hai chế độ. Năm phương án cùng sử dụng một bản đồ, cùng đơn hàng, lửa và năm người di chuyển.</p>
{table6(totals18)}
<h2>Hiệu quả trong từng chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows18("fresh", k).iterrows()])}
<p>Trong 625 điểm giao tăng so với 5AC.17, có 624 điểm từ chế độ chỉ lấy. Chế độ hỗn hợp tăng 1 điểm, thêm 3 fill và tiết kiệm 114 mana. So với 5AB, chế độ chỉ lấy tiết kiệm 11,5 mana nhưng lấy kèm fill tốn thêm 634,5 mana.</p>
<aside>Tổng 16.866 mana gồm 11.527 nhịp hoạt động, 3.805 mana tăng thêm do tăng tốc và 1.534 mana xoay. Ở nhịp tăng tốc xe trả tổng cộng 2 mana trước khi tính xoay. Đội đổi hướng tránh người 135 lần, hoàn tất 44/56 lần chuyển việc. 1.453 điểm từ chuyển việc đã tính trong tổng giao.</aside>
<p><a href="{BASE}cadence.html?version=18&amp;seed=993006&amp;tick=15">R1 chuyển việc cho R2 ở nhịp 15</a> · {link("results/p5ac_peer_fresh_events.csv", "Sổ chuyển giao")}</p>""",
)
page(
    "Phụ lục 69 · 5AC.18",
    "Vì sao lửa xa hơn vẫn hụt điểm giao?",
    f"""
<p>Hiệu số bằng 5AC.18 trừ mốc ghi ở đầu cột. Số âm ở cột rỗng và mana là tiết kiệm. Giao và fill cần dương để vượt mục tiêu.</p>
{table("Ô|Ca|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Điểm − 5AB", list(gaps6(last18, "5AC.18")))}
<p>Ở 18 ô, đội hụt 587 điểm khi chỉ lấy và 444 khi lấy kèm fill. Chỉ hai kho 993053 và 993095 chiếm 615 điểm chênh lệch. Trong ca chỉ lấy tại <a href="{BASE}cadence.html?version=18&amp;ref=5O&amp;seed=993053&amp;mode=pick&amp;tick=28">993053</a>, 5AC.18 giữ xe ở cửa, còn 5O giao 206 điểm với 243 mana. Tại <a href="{BASE}cadence.html?version=18&amp;ref=5O&amp;seed=993095&amp;mode=pick&amp;tick=25">993095</a>, hai chuyến của 5AC.18 giao 101 điểm, ba chuyến của 5O giao 223 điểm.</p>
<h2>Chênh lệch trung bình mỗi kho · Khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats18)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ trong cùng cụm. Ba cột cuối đếm số kho có kết quả cao hơn, bằng và thấp hơn mốc. Khoảng của fill so với 5S và mana so với 5AB còn chứa 0.</p>
<aside>Muốn vừa tăng giao vừa tiết kiệm mana cần ưu tiên ghép đơn dọc đường về, đặc biệt ở 18 ô. Tại 14 ô, nên kiểm tra riêng những chuyến fill không có hàng lấy kèm. Kết quả an toàn chỉ áp dụng cho các lượt đã chạy.</aside>
<p>{link("results/p5ac_peer_fresh.csv", "Từng lượt")} · {link("results/p5ac_peer_paired.csv", "Khoảng tin cậy")} · <a href="{BASE}charts.html#chi-phi-chuyen-viec">Dashboard</a></p>""",
)
page(
    "Phụ lục 70 · 5AC.19",
    "Học từ những chuyến quay lại cửa",
    f"""
<p class="lead">Một chuyến bắt đầu khi xe rời ô cửa. Nếu xe về mà chưa giao hàng và chưa fill, chuyến đó được tính là tay không. Xe đứng nhường đường ngay cửa chưa được tính là xuất phát.</p>
<h2>Dự báo trước khi xuất xe</h2>
<p>Giữ ba mạng Double-DQN của 5AC.18. Bổ sung 72 cây quyết định học tăng cường theo gradient, sâu tối đa ba mức. Mỗi cây sửa sai số của các cây trước. Đầu vào gồm vị trí lửa và kệ, khoảng cách trên tuyến, thời gian còn lại, số xe lân cận, giá trị hàng và số điểm ghé dự kiến.</p>
<p>Xác suất p = 1 / (1 + exp(−s)), với s bằng log tỷ số hai lớp trong tập học cộng tổng điểm lá của 72 cây sau khi nhân hệ số 0,08. Mô hình học từ những chuyến đã xuất. Với đơn từng bị từ chối, xác suất là ước lượng ngoại suy.</p>
{table("Nhóm|Kho|Chuyến|Rỗng|AUC|Brier|Mốc cố định", [[name, count, r.trips, r.empty, num(r.auc * 100) + "%", num(r.brier * 100) + "%", num(r.constant_brier * 100) + "%"] for name, count, r in zip(["Học", "Xác thực"], [1200, 240], ac("departure_fit").itertuples())])}
<p>Brier là trung bình bình phương sai số giữa p và nhãn 0 hoặc 1. Cột cuối dùng cùng tỷ lệ rỗng của tập học cho mọi chuyến. Brier càng thấp càng tốt. AUC đo khả năng xếp hạng một chuyến rỗng cao hơn một chuyến có hàng hoặc fill.</p>
<aside>Khi p ≥ 44% cho đơn fill ở cửa, đội hạ điểm ứng viên xuống tối đa −120. Xe có thể chờ hoặc nhận đơn khác. Các kiểm tra lửa, pin, người, tránh xe và lợi ích ròng khi nhường việc vẫn áp dụng.</aside>
<p>{link("experiments/label_departures_p5ac.py", "Gắn nhãn")} · {link("results/p5ac_departures.csv", "5.415 chuyến")} · {link("src/planners/rl_dqn/departure.py", "Bộ dự báo")}</p>""",
)
page(
    "Phụ lục 71 · 5AC.19",
    "Mất xe khi đổi sang một đơn khác",
    f"""
<p>Trên 240 kho phát triển riêng, xét ba cấu hình trước khi sửa. Cấu hình mở rộng ưu tiên ghép đơn sớm. Cấu hình tiết kiệm siết ngưỡng và hạ điểm chuyến đi xa chỉ để lấy một kiện.</p>
{table("Cấu hình · 480 ca|Giao|Fill|Rỗng|Mana", [["5AC.18", 19366, 669, 79, 33279], ["Lọc cả hai chế độ", 19205, 663, 53, 32543], ["Mở rộng", 19060, 668, 54, 32850], ["Tiết kiệm", 18555, 660, 40, 31875], ["Chỉ lọc ca có fill", 19434, 663, 52, 32649]])}
<p>Lọc cả hai chế độ làm mất 229 điểm ở nhóm chỉ lấy. Vì vậy nhóm này dùng lại 5AC.18. Trên nhóm lấy kèm fill, lọc đơn giúp tăng 68 điểm và tiết kiệm 630 mana.</p>
<h2>Kho 933067 · Hành lang phía bắc</h2>
<p>Ở nhịp 1, xác suất rỗng cho đơn tại (4, 111, 3) khoảng 74%. Sau khi giảm điểm đơn đó, R3 được cử tới (5, 107, 1). Xe fill ở nhịp 15. Lửa đến (1, 113) ở nhịp 23 và lan tới (0, 113) ở nhịp 25 khi xe đang quay về. Kệ chỉ bùng ở nhịp 54.</p>
<aside>Nếu nguồn cháy ban đầu cách mép bắc tối đa 6 ô và mép đông tối đa 8 ô, giữ cách phân công của 5AC.18. Trong kho trên, cả ba xe về cửa với hai kiện fill, thay vì mất một xe sau khi fill ba kiện.</aside>
<h2>Kiểm tra trên 1.920 kho đã biết</h2>
{table("Phiên bản|Giao|Fill|Rỗng|Mana|Cháy", [["5AC.18", 144354, 5195, 658, 257138, 0], ["Trước sửa", 144532, 5204, 457, 254784, 1], ["5AC.19", 144532, 5202, 478, 254920, 0]])}
<p>Đối chiếu theo vị trí ban đầu, dùng lại kết quả đã chạy nếu quyết định không đổi. Nhóm này có cả kho dùng để học. Cả 7.122 chuyến về cửa, pin thấp nhất 104 mana.</p>
<p>{link("results/p5ac_departure_dev.csv", "Các cấu hình")} · {link("results/p5ac_departure_regression.csv", "Trước sửa")} · {link("results/p5ac_departure_selected.csv", "Sau sửa")}</p>""",
)
page(
    "Phụ lục 72 · 5AC.19",
    "Năm đội chạy trên cùng 120 kho mới",
    f"""
<p>Kho 1003000–1003119 độc lập với dữ liệu huấn luyện, xác thực, phát triển và sửa sự cố. Có 20 kho ở mỗi khoảng cách 13–18 ô. Mỗi bản chạy đủ hai chế độ với cùng đơn, lửa và năm người.</p>
{table6(totals19)}
<h2>Hiệu quả trong từng chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows19(k).iterrows()])}
<p>So với 5AC.18, đội giảm 9 chuyến rỗng và 122 mana, tăng 2 fill và mất 1 điểm giao. Toàn bộ thay đổi đến từ chế độ lấy kèm fill. Ở <a href="{BASE}cadence.html?version=19&amp;seed=1003021&amp;ref=5AC.18&amp;tick=8">kho 1003021</a>, cùng fill hai kiện, đội tránh hai chuyến rỗng và giảm chi phí từ 96 xuống 47 mana.</p>
<aside>15.211 mana gồm 10.397 nhịp hoạt động, 3.450 mana tăng thêm do tăng tốc và 1.364 mana xoay. Đội đổi hướng tránh người 126 lần, hoàn tất 44/48 lượt chuyển việc. 1.389 điểm từ chuyển việc đã nằm trong điểm giao.</aside>
<p>{link("results/p5ac_departure_fresh.csv", "Từng ca")} · {link("results/p5ac_departure_events.csv", "Chuyển việc")} · <a href="{BASE}charts.html#du-bao-tay-khong">Dashboard</a></p>""",
)
page(
    "Phụ lục 73 · 5AC.19",
    "Tiết kiệm mana có làm giảm điểm giao?",
    f"""
<p>Hiệu số bằng 5AC.19 trừ mốc ghi ở đầu cột. Số âm ở cột rỗng và mana là có lợi. Điểm giao chỉ thay đổi so với 5AC.18 ở hai trong số 120 kho.</p>
{table("Ô|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", [[gap, *[d.loc["5AC.19", col] - d.loc[ref, col] for col, ref in zip(fields[:5], ["5O", "5S", "5AB", "5AB", "5AB"])]] for gap in range(13, 19) for d in [rows19(gap=str(gap))]])}
<p>Ở <a href="{BASE}cadence.html?version=19&amp;seed=1003053&amp;ref=5AC.18&amp;tick=8">kho 1003053</a>, đội giao thêm 24 điểm với 5 mana tăng thêm. Ở <a href="{BASE}cadence.html?version=19&amp;seed=1003084&amp;ref=5AC.18&amp;tick=8">kho 1003084</a>, đội tiết kiệm 31 mana nhưng mất 25 điểm giao. Mỗi ca giữ nguyên số kiện fill.</p>
<h2>Chênh lệch trung bình mỗi kho · Khoảng tin cậy 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats19)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ cả hai chế độ cùng nhau. Ba cột cuối đếm số kho có kết quả cao hơn, bằng và thấp hơn mốc. Khoảng của mana so với 5AB và fill so với 5S đều chứa 0.</p>
<aside>Đội đã giảm chuyến rỗng trên mẫu này. Chỉ lọc đơn tại cửa chưa giải quyết được thiếu hụt giá trị giao. Nên kiểm tra xe còn chỗ có thể nhận đơn nào trên đường về, nhất là khi lửa cách cửa 16 ô. Kết quả an toàn chỉ áp dụng cho các ca đã chạy.</aside>
<p>{link("results/p5ac_departure_paired.csv", "Khoảng tin cậy")} · {link("results/p5ac_departure_comparison.csv", "Thống kê theo khoảng cách")}</p>""",
)
page(
    "Phụ lục 74 · 5AC.20",
    "Học cách chọn đơn trước khi rời cửa",
    f"""
<p class="lead">Khi xe đầu định chờ, chưa có xe khác hoạt động và ca chỉ lấy vừa bắt đầu (nhịp 0–4), đội xét thêm các việc có thể ghép. Tránh đổi quyết định nếu lửa đồng thời cách mép bắc tối đa 6 ô và mép đông tối đa 8 ô.</p>
<h2>Giá trị và thời gian dự phòng</h2>
<p>Gọi V là giá trị kiện đầu cộng 83% giá trị các kiện dự kiến lấy tiếp, C là năng lượng dự kiến cộng phần đi vòng dương, p là xác suất về rỗng của 5AC.19. Chỉ xét đơn có phần ghép, dư ít nhất 3 nhịp, cách lửa ít nhất 5 ô, p &lt; 27% và V ≥ 0,55 C. Điểm đề nghị bằng điểm chờ + 1 + 0,1 V (1 − p).</p>
<p>Trên 2.040 kho đã biết, chỉ đổi quy tắc này giúp tăng 3.182 điểm giao nhưng tốn thêm 5.811 mana và tăng 10 chuyến rỗng. Mạng phân công vì vậy nhận thêm tám biến về rủi ro, năng lượng, giá trị và chuyển việc, nâng tổng lên 268.</p>
<h2>Huấn luyện lại ba mạng Double-DQN</h2>
<p>Khởi tạo từ 5AC.18, đặt trọng số tám biến mới bằng 0. Học 512 tập, xác thực mỗi 128 tập trên 64 kho khác ở cả hai chế độ. Có một xe cháy khi thăm dò. Ưu tiên ít sự cố, sau đó tối đa hóa giao + 37 × fill − 0,92 × mana − 17 × rỗng. Chọn tập 512.</p>
{table("240 kho phát triển|Giao|Fill|Rỗng|Mana", [[name, *rows20(cohort=k).loc["5AC.20", fields[:4]]] for name, k in [("Trước học", "warm"), ("Sau học", "after")]])}
<p>Huấn luyện giúp tăng 276 điểm và giảm 194 mana nhưng mất 13 fill. Trong ca có fill, giữ mạng sạc cũ để giảm mức mất fill. Ở góc hẹp (bắc ≤ 7, đông ≤ 8), ca có fill giữ cả ba mạng và cách phân công của 5AC.19.</p>
<aside>Thử quy hoạch tuyến tính với ngân sách 33.557 mana và ít nhất 653 fill. Cho phép chia nhỏ chuyến và ghép tối đa ba lượt lấy cho 38.387,25 điểm. Mô hình chỉ xét đơn đầu ca, bỏ qua người, thời gian và lửa lan. Con số này chỉ dùng để khảo sát tiềm năng.</aside>
<p>{link("experiments/train_launch_p5ac.py", "Huấn luyện")} · {link("src/planners/rl_dqn/launch_bundle.py", "Quy tắc")} · {link("results/p5ac_launch_relaxation.csv", "Quy hoạch tuyến tính")}</p>""",
)
page(
    "Phụ lục 75 · 5AC.20",
    "Qua làn người đi bộ trước khi lửa tới",
    f"""
<p>Hai xe mất trong 2.040 kho đã biết. Sau khi giữ cách phân công cũ ở góc hẹp, đội an toàn trên nhóm đó. Ở 120 kho tiếp theo, cả 5AC.19 và bản thử đều mất hai xe. Vì đã phân tích các ca này, nhóm 120 kho được đưa vào tập phát triển.</p>
<h2>Năm ca trước và sau khi sửa</h2>
{table("Kho · xem lại|Sự cố|Fill|Mana", [[f'<a href="{BASE}cadence.html?version=north&amp;seed={seed}&amp;tick={tick}">{seed}</a>', why, fill, mana] for seed, tick, why, fill, mana in [(894013, 5, "R1 nhận thêm đơn sau fill", "3 → 2", "134,5 → 44"), (933067, 2, "R3 đổi sang kệ tây", "3 → 2", "89 → 82"), (1013067, 1, "R2 chậm khi nhường đường", "0 → 0", "254,5 → 60"), (1013101, 2, "R3 fill xong, lối về bị chặn", "3 → 2", "168,5 → 93"), (923114, 1, "R2 đổi tuyến vì lọc quá rộng", "3 → 3", "172 → 132")]])}
<p>Mỗi hàng đối chiếu bản gặp sự cố với bản cuối, từ một xe cháy xuống không xe cháy. Kho 1013067 vẫn giao được 43 điểm sau khi bỏ chuyến dài. Kho 923114 cho thấy loại một đơn có thể khiến xe chọn tuyến nguy hiểm hơn.</p>
<h2>Giữ ba nhịp cho việc nhường đường</h2>
<p>Xét điểm phục vụ ở hàng 0–3, phía tây và không thấp hơn nguồn lửa, cách cửa theo đường đi ít nhất 19 ô. Lửa ban đầu cách mép bắc y ≤ 7 ô, cách mép đông e ô. Đặt T(d) = ⌈2d/3⌉. Ước lượng nhịp qua lối bắc bằng nhịp hiện tại + T(quãng còn đi) + thời gian nâng còn lại + T(đường về) − T(max(0, e − 2)).</p>
<p>Nếu ước lượng cộng 3 vượt 3,9y, xe bỏ ứng viên hoặc quay về sớm. Đây là ngưỡng kinh nghiệm. Xe vẫn kiểm tra lại khi di chuyển vì người đi bộ có thể làm xe lỡ nhịp tăng tốc.</p>
<aside>Trên 2.160 kho đã dùng để phát triển, 8.060 chuyến về cửa, pin thấp nhất 104 mana. Đội tăng 3.043 điểm giao so với 5AC.19, giảm 26 fill, tăng 7 chuyến rỗng và 4.028 mana.</aside>
<p>{link("results/p5ac_launch_pilot.csv", "Đợt phát hiện sự cố")} · {link("results/p5ac_launch_north.csv", "Lọc rộng")} · {link("results/p5ac_launch_focus.csv", "Lọc sát làn")}</p>""",
)
page(
    "Phụ lục 76 · 5AC.20",
    "Kết quả trên 120 kho độc lập",
    f"""
<p>Kho 1023000–1023119 chưa dùng để học hoặc sửa luật. Mỗi khoảng cách có 20 kho, mỗi kho chạy cả hai chế độ với cùng đơn hàng, lửa và năm người. 5O, 5S và 5AB giữ cách di chuyển cũ. Hai bản 5AC cùng có tăng tốc 1,5×.</p>
{table6(totals20)}
<h2>Hiệu quả theo chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows20(k).iterrows()])}
<p>So với 5AC.19, chế độ chỉ lấy tăng 228 điểm giao nhưng tốn thêm 615 mana và 2 chuyến rỗng. Khi lấy kèm fill, đội tăng 3 fill, giảm 1 chuyến rỗng và 76 mana, đồng thời mất 55 điểm giao.</p>
<aside>15.769 mana gồm 10.758 nhịp hoạt động, 3.557 mana tăng thêm do tăng tốc và 1.454 mana xoay. Xe đổi hướng tránh người 134 lần và hoàn tất 38/44 lượt chuyển việc. 1.177 điểm thu được từ chuyển việc đã nằm trong tổng giao.</aside>
<p>{link("results/p5ac_launch_fresh.csv", "1.200 ca")} · {link("results/p5ac_launch_events.csv", "Chuyển việc")} · <a href="{BASE}cadence.html?version=20">So sánh cùng nhịp</a></p>""",
)
page(
    "Phụ lục 77 · 5AC.20",
    "Lửa cách cửa bao xa thì khó ghép đơn?",
    f"""
<p>Mỗi hàng gộp 40 ca của mỗi bản. Hiệu số bằng kết quả 5AC.20 trừ mốc ở đầu cột. Giá trị âm ở hai cột rỗng và mana thể hiện mức tiết kiệm.</p>
{table("Ô|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", [[gap, *[d.loc["5AC.20", col] - d.loc[ref, col] for col, ref in zip(fields[:5], ["5O", "5S", "5AB", "5AB", "5AB"])]] for gap in range(13, 19) for d in [rows20(gap=str(gap))]])}
<p>Ở khoảng cách 13 và 14 ô, đội tăng tổng cộng 7 fill so với 5S nhưng dùng thêm 635,5 mana so với 5AB. Ở 15 ô, đội tiết kiệm 57,5 mana nhưng kém 5O tới 498 điểm giao và kém 5S 6 kiện fill.</p>
<h2>Trung bình mỗi kho sau sửa · Khoảng mô tả 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats20)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ cùng nhau. Ba cột cuối đếm số kho cao hơn, bằng và thấp hơn đối chứng. Có 103 kho không đổi điểm giao so với 5AC.19. Khoảng tin cậy của chênh lệch giao so với bản này vẫn chứa 0.</p>
<aside>Trên mẫu này, mức giảm chuyến rỗng so với 5AB rõ hơn mức giảm mana. Khoảng chênh lệch giao so với 5O nằm hoàn toàn dưới 0. Cần thử ghép đơn có đường về trùng nhau để giảm quãng đi trống. Chưa thể suy rộng kết quả an toàn ra mọi kho.</aside>
<p>{link("results/p5ac_launch_paired.csv", "Khoảng tin cậy")} · {link("results/p5ac_launch_comparison.csv", "Theo khoảng cách")} · <a href="{BASE}charts.html#xuat-xe-ghep-don">Dashboard</a></p>""",
)
page(
    "Phụ lục 78 · 5AC.21",
    "Khi nào xe có thể lấy thêm một kiện?",
    f"""
<p class="lead">Giữ các trọng số Double-DQN của 5AC.20. Đợt này thay đổi cách xét đơn đủ điều kiện, điểm ghép đơn và xử lý thu hồi. Không huấn luyện lại mạng.</p>
<h2>Kiểm tra tuyến bị từ chối</h2>
<p>Với T(d) = ⌈2d/3⌉, tính số nhịp đến kệ và nâng hàng. Với mỗi ô đường về, ước lượng thời gian lửa tới từ mặt lửa đang thấy và từ các kệ dễ cháy chưa bùng. Đi ngược từ cửa theo các lớp khoảng cách BFS. Tại mỗi ô lấy thời hạn nhỏ hơn giữa lúc lửa tới và thời hạn tốt nhất của ô kế tiếp trừ thời gian di chuyển.</p>
<p>Để mở lại đơn mới, kiểm tra cả lượt đi và về, chừa ít nhất hai nhịp ở mỗi điểm trên đường đi. Khi đang làm dở, yêu cầu còn ít nhất một nhịp dự phòng cho đường về. Các ngưỡng ước lượng có thể sai do người đi bộ hoặc lửa lan nhanh.</p>
<h2>Ra quyết định ở cửa và trên đường về</h2>
<p>Ở đầu ca chỉ lấy, nếu xác suất tay không p dưới 27% và đủ thời gian, so sánh chờ với (1 − p) × (giá trị đầu + 0,84 × giá trị ghép) − 0,75 × chi phí. Đơn với p từ 42% bị giảm điểm khi xét xuất xe. Khi đang về, xét thêm giá trị đơn mới cộng 35% phần ghép trừ 64% chi phí tăng thêm. Chuyển việc vẫn cần vượt kiểm tra lợi ích ròng.</p>
{table("2.280 kho đã biết|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows21(cohort=k).loc["5AC.21", fields[:4] + ["burned"]]] for title, k in [("Mở tuyến", "expanded"), ("Siết hạn qua lối", "limited"), ("Dự phòng nhường đường", "selected")]])}
<aside>Hai ca vẫn mất xe sau khi siết hạn vì đơn đã được bộ lọc cũ chấp nhận. Trong 252 ca chỉ lấy có đơn xa sát làn phía bắc, đội dùng lại cách phân công 5AC.20. Cả 8.436 chuyến về cửa trên bộ này.</aside>
<p>{link("src/planners/rl_dqn/passage_recovery.py", "Quy tắc chấm điểm")} · {link("experiments/select_recovery_p5ac.py", "Chọn bộ điều phối")} · <a href="{BASE}cadence.html?version=recall&amp;seed=933094&amp;tick=1">Xem xe thứ hai</a></p>""",
)

page(
    "Phụ lục 79 · 5AC.21",
    "Ba đợt phát hiện mất đường về",
    f"""
<p>Ba nhóm dưới đây ban đầu dùng để đánh giá. Sau khi phân tích lỗi, cả ba được chuyển sang phát triển. Các lần kiểm tra lại có kho trùng nhau nên không cộng số ca.</p>
{table("Nhóm thử trước sửa|Kho|Giao|Fill|Rỗng|Mana|Cháy", [[title, count, *rows21(cohort=k).loc["5AC.21", fields[:4] + ["burned"]]] for title, count, k in [("Kẹt lối bắc", 120, "pilot"), ("Giao lại đơn", 240, "review"), ("Kệ sát cửa", 240, "stress")]])}
<h2>Chậm khi đi qua hai làn người đi bộ</h2>
<p>Ở <a href="{BASE}cadence.html?version=recall&amp;seed=1033003&amp;tick=29">kho 1033003</a>, xe mất 29 nhịp mới lấy được kiện đầu, nhận thêm đơn rồi mất đường về. Khi lửa nằm cách mép đông tối đa 6 ô và có việc xa sát làn phía bắc, ca chỉ lấy giữ phân công cũ.</p>
<h2>Khóa đơn ngay khi thu hồi</h2>
<p>Ở <a href="{BASE}cadence.html?version=recall&amp;seed=1043149&amp;tick=4">kho 1043149</a>, R1 bị gọi về vì lửa ở nhịp 4. R2 nhận ngay đơn đó và cháy ở nhịp 74. Nếu lửa cách mép bắc tối đa 7 ô và mép đông tối đa 8 ô, bộ điều phối khóa đơn bị thu hồi trong phần còn lại của ca. Ca này giảm từ 118 xuống 22 mana, không giao được hàng.</p>
<h2>Lửa dây chuyền chặn nhiều xe</h2>
<p>Ở <a href="{BASE}cadence.html?version=recall&amp;seed=1053045&amp;tick=24">kho 1053045</a>, ba kệ gần lối đông bùng ở nhịp 24. Cả ba xe cùng mất đường về. Với kệ sát cửa, đội so sánh thời điểm qua lối đông cộng hai nhịp với 3,1 × (khoảng cách ban đầu từ lửa đến kệ gần nhất − 1). Sau sửa, ca này chỉ fill một kiện, không giao điểm nào và không mất xe.</p>
<aside>Trên 2.880 kho đã biết sau sửa, 9.952 chuyến về cửa. Đội giao 206.904 điểm và fill 7.090 kiện, dùng 358.372 mana. Bản 5AC.20 giao 221.955 điểm và fill 7.760 kiện nhưng mất 10 xe.</aside>
<p>{link("results/p5ac_recovery_stress.csv", "Trước sửa")} · {link("results/p5ac_recovery_approach.csv", "Sau sửa")} · {link("experiments/approach_recovery_p5ac.py", "Hạn qua lối đông")}</p>""",
)

page(
    "Phụ lục 80 · 5AC.21",
    "Năm đội chạy cùng 240 kho độc lập",
    f"""
<p>Các kho 1063000–1063239 chưa dùng để học hoặc sửa luật. Mỗi khoảng cách 13–18 ô có 40 kho. Cùng đơn, kệ, lửa và năm người cho cả năm đội. Chỉ hai bản 5AC có tăng tốc. Có 2.400 lượt chạy, mỗi bản 480 ca.</p>
{table6(totals21)}
<h2>Hiệu quả từng chế độ</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Giao/100 mana", [[title, name, r.delivered, r.fills, r.empty_returns, r.mana_used, 100 * r.delivered / r.mana_used] for title, k in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows21(k).iterrows()])}
<p>So với 5AB, ca chỉ lấy tăng 809 điểm giao và tiết kiệm 925 mana, nhưng có thêm một chuyến rỗng. Ca lấy kèm fill tăng 830 điểm giao, giảm 47 chuyến rỗng và 2.913 mana nhưng giảm 36 kiện fill.</p>
<aside>29.069 mana gồm 19.818 nhịp hoạt động, 6.550 mana tăng thêm do tăng tốc và 2.701 mana xoay. Robot đổi hướng tránh người 241 lần và hoàn tất 87/97 lượt chuyển việc. 2.739 điểm từ chuyển việc đã nằm trong tổng giao.</aside>
<p>{link("results/p5ac_recovery_fresh.csv", "Dữ liệu từng ca")} · {link("results/p5ac_recovery_events.csv", "Chuyển việc")} · <a href="{BASE}cadence.html?version=21">Phát cùng 5AB</a></p>""",
)

page(
    "Phụ lục 81 · 5AC.21",
    "Lối đông làm giảm bao nhiêu đơn?",
    f"""
<p>Hiệu số bằng 5AC.21 trừ đối chứng. Mỗi hàng gộp 80 ca mỗi bản. Mức âm ở hai cột rỗng và mana là có lợi. Ở 14 ô, đội kém 5O tới 1.599 điểm giao và kém 5S 18 kiện fill.</p>
{table("Ô|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", [[gap, *[d.loc["5AC.21", col] - d.loc[ref, col] for col, ref in zip(fields[:5], ["5O", "5S", "5AB", "5AB", "5AB"])]] for gap in range(13, 19) for d in [rows21(gap=str(gap))]])}
<h2>Đổi riêng điều kiện qua lối đông</h2>
{table("Cùng 240 kho|Giao|Fill|Rỗng|Mana|Cháy", [[title, *rows21(cohort=k).loc["5AC.21", fields[:4] + ["burned"]]] for title, k in [("Bỏ kiểm tra bổ sung", "without"), ("Áp dụng kiểm tra", "fresh")]])}
<p>Điều kiện mới tiết kiệm 3.367 mana nhưng mất 2.676 điểm giao và 49 kiện fill. Cả hai cấu hình đều an toàn trên mẫu này. Cấu hình bỏ kiểm tra từng mất 8 xe trên nhóm kệ sát cửa.</p>
<h2>Trung bình mỗi kho sau sửa · Khoảng mô tả 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats21)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ cùng nhau. Khoảng chênh lệch giao so với 5O và fill so với 5S đều dưới 0. Cần dự báo riêng từng lối đi để tránh từ chối đơn ngắn khi còn đường thoát. Kết quả an toàn chỉ áp dụng cho các ca đã chạy.</p>
<p>{link("results/p5ac_recovery_paired.csv", "Khoảng tin cậy")} · {link("results/p5ac_recovery_without.csv", "Bỏ kiểm tra lối đông")} · <a href="{BASE}charts.html#thu-hoi-don">Dashboard</a></p>""",
)
val22 = ac("clearance_validation").groupby("episode")[fields].sum()
page(
    "Phụ lục 82 · 5AC.22",
    "Từ dự báo tới quyết định xuất xe",
    f"""
<p class="lead">Xe có thể qua vùng nguy hiểm sớm hơn nhiều nhịp so với lúc về cửa. Dùng thời điểm qua vùng đó để xét đơn giúp phân biệt xe sẽ tiếp tục đi trong vùng an toàn với xe còn phải vượt qua lửa.</p>
<h2>Huấn luyện từ 5AC.20</h2>
<p>Ba mạng Double-DQN quyết định số xe, phân công và sạc. Mạng phân công giữ 268 đầu vào cũ và thêm 8 đặc trưng. Chúng đo thời gian qua hai lối, thời gian so với nguy cơ cháy kệ, giá trị chuỗi trên chi phí, cơ hội lấy sau fill, lợi ích sau rủi ro tay không, chênh lệch so với xe khác và độ gần của đơn ở cửa.</p>
<p>Huấn luyện 512 ca từ 1071000 đến 1071511. Mỗi 128 ca, thử trên cùng 64 kho khác ở cả hai chế độ. Mạng trực tuyến chọn hành động kế tiếp, mạng đích ước lượng giá trị. Hệ số chiết khấu 0,97, lô 48 mẫu, đồng bộ sau 80 lần cập nhật.</p>
{table("Mốc|Giao|Fill|Rỗng|Mana|Cháy", [[e, *v[fields[:4] + ["burned"]]] for e, v in val22.iterrows()])}
<p>Cả bốn mốc mất một xe ở cùng kho 1072059. Sau khi xét lỗi, chọn mốc 256 theo giao + 39 × fill − 0,77 × mana − 22 × rỗng. Đây là tiêu chí chọn trọng số. Bảng kết quả độc lập dùng công thức chung của dự án.</p>
<h2>Chính sách dùng khi chạy</h2>
<p>Ở góc hẹp hoặc khi đường phía bắc có ít thời gian dự phòng, đội giữ nhánh điều phối cũ. Mọi nhánh đều kiểm tra lối về. Kết quả cuối phản ánh cả trọng số lẫn quy tắc an toàn.</p>
<p>{link("experiments/train_clearance_p5ac.py", "Mã huấn luyện")} · {link("results/p5ac_clearance_validation.csv", "Từng ca xác thực")}</p>""",
)


def experiment22():
    for title, tag in [
        ("Đường ngắn", "audit"),
        ("Lùi nhiều lần", "outer"),
        ("Lùi tối đa một ô", "safe"),
    ]:
        d = ac("clearance_" + tag)
        assert len(d) == 6368
        yield [title, *d[fields[:4] + ["burned"]].sum()]


page(
    "Phụ lục 83 · 5AC.22",
    "Vì sao lùi một ô lại về sớm hơn?",
    f"""
<p class="lead">Ở kho 1072059, R1 đã fill ở nhịp 9 và lấy kiện 27 điểm ở nhịp 20. Nếu đi về phía bắc từ (14, 112), xe gặp lửa ở (9, 114) tại nhịp 26.</p>
<h2>Qua đầu kệ trước khi rẽ về cửa</h2>
<p>Xe kiểm tra tối đa 8 ô đầu trên đường về. Nếu có ô cách lửa không quá 2, xe thử đi ngang ở hàng hiện tại hoặc lùi một ô. Đường ngang phải cách lửa ít nhất 4 ô, ô tiếp theo còn trống và đủ mana dự phòng. Khi có người trong bán kính 3 ô, cơ chế nhường người được ưu tiên. Xe tính lại sau mỗi nhịp và bỏ bước tăng tốc khi tự đổi hướng.</p>
<p>R1 lùi tới (15, 112), vòng qua cột 116 và giao ở nhịp 36. Cùng R2, đội giao 51 điểm thay vì 24. <a href="{BASE}cadence.html?version=outer&amp;seed=1072059&amp;tick=20">Xem nhịp chọn đường</a> · <a href="{BASE}cadence.html?version=outer&amp;seed=1072059&amp;tick=26">Xem nhịp lửa lan</a></p>
<h2>Kiểm tra trên 3.120 kho cũ và 64 kho xác thực</h2>
{table("Cách đi|Giao|Fill|Rỗng|Mana|Cháy", list(experiment22()))}
<p>Cho phép lùi nhiều lần làm xe đi qua lại giữa hàng 14 và 15 khi nhường người ở kho 893005 và 895098. Giới hạn một lần lùi trên đường về khắc phục lỗi này.</p>
<h2>Hạn qua lối hẹp</h2>
<p>Ước lượng thời điểm qua lối bằng thời điểm về cửa trừ ⌈2d/3⌉, với d là số ô còn lại sau vùng ảnh hưởng. Xe xét cả vị trí cháy ban đầu và khoảng cách hiện tại từ lửa đến kệ. Hạn này có thể sai khi người cản lối hoặc lửa lan nhanh.</p>
<p>Trên 240 kho thử tiếp, R2 mất đường về sau khi fill ở <a href="{BASE}cadence.html?version=outer&amp;seed=1073028&amp;tick=26">1073028</a>. Loại đơn xa ở mọi kho lại khiến hai xe dồn vào cùng mặt kệ tại 923114. Chỉ áp dụng ở góc hẹp. Tại <a href="{BASE}cadence.html?version=outer&amp;seed=1083063&amp;tick=42">1083063</a>, xe lấy hàng xa lại kẹt lối đông. Thêm hạn cho chuyến từ 27 ô. Ở <a href="{BASE}cadence.html?version=outer&amp;seed=1093041&amp;tick=7">1093041</a>, xe ghép thêm đơn sau fill rồi chậm vì người đi bộ. Siết ghép muộn phía bắc, cả 13.831 chuyến về cửa trên 3.840 kho cũ và 64 kho xác thực. Bộ độc lập dùng 1103000–1103239.</p>""",
)

page(
    "Phụ lục 84 · 5AC.22",
    "Cùng 240 kho, năm cách điều phối",
    f"""
<p class="lead">Đợt độc lập dùng 240 kho, mỗi khoảng cách 40 kho. Ba xe, năm người, cùng đơn và lịch lửa. Chỉ hai bản 5AC được tăng tốc. Dòng cuối chạy lại trên chính các kho này.</p>
{table("Bản|Giao|Fill|Rỗng|Mana|Tổng|Cháy|Cạn", [[name, *r] for name, r in rows22(cohort="blind").iterrows()] + [["Sau sửa", *final22]])}
<h2>Từng chế độ sau sửa · 240 ca mỗi bản</h2>
{table("Chế độ|Bản|Giao|Fill|Rỗng|Mana|Cháy", [[label, name, *r[fields[:4] + ["burned"]]] for label, mode in [("Chỉ lấy", "pick"), ("Lấy + fill", "mixed")] for name, r in rows22(mode).iterrows()])}
<p>So với 5AC.21, chênh lệch là {delta22("5AC.21", "delivered")} điểm giao, {delta22("5AC.21", "fills")} kiện fill, {delta22("5AC.21", "empty_returns")} chuyến rỗng và {delta22("5AC.21", "mana_used")} mana. Hai bản dùng cùng cơ chế tăng tốc.</p>
<p>Đội đổi đường tránh người {num(cars22.reroutes.sum())} lần. Pin thấp nhất còn {num(cars22.minimum.min())}/200. Các đơn chuyển giao đóng góp {num(cars22.recovered.sum())} điểm đã tính trong tổng giao. Mỗi nhịp tăng tốc có giá 2 mana trước phí xoay.</p>
<p>{link("results/p5ac_clearance_fresh.csv", "Dữ liệu từng ca")} · {link("results/p5ac_clearance_events.csv", "Các lần chuyển việc")}</p>""",
)

page(
    "Phụ lục 85 · 5AC.22",
    "Chênh lệch theo khoảng cách sau sửa",
    f"""
<p class="lead">Hai xe cháy khi fill ở <a href="{BASE}cadence.html?version=outer&amp;seed=1103023&amp;tick=21">1103023</a> và <a href="{BASE}cadence.html?version=outer&amp;seed=1103213&amp;tick=14">1103213</a>. Khi vùng bùng chạm mép bắc, đội xét thêm đơn xa phía nam và vị trí fill trong tầm cháy 2 ô. Mở rộng ra mọi kho từng gây cháy ở 1033111. Mỗi dòng là hiệu số khi chạy lại 80 ca.</p>
{table("Ô|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Tổng − 5AB", [[gap, *[d.loc["5AC.22", col] - d.loc[ref, col] for col, ref in zip(fields[:5], ["5O", "5S", "5AB", "5AB", "5AB"])]] for gap in range(13, 19) for d in [rows22(gap=str(gap))]])}
<h2>Trung bình mỗi kho sau sửa · Khoảng mô tả 95%</h2>
{table("Chỉ tiêu|Trung bình|Cận dưới|Cận trên|Cao|Bằng|Thấp", list(uncertainty6(stats22)))}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ cả hai chế độ và năm đội cùng nhau. Ba cột cuối đếm số kho có chỉ tiêu cao hơn, bằng hoặc thấp hơn đối chứng. Do đã sửa theo các ca này, khoảng trên chỉ mô tả dữ liệu đã biết. Xem {link("results/p5ac_clearance_blind_paired.csv", "khoảng độc lập trước sửa")}.</p>
<h2>Hướng thử nghiệm tiếp theo</h2>
<p>Tách chi phí lùi và nhường người khỏi thời gian đi thẳng khi định giá đơn. Với học liên kết, có thể huấn luyện bộ dự báo thời gian chờ riêng tại từng xe, tổng hợp định kỳ và so sánh với mô hình tập trung trên cùng kho. Vẫn cần chia sẻ vị trí và quyền giữ ô theo thời gian thực để tránh va chạm. Chưa có kết quả thực nghiệm cho hướng này.</p>
<p>{link("results/p5ac_clearance_paired.csv", "Khoảng tin cậy")} · <a href="{BASE}charts.html#vong-dau-ke">Dashboard</a></p>""",
)
lab23 = ac("rolling_comparison")
variants23 = ["5O", "5S", "5AB", "5AC.22", "admission", "guard", "recheck", "reserve"]
labels23 = ["5O", "5S", "5AB", "5AC.22", "Theo ô", "Chặt", "Kiểm tra lại", "Dự phòng"]


def roll23(mode="both", distance="all"):
    return (
        lab23[(lab23["mode"] == mode) & (lab23.distance == distance)]
        .set_index("name")
        .loc[variants23]
    )


v23 = roll23()
r23 = v23.loc["reserve"]
keys23 = ["delivered", "fills", "empty_returns", "mana_used", "burned", "zero", "total"]
page(
    "Thử nghiệm 5AC.23 · 1/2",
    "Ước lượng thời gian còn lại để về cửa",
    f"""
<p class="lead">Trên 960 kho đã biết, mỗi phương án chạy 1.920 ca gồm chỉ lấy và lấy kèm fill. Bốn phương án thử dùng lại ba mạng Double-DQN của 5AC.22, cùng cơ chế duyệt chuyển giao theo lợi ích ròng. Các mốc 5O, 5S, 5AB giữ cơ chế di chuyển cũ trong cùng môi trường lửa dây chuyền.</p>
<h2>Thời hạn trên đường về</h2>
<p>Gọi D(u) là khoảng cách BFS đến cửa. Ước lượng thời gian còn an toàn ở ô u bằng C(u). Với mỗi ô lân cận v có D(v) nhỏ hơn D(u), tính thời gian có thể đợi ở u mà vẫn kịp qua v. Chọn lối còn nhiều thời gian nhất, rồi giới hạn bởi chính ô u.</p>
<aside>L(u) = min[C(u), max L(v) − τ(u)]. Dùng τ = 0,8 tick ở ba hàng trên cùng và 0,7 ở phần còn lại. C(u) lấy mốc sớm hơn giữa mặt lửa chính và đám cháy thứ cấp dự kiến. Đây là ước lượng khi lửa lan ngẫu nhiên. Mỗi tick phải tính lại.</aside>
<p><b>Theo ô</b> so L với thời gian đến kệ và nâng hàng. <b>Chặt</b> thêm hạn qua lối bắc và đông tính từ nguồn lửa ban đầu, ưu tiên đi thẳng khi đường thoáng. <b>Kiểm tra lại</b> xét biên lửa hiện tại khi thực hiện đơn và ưu tiên fill có thể ghép lượt lấy. <b>Dự phòng</b> hạn chế chuyến đi xa muộn về phía nam và tăng ưu tiên cho điểm fill gần cửa.</p>
<h2>Tổng trên cùng 960 kho</h2>
{table("Bản|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Tổng", [[label, *v23.loc[name, keys23]] for label, name in zip(labels23, variants23)])}
<p class="fine">Mỗi cột là tổng của cả hai chế độ. Chỉ chế độ hỗn hợp có fill. Một xe bị cháy vẫn được tính trong bảng. Các thử nghiệm này chưa thay bản 5AC.22 trên trang phát lại.</p>""",
)


def diff23(ref, k, frame=v23):
    return signed22(frame.loc["reserve", k] - frame.loc[ref, k])


def gap23(g):
    f = roll23(distance=str(g))
    r = f.loc["reserve"]
    return [
        g,
        r.runs,
        r.delivered,
        diff23("5O", "delivered", f),
        r.fills,
        diff23("5S", "fills", f),
        diff23("5AB", "mana_used", f),
        r.burned,
    ]


page(
    "Thử nghiệm 5AC.23 · 2/2",
    "Lối đông sau lần lấy hàng thứ hai",
    f"""
<p class="lead">Ở kho 1093216, phương án kiểm tra lại ghi nhận một xe cháy ở mỗi chế độ. Xe nhận thêm việc sau khi lấy hàng ở tick 22, rồi không kịp qua lối đông. Quy tắc dự phòng từ tick 16 chặn đơn mới phía nam nguồn lửa nếu lửa cách mép đông tối đa 6 ô và điểm phục vụ cách cửa ít nhất 18 bước, xa hơn hiện tại ít nhất 3 bước.</p>
<h2>Phương án dự phòng theo chế độ</h2>
{table("Chế độ|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Tổng", [[label, *roll23(m).loc["reserve", keys23]] for label, m in [("Lấy", "pick"), ("Lấy + fill", "mixed")]])}
<p>Hoàn tất {num(r23.fulfilled)}/{num(r23.transfers)} lượt chuyển giao. Có {num(r23.returns)}/{num(r23.departures)} chuyến về cửa, {num(r23.reroutes)} lần đổi đường tránh người và {num(r23.conflicts + r23.midpoint_conflicts + r23.swaps)} xung đột khi xét cả ô trung gian và đổi chỗ. Chi phí xoay là {num(r23.turn_cost)} mana.</p>
<h2>Chênh lệch theo khoảng cách lửa ban đầu</h2>
{table("Ô|Ca|Giao|Δ với 5O|Fill|Δ với 5S|Mana Δ 5AB|Cháy", [gap23(g) for g in range(13, 19)])}
<aside>Giao so với 5O thay đổi {diff23("5O", "delivered")} điểm, fill so với 5S thay đổi {diff23("5S", "fills")} kiện. So với 5AB, chênh lệch là {diff23("5AB", "delivered")} điểm giao, {diff23("5AB", "fills")} kiện fill, {diff23("5AB", "empty_returns")} chuyến rỗng và {diff23("5AB", "mana_used")} mana.</aside>
<p>Trong mỗi hàng, hiệu số bằng kết quả dự phòng trừ mốc. Giao và fill cần tăng, mana và chuyến rỗng cần giảm. Các kho đã dùng khi điều chỉnh quy tắc nên cần thử trên kho độc lập trước khi triển khai.</p>
<p><a href="{BASE}rolling.html">Dashboard 5AC.23</a> · {link("results/p5ac_rolling_comparison.csv", "Bảng số liệu")} · {link("experiments/reserve_rolling_p5ac.py", "Mã nguồn")}</p>""",
)

lab24 = ac("tour_value_panel")
vl24 = ac("tour_value_validation")
hist24 = ac("tour_value_training")


def roll24(mode="both", distance="all", cohort="dev"):
    return lab24[
        (lab24["mode"] == mode) & (lab24.distance == distance) & (lab24.cohort == cohort)
    ].set_index("name")


d24 = roll24()
p24 = roll24(cohort="pilot")
learn24 = p24.loc["5AC.24", keys23] - p24.loc["5AC.24-before", keys23]
r24 = d24.loc["5AC.24R"]
v24 = vl24.groupby("episode")[
    ["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]
].sum()
v24["score"] = v24.delivered + 44 * v24.fills - 0.96 * v24.mana_used - 9 * v24.empty_returns

page(
    "5AC.24 · 1/2",
    "Chi phí của một đơn ghép",
    f"""
<p class="lead">Xe có thể lấy thêm một kiện ở phía đông nam khi vẫn còn đường về. Mạng phân công tăng từ 276 lên 288 đầu vào. Các đặc trưng mới mô tả khoảng trống bên mép đông, nguy cơ bùng kệ, giá trị phần đơn còn lại, chi phí đi thêm và lợi ích chuyển việc.</p>
<h2>Huấn luyện và chọn trọng số</h2>
<p>Khởi tạo ba mạng từ 5AC.22, đặt trọng số của 12 đầu vào mới bằng 0. Huấn luyện {num(len(hist24))} lượt ở các kho 1111000–1111511, học suất 0,00029, hệ số chiết khấu 0,97. Mỗi 80 lần cập nhật, sao chép mạng trực tuyến sang mạng đích. Mạng trực tuyến chọn hành động kế tiếp, mạng đích ước lượng giá trị hành động đó.</p>
<aside>Giá trị trạng thái thưởng = 60 × điểm giao + 117 × giá trị fill + 120 × số kiện lấy thêm + 100 × số kiện chuyển giao thành công − 59 × mana − 1.400 × chuyến rỗng − 40.000 nếu xe cháy, ngừng do cháy hoặc cạn pin. Một kiện fill có giá trị 20.</aside>
<p>Cứ 128 lượt, đánh giá hai chế độ trên 64 kho khác. Ưu tiên ít sự cố nhất, rồi tối đa hóa giao + 44 × số kiện fill − 0,96 × mana − 9 × chuyến rỗng. Chọn trọng số ở lượt 256.</p>
{table("Lượt|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Điểm chọn", [[n, *row] for n, row in v24.iterrows()])}
<h2>Ảnh hưởng riêng của huấn luyện trên 240 kho đã biết</h2>
{table("Trọng số|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Tổng", [[label, *p24.loc[k, keys23]] for label, k in [("Ban đầu", "5AC.24-before"), ("Lượt 256", "5AC.24")]])}
<p>Giữ nguyên quy tắc, sau học chênh {signed22(learn24.delivered)} điểm giao, {signed22(learn24.fills)} kiện fill và {signed22(learn24.mana_used)} mana. Cả hai đều có xe cháy ở kho 1103062. Cần kiểm tra riêng tác động của quy tắc ghép đơn.</p>""",
)


def by_gap24(g):
    f = roll24(distance=str(g))
    r = f.loc["5AC.24R"]
    return [
        g,
        r.runs,
        r.delivered,
        signed22(r.delivered - f.loc["5O", "delivered"]),
        r.fills,
        signed22(r.fills - f.loc["5S", "fills"]),
        signed22(r.mana_used - f.loc["5AB", "mana_used"]),
        r.burned,
    ]


page(
    "5AC.24 · 2/2",
    "Chi phí giữ lối đông khi đã có hàng",
    f"""
<p class="lead">5AC.24 vượt 5O về giao, nhưng hai xe cháy khi chỉ lấy hàng. Tại kho 1103062, xe nhận việc thứ hai ở tick 17 và hai kệ bùng ở tick 24. Tại kho 1083120, xe đổi sang lối phía tây ở tick 19 rồi mất đường về khi lửa lan đến mép đông.</p>
<p>5AC.24R giữ trọng số đã chọn. Từ tick 12, trước khi cho xe đã có hàng ghép thêm một điểm phía nam nguồn lửa cách cửa ít nhất 24 bước, bộ điều phối xét cả cụm kệ và thời gian còn lại để vượt lối đông. Bản sửa cũng ưu tiên lại chuyến fill và hạn chế đơn lấy có chi phí cao.</p>
<h2>1.920 ca mỗi bản · 960 kho đã biết · lửa cách cửa 13–18 ô</h2>
{table("Bản|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Tổng", [[n, *d24.loc[n, keys23]] for n in ["5O", "5S", "5AB", "5AC.22", "5AC.23", "5AC.24", "5AC.24R"]])}
<p>5AC.24R hoàn tất {num(r24.fulfilled)}/{num(r24.transfers)} lượt chuyển việc. Có {num(r24.returns)}/{num(r24.departures)} chuyến về cửa, {num(r24.reroutes)} lần đổi đường tránh người và {num(r24.conflicts + r24.midpoint_conflicts + r24.swaps)} xung đột. Đây là kết quả chạy lại trên tập đã dùng để điều chỉnh.</p>
<h2>5AC.24R trừ từng mốc</h2>
{table("Ô|Ca|Giao|Δ với 5O|Fill|Δ với 5S|Mana Δ 5AB|Cháy", [by_gap24(g) for g in range(13, 19)])}
<aside>So với 5AB, đội giảm {num(d24.loc["5AB", "empty_returns"] - r24.empty_returns)} chuyến rỗng nhưng dùng thêm {num(r24.mana_used - d24.loc["5AB", "mana_used"])} mana. Fill vượt 5S {num(r24.fills - d24.loc["5S", "fills"])} kiện. Giao còn kém 5O {num(d24.loc["5O", "delivered"] - r24.delivered)} điểm.</aside>
<p class="fine"><a href="{BASE}rolling.html?stage=24">Dashboard</a> · {link("results/p5ac_tour_value_panel.csv", "Bảng đối chiếu")} · {link("experiments/train_tour_value_p5ac.py", "Huấn luyện")}</p>""",
)
lab25 = ac("remaining_panel")
bound25 = ac("remaining_intervals")


def roll25(cohort, mode="both", distance="all"):
    return lab25[
        (lab25["mode"] == mode) & (lab25.distance == str(distance)) & (lab25.cohort == cohort)
    ].set_index("name")


def rows25(cohort, names):
    block = roll25(cohort)
    return [[n, *block.loc[n, keys23]] for n in names]


def delta25(cohort, name, mode="both", distance="all"):
    block = roll25(cohort, mode, distance)
    row = block.loc[name]
    return [
        signed22(row[k] - block.loc[ref, k])
        for k, ref in [
            ("delivered", "5O"),
            ("fills", "5S"),
            ("empty_returns", "5AB"),
            ("mana_used", "5AB"),
        ]
    ] + [row.burned, row.zero]


names25 = ["5O", "5S", "5AB", "5AC.24R", "5AC.25", "5AC.25R", "5AC.25S"]
fields25 = "Bản|Giao|Fill|Rỗng|Mana|Cháy|Pin 0|Tổng"
diff25 = "Nhóm|Δ giao · 5O|Δ fill · 5S|Δ rỗng · 5AB|Δ mana · 5AB|Cháy|Pin 0"

page(
    "5AC.25 · 1/4",
    "Khi nào nên nhường việc cho xe khác?",
    f"""
<p class="lead">Lấy thêm hàng có thể tăng điểm giao nhưng khiến xe lỡ thời điểm qua lối hẹp. Ba biến thể dùng cùng trọng số Double-DQN ở lượt 256 của 5AC.24. Khác biệt đến từ cách định giá và kiểm tra đường về sau khi mạng chấm điểm.</p>
<h2>Từ dự báo đến quyết định</h2>
<p><b>Ở cửa.</b> Gọi c là mana ước tính phải chi thêm so với về thẳng, p là xác suất về rỗng do mô hình ước tính và d là quãng đi thêm quy ra mana của các đơn sau. Với điểm fill đã được ưu tiên hơn chờ, 5AC.25 cộng 2,1 × (33 − c) − 32p − 0,5 × max(0, d − 7) vào điểm chọn, giữ trên mức chờ. Xe bỏ chuyến fill lẻ nếu c ≥ 39 và p &gt; 12%. Khi chỉ lấy, xe ưu tiên đơn đầu đủ giá trị gần cửa và hạn chế chuyến dài thiếu hàng ghép.</p>
<p><b>Trên đường.</b> Nếu đồng đội sắp rảnh có thể tiết kiệm hơn 4,8 mana và còn đủ thời gian, điểm nhận của xe hiện tại giảm 8, hoặc giảm 18 ở chế độ hỗn hợp khi c &gt; 14. Chuyển giao là đổi xe phụ trách đơn chưa lấy. Chỉ tính thành công khi xe nhận đã giao được hàng.</p>
<p><b>Sát kệ.</b> Trước khi hủy đơn còn tối đa sáu nhịp đến lúc phục vụ xong, kiểm tra cả lối về. Với mỗi ô cách lửa f và cách cụm kệ dễ cháy s, khi lửa cách kệ g, so thời gian đi tới ô đó với min(4,2 × (f − 1), 3,4 × (g − 1) + 3,7 × max(0, s − 3)). Đây là dự báo từ quan sát hiện tại. Lửa vẫn lan ngẫu nhiên.</p>
<h2>960 kho phát triển · 1.920 lượt mỗi bản</h2>
{table(fields25, rows25("dev", names25))}
<aside>Δ dương có lợi cho giao và fill. Δ âm có lợi cho lượt về rỗng và mana. Không gộp nhóm phát triển với kiểm tra độc lập để tuyên bố vượt mốc.</aside>
<p class="fine">{link("src/planners/rl_dqn/remaining_trip.py", "Mã định giá")} · {link("results/p5ac_remaining_dev.csv", "Chi tiết từng lượt")} · <a href="{BASE}rolling.html?stage=25">Dashboard</a></p>""",
)

page(
    "5AC.25 · 2/4",
    "Hai cách mất đường về",
    f"""
<p class="lead">Nhóm A kiểm tra 5AC.25 trước sửa, nhóm B kiểm tra 5AC.25R. Mỗi nhóm có 240 kho mới ở thời điểm kiểm tra. Những lần chạy lại chỉ dùng để đo tác động của bản sửa trên các ca đã biết.</p>
<h2>A · Nhận thêm đơn khi đang có hàng</h2>
<p>Kho 1113170, lửa cách cửa 15 ô. Xe thứ hai đã lấy hàng trị giá 23 điểm ở nhịp 21. Xe nhận thêm việc ở phía tây, phải chờ và nhường người, rồi quay về ở nhịp 33. Lửa cắt lối ở hàng 0, cột 113 tại nhịp 48. Xe cháy ở nhịp 83. Bản 5AC.25R dự phòng thêm bốn nhịp trước khi nhận việc xa hơn qua lối bắc. Xe từ chối việc ở nhịp 21. Đội giao 125 thay vì 102 điểm và tiêu hao 134 thay vì 202 mana. Bản R còn hạ ngưỡng dừng chuyến fill lẻ xuống 38 mana và rủi ro trên 7%.</p>
{table(fields25, rows25("fresh", names25))}
<h2>B · Lửa bùng sau khi nâng hàng</h2>
<p>Kho 1123068, lửa cách cửa 13 ô. Xe lấy hàng ở nhịp 15, ba kệ bùng ở nhịp 16 và xe cháy ở nhịp 61. Bản 5AC.25S dùng lại ngưỡng fill của 5AC.25, giữ dự phòng lối bắc và kiểm tra tốc độ tiến của lửa mỗi nhịp. Khi lửa đã tiến ít nhất ba ô với tốc độ trung bình ít nhất một ô mỗi ba nhịp, còn cách kệ tối đa năm ô, xe kiểm tra xem có qua được lối hẹp trước khi kệ bùng, kể cả hai nhịp nhường đường. Xe về rỗng với 181 mana.</p>
{table(fields25, rows25("blind", [n for n in names25 if n != "5AC.24R"]))}
<p class="fine"><a href="{BASE}cadence.html?version=25r&amp;ref=5AC.25&amp;seed=1113170&amp;tick=21">Xem nhịp 21 ở nhóm A</a> · <a href="{BASE}cadence.html?version=25&amp;ref=5AC.25R&amp;seed=1123068&amp;mode=pick&amp;tick=6">Xem nhịp 6 ở nhóm B</a></p>""",
)

r25 = roll25("final").loc["5AC.25S"]
h25 = roll25("final").loc["5AB"]


def split25():
    out = []
    for g in range(13, 19):
        row = roll25("final", distance=g).loc["5AC.25S"]
        diff = delta25("final", "5AC.25S", distance=g)
        out.append([g, row.delivered, diff[0], row.fills, diff[1], diff[2], diff[3], row.burned])
    return out


page(
    "5AC.25 · 3/4",
    "Nhóm C · Kiểm tra độc lập sau sửa",
    f"""
<p class="lead">Giữ nguyên 5AC.25S khi chạy 240 kho từ 1133000 đến 1133239. Mỗi khoảng cách có 40 kho. Mỗi kho chạy cả hai chế độ, mỗi chế độ có năm phương án, tức 2.400 lượt mô phỏng. Các nhóm dùng chung luật lửa dây chuyền và người di chuyển. Chỉ dòng 5AC có tăng tốc.</p>
{table(fields25, rows25("final", ["5O", "5S", "5AB", "5AC.25R", "5AC.25S"]))}
<h2>5AC.25S so với 5AB</h2>
<p>Điểm giao chênh {signed22(r25.delivered - h25.delivered)}, số kiện fill chênh {signed22(r25.fills - h25.fills)}, số chuyến về rỗng chênh {signed22(r25.empty_returns - h25.empty_returns)}, tiêu hao chênh {signed22(r25.mana_used - h25.mana_used)} mana. Điểm tổng chênh {signed22(r25.total - h25.total)}.</p>
<p>Đội hoàn tất {num(r25.fulfilled)}/{num(r25.transfers)} lượt chuyển việc và về cửa {num(r25.returns)}/{num(r25.departures)} chuyến. Có {num(r25.reroutes)} lần đổi đường tránh người, {num(r25.conflicts + r25.midpoint_conflicts + r25.swaps)} xung đột được ghi nhận, {num(r25.burned)} xe cháy và {num(r25.zero)} xe chạm 0 mana. Tổng mana bao gồm {num(r25.turn_cost)} mana khi xoay và {num(r25.boosts)} mana cho bước thứ hai lúc tăng tốc.</p>
<h2>Khoảng cách ban đầu từ lửa đến cửa · 80 lượt mỗi dòng</h2>
{table("Ô|Giao|Δ 5O|Fill|Δ 5S|Δ rỗng 5AB|Δ mana 5AB|Cháy", split25())}
<h2>Chênh lệch theo chế độ</h2>
{table(diff25, [[label, *delta25("final", "5AC.25S", mode)] for mode, label in [("pick", "Chỉ lấy"), ("mixed", "Lấy + fill"), ("both", "Cả hai")]])}
<p class="fine">Chế độ chỉ lấy không có đơn fill. <a href="{BASE}cadence.html?version=25">Phát lại nhóm C</a> · {link("results/p5ac_remaining_final.csv", "Số liệu theo kho")}</p>""",
)


def uncertainty25():
    titles = {"delivered": "Giao", "fills": "Fill", "mana_used": "Mana", "empty_returns": "Về rỗng"}
    return [
        [
            titles[r.metric],
            r.control,
            signed22(r.delta),
            signed22(r.low),
            signed22(r.high),
            r.more,
            r.less,
            r.tie,
        ]
        for r in bound25[bound25.cohort == "final"].itertuples()
    ]


page(
    "5AC.25 · 4/4",
    "Kết quả thay đổi thế nào giữa các kho?",
    f"""
<p class="lead">Ba lần đánh giá độc lập dùng ba bản khác nhau. Các kết quả ở nhóm A và B đã ảnh hưởng đến cách thiết kế bản tiếp theo. Chỉ nhóm C dùng để đánh giá độc lập bản 5AC.25S.</p>
<h2>Đúng phiên bản tại mỗi lần kiểm tra</h2>
{table(diff25, [[label, *delta25(cohort, k)] for label, cohort, k in [("A · 25", "fresh", "5AC.25"), ("B · 25R", "blind", "5AC.25R"), ("C · 25S", "final", "5AC.25S")]])}
<h2>Khoảng 95% cho tổng chênh lệch ở nhóm C</h2>
<p>Mỗi lần lấy mẫu lại chọn có hoàn lại 40 kho ở từng khoảng cách rồi cộng sáu nhóm. Giữ hai chế độ và các phương án cùng kho đi chung. Sau 5.000 lần, lấy phân vị 2,5% và 97,5%. Ba cột cuối đếm số kho mà chỉ số của 5AC.25S lớn hơn, nhỏ hơn hoặc bằng đối chứng. Giá trị thấp hơn có lợi khi xét mana và lượt về rỗng.</p>
{table("Chỉ số|Mốc|Δ|Cận dưới|Cận trên|Lớn|Nhỏ|Bằng", uncertainty25())}
<aside>Khoảng chứa 0 cho thấy chưa xác định chắc chiều chênh lệch. Số sự cố đã quan sát chỉ phản ánh các ca mô phỏng. Cần kiểm tra thêm khi mật độ người, tốc độ lan lửa hoặc vị trí cửa thay đổi.</aside>
<h2>Bước tiếp theo</h2>
<p>Ưu tiên dự báo thời điểm mất lối về khi nhiều kệ sát nhau. Khi so sánh các cách ghép đơn, ghi riêng chi phí những lần hủy do nhường người và do lửa. Với học liên kết, có thể thử cho từng xe học dự báo thời gian chờ từ quan sát tại chỗ, gộp cập nhật định kỳ và giữ kiểm tra xung đột tại bộ điều phối. Đo lưu lượng truyền, độ trễ và số chuyến rỗng trước khi quyết định mở rộng. Đây là đề xuất chưa triển khai.</p>
<p class="fine">{link("results/p5ac_remaining_intervals.csv", "Khoảng 95%")} · {link("results/p5ac_remaining_panel.csv", "Bảng theo khoảng cách")} · {link("experiments/monitor_remaining_p5ac.py", "Quy tắc cảnh báo")}</p>""",
)


def east25():
    rows = []
    for tag, label in [("dev", "Phát triển"), ("fresh", "A"), ("blind", "B"), ("final", "C")]:
        r = roll25(tag).loc["5AC.25T"]
        rows.append(
            [label, r.runs, r.delivered, r.fills, r.empty_returns, r.mana_used, r.burned, r.zero]
        )
    return rows


def aggregate25(name):
    return lab25[(lab25["mode"] == "both") & (lab25.distance == "all") & (lab25.name == name)].sum(
        numeric_only=True
    )


t25 = aggregate25("5AC.25T")
g25 = aggregate25("5O")
f25 = aggregate25("5S")
m25 = aggregate25("5AB")
page(
    "5AC.25T · Kiểm tra hồi quy",
    "Khi cả hai lối cùng thu hẹp",
    f"""
<p class="lead">Trong nhóm C, xe cháy ở hai kho có lửa cách cửa 13 ô. Ở kho 1133064, xe đã lấy hai kiện rồi gặp lửa trên đường về. Ở kho 1133166, xe đi xa sau khi fill. Bản T kiểm tra lại cả đơn đang làm khi lối bắc và lối đông cùng thu hẹp.</p>
<h2>Điều kiện quay về sớm</h2>
<p>Từ nhịp 7, nếu lối bắc còn tối đa ba ô, lối đông đã hẹp đi ít nhất hai ô và còn tối đa bảy ô, xe kiểm tra các điểm phục vụ ở phía nam nguồn lửa cách cửa ít nhất 22 bước. Xe cộng dự phòng bốn nhịp vào thời gian đến điểm lấy, nâng hàng và trở lại lối đông. Khi thời gian này vượt 3,2 lần bề rộng lối đông, xe bỏ việc để quay về.</p>
<h2>1.680 kho đã biết · 3.360 lượt mỗi phương án</h2>
{table("Nhóm|Lượt|Giao|Fill|Rỗng|Mana|Cháy|Pin 0", east25())}
{table(diff25, [[title, *delta25(k, "5AC.25T")] for title, k in [("Phát triển", "dev"), ("A", "fresh"), ("B", "blind"), ("C", "final")]])}
<p>Trên bốn nhóm, 5AC.25T có {num(t25.returns)}/{num(t25.departures)} chuyến về cửa, hoàn tất {num(t25.fulfilled)}/{num(t25.transfers)} lượt chuyển việc, đổi đường tránh người {num(t25.reroutes)} lần. Số xung đột ghi nhận là {num(t25.conflicts + t25.midpoint_conflicts + t25.swaps)}. So với 5AB, giao chênh {signed22(t25.delivered - m25.delivered)} điểm, fill chênh {signed22(t25.fills - m25.fills)} kiện, số chuyến rỗng chênh {signed22(t25.empty_returns - m25.empty_returns)} và năng lượng chênh {signed22(t25.mana_used - m25.mana_used)} mana.</p>
<aside>So với 5O, giao chênh {signed22(t25.delivered - g25.delivered)} điểm. So với 5S, fill chênh {signed22(t25.fills - f25.fills)} kiện. Bản T giao {num(t25.delivered)} điểm, fill {num(t25.fills)} kiện, có {num(t25.empty_returns)} chuyến rỗng và dùng {num(t25.mana_used)} mana. Bản T chưa qua kiểm tra độc lập. Các mốc này đo hiệu quả trên chính các kho đã dùng để tìm lỗi.</aside>
<p class="fine"><a href="{BASE}cadence.html?version=25t&amp;ref=5AC.25S&amp;seed=1133064&amp;mode=pick&amp;tick=18">Phát lại hai ca</a> · {link("results/p5ac_remaining_east.csv", "Dữ liệu 5AC.25T")} · <a href="{BASE}rolling.html?stage=25">Dashboard</a></p>""",
)

page(
    "5AC.26 · Điều phối đội xe",
    "Nhường đơn cho xe sắp rảnh",
    f"""
<p class="lead">Một xe có thể lấy ngay một kiện, nhưng xe thứ hai sắp fill xong ngay cạnh đó. 5AC.26 so chi phí đi thêm của hai xe, tính cả thời gian chờ xe thứ hai. Ba mạng Double-DQN giữ nguyên trọng số từ 5AC.24.</p>
<h2>Quyết định tại cửa và tại kệ</h2>
<p>Khi chỉ lấy, xe xét thêm các chuyến ngắn trong những nhịp đầu. Khi lấy và fill, điểm ưu tiên cho chuyến có thể lấy kèm tăng thêm 0,45 × max(0, giá trị phần ghép − 1,7 × chi phí đi vòng). Xe giữ mức ưu tiên cũ cho chuyến xa khi lối đông hẹp.</p>
<p>Ở chế độ hỗn hợp, xe tính chi phí của đồng đội bằng mana đi thêm, cộng 0,6 lần số nhịp chờ và phần thời gian phục vụ chậm hơn. Nếu đồng đội rảnh trong 14 nhịp, muộn nhất ở nhịp 25, còn sức chứa và có lợi hơn 2 đơn vị (3 với đơn từ 36 điểm có chi phí tối đa 16 mana), xe hạ giá chào nhận đơn. Đơn vẫn được xét lại. Chỉ tính chuyển giao khi có xe nhận nhiệm vụ theo nhật ký.</p>
<h2>Ước lượng lối về</h2>
<p>Trên các ô có khoảng cách BFS tới cửa giảm dần, tính ngược thời điểm rời muộn nhất. Tại mỗi ô, lấy giá trị nhỏ hơn giữa hạn do lửa và thời điểm tốt nhất ở ô kế tiếp trừ 0,71 nhịp. Xe xét cả lửa chính và kệ dễ cháy. Đây là ước lượng vì lửa lan ngẫu nhiên.</p>
<p>Ở kho 1133151, xe nhận thêm đơn sau khi fill ở nhịp 19 rồi gặp lửa tại nhịp 35 trong bản thử. Kho 1083096 gặp sự cố khi xe đi xa về phía tây và lối bắc bị chặn. Bản đánh giá kiểm tra thời gian qua cả hai lối trước khi tiếp tục.</p>
<h2>Chạy lại 1.680 kho đã biết · 3.360 lượt mỗi bản</h2>
{comparison26(known26)}
<aside>{safety26(k26)} Các kho này từng dùng để điều chỉnh chính sách. Xem đánh giá độc lập ở trang sau.</aside>
<p class="fine">{link("src/planners/rl_dqn/fleet_quote.py", "Mã định giá")} · {link("results/p5ac_quote_dev.csv", "Từng lượt 5AC.26")} · <a href="{BASE}rolling.html?stage=26">Dashboard</a></p>""",
)
labels26 = {"delivered": "Giao", "fills": "Fill", "mana_used": "Mana", "empty_returns": "Về rỗng"}
ci26 = interval26[interval26.name == "5AC.26"]
page(
    "5AC.26 · Nhóm D",
    "Đội xe gặp 240 kho mới",
    f"""
<p class="lead">Nhóm D có 40 kho mỗi khoảng cách, mã 1143000–1143239. Năm phương án gặp cùng tồn kho, người và lửa. Chỉ dòng 5AC có tăng tốc.</p>
<h2>480 lượt mỗi phương án · 2.400 lượt tổng cộng</h2>
{comparison26(hold26)}
<p>{statement26(hold26)} {safety26(d26)}</p>
<h2>Chênh lệch theo từng mục tiêu</h2>
{table("Chỉ số|Mốc|Chênh|Cận 2,5%|Cận 97,5%|Cao hơn|Bằng|Thấp hơn", [[labels26[r.metric], r.control, signed22(r.delta), signed22(r.low), signed22(r.high), r.more, r.tie, r.less] for r in ci26.itertuples()])}
<p>Lấy mẫu lại 5.000 lần theo kho, giữ nguyên hai chế độ và số kho ở từng khoảng cách. Ba cột cuối đếm kho theo giá trị thô. Với mana và lượt về rỗng, thấp hơn là tốt hơn. Khoảng chứa 0 chưa cho thấy rõ chiều khác biệt.</p>
<h2>5AC.26 trừ từng mốc · theo chế độ</h2>
{table("Mẫu|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", [[label, *diff26(rows26(tag, mode))] for label, tag, mode in [("1.680 kho cũ", "known", "both"), ("D · Chỉ lấy", "independent", "pick"), ("D · Lấy và fill", "independent", "mixed"), ("D · Gộp", "independent", "both")]])}
<aside>Chỉ số chuyến rỗng giảm rõ rệt. Ba khoảng còn lại chứa 0. Kho 1143102 có một xe cháy khi chỉ lấy hàng. Xem bản sửa ở trang 112.</aside>
<p class="fine"><a href="{BASE}cadence.html?version=26">Phát lại nhóm D</a> · {link("results/p5ac_quote_independent.csv", "Dữ liệu 2.400 lượt")} · {link("results/p5ac_quote_intervals.csv", "Khoảng 95%")}</p>""",
)


def by_gap26(cohort):
    rows = []
    for gap in range(13, 19):
        frame = rows26(cohort, gap=str(gap))
        r = frame.loc["5AC.26"]
        rows.append([f"{gap} ô", *diff26(frame), r.burned, r.zero, r.fulfilled])
    return table("Lửa|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB|Cháy|Pin 0|Đã chuyển¹", rows)


page(
    "5AC.26 · Theo khoảng cách",
    "Kho nào cần điều chỉnh tiếp?",
    f"""
<p class="lead">Các hiệu số dưới đây dùng cùng mã kho trong từng hàng. Hai chế độ được cộng lại. Mỗi hàng nhóm D có 80 lượt cho một phương án, mỗi hàng chạy lại có 560 lượt.</p>
<h2>Nhóm D · Kiểm tra độc lập</h2>
{by_gap26("independent")}
<p>Lửa cách cửa 15 ô là trường hợp duy nhất vượt cả hai mốc giao và fill. Đội tốn thêm 808 mana so với 5AB tại đây. Ở 18 ô, xe tiết kiệm 728,5 mana nhưng hụt 843 điểm giao, mức hụt lớn nhất trong sáu khoảng cách.</p>
<h2>Chạy lại 1.680 kho · Dùng khi điều chỉnh</h2>
{by_gap26("known")}
<p class="fine">¹ Số lần xe nhận nhiệm vụ từ đồng đội và hoàn thành. Nhiều lượt chuyển việc chưa chắc làm tăng giá trị giao.</p>
<h2>Chi phí và bước tiếp theo</h2>
<p>Trong nhóm D, 5AC.26 dùng {num(d26.mana_used)} mana, trong đó có {num(d26.turn_cost)} mana xoay. Số nhịp tăng tốc là {num(d26.boosts)}. Mỗi nhịp hoạt động đã tính một mana, nên chỉ cộng thêm một cho nhịp đi hai ô. Chuyến có fill nhưng không giao kiện lấy vẫn được tính là có việc.</p>
<aside>Muốn thử học liên kết, mỗi xe có thể học dự báo thời gian chờ từ các quan sát cục bộ. Bộ điều phối tổng hợp cập nhật theo số mẫu, giữ quyền kiểm tra an toàn và phân việc. Cần đo lượng dữ liệu truyền, độ trễ, sai lệch theo khu vực và tỷ lệ sự cố trên kho mới trước khi áp dụng.</aside>
<p class="fine">{link("experiments/publish_quote_p5ac.py", "Quy trình kiểm tra")} · {link("tests/test_fleet_quote_p5ac.py", "Kiểm thử")} · <a href="{BASE}rolling.html?stage=26">Lọc theo chế độ và khoảng cách</a></p>""",
)

revised26 = ac("quote_revised")


def after26(tag):
    sample = revised26[
        (revised26["mode"] == "both") & (revised26.distance == "all") & (revised26.cohort == tag)
    ]
    return sample.set_index("name").loc[["5O", "5S", "5AB", "5AC.25T", "5AC.26", "5AC.26R"]]


def difference26r(sample):
    v = sample.loc["5AC.26R"]
    return [
        signed22(v.delivered - sample.loc["5O"].delivered),
        signed22(v.fills - sample.loc["5S"].fills),
        signed22(v.empty_returns - sample.loc["5AB"].empty_returns),
        signed22(v.mana_used - sample.loc["5AB"].mana_used),
    ]


all26r = after26("retest")
d26r = after26("review")
r26 = all26r.loc["5AC.26R"]
page(
    "5AC.26R · Sau khi sửa",
    "Khi nào nên dừng ghép đơn?",
    f"""
<p class="lead">Tại kho 1143102, xe R1 đã lấy hai kiện trị giá 41 và 32 điểm khi đến nhịp 16. Xe nhận thêm nhiệm vụ ở hàng 27. Đến nhịp 25, bộ điều phối yêu cầu quay lại. Lửa chặn lối về và xe cháy ở nhịp 47.</p>
<h2>Giữ hàng đã lấy</h2>
<p>Từ nhịp 10, nếu lối bắc còn tối đa bốn ô và lối đông còn tối đa tám ô, xe có hàng tránh điểm nằm phía nam nguồn lửa khi điểm đó cách cửa trên 25 bước và xa hơn vị trí hiện tại trên sáu bước. Bản sửa cũng điều chỉnh thời gian dự kiến qua vùng kệ và ngưỡng nhận việc tại cửa. Ở ca trên, xe từ chối đi xa và giữ được 73 điểm.</p>
<h2>1.920 kho đã biết × hai chế độ</h2>
{comparison26(all26r)}
<p>{safety26(r26)} So với 5AC.26, điểm giao chênh {signed22(r26.delivered - all26r.loc["5AC.26"].delivered)}, fill chênh {signed22(r26.fills - all26r.loc["5AC.26"].fills)} kiện và tiêu hao chênh {signed22(r26.mana_used - all26r.loc["5AC.26"].mana_used)} mana.</p>
<h2>5AC.26R trừ từng mốc</h2>
{table("Mẫu|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", [["D chạy lại", *difference26r(d26r)], ["Toàn bộ", *difference26r(all26r)]])}
<aside>Trên toàn bộ mẫu, đội vượt 5S về fill, giảm chuyến rỗng và tiết kiệm mana so với 5AB. Giá trị giao còn thấp hơn 5O 1.456 điểm. Các lượt chạy lại đã sử dụng thông tin từ sự cố để sửa thuật toán. Cần thêm kho mới để đánh giá khả năng áp dụng cho kho khác.</aside>
<p class="fine"><a href="{BASE}cadence.html?version=26r&amp;ref=5AC.26&amp;mode=pick&amp;tick=16">Xem quyết định ở nhịp 16</a> · {link("results/p5ac_quote_retest.csv", "3.840 lượt sau sửa")} · <a href="{BASE}rolling.html?stage=26">Dashboard</a></p>""",
)

page(
    "5AC.27 · Quyết định",
    "Khi nào chờ một nhịp có lợi?",
    f"""
<p class="lead">Nếu đi ngay buộc xe đi xa đích hơn, xe có thể đứng yên một nhịp. Đứng chờ vẫn tốn một mana, nhưng đôi khi xe tránh được một bước lùi và hai lần xoay.</p>
<h2>Ba quyết định ở mỗi vòng</h2>
<p><b>Tại cửa.</b> Giữ ba mạng Double-DQN từ 5AC.24 và quy tắc so chi phí với xe sắp rảnh từ 5AC.26R. Khi chuyến fill cần ít nhất 29 mana, dự báo rủi ro vượt 22% và thời gian dự phòng lớn hơn 2 nhưng dưới 6,5 nhịp, xe hạ điểm đơn xuống dưới phương án chờ.</p>
<p><b>Khi có thể ghép đơn.</b> Mở rộng bước xét bổ sung từ 24 lên 28 bước về cửa. Xe vẫn cần đủ thời gian đi, nâng và quay về. Nếu lối bắc còn tối đa 3 ô và lối đông còn tối đa 7 ô, giữ mức 24 bước. Đơn lẻ cần thêm ít nhất 14 mana và giá trị dưới 0,91 lần chi phí được xếp dưới phương án quay về.</p>
<p><b>Khi gặp người.</b> Xe xét người trong bán kính 3 ô, dự báo từ vị trí và hướng di chuyển. Xe tránh chờ nếu có người sắp đi qua ô hiện tại, đang thoát hiểm, đã chờ trong hai nhịp gần nhất hoặc nằm xa cửa khi lửa gần kệ. Bộ đặt chỗ kiểm tra cả ô trung gian khi tăng tốc.</p>
<h2>Vì sao cần giới hạn phần đi thêm?</h2>
<p>Ở kho 1073164, xe chở 42 điểm tránh nhận thêm đơn sát kệ dễ cháy. Xe về ở nhịp 37, sớm hơn 7 nhịp so với 5AC.26R. Ở kho 1133064, việc bám theo mục tiêu xa khi hai lối thu hẹp từng khiến xe cháy. Sau sửa, xe giữ được 34 điểm. Kho 1113238 có kệ dễ cháy sát cửa. Giới hạn phần đi thêm và nâng hàng ở 26 thay vì 28 khi kệ nằm trong 9 ô Manhattan tính từ cửa hoặc khi lối bắc và khoảng cách lửa tới kệ cùng hẹp trên tuyến tây. Từ nhịp 22, xe có hàng tránh mở rộng qua lối đông còn tối đa 6 ô. Hai điều kiện sau xuất phát từ kho 1093041 và 1093216.</p>
<h2>1.920 kho đã biết · 3.840 lượt mỗi phương án</h2>
{comparison26(known27)}
<aside>{verdict27(known27)} {safety26(k27)}</aside>
<p class="fine">{link("src/planners/rl_dqn/timed_route.py", "Quy tắc điều phối")} · {link("results/p5ac_timed_dev.csv", "Các lượt chạy lại")} · <a href="{BASE}rolling.html?stage=27&amp;sample=known">Lọc trên dashboard</a></p>""",
)

labels27 = {
    "delivered": "Điểm giao",
    "fills": "Kiện fill",
    "empty_returns": "Về rỗng",
    "mana_used": "Mana",
}
bounds27 = ac("timed_intervals").query("name == '5AC.27'")
page(
    "5AC.27 · Đánh giá độc lập",
    "Năm phương án trên cùng 240 kho",
    f"""
<p class="lead">Nhóm E gồm 240 kho, mã 1153000–1153239. Năm phương án chạy hai chế độ với cùng đơn, người và lửa, tổng cộng 2.400 lượt.</p>
{comparison26(hold27)}
<p>{safety26(d27)} Chỉ hai bản 5AC có tăng tốc. Phép so sánh đo hiệu quả cả hệ thống.</p>
<h2>5AC.27 trừ đối chứng</h2>
{table("Đối chứng|Giao|Fill|Về rỗng|Mana", [[ref, *delta27(hold27, ref)] for ref in ["5AB", "5AC.26R"]])}
<h2>Hiệu suất dùng năng lượng</h2>
{table("Bản|Giao / 100 mana|Fill / 100 mana|Chuyến rỗng (%)|Chi phí xoay", [[k, 100 * r.delivered / r.mana_used, 100 * r.fills / r.mana_used, 100 * r.empty_returns / r.departures, r.turn_cost] for k, r in hold27.iterrows()])}
<p>Chuyến rỗng tính trên số lần xuất xe. Xe cháy không tính là về rỗng. Mana đã gồm chi phí xoay.</p>
<h2>Chênh lệch theo từng mục tiêu</h2>
{table("Chỉ tiêu|Mốc|Chênh|Khoảng 95%|Tăng / hòa / giảm", [[labels27[r.metric], r.control, signed22(r.delta), num(r.low) + " đến " + num(r.high), f"{r.more} / {r.tie} / {r.less}"] for r in bounds27.itertuples()])}
<p>Ghép hai chế độ của mỗi kho, lấy mẫu lại 5.000 lần trong từng nhóm khoảng cách. Khoảng chứa 0 cho thấy chưa xác định chắc chiều thay đổi. Với mana và chuyến rỗng, giảm là tốt.</p>
<p class="fine">{link("results/p5ac_timed_independent.csv", "Kết quả từng lượt")} · {link("experiments/publish_timed_p5ac.py", "Tái lập phép thử")} · <a href="{BASE}cadence.html?version=27">Phát lại một kho</a></p>""",
)


def detail27(mode):
    lines = []
    for gap in range(13, 19):
        df = rows27("independent", mode, gap)
        row = df.loc["5AC.27"]
        delta = diff27(df)
        if mode == "pick":
            delta[1] = "—"
        lines.append([gap, row.delivered, row.fills, *delta, row.burned, row.zero])
    return table("Ô|Giao|Fill|Δ giao|Δ fill|Δ rỗng|Δ mana|Cháy|Pin 0", lines)


def commentary27(mode):
    v = rows27("independent", mode)
    a = v.loc["5AC.27"]
    return f"So với 5O, điểm giao chênh {diff27(v)[0]}. So với 5AB, số chuyến về rỗng chênh {diff27(v)[2]} và tiêu hao chênh {diff27(v)[3]} mana. Xe hoàn thành {num(a.fulfilled)}/{num(a.transfers)} lượt chuyển việc."


page(
    "5AC.27 · Sáu khoảng cách",
    "Tác động của đơn fill đến đội xe",
    f"""
<p class="lead">Mỗi dòng tổng hợp 40 lần chạy của 5AC.27. Cột Δ lấy kết quả 5AC.27 trừ 5O về giá trị giao, trừ 5S về fill và trừ 5AB về chuyến về rỗng và mana.</p>
<h2>Chỉ lấy hàng</h2>
{detail27("pick")}
<p>{commentary27("pick")}</p>
<h2>Lấy hàng và bổ sung hàng lên kệ</h2>
{detail27("mixed")}
<p>{commentary27("mixed")} Tổng số kiện fill chênh {diff27(rows27("independent", "mixed"))[1]} so với 5S.</p>
<h2>Thử nghiệm tiếp theo</h2>
<p>Phân tách ảnh hưởng của mạng, tốc độ và bộ kiểm tra đường về bằng cách thay một yếu tố mỗi lần trên cùng kho. Đổi cửa xuất hàng và vị trí kệ để kiểm tra độ nhạy với hình học kho.</p>
<aside>Với học liên kết, thử cho từng xe học dự báo thời gian nhường người từ lịch sử cục bộ. Máy chủ tổng hợp cập nhật theo số quan sát. So sai số, số byte truyền và độ trễ với một mô hình tập trung. Quyền đặt chỗ và kiểm tra lửa vẫn thuộc bộ điều phối. Đây là hướng nghiên cứu, chưa có kết quả đo.</aside>
<p class="fine"><a href="{BASE}rolling.html?stage=27">Chọn khoảng cách và phương án</a> · {link("tests/test_timed_route_p5ac.py", "Kiểm tra dữ liệu và bước tăng tốc")}</p>""",
)

revised27 = ac("timed_revised")


def regression27(tag):
    return (
        revised27[
            (revised27.cohort == tag)
            & (revised27["mode"] == "both")
            & (revised27.distance == "all")
        ]
        .set_index("name")
        .loc[["5O", "5S", "5AB", "5AC.26R", "5AC.27", "5AC.27R"]]
    )


def after27(tag):
    f = regression27(tag)
    r = f.loc["5AC.27R"]
    return [
        signed22(r[key] - f.loc[m, key])
        for key, m in [
            ("delivered", "5O"),
            ("fills", "5S"),
            ("empty_returns", "5AB"),
            ("mana_used", "5AB"),
        ]
    ]


e27r = regression27("review")
a27r = regression27("retest")
page(
    "5AC.27R · Kiểm tra lại",
    "Sáu xe cháy trong bốn kho",
    f"""
<p class="lead">Trong 480 lượt độc lập, 5AC.27 giảm số chuyến rỗng và mức tiêu hao so với 5AB. Giá trị giao thấp hơn 5O và chênh lệch fill với 5S còn chưa rõ. Sáu xe cháy trong năm lượt. 5AC.27R dùng các sự cố này để điều chỉnh quyết định thu xe.</p>
<h2>Từ quan sát đến phản ứng</h2>
{
        table(
            "Kho|Chế độ|Xe cháy trước sửa|Điều chỉnh",
            [
                [
                    '<a href="'
                    + BASE
                    + 'cadence.html?version=27r&amp;seed=1153104&amp;mode=pick&amp;tick=9">1153104</a>',
                    "Chỉ lấy",
                    1,
                    "Hủy đơn phía tây ở nhịp 9 khi lối bắc hẹp.",
                ],
                [
                    '<a href="'
                    + BASE
                    + 'cadence.html?version=27r&amp;seed=1153134&amp;mode=mixed&amp;tick=7">1153134</a>',
                    "Lấy và fill",
                    1,
                    "Thu cả đội khi lửa gần cụm kệ sát cửa.",
                ],
                [
                    '<a href="'
                    + BASE
                    + 'cadence.html?version=27r&amp;seed=1153150&amp;mode=mixed&amp;tick=12">1153150</a>',
                    "Cả hai",
                    3,
                    "Bỏ đơn phía nam khi lối đông mất ít nhất ba ô.",
                ],
                [
                    '<a href="'
                    + BASE
                    + 'cadence.html?version=27r&amp;seed=1153167&amp;mode=mixed&amp;tick=13">1153167</a>',
                    "Lấy và fill",
                    1,
                    "Hạn chế ghép thêm khi đường qua kệ thu hẹp.",
                ],
            ],
        )
    }
<h2>240 kho nhóm E sau sửa</h2>
{comparison26(e27r)}
<p>{
        safety26(e27r.loc["5AC.27R"])
    } So với 5AC.27, đội tiết kiệm 240 mana nhưng giao ít hơn 473 điểm, giảm 1 kiện fill và tăng 3 lượt về rỗng.</p>
<h2>5AC.27R trừ từng mốc</h2>
{
        table(
            "Chạy lại|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB",
            [["Nhóm E", *after27("review")], ["1.920 kho", *after27("retest")]],
        )
    }
<p><b>1.920 kho ban đầu</b> · {safety26(a27r.loc["5AC.27R"])}</p>
<aside>Cả hai nhóm đều đã dùng để phát triển thuật toán. Cần thêm kho độc lập để đánh giá bản sửa. Không thể suy ra xác suất cháy bằng 0 từ các lần chạy lại.</aside>
<p class="fine"><a href="{BASE}rolling.html?stage=27&amp;sample=review">Dashboard sau sửa</a> · {
        link("experiments/rapid_front_p5ac.py", "Điều kiện thu xe")
    } · {link("results/p5ac_timed_retest.csv", "4.320 lượt")}</p>""",
)

page(
    "5AC.28 · Phân công ba xe",
    "Chờ xe gần kệ hay xuất thêm xe?",
    f"""
<p class="lead">Một xe đang nâng hàng có thể dự kiến lấy thêm kiện gần đó. Nếu đợi xe ấy quá lâu, lửa có thể chặn lối. Nếu vội xuất xe thứ hai, đội lại mất mana cho quãng đường trùng nhau.</p>
<h2>Ước lượng chi phí còn lại</h2>
<p>Gọi A là xe chờ ở cửa, B đang làm việc. C<sub>A</sub> là mana dự kiến cho cả chuyến của A. C<sub>B</sub> là phần tăng thêm nếu B đi từ điểm nâng qua kệ mới rồi về, trừ chi phí về thẳng. Cả hai tính cả xoay. Thời gian chờ thêm Δt bằng thời gian B đến điểm nâng và làm nốt việc, cộng thời gian từ đó đến kệ, trừ thời gian A đi thẳng đến kệ.</p>
<p>Trong sáu nhịp đầu của chế độ chỉ lấy, A có thể đề nghị nhận đơn dự kiến từ 25 điểm khi kệ cách lửa ít nhất 4 ô và còn ít nhất 3 nhịp dự phòng. Một lý do để xét lại là C<sub>B</sub> ≥ 0,67 C<sub>A</sub> hoặc thời gian dự phòng sau khi trừ Δt còn dưới 4 nhịp. Bộ điều phối vẫn giữ đơn đang làm và ưu tiên đơn trống tốt hơn chờ.</p>
<h2>Giữ lối về</h2>
<p>Ba mạng Double-DQN của 5AC.24 giữ nguyên trọng số. Lớp điều phối điều chỉnh điểm xuất xe và kiểm tra lại thời gian qua lối bắc. Nếu lửa lan thêm ít nhất bốn ô trong bốn nhịp và tiến về phía bắc, một chuyến xa có thể bị hủy. Xe xét quãng đường còn lại và phần nâng chưa hoàn thành. Ở lối đông, xe xét cả khả năng kệ gần cửa bùng cháy.</p>
<h2>2.160 kho phát triển · 4.320 lượt mỗi phương án</h2>
{comparison26(known28)}
<aside>{verdict28(known28)} {safety26(k28)}</aside>
<p class="fine">{link("src/planners/rl_dqn/relay_quote.py", "Quy tắc xuất xe")} · {link("results/p5ac_relay_dev.csv", "Dữ liệu chạy lại")} · <a href="{BASE}rolling.html?stage=28&amp;sample=known">Dashboard 2.160 kho</a></p>""",
)

labels28 = {
    "delivered": "Điểm giao",
    "fills": "Kiện fill",
    "empty_returns": "Về rỗng",
    "mana_used": "Mana",
}
bounds28 = ac("relay_intervals").query("name == '5AC.28'")
page(
    "5AC.28 · Đánh giá độc lập",
    "Năm phương án trên cùng 240 kho",
    f"""
<p class="lead">Nhóm F gồm kho 1163000–1163239. Mỗi khoảng cách có 40 kho. Mỗi kho chạy hai chế độ với cùng đơn, người, sự cố hết hàng và đám cháy cho cả năm phương án. Tổng cộng có 2.400 lượt.</p>
{comparison26(hold28)}
<p>{safety26(d28)} Đây là kết quả mô phỏng trên mẫu F. Tốc độ gốc của 5O, 5S và 5AB được giữ nguyên, còn hai bản 5AC có thể tăng tốc. Chênh lệch phản ánh toàn bộ hệ thống.</p>
<h2>5AC.28 trừ đối chứng</h2>
{table("Đối chứng|Giao|Fill|Về rỗng|Mana", [[ref, *delta28(hold28, ref)] for ref in ["5AB", "5AC.27R"]])}
<h2>Hiệu suất dùng năng lượng</h2>
{table("Bản|Giao / 100 mana|Fill / 100 mana|Chuyến rỗng (%)|Chi phí xoay", [[k, 100 * r.delivered / r.mana_used, 100 * r.fills / r.mana_used, 100 * r.empty_returns / r.departures, r.turn_cost] for k, r in hold28.iterrows()])}
<p>Chuyến rỗng tính trên số lần xuất xe. Chi phí xoay đã nằm trong lượng mana tiêu hao. Xe mất vì cháy có thể làm giảm số lần về rỗng, nên cần đọc cả cột cháy.</p>
<h2>Chênh lệch theo từng mục tiêu</h2>
{table("Chỉ tiêu|Mốc|Chênh|Khoảng 95%|Tăng / hòa / giảm", [[labels28[r.metric], r.control, signed22(r.delta), num(r.low) + " đến " + num(r.high), f"{r.more} / {r.tie} / {r.less}"] for r in bounds28.itertuples()])}
<p>Ghép hai chế độ của mỗi kho, lấy mẫu lại 5.000 lần trong từng nhóm khoảng cách. Khoảng chứa 0 cho thấy chưa xác định chắc chiều thay đổi. Với mana và chuyến rỗng, giảm là tốt.</p>
<p class="fine">{link("results/p5ac_relay_independent.csv", "Kết quả từng lượt")} · {link("experiments/publish_relay_p5ac.py", "Tái lập phép thử")} · <a href="{BASE}cadence.html?version=28">Phát lại một kho</a></p>""",
)


def detail28(mode):
    lines = []
    for gap in range(13, 19):
        df = rows28("independent", mode, gap)
        row = df.loc["5AC.28"]
        delta = diff28(df)
        if mode == "pick":
            delta[1] = "—"
        lines.append([gap, row.delivered, row.fills, *delta, row.burned, row.zero])
    return table("Ô|Giao|Fill|Δ giao|Δ fill|Δ rỗng|Δ mana|Cháy|Pin 0", lines)


def commentary28(mode):
    v = rows28("independent", mode)
    a = v.loc["5AC.28"]
    return f"So với 5O, điểm giao chênh {diff28(v)[0]}. So với 5AB, số chuyến về rỗng chênh {diff28(v)[2]} và tiêu hao chênh {diff28(v)[3]} mana. Xe hoàn thành {num(a.fulfilled)}/{num(a.transfers)} lượt chuyển việc."


page(
    "5AC.28 · Sáu khoảng cách",
    "Tác động của đơn fill đến đội xe",
    f"""
<p class="lead">Mỗi dòng tổng hợp 40 lần chạy của 5AC.28. Cột Δ lấy kết quả 5AC.28 trừ 5O về giá trị giao, trừ 5S về fill và trừ 5AB về chuyến về rỗng và mana.</p>
<h2>Chỉ lấy hàng</h2>
{detail28("pick")}
<p>{commentary28("pick")}</p>
<h2>Lấy hàng và bổ sung hàng lên kệ</h2>
{detail28("mixed")}
<p>{commentary28("mixed")} Tổng số kiện fill chênh {diff28(rows28("independent", "mixed"))[1]} so với 5S.</p>
<h2>Thử nghiệm tiếp theo</h2>
<p>Để tách ảnh hưởng của tăng tốc, chạy cùng bộ điều phối với nhịp thường và nhịp 1,5×. Lặp lại với các vị trí cửa và cụm kệ khác nhau. Theo dõi cả tỷ lệ mất xe và mana trên mỗi điểm giao.</p>
<aside>Với học liên kết, thử cho từng xe học dự báo thời gian nhường người từ lịch sử cục bộ. Máy chủ tổng hợp cập nhật theo số quan sát. So sai số, số byte truyền và độ trễ với một mô hình tập trung. Quyền đặt chỗ và kiểm tra lửa vẫn thuộc bộ điều phối. Đây là hướng nghiên cứu, chưa có kết quả đo.</aside>
<p class="fine"><a href="{BASE}rolling.html?stage=28">Chọn khoảng cách và phương án</a> · {link("tests/test_relay_quote_p5ac.py", "Kiểm tra dữ liệu và bước tăng tốc")}</p>""",
)

runs28 = json.loads(
    (DOC / "relay-runs.js").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
)["runs"]


def event28(success):
    for seed, scene in runs28.items():
        for mode in ("mixed", "pick"):
            arm = scene[mode]["5AC.28"]
            for start, donor, receiver, end, value, net in arm["transfers"]:
                if bool(value) != success:
                    continue
                outcome = (
                    f"giao được {value} điểm ở nhịp {end}"
                    if success
                    else f"kết thúc ở nhịp {end} mà không giao được kiện này"
                )
                label = "lấy và fill" if mode == "mixed" else "chỉ lấy"
                return f'<a href="{BASE}cadence.html?version=28&amp;seed={seed}&amp;mode={mode}&amp;tick={start}&amp;ref=5AC.27R">Kho {seed} · {label}</a>. Tại nhịp {start}, R{donor + 1} chuyển việc cho R{receiver + 1}. Bộ điều phối dự báo lợi ích ròng {num(net)}. Xe nhận {outcome}.'
    return "Không ghi nhận trường hợp này trong nhóm F."


def audit28():
    out = []
    for cohort in ["known", "independent"]:
        label = "F" if cohort == "independent" else "Cũ"
        for mode, title in [("pick", "Chỉ lấy"), ("mixed", "Lấy + fill")]:
            frame = rows28(cohort, mode)
            for name in ("5AC.27R", "5AC.28"):
                r = frame.loc[name]
                out.append(
                    [
                        label + " · " + title,
                        name,
                        r.departures,
                        r.transfers,
                        r.fulfilled,
                        100 * r.fulfilled / r.transfers if r.transfers else "—",
                        r.reroutes,
                        r.boosts,
                    ]
                )
    return out


raw28 = ac("relay_independent")
trial28 = raw28[raw28.policy.str.startswith("5AC.28 ")]
assert (trial28.mana_used == trial28.active_ticks + trial28.turn_cost + trial28.boosts).all()
page(
    "5AC.28 · Kiểm tra chuyển việc",
    "Điều gì xảy ra sau khi chuyển đơn?",
    f"""
<p class="lead">Lượt chuyển việc được tính khi xe khác tiếp nhận mục tiêu. Cột hoàn tất chỉ tính khi xe nhận thực sự giao được kiện đó. Một xe có thể nhận nhiều kiện trong một chuyến.</p>
{table("Mẫu · việc|Bản|Xuất xe|Chuyển|Hoàn tất|Tỷ lệ %|Né người|Tăng tốc", audit28())}
<p>Nhóm cũ có 2.160 kho, nhóm F có 240 kho. So tỷ lệ hoàn tất trong cùng chế độ. Cột né người đếm lần đổi đường. Cột tăng tốc đếm nhịp di chuyển hai ô.</p>
<h2>Đối chiếu dự báo với kết quả</h2>
<p>{event28(True)}</p>
<p>{event28(False)}</p>
<p>Hai ví dụ là lần đầu tìm thấy mỗi loại trong dữ liệu phát lại. Muốn biết chuyển việc có lợi bao nhiêu, cần chạy lại đúng thời điểm đó với lựa chọn giữ đơn, vì những lần điều phối tiếp theo có thể thay đổi.</p>
<h2>Đối soát năng lượng trên nhóm F</h2>
<p>5AC.28 có {num(trial28.active_ticks.sum())} nhịp hoạt động, gồm {num(trial28.boosts.sum())} nhịp tăng tốc. Mỗi nhịp trả một mana cơ bản. Đi thêm ô thứ hai tốn thêm một mana. Mỗi lần xoay 90° tốn 0,5 mana.</p>
<aside>{num(trial28.active_ticks.sum())} cơ bản + {num(trial28.boosts.sum())} tăng tốc + {num(trial28.turn_cost.sum())} xoay = {num(trial28.mana_used.sum())} mana. Mức pin thấp nhất ghi nhận là {num(trial28.minimum.min())}/200.</aside>
<p class="fine">{link("results/p5ac_relay_independent.csv", "Từng lượt trong nhóm F")} · {link("results/p5ac_relay_intervals.csv", "Khoảng 95%")} · <a href="{BASE}cadence.html?version=28">Xem thanh năng lượng từng xe</a></p>""",
)

replays28 = ac("relay_retest")

page(
    "5AC.28R · Phân tích sự cố",
    "Ba kệ bùng cháy trong một nhịp",
    f"""
<p class="lead">Ở kho 1163131, lửa khởi phát tại (9, 114), cách cửa 14 ô. Cụm hàng dễ cháy nằm tại (6, 111), (4, 111) và (2, 111). Khi kệ đầu tiên bắt lửa, bán kính hai ô chạm hai kệ kế tiếp theo dây chuyền.</p>
<h2>Vì sao xe mất đường về?</h2>
<p>Chế độ chỉ lấy có xe dừng nâng ở (6, 104), phải nhường người rồi mới nâng xong ở nhịp 24. Trong chế độ hỗn hợp, một xe vừa fill xong lại đi sâu vào cùng khu vực. Hai xe đều ở (0, 110) vào nhịp 32 trong hai lần chạy riêng. Vùng cháy mới chặn lối bắc và cả hai lần đều mất xe ở nhịp 33.</p>
<h2>Thay đổi quyết định trước khi kệ bắt lửa</h2>
<p>Từ nhịp 16, nếu lối đông còn tối đa 4 ô và lửa cách cụm kệ tối đa 5 ô, xe kiểm tra vị trí các kệ sát lối bắc. Khi kệ nằm ở hàng 0–2 và điểm nâng nằm về phía tây ít nhất 4 ô, xe bỏ điểm nâng cách cửa từ 20 bước. Bộ điều khiển chỉ quan sát đến nhịp hiện tại.</p>
<p>Ở chế độ chỉ lấy, ngưỡng chi phí của một quy tắc cộng điểm cho việc xuất xe giảm từ 52 xuống 50 mana. Các cách xuất xe khác vẫn được xét. Trọng số mạng giữ nguyên.</p>
<h2>Kho 1163131 · Cùng đơn, lửa và người</h2>
{table("Chế độ|Bản|Giao|Fill|Mana|Về cửa|Cháy", [[title, name, r["delivered"], r["fills"], r["mana_used"], str(int(r["returns"])) + "/" + str(int(r["departures"])), r["burned"]] for title, m in [("Chỉ lấy", False), ("Lấy và fill", True)] for name, raw in [("5AC.28", trial28), ("5AC.28R", replays28)] for r in raw[(raw.seed == 1163131) & (raw.mixed == m)].to_dict("records")])}
<aside>Xe về được cửa với 81 điểm trong từng chế độ. Ở chế độ chỉ lấy, việc cứu xe tốn thêm 4 mana và ghi nhận thêm một chuyến về rỗng. Một xe bị mất trước khi về cửa không được tính là về rỗng.</aside>
<p><a href="{BASE}cadence.html?version=28r&amp;mode=pick&amp;tick=18">Chỉ lấy · nhịp 18</a> · <a href="{BASE}cadence.html?version=28r&amp;mode=mixed&amp;tick=32">Lấy và fill · nhịp 32</a> · {link("experiments/chain_crossing_p5ac.py", "Mã kiểm tra lối bắc")}</p>""",
)

page(
    "5AC.28R · Chạy lại 2.400 kho",
    "Kết quả sau khi sửa đường về",
    f"""
<p class="lead">Mỗi phương án có 4.800 lượt, gồm hai chế độ trên 400 kho ở từng khoảng cách. Các mốc giữ nguyên tốc độ gốc. Ba phiên bản 5AC có thể tăng tốc.</p>
{comparison26(all28)}
<p>{safety26(last28)} Mức pin thấp nhất của 5AC.28R là {num(replays28.minimum.min())}/200.</p>
<h2>5AC.28R trừ từng mốc</h2>
{table("Nhóm|Giao − 5O|Fill − 5S|Rỗng − 5AB|Mana − 5AB", [[label, *change28(review28(c))] for c, label in [("retest", "2.160 kho"), ("review", "240 kho F"), ("combined", "Tất cả")]])}
<h2>Chênh lệch theo khoảng cách</h2>
{table("Cách cửa|Δ giao|Δ fill|Δ rỗng|Δ mana|Cháy|Pin 0", [[str(i) + " ô", *change28(f), f.loc["5AC.28R", "burned"], f.loc["5AC.28R", "zero"]] for i in range(13, 19) for f in [review28(distance=i)]])}
<p>Chỉ lấy hàng chênh {change28(review28(mode="pick"))[0]} điểm giao so với 5O. Lấy và fill chênh {change28(review28(mode="mixed"))[0]} điểm. Tổng hai chế độ có thể che khuất khác biệt theo công việc và khoảng cách.</p>
<aside>Nhóm F đã góp phần xây dựng quy tắc mới. Bảng này dùng để kiểm tra lại các tình huống đã biết. Kết quả độc lập trước sửa ở trang 118. Chưa thể khẳng định an toàn tuyệt đối trên kho mới.</aside>
<p class="fine"><a href="{BASE}rolling.html?stage=28&amp;sample=combined">Xem từng nhóm</a> · {link("results/p5ac_relay_retest.csv", "4.800 lượt chạy lại")} · {link("results/p5ac_relay_revised.csv", "Sáu phương án")}</p>""",
)

html = (
    """<!doctype html><html lang="vi"><meta charset="utf-8"><title>COSH · Báo cáo 5AC</title><style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#e7efef;font:15px/1.52 'Segoe UI',Arial;color:#19394a}section{width:210mm;height:296.7mm;background:white;margin:0 auto 18px;padding:14mm 16mm 18mm;position:relative;break-after:page}
section:last-child{break-after:auto}header,footer{color:#006956;font-size:12px;letter-spacing:1.1px;font-weight:700;display:flex;justify-content:space-between;border-bottom:2px solid #087663;padding:0 0 10px}
footer{position:absolute;bottom:10mm;left:16mm;right:16mm;border-top:1px solid #abcac1;border-bottom:0;padding:10px 0 0;font-weight:500;letter-spacing:.4px}
h1{font-size:30px;letter-spacing:-.65px;line-height:1.16;margin:22px 0 16px;color:#103749}
section:first-child .bar{margin:4px 0}section:first-child p{margin:6px 0}section:first-child h2{margin-top:12px}section:first-child .kpi{margin:16px 0}section:nth-child(110) table{margin:7px 0}section:nth-child(n+109){font-size:14px;line-height:1.42}section:nth-child(n+109) .lead{font-size:16px}section:nth-child(n+109) h2{margin:13px 0 6px}section:first-child h1{font-size:40px}h2{font-size:19px;margin:18px 0 6px;color:#036957}p{margin:8px 0 12px}.lead{font-size:17px;color:#39596a}a{color:#04675e;text-underline-offset:3px}
table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.35;margin:12px 0 14px}
th,td{padding:6px 7px;text-align:right;border-bottom:1px solid #d9e6e4}th{color:white;background:#163f51}
th:first-child,td:first-child,th:last-child:nth-child(2),td:last-child:nth-child(2){text-align:left}td:first-child{font-weight:600}tr:nth-child(even){background:#eff6f5}
aside{margin:16px 0;padding:12px 16px;background:#ecf7f4;border-left:4px solid #059477;font-weight:500}
.kpi,.split,.bar{display:flex;gap:14px;align-items:center}.kpi{margin:22px 0}.kpi>div{flex:1;background:#123e50;padding:14px;color:white;border-radius:8px}.kpi b{display:block;font-size:29px;color:#91ebcf}
.bar{margin:10px 0}.bar b{width:54px}.bar strong{width:100px;text-align:right}.bar div{flex:1;background:#e4ecef;border-radius:4px}.bar i{display:block;height:15px;background:#436e8e;border-radius:4px}.bar:has(+aside) i{background:#00846e}
.diamond{display:grid;grid-template-columns:repeat(7,23px);gap:2px;margin-right:14px}.diamond i{background:#f1f5f6;height:23px;text-align:center;font-weight:bold;font-style:normal}.diamond .d0{background:#9e3022;color:#fff}.diamond .d1{background:#f18335}.diamond .d2{background:#ffda89}
.fine{font-size:13px;color:#456170}section:nth-child(9) td,section:nth-child(56) td,section:nth-child(60) td,section:nth-child(64) td,section:nth-child(68) td,section:nth-child(70) td,section:nth-child(71) td,section:nth-child(72) td,section:nth-child(75) td,section:nth-child(77) td,section:nth-child(78) td,section:nth-child(79) td,section:nth-child(81) td,section:nth-child(82) td,section:nth-child(83) td,section:nth-child(84) td,section:nth-child(85) td,section:nth-child(86) td,section:nth-child(87) td,section:nth-child(88) td,section:nth-child(89) td,section:nth-child(90) td,section:nth-child(91) td,section:nth-child(92) td,section:nth-child(93) td,section:nth-child(94) td,section:nth-child(95) td,section:nth-child(96) td,section:nth-child(97) td,section:nth-child(98) td,section:nth-child(99) td,section:nth-child(100) td,section:nth-child(101) td,section:nth-child(102) td,section:nth-child(103) td,section:nth-child(n+104) td{padding:4px 6px}section:nth-child(n+104) td{padding:2.5px 5px}section:nth-child(n+104) p{margin:8px 0}section:nth-child(9) td:nth-child(2){text-align:left}
section:is(:nth-child(114),:nth-child(118)) h2{margin:11px 0 5px}section:is(:nth-child(114),:nth-child(118)) table{margin:6px 0}section:is(:nth-child(114),:nth-child(118)) p{margin:6px 0}
@media print{body{background:white}section{margin:0}*{print-color-adjust:exact}}
</style><body>"""
    + "".join(pages)
    + "</body></html>"
)
output = DOC / "bao-cao-5ac.html"
output.write_text(html, encoding="utf8")
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    view = browser.new_page()
    view.goto(output.as_uri())
    view.emulate_media(media="print")
    gaps = view.locator("section").evaluate_all(
        "els=>els.map(e=>Math.round(e.lastElementChild.getBoundingClientRect().top-e.lastElementChild.previousElementSibling.getBoundingClientRect().bottom))"
    )
    print("Footer clearances", gaps)
    assert min(gaps) > 6
    view.pdf(
        path=str(DOC / "bao-cao-5ac.pdf"),
        format="A4",
        print_background=True,
        prefer_css_page_size=True,
    )
    browser.close()
