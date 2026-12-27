/* Golden VPN Dashboard: offline local civil time and approximate sun-event times. */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.GoldenCityClock = api;
}(typeof globalThis === "object" ? globalThis : this, function () {
  "use strict";
  const DEFAULT_CITY = "berlin";
  const STORAGE_KEY = "golden-vpn.city-clock";
  const cities = [
    ["berlin", "Berlin", "Đức", "Europe/Berlin", 52.5200, 13.4050],
    ["frankfurt", "Frankfurt", "Đức", "Europe/Berlin", 50.1109, 8.6821],
    ["dresden", "Dresden", "Đức", "Europe/Berlin", 51.0504, 13.7373],
    ["hanoi", "Hà Nội", "Việt Nam", "Asia/Ho_Chi_Minh", 21.0278, 105.8342],
    ["danang", "Đà Nẵng", "Việt Nam", "Asia/Ho_Chi_Minh", 16.0544, 108.2022],
    ["hochiminh", "TP. Hồ Chí Minh", "Việt Nam", "Asia/Ho_Chi_Minh", 10.8231, 106.6297],
    ["paris", "Paris", "Pháp", "Europe/Paris", 48.8566, 2.3522],
    ["london", "London", "Vương quốc Anh", "Europe/London", 51.5072, -0.1276],
    ["newyork", "New York", "Hoa Kỳ", "America/New_York", 40.7128, -74.0060],
    ["losangeles", "Los Angeles", "Hoa Kỳ", "America/Los_Angeles", 34.0522, -118.2437],
    ["tokyo", "Tokyo", "Nhật Bản", "Asia/Tokyo", 35.6762, 139.6503],
    ["sydney", "Sydney", "Úc", "Australia/Sydney", -33.8688, 151.2093],
    ["auckland", "Auckland", "New Zealand", "Pacific/Auckland", -36.8485, 174.7633],
    ["tromso", "Tromsø", "Na Uy", "Europe/Oslo", 69.6492, 18.9553],
    ["kathmandu", "Kathmandu", "Nepal", "Asia/Kathmandu", 27.7172, 85.3240]
  ].map(([id, name, country, timeZone, latitude, longitude]) => Object.freeze({
    id, name, country, timeZone, latitude, longitude
  }));
  const byId = new Map(cities.map(city => [city.id, city]));
  const day = 864e5, hour = 36e5, minute = 6e4, rad = Math.PI / 180;
  const formatters = new Map(), sunCache = new Map();

  function format(locale, timeZone, style) {
    const key = [locale, timeZone, style].join("|");
    if (!formatters.has(key)) {
      const styles = {
        clock: {hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"},
        event: {hour: "2-digit", minute: "2-digit", hourCycle: "h23"},
        date: {weekday: "long", day: "2-digit", month: "2-digit", year: "numeric"},
        civil: {year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit",
          minute: "2-digit", second: "2-digit", hourCycle: "h23"},
        zone: {hour: "numeric", timeZoneName: "short", hourCycle: "h23"}
      };
      formatters.set(key, new Intl.DateTimeFormat(locale, Object.assign({
        timeZone, calendar: "gregory", numberingSystem: "latn"
      }, styles[style])));
    }
    return formatters.get(key);
  }

  function civil(ms, timeZone) {
    const parts = {};
    for (const p of format("en-GB", timeZone, "civil").formatToParts(ms)) {
      if (p.type !== "literal") parts[p.type] = Number(p.value);
    }
    return parts;
  }

  function civicDay(p) { return p.year * 10000 + p.month * 100 + p.day; }

  // Search actual instants, rather than adding 24h to local midnight. DST days
  // can be 23h or 25h; some zones change offset at midnight.
  function startOfDay(year, month, date, timeZone) {
    const nominal = Date.UTC(year, month - 1, date);
    const target = new Date(nominal);
    const key = target.getUTCFullYear() * 10000 + (target.getUTCMonth() + 1) * 100 + target.getUTCDate();
    let lo = nominal - 36 * hour, hi = nominal + 36 * hour;
    while (hi - lo > 1000) {
      const mid = Math.floor((lo + hi) / 2000) * 1000;
      if (civicDay(civil(mid, timeZone)) < key) lo = mid;
      else hi = mid;
    }
    return hi;
  }

  // NOAA General Solar Position Calculations:
  // https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF
  // Standard apparent sunrise/set uses a zenith of 90.833 degrees. Fixed
  // coordinates and standard refraction are estimates, not weather data.
  function aboveHorizon(ms, latitude, longitude) {
    const utc = new Date(ms), yr = utc.getUTCFullYear();
    const y0 = Date.UTC(yr, 0), y1 = Date.UTC(yr + 1, 0);
    const y = 2 * Math.PI * ((ms - y0) / day - 0.5) / ((y1 - y0) / day);
    const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(y) - 0.032077 * Math.sin(y)
      - 0.014615 * Math.cos(2 * y) - 0.040849 * Math.sin(2 * y));
    const decl = 0.006918 - 0.399912 * Math.cos(y) + 0.070257 * Math.sin(y)
      - 0.006758 * Math.cos(2 * y) + 0.000907 * Math.sin(2 * y)
      - 0.002697 * Math.cos(3 * y) + 0.00148 * Math.sin(3 * y);
    const solarMinutes = ((ms % day + day) % day) / minute + eq + longitude * 4;
    const angle = (solarMinutes / 4 - 180) * rad;
    return Math.sin(latitude * rad) * Math.sin(decl)
      + Math.cos(latitude * rad) * Math.cos(decl) * Math.cos(angle) >= Math.cos(90.833 * rad);
  }

  function sunEvents(city, p) {
    const key = city.id + "|" + civicDay(p);
    if (sunCache.has(key)) return sunCache.get(key);
    const start = startOfDay(p.year, p.month, p.day, city.timeZone);
    const end = startOfDay(p.year, p.month, p.day + 1, city.timeZone);
    const light = ms => aboveHorizon(ms, city.latitude, city.longitude);
    let at = start, prev = light(at), rise = null, set = null;
    const step = minute;
    for (let next = start + step; at < end - 1; next += step) {
      next = Math.min(next, end - 1);
      const current = light(next);
      if (current !== prev) {
        let lo = at, hi = next;
        while (hi - lo > 1000) {
          const mid = Math.floor((lo + hi) / 2);
          if (light(mid) === prev) lo = mid;
          else hi = mid;
        }
        if (current && rise === null) rise = hi;
        if (!current && set === null) set = hi;
      }
      at = next;
      prev = current;
      if (rise !== null && set !== null) break;
    }
    const value = Object.freeze({rise, set, state: rise !== null || set !== null ? "events"
      : light(start + (end - start) / 2) ? "polar-day" : "polar-night"});
    if (sunCache.size >= 64) sunCache.delete(sunCache.keys().next().value);
    sunCache.set(key, value);
    return value;
  }

  function getCity(id) { return byId.get(id) || byId.get(DEFAULT_CITY); }

  function readCity(storage) {
    try { return getCity((storage || globalThis.localStorage).getItem(STORAGE_KEY)).id; }
    catch (_) { return DEFAULT_CITY; }
  }

  // Caller should only call this from an explicit user's selection event.
  function saveCity(id, storage) {
    if (!byId.has(id)) return false;
    try { (storage || globalThis.localStorage).setItem(STORAGE_KEY, id); return true; }
    catch (_) { return false; }
  }

  function snapshot(cityId = DEFAULT_CITY, now = Date.now(), locale = "vi-VN") {
    const ms = now instanceof Date ? now.getTime() : now;
    if (!Number.isFinite(ms)) throw new TypeError("Invalid clock instant");
    const city = getCity(cityId);
    const p = civil(ms, city.timeZone);
    const sunriseSet = sunEvents(city, p);
    const show = t => t === null ? null : format(locale, city.timeZone, "event").format(t);
    const zone = format("en-GB", city.timeZone, "zone").formatToParts(ms)
      .find(x => x.type === "timeZoneName");
    const utcOfCivil = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
    const offsetMinutes = (utcOfCivil - Math.floor(ms / 1000) * 1000) / minute;
    const numericZone = "UTC" + (offsetMinutes >= 0 ? "+" : "−") +
      String(Math.floor(Math.abs(offsetMinutes) / 60)).padStart(2, "0") + ":" +
      String(Math.abs(offsetMinutes) % 60).padStart(2, "0");
    // Some ICU/WebKit builds use only a GMT offset for Europe/Berlin. The
    // abbreviation fallback labels the IANA-derived offset; it never drives time.
    const short = zone && zone.value;
    const berlinZone = city.timeZone === "Europe/Berlin" || city.timeZone === "Europe/Paris";
    const timeZoneLabel = berlinZone && (offsetMinutes === 60 || offsetMinutes === 120)
      ? (offsetMinutes === 120 ? "CEST" : "CET")
      : short && !/^GMT[+-]/.test(short) ? short : numericZone;
    return {
      city, time: format(locale, city.timeZone, "clock").format(ms),
      date: format(locale, city.timeZone, "date").format(ms),
      dateKey: String(civicDay(p)), timeZoneLabel, offsetMinutes,
      sunrise: show(sunriseSet.rise), sunset: show(sunriseSet.set),
      sunriseEpochMs: sunriseSet.rise, sunsetEpochMs: sunriseSet.set, sunState: sunriseSet.state
    };
  }

  return Object.freeze({DEFAULT_CITY, cities: Object.freeze(cities), getCity, readCity, saveCity, snapshot});
}));


/* Golden VPN Max v1.4 — responsive, single coherent snapshot; all RPCs same origin. */
(function(){
"use strict";
const $=id=>document.getElementById(id);
const canAdmin=()=>window.goldenCanAdmin?.()===true;
const escapeMap={"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"};
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>escapeMap[c]);
const STATUS={LIVE:"Đang kết nối",RECENT:"Không hoạt động",STALE:"Không hoạt động",NEVER:"Chưa từng kết nối",DISABLED:"Đã tắt",EXPOSED:"Đã báo lộ khóa",EXPIRED:"Hết hạn",UNKNOWN:"Chưa xác minh"};
function statusLabel(p,verified=true,c=null){if(!verified)return "Chưa xác minh";if(c?.exposed)return STATUS.EXPOSED;if(c?.expired)return STATUS.EXPIRED;if(c?.disabled)return STATUS.DISABLED;return ({ACTIVE:"Hoạt động gần đây",IDLE:"Đang nghỉ",NEVER:"Chưa ghi nhận hoạt động",UNKNOWN:"Chưa xác minh"})[p?.activity_state]||"Chưa xác minh";}
const STATUS_LABEL={PASS:"Đạt",FAIL:"Chưa đạt",CHECK:"Cần kiểm tra",UNKNOWN:"Chưa xác minh"};
const RISK={HIGH:"Rủi ro cao",WATCH:"Cần xem xét",LOW:"Không có cảnh báo"};
const needsReview=p=>p?.risk_level==="HIGH"||p?.risk_level==="WATCH";
// Both screens verify the same server-supplied policy; never turn broken data into zero.
function highRiskCount(s,rows){
 const {high_at:high,watch_at:watch,highrisk:n}=s;
 if(!Number.isSafeInteger(high)||!Number.isSafeInteger(watch)||watch<1||high<=watch||
    !Number.isSafeInteger(n)||n<0)return "—";
 let count=0;
 for(const p of rows){
   if(!Number.isSafeInteger(p.risk)||p.risk<0||p.risk>high)return "—";
   const level=p.risk>=high?"HIGH":p.risk>=watch?"WATCH":"LOW";
   if(p.risk_level!==level)return "—";
   if(level==="HIGH")count++;
 }
 return n===count?n:"—";
}
const views={overview:"Tổng quan",vpn:"VPN",server:"Máy chủ",settings:"Cài đặt",profile:"Hồ sơ",create:"Thêm thiết bị",devices:"Thiết bị / Clients",security:"Bảo mật",archive:"Profile đã lưu trữ",recovery:"Backup",audit:"Nhật ký quản trị",agent:"Agent Intelligence",telegram:"Telegram",e5:"Chẩn đoán"};
const routePaths={overview:"overview",vpn:"vpn",server:"server",settings:"settings",profile:"settings/profile",create:"vpn/create",devices:"vpn/devices",security:"vpn/security",archive:"vpn/archive",recovery:"server/backup",audit:"server/audit",agent:"server/agent",telegram:"settings/telegram",e5:"server/e5"};
const routeKeys=Object.fromEntries(Object.entries(routePaths).map(([v,path])=>[path,v]));
routeKeys["server/telegram"]="telegram";
routeKeys["profile"]="profile";
const owner=v=>routePaths[v].split("/")[0];
let VIEW="overview",routeEpoch=0,DATA={},loadId=0,hasSnapshot=false,activeLoad=null;
const routeReturn={};
let query="",deviceFilter="all",telegramStatus=null,telegramPairCode="",telegramChanging=false,telegramRequest=0,openRows=new Set(),busy=false,systemPending=null,toastTimer=null,modalSerial=0,backupSerial=0;
// Account-independent, server-persisted branding; never stored as a credential.
let displayName=null,nameRequest=0,namePending=null,nameSaving=false;
function paintDisplayName(value){
 if(typeof value!=="string"||Array.from(value).length<1||Array.from(value).length>32)return false;
 displayName=value;
 const mark=$("brandDisplayName");if(mark){const owner=value.replace(/^Golden VPN(?:\s+|$)/u,"").trim();mark.textContent=owner;mark.hidden=!owner;document.title="Golden VPN · v1.4";}
 const label=$("profileDisplayName");if(label){label.setAttribute("data-i18n-verbatim","");label.textContent=value;}
 const settingsName=$("settingsProfileName");if(settingsName)settingsName.textContent=value;
 const edit=$("editDisplayName");if(edit)edit.disabled=nameSaving;
 return true;
}
function loadDisplayName(){
 if(!$("brandDisplayName"))return Promise.resolve();
 if(nameSaving)return Promise.resolve();
 if(namePending)return namePending;
 const id=++nameRequest;
 namePending=request("/api/display-name").then(d=>{
  if(id!==nameRequest)return false;
  if(!paintDisplayName(d.display_name))throw Error("Chưa xác minh tên hiển thị.");return true;
 }).catch(()=>{
  if(id===nameRequest){displayName=null;const mark=$("brandDisplayName");if(mark){mark.textContent="";mark.hidden=true;document.title="Golden VPN · v1.4";}const label=$("profileDisplayName");if(label){label.removeAttribute("data-i18n-verbatim");label.textContent="Chưa xác minh";}const edit=$("editDisplayName");if(edit)edit.disabled=true;}return false;
 }).finally(()=>{namePending=null;});
 return namePending;
}
async function renameDisplayName(){
 if(!canAdmin()||nameSaving||displayName===null)return;
 const epoch=routeEpoch;
 const chosen=await decision("Đổi tên hiển thị","Tên dùng chung trên Dashboard. Không đổi tài khoản, khóa hay quyền VPN.",{label:"Tên hiển thị (1–32 ký tự)",value:displayName},{confirmLabel:"Lưu tên"});
 if(chosen===null||chosen===false||VIEW!=="profile"||routeEpoch!==epoch||!canAdmin())return;
 if(!chosen||Array.from(chosen).length>32){toast("Tên hiển thị cần 1–32 ký tự.");return;}
 nameSaving=true;++nameRequest;const edit=$("editDisplayName");if(edit)edit.disabled=true;
 try{
  const r=await apiPost("/api/display-name",{display_name:chosen,confirm:true});
  if(!paintDisplayName(r?.display_name))throw Error("Chưa xác nhận tên mới.");
  toast("Đã lưu tên hiển thị.");
 }catch(e){toast(e.message);}finally{
  nameSaving=false;const b=$("editDisplayName");if(b)b.disabled=displayName===null;
  // Read authoritative value again even after a timeout; never retry the write.
  if(namePending)await namePending;
  await loadDisplayName();
 }
}
const cityClock=globalThis.GoldenCityClock;
let selectedCity=cityClock.readCity();
// Existing operational times stay on the established central-European clock.
const opsTime=new Intl.DateTimeFormat(window.goldenLocale?.()||"vi-VN",{timeZone:"Europe/Berlin",dateStyle:"short",timeStyle:"medium"});
const opsZone=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Berlin",timeZoneName:"short"});
function sampleAge(t){return Number.isSafeInteger(t)&&t>0&&Date.now()/1000-t>=-5?Math.max(0,Math.floor(Date.now()/1000-t)):null;}
function ageText(a){return a===null?"chưa xác minh thời điểm":a<60?a+" giây trước":a<3600?Math.floor(a/60)+" phút trước":a<86400?Math.floor(a/3600)+" giờ trước":Math.floor(a/86400)+" ngày trước";}
function timestamp(t){return Number.isSafeInteger(t)&&t>0&&t<253402300800?opsTime.format(new Date(t*1000))+" · "+(opsZone.formatToParts(new Date(t*1000)).find(p=>p.type==="timeZoneName")?.value||"UTC"):"Chưa xác minh thời điểm";}
function utcStamp(value){
 if(typeof value!=="string"||!/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}(:\d{2})?$/.test(value))return "Chưa xác minh thời điểm";
 return timestamp(Date.parse(value.replace(" ","T")+(value.length===16?":00":"")+"Z")/1000);
}
function backupTime(n){const m=/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z(?:-[a-f0-9]{8})?\.tar\.gz$/.exec(n);return m?timestamp(Date.parse(m[1]+"-"+m[2]+"-"+m[3]+"T"+m[4]+":"+m[5]+":"+m[6]+"Z")/1000):"Chưa xác minh thời điểm";}
function clock(){
 const ot=$("overviewClock");if(!ot)return;
 const x=cityClock.snapshot(selectedCity,Date.now(),window.goldenLocale?.()||"vi-VN"), z=$("overviewZone");
 if(ot.textContent===x.time.slice(0,5)&&$("overviewDate").textContent===x.date&&$("overviewCity").textContent===x.city.name)return;
 ot.textContent=x.time.slice(0,5);$("overviewDate").textContent=x.date;
 if($("overviewCountry"))$("overviewCountry").textContent=x.city.country;
 $("overviewCity").textContent=x.city.name;
 if(z)z.textContent=x.timeZoneLabel;
 $("overviewSunrise").textContent=x.sunrise??"Không có";
 $("overviewSunset").textContent=x.sunset??"Không có";
}
document.addEventListener("submit",e=>{
 if(e.target.id!=="telegramSetupForm")return;e.preventDefault();
 const input=$("telegramToken"),token=input?.value.trim()||"",alerts=$("telegramAlerts")?.checked===true;
 if(input)input.value="";
 if(!token)return toast("Nhập Bot Token từ BotFather.");
 telegramAction("setup",{token,alerts});
});
document.addEventListener("change",e=>{
 if(e.target.id==="settingsLanguage"){if(!window.goldenSetLanguage?.(e.target.value))e.target.value=window.goldenLanguage?.()||"vi";return;}
 if(e.target.id!=="settingsCity")return;
 if(!cityClock.cities.some(c=>c.id===e.target.value))return;
 selectedCity=e.target.value;cityClock.saveCity(selectedCity);const summary=$("settingsCityValue");if(summary)summary.textContent=cityClock.cities.find(c=>c.id===selectedCity)?.name||"—";clock();
});
function setTheme(name){
 if(name==="white")name="jade"; // Previous theme preference only.
 if(!["premium","glass","jade"].includes(name))name="premium";
 document.body.classList.remove("theme-glass","theme-white","theme-jade");
 if(name!=="premium")document.body.classList.add("theme-"+name);
 try{localStorage.setItem("golden_final_theme",name);}catch(_){}
 const mark=$("themeMark");if(mark)mark.textContent=({premium:"Premium",glass:"Glass",jade:"Jade"})[name];
 const themeValue=$("settingsThemeValue");if(themeValue)themeValue.textContent=({premium:"Premium",glass:"Glass",jade:"Jade"})[name];
 const color=document.querySelector('meta[name="theme-color"]');if(color)color.content=({premium:"#070605",glass:"#061221",jade:"#031711"})[name];
 document.querySelectorAll("[data-theme]").forEach(b=>{b.classList.toggle("active",b.dataset.theme===name);b.setAttribute?.("aria-pressed",String(b.dataset.theme===name));});
}
function toast(msg){const n=$("toast");if(!n)return;n.textContent=msg;n.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>n.classList.remove("show"),4200);}
function friendly(value,fallback="Chưa thực hiện được. Kiểm tra kết nối VPN rồi thử lại."){
 // Broker Refused messages are bounded user-facing Vietnamese. Never expose raw HTTP/JS failure or command output.
 if(typeof value==="string"&&value.length<=240&&/[À-ỹĐđ]/u.test(value)&&!/[\r\n\x00-\x1f]/.test(value)&&!/Traceback|HTTP \d|Exception|PrivateKey|PresharedKey|\/etc\/|\/var\/|https?:\/\//i.test(value))return value;
 return fallback;
}
async function request(url,opts={},ms=4500){
 const c=typeof AbortController==="function"?new AbortController():null;
 const timer=c?setTimeout(()=>c.abort(),ms):null;
 try{
  const r=await fetch(url,{cache:"no-store",...opts,...(c?{signal:c.signal}:{})});
  let d;try{d=await r.json();}catch(_){throw Error("Chưa nhận được dữ liệu hợp lệ. Làm mới rồi thử lại.");}
  if(!r.ok||!d||d.ok!==true){if(r.status===403&&opts.method!=="POST")throw Error("Phiên đăng nhập có thể đã hết hạn. Làm mới trang và đăng nhập lại.");throw Error(friendly(d?.error));}
  if(d.job_status==="RUNNING"&&url!=="/api/job/status"){
   const id=d.job_id,deadline=Date.now()+240000;
   do {
    await new Promise(resolve=>setTimeout(resolve,750));
    d=await request("/api/job/status",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({job_id:id})});
    if(d.job_id!==id||Date.now()>deadline)throw Error("Chưa xác nhận tác vụ.");
   }while(d.job_status==="RUNNING");
  }
  return d;
 }catch(e){throw Error(friendly(e.message,opts.method==="POST"?"Chưa xác nhận kết quả thao tác. Làm mới danh sách trước khi thử lại.":"Chưa nhận được dữ liệu mới. Kiểm tra VPN rồi làm mới."));}finally{if(timer!==null)clearTimeout(timer);}
}
async function apiPost(url,body){
 if(!canAdmin())throw Error("Tài khoản chỉ xem.");
 return (await request(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body||{})},44000)).result;
}
function uiBadge(kind,label){return '<span class="badge '+esc(kind)+'">'+esc(label)+'</span>';}
function button(label,attr="",cls=""){return '<button type="button" class="'+cls+'" '+attr+'>'+esc(label)+'</button>';}
const adminButton=(label,attr,cls="")=>canAdmin()?button(label,"data-admin-only "+attr,cls):"";
function empty(message){return '<div class="item"><p class="meta">'+esc(message)+'</p></div>';}
function heading(t,d){const tools=$("viewTools");if(tools)tools.innerHTML="";$("viewTitle").textContent=t;$("viewDesc").textContent=d||"";$("dashboardApp")?.classList.toggle("is-overview",VIEW==="overview");}
const setHead=heading;
function currentAge(){return sampleAge(DATA.observed_at);}
function coherent(d){
 return d?.ok===true&&!d.unavailable&&Array.isArray(d.peers)&&Array.isArray(d.devices)&&Number.isSafeInteger(d.summary?.peers)&&d.summary.peers===d.peers.length&&d.peers.every(p=>p&&["LIVE","RECENT","STALE","NEVER"].includes(p.status)&&(p.activity_age===null||p.activity_age===undefined||Number.isSafeInteger(p.activity_age)&&p.activity_age>=0)&&(p.activity_known===undefined||typeof p.activity_known==="boolean"))&&d.summary.online===d.peers.filter(p=>p.status==="LIVE").length;
}
function liveData(){const age=currentAge();return hasSnapshot&&coherent(DATA)&&age!==null&&age<30;}
function healthFresh(){const age=sampleAge(DATA.intelligence?.sample_time);return DATA.health?.fresh===true&&age!==null&&age<180;}
function effectiveState(){return liveData()?DATA:{...DATA,unavailable:true,peers:[],devices:[],summary:{},health:{},intelligence:{status:"UNKNOWN",sample_time:DATA.intelligence?.sample_time,system:"Chưa xác minh hệ thống",action:"Làm mới Dashboard.",reason:"Chưa có báo cáo mới."}};}
function updateLive(){
 const known=liveData(),notice=$("dataNotice");if(!notice)return;
 notice.hidden=known||!["overview","vpn","devices","security","archive","agent","audit"].includes(VIEW);
 notice.textContent=hasSnapshot?"Chưa có dữ liệu thiết bị mới. Bấm Làm mới để kiểm tra.":"Đang nhận dữ liệu. Nếu chưa rõ, bấm Làm mới.";
}
function exportTarget(hash=(window.location.hash||"").slice(1)){
 const m=/^vpn\/devices\/export\/([^/]{1,144})\/([0-9a-f]{64})\/(file|text|keys)$/.exec(hash);
 if(!m)return null;
 try{const name=decodeURIComponent(m[1]);return /^[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}$/.test(name)&&!name.includes("..")?{name,identity:m[2],focus:m[3]}:null;}catch(_){return null;}
}
function fromLocation(){
 const hash=(window.location.hash||"").slice(1);
 const fallback=$("dashboardApp")?.dataset.startView==="devices"?"devices":"overview";
 const raw=exportTarget(hash)?"devices":Object.prototype.hasOwnProperty.call(routeKeys,hash)?routeKeys[hash]:fallback;
 return raw==="create"&&!canAdmin()?"vpn":raw;
}
function setView(v,scroll=true,writeHistory=true){
 if(!Object.prototype.hasOwnProperty.call(routePaths,v)||v==="create"&&!canAdmin())return;
 if(document.querySelector(".session-dialog[open] form button[type=submit]:disabled")){
   if(!writeHistory)window.history?.replaceState?.(null,"","#"+routePaths[VIEW]);
   return;
 }
 for(const dlg of document.querySelectorAll(".session-dialog[open]"))dlg.close();
 if(v!=="overview")document.body.classList.remove("first-paint");
 const prev=VIEW,page=owner(v);if(prev!==v&&["settings","telegram"].includes(v))telegramStatus=null;if(v!==page&&writeHistory&&prev!==v)routeReturn[v]=["profile","telegram"].includes(v)?"settings":owner(prev);if(prev==="telegram"&&v!=="telegram"){telegramChanging=false;telegramPairCode="";}VIEW=v;routeEpoch++;query="";deviceFilter="all";openRows=new Set();backupSerial++;
 const app=$("dashboardApp");if(app){app.dataset.route=v;app.dataset.page=page;}
 if(writeHistory&&window.location.hash!=="#"+routePaths[v]&&window.history?.pushState){
   window.history.pushState(null,"","#"+routePaths[v]);
 }
 if($("modal")?.open)closeModal(false);

 document.querySelectorAll(".dock [data-view]").forEach(b=>{b.classList.toggle("active",b.dataset.view===page);if(b.dataset.view===page)b.setAttribute?.("aria-current","page");else b.removeAttribute?.("aria-current");});
 const go=$("routeBack");if(go){go.hidden=v===page;go.innerHTML=v===page?"":button("‹ Quay lại "+views[routeReturn[v]||page],'data-view="'+(routeReturn[v]||page)+'"','route-back-btn');}
 updateLive();render();
 if(scroll&&!liveData()&&["overview","vpn","devices","archive","security","agent","recovery","audit","telegram","server"].includes(v))refresh().catch(()=>{});
 if(scroll){const frame=$("shellScroll");if(frame)frame.scrollTop=0;else window.scrollTo?.({top:0,behavior:"auto"});if(prev!==v)$("mainView")?.focus?.({preventScroll:true});}
}
const pressing=new Set();let pointerSettledAt=0;
document.addEventListener("pointerdown",e=>{if(e.target?.closest?.("#mainView"))pressing.add(e.pointerId);},{passive:true});
for(const event of ["pointerup","pointercancel"])document.addEventListener(event,e=>{if(pressing.delete(e.pointerId))pointerSettledAt=Date.now()+150;},{passive:true});
window.addEventListener?.("blur",()=>pressing.clear(),{passive:true});
const isPressing=()=>pressing.size>0||Date.now()<pointerSettledAt;
function isEditing(){return ["INPUT","TEXTAREA","SELECT"].includes(document.activeElement?.tagName)||!!$("modal")?.open||!!document.querySelector("dialog[open]");}
async function load(force=false){
 const id=++loadId,first=!hasSnapshot&&!DATA.unavailable;
 try{
  const firstRequest=first&&window.goldenInitialState;
  const initial=firstRequest?await firstRequest():null;
  if(firstRequest&&(!initial?.ok||initial.body?.ok!==true))throw Error("Chưa nhận được dữ liệu mới.");
  const d=firstRequest?initial.body:await request("/api/state");
  if(id!==loadId)return;
  DATA=d;hasSnapshot=true;
  updateLive();updateServerSummary();if(["vpn","devices"].includes(VIEW))updateVpnStatus();
  if(!["create","profile","settings","server","e5","vpn","devices","telegram"].includes(VIEW)&&(!isEditing()&&!isPressing()||force||first&&VIEW==="overview")){const frame=$("shellScroll"),top=frame?.scrollTop;render();if(frame&&Number.isFinite(top))frame.scrollTop=top;}
 }catch(e){
  if(id!==loadId)return;
  DATA={...DATA,unavailable:true};updateLive();updateServerSummary();if(["vpn","devices"].includes(VIEW))updateVpnStatus();
  if(!["create","profile","settings","server","e5","vpn","devices","telegram"].includes(VIEW)&&(!isEditing()&&!isPressing()||first&&VIEW==="overview"))render();
  throw e;
 }
}
function refresh(force=false){if(activeLoad)return activeLoad;activeLoad=load(force).finally(()=>{activeLoad=null;});return activeLoad;}
function render(){
 if(!$("mainView"))return;
 // Avoid painting six decorative sections twice during boot. A neutral
 // loading card never claims health, traffic, or protection before evidence.
 if(VIEW==="overview"&&!hasSnapshot&&!DATA.unavailable){
  heading(views.overview,"Đang nhận dữ liệu");$("mainView").innerHTML=empty("Đang kiểm tra trạng thái Dashboard…");return;
 }
 if(VIEW==="overview")return renderOverview();
 if(VIEW==="vpn")return renderVPN();
 if(VIEW==="server")return renderServer();
 if(VIEW==="settings")return renderSettings();
 if(VIEW==="profile")return renderProfile();
 if(VIEW==="archive")return renderArchive();
 if(VIEW==="e5")return renderE5();
 if(VIEW==="create")return renderCreate();
 if(VIEW==="devices")return renderDevices();
 if(VIEW==="security")return renderSecurity();
 if(VIEW==="recovery")return renderRecovery();
 if(VIEW==="audit")return renderAudit();
 if(VIEW==="agent")return renderAgent();
 if(VIEW==="telegram")return renderTelegram();
}

function canonicalProfiles(d){
 const a=d?.profile_activity;
 if(!a||a.window!==60||!Number.isSafeInteger(a.sample_time)||sampleAge(a.sample_time)===null||sampleAge(a.sample_time)>=15||
    !Number.isSafeInteger(a.configured)||a.configured!==d.devices?.length||
    !Number.isSafeInteger(a.recent)||a.recent<0||a.recent>a.configured||
    !Number.isSafeInteger(a.unknown)||a.unknown<0||a.recent+a.unknown>a.configured||
    !Number.isSafeInteger(a.unmanaged)||a.unmanaged<0||a.unmanaged!==d.peers?.filter(p=>p.managed===false).length||
    !Array.isArray(a.profiles)||a.profiles.length!==a.configured||
    !a.profiles.every(p=>p&&["ACTIVE","IDLE","NEVER","UNKNOWN","DISABLED","EXPOSED","EXPIRED"].includes(p.state))||
    a.recent!==a.profiles.filter(p=>p.state==="ACTIVE").length||
    a.unknown!==a.profiles.filter(p=>p.state==="UNKNOWN").length)return null;
 return a;
}
  function renderOverview(){
    setHead(views.overview, "");
    const source=effectiveState(),i=source.intelligence||{}, s=source.summary||{};
    const details=Array.isArray(i.details)&&i.details.every(d=>d&&typeof d.title==="string"&&typeof d.status==="string"&&typeof d.evidence==="string")?i.details:[];
    const rows=Array.isArray(source.peers)?source.peers:[];
    const valid=!source.unavailable && source.ok===true && Array.isArray(source.peers)
      && Number.isSafeInteger(s.peers) && s.peers===rows.length
      && rows.every(p=>p && ["LIVE","RECENT","STALE","NEVER"].includes(p.status));
    const backup=details.find(d=>d.title==="Backup nội bộ");
    const fresh=source.health?.fresh===true && Number.isFinite(i.sample_time)
      && i.sample_time>0 && Date.now()/1000-i.sample_time>=-5 && Date.now()/1000-i.sample_time<180;
    // A positive conclusion requires fresh, coherent evidence. Failed/unknown data is never green.
    const highRisk=valid?highRiskCount(s,rows):"—";
    const riskIssue=Number.isSafeInteger(highRisk)&&highRisk>0;
    const allGood=valid && !!canonicalProfiles(source) && fresh && details.some(d=>d.title==="WireGuard") && highRisk===0 && source.health?.ok===true && i.status==="PASS" && backup?.status==="PASS"
      && details.length>0 && details.every(d=>d.status==="PASS");
    const riskPrimary=riskIssue&&!(fresh&&["FAIL","CHECK"].includes(i.status));
    const riskUnknown=valid&&fresh&&highRisk==="—"&&i.status==="PASS";
    const status=allGood?"PASS":fresh&&i.status==="FAIL"?"FAIL":riskPrimary||fresh&&i.status==="CHECK"?"CHECK":"UNKNOWN";
    const title=allGood?"Bạn không cần làm gì":status==="FAIL"?"Cần xử lý":status==="CHECK"?"Cần theo dõi":"Chưa xác minh";
    const actualIssue=!allGood && (i.status==="UNKNOWN" || fresh&&["FAIL","CHECK"].includes(i.status))
      && details.some(d=>d.status!=="PASS");
    $("refreshBtn")?.classList.toggle("has-notice",status==="FAIL"||status==="CHECK");
    const profiles=valid?canonicalProfiles(source):null;
    const count=profiles?.recent??null;
    const recommendation=allGood?"":riskPrimary||riskUnknown?"Đối chiếu thiết bị trong Bảo mật. Không tự thu hồi profile.":actualIssue?(i.action||"Xem chẩn đoán."):"Kiểm tra Agent để lấy dữ liệu mới.";
    const nextRoute=riskPrimary||riskUnknown?"security":fresh&&i.title==="Peer chưa được quản lý"?"security":fresh&&i.title==="Backup nội bộ"?"recovery":!fresh?"agent":"e5";
    const nextLabel=nextRoute==="security"?"Xem bảo mật":nextRoute==="agent"?"Xem Agent":nextRoute==="recovery"?"Xem Backup":"Xem chẩn đoán";
    const plainReason=String(i.reason||"Chưa có bằng chứng mới.").replace(/^Trạng thái dịch vụ\/lịch [a-zA-Z0-9@_.-]+: (inactive|failed|activating|deactivating|UNKNOWN)$/,(_,v)=>({
      inactive:"Dịch vụ hoặc lịch tự động chưa chạy.",failed:"Dịch vụ hoặc lịch tự động báo lỗi.",activating:"Dịch vụ đang khởi động.",deactivating:"Dịch vụ đang dừng.",UNKNOWN:"Chưa xác minh được trạng thái dịch vụ."
    }[v]));
    const reason=riskPrimary?highRisk+" peer có rủi ro cao theo kiểm tra máy chủ; chưa kết luận xâm nhập.":riskUnknown?"Chưa xác minh rủi ro thiết bị.":actualIssue?(i.title?i.title+": ":"")+plainReason:"Chưa nhận được mẫu đầy đủ và còn hiệu lực.";
    const backupStatus=valid&&fresh&&backup?.status==="PASS"?"Đạt":valid&&fresh&&backup?.status==="FAIL"?"Chưa đạt":valid&&fresh&&backup?.status==="CHECK"?"Cần kiểm tra":"Chưa xác minh";
    const backupOK=valid&&fresh&&backup?.status==="PASS";
    // WireGuard exports RX/TX from the server's perspective. Client receive is server TX.
    // These are cumulative counters for the configured peers, not rates or daily totals.
    const wireBytes=key=>{
      if(!valid||!rows.every(p=>Number.isSafeInteger(p[key])&&p[key]>=0))return null;
      const n=rows.reduce((sum,p)=>sum+p[key],0);
      return Number.isSafeInteger(n)?n:null;
    };
    const download=wireBytes("tx"),upload=wireBytes("rx");
    const totalBytes=download!==null&&upload!==null&&Number.isSafeInteger(download+upload)?download+upload:null;
    const fmtBytes=n=>{
      if(n===null)return "—";
      const [div,unit]=[[1099511627776,"TiB"],[1073741824,"GiB"],[1048576,"MiB"],[1024,"KiB"],[1,"B"]].find(([d])=>n>=d)||[1,"B"];
      return (n/div).toLocaleString(window.goldenLocale?.()||"vi-VN",{maximumFractionDigits:1})+" "+unit;
    };
    const traffic=fmtBytes(totalBytes);
    const icons={
      pin:'<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="2.5"/>',
      globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a17 17 0 0 1 0 18M12 3a17 17 0 0 0 0 18"/>',
      peers:'<rect x="3" y="4" width="13" height="12" rx="2"/><path d="M7 20h6m-3-4v4"/><rect x="17" y="10" width="5" height="11" rx="1.5"/>',
      db:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
      data:'<path d="M7 3v15m-4-4 4 4 4-4M17 21V6m-4 4 4-4 4 4"/>',
      shield:'<path d="m12 2 8 3v6c0 5-3 8-8 11-5-3-8-6-8-11V5z"/><path d="m8 12 3 3 5-6"/>',
      lock:'<rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/>',
      power:'<path d="M12 2v10M6.2 5.7a9 9 0 1 0 11.6 0"/>',
      down:'<path d="M12 3v14m-5-5 5 5 5-5M4 21h16"/>',
      up:'<path d="M12 20V4m-5 5 5-5 5 5"/>',
      speed:'<path d="M4 17a9 9 0 1 1 16 0M12 14l4-5M8 8l1 2m-4 3 2 1m10 0 2-1"/>',
      time:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
      sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
      moon:'<path d="M20 15a9 9 0 0 1-11-11 9 9 0 1 0 11 11z"/>',
      phone:' <rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10 18h4"/>'
    };
    const icon=(name)=>'<svg class="ov-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[name]+'</svg>';
    
    const listed=profiles?combined(source).filter(o=>o.c&&vpnActive(o)&&typeof o.name==="string").sort((a,b)=>(b.p?.last_activity_at||0)-(a.p?.last_activity_at||0)).slice(0,1):[];
    const mode=profiles&&source.view_mode==="split"?"HOME+":profiles&&source.view_mode==="full"?"Full Tunnel":"Chưa xác minh";
    const issue=riskPrimary||riskUnknown||actualIssue?reason:"Chưa nhận được mẫu đầy đủ và còn hiệu lực.";
    const sampleLabel=fresh?"Kiểm tra · "+ageText(sampleAge(i.sample_time)):"Mẫu chưa xác minh";
    const heroMarkup=`
      <section id="overviewHero" class="demo-hero intel-heading intel-${status.toLowerCase()}" aria-label="Tình trạng hệ thống">
        <div class="hero-main"><div class="status-seal" aria-hidden="true">
          <svg viewBox="0 0 64 64" fill="none" stroke-linejoin="round" stroke-linecap="round">
           <path d="M32 6 54 15v15c0 12-9 22-22 28C19 52 10 42 10 30V15z" stroke="currentColor" stroke-width="2.8"/>
           ${allGood?'<path d="m22 32 7 7 14-16" stroke="currentColor" stroke-width="3.7"/>':'<path d="M32 21v15m0 7v1" stroke="currentColor" stroke-width="3.6"/>'}
</svg></div>
          <div class="status-title"><h3>${esc(title)}</h3><p class="hero-verdict">${allGood?"Các kiểm tra máy chủ đạt.":esc(issue)}</p></div>
        </div>
        <div class="hero-footer"><span id="overviewSample">${esc(sampleLabel)}</span></div>
        ${!allGood?`<p class="hero-reason">${esc(recommendation||"Kiểm tra dữ liệu mới.")}</p>${button(nextLabel,'data-view="'+nextRoute+'"',"primary")}`:""}
      </section>`;
    const overviewBody=`
      <section class="demo-card overview-vpn" aria-label="VPN và lưu lượng">
        <button type="button" class="polish-row polish-vpn-link" data-view="vpn" aria-label="Mở VPN">${icon("pin")}<span class="polish-row-copy"><b>VPN · Frankfurt</b><small>${esc(mode)}</small></span><span aria-hidden="true">›</span></button>
        <div class="overview-traffic-title"><span>Lưu lượng tích lũy</span><strong data-metric="peer-total">${esc(traffic)}</strong></div>
        <div class="overview-traffic-split">
          <div class="connection-detail"><span>Nhận<b data-metric="peer-download">${esc(fmtBytes(download))}</b></span></div>
          <div class="connection-detail"><span>Gửi<b data-metric="peer-upload">${esc(fmtBytes(upload))}</b></span></div>
        </div>
      </section>
      <section class="demo-card polish-summary" aria-label="Thiết bị và backup">
        <button type="button" class="polish-row" data-view="devices">${icon("peers")}<span class="polish-row-copy"><b>Thiết bị VPN</b>${listed.length?'<small><i class="polish-static-dot"></i><span data-i18n-verbatim>'+esc(listed[0].name)+'</span></small>':""}</span><span class="polish-row-result"><strong data-metric="live-devices">${count===null?"—":count+"/"+profiles.configured}</strong><small>${profiles?"Hoạt động gần đây":"Chưa xác minh"}</small>${profiles?.unknown?`<small>${profiles.unknown} chưa xác minh</small>`:""}</span><span aria-hidden="true">›</span></button>
        <button type="button" class="polish-row" data-view="recovery">${icon("db")}<b>Backup nội bộ</b><strong class="backup-verdict ${backupOK?"is-ok":""}">${backupOK?"Toàn vẹn đạt":backupStatus}</strong><span aria-hidden="true">›</span></button>
      </section>
      <section class="demo-card berlin-card overview-clock-compact" aria-label="Đồng hồ">
        <div class="clock-left"><div class="ov-label city-head">${icon("time")}<button class="overview-city-link" data-view="settings" data-open-clock="true" type="button"><span id="overviewCity">—</span></button><span class="clock-zone" id="overviewZone">—</span></div>
          <strong id="overviewClock">--:--</strong></div>
        <div class="clock-right"><small id="overviewDate">—</small><div class="sun-events"><span>${icon("sun")} <b id="overviewSunrise">—</b></span><span>${icon("moon")} <b id="overviewSunset">—</b></span></div></div>
      </section>
      ${riskIssue&&!riskPrimary?`<button type="button" class="demo-card overview-risk-link" data-view="security">${icon("shield")}<span><b>Bảo mật · ${highRisk} peer rủi ro cao</b><small>Đối chiếu thiết bị</small></span><span aria-hidden="true">›</span></button>`:""}`;
    const overviewRoot=$("mainView"),oldHero=overviewRoot.querySelector?.("#overviewHero.intel-pass"),oldSample=oldHero?.querySelector?.("#overviewSample");
    if(allGood&&oldHero&&oldSample&&typeof oldHero.insertAdjacentHTML==="function"){
      // Re-render only the changing counters. Do not detach the healthy shield:
      // live polling must not restart its animation or make the ring blink.
      oldSample.textContent=sampleLabel;
      while(oldHero.nextElementSibling)oldHero.nextElementSibling.remove();
      oldHero.insertAdjacentHTML("afterend",overviewBody);
    }else overviewRoot.innerHTML=heroMarkup+overviewBody;
    clock();
    if(document.body.classList.contains("first-paint"))document.body.classList.remove("first-paint");
  }


function renderCreate(){
 heading(views.create,"Mỗi thiết bị có khóa riêng.");
 $("mainView").innerHTML=canAdmin()?'<form class="form form-card" id="createForm" method="post"><label>Tên thiết bị<input id="newName" required maxlength="48" pattern="[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}" placeholder="Ví dụ: iPhone-moi" autocomplete="off" autocapitalize="off" spellcheck="false"></label><label>Kiểu kết nối<select id="newMode"><option value="split">HOME+ — DNS và mạng VPN</option><option value="full">Full Tunnel — Internet IPv4 qua VPN</option></select></label><p class="meta">HOME+: Internet khác đi trực tiếp. Full Tunnel: IPv4 qua VPS, chặn IPv6. Mỗi thiết bị có profile và khóa riêng, mặc định không có quyền Dashboard.</p><label>Thời hạn<select id="newExpiry"><option value="forever">Không giới hạn</option><option value="1d">1 ngày</option><option value="7d">7 ngày</option><option value="30d">30 ngày</option><option value="90d">90 ngày</option></select></label><button class="primary" data-admin-only type="submit" id="createBtn">Xác nhận tạo profile</button></form>':empty("Bạn chỉ có quyền xem.");
}
const rowIdentity=p=>p?.public_key||p?.row_id||"";
function combined(d){
 const peers=d.peers||[], clients=d.devices||[], byKey=new Map(peers.map(p=>[rowIdentity(p),p]));
 const used=new Set();
 const all=clients.filter(c=>c.kind!=="peer-only").map(c=>{
  const p=byKey.get(rowIdentity(c));if(p)used.add(rowIdentity(c));
  return {c,p,key:"client:"+c.name,name:p?.name||c.display_name||c.name,ip:c.ip,status:c.exposed?"EXPOSED":c.expired?"EXPIRED":c.disabled?"DISABLED":p?.status||"UNKNOWN",attention:!!(c.exposed||c.expired||c.disabled||!p||needsReview(p)),backup:!!p?.is_backup};
 });
 for(const p of peers)if(!used.has(rowIdentity(p)))all.push({p,key:"peer:"+rowIdentity(p),name:p.name,ip:p.ip,status:p.status,attention:needsReview(p),backup:!!p.is_backup});
 return all;
}
function searchMarkup(){return '<label class="sr-only" for="searchInput">Tìm kiếm</label><input id="searchInput" type="search" placeholder="Tìm tên, IP, địa chỉ kết nối…" value="'+esc(query)+'" autocomplete="off">';}
function searchAttr(values){return 'data-search-text="'+esc(values.filter(v=>v!=null).join(" ").toLowerCase())+'"';}
function filterVisible(){document.querySelectorAll("#mainView [data-search-text]").forEach(n=>{n.hidden=!!query&&!String(n.dataset.searchText||"").includes(query.toLowerCase());});}
function matches(o){return !query||[o.name,o.ip,o.p?.endpoint,o.file,o.action,o.target].some(x=>String(x||"").toLowerCase().includes(query.toLowerCase()));}
function seen(p){if(!p||p.status==="NEVER")return "Chưa từng kết nối";if(Number.isSafeInteger(p.activity_age))return ageText(p.activity_age);const m=/^(\d+)m$/.exec(p.last_seen);return m?ageText(Number(m[1])*60):"Chưa xác minh";}
function disclosureKey(key){return ' data-row-key="'+esc(key)+'"'+(openRows.has(key)?" open":"");}
function peerTools(p,hideBackup=false){
 if(!p||!canAdmin())return "";
 const k=esc(p.public_key);
 return '<div class="tools">'+adminButton("Đổi tên profile",'data-rename="'+k+'" data-current="'+esc(p.name)+'"')+(p.can_trust?adminButton("Ghi nhận địa chỉ hiện tại",'data-trust="'+k+'"'):"")+(hideBackup?"":adminButton(p.is_backup?"Bỏ đánh dấu dự phòng":"Đánh dấu dự phòng",'data-mark="'+k+'" data-enabled="'+(!p.is_backup)+'"'))+'</div><details class="advanced-console"'+disclosureKey("peer:"+p.public_key+":alerts")+'><summary>Quản lý cảnh báo</summary><p class="meta">Tạm ẩn cảnh báo không thay đổi kết nối VPN.</p><div class="tools">'+["1h","24h","forever"].map((n,i)=>adminButton(["Ẩn 1 giờ","Ẩn 24 giờ","Ẩn đến khi mở lại"][i],'data-mute="'+k+'" data-duration="'+n+'"')).join("")+adminButton("Hiện lại cảnh báo",'data-unmute="'+k+'"')+'</div></details>';
}
function clientTools(c,p,compact=false){
 if(!canAdmin())return "";
 const n=esc(c?.name||""),protectedBackup=p?.is_backup===true;
 const lockedButton=(label,attr,cls="")=>protectedBackup?button(label,"disabled aria-disabled=\"true\"",cls):adminButton(label,attr,cls);
 const protection=protectedBackup?'<div class="device-protection"><b>Đang bảo vệ dự phòng</b><p>Bỏ đánh dấu dự phòng trước khi tắt, đổi khóa hoặc thu hồi.</p><div class="tools">'+adminButton("Bỏ đánh dấu dự phòng",'data-mark="'+esc(p.public_key)+'" data-enabled="false"')+'</div></div>':"";
 const sensitiveKey="client:"+(c?.name||"")+":"+(c?.public_key||"")+":sensitive";
 return c?protection+'<div class="tools">'+(!compact&&!c.disabled&&!c.exposed&&!c.expired?adminButton(c.conf_url?"QR / cấu hình":"Thông số cấu hình",'data-config="'+n+'"',"gold"):"")+(!c.exposed&&!c.expired?(c.disabled?adminButton("Bật kết nối",'data-enable="'+n+'"'):lockedButton("Tắt kết nối",'data-disable="'+n+'"')):"")+'</div>'+(p?peerTools(p,protectedBackup):c?adminButton("Đổi tên profile",'data-rename="'+esc(c.public_key)+'" data-current="'+esc(c.display_name||c.name)+'"'):"")+'<details class="advanced-console"'+disclosureKey(sensitiveKey)+'><summary>Thao tác nhạy cảm</summary><div class="tools">'+lockedButton("Đổi khóa",'data-rotate="'+n+'"',"blue")+lockedButton("Báo lộ khóa",'data-expose="'+n+'"',"bad")+lockedButton("Thu hồi thiết bị",'data-delete="'+n+'" data-delete-key="'+esc(c.public_key)+'"',"bad")+'</div><p class="meta">'+(protectedBackup?"Thu hồi đang khóa vì profile được đánh dấu dự phòng.":"Đổi khóa hoặc xóa sẽ làm profile cũ ngừng hoạt động.")+'</p></details>':protection+peerTools(p,protectedBackup)+(p?.can_delete?'<details'+disclosureKey("peer:"+p.public_key+":sensitive")+'><summary>Thao tác nhạy cảm</summary>'+adminButton("Xóa peer",'data-peer-delete="'+esc(p.public_key)+'"',"bad")+'</details>':"");
}
function vpnRowKey(o){return o.key+":"+(rowIdentity(o.c)||rowIdentity(o.p));}
function vpnBytes(n){
 if(!Number.isSafeInteger(n)||n<0)return "—";
 const [d,u]=[[1099511627776,"TiB"],[1073741824,"GiB"],[1048576,"MiB"],[1024,"KiB"],[1,"B"]].find(([d])=>n>=d)||[1,"B"];
 return (n/d).toLocaleString(window.goldenLocale?.()||"vi-VN",{maximumFractionDigits:2})+" "+u;
}
function vpnActivity(o){
 if(["DISABLED","EXPOSED","EXPIRED"].includes(o.status))return STATUS[o.status];
 const p=o.p;
 if(!p||p.activity_state==="UNKNOWN"||!p.activity_state)return "Chưa xác minh";
 if(p.activity_state==="NEVER")return "Chưa ghi nhận hoạt động";
 if(Number.isSafeInteger(p.activity_age)&&p.activity_age>=0){
  const age=p.activity_age<5?"Vừa xong":ageText(p.activity_age);
  return p.activity_state==="IDLE"?"Đang nghỉ":age;
 }
 return "Chưa xác minh";
}
const vpnActive=o=>o.status!=="DISABLED"&&o.status!=="EXPOSED"&&o.status!=="EXPIRED"&&o.p?.activity_state==="ACTIVE";
function deviceRow(o){
 const p=o.p,c=o.c,key=vpnRowKey(o),active=vpnActive(o);
 const color=active?"recent":["EXPOSED","EXPIRED"].includes(o.status)?"caution":"quiet";
 const status=active?"Hoạt động gần đây":vpnActivity(o);
 const traffic=p?("Nhận "+vpnBytes(p.tx)+" · Gửi "+vpnBytes(p.rx)):"—";
 const mode=p?.mode||c?.mode;
 const kv=(label,value,verbatim=false)=>'<div class="vpn-kv"><span>'+esc(label)+'</span><b'+(verbatim?' data-i18n-verbatim':'')+'>'+esc(value)+'</b></div>';
 const hs=p?.status==="NEVER"?"Chưa ghi nhận bắt tay":Number.isSafeInteger(p?.handshake_age)&&p.handshake_age>=0?ageText(p.handshake_age):"Chưa xác minh";
 const expired=c?.expiry_label==="Forever"?"Không giới hạn":c?.expiry_label||"Chưa xác minh";
 const canConfig=c&&!c.disabled&&!c.exposed&&!c.expired;
 const actions=canAdmin()?'<div class="vpn-row-actions">'+(canConfig?adminButton("Cấu hình",'data-config="'+esc(c.name)+'" data-config-key="'+esc(c.public_key)+'"',"gold"):"")+'<details class="vpn-manage"'+disclosureKey(key+":manage")+'><summary>Quản lý</summary><div class="vpn-manage-body">'+clientTools(c,p,true)+'</div></details></div>':"";
 return '<details class="vpn-profile" data-vpn-row="true"'+disclosureKey(key)+'><summary class="vpn-profile-summary"><span class="vpn-dot '+color+'" role="img" aria-label="'+esc(status)+'"></span><span class="vpn-name"><strong data-i18n-verbatim>'+esc(o.name)+'</strong><span class="vpn-traffic">'+esc(traffic)+'</span>'+(o.backup||c?.dashboard_admin||!c?'<small>'+esc([o.backup?"Dự phòng":"",c?.dashboard_admin?"Quản trị":"",!c?"Peer chưa quản lý":""].filter(Boolean).join(" · "))+'</small>':"")+'</span><span class="vpn-last">'+esc(vpnActivity(o))+'</span><span class="vpn-chevron" aria-hidden="true">›</span></summary><div class="vpn-expanded">'+kv("Chế độ",mode==="split"?"HOME+":mode==="full"?"Full Tunnel":"Chưa xác minh")+(canAdmin()?kv("IP VPN",o.ip||"Chưa xác minh",!!o.ip):"")+kv("Bắt tay gần nhất",hs)+(c?kv("Thời hạn",expired):"")+(p&&p.activity_known===false?'<p class="meta">Chưa xác minh hoạt động từ bộ đếm.</p>':"")+(canAdmin()?'<details class="vpn-technical"'+disclosureKey(key+":technical")+'><summary>Thông tin kỹ thuật</summary><p class="meta">Địa chỉ kết nối: <span data-i18n-verbatim>'+esc(p?.endpoint||"—")+'</span></p><p class="meta">Khóa công khai thiết bị: <span data-i18n-verbatim>'+esc(p?.public_key||c?.public_key||"—")+'</span></p></details>':"")+actions+'</div></details>';
}
function renderDevices(){return renderVPN();}
function renderSecurity(){
 heading(views.security,"Chỉ cảnh báo khi có bằng chứng cần xem xét.");
 if(!liveData()){$("mainView").innerHTML=empty("Chưa xác minh trạng thái bảo mật. Làm mới để kiểm tra.");return;}
 const peers=DATA.peers,watch=peers.filter(p=>needsReview(p)),activity=canonicalProfiles(DATA),clientsByKey=new Map(DATA.devices.map(c=>[rowIdentity(c),c]));
 const firewall=healthFresh()&&Array.isArray(DATA.intelligence?.details)?DATA.intelligence.details.find(d=>d.title==="Tường lửa"):null;
 $("mainView").innerHTML='<div class="item"><h3>Quyền truy cập</h3><p>'+esc(DATA.access_mode==='PASSWORD_FALLBACK'?'Chế độ mật khẩu dự phòng':'WireGuard Only')+' · '+(canAdmin()?"Quản trị":"Chỉ xem")+'</p><p class="meta">Tường lửa: '+esc(STATUS_LABEL[firewall?.status]||"Chưa xác minh")+'. Chưa kiểm tra truy cập từ Internet công cộng.</p></div><div class="item"><h3>'+ (watch.length?"Có "+watch.length+" thiết bị cần xem xét":peers.some(p=>!p.managed&&p.muted)?"Có peer chưa quản lý đang tạm ẩn":"Không có cảnh báo bảo mật từ các kiểm tra hiện tại")+'</h3><p class="meta">Chỉ đánh giá dấu hiệu có bằng chứng; không kết luận xâm nhập.</p><details><summary>Cách đánh giá</summary><p class="meta">Peer chưa quản lý có 35 điểm, đạt ngưỡng cao. Tạm ẩn giảm 20 điểm ưu tiên. Đổi Wi-Fi/5G hoặc lâu chưa kết nối không tự tăng điểm. Handshake không chứng minh toàn bộ lưu lượng được bảo vệ.</p></details>'+adminButton("Rà soát peer",'data-action="hygiene"')+'</div>'+searchMarkup()+'<div class="list">'+(peers.length?peers.map(p=>'<details class="item" '+searchAttr([p.name,p.ip,p.endpoint,p.trusted_endpoint])+'><summary><div class="device-title"><strong data-i18n-verbatim>'+esc(p.name)+'</strong>'+uiBadge(p.risk_level==="HIGH"?"bad":needsReview(p)||p.muted?"warn":"ok",p.muted?"Đã ẩn cảnh báo":RISK[p.risk_level]||"Chưa xác minh")+'</div><div class="meta">'+(canAdmin()&&p.ip?esc(p.ip)+' · ':'')+esc(statusLabel(p,!!activity,clientsByKey.get(rowIdentity(p))))+'</div></summary><div class="device-body">'+(needsReview(p)?'<p>Peer cần xem xét: '+esc((p.reasons||[]).filter(s=>!s.startsWith("Endpoint đổi")).map(s=>s==="Muted"?"Đã ẩn cảnh báo":s).join(" · ")||"Xem bằng chứng bên dưới.")+'</p>':"")+(p.endpoint_changed?'<p>Địa chỉ kết nối đã đổi; điều này có thể bình thường khi chuyển mạng.</p>':"")+'<details><summary>Thông tin kỹ thuật</summary><p class="meta">Điểm đánh giá: '+esc(p.risk)+(canAdmin()?' · Địa chỉ hiện tại: '+esc(p.endpoint||"Chưa xác minh")+' · Địa chỉ đã ghi nhận: '+esc(p.trusted_endpoint||"Chưa ghi nhận"):'')+'</p><p class="meta">Peer nhận '+esc(p.tx_h)+' · Peer gửi '+esc(p.rx_h)+'</p></details>'+peerTools(p)+'</div></details>').join(""):empty("Chưa có peer WireGuard."))+'</div>';filterVisible();
}
let backupExport=null,backupDeadline=0,backupExportTimer=null,backupExportConfirmed=false,backupSources=[];
const backupName=n=>typeof n==="string"&&/^\d{8}T\d{6}Z(?:-[a-f0-9]{8})?\.tar\.gz$/.test(n);
function rememberBackupExport(x){
 if(x===null){backupExport=null;backupDeadline=0;backupExportConfirmed=true;return;}
 if(!x||!backupName(x.source)||typeof x.name!=="string"||!/^\d{8}T\d{6}Z(?:-[a-f0-9]{8})?\.tar\.gz\.gvb$/.test(x.name)||!/^([a-f0-9]{32})$/.test(x.id)||!/^([a-f0-9]{64})$/.test(x.sha256)||!Number.isSafeInteger(x.size)||x.size<1||x.size>33*1024*1024||!Number.isSafeInteger(x.created_at)||x.created_at<1||!Number.isSafeInteger(x.rehearsal_at)||x.rehearsal_at<x.created_at||!Number.isSafeInteger(x.expires_in)||x.expires_in<0||x.expires_in>600||!["READY","EXPIRED","UNAVAILABLE"].includes(x.link_state)||!["EXPORT","EXPLICIT"].includes(x.rehearsal_kind)||!["NOT_REQUESTED","REQUESTED","PROVIDED"].includes(x.download_state)||x.rehearsal!=="ISOLATED_FILES_ONLY"||(x.link_state==="READY"?(x.url!=="/backup-export/"+x.id+".gvb"||x.expires_in===0):x.url!==null))throw Error("Bản xuất chưa hợp lệ.");
 backupExport=x;backupDeadline=Date.now()+x.expires_in*1000;backupExportConfirmed=true;
}
function backupLinkReady(){return backupExportConfirmed&&backupExport?.link_state==="READY"&&Date.now()<backupDeadline;}
function backupCountdown(){
 const el=$("backupExportCountdown");
 const left=Math.max(0,Math.ceil((backupDeadline-Date.now())/1000));
 if(!backupLinkReady()){if(backupExport?.link_state==="READY"&&left===0)paintBackupExport();return;}
 if(el)el.textContent=String(Math.floor(left/60)).padStart(2,"0")+":"+String(left%60).padStart(2,"0");
}
let backupHealth=null;
function backupShortTime(t){
 if(!Number.isSafeInteger(t)||t<1)return "—";
 return new Intl.DateTimeFormat(({vi:"vi-VN",de:"de-DE",en:"en-GB"})[window.goldenLanguage?.()]||"vi-VN",{timeZone:"Europe/Berlin",hour:"2-digit",minute:"2-digit",day:"2-digit",month:"2-digit",hour12:false}).format(new Date(t*1000));
}
function backupShortName(n){
 const m=/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z/.exec(n||"");
 return m?backupShortTime(Date.parse(m[1]+"-"+m[2]+"-"+m[3]+"T"+m[4]+":"+m[5]+":"+m[6]+"Z")/1000):"—";
}
function paintBackupExport(){
 clearTimeout(backupExportTimer);
 const root=$("backupExport");if(!root||VIEW!=="recovery")return;
 const admin=canAdmin(),x=admin?backupExport:null,source=backupSources[0],verified=backupHealth?.status==="PASS"&&(!admin||!!source),failed=backupHealth?.status==="FAIL";
 const ready=!!x&&backupLinkReady(),expired=!!x&&(x.link_state==="EXPIRED"||(x.link_state==="READY"&&Date.now()>=backupDeadline));
 const trusted=backupExportConfirmed&&!!backupHealth,canExport=trusted&&!!source,from=x&&backupSources.includes(x.source)?x.source:source;
 const seal=verified&&trusted?"ok":failed?"bad":"warn";
 const verdict=verified&&trusted?(x?.rehearsal==="ISOLATED_FILES_ONLY"?"Đã kiểm tra · Đã thử phục hồi":"Đã kiểm tra backup nội bộ"):failed?"Backup chưa đạt":trusted&&!source?"Chưa có backup":"Chưa xác minh backup";
 const title=verified&&trusted?"Backup an toàn":failed?"Backup cần xử lý":"Backup cần kiểm tra";
 const fileStatus=expired?"Link đã hết hạn":!trusted?"Chưa xác minh":ready?(x.download_state==="PROVIDED"?"Đã cấp dữ liệu":x.download_state==="REQUESTED"?"Đã yêu cầu tải":"Sẵn sàng tải"):x?"Link không khả dụng":"Chưa xuất mã hóa";
 const sig=JSON.stringify([admin,admin?backupHealth:backupHealth?.status,admin?backupSources:[],x?.id,x?.download_state,x?.rehearsal_at,x?.rehearsal_kind,ready,expired,trusted]);
 if(root.dataset.exportSignature===sig){if(ready){backupCountdown();backupExportTimer=setTimeout(()=>paintBackupExport(),Math.max(1,backupDeadline-Date.now()+30));}return;}
 root.dataset.exportSignature=sig;
 const wasOpen=$("backupTechnical")?.open===true;
 const primary=ready?'<a class="session-primary backup-primary" href="'+esc(x.url)+'" download="'+esc(x.name)+'" data-backup-download data-admin-only><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/></svg>Tải file .gvb</a>':x&&canExport?adminButton("Xuất lại",'data-export="'+esc(from)+'"',"green backup-primary"):verified&&canExport?adminButton("Xuất mã hóa",'data-export="'+esc(source)+'"',"green backup-primary"):trusted?adminButton("Tạo backup",'data-action="backup-now"',"green backup-primary"):button("Tạo backup","disabled","backup-primary");
 const secondary=(ready?adminButton("Thử phục hồi",'data-backup-test="true" aria-label="Thử file .gvb bằng passphrase"'):canExport?adminButton("Thử backup nội bộ",'data-backup="restore-rehearsal" data-file="'+esc(source)+'"'):"")+(ready&&canExport?adminButton("Xuất lại",'data-export="'+esc(from)+'"'):"");
 const history=backupSources.map((n,i)=>'<details class="backup-history-row"><summary><span>'+esc(backupShortName(n))+'</span><span class="meta">'+(i===0?"Bản mới nhất":"Bản sao "+(i+1))+'</span></summary><p class="meta" data-i18n-verbatim>'+esc(n)+'</p><div class="tools">'+(trusted?adminButton("Kiểm tra toàn vẹn",'data-backup="verify-backup" data-file="'+esc(n)+'"')+adminButton("Thử backup nội bộ",'data-backup="restore-rehearsal" data-file="'+esc(n)+'"')+adminButton("Xuất mã hóa",'data-export="'+esc(n)+'"'):"")+'</div></details>').join("");
 const technical=admin?'<details class="backup-technical" id="backupTechnical"'+(wasOpen?' open':'')+'><summary><span>'+flatIcon("settings")+' Chi tiết kỹ thuật</span>'+flatIcon("down")+'</summary><div class="backup-technical-body">'+(x?'<p class="meta">File .gvb</p><p class="backup-filename" data-i18n-verbatim>'+esc(x.name)+'</p><label for="backupSha">SHA256</label><textarea class="config-value backup-sha" id="backupSha" rows="3" readonly spellcheck="false" autocapitalize="off" data-i18n-verbatim>'+esc(x.sha256)+'</textarea>'+adminButton("Sao chép SHA256",'data-backup-copy="true"')+'<p class="meta" id="backupCopyFeedback" role="status"></p><p class="meta">'+esc(timestamp(x.created_at))+' · '+esc(x.size+' B')+'</p><p class="meta">'+(ready?'<span>Link tải còn</span> <b id="backupExportCountdown" data-i18n-verbatim></b>':esc(fileStatus))+'</p><p class="meta">'+esc(x.download_state==="PROVIDED"?"Máy chủ đã cấp toàn bộ dữ liệu; kiểm tra ứng dụng Files.":x.download_state==="REQUESTED"?"Đã yêu cầu tải; chưa xác nhận hoàn tất.":"Chưa yêu cầu tải trong phiên này.")+'</p><p class="meta">'+(x.rehearsal_kind==="EXPLICIT"?"Lần thử .gvb gần nhất đạt":"Đã kiểm tra khi xuất")+' · '+esc(timestamp(x.rehearsal_at))+'</p><p class="meta">Thử file .gvb cần passphrase, chỉ giải mã bản trên VPS trong thư mục cô lập, không ghi hệ thống. Chưa xác minh file trong Files hoặc phục hồi VPS thật.</p>':'')+'<div class="backup-history"><strong>Lịch sử backup nội bộ</strong><p class="meta">'+esc(backupHealth?.evidence||"Chưa có kết quả kiểm tra.")+'</p>'+(trusted?adminButton("Tạo backup mới",'data-action="backup-now"'):"")+(history||'<p class="meta">Chưa có bản sao nội bộ.</p>')+'<p class="meta">Bản nội bộ root-only; không bảo vệ khi mất VPS. Thử backup nội bộ không ghi lên hệ thống đang chạy.</p></div></div></details>':"";
 root.innerHTML='<div class="backup-hero"><span class="backup-seal '+seal+'">'+flatIcon("shield")+'</span><div><h3>'+esc(title)+'</h3><p class="backup-verdict '+seal+'">'+esc(verdict)+'</p></div></div>'+(admin?'<div class="backup-overview"><div class="backup-info-row"><span class="backup-info-label">'+flatIcon("server")+'<strong>Nội bộ</strong></span><span class="backup-info-data" data-i18n-verbatim>'+esc(source?backupShortName(source):"—")+'</span></div><div class="backup-info-row"><span class="backup-info-label">'+flatIcon("archive")+'<strong>File .gvb</strong></span><span class="backup-chip '+(expired?"warn":ready?"ok":"neutral")+'">'+esc(fileStatus)+'</span>'+(x?'<span class="backup-export-date" data-i18n-verbatim>'+esc(backupShortTime(x.created_at))+' · '+esc((x.size/1024).toFixed(1))+' KiB</span>':"")+'</div></div><div class="backup-main-actions">'+primary+(secondary?'<div class="backup-secondary">'+secondary+'</div>':"")+'</div>'+technical:'<p class="meta">Chỉ xem</p>');
 if(ready){backupCountdown();backupExportTimer=setTimeout(()=>paintBackupExport(),Math.max(1,backupDeadline-Date.now()+30));}
}
function renderRecovery(){
 heading(views.recovery,"");
 $("mainView").innerHTML='<section class="item backup-compact-card" id="backupExport" aria-label="Backup"></section>';
 paintBackupExport();renderBackupList();
}
function renderArchive(){
 heading(views.archive,"Khôi phục chỉ cấp khóa và IP mới.");
 const rec=liveData()&&Array.isArray(DATA.recovery)?DATA.recovery:null;
 $("mainView").innerHTML='<div class="item"><p class="meta">Khôi phục tạo khóa/IP mới. Không kích hoạt lại profile cũ.</p>'+searchMarkup()+(rec===null?empty("Chưa xác minh danh sách."):rec.length?rec.map((r,i)=>'<div class="item" '+searchAttr([r.file,r.name_guess,r.archived_name,r.mtime])+'><strong data-i18n-verbatim>'+esc(r.archived_name||"—")+'</strong><p class="meta">'+(r.archive_kind==="REVOKED"?"Đã thu hồi":"Bản lưu trữ cũ")+'</p><p class="meta">'+esc(utcStamp(r.mtime))+'</p><div class="tools">'+adminButton("Xem trước",'data-preview="'+esc(r.file)+'"')+adminButton("Tạo profile mới",'data-restore="'+esc(r.file)+'" data-name="'+esc(r.name_guess)+'"',"green")+'</div><details><summary>Mã lưu trữ</summary><p class="meta">'+esc(r.file)+'</p></details></div>').join(""):empty("Chưa có profile đã xóa hoặc đổi khóa."))+'</div>';
 filterVisible();
}
async function renderBackupList(){
 const root=$("backupExport"),serial=++backupSerial;if(!root)return;
 try{
  const d=await request("/api/vpnmax/dashboard/status");
  if(VIEW!=="recovery"||serial!==backupSerial)return;
  const age=sampleAge(d.observed_at);if(age===null||age>=30)throw Error("Chưa xác minh danh sách backup.");
  backupHealth=d.backup_health||{};backupSources=canAdmin()&&Array.isArray(d.backups)?d.backups.filter(backupName):[];
  if(canAdmin())rememberBackupExport(d.export_latest===undefined?null:d.export_latest);
  else backupExportConfirmed=true;
  paintBackupExport();
 }catch(_){if(VIEW==="recovery"&&serial===backupSerial){backupExportConfirmed=false;backupHealth=null;paintBackupExport();}}
}
const AUDIT={"create":"Tạo profile","restore":"Tạo profile phục hồi","disable":"Tắt profile","enable":"Bật profile","delete":"Xóa profile","rotate":"Đổi khóa","expose":"Báo lộ khóa","rename":"Đổi tên thiết bị","trust":"Ghi nhận địa chỉ","mute":"Ẩn cảnh báo","unmute":"Mở lại cảnh báo","mark":"Đánh dấu dự phòng","peer-delete":"Xóa peer","expire":"Profile hết hạn","profile.access":"Truy cập profile","backup.create":"Tạo backup","backup.verify":"Kiểm tra backup","backup.rehearsal":"Thử phục hồi","backup.scheduled":"Backup theo lịch","backup.export.encrypted":"Xuất backup mã hóa","backup.rehearsal.encrypted":"Thử bản mã hóa","account.viewer.create":"Thêm người chỉ xem","account.admin.password":"Đổi mật khẩu admin","account.viewer.enable":"Mở khóa người chỉ xem","account.viewer.disable":"Khóa người chỉ xem","account.viewer.reset":"Đặt lại mật khẩu người chỉ xem","account.viewer.delete":"Xóa người chỉ xem","account.session.revoke":"Thu hồi phiên"};
let auditPeriod="all",auditAction="all";
function auditRows(rows){
 const now=Date.now();
 const items=rows.filter(a=>a&&typeof a.time==="string"&&/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(a.time));
 const chosen=items.filter(a=>(auditAction==="all"||a.action===auditAction)&&(auditPeriod==="all"||(Date.parse(a.time.replace(" ","T")+"Z")<=now&&now-Date.parse(a.time.replace(" ","T")+"Z")<=Number(auditPeriod)*86400000)));
 return chosen.length?chosen.map(a=>'<div class="polish-audit-row"><strong>'+esc(AUDIT[a.action]||"Hoạt động quản trị")+'</strong><small>'+esc(utcStamp(a.time))+'</small></div>').join(""):empty("Chưa có hoạt động được ghi nhận.");
}
function paintAudit(){const root=$("auditList");if(root)root.innerHTML=auditRows(liveData()&&Array.isArray(DATA.audit)?DATA.audit:[]);}
function renderAudit(){
 heading(views.audit,"Nhật ký thao tác quản trị, không ghi lịch sử duyệt web.");
 if(!liveData()){$("mainView").innerHTML=empty("Chưa xác minh nhật ký. Bấm Làm mới.");return;}
 const options=Object.entries(AUDIT).map(([k,v])=>'<option value="'+esc(k)+'"'+(auditAction===k?" selected":"")+'>'+esc(v)+'</option>').join("");
 $("mainView").innerHTML='<div class="audit-filters"><label>Thời gian<select id="auditPeriod">'+[["all","Tất cả"],["1","24 giờ"],["7","7 ngày"],["30","30 ngày"]].map(([k,v])=>'<option value="'+k+'"'+(auditPeriod===k?" selected":"")+'>'+v+'</option>').join("")+'</select></label><label>Thao tác<select id="auditAction"><option value="all">Tất cả</option>'+options+'</select></label></div><div class="flat-list" id="auditList"></div>';
 paintAudit();const action=$("auditAction");if(action)action.value=auditAction;
 $("auditPeriod")?.addEventListener("change",e=>{auditPeriod=e.currentTarget.value;paintAudit();});
 action?.addEventListener("change",e=>{auditAction=e.currentTarget.value;paintAudit();});
}

function agentDetails(d,fresh){
 if(!fresh)return "";
 const peers=d.peers||[], a=canonicalProfiles(d), bytes=peers.every(p=>Number.isSafeInteger(p.rx)&&p.rx>=0&&Number.isSafeInteger(p.tx)&&p.tx>=0)?peers.reduce((sum,p)=>sum+p.rx+p.tx,0):null;
 return '<details class="item"><summary>Xem chi tiết Agent</summary><p class="meta">'+(a?esc(a.recent+"/"+a.configured+" hoạt động gần đây"):"Chưa xác minh")+'</p><p class="meta">Lưu lượng peer · v1.4: '+(bytes===null?"Chưa xác minh":(bytes/1048576).toFixed(1)+" MiB")+'. Tổng bộ đếm peer đang tồn tại; chưa xác định mốc bắt đầu, có thể đặt lại.</p>'+(a?combined(d).map(o=>'<p class="meta"><span data-i18n-verbatim>'+esc(o.name)+'</span> · '+esc(vpnActive(o)?"Hoạt động gần đây":vpnActivity(o))+(o.c?"":" · "+ "Peer chưa quản lý")+' · '+esc(o.p?.traffic||"Chưa xác minh lưu lượng")+'</p>').join(""):"")+'</details>';
}
function agentRecommendations(risk){
 return risk.map(p=>'<div class="item" data-rec-card><strong data-i18n-verbatim>'+esc(p.name)+'</strong><p class="meta">'+esc((p.reasons||[]).filter(r=>!r.startsWith("Endpoint đổi")).map(r=>r==="Muted"?"Đã ẩn cảnh báo":r).join(" · ")||"Xem bằng chứng trong Security Center.")+'</p><div class="tools">'+button("Xem thiết bị",'data-agent-review="'+esc(p.name)+'"')+button("Ẩn gợi ý tạm thời",'data-agent-dismiss="1"')+'</div></div>').join("");
}
function renderAgent(){
 heading(views.agent,"Kết luận từ các kiểm tra hiện có. Không tự sửa dịch vụ.");
 const d=effectiveState(),i=d.intelligence||{},fresh=liveData()&&healthFresh(),good=fresh&&i.status==="PASS",risk=fresh?d.peers.filter(p=>needsReview(p)):[];
 const conclusion=good?"Mẫu Agent đạt":fresh&&i.status==="FAIL"?"Có vấn đề cần kiểm tra":fresh&&i.status==="CHECK"?"Hệ thống cần chú ý":"Chưa xác minh đầy đủ";
 const reason=String(i.reason||"").replace(/^Trạng thái dịch vụ\/lịch [a-zA-Z0-9@_.-]+: (inactive|failed|activating|deactivating|UNKNOWN)$/,(_,v)=>({inactive:"Dịch vụ hoặc lịch tự động chưa chạy.",failed:"Dịch vụ hoặc lịch tự động báo lỗi.",activating:"Dịch vụ đang khởi động.",deactivating:"Dịch vụ đang dừng.",UNKNOWN:"Chưa xác minh được trạng thái dịch vụ."}[v]));
 $("mainView").innerHTML='<div class="item"><h3 class="'+(good?"green-text":"")+'">'+conclusion+'</h3>'+(!good&&fresh&&reason?'<p>'+esc(i.title||"")+' · '+esc(reason)+'</p>':"")+'<p><strong>'+(good?"Bạn không cần làm gì trên máy chủ.":"Việc cần làm")+'</strong></p>'+(!good?'<p>'+(fresh?esc(i.action||"Mở Overview để kiểm tra."):"Làm mới Dashboard khi có báo cáo mới.")+'</p>':"")+'<p class="meta">'+(fresh?esc(i.protection||"Handshake không xác minh toàn bộ lưu lượng thực tế."):"Chưa xác minh kết nối thiết bị.")+'</p><p class="meta">Mẫu sức khỏe: '+esc(ageText(sampleAge(i.sample_time)))+'</p><div class="tools">'+button("Xem Chẩn đoán",'data-view="e5"')+adminButton("Chạy kiểm tra một lần",'data-agent-action="run_once"')+'</div></div>'+(risk.length?'<div class="item"><h3>Thiết bị cần xem xét</h3><p>'+risk.length+' peer có dấu hiệu cần kiểm tra.</p>'+agentRecommendations(risk)+'</div>':"")+agentDetails(d,fresh);
}
function telegramStatusText(st){
 if(!st||st.unverified)return "Chưa xác minh";
 if(st.pending)return "Chờ ghép chat";
 if(!st.configured)return "Chưa kết nối";
 return st.running?"Đã kết nối":"Đã tắt";
}
function paintTelegramSummary(){
 const n=$("telegramSummary");if(VIEW!=="settings"||!n)return;
 const st=telegramStatus;
 n.innerHTML=uiBadge(st?.configured&&st.running&&!st.pending&&!st.unverified?"ok":"neutral",telegramStatusText(st));

}
async function loadTelegramStatus(){
 if(!canAdmin())return;
 const epoch=routeEpoch,id=++telegramRequest;
 try{
  const d=await request("/api/telegram/status");
  if(id!==telegramRequest||epoch!==routeEpoch)return;
  telegramStatus=d.telegram||{unverified:true};
 }catch(_){if(id!==telegramRequest||epoch!==routeEpoch)return;telegramStatus={unverified:true};}
 if(VIEW==="telegram"&&!isEditing()&&!$("telegramToken")?.value)renderTelegram(false);
 if(VIEW==="settings")paintTelegramSummary();
}
function renderTelegram(load=true){
 heading(views.telegram,"Chat riêng · cảnh báo và báo cáo");
 const st=telegramStatus,admin=canAdmin(),pending=st?.pending===true;
 if(!admin){$("mainView").innerHTML=empty("Chỉ quản trị viên được thiết lập hoặc đổi bot.");return;}
 if(pending&&Number.isSafeInteger(st.pair_expires)&&Date.now()/1000>=st.pair_expires)telegramPairCode="";
 const pair=pending?'<div class="item"><h3>Ghép chat riêng</h3>'+(telegramPairCode?'<p>Mở bot'+(st?.bot_username?" @"+esc(st.bot_username):"")+' trong Telegram. Gửi lệnh:</p><pre>/pair '+esc(telegramPairCode)+'</pre><p class="meta">Mã một lần, hết hạn sau 10 phút.</p>':'<p class="meta">Mã không còn trên màn hình. Nếu đã gửi mã, bấm kiểm tra; nếu chưa, hủy và ghép lại.</p>')+'<div class="tools">'+adminButton("Kiểm tra ghép nối",'data-telegram-action="pair"',"primary")+adminButton("Hủy ghép nối",'data-telegram-action="cancel"')+'</div></div>':"";
 const form=(!pending&&(telegramChanging||st&&!st.unverified&&!st.configured))?'<form class="form form-card" id="telegramSetupForm" method="post"><h3>'+ (telegramChanging?"Đổi bot riêng":"Thiết lập bot riêng")+'</h3><label>Bot Token<input id="telegramToken" type="password" required maxlength="128" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Dán token từ BotFather"></label><label class="flat-row flat-setting"><span class="flat-copy"><strong>Cảnh báo sự cố</strong><small>Hai mẫu mới xác nhận lỗi / phục hồi.</small></span><input id="telegramAlerts" class="flat-toggle" type="checkbox" checked></label><p class="meta">Token chỉ truyền qua WireGuard, lưu root-only và không hiện lại. Dùng bot riêng từ BotFather.</p><button class="primary" data-admin-only type="submit">Ghép chat riêng</button>'+(telegramChanging?adminButton("Hủy đổi bot",'data-telegram-change="cancel"'):"")+'</form>':"";
 const actions=st?.configured&&!pending&&!st.unverified&&!telegramChanging?'<div class="tools">'+(st.running?adminButton("Tắt Telegram",'data-telegram-action="off"',"bad"):adminButton("Bật Telegram",'data-telegram-action="on"',"primary"))+adminButton("Kiểm tra kết nối",'data-telegram-action="check"')+adminButton("Đổi bot",'data-telegram-change="start"')+'</div>':"";
 $("mainView").innerHTML='<div class="item"><div class="flat-row">'+flatIcon("send")+'<div class="flat-copy"><h3>Golden Ops</h3><small>'+esc(st?.bot_username?"@"+st.bot_username:"Trợ lý Telegram riêng")+'</small></div>'+uiBadge(st?.running&&!pending&&!st.unverified?"ok":"neutral",telegramStatusText(st))+'</div><p class="meta">'+(st?.unverified||!st?"Làm mới để xác minh trạng thái.":st.configured?"Cảnh báo "+(st.alerts?"bật":"tắt")+". Báo sáng/tháng cài trong Agent của bot.":"Bot chỉ nhận lệnh từ chat đã ghép.")+'</p>'+actions+'</div>'+pair+form;
 if(load)loadTelegramStatus();
}
async function telegramAction(action,body={}){
 if(busy||!canAdmin())return;busy=true;telegramRequest++;
 const epoch=routeEpoch;
 try{
  const result=await apiPost("/api/telegram/control",{action,confirm:true,...body});
  if(action==="setup"){if(VIEW==="telegram"&&epoch===routeEpoch)telegramPairCode=result.pair_code||"";telegramChanging=false;toast("Đã xác minh bot. Gửi mã ghép trong Telegram.");}
  else if(action==="pair"){telegramPairCode="";toast("Đã ghép chat và bật Telegram.");}
  else if(action==="cancel"){telegramPairCode="";telegramChanging=false;toast("Đã hủy ghép nối.");}
  else if(action==="on")toast("Đã bật Telegram.");
  else if(action==="off")toast("Đã tắt Telegram.");
  else if(action==="check")toast("Đã gửi tin kiểm tra vào Telegram.");
  telegramStatus=result.telegram||telegramStatus;
  if(VIEW==="telegram"&&epoch===routeEpoch){renderTelegram(false);loadTelegramStatus();}
  else if(VIEW==="settings")paintTelegramSummary();
 }catch(e){toast(friendly(e.message,"Chưa thực hiện được Telegram. Kiểm tra lại thông tin."));}
 finally{busy=false;}
}

  async function fetchSystem(){
    const controller=typeof AbortController==="function"?new AbortController():null;
    const timer=controller?setTimeout(()=>controller.abort(),4500):null;
    try{
      const r=await fetch("/api/system/info",{cache:"no-store",...(controller?{signal:controller.signal}:{})});
      const d=await r.json();if(!r.ok||!d||d.ok!==true)throw Error("unverified");return d;
    }finally{if(timer!==null)clearTimeout(timer);}
  }
  function trafficDisplay(t){
    const age=sampleAge(t?.sample_time);
    const valid=t?.status==="PASS"&&t.version==="1.4"&&age!==null&&age<90&&Number.isSafeInteger(t.since)&&t.since>0&&t.since<=t.sample_time&&typeof t.month_key==="string"&&/^\d{4}-(0[1-9]|1[0-2])$/.test(t.month_key)&&t.month_basis==="UTC"&&typeof t.month==="string"&&/^\d+\.\d{3} GiB$/.test(t.month)&&typeof t.all==="string"&&/^\d+\.\d{3} GiB$/.test(t.all)&&Number.isSafeInteger(t.gaps)&&t.gaps>=0;
    const knownSample=age!==null?"Mẫu: "+timestamp(t.sample_time)+" · "+ageText(age):"Chưa xác minh thời điểm lấy mẫu";
    return `<div class="data-card">
      <div class="data-title">Lưu lượng máy chủ · v1.4</div>
      ${valid?`<div class="data-row"><span>Tháng ${esc(t.month_key)} (UTC)</span><b>${esc(t.month)}</b></div>
        <div class="data-row"><span>Tích lũy quan sát</span><b>${esc(t.all)}</b></div>
        <p>Ghi nhận từ: ${esc(timestamp(t.since))}</p><p>Bộ đếm WAN của VPS, gồm cả lưu lượng ngoài VPN. Kế thừa lịch sử trước nâng cấp; tháng tính theo UTC, không gán lại lưu lượng ở ranh giới tháng.</p>
        ${t.gaps?`<p>Có ${esc(t.gaps)} lần chuyển kỳ hoặc đặt lại bộ đếm; tổng có thể thiếu hoặc xấp xỉ.</p>`:""}`:`<p>Chưa xác minh lưu lượng hiện tại. ${age!==null&&age>=90?"Mẫu quá cũ.":""}</p>`}
      <p class="updated">${esc(knownSample)}${valid?"":" · Chưa xác minh"}</p></div>`;
  }
  async function refreshSystem(report=false){
    const body=$("systemBody"), status=$("systemLiveText");
    if(VIEW!=="server"||!body||!status||systemPending===body)return;
    systemPending=body;
    const generation=routeEpoch;
    const same=()=>VIEW==="server"&&routeEpoch===generation&&$("systemBody")===body;
    if(body.dataset.serverValid!=="true")status.textContent="Đang lấy số liệu";
    try{
      const data=await fetchSystem(),age=sampleAge(data.sample_time),fresh=age!==null&&age<15;
      if(!same())return;
      writeServerMetrics(body,fresh?data:null);
      status.textContent=fresh&&[data.cpu?.percent,data.ram?.percent,data.disk?.percent].some(v=>flatPercent(v)!=="—")?"Số liệu mới từ máy chủ":"Chưa có số liệu mới";
      const detail=$("serverTechnicalBody");
      if(detail){
       const usage=m=>[m?.used,m?.total].filter(x=>typeof x==="string"&&x.trim()).join(" / ");
       const pct=flatPercent(fresh?data.swap?.percent:null);
       const lines=fresh&&Array.isArray(data.lines)?data.lines.filter(v=>typeof v==="string").join("\n"):"Chưa có dữ liệu kỹ thuật mới.";
       const measured=fresh?"":'<p class="meta">Mẫu tài nguyên chưa được xác minh.</p>';
       detail.innerHTML=measured+trafficDisplay(data.data)+'<pre>'+esc(lines)+'</pre><p class="meta">'+(age===null?"Chưa có thời điểm lấy mẫu":"Mẫu tài nguyên: "+esc(timestamp(data.sample_time)))+'</p>';
      }
    }catch(_){
      if(!same())return;
      writeServerMetrics(body,null);
      status.textContent="Chưa có số liệu mới";
      const detail=$("serverTechnicalBody");if(detail)detail.innerHTML='<p class="meta">Chưa nhận được số liệu. Kiểm tra VPN rồi bấm Làm mới.</p>';
      if(report)throw Error("Chưa nhận được số liệu máy chủ. Kiểm tra VPN rồi thử lại.");
    }finally{if(systemPending===body)systemPending=null;}
  }

  function backupPasswordFields(){return [document.querySelector('meta[name="golden-auth"]')?.content==="wireguard"?null:["current_password","Mật khẩu admin hiện tại","password",0],["passphrase","Passphrase mã hóa riêng (ít nhất 16 ký tự)","password",16]];}
  function exportBackup(n){
    if(!canAdmin()||!window.goldenSensitiveDialog||!backupName(n))return;
    window.goldenSensitiveDialog("Xuất backup mã hóa",[...backupPasswordFields(),["repeat","Nhập lại passphrase","password",16]],async b=>{
      const result=await apiPost("/api/backup/export",{...b,file:n});
      rememberBackupExport(result);
      return ()=>{if(VIEW==="recovery"){backupSerial++;paintBackupExport();renderBackupList();}toast("Đã xuất mã hóa. Kết quả nằm trên màn Backup.");};
    },"Bản nội bộ vẫn root-only chưa mã hóa. Chỉ file xuất AES-256-GCM được tải. Không lưu passphrase trong Dashboard.");
  }
  function testEncryptedBackup(){
    if(!canAdmin()||!backupLinkReady()||!window.goldenSensitiveDialog)return;
    const x=backupExport;
    window.goldenSensitiveDialog("Thử file .gvb bằng passphrase",backupPasswordFields(),async values=>{
      const proof=await apiPost("/api/backup/rehearsal-encrypted",{...values,id:x.id,sha256:x.sha256});
      if(proof.rehearsal!=="ISOLATED_FILES_ONLY"||proof.id!==x.id||proof.sha256!==x.sha256||!Number.isSafeInteger(proof.rehearsal_at))throw Error("Chưa kiểm chứng file .gvb.");
      return ()=>{if(backupExport?.id===x.id)backupExport={...backupExport,rehearsal_at:proof.rehearsal_at,rehearsal_kind:"EXPLICIT"};if(VIEW==="recovery"){backupSerial++;paintBackupExport();renderBackupList();}toast("Đã thử file .gvb trong thư mục cô lập.");};
    },"Nhập passphrase của đúng file .gvb này. Chỉ chạy trong thư mục cô lập, không ghi hệ thống.");
  }
  async function copyBackupSHA(){
    const el=$("backupSha"),x=backupExport;if(!canAdmin()||!el||!x||el.value!==x.sha256)return;
    const feedback=msg=>{if($("backupSha")===el&&$("backupCopyFeedback"))$("backupCopyFeedback").textContent=msg;};
    if(typeof navigator.clipboard?.writeText==="function")try{await navigator.clipboard.writeText(x.sha256);feedback("Đã sao chép.");return;}catch(_){}
    if($("backupSha")!==el)return;
    const selected=selectConfigField(el);let copied=false;if(selected)try{copied=document.execCommand?.("copy")===true;}catch(_){}
    feedback(copied?"Đã sao chép.":selected?"Đã chọn văn bản. Nhấn giữ rồi chọn Sao chép.":"Chọn văn bản thủ công.");
  }
let modalTrigger=null,modalDecision=null;
function openModal(title,html,verbatim=false){
 const dlg=$("modal");if(!dlg||dlg.open)return false;
 modalSerial++;modalTrigger=document.activeElement;if(verbatim)$("modalTitle").setAttribute?.("data-i18n-verbatim","");else $("modalTitle").removeAttribute?.("data-i18n-verbatim");$("modalTitle").textContent=title;$("modalBody").innerHTML=html;dlg.showModal();
 $("modalClose")?.focus?.({preventScroll:true});return true;
}
function closeModal(restore=true,value=null){
 const dlg=$("modal");if(!dlg?.open)return;
 modalSerial++;clearTimeout(configTimer);configIdentity=null;const resolve=modalDecision;modalDecision=null;
 dlg.close();$("modalBody").replaceChildren();
 if(restore&&modalTrigger?.isConnected)modalTrigger.focus?.({preventScroll:true});
 modalTrigger=null;if(resolve)resolve(value);
}
function decision(title,message,input,options){
 if(!openModal(title,`<form id="safeDecision"><p>${esc(message)}</p>${input?`<label>${esc(input.label)}<input id="safeDecisionValue" required maxlength="64" autocomplete="off" value="${esc(input.value||"")}"></label>`:""}<div class="tools"><button type="button" id="safeDecisionCancel">Hủy</button><button type="submit" class="${options?.danger?"bad":"gold"}">${esc(options?.confirmLabel||"Xác nhận")}</button></div></form>`))return Promise.resolve(null);
 return new Promise(resolve=>{modalDecision=resolve;
  $("safeDecisionCancel")?.addEventListener("click",()=>closeModal(true,null),{once:true});
  $("safeDecision")?.addEventListener("submit",e=>{e.preventDefault();closeModal(true,input?$("safeDecisionValue")?.value.trim():true);},{once:true});
 });
}
function profileURL(v,ext,name,identity){return v==="/client/"+name+"."+ext+"~"+identity&&/^[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}$/.test(name)?esc(v):"";}
const configKey=v=>typeof v==="string"&&/^[A-Za-z0-9+/]{43}=$/.test(v);
let configIdentity=null,configTimer=null;
function copyFeedback(message){const el=$("configFeedback");if(el)el.textContent=message;}
function selectConfigField(el){
 try{el.focus();el.select();el.setSelectionRange(0,el.value.length);return true;}catch(_){return false;}
}
async function copyConfigField(id,selectOnly=false){
 if(!canAdmin()||!$("modal")?.open||!["configText","publicParameters"].includes(id))return;
 const el=$(id);if(!el||typeof el.value!=="string"||!el.value)return;
 const serial=modalSerial,valid=()=>serial===modalSerial&&$("modal")?.open&&$(id)===el;
 if(selectOnly){const selected=selectConfigField(el);if(valid())copyFeedback(selected?"Đã chọn văn bản. Nhấn giữ rồi chọn Sao chép.":"Chọn văn bản thủ công.");return;}
 // Clipboard API normally requires a secure context; the legacy user-gesture
 // path also supports many HTTP Safari versions. Never report false success.
 if(typeof navigator.clipboard?.writeText==="function"){
  try{await navigator.clipboard.writeText(el.value);if(valid())copyFeedback("Đã sao chép.");return;}catch(_){}
 }
 if(!valid())return;
 const selected=selectConfigField(el);
 let copied=false;
 if(selected)try{copied=document.execCommand?.("copy")===true;}catch(_){}
 if(valid())copyFeedback(copied?"Đã sao chép.":selected?"Đã chọn văn bản. Nhấn giữ rồi chọn Sao chép.":"Chọn văn bản thủ công.");
}
function configTextarea(id,label){
 return '<label class="sr-only" for="'+id+'">'+esc(label)+'</label><textarea class="config-value config-full" id="'+id+'" rows="9" readonly spellcheck="false" autocapitalize="off" autocomplete="off" data-i18n-verbatim></textarea>';
}
async function loadConfigText(b){
 const cur=configIdentity;
 if(!cur||cur.serial!==modalSerial||!$("modal")?.open||!canAdmin())return;
 if(b)b.disabled=true;
 try{
  const r=await apiPost("/api/client/config",{name:cur.name,export_id:cur.id,format:"text"});
  if(cur!==configIdentity||cur.serial!==modalSerial||!$("modal")?.open||!canAdmin())return;
  if(r.name!==cur.name||r.export_id!==cur.id||typeof r.text!=="string"||!r.text||r.text.length>16384)throw Error();
  $("secretConfig").innerHTML=configTextarea("configText","Cấu hình WireGuard")+'<div class="tools">'+adminButton("Sao chép toàn bộ",'id="copyConfig"',"gold")+'</div><p class="meta">Giữ khóa riêng an toàn. Không gửi cấu hình qua Telegram.</p>';
  $("configText").value=r.text;copyFeedback("");
  if(b)b.hidden=true;
  const exports=$("configConfirmedExports");if(exports)exports.hidden=false;
  clearTimeout(configTimer);configTimer=setTimeout(()=>{if(configIdentity===cur&&$("modal")?.open)closeModal();},60000);
 }catch(_){if(cur===configIdentity)copyFeedback("Chưa tải được cấu hình. Làm mới rồi thử lại.");}
 finally{if(b)b.disabled=false;}
}
async function showConfig(name,note="",expected=null,focus="",selectedPub=null){
 if(!canAdmin())return;
 const epoch=routeEpoch,serial=modalSerial,d=await apiPost("/api/client/config",{name,...(expected?{export_id:expected}:{})});
 if(epoch!==routeEpoch||serial!==modalSerial||!canAdmin())return;
 if(d.name!==name||!configKey(d.device_public_key)||(selectedPub&&selectedPub!==d.device_public_key)||!configKey(d.server_public_key)||typeof d.local_key!=="boolean"||
    !/^[0-9a-f]{64}$/.test(d.export_id)||(expected&&expected!==d.export_id))throw Error("Chưa xác minh được cấu hình.");
 const conf=profileURL(d.conf_url,"conf",name,d.export_id),qr=profileURL(d.qr_url,"png",name,d.export_id);
 if(!d.local_key&&(!conf||!qr))throw Error("Chưa xác minh được địa chỉ tải profile.");
 const publicText="[Interface]\nAddress = "+d.address+"\nDNS = "+d.dns+"\n# DevicePublicKey = "+d.device_public_key+"\n\n[Peer]\nPublicKey = "+d.server_public_key+"\nEndpoint = "+d.endpoint+"\nAllowedIPs = "+d.routes+"\nPersistentKeepalive = "+d.keepalive;
 const actions=d.local_key?configTextarea("publicParameters","Thông số công khai")+'<div class="tools">'+adminButton("Sao chép toàn bộ",'data-copy-field="publicParameters"',"gold")+'</div>':
  '<div id="secretConfig"></div><div class="config-export-actions">'+adminButton("Xác nhận mở cấu hình",'data-show-conf="'+esc(name)+'" id="showConfigText"',"gold")+'</div><p class="meta">Cấu hình tự ẩn sau 60 giây.</p><div id="configConfirmedExports" class="config-export-actions" hidden><a id="downloadConfig" class="config-download" data-admin-only href="'+conf+'" download="'+esc(name)+'.conf">Tải file .conf</a>'+adminButton("Hiện QR",'id="configQrBtn" data-config-qr="'+qr+'"','')+'<div id="configQrArea"></div></div>';
 const extra=d.local_key?"":'<details class="config-public-detail"><summary>Khóa công khai thiết bị</summary><p class="meta" data-i18n-verbatim>'+esc(d.device_public_key)+'</p></details>';
 const label=DATA.devices?.find(c=>c.name===name)?.display_name||DATA.peers?.find(p=>p.public_key===d.device_public_key)?.name||name;
 if(!openModal(label,'<p class="meta">'+esc(d.local_key?"Thông số công khai · nhập tay; khóa riêng giữ trên thiết bị.":note||"Cấu hình riêng của profile. Chỉ dành cho quản trị.")+'</p>'+actions+extra+'<p class="config-feedback" id="configFeedback" role="status" aria-live="polite"></p>',true))return;
 configIdentity={name,id:d.export_id,serial:modalSerial};
 if(d.local_key){$("publicParameters").value=publicText;const cur=configIdentity;clearTimeout(configTimer);configTimer=setTimeout(()=>{if(configIdentity===cur&&$("modal")?.open)closeModal();},60000);return;}
 // Even a direct admin link only opens the confirmation. No QR/image request
 // or secret .conf download is made before the explicit action.
 $("showConfigText")?.focus?.({preventScroll:true});
}
let lastExportNavigation="";
function openExportNavigation(){
 const target=exportTarget(),hash=window.location.hash;
 if(!target){lastExportNavigation="";return;}
 if(lastExportNavigation===hash)return;lastExportNavigation=hash;
 if(!canAdmin()){toast("Tài khoản chỉ xem.");return;}
 if(VIEW!=="devices")return;
 // User clicked a link; it only opens an authenticated modal, never writes a peer
 // or copies/downloads secrets automatically.
 showConfig(target.name,"",target.identity,target.focus).catch(e=>toast(e.message)).finally(()=>{if(window.location.hash===hash){window.history?.replaceState?.(null,"","#vpn/devices");lastExportNavigation="";}});
}
async function mutate(url,body,message,after){
 if(busy||!canAdmin())return;busy=true;const epoch=routeEpoch;
 try{
  const result=await apiPost(url,body);
  toast(message);
  if(after&&epoch===routeEpoch)await after(result);
  try{await refresh();}catch(_){toast(message+" Dữ liệu giao diện chưa cập nhật; bấm Làm mới.");}
 }catch(e){toast(friendly(e.message,"Chưa xác minh được kết quả. Làm mới danh sách trước khi thử lại."));}
 finally{busy=false;}
}
async function configAfter(d){
 try{setView("devices",false);await showConfig(d.name,d.message||"Đã tạo profile. Nhập profile mới trên iPhone.");}
 catch(_){toast("Profile đã thay đổi. Vào Thiết bị để tải cấu hình mới; không tạo lại.");}
}
function verifyResult(act,r){
 if(act==="repair-safe" && r.diagnostic_only===true && Array.isArray(r.checks)){
  const problems=r.checks.filter(c=>c.status!=="PASS");
  openModal("Chẩn đoán sự cố",'<h3>'+(problems.length?"Có mục cần kiểm tra":"Không phát hiện lỗi trong các kiểm tra này")+'</h3><p>Chỉ chẩn đoán, không thay đổi dịch vụ.</p>'+(problems.length?'<p>'+esc(problems[0].name)+': '+esc(problems[0].proposal)+'</p>':"<p>Bạn không cần sửa dịch vụ.</p>")+'<details><summary>Xem chi tiết kiểm tra kỹ thuật</summary>'+r.checks.map(c=>'<div class="intel-detail-line"><strong>'+esc(c.name)+' · '+esc(STATUS_LABEL[c.status]||"Chưa xác minh")+'</strong><span>'+esc(c.proposal)+'</span></div>').join("")+'</details>');
 }else if(act==="verify-backup"){
  openModal("Kiểm tra bản sao",'<p>'+(r.manifest===true?"Checksum và hash từng file hợp lệ.":"Checksum archive hợp lệ, chưa có manifest từng file.")+'</p><p>Không phải bằng chứng khôi phục VPS thành công.</p>');
 }else if(act==="restore-rehearsal"){
  openModal("Thử backup nội bộ",'<p>'+(r.rehearsal==="ISOLATED_FILES_ONLY"?"Đã kiểm tra file trong thư mục cô lập.":"Chưa xác nhận được thử phục hồi file trong thư mục cô lập.")+'</p><p>Không ghi đè cấu hình live; chưa thử phục hồi VPS thật.</p>');
 }else if(act==="backup-now"){toast("Đã tạo bản sao nội bộ.");}
 else if(act==="hygiene"){setView("security",false);}
 else if(act==="status"){toast("Đã đọc báo cáo kiểm tra.");}
}
async function runAction(act,file){
 if(!["backup-now","verify-backup","restore-rehearsal","repair-safe","status","hygiene"].includes(act)||!canAdmin())return;
 if(act==="restore-rehearsal"&&!await decision("Thử backup nội bộ","Chạy chỉ trong thư mục cô lập, không ghi vào VPN đang chạy. Tiếp tục?"))return;
 return mutate("/api/vpnmax/dashboard/run",{action:act,...(act==="restore-rehearsal"?{confirm:true}:{}),...(file?{file}:{})},"Đã nhận kết quả.",r=>verifyResult(act,r));
}
async function clicked(e){
 const target=e.target?.closest?e.target:e.target?.parentElement;
 const b=target?.closest?.("button,a[data-view]");if(!b||b.disabled)return;
 if(b.hasAttribute?.("data-admin-only")&&!canAdmin())return;
 const d=b.dataset||{},id=b.id;
 if(d.view){e.preventDefault();setView(d.view);if(d.view==="settings"&&d.openClock==="true"&&$("settingsCityTitle"))$("settingsCityTitle").open=true;return;}
 if(d.theme){e.preventDefault();return setTheme(d.theme);}
 if(id==="refreshBtn"||d.refreshServer!==undefined){
  if(b.disabled)return;b.disabled=true;const original=b.innerHTML;b.setAttribute("aria-busy","true");b.setAttribute("aria-label","Đang kiểm tra");return Promise.resolve(VIEW==="server"?Promise.all([refreshSystem(true),refresh(true)]):VIEW==="e5"?refreshE5(true):(VIEW==="telegram"||VIEW==="settings")&&canAdmin()?loadTelegramStatus():VIEW==="profile"?loadDisplayName().then(ok=>{if(!ok)throw Error("Chưa xác minh tên hiển thị.");}):VIEW==="recovery"?renderBackupList():refresh(true)).then(()=>toast("Đã cập nhật dữ liệu.")).catch(e=>toast(e.message)).finally(()=>{b.disabled=false;b.innerHTML=original;b.removeAttribute("aria-busy");b.setAttribute("aria-label","Làm mới dữ liệu trang");});
 }
 if(id==="modalClose")return closeModal();
 if(id==="editDisplayName")return renameDisplayName();
 if(d.dmcView){deviceFilter=d.dmcView;return updateVpnStatus();}
 if(d.agentReview){setView("security");query=d.agentReview;renderSecurity();return;}
 if(d.agentDismiss){const card=b.closest("[data-rec-card]");if(card)card.hidden=true;return;}
 if(!canAdmin())return;
 if(d.backupCopy)return copyBackupSHA();
 if(d.backupTest)return testEncryptedBackup();
 if(d.export)return exportBackup(d.export);
 if(d.backup)return runAction(d.backup,d.file);
 if(d.action)return runAction(d.action);
 if(d.telegramChange){if(busy)return;telegramChanging=d.telegramChange==="start";return renderTelegram(false);}
 if(d.telegramAction){
  if(d.telegramAction==="off"&&!await decision("Tắt Telegram","Dừng báo cáo và cảnh báo? VPN không đổi."))return;
  return telegramAction(d.telegramAction);
 }
 if(d.agentAction){
  if(!["run_once","test_telegram"].includes(d.agentAction))return;
  return mutate("/api/agent/control",{action:d.agentAction},d.agentAction==="test_telegram"?"Đã yêu cầu gửi kiểm tra; xem Telegram để xác nhận.":"Đã chạy kiểm tra một lần.");
 }
 if(d.config){
  if(d.configKey&&(!liveData()||!DATA.devices.some(c=>c.name===d.config&&c.public_key===d.configKey)))return toast("Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.");
  return showConfig(d.config,"",null,"",d.configKey||null).catch(e=>toast(e.message));
 }
 if(d.configQr){if(canAdmin()&&configIdentity&&$("modal")?.open&&!$("configConfirmedExports")?.hidden&&profileURL(d.configQr,"png",configIdentity.name,configIdentity.id)){$("configQrArea").innerHTML='<img class="qr" src="'+esc(d.configQr)+'" alt="QR profile WireGuard"><p class="meta">QR chứa khóa riêng. Không gửi cho người khác.</p>';b.hidden=true;}return;}
 if(d.showConf){if(configIdentity?.name===d.showConf)return loadConfigText(b);return;}
 if(id==="copyConfig")return copyConfigField("configText");
 if(d.copyField)return copyConfigField(d.copyField);
 if(d.rename){const name=await decision("Đổi tên profile","Tên hiển thị mới. Không đổi khóa, IP hay quyền VPN.",{label:"Tên profile",value:d.current||""},{confirmLabel:"Lưu tên"});if(name)return mutate("/api/peer/rename",{key:d.rename,name},"Đã đổi tên.");return;}
 if(d.trust){if(await decision("Ghi nhận địa chỉ","Địa chỉ này chỉ làm tham chiếu, không xác minh danh tính thiết bị."))return mutate("/api/peer/trust",{key:d.trust},"Đã ghi nhận địa chỉ.");return;}
 if(d.mark){return mutate("/api/device-manager/final/backup",{public_key:d.mark,enabled:d.enabled==="true"},"Đã cập nhật đánh dấu dự phòng.");}
 if(d.mute)return mutate("/api/peer/mute",{key:d.mute,duration:d.duration},"Đã tạm ẩn cảnh báo.");
 if(d.unmute)return mutate("/api/peer/unmute",{key:d.unmute},"Đã mở lại cảnh báo.");
 if(d.delete){
  if(busy||!liveData())return toast("Làm mới danh sách thiết bị trước khi thu hồi.");
  const target=DATA.devices.find(c=>c.kind==="client"&&c.name===d.delete);
  if(!target||!target.public_key)return toast("Chưa xác minh được thiết bị.");
  if(d.deleteKey&&d.deleteKey!==target.public_key)return toast("Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.");
  const name=target.name,expected_public_key=target.public_key,epoch=routeEpoch;
  const peer=DATA.peers.find(p=>p.public_key===target.public_key);
  if(peer?.is_backup===true)return toast("Profile dự phòng đang được bảo vệ. Bỏ đánh dấu dự phòng trước khi thu hồi.");
  const label=peer?.name||target.display_name||name;
  const note=label+" sẽ mất kết nối VPN. Thiết bị khác không đổi. Profile cũ không dùng lại được."+ (target.dashboard_admin?" Nếu đây là thiết bị đang quản trị, phải chuyển sang thiết bị quản trị thay thế đã xác minh; không thể tự thu hồi.":"");
  if(!await decision("Thu hồi "+label,note,null,{confirmLabel:"Thu hồi "+label,danger:true}))return;
  if(epoch!==routeEpoch||!["vpn","devices"].includes(VIEW)||!canAdmin())return;
  try{
   const fresh=await request("/api/state");
   if(epoch!==routeEpoch||!coherent(fresh)||sampleAge(fresh.observed_at)===null||sampleAge(fresh.observed_at)>=30||
     !fresh.devices.some(c=>c.kind==="client"&&c.name===name&&c.public_key===expected_public_key))
    return toast("Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.");
   if(fresh.peers.some(p=>p.public_key===expected_public_key&&p.is_backup===true))return toast("Profile dự phòng đang được bảo vệ. Bỏ đánh dấu dự phòng trước khi thu hồi.");
   return mutate("/api/client/delete",{name,expected_public_key,confirm:true},"Đã thu hồi "+label+".");
  }catch(e){return toast(e.message);}
 }
 for(const [op,label,msg] of [["disable","Tắt kết nối của profile này?","Đã tắt profile."],["enable","Bật lại profile này?","Đã bật profile."],["expose","Báo lộ khóa và tắt profile?","Đã báo lộ khóa và tắt profile."],["rotate","Đổi khóa? Profile cũ sẽ ngừng hoạt động.","Đã đổi khóa."]]){
  if(d[op]){if(await decision("Xác nhận thay đổi profile",label))return mutate("/api/client/"+op,{name:d[op],confirm:true},msg,op==="rotate"?configAfter:null);return;}
 }
 if(d.peerDelete){if(await decision("Xóa peer","Nhập DELETE để xác nhận xóa peer.",{label:"Nhập DELETE"})==="DELETE")return mutate("/api/device-manager/final/delete",{public_key:d.peerDelete,confirm:"DELETE"},"Đã xóa peer.");return;}
 if(d.preview){const epoch=routeEpoch;return apiPost("/api/recovery/preview",{file:d.preview}).then(r=>{if(epoch===routeEpoch)openModal("Xem trước phục hồi","<p data-i18n-verbatim>"+esc(r.config)+"</p>");}).catch(e=>toast(e.message));}
 if(d.restore){const name=await decision("Khôi phục profile","Tạo khóa và IP mới, không kích hoạt lại bản cũ.",{label:"Tên profile mới",value:d.name||"restored-client"});if(name)return mutate("/api/recovery/restore",{file:d.restore,name,confirm:true},"Đã tạo profile phục hồi.",configAfter);}
}
document.addEventListener("click",clicked);
document.addEventListener("submit",async e=>{
 if(e.target.id!=="createForm")return;e.preventDefault();if(!canAdmin()||busy)return;
 const name=$("newName").value.trim();
 if(!/^[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}$/.test(name)){toast("Tên cần 1–48 ký tự chữ, số hoặc dấu _ + . -");return;}
 const mode=$("newMode").value,expiry=$("newExpiry").value;
 if(!await decision("Tạo profile","Tạo "+name+" · "+(mode==="split"?"HOME+":"Full Tunnel")+". Mặc định không có quyền Dashboard?"))return;
 const b=$("createBtn");if(!b)return;b.disabled=true;mutate("/api/client/create",{name,mode,expiry,confirm:true},"Đã tạo profile.",configAfter).finally(()=>{b.disabled=false;});
});
document.addEventListener("input",e=>{
 if(e.target.id!=="searchInput")return;
 query=e.target.value;if(["vpn","devices"].includes(VIEW)){updateVpnStatus();return;}filterVisible();
});
document.addEventListener("toggle",e=>{
 const key=e.target.dataset?.rowKey;
 if(!key||e.target.isConnected===false)return;
 if(e.target.open){
  if(e.target.dataset.vpnRow==="true"||(["vpn","devices"].includes(VIEW)&&combined(DATA).some(o=>vpnRowKey(o)===key))){
   for(const other of document.querySelectorAll("details[data-vpn-row][open]"))if(other!==e.target)other.open=false;
   for(const old of [...openRows])if(old!==key&&combined(DATA).some(o=>vpnRowKey(o)===old))openRows.delete(old);
  }
  openRows.add(key);
 }else openRows.delete(key);
},true);
/* Dock section bodies. Only the route controller changes the active dock destination. */
const flatIcons={
 globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a13 13 0 0 1 0 18M12 3a13 13 0 0 0 0 18"/>',
 shield:'<path d="m12 3 8 3v6c0 4-5 8-8 9-3-1-8-5-8-9V6l8-3z"/><path d="m8.5 12 2.5 2.5 5-5"/>',
 phone:'<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M10 18h4"/>',
 plus:'<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M12 8v8m-4-4h8"/>',
 archive:'<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v11h14V9M10 13h4"/>',
 chart:'<path d="M4 20v-6h3v6m4 0v-9h3v9m4 0V5h3v15M3 20h19"/>',
 pulse:'<path d="M2 12h5l2-5 4 10 2-5h7"/>',
 log:'<path d="M6 3h8l4 4v14H6zM9 10h6m-6 4h6m-6 4h4"/>',
 send:'<path d="M3 10 21 3l-5 18-5-6-4 3v-6l-4-2zm4 2L21 3"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 refresh:'<path d="M20 5v5h-5m5 0A8 8 0 1 0 20 15"/>',
 next:'<path d="m9 6 6 6-6 6"/>',
 down:'<path d="m6 9 6 6 6-6"/>',
 person:'<circle cx="12" cy="7" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
 server:'<rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M7 7h.1M7 16h.1"/>',
 settings:'<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>'
};
function flatIcon(name){
 return '<svg class="flat-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+flatIcons[name]+'</svg>';
}
function flatRow(icon,title,description,route,admin=false){
 const copy=flatIcon(icon)+'<span class="flat-copy"><strong>'+esc(title)+'</strong>'+(description?'<small>'+esc(description)+'</small>':'')+'</span>';
 return route?'<button type="button" class="flat-row flat-link" '+(admin?'data-admin-only ':'')+'data-view="'+esc(route)+'">'+copy+flatIcon("next")+'</button>':'<div class="flat-row">'+copy+'</div>';
}
function flatMetric(id,label,value="—"){
 return '<div class="flat-stat"><span>'+esc(label)+'</span><b id="'+id+'">'+esc(value)+'</b></div>';
}
const vpnPainted=new WeakMap(),vpnRaw=new WeakMap();let vpnOrder=[],vpnLostScroll=null;
function vpnOrdered(items,reset=false){
 const rank=(a,b)=>Number(vpnActive(b))-Number(vpnActive(a))||(b.p?.last_activity_at||0)-(a.p?.last_activity_at||0)||vpnRowKey(a).localeCompare(vpnRowKey(b));
 if(reset||!vpnOrder.length)vpnOrder=[...items].sort(rank).map(vpnRowKey);
 const map=new Map(items.map(o=>[vpnRowKey(o),o]));
 vpnOrder=vpnOrder.filter(k=>map.has(k));
 for(const o of [...items].sort(rank))if(!vpnOrder.includes(vpnRowKey(o)))vpnOrder.push(vpnRowKey(o));
 return vpnOrder.map(k=>map.get(k));
}
function patchVpnRows(root,html){
 // Keep the actual disclosure and its controls attached, even while counters
 // change. Template parsing is local; data fields are escaped in deviceRow.
 const t=document.createElement?.("template");
 if(!t?.content||!root.children){root.innerHTML=html;return;}
 t.innerHTML=html;
 const incoming=[...t.content.children],old=new Map([...root.children].map(n=>[n.dataset?.rowKey,n]));
 if(!incoming.every(n=>n.dataset?.rowKey)){root.innerHTML=html;return;}
 for(const n of [...root.children])if(!incoming.some(a=>a.dataset.rowKey===n.dataset?.rowKey))n.remove();
 function patchPart(node,next,selector){
  const a=node.querySelector(selector),b=next.querySelector(selector);
  if(a&&b&&vpnRaw.get(a)!==b.innerHTML){a.innerHTML=b.innerHTML;vpnRaw.set(a,b.innerHTML);}
 }
 incoming.forEach((next,index)=>{
  const prior=old.get(next.dataset.rowKey);
  if(!prior||prior.parentNode!==root){root.insertBefore(next,root.children[index]||null);for(const n of next.querySelectorAll(".vpn-dot,.vpn-name,.vpn-last,.vpn-kv,.vpn-technical,.vpn-row-actions"))vpnRaw.set(n,n.innerHTML);return;}
  if(root.children[index]!==prior)root.insertBefore(prior,root.children[index]||null);
  const a=prior.querySelector(".vpn-profile-summary"),b=next.querySelector(".vpn-profile-summary");
  if(a&&b){
   for(const cls of [".vpn-dot",".vpn-name",".vpn-last"]){
    const x=a.querySelector(cls),y=b.querySelector(cls);
    if(!x||!y)continue;
    if(x.className!==y.className)x.className=y.className;
    if(x.getAttribute("aria-label")!==y.getAttribute("aria-label")&&y.hasAttribute("aria-label"))x.setAttribute("aria-label",y.getAttribute("aria-label"));
    if(vpnRaw.get(x)!==y.innerHTML){x.innerHTML=y.innerHTML;vpnRaw.set(x,y.innerHTML);}
   }
  }
  const ae=prior.querySelector(".vpn-expanded"),be=next.querySelector(".vpn-expanded");
  if(!ae||!be)return;
  // Preserve nested management/technical disclosure and focus when only data changes.
  const ak=[...ae.querySelectorAll(".vpn-kv")],bk=[...be.querySelectorAll(".vpn-kv")];
  if(ak.length!==bk.length){ae.innerHTML=be.innerHTML;return;}
  ak.forEach((x,i)=>{const raw=bk[i].innerHTML;if(vpnRaw.get(x)!==raw){x.innerHTML=raw;vpnRaw.set(x,raw);}});
  patchPart(ae,be,".vpn-technical");
  const ac=ae.querySelector(".vpn-row-actions"),bc=be.querySelector(".vpn-row-actions");
  if(!!ac!==!!bc){if(ac)ac.remove();if(bc)ae.append(bc);}
  else if(ac&&bc&&vpnRaw.get(ac)!==bc.innerHTML){
   // Refresh permissions/protection only when the actual actions changed.
   const oldManage=ac.querySelector(".vpn-manage"),newManage=bc.querySelector(".vpn-manage");
   if(newManage&&oldManage)newManage.open=oldManage.open;
   ac.innerHTML=bc.innerHTML;vpnRaw.set(ac,bc.innerHTML);
  }
 });
}
function updateVpnStatus(){
 if(!["vpn","devices"].includes(VIEW))return;
 const known=liveData()&&!!canonicalProfiles(DATA),items=known?combined(DATA):[],root=$("vpnProfiles"),line=$("vpnFlatStatus"),a=known?canonicalProfiles(DATA):null;
 if(line)line.textContent=a?a.recent+"/"+a.configured+" hoạt động gần đây"+(a.unknown?" · "+a.unknown+" chưa xác minh":"")+(a.unmanaged?" · "+a.unmanaged+" peer chưa quản lý":""):hasSnapshot?"Mất tín hiệu dữ liệu":"Chưa xác minh thiết bị";
 const bar=$("vpnSearch");if(bar){bar.hidden=!known||items.length<6;if(known&&bar.hidden){query="";deviceFilter="all";const input=$("searchInput");if(input)input.value="";}}
 for(const b of document.querySelectorAll("#vpnSearch [data-dmc-view]"))b.setAttribute("aria-pressed",String(b.dataset.dmcView===deviceFilter));
 if(!root)return;
 const frame=$("shellScroll"),top=frame?.scrollTop;
 if(!known){if(vpnLostScroll===null)vpnLostScroll=top??0;root.innerHTML=empty(hasSnapshot?"Mất tín hiệu dữ liệu. Chưa kết luận VPN hỏng.":"Chưa có dữ liệu mới.");vpnPainted.delete(root);return;}
 const keys=new Set(items.map(vpnRowKey));
 for(const k of [...openRows])if(k.startsWith("client:")||k.startsWith("peer:")){
   if(![...keys].some(x=>k===x||k.startsWith(x+":")))openRows.delete(k);
 }
 const shown=vpnOrdered(items).filter(o=>matches(o)&&(deviceFilter==="all"||deviceFilter==="online"&&vpnActive(o)||deviceFilter==="attention"&&o.attention||deviceFilter==="backup"&&o.backup));
 const html=shown.length?shown.map(deviceRow).join(""):empty(items.length?"Không có thiết bị phù hợp.":"Chưa có profile.");
 if(vpnPainted.get(root)===html)return;
 if(isPressing()||$("modal")?.open)return;
 patchVpnRows(root,html);vpnPainted.set(root,html);
 if(frame&&Number.isFinite(top))frame.scrollTop=vpnLostScroll??top;
 vpnLostScroll=null;
}
function renderVPN(){
 vpnOrder=[];vpnLostScroll=null;
 heading("VPN","");
 const tools=$("viewTools");if(tools)tools.innerHTML=adminButton("+ Thêm thiết bị",'data-view="create"',"gold vpn-add");
 $("mainView").innerHTML=
  '<section class="vpn-section"><div class="vpn-list-head"><h3>Thiết bị VPN</h3><span id="vpnFlatStatus" class="meta" role="status">Chưa xác minh thiết bị</span></div><div id="vpnSearch" class="vpn-search" hidden><label class="sr-only" for="searchInput">Tìm profile</label><input id="searchInput" type="search" placeholder="Tìm profile" value="'+esc(query)+'" autocomplete="off"><div class="vpn-filters">'+[["all","Tất cả"],["online","Gần đây"],["attention","Cần xem"],["backup","Dự phòng"]].map(([k,l])=>button(l,'data-dmc-view="'+k+'" aria-pressed="'+(k===deviceFilter)+'"')).join("")+'</div></div><div id="vpnProfiles" class="vpn-profiles"></div><p class="meta vpn-scope">Hoạt động gần đây (60 giây) không xác minh Internet/DNS.</p></section>'+
  '<div class="flat-list vpn-directory">'+flatRow("archive","Profile đã lưu trữ","","archive")+flatRow("shield","Bảo mật thiết bị","","security")+'</div><details class="vpn-modes"><summary>Chế độ kết nối</summary><p class="meta">HOME+: Internet khác đi trực tiếp. Full Tunnel: IPv4 qua VPS, chặn IPv6.</p></details>';
 updateVpnStatus();
}

function flatPercent(value){
 return Number.isFinite(value)&&value>=0&&value<=100?value.toLocaleString(window.goldenLocale?.()||"vi-VN",{maximumFractionDigits:1})+"%":"—";
}
function writeServerMetrics(root,data){
 const bytes=(m,key)=>{
  if(!m||!Number.isSafeInteger(m[key])||m[key]<0||!Number.isSafeInteger(m.total_bytes)||m[key]>m.total_bytes)return "—";
  return key==="free_bytes"&&m===data?.disk?vpnBytes(m[key]):Math.floor(m[key]/1048576).toLocaleString(window.goldenLocale?.()||"vi-VN")+" MiB";
 };
 root.innerHTML=[
  ["CPU",flatPercent(data?.cpu?.percent),"pulse"],["RAM trống",bytes(data?.ram,"free_bytes"),"server"],
  ["Swap đã dùng",bytes(data?.swap,"used_bytes"),"archive"],["Đĩa trống",bytes(data?.disk,"free_bytes"),"server"]
 ].map(([label,value,ico])=>'<div class="polish-metric">'+flatIcon(ico)+'<span>'+esc(label)+'</span><strong>'+esc(value)+'</strong></div>').join("");
 root.dataset.serverValid=String(!!data);
}
function updateServerSummary(){
 const root=$("serverDnsBody");if(VIEW!=="server"||!root)return;
 const agent=$("serverAgentSummary");if(agent){
  const valid=liveData()&&healthFresh(),i=DATA.intelligence||{};
  agent.textContent=valid?"Mẫu Agent · "+ageText(sampleAge(i.sample_time))+" · "+(STATUS_LABEL[i.status]||"Chưa xác minh"):"Mẫu Agent chưa xác minh";
 }
 const d=liveData()&&healthFresh()?DATA.intelligence?.dns:null,age=sampleAge(d?.time);
 const known=d?.status==="PASS"&&age!==null&&age<180&&Number.isSafeInteger(d.total)&&d.total>=0&&Number.isSafeInteger(d.blocked)&&d.blocked>=0&&d.blocked<=d.total;
 const percent=Number.isFinite(d?.percent)&&d.percent>=0&&d.percent<=100?d.percent:null;
 root.innerHTML=known?'<p>'+esc(d.scope||"Bộ đếm tổng hợp")+' · '+esc(d.total)+' truy vấn · '+esc(d.blocked)+' bị chặn'+(percent===null?"":" · "+esc(percent)+"%")+'</p><p class="meta">Mẫu: '+esc(timestamp(d.time))+' · '+esc(ageText(age))+'. Tỷ lệ DNS bị chặn không phải tỷ lệ quảng cáo bị loại bỏ.</p>':'<p class="meta">Chưa có thống kê DNS tổng hợp đủ mới. Không bật lịch sử DNS để lấy số liệu này.</p>';
}
function renderServer(){
 heading("Máy chủ","");
 $("mainView").innerHTML=
  '<div class="flat-status-row"><p class="flat-verdict" id="systemLiveText" role="status">Chưa có số liệu mới</p></div><div class="flat-metrics polish-metrics" id="systemBody" aria-label="Số liệu tài nguyên"></div>'+
  '<section class="flat-section" aria-labelledby="serverToolsTitle"><h3 id="serverToolsTitle">Công cụ máy chủ</h3><div class="flat-list">'+
  flatRow("chart","Agent","","agent")+
  flatRow("pulse","Chẩn đoán","","e5")+
  flatRow("log","Nhật ký","","audit")+
  
  flatRow("archive","Backup","","recovery")+'</div></section>'+
  '<div class="flat-list flat-extras"><details><summary>'+flatIcon("server")+'<strong>Thống kê DNS tổng hợp</strong>'+flatIcon("down")+'</summary><div id="serverDnsBody"></div></details>'+
  '<details><summary>'+flatIcon("log")+'<strong>Chi tiết tài nguyên</strong>'+flatIcon("down")+'</summary><div id="serverTechnicalBody"></div></details></div>';
 writeServerMetrics($("systemBody"),null);updateServerSummary();refreshSystem();
}
function renderE5(){
 heading("Chẩn đoán","Báo cáo chỉ đọc.");
 $("mainView").innerHTML='<section class="item route-card" aria-labelledby="sectionE5Title"><div class="section-title-row"><h3 id="sectionE5Title">Kiểm tra kỹ thuật E5</h3></div><div id="sectionE5Body" role="status"><p class="meta">Đang đọc báo cáo…</p></div>'+(canAdmin()?'<div class="tools">'+adminButton("Doctor: chẩn đoán sự cố",'data-action="repair-safe"',"green")+'</div>':'')+'</section>';
 refreshE5();
}
async function refreshE5(report=false){
 const root=$("sectionE5Body");
 if(!root)return;
 const alive=()=>VIEW==="e5"&&$("sectionE5Body")===root;
 if(!alive()||root.dataset.loading)return;
 root.dataset.loading="true";
 const wasOpen=!!root.querySelector("details[open]");
 try{
  const d=await request("/api/e5/state"),age=sampleAge(d.sample_time);
  if(!alive())return;
  const verified=d.fresh===true&&age!==null&&age<180;
  const healthy=verified&&d.status==="PASS"&&d.dashboard?.local_ok===true;
  const issue=verified&&["FAIL","CHECK"].includes(d.status);
  const detail=verified&&Array.isArray(d.details)?d.details.filter(row=>row&&typeof row.title==="string"&&typeof row.evidence==="string"):[];
  root.innerHTML='<p><strong>'+(healthy?"Kiểm tra phía máy chủ đạt":issue?"Hệ thống cần kiểm tra":"Chưa xác minh báo cáo")+'</strong></p><p class="meta">Không xác minh đường Internet/DNS thực tế trên iPhone.</p>'+
   (issue?'<p>'+esc(d.title||"")+'</p><p>'+esc(d.action||"Xem bằng chứng trong phần chi tiết.")+'</p>':"")+
   (verified?'<p class="meta">Mẫu: '+esc(ageText(age))+'</p>':"")+
   (detail.length?'<details'+(wasOpen?' open':'')+'><summary>Chi tiết kiểm tra</summary>'+detail.map(row=>'<div class="intel-detail-line"><strong>'+esc(row.title)+' · '+esc(STATUS_LABEL[row.status]||"Chưa xác minh")+'</strong><span>'+esc(row.evidence)+'</span></div>').join("")+'</details>':'<p class="meta">Chưa có bằng chứng kỹ thuật mới.</p>');
 }catch(_){
  if(alive())root.innerHTML='<p class="meta">Chưa có báo cáo hợp lệ. Bấm Làm mới để thử lại.</p>';
  if(report)throw Error("Chưa nhận được báo cáo chẩn đoán mới.");
 }finally{delete root.dataset.loading;}
}
const contrastKey="golden_display_clear_edges";
let clearEdges=false;
try{clearEdges=localStorage.getItem(contrastKey)==="1";}catch(_){}
function applyDisplayPrefs(){document.body.classList.toggle("display-clear-edges",clearEdges);}
function renderSettings(){
 heading("Cài đặt","");
 const theme=document.body.classList.contains("theme-glass")?"glass":document.body.classList.contains("theme-jade")?"jade":"premium";
 const themeName=({premium:"Premium",glass:"Glass",jade:"Jade"})[theme];
 const cityName=cityClock.cities.find(c=>c.id===selectedCity)?.name||"—";
 $("mainView").innerHTML=
  '<section class="flat-list" id="settingsProfileTitle">'+'<button type="button" class="flat-row flat-link" data-view="profile">'+flatIcon("person")+'<span class="flat-copy"><strong id="settingsProfileName" data-i18n-verbatim>'+esc(displayName||"Golden VPN")+'</strong><small>'+esc(canAdmin()?"Quản trị":"Chỉ xem")+'</small></span>'+flatIcon("next")+'</button>' +'</section>'+
  '<section class="flat-list settings-preferences">'+
  '<details class="settings-disclosure" id="settingsThemeTitle"><summary class="flat-row">'+flatIcon("settings")+'<span class="flat-copy"><strong>Giao diện</strong></span><span class="settings-value" id="settingsThemeValue">'+esc(themeName)+'</span></summary><div class="settings-panel"><div class="flat-themes">'+
  [["premium","Premium"],["jade","Jade"],["glass","Glass"]].map(([key,title])=>'<button type="button" data-theme="'+key+'" class="'+(theme===key?"active":"")+'" aria-pressed="'+(theme===key)+'"><i aria-hidden="true"></i>'+title+'</button>').join("")+
  '</div><label class="flat-row flat-setting"><span class="flat-copy"><strong>Làm rõ đường viền</strong></span><input id="settingsClearEdges" class="flat-toggle" type="checkbox"'+(clearEdges?" checked":"")+'></label></div></details>'+
  '<details class="settings-disclosure" id="settingsCityTitle"><summary class="flat-row">'+flatIcon("clock")+'<span class="flat-copy"><strong>Đồng hồ</strong></span><span class="settings-value" id="settingsCityValue">'+esc(cityName)+'</span></summary><div class="settings-panel"><label class="flat-row flat-setting" for="settingsCity"><span class="flat-copy"><strong>Thành phố</strong></span><select id="settingsCity">'+cityClock.cities.map(c=>'<option value="'+esc(c.id)+'"'+(selectedCity===c.id?" selected":"")+'>'+esc(c.name)+'</option>').join("")+'</select></label></div></details>'+
  '<label class="flat-row flat-setting settings-language" for="settingsLanguage">'+flatIcon("globe")+'<span class="flat-copy"><strong>Ngôn ngữ</strong></span><select id="settingsLanguage">'+[["vi","Tiếng Việt"],["de","Deutsch"],["en","English"]].map(([key,title])=>'<option value="'+key+'"'+((window.goldenLanguage?.()||"vi")===key?" selected":"")+'>'+title+'</option>').join("")+'</select></label></section>'+
  '<section class="flat-list"><button type="button" class="flat-row flat-link settings-telegram-link" data-view="telegram">'+flatIcon("send")+'<span class="flat-copy"><strong>Telegram</strong></span><span id="telegramSummary">'+uiBadge("neutral",canAdmin()?telegramStatusText(telegramStatus):"Chỉ xem")+'</span>'+flatIcon("next")+'</button></section>'+
  '<section class="flat-list">'+flatRow("shield","Bảo mật",DATA.access_mode==="PASSWORD_FALLBACK"?"Chế độ mật khẩu dự phòng":"WireGuard Only","security")+'</section>';
 $("settingsClearEdges")?.addEventListener("change",e=>{clearEdges=e.currentTarget.checked;applyDisplayPrefs();try{localStorage.setItem(contrastKey,clearEdges?"1":"0");}catch(_){}});
 if(canAdmin()){paintTelegramSummary();loadTelegramStatus();}
}
function renderProfile(){
 heading("Hồ sơ","");
 $("mainView").innerHTML='<section class="flat-list profile-name-card"><div class="flat-row">'+flatIcon("person")+'<span class="flat-copy"><strong>Tên hiển thị</strong><small id="profileDisplayName"'+(displayName!==null?' data-i18n-verbatim':'')+'>'+esc(displayName??"Chưa xác minh")+'</small></span>'+(canAdmin()?'<button type="button" data-admin-only id="editDisplayName" class="overview-link"'+(displayName===null||nameSaving?' disabled':'')+'>Đổi tên</button>':'')+'</div></section><div id="profileAccount"></div>';
 window.goldenMountProfile?.();loadDisplayName();
}

// Viewport geometry only; never observes traffic, location or private data.
function fitViewport(){
 const root=document.documentElement,v=window.visualViewport;
 if(!root?.style?.setProperty)return;
 const h=v&&Number.isFinite(v.height)?v.height:window.innerHeight;
 const y=v&&Number.isFinite(v.offsetTop)?v.offsetTop:0;
 if(Number.isFinite(h)&&h>0){root.style.setProperty("--vv-height",Math.floor(h)+"px");root.style.setProperty("--vv-top",Math.max(0,Math.floor(y))+"px");}
}
function boot(){
 document.querySelectorAll(".dock [data-view=profile]").forEach(b=>b.remove());
 if($("shellScroll")){
  document.body.classList.add("viewport-shell");
  fitViewport();
  window.addEventListener?.("resize",fitViewport,{passive:true});
  window.visualViewport?.addEventListener?.("resize",fitViewport,{passive:true});
  window.visualViewport?.addEventListener?.("scroll",fitViewport,{passive:true});
  window.addEventListener?.("pageshow",fitViewport);
 }

 let pref="premium";try{pref=localStorage.getItem("golden_final_theme")||pref;}catch(_){}
 setTheme(pref);applyDisplayPrefs();clock();setInterval(()=>{clock();if(VIEW==="recovery")backupCountdown();},1000);loadDisplayName();
 const routeChange=()=>{const v=fromLocation();if(v!==VIEW)setView(v,true,false);else if(exportTarget()&&lastExportNavigation!==window.location.hash&&$("modal")?.open)closeModal(false);openExportNavigation();};
 window.addEventListener?.("popstate",routeChange);
 window.addEventListener?.("hashchange",routeChange);
 const dlg=$("modal");
 if(dlg){dlg.addEventListener("cancel",e=>{e.preventDefault();closeModal();});window.goldenBindDismiss?.(dlg,()=>closeModal());}
 if(fromLocation()==="overview"&&window.requestAnimationFrame)document.body.classList.add("first-paint");
 setView(fromLocation(),false,false);openExportNavigation();
 if(["overview","vpn","devices","archive","security","agent","recovery","audit","telegram","server"].includes(VIEW))refresh().catch(()=>{});
 let lastRefresh=Date.now();
 setInterval(()=>{
  if(document.hidden)return;
  const now=Date.now();
  if(["overview","agent","server"].includes(VIEW)&&now-lastRefresh<10000)return;
  lastRefresh=now;
  if(VIEW==="server"){refreshSystem();if(!isEditing()&&!isPressing()&&!busy)refresh().catch(()=>{});return;}
  if(VIEW==="recovery"){backupCountdown();if(!isEditing()&&!isPressing()&&!busy)renderBackupList();return;}
  if(!["overview","vpn","agent","devices","archive","security","audit","telegram"].includes(VIEW))return;
  if(!isEditing()&&!isPressing()&&!busy)refresh().catch(()=>{});
  else if(!liveData())updateLive();
 },5000);
 document.addEventListener("visibilitychange",()=>{if(document.hidden&&configIdentity&&$("modal")?.open)closeModal(false);if(!document.hidden){updateLive();if(VIEW==="server")refreshSystem();else if(!["create","settings","profile","e5"].includes(VIEW)&&!isEditing())refresh().catch(()=>{});}});
}
window.goldenFinalLoad=load;
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",boot);else boot();
})();
