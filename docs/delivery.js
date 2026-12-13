"use strict";
const chargeData=deliveryData.scene;
for(const m of chargeData.maps)for(const s of m.cases){
  s.runs={};
  for(const n of chargeData.config.robot_counts){
    const id=[m.width,s.fire,s.seed,n].join("/");
    s.runs[n]={[budgetData.policy]:budgetData.runs[id],[deliveryData.policy]:deliveryData.runs[id]};
  }
}
function setupDelivery(info){
  const d=deliveryData;
  document.title="COSH · Giao hàng 5H";
  document.querySelector("h1").textContent="5H · Giao hàng an toàn";
  $("budgetSummary").hidden=false;
  info.textContent="Chỉ tính hàng lấy đã giao tại cửa. Kiện fill được tính riêng trong điểm tổng. Chọn một dòng để xem cùng thời điểm với chính sách khác.";
  const tools=document.querySelector("#station .tools");
  tools.querySelectorAll("a").forEach(a=>a.remove());
  const fire=document.createElement("button");
  fire.id="toFire";fire.textContent="Tới lệnh tránh lửa";$("toGuard").after(fire);
  const note=document.createElement("p");note.id="fireNote";$("decision").after(note);
  const plan=document.createElement("p");plan.id="planNote";note.after(plan);
  $("energyRules").previousElementSibling.previousElementSibling.textContent=chargeData.mixed?
    "Cả hai dùng sáu kiện nhập cùng danh sách ngăn đích. Xe rời cửa có thể mang một kiện, đặt lên kệ rồi lấy tối đa ba món. Mỗi kiện fill hoàn tất được cộng 20 điểm tổng.":
    "Mỗi xe mang tối đa ba món. Món đã lấy còn trên xe khi kết thúc ca không được tính vào hàng giao.";
  $("learning").textContent="5H học tiếp từ 5G trong "+d.episodes+" ca. Chọn mốc "+d.selected+
    " theo số xe cháy và chạm 0, sau đó xét giá trị giao. Mạng phân công chấm cả giá trị tiềm năng của các món có thể gom tiếp. Mỗi lần chỉ giữ chỗ cho một đích. Mạng điều phối chấm lại số xe mỗi "+d.interval+" tick.";
  $("training").textContent="5H kiểm tra cả hành trình tới kệ, lúc nâng và đường về. Biên tại mỗi ô bằng hệ số dự báo ("+d.spread+" khi lửa cách cửa tối đa 25 ô, 6 khi xa hơn)"+
    " × khoảng cách ô tới lửa hiện tại − số tick dự kiến tới ô. Xe loại chuyến hoặc về sớm nếu biên dưới "+d.fireBuffer+
    " tick. D* Lite tránh khu vực sát lửa. Cả hai chính sách dùng trạm một cổng và dự phòng "+d.buffer+
    " mana. Kết quả mô phỏng không bảo đảm cho mọi diễn biến cháy.";
  const trend=document.createElement("section");
  trend.id="deliveryTrend";trend.className="card pad";
  trend.innerHTML='<div class="line"><h2>Giá trị đã giao trong ca</h2><strong id="trendRead"></strong></div><div class="legend" id="trendKey"></div><canvas id="deliveryChart" aria-label="Giá trị giao tích lũy của 5G và 5H, nhấn để tua"></canvas><div class="line"><div id="deliveryActions"><button id="toDrop">Lần giao tiếp theo</button><button id="toBurn">Xem xe cháy của 5G</button><button id="switchRun">Đổi thuật toán</button></div><a href="#results">Xem bảng so sánh ↓</a></div><p id="trendNote"></p>';
  $("stats").after(trend);
  $("deliveryChart").onclick=e=>seek(Math.round((e.offsetX-44)*end/($("deliveryChart").clientWidth-60)));
  $("switchRun").onclick=()=>{$("policy").value=run.metrics.policy===fixed?learned:fixed;load(tick());};
  $("toBurn").onclick=()=>{
    const pick=!chargeData.mixed;
    location.search="?stage=5h&mode="+(pick?"pick&size=60&fire=far&seed=9&tick=225":"mixed&size=120&fire=near&seed=62002&tick=58")+
      "&count=3&scope=case&policy="+encodeURIComponent(fixed);
  };
  const split=document.createElement("div");split.id="split";$("impact").after(split);
  headers("table",["Thuật toán","Giá trị giao","Δ giao","Xe cháy","Xe chạm 0","Pin thấp nhất","Điểm tổng","Món giao","Kiện fill","Mana dùng","Lượt sạc","Ca không xuất xe"]);
  document.querySelector("#repeat h2").textContent="Tổng hợp và kiểm chứng độc lập";
  document.querySelector("#repeat > p").textContent="Cùng quy mô đội và loại việc đang chọn. Dòng gộp gồm bộ phát lại và hai nhóm bên dưới. Xe cháy, chạm 0 và ca không xuất xe được tính theo tổng số.";
  headers("repeatRows",["Bộ seed","Chính sách","Giá trị giao/ca","Điểm tổng/ca","Fill/ca","Xe cháy","Xe chạm 0","Pin thấp nhất","Ca không xuất xe"]);
  $("base").closest("label").hidden=true;
}
let trendData;
const trendColors=["#536d9f","#007562"];
function loadDelivery(){
  trendData=policies.map(p=>{
    const robots=scenario.runs[$("count").value][p].robots;
    return Array.from({length:end+1},(_,t)=>robots.reduce((v,r)=>v+r.frames[t][3],0));
  });
  legend("trendKey",policies.map((p,i)=>[p,trendColors[i]]));
  const steps=run.robots.flatMap(r=>r.events.filter(e=>e[1]==="drop").map(e=>e[0])).sort((a,b)=>a-b);
  $("toDrop").disabled=!steps.length;$("toDrop").onclick=()=>jump(steps);
  $("switchRun").textContent=run.metrics.policy===fixed?"Xem 5H cùng tick":"Xem 5G cùng tick";
  $("trendNote").textContent="Giá trị chỉ tăng khi xe giao hàng tại cửa. Nhấn biểu đồ để tua cả hai đường cùng lúc.";
}
function deliveryPlot(){
  const [c,w,h]=canvas("deliveryChart");
  const max=Math.max(50,Math.ceil(Math.max(...trendData.map(s=>s[end]))/50)*50);
  const x=t=>44+(w-60)*t/end,y=v=>h-26-(h-40)*v/max;
  c.font="12px Segoe UI";c.textAlign="right";c.fillStyle="#536d74";
  for(const val of [0,max/2,max]){
    c.fillText(format(val),36,y(val)+4);c.fillStyle="#e0e9e8";c.fillRect(44,y(val),w-60,1);c.fillStyle="#536d74";
  }
  c.textAlign="center";for(let t=0;t<=end;t+=60)c.fillText(t,x(t),h-6);
  trendData.forEach((series,i)=>{
    c.beginPath();c.moveTo(x(0),y(0));
    for(let t=1;t<=end;t++){c.lineTo(x(t),y(series[t-1]));c.lineTo(x(t),y(series[t]));}
    c.strokeStyle=c.fillStyle=trendColors[i];c.lineWidth=i?2.5:3.5;c.stroke();
    c.beginPath();c.arc(x(tick()),y(series[tick()]),4,0,Math.PI*2);c.fill();
  });
  c.fillStyle="#172f39";c.fillRect(x(progress),5,1.4,h-25);
}
function deliveryPanel(t){
  const [g,h]=trendData.map(s=>s[t]);
  $("trendRead").textContent="T"+t+" · 5G "+g+" · 5H "+h+" · Δ "+signedJoint(h-g);
  const a=run.bundles?.filter(e=>e[0]<=t).at(-1);
  const alert=run.safety?.filter(e=>e[0]<=t).at(-1);
  $("planNote").textContent=alert&&(!a||alert[0]>=a[0])?
    "Tick "+alert[0]+" · "+bot(alert[1])+" thu xe khi đang giữ "+alert[3]+" điểm hàng. Biên dự báo còn "+alert[2]+" tick. Xe cũng quay về khi cách lửa tối đa hai ô.":
    a?"Tick "+a[0]+" · "+bot(a[1])+" ước tính "+format(a[3])+" điểm ưu tiên cho nhóm việc trong "+a[4]+" tick. Chỉ đích đầu được giữ chỗ.":
    run.bundles?"Chưa có phương án gom hàng.":"5G đánh giá từng đích và kiểm tra đường về khi lửa cách cửa tối đa 25 ô.";
}
function deliveryComparison(){
  const scope=$("scope").value,n=$("count").value;
  const cases=(scope==="case"?[scenario]:scope==="group"?map.cases:maps.flatMap(m=>m.cases))
    .filter(c=>scope==="all"||c.fire===scenario.fire);
  const rows=(p,count=n)=>cases.map(c=>c.runs[count][p].metrics);
  const mean=(p,k,count=n)=>jointMean(rows(p,count),k);
  const h=rows(learned),g=rows(fixed),old=mean(fixed,"delivered"),now=mean(learned,"delivered");
  const change=now-old;
  $("budgetSummary").replaceChildren();
  for(const [title,value,detail] of [
    ["5H · Giá trị giao/ca",format(now),n+" xe · "+h.length+" ca"],
    ["Chênh lệch với 5G",signedJoint(change),old>0?signedJoint(100*change/old)+"%":"5G giao 0 điểm"],
    ["Xe cháy · 5H",jointSum(h,"burned"),"5G · "+jointSum(g,"burned")+" xe"],
    ["Xe chạm 0 · 5H",jointSum(h,"zero"),"Pin thấp nhất "+Math.min(...h.map(r=>r.minimum))+" / 200"]]){
    const div=document.createElement("div"),s=document.createElement("small"),b=document.createElement("b"),a=document.createElement("a");
    s.textContent=title;b.textContent=value;b.className=String(value).startsWith("-")?"minus":"plus";
    a.href="#results";a.textContent=detail+" ↘";div.append(s,b,a);$("budgetSummary").append(div);
  }
  $("pair").hidden=true;$("pair").style.display="none";
  const deltas=h.map((r,i)=>r.delivered-g[i].delivered);
  $("difference").textContent="5H so với 5G · "+signedJoint(change)+" giá trị giao/ca · "+deltas.filter(x=>x>0).length+" thắng, "+
    deltas.filter(x=>x===0).length+" hòa, "+deltas.filter(x=>x<0).length+" thua.";
  $("impact").textContent="Một xe · "+signedJoint(mean(learned,"delivered",1)-mean(fixed,"delivered",1))+
    " giá trị giao/ca. Ba xe · "+signedJoint(mean(learned,"delivered",3)-mean(fixed,"delivered",3))+" giá trị giao/ca.";
  $("split").replaceChildren();
  const zones=["far","near"].map(z=>cases.filter(c=>c.fire===z));
  const peak=Math.max(1,...zones.filter(z=>z.length).flatMap(z=>policies.map(p=>jointMean(z.map(c=>c.runs[n][p].metrics),"delivered"))));
  zones.forEach((z,j)=>{
    if(!z.length)return;
    const block=document.createElement("div"),title=document.createElement("h3");
    title.textContent=(j?"Lửa gần cửa":"Lửa xa cửa")+" · "+z.length+" ca";block.append(title);
    policies.forEach((p,i)=>{
      const v=jointMean(z.map(c=>c.runs[n][p].metrics),"delivered");
      const row=document.createElement("p"),rail=document.createElement("span"),bar=document.createElement("i"),num=document.createElement("strong");
      bar.style.width=v/peak*100+"%";bar.style.background=trendColors[i];rail.append(bar);
      num.textContent=format(v);row.append(p,rail,num);block.append(row);
    });
    $("split").append(block);
  });
  $("table").replaceChildren();
  for(const p of policies){
    const data=rows(p),tr=$("table").insertRow(),button=document.createElement("button");
    if(p===run.metrics.policy)tr.className="chosen";
    button.textContent=p;tr.insertCell().append(button);
    tr.insertCell().textContent=format(mean(p,"delivered"));
    tr.insertCell().textContent=p===fixed?"Mốc":signedJoint(change);
    for(const v of [jointSum(data,"burned"),jointSum(data,"zero"),Math.min(...data.map(r=>r.minimum)),
        ...["total","units","fills","mana_used","sessions"].map(k=>mean(p,k)),jointSum(data,"idle")])tr.insertCell().textContent=format(v);
    tr.onclick=()=>{$("policy").value=p;load(tick());document.querySelector(".grid").scrollIntoView();};
  }
  $("summary").textContent=n+" xe · "+cases.length+" ca mỗi chính sách. Xe cháy, xe chạm 0 và ca không xuất xe là tổng số. Pin ghi mức thấp nhất. Các cột khác là trung bình mỗi ca. Điểm tổng = giá trị giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana dùng.";
  deliveryRepeat();
}
function deliveryRepeat(){
  const n=Number($("count").value),zone=$("sample").value,notes=[];
  $("repeatRows").replaceChildren();
  const replay=maps.flatMap(m=>m.cases.flatMap(c=>policies.map(p=>c.runs[n][p].metrics)));
  const combined=replay.concat(deliveryData.archive,deliveryData.unseen);
  for(const [label,data] of [["Gộp cả ba bộ",combined],["82000–82009, 83000–83009, 93000–93009",deliveryData.archive],["94000–94009 · độc lập",deliveryData.unseen]]){
    const group=data.filter(r=>r.robots===n&&(zone==="all"||r.fire===zone));
    const values=[];
    for(const p of policies){
      const rows=group.filter(r=>r.policy===p),tr=$("repeatRows").insertRow();
      if(p===learned)tr.className="chosen";
      tr.insertCell().textContent=label;tr.insertCell().textContent=p;
      values.push(jointMean(rows,"delivered"));
      for(const v of [values.at(-1),jointMean(rows,"total"),jointMean(rows,"fills"),jointSum(rows,"burned"),
          jointSum(rows,"zero"),Math.min(...rows.map(r=>r.minimum)),jointSum(rows,"idle")])tr.insertCell().textContent=format(v);
    }
    notes.push(label+" · "+group.length/2+" ca mỗi chính sách · Δ giao "+signedJoint(values[1]-values[0]));
  }
  $("repeatNote").textContent=n+" xe. "+notes.join(" | ");
}
