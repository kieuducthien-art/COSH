"use strict";
const el = id => document.getElementById(id);
const names = {reserve:"Dự phòng lối đông",admission:"Ước lượng theo ô",guard:"Giới hạn chặt",recheck:"Kiểm tra lại"};
const methods = {
  reserve:"Sau tick 15, nếu lửa còn cách mép đông tối đa 6 ô, xe từ chối nhận thêm việc ở phía nam đám cháy khi điểm phục vụ cách cửa ít nhất 18 bước và xa hơn vị trí hiện tại ít nhất 3 bước. Xe ưu tiên các điểm fill gần và ghép đơn có rủi ro thấp.",
  admission:"Xe tính thời điểm muộn nhất có thể rời mỗi ô trên các đường ngắn nhất về cửa, rồi trừ thời gian đi và nâng hàng.",
  guard:"Xe giới hạn thêm thời điểm qua lối bắc, lối đông và vùng kệ dễ cháy dựa trên vị trí lửa ban đầu. Khi đường trống, xe ưu tiên đi thẳng.",
  recheck:"Xe kiểm tra lại thời gian qua hai lối theo mặt lửa hiện tại, kể cả khi đang làm đơn. Khi chọn điểm fill, xe cân nhắc quãng đường và các kiện có thể lấy kèm."
};
const stage24 = new URLSearchParams(location.search).get("stage")==="24";
const dataset = stage24 ? tourData : rollingData;
const files = stage24 ? {panel:"Bảng tổng hợp",training:"Huấn luyện",validation:"Chọn trọng số",dev:"Trước sửa",revised:"Sau sửa"} : {comparison:"Bảng tổng hợp",...names};
if(stage24){
  document.title="COSH · 5AC.24 · Phân công và chuyển giao";
  document.querySelector(".hero .tag").textContent="5AC.24 · Thử nghiệm trên kho đã biết";
  document.querySelector("h1").textContent="Khi nào nên nhận thêm đơn?";
  document.querySelector(".hero p").textContent="Double-DQN xét thêm 12 đặc trưng về lối đông, chi phí và hàng có thể ghép. Bản 5AC.24R kiểm tra lại đường về khi xe đã chở hàng. Chọn nhóm 240 kho để tách ảnh hưởng của huấn luyện khỏi thay đổi quy tắc.";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("alternate").textContent="5AC.23 · Đường về ↗";
  el("alternate").href="rolling.html";
  Object.assign(names,{"5AC.24R":"5AC.24R","5AC.24":"5AC.24","5AC.24-before":"5AC.24 trước học","5AC.23":"5AC.23","5AC.22":"5AC.22"});
  Object.assign(methods,{
    "5AC.24R":"Cùng trọng số với 5AC.24. Khi xe đã lấy hàng, bộ điều phối kiểm tra khả năng qua lối đông trước khi ghép thêm một điểm xa. Nó cũng điều chỉnh giá các chuyến fill và các đơn lấy tốn nhiều mana.",
    "5AC.24":"Huấn luyện 512 lượt. Trọng số ở lượt 256 đạt điểm tốt nhất trên 64 kho xác thực. Có hai ca cháy trong 960 kho phát triển, đều ở chế độ chỉ lấy.",
    "5AC.24-before":"Cùng quy tắc với 5AC.24. Giữ trọng số 5AC.22, đặt trọng số của 12 đầu vào mới bằng 0.",
    "5AC.23":methods.reserve,
    "5AC.22":"Mốc 5AC.22 kiểm tra lối hẹp và cho xe vòng qua đầu kệ."
  });
  function selectPlans(){
    const current=el("plan").value;
    const keys=["5AC.24R","5AC.24",...(el("cohort").value==="pilot"?["5AC.24-before"]:[]),"5AC.23","5AC.22"];
    el("plan").replaceChildren(...keys.map(key=>new Option(names[key],key)));
    if(keys.includes(current))el("plan").value=current;
  }
  selectPlans();
  el("cohort").addEventListener("change",selectPlans);
}
const fmt = n => n == null ? "—" : n.toLocaleString("vi-VN",{maximumFractionDigits:2});
const metrics = [
  ["delivered","Điểm giao","5O",1],["fills","Kiện fill","5S",1],
  ["empty_returns","Chuyến về rỗng","5AB",-1],["mana_used","Mana tiêu hao","5AB",-1]
];
function update(){
  const [plan,mode,gap] = ["plan","mode","gap"].map(id=>el(id).value);
  const cohort=el("cohort").value;
  const rows = dataset.rows.filter(r=>(!stage24||r.cohort===cohort)&&r.mode===mode && r.distance===gap);
  const byName = Object.fromEntries(rows.map(r=>[r.name,r]));
  const r = byName[plan];
  el("training").hidden=!stage24||cohort!=="pilot";
  if(!el("training").hidden){
    const delta=k=>byName["5AC.24"][k]-byName["5AC.24-before"][k];
    const signed=k=>(delta(k)>0?"+":"")+fmt(delta(k));
    el("training").textContent="Ảnh hưởng của huấn luyện với cùng quy tắc, sau học trừ trước học, trên nhóm đã chọn là "+signed("delivered")+" điểm giao, "+signed("fills")+" kiện fill, "+signed("empty_returns")+" chuyến rỗng và "+signed("mana_used")+" mana.";
  }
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
  const failed = dataset.incidents.filter(i=>(!stage24||cohort==="dev"||i.sample===cohort)&&i.name===plan && (gap==="all"||+gap===i.distance) && (mode==="both"||i.mixed===(mode==="mixed")));
  el("incidents").textContent = failed.length ? "Kho xảy ra sự cố cháy gồm "+failed.map(i=>i.seed+(i.mixed?" (lấy và fill)":" (chỉ lấy)")).join(", ")+".":"Không có xe cháy trong các ca đang chọn.";
}
el("data").innerHTML = Object.entries(files).map(([key,name])=>`<a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5ac_${stage24?"tour_value":"rolling"}_${key}.csv">${name} · CSV ↗</a>`).join("");
document.querySelectorAll("select").forEach(s=>s.addEventListener("change",update));
update();
