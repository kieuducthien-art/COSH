"use strict";
const el=id=>document.getElementById(id), fmt=n=>n.toLocaleString("vi-VN");
const colors=["#1c5fa4","#8832a6","#007366"], params=new URLSearchParams(location.search);
const sample=Object.values(cadenceRuns.runs)[0].mixed;
const arms=Object.keys(sample).slice(0,2), panels=[];
const reference=el("reference");
if(reference){
  for(const name of Object.keys(sample)){
    if(name!==arms[1])reference.add(new Option(name,name));
  }
  const requested=params.get("ref")||(version==="28r"?"5AC.28":null)||(version==="27r"?"5AC.27":null)||(version==="26r"?"5AC.26":null)||(params.get("version")==="25t"?"5AC.25S":null);
  if([...reference.options].some(o=>o.value===requested))reference.value=requested;
  arms[0]=reference.value;
}
// Resolve links from actual outcomes so examples cannot drift when data changes.
function incidentPick(){
  const id=el("seed").value;
  const mode=cadenceRuns.runs[id]?.incidentMode;
  return mode ? mode==="pick" : ["750183","890096","894031","903034","1013067"].includes(id);
}
const isIncident=arms[0].endsWith("-pilot");
if(!isIncident && ["5AC.3","5AC.4","5AC.6","5AC.7","5AC.8","5AC.9","5AC.10","5AC.11","5AC.12","5AC.13","5AC.14","5AC.15","5AC.16","5AC.17","5AC.18","5AC.19","5AC.20","5AC.21","5AC.22","5AC.25R","5AC.25S","5AC.26","5AC.27","5AC.28"].includes(arms[1])){
  for(const [i,link] of document.querySelectorAll("small a").entries()){
    const ok=move=>move[0]>0 && (move[4]>0)===(i===0);
    const entry=Object.entries(cadenceRuns.runs).find(([id,scene])=>(arms[1]!=="5AC.25R"||id!=="1113170")&&(arms[1]!=="5AC.25S"||Number(id)>=1133000)&&scene.mixed[arms[1]].transfers.some(ok));
    if(!entry){link.hidden=true;continue;}
    const [seed,scene]=entry;
    const tick=scene.mixed[arms[1]].transfers.find(ok)[0];
    if(!i){document.body.dataset.seed=seed;document.body.dataset.tick=tick;}
    link.href="?version="+params.get("version")+"&seed="+seed+"&tick="+tick;
  }
}
let scene,pair,clock=0,timer=null,w,h;
for(const seed of Object.keys(cadenceRuns.runs))el("seed").add(new Option(seed,seed));
el("seed").value=Object.hasOwn(cadenceRuns.runs,params.get("seed"))?params.get("seed"):document.body.dataset.seed||"690082";
el("mode").value=(params.get("mode")==="pick"||(version==="26r"&&!params.has("mode"))||(version==="25t"&&!params.has("mode")&&el("seed").value==="1133064")|| (isIncident&&!params.has("mode")&&incidentPick()))?"pick":"mixed";
for(const name of arms){
  const box=document.createElement("article");
  const title=params.get("version")==="outer"?(name===arms[0]?"5AC.21 · Trước sửa":"5AC.22 · Sau sửa"):isIncident?(name===arms[0]?'Trước sửa':'Sau sửa'):name;
  box.innerHTML='<h2>'+title+'</h2><div class="summary"></div><canvas role="img" aria-label="Khu vực cửa kho '+name+'"></canvas><div class="power"></div><div class="transfer"></div>';
  el("panels").append(box);panels.push(box);
}
function draw(box,arm){
  const canvas=box.querySelector("canvas"), c=canvas.getContext("2d"), size=34;
  canvas.width=w*size;canvas.height=h*size;
  const X=p=>(p[1]-120+w)*size,Y=p=>p[0]*size;
  function tile(p,color,label="",ink="white",pad=1){
    c.fillStyle=color;c.fillRect(X(p)+pad,Y(p)+pad,size-2*pad,size-2*pad);
    if(label){
      c.fillStyle=ink;c.font="bold 24px Segoe UI";c.textAlign="center";
      c.fillText(label,X(p)+17,Y(p)+25);
    }
  }
  for(const p of cadenceRuns.shelves)tile(p,"#94a7b2");
  for(const p of scene.goods)tile(p,"#ffcc54","!","#48290e");
  for(const wave of scene.fire.slice(0,clock+1))for(const p of wave)tile(p,"#e46637");
  // Only highlight the current frame. Ranges use grid distance, including
  // shelves, and do not add any burning tiles to the recorded fire.
  function range(p,d,color){
    for(let y=-d;y<=d;y++)for(let x=-d;x<=d;x++){
      if(Math.abs(x)+Math.abs(y)>d)continue;
      tile([p[0]+y,p[1]+x],color,"","",2);
    }
  }
  if(el("sensor").checked){
    arm.robots.forEach((r,i)=>{
      if(r.pos[clock]&&!r.burns.includes(clock))range(r.pos[clock],3,colors[i]+"32");
    });
  }
  const explosions=scene.blasts.filter(([t])=>t===clock);
  if(el("radius").checked)for(const [,,p] of explosions)range(p,2,"#ffd55f99");
  for(const [,depth,p] of explosions)tile(p,"#922615",String(depth+1));
  tile([0,119],"#006e52","C");
  for(const p of scene.people[clock])tile(p,"#283142","●","white",3);
  let total=0,fills=0,burns=0;
  const power=box.querySelector(".power");
  power.replaceChildren();
  arm.robots.forEach((r,i)=>{
    for(const [t,k,value] of r.events)if(t<=clock){
      if(k==="drop")total+=value;
      if(k==="fill")fills++;
    }
    const lost=r.burns.some(t=>t<=clock);
    if(lost)burns++;
    const charge=r.energy[Math.min(clock,r.energy.length-1)],info=document.createElement("div");
    info.style.color=colors[i];info.style.setProperty("--color",colors[i]);
    info.innerHTML="<b>R"+(i+1)+"</b> · "+(lost?"Cháy":fmt(charge))+'<progress max="200" value="'+charge+'"></progress>';
    const delta=clock>0 && clock<r.energy.length?r.energy[clock-1]-charge:0;
    const fast=arm.boost.some(([t,j])=>t===clock && j===i);
    const detail=document.createElement("span");
    detail.className="detail";
    detail.textContent=(fast?"1,5× · ":"")+(delta?((delta>0?"−":"+")+fmt(Math.abs(delta))+" mana"):"—");
    info.append(detail);
    power.append(info);
    for(let j=Math.max(0,clock-6);j<clock;j++)if(r.pos[j])tile(r.pos[j],colors[i]+"75","","white",11);
  });
  for(const [t,,p] of arm.boost)if(t===clock)tile(p,"#09baca","","white",5);
  arm.robots.forEach((r,i)=>{
    if(!r.pos[clock])return;
    if(r.burns.includes(clock))tile(r.pos[clock],"#762317","×","#ffebba");
    else tile(r.pos[clock],colors[i],String(i+1));
  });
  box.querySelector(".summary").textContent=`Đã giao ${total} điểm · ${fills} fill · ${burns} xe cháy`;
  const moves=arm.transfers.filter(e=>e[0]<=clock);
  box.querySelector(".transfer").textContent=moves.length?moves.map(([t,a,b,end,value,net])=>
    `Nhịp ${t} · R${a+1} → R${b+1} · Dự báo ròng +${fmt(net)} · `+
    (clock<end?"Đang xử lý":value?`Giao ${value} điểm ở nhịp ${end}`:"Không giao được hàng")).join(" / "):"Chưa có lượt chuyển việc.";
}
function stop(){
  clearInterval(timer);timer=null;el("play").disabled=false;el("stop").disabled=true;
}
function seek(t){
  clock=Math.max(0,Math.min(Number(el("clock").max),Math.floor(t)||0));
  el("clock").value=clock;
  el("stamp").textContent="Nhịp "+clock+" / "+el("clock").max;
  el("fire").textContent=scene.blasts.filter(b=>b[0]<=clock).length+" / "+scene.goods.length+" kệ bùng";
  const waves=scene.blasts.filter(([t])=>t===clock);
  el("waves").textContent=waves.length?
    "Kệ bùng theo thứ tự trong cùng nhịp · "+waves.map(([,depth,p])=>"Đợt "+(depth+1)+" ("+p.join(", ")+")").join(" · "):
    "Lửa cách hàng dễ cháy tối đa 1 ô sẽ kích hoạt vùng cháy bán kính 2 ô theo khoảng cách Manhattan.";
  arms.forEach((name,i)=>draw(panels[i],pair[name]));
  if(clock===Number(el("clock").max))stop();
}
function load(t){
  stop();
  if(params.get("version")==="outer"){
    document.querySelector("main p").textContent=el("seed").value==="1083063"
      ? (el("mode").value==="pick" ? "Kho 1083063. Bên trái, R1 lấy kiện 50 điểm ở nhịp 25 nhưng bị kẹt phía đông. Bên phải, đội dự phòng thời gian qua lối trước khi nhận việc." : "Chọn Chỉ lấy để xem chuyến xa bị kẹt.")
      : el("mode").value==="mixed"
      ? el("seed").value==="1103023"
        ? "Kho 1103023. R3 được gọi về ở nhịp 14 nhưng bị kẹt ở làn phía đông. Sau sửa, xe không đi fill xa về phía nam khi lửa sát mép đông."
        : el("seed").value==="1103213"
        ? "Kho 1103213. R2 vừa fill ở nhịp 13 thì kệ bên cạnh bùng ở nhịp 14. Sau sửa, đội kiểm tra cả phạm vi cháy của hàng dễ bắt lửa."
        : el("seed").value==="1093041"
        ? "Kho 1093041. R1 nhận thêm đơn ở nhịp 7 sau khi fill. Hai làn phía bắc có người qua lại làm chậm đường về. Bên phải, xe bỏ qua đơn này."
        : el("seed").value==="1073028"
        ? "Kho 1073028. Ở nhịp 26 lửa chặn đường về sau khi R2 fill ở nhịp 16. Bên phải, đội từ chối đơn fill xa vì không đủ thời gian qua làn trên."
        : "Ca xác thực 1072059. Bên trái, R1 đi lên sau khi lấy kiện 27 điểm và gặp lửa ở nhịp 26. Bên phải, R1 lùi một ô rồi vòng sang làn phía đông để giao hàng."
      : "Đây là ca chỉ lấy của cùng kho. Chọn Lấy + fill để xem sự cố và cách xử lý.";
  }
  if(params.get("version")==="recall"){
    const notes={
      "894028":"Xe đã lấy kiện 46 điểm ở nhịp 26. Lửa dây chuyền bùng ở nhịp 28, trước khi xe kịp qua làn trên.",
      "903034":"Sau khi fill và lấy một kiện, R3 nhận thêm đơn ở nhịp 17. Lửa tiến tới lối phía đông khi xe trở về.",
      "933094":"R2 xuất xe ở nhịp 1. Dù được gọi về ở nhịp 22, xe không kịp qua làn phía bắc.",
      "1033003":"R1 bị chậm ở hai làn người đi bộ. Xe lấy kiện đầu ở nhịp 29 rồi nhận thêm đơn.",
      "1043143":"Sau khi fill ở nhịp 11, R1 định lấy thêm hàng phía tây. Đội kiểm tra lại thời gian về cửa trước khi quyết định.",
      "1043149":"R1 được gọi về ở nhịp 4. R2 nhận lại đúng đơn đó trong cùng nhịp. Sau sửa, đơn bị khóa ngay.",
      "1053045":"Ba xe cùng về qua lối đông. Lửa từ kệ bùng ở nhịp 24 và chặn cả ba xe.",
      "1053061":"R2 đi xa về phía tây khi lửa sát mép đông. Lối về bị chặn sau khi xe lấy được hàng.",
      "1053114":"Kệ bùng ở nhịp 9. R2 quay về ngay nhưng không kịp qua lối đông.",
      "1053132":"Cụm kệ sát cửa bùng ở nhịp 13, ngay khi R1 qua làn phía bắc."
    };
    const id=el("seed").value, mode=cadenceRuns.runs[id].incidentMode;
    document.querySelector("main p").textContent=(el("mode").value===mode ? notes[id] :
      "Để xem sự cố, chọn "+(mode==="pick"?"Chỉ lấy.":"Lấy + fill."))+" Bên trái là bản thử gặp sự cố. Bên phải là bản sau sửa.";
  }
  if(params.get("version")==="north"){
    const id=el("seed").value;
    const notes={
      "894013":"Sau khi fill, R1 nhận đơn xa ở nhịp 5. Đường về phía bắc bị chặn.",
      "933067":"Ở nhịp 2, R3 đổi sang đơn phía tây. Xe bị lửa chặn ở nhịp 25.",
      "1013067":"Ở nhịp 1, R2 nhận đơn phía tây. Xe bị chậm khi nhường đường rồi mất lối về.",
      "1013101":"R3 xuất phát ở nhịp 2, fill ở nhịp 20 và bị chặn khi về qua hàng trên.",
      "923114":"Kiểm tra quá rộng làm R2 đổi tuyến. Bản sửa chỉ xét các kệ sát làn người đi bộ."
    };
    const pick=id==="1013067";
    document.querySelector("main p").textContent=(pick===(el("mode").value==="pick")?notes[id]:
      "Để xem sự cố, chọn "+(pick?"Chỉ lấy.":"Lấy + fill."))+" Bên trái là lần chạy có sự cố. Bên phải là 5AC.20 sau sửa.";
  }
  if(params.get("version")==="reserve"){
    const info={
      "903034":"Ca chỉ lấy · Nhịp 23, R2 đã có hai kiện trị giá 62 điểm. Nhận thêm kiện thứ ba làm xe về muộn và bị chặn ở lối phía đông.",
      "973045":"Lấy + fill · Nhịp 12, cả ba kệ cùng bùng. Bản cũ lại xuất R1 đi xa cửa, bản mới giữ xe ở cửa.",
      "992063":"Lấy + fill · Nhịp 7, R1 vừa fill xong. Xe có thể lấy kiện 42 điểm phía nam, nhưng lối về đi qua cụm kệ bùng ở nhịp 33."
    };
    const id=el("seed").value;
    const originalMode=id==="903034"?"pick":"mixed";
    const description=el("mode").value===originalMode?info[id]:
      "Cùng kho ở chế độ đối chiếu. Để xem sự cố, chọn "+(originalMode==="pick"?"Chỉ lấy.":"Lấy + fill.");
    document.querySelector("main p").textContent=description+" Bên trái là bản trước sửa. Bên phải là bản đã kiểm tra lối về.";
  }
  scene=cadenceRuns.runs[el("seed").value];pair=scene[el("mode").value];
  const paths=arms.flatMap(k=>pair[k].robots.flatMap(r=>r.pos.filter(Boolean)));
  const points=paths.concat(scene.goods);
  w=Math.max(24,...points.map(p=>122-p[1]));h=Math.max(17,...points.map(p=>p[0]+3));
  el("clock").max=scene.fire.length-1;
  if(reference){
    for(const [i,name] of arms.entries()){
      const row=pair[name].results;
      panels[i].querySelector("h2").textContent=name+" · "+fmt(row.delivered)+" điểm · "+fmt(row.fills)+" fill · "+fmt(row.mana_used)+" mana cả ca";
    }
  }
  const jumps={relay:arms.flatMap(k=>pair[k].transfers.flatMap(e=>[e[0],e[3]])),boost:pair[arms[1]].boost.map(e=>e[0]),burn:scene.blasts.map(e=>e[0])};
  for(const [id,list] of Object.entries(jumps)){
    list.sort((a,b)=>a-b);
    el(id).disabled=!list.length;
    el(id).onclick=()=>{stop();seek(list.find(v=>v>clock)??list[0]);};
  }
  seek(t);
}
el("radius").onchange=el("sensor").onchange=()=>seek(clock);
el("play").onclick=()=>{
  if(clock>=Number(el("clock").max))seek(0);
  if(timer===null)timer=setInterval(()=>seek(clock+1),280);
  el("play").disabled=true;el("stop").disabled=false;
};
el("stop").onclick=stop;
el("clock").oninput=e=>{stop();seek(Number(e.target.value));};
el("next").onclick=()=>{stop();seek(clock+1);};
el("mode").onchange=()=>load(0);
el("seed").onchange=()=>{
  if(version==="25t")el("mode").value=el("seed").value==="1133064"?"pick":"mixed";
  if(isIncident)el("mode").value=incidentPick()?"pick":"mixed";
  load(0);
};
if(reference){
  const refreshReference=()=>{
    arms[0]=reference.value;
    document.title="COSH · So sánh "+arms[0]+" và "+arms[1];
    panels[0].querySelector("h2").textContent=arms[0];
    panels[0].querySelector("canvas").setAttribute("aria-label","Khu vực cửa kho "+arms[0]);
    for(const link of document.querySelectorAll("small a")){
      const target=new URL(link.href);
      target.searchParams.set("ref",arms[0]);
      link.href=target.href;
    }
  };
  refreshReference();
  reference.onchange=()=>{refreshReference();load(clock);};
}
load(Number(params.get("tick")??(params.has("seed")?0:document.body.dataset.tick??9)));
