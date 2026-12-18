"use strict";
function setupCascade(panel,section,info,guide){
  document.title="COSH · 5AC · Lửa dây chuyền";
  document.querySelector("h1").textContent="5AC · Tăng tốc trước khi lửa chặn đường về";
  section.querySelector("h2").textContent="Lửa cách cửa 13–18 ô · 5AB → 5AC";
  guide.href="bao-cao-5ac.pdf";
  guide.textContent="Báo cáo tổng kết PDF ↗";
  $("learning").textContent="Ba mạng Double-DQN học tiếp từ 5AB qua "+challenger.episodes+" ca. Mốc chọn "+challenger.selected+" · 188 biến phân công. Mỗi lượt xuất xe xét đường về, chi phí và cụm hàng có thể bùng cháy.";
  info.textContent="20 seed phát lại mỗi chế độ, tách khỏi 100 seed kiểm tra độc lập. Cùng hiện trường, 5AB chạy ở tốc độ thường.";
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5ac";
  panel.querySelector('a[href*="subset"]').href="?stage=5ac&subset=holdout#partial";
  $("floor").insertAdjacentHTML("afterend",`<section id="cascade" style="background:#fff7ec;color:#3c3023;border:1px solid #ebc390;border-radius:10px;padding:12px;line-height:1.5">
    <strong>Hàng dễ cháy · Khoảng cách Manhattan</strong>
    <p style="margin:5px 0">Ô vàng có dấu ! là kệ nguy hiểm. Lửa trong 1 ô kích hoạt vùng 2 ô. Kệ khác có thể bùng ngay trong cùng tick.</p>
    <div class="line"><button id="nextBlast">Tới lúc bùng cháy</button><button id="nextBoost">Xem xe tăng tốc</button>
      <a href="#handoff">Chuyển việc ↓</a> · <a href="cadence.html">Phát song song 5AB và 5AC.2</a> · <a href="bao-cao-5ac.pdf">Báo cáo PDF</a></div>
    <div id="blastNow" style="margin:8px 0;font-weight:600"></div>
    <div id="boostNow" style="color:#075a68"></div>
    <small>1,5× khi đường trống · 1 ô rồi 2 ô trong hai tick · tick đi 2 ô tốn 2 mana, cộng phí xoay.</small>
  </section>`);
  function jump(list){
    const e=list.find(e=>e[0]>tick())||list[0];
    if(e)seek(e[0]);
  }
  $("nextBlast").onclick=()=>jump(scenario.blasts);
  $("nextBoost").onclick=()=>jump(run.sprints||[]);
  if(location.hash==="#cascade")window.addEventListener("load",()=>$("cascade").scrollIntoView({block:"center"}),{once:true});
}
function showCascade(t){
  const flames=scenario.blasts,fast=run.sprints||[];
  $("nextBlast").disabled=!flames.length;
  $("nextBoost").disabled=!fast.length;
  const now=flames.filter(e=>e[0]===t),done=flames.filter(e=>e[0]<=t);
  $("blastNow").textContent="Tick "+t+" · "+done.length+"/"+scenario.goods.length+" kệ đã bùng cháy"+(now.length?" · "+now.map(e=>"Đợt "+(e[1]+1)+" ("+e[2].join(", ")+")").join(" → "):"");
  const active=fast.filter(e=>e[0]===t);
  $("boostNow").textContent=active.length?active.map(([at,i,mid,end])=>bot(i)+" ×1,5 · qua ("+mid.join(", ")+") tới ("+end.join(", ")+") · 2 mana di chuyển").join(" / "):fast.filter(e=>e[0]<=t).length+" tick tăng tốc đã thực hiện";
}
function drawHazards(c,t,s,rect,text){
  for(const [y,x] of scenario.goods){
    if(waves[t].has(key([y,x])))continue;
    rect(x,y,1,1,"#ffca37");text("!",x+.5,y+.53,.85,"#5a2900");
  }
  for(const [at,depth,center,cells] of scenario.blasts){
    if(at!==t)continue;
    c.strokeStyle=depth?"#811475":"#9f270d";c.lineWidth=.09;
    for(const [y,x] of cells)c.strokeRect(x+.05,y+.05,.9,.9);
    text(String(depth+1),center[1]+.5,center[0]+.5,.85,"#10132f");
  }
  for(const [at,,[y,x]] of run.sprints||[])if(at===t)rect(x+.15,y+.15,.7,.7,"#04a9be");
}
