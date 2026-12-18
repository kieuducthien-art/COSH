"use strict";
function setupBundles(section,info,guide){
  document.title="COSH · 5S · Hiệu quả đội xe";
  document.querySelector("h1").textContent="5S · Ghép đơn trên đường về";
  section.querySelector("h2").textContent="Lửa gần cửa · 5R → 5S";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5s";
  guide.textContent="Xem thuật toán 5S và cách kiểm tra ↗";
  $("learning").textContent="5S học tiếp ba mạng Double-DQN từ 5R qua "+challenger.episodes+" ca. Mạng phân công xét 110 biến. Xe có thể dự kiến thêm hai điểm lấy, báo cho đồng đội rồi kiểm tra lại sau mỗi điểm. Chọn mốc "+challenger.selected+" qua kiểm định. Xe nhận biết người trong 3 ô và kiểm tra thời gian quay qua lối hẹp trước khi nhận đơn.";
  $("sensor").insertAdjacentHTML("beforeend",`<div class="line" style="border-top:1px solid #d7e6e9;padding-top:9px;margin-top:8px"><span id="bundleEvent"></span><button id="nextBundle">Tới lần ghép đơn</button></div><div id="bundleResult" aria-live="polite"></div><small>Các số trên kệ là thứ tự dự kiến. Tọa độ ghi theo hàng, cột, tầng kệ. Xe kiểm tra lại sau mỗi điểm.</small>`);
  $("nextBundle").onclick=()=>{
    const events=run.bundlesS||[];
    const evt=events.find(e=>e[0]>tick())||events[0];
    if(evt)seek(evt[0]);
  };
  if(stage5t)setupRoutes(section,info,guide);
  else $("sensor").insertAdjacentHTML("beforeend",'<a href="?stage=5s&amp;mode=mixed&amp;seed=240000&amp;tick=10#sensor">Xem R1 fill rồi lấy ba kiện trong một chuyến ↗</a>');
  if(!stage5t)info.textContent="Phát lại 5R và 5S với cùng đơn hàng, năm người và đám cháy. Thẻ đầu trang tính các ca phát lại. Bảng đối chiếu bên dưới có thêm 5O, 5P và mở sẵn bộ độc lập.";
}
function bundlesReport(rows,scope){
  const current=learned.split(" ")[0],previous=fixed.split(" ")[0],fillRef=stage5t?"5S":"5P";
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
  goals.id="bundleTargets";
  goals.style.cssText="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:9px;margin-bottom:15px";
  for(const [title,diff,unit,sign] of [
    ["Chỉ lấy so với 5O",get(current,false).g-get("5O",false).g," điểm/ca",1],
    ["Giao kèm fill so với 5O",get(current,true).g-get("5O",true).g," điểm/ca",1],
    ["Fill so với "+fillRef,get(current,true).cartons-get(fillRef,true).cartons," kiện",1],
    ["Về tay không so với "+previous,2*(mean(current,"empty_returns")-mean(previous,"empty_returns"))," chuyến",-1],
    ["Mana so với "+previous,mean(current,"mana")-mean(previous,"mana"),"/ca",-1]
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
  panel.insertAdjacentHTML("beforeend",`<h3>Chuyến thực tế của ba xe</h3>
    <div class="flowTable" tabindex="0"><table id="bundleTrips">
    <thead><tr><th>Chế độ</th><th>Tầng</th><th>Rời cửa</th><th>Đã về</th><th>Tay không</th><th>% tay không</th><th>≥ 2 việc</th><th>Fill + giao</th><th>Chưa về</th></tr></thead><tbody></tbody></table></div>
    <small>Một chuyến bắt đầu khi xe rời cửa. Xe quay về mà chưa fill hay giao được kiện nào được tính là về tay không. Tỷ lệ tính trên số chuyến đã về. Chuyến fill kèm giao cũng được tính trong cột ≥ 2 việc. Xe gặp sự cố ngoài khoang sạc được tính vào chuyến chưa về.</small>`);
  for(const m of [false,true]){
    const label=m?"Lấy + fill":"Chỉ lấy";
    const [o,flow]=["5O",stage5u?"5S":stage5t?"5R":"5P"].map(k=>historical.find(r=>r.mixed===m&&r.policy.startsWith(k)));
    const [p,q]=[fixed,learned].map(k=>rows.find(r=>r.mixed===m&&r.policy===k));
    for(const r of [o,flow,p,q]){
      const counts=$("bundleTrips").tBodies[0].insertRow();
      const tr=table.insertRow();
      if(r===q)tr.style.cssText="background:#dcf4ec;color:#075b52;font-weight:700";
      counts.style.cssText=tr.style.cssText;
      for(const v of [label,r.policy.split(" ")[0],r.departures,r.returns,r.empty_returns,
        r.returns?fmt(100*r.empty_returns/r.returns)+"%":"—",r.multi,r.paired,r.unfinished])counts.insertCell().textContent=v;
      const value=r.g+20*r.f;
      for(const v of [label,r.policy.split(" ")[0],fmt(r.g),m?r.cartons:"—",fmt(r.mana),
        value?fmt(100*r.mana/value):"—",r===o?"—":r.reroutes,r.burned,r.zero,fmt(r.total)])tr.insertCell().textContent=v;
    }
    const note=document.createElement("p");
    note.textContent=label+" · Giao so với 5O "+delta(q.g-o.g)+" điểm/ca, so với "+previous+" "+delta(q.g-p.g)+
      " điểm/ca. So với "+previous+", mana/ca "+delta(q.mana-p.mana)+(m?", tổng kiện fill "+delta(q.cartons-p.cartons):"")+
      ". Trong phạm vi 1 ô với người, "+previous+" → "+current+" ghi nhận "+p.close+" → "+q.close+" lượt xe–tick.";
    panel.append(note);
  }
  $("auditNote").textContent=scope==="holdout"?challenger.independentNote:scope==="stress"?"Bộ hồi quy gồm cả 200 seed của lần thử đầu. Trước khi sửa lối về, 5S gặp ba lượt xe cháy ở seed 260130 và 260167.":"Bộ phát triển gồm 100 seed đầu của bộ độc lập 5R. Đã dùng để điều chỉnh 5S.";
  if(scope==="holdout"){
    const audit=document.createElement("a");
    audit.href=stage5ac?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5ac_audit.csv":stage5ab?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5ab_audit.csv":stage5aa?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5aa_audit.csv":stage5z?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5z_audit.csv":stage5y?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5y_audit.csv":stage5x?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5x_audit.csv":stage5w?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5w_audit.csv":stage5v?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5v_audit.csv":stage5u?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5u_audit.csv":stage5t?"https://github.com/kieuducthien-art/COSH/blob/main/results/p5t_audit.csv":"https://github.com/kieuducthien-art/COSH/blob/main/results/p5s_audit.csv";
    audit.textContent="Xem số kế hoạch đã hoàn tất và kiểm tra va chạm theo từng seed ↗";
    panel.append(audit);
  }
  if(stage5t)routeReport(panel,scope,rows);
  $("relayScopeNote").textContent=rows[0].count+" seed mỗi chế độ. Các thẻ so sánh với "+previous+". Chọn thẻ để mở ví dụ phát lại, xem bảng bốn tầng bên dưới để so từng mục tiêu.";
}

function bundlesPanel(t){
  const events=run.bundlesS||[],here=events.filter(e=>e[0]===t);
  $("nextBundle").disabled=!events.length;
  const point=p=>"("+p.join(", ")+")";
  $("bundleResult").textContent=here.map(([,id,first,tail])=>{
    const r=run.robots[id],stop=r.frames.findIndex((f,i)=>i>t&&(["queue","drop","charge","plug_wait","burn","off","empty"].includes(f[1])||(stage5x&&f[0]&&key(f[0])===key(map.exit)&&key(r.frames[i-1][0])!==key(map.exit))));
    const until=stop<0?r.frames.length-1:stop;
    const actual=r.events.filter(([at,kind])=>at>t&&at<=until&&["pick","fill"].includes(kind));
    const plan=[first,...tail];
    let n=0;
    while(n<plan.length&&actual[n]&&point(actual[n][2])===point(plan[n]))n++;
    const delivered=r.events.find(([at,kind])=>at===until&&kind==="drop");
    return bot(id)+" · Đến tick "+until+", đã ghé đúng thứ tự "+n+"/"+plan.length+" điểm. Cả chuyến giao "+
      (delivered?delivered[3]:0)+" điểm, fill "+r.events.filter(([at,kind])=>kind==="fill"&&at<=until&&at>r.frames.slice(0,t+1).findLastIndex(f=>!f[0]||key(f[0])===key(map.exit))).length+" kiện.";
  }).join(" ");
  $("bundleEvent").textContent=run.metrics.policy===fixed&&!stage5t?"5R · Đối chứng tại cùng tick":here.length?
    here.map(([,id,first,tail])=>bot(id)+" dự kiến "+[first,...tail].map(point).join(" → ")).join(" · "):
    "Kế hoạch ghép đơn · "+events.filter(e=>e[0]<t).length+" / "+events.length;
}

function drawBundles(c,t,dot,text){
  for(const [at,id,first,tail] of run.bundlesS||[]){
    if(at!==t)continue;
    c.save();
    const marks=new Map();
    [first,...tail].forEach(([y,x],index)=>{
      const k=y+","+x;
      if(!marks.has(k))marks.set(k,{y,x,steps:[]});
      marks.get(k).steps.push(index+1);
    });
    for(const {x,y,steps} of marks.values()){
      const radius=steps.length>1?1.3:.9;
      dot(x,y,radius+.15,"white");
      dot(x,y,radius,colors[id]);
      text(steps.join("·"),x,y,steps.length>1 ? .72 : 1.05,"white");
    }
    c.restore();
  }
}
