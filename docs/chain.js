"use strict";

function setupChain(section,info,guide){
  setupAccept(section,info,guide);
  document.title="COSH · 5Z · Xác suất hoàn thành chuỗi";
  document.querySelector("h1").textContent="5Z · Xác suất hoàn thành chuỗi";
  section.querySelector("h2").textContent="Lửa gần cửa · 5Y → 5Z";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5z";
  guide.textContent="Mô hình xác suất chuỗi và phân công 5Z ↗";
  $("learning").textContent="5Z học từ những chuyến 5Y làm xong việc đầu. Ba mạng Double-DQN học tiếp qua "+challenger.episodes+" ca, chọn mốc "+challenger.selected+". Mạng phân công dùng 164 biến, gồm xác suất hoàn thành cả chuỗi và giá trị các đơn còn lại cho hai xe khác.";
  info.textContent="So 5Y và 5Z ở cùng tick. Mỗi chế độ có 20 ca phát lại từ bộ phát triển. Bảng độc lập dùng cùng lịch lửa, năm người và tồn kho cho cả bốn phiên bản.";
  $("passage").querySelector('a[href^="charts"]').href="charts.html#kiem-tra-5z";
  const panel=$("accept");
  panel.querySelectorAll("details").forEach(d=>d.remove());
  panel.querySelector("strong").textContent="Khả năng hoàn thành trong chuyến này";
  panel.id="chain";
  panel.insertAdjacentHTML("beforeend",`
    <p style="line-height:1.7">Hai ca phát triển để thử ngay · <a href="?stage=5z&amp;mode=mixed&amp;seed=430016&amp;tick=0&amp;robot=0#chain">R1 xong hai việc</a> · <a href="?stage=5z&amp;mode=mixed&amp;seed=430004&amp;tick=0&amp;robot=0#chain">R1 đổi chuỗi ba việc</a></p>
    <details><summary style="cursor:pointer">Cách tính và điều kiện hoàn thành</summary>
      <p><b>P(cả chuỗi) = P(việc đầu) × P(phần còn lại | xong việc đầu).</b> Mạng thứ hai dự báo chung cho toàn bộ phần ghép. Xe có thể đổi việc khi lửa lan hoặc người đến gần.</p>
      <p>Chỉ tính chuỗi thành công khi xe làm đúng thứ tự. Hàng lấy phải được giao trong chuyến, hàng fill được ghi nhận khi đặt đúng ngăn. Xe chỉ giữ chỗ cho việc đầu. Ở cửa, tối đa một xe xuất phát mỗi tick.</p>
      <p>Hai thanh điểm khả thi bên dưới đo thời gian dự phòng. Kết quả chuyến được đối chiếu sau mô phỏng.</p>
    </details>
    <p><a href="?stage=5z&amp;subset=holdout#calibration">Đối chiếu dự báo và kết quả từng nhóm ↓</a></p>`);
  if(["#chain","#calibration"].includes(location.hash)){
    window.addEventListener("load",()=>$(location.hash.slice(1))?.scrollIntoView(),{once:true});
  }
}

function chainCard(card,k,ref){
  const [,,,first,team,free,whole,conditional]=run.probabilities[k];
  const paired=run.admissions[k][3].length>0;
  const box=document.createElement("div");
  box.style.cssText="padding:12px 0;line-height:1.5";
  function bar(name,p,color){
    box.insertAdjacentHTML("beforeend",`<div style="display:flex;justify-content:space-between;gap:8px;color:${color}"><span>${name}</span><b>${format(p*100)}%</b></div>
      <div style="height:8px;background:#e6edf2;border-radius:5px;margin:4px 0 10px"><div style="border-radius:5px;height:100%;width:${p*100}%;background:${color}"></div></div>`);
  }
  bar("Việc đầu",first,"#245589");
  if(ref)box.insertAdjacentHTML("beforeend","<p>5Y chỉ dự báo việc đầu. Chuyển sang 5Z để đối chiếu cả chuỗi.</p>");
  else if(paired){
    bar("Phần còn lại nếu xong việc đầu",conditional,"#72449b");
    bar("Cả chuỗi",whole,"#00705e");
  }else box.insertAdjacentHTML("beforeend","<p>Đơn lẻ · Chọn “Đơn ghép kế tiếp” để xem chuỗi nhiều việc.</p>");
  if(free>1)box.insertAdjacentHTML("beforeend",`<small>Xét thêm tối đa ${free-1} xe · Điểm cho đồng đội ${format(team)}</small>`);
  card.children[1].after(box);
}

function chainReport(panel){
  probabilityReport(panel,chainCalibration,chainStats);
  const section=panel.querySelector("#calibration");
  const select=section.querySelector("select");
  const comparison=document.createElement("div");
  comparison.id="chainCount";
  section.append(comparison);
  function renderCounts(){
    const rows=chainComparison.filter(r=>r.mode===select.value);
    comparison.innerHTML=`<h3>Hai đội đã nhận và làm xong bao nhiêu chuỗi?</h3>
      <div class="flowTable" tabindex="0"><table>
      <thead><tr><th>Thuật toán</th><th>Độ dài</th><th>Đã nhận</th><th>Xong việc đầu</th><th>Xong cả chuỗi</th><th>Tỷ lệ</th></tr></thead>
      <tbody></tbody></table></div>
      <p>Đối chiếu trên cùng ca. Mỗi phiên bản tự chọn việc nên tỷ lệ hoàn tất còn phụ thuộc vào độ khó và số chuỗi đã nhận. Đơn lẻ được loại khỏi bảng.</p>
      <a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5z_chains.csv">Xem bảng số liệu ↗</a>`;
    for(const length of [0,2,3]){
      for(const r of rows.filter(d=>d.length===length)){
        const tr=comparison.querySelector("tbody").insertRow();
        if(!length)tr.style.fontWeight="700";
        for(const v of [r.policy,length?length+" việc":"Tất cả",r.plans,r.first,r.complete,r.plans?format(100*r.complete/r.plans)+"%":"—"])tr.insertCell().textContent=v;
      }
    }
  }
  select.addEventListener("change",renderCounts);
  renderCounts();
}
