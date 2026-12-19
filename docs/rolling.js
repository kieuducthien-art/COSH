"use strict";
const el = id => document.getElementById(id);
const names = {reserve:"Dự phòng lối đông",admission:"Ước lượng theo ô",guard:"Giới hạn chặt",recheck:"Kiểm tra lại"};
const methods = {
  reserve:"Sau tick 15, nếu lửa còn cách mép đông tối đa 6 ô, xe từ chối nhận thêm việc ở phía nam đám cháy khi điểm phục vụ cách cửa ít nhất 18 bước và xa hơn vị trí hiện tại ít nhất 3 bước. Xe ưu tiên các điểm fill gần và ghép đơn có rủi ro thấp.",
  admission:"Xe tính thời điểm muộn nhất có thể rời mỗi ô trên các đường ngắn nhất về cửa, rồi trừ thời gian đi và nâng hàng.",
  guard:"Xe giới hạn thêm thời điểm qua lối bắc, lối đông và vùng kệ dễ cháy dựa trên vị trí lửa ban đầu. Khi đường trống, xe ưu tiên đi thẳng.",
  recheck:"Xe kiểm tra lại thời gian qua hai lối theo mặt lửa hiện tại, kể cả khi đang làm đơn. Khi chọn điểm fill, xe cân nhắc quãng đường và các kiện có thể lấy kèm."
};
const stage24 = new URLSearchParams(location.search).get("stage")==="24";
const stage25 = new URLSearchParams(location.search).get("stage")==="25";
const stage28 = new URLSearchParams(location.search).get("stage")==="28";
const stage27 = stage28 || new URLSearchParams(location.search).get("stage")==="27";
const stage26 = stage27 || new URLSearchParams(location.search).get("stage")==="26";
const dataset = stage28 ? relayData : stage27 ? timedData : stage26 ? quoteData : stage25 ? remainingData : stage24 ? tourData : rollingData;
const files = stage28 ? {revised:"Bảng sau sửa",retest:"4.800 lượt sau sửa",panel:"Bảng tổng hợp",dev:"2.160 kho đã biết",independent:"240 kho mới",intervals:"Khoảng 95%"} : stage27 ? {revised:"Bảng sau sửa",retest:"4.320 lượt sau sửa",panel:"Kết quả",dev:"1.920 kho cũ",independent:"240 kho mới",intervals:"Khoảng 95%"} : stage26 ? {revised:"Sau sửa",retest:"3.840 lượt",panel:"Bảng tổng hợp",independent:"Nhóm D",dev:"Chạy lại",intervals:"Khoảng 95%"} : stage25 ? {panel:"Bảng tổng hợp",east:"Lối đông",final:"Nhóm C",safety:"Kiểm tra sau sửa",blind:"Nhóm B",fresh:"Lần đầu",retest:"Chạy lại",intervals:"Khoảng 95%",dev:"Kho phát triển"} : stage24 ? {panel:"Bảng tổng hợp",training:"Huấn luyện",validation:"Chọn trọng số",dev:"Trước sửa",revised:"Sau sửa"} : {comparison:"Bảng tổng hợp",...names};
if(stage28){
  el("nextLab").href="rolling.html?stage=27&sample=review";
  el("nextLab").textContent="5AC.27R · Nhóm E ↗";
  document.title="COSH · 5AC.28 · Chuyển đơn giữa ba xe";
  document.querySelector(".hero .tag").textContent="5AC.28 · Ba xe và năm người đi bộ";
  document.querySelector("h1").textContent="Xe nào nên nhận đơn tiếp theo?";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("cohort").replaceChildren(new Option("F · 240 kho mới","independent"),new Option("Chạy lại · 2.160 kho","known"));
  dataset.rows.push(...relayRevision.rows);
  dataset.incidents.push(...relayRevision.incidents,...relayRevision.incidents.map(row=>({...row,sample:"combined"})));
  const revisedSamples=["combined","review","retest"];
  el("cohort").add(new Option("Sau sửa · 2.400 kho","combined"));
  el("cohort").add(new Option("F sau sửa · 240 kho","review"));
  el("cohort").add(new Option("Sau sửa · 2.160 kho","retest"));
  const selected=new URLSearchParams(location.search).get("sample");
  if(["known",...revisedSamples].includes(selected))el("cohort").value=selected;
  function relayPlans(){
    const keys=["5AC.28","5AC.27R"];
    const revised=revisedSamples.includes(el("cohort").value);
    if(revised)keys.unshift("5AC.28R");
    el("plan").replaceChildren(...keys.map(name=>new Option(name,name)));
    document.title=revised?"COSH · 5AC.28R · Chạy lại sau sửa":"COSH · 5AC.28 · Chuyển đơn giữa ba xe";
    document.querySelector(".hero .tag").textContent=revised?"5AC.28R · Chạy lại sau sửa":"5AC.28 · Ba xe và năm người đi bộ";
    document.querySelector(".hero p").textContent=revised?
      "Sau sự cố ở kho 1163131, xe kiểm tra lối bắc trước khi đi qua cụm kệ dễ cháy. Các nhóm sau sửa đều đã dùng để phát triển. Chọn nhóm F ban đầu để xem thử nghiệm độc lập của 5AC.28.":
      "Đội xe tính thời gian chờ đồng đội và chi phí đi thêm trước khi xuất xe. Nhóm F có 40 kho mới ở mỗi khoảng cách từ 13 đến 18 ô. Có thể xem riêng 2.160 kho đã dùng để phát triển thuật toán.";
    el("alternate").href="bao-cao-5ac.pdf#page="+(revised?121:117);
    el("alternate").textContent=revised?"Phân tích 5AC.28R ↗":"Phân tích 5AC.28 ↗";
  }
  relayPlans();
  el("cohort").addEventListener("change",relayPlans);
  names["5AC.28R"]="5AC.28R";
  methods["5AC.28R"]="Khi lối đông thu hẹp và lửa còn cách kệ tối đa 5 ô, xe tránh đi sâu về phía tây nếu kệ sát lối bắc. Trong chế độ chỉ lấy, một trong các quy tắc khuyến khích xuất xe giảm ngưỡng từ 52 xuống 50 mana. Đây là kết quả chạy lại sau khi xem sự cố nhóm F.";
  Object.assign(names,{"5AC.28":"5AC.28","5AC.27R":"5AC.27R"});
  methods["5AC.28"]="Ba mạng Double-DQN đã học ở 5AC.24 chấm điểm các phương án. Khi chỉ lấy hàng, xe ở cửa có thể đề nghị nhận phần việc dự kiến của xe khác nếu chờ quá lâu hoặc đi vòng tốn nhiều mana. Xe ưu tiên đơn còn trống có điểm cao hơn chờ. Đơn đang thực hiện vẫn được giữ. Đội kiểm tra lại lối về khi lửa lan nhanh.";
  methods["5AC.27R"]="Sau các sự cố ở nhóm E, xe từ chối thêm việc khi lửa lan nhanh về phía lối bắc, lối đông hoặc kệ dễ cháy cạnh cửa.";
  document.querySelector("#data").previousElementSibling.textContent="Cùng đơn hàng, năm người đi bộ và lửa dây chuyền. Các bản 5AC có tăng tốc. 5O, 5S và 5AB giữ tốc độ gốc. Kết quả phản ánh hiệu quả của toàn hệ thống.";
}else if(stage27){
  el("nextLab").href="rolling.html?stage=26&sample=retest";
  el("nextLab").textContent="5AC.26R · Chạy lại ↗";
  document.title="COSH · 5AC.27 · Thời gian về cửa";
  document.querySelector(".hero .tag").textContent="5AC.27 · Ba xe và năm người đi bộ";
  document.querySelector("h1").textContent="Còn đủ thời gian để lấy thêm một kiện?";
  document.querySelector(".hero p").textContent="Nhóm E gồm 240 kho mới, chia đều cho sáu khoảng cách từ lửa đến cửa. Chọn lại 1.920 kho đã biết để xem kết quả trong quá trình phát triển. Mỗi kho chạy cả hai chế độ. Kết quả sau sửa đã dùng thông tin từ nhóm E.";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("cohort").replaceChildren(new Option("E · 240 kho mới","independent"),new Option("Chạy lại · 1.920 kho","known"));
  dataset.rows.push(...timedRevision.rows);
  dataset.incidents.push(...timedRevision.incidents);
  el("cohort").add(new Option("E sau sửa · 240 kho","review"));
  el("cohort").add(new Option("1.920 kho sau sửa","retest"));
  const selected=new URLSearchParams(location.search).get("sample");
  if(["known","review","retest"].includes(selected))el("cohort").value=selected;
  function selectTimed(){
    const keys=["5AC.27","5AC.26R"];
    if(["review","retest"].includes(el("cohort").value))keys.unshift("5AC.27R");
    el("plan").replaceChildren(...keys.map(name=>new Option(name,name)));
  }
  selectTimed();
  el("cohort").addEventListener("change",selectTimed);
  names["5AC.27R"]="5AC.27R";
  methods["5AC.27R"]="Bản sửa sau khi xem sự cố ở nhóm E. Xe kiểm tra số ô cháy, mức thu hẹp lối bắc và lối đông, cùng khoảng cách tới kệ dễ cháy. Khi đám cháy mở rộng nhanh, đội bỏ các việc ở xa để về sớm. Hai mẫu sau sửa đều đã được dùng trong quá trình phát triển.";
  Object.assign(names,{"5AC.26R":"5AC.26R","5AC.27":"5AC.27"});
  methods["5AC.27"]="Giữ ba mạng Double-DQN đã huấn luyện ở 5AC.24. Xe xét các điểm lấy cách cửa tới 28 bước khi dự báo còn đường về. Khi cả hai lối thu hẹp, xe quay lại giới hạn 24 bước cho phép xét bổ sung. Nếu hàng dễ cháy nằm trong bán kính 9 ô quanh cửa, phần đi thêm và nâng hàng của bước xét này được giới hạn ở 26. Xe có thể chờ một nhịp để tránh đi vòng nếu vùng chờ còn an toàn.";
  methods["5AC.26R"]="Bản trước định giá đơn theo thời gian xe khác sắp rảnh. Xe có hàng tránh nhận thêm đơn đi sâu khi hai lối thoát cùng hẹp.";
  el("alternate").href="bao-cao-5ac.pdf#page=113";
  el("alternate").textContent="Phân tích 5AC.27 ↗";
  document.querySelector("#data").previousElementSibling.textContent="Các thuật toán dùng chung đơn hàng, người đi bộ và lửa dây chuyền. 5O, 5S và 5AB giữ tốc độ gốc. Hai bản 5AC có thể tăng tốc. Phép đo so sánh toàn hệ thống và không tách riêng tác động của mạng.";
}else if(stage26){
  document.title="COSH · 5AC.26 · So sánh trên kho mới";
  document.querySelector(".hero .tag").textContent="5AC.26 · Ba xe và năm người đi bộ";
  document.querySelector("h1").textContent="Khi nào nên nhường đơn cho xe khác?";
  document.querySelector(".hero p").textContent="Xe so chi phí nhận thêm đơn với chi phí của đồng đội sau khi nâng hàng. Nhóm D có 240 kho mới, mỗi khoảng cách có 40 kho. Xem riêng 1.680 kho đã dùng để tìm lỗi trong mục Chạy lại. Bản 5AC.26R dùng lại cả nhóm D sau khi sửa lỗi.";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("cohort").replaceChildren(new Option("D · 240 kho mới","independent"),new Option("Chạy lại · 1.680 kho","known"));
  el("cohort").add(new Option("Sau sửa · 1.920 kho","retest"));
  el("cohort").add(new Option("D sau sửa · 240 kho","review"));
  function selectQuote(){
    const tag=el("cohort").value;
    const keys=["5AC.26","5AC.25T"];
    if(tag==="retest"||tag==="review")keys.unshift("5AC.26R");
    el("plan").replaceChildren(...keys.map(name=>new Option(name,name)));
  }
  const sample26=new URLSearchParams(location.search).get("sample");
  if(["known","independent","retest","review"].includes(sample26))el("cohort").value=sample26;
  selectQuote();
  el("cohort").addEventListener("change",selectQuote);
  dataset.rows.push(...quoteRevision.rows);
  for(const incident of quoteRevision.incidents){
    dataset.incidents.push({...incident,sample:"retest"});
    if(incident.seed>=1143000)dataset.incidents.push({...incident,sample:"review"});
  }
  names["5AC.26R"]="5AC.26R";
  methods["5AC.26R"]="Chạy lại sau khi thấy sự cố ở kho 1143102. Xe đã có hàng tránh đi sâu hơn sáu ô để lấy tiếp khi cả hai lối về thu hẹp. Bộ điều phối cũng cập nhật dự báo thời gian qua kệ và chi phí xuất xe. Phép thử độc lập của bản sửa nằm ở bảng 5AC.27, nhóm E.";
  el("alternate").href="bao-cao-5ac.pdf#page=109";
  el("alternate").textContent="Phân tích 5AC.26 ↗";
  document.querySelector("#data").previousElementSibling.textContent="Mỗi kho chạy hai chế độ với cùng lửa, người và đơn hàng giữa các phương án. 5O, 5S và 5AB giữ cách di chuyển gốc. Xe 5AC có thể tăng tốc. So sánh này đo hiệu quả của cả hệ thống.";
  Object.assign(names,{"5AC.26":"5AC.26","5AC.25T":"5AC.25T"});
  methods["5AC.26"]="Giữ ba mạng Double-DQN của 5AC.24. Khi xuất phát, xe xét giá trị đơn có thể ghép sau khi fill và chi phí đi thêm. Nếu đồng đội sắp rảnh và có thể tiết kiệm hơn 2 đơn vị sau khi tính độ trễ (3 với đơn từ 36 điểm có chi phí tối đa 16 mana), xe nhường cơ hội. Bộ điều phối xét lại khi phân việc. Mỗi điểm lấy thêm cần đủ thời gian về theo dự báo lửa từng ô.";
  methods["5AC.25T"]="Xe đang làm nhiệm vụ cũng kiểm tra độ rộng lối đông khi lối bắc thu hẹp. Khi ghép đơn, xe so với cơ hội nhận việc của đồng đội trong sáu nhịp kế tiếp.";
}
if(stage25){
  document.title="COSH · 5AC.25 · Xuất xe và chuyển việc";
  document.querySelector(".hero .tag").textContent="5AC.25 · Ba xe và năm người đi bộ";
  document.querySelector("h1").textContent="Tiết kiệm được bao nhiêu khi ghép đơn?";
  document.querySelector(".hero p").textContent="Mỗi kho chạy hai chế độ, cùng lửa, người và đơn hàng cho mọi phương án trong từng chế độ. Mỗi nhóm A, B, C có 240 kho. Lần kiểm tra độc lập của 5AC.25 dùng nhóm A, 5AC.25R dùng B và 5AC.25S dùng C. 5AC.25T chỉ chạy lại các kho đã biết. Mỗi ô kết quả bên dưới ghi rõ mốc so sánh.";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("cohort").replaceChildren(new Option("Tất cả · 1.680 kho","all"),new Option("C · 240 kho","final"),new Option("B · 240 kho","blind"),new Option("A · 240 kho chạy lại","fresh"),new Option("960 kho phát triển","dev"));
  document.querySelector("#data").previousElementSibling.textContent="5O, 5S và 5AB giữ cơ chế di chuyển gốc trong cùng môi trường lửa dây chuyền. Dòng 5AC có thể tăng tốc. Khi chọn tất cả các kho, bảng chỉ liệt kê các bản đã chạy đủ cả bốn nhóm. Các số cộng gộp có cả dữ liệu từng dùng để sửa lỗi.";
  el("nextLab").textContent="Sự cố 1113170 ↗";
  el("nextLab").href="cadence.html?version=25r&ref=5AC.25&seed=1113170&tick=21";
  const incident=document.createElement("a");
  incident.href="cadence.html?version=25&ref=5AC.25R&seed=1123068&mode=pick&tick=6";
  incident.textContent="Sự cố 1123068 ↗";
  el("nextLab").after(incident);
  const east=document.createElement("a");
  east.href="cadence.html?version=25t&ref=5AC.25S&seed=1133064&mode=pick&tick=18";
  east.textContent="Nhóm C · 240 kho ↗";
  east.href="cadence.html?version=25";
  incident.after(east);
  el("replay").href="cadence.html?version=25";
  el("replay").textContent="Phát lại 5AC.25 ↗";
  function selectVersions(){
    const current=el("plan").value;
    const tag=el("cohort").value;
    const plans=["5AC.25T","5AC.25S","5AC.25R",...(["all","final"].includes(tag)?[]:["5AC.25"]),...(["dev","fresh"].includes(tag)?["5AC.24R"]:[])];
    el("plan").replaceChildren(...plans.map(key=>new Option(key,key)));
    if(plans.includes(current))el("plan").value=current;
  }
  selectVersions();
  el("cohort").addEventListener("change",selectVersions);
  Object.assign(names,{"5AC.25T":"5AC.25T","5AC.25S":"5AC.25S","5AC.25R":"5AC.25R","5AC.25":"5AC.25","5AC.24R":"5AC.24R"});
  methods["5AC.25"]="Giữ ba mạng Double-DQN của 5AC.24. Tại cửa, xe trừ chi phí đi thêm và rủi ro về rỗng khi chọn kiện fill. Trên đường, xe ưu tiên nhường đơn nếu đồng đội có thể tiết kiệm hơn 4,8 mana. Trước khi hủy việc sát kệ, xe kiểm tra từng ô về cửa theo khoảng cách tới lửa và hàng dễ cháy.";
  methods["5AC.25R"]="Bổ sung dự phòng bốn nhịp khi xe đã có hàng định nhận đơn xa hơn về phía tây. Tại cửa, xe từ chối chuyến fill lẻ từ 38 mana nếu xác suất ước tính về rỗng trên 7%. "+methods["5AC.25"];
  methods["5AC.25S"]="Xe kiểm tra tốc độ lửa tiến gần cụm kệ ở từng nhịp, kể cả khi đã xuất phát. Nếu lối về có thể bị chặn, xe quay về sớm. Bản này giữ dự phòng lối bắc của 5AC.25R và áp dụng lại cách chọn chuyến fill của 5AC.25. "+methods["5AC.25"];
  methods["5AC.25T"]="Chạy lại sau khi quan sát hai ca cháy ở nhóm C. Khi lối bắc còn tối đa ba ô và lối đông thu hẹp, kiểm tra thời gian về qua mép đông cho cả nhiệm vụ đang làm. Bản này chưa được đánh giá độc lập. "+methods["5AC.25S"];
  methods["5AC.24R"]="Kiểm tra lối đông khi ghép đơn xa trên xe đã có hàng. Điều chỉnh chi phí lấy hàng và điểm ưu tiên fill.";
}
if(stage24){
  document.title="COSH · 5AC.24 · Phân công và chuyển giao";
  document.querySelector(".hero .tag").textContent="5AC.24 · Thử nghiệm trên kho đã biết";
  document.querySelector("h1").textContent="Khi nào nên nhận thêm đơn?";
  document.querySelector(".hero p").textContent="Double-DQN xét thêm 12 đặc trưng về lối đông, chi phí và hàng có thể ghép. Bản 5AC.24R kiểm tra lại đường về khi xe đã chở hàng. Chọn nhóm 240 kho để tách ảnh hưởng của huấn luyện khỏi thay đổi quy tắc.";
  el("sample").hidden=false;
  el("sample").style.display="flex";
  el("alternate").textContent="5AC.23 · Đường về ↗";
  el("alternate").href="rolling.html";
  Object.assign(names,{"5AC.24R":"5AC.24R","5AC.24":"5AC.24","5AC.24-before":"5AC.24 trước học","5AC.23":"5AC.23","5AC.22":"5AC.22"});
  Object.assign(methods,{
    "5AC.24R":"Cùng trọng số với 5AC.24. Khi xe đã lấy hàng, bộ điều phối kiểm tra khả năng qua lối đông trước khi ghép thêm một điểm xa. Nó cũng điều chỉnh giá các chuyến fill và các đơn lấy tốn nhiều mana.",
    "5AC.24":"Huấn luyện 512 lượt. Trọng số ở lượt 256 đạt điểm tốt nhất trên 64 kho xác thực. Có hai ca cháy trong 960 kho phát triển, đều ở chế độ chỉ lấy.",
    "5AC.24-before":"Cùng quy tắc với 5AC.24. Giữ trọng số 5AC.22, đặt trọng số của 12 đầu vào mới bằng 0.",
    "5AC.23":methods.reserve,
    "5AC.22":"Mốc 5AC.22 kiểm tra lối hẹp và cho xe vòng qua đầu kệ."
  });
  function selectPlans(){
    const current=el("plan").value;
    const keys=["5AC.24R","5AC.24",...(el("cohort").value==="pilot"?["5AC.24-before"]:[]),"5AC.23","5AC.22"];
    el("plan").replaceChildren(...keys.map(key=>new Option(names[key],key)));
    if(keys.includes(current))el("plan").value=current;
  }
  selectPlans();
  el("cohort").addEventListener("change",selectPlans);
}
const fmt = n => n == null ? "—" : n.toLocaleString("vi-VN",{maximumFractionDigits:2});
const metrics = [
  ["delivered","Điểm giao","5O",1],["fills","Kiện fill","5S",1],
  ["empty_returns","Chuyến về rỗng","5AB",-1],["mana_used","Mana tiêu hao","5AB",-1]
];
function energySummary(rows, plan, mode, byName) {
  el("efficiency").hidden=false;
  const selected=byName[plan];
  const goals=metrics.filter(([key])=>mode!=="pick"||key!=="fills");
  const hits=goals.filter(([key,,ref,sign])=>sign*(selected[key]-byName[ref][key])>0);
  const rate=(amount,base,unit="")=>base?fmt(100*amount/base)+unit:"—";
  el("outcome").textContent=plan+" đạt "+hits.length+"/"+goals.length+" mục tiêu về sản lượng và chi phí. Tỷ lệ về rỗng tính trên mọi lần xuất xe. Chi phí xoay đã nằm trong tổng mana.";
  el("effRows").innerHTML=rows.map(d=>`<tr class="${d.name===plan?"selected":""}"><th scope="row">${d.name}</th><td>${rate(d.delivered,d.mana_used)}</td><td>${mode==="pick"?"—":rate(d.fills,d.mana_used)}</td><td>${rate(d.empty_returns,d.departures,"%")}</td><td>${fmt(d.turn_cost)} mana</td></tr>`).join("");
}
function distanceComparison(plan,mode,cohort,gap){
  el("byDistance").hidden=false;
  const cases=(cohort==="combined"?400:cohort==="retest"?(stage28?360:320):cohort==="known"?(stage28?360:stage27?320:280):40)*(mode==="both"?2:1);
  el("gapHint").textContent=plan+" · "+cases+" lượt mỗi khoảng cách. Xanh là đạt, cam là chưa đạt. Chọn khoảng cách để lọc bảng trên, chọn lại để xem cả sáu.";
  const subset=dataset.rows.filter(r=>r.cohort===cohort&&r.mode===mode);
  el("gapRows").innerHTML=[13,14,15,16,17,18].map(n=>{
    const values=Object.fromEntries(subset.filter(r=>r.distance===String(n)).map(r=>[r.name,r]));
    const chosen=values[plan];
    const cells=metrics.map(([key,,ref,sign])=>{
      if(key==="fills"&&mode==="pick")return "<td>—</td>";
      const delta=chosen[key]-values[ref][key];
      return `<td class="${delta*sign>0?"good":"bad"}">${delta>0?"+":""}${fmt(delta)}</td>`;
    }).join("");
    return `<tr><th scope="row"><button type="button" value="${n}" aria-pressed="${String(n)===gap}">${n} ô</button></th>${cells}<td class="${chosen.burned?"bad":"good"}">${chosen.burned}</td></tr>`;
  }).join("");
}
el("gapRows").addEventListener("click",e=>{
  if(!e.target.matches("button"))return;
  const value=e.target.value;
  el("gap").value=el("gap").value===value?"all":value;
  update();
  el("gapRows").querySelector('[value="'+value+'"]').focus({preventScroll:true});
});
let visibleEvents=5;
function showTransfers(){
  const show=stage28 && el("cohort").value==="independent" && el("plan").value==="5AC.28";
  el("handoffs").hidden=!show;
  if(!show)return;
  const [mode,gap,filter]=["mode","gap","eventFilter"].map(id=>el(id).value);
  const items=dataset.events.filter(([seed,work,,,,,value])=>
    (mode==="both"||work===mode) && (gap==="all"||13+seed%6===Number(gap)) &&
    (filter==="all"|| (value>0)===(filter==="done")));
  el("eventCount").textContent=items.length+" lượt trong nhóm F theo bộ lọc. Chọn một kho để so với 5AC.27R tại nhịp chuyển đơn.";
  el("events").innerHTML=items.slice(0,visibleEvents).map(([seed,work,start,from,to,end,value])=>
    `<li><a href="cadence.html?version=28&ref=5AC.27R&seed=${seed}&mode=${work}&tick=${start}">Kho ${seed} · ${work==="pick"?"Chỉ lấy":"Lấy và fill"} ↗</a>
    <span>${13+seed%6} ô · Nhịp ${start} · R${from+1} → R${to+1}</span>
    <strong class="${value?"":"missed"}">${value?"Giao "+fmt(value)+" điểm":"Chưa giao được"} · Nhịp ${end}</strong></li>`).join("");
  el("moreEvents").hidden=items.length<=visibleEvents;
}
el("moreEvents").addEventListener("click",()=>{visibleEvents+=5;showTransfers()});
el("eventFilter").addEventListener("change",()=>{visibleEvents=5;showTransfers()});
function update(){
  visibleEvents=5;
  showTransfers();
  const [plan,mode,gap] = ["plan","mode","gap"].map(id=>el(id).value);
  const cohort=el("cohort").value;
  let rows = dataset.rows.filter(r=>(!(stage24||stage25||stage26)||r.cohort===cohort)&&r.mode===mode && r.distance===gap);
  if(stage25 && cohort==="all"){
    const group=dataset.rows.filter(r=>r.mode===mode&&r.distance===gap);
    rows=["5O","5S","5AB","5AC.25R","5AC.25S","5AC.25T"].map(name=>{
      const parts=group.filter(r=>r.name===name);
      const row={...parts[0],cohort:"all"};
      for(const key of Object.keys(row)){
        if(parts.every(p=>typeof p[key]==="number"))row[key]=parts.reduce((sum,p)=>sum+p[key],0);
      }
      return row;
    });
  }
  if(stage26){
    const order=["5O","5S","5AB","5AC.25T","5AC.26","5AC.26R","5AC.27","5AC.27R","5AC.28","5AC.28R"];
    rows.sort((a,b)=>order.indexOf(a.name)-order.indexOf(b.name));
  }
  if(stage25){
    const order=["5O","5S","5AB","5AC.24R","5AC.25","5AC.25R","5AC.25S","5AC.25T"];
    rows.sort((a,b)=>order.indexOf(a.name)-order.indexOf(b.name));
  }
  const byName = Object.fromEntries(rows.map(r=>[r.name,r]));
  const r = byName[plan];
  el("training").hidden=!stage24||cohort!=="pilot";
  if(!el("training").hidden){
    const delta=k=>byName["5AC.24"][k]-byName["5AC.24-before"][k];
    const signed=k=>(delta(k)>0?"+":"")+fmt(delta(k));
    el("training").textContent="Ảnh hưởng của huấn luyện với cùng quy tắc, sau học trừ trước học, trên nhóm đã chọn là "+signed("delivered")+" điểm giao, "+signed("fills")+" kiện fill, "+signed("empty_returns")+" chuyến rỗng và "+signed("mana_used")+" mana.";
  }
  el("tiles").innerHTML = metrics.map(([field,title,ref,sign])=>{
    const diff = r[field]-byName[ref][field];
    const skip = field==="fills" && mode==="pick";
    const label = skip ? "Không áp dụng" : (diff>0?"+":"")+fmt(diff)+" so với "+ref;
    return `<article><small>${title}</small><b>${fmt(r[field])}</b><span class="${!diff?"":diff*sign>0?"gain":"loss"}">${label}</span></article>`;
  }).join("");
  const blocked = r.conflicts+r.swaps+r.midpoint_conflicts;
  el("safety").classList.toggle("fail",Boolean(r.burned+r.zero+r.depleted+blocked+r.unfinished));
  el("safety").textContent = `${fmt(r.returns)}/${fmt(r.departures)} chuyến về cửa · ${r.burned} xe cháy · ${r.zero} xe chạm 0 mana · ${blocked} xung đột · ${fmt(r.reroutes)} lần đổi đường tránh người`;
  el("runs").textContent = "Đối chiếu trên "+fmt(r.runs)+" ca mỗi phương án";
  const peak = Math.max(1,...rows.map(d=>d.delivered));
  el("body").innerHTML = rows.map(d=>`<tr class="${d.name===plan?"chosen":""}"><th scope="row">${names[d.name]||d.name}</th><td class="plot" style="--v:${100*d.delivered/peak}%">${fmt(d.delivered)}</td>${["fills","empty_returns","mana_used","burned","zero","total"].map(k=>"<td>"+fmt(d[k])+"</td>").join("")}</tr>`).join("");
  el("relay").textContent = names[plan]+" hoàn thành "+fmt(r.fulfilled)+"/"+fmt(r.transfers)+" lượt chuyển giao nhiệm vụ. Chi phí xoay là "+fmt(r.turn_cost)+" mana, đã tính trong tổng tiêu hao.";
  if(stage25||stage26){
    const peer=stage28?byName[plan==="5AC.28"?"5AC.27R":"5AC.28"]:stage27?byName[plan==="5AC.27"?"5AC.26R":"5AC.27"]:stage26?byName[plan==="5AC.26"?"5AC.25T":"5AC.26"]:byName[plan==="5AC.25S"?"5AC.25R":"5AC.25S"];
    const bounds=dataset.intervals.filter(row=>row.cohort===cohort && row.name===plan);
    el("training").hidden=!bounds.length||gap!=="all"||mode!=="both";
    if(!el("training").hidden){
      const names={delivered:"giao",fills:"fill",mana_used:"mana",empty_returns:"về rỗng"};
      el("training").textContent="Khoảng 95% cho chênh lệch với các mốc ở trên, ước lượng từ 5.000 lần lấy mẫu lại theo kho và khoảng cách. "+bounds.map(r=>names[r.metric]+" ["+fmt(r.low)+" đến "+fmt(r.high)+"]").join(" · ")+". Khoảng chứa 0 nghĩa là chưa rõ chiều chênh lệch.";
    }
    const delta=k=>(r[k]>peer[k]?"+":"")+fmt(r[k]-peer[k]);
    el("relay").textContent+=" So với "+peer.name+", chênh "+delta("delivered")+" điểm giao, "+delta("fills")+" kiện fill, "+delta("empty_returns")+" lượt về rỗng và "+delta("mana_used")+" mana.";
  }
  if(stage25){
    const replay=el("replay");
    const base=cohort==="blind"?1123000:1133000;
    const seed=base+(gap==="all"?0:(Number(gap)-13-base%6+6)%6);
    replay.href="cadence.html?version="+(cohort==="blind"?"25r":"25")+"&seed="+seed+"&mode="+(mode==="pick"?"pick":"mixed")+"&ref="+(cohort==="blind"?"5AC.25":"5AB");
    replay.textContent=cohort==="blind"?"Phát lại B · 5AC.25R ↗":"Phát lại C · 5AC.25S ↗";
  }
  if(stage26){
    distanceComparison(plan,mode,cohort,gap);
    const y=byName["5AB"];
    const amount=key=>(r[key]>y[key]?"+":"")+fmt(r[key]-y[key]);
    el("relay").textContent+=" So với 5AB, chênh "+amount("delivered")+" điểm giao và "+amount("fills")+" kiện fill.";
    const seed=1143000+(gap==="all"?0:(Number(gap)-13+6)%6);
    el("replay").href="cadence.html?version=26&seed="+seed+"&mode="+(mode==="pick"?"pick":"mixed")+"&ref="+(plan==="5AC.25T"?"5AC.25T":"5AB");
    el("replay").textContent="Phát lại nhóm D ↗";
    if(stage28){
      energySummary(rows,plan,mode,byName);
      const base=1163000;
      const id=base+(gap==="all"?0:(Number(gap)-13-base%6+6)%6);
      el("replay").href="cadence.html?version=28&seed="+id+"&mode="+(mode==="pick"?"pick":"mixed")+"&ref="+(plan==="5AC.27R"?plan:"5AB");
      el("replay").textContent="Phát lại nhóm F ↗";
      if(plan==="5AC.28R"){
        el("replay").href="cadence.html?version=28r&ref=5AC.28&seed=1163131&tick=18&mode="+(mode==="pick"?"pick":"mixed");
        el("replay").textContent="Trước và sau sửa · 1163131 ↗";
      }
    }else if(stage27){
      energySummary(rows,plan,mode,byName);
      const base=1153000;
      const id=base+(gap==="all"?0:(Number(gap)-13-base%6+6)%6);
      el("replay").href="cadence.html?version=27&seed="+id+"&mode="+(mode==="pick"?"pick":"mixed")+"&ref="+(plan==="5AC.26R"?"5AC.26R":"5AB");
      el("replay").textContent="Phát lại nhóm E ↗";
      if(plan==="5AC.27R"){
        const example=mode==="pick"?"1153104&mode=pick&tick=9":"1153150&mode=mixed&tick=12";
        el("replay").href="cadence.html?version=27r&ref=5AC.27&seed="+example;
        el("replay").textContent="So sánh sự cố nhóm E ↗";
      }
    }else if(plan==="5AC.26R"){
      el("replay").href="cadence.html?version=26r&ref=5AC.26&seed=1143102&mode=pick&tick=16";
      el("replay").textContent="Trước và sau sửa · 1143102 ↗";
    }
  }
  el("how").textContent = "Cách tính và các ca cháy của phương án đang chọn";
  el("method").textContent = methods[plan];
  const failed = dataset.incidents.filter(i=>(stage26?i.sample===cohort:stage25?(cohort==="all"||i.sample===cohort):!stage24||cohort==="dev"||i.sample===cohort)&&i.name===plan && (gap==="all"||+gap===i.distance) && (mode==="both"||i.mixed===(mode==="mixed")));
  if(stage25&&plan==="5AC.25T"){
    el("replay").textContent="Xem xe đổi đường ↗";
    el("replay").href="cadence.html?version=25t&ref=5AC.25S&"+(mode==="mixed"?"seed=1133166&mode=mixed&tick=14":"seed=1133064&mode=pick&tick=18");
  }
  el("incidents").textContent = failed.length ? "Kho xảy ra sự cố cháy gồm "+failed.map(i=>i.seed+(i.mixed?" (lấy và fill)":" (chỉ lấy)")).join(", ")+".":"Không có xe cháy trong các ca đang chọn.";
}
el("data").innerHTML = Object.entries(files).map(([key,name])=>`<a href="https://github.com/kieuducthien-art/COSH/blob/main/results/p5ac_${stage28?"relay":stage27?"timed":stage26?"quote":stage25?"remaining":stage24?"tour_value":"rolling"}_${key}.csv">${name} · CSV ↗</a>`).join("");
document.querySelectorAll(".controls select").forEach(s=>s.addEventListener("change",update));
update();
