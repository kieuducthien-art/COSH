"use strict";

const byId = id => document.getElementById(id);
const fmt = (x, decimals = 0) => Number.isFinite(x) ? x.toLocaleString("vi-VN", {
  maximumFractionDigits: decimals, minimumFractionDigits: decimals
}) : "—";
const percent = x => fmt(x * 100, 2) + "%";

function svg(parent, tag, attrs, label) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  if (label !== undefined) el.textContent = label;
  parent.append(el);
  return el;
}

// Drawing units describe the illustration only. The experiment runs an independent resource model.
function warehouse() {
  const scene = byId("warehouse");
  const point = (x, y, z) => [302 + (x - y) * 14, 103 + (x + y) * 7.35 - z * 15.4];
  const pos = coords => point(...coords).map(v => v.toFixed(2)).join(",");
  const path = (coords, stroke, width, dash) => svg(scene, "polyline", {
    points: coords.map(pos).join(" "), fill: "none", stroke, "stroke-width": width,
    "stroke-dasharray": dash || "none", "stroke-linecap": "round", "stroke-linejoin": "round"
  });
  const face = (coords, fill, opacity = 1) => svg(scene, "polygon", {
    points: coords.map(pos).join(" "), fill, opacity
  });
  const tint = new Map();
  function side(fill, alpha) {
    const key = fill + alpha;
    if (!tint.has(key)) {
      const n = parseInt(fill.slice(1), 16);
      const vals = [16, 8, 0].map(i => Math.round(((n >>> i) & 255) * alpha));
      tint.set(key, "rgb(" + vals.join(",") + ")");
    }
    return tint.get(key);
  }
  function box(x, y, z, w, d, h, fill) {
    const a = x + w, b = y + d, top = z + h;
    face([[x,b,z],[a,b,z],[a,b,top],[x,b,top]], side(fill, .87));
    face([[a,b,z],[a,y,z],[a,y,top],[a,b,top]], side(fill, .68));
    face([[x,y,top],[a,y,top],[a,b,top],[x,b,top]], fill);
  }
  function badge(x, y, z, label, fill, size = 12) {
    const [u, v] = point(x, y, z);
    svg(scene, "text", {
      transform:"matrix(1 .525 0 1 " + u + " " + v + ")", fill,
      "font-size":size, "font-weight":750, "font-family":"Segoe UI, sans-serif"
    }, label);
  }
  function shadow(x, y, w, d) {
    const corners = [[x,y,.02],[x+w,y,.02],[x+w+.5,y+d+.5,.02],[x+.4,y+d+.5,.02]];
    face(corners, "#154047", .15);
  }
  const dark = "#23434a", steel = "#436367", teal = "#099b87", amber = "#ff9a29", white = "#fffaf1";
  const defs = svg(scene, "defs", {});
  const blur = svg(defs, "filter", {id:"blur", x:"-20%", y:"-40%", width:"140%", height:"200%"});
  svg(blur, "feGaussianBlur", {stdDeviation:13});
  face([[0,0,-1.3],[26,0,-1.3],[26,19,-1.3],[0,19,-1.3]], "#153d42", .25).setAttribute("filter","url(#blur)");
  box(0,0,-.95,26,19,.86,steel);
  box(0,0,-.15,26,19,.27,"#ecf3f0");
  for(let y=1;y<19;y++) path([[0,y,.13],[26,y,.13]],"#d5e1dd",.75);
  for(let x=1;x<26;x++) path([[x,0,.13],[x,19,.13]],"#d5e1dd",.75);
  // Glazed back wall and two dispatch docks
  box(.1,0,.12,25.9,.3,5.4,"#bcd1d0");
  for(let i=0;i<13;i++) box(i*2+.2,.3,.12,.1,.08,5.36,"#d9e4de");
  for(let i=0;i<7;i++){
    const x=i*2+.8;
    box(x,.4,3.23,1.78,.12,1.54,steel);
    box(x+.09,.53,3.33,1.59,.02,1.36,"#daf7fa");
    box(x+.85,.55,3.3,.06,.02,1.46,steel);
  }
  box(0,0,5.52,26,.5,.2,steel);
  box(0,0,.12,.24,13,3.7,"#d2dedc");
  box(0,0,3.82,.33,13,.15,steel);
  for(let i=1;i<13;i+=2) box(.14,i,.12,.22,.16,3.75,"#afd2cf");
  for(let j=0;j<2;j++){
    const x=15.7+j*5;
    box(x,.45,.12,4.32,.18,3.6,dark);
    for(let i=0;i<10;i++) box(x+.24,.65,.22+i*.32,3.84,.05,.29,"#8da8ad");
    box(x+1.45,.47,3.9,1.5,.18,1.08,teal);
    badge(x+1.72,.68,4.18,"0"+(j+1),white,11);
    for(const offset of [0,4.05]) {
      box(x+offset,.72,.12,.26,.25,1.4,amber);
      box(x+offset,.72,.7,.27,.26,.33,dark);
    }
  }
  function carton(x,y,z,w,d,h,color) {
    box(x,y,z,w,d,h,color);
    box(x+w*.42,y,z+h,w*.16,d,.02,"#f4d39d");
    box(x+w*.42,y+d,z+h*.72,w*.16,.01,h*.28,"#f4d39d");
    box(x+.1,y+d,z+.17,w*.24,.02,h*.26,white);
    for(let i=0;i<3;i++) box(x+.16+i*.061,y+d+.02,z+.21,.03,.01,h*.16,dark);
  }
  function unit(x,y,z,color) {
    for(let offset of [0,.67,1.34]) box(x+offset,y,z,.22,1.52,.14,"#b78356");
    box(x,y,z+.14,1.6,1.55,.11,"#e3b577");
    carton(x+.06,y+.07,z+.25,1.48,1.42,1.22,color);
  }
  function rack(x,y,n) {
    const w=n*2.56;
    shadow(x,y,w,1.98);
    for(let tier=0;tier<3;tier++){
      const z=.35+1.71*tier;
      box(x,y,z,w,1.86,.12,"#7d9695");
      box(x,y+1.85,z-.05,w,.16,.21,"#f08a35");
      for(let i=0;i<n;i++){
        const c=["#eac084","#efaa6f","#aed9ca","#efcf9d","#d7a876"][(i+tier+Math.round(y))%5];
        const a=x+.23+i*2.56;
        if ((i+tier)%4===1) {
          carton(a,y+.16,z+.13,1.04,1.5,1.26,c);
          carton(a+1.1,y+.16,z+.13,.95,1.47,.96,"#e7bc86");
        } else carton(a,y+.14,z+.13,2.08,1.58,1.22,c);
      }
    }
    for(let i=0;i<=n;i++){
      const a=x+i*2.56;
      box(a,y+1.82,.12,.16,.22,5.28,steel);
      box(a-.03,y+1.79,.12,.22,.28,.53,amber);
      for(let j=0;j<3;j++)box(a+.055,y+2.05,.31+1.71*j,.055,.01,.053,white);
    }
    for(const b of [y,y+1.84])box(x+w,b,.12,.14,.15,5.3,steel);
    for(let i=0;i<3;i++){
      for(const d of [0,1.85])path([[x+w+.15,y+d,.25+1.71*i],[x+w+.15,y+1.85-d,1.96+1.71*i]],dark,1.7);
    }
    box(x,y+1.83,5.32,w+.16,.2,.12,steel);
  }
  function forklift(x,y,color,loaded) {
    shadow(x,y,loaded?5.08:3.22,1.7);
    box(x,y,.49,3.18,1.78,.47,dark);
    box(x-.06,y-.02,.86,3.05,1.84,.71,color);
    box(x-.12,y,1.54,.85,1.78,.56,color);
    for(let j=0;j<4;j++)box(x+.02+.13*j,y+1.8,1.68,.065,.03,.25,dark);
    box(x+.8,y+.38,1.61,.88,.98,.19,dark);
    box(x+.79,y+.38,1.7,.18,.98,.81,steel);
    box(x+2.1,y+.42,1.54,.47,.88,.7,dark);
    for(const a of [.57,2.46])for(const b of [.08,1.61])box(x+a,y+b,1.46,.12,.13,1.92,dark);
    box(x+.44,y-.08,3.32,2.36,1.97,.16,color);
    box(x+.67,y+.18,3.48,.24,.25,.22,"#fc6025");
    for(const a of [.56,2.53]){
      const [u,v]=point(x+a,y+1.85,.69);
      for(const [r,c] of [[.6,"#152e36"],[.34,"#9cacae"],[.17,dark]])
        svg(scene,"ellipse",{cx:u,cy:v,rx:11*r,ry:16*r,fill:c,transform:"rotate(19 "+u+" "+v+")"});
    }
    for(const b of [.22,1.4])box(x+3.1,y+b,.27,.18,.19,3.7,dark);
    box(x+3.34,y+.15,.48,.14,1.48,.48,steel);
    for(const b of [.36,1.12])box(x+3.46,y+b,.48,1.73,.17,.13,dark);
    if(loaded)unit(x+3.5,y+.12,.61,teal);
  }
  for (const y of [5.95,10.45,14.75,18.24])path([[.5,y,.13],[25.58,y,.13]],"#eaad4b",2);
  path([[1.1,16.53,.15],[17.87,16.53,.15],[17.87,3.47,.15]],teal,4,"9 8");
  for (const y of [4.1,8.14,14.5])path([[17.42,y+.9,.14],[17.87,y,.14],[18.32,y+.9,.14]],teal,3);
  for(let i=0;i<3;i++) {
    const x=20.7+i*1.76;
    for(const y of [2.4,4.1])unit(x,y,.14,i===1&&y===4.1?teal:"#e9bc83");
  }
  rack(1.34,2.25,5);
  rack(1.34,7.02,4);
  forklift(11.93,7.5,"#ffad24",true);
  for(let i=0;i<2;i++)rack(20.17,8.95+i*4.15,2);
  rack(1.34,11.6,3);
  for(let i=0;i<3;i++)unit(10.45+1.76*i,12.06,.14,i===1?"#e3c196":"#b7d7c7");
  forklift(5.35,15.46,amber,true);
  for(let i=0;i<5;i++)box(15.85+i*2.28,18.4,.14,.14,.14,1.04,steel);
  for(const z of [.51,1.04])box(15.85,18.4,z,9.27,.13,.13,amber);
}

warehouse();

const methods = new Map([
  ["candidate", "Ứng viên mới"], ["time_only", "Chỉ tối ưu thời gian"],
  ["full", "Hệ đầy đủ kỳ trước"], ["local", "Học tại từng kho"],
  ["time_wide", "Thời gian, cùng danh sách"], ["head_only", "Chỉ xét tám chuyến đầu"],
  ["no_critic", "Không có Critic"], ["no_hysteresis", "Không chống đổi lệnh"],
  ["no_interrupt", "Kiểm tra mỗi 120 giây"], ["fifo", "Đến trước làm trước"],
  ["edf", "Hạn sớm nhất trước"], ["fedavg", "FedAvg"]
]);

function renderBars(data) {
  const choice = name => +document.querySelector('input[name="' + name + '"]:checked').value;
  const fleet = choice("fleet"), stress = choice("stress"), metric = byId("measure").value;
  const selected = [...methods.keys()].slice(0, byId("showAll").checked ? methods.size : 6);
  const rows = selected.map(name => data.cells.find(row =>
    row.fleet === fleet && row.stress === stress && row.method === name));
  const titles = {
    cost: "Điểm chi phí bình quân",
    otif: "Tỷ lệ giao đủ và đúng hạn",
    backlog: "Số pallet tồn bình quân",
    switches: "Số lượt đổi bình quân", max_wait:"Thời gian chờ lâu nhất (giờ)"
  };
  byId("unit").textContent = titles[metric];
  const rush = {0:1,5:1.5,10:2,20:3}[stress];
  byId("scenario").textContent = fleet + " xe · Sự cố " + stress + "% · Xác suất đơn gấp ×" + fmt(rush, rush === 1.5 ? 1 : 0);
  const bars = byId("bars"), table = byId("rows");
  bars.replaceChildren();
  table.replaceChildren();
  if (rows.some(r => !r || !Number.isFinite(r[metric]))) {
    byId("reading").textContent = "Chưa đủ số liệu để so sánh cấu hình này.";
    return;
  }
  const max = metric === "otif" ? 1 : Math.max(1, ...rows.map(r => r[metric]));
  const show = (r, k) => k === "max_wait" ? fmt(r[k]/3600,2) : k === "otif" ? percent(r[k]) : fmt(r[k], k === "cost" ? 0 : 1);
  for (const row of rows) {
    const group = document.createElement("div");
    group.className = "bar";
    const name = document.createElement("span");
    name.textContent = methods.get(row.method);
    const track = document.createElement("div");
    const fill = document.createElement("i");
    fill.style.width = (row[metric] / max * 100) + "%";
    track.append(fill);
    const score = document.createElement("strong");
    score.textContent = show(row, metric);
    group.append(name,track,score);
    bars.append(group);
    const item = table.insertRow();
    item.insertCell().textContent = name.textContent;
    for (const k of ["cost","otif","backlog","switches","max_wait"]) item.insertCell().textContent = show(row,k);
  }
  const [candidate, time] = rows;
  const change = candidate[metric] - time[metric];
  const delta = Math.abs(change * (metric === "otif" ? 100 : metric === "max_wait" ? 1/3600 : 1));
  const unit = {cost:" điểm", otif:" điểm phần trăm", backlog:" pallet", switches:" lượt", max_wait:" giờ"}[metric];
  const subject = {cost:"Chi phí", otif:"Tỷ lệ giao đủ và đúng hạn", backlog:"Số pallet tồn", switches:"Số lượt đổi", max_wait:"Thời gian chờ lâu nhất"}[metric];
  byId("reading").textContent = subject + " của ứng viên " +
    (change === 0 ? "bằng" : (change < 0 ? "thấp hơn " : "cao hơn ") +
    (delta < .005 ? "dưới 0,01" : fmt(delta, 2)) + unit + " so với") + " phương án chỉ tối ưu thời gian.";
}

function renderComparisons(data) {
  const value = data.comparisons[byId("reference").value];
  const panel = byId("statistics");
  panel.replaceChildren();
  if (!value) {
    panel.textContent = "Chưa có phép kiểm định cho cặp này.";
    return;
  }
  const stats = [
    ["Tiết kiệm trung bình", fmt(value.savings, 2) + " điểm"],
    ["Tỷ lệ tiết kiệm", fmt(value.percent, 3) + "%"],
    ["Khoảng tin cậy 95% (điểm)", value.ci95.map(n => fmt(n, 2)).join(" … ")],
    ["p hiệu chỉnh Holm", Number.isFinite(value.p_holm) && value.p_holm < .001 ? "< 0,001" : fmt(value.p_holm, 3)],
    ["Seed thắng / hòa / thua", [value.wins, data.seeds - value.wins - value.losses, value.losses].join(" / ")],
    ["Cặp tăng tồn", fmt(value.extra_backlog)],
    ["Nhóm kho và khách giảm tỷ lệ đúng hạn", fmt(value.worse_customers)]
  ];
  for (const [name,text] of stats) {
    const row = document.createElement("div");
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = name; dd.textContent = text;
    row.append(dt,dd); panel.append(row);
  }
}

function renderGate(data) {
  const ready = data.decision === "continue" && !data.blockers.length;
  byId("decision").textContent = ready ? "Đủ điều kiện huấn luyện tiếp" : "Chưa mở vòng huấn luyện tiếp";
  document.querySelector("aside").classList.toggle("ready", ready);
  byId("reason").textContent = ready ? "Đã qua kiểm định mô phỏng." :
    "Ứng viên giảm " + fmt(data.comparisons.time_wide.percent, 2) + "% chi phí khi hai bên cùng xét danh sách mở rộng. Tuy vậy, so với mốc thời gian cũ, tồn cuối kỳ tăng ở " +
    fmt(data.comparisons.time_only.extra_backlog) + " trong 4.320 cặp. Mô hình liên kho cũng chưa vượt học tại chỗ.";
  for (const reason of data.blockers) {
    const li = document.createElement("li");
    li.textContent = reason.split(" · ").map((part,i)=>i===0 ? methods.get(part) || part : part).join(" · "); byId("blockers").append(li);
  }
}

function learningCurve(data) {
  const plot = byId("plot"), slider = byId("round"), values = data.curve;
  if (values.length < 2 || values.some(r => ![r.local,r.active,r.veto].every(Number.isFinite))) return;
  byId("learning").hidden = false;
  slider.max = String(values.length);
  slider.value = slider.max;
  const scores = values.flatMap(r => [r.local,r.active]);
  const min = Math.min(...scores), max = Math.max(...scores);
  const pad = (max-min)*.12 || .0001, lo = Math.max(0,min-pad), hi = max+pad;
  const digits = Math.max(2,Math.min(7,Math.ceil(-Math.log10(hi-lo))+1));
  const start = digits*7+31, end = 18;
  let pointer, width, x, y;
  function focus() {
    const i = +slider.value - 1, r = values[i];
    byId("number").textContent = r.round + " / " + values.length;
    for (const key of ["local","active"]) byId(key).textContent = fmt(r[key], Math.max(5,digits));
    byId("veto").textContent = percent(r.veto);
    pointer.replaceChildren();
    svg(pointer,"line",{x1:x(i),x2:x(i),y1:8,y2:plot.clientHeight-31,stroke:"#9badab","stroke-dasharray":"4 3"});
    for (const key of ["active","local"]) svg(pointer,"circle",{
      cx:x(i),cy:y(r[key]),r:key==="active"?5:3.5,fill:key==="active"?"#00695e":"#e1602b",stroke:"white","stroke-width":1.5
    });
  }
  function draw() {
    width = plot.clientWidth;
    const bottom = plot.clientHeight - 31;
    x = i => start+(width-start-end)*i/(values.length-1);
    y = v => 12+(bottom-12)*(hi-v)/(hi-lo);
    plot.replaceChildren();
    for (let i=0;i<=4;i++) {
      const v=lo+(hi-lo)*i/4;
      svg(plot,"line",{x1:start,x2:width-end,y1:y(v),y2:y(v),stroke:"#d6dfdc"});
      svg(plot,"text",{x:start-10,y:y(v)+4,"text-anchor":"end"},fmt(v,digits));
    }
    const ticks = width<560 ? 3 : 6;
    for(let j=0;j<=ticks;j++){
      const i=Math.max(0,Math.round(values.length*j/ticks)-1);
      svg(plot,"text",{x:x(i),y:bottom+25,"text-anchor":"middle"},values[i].round);
    }
    for(const key of ["active","local"])svg(plot,"polyline",{
      points:values.map((r,i)=>x(i)+","+y(r[key])).join(" "),stroke:key==="active"?"#00695e":"#e1602b",
      "stroke-width":key==="active"?2.8:2,"stroke-dasharray":key==="active"?"none":"5 4",
      "stroke-linejoin":"round",fill:"none"
    });
    pointer=svg(plot,"g",{});
    focus();
  }
  slider.addEventListener("input",focus);
  function inspect(event) {
    const ratio = (event.clientX - plot.getBoundingClientRect().left - start) / (width-start-end);
    slider.value = String(1 + Math.round(Math.min(1,Math.max(0,ratio))*(values.length-1)));
    focus();
  }
  plot.addEventListener("pointermove",inspect);
  plot.addEventListener("pointerdown",inspect);
  draw();
  new ResizeObserver(draw).observe(plot);
}

function start(data) {
  if (!data?.cells?.length || !data.comparisons || !data.curve) return;
  for (const key of ["sites","days","seeds","rounds","episodes"]) byId(key).textContent = fmt(data[key]);
  document.querySelector(".filters").addEventListener("change",()=>renderBars(data));
  byId("showAll").addEventListener("change",()=>renderBars(data));
  for (const [key,label] of [...methods.entries()].slice(4)) {
    if (data.comparisons[key]) byId("reference").add(new Option(label,key));
  }
  byId("local-comparison").addEventListener("click",()=>{
    byId("reference").value = "local";
    renderComparisons(data);
  });
  byId("reference").addEventListener("change",()=>renderComparisons(data));
  renderBars(data);
  renderComparisons(data);
  renderGate(data);
  byId("experiment").hidden = false;
  byId("unavailable").hidden = true;
  learningCurve(data);
}

start(window.COSH_RESULTS);
