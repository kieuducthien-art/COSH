"use strict";

function setupRelay(info){
  document.title="COSH · Ba xe giao và fill 5M";
  document.querySelector("h1").textContent="5M · Ba xe giao hàng và fill";
  $("count").disabled=true;
  $("learning").textContent="5M học tiếp ba mạng Double-DQN từ 5L trong "+challenger.episodes+
    " ca ba xe. Chọn mốc "+challenger.selected+" theo sự cố, pin thấp nhất và sáu chỉ tiêu giao, fill. Mạng phân công có 64 đầu vào, xét thêm số kiện đang chờ, độ gấp của chuyến xa và khoảng cách giữa các đích. Mỗi xe rời cửa mang tối đa một kiện fill, rồi lấy được tối đa ba món.";
  info.textContent="Bảng cuối ca chỉ dùng các ca phát lại. Bảng ba xe ở trên bao gồm cả các ca kiểm tra bổ sung.";
  const section=document.createElement("section");
  section.id="objectives";
  section.className="card pad";
  section.innerHTML=`
    <div class="line"><h2>Ba xe · 5L → 5M</h2>
      <div class="tools">
        <select id="relayScope" aria-label="Bộ ca đánh giá"><option value="all">Toàn bộ</option><option value="new">30 seed cuối</option></select>
        <select id="relayFire" aria-label="Vùng lửa khi so sánh"><option value="far">Lửa xa cửa</option><option value="near">Lửa gần cửa</option><option value="all">Cả hai vùng</option></select>
      </div>
    </div>
    <p id="relayScopeNote"></p>
    <div id="relayGoals" aria-live="polite"></div>
    <div class="safetyStrip" id="relaySafety"></div>
    <div id="relayTiming"></div>
    <p id="auditNote">Khi lửa gần, các ca từng gặp sự cố được giữ lại để kiểm tra sau khi sửa. 80 ca kiểm tra an toàn bổ sung không tham gia bảng đối chiếu.</p>
    <details><summary>Đóng góp riêng của việc huấn luyện</summary><div id="relayNetwork"></div></details>
    <a href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5m">Xem cách chọn mô hình và giới hạn của thí nghiệm ↗</a>`;
  $("results").before(section);
  if(stage5n)setupEco(section,info);
  if(stage5o)setupGate(section,info);
  for(const [id,key] of [["relayFire","region"],["relayScope","subset"]]){
    const el=$(id),val=params.get(key);
    if([...el.options].some(o=>o.value===val))el.value=val;
    el.onchange=showRelay;
  }
  showRelay();
  if(location.hash==="#objectives"){
    window.addEventListener("load",()=>requestAnimationFrame(()=>section.scrollIntoView()),{once:true});
  }
}

function showRelay(){
  const fire=$("relayFire").value,scope=$("relayScope").value;
  const rows=challenger.overview.filter(r=>r.scope===scope&&r.fire===fire);
  const pair=m=>[baseline,challenger].map(p=>rows.find(r=>r.policy===p.policy&&r.mixed===m));
  const [a,b]=pair(true);
  $("relayScopeNote").textContent=format(b.count)+" cặp ca mỗi chế độ. Cùng kho, seed, người đi bộ và đơn hàng. Chọn một thẻ để mở mô phỏng. Bộ lọc chỉ thay đổi bảng này."+(!stage5n&&scope==="new"&&fire!=="far"?" Một ca lửa gần trong nhóm này đã được dùng để sửa luật quay về.":"");
  const goals=$("relayGoals");
  goals.replaceChildren();
  for(const [m,k,label,unit] of [[true,"g","Giao khi có fill"," điểm/ca"],[true,"cartons","Tổng kiện fill"," kiện"],[false,"g","Giao khi chỉ lấy"," điểm/ca"],[true,"total","Điểm tổng khi có fill"," điểm/ca"]]){
    const [x,y]=pair(m),d=y[k]-x[k];
    const link=document.createElement("a"),delta=document.createElement("b"),detail=document.createElement("small");
    link.href="?"+new URLSearchParams({stage:stage5ac?"5ac":stage5ab?"5ab":stage5aa?"5aa":stage5z?"5z":stage5y?"5y":stage5x?"5x":stage5w?"5w":stage5v?"5v":stage5u?"5u":stage5t?"5t":stage5s?"5s":stage5r?"5r":stage5q?"5q":stage5p?"5p":stage5o?"5o":stage5n?"5n":"5m",mode:m?"mixed":"pick",fire:stage5o?"near":fire==="all"?"far":fire,scope:stage5o||fire==="all"?"all":"zone",region:fire,subset:scope});
    delta.className=d<0?"minus":d>0?"plus":"";
    delta.textContent=signedJoint(d)+unit;
    detail.textContent=format(x[k])+" → "+format(y[k]);
    link.append(label,delta,detail);
    goals.append(link);
  }
  const strip=$("relaySafety");
  strip.replaceChildren();
  for(const [label,k] of [["Pin thấp nhất / 200","minimum"],["Xe cháy","burned"],["Xe chạm 0","zero"]]){
    const el=document.createElement("span"),v=document.createElement("strong");
    v.textContent=[baseline,challenger].map(p=>{
      const values=rows.filter(r=>r.policy===p.policy).map(r=>r[k]);
      return k==="minimum"?Math.min(...values):values[0]+values[1];
    }).join(" → ");
    el.append(label,v);strip.append(el);
  }
  $("auditNote").hidden=!stage5n&&fire==="far";
  const timing=$("relayTiming");
  timing.replaceChildren();
  const p=document.createElement("p");
  p.textContent="Fill bình quân "+a.f.toFixed(3).replace(".",",")+" → "+b.f.toFixed(3).replace(".",",")+
    " kiện/ca. Mỗi ca có 6 kiện, tối đa "+format(b.count*6)+" kiện trong nhóm.";
  timing.append(p);
  if(stage5n){
    driveCosts(pair);
    $("relayNetwork").closest("details").hidden=scope==="holdout";
    if(stage5o)return gateBreakdown(rows,scope,fire);
    $("auditNote").textContent=scope==="holdout"?
      "120 cặp riêng trên seed 154000–154029 sau khi chốt chính sách. Các thẻ mở ca minh họa của bộ phát lại.":
      "Cả hai bản cùng trả phí xoay. Một số ca trong bộ chính dùng để điều chỉnh luật. Chọn 30 seed kiểm tra độc lập để xem kết quả riêng.";
  }
  else if(fire==="far"){
    const title=document.createElement("h3");
    title.textContent="Thời điểm hoàn tất 6 kiện · Ca dài 360 tick";
    timing.append(title);
    for(const [i,r] of [a,b].entries()){
      const line=document.createElement("div"),track=document.createElement("span"),bar=document.createElement("i"),value=document.createElement("strong");
      line.className="finishRow";track.className="track";
      bar.style.width=100*r.end/360+"%";bar.style.background=trendColors[i];
      value.textContent=format(r.end)+" tick";track.append(bar);
      line.append(r.policy.split(" ")[0],track,value);timing.append(line);
    }
    const note=document.createElement("p");
    note.textContent="Ca đủ 6 kiện · "+a.complete+" → "+b.complete+" trên "+b.count+
      ". Đến tick 180, đã fill bình quân "+format(a.half)+" → "+format(b.half)+" kiện. Thanh ngắn hơn là sớm hơn. Ca chưa đủ 6 kiện được tính ở tick 360.";
    timing.append(note);
  }
  const panel=$("relayNetwork");
  panel.replaceChildren();
  const intro=document.createElement("p");
  intro.textContent=stage5n?"Trên 30 seed 153000–153029, giữ nguyên luật 5N và thay mạng 5M bằng mạng học tiếp. Chênh lệch bình quân theo vùng lửa đang chọn.":"Chỉ dùng 30 seed cuối. Giữ luật 5M và thay trọng số 5L bằng trọng số đã học tiếp. Chênh lệch trung bình theo vùng lửa đang chọn.";
  panel.append(intro);
  for(const m of [true,false]){
    const rows=challenger.network.filter(r=>r.mixed===m&&(fire==="all"||r.fire===fire));
    const diff=k=>jointMean(rows.filter(r=>r.policy===challenger.policy),k)-jointMean(rows.filter(r=>r.policy!==challenger.policy),k);
    const text=document.createElement("p");
    text.textContent=(m?"Lấy + fill":"Chỉ lấy")+" · "+signedJoint(diff("delivered"))+" điểm giao/ca"+(m?" · "+signedJoint(diff("fills"))+" kiện/ca":"")+(stage5n?" · "+signedJoint(diff("mana_used"))+" mana/ca":"");
    panel.append(text);
  }
}

function relaySteps(){
  const box=$("relaySteps");
  box.replaceChildren("Tua tới kiện fill");
  const times=run.robots.flatMap((r,i)=>r.events.filter(e=>e[1]==="fill").map(e=>[e[0],i])).sort((a,b)=>a[0]-b[0]);
  if(!times.length)box.textContent="Ca này không có kiện fill hoàn tất.";
  for(const [index,[t,i]] of times.entries()){
    const button=document.createElement("button");
    button.textContent=(index+1)+" · "+bot(i)+" · T"+t;
    button.dataset.t=t;
    button.onclick=()=>seek(t);
    box.append(button);
  }
}

function setupEco(section,info){
  document.title="COSH · 5N · Năng lượng khi xoay";
  document.querySelector("h1").textContent="5N · Ba xe trong kho 120 × 60";
  $("size").disabled=true;
  $("relayFire").value="all";
  $("relayScope").options[0].textContent="250 seed chính";
  $("relayScope").options[1].textContent="30 seed 153000–153029";
  $("relayScope").add(new Option("30 seed kiểm tra độc lập","holdout"));
  section.querySelector("h2").textContent="Kho 120 × 60 · 5M → 5N";
  section.querySelector('a[href*="GIAI_PHAU"]').href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5n";
  $("relaySafety").insertAdjacentHTML("afterend",'<div id="driveCosts"></div>');
  $("learning").textContent="5N học tiếp từ 5M qua "+challenger.episodes+" ca ba xe. Chọn mốc "+challenger.selected+" theo sự cố, dự phòng và hiệu quả. Mạng phân công dùng 70 đầu vào, gồm chi phí xoay, pin còn lại và giá trị trên năng lượng.";
  info.textContent="5M được chạy lại với phí xoay như 5N. Bản 5M gốc vẫn có trong thanh điều hướng.";
  $("energyRules").textContent="Mỗi xe có 200 mana. Mỗi tick hoạt động tốn 1 mana. Đổi hướng khi di chuyển tốn thêm 0,5 mana cho 90° và 1 mana cho 180°. Bước đầu chưa có hướng. Đứng yên, nâng hàng và sạc giữ nguyên hướng. Một cổng sạc nạp tối đa "+chargeData.rate+" mana/tick.";
  $("auditNote").textContent="5M được chạy lại với cùng phí xoay. Cột pin ghi mức thấp nhất trên cả hai chế độ. Đường đi và lượng sạc có thể khác bản 5M gốc.";
  $("vehicles").insertAdjacentHTML("afterend",'<div id="steerTools"><button id="nextTurn">Tới lần xoay tiếp</button><span id="steerNow"></span></div>');
}

function driveCosts(pair){
  const box=$("driveCosts");
  box.replaceChildren();
  for(const m of [true,false]){
    const rows=pair(m),[a,b]=rows;
    const article=document.createElement("article");
    const heading=document.createElement("h3");
    heading.textContent=(m?"Lấy + fill":"Chỉ lấy")+" · "+signedJoint(b.mana-a.mana)+" mana/ca";
    article.append(heading);
    const peak=Math.max(1,a.mana,b.mana);
    for(const [i,r] of rows.entries()){
      const line=document.createElement("div"),track=document.createElement("span"),number=document.createElement("b");
      line.className="driveLine";
      for(const [cost,color] of [[r.mana-r.turn,trendColors[i]],[r.turn,"#c57719"]]){
        const part=document.createElement("i");
        part.style.width=(100*cost/peak)+"%";part.style.background=color;
        track.append(part);
      }
      number.textContent=format(r.mana);
      line.append(r.policy.split(" ")[0],track,number);article.append(line);
    }
    const note=document.createElement("p");
    note.textContent="Phần cam là phí xoay · "+format(a.turn)+" → "+format(b.turn)+" mana/ca. Ca dưới "+(stage5o?19:18)+" mana · "+a.low+" → "+b.low+".";
    article.append(note);box.append(article);
  }
}

function loadSteering(){
  const times=[];
  run.robots.forEach((r,i)=>{
    for(const [t,q,fee] of r.turns){
      times.push(t);
      events.push({t,i,kind:"turn",text:"Xoay "+q*90+"° · −"+format(fee)+" mana ngoài phí hoạt động"});
    }
  });
  times.sort((a,b)=>a-b);
  $("nextTurn").disabled=!times.length;
  $("nextTurn").onclick=()=>jump(times);
}

function showSteering(t){
  const fees=run.robots.flatMap(r=>r.turns).filter(([when])=>when<=t);
  const now=fees.filter(e=>e[0]===t).map(e=>e[1]*90+"°");
  $("steerNow").textContent="Phí xoay cả đội · "+format(fees.reduce((v,e)=>v+e[2],0))+" mana"+(now.length?" · T"+t+" · "+now.join(" / "):"");
}
