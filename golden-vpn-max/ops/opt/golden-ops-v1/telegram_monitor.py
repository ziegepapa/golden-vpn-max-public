"""Finite incident state machine; no I/O, network, identifiers or privileged actions."""
from telegram_view import ITEMS, ALIAS_PROBES, STATES, integer, fields, fresh, blank
# Group only checks of the same subsystem; never infer causal dependencies.
GROUPS={
 'vpn':('WireGuard',('wg_unit','wg'),'Kiểm tra wg0. Giữ nguyên profile và khóa.','Kết nối VPN có thể gián đoạn.'),
 'upstream':('DNS upstream',('unbound_unit','unbound'),'Kiểm tra Unbound. Không cần tạo lại profile.','Thiết bị có thể không mở được website qua VPN.'),
 'dns':('DNS nội bộ',('pihole_unit','pihole'),'Kiểm tra Pi-hole sau Unbound. Giữ nguyên cấu hình.','DNS qua VPN có thể không phân giải được tên miền.'),
 'firewall':('Tường lửa',('fw_unit','fw'),'Đối chiếu Bảo mật; không tự sửa hoặc xóa rule.','Giới hạn truy cập cần đối chiếu.'),
 'dashboard':('Dashboard',('dash_unit','dash_local'),'Kiểm tra dịch vụ Dashboard.','Trang quản trị có thể không truy cập được.'),
 'broker':('Bộ quản lý VPN',('broker',),'Chạy sudo golden doctor; không tự restart broker.','Quản trị VPN có thể gián đoạn.'),
 'ads':('Chặn quảng cáo',('ads',),'Kiểm tra chính sách DNS; giữ danh sách hiện có.','Chặn quảng cáo có thể bị ảnh hưởng.'),
 'apple':('Apple allowlist',('apple',),'Đối chiếu allowlist Apple; không tự xóa.','Dịch vụ Apple có thể bị ảnh hưởng.'),
 'policy':('Nhóm DNS mặc định',('policy',),'Đối chiếu chính sách DNS.','Chính sách DNS cần kiểm tra.'),
 'agent_timer':('Lịch Agent',('agent_timer',),'Kiểm tra lịch Agent; không khởi động lại VPN chỉ vì Agent lỗi.','Giám sát có thể gián đoạn; không kết luận VPN lỗi.'),
 'backup_job':('Backup định kỳ',('backup_job',),'Xem lần chạy gần nhất và log Backup.','Lần backup gần nhất lỗi hoặc bản nội bộ quá 36 giờ; không kết luận bản cũ hỏng.'),
 'backup_integrity':('Toàn vẹn backup nội bộ',('backup_integrity',),'Kiểm tra bản nội bộ trong Recovery. Không xóa bản cũ.','Bản nội bộ chưa vượt qua kiểm tra toàn vẹn.'),
 'backup_timer':('Lịch backup',('backup_timer',),'Kiểm tra lịch backup.','Backup định kỳ có thể không chạy.'),
}
LEGACY_GROUPS=tuple(GROUPS)
GROUPS.update({
 'disk':('Dung lượng đĩa',('disk',),'Xem dung lượng đĩa trong Máy chủ; không tự xóa backup.','Đĩa trống dưới 10%; ghi dữ liệu/backup có thể bị ảnh hưởng.'),
 'ram':('RAM khả dụng',('ram',),'Xem Máy chủ → Tài nguyên; không tự dừng dịch vụ.','RAM thấp (dưới 160 MiB hoặc 10%) kéo dài; dịch vụ có thể chậm.'),
 'cpu':('CPU',('cpu',),'Xem Máy chủ → Tài nguyên; không tự restart.','CPU từ 90% và tải 5 phút từ số luồng CPU trở lên kéo dài; dịch vụ có thể chậm.'),
 'gravity':('Gravity',('gravity',),'Kiểm tra lịch và kết quả cập nhật Gravity; không xóa hoặc sửa danh sách DNS.','Gravity quá 8 ngày hoặc nguồn đang bật tải thất bại; danh sách có thể cũ.'),
})
SUSTAINED={'ram','cpu'}
def steal_high(d):
 return ((d.get('resources') or {}).get('steal_pct') or 0)>=20
def impact_text(d,ident):
 if ident=='cpu' and steal_high(d):return 'CPU steal từ 20% kéo dài. Máy ảo đang chờ CPU từ máy chủ.'
 if ident=='backup_job':
  checks=d['checks'];parts=[]
  if checks['backup_job']=='FAIL':parts.append('Lần backup gần nhất lỗi.')
  if checks['backup_age']=='FAIL':parts.append('Bản nội bộ gần nhất quá 36 giờ.')
  if parts:return ' '.join(parts)+' Không kết luận bản cũ hỏng.'
 return GROUPS[ident][3]
def severity(ident):
 return '🟠' if ident.startswith('backup') or ident=='disk' else '🟡' if ident in ('cpu','ram','gravity','agent_timer','monitor') else '🔴'
def effective(d,k):
 if k=='cpu' and steal_high(d):return 'FAIL'
 c=d['checks']
 # One incident for failed last backup or overdue last archive. Two passes
 # require both known good; old v2 state uses the same backup_job key.
 if k=='backup_job':
  v=(c[k],c['backup_age'])
  return 'FAIL' if 'FAIL' in v else 'PASS' if v==('PASS','PASS') else 'UNKNOWN'
 return c[k]
PERIOD=300
GAP=600
QUEUE_MAX=2*(len(GROUPS)+1)
def new_state():
 return {'schema':1,'boot':'','incidents':{k:{'open':False,'announced':False,'bad':{},'good':None,'marks':{}} for k in GROUPS},'last_observed':0,'last_agent':0,'gap_start':0,'monitor_open':False,'monitor_announced':False,'monitor_good':0,'pending':[]}
def valid_state(s):
 # Persist only finite keys/timestamps, never raw message strings.
 if not fields(s,new_state()) or type(s['schema'])!=int or s['schema']!=1:return False
 b=s['boot']
 if type(b)!=str or (b and (len(b)!=64 or any(c not in '0123456789abcdef' for c in b))):return False
 if not fields(s['incidents'],GROUPS) or not all(integer(s[k]) for k in ('last_observed','last_agent','gap_start','monitor_good')):return False
 if any(type(s[k])!=bool for k in ('monitor_open','monitor_announced')) or (s['monitor_announced'] and not s['monitor_open']):return False
 for ident,r in s['incidents'].items():
  keys=GROUPS[ident][1]
  if not fields(r,('open','announced','bad','good','marks')) or any(type(r[k])!=bool for k in ('open','announced')) or r['announced'] and not r['open']:return False
  for k in ('bad','marks'):
   x=r[k]
   if type(x)!=dict or not set(x)<=(set(keys)|({'steal'} if ident=='cpu' and k=='bad' else set())) or not all(integer(t,1) for t in x.values()):return False
  if r['good'] is not None and (not fields(r['good'],keys) or not all(integer(t,1) for t in r['good'].values())):return False
  if r['open'] and r['bad'] or not r['open'] and r['good'] is not None:return False
 q=s['pending']
 if type(q)!=list or len(q)>QUEUE_MAX:return False
 seen=set()
 for e in q:
  if not fields(e,('kind','id','time')) or e['kind'] not in ('FAIL','RECOVER','GAP','MONITOR_RECOVER') or not integer(e['time'],1):return False
  if (e['id'] not in GROUPS if e['kind'] in ('FAIL','RECOVER') else e['id']!='monitor'):return False
  if e['id'] in seen:return False
  seen.add(e['id'])
 return True
def source(d,k):
 return d['agent_sample'] if k in ALIAS_PROBES else d['extra_sample'] if k=='policy' else d['observed']
def verdict(d,ident):
 c=d['checks'];keys=GROUPS[ident][1]
 if any(effective(d,k)=='FAIL' for k in keys):return 'FAIL'
 return 'PASS' if all(effective(d,k)=='PASS' for k in keys) else 'UNKNOWN'
def enqueue(s,kind,ident,now,alerts):
 # At most one outstanding transition per object; suppress obsolete events.
 s['pending']=[x for x in s['pending'] if x['id']!=ident]
 if alerts:s['pending'].append({'kind':kind,'id':ident,'time':now})
def coherent(d,s,boot):
 # Reject an out-of-order collection instead of letting it undo fresh evidence.
 if s['boot']!=boot:return d
 if d['observed'] and d['observed']<s['last_observed']:return blank()
 if d['agent_sample'] and d['agent_sample']<s['last_agent']:
  d={**d,'agent_sample':0,'extra_sample':0,'checks':dict(d['checks'])}
  for k in (*ALIAS_PROBES,'agent_sample','policy'):d['checks'][k]='UNKNOWN'
 return d
def update(s,d,now,boot,alerts=True):
 if not valid_state(s):raise ValueError('monitor state')
 if not alerts:s['pending']=[]
 if s['boot']!=boot:
  for r in s['incidents'].values():r['bad']={};r['good']=None;r['marks']={}
  s['monitor_good']=0;s['boot']=boot
  # Keep incidents and undelivered transitions; send only against current
  # validated evidence, never against a queued historical snapshot.
  s['last_observed']=0
  if s['last_agent']>now:s['last_agent']=0
  if s['gap_start']>now:s['gap_start']=now
 d=coherent(d,s,boot)
 if d['observed']:s['last_observed']=max(s['last_observed'],d['observed'])
 for ident,r in s['incidents'].items():
  keys=GROUPS[ident][1];c={k:effective(d,k) for k in keys};old_marks=dict(r['marks'])
  # A genuinely new source sample or independently collected unit/job observation.
  ts={k:source(d,k) for k in keys if c[k] in ('PASS','FAIL') and source(d,k)}
  newer={k:t for k,t in ts.items() if t>r['marks'].get(k,0)}
  r['marks'].update(newer)
  v=verdict(d,ident)
  if r['open']:
   if v!='PASS':
    r['good']=None
    if v=='FAIL' and alerts and not r['announced'] and any(c[k]=='FAIL' for k in newer) and not any(e['id']==ident for e in s['pending']):
     enqueue(s,'FAIL',ident,now,True)
    continue
   if set(newer)!=set(keys):continue
   candidate=r['good']
   if candidate and all(0<newer[k]-candidate[k]<=PERIOD for k in keys):
    was=r['announced'];r['open']=False;r['announced']=False;r['good']=None;r['bad']={}
    enqueue(s,'RECOVER',ident,now,alerts and was)
   else:r['good']=newer
  else:
   confirmed=False
   for k in keys:
    if k=='cpu':
     cause='steal' if steal_high(d) else 'cpu'
     if c[k]!='FAIL':r['bad'].clear();continue
     if k not in newer:continue
     r['bad'].pop('cpu' if cause=='steal' else 'steal',None)
     t=newer[k];prev=r['bad'].get(cause)
     if not prev or not 0<t-old_marks.get(k,0)<=PERIOD:r['bad'][cause]=t
     elif t-prev>=300:confirmed=True
     continue
    if c[k]!='FAIL':
     r['bad'].pop(k,None);continue
    if k not in newer:continue
    t=newer[k];prev=r['bad'].get(k,0)
    if ident in SUSTAINED:
     last=old_marks.get(k,0)
     if not prev or not 0<t-last<=PERIOD:r['bad'][k]=t
     elif t-prev>=300:confirmed=True
    else:
     if prev and 0<t-prev<=PERIOD:confirmed=True
     r['bad'][k]=t
   if confirmed:
    r['open']=True;r['announced']=False;r['bad']={};r['good']=None
    enqueue(s,'FAIL',ident,now,alerts)
 # Missing Agent evidence is its own informational situation.
 at=d['agent_sample']
 if at and at>s['last_agent']:
  s['last_agent']=at;s['gap_start']=0
  if s['monitor_open']:
   prev=s['monitor_good']
   if prev and 0<at-prev<=PERIOD:
    was=s['monitor_announced'];s['monitor_open']=False;s['monitor_announced']=False;s['monitor_good']=0
    enqueue(s,'MONITOR_RECOVER','monitor',now,alerts and was)
   else:s['monitor_good']=at
 elif not at:
  s['monitor_good']=0
  if not s['gap_start']:s['gap_start']=now
  gap=s['last_agent'] or s['gap_start']
  if 0<=now-gap and now-gap>=GAP and not s['monitor_open']:
   s['monitor_open']=True;s['monitor_announced']=False
   enqueue(s,'GAP','monitor',now,alerts)
  elif now-gap>=GAP and s['monitor_open'] and alerts and not s['monitor_announced'] and not any(e['id']=='monitor' for e in s['pending']):enqueue(s,'GAP','monitor',now,True)
 if not valid_state(s):raise ValueError('monitor transition')
 return s
def open_ids(s):
 return [k for k in GROUPS if s['incidents'][k]['open']]
def recovery_label(d,s,ident):
 r=s['incidents'][ident]
 if not r['open']:return None
 v=verdict(d,ident)
 if v=='PASS':
  return 'Đang xác nhận phục hồi (1/2)' if r['good'] and all(0<=source(d,k)-r['good'][k]<=PERIOD for k in GROUPS[ident][1]) else 'Đang chờ xác nhận phục hồi (0/2)'
 if v=='UNKNOWN':return 'Đã báo lỗi trước đó; dữ liệu hiện tại chưa xác minh'
 return 'Chưa đạt'
def via(d,ident):
 action=GROUPS[ident][2]
 # If either local Dashboard evidence is missing or failed, choose direct SSH.
 dash=verdict(d,'dashboard')
 if ident=='dashboard' or ident=='broker' or dash!='PASS' or verdict(d,'vpn')!='PASS':
  return 'Mở Termius. '+action
 path='Máy chủ → Backup' if ident.startswith('backup') else 'Máy chủ → Tài nguyên' if ident in ('cpu','ram','disk') else 'VPN → Bảo mật thiết bị' if ident=='firewall' else 'Máy chủ → Chẩn đoán'
 return 'Mở Dashboard → '+path+'. '+action+' Nếu không mở được Dashboard, dùng Termius.'
def monitor_loss(d,now,s):
 last=s['last_agent']
 if last and last<=now:
  minutes=(now-last)//60
  return f'Đã {minutes} phút chưa có mẫu Agent mới.' if minutes else 'Chưa có mẫu Agent mới.'
 return 'Chưa có mẫu Agent đáng tin cậy; chưa biết thời điểm mẫu cuối.'
def event_current(s,d,e,now):
 if not 0<=now-e['time']:return False
 ident=e['id'];kind=e['kind']
 if kind=='GAP':return s['monitor_open'] and not d['agent_sample']
 if kind=='MONITOR_RECOVER':return not s['monitor_open'] and bool(d['agent_sample'])
 r=s['incidents'][ident]
 return (r['open'] and verdict(d,ident)=='FAIL') if kind=='FAIL' else (not r['open'] and verdict(d,ident)=='PASS')
def reserve(s,e):
 # Commit reservation before API call: ambiguous network delivery never retried.
 s['pending'].remove(e)
 if e['kind']=='FAIL':s['incidents'][e['id']]['announced']=True
 if e['kind']=='GAP':s['monitor_announced']=True
def message(s,d,e,now,compact=False):
 ident=e['id'];kind=e['kind']
 if compact:
  if kind=='GAP':return '🟡 Không nhận được tín hiệu Agent\n'+monitor_loss(d,now,s)+' Chưa kết luận VPN lỗi.\nKiểm tra lịch Agent qua '+('Dashboard; nếu không mở được, dùng Termius.' if verdict(d,'dashboard')=='PASS' and verdict(d,'vpn')=='PASS' else 'Termius.')
  if kind=='MONITOR_RECOVER':return '🟢 Agent đã có dữ liệu trở lại. Hai mẫu mới hợp lệ.'+('\nVẫn cần kiểm tra: '+', '.join(GROUPS[k][0] for k in open_ids(s))+'.' if open_ids(s) else '')
  name,_,action,impact=GROUPS[ident]
  if kind=='FAIL':
   return f'{severity(ident)} {name} cần xử lý\n{impact_text(d,ident)}\n'+('Mở Termius. ' if verdict(d,'dashboard')!='PASS' or verdict(d,'vpn')!='PASS' else '')+action
  names=['Backup' if k.startswith('backup') else GROUPS[k][0] for k in open_ids(s)]
  return '🟢 '+name+' đã phục hồi.\nHai mẫu mới liên tiếp đạt.'+('\n'+', '.join(dict.fromkeys(names))+' vẫn cần kiểm tra.' if names else '')+('\nGiám sát Agent chưa đủ dữ liệu.' if s['monitor_open'] else '')
 if kind=='GAP':
  return '🟡 Cần theo dõi: giám sát\n'+monitor_loss(d,now,s)+' Chưa đủ dữ liệu để kết luận VPN/DNS có lỗi.\nViệc cần làm: '+('Kiểm tra lịch Agent qua Dashboard; nếu không mở được, dùng Termius.' if verdict(d,'dashboard')=='PASS' else 'Mở Termius, kiểm tra lịch Agent. Không khởi động lại VPN.')
 if kind=='MONITOR_RECOVER':
  msg='🟢 Giám sát đã phục hồi\nHai mẫu Agent mới hợp lệ. Không suy diễn tình trạng VPN từ việc Agent hoạt động.'
 else:
  name,_,_,impact=GROUPS[ident]
  if kind=='FAIL':
   reason='Hai mẫu mới cùng xác nhận kiểm tra không đạt.'
   if ident=='upstream' and d['checks']['wg_unit']=='PASS':reason='WireGuard vẫn chạy theo mẫu hiện tại. '+reason
   if ident in SUSTAINED:reason='Nhiều mẫu liên tiếp không đạt trong ít nhất 5 phút.'
   if now-e['time']>=180:reason='Lỗi đã xác nhận trước đó; mẫu mới hiện vẫn chưa đạt.'
   return f'{severity(ident)} Cần xử lý: {name}\n{reason}\nẢnh hưởng: {impact_text(d,ident)}\nViệc cần làm: {via(d,ident)}'
  label='DNS upstream' if ident=='upstream' else name
  msg=f'🟢 {label} đã phục hồi\nHai mẫu mới của {label} đều đạt. Không cần xử lý thêm sự cố này.'
 if now-e['time']>=180:msg+='\nPhục hồi đã xác nhận trước đó; mẫu hiện tại vẫn hợp lệ.'
 others=open_ids(s)
 if others:msg+='\nVẫn cần kiểm tra: '+', '.join(GROUPS[k][0] for k in others)+'.'
 if s['monitor_open']:msg+='\nDữ liệu giám sát chưa đủ; chưa kết luận toàn hệ thống ổn.'
 return msg
