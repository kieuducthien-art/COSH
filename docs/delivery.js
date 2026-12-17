"use strict";
const chargeData=stage5o?gateData.scene:stage5n?ecoData.scene:stage5l?reserveData.scene:stage5j?balancedData.scene:deliveryData.scene;
const baseline=stage5o?gateData.baseline:stage5n?ecoData.baseline:stage5m?reserveData:stage5l?corridorData:stage5k?balancedData:stage5j?pairedData:stage5i?deliveryData:budgetData;
const challenger=stage5o?gateData:stage5n?ecoData:stage5m?relayData:stage5l?reserveData:stage5k?corridorData:stage5j?balancedData:stage5i?pairedData:deliveryData;
const oldName=baseline.policy.slice(0,2),newName=challenger.policy.slice(0,2);
if(stage5m)chargeData.config.robot_counts=[3];
chargeData.policies=[baseline.policy,challenger.policy];
for(const m of chargeData.maps)for(const s of m.cases){
  s.runs={};
  for(const n of chargeData.config.robot_counts){
    const id=[m.width,s.fire,s.seed,n].join("/");
    s.runs[n]={[baseline.policy]:baseline.runs[id],[challenger.policy]:challenger.runs[id]};
  }
}
function setupDelivery(info){
  const d=challenger;
  document.title=stage5i?"COSH · Ghép chuyến 5I":"COSH · Giao hàng 5H";
  document.querySelector("h1").textContent=stage5i?"5I · Ghép chuyến lấy và fill":"5H · Giao hàng an toàn";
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
  if(stage5j){
    setupBalance(info);
  }else if(stage5i){
    $("learning").textContent="5I học tiếp từ 5H trong "+d.episodes+" ca. Mốc "+d.selected+" được chọn theo số xe cháy và chạm 0, sau đó xét giá trị giao cộng 20 điểm mỗi kiện fill. Ca một xe có trọng số gấp đôi khi chọn mô hình. Khi báo cáo, mỗi ca chỉ tính một lần. "+
      "5I xét tối đa ba món kể cả sau khi fill. Mạng phân công nhận thêm số món dự kiến, thời gian tăng thêm do fill và giá trị hàng lấy. Chỉ giữ chỗ cho điểm dừng đầu, rồi đánh giá lại khi tới kệ. Khi còn việc lấy, một xe bị trừ "+format(d.detour)+" điểm ưu tiên cho mỗi tick đi vòng vượt hai tick. Với kho nhỏ và lửa ban đầu ở xa cửa, xe ưu tiên chuyến lấy có giá trị cao hơn.";
  }
  $("training").textContent=newName+" kiểm tra cả hành trình tới kệ, lúc nâng và đường về. Biên tại mỗi ô bằng hệ số dự báo ("+d.spread+" khi lửa cách cửa tối đa 25 ô, 6 khi xa hơn)"+
    " × khoảng cách ô tới lửa hiện tại − số tick dự kiến tới ô. Xe loại chuyến hoặc về sớm nếu biên dưới "+d.fireBuffer+
    " tick. D* Lite tránh khu vực sát lửa. Cả hai chính sách dùng trạm một cổng và dự phòng "+d.buffer+
    " mana. Kết quả mô phỏng không bảo đảm cho mọi diễn biến cháy.";
  if(stage5v){
    $("training").textContent="Xe quan sát năm người trong bán kính 3 ô, dự báo chuyển động 5 tick và kiểm tra lối về sau từng bước. Trong đám cháy, t(n) bằng 0. Mỗi lần xoay 90° vẫn trừ 0,5 mana. Dự báo lửa có thể sai khi tốc độ lan thay đổi.";
  }else if(stage5u){
    $("training").textContent="5U quan sát người trong 3 ô và dự báo 5 tick để chọn bước đi hoặc chờ. Khi có lửa, 5U đặt t(n) bằng 0 và vẫn trừ mana sau mỗi lần xoay. Kết quả chỉ mô tả các ca đã chạy.";
  }else if(stage5p){
    $("training").textContent="Xe phát hiện người trong 3 ô theo hàng và cột. A* xét bước đi hoặc chờ trong 5 tick, cộng phí rẽ, phí đến gần người và quãng đường còn lại. Xe chỉ thực hiện bước đầu rồi quan sát lại. Cả hai bản đều chặn trùng ô và đổi chỗ với người.";
  }else if(stage5o){
    $("training").textContent="5O kiểm tra lối về mỗi tick và giữ 22 mana dự phòng khi nhận việc. Việc đặt kiện chỉ được tính sau khi nâng xong. Điểm giao chỉ tăng tại cửa. Kết quả an toàn giới hạn trong các ca đã chạy.";
  }else if(stage5n){
    $("training").textContent="5N ước tính phí xoay khi tới kệ và trở về. Khi lửa xa, bộ điều phối ưu tiên gom các đích chung tuyến. Chỉ ngăn tiếp theo được đặt chỗ. Lửa và người di chuyển có thể buộc xe đổi hướng. Mức pin thấp nhất là số đo thực nghiệm.";
  }else if(stage5m){
    $("training").textContent="5M dự phòng 20 mana khi lửa khởi phát xa cửa, ngoại trừ kho lớn chỉ lấy dùng 19. Khi lửa gần, 5M giữ 19 và rút ngắn chuyến nếu lửa lan nhanh. 5L dự phòng 19. Cả hai dùng một cổng sạc, 200 mana mỗi xe và kiểm tra đường về ở mỗi tick. Khi lửa gần, hệ số dự báo giảm từ 6 xuống 5 nếu lửa tiến nhanh. Phép thử chỉ phản ánh các ca đã chạy.";
  }else if(stage5l){
    $("training").textContent="5L dự phòng "+d.buffer+" mana khi nhận việc và kiểm tra đường về mỗi tick. 5K dự phòng 10–18 mana. Khi lửa khởi phát gần cửa, 5L thử hai lối ngắn nhất và ước tính thời gian lan 6 tick mỗi ô, giảm còn 5 nếu lửa tiến về cửa nhanh. Đây là ước tính. Xe có thể phải chờ hoặc đổi đường nên pin thực tế có thể xuống dưới ngưỡng dự kiến.";
  }else if(stage5k){
    $("training").textContent="5K so sánh thêm một đường ngắn nhất khi lửa xuất phát gần cửa. Biên dự báo tại từng ô bằng số tick lan ước tính nhân khoảng cách đến lửa hiện tại, trừ thời gian đi tới ô. Xe kiểm tra lại mỗi tick và thu hồi khi biên không đạt. 5J dự phòng 18 mana. Dự phòng của 5K được chọn theo nhóm ca và hiển thị tại trạm sạc. Kết quả mô phỏng có giới hạn.";
  }else if(stage5j)$("training").textContent+=" 5J xét chuyến có tổng thời gian ước tính tối đa bằng "+d.doorBudget+" lần khoảng cách hiện tại từ cửa đến lửa. 5I dùng hệ số 4. Cả hai vẫn kiểm tra biên từng ô.";
  const trend=document.createElement("section");
  trend.id="deliveryTrend";trend.className="card pad";
  trend.innerHTML='<div class="line"><h2>Giá trị đã giao trong ca</h2><strong id="trendRead"></strong></div><div class="legend" id="trendKey"></div><canvas id="deliveryChart" aria-label="Giá trị giao tích lũy của 5G và 5H, nhấn để tua"></canvas><div class="line"><div id="deliveryActions"><button id="toDrop">Lần giao tiếp theo</button><button id="toBurn">Xem xe cháy của 5G</button><button id="switchRun">Đổi thuật toán</button></div><a href="#results">Xem bảng so sánh ↓</a></div><p id="trendNote"></p>';
  if(stage5i){
    const toggle=trend.querySelector("#toBurn");
    toggle.id="toggleFill";
    toggle.textContent="Biểu đồ kiện fill";
    toggle.hidden=!chargeData.mixed;
    toggle.onclick=()=>{showFills=!showFills;loadDelivery();deliveryPanel(tick());deliveryPlot();};
  }
  $("stats").after(trend);
  if(stage5m&&chargeData.mixed)$("trendRead").parentNode.insertAdjacentHTML("afterend",'<div id="relaySteps"></div>');
  $("deliveryChart").onclick=e=>seek(Math.round((e.offsetX-44)*end/($("deliveryChart").clientWidth-60)));
  $("switchRun").onclick=()=>{$("policy").value=run.metrics.policy===fixed?learned:fixed;load(tick());};
  if(!stage5i)$("toBurn").onclick=()=>{
    const pick=!chargeData.mixed;
    location.search="?stage=5h&mode="+(pick?"pick&size=60&fire=far&seed=9&tick=225":"mixed&size=120&fire=near&seed=62002&tick=58")+
      "&count=3&scope=case&policy="+encodeURIComponent(fixed);
  };
  if(stage5i){
    const all=document.createElement("a");
    all.href="#repeat";
    all.textContent=stage5m?"So sánh ba xe ↓":stage5j?"So sánh cả hai đội ↓":"Xem cả 280 ca mỗi nhóm ↓";
    if(stage5j)all.href=stage5m?"#objectives":"#balance";
    $("deliveryActions").after(all);
  }
  const split=document.createElement("div");split.id="split";$("impact").after(split);
  headers("table",["Thuật toán","Giá trị giao","Δ giao","Xe cháy","Xe chạm 0","Pin thấp nhất","Điểm tổng","Món giao","Kiện fill","Mana dùng","Lượt sạc","Ca không xuất xe"]);
  document.querySelector("#repeat h2").textContent=stage5m?"Kết quả theo từng bộ seed":"Tổng hợp và kiểm chứng độc lập";
  document.querySelector("#repeat > p").textContent="Cùng quy mô đội và loại việc đang chọn. Dòng gộp gồm bộ phát lại và hai nhóm bên dưới. Xe cháy, chạm 0 và ca không xuất xe được tính theo tổng số.";
  headers("repeatRows",["Bộ seed","Chính sách","Giá trị giao/ca","Điểm tổng/ca","Fill/ca","Xe cháy","Xe chạm 0","Pin thấp nhất","Ca không xuất xe"]);
  if(stage5o)gateHeadings();
  $("base").closest("label").hidden=true;
}
let trendData,showFills=false;
const trendColors=["#536d9f","#007562"];
function loadDelivery(){
  if(stage5m&&chargeData.mixed)relaySteps();
  if(stage5n)loadSteering();
  trendData=policies.map(p=>{
    const robots=scenario.runs[$("count").value][p].robots;
    if(showFills){
      const counts=new Array(end+1).fill(0);
      for(const r of robots)for(const [t,kind] of r.events)if(kind==="fill")counts[t]++;
      for(let t=1;t<=end;t++)counts[t]+=counts[t-1];
      return counts;
    }
    return Array.from({length:end+1},(_,t)=>robots.reduce((v,r)=>v+r.frames[t][3],0));
  });
  legend("trendKey",policies.map((p,i)=>[p,trendColors[i]]));
  const steps=run.robots.flatMap(r=>r.events.filter(e=>e[1]==="drop").map(e=>e[0])).sort((a,b)=>a-b);
  $("toDrop").disabled=!steps.length;$("toDrop").onclick=()=>jump(steps);
  $("switchRun").textContent="Xem "+(run.metrics.policy===fixed?newName:oldName)+" cùng tick";
  const title=showFills?"Kiện đã fill trong ca":"Giá trị đã giao trong ca";
  document.querySelector("#deliveryTrend h2").textContent=title;
  $("deliveryChart").setAttribute("aria-label",title+" · "+oldName+" và "+newName+", nhấn để tua");
  if(stage5i)$("toggleFill").textContent=showFills?"Biểu đồ giá trị giao":"Biểu đồ kiện fill";
  $("trendNote").textContent=showFills?"Mỗi bậc tăng là một kiện đặt xong tại đúng ngăn. Ca có sáu kiện chờ tại cửa.":"Giá trị chỉ tăng khi xe giao hàng tại cửa. Nhấn biểu đồ để tua cả hai đường cùng lúc.";
}
function deliveryPlot(){
  const [c,w,h]=canvas("deliveryChart");
  const max=showFills?6:Math.max(50,Math.ceil(Math.max(...trendData.map(s=>s[end]))/50)*50);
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
  if(stage5m&&chargeData.mixed)for(const b of $("relaySteps").querySelectorAll("button"))b.classList.toggle("reached",+b.dataset.t<=t);
  const [g,h]=trendData.map(s=>s[t]);
  $("trendRead").textContent="T"+t+" · "+oldName+" "+g+" · "+newName+" "+h+" · Δ "+signedJoint(h-g);
  const a=run.bundles?.filter(e=>e[0]<=t).at(-1);
  const alert=run.safety?.filter(e=>e[0]<=t).at(-1);
  $("planNote").textContent=alert&&(!a||alert[0]>=a[0])?
    stage5m&&alert[2]===-1000?"Tick "+alert[0]+" · "+bot(alert[1])+" quay về sớm vì lửa đe dọa hành lang dẫn về cửa.":
    "Tick "+alert[0]+" · "+bot(alert[1])+" thu xe khi đang giữ "+alert[3]+" điểm hàng. Biên dự báo còn "+alert[2]+" tick. Xe cũng quay về khi cách lửa tối đa hai ô.":
    a?.length>=7?"Tick "+a[0]+" · "+bot(a[1])+" dự kiến lấy "+a[5]+" món trong chuyến còn "+a[4]+" tick"+(a[6]?" · Fill thêm "+a[6]+" tick":"")+". Chỉ giữ chỗ cho đích đầu.":
    a?"Tick "+a[0]+" · "+bot(a[1])+" ước tính "+format(a[3])+" điểm ưu tiên cho nhóm việc trong "+a[4]+" tick. Chỉ đích đầu được giữ chỗ.":
    stage5o?"Cùng kho, cùng vị trí lửa và hàng hóa. Dùng nút đổi thuật toán để so sánh xe ở cùng tick.":
    stage5n?"5N kiểm tra lại pin và lối về sau khi nhường. Khi lửa xa, xe ưu tiên gom hàng cùng tuyến.":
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
    [newName+" · Giá trị giao/ca",format(now),n+" xe · "+h.length+(stage5l?" ca phát lại":" ca")+(stage5i?" · "+signedJoint(change)+" so với "+oldName:"")],
    stage5i&&chargeData.mixed?[newName+" · Kiện fill/ca",format(mean(learned,"fills")),signedJoint(mean(learned,"fills")-mean(fixed,"fills"))+" so với "+oldName]:
    ["Chênh lệch với "+oldName,signedJoint(change),old>0?signedJoint(100*change/old)+"%":oldName+" giao 0 điểm"],
    ["Xe cháy · "+newName,jointSum(h,"burned"),oldName+" · "+jointSum(g,"burned")+" xe"],
    ["Xe chạm 0 · "+newName,jointSum(h,"zero"),"Pin thấp nhất "+Math.min(...h.map(r=>r.minimum))+" / 200"]]){
    const div=document.createElement("div"),s=document.createElement("small"),b=document.createElement("b"),a=document.createElement("a");
    s.textContent=title;b.textContent=value;b.className=String(value).startsWith("-")?"minus":"plus";
    a.href="#results";a.textContent=detail+" ↘";div.append(s,b,a);$("budgetSummary").append(div);
  }
  $("pair").hidden=true;$("pair").style.display="none";
  const deltas=h.map((r,i)=>r.delivered-g[i].delivered);
  $("difference").textContent=newName+" so với "+oldName+" · "+signedJoint(change)+" giá trị giao/ca · "+deltas.filter(x=>x>0).length+" thắng, "+
    deltas.filter(x=>x===0).length+" hòa, "+deltas.filter(x=>x<0).length+" thua.";
  if(stage5o)$("impact").textContent="Chỉ tính các ca phát lại. Xem bảng lửa gần cửa để so sánh toàn bộ ca và nhóm kiểm tra độc lập.";
  else if(stage5n)$("impact").textContent="Cả hai thuật toán được chạy lại với phí xoay. Thẻ trên cùng dùng các ca phát lại. Bảng 5N bên dưới dùng cả bộ kiểm tra.";
  else if(stage5m)$("impact").textContent="Đội ba xe · Các ca phát lại trong phạm vi đã chọn. Xem bảng 5M để đối chiếu cả bộ cũ và bộ mới.";
  else $("impact").textContent="Một xe · "+signedJoint(mean(learned,"delivered",1)-mean(fixed,"delivered",1))+
    " giá trị giao/ca. Ba xe · "+signedJoint(mean(learned,"delivered",3)-mean(fixed,"delivered",3))+" giá trị giao/ca.";
  if(stage5i&&chargeData.mixed){
    const gains=h.map((r,i)=>r.fills-g[i].fills);
    $("difference").textContent+=" Fill · "+signedJoint(mean(learned,"fills")-mean(fixed,"fills"))+" kiện/ca. "+
      gains.filter((x,i)=>x>0&&deltas[i]>0).length+" ca tăng cả hai, "+gains.filter((x,i)=>x>0&&deltas[i]<0).length+" ca tăng fill nhưng giảm hàng giao.";
  }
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
  if(stage5j&&!stage5m)showBalance();
}
function deliveryRepeat(){
  const n=Number($("count").value),zone=$("sample").value,notes=[];
  $("repeatRows").replaceChildren();
  const replay=maps.flatMap(m=>m.cases.flatMap(c=>policies.map(p=>c.runs[n][p].metrics)));
  const combined=replay.concat(challenger.archive,challenger.unseen);
  if(stage5o)return gateRepeat(replay);
  const archive=stage5n?"200 seed cũ ngoài bộ phát lại":stage5m?"170 seed ngoài bộ phát lại, gồm 30 seed hồi quy":stage5l?"110 seed cũ ngoài bộ phát lại":stage5k?"80 seed cũ ngoài bộ phát lại":stage5j?"50 seed cũ ngoài bộ phát lại":stage5i?"40 seed cũ ngoài bộ phát lại":"82000–82009, 83000–83009, 93000–93009";
  const fresh=stage5n?"153000–153029":stage5m?"145000–145029":stage5l?"135000–135029":stage5k?"124000–124029":stage5j?"114000–114029":stage5i?"104000–104009":"94000–94009";
  for(const [label,data] of [["Gộp cả ba bộ",combined],[archive,challenger.archive],[fresh+(stage5m?" · cuối":stage5j?" · mới":" · độc lập"),challenger.unseen]]){
    const group=data.filter(r=>r.robots===n&&(zone==="all"||r.fire===zone));
    const values=[],fills=[];
    for(const p of policies){
      const rows=group.filter(r=>r.policy===p),tr=$("repeatRows").insertRow();
      if(p===learned)tr.className="chosen";
      tr.insertCell().textContent=label;tr.insertCell().textContent=p;
      values.push(jointMean(rows,"delivered"));fills.push(jointMean(rows,"fills"));
      for(const v of [values.at(-1),jointMean(rows,"total"),jointMean(rows,"fills"),jointSum(rows,"burned"),
          jointSum(rows,"zero"),Math.min(...rows.map(r=>r.minimum)),jointSum(rows,"idle")])tr.insertCell().textContent=format(v);
    }
    notes.push(label+" · "+group.length/2+" ca mỗi chính sách · Δ giao "+signedJoint(values[1]-values[0])+(stage5i&&chargeData.mixed?" · Δ fill "+signedJoint(fills[1]-fills[0]):""));
  }
  $("repeatNote").textContent=n+" xe. "+notes.join(" | ");
  if(stage5i){
    const totals=policies.map(p=>combined.filter(r=>r.policy===p&&r.robots===n&&(zone==="all"||r.fire===zone)));
    const scores=totals.map(rows=>jointMean(rows,"total"));
    $("repeatNote").textContent+=" · Δ điểm tổng gộp "+signedJoint(scores[1]-scores[0])+" mỗi ca.";
  }
}
