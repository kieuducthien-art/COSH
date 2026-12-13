"use strict";
// This script is loaded only for 360-tick shifts. The controls are shared with fleet.js.
function setupCharging(){
  document.title="COSH · Trạm sạc 5E";
  document.querySelector("h1").textContent="5E · Điều phối sạc";
  $("base").value=fixed;
  $("port").hidden=$("station").hidden=false;
  $("speed").add(new Option("8×","32"));
  $("speed").value="16";
  $("energyRules").textContent="Xe khởi hành với 200 mana và tiêu 1 mỗi tick hoạt động trên sàn. Xe muốn sạc phải về cửa, giao hàng nếu có rồi xếp hàng ngoài sàn. Một cổng phục vụ theo thứ tự đến, nạp tối đa "+chargeData.rate+" mana mỗi tick tới khi đầy. Xe hết mana trên đường sẽ ngừng hoạt động. Điểm = giá trị giao − 100 × xe cháy − 0,1 × mana tiêu hao. Mana nạp thêm không được trừ khỏi lượng đã dùng.";
  $("learning").textContent="5D Ngưỡng 5C không sạc. 5D + sạc 50 về sạc khi còn tối đa "+chargeData.reserve+" mana. 5E chọn điểm cao hơn giữa tiếp tục và sạc. Điểm sạc bằng Q cộng "+format(chargeData.bias[0])+" tại cửa hoặc "+format(chargeData.bias[1])+" khi đang trên đường. Mạng học "+chargeData.episodes+" ca, dùng bản sau ca "+chargeData.selected+".";
  $("training").textContent="Xe xét sạc khi nhận đích lấy hàng hoặc mỗi "+chargeData.review+" tick lúc đang đi lấy, nếu chưa đầy và mana ít hơn thời gian còn lại. Ba phương án dùng chung ngưỡng thu xe khi lửa cách cửa "+chargeData.thresholds.join(", ")+" ô và cùng bộ chọn hàng 5D.";
  $("training").nextElementSibling.hidden=true;
  const labels=["Thuật toán","Điểm ròng","Δ điểm","Mana dùng","Giá trị giao","Xe cháy","Chuyến giao","Xe cạn pin","Lượt sạc","Mana nạp","Tick chờ sạc","Δ giao · 3 xe − 1 xe"];
  const header=$("table").closest("table").tHead.rows[0];
  header.replaceChildren(...labels.map(label=>{
    const th=document.createElement("th");th.textContent=label;return th;
  }));
  document.querySelector("#repeat > p").textContent="Hai kho, 360 tick. Bộ cũ dùng seed 0–9, bộ mới dùng seed 62000–62009. Chọn từng seed ở đầu trang để xem lại.";
  const cols=$("repeatRows").closest("table").tHead.rows[0].cells;
  cols[5].textContent="Xe cạn pin gộp";cols[6].textContent="Mana nạp gộp";cols[7].textContent="Tick chờ sạc gộp";
  $("energyChart").onclick=e=>seek(Math.round((e.offsetX-36)*end/($("energyChart").clientWidth-53)));
}

function chargeComparison(){
  const zone=$("sample").value;
  const cases=maps.flatMap(m=>m.cases).filter(s=>zone==="all"||s.fire===zone);
  const avg=(rows,k)=>rows.reduce((sum,r)=>sum+r[k],0)/rows.length;
  const scores=[];
  $("repeatRows").replaceChildren();
  for(const name of policies){
    const rows=cases.map(s=>s.runs[3][name].metrics);
    const tr=$("repeatRows").insertRow();
    if(name===learned)tr.className="chosen";
    tr.insertCell().textContent=name;
    scores.push(avg(rows,"net"));
    for(const v of [avg(rows.filter(r=>r.seed<config.repeat),"net"),avg(rows.filter(r=>r.seed>=config.repeat),"net"),
                     ...["net","delivered","depleted","charged","queued"].map(k=>avg(rows,k))])
      tr.insertCell().textContent=v.toLocaleString("vi-VN",{maximumFractionDigits:3});
  }
  $("repeatNote").textContent="Trên "+cases.length+" ca ba xe mỗi phương án, chênh lệch điểm 5E so với 5D gốc là "+
    format(scores[2]-scores[0])+" và so với sạc ở ngưỡng 50 mana là "+format(scores[2]-scores[1])+".";
}

const stationLabels={request:"Yêu cầu sạc",charge:"Cắm sạc",plug_wait:"Xếp hàng chờ sạc",
  full:"Đầy pin, trả cổng",failed:"Không về được trạm"};
function loadStation(){
  for(const [t,i,kind,mana] of run.station)
    events.push({t,i,kind,text:stationLabels[kind]+" · "+mana+" mana"});
  run.robots.forEach((r,i)=>{
    const t=r.frames.findIndex(f=>f[1]==="empty");
    if(t>=0)events.push({t,i,kind:"empty",text:"Cạn mana, ngừng hoạt động"});
  });
  if(stage5f)loadJoint();
  const times=k=>events.filter(e=>e.kind===k).map(e=>e.t).sort((a,b)=>a-b);
  for(const [id,steps] of [["toReview",run.reviews.map(r=>r[0])],["toRequest",times("request")],["toPlug",times("charge")],
                           ["toFull",times("full")],["toEmpty",stage5f?run.robots.flatMap(r=>[r.energy.indexOf(0)]).filter(i=>i>=0).sort((a,b)=>a-b):times("empty")]]){
    $(id).disabled=!steps.length;
    $(id).onclick=()=>jump(steps);
  }
  legend("energyLegend",run.robots.map((_,i)=>[bot(i),colors[i]]).concat([["Cổng đang sạc","#e1d9f9"],["50 mana","#b54b2c"]]));
}

function showStation(t){
  const frames=run.robots.map(r=>r.frames[t]);
  const plug=frames.findIndex(f=>f[1]==="charge");
  const queue=frames.flatMap((f,i)=>f[1]==="plug_wait"?[bot(i)]:[]);
  const state=!stage5f&&run.metrics.policy===fixed?"Không sử dụng trạm":plug<0?"Cổng trống":
    bot(plug)+" đang sạc · "+run.robots[plug].energy[t]+" / "+batteryMax+" mana";
  $("port").textContent="⚡ "+state+(queue.length?" · Chờ "+queue.join(", "):"");
  $("stationState").textContent=state;
  let used=0,added=0,wait=0;
  for(const r of run.robots)for(let k=0;k<t;k++){
    const diff=r.energy[k+1]-r.energy[k];
    if(diff>0)added+=diff;else used-=diff;
    if(r.frames[k][1]==="plug_wait")wait++;
  }
  const metrics=["Tiêu hao "+used+" mana","Đã nạp "+added+" mana","Chờ sạc "+wait+" tick xe",
                 stage5f?"Chạm 0 mana "+run.robots.filter(r=>r.energy.slice(0,t+1).includes(0)).length+" xe":"Cạn pin "+frames.filter(f=>f[1]==="empty").length+" xe"];
  $("stationMetrics").replaceChildren(...metrics.map(v=>{
    const b=document.createElement("strong");b.textContent=v;return b;
  }));
  if(stage5f)showReserve(t);
  const at=run.reviews.filter(e=>e[0]<=t).at(-1)?.[0];
  $("chargeReason").textContent=!stage5f&&run.metrics.policy===fixed?"5D gốc không có trạm. Xe cạn mana dừng hoạt động đến hết ca.":
    !run.reviews.length?"Ca này không có thời điểm cần xét sạc.":
    at===undefined?"Chưa có quyết định sạc. Chọn “Tới quyết định” để xem lần đánh giá kế tiếp.":
    run.reviews.filter(e=>e[0]===at).map(([,i,a,q,mana,d])=>
      "Tick "+at+" · "+bot(i)+" còn "+mana+" mana · Cách cửa "+d+" bước trên sàn tĩnh · "+
      (stage5f?"Mạng đề xuất · ":"")+(q.length?"Điểm tiếp tục "+q[0].toFixed(4).replace(".",",")+" / sạc "+q[1].toFixed(4).replace(".",","):
      "Ngưỡng "+chargeData.reserve+" mana")+" → "+(a?(d?"Về sạc":"Vào trạm"):"Tiếp tục")).join(" | ");
}

function energyPlot(){
  const [c,w,h]=canvas("energyChart"),dx=(w-53)/end;
  const x=t=>36+t*dx,y=v=>h-24-v*(h-36)/batteryMax;
  c.fillStyle="#e9e3fa";
  for(let t=0;t<end;t++){
    if(run.robots.some(r=>r.frames[t][1]==="charge"))c.fillRect(x(t),y(batteryMax),dx+.3,h-36);
  }
  c.font="12px Segoe UI";c.textAlign="right";
  for(let v=0;v<=batteryMax;v+=50){
    c.fillStyle="#426267";c.fillText(v,30,y(v)+4);
    c.strokeStyle=v===50?"#b54b2c":"#dbe6e8";c.setLineDash(v===50?[5,4]:[]);
    c.beginPath();c.moveTo(x(0),y(v));c.lineTo(x(end),y(v));c.stroke();
  }
  c.setLineDash([]);c.textAlign="center";
  for(let t=0;t<=end;t+=60)c.fillText(t,x(t),h-5);
  run.robots.forEach((r,i)=>{
    c.strokeStyle=c.fillStyle=colors[i];c.lineWidth=2;c.beginPath();
    r.energy.forEach((v,t)=>c.lineTo(x(t),y(v)));c.stroke();
    c.beginPath();c.arc(x(tick()),y(r.energy[tick()]),4,0,Math.PI*2);c.fill();
  });
  c.fillStyle="#153941";c.fillRect(x(progress)-.7,5,1.4,h-25);
}
