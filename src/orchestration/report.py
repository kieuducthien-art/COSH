"""Create a self-contained, passive HTML replay of a demo journal."""

import json
import sys
from pathlib import Path


def render(source, dest):
    rows = [json.loads(line) for line in Path(source).read_text(encoding="utf8").splitlines()]
    result = next(r["result"] for r in reversed(rows) if r["topic"] == "audit")
    if not result.get("stress") or not result.get("fl"):
        raise ValueError("Demo report requires stress and federated evidence")
    frames = [r for r in rows if r["topic"] == "heartbeat" and r["t"] <= 60000]
    data = dict(
        result=result,
        frames=frames,
        events=len(rows),
        heartbeats=sum(r["topic"] == "heartbeat" for r in rows),
    )
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    Path(dest).write_text(PAGE.replace("/*DATA*/", payload), encoding="utf8")


PAGE = """<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>COSH · Ca điều phối hai tầng</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f3;color:#183331;font:16px/1.5 system-ui,sans-serif}
main{max-width:1060px;margin:auto;padding:38px 22px}header,section{border-bottom:1px solid #becdc9;padding:22px 0}
h1,h2,p{margin:0 0 12px}h1{font-size:clamp(30px,4vw,46px);letter-spacing:-1.5px;line-height:1.15}
h2{font-size:21px}small,.muted{color:#516663}small{letter-spacing:1.4px;text-transform:uppercase;font-weight:650}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}article{background:white;border:1px solid #dde4df;padding:18px;border-radius:10px}
b,output{font-variant-numeric:tabular-nums}article b{font-size:26px;display:block;color:#116252}
#verdict{background:#113e38;color:#effcf7;padding:18px 22px;margin-top:20px;border-radius:12px}
#verdict b{color:#aff0ce}input{width:100%;accent-color:#147964}button{padding:8px 12px;background:white;cursor:pointer;border:1px solid #95aaa4;border-radius:7px;color:#103d37;margin:4px 3px;font:inherit;font-size:14px}
button:hover{background:#d5eee6}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:10px 8px;border-bottom:1px solid #d4dfdb}td:first-child,th:first-child{text-align:left}
.track{background:#dae5df;height:8px;margin:12px 0;border-radius:4px;overflow:hidden}.track div{height:100%;background:#1b8776}
#stamp{float:right;color:#136555}#fleet{margin:12px 0}.alert{color:#ab4116}
@media(max-width:650px){main{padding:16px}.grid{gap:6px}article{padding:9px;font-size:13px}article b{font-size:18px}th,td{padding:6px 3px;font-size:13px}h2{font-size:18px}}
</style>
<main><header><small>COSH202 &nbsp; / &nbsp; Kho 3PL &nbsp; / &nbsp; Mô phỏng 15 phút</small>
<h1>Điều phối đội xe nâng</h1>
<div class="grid" id="summary"></div><div id="verdict"></div></header>
<section><h2><output id="stamp"></output>Phút đầu tại kho</h2>
<p class="muted">Kéo thanh thời gian hoặc chọn một sự kiện để xem trạng thái xe theo nhịp 0,5 giây.</p>
<input aria-label="Thời gian mô phỏng" id="clock" type="range" min="0" max="60" value="11" step=".5">
<div id="fleet" class="grid"></div>
<button data-t="6">Nhường đường</button><button data-t="11">Mất mạng</button><button data-t="21">Đơn hỏa tốc</button><button data-t="23">Pallet lệch</button><button data-t="37">Xe hỏng</button></section>
<section><h2>Hai xe hỏng trước giờ cập dock 15 phút</h2>
<table><thead><tr><th>Xe hỏng</th><th>Đã giao</th><th>Còn tồn</th><th>Phạt SLA gốc</th><th>Phạt SLA mới</th></tr></thead><tbody id="cases"></tbody></table>
<p class="muted">Phạt SLA gồm phần đã trễ và ước tính nếu đơn tồn phải chờ thêm một phút. Chi phí tính bằng đơn vị mô phỏng.</p></section>
<section><h2>Học liên kết giữa hai kho mô phỏng</h2><p id="learn"></p><p id="policy"></p></section>
<p id="note" class="muted"></p></main>
<script>
const data=/*DATA*/, r=data.result, $=id=>document.getElementById(id), n=x=>x.toLocaleString('vi-VN',{maximumFractionDigits:3});
$('summary').innerHTML=[[r.base.completed,'Pallet đã giao'],[n(r.base.cost),'Chi phí toàn ca'],[r.base.violations,'Vi phạm ghi nhận']].map(([x,y])=>'<article><b>'+x+'</b>'+y+'</article>').join('');
$('verdict').innerHTML='<b>'+(r.decision==='canary'?'Thử nghiệm tại khu lạnh':'Giữ chính sách hiện hành')+'</b> · Chi phí khi chạy lại là '+n(r.shadow.cost)+'. Mức giảm '+n(100*(1-r.shadow.cost/r.base.cost))+'%, ngưỡng yêu cầu trên 3%.';
const labels={cross:'Nút giao',dock:'Cửa xuất',out:'Lối ra',COLD:'Khu lạnh',VNA:'Lối hẹp',DRY:'Khu khô'};
function at(t){
$('clock').value=t;$('stamp').textContent=n(+t)+' giây';
$('fleet').replaceChildren();
for(const f of data.frames.filter(x=>x.t==t*1000)){
const box=document.createElement('article'), b=document.createElement('b');
b.textContent='Xe '+f.truck;box.append(b);
box.append(labels[f.cell]||(f.cell.startsWith('bay')?'Bãi đỗ':'Chờ vào lối'));
const bar=document.createElement('div');bar.className='track';bar.append(document.createElement('div'));bar.firstChild.style.width=f.battery+'%';box.append(bar);
box.append(Math.round(f.battery)+'% · '+f.load+' kg');
const state=document.createElement('div');state.className=f.alarm?'alert':'muted';
state.textContent=({fault:'Hỏng xe',unstable:'Pallet lệch'})[f.alarm]||(f.mode==='local'?'Cục bộ':'Kết nối');
box.append(state);$('fleet').append(box)}}
$('clock').oninput=e=>at(e.target.value);document.querySelectorAll('button').forEach(b=>b.onclick=()=>at(b.dataset.t));at(11);
for(const s of r.stress){const tr=$('cases').insertRow();for(const v of [s.failed.join(' + '),s.before.completed,s.before.outstanding,n(s.before.sla),n(s.after.sla)])tr.insertCell().textContent=v}
$('learn').textContent='Hệ số tiêu hao tại kho là '+n(r.fl.local)+', trung bình liên kho là '+n(r.fl.global_mean)+'. Sau cá nhân hóa, hệ số đạt '+n(r.fl.personalized)+'. Sai số tuyệt đối trung bình trên '+r.fl.validation+' chuyến kiểm tra thay đổi từ '+n(r.fl.before)+' xuống '+n(r.fl.after)+'.';
$('policy').textContent='Giới hạn thay đổi 10% đưa hệ số thử nghiệm về '+n(r.candidate.cold)+'. Critic lập '+r.tickets.length+' phiếu phản biện. '+(r.contingency?'Bridge nhận cảnh báo dự phòng.':'');
$('note').textContent=n(data.events)+' sự kiện · '+n(data.heartbeats)+' heartbeat · Dữ liệu tổng hợp, không kết nối xe thật.';
</script></html>"""

if __name__ == "__main__":
    render(*sys.argv[1:])
