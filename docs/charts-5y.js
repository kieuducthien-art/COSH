"use strict";

const get = id => document.getElementById(id);
const format = (x, digits = 2) => Number(x.toFixed(8)).toLocaleString("vi-VN", {maximumFractionDigits: digits});
const signed = (x, digits = 2) => (x > 0 ? "+" : "") + format(x, digits);
const pct = (a, b) => 100 * (b / a - 1);
const emptyRate = d => 100 * d.empty / d.returns;
const previous = r => "5" + String.fromCharCode(r.label.charCodeAt(1) - 1);
const source = "https://github.com/kieuducthien-art/COSH/blob/main/results/";

const versions = {
  "5P": ["Né người", "Xe dự đoán bước đi của người trong bán kính ba ô. Sau khi xét năm tick tiếp theo, xe chỉ đi một bước rồi quan sát lại.",
    "Số lượt sát người giảm ở cả hai chế độ. Khi có Fill, chi phí pin trên cùng giá trị hàng lại tăng."],
  "5Q": ["Ghé thêm kệ", "Trước khi nhận thêm việc trên đường về, xe kiểm tra quãng đường đi thêm và khả năng vượt lối hẹp.",
    "Khi chỉ lấy, xe tiết kiệm 13,08% mana. Khi có Fill, xe dùng thêm 2,25% mana, giao thêm 0,455 điểm/ca nhưng đặt ít hơn ba kiện."],
  "5R": ["Đổi mặt kệ", "Khi lửa chặn đường, xe thử mặt khác của cùng kệ và tính lại thời gian qua làn có người, nâng hàng rồi về cửa.",
    "Trong 200 ca có Fill, số xe cháy từ một xuống không. Đội đặt ít hơn sáu kiện và chi phí pin trên 100 điểm hàng tăng ở cả hai chế độ."],
  "5S": ["Ghép đơn", "Xe xét tối đa hai điểm lấy tiếp, báo ý định cho đồng đội và kiểm tra lại sau mỗi điểm dừng.",
    "Tỷ lệ về tay không và chi phí pin trên 100 điểm hàng đều giảm ở cả hai chế độ. Ba kiện Fill tăng thêm vẫn chưa bù phần hàng giao hụt."],
  "5T": ["Chọn lối về", "Trong những đường ngắn nhất, xe ưu tiên lối còn nhiều thời gian trước khi lửa tới rồi xét số lần phải xoay.",
    "Tổng số chuyến tay không vẫn là 88. Khi chỉ lấy, số chuyến này giảm bốn, còn khi có Fill lại tăng bốn."],
  "5U": ["Phí xoay", "Xe xét phí xoay trong phạm vi ba ô khi kho chưa cháy. Khi có lửa, xe bỏ phí này lúc tìm đường nhưng vẫn trả mana cho mỗi lần xoay.",
    "Cả hai chế độ đều giảm lượt sát người và giá trị giao. Vì lửa xuất hiện ngay từ đầu, mức tiết kiệm ở đây không thể quy cho việc thêm phí xoay."],
  "5V": ["Dự báo lửa", "Xe ước tính lúc lửa chặn từng ô và chọn đường có nhiều thời gian dự phòng nhất ở đoạn nguy hiểm nhất.",
    "Cả hai chế độ đều giảm mana trên 100 điểm hàng. Cả mười chuyến tay không giảm được đều thuộc chế độ có Fill."],
  "5W": ["Xét lại lệnh về", "Trước khi bỏ đơn gần kệ, xe thử tính lại đường về trong tình huống lửa lan nhanh hơn và phải chờ thêm hai tick.",
    "Khi chỉ lấy, xe bớt sáu chuyến tay không. Khi có Fill, đội tăng sáu chuyến tay không và đặt ít hơn năm kiện."],
  "5X": ["Chọn đơn", "Xe chấm riêng việc đầu và từng điểm ghép thêm dựa trên thời gian chờ, quãng đi thêm và phần dự phòng để về cửa.",
    "Khi có Fill, đội giao thêm 0,33 điểm/ca và tiết kiệm 4,29% mana. Bốn kiện Fill bị hụt khiến điểm ròng gần như đứng yên."],
  "5Y": ["Xác suất hoàn tất", "Mạng học từ các việc 5X đã nhận. Xe dùng xác suất làm xong để định giá đơn và cân nhắc công việc còn lại cho hai xe khác.",
    "Khi chỉ lấy, 5Y giảm 26 chuyến tay không nhưng giao ít hơn 4,1 điểm/ca. Khi có Fill, đội giao thêm 1,5 điểm/ca, giữ đủ 236 kiện và dùng thêm 0,57 mana/ca."]
};

function trend(rows, field, name, high) {
  const values = rows.map(r => r.common[field]);
  const min = Math.min(...values), max = Math.max(...values);
  const best = high ? max : min;
  const coords = values.map((v,i) => [5 + 10*i, 94 - 88*(v-min)/(max-min || 1)]);
  return `<figure><figcaption>${name}<span>${high ? "Cao" : "Thấp"} hơn có lợi</span></figcaption>
    <div class="plot">
      <svg aria-hidden="true">
        ${[6,50,94].map(y => `<line x2="100%" y1="${y}%" y2="${y}%"/>`).join("")}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          <polyline points="${coords.join(" ")}"/>
        </svg>
        ${coords.map(([x,y],i) => `<circle cx="${x}%" cy="${y}%" r="${values[i]===best ? 5 : 3.5}" stroke="currentColor" stroke-width="2" fill="${values[i]===best ? "currentColor":"white"}"/>`).join("")}
      </svg>
      <div class="points">${values.map((v,i) => `<span class="${v===best?"best":""}" title="${format(v,4)}"><b>${rows[i].label}</b>${format(v,1)}</span>`).join("")}</div>
    </div></figure>`;
}

function trends(rows, mode) {
  const count = progressData.seeds.length * (mode === "both" ? 2 : 1);
  get("sample").textContent = `${count} ca chung · 21 seed · 10 phiên bản`;
  get("seeds").textContent = "Các seed chung gồm " + progressData.seeds.join(", ") + ".";
  get("trends").innerHTML = [
    ["score","Điểm ròng mỗi ca",true], ["energy","Mana mỗi ca",false],
    ["delivery","Giá trị giao mỗi ca",true], ["cost","Mana / 100 điểm hàng",false]
  ].map(args => trend(rows,...args)).join("");
  const first = rows[0].common, last = rows.at(-1).common;
  const top = key => rows.reduce((a,b) => a.common[key] > b.common[key] ? a : b);
  const efficient = rows.reduce((a,b) => a.common.cost < b.common.cost ? a : b);
  get("trendNote").innerHTML = `<strong>${top("score").label} có điểm ròng cao nhất, ${efficient.label} tốn ít mana nhất trên 100 điểm hàng.</strong>
    Từ 5P đến 5Y trên ${count} ca này, mana mỗi ca giảm ${format(-pct(first.energy,last.energy))}%, giá trị giao giảm ${format(-pct(first.delivery,last.delivery))}% và điểm ròng giảm ${format(first.score-last.score)} điểm/ca. Nền xanh đánh dấu kết quả tốt nhất của từng chỉ số.`;
}

const columns = [
  ["Điểm ròng/ca", 1, r => r.after.score-r.before.score],
  ["Giao/ca", 1, r => r.after.delivery-r.before.delivery],
  ["Mana/ca", -1, r => pct(r.before.energy,r.after.energy), "%"],
  ["Mana/100 điểm", -1, r => r.after.cost-r.before.cost],
  ["Sát người/ca", -1, r => (r.after.close-r.before.close)/r.n],
  ["Tay không", -1, r => r.after.returns ? emptyRate(r.after)-emptyRate(r.before) : null]
];

function matrix(rows) {
  const maxima = columns.map(([, ,delta]) => Math.max(...rows.map(r => Math.abs(delta(r)))));
  const header = columns.map(([name]) => `<span>${name}</span>`).join("");
  get("matrix").innerHTML = `<div class="change head"><span>Trước → Sau</span>${header}</div>` +
    rows.map(r => {
      const cells = columns.map(([name,direction,delta,unit=""], i) => {
        const v = delta(r);
        const style = v === null || v === 0 ? "" : v * direction > 0 ? "good" : "bad";
        const width = 50*Math.abs(v)/(maxima[i] || 1);
        return `<div class="cell ${style}"><small>${name}</small>${v===null ? "—" : signed(v,i===0 ? 5 : i===1 || i===4 ? 4:2)+unit}
          <div class="track"><i style="left:${v<0 ? 50-width:50}%;width:${width}%"></i></div></div>`;
      }).join("");
      return `<div class="change"><a href="#${r.label.toLowerCase()}">${previous(r)} → ${r.label} ↘<small>${versions[r.label][0]}</small></a>${cells}</div>`;
    }).join("");
  get("outcomes").innerHTML = rows.map(r => {
    const counts = [r.wins, r.ties, r.n-r.wins-r.ties];
    const bars = counts.map((n,i) => `<i class="${["good","same","bad"][i]}" style="width:${100*n/r.n}%"></i>`).join("");
    return `<div class="out"><strong>${r.label}</strong><div class="stack">${bars}</div><span>${counts.join(" / ")}</span></div>`;
  }).join("");
}

function scoreParts({before:a,after:b,n}) {
  return [b.delivery-a.delivery, 20*(b.fills-a.fills)/n,
    (a.energy-b.energy)/10, 100*(a.burned-b.burned)/n];
}

function breakdowns(rows) {
  const keys = ["goods","fill","power","fire"];
  const labels = ["Giao","Fill","Pin","Cháy"];
  const parts = rows.map(scoreParts);
  const limit = Math.max(...parts.flatMap(values => [-1,1].map(sign =>
    values.reduce((sum,v) => sum+Math.max(0,sign*v),0))));
  get("components").innerHTML = rows.map((r,i) => {
    let left = 50, right = 50;
    const bars = parts[i].map((v,j) => {
      const width = 50*Math.abs(v)/limit;
      const start = v < 0 ? (left -= width) : right;
      if (v > 0) right += width;
      return `<i class="${keys[j]}" style="left:${start}%;width:${width}%"></i>`;
    }).join("");
    const numbers = parts[i].map((v,j) => `<span class="${keys[j]}">${labels[j]} ${signed(v,5)}</span>`).join("");
    return `<div class="component"><div class="sum"><b>${r.label}</b>
      <div class="track" aria-hidden="true">${bars}</div><strong>${signed(r.after.score-r.before.score,5)}</strong></div>
      <div class="values">${numbers}</div></div>`;
  }).join("");

  const paired = rows.filter(r => r.before.returns && r.after.returns);
  const maxTrips = Math.max(...paired.flatMap(r => [r.before.returns,r.after.returns]));
  function trips(label, d) {
    const useful = d.returns-d.empty;
    return `<div class="trip"><b>${label}</b>
      <div class="segments" aria-hidden="true"><i class="good" style="width:${100*useful/maxTrips}%"></i><i class="bad" style="width:${100*d.empty/maxTrips}%"></i></div>
      <span>${useful} + ${d.empty}</span><strong>${format(emptyRate(d))}%</strong></div>`;
  }
  get("returns").innerHTML = paired.map(r => `<div class="tripPair">${trips(previous(r),r.before)}${trips(r.label,r.after)}</div>`).join("");
  const {before:a,after:b} = rows.at(-1);
  const [delivery,,power] = parts.at(-1);
  const usefulDiff = (b.returns-b.empty)-(a.returns-a.empty);
  get("scoreNote").innerHTML = `<strong>5X → 5Y · ${signed(b.score-a.score,3)} điểm/ca.</strong>
    ${power>0 ? `Pin tiết kiệm được bù ${format(power,3)} trong ${format(-delivery,3)} điểm giao hụt mỗi ca.`
              : `Đội giao thêm ${format(delivery,3)} điểm/ca và mất ${format(-power,3)} điểm/ca vì dùng thêm pin.`}
    Điểm Fill và mức phạt cháy giữ nguyên. Đội giảm ${a.empty-b.empty} chuyến tay không
    (${format(-pct(a.empty,b.empty))}%) và ${usefulDiff<0?"giảm":"tăng"} ${Math.abs(usefulDiff)} chuyến có ích.
    Tỷ lệ tay không giảm ${format(emptyRate(a)-emptyRate(b))} điểm phần trăm.`;
}

function analysis(r,mode) {
  const {label,n,before:a,after:b,interval} = r;
  const id = label.toLowerCase();
  const [title,method,effect] = versions[label];
  const pair = (field, digits=2) => format(a[field],digits)+" → "+format(b[field],digits);
  const empty = a.returns ? `Tay không ${a.empty}/${a.returns} → ${b.empty}/${b.returns} chuyến. ` : "";
  const fills = mode==="pick" ? "" : `Fill ${pair("fills")} kiện. `;
  return `<div class="version" id="${id}">
    <div class="rowhead"><h3>${label} · ${title}</h3><small>So với ${previous(r)} · ${n} cặp</small></div>
    <p>${method}</p>
    <p class="effect"><strong>${effect}</strong></p>
    <p>Điểm ròng ${pair("score",5)} mỗi ca. Chênh lệch ${signed(b.score-a.score,5)} điểm/ca, khoảng tin cậy 95% từ ${signed(interval[0])} đến ${signed(interval[1])}.</p>
    <p>Giá trị giao ${pair("delivery",3)} điểm/ca. Mana ${pair("energy",3)} mỗi ca và ${pair("cost")} trên 100 điểm hàng.</p>
    <p>${fills}${empty}Sát người ${pair("close")} lượt. Xe cháy ${pair("burned")}, cạn pin ${pair("zero")}.</p>
    <div class="refs"><span>Seed ${r.seeds.join("–")}</span><a href="fleet.html?stage=${id}">Đội xe ${label}</a><a href="${source}p${id}_holdout.csv">Ca mới ↗</a><a href="${source}p${id}_regression.csv">Hồi quy ↗</a></div>
  </div>`;
}

function render(mode) {
  const rows = progressData[mode];
  for (const button of get("modes").children) button.setAttribute("aria-pressed", button.dataset.mode===mode);
  const y = rows.at(-1);
  const strongest = rows.reduce((a,b) => columns[2][2](a)<columns[2][2](b) ? a:b);
  const best = rows.reduce((a,b) => columns[0][2](a)>columns[0][2](b) ? a:b);
  get("lead").textContent = {
    both:"So với 5X trên 200 ca mới, 5Y giảm từ 78 xuống 43 chuyến tay không và tiết kiệm 7,14% mana. Điểm ròng giảm 0,797 mỗi ca. Kết quả đổi chiều khi tách hai chế độ.",
    pick:"Khi chỉ lấy hàng, 5Y tiết kiệm 24,31% mana so với 5X, nhưng giá trị giao giảm 4,1 điểm/ca. Số chuyến về giảm từ 120 xuống 79, trong đó chỉ còn 7 chuyến tay không.",
    mixed:"Khi vừa lấy vừa bổ sung hàng, 5Y giao thêm 1,5 điểm/ca và vẫn đặt được 236 kiện như 5X. Đội dùng thêm 0,59% mana nhưng tốn ít pin hơn trên 100 điểm hàng."
  }[mode];
  trends(rows,mode);
  get("pairNote").textContent = `Mỗi hàng lấy bản mới trừ bản trước trên cùng kịch bản, bắt đầu với 5O làm mốc cho 5P. Có ${rows[0].n} cặp ca mỗi hàng từ 5P đến 5R và ${y.n} cặp từ 5S đến 5Y. Mỗi hàng dùng bộ seed riêng nên không cộng dồn các chênh lệch.`;
  const gain = columns[0][2](best);
  get("insights").innerHTML = `<div><b>${strongest.label} · ${signed(columns[2][2](strongest))}% mana</b>
    <p>Mức giảm tương đối lớn nhất so với bản trước. Giá trị giao giảm ${format(-columns[1][2](strongest),3)} điểm/ca.</p></div>
    <div><b>${best.label} · ${signed(gain,5)} điểm/ca</b><p>${gain>0 ? "Mức tăng điểm cao nhất." : "Mức giảm điểm nhỏ nhất trong 10 bước."} Khoảng tin cậy 95% ${best.interval[0]<=0 && best.interval[1]>=0 ? "chứa 0 nên chưa rõ điểm có thực sự đổi." : "không chứa 0."}</p></div>
    <div><b>5Y · ${format(emptyRate(y.before))}% → ${format(emptyRate(y.after))}%</b>
    <p>Tỷ lệ tay không giảm so với 5X. Số chuyến có ích thay đổi từ ${y.before.returns-y.before.empty} thành ${y.after.returns-y.after.empty}.</p></div>`;
  matrix(rows);
  breakdowns(rows);
  get("versions").innerHTML = rows.map(r => analysis(r,mode)).join("");
}

get("modes").addEventListener("click", e => {
  if (e.target.dataset.mode) render(e.target.dataset.mode);
});
render("both");
