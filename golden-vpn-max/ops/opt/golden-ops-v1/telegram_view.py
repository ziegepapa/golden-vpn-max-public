"""Private Telegram-only, finite snapshot contract. Never render raw strings."""
import datetime, hashlib, json, math, time, re
from pathlib import Path
from zoneinfo import ZoneInfo
AGE=180
STATES={'PASS':'Đạt','FAIL':'Chưa đạt','CHECK':'Cần kiểm tra','UNKNOWN':'Chưa xác minh'}
HEAD={'PASS':'🟢 Máy chủ hoạt động tốt','FAIL':'🔴 Máy chủ có lỗi cần kiểm tra','CHECK':'🟡 Máy chủ cần chú ý','UNKNOWN':'⚪ Chưa xác minh đầy đủ'}
# Priority is fixed; labels and actions are never obtained from live arbitrary text.
ITEMS={
 'snapshot':('Dữ liệu Telegram','Chưa có snapshot hợp lệ.','Chờ snapshot mới hoặc kiểm tra lịch snapshot qua Termius.'),
 'wg_unit':('Dịch vụ WireGuard','Kết nối VPN có thể gián đoạn.','Kiểm tra wg0 qua Termius; giữ nguyên khóa.'),
 'wg':('Kiểm tra WireGuard','VPN có thể không kết nối được.','Kiểm tra wg0 và cổng VPN qua Termius.'),
 'fw_unit':('Dịch vụ tường lửa','Giới hạn truy cập có thể chưa hoạt động.','Kiểm tra firewall qua Termius; không tự xóa rule.'),
 'fw':('Quy tắc tường lửa','Giới hạn truy cập có thể chưa đúng.','Kiểm tra firewall qua Termius; không tự sửa rule.'),
 'unbound_unit':('Dịch vụ Unbound','DNS upstream có thể gián đoạn.','Kiểm tra Unbound qua Termius.'),
 'unbound':('DNS upstream','Phân giải DNS có thể lỗi.','Kiểm tra Unbound trước Pi-hole.'),
 'pihole_unit':('Dịch vụ Pi-hole','DNS và chặn quảng cáo có thể gián đoạn.','Kiểm tra Pi-hole sau Unbound.'),
 'pihole':('DNS nội bộ','Thiết bị có thể không phân giải DNS qua VPN.','Kiểm tra DNS nội bộ qua Termius.'),
 'ads':('Chặn quảng cáo','Quảng cáo có thể không được chặn.','Kiểm tra DNS mẫu và gravity; không xóa danh sách.'),
 'apple':('Apple allowlist','Dịch vụ Apple có thể bị ảnh hưởng.','Đối chiếu allowlist Apple; không xóa.'),
 'policy':('Nhóm DNS mặc định','Chính sách DNS có thể chưa đúng.','Đối chiếu nhóm DNS trong Dashboard.'),
 'dash_unit':('Dịch vụ Dashboard','Có thể không mở được Dashboard.','Kiểm tra Dashboard qua Termius.'),
 'broker':('Bộ quản lý VPN','Quản trị VPN có thể gián đoạn.','Chạy golden doctor qua Termius; không tự restart broker.'),
 'dash_local':('Phản hồi Dashboard nội bộ','Dashboard có thể không phản hồi.','Kiểm tra Dashboard qua Termius.'),
 'agent_timer':('Lịch Agent','Không có kiểm tra định kỳ đáng tin cậy.','Kiểm tra lịch Agent qua Termius.'),
 'agent_sample':('Mẫu Agent','Không đủ bằng chứng khẳng định VPN/DNS đang tốt.','Chờ mẫu mới hoặc chạy golden doctor qua Termius.'),
 'clients':('Đối chiếu profile','Chưa xác minh đầy đủ danh sách thiết bị.','Đối chiếu profile trong Dashboard; không ghi đè.'),
 'unmanaged':('Peer chưa quản lý','Có peer cần đối chiếu; chưa kết luận xâm nhập.','Đối chiếu trong Security Center; không tự xóa.'),
 'exposed':('Profile được đánh dấu lộ khóa','Có profile được đánh dấu cần thay khóa.','Đối chiếu profile trong Security Center; không dùng lại khóa đã lộ.'),
 'boundary':('Chế độ Dashboard','Chế độ truy cập cần đối chiếu.','Kiểm tra thiết lập WireGuard Only; không mở cổng công cộng.'),
 'cpu':('Tải CPU','CPU cao và tải trung bình 5 phút cao.','Xem Tài nguyên; không tự khởi động lại.'),
 'gravity':('Cập nhật Gravity','Danh sách DNS có thể đã cũ hoặc nguồn tải thất bại.','Kiểm tra lần cập nhật Gravity; giữ nguyên danh sách.'),
 'ram':('RAM khả dụng','Máy có thể thiếu RAM.','Kiểm tra tài nguyên trước khi chạy backup.'),
 'disk':('Dung lượng đĩa','Máy có thể thiếu dung lượng.','Kiểm tra dung lượng đĩa qua Termius.'),
 'backup_timer':('Lịch backup','Backup định kỳ có thể không chạy.','Kiểm tra lịch backup qua Termius.'),
 'backup_job':('Lần chạy backup','Lần backup gần nhất có thể lỗi.','Kiểm tra Recovery và log backup qua Termius.'),
 'backup_age':('Độ mới backup nội bộ','Bản nội bộ chưa đủ mới.','Kiểm tra lịch backup và Recovery.'),
 'backup_integrity':('Toàn vẹn backup nội bộ','Bản nội bộ mới nhất chưa đạt kiểm tra.','Kiểm tra bản mới nhất trong Recovery.'),
}
ALIAS_PROBES={'wg':'WireGuard','fw':'Tường lửa','unbound':'Unbound','pihole':'Pi-hole DNS','ads':'Chặn quảng cáo','apple':'Apple allowlist'}
UNIT_KEYS={'wg_unit':'wg-quick@wg0.service','fw_unit':'golden-clean-firewall.service','unbound_unit':'unbound.service','pihole_unit':'pihole-FTL.service','dash_unit':'golden-clean-dashboard.service','broker':'golden-max-broker.service','agent_timer':'golden-clean-agent.timer','backup_timer':'golden-clean-backup.timer'}
# Fixed navigation only; no callback, identifier, token or operation in a URL.
DASHBOARD_ORIGIN='http://golden-vpn.home.arpa:8888/'
def reply_markup(mode,d=None,state=None,event=None):
 if mode.startswith('clients'):
  return {'inline_keyboard':[
   [{'text':'➕ Tạo profile','url':DASHBOARD_ORIGIN+'#vpn/create'}],
   [{'text':'📲 Thêm thiết bị','url':DASHBOARD_ORIGIN+'#vpn/create'}],
   [{'text':'🗑 Thu hồi thiết bị','url':DASHBOARD_ORIGIN+'#vpn/devices'}]]}
 if mode=='menu':return MENU
 if mode=='dashboard':
  return {'inline_keyboard':[[{'text':'Mở Dashboard nội bộ','url':DASHBOARD_ORIGIN+'#overview'}]]}
 if d is None:return MENU
 from telegram_monitor import verdict,open_ids,GROUPS
 if verdict(d,'dashboard')!='PASS' or verdict(d,'vpn')!='PASS':return MENU
 primary=None
 if event:
  if event['kind']=='FAIL':primary=event['id']
  elif event['kind']=='GAP':primary='agent_timer'
  elif state:primary=next(iter(open_ids(state)),None)
 elif mode in ('status','menu','doctor') and state:primary=next(iter(open_ids(state)),None) or next((k for k in GROUPS if verdict(d,k)=='FAIL'),None)
 elif mode=='backup':primary='backup_job'
 elif mode=='risk':primary='firewall'
 elif mode=='agent':primary='agent_timer'
 if primary:
  if primary in ('upstream','dns','ads','apple','policy','gravity'):label,path='Xem chẩn đoán DNS','server/e5'
  elif primary.startswith('backup'):label,path='Kiểm tra Backup','server/backup'
  elif primary=='firewall':label,path='Đối chiếu bảo mật','vpn/security'
  elif primary=='agent_timer':label,path='Xem Agent','server/agent'
  elif primary in ('disk','cpu','ram'):label,path='Xem tài nguyên','server'
  else:return MENU
  return {'inline_keyboard':[[{'text':label,'url':DASHBOARD_ORIGIN+'#'+path}]]}
 return MENU

MENU_ITEMS=(('🏠 Tổng quan','status'),('🩺 Chẩn đoán','doctor'),('📱 Thiết bị VPN','clients'),('🛡️ Bảo mật','risk'),('🤖 Agent Intelligence','agent'),('📊 Tài nguyên máy chủ','resources'),('💾 Backup','backup'),('🌐 Dashboard','dashboard'))
KEYS={**{label:mode for label,mode in MENU_ITEMS},**{'/'+mode:mode for _,mode in MENU_ITEMS},'/start':'menu','/menu':'menu','/help':'menu','/watchdog':'agent','/report':'status','📱 Thiết bị':'clients','🛡 Bảo mật':'risk'}
KEYS.update({'/reconnect_on':'reconnect_on','/reconnect_off':'reconnect_off','/reconnect':'reconnect',**{'/clients_'+str(i):'clients_'+str(i) for i in range(2,13)}})
MENU={'keyboard':[[{'text':x[0]} for x in MENU_ITEMS[i:i+2]] for i in range(0,8,2)],'resize_keyboard':True,'is_persistent':True}
# Only a per-boot digest, not a machine identifier or raw boot_id. Do not display it.
def boot_tag():
 return hashlib.sha256(Path('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()
def blank():
 return {'schema':4,'observed':0,'boot':'','agent_sample':0,'extra_sample':0,
         'checks':dict.fromkeys(ITEMS,'UNKNOWN'),'clients':None,'profiles':None,'resources':None,'backup':None,'dashboard_mode':'UNKNOWN'}
def integer(v,lo=0,hi=2**53-1):
 return type(v)==int and lo<=v<=hi
def fresh(v,now):
 return integer(v,1) and 0<=now-v<AGE
def finite(v,lo,hi):
 return type(v) in (float,int) and math.isfinite(v) and lo<=v<=hi
def fields(d,keys):
 return type(d)==dict and set(d)==set(keys)
def clients_valid(c,observed=None):
 if c is None:return True
 if not fields(c,('home','full','unmanaged','unmanaged_recent','exposed','expired','sample_time')):return False
 if not integer(c['sample_time'],1,observed if observed is not None else 2**53-1):return False
 for mode in ('home','full'):
  r=c[mode]
  if not fields(r,('configured','active','recent','latest')) or not all(integer(r[k],0,10000) for k in ('configured','active','recent')) or not r['recent']<=r['active']<=r['configured']:return False
  h=r['latest'];sample=c['sample_time']
  if h is not None:
   if not integer(h,0,sample) or (h>0 and not r['active']) or bool(r['recent'])!=bool(h and sample-h<=300):return False
 total=c['home']['configured']+c['full']['configured']
 return all(integer(c[k],0,10000) for k in ('unmanaged','unmanaged_recent','exposed','expired')) and c['unmanaged_recent']<=c['unmanaged'] and max(c['exposed'],c['expired'])<=total
def profile_label(value):
 # Do not publish arbitrary text, URLs, IPs, key-like labels or long identifiers.
 if type(value)==str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_+-]{0,23}',value) and not re.search(r'(?i)token|secret|password|privatekey|endpoint|[0-9]{6}',value):
  return value
 return 'Profile ẩn'
def profiles_valid(rows,c):
 if rows is None:return True
 if c is None or type(rows)!=list or len(rows)>228:return False
 ids=set();counts={m:{'configured':0,'active':0,'recent':0,'latest':0} for m in ('home','full')}
 for x in rows:
  if not fields(x,('id','label','mode','state','hs')) or type(x['id'])!=str or not re.fullmatch('[a-f0-9]{64}',x['id']) or x['id'] in ids:return False
  if type(x['label'])!=str or (x['label']!='Profile ẩn' and profile_label(x['label'])!=x['label']) or x['mode'] not in counts or x['state'] not in ('ACTIVE','DISABLED','EXPOSED','EXPIRED','REVOKED'):return False
  ids.add(x['id']);h=x['hs'];q=counts[x['mode']]
  if x['state']=='REVOKED':
   if h is not None:return False
   continue
  q['configured']+=1
  if x['state']=='ACTIVE':
   if not integer(h,0,c['sample_time']):return False
   q['active']+=1;q['recent']+=int(bool(h and c['sample_time']-h<=300));q['latest']=max(q['latest'],h)
  elif h is not None:return False
 return all(counts[m]==c[m] for m in counts)
def recent_profiles(d,now):
 return sorted((x for x in (d['profiles'] or []) if x['state']=='ACTIVE' and x['hs'] and 0<=now-x['hs']<=300),key=lambda x:-x['hs'])
def profile_text(x):
 return x['label']+' · '+('HOME+' if x['mode']=='home' else 'Full Tunnel')
def recent_line(d,now):
 rows=recent_profiles(d,now)
 return 'Kết nối gần đây: '+', '.join(profile_text(x) for x in rows[:2])+(' +' + str(len(rows)-2) if len(rows)>2 else '') if rows else ''
def profile_row(x,now):
 h=x['hs'];prefix=profile_text(x)
 if x['state']!='ACTIVE':return '⏸ '+prefix+': '+{'REVOKED':'đã thu hồi','DISABLED':'đã tắt','EXPOSED':'đã tắt (đánh dấu lộ khóa)','EXPIRED':'đã hết hạn'}[x['state']]
 if not h:return '⚪ '+prefix+': chưa ghi nhận bắt tay (từ dữ liệu hiện có)'
 if now-h<=300:return '🟢 '+prefix+': bắt tay '+age(h,now)+' trước'
 return '⚪ '+prefix+': không có bắt tay trong 5 phút qua (lần cuối '+age(h,now)+' trước)'
def resources_valid(r):
 if r is None:return True
 if isinstance(r,dict) and 'steal_pct' in r:
  if r['steal_pct'] is not None and not finite(r['steal_pct'],0,100):return False
  r={k:v for k,v in r.items() if k!='steal_pct'}
 if not fields(r,('cpu_pct','cpu_count','load','ram_total','ram_available','swap_total','swap_used','disk_total','disk_free')):return False
 return ((r['cpu_pct'] is None or finite(r['cpu_pct'],0,100)) and integer(r['cpu_count'],1,65536) and
         type(r['load'])==list and len(r['load'])==3 and all(finite(v,0,1e9) for v in r['load']) and
         all(integer(r[k]) for k in ('ram_total','ram_available','swap_total','swap_used','disk_total','disk_free')) and
         0<r['ram_total'] and r['ram_available']<=r['ram_total'] and r['swap_used']<=r['swap_total'] and 0<r['disk_total'] and r['disk_free']<=r['disk_total'])
def backup_valid(b,now):
 if b is None:return True
 if not fields(b,('archive_time','integrity','manifest','job_time','job','next_time')):return False
 return (integer(b['archive_time'],0,now) and b['integrity'] in STATES and type(b['manifest']) in (bool,type(None)) and
         integer(b['job_time'],0,now) and b['job'] in STATES and integer(b['next_time'],0,now+366*86400) and
         (b['integrity']!='PASS' or b['archive_time']>0 and b['manifest'] is True) and
         (b['job'] not in ('PASS','FAIL') or b['job_time']>0))
def validate(d,now=None,boot=None):
 """Malformed/nonlocal/expired snapshots fail closed; source age rechecked at read time."""
 try:
  now=int(time.time() if now is None else now); boot=boot_tag() if boot is None else boot
  if not fields(d,blank()) or type(d['schema'])!=int or d['schema']!=4 or d['boot']!=boot or not fresh(d['observed'],now):return blank()
  if not all(integer(d[k],0,d['observed']) for k in ('agent_sample','extra_sample')):return blank()
  if type(d['checks'])!=dict or not set(ITEMS)-{'cpu','gravity'}<=set(d['checks'])<=set(ITEMS) or any(type(v)!=str or v not in STATES for v in d['checks'].values()):return blank()
  if not profiles_valid(d['profiles'],d['clients']) or not clients_valid(d['clients'],d['observed']) or not resources_valid(d['resources']) or not backup_valid(d['backup'],now) or d['dashboard_mode'] not in ('WG_ONLY','PASSWORD_FALLBACK','UNKNOWN'):return blank()
  d={**d,'checks':dict(d['checks'])}; c=d['checks'];c['snapshot']='PASS';c.setdefault('gravity','UNKNOWN')
  if not fresh(d['agent_sample'],now):
   d['agent_sample']=0;c['agent_sample']='UNKNOWN'
   for k in ALIAS_PROBES:c[k]='UNKNOWN'
  if not d['agent_sample'] or not fresh(d['extra_sample'],now):
   d['extra_sample']=0;c['policy']='UNKNOWN'
  # Derive fields from validated aggregates; never accept a contradictory green.
  if d['clients'] is not None and not fresh(d['clients']['sample_time'],now):d['clients']=None;d['profiles']=None
  cl=d['clients']; r=d['resources']; b=d['backup']
  c['clients']='PASS' if cl is not None else 'UNKNOWN'
  c['unmanaged']='UNKNOWN' if cl is None else 'CHECK' if cl['unmanaged'] else 'PASS'
  c['exposed']='UNKNOWN' if cl is None else 'CHECK' if cl['exposed'] else 'PASS'
  c['ram']='UNKNOWN' if r is None else 'FAIL' if r['ram_available']<160 or 10*r['ram_available']<r['ram_total'] else 'PASS'
  c['disk']='UNKNOWN' if r is None else 'FAIL' if 10*r['disk_free']<r['disk_total'] else 'CHECK' if r['disk_free']<1024 else 'PASS'
  c['cpu']='UNKNOWN' if r is None or r['cpu_pct'] is None else 'FAIL' if r['cpu_pct']>=90 and r['load'][1]>=r['cpu_count'] else 'PASS'
  c['backup_integrity']=b['integrity'] if b else 'UNKNOWN'
  c['backup_age']='UNKNOWN' if not b or not b['archive_time'] else 'FAIL' if now-b['archive_time']>36*3600 else 'PASS'
  c['backup_job']=b['job'] if b else 'UNKNOWN'
  c['boundary']='UNKNOWN' if d['dashboard_mode']=='UNKNOWN' else 'CHECK' if d['dashboard_mode']=='PASSWORD_FALLBACK' else 'PASS'
  c['agent_sample']='PASS' if d['agent_sample'] else 'UNKNOWN'
  return d
 except (TypeError,ValueError,KeyError,OverflowError,OSError):return blank()
def overall(d):
 c=d['checks']
 for s in ('FAIL','CHECK'):
  for k in ITEMS:
   if c[k]==s:return s,k
 # Missing transport evidence is not a WireGuard fault.
 for k in ('snapshot','agent_sample',*ITEMS):
  if c[k]=='UNKNOWN':return 'UNKNOWN',k
 return 'PASS',None
def stamp(n):
 return datetime.datetime.fromtimestamp(n,ZoneInfo('Europe/Berlin')).strftime('%H:%M:%S · %d/%m/%Y') if n else 'Chưa xác minh'
def line(d,k):
 return ITEMS[k][0]+': '+STATES[d['checks'][k]]
def action(d,k):
 if not k:return 'Chưa cần thao tác trên máy chủ.'
 if d['checks'][k]=='UNKNOWN':
  if k in ('snapshot','agent_sample'):return ITEMS[k][2]
  return 'Chưa đủ dữ liệu. Chờ mẫu mới; nếu vẫn chưa rõ, kiểm tra qua Termius.'
 return ITEMS[k][2]
def age(t,now):
 if not t or t>now:return 'chưa xác minh'
 elapsed=now-t
 return str(elapsed)+' giây' if elapsed<60 else str(elapsed//60)+' phút' if elapsed<3600 else str(elapsed//3600)+' giờ' if elapsed<86400 else str(elapsed//86400)+' ngày'
def render(d,mode,now=None,boot=None,state=None):
 from telegram_monitor import GROUPS,new_state,valid_state,open_ids,verdict,recovery_label,via,monitor_loss,coherent
 now=int(time.time() if now is None else now)
 boot=boot_tag() if boot is None else boot;d=validate(d,now,boot)
 # Without a verified state do not imply two samples have been confirmed.
 s=state if valid_state(state) else new_state()
 d=coherent(d,s,boot);c=d['checks'];cl=d['clients'];r=d['resources'];b=d['backup']
 reds=open_ids(s)
 pending=[k for k in GROUPS if k not in reds and verdict(d,k)=='FAIL']
 checks=[k for k in ('unmanaged','exposed','boundary','ram','disk','backup_age','backup_integrity','backup_job') if c[k]=='CHECK']
 unknown=[k for k in ITEMS if c[k]=='UNKNOWN']
 monitoring=not d['agent_sample'] or s['monitor_open']
 footer='Mẫu Telegram: '+stamp(d['observed'])+' · giờ Đức' if d['observed'] else 'Chưa xác minh: chưa có snapshot hợp lệ.'
 dash_ok=verdict(d,'dashboard')=='PASS' and verdict(d,'vpn')=='PASS'
 if mode=='menu':return render(d,'status',now,boot,s)+'\n\nChọn 1 trong 8 mục. Chỉ đọc; không điều khiển máy chủ qua Telegram.'
 if mode=='status':
  if reds:
   k=reds[0];name=GROUPS[k][0];phase=recovery_label(d,s,k)
   from telegram_monitor import severity,impact_text
   lines=[severity(k)+' Cần xử lý: '+name,phase+'.']
   if phase=='Chưa đạt':
    if k=='upstream' and c['wg_unit']=='PASS':lines+=['WireGuard vẫn chạy theo mẫu hiện tại.']
    lines+=[impact_text(d,k),'Việc cần làm: '+via(d,k)]
   elif phase.startswith('Đang'):
    lines+=['Chờ mẫu mới thứ hai; chưa xác nhận sự cố đã hết. Không tự khởi động lại dịch vụ.']
    if not dash_ok:lines+=['Nếu cần kiểm tra thêm, mở Termius.']
   else:lines+=['Chờ mẫu mới hoặc kiểm tra qua Termius; không kết luận sự cố vẫn đang xảy ra.']
   remaining=[GROUPS[x][0]+' — '+recovery_label(d,s,x) for x in reds[1:]]
   remaining += [GROUPS[x][0]+' — chờ xác nhận lỗi' for x in pending]
   remaining += [ITEMS[x][0]+' — cần đối chiếu' for x in checks if x not in {z for y in reds+pending for z in GROUPS[y][1]}]
   if cl and cl['expired']:remaining+=['Profile hết hạn — cần đối chiếu']
   if remaining:lines+=['Còn '+str(len(remaining))+' việc: '+ '; '.join(remaining)+'.']
   if monitoring:lines+=['Dữ liệu giám sát chưa đủ; không kết luận các phần chưa đo.']
   return '\n'.join(lines+([recent_line(d,now)] if recent_line(d,now) else [])+[footer])
  if pending or checks or unknown or monitoring or (cl and cl['expired']) or (r and r['cpu_pct'] is None):
   lines=['🟡 Cần theo dõi']
   if pending:
    lines += [GROUPS[pending[0]][0]+': chưa đạt; đang chờ mẫu xác nhận.']
    if len(pending)>1:lines+=['Còn cần xem: '+', '.join(GROUPS[k][0] for k in pending[1:])+'.']
   elif monitoring:
    lines += [monitor_loss(d,now,s) if not d['agent_sample'] else 'Agent đã có mẫu mới; đang xác nhận phục hồi.','Chưa đủ dữ liệu để kết luận VPN/DNS có lỗi.','Chưa cần đổi profile hay khởi động lại máy.']
   elif checks:lines += [ITEMS[checks[0]][0]+': cần đối chiếu.','Việc cần làm: '+('Xem mục tương ứng trong Dashboard; nếu không mở được, dùng Termius.' if dash_ok else 'Mở Termius nếu cần kiểm tra sâu.')]
   elif unknown:lines += [ITEMS[unknown[0]][0]+': Chưa xác minh.']
   elif cl and cl['expired']:lines += ['Có profile hết hạn; cần đối chiếu.']
   else:lines+=['CPU: Chưa xác minh.']
   if checks and (pending or monitoring):lines+=['Còn cần đối chiếu: '+', '.join(ITEMS[k][0] for k in checks)+'.']
   if pending and monitoring:lines+=['Dữ liệu Agent chưa đủ tin cậy; không kết luận VPN/DNS từ mẫu cũ.']
   return '\n'.join(lines+([recent_line(d,now)] if recent_line(d,now) else [])+[footer])
  return '\n'.join(['🟢 Không cần làm gì','Kiểm tra phía máy chủ đạt.','VPN và DNS: Đạt · Tài nguyên: Đủ RAM/đĩa · Backup nội bộ: Đạt.']+([recent_line(d,now)] if recent_line(d,now) else [])+[footer,'Không xác nhận đường Internet/DNS trên iPhone.'])
 if mode=='doctor':
  lines=['🩺 Chẩn đoán — '+(GROUPS[(reds or pending)[0]][0]+': '+(recovery_label(d,s,(reds or pending)[0]) or 'chờ xác nhận')+(' qua 2 mẫu' if reds and recovery_label(d,s,reds[0])=='Chưa đạt' else '') if reds or pending else 'Không có lỗi đã xác nhận' if not unknown else 'Chưa xác minh đầy đủ'),'Mẫu đã thu, không chạy kiểm tra trực tiếp từ Telegram.']
  for k in ('vpn','upstream','dns','firewall','ads','apple','policy','dashboard','broker','agent_timer','gravity'):
   v=verdict(d,k);tag=recovery_label(d,s,k) or (STATES[v]+(' (chờ xác nhận)' if v=='FAIL' else ''))
   lines.append(GROUPS[k][0]+': '+tag+'.')
   if v=='FAIL':
    lines.extend('• '+line(d,x) for x in GROUPS[k][1] if c[x]!='PASS')
  if reds or pending:
   lines += ['Nguyên nhân gốc: chưa xác minh.','Việc cần làm: '+via(d,(reds or pending)[0])]
  lines+=['Mẫu Agent: '+stamp(d['agent_sample']),footer]
  return '\n'.join(lines)
 if mode.startswith('clients'):
  lines=['📱 Thiết bị VPN']
  if cl is None:lines+=['Profile và handshake: Chưa xác minh.']
  else:
   if d['profiles'] is not None:
    rows=sorted(d['profiles'],key=lambda x:(x['state']=='REVOKED',x['state']!='ACTIVE',not bool(x['hs'] and 0<=now-x['hs']<=300),x['label'].lower(),x['id']))
    page=int(mode.split('_')[1]) if '_' in mode else 1
    total=max(1,(len(rows)+19)//20);page=min(page,total)
    lines += [f"{cl['home']['configured']+cl['full']['configured']} profile đã cấu hình · {len(recent_profiles(d,now))} kết nối gần đây."]+[profile_row(x,now) for x in rows[(page-1)*20:page*20]]
    if total>1:lines+=['Trang '+str(page)+'/'+str(total)+'. Gõ /clients'+('_'+str(page+1) if page<total else '')+' để xem tiếp.']
   else:
    lines+=['Tên từng profile: Chưa xác minh.']
    for label,key in (('HOME+','home'),('Full Tunnel','full')):
     q=cl[key];h=q['latest']
     desc='Chưa xác minh thời điểm bắt tay cụ thể' if h is None else 'Bắt tay gần nhất cách đây '+age(h,now) if h else 'Chưa ghi nhận handshake từ peer đang có'
     lines += [label+': '+desc+'.',f"{q['configured']} profile đã cấu hình · {q['active']} có peer · {q['recent']} handshake trong 5 phút tại thời điểm lấy mẫu."]
   lines += [f"Peer chưa quản lý: {cl['unmanaged']} · {cl['unmanaged_recent']} handshake trong 5 phút tại thời điểm lấy mẫu.",'Mẫu thiết bị: '+stamp(cl['sample_time'])]
  return '\n'.join(lines+['Profile chưa dùng không phải lỗi. Handshake không chứng minh iPhone vào web được.',
   'Bật VPN admin để quản lý. Thêm thiết bị: Tạo profile riêng cho thiết bị này; chưa hỗ trợ đăng ký bằng khóa công khai. Mới mặc định không có quyền Dashboard. Thu hồi: chọn máy, xác nhận hoặc Hủy.',
   'Báo kết nối lại: /reconnect (cài đặt).',
   'Nếu Dashboard không mở được, dùng Termius.']+([footer] if cl is None else []))
 if mode=='risk':
  lines=['🛡️ Bảo mật — '+('Có peer/profile cần đối chiếu' if cl and (cl['unmanaged'] or cl['exposed'] or cl['expired']) else 'Chưa xác minh' if cl is None or verdict(d,'firewall')!='PASS' or d['dashboard_mode']!='WG_ONLY' else 'Chưa thấy rủi ro trong phần đã đo'),'Tường lửa: '+STATES[verdict(d,'firewall')]+'.']
  if d['dashboard_mode']=='WG_ONLY':lines+=['Chế độ cấu hình Dashboard: WireGuard Only; yêu cầu peer có quyền quản trị.']
  elif d['dashboard_mode']=='PASSWORD_FALLBACK':lines+=['Có fallback mật khẩu; không khẳng định WireGuard Only.']
  else:lines+=['Chế độ Dashboard: Chưa xác minh.']
  if cl is not None:
   lines += [f"Peer chưa quản lý: {cl['unmanaged']}.",f"Profile được đánh dấu lộ khóa: {cl['exposed']} · Hết hạn: {cl['expired']}."]
   if cl['unmanaged'] or cl['exposed'] or cl['expired']:
    lines+=['Việc cần làm: đối chiếu peer/profile '+('trong Dashboard → Bảo mật; nếu không mở được, dùng Termius.' if dash_ok else 'qua Termius.')+' Chưa có bằng chứng xâm nhập chỉ từ số đếm này.']
   
  else:lines+=['Rủi ro peer/profile: Chưa xác minh.']
  if verdict(d,'firewall')=='FAIL':lines+=['Việc cần làm: '+via(d,'firewall')]
  return '\n'.join(lines+['Chặn truy cập công cộng: chưa thử từ bên ngoài.',footer])
 if mode=='agent':
  failures=[k for k in ALIAS_PROBES if c[k]=='FAIL']
  evaluation='Chưa xác minh' if not d['agent_sample'] else 'Chưa đạt: '+', '.join(ITEMS[k][0] for k in failures) if failures else '6/6 kiểm tra lõi đạt' if all(c[k]=='PASS' for k in ALIAS_PROBES) else 'Chưa xác minh đầy đủ'
  return '\n'.join(['🤖 Agent Intelligence — '+evaluation,'Lịch Agent: '+('đang chạy' if c['agent_timer']=='PASS' else STATES[c['agent_timer']])+'.','Mẫu mới nhất: '+(age(d['agent_sample'],now)+' trước' if d['agent_sample'] else 'Chưa xác minh')+'.','Mẫu mở rộng: '+stamp(d['extra_sample']),'Agent mất mẫu không chứng minh VPN hỏng.',footer])
 if mode=='resources':
  if r is None:return '📊 Tài nguyên máy chủ\nChưa xác minh CPU/tải, RAM, swap và đĩa.\n'+footer
  cpu='Chưa xác minh' if r['cpu_pct'] is None else f"{r['cpu_pct']:.1f}% (mẫu ngắn)"
  return '\n'.join(['📊 Tài nguyên máy chủ','RAM/đĩa đủ theo ngưỡng hiện có.' if c['ram']==c['disk']=='PASS' else 'Cần theo dõi: '+', '.join(k for k,low in [('RAM thấp',c['ram']!='PASS'),('đĩa thấp',c['disk']!='PASS')] if low)+'.',f"RAM khả dụng: {r['ram_available']}/{r['ram_total']} MiB.",f"Swap dùng: {r['swap_used']}/{r['swap_total']} MiB.",f"Đĩa trống: {r['disk_free']/1024:.1f}/{r['disk_total']/1024:.1f} GiB.",f"CPU: {cpu} · {r['cpu_count']} luồng logic.",'Load 1/5/15 phút: '+ ' / '.join(f'{v:.2f}' for v in r['load'])+'.','Áp lực kéo dài đã xác nhận: '+', '.join(GROUPS[k][0] for k in reds if k in ('ram','cpu'))+'.' if any(k in reds for k in ('ram','cpu')) else 'Chưa đủ chuỗi mẫu để kết luận quá tải kéo dài.',footer])
 if mode=='backup':
  lines=['💾 Backup — '+('Lần chạy hoặc toàn vẹn cần kiểm tra' if b and (b['job']=='FAIL' or b['integrity']!='PASS' or c['backup_age']!='PASS' or c['backup_timer']!='PASS') else 'Bản nội bộ đạt; phục hồi ngoài VPS chưa xác minh' if b and b['integrity']=='PASS' else 'Chưa xác minh')]
  opens=[k for k in reds if k.startswith('backup')]
  if opens:lines += [GROUPS[k][0]+': '+recovery_label(d,s,k)+'.' for k in opens]
  if b:
   lines += ['Lần chạy gần nhất: '+stamp(b['job_time'])+' · '+STATES[b['job']], 'Bản nội bộ mới nhất: '+stamp(b['archive_time']),line(d,'backup_integrity'),line(d,'backup_age'),'Manifest từng file: '+('Có, đã kiểm tra' if b['manifest'] is True else 'Không có' if b['manifest'] is False else 'Chưa xác minh'),'Lịch tiếp theo: '+(stamp(b['next_time']) if b['next_time']>now else 'Chưa xác minh')]
   if b['job']=='FAIL' or b['integrity']!='PASS' or c['backup_age']!='PASS' or c['backup_timer']!='PASS':lines+=['Việc cần làm: '+via(d,'backup_job' if b['job']=='FAIL' else 'backup_integrity')+' Không kết luận bản cũ hỏng chỉ vì lần chạy mới lỗi.']
  else:lines+=['Lần chạy, toàn vẹn, lịch tiếp theo: Chưa xác minh.']
  return '\n'.join(lines+['Bản mã hóa ngoài VPS: Chưa xác minh.','Phục hồi cô lập: Chưa xác minh cho bản hiện tại.','Không suy ra đã phục hồi từ checksum.',footer])
 if mode=='dashboard':
  lines=['🌐 Dashboard']
  if not dash_ok:
   lines+=['Dashboard chưa đạt hoặc chưa xác minh đường truy cập nội bộ. Mở Termius, chạy sudo golden doctor để kiểm tra. Không mở cổng công cộng.']
  else:lines+=['Bật HOME+ hoặc Full Tunnel có quyền quản trị rồi mở địa chỉ nội bộ:','http://golden-vpn.home.arpa:8888/','Hoặc http://10.66.66.1:8888/','Nếu không mở được, dùng Termius. Không mở cổng công cộng.']
  if d['dashboard_mode']=='PASSWORD_FALLBACK':lines+=['Có fallback mật khẩu; không khẳng định WireGuard Only.']
  if d['dashboard_mode']=='UNKNOWN':lines+=['Chế độ xác thực: Chưa xác minh.']
  return '\n'.join(lines+[footer])
 return 'Lệnh không được hỗ trợ.'
