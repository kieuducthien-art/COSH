"use strict";
const byId=id=>document.getElementById(id);
const fmt=(x,digits=2)=>x.toLocaleString("vi-VN",{maximumFractionDigits:digits});
function add(parent,tag,cls,text){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(text!==undefined)el.textContent=text;
  parent.append(el);
  return el;
}

// Each bar starts at zero. Use a common maximum only within one unit and cohort.
function bars(parent,title,entries,{lower=false,scale,digits=2,unit=""}={}){
  const fig=add(byId(parent),"figure","card");
  add(fig,"figcaption","",title);
  const values=entries.map(([,n])=>n);
  const max=scale||Math.max(...values);
  const best=(lower?Math.min:Math.max)(...values);
  for(const [label,n] of entries){
    const row=add(fig,"div",n===best?"barRow best":"barRow");
    add(row,"span","",label);
    const track=add(row,"span","track");
    add(track,"i").style.width=(max?100*n/max:0)+"%";
    add(row,"b","",fmt(n,digits)+unit);
  }
  add(fig,"small","",lower?"Thanh xanh lá đánh dấu mức thấp nhất.":"Thanh xanh lá đánh dấu mức cao nhất.");
}

const fleetNames={
  "5b":"Ba xe","5c":"Ghép việc","5d":"Giới hạn xe","5e":"Sạc","5f":"Phối hợp","5g":"Dự phòng",
  "5h":"Giao an toàn","5i":"Gom hàng","5j":"Cân bằng Fill","5k":"Hai lối về","5l":"Pin cả giỏ",
  "5m":"Tách ba xe","5n":"Phí xoay","5o":"Lửa gần cửa","5p":"Né người","5q":"Ghé thêm kệ",
  "5r":"Đổi mặt kệ","5s":"Ghép đơn","5t":"Chọn lối về","5u":"Phí xoay cục bộ","5v":"Dự báo lối về","5w":"Kiểm tra trước khi thu xe","5x":"Nhận và ghép đơn","5y":"Xác suất hoàn tất","5z":"Hoàn thành chuỗi","5aa":"Chuyển giao","5ab":"Lợi ích ròng","5ac":"Lửa dây chuyền"
};
const lowerIsBetter=new Set(["mana_used","burned","zero","close"]);
const insights={
  total:"5C có mức tăng lớn nhất khi chỉ lấy. 5G dẫn đầu về mức tăng khi có Fill.",
  delivered:"5B tăng mạnh khi chuyển từ một lên ba xe. Trong nhóm ba xe, 5E giao thêm 21,68 điểm/ca khi chỉ lấy, nhưng cũng tiêu hao thêm 51,56 mana/ca.",
  mana_used:"5G tiết kiệm nhiều nhất khi chỉ lấy, còn 5N tiết kiệm nhiều nhất khi có Fill. 5Q dùng ít pin hơn 5P khi chỉ lấy nhưng tốn thêm khi có Fill.",
  fills:"5G đặt thêm 15 kiện trên 40 ca, tương đương 0,375 kiện/ca. 5L đặt thêm 16 kiện trên 120 ca, chỉ tương đương 0,133 kiện/ca.",
  burned:"5C giảm 16 xe cháy trên 40 ca so với DQN 4C của 5B. 5R giảm một xe cháy trong 200 ca có Fill so với 5Q. Đây là số xe, một ca có thể mất nhiều xe.",
  zero:"5E giảm từ 89 xuống 2 xe cạn pin trong 80 ca nhờ sạc. 5F thêm dự phòng, đưa số xe chạm 0 về 0 ở cả hai chế độ.",
  close:"5P giảm 189 lượt sát người trên 400 ca so với 5O. Đội cũng giao ít hàng hơn ở cả hai chế độ. Thời gian hoạt động ngắn hơn có thể làm giảm số lần gặp người."
};
function comparison(data,key){
  if(!data)return null;
  const values=data.values;
  const pair=values[key]||(key==="total"?values.net:key==="zero"?values.depleted:null);
  if(!pair)return null;
  const factor=["burned","zero"].includes(key)?100/data.count:
    ["fills","close"].includes(key)?1/data.count:1;
  const [before,after]=pair.map(x=>x*factor);
  return {before,after,delta:Number((after-before).toFixed(8)),count:data.count};
}
function fleetChart(){
  const metric=byId("metric").value;
  const rows=Object.entries(fleetNames).map(([id,label])=>{
    const data=comparisons[id],pick=data.pick||data;
    return {id,label,ref:pick.labels[0],cols:[comparison(pick,metric),comparison(data.mixed,metric)]};
  });
  const changes=rows.flatMap(r=>r.cols).filter(Boolean);
  const max=Math.max(...changes.map(v=>Math.abs(v.delta)))||1;
  const low=lowerIsBetter.has(metric);
  const box=byId("changes");
  box.replaceChildren();
  for(const {id,label,ref,cols} of rows){
    const row=add(box,"div","delta");
    const a=add(row,"a","",id.toUpperCase()+" · "+label);
    a.href="tree.html#"+id;
    add(a,"small","","so với "+ref+(id==="5f"?" cùng chế độ":""));
    for(const v of cols){
      if(!v){add(row,"span","na","—");continue;}
      const {delta,before,after,count}=v;
      const status=!delta?"same":(delta<0)===low?"gain":"loss";
      const cell=add(row,"div","cell "+status);
      const track=add(cell,"div","axis");
      const mark=add(track,"i",delta<0?"left":"right");
      mark.style.width=50*Math.abs(delta)/max+"%";
      add(cell,"b","",(delta>0?"+":"")+fmt(delta,3));
      const detail=fmt(before,3)+" → "+fmt(after,3)+" · "+count+" cặp";
      add(cell,"small","",detail);
    }
  }
  byId("reading").textContent=insights[metric];
}
byId("metric").onchange=fleetChart;
fleetChart();

function matchedChart(mode,stage="5s"){
  const latest=stage==="5t",suffix=stage==="5ac"?"AC":stage==="5ab"?"AB":stage==="5aa"?"AA":stage==="5z"?"Z":stage==="5y"?"Y":stage==="5x"?"X":stage==="5w"?"W":stage==="5v"?"V":stage==="5u"?"U":latest?"T":"",target="matched"+suffix;
  const entries=Object.entries(comparisons[target][mode]);
  const series=fn=>entries.map(([key,r])=>[key,fn(r)]);
  const mixed=mode==="mixed";
  byId(target).replaceChildren();
  bars(target,"Điểm tổng mỗi ca",series(r=>r.total),{digits:3});
  bars(target,"Mana dùng mỗi ca",series(r=>r.mana_used),{lower:true});
  bars(target,"Giá trị giao mỗi ca",series(r=>r.delivered));
  bars(target,"Mana trên 100 điểm hàng",series(r=>100*r.mana_used/(r.delivered+20*(r.fills||0)/comparisons[stage][mode].count)),{lower:true});
  bars(target,"Tỷ lệ về tay không",series(r=>100*r.empty_returns/r.returns),{lower:true,unit:"%"});
  if(mixed)bars(target,"Tổng kiện Fill",series(r=>r.fills));
  else bars(target,"Tổng lượt sát người",series(r=>r.close),{lower:true});
  if(stage==="5ac"){
    const {"5O":o,"5S":s,"5AB":w,"5AC":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionAC").textContent="So với 5O, giá trị giao của 5AC thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5AB, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5AC có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5ab"){
    const {"5O":o,"5S":s,"5AA":w,"5AB":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    const bands=byId("bandsAB");
    bands.replaceChildren();
    comparisons[stage][mode].bands.forEach((r,i)=>{
      const box=add(bands,"div");
      add(box,"h3","",["Đến 12 ô","13–18 ô","Trên 18 ô"][i]+" · "+r.count+" ca");
      add(box,"p","",delta(r.delivered)+" điểm giao"+(mixed?" · "+delta(r.fills)+" kiện fill":""));
      add(box,"p","",delta(r.mana_used)+" mana · "+delta(r.empty_returns)+" chuyến tay không");
    });
    byId("conclusionAB").textContent="So với 5O, giá trị giao của 5AB thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5AA, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5AB có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5aa"){
    const {"5O":o,"5S":s,"5Z":w,"5AA":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionAA").textContent="So với 5O, giá trị giao của 5AA thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5Z, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5AA có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5z"){
    const {"5O":o,"5S":s,"5Y":w,"5Z":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionZ").textContent="So với 5O, giá trị giao của 5Z thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5Y, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5Z có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5y"){
    const {"5O":o,"5S":s,"5X":w,"5Y":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionY").textContent="So với 5O, giá trị giao của 5Y thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5X, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5Y có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5x"){
    const {"5O":o,"5S":s,"5W":w,"5X":x}=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionX").textContent="So với 5O, giá trị giao của 5X thay đổi "+delta(x.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện fill thay đổi "+delta(x.fills-s.fills)+". ":"")+
      "So với 5W, giá trị giao thay đổi "+delta(x.delivered-w.delivered)+" điểm/ca, số chuyến tay không "+delta(x.empty_returns-w.empty_returns)+
      ", tiêu hao "+delta(x.mana_used-w.mana_used)+" mana/ca. 5X có "+x.burned+" xe cháy và "+x.zero+" xe chạm 0 mana.";
  }
  else if(stage==="5w"){
    const { "5O":o,"5S":s,"5V":v,"5W":w }=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionW").textContent="Giá trị giao của 5W so với 5O thay đổi "+delta(w.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"Số kiện Fill so với 5S thay đổi "+delta(w.fills-s.fills)+". ":"")+
      "So với 5V, giá trị giao thay đổi "+delta(w.delivered-v.delivered)+" điểm/ca, số chuyến tay không "+delta(w.empty_returns-v.empty_returns)+
      ", tiêu hao "+delta(w.mana_used-v.mana_used)+" mana/ca. 5W có "+w.burned+" xe cháy và "+w.zero+" xe chạm 0.";
  }
  else if(stage==="5v"){
    const { "5O":o,"5S":s,"5U":u,"5V":v }=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionV").textContent="Giá trị giao của 5V so với 5O là "+delta(v.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"Số kiện Fill so với 5S là "+delta(v.fills-s.fills)+". ":"")+
      "So với 5U, giá trị giao thay đổi "+delta(v.delivered-u.delivered)+" điểm/ca, số chuyến tay không "+delta(v.empty_returns-u.empty_returns)+
      ", tiêu hao "+delta(v.mana_used-u.mana_used)+" mana/ca. 5V có "+v.burned+" xe cháy và "+v.zero+" xe chạm 0.";
  }
  else if(stage==="5u"){
    const { "5O":o,"5S":s,"5T":t,"5U":u }=comparisons[target][mode];
    const delta=n=>(n>0?"+":"")+fmt(n,3);
    byId("conclusionU").textContent="So với 5O, giá trị giao của 5U thay đổi "+delta(u.delivered-o.delivered)+" điểm/ca. "+
      (mixed?"So với 5S, số kiện Fill thay đổi "+delta(u.fills-s.fills)+". ":"")+
      "Từ 5T sang 5U, số chuyến tay không đổi từ "+t.empty_returns+" sang "+u.empty_returns+" và mức dùng pin từ "+fmt(t.mana_used)+" xuống "+fmt(u.mana_used)+" mana/ca.";
  }
  else if(latest)byId("conclusionT").textContent=mixed?
    "Khi có Fill, 5T tiết kiệm 2,76 mana mỗi ca so với 5S. Giá trị giao giảm 4,05 điểm mỗi ca, số kiện Fill giảm từ 265 xuống 264 và số chuyến tay không tăng từ 60 lên 64.":
    "Khi chỉ lấy, 5T tiết kiệm 3,255 mana mỗi ca so với 5S và giảm từ 28 xuống 24 chuyến tay không. Giá trị giao còn 54,74 điểm mỗi ca, thấp hơn 5S 2,36 điểm và thấp hơn 5O 10,15 điểm.";
  else byId("conclusion").textContent=mixed?
    "Khi có Fill, 5S đặt thêm 3 kiện so với 5R, nhưng giao ít hơn 1,40 điểm mỗi ca. Sau khi cộng điểm Fill và trừ chi phí pin, 5S vẫn thấp hơn 5R 0,302 điểm/ca. 5P dùng ít mana nhất trên 100 điểm hàng, gồm cả 20 điểm mỗi kiện Fill.":
    "Khi chỉ lấy, 5S tiết kiệm 9,47 mana/ca so với 5R, tương đương 0,947 điểm. Khoản tiết kiệm này chưa bù được 3,14 điểm giao bị mất. Điểm tổng giảm 2,193 điểm/ca, dù 5S dùng ít mana nhất trên 100 điểm hàng.";
  for(const button of byId("mode"+suffix).children)button.setAttribute("aria-pressed",button.dataset.mode===mode);
}
for(const button of byId("mode").children)button.onclick=()=>matchedChart(button.dataset.mode);
matchedChart("pick");
for(const button of byId("modeT").children)button.onclick=()=>matchedChart(button.dataset.mode,"5t");
matchedChart("pick","5t");
for(const button of byId("modeU").children)button.onclick=()=>matchedChart(button.dataset.mode,"5u");
matchedChart("pick","5u");
for(const button of byId("modeV").children)button.onclick=()=>matchedChart(button.dataset.mode,"5v");
matchedChart("pick","5v");
for(const button of byId("modeW").children)button.onclick=()=>matchedChart(button.dataset.mode,"5w");
matchedChart("pick","5w");
for(const button of byId("modeX").children)button.onclick=()=>matchedChart(button.dataset.mode,"5x");
matchedChart("pick","5x");
for(const button of byId("modeAB").children)button.onclick=()=>matchedChart(button.dataset.mode,"5ab");
matchedChart("pick","5ab");
for(const button of byId("modeAA").children)button.onclick=()=>matchedChart(button.dataset.mode,"5aa");
matchedChart("pick","5aa");
for(const button of byId("modeZ").children)button.onclick=()=>matchedChart(button.dataset.mode,"5z");
matchedChart("pick","5z");
for(const button of byId("modeY").children)button.onclick=()=>matchedChart(button.dataset.mode,"5y");
matchedChart("pick","5y");

const tripRows=[["A*","dstar",0],["D* Lite","dstar"],["Utility","utility"],["Double-DQN","q"],
  ["4B · DQN + D*","4b"],["DQN 4C","4c"],["4C + Guard","guard"]];
const tripSeries=field=>tripRows.map(([label,key,i=1])=>[label,comparisons[key].values[field][i]]);
bars("trips","Điểm ròng mỗi ca",tripSeries("net"));
bars("trips","Tỷ lệ giao thành công",tripSeries("success"),{scale:100,unit:"%"});
bars("trips","Xe cháy trong 100 ca",tripSeries("burned"),{lower:true});
bars("trips","Đỉnh mở mỗi ca",tripSeries("expanded"),{lower:true});

const names=["DFS","DFS có hướng","BFS","BFS hai chiều","A*","Weighted A*","IDA*"];
const searchSeries=i=>Object.values(comparisons.static).map((v,j)=>[names[j],v[i]]);
bars("static","Độ dài đường đi · bước",searchSeries(0),{lower:true});
bars("static","Số đỉnh mở",searchSeries(1),{lower:true});
const variants=["A* gốc","Cắt nhánh","Phá hòa","Tra + phá hòa"];
for(const [key,title] of [["Trap","Chữ U"],["Corridor","Hành lang"],["Open","Sàn mở"]]){
  bars("astar",title+" · đỉnh mở",Object.values(comparisons.benchmarks).map((v,i)=>[variants[i],v[key][1]]),{lower:true,scale:126});
}

for(const button of byId("modeAC").children)button.onclick=()=>matchedChart(button.dataset.mode,"5ac");
matchedChart("pick","5ac");

function followUpChart(mode, id, data, label) {
  for(const button of byId(id==="cadence"?"modeCadence":id+"Mode").children) button.setAttribute("aria-pressed",String(button.dataset.mode===mode));
  const sample=data[mode], rows=sample.rows, current=rows[label];
  byId(id+"Bars").replaceChildren();
  for(const [key,title,lower] of [
    ["delivered","Giá trị giao",false],["fills","Số kiện fill",false],
    ["empty_returns","Chuyến tay không",true],["mana_used","Mana tiêu hao",true],
    ["total","Điểm tổng",false],["burned","Xe cháy",true]
  ]) {
    if(key==="fills" && mode==="pick") continue;
    bars(id+"Bars",title,Object.entries(rows).map(([name,r])=>[name,r[key]]),{lower});
  }
  const delta=(key,reference)=>{
    const diff=current[key]-rows[reference][key];
    return (diff>0?"+":"")+fmt(diff);
  };
  byId(id+"Verdict").textContent=`Tổng trên ${fmt(sample.n)} ca mỗi bản · ${label} so với 5O có chênh lệch ${delta("delivered","5O")} điểm giao. `+
    (mode==="pick"?"":`So với 5S, chênh lệch ${delta("fills","5S")} kiện fill. `)+
    `So với 5AB, chênh lệch ${delta("empty_returns","5AB")} chuyến rỗng và ${delta("mana_used","5AB")} mana.`;
  byId(id+"Relay").textContent=`Xe nhận giao thành công ${sample.fulfilled}/${sample.transfers} lượt chuyển việc. Giá trị ${fmt(sample.recovered)} điểm đã nằm trong tổng giao của ${label}.`;
  if(sample.frozen){
    const rate=r=>r.delivered+20*r.fills?fmt(100*r.mana_used/(r.delivered+20*r.fills),2)+" mana":"chưa có hàng";
    byId("groupCost").textContent="5AC.4 dùng "+rate(current)+", 5AB dùng "+rate(rows["5AB"])+
      " cho mỗi 100 điểm hàng. Điểm hàng gồm giá trị giao và 20 điểm mỗi kiện fill. Tổng mana vẫn tính cả chuyến rỗng.";
    const change=key=>{
      const d=current[key]-sample.frozen[key];
      return (d>0?"+":"")+fmt(d);
    };
    byId("groupEffect").textContent="Giữ nguyên quy tắc phân công và đường về, so với ba mạng trước huấn luyện, 5AC.4 thay đổi "+
      change("delivered")+" điểm giao, "+change("fills")+" kiện fill, "+change("empty_returns")+" chuyến tay không và "+change("mana_used")+" mana.";
  }
  byId(id+"Safety").textContent=`${label} ghi nhận ${current.burned} xe cháy, ${current.zero} xe cạn pin, ${sample.conflicts} xung đột và ${fmt(current.reroutes)} lần đổi hướng tránh người. Pin thấp nhất còn ${fmt(sample.minimum)}/200 mana.`;
}
for(const [id, data, label] of [["cadence",cadenceData,"5AC.2"],["packing",packingData,"5AC.3"]]) {
  const render=mode=>followUpChart(mode,id,data,label);
  for(const button of byId(id==="cadence"?"modeCadence":id+"Mode").children) button.onclick=()=>render(button.dataset.mode);
  render("both");
}

const groupRange=byId("groupRange");
for(const d of Object.keys(groupData.distances)) groupRange.add(new Option(d+" ô",d));
let groupMode="both";
const caseOrder=byId("caseOrder");
let casePage=0;
function drawCases(){
  const rows=groupData.cases.filter(r=>
    (!groupRange.value||Number(groupRange.value)===r.distance)&&
    (groupMode==="both"||groupMode===r.mode));
  const metric=r=>caseOrder.value==="high"?-r.delivery:
    ["energy","moves"].includes(caseOrder.value)?-r[caseOrder.value]:r[caseOrder.value];
  rows.sort((a,b)=>metric(a)-metric(b)||a.seed-b.seed);
  const start=casePage*8,end=Math.min(start+8,rows.length);
  const body=byId("groupCases").tBodies[0];
  body.replaceChildren();
  for(const row of rows.slice(start,end)){
    const tr=add(body,"tr"),link=add(add(tr,"td"),"a","",row.seed);
    link.href="cadence.html?version=4&mode="+row.mode+"&seed="+row.seed+"&tick=0";
    add(tr,"td","",row.mode==="mixed"?"Lấy + fill":"Chỉ lấy");
    add(tr,"td","",row.distance+" ô");
    for(const key of ["delivery","fill","empty","energy"]){
      if(key==="fill" && row.mode==="pick"){add(tr,"td","","—");continue;}
      const v=row[key],benefit=["empty","energy"].includes(key)?-v:v;
      add(tr,"td",benefit>0?"gain":benefit<0?"loss":"",(v>0?"+":"")+fmt(v));
    }
    add(tr,"td","",row.moves?row.fulfilled+" / "+row.moves:"—");
  }
  byId("caseCount").textContent=(start+1)+"–"+end+" / "+rows.length+" lượt";
  byId("prevGroup").disabled=start===0;
  byId("nextGroup").disabled=end>=rows.length;
}
byId("prevGroup").onclick=()=>{casePage--;drawCases();};
byId("nextGroup").onclick=()=>{casePage++;drawCases();};
caseOrder.onchange=()=>{casePage=0;drawCases();};
function renderGroup(){
  casePage=0;
  if(groupMode==="pick"&&caseOrder.value==="fill")caseOrder.value="delivery";
  caseOrder.querySelector('[value="fill"]').disabled=groupMode==="pick";
  drawCases();
  const current=groupRange.value?groupData.distances[groupRange.value]:groupData;
  followUpChart(groupMode,"group",current,"5AC.4");
}
for(const button of byId("groupMode").children)button.onclick=()=>{
  groupMode=button.dataset.mode;
  renderGroup();
};
groupRange.onchange=renderGroup;
renderGroup();

// The development cohort is included in "all". Never pool its totals twice.
function startFilteredComparison(id, data, label, prior){
  const split=byId(id+"Split"), gap=byId(id+"Gap");
  for(let d=13; d<=18; d++) gap.add(new Option(d+" ô",String(d)));
  let mode="both";
  const render=()=>{
    const cohort=data[split.value][gap.value];
    followUpChart(mode,id,cohort,label);
    const {rows}=cohort[mode];
    const change=key=>{
      const value=rows[label][key]-rows[prior][key];
      return (value>0?"+":"")+fmt(value);
    };
    if(id==="lane"){
      const before=cohort[mode].before;
      byId("laneStudy").hidden=!before;
      if(before){
        const diff=key=>{
          const v=rows[label][key]-before[key];
          return (v>0?"+":"")+fmt(v);
        };
        byId("laneLearning").textContent="So với cùng bộ điều phối trước khi cập nhật trọng số, 5AC.8 thay đổi "+
          diff("delivered")+" điểm giao, "+diff("fills")+" kiện fill, "+diff("empty_returns")+" chuyến rỗng, "+
          diff("mana_used")+" mana và "+diff("burned")+" xe cháy. Các ca giữ chính sách 5AC.7 được tính ở cả hai phía.";
      }
    }
    if(id==="boundary"){
      const group=byId("boundaryGroup");
      group.textContent=fmt(cohort.edge)+" trong "+fmt(cohort.warehouses)+" kho xét thêm đường biên";
      const before=cohort[mode].blind;
      byId("boundaryStudy").textContent=before
        ? "Cùng các kho này trước khi sửa, đội ghi nhận "+fmt(before.burned)+" xe cháy, "+fmt(before.delivered)+" điểm giao, "+fmt(before.fills)+" kiện fill và "+fmt(before.mana_used)+" mana. Cả nhóm được dùng để điều chỉnh."
        : split.value==="combined" ? "Cộng ba nhóm 1.960, 400 và 200 kho sau sửa. Mỗi kho chạy hai chế độ. Để phát lại, chọn Sau sửa · 200 kho."
        : split.value==="fresh" ? "Lượt đầu trên các kho 830000–830199. Sau khi phát hiện lỗi, nhóm này trở thành tập kiểm tra lại. Chọn Sau sửa để xem bản phát lại." :
          "Đây là các kho đã biết, gồm cả đợt 810000–810199 phát hiện lỗi ở lối về. Tách riêng 400 kho chỉ dùng để kiểm tra sự cố.";
    }
    if(id==="escape"){
      const sample=cohort[mode];
      byId("escapeStudy").textContent=split.value==="pilot"
        ? "Lượt chạy trước sửa giúp xác định nguyên nhân xe mắc kẹt. Tập này không cộng vào kết quả sau sửa."
        : "Đội dùng lại chính sách 5AC.9 trong "+fmt(sample.fallback)+" trên "+fmt(sample.n)+" lượt theo vị trí ban đầu của lửa, kệ và số đơn gần cửa. "+(split.value==="fresh"?"Đây là lần đầu trên 200 kho mới. Hai xe cháy ở kho 840116 và 840150.":split.value==="retest"?"Đã chạy lại 200 kho sau khi sửa điều kiện gần lửa. Kết quả này không còn độc lập.":"Có thêm 400 kho kiểm tra an toàn riêng. Chọn Lần đầu để xem 200 kho mới.");
    }
    if(id==="slack"){
      byId("slackStudy").textContent=split.value==="fresh"
        ? "Đây là lần chạy đầu trên các kho 870000–870199. Một xe cháy khi chỉ lấy ở kho 870115, lửa cách cửa 14 ô."
        : split.value==="retest" ? "Đã kiểm tra lại cùng 200 kho sau khi điều chỉnh cách xuất xe gần kệ dễ cháy. Kết quả này không còn độc lập."
        : "Các kho đã dùng để chỉnh thuật toán được tính một lần mỗi chế độ. Tách riêng 400 kho chỉ dùng để kiểm tra an toàn. Chọn nhóm 200 kho mới để xem kết quả độc lập.";
    }
    if(id==="clearance"){
      byId("clearanceStudy").textContent=split.value==="fresh"
        ? "Chạy lại kho 1103000–1103239. Mỗi khoảng cách có 40 kho và mỗi kho có hai chế độ. Đây là kiểm tra sau sửa trên dữ liệu đã biết."
        : split.value==="blind" ? "Kho 1103000–1103239. Bản thử và 5AC.21 đều mất xe ở 1103023 và 1103213. Sau đợt này, đội xét thêm thời gian đi xa về phía nam và nguy cơ kệ bùng sát nơi fill."
        : split.value==="pilot" ? "Kho 1073000–1073239. Cả 5AC.21 và bản thử 5AC.22 mất một xe ở kho 1073028. Lửa lan tới làn phía bắc ở nhịp 26. Nhóm này sau đó được đưa vào tập phát triển."
        : split.value==="review" ? "Kho 1083000–1083239. R1 lấy kiện 50 điểm ở nhịp 25 nhưng không qua được lối đông ở kho 1083063. Bổ sung hạn qua lối trước khi xuất xe đi lấy xa."
        : split.value==="delay" ? "Kho 1093000–1093239. Xe nhận đơn sau fill ở nhịp 7, chậm ở hai làn có người đi bộ và mất đường về tại kho 1093041."
        : "Nhóm phát triển gồm 3.840 kho của các đợt trước, kể cả ba nhóm dùng để sửa quy tắc fill, lấy xa và ghép đơn muộn. Các kết quả này đã được dùng để điều chỉnh chính sách và được tách khỏi 240 kho độc lập.";
    }
    if(id==="recovery"){
      byId("recoveryStudy").textContent={
        without:"Cùng 240 kho và cùng trọng số với bản độc lập. Chỉ tắt kiểm tra bổ sung ở lối đông. Tính trên cả hai chế độ và mọi khoảng cách, đội giao thêm 2.676 điểm và 49 kiện fill, giảm 15 chuyến rỗng nhưng dùng thêm 3.367 mana. Cấu hình này từng mất 8 xe ở đợt thử trước.",
        fresh:"Kho 1063000–1063239, mỗi khoảng cách có 40 kho và mỗi kho chạy hai chế độ. Chọn đối chứng trong trình phát để xem cùng một nhịp. Các đợt trước đã dùng để sửa luật, không cộng chung với đợt độc lập.",
        expanded:"Xe tính lại thời điểm muộn nhất có thể rời mỗi ô theo đường ngắn về cửa. Mở rộng tập đơn theo cách này dẫn đến 14 xe cháy trên 4.560 ca.",
        limited:"Thêm thời hạn qua lối phía bắc và phía đông cho đơn chưa được duyệt. Hai xe vẫn mất ở kho 894031 và 933094 sau khi nhận đơn đã qua bộ lọc cũ.",
        selected:"Giữ cách phân công 5AC.20 trong 252 ca chỉ lấy có đơn xa ở hàng 0–4 và ít thời gian nhường đường. Cả 8.436 chuyến trở về.",
        pilot:"Kho 1033003, xe lấy được kiện đầu ở nhịp 29 nhưng tiếp tục nhận thêm việc. Lửa cắt đường về khi xe qua làn người đi bộ.",
        guarded:"Dành thời gian đi vòng khi lửa cách mép đông tối đa 6 ô và có việc xa sát hai làn phía bắc. Đối chiếu trên 2.400 kho, gồm 120 kho của đợt phát hiện kẹt lối.",
        review:"Trong 240 kho thử tiếp theo, cả 5AC.20 và bản thử mất xe ở cùng ba ca. Kho 1043149, R2 nhận việc R1 vừa bỏ ở nhịp 4. Kho 1043143, xe mất đường về khi lấy thêm đơn.",
        closed:"Khóa đơn ngay trong nhịp yêu cầu xe quay về ở góc hẹp. Kiểm tra thời hạn đi qua làn bắc cả với đơn đã được bộ lọc cũ chấp nhận.",
        stress:"Lửa từ kệ gần cửa gây mất ba xe trong cùng một ca ở kho 1053045. Có 8 xe cháy trong 6 ca ở 4 kho, trong khi 5AC.20 mất 7 xe.",
        approach:"Ước lượng thời gian tới lối đông trước khi kệ bùng. Nếu lửa sát mép đông, dự phòng thêm ba nhịp cho đường về từ phía tây. Dùng lại kết quả các ca không chịu tác động."
      }[split.value];
    }
    if(id==="launch"){
      byId("launchStudy").textContent={
        fresh:"Mỗi khoảng cách có 20 kho, mỗi kho chạy hai chế độ. Đổi đối chứng trong trình phát để so sánh hai đội ở cùng nhịp. Các kho 1023000–1023119 chưa dùng để học hoặc hiệu chỉnh.",
        focus:"Đội dự phòng ba nhịp cho người đi bộ khi phải qua hành lang phía bắc để về từ kệ xa ở hàng 0–3. Nhóm này đã dùng để sửa các sự cố.",
        north:"Mở rộng kiểm tra cho mọi hàng phía bắc điểm cháy làm mất xe ở kho 923114 vì xe đổi đơn.",
        pilot:"Hai xe mất ở kho 1013067 và 1013101. Bản 5AC.19 gặp cùng hai sự cố. Nhóm này được chuyển sang nhóm phát triển sau khi phân tích.",
        selected:"Khi lửa cách mép bắc tối đa 7 ô và mép đông tối đa 8 ô, ca lấy kèm fill dùng cách phân công của 5AC.19. Đây là nhóm kho đã biết.",
        candidate:"Trước khi giới hạn xuất xe trong góc hẹp, đội mất hai xe ở kho 894013 và 933067. Cả hai đều là ca lấy kèm fill.",
        after:"Sau 512 tập, so với trước học trên cùng 480 ca, đội tăng 276 điểm giao, giảm 13 fill và tiết kiệm 194 mana. Bản này dùng cả ba mạng mới.",
        warm:"Cấu trúc 268 đầu vào với tám hàng trọng số mới khởi tạo bằng 0. Dùng cùng quy tắc tính điểm ghép đơn như nhóm sau học.",
        bundle:"Giữ nguyên 5AC.19 và chỉ xét lại quyết định chờ khi có đơn ghép. Trên toàn bộ 2.040 kho, tổng giao tăng 3.182 điểm, dùng thêm 5.811 mana và tăng 10 chuyến rỗng."
      }[split.value];
    }
    if(id==="peer"){
      byId("peerStudy").textContent={
        fresh:"Kho 993000–993119. Mỗi khoảng cách có 20 kho, mỗi kho chạy hai chế độ. Đổi đối chứng trong trình phát để so sánh 5AC.18 với 5O, 5S, 5AB hoặc 5AC.17 tại cùng một nhịp.",
        release:"Chỉ siết điều kiện nhận đơn khi lối phía đông có nguy cơ bị chặn, khi xe đang chở hàng đi sâu hoặc khi kệ đã bùng cháy. Đây là nhóm đã biết.",
        reserve:"Kiểm tra rộng ở cả 1.800 kho. Xe loại nhiều đơn phía nam và các chuyến mới đi xa sau khi một kệ đã bùng cháy.",
        known:"Mạng đã học, chưa thêm hai bước kiểm tra mới. Nhóm này gộp 240 kho phát triển và 1.560 kho hồi quy.",
        regression:"Trước khi sửa, xe cháy ở kho 903034 trong ca chỉ lấy và ở kho 973045 khi lấy kèm fill. Chọn liên kết bên dưới để xem từng nhịp.",
        solo:"Giữ cùng trọng số, tắt dự báo chi phí của xe khác. Vẫn cho phép chuyển việc theo quy tắc lợi ích ròng.",
        after:"So với tắt dự báo, đội giao thêm 13 điểm, tăng 3 fill và tiết kiệm 249 mana, nhưng có thêm 2 chuyến rỗng trên cả 480 ca.",
        warm:"Cùng bộ luật trước khi sửa, khởi tạo từ 252 đầu vào của 5AC.15. Tám đầu vào mới có trọng số ban đầu bằng 0."
      }[split.value];
    }
    if(id==="tour"){
      byId("tourStudy").textContent={
        fresh:"Kho 983000–983119. Có 10 kho mở rộng ghép đơn, 110 kho còn lại dùng 5AC.16 với kiểm tra bổ sung cho 10 ca chỉ lấy. Ở kho 983011, một xe 5O dừng vì còn 0,5 mana, dưới chi phí một nhịp. Khi phát lại, có thể đổi đối chứng giữa 5AB, 5O, 5S và 5AC.16.",
        raw:"Kho 973000–973119. Mạng mới chạy ở mọi kho, có ba lượt cháy. Hai trong số đó cũng xảy ra với 5AC.16. Nhóm này dùng để sửa luật trước khi đánh giá độc lập.",
        release:"Trong 1.680 kho có 90 kho dùng mạng mới. Đội quyết định khi báo động và giữ nguyên cách điều phối trong cả ca.",
        known:"Mạng mới chạy ở mọi kho. Nhóm này gồm 240 kho phát triển và 1.320 kho kiểm tra lại.",
        regression:"Có tám lượt xe cháy ở bảy kho. Các trường hợp này được giữ nguyên trong tổng điểm và phân tích ở trang 75.",
        before:"Mạng khởi tạo từ 5AC.15 với tám đầu vào bổ sung có trọng số bằng 0. Dùng cùng bộ luật ghép đơn như nhóm sau học.",
        after:"Sau 384 tập, giao tăng 32 điểm, tiết kiệm 242 mana, giảm 7 kiện fill và tăng một chuyến rỗng trên 240 kho. Giới hạn của cách chọn một chính sách cho cả ca được phân tích ở trang 76."
      }[split.value];
    }
    if(id==="east"){
      byId("eastStudy").textContent={
        fresh:"Kho 963000–963119. Mỗi khoảng cách có 20 kho mới, mỗi kho chạy hai chế độ. Chọn mã kho để so sánh từng nhịp với 5AB.",
        fourth:"Kho 953000–953119. Giới hạn thời gian với chuyến dài ngay từ khi xuất phát. Xe ở kho 953069 mất hàng khi kệ bùng cháy.",
        parallel:"Cùng 120 kho lần bốn. Chỉ giới hạn chuyến dài từ nhịp 8. Kho 953069 vẫn mất một xe. Bản cuối kiểm tra cả ô phục vụ cạnh vùng cháy.",
        strict:"Giới hạn chuyến dài ngay từ nhịp đầu. Ở 933094, xe đổi sang đơn phía tây rồi mất lối về.",
        flex:"Cùng 1.320 kho với phương án chặn từ đầu. Xe kiểm tra chuyến từ 24 bước sau 8 nhịp và kiểm tra đơn kéo dài từ nhịp 12.",
        third:"Kho 943000–943119. Ba lượt mất xe khi lửa cắt lối phía đông, gồm hai lượt 5AC.15 cũng mất xe. Các lỗi này dẫn tới việc kiểm tra chung trước khi nhận đơn.",
        limited:"Chạy lại 1.200 kho với bộ lọc theo vị trí kệ. Nhóm này gồm 960 kho ban đầu và hai đợt kiểm tra đầu tiên.",
        first:"Kho 923000–923119. Kho 923022 mất một xe sau khi đổi đơn ở nhịp 6. Từ lúc phát hiện lỗi, nhóm này được dùng để sửa thuật toán.",
        retest:"Cùng 120 kho lần đầu. Đội kiểm tra thời gian qua lối phía đông trước khi đổi đơn xuống phía nam.",
        second:"Kho 933000–933119. Kết quả dùng quy tắc kiểm tra mọi lối hẹp, trước khi giới hạn theo vị trí cụm kệ.",
        broad:"Kiểm tra mọi lối hẹp giúp sửa sự cố ở kho 923022 nhưng dẫn tới hai lần cháy ở kho 820152 và 894013.",
        matched:"Cùng 960 kho ban đầu để so sánh trực tiếp với bản thử. Chỉ kiểm tra thêm đơn qua lối hẹp khi có kệ gần lối bắc và nguy cơ kích hoạt sớm.",
        release:"Dùng vị trí đám cháy và kệ lúc báo động để chọn cách xuất xe. Nhóm này đã được dùng để sửa luật.",
        pilot:"Khi mở lối phía đông mà chưa phân loại góc hẹp, đội mất bốn xe ở ba kho 892071, 894031 và 894108. Chọn nhóm sau sửa để đối chiếu."
      }[split.value];
    }
    if(id==="dock"){
      byId("dockStudy").textContent={
        fresh:"Kho 913000–913119. Mỗi khoảng cách có 20 kho độc lập. Chọn một kho để xem 5AB và 5AC.15 cùng nhận một danh sách đơn và gặp cùng đám cháy.",
        release:"Đội kiểm tra thời điểm đi qua cột kệ gần cửa kể cả khi luật cũ đã cho phép xuất xe. Đây là 840 kho đã biết, chưa bao gồm 48 kho kiểm định.",
        known:"Trước khi bổ sung hạn qua cột kệ. Lỗi ở kho kiểm định 912009 được phân tích riêng trong báo cáo.",
        before:"Cùng luật ban đầu, khởi tạo từ 5AC.14. Trọng số của tám đầu vào mới bằng 0.",
        after:"Cùng 240 kho và cùng luật với lần đo trước học. Sau 384 tập, mạng tăng 6 kiện fill nhưng giảm 16 điểm giao, tăng 7 chuyến rỗng và 366 mana trên toàn nhóm."
      }[split.value];
      if(split.value==="fresh" && gap.value==="all" && mode==="both"){
        byId("dockStudy").textContent+=" Nhóm 16–18 ô hụt 1.884 điểm giao so với 5O. Trong đó, 437 điểm thuộc 18 lượt giữ cả đội tại cửa và 1.447 điểm thuộc 102 lượt đã xuất xe.";
      }
    }
    if(id==="passage"){
      const note={
        fresh:"Kho 903000–903119. Mỗi khoảng cách có 20 kho mới. Có thể phát lại từng kho cùng 5AB.",
        repair:"Tổng sau sửa trên 720 kho đã biết, gồm 240 kho phát triển và 480 kho kiểm tra lại. Mỗi kho chỉ tính một lần cho mỗi chế độ.",
        development:"Kho 820000–820239. Dùng để điều chỉnh luật và chi phí chuyến.",
        retest:"Bốn nhóm 120 kho từ đợt trước. Mỗi nhóm bắt đầu lần lượt tại 892000, 893000, 894000 và 895000.",
        known:"Trước khi sửa, sáu xe cháy ở năm kho trong cả bộ thử. Hai đường dẫn bên dưới mở cảnh trước và sau sửa.",
        pilot:"Mốc học 256 được chọn bằng 96 lượt kiểm định. Đối chiếu với cùng luật trước học để xem tác động của trọng số.",
        untrained:"Ba mạng giữ trọng số 5AC.12, 12 đầu vào mới khởi tạo bằng 0. Cùng luật và 240 kho với lần đo sau học."
      };
      const whole = split.value==="fresh" && mode==="both" && gap.value==="all";
      byId("passageStudy").textContent=note[split.value]+(whole?
        " Nhóm 16–18 ô chiếm 1.609 trong 1.693 điểm giao còn thiếu so với 5O. Trong 6 kho lấy + fill không xuất xe, đội hụt 13 kiện so với 5S. 114 kho hỗn hợp còn lại vượt 8 kiện.":"");
    }
    if(id==="horizon"){
      const counts=cohort[mode].choices;
      const stage={
        pilot:"Dùng 240 kho để chỉnh điểm chọn phương án.",
        fresh:"Lần đầu gặp sự cố ở kho 892009, trước khi đặt hạn về.",
        timing:"Áp dụng hạn về cho đơn nối dài ở 240 kho phát triển.",
        retry:"Đổi đơn sang tầng kệ khác vẫn không giúp xe thoát ở kho 892009.",
        confirm:"Nhóm 120 kho dùng để kiểm tra riêng quy tắc hạn về.",
        development:"Kiểm tra lại 240 kho với thời gian nhường đường.",
        retest:"Chạy lại 120 kho từng phát hiện sự cố, có thể phát lại từng nhịp.",
        convoy:"Dành hai nhịp cho mỗi xe đi cùng lối. Kho 893064 còn hai lượt mất xe.",
        validated:"Giới hạn chuyến đi xa khi cả hai lối có nguy cơ bị chặn. Kiểm tra lại nhóm 120 kho từng thử hạn về.",
        first_edge:"Kệ gần cửa ở kho 894086 bùng cháy ở nhịp 19, làm mất xe trong cả hai chế độ.",
        repaired:"Chạy lại nhóm 894000–894119 sau khi giới hạn các chuyến cùng qua cụm kệ sát cửa.",
        independent:"120 kho mới, mỗi khoảng cách có 20 kho. So sánh cả các lượt không xuất xe."
      };
      const insight=byId("horizonInsight");
      insight.hidden=split.value!=="independent"||gap.value!=="all"||mode!=="both";
      byId("horizonStudy").textContent=stage[split.value]+" Số lượt theo phương án đã chọn · Giới hạn chi phí "+counts.a+" · Mở rộng ghép đơn "+counts.c+" · Giữ 5AC.12 "+counts.o+" · Lối hẹp "+counts.compact+".";
    }
    if(id==="balance"){
      const sample=cohort[mode], before=sample.untrained;
      const count=fmt(sample.fallback)+" trong "+fmt(sample.n)+" lượt dùng 5AC.11.";
      const diff=key=>{
        const d=rows[label][key]-before[key];
        return (d>0?"+":"")+fmt(d);
      };
      byId("balanceStudy").textContent=before
        ? count+" Khi giữ nguyên cách chọn tuyến và chỉ đổi trọng số Double-DQN, chênh lệch là "+diff("delivered")+" điểm giao, "+diff("fills")+" kiện fill, "+diff("empty_returns")+" chuyến rỗng và "+diff("mana_used")+" mana."
        : count+(split.value==="fresh"?" Lần đầu trên 120 kho mới. Ở kho 890096, cả hai bản 5AC mất một xe trong chế độ chỉ lấy.":split.value==="recheck"?" Cùng 120 kho sau khi chặn đơn nối dài qua cụm kệ sát lối phải. Nhóm này đã được dùng để sửa luật.":split.value==="confirm"?" Giữ nguyên luật và trọng số sau sửa, chạy trên 120 kho khác, 20 kho mỗi khoảng cách.":split.value==="all"?" Kết quả sau sửa dùng lại các kho đã biết. Có thêm 400 kho riêng để kiểm tra an toàn. Chọn nhóm 200 kho để phát lại từng ca.":split.value==="pilot"?" Bản thử đầu có thể lặp lại hai ô khi kệ sắp cháy. Các sự cố vẫn được tính trong điểm.":" Lượt kiểm tra sau khi bỏ quy tắc chọn ô ít nguy hiểm nhất trong từng bước. Nhóm này được giữ riêng để so sánh.");
    }
    if(["clearance","recovery","launch","departure","peer","tour","east","dock","passage","horizon","balance","slack","escape","boundary","lane","crossing","window"].includes(id)){
      const version=id==="horizon"&&split.value==="independent"?"13test":label.split(".")[1];
      const watch=byId(id+"Watch"), seeds=byId(id+"Seed");
      watch.hidden=id==="horizon" ? !["retest","independent"].includes(split.value) : split.value!==(id==="boundary"||id==="escape"||id==="slack"||id==="balance"?"retest":"fresh");
      if(!watch.hidden){
        const previous=seeds.value;
        seeds.replaceChildren(...cohort.seeds.map(seed=>new Option(seed,seed)));
        if(cohort.seeds.includes(Number(previous))) seeds.value=previous;
        const replay=byId(id+"Link"), selected=mode==="pick"?"pick":"mixed";
        replay.textContent="Xem 5AB và "+label+" · "+(selected==="pick"?"Chỉ lấy":"Lấy + fill")+" →";
        seeds.onchange=()=>{replay.href="cadence.html?version="+version+"&mode="+selected+"&seed="+seeds.value+"&tick=0";};
        seeds.onchange();
      }
      const rate=row=> {
        const points=row.delivered+20*row.fills;
        return points?fmt(100*row.mana_used/points,2):"–";
      };
      byId(id+"Rate").textContent="Mana trên 100 điểm hàng · "+label+" dùng "+rate(rows[label])+", 5AB dùng "+rate(rows["5AB"])+".";
    }
    const pieces=[change("delivered")+" điểm giao"];
    if(mode!=="pick") pieces.push(change("fills")+" kiện fill");
    pieces.push(change("empty_returns")+" chuyến rỗng",change("mana_used")+" mana",change("total")+" điểm tổng");
    byId(id+"Change").textContent=pieces.join(" · ")+".";
  };
  for(const b of byId(id+"Mode").children)b.onclick=()=>{mode=b.dataset.mode;render();};
  gap.onchange=split.onchange=render;
  render();
}
startFilteredComparison("short",shortData,"5AC.5","5AC.4");
startFilteredComparison("crossing",crossingData,"5AC.6","5AC.5");

startFilteredComparison("window",windowData,"5AC.7","5AC.6");
startFilteredComparison("lane",laneData,"5AC.8","5AC.7");

startFilteredComparison("boundary",boundaryData,"5AC.9","5AC.8");

startFilteredComparison("escape",escapeData,"5AC.10","5AC.9");

startFilteredComparison("slack",slackData,"5AC.11","5AC.10");

startFilteredComparison("balance",balanceData,"5AC.12","5AC.11");

startFilteredComparison("horizon",horizonData,"5AC.13","5AC.12");

startFilteredComparison("clearance",clearanceData,"5AC.22","5AC.21");
startFilteredComparison("recovery",recoveryData,"5AC.21","5AC.20");
startFilteredComparison("launch",launchData,"5AC.20","5AC.19");
startFilteredComparison("departure",departureData,"5AC.19","5AC.18");
startFilteredComparison("peer",peerCostData,"5AC.18","5AC.17");
startFilteredComparison("tour",tourCostData,"5AC.17","5AC.16");
startFilteredComparison("east",eastReturnData,"5AC.16","5AC.15");
startFilteredComparison("dock",returnWindowData,"5AC.15","5AC.14");
startFilteredComparison("passage",passageData,"5AC.14","5AC.13");
