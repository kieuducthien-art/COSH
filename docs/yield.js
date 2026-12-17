"use strict";
function setupYield(section,info,guide){
  document.title="COSH · 5Q · Hiệu quả đội xe";
  document.querySelector("h1").textContent="5Q · Giao hàng và giữ đường về";
  section.querySelector("h2").textContent="Lửa gần cửa · 5P → 5Q";
  guide.href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5q";
  guide.textContent="Xem thuật toán 5Q và cách kiểm tra ↗";
  $("learning").textContent="5Q học tiếp ba mạng Double-DQN từ 5P qua "+challenger.episodes+" ca. Mạng phân công xét 92 biến, gồm cả giá trị kệ lân cận và chi phí đi thêm. Chọn mốc "+challenger.selected+" qua kiểm định. Xe nhận biết người trong 3 ô và kiểm tra thời gian quay qua lối hẹp trước khi nhận đơn.";
  info.textContent="Phát lại 5P và 5Q với cùng đơn hàng, năm người và đám cháy. Thẻ đầu trang tính các ca phát lại. Bảng đối chiếu bên dưới có thêm 5O và mở sẵn bộ độc lập.";
}
function yieldReport(rows,scope){
  const historical=challenger.historyO.filter(r=>r.scope===scope&&r.fire===$("relayFire").value);
  const panel=$("relayTiming");
  panel.insertAdjacentHTML("beforeend",`<h3>Đối chiếu ba thuật toán</h3>
    <div class="flowTable" tabindex="0"><table id="yieldScores">
    <thead><tr><th>Chế độ</th><th>Tầng</th><th>Giao/ca</th><th>Fill tổng</th><th>Mana/ca</th>
    <th>Mana/100 điểm hàng</th><th>Đổi bước hoặc chờ</th><th>Xe cháy</th><th>Chạm 0</th><th>Điểm tổng/ca</th></tr></thead>
    <tbody></tbody></table></div>
    <small>Điểm hàng = giao + 20 × fill. Mana/100 điểm hàng = 100 × tổng mana chia cho tổng điểm hàng. 5O dùng cách né cũ nên không có nhật ký đổi bước của cảm biến 3 ô.</small>`);
  const table=$("yieldScores").tBodies[0];
  const fmt=n=>Number(n.toFixed(8)).toLocaleString("vi-VN",{maximumFractionDigits:2});
  const delta=n=>(n>0?"+":"")+fmt(n);
  for(const m of [false,true]){
    const label=m?"Lấy + fill":"Chỉ lấy";
    const o=historical.find(r=>r.mixed===m);
    const [p,q]=[fixed,learned].map(k=>rows.find(r=>r.mixed===m&&r.policy===k));
    for(const r of [o,p,q]){
      const tr=table.insertRow();
      if(r===q)tr.style.cssText="background:#dcf4ec;color:#075b52;font-weight:700";
      const value=r.g+20*r.f;
      for(const v of [label,r.policy.slice(0,2),fmt(r.g),m?r.cartons:"—",fmt(r.mana),
        value?fmt(100*r.mana/value):"—",r===o?"—":r.reroutes,r.burned,r.zero,fmt(r.total)])tr.insertCell().textContent=v;
    }
    const note=document.createElement("p");
    note.textContent=label+" · Giao so với 5O "+delta(q.g-o.g)+" điểm/ca, so với 5P "+delta(q.g-p.g)+
      " điểm/ca. So với 5P, mana/ca "+delta(q.mana-p.mana)+(m?", tổng kiện fill "+delta(q.cartons-p.cartons):"")+
      ". Trong phạm vi 1 ô với người, 5P → 5Q ghi nhận "+p.close+" → "+q.close+" lượt xe–tick.";
    panel.append(note);
  }
  if(scope==="stress"&&$("relayFire").value!=="close"){
    const why=document.createElement("details");
    why.innerHTML=`<summary>Vì sao kiểm tra lại đường về ở seed 210056 và 210190?</summary>
      <p><b>210056 · Chỉ lấy</b> Ở tick 10, sau khi một kệ hết hàng, xe nhận đơn bên kia đám cháy. Làn trên cùng bị chặn khi xe đang quay về. 5Q kiểm tra lại thời gian qua làn ngay lúc đổi đích.</p>
      <p><b>210190 · Cả hai chế độ</b> Xe đã có hàng ở hàng 13 và đi tiếp xuống hàng 28. Lửa lan ngang cắt lối về phía đông. 5Q từ chối chuyến đi sâu khi lối này thu hẹp nhanh.</p>
      <p>Ba lượt xe cháy ở bản thử đều đã về an toàn khi chạy lại. Bảng trên dùng kết quả sau sửa.</p>`;
    panel.append(why);
  }
  $("auditNote").textContent=scope==="holdout"?challenger.independentNote:scope==="stress"?"Bộ hồi quy gồm ca từng mất đường về và ca kiểm định. Đã dùng để điều chỉnh luật.":"Bộ phát triển từng là một phần bộ kiểm tra 5P. Dùng bộ độc lập mới để đánh giá 5Q.";
  $("relayScopeNote").textContent=rows[0].count+" seed mỗi chế độ. 5O, 5P và 5Q gặp cùng năm người, lửa và đơn hàng. Các thẻ so sánh 5Q với 5P, chọn thẻ để mở ví dụ phát lại.";
}
