"use strict";
function setupBalance(info){
  document.title="COSH · Lấy và fill 5J";
  document.querySelector("h1").textContent="5J · Hiệu quả hai đội xe";
  $("learning").textContent="5J học tiếp ba mạng Double-DQN từ 5I trong "+challenger.episodes+
    " ca. Mốc "+challenger.selected+" ưu tiên ít sự cố nhất, sau đó xét mức tăng thấp nhất giữa bốn chỉ số giao và fill của hai đội. "+
    "Mạng phân công so sánh giỏ sau fill với phương án lấy trực tiếp tốt nhất, tính thêm thời gian và pin còn lại. Xe chỉ giữ chỗ cho đích đầu. Khi lửa xuất phát gần cửa và có ba xe lấy kèm fill, xe được ưu tiên nhận kiện gần nếu đã có xe khác trên sàn.";
  if(stage5k){
    document.title="COSH · Hai lối về 5K";
    document.querySelector("h1").textContent="5K · Lấy hàng và chọn đường về";
    $("learning").textContent="Ba mạng Double-DQN học tiếp từ 5J trên "+challenger.episodes+" ca. Mốc "+challenger.selected+" được chọn theo sự cố rồi đến mức tăng thấp nhất của năm mục tiêu. Mạng phân công thêm bốn biến về pin dự phòng, đường vòng, khoảng cách tới lửa và chi phí ghép fill.";
    const button=document.createElement("button");
    button.id="toCorridor";button.textContent="Tới lần xét hai lối";
    $("toFire").after(button);
  }
  if(stage5l){
    document.title="COSH · Dự phòng năng lượng 5L";
    document.querySelector("h1").textContent="5L · Giao hàng và dự phòng năng lượng";
    $("learning").textContent="Ba mạng Double-DQN học tiếp từ 5K trên "+challenger.episodes+
      " ca. Mốc "+challenger.selected+" được chọn theo số sự cố, mức thiếu pin so với 15 mana và chỉ tiêu tăng ít nhất trong năm mục tiêu. Mạng phân công có 56 đầu vào, xét thêm thời gian sạc và giá trị cả chuyến. Khi có thể ghép fill với lấy hàng, một xe được ưu tiên theo số món có thể lấy và thời gian đi thêm.";
    const p=document.createElement("p");
    p.id="forecast";
    $("reserveNote").after(p);
    $("toReview").insertAdjacentHTML("beforebegin",'<button id="toMinimum"></button><button id="toForecast">Dự báo trước chuyến</button>');
  }
  if(stage5m)return setupRelay(info);
  info.textContent="Bảng này dùng các ca có thể phát lại. Đổi thuật toán để xem cùng tick. Bảng hai đội bên trên mặc định tính cả các ca kiểm tra bổ sung.";
  const card=document.createElement("section");
  card.id="balance";card.className="card pad";
  card.innerHTML=`<div class="line"><h2>${newName} so với ${oldName} · Hai quy mô đội</h2>
      <div class="tools"><select id="balanceSet" aria-label="Tập đánh giá">
      <option value="all">Tất cả ca</option><option value="old">Bộ cũ</option>
      <option value="new">30 seed mới</option><option value="locked">20 seed cuối · Sau khi chốt</option>
      <option value="replay">Có phát lại</option></select>
      <select id="balanceFire" aria-label="Vị trí lửa khi so sánh hai đội">
      <option value="all">Mọi vị trí lửa</option><option value="near">Lửa gần cửa</option><option value="far">Lửa xa cửa</option></select></div></div>
      <p id="balanceHelp"></p><div id="bothTeams" aria-live="polite"></div>
      <p id="balanceLegend"></p>`;
  $("results").before(card);
  if(stage5k){
    card.querySelector('[value="locked"]').remove();
    setupObjectives(card);
  }
  // The fragment target is created after the HTML parser has finished.
  if(location.hash==="#balance"||(stage5k&&location.hash==="#objectives")){
    window.addEventListener("load",()=>requestAnimationFrame(()=>$(location.hash.slice(1))?.scrollIntoView()),{once:true});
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
    safety.textContent=newName+" · "+jointSum(after,"burned")+" xe cháy · "+jointSum(after,"zero")+" xe chạm 0 · Pin thấp nhất "+Math.min(...after.map(r=>r.minimum))+"/200";
    if(stage5l){
      const energy=document.createElement("p");
      energy.textContent="Pin thấp nhất · "+Math.min(...before.map(r=>r.minimum))+" → "+Math.min(...after.map(r=>r.minimum))+
        " / 200 · Ca dưới 15 mana · "+before.filter(r=>r.minimum<15).length+" → "+after.filter(r=>r.minimum<15).length;
      panel.append(energy);
    }
    panel.append(counts,safety);
    if((mixed||stage5k)&&["all","old","replay"].includes(subset)){
      const example=matchedShifts(n,"replay",zone).find(([a,b])=>b.delivered>a.delivered&&(!mixed||b.fills>a.fills));
      if(example){
        const r=example[1],btn=document.createElement("a");
        btn.href="?"+new URLSearchParams({stage:stage5l?"5l":stage5k?"5k":"5j",mode:mixed?"mixed":"pick",count:n,fire:r.fire,size:r.width,seed:r.seed,scope:"case",tick:0});
        btn.textContent=(mixed?"Phát lại ca tăng cả hai":"Phát lại ca tăng giá trị giao")+" · Seed "+r.seed+" →";
        panel.append(btn);
      }
    }
    box.append(panel);
  }
  $("balanceHelp").textContent=(mixed?"Lấy + fill":"Chỉ lấy")+" · Trung bình mỗi ca, từ "+oldName+" đến "+newName+". Cột cuối là chênh lệch tính trước khi làm tròn.";
  $("balanceLegend").textContent="Mỗi cặp dùng cùng kho, lửa, người và đơn hàng. Ca không xuất xe vẫn được tính. "+(stage5k?"":"20 seed cuối là một phần của 30 seed mới, chạy sau khi chốt cấu hình. ")+"Bộ lọc chỉ áp dụng cho hai bảng này.";
}

function setupObjectives(card){
  const section=document.createElement("section");
  section.id="objectives";section.className="card pad";
  section.innerHTML='<div class="line"><h2>Năm mục tiêu · 5J → 5K</h2><a href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5k">Cách tính ↗</a></div><p class="description"></p><div class="goalGrid"></div>';
  if(stage5l){
    section.querySelector("h2").textContent="Năm mục tiêu · 5K → 5L";
    section.querySelector("a").href="https://github.com/kieuducthien-art/COSH/blob/main/GIAI_PHAU.md#tang-5l";
  }
  const data=challenger.objectives;
  section.querySelector(".description").textContent="Trung bình trên "+data[0].count+" ca mỗi nhóm. Chọn một chỉ số để mở đúng chế độ và quy mô đội. Bộ lọc phía dưới chỉ áp dụng cho bảng hai đội.";
  const goals=stage5l?
    [[1,true,"fills"],[1,true,"delivered"],[3,true,"delivered"],[1,false,"delivered"],[3,false,"delivered"]]:
    [[3,false,"delivered"],[1,true,"delivered"],[1,true,"fills"],[3,true,"delivered"],[3,true,"fills"]];
  for(const [n,m,key] of goals){
    const [a,b]=[baseline.policy,challenger.policy].map(p=>data.find(r=>r.policy===p&&r.mixed===m&&r.robots===n)[key]);
    const link=document.createElement("a"),label=document.createElement("span"),delta=document.createElement("b"),values=document.createElement("small");
    link.href="?"+new URLSearchParams({stage:stage5l?"5l":"5k",mode:m?"mixed":"pick",count:n})+"#balance";
    label.textContent=n+" xe · "+(m?"Lấy + fill":"Chỉ lấy");
    delta.className=b<a?"minus":b>a?"plus":"";
    if(stage5l)label.textContent=n+" xe · "+(key==="fills"?"Kiện fill":m?"Giao khi có fill":"Giao khi chỉ lấy");
    delta.textContent=signedJoint(b-a)+(key==="fills"?" kiện":" điểm");
    values.textContent=format(a)+" → "+format(b);
    link.append(label,delta,values);
    section.querySelector(".goalGrid").append(link);
  }
  card.before(section);
  const note=document.createElement("details");
  if(stage5l){
    const [a,b]=[baseline,challenger].map(p=>challenger.safetyStats[p.policy]);
    const strip=document.createElement("div");
    strip.className="safetyStrip";
    for(const [label,key] of [["Pin thấp nhất / 200","minimum"],["Ca dưới 15 mana","below"],["Xe cháy","burned"],["Xe chạm 0","zero"]]){
      const item=document.createElement("span"),value=document.createElement("strong");
      value.textContent=a[key]+" → "+b[key];item.append(label,value);strip.append(item);
    }
    section.append(strip);
    const caveat=document.createElement("p");
    caveat.textContent="An toàn được đo trên "+format(b.n)+" cặp ca. Dự phòng khi nhận việc là "+challenger.buffer+" mana. Mốc 15 mana dùng để đếm các ca gần cạn pin. Xem mức thấp nhất của từng nhóm trong bảng bên dưới.";
    section.append(caveat);
    const holdout=document.createElement("p");
    holdout.textContent="Riêng 480 cặp mới, bốn mục tiêu tăng. Ba xe lấy + fill giảm 1,71 điểm giao/ca và thêm 0,13 kiện/ca. Chọn “30 seed mới” trong bảng bên dưới để xem từng đội.";
    section.append(holdout);
    const summary=document.createElement("summary");
    summary.textContent="Huấn luyện tiếp có giúp ích khi giữ nguyên luật 5L?";
    note.append(summary);
    const intro=document.createElement("p");
    intro.textContent="Trên 480 ca mới, lấy 5L trừ kết quả dùng lại ba mạng 5K với cùng luật điều phối 5L. Bốn dòng dưới chỉ đo ảnh hưởng của trọng số.";
    note.append(intro);
    for(const n of [1,3])for(const m of [false,true]){
      const data=challenger.network.filter(r=>r.robots===n&&r.mixed===m);
      const a=data.find(r=>r.policy!==challenger.policy),b=data.find(r=>r.policy===challenger.policy);
      const p=document.createElement("p");
      p.textContent=n+" xe · "+(m?"Lấy + fill":"Chỉ lấy")+" · "+signedJoint(b.delivered-a.delivered)+" điểm giao/ca"+(m?" · "+signedJoint(b.fills-a.fills)+" kiện fill/ca":"");
      note.append(p);
    }
    section.append(note);
    return;
  }
  note.innerHTML="<summary>Phần nào đến từ huấn luyện Double-DQN?</summary><p>Trên 480 ca mới, khi giữ nguyên luật 5K và chỉ thay trọng số 5J bằng trọng số 5K, giá trị giao của một xe lấy kèm fill tăng 0,97 điểm/ca và số kiện fill giảm 0,017 kiện/ca. Với ba xe, giá trị giao giảm 0,29 điểm khi chỉ lấy và 0,98 điểm khi lấy kèm fill. Mức tăng của đội ba xe so với 5J chủ yếu đến từ điều phối và kiểm tra đường đi.</p>";
  const limits=document.createElement("p");
  limits.className="description";
  limits.textContent="Trong 2.080 cặp ca, cả hai phiên bản đều có 0 xe cháy và 0 xe chạm 0 pin. Pin thấp nhất giảm từ 16 xuống 8/200. Một xe fill thêm 21 kiện trong 520 ca, nhưng khoảng tin cậy 95% theo seed còn chứa 0 (−0,023 đến +0,104 kiện/ca).";
  section.append(limits,note);
}
