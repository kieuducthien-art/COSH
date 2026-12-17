"use strict";
(()=>{
  function table(id,label,headings,style){
    const wrap=element($(id),"div",undefined,"scroll");
    wrap.tabIndex=0;
    wrap.setAttribute("role","region");
    wrap.setAttribute("aria-label",label);
    const t=element(wrap,"table",undefined,style);
    t.setAttribute("aria-label",label);
    const head=t.createTHead().insertRow();
    for(const title of headings)element(head,"th",title).scope="col";
    return t.createTBody();
  }

  function start(body,key,title,sub,work){
    const row=body.insertRow();
    row.dataset.stage=key;
    if(work)row.dataset.work=work;
    const cell=element(row,"th");
    cell.scope="row";
    const a=element(cell,"a",title);
    a.href="#"+key;
    a.onclick=e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();
      if(work)mode=work;
      history.pushState(null,"",a.hash);
      render(key);
      $("panel").focus({preventScroll:true});
      $("panel").scrollIntoView({block:"start"});
    };
    if(sub)element(cell,"small",sub);
    return row;
  }

  function value(row,pair,smaller=false){
    if(!pair){
      element(row,"td","—","empty");
      return;
    }
    const [base,n]=pair;
    const cell=element(row,"td",fmt(n));
    if(base===null)return;
    const d=Number((n-base).toFixed(8));
    const change=d===0?"same":(d<0)===smaller?"good":"bad";
    element(cell,"small",(d>0?"+":"")+fmt(d),change);
    cell.title=fmt(base)+" → "+fmt(n);
  }

  const foundations=table("foundation","Mô hình và ví dụ kiểm thử",["Mốc","Thay đổi","Hiệu quả quan sát được"],"introTable");
  for(const [key,name,what,outcome] of [
    ["root","Gốc","Lưới 10 × 10, một đích cố định","Đo số bước của đường hợp lệ và số ô phải xét."],
    ["1","1 · Tìm đường","DFS, BFS, UCS, GBFS và A*","BFS và A* đi 24 bước, DFS đi 32 bước trong bài thử bên dưới. Chưa có số đo cùng bài cho UCS và GBFS."],
    ["2","2 · Tồn kho","Ghi đồng thời thay đổi ở ngăn và giỏ","Xe không lấy trùng món đã xuất. Ở bẫy 2, xe loại ngăn A đã hết hàng từ tick 0."],
    ["3","3 · Kệ ba tầng","Tính thời gian nâng theo độ cao","Với một món, tầng 3 tốn 3 tick, lâu hơn tầng 1 hai tick."],
    ["traps","3 · Chín bẫy","Kiểm tra trước, trong và sau khi di chuyển","Bẫy 1 ở bước lập kế hoạch, lấy đủ ba món theo cụm mất 65 tick so với 67 tick khi chọn gần nhất."]
  ]){
    const row=start(foundations,key,name);
    element(row,"td",what);
    element(row,"td",outcome);
  }

  const stat=table("foundation","Thử nghiệm trên cùng một bản đồ",["Thuật toán","Đối chứng","Số bước","Đỉnh mở"],"numeric");
  const staticRows=[
    ["Baseline DFS","DFS"],["Optimized DFS","DFS có hướng","Baseline DFS"],
    ["Baseline BFS","BFS"],["Bidirectional BFS","BFS hai chiều","Baseline BFS"],
    ["Baseline A*","A*","Baseline BFS"],["Weighted A* (2.0)","Weighted A* (w = 2)","Baseline A*"],
    ["IDA*","IDA*","Baseline A*"]
  ];
  for(const [key,name,ref] of staticRows){
    const row=start(stat,key.startsWith("Baseline")?"1":"search",name);
    element(row,"td",ref?ref.replace("Baseline ",""):"Mốc gốc");
    comparisons.static[key].forEach((n,i)=>value(row,[comparisons.static[ref]?.[i]??null,n],true));
  }

  element($("foundation"),"p","Ba bản đồ thử A* · Các biến thể giữ nguyên độ dài đường. Bảng ghi số đỉnh mở so với A* gốc trên từng bản đồ.");
  const bench=table("foundation","Đỉnh mở trên ba bản đồ",["Biến thể A*","Chữ U · 22 bước","Hành lang · 30 bước","Sàn mở · 22 bước"],"numeric");
  for(const [k,title] of [
    ["A* Baseline","A* gốc"],["A* Pruning","Cắt nhánh"],["A* Tie-breaking","Phá hòa"],
    ["A* Lookup + Tie-breaking","Tra bảng + phá hòa"]
  ]){
    const row=start(bench,"astar",title);
    for(const test of ["Trap","Corridor","Open"]){
      const ref=k==="A* Baseline"?null:comparisons.benchmarks["A* Baseline"][test][1];
      value(row,[ref,comparisons.benchmarks[k][test][1]],true);
    }
  }

  const trips=table("tripSummary","Hiệu quả bảy cấu hình một chuyến",
    ["Cấu hình","Đối chứng","Điểm ròng/ca","Giá trị giao/ca","Ca giao được","Xe cháy","Đỉnh mở/ca"],"numeric trip");
  for(const [key,title] of [
    ["4","4 · A*"],["dstar","4 · D* Lite"],["utility","4 · Utility"],["q","4 · Double-DQN"],
    ["4b","4B · DQN + D*"],["4c","4C · Học lại"],["guard","4C + Guard"]
  ]){
    const row=start(trips,key,title);
    const data=comparisons[key==="4"?"dstar":key];
    element(row,"td",key==="4"?"Mốc gốc":data.labels[0]);
    for(const k of ["net","delivered","success","burned","expanded"]){
      const pair=data.values[k];
      value(row,key==="4"?[null,pair[0]]:pair,lower.has(k));
    }
  }
  const result=element($("tripSummary"),"p",undefined,"conclusion");
  element(result,"a","Tầng 5 · 700 lượt đối chiếu").href=suite+"#overall";
  result.append(" — Utility dẫn đầu về điểm ròng. 4C + Guard giao thành công nhiều nhất. DQN + D* mở ít đỉnh nhất.");

  const fleet=table("fleetSummary","So sánh các phiên bản đội xe",
    ["Phiên bản","Điểm/ca","Chế độ","Đối chứng","Cặp ca","Giá trị giao/ca","Kiện Fill","Mana/ca","Xe cháy","Cạn pin","Sát người"],"numeric fleet");
  function fleetRow(key,work,data){
    const row=start(fleet,key,key.toUpperCase(),key==="5b"?"Utility · 3 xe":nodes[key][0],work);
    const v=data.values;
    value(row,v.total||v.net);
    element(row,"td",work==="mixed"?"Lấy + Fill":"Chỉ lấy");
    element(row,"td",data.labels[0]);
    element(row,"td",fmt(data.count));
    for(const k of ["delivered","fills","mana_used","burned","zero","close"]){
      const pair=k==="zero"?v.zero||v.depleted:v[k];
      value(row,pair,lower.has(k));
    }
  }
  const works=["pick","mixed"];
  for(const key of order.slice(order.indexOf("5b"),-1)){
    const data=comparisons[key];
    if(data.values)fleetRow(key,null,data);
    else for(const work of works)fleetRow(key,work,data[work]);
  }
  function filter(selected){
    for(const b of $("filters").children)b.setAttribute("aria-pressed",b.dataset.filter===selected);
    for(const row of fleet.rows)row.hidden=!!row.dataset.work&&selected!=="all"&&row.dataset.work!==selected;
  }
  for(const b of $("filters").children)b.onclick=()=>filter(b.dataset.filter);

  function complete(){
    const data=works.map(flowComparison);
    if(!data.every(Boolean)){
      $("flowNote").textContent="Chưa đủ cặp 5O và 5P để so sánh.";
      return;
    }
    works.forEach((work,i)=>fleetRow("5p",work,data[i]));
    filter($("filters").querySelector('[aria-pressed="true"]').dataset.filter);
    $("flowNote").textContent="5P · Sát người là tổng lượt xe–tick cách người tối đa một ô. "+gateData.independentNote;
  }
  if(flowLoaded)complete();
  else{
    window.addEventListener("flow-ready",complete,{once:true});
    window.addEventListener("flow-error",()=>{
      $("flowNote").textContent="Chưa tải được 5P. Hãy tải lại trang để xem hai dòng cuối.";
    });
    loadFlow();
  }
})();
