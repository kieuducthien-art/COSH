"use strict";
const el = id => document.getElementById(id);
const maps = warehouseData.maps;
const traps = warehouseData.traps;
const policies = Object.keys(maps[0].cases[0].runs);
const explain = {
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
el("scene").value=traps.length+7;
el("phases").innerHTML=Object.values(mode).map(([s,c])=>'<span><i style="--c:'+c+'"></i>'+s+'</span>').join("");
let warehouse,scenario,run,policy,longest,progress=0,playing=false,wide=false,previous=0;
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
    if(!r)c.fillRect(x,y,width,height);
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
  const lastPlan=run.plans.findLast(plan=>plan[0]<=t);
  const completed=run.plans.filter(plan=>plan[0]<=t);
  const total=completed.reduce((sum,plan)=>sum+plan[1],0);
  el("plan").textContent=lastPlan?
    "Lần lập đường "+completed.length+" ở tick "+lastPlan[0]+" mở "+lastPlan[1]+" đỉnh. Đã mở "+total+" đỉnh từ đầu chuyến.":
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
  const chosen=run.choices.filter(([at])=>at<=t).at(-1);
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
    const metric=policy==="Utility"?"U":policy==="Double-DQN"?"Q":"d + z";
    note+=" · "+metric+" = "+num(chosen[3]);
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
  c.fillStyle="#142e32";c.fillRect(left+progress*unit-1,7,2,123);
}
function dashboard(){
  const scope=el("scope").value;
  const table=document.querySelector("tbody");
  table.replaceChildren();
  const heads=scope==="mean"?["Thuật toán","Điểm TB","Giao (%)","Cháy (%)","Kẹt (%)","Tick TB","Đỉnh mở TB"]:
   ["Thuật toán","Điểm ròng","Kết cục","Giá trị giao","Tick","Lập đường","Đỉnh mở"];
  if(scope==="traps")heads.unshift("Bẫy");
  document.querySelector("thead").innerHTML="<tr>"+heads.map(v=>"<th>"+v+"</th>").join("")+"</tr>";
  const indices=scope==="traps"?traps.map((_,i)=>i):[+el("scene").value];
  for(const index of indices){
    for(const [id,name] of policies.entries()){
      const r=warehouse.cases[index].runs[name];
      let values=[r.net,result[r.status],r.delivered,r.path.length-1,r.replans,r.expanded];
      if(scope==="mean"){
        const test=warehouse.cases.slice(traps.length).map(entry=>entry.runs[name]);
        const avg=fn=>test.reduce((sum,a)=>sum+fn(a),0)/test.length;
        values=[avg(a=>a.net),avg(a=>100*(a.delivered>0)),avg(a=>100*(a.status==="burned")),
                avg(a=>100*(a.status==="stranded")),avg(a=>a.path.length-1),avg(a=>a.expanded)];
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
        el("scene").value=index;el("algorithm").value=id;loadRun();
        document.querySelector(".workspace").scrollIntoView({block:"start"});
      };
    }
  }
}
function paint(){
  el("time").textContent="Tick "+tick()+" / "+finish();
  el("scrub").value=tick();
  drawMap();gantt();
}
function pause(){
  playing=false;el("play").textContent="▶ Phát";
}
function seek(t){
  pause();progress=clamp(t,0,finish());paint();
}
function loadRun(at=0){
  warehouse=maps[+el("size").value];
  const index=+el("scene").value;
  scenario=warehouse.cases[index];policy=policies[+el("algorithm").value];
  run=scenario.runs[policy];longest=Math.max(...Object.values(scenario.runs).map(r=>r.path.length-1),1);
  el("scrub").max=finish();
  el("title").textContent=policy;
  el("formula").textContent=explain[policy][0];
  el("why").textContent=explain[policy][1];
  el("result").textContent=result[run.status];
  el("net").textContent=num(run.net);el("cargo").textContent=run.delivered;
  el("nodes").textContent=num(run.expanded);
  el("story").textContent=index<traps.length?traps[index][1]:
    "Seed "+(index-traps.length)+" · Cùng 20 món hàng, một người tuần tra và một đám cháy cho cả bốn thuật toán. Ô A2 là SKU A ở tầng 2.";
  dashboard();seek(at);
}
el("timeline").onclick=e=>{
  const row=clamp(Math.floor((e.offsetY-10)/29),0,3);
  el("algorithm").value=row;
  loadRun(Math.round((e.offsetX-92)*longest/(el("timeline").clientWidth-105)));
};
el("play").onclick=()=>{
  if(playing)return pause();
  if(progress>=finish())progress=0;
  playing=true;previous=performance.now();el("play").textContent="Ⅱ Dừng";
};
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
  if(playing){
    progress=Math.min(finish(),progress+Math.min(150,now-previous)*el("speed").value/1000);
    previous=now;
    if(progress===finish())pause();
    paint();
  }
  requestAnimationFrame(animate);
}
loadRun();
new ResizeObserver(paint).observe(el("map"));
new ResizeObserver(gantt).observe(el("timeline"));
requestAnimationFrame(animate);
