(() => {
  const node = id => document.getElementById("tr-" + id);
  const records = JSON.parse(node("data").textContent);
  const keys = ["split", "start", "end", "ref", "mode", "scale", "battery", "point"];
  const ui = Object.fromEntries(keys.map(key => [key, node(key)]));
  const fmt = new Intl.NumberFormat("vi-VN", {maximumFractionDigits: 2});
  const text = x => x == null ? "—" : fmt.format(x);
  const labels = ["Điểm giao hàng", "Kiện fill", "Chuyến rỗng", "Mana tiêu hao", "Xe cháy", "Xe cạn pin"];
  const numbers = () => [1, 2, 3, 4, 5, ui.battery.value === "zero" ? 6 : 7];
  let available = [], points = [];

  function options(select, items, preferred) {
    select.replaceChildren(...items.map(([key, label]) => new Option(label, key)));
    if (items.some(([key]) => key === preferred)) select.value = preferred;
  }
  const runs = point => point.values[ui.mode.value];
  const selected = () => points[ui.point.selectedIndex];
  function measure(point, policy, metric) {
    const row = runs(point)[policy];
    if (row?.[metric] == null) return null;
    return ui.scale.value === "rate" ? row[metric] * 100 / row[0] : row[metric];
  }

  function prepare(initial = false, keepRange = false) {
    available = records.filter(p => p.split === ui.split.value && runs(p));
    const list = available.map(p => [p.version, p.version]);
    const has = value => keepRange && available.some(p => p.version === value);
    const first = initial ? "5AC" : has(ui.start.value) ? ui.start.value : available[0].version;
    const last = has(ui.end.value) ? ui.end.value : available.at(-1).version;
    options(ui.start, list, first);
    options(ui.end, list, last);
    setRange(initial);
  }

  function setRange(initial = false) {
    points = available.slice(ui.start.selectedIndex, ui.end.selectedIndex + 1);
    const counts = new Map();
    for (const p of points) {
      for (const key of Object.keys(runs(p))) {
        if (key !== p.focus) counts.set(key, (counts.get(key) || 0) + 1);
      }
    }
    const refs = [...counts].sort((a,b) => b[1] - a[1]);
    const preferred = initial ? "5AB" : ui.ref.value;
    const ref = counts.has(preferred) || preferred === "" ? preferred : refs[0]?.[0];
    options(ui.ref, [["", "Không đối chứng"], ...refs.map(([key]) => [key, key])], ref);
    ui.ref.disabled = !refs.length;
    options(ui.point, points.map(p => [p.version, p.version + " · " + p.date.slice(0,5)]),
      !initial && points.some(p => p.version === ui.point.value) ? ui.point.value : points.at(-1).version);
    display();
  }

  function chart(metric, label, index) {
    const current = selected();
    const reference = ui.ref.value;
    const focus = points.map(p => measure(p, p.focus, metric));
    const other = points.map(p => p.focus === reference ? null : measure(p, reference, metric));
    const values = [...focus, ...other].filter(v => v != null);
    const card = document.createElement("div");
    card.className = "trend-card";
    const heading = document.createElement("h3");
    heading.textContent = label;
    card.append(heading);
    const stats = document.createElement("div");
    stats.className = "trend-values";
    for (const [name, value] of [[current.version, focus[index]], [reference === current.focus ? "" : reference, other[index]]]) {
      if (!name) continue;
      const item = document.createElement("span");
      item.textContent = name + "  ";
      const valueEl = document.createElement("b");
      valueEl.textContent = text(value);
      item.append(valueEl);
      stats.append(item);
    }
    card.append(stats);
    if (!values.length) {
      const msg = document.createElement("p");
      msg.className = "trend-missing";
      msg.textContent = "Chưa ghi chỉ số này trong khoảng đã chọn.";
      card.append(msg);
      return card;
    }

    const top = Math.max(1, ...values);
    const left = 69, right = 392, bottom = 119;
    const x = i => points.length === 1 ? (left + right) / 2 : left + (right - left) * i / (points.length - 1);
    const y = v => bottom - 103 * v / top;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 410 154");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label + " từ " + points[0].version + " đến " + points.at(-1).version);
    function mark(tag, attrs, value) {
      const el = document.createElementNS(svg.namespaceURI, tag);
      for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, val);
      if (value != null) el.textContent = value;
      svg.append(el);
      return el;
    }
    for (const v of [0,top/2,top]) {
      mark("line", {x1:left,x2:right,y1:y(v),y2:y(v),stroke:"#dce6e1"});
      mark("text", {x:left-8,y:y(v)+4,"text-anchor":"end"},text(v));
    }
    mark("line", {x1:x(index),x2:x(index),y1:8,y2:bottom,stroke:"#839997","stroke-dasharray":"3 3"});
    for (const [series,color] of [[other,"#ad6026"],[focus,"#007468"]]) {
      let path = "";
      series.forEach((v,i) => {
        if (v != null) path += (series[i-1] == null ? "M" : "L") + x(i) + " " + y(v);
      });
      mark("path", {d:path,fill:"none",stroke:color,"stroke-width":2,"stroke-linejoin":"round"});
      series.forEach((v,i) => {
        if (v == null) return;
        mark("circle", {cx:x(i),cy:y(v),r:i === index ? 4.8 : 2.3,fill:color,
          stroke:i === index ? "white" : color,"stroke-width":i === index ? 1.5 : 0});
      });
    }
    const last = points.length - 1;
    const ticks = new Set([0, Math.round(last/2), last]);
    ticks.forEach(i => mark("text", {x:x(i),y:142,"text-anchor":i === last && last ? "end" : "middle"},
      points[i].version));
    points.forEach((p,i) => {
      const a = i === 0 ? left - 10 : (x(i-1)+x(i))/2;
      const b = i === last ? right + 10 : (x(i+1)+x(i))/2;
      const hit = mark("rect", {x:a,y:0,width:b-a,height:132,fill:"transparent"});
      const title = document.createElementNS(svg.namespaceURI,"title");
      title.textContent = p.date + " · " + p.version + " · " + text(focus[i])
        + (other[i] == null ? "" : " / " + reference + " · " + text(other[i]));
      hit.append(title);
      hit.addEventListener("click", () => choose(i));
    });
    card.append(svg);
    return card;
  }

  function detail(p) {
    const metrics = numbers();
    const mode = ui.scale.value === "rate" ? "trên 100 lượt" : "tổng số";
    node("info").textContent = p.date + " · " + p.version + " · " + ui.split.selectedOptions[0].text
      + " · " + mode + " · " + text(runs(p)[p.focus][0]) + " lượt mỗi thuật toán";
    const table = document.createElement("table");
    const header = table.createTHead().insertRow();
    for (const label of ["Thuật toán","Lượt",...labels]) {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = label;
      header.append(th);
    }
    const tbody = table.createTBody();
    const policies = [p.focus,...Object.keys(runs(p)).filter(name => name !== p.focus)];
    for (const name of policies) {
      const row = tbody.insertRow();
      if (name === ui.ref.value && name !== p.focus) row.className = "ref";
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = name;
      row.append(th);
      row.insertCell().textContent = text(runs(p)[name][0]);
      for (const metric of metrics) row.insertCell().textContent = text(measure(p,name,metric));
    }
    node("details").replaceChildren(table);
    node("files").replaceChildren("Nguồn CSV ");
    for (const stem of p.sources) {
      const a = document.createElement("a");
      a.href = "https://github.com/kieuducthien-art/COSH/blob/main/results/" + stem + ".csv";
      a.textContent = stem + ".csv";
      node("files").append(a, " ");
    }
  }

  function display() {
    const i = ui.point.selectedIndex;
    const p = selected();
    node("count").textContent = points.length + " mốc · " + points[0].date.slice(0,5)
      + " – " + points.at(-1).date + " · " + ui.scale.selectedOptions[0].text;
    node("base").hidden = !ui.ref.value;
    node("base").textContent = "Đối chứng " + ui.ref.value;
    node("charts").replaceChildren(...numbers().map((metric,j) => chart(metric,labels[j],i)));
    node("prev").disabled = i === 0;
    node("next").disabled = i === points.length - 1;
    detail(p);
  }
  function choose(i) {
    ui.point.selectedIndex = i;
    display();
  }
  ui.start.onchange = () => {
    if (ui.start.selectedIndex > ui.end.selectedIndex) ui.end.value = ui.start.value;
    setRange();
  };
  ui.end.onchange = () => {
    if (ui.end.selectedIndex < ui.start.selectedIndex) ui.start.value = ui.end.value;
    setRange();
  };
  ui.split.onchange = () => prepare();
  ui.mode.onchange = () => prepare(false, true);
  ui.point.onchange = ui.scale.onchange = ui.battery.onchange = ui.ref.onchange = display;
  node("prev").onclick = () => choose(ui.point.selectedIndex-1);
  node("next").onclick = () => choose(ui.point.selectedIndex+1);
  function reset() {
    for (const key of ["split","mode","scale","battery"]) ui[key].selectedIndex = 0;
    prepare(true);
  }
  node("reset").onclick = reset;
  reset();
})();
