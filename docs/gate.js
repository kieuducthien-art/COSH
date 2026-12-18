"use strict";

function setupGate(section,info){
  document.title="COSH · 5O · Lửa gần cửa";
  document.querySelector("h1").textContent="5O · Ba xe khi lửa gần cửa";
  $("fire").replaceChildren(new Option("Lửa gần cửa","near"));
  $("fire").disabled=true;
  $("scope").replaceChildren(new Option("Ca đang xem","case"),new Option("20 ca phát lại","all"));
  $("sample").hidden=true;
  $("relayFire").replaceChildren(new Option("Mọi khoảng cách","near"),new Option("Cách cửa ≤ 12 ô","close"),new Option("Cách cửa > 12 ô","outer"));
  $("relayScope").replaceChildren(new Option("250 seed chính","all"),new Option("500 seed hồi quy","stress"),new Option("100 seed độc lập","holdout"));
  section.querySelector("h2").textContent="Lửa gần cửa · 5N → 5O";
  section.querySelector('a[href*="GIAI_PHAU"]').href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5o";
  $("learning").textContent="Ba mạng Double-DQN học tiếp từ 5N qua "+challenger.episodes+" ca lửa gần. Mốc "+challenger.selected+" được chọn theo sự cố, mức pin và hiệu quả. Mạng phân công dùng 78 đầu vào, gồm tốc độ lửa lan trong 8 tick gần nhất, phí xoay và thời gian còn lại để quay về.";
  info.textContent="Kho 120 × 60, ba xe và một cổng sạc. Mỗi chế độ có 20 ca phát lại. Bảng 5N → 5O bên dưới còn có các ca đối chiếu và kiểm tra độc lập.";
  $("steerTools").insertAdjacentHTML("afterend",'<div id="gateLive"><strong id="gateRead"></strong><span id="gateTrend"></span><button id="gateJump">Tới lúc lửa tiến gần</button></div>');
  if(stage5p)setupFlow(section,info);
}

function gateStatus(t){
  if(stage5p)flowPanel(t);
  if(stage5s){
    bundlesPanel(t);
    if(stage5t)routePanel(t);
  }else if(stage5r)crossingPanel(t);
  if(stage5u&&isDry()){
    $("gateRead").textContent="Không có lửa";
    $("gateTrend").textContent=$("turnToggle").checked?"Đang tính t(n) trong 3 ô":"Đã tắt t(n)";
    $("gateJump").disabled=true;
    return;
  }
  const distance=i=>run.limits[Math.min(i,run.limits.length-1)][0];
  const next=run.limits.findIndex((v,i)=>i>t&&v[0]<distance(t));
  $("gateRead").textContent="Lửa cách cửa "+distance(t)+" ô";
  $("gateTrend").textContent="+"+(waves[t].size-waves[Math.max(t-8,0)].size)+" ô cháy trong "+Math.min(8,t)+" tick gần nhất";
  $("gateJump").disabled=next===-1;
  $("gateJump").onclick=()=>seek(next);
}

function gateBreakdown(rows,scope,region){
  const count=rows[0].count;
  $("relayScopeNote").textContent=count+" cặp ca mỗi chế độ, ghép theo seed. Khoảng cách ban đầu tính theo hàng và cột. Bấm thẻ để mở mô phỏng minh họa.";
  $("auditNote").textContent=scope==="holdout"?
    "Kiểm tra riêng trên seed 169000–169099. Các ca này không tham gia huấn luyện hoặc chọn luật.":
    scope==="stress"?"Chạy lại seed 164000–164099, 165000–165099, 166000–166099, 167000–167099 và 168000–168099 sau khi sửa lỗi mất đường về. Nhóm này được dùng để điều chỉnh luật.":
    "Bộ chính gồm các ca đã dùng để điều chỉnh cách phân công. Chọn 100 seed độc lập để kiểm tra trên ca mới.";
  const mean=(p,k)=>rows.filter(r=>r.policy===p).reduce((v,r)=>v+r[k],0)/2;
  const delta=k=>signedJoint(mean(learned,k)-mean(fixed,k));
  const summary=document.createElement("p");
  summary.textContent="Gộp hai chế độ · "+delta("g")+" điểm giao/ca · "+delta("mana")+" mana/ca · "+delta("total")+" điểm tổng/ca. Điểm tổng = giao + 20 × fill − 100 × xe cháy − 0,1 × mana.";
  $("relayTiming").prepend(summary);
  if(stage5p)flowReport(rows,scope);
  const panel=$("relayNetwork");
  panel.closest("details").hidden=scope!=="all"||region!=="near";
  panel.replaceChildren(stage5ac?"Giữ mô hình xác suất và luật 5AC, so trọng số Double-DQN 5AB đóng băng với 5AC trên 30 seed phát triển 620000–620029.":stage5ab?"Giữ mô hình xác suất và luật 5AB, so trọng số Double-DQN 5AA đóng băng với 5AB trên 30 seed phát triển 510000–510029.":stage5aa?"Giữ mô hình xác suất và luật 5AA, so trọng số Double-DQN 5Z đóng băng với 5AA trên 30 seed phát triển 470000–470029.":stage5z?"Giữ mô hình xác suất và luật 5Z, so trọng số Double-DQN 5Y đóng băng với 5Z trên 30 seed phát triển 430000–430029.":stage5y?"Giữ mô hình xác suất và luật 5Y, so trọng số Double-DQN 5X đóng băng với 5Y trên 30 seed phát triển 390000–390029.":stage5x?"So trọng số 5W đóng băng với 5X đã học, giữ nguyên luật nhận đơn 5X trên 30 seed phát triển 370000–370029.":stage5w?"Giữ luật 5W, so trọng số 5V đóng băng với 5W sau huấn luyện trên 30 seed phát triển 350000–350029.":stage5v?"Giữ luật 5V, so trọng số 5U đóng băng với 5V sau huấn luyện trên 30 seed phát triển 330000–330029.":stage5u?"Giữ luật 5U, thay riêng trọng số từ 5T sang 5U trên 30 seed phát triển 310000–310029.":stage5t?"Giữ luật 5T, so trọng số 5S đóng băng và 5T đã học trên 30 seed phát triển 270000–270029.":stage5s?"Giữ luật 5S, so sánh trọng số 5R đóng băng và 5S đã học trên 30 seed phát triển 240000–240029.":stage5r?"Giữ luật 5R và thay riêng trọng số. Đối chiếu với mạng 5Q đóng băng trên 30 seed phát triển 220000–220029.":stage5q?"Giữ luật 5Q, so trọng số 5P đóng băng với trọng số 5Q trên 30 seed phát triển 188000–188029.":stage5p?"Giữ nguyên luật 5P và thay trọng số 5O bằng trọng số đã học trên 30 seed phát triển 172000–172029.":"Thử đổi riêng trọng số trên 30 seed 153000–153029, giữ bộ điều phối 5O.");
  for(const m of [true,false]){
    const group=challenger.network.filter(r=>r.mixed===m);
    const a=group.find(r=>r.policy!==learned&&r.policy!=="5AC no boost"),b=group.find(r=>r.policy===learned);
    const note=document.createElement("p");
    note.textContent=(m?"Lấy + fill":"Chỉ lấy")+" · "+signedJoint(b.delivered-a.delivered)+" điểm giao/ca"+(m?" · "+signedJoint(b.fills-a.fills)+" kiện/ca":"")+" · "+signedJoint(b.mana_used-a.mana_used)+" mana/ca";
    panel.append(note);
  }
}

function gateHeadings(){
  document.querySelector("#repeat h2").textContent="Kết quả theo từng bộ ca · Lửa gần cửa";
  document.querySelector("#repeat > p").textContent=stage5ac?"Mỗi chế độ có 20 ca phát lại, 40 ca phát triển khác và 100 ca độc lập.":stage5p?"Mỗi chế độ có 20 ca phát lại và 80 ca phát triển khác, cùng "+challenger.holdout+" ca độc lập. Tính cả các ca không xuất xe.":"Bộ chính gồm 20 ca phát lại và 230 ca khác cho mỗi chế độ. Bộ độc lập có 100 ca riêng. Cả hai bảng tính cả ca không xuất xe.";
  headers("repeatRows",["Bộ ca","Chính sách","Giao/ca","Điểm tổng/ca","Fill/ca","Mana/ca","Xe cháy","Xe chạm 0","Pin thấp nhất","Ca không xuất xe"]);
}
function gateRepeat(replay){
  const notes=[];
  for(const [label,d] of [[stage5p?"Phát triển":"Bộ chính",replay.concat(challenger.archive)],["Kiểm tra độc lập",challenger.unseen]]){
    const [a,b]=policies.map(p=>{
      const rows=d.filter(r=>r.policy===p),tr=$("repeatRows").insertRow();
      if(p===learned)tr.className="chosen";
      tr.insertCell().textContent=label+" · "+rows.length;tr.insertCell().textContent=p;
      for(const v of [...["delivered","total","fills","mana_used"].map(k=>jointMean(rows,k)),jointSum(rows,"burned"),jointSum(rows,"zero"),Math.min(...rows.map(r=>r.minimum)),jointSum(rows,"idle")])tr.insertCell().textContent=format(v);
      return rows;
    });
    notes.push(label+" · Δ giao "+signedJoint(jointMean(b,"delivered")-jointMean(a,"delivered"))+" điểm/ca · Δ tiêu hao "+signedJoint(jointMean(b,"mana_used")-jointMean(a,"mana_used"))+" mana/ca");
  }
  $("repeatNote").textContent=notes.join(" | ");
}
