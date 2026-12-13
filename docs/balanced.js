"use strict";
function setupBalance(info){
  document.title="COSH · Lấy và fill 5J";
  document.querySelector("h1").textContent="5J · Hiệu quả hai đội xe";
  $("learning").textContent="5J học tiếp ba mạng Double-DQN từ 5I trong "+challenger.episodes+
    " ca. Mốc "+challenger.selected+" ưu tiên ít sự cố nhất, sau đó xét mức tăng thấp nhất giữa bốn chỉ số giao và fill của hai đội. "+
    "Mạng phân công so sánh giỏ sau fill với phương án lấy trực tiếp tốt nhất, tính thêm thời gian và pin còn lại. Xe chỉ giữ chỗ cho đích đầu. Khi lửa xuất phát gần cửa và có ba xe lấy kèm fill, xe được ưu tiên nhận kiện gần nếu đã có xe khác trên sàn.";
  info.textContent="Bảng này dùng các ca có thể phát lại. Đổi thuật toán để xem cùng tick. Bảng hai đội bên trên mặc định tính cả các ca kiểm tra bổ sung.";
  const card=document.createElement("section");
  card.id="balance";card.className="card pad";
  card.innerHTML=`<div class="line"><h2>5J so với 5I · Hai quy mô đội</h2>
      <div class="tools"><select id="balanceSet" aria-label="Tập đánh giá">
      <option value="all">Tất cả ca</option><option value="old">Bộ cũ</option>
      <option value="new">30 seed mới</option><option value="locked">20 seed cuối · Sau khi chốt</option>
      <option value="replay">Có phát lại</option></select>
      <select id="balanceFire" aria-label="Vị trí lửa khi so sánh hai đội">
      <option value="all">Mọi vị trí lửa</option><option value="near">Lửa gần cửa</option><option value="far">Lửa xa cửa</option></select></div></div>
      <p id="balanceHelp"></p><div id="bothTeams" aria-live="polite"></div>
      <p id="balanceLegend"></p>`;
  $("results").before(card);
  // The fragment target is created after the HTML parser has finished.
  if(location.hash==="#balance"){
    window.addEventListener("load",()=>requestAnimationFrame(()=>card.scrollIntoView()),{once:true});
  }
  $("balanceSet").onchange=$("balanceFire").onchange=showBalance;
}

function matchedShifts(count,subset,zone){
  const pairs=[];
  if(subset!=="new"&&subset!=="locked"){
    for(const m of maps)for(const c of m.cases){
      if(zone!=="all"&&zone!==c.fire)continue;
      pairs.push(policies.map(p=>c.runs[count][p].metrics));
    }
  }
  const rows=[];
  if(subset==="all"||subset==="old")rows.push(...challenger.archive);
  if(subset==="all"||subset==="new")rows.push(...challenger.unseen);
  if(subset==="locked")rows.push(...challenger.unseen.filter(r=>r.seed>=114010));
  const grouped=new Map();
  for(const r of rows){
    if(r.robots!==count||(zone!=="all"&&zone!==r.fire))continue;
    const id=[r.width,r.fire,r.seed].join("/");
    if(!grouped.has(id))grouped.set(id,{});
    grouped.get(id)[r.policy]=r;
  }
  for(const entry of grouped.values())pairs.push(policies.map(p=>entry[p]));
  return pairs;
}

function showBalance(){
  const subset=$("balanceSet").value,zone=$("balanceFire").value,mixed=chargeData.mixed;
  const box=$("bothTeams");
  box.replaceChildren();
  for(const n of config.robot_counts){
    const pairs=matchedShifts(n,subset,zone);
    const before=pairs.map(p=>p[0]),after=pairs.map(p=>p[1]);
    const panel=document.createElement("article");
    const title=document.createElement("h3");
    title.textContent=n+" xe · "+pairs.length+" ca mỗi chính sách";
    panel.append(title);
    const keys=[["delivered","Giá trị giao"],...(mixed?[["fills","Kiện fill"]]:[]),["total","Điểm tổng"]];
    for(const [key,label] of keys){
      const row=document.createElement("div"),a=jointMean(before,key),b=jointMean(after,key);
      const k=document.createElement("span"),v=document.createElement("span"),delta=document.createElement("b");
      k.textContent=label;v.textContent=format(a)+" → "+format(b);
      delta.textContent=signedJoint(b-a);
      delta.className=b<a?"minus":b>a?"plus":"";
      row.append(k,v,delta);panel.append(row);
    }
    const counts=document.createElement("p");
    const wins=pairs.filter(([a,b])=>b.delivered>a.delivered&&(!mixed||b.fills>a.fills)).length;
    const trades=pairs.filter(([a,b])=>b.delivered<a.delivered&&b.fills>a.fills).length;
    counts.textContent=mixed?wins+" ca tăng cả hai · "+trades+" ca tăng fill nhưng giảm giao":wins+" ca tăng giá trị giao";
    const safety=document.createElement("p");
    safety.textContent="5J · "+jointSum(after,"burned")+" xe cháy · "+jointSum(after,"zero")+" xe chạm 0 · Pin thấp nhất "+Math.min(...after.map(r=>r.minimum))+"/200";
    panel.append(counts,safety);
    if(mixed&&["all","old","replay"].includes(subset)){
      const example=matchedShifts(n,"replay",zone).find(([a,b])=>b.delivered>a.delivered&&b.fills>a.fills);
      if(example){
        const r=example[1],btn=document.createElement("a");
        btn.href="?"+new URLSearchParams({stage:"5j",mode:"mixed",count:n,fire:r.fire,size:r.width,seed:r.seed,scope:"case",tick:0});
        btn.textContent="Phát lại ca tăng cả hai · Seed "+r.seed+" →";
        panel.append(btn);
      }
    }
    box.append(panel);
  }
  $("balanceHelp").textContent=(mixed?"Lấy + fill":"Chỉ lấy")+" · Trung bình mỗi ca, từ 5I đến 5J. Cột cuối là chênh lệch tính trước khi làm tròn.";
  $("balanceLegend").textContent="Mỗi cặp dùng cùng kho, lửa, người và đơn hàng. Ca không xuất xe vẫn được tính. 20 seed cuối là một phần của 30 seed mới, chạy sau khi chốt cấu hình. Bộ lọc chỉ áp dụng cho hai bảng này.";
}
