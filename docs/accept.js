"use strict";
function setupAccept(section,info,guide){
  document.title="COSH · 5X · Nhận và ghép đơn";
  document.querySelector("h1").textContent="5X · Nhận và ghép đơn";
  section.querySelector("h2").textContent="Lửa gần cửa · 5W → 5X";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5x";
  guide.textContent="Cách 5X chọn đơn và kiểm tra an toàn ↗";
  $("learning").textContent="5X học tiếp ba mạng Double-DQN từ 5W qua "+challenger.episodes+" ca. Mạng phân công nhận 148 biến. Chọn trọng số ở mốc "+challenger.selected+" qua kiểm định. Điểm Q kết hợp với giá trị đơn, chi phí đi thêm, nguy cơ lửa và thời gian chờ tránh người.";
  info.textContent="Mỗi chế độ có 20 ca phát lại từ bộ phát triển. Bảng độc lập so 5O, 5S, 5W và 5X trên cùng đơn hàng, năm người và diễn biến lửa.";
  $("passageExample").remove();
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5x";
  $("sensor").insertAdjacentHTML("afterbegin",`
    <section id="accept" style="border-left:4px solid #315b93;background:#edf4fe;padding:14px;margin-bottom:14px;border-radius:8px">
      <div class="line"><strong>Nhận đơn trước khi rời cửa</strong>
        <button id="nextAccept">Lần xuất xe kế tiếp</button></div>
      <div id="acceptNow" style="margin:12px 0;line-height:1.6"></div>
      <div class="line"><button id="nextChain">Đơn ghép kế tiếp</button>
        <button id="compareAccept">Đổi bản tại cùng tick</button>
        <a href="#objectives">Xem kết quả độc lập ↓</a></div>
      <details style="margin-top:10px"><summary style="cursor:pointer">Hai ca lấy kèm fill có kết quả trái ngược</summary>
        <p><a href="?stage=5x&amp;mode=mixed&amp;seed=370007&amp;tick=2&amp;robot=2#accept">370007 · R3 ghép đơn</a> rồi giao hai kiện ở tick 68. So với 5W, cả đội giao thêm 18 điểm, fill thêm một kiện và dùng ít hơn 8 mana.</p>
        <p><a href="?stage=5x&amp;mode=mixed&amp;seed=370005&amp;tick=0&amp;robot=0#accept">370005 · R1 về sau khi fill</a>. Cả đội dùng ít hơn 81 mana nhưng giao hụt 68 điểm và fill ít hơn một kiện. Đây là hai ví dụ phát triển, tách khỏi bảng độc lập.</p>
      </details>
      <details style="margin-top:10px"><summary style="cursor:pointer">Cách đọc điểm khả thi</summary>
        <p>Điểm = (biên thời gian − chờ dự kiến) / (6 + 0,22 × chi phí), giới hạn từ 0 đến 1. Với điểm ghép, xe tính thêm một tick chờ cho mỗi điểm lấy sau. Điểm cao hơn cho thấy nhiều thời gian dự phòng hơn. Đây là thang điểm, không phải xác suất.</p>
        <p>5X chỉ giữ chỗ cho việc đầu và kiểm tra lại sau từng điểm. Kết quả bên dưới được tính sau khi xe về cửa. Lấy hàng chỉ có điểm nếu giao trong chính chuyến đó.</p>
      </details>
    </section>`);
  const jump=filter=>{
    const events=(run.admissions||[]).filter(filter);
    const next=events.find(e=>e[0]>tick())||events[0];
    if(next){$("watchRobot").value=String(next[1]);seek(next[0]);showPassage(tick());}
  };
  $("nextAccept").onclick=()=>jump(e=>e[9]);
  $("nextChain").onclick=()=>jump(e=>e[3].length);
  $("compareAccept").onclick=()=>{
    const at=tick();
    $("policy").value=$("policy").value===learned?fixed:learned;
    load(at);
  };
  if(location.hash==="#accept")window.addEventListener("load",()=>$("accept")?.scrollIntoView(),{once:true});
}

function showAccept(t){
  const entries=run.admissions||[];
  const ref=run.metrics.policy===fixed;
  $("nextAccept").disabled=!entries.some(e=>e[9]);
  $("nextChain").disabled=!entries.some(e=>e[3].length);
  $("compareAccept").textContent="Xem "+(ref?learned:fixed).split(" ")[0]+" ở tick "+t;
  const box=$("acceptNow");
  box.replaceChildren();
  if(ref&&!stage5y){
    box.textContent="5W · "+(run.bundlesS||[]).filter(e=>e[0]===t).length+" kế hoạch ghép tại tick "+t+". Chuyển sang 5X để xem điểm khả thi.";
    return;
  }
  const last=entries.findLast(e=>e[0]<=t);
  if(!last){box.textContent="Chưa nhận đơn trong ca này.";return;}
  entries.forEach(([at,i,slot,tail,first,chain,delay,cost,value,launch],k)=>{
    if(at!==last[0])return;
    const [end,ok,complete]=run.outcomes[k];
    const status=!ok?"Chưa hoàn tất việc đầu":!tail.length?"Xong việc đầu":complete?"Xong cả chuỗi":"Xong việc đầu, đổi hoặc bỏ phần ghép";
    const card=document.createElement("div");
    card.style.cssText="border:1px solid #cddbec;border-radius:8px;background:white;padding:12px;margin-bottom:8px";
    card.innerHTML=`<strong>${bot(i)} · Tick ${at} · ${launch?"Từ cửa":"Trong chuyến"}</strong>
      <div>${[slot,...tail].map(p=>"("+p.join(", ")+")").join(" → ")}</div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,130px),1fr));gap:10px;margin:8px 0"></div>
      <small>Chờ dự kiến ${delay} tick · Chi phí ước tính ${format(cost)} mana · ${stage5aa?"Điểm khả thi quy đổi":"Giá trị sau điều chỉnh"} ${format(value)} điểm</small>
      <div style="color:${ok?"#096552":"#934119"}">Kết quả đến tick ${end} · ${status}</div>`;
    for(const [name,v] of [["Việc đầu",first],["Phần ghép",tail.length?chain:null]]){
      const item=document.createElement("div");
      item.innerHTML=v===null?"Không ghép thêm":name+" · <b>"+format(v)+" / 1</b><div style='height:6px;border-radius:6px;background:#dce7ed'><div style='height:100%;border-radius:6px;background:#167677;width:"+v*100+"%'></div></div>";
      card.children[2].append(item);
    }
    if(stage5aa)handoffCard(card,k,ref);
    else if(stage5z)chainCard(card,k,ref);
    else if(stage5y)probabilityCard(card,k,ref);
    box.append(card);
  });
}

function acceptReport(panel){
  const rate=(done,n)=>n?done+"/"+n+" ("+format(100*done/n)+"%)":"—";
  panel.insertAdjacentHTML("beforeend","<h3>Việc đầu hoàn tất trong cùng chuyến</h3>");
  for(const row of challenger.admissionAudit){
    const line=document.createElement("p");
    line.textContent=(row.mixed?"Lấy + fill":"Chỉ lấy")+" · "+rate(row.fulfilled,row.accepted)+" lần nhận đơn tại cửa. Điểm từ 0,8 trở lên đạt "+rate(row.high_done,row.high)+". Dưới 0,8 đạt "+rate(row.low_done,row.low)+".";
    panel.append(line);
  }
  panel.insertAdjacentHTML("beforeend","<small>Đếm theo lần nhận việc ở cửa. Xe có thể đổi việc hoặc phải chờ ở cửa trước khi di chuyển. Hai nhóm điểm dùng để kiểm tra dự báo sau ca.</small>");
  pairedTable(panel,acceptStats,"5X","5W");
}
