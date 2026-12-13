"use strict";
// Reuse exact 5E and protected 5F trajectories. The extra file contains only 5G and unseen metrics.
chargeData.policies.splice(1,1);
chargeData.policies.push(budgetData.policy);
for(const m of chargeData.maps)for(const s of m.cases)for(const n of chargeData.config.robot_counts){
  const id=[m.width,s.fire,s.seed,n].join("/");
  s.runs[n][budgetData.policy]=budgetData.runs[id];
}

function setupBudget(info){
  const d=budgetData;
  document.title="COSH · Điều phối 5G";
  document.querySelector("h1").textContent="5G · Điều phối đội xe";
  $("budgetSummary").hidden=false;
  const fireButton=document.createElement("button");fireButton.id="toFire";
  fireButton.textContent="Tới lệnh tránh lửa";$("toGuard").after(fireButton);
  const infoBox=document.createElement("p");infoBox.id="fireNote";$("decision").after(infoBox);
  info.textContent=(chargeData.mixed?
    "Cả ba phương án có sáu kiện nhập chờ tại cửa. 5E + Fill dùng bộ điều khiển của 5E với danh sách việc mở rộng. ":
    "Chỉ lấy hàng theo ca 5E gốc. ")+
    "So sánh cùng bản đồ, số xe, hàng, lửa và người đi bộ. 5F và 5G đều có dự phòng 18 mana. Chọn một dòng để chuyển chính sách tại cùng tick.";
  $("learning").textContent="5G huấn luyện tiếp ba mạng 5F trong "+d.episodes+" ca một và ba xe. Mốc "+d.selected+
    " được chọn theo số xe chạm 0 rồi đến điểm tổng. Xe xét cả hai chiều đi qua lối kệ. Điểm phân công kết hợp "+format(d.weight)+
    " × Q với giá trị trên thời gian tăng thêm, độ gần xe khác và rủi ro lửa. D* Lite cập nhật đường trong khi chạy.";
  $("training").textContent="Mỗi "+d.interval+" tick, điểm điều phối ưu tiên chạy song song khi cửa thoáng. Khi lửa cách cửa ≤ "+
    d.gate[0]+" ô, điểm xuất xe giảm 10. Đến "+d.gate[1]+" và "+d.gate[2]+
    " ô, mức phạt này áp dụng lần lượt cho lựa chọn trên một và trên hai xe. Điểm sạc ưu tiên nạp trước khi rời cửa nếu dự trữ thấp. Mỗi tick, lớp dự phòng yêu cầu sạc khi mana ≤ số bước về cửa trên sàn tĩnh + "+
    d.buffer+". Đường 50 mana chỉ để tham khảo. 5F giữ chu kỳ 15 tick và bộ chọn cũ. 5E dùng ngưỡng 7, 13, 19 ô.";
  $("training").textContent+=" Khi lửa cách cửa tối đa 25 ô, 5G xét từng ô trên đường tĩnh về cửa. Xe bỏ việc nếu thời gian dự kiến đến ô cộng 4 tick vượt "+d.pace+" lần khoảng cách từ ô đến lửa.";
  const split=document.createElement("div");
  split.id="split";$("impact").after(split);
  const unseen=document.createElement("section");
  unseen.id="unseen";unseen.className="card pad";
  unseen.innerHTML='<h2>Kiểm tra trên seed mới</h2><p id="unseenIntro"></p><div class="scroll"><table><thead><tr><th>Thuật toán</th><th>Điểm/ca</th><th>Giá trị giao/ca</th><th>Fill/ca</th><th>Chạm 0</th><th>Pin thấp nhất</th><th>Xe cháy</th><th>Ca không xuất xe</th></tr></thead><tbody id="unseenRows"></tbody></table></div><p id="extraResult"></p>';
  const select=document.createElement("select");select.id="extraSet";select.setAttribute("aria-label","Bộ seed kiểm tra");
  select.add(new Option("Kiểm chứng độc lập · 83000–83009","unseen"));
  select.add(new Option("Kiểm tra lại · 82000–82009","recheck"));
  select.onchange=compare;
  unseen.querySelector("h2").after(select);
  $("repeat").after(unseen);
  document.querySelector("#repeat h2").textContent="Hai bộ seed gốc · 3 xe";
}

function budgetComparison(cases,n,metrics,score){
  const [base,previous,g]=policies;
  const rows=metrics(g),summary=$("budgetSummary");
  const delta=p=>signedJoint(score(g)-score(p));
  const gain=(p)=>score(p)>0?signedJoint(100*(score(g)/score(p)-1))+"%":"Xem điểm ròng";
  const minimum=Math.min(...rows.map(r=>r.minimum));
  summary.replaceChildren();
  for(const [label,num,note] of [
    ["5G · "+n+" xe",format(score(g))+" điểm",cases.length+" ca · "+$("scope").selectedOptions[0].text],
    ["So với "+base,delta(base),gain(base)],["So với 5F dự phòng",delta(previous),gain(previous)],
    ["5G · Xe chạm 0 mana",jointSum(rows,"zero")+" xe","Thấp nhất "+minimum+" / 200 mana"]]){
    const cell=document.createElement("div"),value=document.createElement("b"),s=document.createElement("small"),a=document.createElement("a");
    s.textContent=label;value.textContent=num;
    value.className=String(num).startsWith("-")?"minus":"plus";
    a.href="#results";a.textContent=note+" ↘";cell.append(s,value,a);summary.append(cell);
  }
  $("impact").textContent="5G so với 5F dự phòng · "+delta(previous)+" điểm/ca. Biểu đồ dưới đây tách điểm tổng trung bình theo vùng cháy.";
  $("split").replaceChildren();
  for(const zone of ["far","near"]){
    const sample=cases.filter(c=>c.fire===zone);
    if(!sample.length)continue;
    const group=document.createElement("div"),h=document.createElement("h3");
    h.textContent=(zone==="far"?"Lửa xa cửa":"Lửa gần cửa")+" · "+sample.length+" ca";group.append(h);
    const means=policies.map(p=>jointMean(sample.map(c=>c.runs[n][p].metrics),"total"));
    const max=Math.max(1,...means.map(Math.abs));
    policies.forEach((name,i)=>{
      const p=document.createElement("p"),track=document.createElement("span"),bar=document.createElement("i"),v=document.createElement("strong");
      bar.style.width=Math.abs(means[i])/max*100+"%";
      bar.style.background=means[i]<0?"#c14b27":["#82979e","#467ea6","#007766"][i];
      track.append(bar);v.textContent=format(means[i]);p.append(name,track,v);group.append(p);
    });
    $("split").append(group);
  }
  const group=p=>budgetData[$("extraSet").value].filter(r=>r.robots===Number(n)&&r.policy===p);
  const extra=p=>jointMean(group(p),"total");
  $("unseenIntro").textContent=($("extraSet").value==="unseen"?"Chưa dùng để hiệu chỉnh":"Đã dùng để phát hiện rủi ro lửa cắt đường về")+" · "+group(g).length+" ca mỗi phương án · "+n+
    " xe · Cả hai kho và hai vùng cháy. Bảng độc lập với phạm vi phát lại. Bốn cột cuối ghi tổng hoặc mức thấp nhất.";
  $("unseenRows").replaceChildren();
  for(const p of policies){
    const rows=group(p),tr=$("unseenRows").insertRow();
    if(p===g)tr.className="chosen";
    tr.insertCell().textContent=p;
    for(const v of [extra(p),jointMean(rows,"delivered"),jointMean(rows,"fills"),jointSum(rows,"zero"),
        Math.min(...rows.map(r=>r.minimum)),jointSum(rows,"burned"),jointSum(rows,"idle")])
      tr.insertCell().textContent=format(v);
  }
  $("extraResult").textContent="Trên bộ đang chọn, 5G đạt "+signedJoint(extra(g)-extra(base))+
    " điểm/ca so với "+base+" và "+signedJoint(extra(g)-extra(previous))+
    " điểm/ca so với 5F. Kết quả chỉ áp dụng cho các ca đã chạy.";
}
