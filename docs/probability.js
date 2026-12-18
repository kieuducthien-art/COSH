"use strict";

function setupProbability(section,info,guide){
  setupAccept(section,info,guide);
  document.title="COSH · 5Y · Xác suất hoàn thành đơn";
  document.querySelector("h1").textContent="5Y · Xác suất hoàn thành đơn";
  section.querySelector("h2").textContent="Lửa gần cửa · 5X → 5Y";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5y";
  guide.textContent="Mô hình dự báo và phân công 5Y ↗";
  $("learning").textContent="5Y học xác suất từ 1.315 việc do 5X nhận. Ba mạng Double-DQN học tiếp qua "+challenger.episodes+" ca và dùng mốc "+challenger.selected+". Mạng phân công dùng 156 biến. Đội xem xét tối đa ba việc đầu, trừ điểm nếu các chuỗi dự định ghé cùng kệ.";
  info.textContent="Tua cùng tick để so 5X và 5Y. Mỗi chế độ có 20 ca phát lại từ bộ phát triển. Bảng độc lập so bốn phiên bản trên cùng đơn hàng, lửa và năm người.";
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5y";
  const panel=$("accept");
  panel.querySelector("details").remove();
  panel.querySelector("strong").textContent="Dự báo trước khi nhận việc";
  panel.id="probability";
  panel.insertAdjacentHTML("beforeend",`
    <details><summary style="cursor:pointer">Xác suất và điểm khả thi khác nhau thế nào?</summary>
      <p>Mạng 18 → 12 → 1 học từ các quyết định trong quá khứ. Xác suất dự báo chỉ áp dụng cho việc đầu. Một đơn lấy phải giao về cửa trong chuyến, một đơn fill phải được đặt đúng ngăn. Điểm khả thi bên dưới chỉ đo thời gian dự phòng.</p>
      <p>Mỗi tick chỉ có một xe được rời cửa. Giá trị cho đồng đội là điểm của các đơn khác có thể phối hợp, sau khi trừ phần trùng lặp. Hai xe còn lại sẽ kiểm tra lại trước khi nhận đơn.</p>
      <p><a href="?stage=5y&amp;mode=mixed&amp;seed=390003&amp;tick=17&amp;robot=2#probability">390003 · R3 ghép đơn</a>. Ở tick 17, xác suất hoàn thành việc đầu là 81,77%. Xe hoàn tất cả chuỗi ở tick 82. Cả đội giao thêm 38 điểm với 4 mana tăng thêm so với 5X.</p>
      <p><a href="?stage=5y&amp;mode=mixed&amp;seed=390009&amp;tick=2&amp;robot=2#probability">390009 · R3 nhận việc rủi ro</a>. Xe nhận việc với xác suất 34,97% rồi kết thúc chuyến ở tick 8 mà chưa hoàn tất. Đội giao ít hơn 5X 33 điểm và tiết kiệm 7 mana. Hai ví dụ thuộc bộ phát triển.</p>
      <a href="?stage=5y&amp;subset=holdout#calibration">So dự báo với kết quả quan sát ↓</a>
    </details>`);
  if(["#probability","#calibration"].includes(location.hash)){
    window.addEventListener("load",()=>$(location.hash.slice(1))?.scrollIntoView(),{once:true});
  }
}

function showProbability(t){
  showAccept(t);
}

function probabilityCard(card,k,ref){
  const box=document.createElement("div");
  box.style.cssText="padding:10px 0;line-height:1.6";
  if(ref){
    box.textContent="5X chỉ có điểm khả thi. Chuyển sang 5Y để xem xác suất nếu xe nhận việc.";
  }else{
    const [,,,p,support,free]=run.probabilities[k];
    const pct=format(p*100)+"%";
    box.innerHTML=`<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
      <b style="font-size:24px;color:#15538a">${pct}</b><span>khả năng hoàn thành việc đầu</span></div>
      <div style="background:#e0eaf4;height:9px;border-radius:6px;margin:5px 0"><div style="background:#2564a4;height:100%;width:${p*100}%;border-radius:6px"></div></div>
      <small>${free>1?"Xét thêm tối đa "+(free-1)+" xe · Điểm cho đồng đội "+format(support):"Xét riêng việc của xe này"}</small>`;
  }
  card.children[1].after(box);
}

function probabilityReport(panel,rowsByMode=probabilityCalibration,stats=probabilityStats){
  const section=document.createElement("section");
  section.id="calibration";
  section.style.cssText="margin-top:20px;padding:16px;border:1px solid #bed5d9;background:#f5fafb;border-radius:12px";
  section.innerHTML=`<h3>Xác suất dự báo và tỷ lệ hoàn tất thực tế</h3>
    <div class="line"><label>Chế độ <select aria-label="Chế độ kiểm tra xác suất"><option value="all">Cả hai</option><option value="pick">Chỉ lấy</option><option value="mixed">Lấy + fill</option></select></label>
    <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5y_predictions.csv">Dữ liệu từng việc ↗</a></div>
    <p aria-live="polite"></p>
    <div style="margin:12px 0"><b style="color:#285b99">■ Dự báo</b> · <b style="color:#007465">■ Thực tế</b></div>
    <div class="bands"></div>
    <p>Điểm Brier là trung bình bình phương sai số giữa xác suất dự báo và kết quả 0 hoặc 1. Càng gần 0 càng tốt. Mốc cố định dùng tỷ lệ thành công của bộ học. Điểm 5X được tính trên cùng những việc 5Y nhận để tham khảo.</p>
    <small>Mỗi mẫu là một lần nhận việc tại cửa hoặc trong chuyến. Không tính các đơn bị từ chối. Mỗi nhóm gồm cận dưới và không gồm cận trên, riêng nhóm cuối gồm cả 100%. Nhóm ít mẫu có thể dao động mạnh.</small>`;
  if(stage5z){
    section.querySelector("h3").textContent="Xác suất dự báo và tỷ lệ hoàn thành cả chuỗi";
    const link=section.querySelector("a");
    link.href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5z_predictions.csv";
    link.textContent="Tải dữ liệu từng quyết định ↗";
    section.querySelectorAll("p")[1].textContent="Brier là sai số bình phương trung bình, càng thấp càng tốt. Hai mốc so sánh nhân xác suất việc đầu với tỷ lệ hoàn thành phần ghép trong bộ học hoặc với điểm khả thi phần ghép.";
    section.querySelector("small").textContent="Chỉ tính chuỗi đã nhận có ít nhất hai việc. Mỗi lần lập lại kế hoạch là một mẫu. Khoảng gồm cận dưới và loại cận trên, trừ 100%. Nhóm ít mẫu dễ dao động.";
  }
  const select=section.querySelector("select");
  const fmt=v=>v.toLocaleString("vi-VN",{maximumFractionDigits:3});
  function render(){
    const rows=rowsByMode.filter(r=>r.mode===select.value);
    const summary=rows.find(r=>r.band===-1);
    section.querySelector("p").textContent=summary.done+"/"+summary.count+(stage5z?" chuỗi hoàn tất. Điểm Brier của 5Z là ":" việc hoàn tất. Điểm Brier của 5Y là ")+fmt(summary.brier)+(stage5z?", mốc tỷ lệ học ":", mốc cố định ")+fmt(summary.constant)+", chỉ số khả thi "+fmt(summary.raw)+".";
    const list=section.querySelector(".bands");
    list.replaceChildren();
    for(let b=0;b<5;b++){
      const r=rows.find(r=>r.band===b);
      const row=document.createElement("div");
      row.style.cssText="border-top:1px solid #d0dee2;padding:9px 0";
      row.textContent=(20*b)+"–"+(20*b+20)+"% · "+(r?r.count+" việc":"Không có mẫu");
      if(r)for(const [name,v,color] of [["Dự báo",r.predicted,"#285b99"],["Thực tế",r.observed,"#007465"]]){
        row.insertAdjacentHTML("beforeend",`<div style="display:flex;align-items:center;gap:10px;margin:4px 0">
          <small style="width:58px">${name}</small>
          <div style="flex:1;height:10px;background:#e2ebed;border-radius:4px"><div style="height:100%;border-radius:4px;background:${color};width:${100*v}%"></div></div>
          <b style="width:72px;text-align:right;color:${color}">${format(100*v)}%</b></div>`);
      }
      list.append(row);
    }
  }
  select.onchange=render;
  render();
  panel.append(section);
  pairedTable(panel,stats,stage5z?"5Z":"5Y",stage5z?"5Y":"5X");
}
