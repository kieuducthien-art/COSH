"use strict";

const get = id => document.getElementById(id);
const format = (x, digits = 2) => Number(x.toFixed(8)).toLocaleString("vi-VN", {maximumFractionDigits: digits});
const signed = (x, digits = 2) => (x > 0 ? "+" : "") + format(x, digits);
const pct = (a, b) => 100 * (b / a - 1);
const emptyRate = d => 100 * d.empty / d.returns;
const previous = r => r.previous;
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
    "Khi chỉ lấy, 5Y giảm 26 chuyến tay không nhưng giao ít hơn 4,1 điểm/ca. Khi có Fill, đội giao thêm 1,5 điểm/ca, giữ đủ 236 kiện và dùng thêm 0,57 mana/ca."],
  "5Z": ["Hoàn tất chuỗi", "Xe cân nhắc cả khả năng hoàn tất chuỗi lẫn việc dành kệ cho đồng đội. Giá trị các điểm ghé thêm được tính theo xác suất làm xong cả chuỗi.",
    "Khi có Fill, 5Z tiết kiệm 6,9 mana/ca nhưng giảm 11 chuyến nhiều việc và đặt ít hơn 8 kiện. Khi chỉ lấy, đội có thêm 2 chuyến nhiều việc và 3 chuyến tay không."],
  "5AA": ["Chuyển việc", "Xe tính giá trị từng phần của chuỗi. Khi một xe bỏ việc lấy hàng, xe khác có thể tiếp nhận nếu còn đủ thời gian và pin.",
    "Chỉ lấy hàng giúp thấy rõ đánh đổi nhất. Đội giảm 6 chuyến tay không nhưng tốn thêm 5,26 mana/ca. Khi có Fill, đội giảm 3 chuyến tay không và thêm một kiện Fill, song giá trị giao giảm 0,91 điểm/ca."]
};

function trend(rows, field, name, high) {
  const values = rows.map(r => r.common[field]);
  const min = Math.min(...values), max = Math.max(...values);
  const best = high ? max : min;
  const coords = values.map((v,i) => [100 * (i + .5) / rows.length, 94 - 88*(v-min)/(max-min || 1)]);
  return `<figure><figcaption>${name}<span>${high ? "Cao" : "Thấp"} hơn có lợi</span></figcaption>
    <div class="plot">
      <svg aria-hidden="true">
        ${[6,50,94].map(y => `<line x2="100%" y1="${y}%" y2="${y}%"/>`).join("")}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          <polyline points="${coords.join(" ")}"/>
        </svg>
        ${coords.map(([x,y],i) => `<circle cx="${x}%" cy="${y}%" r="${values[i]===best ? 5 : 3.5}" stroke="currentColor" stroke-width="2" fill="${values[i]===best ? "currentColor":"white"}"/>`).join("")}
      </svg>
      <div class="points" style="--count:${rows.length}">${values.map((v,i) => `<span class="${v===best?"best":""}" title="${format(v,4)}"><b>${rows[i].label}</b>${format(v,1)}</span>`).join("")}</div>
    </div></figure>`;
}

function trends(rows, mode) {
  const count = progressData.seeds.length * (mode === "both" ? 2 : 1);
  get("sample").textContent = `${count} ca chung · ${progressData.seeds.length} seed · ${rows.length} phiên bản`;
  get("seeds").textContent = "Các seed chung gồm " + progressData.seeds.join(", ") + ".";
  get("trends").innerHTML = [
    ["score","Điểm ròng mỗi ca",true], ["energy","Mana mỗi ca",false],
    ["delivery","Giá trị giao mỗi ca",true], ["cost","Mana / 100 điểm hàng",false]
  ].map(args => trend(rows,...args)).join("");
  const first = rows[0].common, last = rows.at(-1).common;
  const comparison = last.score - rows.at(-2).common.score;
  const fresh = rows.at(-1).after.score - rows.at(-1).before.score;
  const top = key => rows.reduce((a,b) => a.common[key] > b.common[key] ? a : b);
  const efficient = rows.reduce((a,b) => a.common.cost < b.common.cost ? a : b);
  get("trendNote").innerHTML = `<strong>${top("score").label} có điểm ròng cao nhất, ${efficient.label} tốn ít mana nhất trên 100 điểm hàng.</strong>
    Từ 5P đến 5AA trên ${count} ca này, mana mỗi ca giảm ${format(-pct(first.energy,last.energy))}%, giá trị giao giảm ${format(-pct(first.delivery,last.delivery))}% và điểm ròng giảm ${format(first.score-last.score)} điểm/ca. Nền xanh đánh dấu kết quả tốt nhất của từng chỉ số.
    <br><strong>Riêng 5Z → 5AA</strong> đạt ${signed(comparison,3)} điểm/ca trên nhóm hồi quy này và ${signed(fresh,4)} điểm/ca trên ${rows.at(-1).n} ca mới. Hai bộ dùng các seed khác nhau.`;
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
  const [delivery,fill,power,fire] = parts.at(-1);
  get("scoreNote").innerHTML = `<strong>5Z → 5AA · ${signed(b.score-a.score,4)} điểm/ca.</strong>
    Hàng giao đóng góp ${signed(delivery,3)} điểm, Fill ${signed(fill,3)}, phần pin ${signed(power,4)} và phần phạt cháy ${signed(fire,3)}.
    Số chuyến có ích thay đổi từ ${a.returns-a.empty} thành ${b.returns-b.empty}. Tỷ lệ tay không giảm từ ${format(emptyRate(a))}% xuống ${format(emptyRate(b))}%.`;
}

function comparePair(r, mode) {
  const {before:a, after:b, n, interval, limits, label} = r;
  const id = label.slice(1).toLowerCase();
  get(id+"Sample").textContent = `${previous(r)} → ${label} · ${n} cặp ca mới · Seed ${r.seeds.join("–")}`;
  const metrics = [
    ["Điểm ròng/ca","score",1], ["Giá trị giao/ca","delivery",1],
    ["Mana/ca","energy",-1], ["Mana/100 điểm hàng","cost",-1],
    ["Chuyến nhiều việc","multi",1], ["Chuyến tay không","empty",-1],
    ["Số kiện Fill","fills",1], ["Lượt sát người","close",-1],
    ["Chuỗi đã nhận","plans",0], ["Chuỗi làm xong","complete",1]
  ];
  get(id+"Compare").innerHTML = metrics.map(([name,key,sign]) => {
    const max = Math.max(a[key],b[key]) || 1;
    const change = b[key]-a[key];
    const tone = change*sign===0 ? "" : change*sign>0 ? "good" : "bad";
    function bar(label,value) {
      return `<div class="zRow">${label}<span><i style="width:${100*value/max}%"></i></span><b>${format(value,4)}</b></div>`;
    }
    return `<div class="zMetric"><div class="rowhead"><b>${name}</b><strong class="${tone}">${signed(change,4)}</strong></div>
      ${bar(previous(r),a[key])}${bar(label,b[key])}</div>`;
  }).join("");
  const range = values => values.map(v=>signed(v,3)).join(" đến ");
  get(id+"Limits").textContent = `Chênh lệch trung bình mỗi ca có khoảng tin cậy từ ${range(interval)} điểm ròng, từ ${range(limits.delivery)} điểm giao và từ ${range(limits.energy)} mana. Số chuyến nhiều việc thay đổi từ ${range(limits.multi)} chuyến/ca, số chuyến tay không từ ${range(limits.empty)} chuyến/ca.`;
  get(id+"Reading").innerHTML = `<strong>${label} cao điểm hơn ở ${r.wins} ca, hòa ${r.ties} và thấp hơn ở ${n-r.wins-r.ties} ca.</strong>
    Khoảng tin cậy 95% của chênh lệch điểm ròng từ ${range(interval)} điểm/ca.
    ${interval[0]<=0 && interval[1]>=0 ? "Chưa đủ bằng chứng để kết luận điểm ròng thay đổi." : `Khoảng này cho thấy ${interval[1]<0 ? previous(r) : label} có lợi thế về điểm ròng.`}`;
}

function compareChains(r,mode) {
  const {before:a,after:b} = r;
  const rate = d => format(100*d.complete/d.plans)+"%";
  const calibration = mode === "both" ? "" : "&amp;mode="+mode;
  get("chainResult").innerHTML = `<strong>Tỷ lệ hoàn tất chuỗi tăng từ ${rate(a)} ở 5Y lên ${rate(b)} ở 5Z.</strong>
    5Z nhận ít hơn ${a.plans-b.plans} chuỗi và ${a.complete===b.complete ? "làm xong số chuỗi bằng 5Y" : "làm xong ít hơn "+(a.complete-b.complete)+" chuỗi"}.
    Hai bản tự chọn chuỗi để nhận nên tỷ lệ này còn phụ thuộc độ khó của những việc được chọn.
    Xác suất hoàn tất trung bình mà 5Z dự báo là ${format(100*r.expected)}%. Một chuyến có thể có nhiều quyết định nhận việc.
    <a href="${source}p5z_chains.csv">Số liệu chuỗi ↗</a> · <a href="fleet.html?stage=5z&amp;subset=holdout${calibration}#calibration">Xem dự báo theo nhóm →</a>`;
}

function handoffs(r,mode) {
  const {before:a, after:b, handoff:h, ablation:dev} = r;
  const rate = d => format(100*d.complete/d.plans)+"%";
  get("aaChains").innerHTML = [a,b].map((d,i) => {
    const counts = [d.complete,d.partial,d.plans-d.complete-d.partial];
    const bars = counts.map((v,j)=>`<i class="${["good","goods","same"][j]}" style="width:${100*v/d.plans}%"></i>`).join("");
    return `<div class="rowhead"><b>${i?r.label:previous(r)} · ${d.plans} chuỗi</b><span>${counts.join(" / ")}</span></div>
      <div class="stack" aria-hidden="true">${bars}</div>`;
  }).join("");
  get("aaChainResult").innerHTML = `<strong>Tỷ lệ hoàn tất giảm từ ${rate(a)} xuống ${rate(b)}.</strong>
    Đội nhận thêm ${b.plans-a.plans} chuỗi. Số chuỗi làm xong một phần tăng từ ${a.partial} lên ${b.partial}, số chuỗi làm xong hết thay đổi từ ${a.complete} thành ${b.complete}.`;
  const query = mode==="both" ? "" : "&amp;mode="+mode;
  get("aaTransfers").innerHTML = `<strong>${h.fulfilled}/${h.transfers} lượt chuyển việc (${format(100*h.fulfilled/h.transfers)}%)</strong> kết thúc bằng việc xe nhận giao đúng hàng ở cửa.
    ${format(h.recovered,0)} điểm từ các kiện này đã nằm trong giá trị giao. Một kiện có thể được chuyển nhiều lần.
    <a href="fleet.html?stage=5aa${query}#handoff">Xem xe nhận việc →</a>`;
  const {off,on} = dev;
  get("aaControl").innerHTML = `<strong>Thử riêng trên ${dev.n} ca phát triển</strong>
    <p>Giữ nguyên mô hình 5AA và bật chuyển việc, số chuyến tay không thay đổi từ ${off.empty} thành ${on.empty}, điểm ròng thay đổi ${signed(on.score-off.score,4)} điểm/ca. Bộ này dùng seed 470000–470099. So sánh 5Z với 5AA ở trên đo cả thay đổi cách định giá chuỗi.</p>`;
  const links = [["holdout","Ca mới"],["chains","Chuỗi"],["transfers","Chuyển việc"],["handoff","Bật chuyển việc"],["no_handoff","Tắt chuyển việc"]];
  get("aaSources").innerHTML = links.map(([file,title])=>`<a href="${source}p5aa_${file}.csv">${title} ↗</a>`).join(" · ");
}

function analysis(r,mode) {
  const {label,n,before:a,after:b,interval} = r;
  const id = label.toLowerCase();
  const [title,method,effect] = versions[label];
  const pair = (field, digits=2) => format(a[field],digits)+" → "+format(b[field],digits);
  const empty = a.returns ? `Tay không ${a.empty}/${a.returns} → ${b.empty}/${b.returns} chuyến. ` : "";
  const fills = mode==="pick" ? "" : `Fill ${pair("fills")} kiện. `;
  const units = a.units!==undefined ? `Giao ${pair("units")} kiện. ` : "";
  return `<div class="version" id="${id}">
    <div class="rowhead"><h3>${label} · ${title}</h3><small>So với ${previous(r)} · ${n} cặp</small></div>
    <p>${method}</p>
    <p class="effect"><strong>${effect}</strong></p>
    <p>Điểm ròng ${pair("score",5)} mỗi ca. Chênh lệch ${signed(b.score-a.score,5)} điểm/ca, khoảng tin cậy 95% từ ${signed(interval[0])} đến ${signed(interval[1])}.</p>
    <p>Giá trị giao ${pair("delivery",3)} điểm/ca. Mana ${pair("energy",3)} mỗi ca và ${pair("cost")} trên 100 điểm hàng.</p>
    <p>${units}${fills}${empty}Sát người ${pair("close")} lượt. Xe cháy ${pair("burned")}, cạn pin ${pair("zero")}.</p>
    <div class="refs"><span>Seed ${r.seeds.join("–")}</span><a href="fleet.html?stage=${id}">Đội xe ${label}</a><a href="${source}p${id}_holdout.csv">Ca mới ↗</a><a href="${source}p${id}_regression.csv">Hồi quy ↗</a></div>
  </div>`;
}

function render(mode) {
  const rows = progressData[mode];
  for (const button of get("modes").children) button.setAttribute("aria-pressed", button.dataset.mode===mode);
  const latest = rows.at(-1);
  const strongest = rows.reduce((a,b) => columns[2][2](a)<columns[2][2](b) ? a:b);
  const best = rows.reduce((a,b) => columns[0][2](a)>columns[0][2](b) ? a:b);
  get("lead").textContent = {
    both:"Trên 200 ca mới, 5AA giảm 9 chuyến tay không so với 5Z (−15,52%) và có thêm 13 chuyến có ích. Đổi lại, đội dùng thêm 3,68% mana mỗi ca và 2,83% mana trên 100 điểm hàng. Điểm ròng tăng 0,2425 điểm/ca, chưa đủ để kết luận 5AA vượt 5Z.",
    pick:"Khi chỉ lấy hàng, 5AA giao thêm 9 kiện và giảm số chuyến tay không từ 13 xuống 7. Giá trị giao tăng 1,71 điểm/ca nhưng đội dùng thêm 5,26 mana/ca. Điểm ròng tăng 1,184 điểm/ca.",
    mixed:"Khi có Fill, 5AA giảm 3 chuyến tay không và đặt thêm một kiện lên kệ. Đội giao ít hơn 5 kiện, mất 0,91 điểm giao/ca và chỉ tiết kiệm 0,11 mana/ca. Điểm ròng giảm 0,699 điểm/ca."
  }[mode];
  const prior = rows.at(-2);
  comparePair(latest,mode);
  handoffs(latest,mode);
  comparePair(prior,mode);
  compareChains(prior,mode);
  trends(rows,mode);
  get("pairNote").textContent = `Mỗi hàng lấy bản mới trừ bản trước trên cùng kịch bản, bắt đầu với 5O làm mốc cho 5P. Có ${rows[0].n} cặp ca mỗi hàng từ 5P đến 5R và ${latest.n} cặp từ 5S đến 5AA. Mỗi hàng dùng bộ seed riêng nên không cộng dồn các chênh lệch.`;
  const gain = columns[0][2](best);
  get("insights").innerHTML = `<div><b>${strongest.label} · ${signed(columns[2][2](strongest))}% mana</b>
    <p>Mức giảm tương đối lớn nhất so với bản trước. Giá trị giao giảm ${format(-columns[1][2](strongest),3)} điểm/ca.</p></div>
    <div><b>${best.label} · ${signed(gain,5)} điểm/ca</b><p>${gain>0 ? "Mức tăng điểm cao nhất." : "Mức giảm điểm nhỏ nhất trong 12 bước."} Khoảng tin cậy 95% ${best.interval[0]<=0 && best.interval[1]>=0 ? "chứa 0 nên chưa rõ điểm có thực sự đổi." : "không chứa 0."}</p></div>
    <div><b>5AA · ${format(emptyRate(latest.before))}% → ${format(emptyRate(latest.after))}%</b>
    <p>Tỷ lệ tay không so với 5Z thay đổi ${signed(emptyRate(latest.after)-emptyRate(latest.before))} điểm phần trăm. Đội có ${latest.after.returns-latest.after.empty} chuyến có ích trên ${latest.after.returns} chuyến về.</p></div>`;
  matrix(rows);
  breakdowns(rows);
  get("versions").innerHTML = rows.map(r => analysis(r,mode)).join("");
}

get("modes").addEventListener("click", e => {
  const mode = e.target.dataset.mode;
  if (!mode) return;
  const url = new URL(location.href);
  if (mode === "both") url.searchParams.delete("mode");
  else url.searchParams.set("mode", mode);
  if (url.protocol !== "file:") history.replaceState(null, "", url);
  render(mode);
});
const requested = new URLSearchParams(location.search).get("mode");
render(["pick", "mixed"].includes(requested) ? requested : "both");
