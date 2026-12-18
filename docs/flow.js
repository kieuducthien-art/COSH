"use strict";
function setupFlow(section,info){
  document.title="COSH · 5P · Né người trong kho";
  document.querySelector("h1").textContent="5P · Ba xe và năm người đi bộ";
  section.querySelector("h2").textContent="Lửa gần cửa · 5O → 5P";
  const guide=section.querySelector('a[href*="GIAI_PHAU"]');
  guide.href="guide.html#5p";
  guide.textContent="Cách 5P chọn đường và cách đọc kết quả ↗";
  $("relayScope").replaceChildren(new Option(challenger.holdout+" seed độc lập","holdout"),new Option(stage5ac?"60 seed phát triển":"100 seed phát triển","all"),new Option(challenger.stress+" seed hồi quy","stress"));
  $("learning").textContent="5P học tiếp ba mạng Double-DQN từ 5O trên "+challenger.episodes+" ca có năm người. Mạng phân công nhận 84 biến, trong đó có mật độ người và khoảng cách dự kiến trên đường tới kệ. Chọn mốc "+challenger.selected+" qua kiểm định.";
  info.textContent="5O được chạy lại với cùng năm người, lửa và đơn hàng. Thẻ trên cùng tính các ca phát lại. Bảng đối chiếu mở sẵn bộ độc lập.";
  $("floor").insertAdjacentHTML("afterend",`<div id="sensor">
    <div class="line"><strong>Vùng nhận biết · 3 ô</strong><label><input id="sensorShow" type="checkbox" checked> Hiện vùng và đường né</label></div>
    <div id="sensorCars"></div>
    <div class="line"><span id="sensorAction"></span><button id="nextAvoid">Lần né tiếp theo</button></div>
    <small>N1–N5 là người đi bộ. Ô viền tím là bước cũ, đường xanh đứt là phương án mới. Chỉ bước đầu được thực hiện.</small>
  </div>`);
  if(stage5s)setupBundles(section,info,guide);
  else if(stage5r)setupCrossing(section,info,guide);
  else if(stage5q)setupYield(section,info,guide);
  $("sensorShow").onchange=draw;
  $("nextAvoid").onclick=()=>{
    const choices=run.avoidance||[];
    const evt=choices.find(e=>e[0]>tick())||choices[0];
    if(evt)seek(evt[0]);
  };
}
function sightings(t){
  return run.robots.map(r=>{
    const frame=r.frames[t],p=frame[0];
    return !onFloor(frame)?[]:scenario.people[t].flatMap(([y,x],j)=>{
      const d=Math.abs(y-p[0])+Math.abs(x-p[1]);
      return d<=3?["N"+(j+1)+" · "+d+" ô"]:[];
    });
  });
}
function flowPanel(t){
  const visible=sightings(t);
  $("sensorCars").replaceChildren(...visible.map((list,i)=>{
    const label=document.createElement("span");
    label.textContent=bot(i)+" · "+(!onFloor(run.robots[i].frames[t])?"Ngoài sàn":list.join(", ")||"Vùng trống");
    if(list.length)label.className="detected";
    return label;
  }));
  const choices=run.avoidance||[],now=choices.filter(e=>e[0]===t);
  $("nextAvoid").disabled=!choices.length;
  $("nextAvoid").textContent=choices.some(e=>e[0]>t)?"Lần né tiếp theo":"Xem từ lần né đầu";
  $("sensorAction").textContent=run.metrics.policy===fixed&&!stage5q?"5O · Hiển thị vùng 3 ô để đối chiếu.":now.length?now.map(([at,i,ids,old,next])=>bot(i)+(key(next)===key(run.robots[i].frames[t][0])?" chờ":" đổi đường")+" · ("+old+") → ("+next+")").join(" | "):"Đã đổi bước "+choices.filter(e=>e[0]<t).length+" / "+choices.length+" lần";
}
function drawFlow(c,t,s,rect,dot,text,interpolate){
  const show=$("sensorShow").checked,seen=sightings(t);
  if(show)run.robots.forEach((r,i)=>{
    if(!onFloor(r.frames[t]))return;
    const [y,x]=r.frames[t][0];
    const color=seen[i].length?"#b55609":colors[i];
    c.save();
    c.strokeStyle=color;c.lineWidth=1.3/s;
    for(let j=-3;j<=3;j++){
      const w=3-Math.abs(j);
      const lo=Math.max(0,x-w),hi=Math.min(map.width-1,x+w);
      if(y+j<0||y+j>=map.height)continue;
      rect(lo,y+j,hi-lo+1,1,color+(seen[i].length?"2d":"15"));
      for(let k=lo;k<=hi;k++)for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
        if(Math.abs(k-x+dx)+Math.abs(j+dy)<=3)continue;
        const a=k+.5+dx*.5,b=y+j+.5+dy*.5;
        c.beginPath();c.moveTo(a-dy*.5,b-dx*.5);c.lineTo(a+dy*.5,b+dx*.5);c.stroke();
      }
    }
    c.restore();
  });
  if(show)for(const [at,i,,old,next,plan] of run.avoidance||[]){
    if(at!==t)continue;
    c.save();c.lineWidth=.12;c.strokeStyle="#8239a6";
    c.strokeRect(old[1]+.08,old[0]+.08,.84,.84);
    c.strokeStyle="#006950";c.lineWidth=.18;c.setLineDash([.28,.13]);
    c.beginPath();const [y,x]=run.robots[i].frames[t][0];c.moveTo(x+.5,y+.5);
    for(const [a,b] of plan)c.lineTo(b+.5,a+.5);
    c.stroke();c.restore();
  }
  if(stage5s)drawBundles(c,t,dot,text);
  if(stage5t)drawEscape(c,t);
  if(stage5v)drawPassage(c,t);
  scenario.people[t].forEach((p,i)=>{
    const [y,x]=interpolate(p,scenario.people[t+1]?.[i]);
    const hit=seen.some(group=>group.some(v=>v.startsWith("N"+(i+1)+" ")));
    dot(x,y,.62,hit?"#f7b748":"#ffffff");dot(x,y,.49,"#643294");
    if(s>10)text("N"+(i+1),x,y,.49,"white");
    else dot(x,y,.22,"#ffe0ae");
  });
}
function flowPairs(scope,region){
  let details=$("flowPairs");
  if(!details){
    details=document.createElement("details");
    details.id="flowPairs";
    details.innerHTML=`<summary></summary><div class="line"><label>Sắp xếp theo <select id="flowSort">
      <option value="seed">Seed</option><option value="high">Tăng giao nhiều nhất</option>
      <option value="low">Giảm giao nhiều nhất</option><option value="saving">Tiết kiệm mana</option>
      <option value="fill">Tăng fill nhiều nhất</option></select></label></div>
      <div class="flowTable" tabindex="0"><table><thead><tr><th>Seed</th><th>Lửa cách cửa</th>
      <th>Giao 5O → 5P</th><th>Δ giao</th><th>Fill 5O → 5P</th><th>Mana 5O → 5P</th>
      <th>Xe cháy 5O → 5P</th><th>Chạm 0 5O → 5P</th><th>Δ điểm tổng</th></tr></thead><tbody></tbody></table></div>`;
    if(stage5q)for(const th of details.querySelectorAll("th"))th.textContent=th.textContent.replace("5O → 5P",stage5ac?"5AB → 5AC":stage5ab?"5AA → 5AB":stage5aa?"5Z → 5AA":stage5z?"5Y → 5Z":stage5y?"5X → 5Y":stage5x?"5W → 5X":stage5w?"5V → 5W":stage5v?"5U → 5V":stage5u?"5T → 5U":stage5t?"5S → 5T":stage5s?"5R → 5S":stage5r?"5Q → 5R":"5P → 5Q");
    if(stage5s){
      details.querySelector("select").add(new Option("Giảm chuyến tay không","empty"));
      for(const name of [stage5ac?"Tay không 5AB → 5AC":stage5ab?"Tay không 5AA → 5AB":stage5aa?"Tay không 5Z → 5AA":stage5z?"Tay không 5Y → 5Z":stage5y?"Tay không 5X → 5Y":stage5x?"Tay không 5W → 5X":stage5w?"Tay không 5V → 5W":stage5v?"Tay không 5U → 5V":stage5u?"Tay không 5T → 5U":stage5t?"Tay không 5S → 5T":"Tay không 5R → 5S",stage5ac?"≥ 2 việc 5AB → 5AC":stage5ab?"≥ 2 việc 5AA → 5AB":stage5aa?"≥ 2 việc 5Z → 5AA":stage5z?"≥ 2 việc 5Y → 5Z":stage5y?"≥ 2 việc 5X → 5Y":stage5x?"≥ 2 việc 5W → 5X":stage5w?"≥ 2 việc 5V → 5W":stage5v?"≥ 2 việc 5U → 5V":stage5u?"≥ 2 việc 5T → 5U":stage5t?"≥ 2 việc 5S → 5T":"≥ 2 việc 5R → 5S"]){
        const th=document.createElement("th");
        th.textContent=name;
        details.querySelector("thead tr").append(th);
      }
    }
    $("relayTiming").after(details);
    $("flowSort").onchange=()=>flowPairs($("relayScope").value,$("relayFire").value);
  }
  details.hidden=scope!=="holdout";
  if(details.hidden)return;
  const data=new Map();
  for(const r of challenger.unseen){
    if(region!=="near"&&(region==="close")!==(r.distance<=12))continue;
    if(!data.has(r.seed))data.set(r.seed,{});
    data.get(r.seed)[r.policy]=r;
  }
  details.querySelector("summary").textContent="Chi tiết "+data.size+" cặp độc lập · "+(chargeData.mixed?"Lấy + fill":"Chỉ lấy");
  let wins=$("pairWins");
  if(!wins){
    wins=document.createElement("p");
    wins.id="pairWins";
    details.querySelector("summary").after(wins);
  }
  const tally=(k,sign=1)=>{
    const diffs=[...data.values()].map(d=>sign*(d[learned][k]-d[fixed][k]));
    return [1,0,-1].map(v=>diffs.filter(n=>Math.sign(n)===v).length).join(" / ");
  };
  wins.textContent=(stage5ac?"Số ca 5AC tốt hơn / bằng / kém 5AB":stage5ab?"Số ca 5AB tốt hơn / bằng / kém 5AA":stage5aa?"Số ca 5AA tốt hơn / bằng / kém 5Z":stage5z?"Số ca 5Z tốt hơn / bằng / kém 5Y":stage5y?"Số ca 5Y tốt hơn / bằng / kém 5X":stage5x?"Số ca 5X tốt hơn / bằng / kém 5W":stage5w?"Số ca 5W tốt hơn / bằng / kém 5V":stage5v?"Số ca 5V tốt hơn / bằng / kém 5U":stage5u?"Số ca 5U tốt hơn / bằng / kém 5T":stage5t?"Số ca 5T tốt hơn / bằng / kém 5S":stage5s?"Số ca 5S tốt hơn / bằng / kém 5R":stage5r?"Số ca 5R tốt hơn / bằng / kém 5Q":stage5q?"Số ca 5Q tốt hơn / bằng / kém 5P":"Số ca 5P tốt hơn / bằng / kém 5O")+" · Giá trị giao "+tally("delivered")+
    (chargeData.mixed?" · Kiện fill "+tally("fills"):"")+" · Tiết kiệm mana "+tally("mana_used",-1);
  if(stage5s)wins.textContent+=" · Giảm chuyến tay không "+tally("empty_returns",-1);
  const body=details.querySelector("tbody");
  body.replaceChildren();
  const order=$("flowSort").value;
  const score=d=>{
    const diff=k=>d[learned][k]-d[fixed][k];
    if(order==="empty")return diff("empty_returns");
    return order==="seed"?d[fixed].seed:order==="saving"?diff("mana_used"):order==="fill"?-diff("fills"):order==="high"?-diff("delivered"):diff("delivered");
  };
  for(const item of [...data.values()].sort((a,b)=>score(a)-score(b))){
    const a=item[fixed],b=item[learned],row=body.insertRow();
    const pair=k=>format(a[k])+" → "+format(b[k]);
    for(const v of [a.seed,a.distance+" ô",pair("delivered"),signedJoint(b.delivered-a.delivered),
      pair("fills"),pair("mana_used"),pair("burned"),pair("zero"),signedJoint(b.total-a.total)])row.insertCell().textContent=v;
    if(stage5s)for(const k of ["empty_returns","multi"])row.insertCell().textContent=pair(k);
  }
}
function flowReport(rows,scope){
  flowPairs(scope,$("relayFire").value);
  if(stage5s)return bundlesReport(rows,scope);
  if(stage5r)return crossingReport(rows,scope);
  if(stage5q)return yieldReport(rows,scope);
  const total=(p,k)=>rows.filter(r=>r.policy===p).reduce((v,r)=>v+r[k],0);
  const note=document.createElement("p");
  const pair=k=>policies.map(p=>format(total(p,k))).join(" → ");
  note.textContent="Xe cách người tối đa 1 ô · "+pair("close")+" lượt xe–tick. Trong 3 ô · "+pair("detections")+" lượt. 5P đã đổi bước hoặc chờ "+format(total(learned,"reroutes"))+" lần khi nhận biết người.";
  const summary=document.createElement("p");
  const change=(m,k)=>rows.find(r=>r.policy===learned&&r.mixed===m)[k]-rows.find(r=>r.policy===fixed&&r.mixed===m)[k];
  const sign=x=>(x>0?"+":"")+format(x);
  const both=change(true,"g")>0&&change(false,"g")>0&&change(true,"cartons")>0;
  const safe=rows.filter(r=>r.policy===learned).every(r=>!r.zero&&!r.burned);
  summary.textContent="So với 5O, điểm giao mỗi ca của 5P thay đổi "+sign(change(false,"g"))+" khi chỉ lấy và "+sign(change(true,"g"))+" khi lấy + fill. Tổng số kiện fill thay đổi "+sign(change(true,"cartons"))+". "+
    (both?"Giá trị giao và số kiện fill đều tăng.":"Chưa tăng đồng thời cả ba chỉ số.")+
    (safe?" Không ghi nhận xe 5P cháy hay chạm 0 mana trong nhóm này.":" Có sự cố ở nhóm này, xem bảng an toàn phía trên.");
  $("relayTiming").append(summary);
  $("relayTiming").append(note);
  $("auditNote").textContent=scope==="holdout"?challenger.independentNote:scope==="stress"?"Nhóm hồi quy gồm cả các ca từng phát hiện lỗi mất đường về. Đã dùng nhóm này để điều chỉnh luật.":"Bộ phát triển đã dùng để điều chỉnh luật. Chuyển sang bộ độc lập để đánh giá trên ca mới.";
  $("relayScopeNote").textContent=rows[0].count+" cặp ca mỗi chế độ. 5O và 5P gặp cùng năm người. Các thẻ mở ví dụ trong 20 ca phát lại của bộ phát triển.";
}

