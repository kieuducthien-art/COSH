"use strict";
function setupRoutes(section,info,guide){
  document.title="COSH · 5T · Ghép đơn và đường về";
  document.querySelector("h1").textContent="5T · Ghép đơn và chọn lối về";
  section.querySelector("h2").textContent="Lửa gần cửa · 5S → 5T";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5t";
  guide.textContent="Xem thuật toán 5T và cách kiểm tra ↗";
  $("learning").textContent="5T học tiếp ba mạng từ 5S qua "+challenger.episodes+" ca. Mốc "+challenger.selected+" có điểm kiểm định cao nhất. Mạng phân công nhận 118 biến. Xe xem xét giá trị của các điểm lấy thêm, chi phí xoay và thời gian còn lại trước khi lửa có thể chặn lối về. Xe nhận biết người trong bán kính 3 ô.";
  info.textContent="So sánh 5S và 5T với cùng năm người đi bộ, lửa và đơn hàng. Mỗi chế độ có 20 ca phát lại. Bảng bên dưới đối chiếu thêm 5O và 5R trên cùng bộ ca.";
  $("sensor").insertAdjacentHTML("beforeend",`<div class="line" style="border-top:1px solid #d7e6e9;padding-top:10px;margin-top:10px"><span id="routeEvent"></span><button id="nextRoute">Đổi lối về</button></div>`);
  if(stage5v){
    setupPassage(section,info,guide);
    if(stage5aa)setupHandoff(section,info,guide);
    else if(stage5z)setupChain(section,info,guide);
    else if(stage5y)setupProbability(section,info,guide);
    else if(stage5x)setupAccept(section,info,guide);
    else if(stage5w)setupFinish(section,info,guide);
  }
  else if(stage5u)setupLocal(section,info,guide);
  else $("sensor").insertAdjacentHTML("beforeend",'<a href="?stage=5t&amp;mode=mixed&amp;seed=270000&amp;tick=50#sensor">Xem R1 đổi lối về sau khi lấy ba kiện ↗</a>');
  $("nextRoute").onclick=()=>{
    const events=run.diversions||[];
    const next=events.find(e=>e[0]>tick())||events[0];
    if(next)seek(next[0]);
  };
}
function routePanel(t){
  if(stage5v)showPassage(t);
  if(stage5aa)showHandoff(t);
  else if(stage5y)showProbability(t);
  else if(stage5x)showAccept(t);
  else if(stage5w)showFinish(t);
  const events=run.diversions||[];
  const here=events.filter(e=>e[0]===t);
  $("nextRoute").disabled=!events.length;
  $("routeEvent").textContent=run.metrics.policy===fixed&&!stage5u?"5S · Đối chứng tại cùng tick":here.length?
    here.map(([,i,a,b])=>bot(i)+" đổi bước về từ ("+a+") sang ("+b+"). Đường xanh là dự kiến.").join(" · "):
    "Lần đổi lối về để tránh lửa · "+events.filter(e=>e[0]<t).length+" / "+events.length;
}
function drawEscape(c,t){
  for(const [at,i,old,step,path] of run.diversions||[]){
    if(at!==t)continue;
    c.save();
    c.lineWidth=.2;c.strokeStyle="#cc4f16";
    c.strokeRect(old[1]+.05,old[0]+.05,.9,.9);
    c.strokeStyle="#0364c4";c.setLineDash([.5,.2]);
    c.beginPath();
    const [y,x]=run.robots[i].frames[t][0];
    c.moveTo(x+.5,y+.5);
    for(const [a,b] of path)c.lineTo(b+.5,a+.5);
    c.stroke();c.restore();
  }
}
function routeReport(panel,scope,rows){
  $("auditNote").textContent=scope==="holdout"?challenger.independentNote:scope==="stress"?
    "Bộ hồi quy gồm các ca rủi ro và toàn bộ 200 seed của hai đợt thử trước. Trước khi sửa lối về ở phía bắc, 5T có xe cháy tại seed 290075 ở cả hai chế độ.":
    "100 seed 270000–270099 từng dùng để đánh giá 5S. Bộ này dùng để điều chỉnh 5T.";
  if(stage5u&&scope!=="holdout")$("auditNote").textContent=scope==="stress"?
    "Bộ hồi quy gồm các ca có lối về bị lửa chặn. Đã dùng để sửa luật, không tính vào bộ độc lập.":
    stage5ac?"60 seed 620000–620059 dùng để điều chỉnh 5AC, lửa cách cửa 13–18 ô.":stage5ab?"100 seed 510000–510099 dùng để kiểm tra 5AA và điều chỉnh 5AB.":stage5aa?"100 seed 470000–470099 dùng để kiểm tra 5Z và điều chỉnh 5AA.":stage5z?"100 seed 430000–430099 dùng để kiểm tra 5Y và điều chỉnh 5Z.":stage5y?"100 seed 390000–390099 dùng để kiểm tra 5X và điều chỉnh 5Y.":
    stage5x?"100 seed 370000–370099 dùng để kiểm tra 5W và điều chỉnh 5X.":
    stage5w?"100 seed 350000–350099 dùng để kiểm tra 5V và điều chỉnh 5W.":
    stage5v?"100 seed 330000–330099 dùng để kiểm tra 5U và điều chỉnh 5V.":
    "100 seed 310000–310099 đã dùng để kiểm tra 5T và điều chỉnh 5U.";
  if(scope==="holdout")pairedOutcomes(panel);
  if(scope!=="holdout"||$("relayFire").value!=="near")return;
  const audit=document.createElement("div");
  audit.id="routeAudit";
  audit.innerHTML="<h3>Từ dự kiến đến giao hàng · "+learned.split(" ")[0]+"</h3>";
  for(const a of challenger.audit){
    const line=document.createElement("p");
    line.textContent=(a.mixed?"Lấy + fill":"Chỉ lấy")+" · "+a.planned+" kế hoạch. Xe làm đúng hai điểm đầu và giao hàng "+a.followed+" lần, hoàn tất cả chuỗi "+a.completed+" lần. Trùng ô "+a.conflicts+" · Đổi chỗ trực diện "+a.swaps+".";
    audit.append(line);
  }
  audit.insertAdjacentHTML("beforeend","<small>Mỗi lần lập lại kế hoạch tính riêng. Một chuyến có thể có nhiều kế hoạch. Kiểm tra va chạm xét cả người và xe khác.</small>");
  if(stage5aa)handoffReport(audit);
  else if(stage5z)chainReport(audit);
  else if(stage5y)probabilityReport(audit);
  else if(stage5x)acceptReport(audit);
  else if(stage5w)finishReport(audit);
  if(stage5v)forecastReport(audit);
  panel.append(audit);
}

function pairedOutcomes(panel){
  const region=$("relayFire").value;
  const pairs=new Map();
  for(const r of challenger.unseen){
    if(region!=="near"&&(region==="close")!==(r.distance<=12))continue;
    if(!pairs.has(r.seed))pairs.set(r.seed,{});
    pairs.get(r.seed)[r.policy]=r;
  }
  const area=document.createElement("div");
  area.id="routeOutcomes";
  area.innerHTML="<h3>So từng cặp ca · "+(chargeData.mixed?"Lấy + fill":"Chỉ lấy")+"</h3><p>Trên "+pairs.size+" seed cùng điều kiện, mỗi thanh chia theo số ca "+learned.split(" ")[0]+" tốt hơn, bằng hoặc kém "+fixed.split(" ")[0]+". Với mana và chuyến tay không, giảm là tốt hơn.</p>";
  for(const [label,key,sign] of [["Giá trị giao","delivered",1],["Số kiện fill","fills",1],["Tay không","empty_returns",-1],["Mana","mana_used",-1],["Điểm tổng","total",1]]){
    if(!chargeData.mixed&&key==="fills")continue;
    const outcomes=[0,0,0];
    for(const p of pairs.values())outcomes[1-Math.sign(sign*(p[learned][key]-p[fixed][key]))]++;
    const line=document.createElement("div");
    line.style.cssText="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:10px 0;font-size:13px";
    const name=document.createElement("strong");
    name.style.width="106px";
    name.textContent=label;
    const strip=document.createElement("div");
    strip.style.cssText="display:flex;flex:1 0 170px;height:13px;overflow:hidden;border-radius:4px";
    strip.setAttribute("aria-hidden","true");
    outcomes.forEach((n,i)=>{
      const part=document.createElement("span");
      part.style.width=100*n/Math.max(1,pairs.size)+"%";
      part.style.background=["#087b68","#c9d9df","#c75824"][i];
      strip.append(part);
    });
    const value=document.createElement("span");
    value.style.cssText="width:228px;font-variant-numeric:tabular-nums";
    value.innerHTML="<b style='color:#006b57'>"+outcomes[0]+" tốt hơn</b> · "+outcomes[1]+" bằng · <b style='color:#9d4017'>"+outcomes[2]+" kém</b>";
    line.append(name,strip,value);area.append(line);
  }
  panel.append(area);
}

function pairedTable(panel,stats,current,ref){
  const sample=document.createElement("div");
  sample.innerHTML=`<h3>Chênh lệch trung bình mỗi ca · ${current} so với ${ref}</h3>
    <div class="flowTable" tabindex="0"><table><thead><tr><th>Chỉ số</th><th>Chỉ lấy</th><th>Lấy + fill</th><th>Hai chế độ</th></tr></thead><tbody></tbody></table></div>
    <small>Mỗi ô ghi mức thay đổi và khoảng bootstrap 95% trong ngoặc. Lấy mẫu lại 10.000 lần theo seed, giữ hai chế độ cùng nhau. Với mana và tay không, giảm là tốt hơn. Khoảng chứa 0 cho thấy chiều thay đổi chưa rõ trên bộ mẫu này. Các khoảng được tính riêng cho từng chỉ số.</small>
    <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p${current.toLowerCase()}_paired.csv">Xem bảng ghép cặp với 5O, 5S và ${ref} ↗</a>`;
  const fmt=n=>(n>0?"+":"")+n.toLocaleString("vi-VN",{maximumFractionDigits:3});
  for(const [k,name] of Object.entries({delivered:"Giao",fills:"Kiện fill",empty_returns:"Tay không",mana_used:"Mana",total:"Điểm tổng"})){
    const tr=sample.querySelector("tbody").insertRow();
    tr.insertCell().textContent=name;
    for(const mode of ["pick","mixed","both"]){
      const entry=stats.find(r=>r.mode===mode&&r.metric===k&&r.reference===ref);
      tr.insertCell().textContent=entry?fmt(entry.delta)+" ("+fmt(entry.lo)+" đến "+fmt(entry.hi)+")":"—";
    }
  }
  panel.append(sample);
}
