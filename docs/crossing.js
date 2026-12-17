"use strict";
function setupCrossing(section,info,guide){
  document.title="COSH · 5R · Hiệu quả đội xe";
  document.querySelector("h1").textContent="5R · Đổi mặt kệ khi lửa lan";
  section.querySelector("h2").textContent="Lửa gần cửa · 5Q → 5R";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5r";
  guide.textContent="Xem thuật toán 5R và cách kiểm tra ↗";
  $("learning").textContent="5R học tiếp ba mạng Double-DQN từ 5Q qua "+challenger.episodes+" ca. Mạng phân công xét 100 biến, gồm thời gian qua lối hẹp, khoảng cách tới xe khác và cơ hội ghép đơn. Chọn mốc "+challenger.selected+" qua kiểm định. Xe nhận biết người trong 3 ô và kiểm tra thời gian quay qua lối hẹp trước khi nhận đơn.";
  $("sensor").insertAdjacentHTML("beforeend",`<div class="line" style="border-top:1px solid #d7e6e9;padding-top:9px;margin-top:8px"><span id="faceEvent"></span><button id="nextFace">Tới lần đổi mặt kệ</button></div>`);
  $("sensor").insertAdjacentHTML("beforeend",`<small>Ví dụ khi lấy + fill · <a href="?stage=5r&amp;mode=mixed&amp;seed=220012&amp;tick=14#sensor">Xe 1 đổi mặt và giao được hàng</a> · <a href="?stage=5r&amp;mode=mixed&amp;seed=220015&amp;tick=15#sensor">Xe 3 đổi mặt rồi phải quay về</a></small>`);
  if(location.hash==="#sensor")window.addEventListener("load",()=>requestAnimationFrame(()=>$("sensor").scrollIntoView({block:"center"})),{once:true});
  $("nextFace").onclick=()=>{
    const events=run.faceChanges||[];
    const evt=events.find(e=>e[0]>tick())||events[0];
    if(evt)seek(evt[0]);
  };
  info.textContent="Phát lại 5Q và 5R với cùng đơn hàng, năm người và đám cháy. Thẻ đầu trang tính các ca phát lại. Bảng đối chiếu bên dưới có thêm 5O, 5P và mở sẵn bộ độc lập.";
}
function crossingReport(rows,scope){
  const historical=challenger.history.filter(r=>r.scope===scope&&r.fire===$("relayFire").value);
  const panel=$("relayTiming");
  panel.insertAdjacentHTML("beforeend",`<h3>Đối chiếu bốn thuật toán</h3>
    <div class="flowTable" tabindex="0"><table id="yieldScores">
    <thead><tr><th>Chế độ</th><th>Tầng</th><th>Giao/ca</th><th>Fill tổng</th><th>Mana/ca</th>
    <th>Mana/100 điểm hàng</th><th>Đổi bước hoặc chờ</th><th>Xe cháy</th><th>Chạm 0</th><th>Điểm tổng/ca</th></tr></thead>
    <tbody></tbody></table></div>
    <small>Điểm hàng = giao + 20 × fill. Mana/100 điểm hàng = 100 × tổng mana chia cho tổng điểm hàng. 5O dùng cách né cũ nên không có nhật ký đổi bước của cảm biến 3 ô.</small>`);
  const table=$("yieldScores").tBodies[0];
  const fmt=n=>Number(n.toFixed(8)).toLocaleString("vi-VN",{maximumFractionDigits:2});
  const delta=n=>(n>0?"+":"")+fmt(n);
  const get=(policy,m)=>[...historical,...rows].find(r=>r.policy.startsWith(policy)&&r.mixed===m);
  const mean=(policy,k)=>[false,true].reduce((v,m)=>v+get(policy,m)[k]/2,0);
  const goals=document.createElement("div");
  goals.id="crossTargets";
  goals.style.cssText="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:9px;margin-bottom:15px";
  for(const [title,diff,unit,sign] of [
    ["Chỉ lấy so với 5O",get("5R",false).g-get("5O",false).g," điểm/ca",1],
    ["Giao kèm fill so với 5O",get("5R",true).g-get("5O",true).g," điểm/ca",1],
    ["Fill so với 5P",get("5R",true).cartons-get("5P",true).cartons," kiện",1],
    ["Mana so với 5Q",mean("5R","mana")-mean("5Q","mana"),"/ca",-1]
  ]){
    const card=document.createElement("div"),win=diff*sign>0;
    card.style.cssText="padding:12px;border-radius:9px;background:"+(win?"#e1f5ed":"#fff3e5");
    const value=document.createElement("strong");
    value.style.cssText="display:block;margin:5px 0;font-size:18px;color:"+(win?"#066a54":"#8b4706");
    value.textContent=delta(diff)+unit;
    card.append(title,value,win?"Đạt mục tiêu":diff===0?"Bằng đối chứng":"Chưa đạt");
    goals.append(card);
  }
  $("yieldScores").parentElement.before(goals);
  for(const m of [false,true]){
    const label=m?"Lấy + fill":"Chỉ lấy";
    const [o,flow]=["5O","5P"].map(k=>historical.find(r=>r.mixed===m&&r.policy.startsWith(k)));
    const [p,q]=[fixed,learned].map(k=>rows.find(r=>r.mixed===m&&r.policy===k));
    for(const r of [o,flow,p,q]){
      const tr=table.insertRow();
      if(r===q)tr.style.cssText="background:#dcf4ec;color:#075b52;font-weight:700";
      const value=r.g+20*r.f;
      for(const v of [label,r.policy.slice(0,2),fmt(r.g),m?r.cartons:"—",fmt(r.mana),
        value?fmt(100*r.mana/value):"—",r===o?"—":r.reroutes,r.burned,r.zero,fmt(r.total)])tr.insertCell().textContent=v;
    }
    const note=document.createElement("p");
    note.textContent=label+" · Giao so với 5O "+delta(q.g-o.g)+" điểm/ca, so với 5Q "+delta(q.g-p.g)+
      " điểm/ca. So với 5Q, mana/ca "+delta(q.mana-p.mana)+(m?", tổng kiện fill "+delta(q.cartons-p.cartons):"")+
      ". Trong phạm vi 1 ô với người, 5Q → 5R ghi nhận "+p.close+" → "+q.close+" lượt xe–tick.";
    panel.append(note);
  }
  $("auditNote").textContent=scope==="holdout"?challenger.independentNote:scope==="stress"?"Bộ hồi quy gồm các ca đã dùng để sửa lỗi, kể cả những ca từng có xe cháy.":"Bộ phát triển gồm 100 seed đầu của bộ độc lập 5Q. Đã dùng để điều chỉnh 5R.";
  $("relayScopeNote").textContent=rows[0].count+" seed mỗi chế độ. Các thẻ so sánh với 5Q. Chọn thẻ để mở ví dụ phát lại, xem bảng bốn tầng bên dưới để so từng mục tiêu.";
}

function crossingPanel(t){
  const events=run.faceChanges||[],evt=events.find(e=>e[0]===t);
  $("nextFace").disabled=!events.length;
  $("faceEvent").textContent=run.metrics.policy===fixed?"5Q · Đối chứng tại cùng tick":evt?
    bot(evt[1])+" giữ đơn, đổi ô tiếp cận từ ("+evt[2]+") sang ("+evt[3]+").":
    !events.length?"Ca này không đổi mặt kệ.":"Số lần đổi mặt kệ · "+events.filter(e=>e[0]<t).length+" / "+events.length;
}
