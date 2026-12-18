"use strict";
// All matched 5V cases start with a fire. The no-fire experiment remains in 5U.
function isDry(){return false;}

function setupPassage(section,info,guide){
  document.title="COSH · 5V · Dự báo lửa chặn lối về";
  document.querySelector("h1").textContent="5V · Ghép đơn trước khi lửa chặn lối về";
  section.querySelector("h2").textContent="Lửa gần cửa · 5U → 5V";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5v";
  guide.textContent="Cách 5V dự báo và chọn đơn ↗";
  $("learning").textContent="5V học tiếp ba mạng Double-DQN của 5U qua "+challenger.episodes+" ca. Chọn mốc "+challenger.selected+" qua kiểm định. Mạng phân công dùng 132 biến, gồm thời gian lửa tới lối về và giá trị đơn ghép trên mỗi bước đi thêm.";
  info.textContent="Mỗi chế độ có 20 ca phát lại từ bộ phát triển. Bảng độc lập so 5O, 5S, 5U và 5V trên cùng đơn hàng, năm người và diễn biến lửa.";
  $("sensor").insertAdjacentHTML("afterbegin",`
    <section id="passage" style="border-left:4px solid #006d72;background:#edf8f7;padding:12px;margin-bottom:12px;border-radius:6px">
      <div class="line"><strong>Thời gian còn dư trên lối về</strong>
        <div class="tools"><select id="watchRobot" aria-label="Xe cần xem dự báo">
          <option value="all">Xe còn ít thời gian nhất</option>
          <option value="0">R1</option><option value="1">R2</option><option value="2">R3</option>
        </select><button id="leastTime">Tới lúc ít dư nhất</button></div></div>
      <div id="passageRows" style="margin:9px 0;line-height:1.6;font-variant-numeric:tabular-nums"></div>
      <div id="arrivalTrack" hidden style="margin:10px 0 12px">
        <div style="position:relative;height:10px;border-radius:8px;background:#d3e3e4" aria-hidden="true">
          <span id="passageWindow" style="position:absolute;top:0;height:100%;background:#0b8980"></span>
          <span id="recordedFire" style="position:absolute;top:-4px;height:18px;border-left:3px solid #c34b16"></span>
        </div>
        <small id="arrivalNote"></small>
      </div>
      <small>Đường đứt màu xanh ngọc đi từ kệ về cửa. Vòng cam đánh dấu ô có thời gian dự phòng thấp nhất. Mỗi số là dự báo từ tick hiện tại. Xe có thể đổi lối khi gặp người hoặc khi lửa lan nhanh.</small>
      <details id="passageExample"><summary style="cursor:pointer;font-weight:600;margin:10px 0">Vì sao R3 bỏ điểm thứ ba ở seed 330009?</summary>
        <p>Ở tick 15, R3 đã lấy hai kiện trị giá 48 điểm. Xe dự kiến tới ô (2, 112) ở tick 28, trước lửa 12,2 tick. Lửa thực tế tới đúng tick 28. Xe kiểm tra lại và quay về ở tick 20, giao cả hai kiện ở tick 25.</p>
        <a href="?stage=5v&amp;mode=mixed&amp;seed=330009&amp;robot=2&amp;tick=15#passage">Xem dự báo của R3 ở tick 15 ↗</a>
      </details>
      <div class="line" style="margin-top:8px"><a href="#objectives">Đối chiếu bốn tầng ↓</a>
        <a href="charts.html#kiem-tra-5v">Biểu đồ độc lập ↗</a></div>
    </section>`);
  if(["0","1","2"].includes(query.get("robot")))$("watchRobot").value=query.get("robot");
  $("watchRobot").onchange=()=>{showPassage(tick());draw();};
  $("leastTime").onclick=()=>{
    const e=criticalPassage(run.deadlines);
    if(e)seek(e[0]);
  };
  if(location.hash==="#passage")window.addEventListener("load",()=>$("passage").scrollIntoView(),{once:true});
}

function forecastReport(panel){
  const title=document.createElement("h3");
  title.textContent="Kiểm tra dự báo sau khi chạy · "+learned.split(" ")[0];
  panel.append(title);
  for(const row of challenger.forecastAudit){
    const line=document.createElement("p");
    line.textContent=(row.mixed?"Lấy + fill":"Chỉ lấy")+" · "+row.predictions+" lần dự báo. Lửa tới ô đánh dấu sớm hơn dự báo "+row.early_fire+" lần. Nếu đi đúng lộ trình và thời điểm dự kiến, xe sẽ gặp lửa trên đường về "+row.blocked_path+" lần.";
    panel.append(line);
  }
  const note=document.createElement("small");
  note.textContent="Một chuyến có thể sinh nhiều dự báo. Đường dự kiến có thể bị chặn dù xe thực tế đã đổi đường hoặc quay về sớm. Dữ liệu lửa tương lai chỉ dùng để kiểm tra sau ca.";
  panel.append(note);
}

function criticalPassage(events){
  const choice=$("watchRobot").value;
  return events.filter(e=>choice==="all"||e[1]===Number(choice)).reduce((best,e)=>!best||e[4]-e[5]<best[4]-best[5]?e:best,null);
}
function showPassage(t){
  const events=run.deadlines||[],now=events.filter(e=>e[0]===t);
  $("leastTime").disabled=!criticalPassage(events);
  const rows=$("passageRows");
  rows.replaceChildren();
  if(!now.length)rows.textContent=!stage5w&&run.metrics.policy===fixed?"Đang xem 5U. Chọn 5V để xem dự báo tại cùng thời điểm.":
    events.length?"Không có xe đang làm việc tại kệ hoặc đang tới kệ ở tick này.":"Không có đơn được nhận trong ca này.";
  const focus=criticalPassage(now);
  $("arrivalTrack").hidden=!focus;
  if(now.length&&!focus)rows.textContent="Xe đang chọn không có dự báo ở tick này. ";
  if(focus){
    const [,id,,cell,eta,arrival]=focus;
    // Compare against the external timeline strictly for playback.
    const actual=waves.findIndex(frame=>frame.has(key(cell)));
    const delay=actual-t;
    const scale=100/Math.max(1,eta,arrival,delay);
    $("passageWindow").style.left=Math.min(eta,arrival)*scale+"%";
    $("passageWindow").style.width=Math.abs(eta-arrival)*scale+"%";
    $("recordedFire").hidden=actual<0;
    $("recordedFire").style.left=delay*scale+"%";
    const diff=delay-eta;
    $("arrivalNote").textContent=bot(id)+" · Đoạn xanh là thời gian dự phòng từ tick "+(t+arrival)+" đến "+format(t+eta)+". "+
      (actual<0?"Ô này chưa cháy khi kết thúc ca.":"Vạch cam là lúc ô này cháy trong bản phát lại, tick "+actual+
       (diff===0?", đúng dự báo.":(diff<0?", sớm hơn ":", muộn hơn ")+format(Math.abs(diff))+" tick so với dự báo."))+
      " Xe chỉ biết diễn biến lửa đến tick "+t+".";
  }
  for(const e of now){
    const [,id,,cell,fire,arrival]=e;
    const line=document.createElement("div");
    line.textContent=bot(id)+" · Ô ("+cell.join(", ")+") · Lửa tới sau "+format(fire)+" tick − xe tới sau "+arrival+" tick = "+format(fire-arrival)+" tick dự phòng";
    if(e===focus)line.style.cssText="font-weight:700;color:"+(fire-arrival<6?"#95380b":"#00635b");
    rows.append(line);
  }
}
function drawPassage(c,t){
  const e=criticalPassage((run.deadlines||[]).filter(e=>e[0]===t));
  if(!e)return;
  const [,,face,[y,x],,,,path]=e;
  c.save();
  c.strokeStyle="#007974";c.lineWidth=.24;c.setLineDash([.55,.22]);
  c.beginPath();c.moveTo(face[1]+.5,face[0]+.5);
  for(const [a,b] of path)c.lineTo(b+.5,a+.5);
  c.stroke();c.setLineDash([]);
  c.beginPath();c.arc(x+.5,y+.5,.78,0,Math.PI*2);
  c.strokeStyle="#ec5b10";c.stroke();c.restore();
}
