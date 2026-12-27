/* v1.4 read-only diagnostic page. No autonomous E5 card/poll on the Dashboard. */
(()=>{
  "use strict";
  const el=id=>document.getElementById(id);
  const state=el("e5Detail");
  if(!state)return; // loaded by old main template: nothing injected and no RPC.
  try{const theme=localStorage.getItem("golden_final_theme");if(theme==="glass"||theme==="white")document.body.classList.add("theme-"+theme);}catch(_){}
  const text=(id,value)=>{const n=el(id);if(n)n.textContent=value;};
  const berlin=t=>new Intl.DateTimeFormat("vi-VN",{timeZone:"Europe/Berlin",dateStyle:"short",timeStyle:"medium"}).format(new Date(t*1000))+" · Berlin";
  const age=t=>Number.isSafeInteger(t)&&t>0&&Date.now()/1000-t>=-5?Math.max(0,Math.floor(Date.now()/1000-t)):null;
  const ageText=n=>n<60?`${n} giây`:n<3600?`${Math.floor(n/60)} phút`:`${Math.floor(n/3600)} giờ`;
  let loading=false,epoch=0;
  function show(d){
    const a=age(d?.sample_time),verified=d?.ok===true&&d.fresh===true&&a!==null&&a<180;
    const healthy=verified&&d.status==="PASS"&&d.dashboard?.local_ok===true;
    const issue=verified&&["FAIL","CHECK"].includes(d.status);
    text("e5Headline",healthy?"Hệ thống nội bộ hoạt động tốt":issue?"Hệ thống cần kiểm tra":"Chưa xác minh chẩn đoán");
    state.className="e5-state "+(healthy?"is-ok":issue?"is-issue":"is-unknown");
    text("e5Note",healthy?"Chưa có dữ liệu chẩn đoán E5 riêng, VPN vẫn hoạt động bình thường theo kiểm tra phía máy chủ.":issue?"Agent ghi nhận vấn đề cần xem xét; E5 chỉ chẩn đoán, không tự sửa.":"Chưa có dữ liệu chẩn đoán E5 được xác minh. Xem Overview để kiểm tra tình trạng VPN.");
    const raw=String(d?.reason||"");
    const reason=raw.replace(/^Trạng thái dịch vụ\/lịch [a-zA-Z0-9@_.-]+: (inactive|failed|activating|deactivating|UNKNOWN)$/,(_,v)=>({inactive:"Dịch vụ hoặc lịch tự động chưa chạy.",failed:"Dịch vụ hoặc lịch tự động báo lỗi.",activating:"Dịch vụ đang khởi động.",deactivating:"Dịch vụ đang dừng.",UNKNOWN:"Chưa xác minh được trạng thái dịch vụ."}[v]));
    text("e5Reason",issue?(d.title?d.title+": ":"")+reason:"");
    text("e5Action",issue?(d.action||"Mở Overview để kiểm tra."):"");
    text("e5Time",a===null?"Chưa có thời điểm lấy mẫu":`Mẫu: ${berlin(d.sample_time)} · ${ageText(a)} trước${verified?"":" · Chưa xác minh"}`);
    const list=el("e5Checks");list.replaceChildren();
    if(verified&&Array.isArray(d.details)){
      for(const row of d.details){
        if(!row||typeof row.title!=="string"||typeof row.evidence!=="string")continue;
        const line=document.createElement("div"),name=document.createElement("strong"),note=document.createElement("p");
        name.textContent=row.title+" · "+({PASS:"Đạt",FAIL:"Chưa đạt",CHECK:"Cần kiểm tra",UNKNOWN:"Chưa xác minh"}[row.status]||"Chưa xác minh");note.textContent=row.evidence;line.append(name,note);list.append(line);
      }
    }else{const note=document.createElement("p");note.textContent="Chưa có mẫu hợp lệ; không sử dụng kết quả cũ.";list.append(note);}
  }
  async function load(){
    if(loading)return;loading=true;const id=++epoch;
    const c=typeof AbortController==="function"?new AbortController():null;
    const t=c?setTimeout(()=>c.abort(),4500):null;
    try{
      const r=await fetch("/api/e5/state",{cache:"no-store",...(c?{signal:c.signal}:{})});
      if(!r.ok)throw Error("unverified");
      const d=await r.json();if(id===epoch)show(d);
    }catch(_){if(id===epoch)show(null);}
    finally{if(t!==null)clearTimeout(t);loading=false;}
  }
  el("e5Refresh")?.addEventListener("click",load);
  show(null);load();setInterval(load,30000);
})();
