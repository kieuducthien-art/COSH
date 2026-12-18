"use strict";
const el=id=>document.getElementById(id);
const num=(x,digits=2)=>x.toLocaleString("vi-VN",{maximumFractionDigits:digits});
const diff=([a,b])=>Number((b-a).toFixed(8));
const signed=(n,d=2)=>(n>0?"+":"")+num(n,d);
const repo="https://github.com/kieuducthien-art/COSH/blob/main/results/";
function put(parent,tag,cls,text){
  const item=document.createElement(tag);
  if(cls)item.className=cls;
  if(text!==undefined)item.textContent=text;
  parent.append(item);
  return item;
}
function switchMode(id,fn){
  const group=el(id);
  for(const button of group.children)button.onclick=()=>{
    for(const b of group.children)b.setAttribute("aria-pressed",b===button);
    fn();
  };
}
const selected=id=>el(id).querySelector('[aria-pressed="true"]').dataset.work;
function diverge(parent,n,max,lower,digits=2){
  const cell=put(parent,"span","mark "+(!n?"same":(n<0)===lower?"gain":"loss"));
  put(cell,"b","",signed(n,digits));
  const axis=put(cell,"span","axis");
  const bar=put(axis,"i",n<0?"left":"right");
  bar.style.width=(max?50*Math.abs(n)/max:0)+"%";
}
const fleet={
  "5b":"Ba xe","5c":"Ghép việc","5d":"Giới hạn xe","5e":"Trạm sạc","5f":"Phối hợp",
  "5g":"Dự phòng","5h":"Giao an toàn","5i":"Gom hàng","5j":"Cân bằng Fill",
  "5k":"Hai lối về","5l":"Pin cả giỏ","5m":"Tách ba xe","5n":"Phí xoay","5o":"Lửa gần cửa"
};
const labels=["Điểm/ca","Giá trị giao/ca","Kiện Fill/ca","Mana/ca","Xe cháy/100 ca"];
let active="5g";
function fleetData(){
  return Object.entries(fleet).map(([id,label])=>{
    const item=comparisons[id];
    const data=item.values?item:item[selected("work")];
    const v=data.values;
    const pairs=[v.total||v.net,v.delivered,v.fills?.map(n=>n/data.count),
      v.mana_used,v.burned.map(n=>100*n/data.count)];
    return {id,label,data,pairs};
  });
}
function showDetail({id,label,data,pairs}){
  active=id;
  for(const btn of el("versions").children)btn.setAttribute("aria-pressed",btn.dataset.id===id);
  const box=el("detail");
  box.replaceChildren();
  const title=id.toUpperCase()+" · "+label+" so với "+data.labels[0];
  put(box,"h3","",title+" · "+data.count+" cặp ca");
  const numbers=put(box,"div","numbers");
  pairs.forEach((pair,i)=>{
    if(!pair)return;
    const field=put(numbers,"div");
    put(field,"small","",labels[i]);
    put(field,"strong","",pair.map(x=>num(x,3)).join(" → "));
  });
  const links=put(box,"div","links");
  put(links,"a","","Cách hoạt động ↗").href="tree.html#"+id;
  for(const name of data.files)put(links,"a","",name+".csv").href=repo+name+".csv";
}
function drawFleet(){
  const box=el("versions"),rows=fleetData();
  const limits=labels.map((_,i)=>Math.max(...rows.map(r=>r.pairs[i]?Math.abs(diff(r.pairs[i])):0)));
  box.replaceChildren();
  for(const row of rows){
    const {id,label,data,pairs}=row;
    const btn=put(box,"button","line");
    btn.dataset.id=id;
    btn.setAttribute("aria-controls","detail");
    const name=put(btn,"span","version");
    put(name,"strong","",id.toUpperCase()+" · "+label);
    put(name,"small","","so với "+data.labels[0]+" · "+data.count+" cặp");
    const alt=[name.textContent];
    pairs.forEach((pair,i)=>{
      if(!pair){put(btn,"span","na","—");return;}
      const n=diff(pair);
      diverge(btn,n,limits[i],i>=3,i===2?3:2);
      alt.push(labels[i]+" "+signed(n,3));
    });
    btn.setAttribute("aria-label",alt.join(", "));
    btn.onclick=()=>showDetail(row);
  }
  showDetail(rows.find(row=>row.id===active));
}
switchMode("work",drawFleet);
drawFleet();

function drawGate(){
  const sample=el("sample").value,mode=selected("gateMode");
  const {values:v,count,outcomes}=gateReport[sample][mode];
  const parts=[
    ["Hàng đã giao",diff(v.delivered)],
    ["Điểm Fill",20*diff(v.fills)/count],
    ["Giảm phạt cháy",-100*diff(v.burned)/count],
    ["Tiết kiệm pin",-0.1*diff(v.mana_used)],
    ["Điểm tổng",diff(v.total)]
  ];
  const scale=Math.max(...parts.map(([,n])=>Math.abs(n)));
  const box=el("gateView");
  box.replaceChildren();
  const score=put(box,"figure","card");
  put(score,"figcaption","","Đóng góp vào điểm mỗi ca · 5O trừ 5N");
  for(const [label,n] of parts){
    const row=put(score,"div","contribution");
    put(row,"span","",label);
    diverge(row,n,scale,false,5);
  }
  const record=put(box,"figure","card record");
  put(record,"figcaption","","Điểm tổng trên "+count+" cặp ca");
  put(record,"strong","big",v.total.map(n=>num(n,5)).join(" → "));
  put(record,"p","","Điểm trung bình mỗi ca · 5N → 5O");
  const stack=put(record,"div","stack");
  const keys=put(record,"div","keys");
  outcomes.forEach((n,i)=>{
    put(stack,"i","seg"+i).style.width=100*n/count+"%";
    put(keys,"span","seg"+i,["Thắng","Hòa","Thua"][i]+" "+n);
  });
  put(record,"small","","Đếm theo điểm tổng của 5O so với 5N trong từng cặp, kể cả ca không xuất xe.");
  const note=el("gateNote");
  note.textContent="5N → 5O · "+[["Xe cháy",v.burned],["Kiện Fill",v.fills],["Mana/ca",v.mana_used]]
    .map(([k,pair])=>k+" "+pair.map(n=>num(n,4)).join(" → ")).join(" · ")+". ";
  put(note,"a","","Xem dữ liệu ↗").href=repo+gateReport[sample][mode].files[0]+".csv";
  const subset={holdout:"holdout",main:"all",regression:"stress"}[sample];
  el("gateLink").href="fleet.html?stage=5o&subset="+subset+(mode==="both"?"":"&mode="+mode)+"#objectives";
}
el("sample").onchange=drawGate;
switchMode("gateMode",drawGate);
drawGate();

function bars(id,title,series,low=true,max=0,suffix=""){
  const fig=put(el(id),"figure","card");
  put(fig,"figcaption","",title);
  const values=series.map(([,v])=>v);
  const best=(low?Math.min:Math.max)(...values);
  const scale=max||Math.max(...values);
  for(const [label,n] of series){
    const row=put(fig,"div",n===best?"barRow best":"barRow");
    put(row,"span","",label);
    put(put(row,"span","track"),"i").style.width=100*n/scale+"%";
    put(row,"b","",num(n)+suffix);
  }
  put(fig,"small","",low?"Xanh lá · Thấp nhất":"Xanh lá · Cao nhất");
}
const trips=[["A*","dstar",0],["D* Lite","dstar"],["Utility","utility"],["Double-DQN","q"],
  ["4B · DQN + D*","4b"],["DQN 4C","4c"],["4C + Guard","guard"]];
function tripSeries(k){
  return trips.map(([name,key,i=1])=>[name,comparisons[key].values[k][i]]);
}
bars("trips","Điểm ròng mỗi ca",tripSeries("net"),false);
bars("trips","Tỷ lệ giao thành công",tripSeries("success"),false,100,"%");
bars("trips","Xe cháy trong 100 ca",tripSeries("burned"));
bars("trips","Đỉnh mở mỗi ca",tripSeries("expanded"));
const staticNames={"Baseline DFS":"DFS","Optimized DFS":"DFS có hướng","Baseline BFS":"BFS",
  "Bidirectional BFS":"BFS hai chiều","Baseline A*":"A*","Weighted A* (2.0)":"Weighted A*","IDA*":"IDA*"};
for(const [i,title] of ["Độ dài đường đi · bước","Đỉnh mở"].entries())
  bars("static",title,Object.entries(staticNames).map(([k,name])=>[name,comparisons.static[k][i]]));
const methods={"A* Baseline":"A* gốc","A* Pruning":"Cắt nhánh","A* Tie-breaking":"Phá hòa","A* Lookup + Tie-breaking":"Tra + phá hòa"};
for(const [key,title] of [["Trap","Chữ U"],["Corridor","Hành lang"],["Open","Sàn mở"]])
  bars("astar",title+" · đỉnh mở",Object.entries(methods).map(([k,name])=>[name,comparisons.benchmarks[k][key][1]]),true,126);
bars("warehouse","Thời gian nâng một món · tick",[["Tầng 1",1],["Tầng 2",2],["Tầng 3",3]]);
bars("warehouse","Bẫy 1 · Tick để lấy ba món và về cửa",[["Kệ gần nhất",67],["Theo cụm",65]]);
