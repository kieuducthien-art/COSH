(() => {
  const byId = id => document.getElementById(id);
  const data = JSON.parse(byId("inventory").textContent);
  const files = data.files.map(([name, group, kind, rows, fields]) =>
    ({ name, group, kind, rows, fields }));
  const format = new Intl.NumberFormat("vi-VN");
  const number = n => format.format(n);
  const countRows = list => list.reduce((n, f) => n + f.rows, 0);
  const units = document.querySelectorAll("#du-lieu [data-unit]");
  const group = byId("group"), kind = byId("kind"), query = byId("query");
  let scope = files;
  let unit = "files";

  function add(parent, tag, text, className) {
    const el = document.createElement(tag);
    if (text !== null) el.textContent = text;
    if (className) el.className = className;
    parent.append(el);
    return el;
  }

  function renderList() {
    const search = query.value.trim().toLowerCase();
    const matches = scope.filter(f => (kind.value === "-1" || f.kind === +kind.value)
      && f.name.toLowerCase().includes(search));
    byId("found").textContent = number(matches.length) + " tệp · " + number(countRows(matches)) + " dòng";
    const list = byId("csv-list");
    list.replaceChildren();
    for (const f of matches) {
      const row = add(list, "li", null);
      add(row, "a", f.name).href = data.repo + encodeURIComponent(f.name);
      add(row, "span", data.kinds[f.kind]);
      add(row, "b", number(f.rows) + " dòng");
    }
  }

  function showSources(i) {
    kind.value = String(i);
    query.value = "";
    byId("sources").open = true;
    renderList();
    byId("summary").focus({ preventScroll: true });
    byId("sources").scrollIntoView({block: "start"});
  }

  function renderBars() {
    const bars = byId("bars");
    bars.replaceChildren();
    const values = data.kinds.map((label, i) => {
      const items = scope.filter(f => f.kind === i);
      return unit === "files" ? items.length : countRows(items);
    });
    const max = Math.max(1, ...values);
    data.kinds.forEach((label, i) => {
      const bar = add(bars, "button", null, "bar");
      bar.type = "button";
      bar.disabled = !values[i];
      add(bar, "span", label);
      const line = add(bar, "span", null, "track");
      add(line, "i", null).style.width = (100 * values[i] / max) + "%";
      add(bar, "b", number(values[i]));
      bar.addEventListener("click", () => showSources(i));
    });
    units.forEach(btn => btn.setAttribute("aria-pressed", String(btn.dataset.unit === unit)));
  }

  function render() {
    scope = files.filter(f => group.value === "-1" || f.group === +group.value);
    const train = scope.filter(f => f.kind === 0);
    const n = countRows(train);
    const totals = byId("totals");
    totals.replaceChildren();
    for (const [label, value] of [["Tệp CSV", scope.length], ["Dòng dữ liệu", countRows(scope)],
      ["Tệp huấn luyện", train.length], ["Ca train đã lưu", n]]) {
      const stat = add(totals, "div", null);
      add(stat, "span", label);
      add(stat, "strong", number(value));
    }
    renderBars();
    const mix = byId("mix");
    mix.replaceChildren();
    if (!n) add(mix, "p", "Nhóm này chưa có tệp huấn luyện.");
    for (const [key, [title, ...labels]] of Object.entries(data.fields)) {
      if (!n) break;
      const part = add(mix, "div", null);
      add(part, "strong", title);
      const line = add(part, "div", null, "stack");
      const legend = add(part, "div", null, "legend");
      labels.forEach((label, i) => {
        const value = train.reduce((sum, f) => sum + f.fields[key][i], 0);
        if (!value) return;
        const color = "series" + i;
        const segment = add(line, "span", null, color);
        segment.style.width = (100 * value / n) + "%";
        segment.title = label + " · " + (100 * value / n).toLocaleString("vi-VN",
          {maximumFractionDigits: 1}) + "%";
        const item = add(legend, "span", null);
        add(item, "i", null, color);
        add(item, "span", label + " ");
        add(item, "b", number(value));
      });
    }
    if (byId("sources").open) renderList();
  }

  data.groups.forEach((name, i) => group.add(new Option(name, i)));
  data.kinds.forEach((name, i) => kind.add(new Option(name, i)));
  group.addEventListener("change", render);
  units.forEach(btn => btn.addEventListener("click", () => {
    unit = btn.dataset.unit;
    renderBars();
  }));
  byId("sources").addEventListener("toggle", () => {
    if (byId("sources").open) renderList();
  });
  kind.addEventListener("change", renderList);
  query.addEventListener("input", renderList);
  byId("reset").addEventListener("click", () => {
    group.value = kind.value = "-1";
    query.value = "";
    render();
  });
  render();
})();
