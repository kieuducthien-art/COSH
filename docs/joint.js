"use strict";
function headers(id, labels){
  const row=$(id).closest("table").tHead.rows[0];
  row.replaceChildren(...labels.map(label=>{
    const th=document.createElement("th");th.textContent=label;return th;
  }));
}

function setupJoint(){
  const d=chargeData;
  document.title="COSH · Điều phối 5F";
  document.querySelector("h1").textContent="5F · Điều phối đội xe";
  $("work").hidden=false;
  $("work").value=d.mixed?"mixed":"pick";
  $("work").onchange=()=>{
    const params=new URLSearchParams({stage:stage5ac?"5ac":stage5ab?"5ab":stage5aa?"5aa":stage5z?"5z":stage5y?"5y":stage5x?"5x":stage5w?"5w":stage5v?"5v":stage5u?"5u":stage5t?"5t":stage5s?"5s":stage5r?"5r":stage5q?"5q":stage5p?"5p":stage5o?"5o":stage5n?"5n":stage5m?"5m":stage5l?"5l":stage5k?"5k":stage5j?"5j":stage5i?"5i":stage5h?"5h":stage5g?"5g":"5f",mode:$("work").value});
    for(const id of ["size","seed","fire","count","scope"])params.set(id,$(id).value);
    params.set("policy",$("policy").value);
    if(!stage5h&&$("policy").value===fixed)params.set("policy",d.mixed?"5E Double-DQN":"5E + Fill");
    if(stage5u&&isDry()){
      params.set("scene","clear");
      params.set("turn",$("turnToggle").checked?"on":"off");
    }
    location.search=params;
  };
  if(d.mixed)phases.fill=["Fill lên kệ","#8b4298"];
  $("reserveNote").hidden=false;
  const info=document.createElement("p");
  info.style.cssText="padding:0 18px 14px;font-size:14px";
  info.textContent=d.mixed?
    "5E + Fill giữ điều phối và sạc của 5E, nhận cùng sáu kiện nhập như 5F. Mỗi kiện đặt đúng ngăn được 20 điểm.":
    "5E dùng lại luật và dữ liệu gốc. Cả ba phương án chỉ lấy hàng trong ca 360 tick.";
  info.append(" Hai bản 5F dùng cùng trọng số. Bản dự phòng kiểm tra đường về mỗi tick và nhường cửa cho xe về trạm.");
  $("pair").before(info);
  const tools=document.querySelector("#station .tools");
  tools.replaceChildren();
  for(const [id,label] of [["toFill","Tới lần fill"],["toGuard","Tới lệnh dự phòng"],["toClear","Tới lúc nhường cửa"]]){
    const b=document.createElement("button");b.id=id;b.textContent=label;tools.append(b);
  }
  $("toFill").hidden=!d.mixed;
  for(const [text,url] of [["5E chạm 0 mana","mode=pick&size=120&seed=62000&tick=308&policy=5E+Double-DQN"],
      [stage5g?"5G cùng ca":"5F cùng ca","mode=pick&size=120&seed=62000&tick=308"],["Lấy và fill","mode=mixed"]]){
    const a=document.createElement("a");a.textContent=text;a.href=(stage5g?"?stage=5g&":"?stage=5f&")+url;tools.append(a);
  }
  $("energyRules").textContent+=" Điểm tổng = điểm ròng + "+d.fillValue+" × số kiện đã fill.";
  $("energyRules").previousElementSibling.previousElementSibling.textContent=d.mixed?
    "Sáu kiện nhập chờ tại cửa. Xe trống mang một kiện tới đúng mặt kệ và nâng đủ thời gian trước khi ghi tồn. Các ô này tách khỏi danh sách lấy hàng. 5E + Fill dùng bộ chọn cũ với cùng sáu việc mới.":
    "Ca chỉ lấy hàng dùng đúng danh sách và luật của 5E. Mỗi xe được giữ chỗ một đích và mang tối đa ba món.";
  $("learning").textContent="Ba mạng Double-DQN học cùng "+d.episodes+" ca. Chọn mốc "+d.selected+
    " theo số xe chạm 0 rồi đến điểm tổng. Cứ "+d.interval+" tick, mạng điều phối chọn giới hạn xe nhận việc. Mạng phân công chấm Q cho từng đích, sau đó ghép việc theo giá trị, thời gian và rủi ro. D* Lite tìm đường.";
  $("training").textContent="Mạng sạc so sánh tiếp tục và quay về khi nhận việc hoặc sau mỗi "+d.review+
    " tick trên đường nếu mana thấp hơn thời gian còn lại và pin chưa đầy. Hai bản 5F dùng cùng trọng số. Bản dự phòng yêu cầu sạc khi mana ≤ số bước tĩnh về cửa + "+d.buffer+
    " và giải phóng cửa khi xe về bị chặn. Đường 50 mana chỉ để tham khảo. 5E dùng ngưỡng điều phối "+d.thresholds.join(" / ")+" ô và mạng sạc gốc.";
  if(stage5h)return setupDelivery(info);
  if(stage5g)setupBudget(info);
  headers("table",["Thuật toán","Điểm tổng","Δ tổng","Xe chạm 0","Pin thấp nhất","Điểm ròng","Giá trị giao","Kiện fill","Xe cháy","Mana dùng","Lượt sạc","Lệnh dự phòng","Ca không xuất xe"]);
  headers("repeatRows",["Đội ba xe","Điểm 0–9","Điểm 62000–62009","Điểm gộp","Giá trị giao","Kiện fill","Xe chạm 0","Xe cháy","Ca không xuất xe"]);
}

function jobLabel(slot){
  return scenario.incoming.some(e=>key(e[0])===key(slot))?"Fill ":"Lấy ";
}
function jointStart(){
  const s=maps.find(m=>m.width===+$("size").value).cases.find(c=>c.seed===+$("seed").value&&c.fire===$("fire").value);
  const r=s.runs[$("count").value][$("policy").value];
  if(stage5x&&r.admissions?.length)return (r.admissions.find(e=>e[3].length)||r.admissions[0])[0];
  if(stage5w&&r.extensions?.length)return r.extensions[0][0];
  if(stage5v&&r.deadlines?.length)return criticalPassage(r.deadlines)[0];
  if(stage5p&&r.avoidance?.length){
    const move=r.avoidance.find(([t,i,,,p])=>key(p)!==key(r.robots[i].frames[t][0]));
    return (move||r.avoidance[0])[0];
  }
  return Math.min(...r.robots.flatMap(b=>b.events.filter(e=>e[1]==="fill").map(e=>e[0])),84);
}
function loadJoint(){
  if(stage5l){
    const forecasts=run.forecasts||[];
    $("toForecast").disabled=!forecasts.length;
    $("toForecast").onclick=()=>jump(forecasts.map(e=>e[0]));
    const times=run.robots.map(r=>r.energy.indexOf(run.metrics.minimum)).filter(t=>t>=0);
    $("toMinimum").textContent="Pin thấp nhất · "+run.metrics.minimum+"/200";
    $("toMinimum").onclick=()=>seek(Math.min(...times));
  }
  if(stage5k){
    const log=run.corridors||[];
    for(const [t,i,mode,score] of log)events.push({t,i,kind:"corridor",text:"Kiểm tra hai lối "+(mode==="go"?"tới kệ":"về cửa")+" · Biên "+score+" tick"});
    $("toCorridor").disabled=!log.length;
    $("toCorridor").onclick=()=>jump(log.map(e=>e[0]));
  }
  for(const [t,i] of run.fireRecalls||[])events.push({t,i,kind:"fireBack",text:"Thu xe sớm · nguy cơ lửa cắt đường về"});
  if(stage5g){
    const times=(run.fireRecalls||[]).map(e=>e[0]);
    $("toFire").disabled=!times.length;
    $("toFire").onclick=()=>jump(times);
  }
  for(const [t,i,m,d] of run.guards)events.push({t,i,kind:"guard",text:"Dự phòng · "+m+" mana, còn "+d+" bước về cửa"});
  for(const [t,i] of run.clearance)events.push({t,i,kind:"clear",text:"Rời lối vào để xe khác về cửa"});
  run.robots.forEach((r,i)=>{
    for(const [t,slot] of r.inbound)if(slot)events.push({t,i,kind:"load",text:"Nhận kiện fill → ("+slot.join(", ")+")"});
    const t=r.energy.indexOf(0);
    if(t>=0)events.push({t,i,kind:"zero",text:"Pin chạm 0 mana"});
  });
  const fills=run.robots.flatMap(r=>r.events.filter(e=>e[1]==="fill").map(e=>e[0])).sort((a,b)=>a-b);
  for(const [id,steps] of [["toGuard",run.guards.map(e=>e[0])],["toClear",run.clearance.map(e=>e[0])],["toFill",fills]]){
    $(id).disabled=!steps.length;$(id).onclick=()=>jump(steps);
  }
}

function showReserve(t){
  if(stage5l){
    const f=run.forecasts?.filter(e=>e[0]<=t).at(-1);
    $("forecast").textContent=f?
      "Tick "+f[0]+" · "+bot(f[1])+" có "+f[2]+" mana. "+(stage5n?"Ước tính theo thời gian, chưa cộng phí xoay, chuyến tốn ":"Chuyến dự kiến tốn ")+f[3]+
      " mana, cần thêm "+run.reserve+" mana dự phòng. "+(f[4]?"Chờ và sạc đầy ước tính "+f[4]+" tick. ":"Đủ pin cho chuyến dự kiến. ")+
      (f[5]<0?"Vượt thời hạn "+(-f[5])+" tick.":"Dư "+f[5]+" tick trước khi hết ca."):
      run.forecasts?"Chưa có lần đánh giá sạc tại cửa trong ca này.":"Chọn 5L để xem dự báo pin cho cả chuyến.";
  }
  const buffer=run.reserve??chargeData.buffer;
  const guards=run.guards.filter(e=>e[0]<=t), last=guards.at(-1);
  $("reserveNote").textContent=(stage5h||run.metrics.policy===learned||(stage5g&&run.metrics.policy===policies[1]))?
    "Dự phòng · "+guards.length+" lần bắt buộc về sạc · "+run.clearance.filter(e=>e[0]<=t).length+" lần giải phóng cửa. "+
    (stage5n&&last&&last[2]>last[3]+buffer?"Tick "+last[0]+" · "+bot(last[1])+" không đủ pin tiếp tục sau khi nhường. Xe về sạc.":last?"Lần gần nhất ở tick "+last[0]+", "+bot(last[1])+" còn "+last[2]+" mana ≤ "+last[3]+" bước + "+buffer+" dự trữ.":"Ngưỡng về sạc bằng số bước tĩnh về cửa cộng "+buffer+" mana."):
    "Đang xem "+run.metrics.policy+" · Không dùng lớp dự phòng của 5F.";
}

const jointSum=(rows,k)=>rows.reduce((s,r)=>s+Number(r[k]),0);
const jointMean=(rows,k)=>jointSum(rows,k)/rows.length;
const signedJoint=n=>(n>0?"+":"")+format(n);
function jointComparison(){
  const scope=$("scope").value,n=$("count").value,base=$("base").value,selected=$("policy").value;
  const cases=(scope==="case"?[scenario]:scope==="group"?map.cases:maps.flatMap(m=>m.cases))
    .filter(c=>scope==="all"||c.fire===scenario.fire);
  const metrics=(p,k=n)=>cases.map(c=>c.runs[k][p].metrics);
  const score=(p,k)=>jointMean(metrics(p,k),"total");
  $("pair").replaceChildren();
  for(const k of [1,3,0]){
    const div=document.createElement("div"),b=document.createElement("strong"),note=document.createElement("small");
    b.textContent=k?k+" xe · "+format(score(selected,k))+" điểm":"Thêm 2 xe · "+signedJoint(score(selected,3)-score(selected,1))+" điểm";
    note.textContent=k?format(jointMean(metrics(selected,k),"delivered"))+" giá trị giao · "+format(jointMean(metrics(selected,k),"fills"))+" kiện fill":selected;
    div.append(b,note);$("pair").append(div);
  }
  const diff=cases.map(c=>c.runs[n][selected].metrics.total-c.runs[n][base].metrics.total);
  $("difference").textContent=selected+" so với "+base+" · "+signedJoint(score(selected)-score(base))+" điểm/ca · "+
    diff.filter(d=>d>0).length+" thắng, "+diff.filter(d=>d===0).length+" hòa, "+diff.filter(d=>d<0).length+" thua.";
  $("impact").textContent="Bật dự phòng cho cùng mạng 5F làm số xe chạm 0 thay đổi từ "+jointSum(metrics(policies[1]),"zero")+" đến "+
    jointSum(metrics(learned),"zero")+" · "+signedJoint(score(learned)-score(policies[1]))+" điểm/ca.";
  if(stage5g)budgetComparison(cases,n,metrics,score);
  $("table").replaceChildren();
  for(const p of policies){
    const rows=metrics(p),tr=$("table").insertRow(),b=document.createElement("button");
    if(selected===p)tr.className="chosen";
    b.textContent=p;tr.insertCell().append(b);
    tr.insertCell().textContent=format(score(p));
    const delta=tr.insertCell(),v=score(p)-score(base);
    delta.textContent=p===base?"Mốc":signedJoint(v);delta.className=v<0?"minus":v>0?"plus":"";
    for(const value of [jointSum(rows,"zero"),Math.min(...rows.map(r=>r.minimum)),
        ...["net","delivered","fills","burned","mana_used","sessions","overrides"].map(k=>jointMean(rows,k)),jointSum(rows,"idle")])
      tr.insertCell().textContent=format(value);
    tr.onclick=()=>{$("policy").value=p;load(tick());document.querySelector(".grid").scrollIntoView();};
  }
  $("summary").textContent=n+" xe · "+cases.length+" ca mỗi phương án. Xe chạm 0 và ca không xuất xe là tổng số, pin thấp nhất tính trên toàn bộ nhóm. Các cột khác là trung bình mỗi ca. Điểm tổng = giá trị giao + "+chargeData.fillValue+" × kiện fill − 100 × xe cháy − 0,1 × mana dùng.";
}
function jointRepeat(){
  const zone=$("sample").value,cases=maps.flatMap(m=>m.cases).filter(c=>zone==="all"||c.fire===zone);
  $("repeatRows").replaceChildren();
  for(const p of policies){
    const rows=cases.map(c=>c.runs[3][p].metrics),tr=$("repeatRows").insertRow();
    if(p===learned)tr.className="chosen";
    tr.insertCell().textContent=p;
    for(const v of [jointMean(rows.filter(r=>r.seed<config.repeat),"total"),jointMean(rows.filter(r=>r.seed>=config.repeat),"total"),
        ...["total","delivered","fills"].map(k=>jointMean(rows,k)),...["zero","burned","idle"].map(k=>jointSum(rows,k))])
      tr.insertCell().textContent=format(v);
  }
  $("repeatNote").textContent=cases.length+" ca ba xe mỗi phương án. Ba cột cuối là tổng số. Điểm, giá trị giao và fill tính trung bình mỗi ca. Kết quả chỉ mô tả các kịch bản đã chạy.";
}
