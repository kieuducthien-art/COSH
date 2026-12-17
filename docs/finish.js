"use strict";
function setupFinish(section,info,guide){
  document.title="COSH · 5W · Làm tiếp hay quay về?";
  document.querySelector("h1").textContent="5W · Làm tiếp hay quay về?";
  section.querySelector("h2").textContent="Lửa gần cửa · 5V → 5W";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5w";
  guide.textContent="Điều kiện giữ việc và kết quả 5W ↗";
  $("learning").textContent="5W học tiếp ba mạng Double-DQN của 5V qua "+challenger.episodes+" ca. Mạng phân công dùng 140 biến. Xe đánh giá thời gian phục vụ còn lại, lối thoát và giá trị hàng có thể giao trên mỗi bước tăng thêm. Chọn mốc "+challenger.selected+" qua kiểm định.";
  info.textContent="Phát lại 5V và 5W trên cùng 20 seed phát triển ở mỗi chế độ. Bảng độc lập so thêm 5O và 5S với cùng năm người, ba xe, lịch lửa và đơn hàng.";
  $("passageExample").remove();
  $("passage").querySelector('a[href="#objectives"]').textContent="So với 5V và kiểm tra lệnh thu ↓";
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5w";
  $("sensor").insertAdjacentHTML("afterbegin",`
    <section id="finish" style="border-left:4px solid #355a99;background:#edf3fd;padding:12px;margin-bottom:12px;border-radius:6px">
      <div class="line"><strong>Xét lại trước khi thu xe</strong><button id="nextFinish">Lần làm tiếp kế tiếp</button></div>
      <div id="finishNow" style="margin:9px 0;line-height:1.6"></div>
      <div class="line"><button id="nextRecall">Tới lệnh thu xe vì lửa</button>
      <button id="compareFinish">Đổi bản ở cùng tick</button>
      <a id="finishSample">Xem ví dụ làm tiếp ↗</a></div>
      <small>5W kiểm tra đường tới kệ, thời gian nâng và đường về với giả định chờ thêm hai tick. Mỗi lần cho phép tiếp tục chỉ có hiệu lực tới bước kế tiếp. Thông tin hoàn tất lấy từ nhật ký sau ca.</small>
    </section>`);
  $("finish").insertAdjacentHTML("beforeend",'<div style="margin-top:8px"><a href="?stage=5w&amp;subset=holdout#finishCase">So R1 ở seed độc lập 370078 ↓</a></div>');
  const jump=events=>{
    const next=events.find(e=>e[0]>tick())||events[0];
    if(next){$("watchRobot").value=String(next[1]);seek(next[0]);showPassage(tick());}
  };
  $("compareFinish").onclick=()=>{
    const at=tick();
    $("policy").value=$("policy").value===learned?fixed:learned;
    load(at);
  };
  $("nextFinish").onclick=()=>jump(run.extensions||[]);
  $("nextRecall").onclick=()=>jump(run.fireRecalls||[]);
  const candidates=Object.values(challenger.runs).flatMap(r=>(r.extensions||[]).map(e=>[r,e]));
  const sample=candidates.find(([r,e])=>finishResult(r,e).success)||candidates[0];
  $("finishSample").hidden=!sample;
  if(sample){
    const [r,[t,i]]=sample;
    $("finishSample").href="?"+new URLSearchParams({stage:"5w",mode:chargeData.mixed?"mixed":"pick",seed:r.metrics.seed,robot:i,tick:t})+"#finish";
  }
  if(location.hash==="#finishCase")window.addEventListener("load",()=>$("finishCase")?.scrollIntoView(),{once:true});
  if(location.hash==="#finish")window.addEventListener("load",()=>$("finish").scrollIntoView(),{once:true});
}

function finishResult(r,[t,i,slot]){
  const robot=r.robots[i];
  const end=robot.frames.findIndex((f,k)=>k>t&&["queue","drop","charge","plug_wait","off","empty","burn"].includes(f[1]));
  const e=robot.events.find(([at,kind,p])=>at>t&&(end<0||at<=end)&&["pick","fill"].includes(kind)&&key(slot)===key(p));
  if(!e)return {success:false,note:"Không hoàn tất việc này trong chuyến."};
  if(e[1]==="fill")return {success:true,note:"Đã fill ở tick "+e[0]+"."};
  if(end>=0&&robot.frames[end][1]==="drop")return {success:true,note:"Đã lấy ở tick "+e[0]+" và giao ở tick "+end+"."};
  return {success:false,note:"Đã lấy nhưng chưa giao trong chuyến."};
}

function showFinish(t){
  const kept=run.extensions||[],recalls=run.fireRecalls||[];
  const now=kept.filter(e=>e[0]===t);
  $("compareFinish").textContent="Xem "+(run.metrics.policy===fixed?"5W":"5V")+" ở tick "+t;
  $("nextFinish").disabled=!kept.length;
  $("nextRecall").disabled=!recalls.length;
  const body=$("finishNow");
  body.replaceChildren();
  for(const e of now){
    const [,i,slot,work,margin]=e;
    const line=document.createElement("div");
    line.textContent=bot(i)+" · Tiếp tục tại kệ ("+slot.join(", ")+"). Còn "+work+" tick tới khi làm xong, dư "+format(margin)+" tick sau khi xét chờ. "+finishResult(run,e).note;
    body.append(line);
  }
  for(const [,i] of recalls.filter(e=>e[0]===t)){
    const row=document.createElement("div");
    row.textContent=bot(i)+" · Thu xe vì lửa ở tick "+t+".";
    row.style.color="#91340b";body.append(row);
  }
  if(!body.childElementCount)body.textContent=run.metrics.policy.slice(0,2)+" · "+recalls.length+" lệnh thu vì lửa trong ca. "+
    (run.metrics.policy===fixed?"Chọn 5W để xem các lần xét lại.":kept.length+" lần được làm tiếp, có thể lặp trên cùng một việc.");
}

function finishReport(panel){
  const head=document.createElement("h3");
  head.textContent="Thu xe vì lửa và kết quả sau khi xét lại";
  panel.append(head);
  for(const row of challenger.finishAudit){
    const line=document.createElement("p");
    line.textContent=(row.mixed?"Lấy + fill":"Chỉ lấy")+" · Lệnh thu xe 5V → 5W từ "+row.recalls_5v+" đến "+row.recalls+". Trong "+row.retained+" việc được làm tiếp, "+row.served+" việc xong tại kệ và "+row.productive+" việc đã fill hoặc giao về cửa.";
    panel.append(line);
  }
  const note=document.createElement("small");
  note.textContent="Đếm một lần cho mỗi cặp xe và ngăn kệ. Chỉ tính hàng giao trong chính chuyến đó. Số lệnh thu có thể thay đổi do hai bản chọn đơn khác nhau.";
  panel.append(note);
  const sample=document.createElement("div");
  sample.innerHTML=`<h3>Chênh lệch trung bình mỗi ca · 5W so với 5V</h3>
    <div class="flowTable" tabindex="0"><table><thead><tr><th>Chỉ số</th><th>Chỉ lấy</th><th>Lấy + fill</th><th>Hai chế độ</th></tr></thead><tbody></tbody></table></div>
    <small>Mỗi ô ghi mức thay đổi và khoảng bootstrap 95% trong ngoặc. Lấy mẫu lại 10.000 lần theo seed, giữ hai chế độ cùng nhau. Với mana và tay không, giảm là tốt hơn. Khoảng chứa 0 cho thấy chiều thay đổi chưa rõ trên bộ mẫu này. Các khoảng được tính riêng cho từng chỉ số.</small>
    <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5w_paired.csv">Xem bảng ghép cặp với 5O, 5S và 5V ↗</a>`;
  const fmt=n=>(n>0?"+":"")+n.toLocaleString("vi-VN",{maximumFractionDigits:3});
  for(const [k,name] of Object.entries({delivered:"Giao",fills:"Kiện fill",empty_returns:"Tay không",mana_used:"Mana",total:"Điểm tổng"})){
    const tr=sample.querySelector("tbody").insertRow();
    tr.insertCell().textContent=name;
    for(const mode of ["pick","mixed","both"]){
      const entry=finishStats.find(r=>r.mode===mode&&r.metric===k&&r.reference==="5V");
      tr.insertCell().textContent=entry?fmt(entry.delta)+" ("+fmt(entry.lo)+" đến "+fmt(entry.hi)+")":"—";
    }
  }
  panel.append(sample);
  finishTimeline(panel);
}

// A separate timeline so the independent example never enters the main replay totals.
function finishTimeline(panel){
  const data=finishExample;
  const box=document.createElement("section");
  box.id="finishCase";
  box.style.cssText="border:1px solid #c7d7e2;border-radius:12px;padding:16px;margin-top:16px;background:#f6fafc;scroll-margin-top:12px";
  box.innerHTML=`<b style="color:#23648b">SEED ${data.seed} · LẤY + FILL · R${data.robot+1}</b>
    <h3>Thêm 34 điểm hàng khi làm tiếp ở tick 37</h3>
    <p>Đây là một trong bốn việc 5W giữ lại trên bộ độc lập và là việc duy nhất hoàn tất. Hai xe trong bảng là cùng R1 ở hai lượt chạy. Kéo thanh thời gian để xem lúc quyết định, lúc lấy hàng và khi về cửa.</p>
    <div id="caseRows" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px"></div>
    <div class="line" style="gap:10px;margin:14px 0"><b id="caseTick"></b>
      <input type="range" min="0" max="${data.end}" value="${data.start}" id="caseSlider" aria-label="Tick so sánh R1" style="flex:1;min-width:100px"></div>
    <div class="tools" id="caseSteps"><button data-t="16">16 · Fill</button><button data-t="37">37 · Quyết định</button><button data-t="43">43 · Lấy</button><button data-t="80">80 · Giao</button></div>
    <p>Toàn đội giao 57 → 91 điểm, cùng fill 2 kiện, dùng 160 → 171 mana. Ví dụ được chọn sau khi đánh giá và có thanh thời gian riêng.</p>`;
  panel.append(box);
  const findCase=id=>box.querySelector("#"+id);
  const slider=findCase("caseSlider");
  const render=()=>{
    const t=Number(slider.value);
    findCase("caseTick").textContent="Tick "+t+" / "+data.end;
    findCase("caseRows").replaceChildren(...data.tracks.map((track,i)=>{
      const [p,phase,cargo,delivered]=track.frames[t];
      const decision=track.recalls.some(([at,id])=>at===t&&id===data.robot)?"Thu xe vì lửa":
        track.extensions.some(([at,id])=>at===t&&id===data.robot)?"Làm tiếp tại kệ":phases[phase]?.[0]||phase;
      const card=document.createElement("div");
      card.style.cssText="background:white;border-radius:8px;padding:12px;line-height:1.7;border-top:4px solid "+(i?"#007967":"#426891");
      card.innerHTML=`<strong>${track.label} · ${decision}</strong><br>${p?"Ô ("+p.join(", ")+")":"Ngoài sàn"} · ${format(track.energy[t])} mana<br>Trên xe ${cargo} · Đã giao ${delivered} điểm`;
      return card;
    }));
  };
  slider.oninput=render;
  for(const b of findCase("caseSteps").children)b.onclick=()=>{slider.value=b.dataset.t;render();};
  render();
}
