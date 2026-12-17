"use strict";
const el = id => document.getElementById(id);
const maps = warehouseData.maps;
const traps = warehouseData.traps;
const params=new URLSearchParams(location.search);
const hybrid=params.get("study")==="hybrid";
const riskStudy=params.get("study")==="return";
const learned="Double-DQN",combined="DQN + D*";
const direct="DQN 4C",guarded="4C + Guard";
const baseline=riskStudy?direct:hybrid?learned:"A*",variant=riskStudy?guarded:hybrid?combined:"D* Lite";
const totalNodes=r=>r.expanded+r.analysis.reduce((n,a)=>n+(a.guard?.nodes||0),0);
const policies=hybrid?["A*","D* Lite",learned,combined]:Object.keys(maps[0].cases[0].runs);
if(riskStudy){
  policies.push(combined,direct,guarded);
  for(const m of maps)for(const c of m.cases)Object.assign(c.runs,{[combined]:c.hybrid,[direct]:c.direct,[guarded]:c.guarded});
  el("study").value="return";
  el("pairs").hidden=el("examples").hidden=false;
  el("timeline").style.height="243px";
  document.querySelector("h1").textContent="Đường về trong kho cháy";
  document.querySelector("#pairs h2").textContent="Bật kiểm tra đường về có lợi khi nào?";
  el("pairHelp").textContent="DQN 4C và 4C + Guard dùng cùng mạng đã học với D* Lite. Vệt tím là đường của xe còn lại. Các ô đánh số là 50 seed đối chứng của kho đang chọn. Mũi tên cho biết thay đổi điểm khi bật kiểm tra.";
  document.querySelector("#overall small").textContent="Tầng 5 · 2 kho × 50 seed × 7 cấu hình";
  document.querySelector("#overall th:last-child").textContent="So với DQN 4C · thắng / hòa / thua";
  document.querySelector("#overall p:last-child").textContent="100 lượt cho mỗi cấu hình, cùng kho và seed. Không tính 126 lượt bẫy. Giao hàng yêu cầu có hàng tại cửa. Thắng, hòa, thua dựa trên điểm ròng. Tổng đỉnh mở tính cả tìm đường kiểm tra. Ô xanh đánh dấu điểm và tỷ lệ giao cao nhất, tỷ lệ cháy và số đỉnh mở thấp nhất.";
}
if(hybrid){
  for(const m of maps)for(const c of m.cases)c.runs[combined]=c.hybrid;
  el("study").value="hybrid";
  el("pairs").hidden=false;
  document.querySelector("h1").textContent="Tầng 4 · Chọn đích và dẫn đường";
  document.querySelector("#overall th:last-child").textContent="So với DQN + A* · thắng / hòa / thua";
}
el("study").onchange=()=>{
  const query=new URLSearchParams({study:el("study").value,width:warehouse.width});
  const i=+el("scene").value;
  if(i<traps.length)query.set("trap",i+1);
  else query.set("seed",i-traps.length);
  location.search=query.toString();
};
const explain = {
  [direct]:["Qθ(s,a) → D* Lite","Mạng học trong 240 chuyến do D* Lite dẫn đường. Xe thực hiện lựa chọn Q cao nhất rồi đánh giá lại sau mỗi chặng."],
  [guarded]:["M = min(T − L, minᵢ(dᵢ / 2p − tᵢ)) − 2","Kiểm tra đường đến kệ, thời gian nâng và đường về. Nếu M ≤ 0 hoặc mất đường, xe có hàng sẽ về, xe trống thử ngăn khác."],
  [combined]:["a* = arg max Qθ(s, a) · g(u) ≠ rhs(u)","Double-DQN chọn mục tiêu. D* Lite sửa các khoảng cách chưa nhất quán khi lửa hoặc người làm đổi ô bị chặn. Trọng số mạng giống hệt Double-DQN đi với A*."],
  "A*":["f(n) = g(n) + h(n)","g là số bước đã đi từ đầu lần tìm, h là Manhattan tới đích. Khi vùng cấm đổi, xe tìm lại đường và ưu tiên g lớn nếu bằng f."],
  "D* Lite":["rhs(u) = minᵥ [c(u,v) + g(v)]","g là chi phí đã lưu tới đích. Khi đường bị chặn, xe sửa các đỉnh có g khác rhs rồi tái sử dụng phần còn hợp lệ."],
  "Utility":["U = V × R / (1 + d + z)","V là giá trị, d là số bước ước lượng, z là tick nâng. R giảm khi gần lửa hoặc thiếu thời gian. Xe tránh cả các ô sát lửa."],
  "Double-DQN":["a* = arg maxₐ Qθ(s, a)","Mạng chấm 21 đặc trưng của từng lựa chọn lấy hàng hoặc về cửa. Mạng đích đánh giá lựa chọn khi huấn luyện. A* lái xe tới đích đã chọn."]
};
const mode = {go:["Tới kệ","#3779b8"],lift:["Nâng","#dd9420"],home:["Về cửa","#128273"],yield:["Nhường","#8951b3"]};
const result = {delivered:"Đã về cửa",burned:"Xe cháy",stranded:"Kẹt",timeout:"Hết giờ",conflict:"Gặp người"};
const num = x => x.toLocaleString("vi-VN",{maximumFractionDigits:2});
const same = (a,b) => String(a)===String(b);
const clamp = (x,lo,hi) => Math.min(hi,Math.max(lo,x));
const label = (slot) => slot ? "("+slot.join(", ")+")" : "Exit";
const collection = (selector,labels) => labels.forEach((name,i)=>selector.add(new Option(name,i)));
collection(el("size"),maps.map(m=>"Kho "+m.name));
collection(el("algorithm"),policies);
const seedCount = maps[0].cases.length-traps.length;
for(const [name,options] of [
  ["Bẫy trước · trong · sau di chuyển",traps.map(([s],i)=>(i+1)+" · "+s)],
  ["Đối chứng trong notebook 04",Array.from({length:seedCount},(_,i)=>"Thực nghiệm · Seed "+i)]
]){
  const group=document.createElement("optgroup");
  group.label=name;
  el("scene").append(group);
  for(const text of options)group.append(new Option(text,el("scene").length));
}
const trap=Number(params.get("trap"));
const seed=params.has("seed")?Number(params.get("seed")):7;
el("scene").value=Number.isInteger(trap)&&trap>=1&&trap<=traps.length?trap-1:
  traps.length+(Number.isInteger(seed)&&seed>=0&&seed<seedCount?seed:7);
el("size").value=params.get("width")==="120"?1:0;
el("algorithm").value=Math.max(0,policies.indexOf(params.get("policy")||(riskStudy?guarded:hybrid?combined:"A*")));
el("phases").innerHTML=Object.values(mode).map(([s,c])=>'<span><i style="--c:'+c+'"></i>'+s+'</span>').join("");
let warehouse,scenario,run,policy,longest,progress=0,playing=false,wide=false,previous=null,frame=null;
const tick = () => Math.floor(progress);
const finish = () => run.path.length-1;
const interp = (arr,t) => {
  const a=arr[Math.floor(t)], b=arr[Math.min(arr.length-1,Math.floor(t)+1)];
  return a.map((v,i)=>v+(b[i]-v)*(t%1));
};
function context(canvas){
  const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio,2);
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
  }
  const c=canvas.getContext("2d");
  c.setTransform(dpr,0,0,dpr,0,0);
  c.clearRect(0,0,w,h);
  return [c,w,h];
}
function unpack(encoded){
  const data=atob(encoded),cells=[];
  for(let i=0;i<data.length;i+=2){
    const id=data.charCodeAt(i)+256*data.charCodeAt(i+1);
    cells.push([Math.floor(id/warehouse.width),id%warehouse.width]);
  }
  return cells;
}
function drawMap(){
  const [c,w,h]=context(el("map"));
  const t=tick(), pos=interp(run.path,progress);
  const scale=wide ? Math.min(w/warehouse.width,h/warehouse.height) :
    Math.min(Math.max(20,w/24),h/10);
  const sx=scale*warehouse.width,sy=scale*warehouse.height;
  const offset=(size,full,p)=>full<=size?(size-full)/2:clamp(size/2-(p+.5)*scale,size-full,0);
  const ox=offset(w,sx,pos[1]),oy=offset(h,sy,pos[0]);
  c.save();c.translate(ox,oy);c.scale(scale,scale);
  const rect=(x,y,width,height,color,r=0)=>{
    c.fillStyle=color;
    if(!r||!c.roundRect)c.fillRect(x,y,width,height);
    else{c.beginPath();c.roundRect(x,y,width,height,r);c.fill();}
  };
  function dot(x,y,r,color){
    c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
  }
  function text(s,x,y,size,color){
    c.fillStyle=color;c.textAlign="center";c.textBaseline="middle";
    c.font="bold "+size+"px Segoe UI, sans-serif";c.fillText(s,x,y);
  }
  const inside=([y,x])=>x*scale+ox>=-scale && x*scale+ox<w && y*scale+oy>=-scale && y*scale+oy<h;
  rect(0,0,warehouse.width,warehouse.height,"#eaf0ec");
  if(scale>=12){
    for(let i=0;i<=warehouse.width;i++)rect(i,0,.018,warehouse.height,"#d5e0db");
    for(let i=0;i<=warehouse.height;i++)rect(0,i,warehouse.width,.018,"#d5e0db");
  }
  for(const [y,x] of warehouse.walls)rect(x,y,1,1,"#29424b");
  for(const [y,x] of warehouse.racks){
    if(!inside([y,x]))continue;
    rect(x+.055,y+.025,.89,.96,"#748891",.06);
    if(scale>11){
      rect(x+.125,y+.08,.75,.77,"#afbdc1",.04);
      rect(x+.22,y+.16,.56,.6,"#cbd4d1",.04);
      rect(x+.45,y+.16,.09,.6,"#aabbb9");
      rect(x+.04,y+.88,.92,.07,"#637882");
    }
  }
  for(const [y,x] of warehouse.openings){
    rect(x,y,1,1,"#dbede6");rect(x,y,.98,.09,"#79a997");rect(x,y+.91,.98,.09,"#79a997");
  }
  const completed=run.plans.filter(plan=>plan[0]<=t);
  const lastPlan=completed[completed.length-1];
  const total=completed.reduce((sum,plan)=>sum+plan[1],0);
  el("plan").textContent=lastPlan?
    "Lần lập đường "+completed.length+" ở tick "+lastPlan[0]+" mở "+lastPlan[1]+" đỉnh. Đã mở "+total+" đỉnh để dẫn đường từ đầu chuyến.":
    "Chưa lập đường cho chặng di chuyển.";
  if(lastPlan && el("search").checked){
    for(const [y,x] of unpack(lastPlan[2]))rect(x+.05,y+.05,.9,.9,"#92b9e782");
    const remaining=unpack(lastPlan[3]);
    const from=remaining.findIndex(p=>same(p,run.path[t]));
    if(from>=0 && t<finish()){
      c.save();
      c.beginPath();
      for(const [y,x] of remaining.slice(from))c.lineTo(x+.5,y+.5);
      c.setLineDash([.23,.15]);
      c.strokeStyle="#225b8a";c.lineWidth=Math.max(.07,1/scale);
      c.stroke();c.restore();
    }
  }
  const burned=new Set();
  for(const [at,y,x] of scenario.fire){
    if(at>t)break;
    burned.add(y+","+x);
    if(!inside([y,x]))continue;
    rect(x,y,1,1,"#ef9971");
    dot(x+.5,y+.5,.43,"#d84f31");
    const flicker=.075*Math.sin(progress*7+x*y);
    c.beginPath();c.moveTo(x+.25,y+.64);c.lineTo(x+.57+flicker,y+.1);
    c.lineTo(x+.74,y+.67);c.quadraticCurveTo(x+.53,y+1,x+.25,y+.64);
    c.fillStyle="#ffce63";c.fill();
  }
  const collected=run.picks.filter(([at])=>at<=t);
  const chosen=run.choices[choiceIndex(t)];
  const slots=new Map();
  for(const [slot,sku] of scenario.items){
    const [y,x,z]=slot;
    if(burned.has(y+","+x)||collected.some(p=>same(p[1],slot)))continue;
    if(scenario.stock&&scenario.stock[0]<=t&&same(slot,scenario.stock[1]))continue;
    const key=y+","+x;
    if(!slots.has(key)||same(slot,chosen?.[1]))slots.set(key,[y,x,z,sku]);
  }
  for(const [y,x,z,sku] of slots.values()){
    rect(x+.06,y+.06,.88,.88,"#087c6b",.14);
    if(scale>=14)text(sku+z,x+.5,y+.5,.45,"white");
  }
  const [ey,ex]=warehouse.exit;
  rect(ex,ey,1,1,"#153a41",.09);
  text("⚑",ex+.5,ey+.5,.8,"white");
  if(chosen){
    const [r,col]=chosen[2];
    c.strokeStyle="#275a87";c.lineWidth=.07;
    c.strokeRect(col+.06,r+.06,.88,.88);
  }
  c.beginPath();
  for(let i=0;i<=t;i++)c.lineTo(run.path[i][1]+.5,run.path[i][0]+.5);
  c.lineTo(pos[1]+.5,pos[0]+.5);
  c.strokeStyle="#397cca";c.lineWidth=Math.max(.12,1.6/scale);c.lineJoin="round";c.stroke();
  if((hybrid||riskStudy)&&(policy===variant||policy===baseline)){
    const other=scenario.runs[policy===variant?baseline:variant];
    const end=Math.min(progress,other.modes.length);
    const [r,col]=interp(other.path,end);
    c.save();c.beginPath();
    for(const [y,x] of other.path.slice(0,Math.floor(end)+1))c.lineTo(x+.5,y+.5);
    c.lineTo(col+.5,r+.5);c.setLineDash([.28,.16]);c.strokeStyle="#713692";
    c.lineWidth=Math.max(.085,1.5/scale);c.stroke();c.restore();
    dot(col+.5,r+.5,.29,"#713692");dot(col+.5,r+.5,.13,"white");
  }
  const [hy,hx]=interp(scenario.human,progress);
  dot(hx+.5,hy+.5,1.38,"#974bd428");
  dot(hx+.5,hy+.5,.42,"#7045a3");
  dot(hx+.5,hy+.5,.23,"#ffe6b2");
  rect(hx+.27,hy+.28,.46,.16,"#fdb33b",.07);
  const a=run.path[t],b=run.path[t+1]||a;
  let heading=Math.atan2(b[0]-a[0],b[1]-a[1]);
  if(same(a,b)){
    const face=chosen?.[1];
    if(face)heading=Math.atan2(face[0]-a[0],face[1]-a[1]);
  }
  c.save();c.translate(pos[1]+.5,pos[0]+.5);c.rotate(heading);
  const k=Math.max(1,13/scale);c.scale(k,k);
  dot(0,0,.55,"#ffffffd9");
  for(const y of [-.39,.23]){
    rect(-.34,y,.2,.17,"#182f3a",.04);rect(.17,y,.2,.17,"#182f3a",.04);
  }
  rect(-.47,-.32,.84,.64,"#c57916",.11);
  rect(-.43,-.31,.77,.57,"#ffb434",.08);
  rect(-.22,-.22,.43,.44,"#334a52",.04);
  rect(-.15,-.14,.23,.28,"#f7ca5f",.03);
  rect(.28,-.35,.1,.7,"#142c39");
  for(const y of [-.24,.16])rect(.38,y,.27,.074,"#142c39");
  c.restore();c.restore();
  el("info").textContent="Xe "+label(run.path[t])+" · "+
    (t===finish()&&run.status==="delivered"?"Đã dỡ hàng":"Giỏ "+collected.length+"/3")+
    " · "+burned.size+" ô cháy · "+(scenario.stock&&t>=scenario.stock[0]?"Hết hàng "+label(scenario.stock[1]):"Người "+label(scenario.human[t]));
  const interrupted=run.choices.find(ch=>ch[5]===t);
  let note=chosen? (chosen[1]?"Ngăn "+chosen[4]+" "+label(chosen[1]):"Về Exit"):"Xe vào hốc nhường người";
  if(chosen){
    const metric=criterion();
    if(chosen[1]||metric!=="d + z")note+=" · "+metric+" = "+precise(chosen[3]);
  }
  if(interrupted)note="Hủy "+label(interrupted[1])+" → "+note;
  if(t===finish())note=result[run.status]+" · "+run.delivered+" điểm hàng đã giao";
  el("now").textContent=note;
}
function gantt(){
  const [c,w,h]=context(el("timeline"));
  const left=92,unit=(w-left-13)/longest;
  c.font="12px Segoe UI, sans-serif";
  for(let i=0;i<=4;i++){
    const tick=Math.round(longest*i/4);
    const x=left+tick*unit;
    c.fillStyle="#dde6e3";c.fillRect(x,12,1,h-35);
    c.textAlign="center";c.fillStyle="#5d7476";c.fillText(tick,x,h-5);
  }
  policies.forEach((name,i)=>{
    const y=15+i*29;
    c.textAlign="left";c.fillStyle=name===policy?"#006e61":"#5b7277";
    c.font=(name===policy?"bold ":"")+"12px Segoe UI, sans-serif";c.fillText(name,0,y+13);
    const phases=scenario.runs[name].modes;
    c.globalAlpha=name===policy?1:.58;
    phases.forEach((type,j)=>{
      c.fillStyle=mode[type][1];
      c.fillRect(left+j*unit,y,unit+.3,17);
    });
    c.globalAlpha=1;
  });
  c.fillStyle="#142e32";c.fillRect(left+progress*unit-1,7,2,h-33);
}
function dashboard(){
  const scope=el("scope").value;
  const table=el("dashboard").querySelector("tbody");
  table.replaceChildren();
  const heads=scope==="mean"?["Thuật toán","Điểm TB","Giao (%)","Cháy (%)","Kẹt (%)","Tick TB","Đỉnh mở TB"]:
   ["Thuật toán","Điểm ròng","Kết cục","Giá trị giao","Tick","Lập đường","Đỉnh mở"];
  if(scope==="traps")heads.unshift("Bẫy");
  el("dashboard").querySelector("thead").innerHTML="<tr>"+heads.map(v=>"<th>"+v+"</th>").join("")+"</tr>";
  compareCases(scope);
  const indices=scope==="traps"?traps.map((_,i)=>i):[+el("scene").value];
  for(const index of indices){
    for(const [id,name] of policies.entries()){
      const r=warehouse.cases[index].runs[name];
      let values=[r.net,result[r.status],r.delivered,r.path.length-1,r.replans,totalNodes(r)];
      if(scope==="mean"){
        const test=warehouse.cases.slice(traps.length).map(entry=>entry.runs[name]);
        const avg=fn=>test.reduce((sum,a)=>sum+fn(a),0)/test.length;
        values=[avg(a=>a.net),avg(a=>100*(a.delivered>0)),avg(a=>100*(a.status==="burned")),
                avg(a=>100*(a.status==="stranded")),avg(a=>a.path.length-1),avg(totalNodes)];
      }
      const tr=table.insertRow();
      if(name===policy&&index===+el("scene").value)tr.className="selected";
      if(scope==="traps")tr.insertCell().textContent=(index+1)+" · "+traps[index][0];
      const b=document.createElement("button");b.textContent=name;tr.insertCell().append(b);
      for(const [j,value] of values.entries()){
        const td=tr.insertCell();
        if(j===0){
          const bar=document.createElement("i");
          bar.style.width=Math.abs(value)*.57+"px";
          bar.style.background=value<0?"#cc5a3e":"#299985";
          const div=document.createElement("div");div.className="score";
          div.append(bar,num(value));td.append(div);
        }else td.textContent=typeof value==="string"?value:num(value);
      }
      tr.onclick=()=>{
        el("scene").value=index;el("algorithm").value=id;el("scope").value="case";loadRun();
        document.querySelector(".workspace").scrollIntoView({block:"start"});
      };
    }
  }
}
function paint(){
  el("time").textContent="Tick "+tick()+" / "+finish();
  el("scrub").value=tick();
  drawMap();gantt();highlightChoice();
}
function pause(){
  if(frame!==null)cancelAnimationFrame(frame);
  playing=false;frame=null;previous=null;
  el("play").textContent=progress>=finish()?"↻ Phát lại":progress>0?"▶ Tiếp tục":"▶ Phát";
}
function seek(t){
  progress=clamp(t,0,finish());pause();paint();
}
const guideSections={"A*":"astar","D* Lite":"dstar","Utility":"utility",[learned]:"ddqn",[combined]:"hybrid",[direct]:"direct",[guarded]:"guard"};
function loadRun(at=0){
  warehouse=maps[+el("size").value];
  const index=+el("scene").value;
  scenario=warehouse.cases[index];policy=policies[+el("algorithm").value];
  run=scenario.runs[policy];longest=Math.max(...policies.map(name=>scenario.runs[name].modes.length),1);
  el("scrub").max=finish();
  el("title").textContent=policy;
  el("formula").textContent=explain[policy][0];
  el("why").textContent=explain[policy][1];
  el("result").textContent=result[run.status];
  el("net").textContent=num(run.net);el("cargo").textContent=run.delivered;
  el("nodes").textContent=num(totalNodes(run));
  el("story").textContent=index<traps.length?traps[index][1]:
    "Seed "+(index-traps.length)+" · Cùng 20 món hàng, một người tuần tra và một đám cháy cho "+policies.length+" cấu hình. Ô A2 là SKU A ở tầng 2.";
  el("trapGuide").hidden=index>=traps.length;
  el("trapGuide").href="guide.html#bay-"+(index+1);
  el("goalGuide").href="guide.html#"+guideSections[policy];
  el("goalGuide").textContent=policy+" tối ưu gì? ↗";
  if(hybrid||riskStudy)showPairs(index);
  dashboard();showDecisions();seek(at);
}
el("timeline").onclick=e=>{
  const row=clamp(Math.floor((e.offsetY-10)/29),0,policies.length-1);
  el("algorithm").value=row;
  loadRun(Math.round((e.offsetX-92)*longest/(el("timeline").clientWidth-105)));
};
el("play").onclick=()=>{
  if(playing)return pause();
  if(progress>=finish())seek(0);
  playing=true;previous=null;el("play").textContent="Ⅱ Tạm dừng";
  frame=requestAnimationFrame(animate);
};
el("stop").onclick=()=>seek(0);
el("zoom").onclick=()=>{wide=!wide;el("zoom").textContent=wide?"Theo xe":"Xem toàn kho";paint();};
el("step").onclick=()=>seek(tick()+1);
el("back").onclick=()=>seek(tick()-1);
el("scrub").oninput=e=>seek(+e.target.value);
el("search").onchange=paint;
el("scope").onchange=dashboard;
el("scene").onchange=()=>{el("scope").value="case";loadRun();};
el("size").onchange=()=>loadRun();
el("algorithm").onchange=()=>loadRun(tick());
function animate(now){
  if(!playing)return;
  // Only compare RAF timestamps. A click can occur after the current frame began.
  const elapsed=previous===null?0:clamp(now-previous,0,250);
  previous=now;
  progress=Math.min(finish(),progress+elapsed*Number(el("speed").value)/1000);
  paint();
  if(progress>=finish())pause();
  else frame=requestAnimationFrame(animate);
}
const precise=x=>x.toLocaleString("vi-VN",{maximumFractionDigits:3});
const methods={
  [direct]:"DQN 4C giữ 21 đặc trưng và tham số huấn luyện của Double-DQN. Các chuyển trạng thái, phần thưởng và mục tiêu học đến từ các chuyến chạy trực tiếp với D* Lite. So với DQN + D*, thay đổi nằm ở trọng số mạng được học lại.",
  [guarded]:"Dùng lại trọng số DQN 4C. A* ước tính một tuyến khứ hồi qua mặt kệ trên bản đồ cháy hiện tại. T là số tick còn lại, L gồm cả đi, nâng và về. Với mỗi ô ngoài cửa, dᵢ là khoảng cách Manhattan tới lửa, tᵢ là thời điểm rời ô tính từ lúc xét. Tốc độ 2p và dự phòng 2 tick là giả định mô phỏng. D* Lite vẫn lái xe, tránh người và sửa đường. Nếu giỏ trống và mọi ngăn đều rủi ro, xe giữ lựa chọn Q đầu tiên. Đánh giá này có thể sai khi đám cháy thay đổi.",
  [combined]:"Xe dùng lại mạng Double-DQN 21 → 48 → 1 đã học với A*. Ở mỗi quyết định, xe chọn Q lớn nhất. D* Lite tìm ngược từ đích và giữ g, rhs trong chặng đó. Khi người hay lửa đổi ô bị chặn, xe cập nhật các ô liên quan và sửa đường. Nếu hết hàng hoặc phải hủy nâng, mạng chấm lại các mục tiêu hợp lệ. Không huấn luyện thêm cho D* Lite.",
  "A*":"Xe chọn ngăn có d + z nhỏ nhất trong số ngăn khả thi, với d là Manhattan đến mặt kệ và z là thời gian nâng. Xe chỉ về khi hết lựa chọn lấy hàng. Trên sàn, hàng đợi ưu tiên f nhỏ rồi g lớn. Khi vùng cấm đổi, A* tìm lại từ vị trí hiện tại. Đường ngắn tới kệ có thể dẫn tới chuyến giao ít giá trị.",
  "D* Lite":"Xe chọn ngăn theo d + z như A*. D* Lite tìm ngược từ đích với rhs(đích) = 0. Đặt m = min(g, rhs). Khóa ưu tiên là (m + h + kₘ, m), trong đó h đo khoảng cách tới xe và kₘ bù phần xe đã dịch chuyển. Khi lửa hoặc người đổi vị trí, bộ tìm đường sửa các ô mất nhất quán. Đổi mục tiêu sẽ khởi tạo lại. Hai đường dài bằng nhau vẫn có thể đi qua các ô khác nhau.",
  "Utility":"Xe chọn U lớn nhất, kể cả về cửa với U = 0 khi được phép. Gọi F là khoảng cách Manhattan từ mặt kệ tới lửa và S là số tick dư ước tính. R = min(1, (F − 1)/9) × min(1, S/20). Nếu F ≤ 1 hoặc S ≤ 0, U = −1. A* còn tránh ô kề lửa trừ cửa và vị trí xe. Vùng đệm có thể khiến xe mất lối về.",
  "Double-DQN":"Mạng 21 đầu vào → 48 nút ReLU → 1 giá trị Q chấm từng ngăn và phương án về cửa. Đầu vào mô tả vị trí, giỏ hàng, thời gian, lửa và mục tiêu. Trong 240 chuyến học, đích cập nhật là y = Δđiểm/100 + 0,99 × Qđích(s′, arg max Qtrực tuyến(s′, a′)). Chặng cuối bỏ số hạng tương lai. Mạng đích đồng bộ sau 50 lần cập nhật. Lúc thử, mạng chọn Q lớn nhất rồi A* tìm đường. Q là ước lượng, khác điểm ròng cuối chuyến."
};
const reasons={stock:"Ngăn hết hàng",blocked:"Không tìm được đường đến kệ",human:"Người sắp vào vùng nâng",fire:"Lửa ở kệ hoặc sát xe khi nâng"};
const choiceIndex=t=>run.choices.reduce((index,c,i)=>c[0]<=t?i:index,-1);
const criterion=()=>[learned,combined,direct,guarded].includes(policy)?"Q":policy==="Utility"?"U":"d + z";
let currentChoice;
function showDecisions(){
  currentChoice=null;
  const table=el("decisions");
  table.replaceChildren();
  const index=+el("scene").value;
  const name=index<traps.length?traps[index][0]:"Seed "+(index-traps.length);
  el("detailTitle").textContent=policy+" · "+name+" · "+warehouse.name;
  el("method").textContent=methods[policy];
  el("criterion").textContent=criterion();
  const held=run.picks.length?run.picks[run.picks.length-1][2]:0;
  const losses=held>run.delivered?" Có "+held+" điểm hàng chưa giao nên không được tính.":"";
  const phases=Object.entries(mode).map(([key,[title]])=>[title,run.modes.filter(m=>m===key).length])
    .filter(([,n])=>n).map(([title,n])=>title+" "+n+" tick").join(" · ");
  el("breakdown").textContent=phases+". "+result[run.status]+". Điểm ròng = "+run.delivered+" − 0,1 × "+finish()+
    (run.status==="burned"?" − 100":"")+" = "+num(run.net)+"."+losses;
  run.choices.forEach(([start,slot,face,score,sku],i)=>{
    const a=run.analysis[i],row=table.insertRow();
    const b=document.createElement("button");
    b.textContent=start+" → "+a.end;
    row.insertCell().append(b);
    row.insertCell().textContent=sku+" "+label(slot);
    row.insertCell().textContent=!slot&&criterion()==="d + z"?"Về cửa":precise(score);
    row.insertCell().textContent=a.next?label(a.next[0])+" · "+precise(a.next[1]):"—";
    row.insertCell().textContent=num(a.nodes+(a.guard?.nodes||0));
    const picked=slot&&run.picks.some(p=>same(p[1],slot)&&p[0]===a.end);
    row.insertCell().textContent=(a.guard?.changed?"Đổi đích · ":"")+(a.reason?"Hủy · "+reasons[a.reason]:picked?"Lấy hàng · +"+a.value+" vào giỏ":result[run.status]);
    row.onclick=()=>{
      seek(start);
      highlightChoice(i);
      el("map").scrollIntoView({block:"center"});
    };
  });
}
function highlightChoice(i=choiceIndex(tick())){
  if(currentChoice===i)return;
  currentChoice=i;
  const g=run.analysis[i]?.guard;
  el("risk").hidden=!g;
  if(g){
    const reasons={spread:"Nguy cơ cháy",deadline:"Thiếu thời gian",approach:"Kệ bị chặn",cut:"Lối về bị cắt",pass:"Còn dư thời gian"};
    el("risk").classList.toggle("alert",g.reason!=="pass");
    el("risk").textContent=reasons[g.reason]+(g.margin===null?"":" · M = "+precise(g.margin)+" tick")+
      " · Ô "+label(g.cell)+". "+(g.changed?"Đổi từ "+label(g.target)+" sang "+label(g.chosen):"Giữ "+label(g.target))+
      ". Kiểm tra "+g.checks+" ngăn, mở thêm "+num(g.nodes)+" đỉnh.";
  }
  Array.from(el("decisions").rows).forEach((r,j)=>r.classList.toggle("selected",i===j));
  if(i<0){
    el("choiceDetail").textContent="Xe vào hốc nhường người trước khi chọn mục tiêu.";
    return;
  }
  const [start,slot,,score]=run.choices[i],a=run.analysis[i];
  let text="Tick "+start+" · "+a.count+" lựa chọn được xét. ";
  if(slot)text+="Ngăn "+label(slot)+" có giá trị "+a.value+". Khoảng cách Manhattan từ xe đến mặt kệ là "+a.steps+" bước. Xe cần "+a.lift+" tick nâng. Lửa cách mặt kệ "+a.fire+" ô, thời gian dư ước tính "+num(a.slack)+" tick. ";
  else text+="Về cửa, còn "+a.steps+" bước theo bản đồ tĩnh. ";
  if(slot||criterion()!=="d + z")text+=criterion()+" = "+precise(score)+". ";
  if(a.next)text+=(g?.changed?"Phương án Q bị loại ":"Phương án kế tiếp ")+label(a.next[0])+" đạt "+precise(a.next[1])+".";
  if(g)text+=" "+el("risk").textContent;
  el("choiceDetail").textContent=text;
}
function summarize(cases,name){
  const runs=cases.map(c=>c.runs[name]);
  const mean=fn=>runs.reduce((sum,r)=>sum+fn(r),0)/runs.length;
  const rate=state=>mean(r=>100*(r.status===state));
  const diff=cases.map(c=>c.runs[name].net-c.runs[baseline].net);
  return {name,net:mean(r=>r.net),success:mean(r=>100*(r.delivered>0)),fire:rate("burned"),
    stuck:rate("stranded"),timeout:rate("timeout"),cargo:mean(r=>r.delivered),
    ticks:mean(r=>r.path.length-1),nodes:mean(totalNodes),
    paired:[1,0,-1].map(sign=>diff.filter(d=>Math.sign(d)===sign).length).join(" / ")};
}
function leaders(rows,key,low=false){
  const best=(low?Math.min:Math.max)(...rows.map(r=>r[key]));
  return {value:best,names:rows.filter(r=>r[key]===best).map(r=>r.name).join(", ")};
}
function showPairs(index){
  const a=scenario.runs[baseline],d=scenario.runs[variant];
  const [left,right]=riskStudy?["Tắt","Bật"]:["A*","D* Lite"];
  const split=a.path.findIndex((p,i)=>i<d.path.length&&!same(p,d.path[i]));
  const point=split<0?"Hai xe trùng vị trí trong suốt thời gian cùng hoạt động.":
    "Lần đầu khác vị trí ở tick "+split+" · "+left+" "+label(a.path[split])+" · "+right+" "+label(d.path[split])+".";
  const describe=r=>(r.status==="burned"?"bị cháy":result[r.status].toLowerCase())+" sau "+r.modes.length+" tick, "+num(r.net)+" điểm, "+num(totalNodes(r))+" đỉnh";
  el("pairNow").textContent=point+" "+left+", xe "+describe(a)+". "+right+", xe "+describe(d)+".";
  const change=d.analysis.findIndex(detail=>detail.guard?.changed);
  const jump=change<0?split:d.choices[change][0];
  el("split").hidden=jump<0;
  el("split").textContent=change<0?"Tới điểm rẽ":"Xem đổi đích · Tick "+jump;
  el("split").onclick=()=>{
    el("algorithm").value=policies.indexOf(variant);
    loadRun(jump);
    if(change>=0)highlightChoice(change);
    el("map").scrollIntoView({block:"center"});
  };
  const cases=warehouse.cases.slice(traps.length);
  const q=summarize(cases,baseline),h=summarize(cases,variant);
  el("pairStats").textContent="50 seed của kho "+warehouse.name+" · Số lần tăng / hòa / giảm điểm khi "+(riskStudy?"bật kiểm tra":"đổi sang D* Lite")+" là "+
    h.paired+". Trung bình mỗi chuyến, số đỉnh mở đổi từ "+num(q.nodes)+" thành "+num(h.nodes)+
    ", điểm ròng từ "+num(q.net)+" thành "+num(h.net)+".";
  el("seeds").replaceChildren();
  cases.forEach((s,i)=>{
    const diff=s.runs[variant].net-s.runs[baseline].net;
    const b=document.createElement("button");
    b.className=diff>0?"win":diff<0?"loss":"";
    b.textContent=i+(diff>0?"↑":diff<0?"↓":"");
    b.title="Seed "+i+" · Δ "+num(diff)+" điểm";
    b.setAttribute("aria-label",b.title);
    b.setAttribute("aria-current",i===index-traps.length);
    b.onclick=()=>{
      el("scene").value=i+traps.length;
      el("algorithm").value=policies.indexOf(variant);
      el("scope").value="case";loadRun();
      el("map").scrollIntoView({block:"center"});
    };
    el("seeds").append(b);
  });
}
function compareCases(scope){
  const cases=scope==="mean"?warehouse.cases.slice(traps.length):scope==="traps"?warehouse.cases.slice(0,traps.length):[scenario];
  const rows=policies.map(name=>summarize(cases,name));
  const top=leaders(rows,"net"),best=leaders(rows,"nodes",true);
  let line="";
  if(scope==="case"){
    const base=baseline,alternate=variant;
    const a=scenario.runs[base],d=scenario.runs[alternate];
    const delivered=rows.filter(r=>r.cargo>0).length;
    line=delivered?delivered+"/"+policies.length+" cấu hình giao được hàng. ":"Không cấu hình nào giao được hàng. ";
    line+=top.names+" đạt điểm cao nhất ("+num(top.value)+"). ";
    if(totalNodes(a)!==totalNodes(d)){
      const diff=Math.abs(totalNodes(a)-totalNodes(d));
      line+=alternate+" mở "+(totalNodes(d)<totalNodes(a)?"ít hơn":"nhiều hơn")+" "+base+" "+num(diff)+" đỉnh";
      const split=a.path.findIndex((p,i)=>i<d.path.length&&!same(p,d.path[i]));
      line+=split>=0?" và hai xe khác vị trí từ tick "+split+". ":a.path.length===d.path.length?" trên cùng hành trình. ":". ";
    }
    const gap=top.value-run.net;
    if(gap>0){
      const first=policies.find(name=>scenario.runs[name].net===top.value);
      const winner=scenario.runs[first];
      const delta=x=>(x>0?"+":"")+num(x);
      line+=policy+" thấp hơn "+first+" "+num(gap)+" điểm. So với "+first+
        ", chênh lệch từ hàng đã giao là "+delta(run.delivered-winner.delivered)+
        ", từ thời gian là "+delta((winner.modes.length-run.modes.length)/10)+
        " và từ phạt cháy là "+delta(100*((winner.status==="burned")-(run.status==="burned")))+".";
    }
  }else{
    const success=leaders(rows,"success");
    line=(scope==="mean"?"50 seed đối chứng":"9 bẫy minh họa")+" · "+warehouse.name+". "+
      top.names+" có điểm trung bình cao nhất ("+num(top.value)+"). "+success.names+" giao hàng nhiều nhất ("+
      num(success.value)+"%). "+best.names+" mở ít đỉnh nhất với "+num(best.value)+" đỉnh mỗi lượt.";
  }
  el("comparison").textContent=line;
}
function showOverall(){
  const cases=maps.flatMap(m=>m.cases.slice(traps.length));
  const rows=policies.map(name=>summarize(cases,name));
  for(const [key,title,unit] of [["net","Điểm ròng trung bình"," điểm"],["success","Tỷ lệ giao hàng","%"],["nodes","Ít đỉnh mở nhất"," đỉnh/lượt"]]){
    const best=leaders(rows,key,key==="nodes"),card=document.createElement("div");
    const n=document.createElement("b");
    n.textContent=best.names+" · "+num(best.value)+unit;
    card.append(title,n);el("highlights").append(card);
  }
  for(const r of rows){
    const tr=el("totals").insertRow();
    tr.insertCell().textContent=r.name;
    for(const k of ["net","success","fire","stuck","timeout","cargo","ticks","nodes"]){
      const cell=tr.insertCell();
      cell.textContent=num(r[k])+(["success","fire","stuck","timeout"].includes(k)?"%":"");
      if(["net","success","fire","nodes"].includes(k)&&r[k]===leaders(rows,k,k==="fire"||k==="nodes").value)cell.className="best";
    }
    tr.insertCell().textContent=r.name===baseline?"Mốc so sánh":r.paired;
  }
  const byName=Object.fromEntries(rows.map(r=>[r.name,r]));
  if(riskStudy){
    const before=byName[combined],a=byName[direct],b=byName[guarded];
    const overhead=cases.reduce((n,c)=>n+totalNodes(c.guarded)-c.guarded.expanded,0)/cases.length;
    el("tradeoff").textContent="DQN + D* dùng mạng học với A*. Học lại trực tiếp với D* Lite làm điểm trung bình đổi từ "+num(before.net)+" thành "+num(a.net)+". Khi bật kiểm tra đường về, điểm đạt "+num(b.net)+", tỷ lệ giao tăng từ "+num(a.success)+"% lên "+num(b.success)+"%. Trung bình mỗi lượt mở thêm "+num(overhead)+" đỉnh để kiểm tra, đã cộng vào bảng.";
    return;
  }
  if(hybrid){
    const a=byName[learned],d=byName[combined];
    el("tradeoff").textContent="Hai dòng đầu chọn kệ theo khoảng cách cộng thời gian nâng. Hai dòng sau dùng cùng mạng Double-DQN. Khi chuyển từ A* sang D* Lite với mạng này, điểm trung bình đổi từ "+num(a.net)+" thành "+num(d.net)+", tỷ lệ giao từ "+num(a.success)+"% thành "+num(d.success)+"%. Số đỉnh mở mỗi lượt đổi từ "+num(a.nodes)+" thành "+num(d.nodes)+".";
    return;
  }
  const u=byName.Utility,q=byName["Double-DQN"],d=byName["D* Lite"],a=byName["A*"];
  el("tradeoff").textContent="Utility có "+num(u.fire)+"% lượt cháy và "+num(u.stuck)+"% lượt kẹt. Mỗi lần cháy bị trừ 100 điểm, còn khi kẹt chỉ mất chi phí thời gian và hàng chưa giao. Double-DQN giao được hàng ở "+num(q.success)+"% lượt, với giá trị trung bình "+num(q.cargo*100/q.success)+" mỗi lần giao thành công, so với "+num(u.cargo*100/u.success)+" của Utility. D* Lite mở trung bình "+num(d.nodes)+" đỉnh mỗi chuyến so với "+num(a.nodes)+" của A*.";
}
showOverall();
const startTick=Number(params.get("tick"));
loadRun(Number.isInteger(startTick)?startTick:0);
if(window.ResizeObserver){
  new ResizeObserver(paint).observe(el("map"));
  new ResizeObserver(gantt).observe(el("timeline"));
}else window.addEventListener("resize",paint);
