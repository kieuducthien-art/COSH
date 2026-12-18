"use strict";
function setupHandoff(section,info,guide){
  setupAccept(section,info,guide);
  document.title="COSH · 5AA · Chuyển giao nhiệm vụ";
  document.querySelector("h1").textContent="5AA · Hoàn thành từng phần và chuyển giao";
  section.querySelector("h2").textContent="Lửa gần cửa · 5Z → 5AA";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5aa";
  guide.textContent="Xem thuật toán và kết quả 5AA ↗";
  $("learning").textContent="Ba mạng Double-DQN học tiếp "+challenger.episodes+" ca từ 5Z, chọn mốc "+challenger.selected+". Mạng phân công dùng 172 biến. Mỗi xe cân nhắc điểm có thể giao ngay cả khi không ghé được kệ cuối.";
  info.textContent="Tua cùng tick để so 5Z và 5AA. Hai mươi ca phát triển mỗi chế độ dùng để phát lại. Bảng độc lập so bốn chính sách trên cùng đơn, lửa và năm người.";
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5aa";
  const panel=$("accept");
  panel.id="handoff";
  panel.querySelectorAll("details").forEach(d=>d.remove());
  panel.querySelector("strong").textContent="Giao việc giữa ba xe";
  $("acceptNow").insertAdjacentHTML("beforebegin",`
    <div class="line" style="margin-top:10px"><button id="nextTransfer">Lần chuyển việc tiếp theo</button>
      <a href="?stage=5aa&amp;subset=holdout#partial">So sánh chuỗi và việc chuyển giao ↓</a></div>
    <div id="handoffTimeline" style="margin-top:10px"></div>
    <div id="transferNow" style="margin:10px 0;border-left:4px solid #00796b;background:#f6fffc;padding:10px 14px;line-height:1.6"></div>`);
  panel.insertAdjacentHTML("beforeend",`
    <p>Ca phát triển · <a href="?stage=5aa&amp;mode=mixed&amp;seed=470000&amp;tick=11&amp;robot=1#handoff">R2 nhận từ R1</a> · <a href="?stage=5aa&amp;mode=mixed&amp;seed=470015&amp;tick=25&amp;robot=0#handoff">Một kiện chuyển hai lần</a></p>
    <details style="margin-top:12px"><summary style="cursor:pointer">Xe nhận việc nào và tính điểm khi nào?</summary>
      <p>Xe có thể nhận một điểm lấy hàng chưa thực hiện trong kế hoạch của đồng đội hoặc một việc lấy mà xe khác đã bỏ. Không chuyển hàng đang ở trên xe. Xe nhận phải đủ pin và có lối về. Chỉ cộng giá trị lấy hàng lúc giao tại cửa.</p>
      <p>Điểm kỳ vọng là tổng giá trị từng việc nhân với xác suất làm đến việc đó. Với chuỗi ba việc, xác suất làm được hai việc đầu được ước lượng bằng căn bậc hai của tích xác suất việc đầu và xác suất cả chuỗi. Đây là phép nội suy. Các thanh khả thi đo thời gian dự phòng.</p>
    </details>`);
  $("nextTransfer").onclick=()=>{
    const list=run.handoffs||[];
    const e=list.find(h=>h[0]>tick())||list[0];
    if(e){$("watchRobot").value=String(e[2]);seek(e[0]);showPassage(tick());}
  };
  if(["#handoff","#partial"].includes(location.hash))window.addEventListener("load",()=>$(location.hash.slice(1))?.scrollIntoView(),{once:true});
}
function showHandoff(t){
  showAccept(t);
  const list=run.handoffs||[], box=$("transferNow");
  const track=$("handoffTimeline");
  if(track.currentRun!==run){
    track.currentRun=run;
    track.replaceChildren();
    const limit=Math.max(1,...list.map(e=>e[6]));
    if(list.length){
      track.innerHTML="<small>Chọn một hàng để xem lúc nhận việc · Chiều dài thanh tính từ lúc chuyển đến cuối chuyến · Tick 0–"+limit+"</small>";
      for(const [at,from,to,slot,since,reason,end,points] of list){
        const jump=document.createElement("button");
        jump.style.cssText="display:grid;align-items:center;grid-template-columns:74px 1fr 70px;gap:6px;width:100%;padding:7px 6px;background:white;border:1px solid #b8ced7;color:#123b52;margin-top:5px;font-size:13px";
        jump.dataset.tick=at;
        jump.innerHTML=`<b>${bot(from)} → ${bot(to)}</b><span style="display:block;background:#e2e9f1;border-radius:4px"><span style="display:block;height:10px;border-radius:4px;background:${points?"#047765":"#b66126"};margin-left:${at/limit*100}%;width:${(end-at)/limit*100}%"></span></span><span>${at} – ${end}</span>`;
        jump.title="Ngăn ("+slot.join(", ")+") · "+points+" điểm giao";
        jump.onclick=()=>{$("watchRobot").value=String(to);seek(at);showPassage(tick());};
        track.append(jump);
      }
      track.insertAdjacentHTML("beforeend","<small>🟢 Đã giao · 🟠 Không giao được trong chuyến nhận việc</small>");
    }
  }
  for(const btn of track.querySelectorAll("button"))btn.style.borderColor=+btn.dataset.tick===t?"#047765":"#b8ced7";
  $("nextTransfer").disabled=!list.length;
  box.replaceChildren();
  if(!list.length){
    box.textContent=run.metrics.policy===fixed?"5Z không chuyển giao qua bảng việc chung.":"Ca này không có việc được chuyển giữa các xe.";
    return;
  }
  const last=list.findLast(h=>h[0]<=t);
  if(!last){box.textContent="Chưa chuyển việc. Lần đầu ở tick "+list[0][0]+".";return;}
  for(const [at,from,to,slot,since,reason,end,points] of list.filter(h=>h[0]===last[0]||h[6]===t)){
    const label=reason==="tail"?"Điểm dự kiến ghép":"Việc đã bỏ";
    const result=t<end?"Đang thực hiện":points?"Đã giao "+points+" điểm":"Không giao được kiện này";
    box.insertAdjacentHTML("beforeend",`<div><b>Tick ${at} · ${bot(from)} → ${bot(to)}</b> · Ngăn (${slot.join(", ")})<br>${label} từ tick ${since} · ${result} <button data-end="${end}" data-robot="${to}">Tới cuối chuyến · ${end}</button></div>`);
  }
  for(const b of box.querySelectorAll("button"))b.onclick=()=>{$("watchRobot").value=b.dataset.robot;seek(+b.dataset.end);showPassage(tick());};
}
function handoffCard(card,k,ref){
  chainCard(card,k,false);
  const [n,value]=run.prefixes[k];
  const length=1+run.admissions[k][3].length;
  const [,,,,,,,,second,estimate]=run.probabilities[k];
  const box=document.createElement("div");
  box.style.cssText="padding:9px 12px;margin-top:8px;background:#edf7f4;border-radius:6px";
  box.textContent=(ref?"5Z":("5AA · Kỳ vọng "+format(estimate)+" điểm"+(length===3?" · Xong hai việc đầu "+format(second*100)+"%":"")))+" · Kết quả cuối chuyến "+n+"/"+length+" việc đúng thứ tự, "+value+" điểm.";
  card.append(box);
}
function handoffReport(panel){
  const el=document.createElement("section");
  el.id="partial";
  el.style.cssText="padding:14px;margin-top:16px;background:#f3f9f9;border:1px solid #c5dcdf;border-radius:10px";
  el.innerHTML=`<h3>Hoàn thành từng phần và chuyển giao</h3>
    <div class="line"><label>Chế độ <select aria-label="Chế độ kiểm tra chuyển giao"><option value="all">Cả hai</option><option value="pick">Chỉ lấy</option><option value="mixed">Lấy + fill</option></select></label>
    <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5aa_transfers.csv">Xem từng lượt chuyển ↗</a></div>
    <div id="transferTotals" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,155px),1fr));gap:10px;margin:12px 0"></div>
    <div class="flowTable" tabindex="0"><table><thead><tr><th>Phiên bản</th><th>Độ dài</th><th>Nhận</th><th>Chưa xong việc đầu</th><th>Xong một phần</th><th>Xong hết</th></tr></thead><tbody></tbody></table></div>
    <details style="margin-top:12px"><summary style="cursor:pointer">Chuyển việc giúp tăng sản lượng đến đâu?</summary>
      <p>Ở 200 ca phát triển, khi bật bảng chuyển việc, đội dùng ít hơn 41 mana và giảm một chuyến tay không. Điểm giao giảm 33 và số kiện fill giữ nguyên. Thử nghiệm dùng cùng bộ trọng số và cấu hình ở cả hai lần chạy.</p>
      <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5aa_no_handoff.csv">Dữ liệu khi tắt bảng ↗</a>
    </details>
    <p>Mỗi kế hoạch có ít nhất hai việc. Đếm liên tiếp từ điểm đầu tới điểm đầu tiên bị bỏ. Xe nhận có thể ghép việc ngay trong chuyến đang đi. Hàng chuyển giao đã nằm trong giá trị giao của đội.</p>`;
  const select=el.querySelector("select");
  function render(){
    const mode=select.value;
    const d=handoffCounts.find(r=>r.mode===mode);
    const totals=el.querySelector("#transferTotals");
    totals.replaceChildren();
    for(const [name,n] of [["Lượt chuyển",d.transfers],["Giao thành công",d.fulfilled],["Giá trị đã giao",d.recovered]]){
      totals.insertAdjacentHTML("beforeend",`<div style="padding:12px;background:white;border-radius:8px">${name}<b style="display:block;font-size:23px;color:#006d61">${n}</b></div>`);
    }
    const tbody=el.querySelector("tbody");
    tbody.replaceChildren();
    for(const len of [0,2,3])for(const a of handoffComparison.filter(r=>r.mode===mode&&r.length===len)){
      const tr=tbody.insertRow();
      if(!len)tr.style.fontWeight="700";
      for(const v of [a.policy,len?len+" việc":"Tất cả",a.plans,a.plans-a.first,a.partial,a.complete])tr.insertCell().textContent=v;
    }
  }
  select.onchange=render;
  render();
  panel.append(el);
  pairedTable(panel,handoffStats,"5AA","5Z");
}
