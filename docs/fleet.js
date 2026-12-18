"use strict";
const $=id=>document.getElementById(id);
const {config,maps}=stage5e?chargeData:fleetData;
const batteryMax=stage5e?chargeData.mana:dispatchData.mana;
const [fixed,learned]=stage5e?[chargeData.policies[0],chargeData.policies.at(-1)]:dispatchData.policies;
const policies=stage5e?chargeData.policies:[...fleetData.policies,...teamData.policies,fixed,learned];
const onFloor=f=>!!f[0]&&!["drop","burn"].includes(f[1]);
if(!stage5e)for(const m of maps)for(const s of m.cases)for(const n of config.robot_counts){
  const id=[m.width,s.fire,s.seed,n].join("/");
  Object.assign(s.runs[n],teamData.cases[id],dispatchData.cases[id]);
  for(const result of Object.values(s.runs[n])){
    for(const r of result.robots){
      if(r.energy)continue;
      let left=dispatchData.mana;
      r.energy=r.frames.map((f,i)=>{
        if(i && onFloor(r.frames[i-1]))left-=dispatchData.cost;
        return left;
      });
    }
    result.metrics.mana_used=result.robots.reduce((used,r)=>used+dispatchData.mana-r.energy.at(-1),0);
  }
}
const query=new URLSearchParams(location.search);
const stage5c=query.get("stage")==="5c";
const stage5d=query.get("stage")==="5d";
const colors=["#026ba3","#be5907","#08785d"];
const phases={
  go:["Tới kệ","#3982bd"],lift:["Nâng","#e8a32b"],home:["Về cửa","#108478"],
  drop:["Giao hàng","#143f40"],yield:["Nhường","#9a54ae"],wait:["Chờ","#9faab5"],
  burn:["Cháy xe","#c43426"],off:["Ngừng","#f3ddd6"],queue:["Ngoài sàn","#e8eeed"]
};
const end=config.ticks;
if(stage5e)Object.assign(phases,{charge:["Đang sạc","#6850b7"],plug_wait:["Chờ sạc","#b294da"],empty:["Cạn mana","#702336"]});
const format=x=>Number(x.toFixed(8)).toLocaleString("vi-VN",{maximumFractionDigits:2});
const key=pos=>pos?.join(",");
const bot=i=>"R"+(i+1);
const choices=(id,options)=>options.forEach(([text,value])=>$(id).add(new Option(text,value)));
choices("size",maps.map(m=>["Kho "+m.width+" × "+m.height,m.width]));
choices("count",config.robot_counts.map(n=>[n+" robot",n]));
choices("policy",policies.map(p=>[p,p]));
choices("base",policies.map(p=>[p,p]));
if(stage5e){setupCharging();if(stage5f)setupJoint();}
else{
  $("base").value="Utility";
  $("learning").textContent="5D Double-DQN chọn giới hạn lấy hàng mỗi "+dispatchData.interval+
    " tick bằng giá trị Q lớn nhất. Mạng đã học "+dispatchData.episodes+" ca, dùng trọng số sau ca "+
    dispatchData.selected+" theo điểm hiệu chỉnh. 5D Ngưỡng 5C dùng cùng cách chọn hàng với 5D nhưng giữ các ngưỡng của 5C. Số xe thực tế còn phụ thuộc lối vào, hàng có sẵn và xe đang quay về.";
  const [stopAt,oneAt,twoAt]=teamData.thresholds;
  $("training").textContent="Mạng Double-DQN dùng chung được học qua "+teamData.episodes+" ca ba xe, "+
    format(teamData.updates)+" lần cập nhật. Giới hạn xe làm việc khi lửa cách cửa từ 0 đến "+stopAt+
    " ô là 0 xe, từ "+(stopAt+1)+" đến "+oneAt+" ô là 1 xe, từ "+(oneAt+1)+" đến "+twoAt+
    " ô là 2 xe, xa hơn là cả đội. Ngưỡng do thử nghiệm trên bộ hiệu chỉnh riêng, không do mạng Q dự đoán.";
}
const warningAt=(stage5e?chargeData:teamData).thresholds[1];
choices("seed",[...new Set(maps[0].cases.map(s=>s.seed))].map(i=>["Seed "+i,i]));
for(const [id,def] of Object.entries({size:stage5n?120:stage5g?60:stage5e?120:60,fire:stage5o||stage5c||stage5d?"near":"far",count:stage5m||(stage5k&&!chargeData.mixed)?3:stage5i?1:3,seed:stage5p?challenger.example:stage5o?0:stage5m?2:stage5l?(chargeData.mixed?62001:7):stage5k?(chargeData.mixed?4:2):stage5j&&chargeData.mixed?2:stage5i&&chargeData.mixed?9:stage5g&&!chargeData.mixed?62006:stage5e?2:stage5d?3:stage5c?7:4,policy:stage5d||stage5e?learned:stage5c?"5C Linh hoạt":"D* Lite"})){
  $(id).value=query.get(id)??def;
  if($(id).selectedIndex<0)$(id).value=def;
}
$("scrub").max=end;
if(stage5c||stage5d||stage5e)$("scope").value="all";
if(["all","group","zone","case"].includes(query.get("scope")))$("scope").value=query.get("scope");
let map,scenario,run,events,yields,waves,contacts,full=false,progress=0,frame=null,previous=null,rendered=-1;
const tick=()=>Math.floor(progress);
function legend(id,items){
  $(id).replaceChildren();
  for(const [label,color] of items){
    const span=document.createElement("span"),i=document.createElement("i");
    i.style.background=color;span.append(i,label);$(id).append(span);
  }
}
function canvas(id){
  const el=$(id),w=el.clientWidth,h=el.clientHeight,d=Math.min(2,devicePixelRatio);
  if(el.width!==Math.round(w*d)||el.height!==Math.round(h*d)){
    el.width=Math.round(w*d);el.height=Math.round(h*d);
  }
  const c=el.getContext("2d");
  c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,w,h);
  return [c,w,h];
}
function draw(){
  const [c,w,h]=canvas("floor"),t=tick();
  const active=run.robots.flatMap(r=>r.frames.slice(t,t+2).map(f=>f[0]).filter(Boolean));
  if(stage5ac)active.push(...scenario.goods);
  if(stage5p)active.push(...scenario.people[t]);
  if(stage5v){
    const forecast=criticalPassage((run.deadlines||[]).filter(e=>e[0]===t));
    if(forecast)active.push(forecast[2],...forecast[7]);
  }
  const width=full?map.width:Math.min(map.width,Math.max(19,...active.map(p=>map.width-p[1]+3)));
  const height=full?map.height:Math.min(map.height,Math.max(10,...active.map(p=>p[0]+3)));
  const s=Math.min((w-16)/width,(h-16)/height);
  const x0=w-8-map.width*s-Math.max(0,(w-map.width*s-16)/2);
  const y0=Math.max(8,(h-map.height*s)/2);
  c.save();c.translate(x0,y0);c.scale(s,s);
  function rect(x,y,a,b,color){
    c.fillStyle=color;c.fillRect(x,y,a,b);
  }
  function dot(x,y,r,color){
    c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fillStyle=color;c.fill();
  }
  function text(str,x,y,size,color){
    c.fillStyle=color;c.font="bold "+size+"px Segoe UI";c.textAlign="center";c.textBaseline="middle";c.fillText(str,x,y);
  }
  rect(0,0,map.width,map.height,"#eff4f1");
  if(s>9){
    for(let i=0;i<=map.width;i++)rect(i,0,.018,map.height,"#d4e1dc");
    for(let i=0;i<=map.height;i++)rect(0,i,map.width,.018,"#d4e1dc");
  }
  for(const [y,x] of map.walls)rect(x,y,1,1,"#24424b");
  for(const [y,x] of map.shelves){
    if(x0+(x+1)*s<0||y*s>h)continue;
    rect(x+.04,y+.025,.92,.95,"#768e96");
    rect(x+.13,y+.08,.74,.78,"#b4c4c8");
    if(s>11){rect(x+.2,y+.14,.6,.63,"#ccd6d5");rect(x+.45,y+.14,.1,.63,"#a1b5b8");}
  }
  for(const [y,x] of map.openings){
    rect(x,y,1,1,"#dfeee9");rect(x,y,1,.1,"#79b1a1");rect(x,y+.9,1,.1,"#79b1a1");
  }
  const removed=new Set(events.filter(e=>e.t<=t&&e.kind==="pick").map(e=>key(e.slot)));
  if(t>=scenario.stock[0])removed.add(key(scenario.stock[1]));
  const targets=new Map(run.robots.map((r,i)=>[key(r.frames[t][5]),i]));
  const items=new Map();
  for(const [slot,[sku]] of scenario.items){
    const k=key(slot.slice(0,2));
    if(removed.has(key(slot))||waves[t].has(k))continue;
    if(!items.has(k)||targets.has(key(slot)))items.set(k,[slot,sku]);
  }
  for(const [slot,sku] of items.values()){
    const [y,x,z]=slot,i=targets.get(key(slot));
    rect(x+.01,y+.01,.98,.98,i===undefined?"#51756a":colors[i]);
    if(s>13)text(sku+z,x+.5,y+.51,.44,"white");
  }
  if(stage5f){
    const filled=new Set(events.filter(e=>e.kind==="fill"&&e.t<=t).map(e=>key(e.slot)));
    for(const [slot,[sku]] of scenario.incoming){
      const [y,x,z]=slot;
      if(waves[t].has(key([y,x])))continue;
      const done=filled.has(key(slot));
      rect(x+.08,y+.08,.84,.84,done?"#047869":"#8b4298");
      if(s>13)text((done?"✓":sku)+z,x+.5,y+.51,.44,"white");
    }
  }
  for(const cell of waves[t]){
    const [y,x]=cell.split(",").map(Number);
    rect(x,y,1,1,"#f5a47a");dot(x+.5,y+.5,.43,"#d54222");
    c.beginPath();c.moveTo(x+.24,y+.67);c.lineTo(x+.56,y+.1);c.lineTo(x+.76,y+.66);
    c.closePath();c.fillStyle="#ffdc69";c.fill();
  }
  if(stage5ac)drawHazards(c,t,s,rect,text);
  const [ey,ex]=map.exit;
  const charger=stage5e&&(stage5f||run.metrics.policy!==fixed);
  rect(ex,ey,1,1,charger?"#6850b7":"#173c44");text(charger?"⚡":"⚑",ex+.5,ey+.5,.8,"white");
  if($("trails").checked)run.robots.forEach((r,i)=>{
    c.beginPath();let pen=false;
    for(let u=Math.max(0,t-23);u<=t;u++){
      const [p]=r.frames[u],sub=stage5ac&&run.sprints?.find(b=>b[0]===u&&b[1]===i);
      if(sub&&pen)c.lineTo(sub[2][1]+.44+i*.06,sub[2][0]+.44+i*.06);
      if(p){c[pen?"lineTo":"moveTo"](p[1]+.44+i*.06,p[0]+.44+i*.06);pen=true;}
      else pen=false;
    }
    c.strokeStyle=colors[i];c.lineWidth=Math.max(.105,1.5/s);c.lineJoin="round";c.stroke();
  });
  function interpolate(p,next){
    return p.map((n,i)=>n+.5+((next||p)[i]-n)*(progress-t));
  }
  if(stage5p)drawFlow(c,t,s,rect,dot,text,interpolate);
  else{
  const [hy,hx]=interpolate(scenario.human[t],scenario.human[t+1]);
  dot(hx,hy,.75,"#8f5ab133");dot(hx,hy,.4,"#7044a2");dot(hx,hy,.24,"#ffe0ae");
  rect(hx-.24,hy-.24,.48,.16,"#f3ae35");
  }
  run.robots.forEach((r,i)=>{
    const [pos,phase]=r.frames[t];
    if(!pos)return;
    const next=r.frames[t+1]?.[0];
    const burst=stage5ac&&run.sprints?.find(b=>b[0]===t+1&&b[1]===i);
    const f=progress-t;
    const [y,x]=burst?pos.map((v,j)=>.5+(f<.5?v+(burst[2][j]-v)*2*f:burst[2][j]+(burst[3][j]-burst[2][j])*(2*f-1))):interpolate(pos,next);
    if(burst)dot(x,y,.75,"#08adbc77");
    c.save();c.translate(x,y);
    const k=Math.max(1,12/s);c.scale(k,k);
    if(phase==="yield")dot(0,0,.68,"#a64eab85");
    dot(0,0,.53,"white");
    const color=phase==="burn"?"#b32f24":colors[i];
    c.save();
    if(next)c.rotate(Math.atan2(next[0]-pos[0],next[1]-pos[1]));
    for(const a of [-.42,.24])rect(-.31,a,.57,.18,"#203942");
    rect(-.44,-.34,.82,.68,color);
    for(const a of [-.23,.15])rect(.35,a,.28,.08,"#19353a");
    c.restore();
    const fraction=r.energy[t]/batteryMax;
    rect(-.44,-.69,.88,.12,"#213746");rect(-.42,-.67,.84*fraction,.08,fraction>.5?"#58efaa":"#ffbe53");
    text(phase==="burn"?"×":String(i+1),-.01,.01,.5,"white");c.restore();
  });
  c.restore();
}
function gantt(){
  const [c,w,h]=canvas("gantt"),unit=(w-53)/end;
  c.font="600 12px Segoe UI";
  for(let i=0;i<=4;i++){
    const t=Math.round(i*end/4),x=36+t*unit;
    c.fillStyle="#deebe6";c.fillRect(x,8,1,h-28);
    c.fillStyle="#627c7b";c.textAlign="center";c.fillText(t,x,h-5);
  }
  run.robots.forEach((r,i)=>{
    const y=13+30*i;
    c.textAlign="left";c.fillStyle=colors[i];c.fillText(bot(i),2,y+13);
    for(let k=1;k<=end;k++){
      const before=r.frames[k-1][1],after=r.frames[k][1];
      const mode=["charge","plug_wait"].includes(before)?before:
        ["charge","plug_wait"].includes(after)?(r.frames[k-1][0]?"home":"queue"):after;
      c.fillStyle=phases[mode][1];
      c.fillRect(36+(k-1)*unit,y,unit+.3,18);
    }
  });
  c.fillStyle="#172f3a";c.fillRect(35+progress*unit,6,2,h-28);
}
function controlChart(){
  const [c,w,h]=canvas("capacity"),dx=(w-45)/end;
  const y=n=>h-23-n*(h-36)/run.robots.length;
  c.font="12px Segoe UI";c.fillStyle="#557077";c.textAlign="center";
  for(let n=0;n<=run.robots.length;n++){
    c.fillText(n,10,y(n)+4);c.fillStyle="#e1ece8";c.fillRect(24,y(n),end*dx,1);c.fillStyle="#557077";
  }
  for(let i=0;i<=end;i+=end/6)c.fillText(i,24+i*dx,h-4);
  for(let t=0;t<end;t++){
    const active=run.robots.filter(r=>onFloor(r.frames[t])).length;
    c.fillStyle="#a7d9cc";c.fillRect(24+t*dx,y(active),dx+.2,y(0)-y(active));
  }
  c.strokeStyle="#a44229";c.lineWidth=2;c.beginPath();
  run.limits.forEach(([,n],i)=>{
    c.lineTo(24+i*dx,y(n));c.lineTo(24+(i+1)*dx,y(n));
  });
  c.stroke();c.fillStyle="#18353a";c.fillRect(23+progress*dx,5,2,h-26);
}
function dispatchPanel(t){
  const [distance,limit,recalls]=run.limits[Math.min(t,end-1)];
  const active=run.robots.filter(r=>onFloor(r.frames[t])).length;
  if(run.control?.length){
    const [at,cap,values]=run.control.filter(c=>c[0]<=t).at(-1);
    $("reason").textContent="Tick "+at+" · Mạng điều phối chọn tối đa "+cap+" xe làm việc. Điểm Q cho từng phương án";
    const raw=run.capacityQ?.[at/(stage5n?challenger.interval:stage5h&&run.bundles?challenger.interval:budgetData.interval)];
    if(raw)$("reason").textContent="Tick "+at+" · Chọn tối đa "+cap+" xe. Q của mạng → điểm sau điều chỉnh theo khoảng cách tới lửa.";
    if(stage5n&&!stage5o&&run.metrics.policy===learned&&chargeData.mixed&&scenario.fire==="near"&&run.limits[at][0]>=7)
      $("reason").textContent="Tick "+at+" · Còn ít nhất 7 ô đến lửa, cho phép tới 3 xe. Điểm Q bên dưới được tính trước khi áp dụng quy tắc này.";
    if(stage5o)$("reason").textContent="Tick "+at+" · Q trước và sau điều chỉnh. Giới hạn thực tế "+limit+" xe ở tick "+t+". Mỗi xe còn phải qua kiểm tra lối về.";
    $("scores").replaceChildren(...values.map((v,i)=>{
      const el=document.createElement("span");
      if(i===cap)el.className="active";
      el.textContent=i+" xe · "+(raw?format(raw[i])+" → ":"")+v.toLocaleString("vi-VN",{maximumFractionDigits:4});
      return el;
    }));
  }
  $("current").replaceChildren();
  for(const [title,value,warn] of [
    ["Lửa cách cửa",scenario.fire==="clear"?"Không cháy":distance+" ô",!run.control?.length&&distance<=warningAt],["Giới hạn làm việc",limit+" xe",limit<run.robots.length],
    ["Đang trên sàn",active+" / "+run.robots.length,false],
    [stage5e&&!stage5f?"Gọi về do lửa":"Lệnh gọi về",run.limits.slice(0,t+1).reduce((s,e)=>s+e[2].length,0),false]]){
    const d=document.createElement("div"),b=document.createElement("b");
    if(warn)d.className="warn";
    b.textContent=value;d.append(title,b);$("current").append(d);
  }
  const last=run.assignments.filter(a=>a[0]<=t).pop();
  const at=last?run.assignments.filter(a=>a[0]===last[0]):[];
  const description=at.map(([,i,slot,q,bid,,changed])=>bot(i)+" → "+(slot?(stage5f?jobLabel(slot):"")+"("+slot.join(", ")+")":"cửa")+
    " · Q "+format(q)+" · điểm phân công "+format(bid)+(changed?" · đổi lựa chọn Q":"")).join(" | ");
  $("decision").textContent=t===end?"Kết thúc ca. Giới hạn và khoảng cách lấy theo tick điều phối cuối.":
    recalls.length?"Tick "+t+" · Gọi "+recalls.map(bot).join(", ")+" về cửa. Lệnh này thay thế đích đang theo.":
    last?"Tick "+last[0]+" · "+description:"Chưa phân công xe làm việc.";
}
function jump(times){
  if(!times.length)return;
  seek(times.find(v=>v>tick())??times[0]);
}
function panel(){
  const t=tick();
  if(run.limits)dispatchPanel(t);
  if(stage5g){
    const recalls=(run.fireRecalls||[]).filter(e=>e[0]<=t),last=recalls.at(-1);
    $("fireNote").textContent=run.fireRecalls?"Lệnh thu do nguy cơ mất đường về · "+recalls.length+
      (last?" · Gần nhất tại tick "+last[0]+" với "+bot(last[1]):""):"";
  }
  if(stage5e)showStation(t);
  if(stage5h&&!(stage5u&&isDry()))deliveryPanel(t);
  $("scrub").value=t;$("time").textContent="Tick "+t+" / "+end;
  $("vehicles").replaceChildren();
  if(stage5n)showSteering(t);
  if(stage5o)gateStatus(t);
  for(const [i,r] of run.robots.entries()){
    const [pos,phase,load,delivered,drops,goal]=r.frames[t];
    const row=document.createElement("div");row.className="bot";
    const name=document.createElement("b");name.style.background=colors[i];name.textContent=bot(i);
    const main=document.createElement("div"),caption=document.createElement("small");
    caption.textContent="Giỏ "+load+" điểm · "+drops+" chuyến giao";
    if(stage5f){
      const parcel=r.inbound.filter(a=>a[0]<=t).at(-1)?.[1];
      if(parcel)caption.textContent="Kiện fill → ("+parcel.join(", ")+")";
      const n=r.events.filter(e=>e[0]<=t&&e[1]==="fill").length;
      if(n)caption.textContent+=" · "+n+" fill";
    }
    main.append(phases[phase][0]+(goal?" → ("+goal.join(", ")+")":""),caption);
    const amount=document.createElement("strong");amount.textContent=delivered+(stage5f?" điểm giao":" điểm");
    const battery=document.createElement("div"),bar=document.createElement("progress");
    battery.className="battery";
    bar.max=batteryMax;bar.value=r.energy[t];
    bar.setAttribute("aria-label","Mana "+bot(i));
    if(bar.value<=bar.max/2)bar.className="low";
    if(phase==="charge")bar.className="charging";
    battery.append(bar,format(bar.value)+" / "+bar.max+" mana");
    if(stage5n){
      const turn=r.turns.find(e=>e[0]===t);
      if(turn){
        const debit=document.createElement("span");
        debit.className="turnDebit";
        debit.textContent="Xoay "+90*turn[1]+"° · −"+format(turn[2])+" mana";
        battery.append(debit);
      }
    }
    row.append(name,main,amount,battery);$("vehicles").append(row);
  }
  const done=events.filter(e=>e.t<=t);
  const drops=done.filter(e=>e.kind==="drop");
  const total=drops.reduce((s,e)=>s+e.value,0);
  const units=drops.reduce((s,e)=>s+e.slot,0);
  const lost=done.filter(e=>e.kind==="burn").length;
  $("live").textContent="Đã giao "+units+" món · "+waves[t].size+" ô cháy · "+lost+" xe cháy · "+(stage5p?"5 người đi bộ":"Người ("+scenario.human[t].join(", ")+")");
  $("stats").replaceChildren();
  for(const [title,value] of [["Chuyến đã giao",drops.length],["Giá trị đã giao",total+" điểm"],stage5f&&chargeData.mixed?["Đã fill",done.filter(e=>e.kind==="fill").length+" / "+scenario.incoming.length]:["Tick xe nhường",done.filter(e=>e.kind==="yield").length],["Va chạm xe / người",contacts[t].join(" / ")]]){
    const block=document.createElement("div"),b=document.createElement("strong");
    b.textContent=value;block.append(title,b);$("stats").append(block);
  }
  const log=$("events");log.replaceChildren();
  if(!done.length)log.textContent="Chưa có sự kiện.";
  for(const e of done.slice(-25).reverse()){
    const b=document.createElement("button"),who=document.createElement("b");
    who.textContent="T"+e.t+(e.i>=0?" · "+bot(e.i):"");who.style.color=colors[e.i]||"#5d7479";
    b.append(who,e.text);b.onclick=()=>seek(e.t);log.append(b);
  }
  $("conflict").disabled=!yields.length;
  $("conflict").textContent=yields.length?"Tới lượt nhường":"Không có lượt nhường";
}
function compare(){
  if(stage5u&&isDry())return;
  if(stage5h)return deliveryComparison();
  if(stage5f)return jointComparison();
  const scope=$("scope").value,count=$("count").value;
  const all=maps.flatMap(m=>m.cases);
  const cases=scope==="all"?all:scope==="zone"?all.filter(s=>s.fire===scenario.fire):
    scope==="group"?map.cases.filter(s=>s.fire===scenario.fire):[scenario];
  const avg=fn=>cases.reduce((sum,s)=>sum+fn(s),0)/cases.length;
  const selected=$("policy").value;
  const measure=(n,k)=>avg(s=>s.runs[n][selected].metrics[k]);
  const change=k=>measure(3,k)-measure(1,k);
  const signed=n=>(n>0?"+":"")+format(n);
  $("pair").replaceChildren();
  for(const n of [1,3,0]){
    const d=document.createElement("div"),b=document.createElement("strong");
    b.textContent=n?selected+" · "+n+" xe · "+format(measure(n,"net"))+" điểm":
      "Thêm 2 xe · "+signed(change("net"))+" điểm";
    const detail=n?format(measure(n,"trips"))+" chuyến · "+format(measure(n,"delivered"))+" giá trị giao · "+format(measure(n,"burned"))+" xe cháy":
      signed(change("delivered"))+" giá trị giao · "+signed(change("active_ticks"))+" tick xe";
    const note=document.createElement("small");note.textContent=detail;d.append(b,note);$("pair").append(d);
  }
  const rows=policies.map(name=>{
    const mean=k=>avg(s=>s.runs[count][name].metrics[k]);
    const delta=avg(s=>s.runs[3][name].metrics.delivered-s.runs[1][name].metrics.delivered);
    const keys=stage5e?["net","mana_used","delivered","burned","trips","depleted","sessions","charged","queued"]:
      ["net","mana_used","delivered","burned","trips","units","yields","expanded"];
    return {name,values:keys.map(mean).concat(delta)};
  });
  const best=k=>Math.max(...rows.map(r=>r.values[k]));
  const base=$("base").value;
  const score=name=>rows.find(r=>r.name===name).values[0];
  const [shared,match,auto]=stage5e?policies:teamData.policies;
  const focus=stage5c && !dispatchData.policies.includes(selected)?auto:learned;
  const diff=cases.map(s=>s.runs[count][focus].metrics.net-s.runs[count][base].metrics.net);
  $("difference").textContent=focus+" so với "+base+" · "+signed(score(focus)-score(base))+
    " điểm · "+diff.filter(d=>d>0).length+" thắng, "+diff.filter(d=>!d).length+" hòa, "+diff.filter(d=>d<0).length+
    " thua.";
  $("impact").textContent=stage5e?
    "So với 5D không sạc, thêm sạc ở ngưỡng 50 mana thay đổi "+signed(score(match)-score(fixed))+
    " điểm. Thay ngưỡng sạc bằng Double-DQN thay đổi thêm "+signed(score(learned)-score(match))+" điểm.":
    focus===auto?
    "Ghép việc so với 5C Q "+signed(score(match)-score(shared))+" điểm. Điều chỉnh số xe so với 5C Ghép "+signed(score(auto)-score(match))+" điểm.":
    "5D so với 5C Linh hoạt "+signed(score(learned)-score(auto))+" điểm. Đổi cách phân công "+signed(score(fixed)-score(auto))+
    " điểm. Thay ngưỡng cố định bằng mạng điều phối "+signed(score(learned)-score(fixed))+" điểm.";
  const winners=k=>rows.filter(r=>r.values[k]===best(k)).map(r=>r.name).join(", ");
  $("table").replaceChildren();
  const scale=84/Math.max(1,...rows.map(r=>Math.abs(r.values[0])));
  for(const {name,values} of rows){
    const row=$("table").insertRow(),b=document.createElement("button");
    if(name===$("policy").value)row.className="chosen";
    b.textContent=name;row.insertCell().append(b);
    values.forEach((v,i)=>{
      const cell=row.insertCell();
      if(!i){
        const bar=document.createElement("i");bar.className="bar";bar.style.width=Math.abs(v)*scale+"px";
        if(v<0)bar.style.background="#cc5a3e";
        cell.append(bar);
      }
      cell.append((i===values.length-1&&v>0?"+":"")+format(v));
      if(i===0){
        const extra=row.insertCell(),difference=v-score(base);
        extra.className=difference>0?"plus":difference<0?"minus":"";
        extra.textContent=name===base?"Mốc":signed(difference);
      }
    });
    row.onclick=()=>{
      $("policy").value=name;load(0);document.querySelector(".grid").scrollIntoView({block:"start"});
    };
  }
  $("summary").textContent=count+" xe · "+(cases.length>1?"Trung bình "+cases.length+" ca mỗi cấu hình":"Một ca mỗi cấu hình")+
    ". "+winners(0)+" đạt điểm cao nhất ("+format(best(0))+"). "+winners(4)+" hoàn thành nhiều chuyến nhất ("+format(best(4))+").";
}
function replication(){
  if(stage5h)return deliveryRepeat();
  if(stage5f)return jointRepeat();
  if(stage5e)return chargeComparison();
  const zone=$("sample").value,include=s=>zone==="all"||s.fire===zone;
  const old=maps.flatMap(m=>m.cases).filter(include);
  const mean=(rows,k)=>rows.reduce((v,r)=>v+r[k],0)/rows.length;
  const scores={};
  $("repeatRows").replaceChildren();
  for(const name of ["Utility",teamData.policies[2],fixed,learned]){
    const rows=dispatchData.replication.filter(r=>include(r)&&r.policy===name);
    const tr=$("repeatRows").insertRow();
    if(name===learned)tr.className="chosen";
    scores[name]=mean(rows,"net");
    tr.insertCell().textContent=name;
    const reference=old.map(s=>s.runs[3][name].metrics),both=reference.concat(rows);
    for(const n of [mean(reference,"net"),scores[name],
                    ...["net","delivered","burned","mana_used"].map(k=>mean(both,k)),both.filter(r=>!r.mana_used).length])
      tr.insertCell().textContent=format(n);
  }
  const delta=p=>format(scores[learned]-scores[p]);
  $("repeatNote").textContent="Trên "+old.length+" ca mới mỗi cấu hình, chênh lệch điểm của 5D Double-DQN so với Utility là "+
    delta("Utility")+" và so với 5C Linh hoạt là "+delta(teamData.policies[2])+". Các cột gộp là trung bình trên "+
    (2*old.length)+" ca. Cột cuối đếm số ca không xuất xe trên cả hai bộ.";
}
$("sample").onchange=replication;
replication();
function paint(){
  draw();gantt();if(run.limits)controlChart();
  if(stage5e)energyPlot();
  if(stage5h&&!(stage5u&&isDry()))deliveryPlot();
  if(tick()!==rendered){rendered=tick();panel();}
}
function pause(){
  if(frame!==null)cancelAnimationFrame(frame);
  frame=null;previous=null;
  $("play").textContent=progress>=end?"↻ Phát lại":progress>0?"▶ Tiếp tục":"▶ Phát";
}
function seek(value){
  progress=Math.min(end,Math.max(0,value));pause();paint();
}
function animate(now){
  const dt=previous===null?0:Math.max(0,Math.min(250,now-previous));
  previous=now;
  progress=Math.min(end,progress+dt*Number($("speed").value)/1000);
  paint();
  if(progress>=end)pause();else frame=requestAnimationFrame(animate);
}
function countContacts(){
  let vehicles=0,people=0;
  return (scenario.people||scenario.human).map((person,t)=>{
    const points=run.robots.map(r=>key(r.frames[t][0]));
    const before=run.robots.map(r=>key(r.frames[t-1]?.[0]));
    points.forEach((p,i)=>{
      if(!p)return;
      if(stage5p){
        person.forEach((q,j)=>{
          if(p===key(q)||(t&&p===key(scenario.people[t-1][j])&&before[i]===key(q)))people++;
        });
      }else if(p===key(person)||(t&&p===key(scenario.human[t-1])&&before[i]===key(person)))people++;
      for(let j=0;j<i;j++){
        if(p===points[j]||(before[i]&&p===before[j]&&before[i]===points[j]))vehicles++;
      }
    });
    return [vehicles,people];
  });
}
function load(at){
  map=maps.find(m=>m.width===+$("size").value);
  scenario=map.cases.find(s=>s.seed===+$("seed").value&&s.fire===$("fire").value);
  if(stage5u)$("deliveryTrend").hidden=isDry();
  if(stage5u&&isDry()){
    scenario=turnDemo;
    run=scenario.settings[$("turnToggle").checked?"on":"off"];
  }else run=scenario.runs[$("count").value][$("policy").value];
  contacts=countContacts();
  const burned=new Set();
  waves=scenario.waves.map(wave=>{for(const p of wave)burned.add(key(p));return new Set(burned);});
  events=[{t:scenario.stock[0],i:-1,kind:"stock",text:"Báo hết hàng ("+scenario.stock[1].join(", ")+")"}];
  if(stage5e)loadStation();
  if(stage5u&&isDry()){
    loadSteering();
    $("planNote").textContent="Ca thử công tắc · Cùng ba xe, năm người và đơn hàng. Bảng lửa gần cửa được tính riêng.";
  }
  else if(stage5h)loadDelivery();
  $("dispatch").hidden=!run.limits;
  if(run.limits){
    $("dispatchTitle").textContent=run.metrics.policy+" · Phân công và thu xe";
    $("network").hidden=$("nextCap").hidden=!run.control?.length;
    if(run.control?.length){
      const changes=run.control.filter((v,i,a)=>i&&v[1]!==a[i-1][1]).map(e=>e[0]);
      $("nextCap").disabled=!changes.length;
      $("nextCap").onclick=()=>jump(changes);
    }
    const back=[],bids=[];
    run.limits.forEach(([,limit,robots],t)=>{
      if(robots.length)back.push(t);
      for(const i of robots)events.push({t,i,kind:"recall",text:"Gọi về cửa · giới hạn còn "+limit+" xe làm việc"});
    });
    for(const [t,i,slot,q,bid,group,changed] of run.assignments){
      if(changed||group>1)bids.push(t);
      events.push({t,i,kind:"assign",text:"Đích "+(slot?(stage5f?jobLabel(slot):"")+"("+slot.join(", ")+")":"cửa")+" · Q "+format(q)});
    }
    $("recall").disabled=!back.length;
    $("recall").textContent=back.length?"Tới lệnh thu xe":"Không có lệnh thu";
    $("recall").onclick=()=>jump(back);
    $("bid").textContent=bids.length?"Xem ghép việc":"Xem phân công";
    $("bid").disabled=!run.assignments.length;
    $("bid").onclick=()=>jump(bids.length?bids:run.assignments.map(a=>a[0]));
    legend("capacityKey",[["Xe trên sàn","#a7d9cc"],["Giới hạn làm việc","#a44229"]]);
  }
  run.robots.forEach((r,i)=>{
    for(const [t,kind,slot,value] of r.events){
      const text=kind==="fill"?"Fill ("+slot.join(", ")+") · +"+value+" điểm":kind==="drop"?"Giao "+slot+" món · +"+value+" điểm":kind==="pick"?"Lấy ("+slot.join(", ")+") · "+value+" điểm":"Hủy lấy ("+slot.join(", ")+")";
      events.push({t,i,kind,slot,value,text});
    }
    r.frames.forEach(([p,kind],t)=>{
      if(kind==="yield"||kind==="burn")events.push({t,i,kind,text:phases[kind][0]+" tại ("+p.join(", ")+")"});
    });
  });
  events.sort((a,b)=>a.t-b.t);
  yields=events.filter(e=>e.kind==="yield").map(e=>e.t);
  $("intro").textContent=end+" tick · "+scenario.items.length+" món hàng · Giỏ 3 món mỗi xe · Một cửa xuất dùng chung · "+(scenario.fire==="clear"?"Thử t(n) khi không có lửa.":scenario.fire==="far"?"Lửa bắt đầu ở góc xa cửa.":"Lửa bắt đầu gần cửa xuất.");
  $("gantt").style.height=(36+30*run.robots.length)+"px";
  const dockKey=stage5e&&(stage5f||run.metrics.policy!==fixed)?["Cửa và trạm sạc","#6850b7"]:["Cửa xuất","#173c44"];
  legend("mapLegend",run.robots.map((_,i)=>[bot(i),colors[i]]).concat([["Người","#7044a2"],["Lửa","#d54222"],["Hàng","#51756a"],dockKey]));
  if(stage5f&&chargeData.mixed){
    $("intro").textContent+=" Có "+scenario.incoming.length+" kiện fill chờ tại cửa.";
    const item=document.createElement("span");
    item.innerHTML='<i style="background:#8b4298"></i>Đích fill · ✓ đã đặt';
    $("mapLegend").append(item);
  }
  legend("modes",Object.values(phases));
  rendered=-1;seek(at);compare();
  if(at<end)$("play").textContent="▶ Phát";
}
$("play").onclick=()=>{
  if(frame!==null)return pause();
  if(progress>=end)seek(0);
  $("play").textContent="Ⅱ Tạm dừng";
  frame=requestAnimationFrame(animate);
};
$("stop").onclick=()=>seek(0);
$("step").onclick=()=>seek(tick()+1);
$("back").onclick=()=>seek(tick()-1);
$("scrub").oninput=e=>seek(+e.target.value);
$("gantt").onclick=e=>seek(Math.round((e.offsetX-36)*end/($("gantt").clientWidth-53)));
$("conflict").onclick=()=>seek(yields.find(t=>t>tick())??yields[0]);
$("trails").onchange=draw;
$("view").onclick=()=>{full=!full;$("view").textContent=full?"Theo đội xe":"Toàn kho";draw();};
for(const id of ["size","count","seed","policy","fire"])$(id).onchange=()=>load(0);
$("scope").onchange=compare;
$("base").onchange=compare;
$("capacity").onclick=e=>seek(Math.round((e.offsetX-24)*end/($("capacity").clientWidth-45)));
load(Math.max(0,Math.min(end,Number(query.get("tick")||(stage5u&&isDry()?0:stage5f?jointStart():stage5e?84:stage5d?30:7))||0)));
if(window.ResizeObserver)new ResizeObserver(paint).observe($("floor"));
else window.addEventListener("resize",paint);
