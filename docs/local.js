"use strict";
// The fire-free A/B runs never enter the four-policy fire benchmark.
function setupLocal(section,info,guide){
  document.title="COSH · 5U · Ghép đơn và phí xoay";
  document.querySelector("h1").textContent="5U · Ghép đơn và phí xoay";
  section.querySelector("h2").textContent="Lửa gần cửa · 5T → 5U";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5u";
  guide.textContent="Giải phẫu 5U và kết quả kiểm thử ↗";
  $("learning").textContent="5U học tiếp ba mạng từ 5T qua "+challenger.episodes+" ca. Mốc "+challenger.selected+" đạt điểm kiểm định cao nhất. Mạng phân công dùng 124 biến, gồm giá trị dự kiến trên mỗi bước đi thêm và thời gian dự phòng của chuỗi nhiệm vụ.";
  info.textContent="Bảng lửa gần cửa đối chiếu 5O, 5S, 5T và 5U với cùng đơn hàng, năm người và đám cháy. Ca thử công tắc không tính vào bảng này.";
  $("intro").insertAdjacentHTML("beforebegin",`
    <section id="turns" class="card pad" style="border-left:5px solid #087b68;margin:12px 0">
      <div class="line">
        <strong style="font:600 17px monospace" id="turnFormula"></strong>
        <div class="tools">
          <select id="turnScene" aria-label="Tình huống thử phí xoay">
            <option value="fire">Lửa gần cửa</option><option value="clear">Thử không có lửa</option>
          </select>
          <label><input id="turnToggle" type="checkbox" role="switch"> Tính t(n) khi tìm đường</label>
          <a href="#objectives">So sánh 4 tầng ↓</a>
        </div>
      </div>
      <p id="turnState" role="status" style="margin:8px 0;color:#075b52"></p>
      <small>g là chi phí đã đi và tránh người, h là số bước còn lại trên bản đồ tĩnh. t cộng 0,5 cho mỗi góc 90° tại ô xoay cách xe tối đa 3 bước theo hàng và cột. Xe tính lại sau mỗi bước. Xoay thực tế luôn trừ mana.</small>
      <div id="dryMetrics" hidden style="margin-top:10px"></div>
      <button id="firstSplit" hidden style="margin-top:8px">Tới bước đầu tiên khác nhau</button>
    </section>`);
  $("turnScene").value=query.get("scene")==="clear"?"clear":"fire";
  let preference=query.get("turn")!=="off";
  const refresh=()=>{
    const clear=isDry();
    $("turnToggle").checked=clear&&preference;
    $("turnToggle").disabled=!clear;
    $("turnFormula").textContent=$("turnToggle").checked?"f(n) = g(n) + h(n) + t(n)":"f(n) = g(n) + h(n)";
    $("turnState").textContent=clear?
      "5U · Seed "+turnDemo.seed+" · "+(preference?"Đang tính phí xoay trong bán kính 3 ô.":"Đã tắt phí xoay khi tìm đường.")+" Đổi công tắc để xem hai lượt chạy ở cùng tick.":
      "Có lửa · 5U tự tắt t(n) cho cả đội. Chọn “Thử không có lửa” để bật hoặc tắt thủ công.";
    for(const id of ["policy","seed","fire","budgetSummary","results"])$(id).hidden=clear;
    $("dryMetrics").hidden=$("firstSplit").hidden=!clear;
    if(clear){
      const {on,off}=turnDemo.settings;
      const at=on.robots[0].frames.findIndex((_,t)=>on.robots.some((r,i)=>key(r.frames[t][0])!==key(off.robots[i].frames[t][0])));
      $("firstSplit").disabled=at<0;
      $("firstSplit").onclick=()=>seek(at);
      const line=(r)=>"Giao "+r.delivered+" điểm · Fill "+r.fills+" · Xoay "+format(r.turn_cost)+" mana · Tổng "+format(r.mana_used)+" mana";
      $("dryMetrics").replaceChildren(...["on","off"].map(k=>{
        const el=document.createElement("div");
        el.style.cssText="padding:6px 9px;border-radius:6px;line-height:1.5";
        if((k==="on")===preference)el.style.background="#dcf4ec";
        el.textContent=(k==="on"?"Bật":"Tắt")+" · "+line(turnDemo.settings[k].metrics);
        return el;
      }));
    }
  };
  $("turnScene").onchange=()=>{refresh();load(0);};
  $("turnToggle").onchange=()=>{preference=$("turnToggle").checked;refresh();load(tick());};
  refresh();
  if(location.hash==="#turns")window.addEventListener("load",()=>$("turns").scrollIntoView(),{once:true});
}
function isDry(){return $("turnScene").value==="clear";}
