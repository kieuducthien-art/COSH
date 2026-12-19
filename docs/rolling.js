"use strict";
const el = id => document.getElementById(id);
const names = {reserve:"Dự phòng lối đông",admission:"Ước lượng theo ô",guard:"Giới hạn chặt",recheck:"Kiểm tra lại"};
const methods = {
  reserve:"Sau tick 15, nếu lửa còn cách mép đông tối đa 6 ô, xe từ chối nhận thêm việc ở phía nam đám cháy khi điểm phục vụ cách cửa ít nhất 18 bước và xa hơn vị trí hiện tại ít nhất 3 bước. Xe ưu tiên các điểm fill gần và ghép đơn có rủi ro thấp.",
  admission:"Xe tính thời điểm muộn nhất có thể rời mỗi ô trên các đường ngắn nhất về cửa, rồi trừ thời gian đi và nâng hàng.",
  guard:"Xe giới hạn thêm thời điểm qua lối bắc, lối đông và vùng kệ dễ cháy dựa trên vị trí lửa ban đầu. Khi đường trống, xe ưu tiên đi thẳng.",
  recheck:"Xe kiểm tra lại thời gian qua hai lối theo mặt lửa hiện tại, kể cả khi đang làm đơn. Khi chọn điểm fill, xe cân nhắc quãng đường và các kiện có thể lấy kèm."
};
const fmt = n => n == null ? "—" : n.toLocaleString("vi-VN",{maximumFractionDigits:2});
const metrics = [
  ["delivered","Điểm giao","5O",1],["fills","Kiện fill","5S",1],
  ["empty_returns","Chuyến về rỗng","5AB",-1],["mana_used","Mana tiêu hao","5AB",-1]
];
function update(){
  const [plan,mode,gap] = ["plan","mode","gap"].map(id=>el(id).value);
  const rows = rollingData.rows.filter(r=>r.mode===mode && r.distance===gap);
  const byName = Object.fromEntries(rows.map(r=>[r.name,r]));
  const r = byName[plan];
  el("tiles").innerHTML = metrics.map(([field,title,ref,sign])=>{
    const diff = r[field]-byName[ref][field];
    const skip = field==="fills" && mode==="pick";
    const label = skip ? "Không áp dụng" : (diff>0?"+":"")+fmt(diff)+" so với "+ref;
    return `<article><small>${title}</small><b>${fmt(r[field])}</b><span class="${!diff?"":diff*sign>0?"gain":"loss"}">${label}</span></article>`;
  }).join("");
  const blocked = r.conflicts+r.swaps+r.midpoint_conflicts;
  el("safety").classList.toggle("fail",Boolean(r.burned+r.zero+r.depleted+blocked+r.unfinished));
  el("safety").textContent = `${fmt(r.returns)}/${fmt(r.departures)} chuyến về cửa · ${r.burned} xe cháy · ${r.zero} xe chạm 0 mana · ${blocked} xung đột · ${fmt(r.reroutes)} lần đổi đường tránh người`;
  el("runs").textContent = "Đối chiếu trên "+fmt(r.runs)+" ca mỗi phương án";
  const peak = Math.max(1,...rows.map(d=>d.delivered));
  el("body").innerHTML = rows.map(d=>`<tr class="${d.name===plan?"chosen":""}"><th scope="row">${names[d.name]||d.name}</th><td class="plot" style="--v:${100*d.delivered/peak}%">${fmt(d.delivered)}</td>${["fills","empty_returns","mana_used","burned","zero","total"].map(k=>"<td>"+fmt(d[k])+"</td>").join("")}</tr>`).join("");
  el("relay").textContent = names[plan]+" hoàn thành "+fmt(r.fulfilled)+"/"+fmt(r.transfers)+" lượt chuyển giao nhiệm vụ. Chi phí xoay là "+fmt(r.turn_cost)+" mana, đã tính trong tổng tiêu hao.";
  el("how").textContent = "Cách tính và các ca cháy của phương án đang chọn";
  el("method").textContent = methods[plan];
  const failed = rollingData.incidents.filter(i=>i.name===plan && (gap==="all"||+gap===i.distance) && (mode==="both"||i.mixed===(mode==="mixed")));
  el("incidents").textContent = failed.length ? "Kho xảy ra sự cố cháy gồm "+failed.map(i=>i.seed+(i.mixed?" (lấy và fill)":" (chỉ lấy)")).join(", ")+".":"Không có xe cháy trong các ca đang chọn.";
}
el("data").innerHTML = Object.entries({comparison:"Bảng tổng hợp",...names}).map(([key,name])=>`<a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5ac_rolling_${key}.csv">${name} · CSV ↗</a>`).join("");
document.querySelectorAll("select").forEach(s=>s.addEventListener("change",update));
update();
