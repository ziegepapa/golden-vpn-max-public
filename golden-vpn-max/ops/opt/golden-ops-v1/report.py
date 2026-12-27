"""One sanitized status contract for terminal and private Telegram, no credentials or paths."""
import datetime,time
from zoneinfo import ZoneInfo
STATUS={'PASS':'Đạt','FAIL':'Chưa đạt','CHECK':'Cần kiểm tra','UNKNOWN':'Chưa xác minh'}
HEAD={'PASS':'🟢 Hệ thống máy chủ hoạt động tốt','FAIL':'🔴 Hệ thống cần kiểm tra','CHECK':'🟡 Hệ thống cần chú ý','UNKNOWN':'⚪ Chưa xác minh đầy đủ'}
LABELS=('WireGuard','Tường lửa','Unbound','Pi-hole DNS','Apple allowlist','Chặn quảng cáo','Kết nối VPN','DNS và chặn quảng cáo','DNS upstream','Tường lửa VPN','Trang quản trị','Bộ quản lý VPN','Kiểm tra sức khỏe tự động','Lịch backup tự động','RAM khả dụng','Dung lượng đĩa trống','Nhóm DNS mặc định','Cấu hình peer','Peer chưa được quản lý','Backup nội bộ','Chưa có báo cáo sức khỏe mới','Dịch vụ và tài nguyên','Đọc dữ liệu hệ thống')
ACTIONS={'WireGuard':'Kiểm tra kết nối VPN qua Termius; giữ nguyên khóa.','Tường lửa':'Kiểm tra firewall; không tự sửa rule.','Unbound':'Kiểm tra Unbound trước Pi-hole.','Pi-hole DNS':'Kiểm tra DNS nội bộ và upstream.','Apple allowlist':'Kiểm tra allowlist Apple; không xóa.','Chặn quảng cáo':'Kiểm tra DNS mẫu và gravity.','Trang quản trị':'Mở Dashboard; nếu không được, chạy golden doctor trong Termius.','Bộ quản lý VPN':'Chạy golden doctor; không tự khởi động lại broker.','Backup nội bộ':'Kiểm tra bản mới nhất trong Recovery.','Peer chưa được quản lý':'Đối chiếu thiết bị trong Security Center, không tự xóa.','Cấu hình peer':'Chạy golden doctor, không ghi đè cấu hình.','Chưa có báo cáo sức khỏe mới':'Chạy golden doctor trong Termius.','RAM khả dụng':'Kiểm tra tài nguyên trước khi chạy backup.','Dung lượng đĩa trống':'Kiểm tra dung lượng đĩa.','Đọc dữ liệu hệ thống':'Chạy golden doctor trong Termius.'}
SCOPE='Kiểm tra phía máy chủ, handshake trong 5 phút. Kết nối gần đây không chứng minh đường Internet/DNS trên iPhone.'
def unknown(now=None):
 return {'schema':1,'observed':int(time.time() if now is None else now),'sample':0,'status':'UNKNOWN','backup':'UNKNOWN','peers':None,'online':None,'unmanaged':None,'checks':[{'name':'Đọc dữ liệu hệ thống','status':'UNKNOWN'}],'issue':'Đọc dữ liệu hệ thống'}
MANDATORY=set(LABELS[:17])|{'Backup nội bộ'}
def validate(d,now=None):
 try:return _validate(d,now)
 except (TypeError,ValueError,KeyError,OverflowError):return unknown(now)
def _validate(d,now=None):
 now=int(time.time() if now is None else now)
 if type(d)!=dict or set(d)!=set(unknown(now)) or type(d['schema'])!=int or d['schema']!=1:return unknown(now)
 if any(type(d[x])!=int for x in ('observed','sample')) or not 0<=now-d['observed']<180 or not 0<=now-d['sample']<180:return unknown(now)
 if d['status'] not in STATUS or d['backup'] not in STATUS:return unknown(now)
 counts=[d[k] for k in ('peers','online','unmanaged')]
 if not(all(v is None for v in counts) or (all(type(v)==int and 0<=v<=10000 for v in counts) and counts[1]<=counts[0] and counts[2]<=counts[0])):return unknown(now)
 if type(d['checks'])!=list or not 0<len(d['checks'])<=len(LABELS) or any(type(c)!=dict or set(c)!={'name','status'} or c['name'] not in LABELS or c['status'] not in STATUS for c in d['checks']):return unknown(now)
 names=[c['name'] for c in d['checks']]
 if len(names)!=len(set(names)) or d['issue'] not in ('',*LABELS):return unknown(now)
 if d['status']=='PASS' and (d['backup']!='PASS' or counts[0] is None or counts[2]!=0 or not MANDATORY<=set(names) or any(c['status']!='PASS' for c in d['checks'])):return unknown(now)
 if d['status']=='PASS' and d['issue']!='' or d['status']!='PASS' and not d['issue']:return unknown(now)
 return d

def validated_activity(result,now=None):
 now=int(time.time() if now is None else now)
 if type(result) is not dict or set(result)!={'ok','activity'} or result['ok'] is not True:
  return None
 a=result['activity']
 fields={'sample_time','window','configured','recent','unknown','handshake_peers','handshake_5m'}
 if type(a) is not dict or set(a)!=fields or any(type(a[k]) is not int for k in fields):
  return None
 if a['window']!=60 or not 0<=now-a['sample_time']<15:
  return None
 if not (0<=a['recent']<=a['configured']<=10000 and 0<=a['unknown']<=a['configured']-a['recent']
         and 0<=a['handshake_5m']<=a['handshake_peers']<=10000):
  return None
 return a

def format_cli_report(d,activity,mode='status',now=None):
 return _format_report(d,mode,now,live=True,activity=validated_activity(activity,now))

def format_report(d,mode='status',now=None):
 # Kept for older snapshot/report callers; operator CLI must use a live broker sample.
 return _format_report(d,mode,now,live=False,activity=None)

def _format_report(d,mode,now,*,live,activity):
 d=validate(d,now); st=d['status']
 if live:
  count='Chưa xác minh' if activity is None else f"{activity['recent']}/{activity['configured']} hoạt động gần đây"
  if activity and activity['unknown']:
   count+=f" · Chưa xác minh: {activity['unknown']}"
  if st=='PASS' and (activity is None or activity['unknown']):
   st='UNKNOWN'
  scope='Kiểm tra lõi phía máy chủ. Cảnh báo tài nguyên kéo dài/Gravity theo dõi riêng trong Telegram. Hoạt động trong 60 giây theo bộ đếm hoặc handshake, cùng nguồn với Dashboard. Không xác minh Internet/DNS trên iPhone.'
 else:
  count='Chưa xác minh' if d['peers'] is None else f"{d['online']}/{d['peers']} kết nối gần đây"
  scope=SCOPE
 head=HEAD[st]
 stamp=datetime.datetime.fromtimestamp(d['sample'],ZoneInfo('Europe/Berlin')).strftime('%H:%M:%S · %d/%m/%Y') if d['sample'] else 'Chưa có mẫu hợp lệ'
 lines=[head,'','VPN: '+count,'Backup nội bộ: '+STATUS[d['backup']],'Mẫu: '+stamp,'',('Bạn không cần làm gì trên máy chủ.' if st=='PASS' else 'Việc cần làm: '+ACTIONS.get(d['issue'],'Mở Dashboard hoặc chạy golden doctor qua Termius.')),scope]
 if live and mode=='doctor':
  hs='Chưa xác minh' if activity is None else f"{activity['handshake_5m']}/{activity['handshake_peers']} peer"
  lines+=['Chẩn đoán riêng · handshake trong 5 phút: '+hs]
 if mode=='doctor':lines+=['','Chi tiết kiểm tra:']+[f"• {c['name']}: {STATUS[c['status']]}" for c in d['checks']]
 elif mode=='clients':lines+=['','Peer chưa quản lý: '+(str(d['unmanaged']) if d['unmanaged'] is not None else 'Chưa xác minh'),'Không cảnh báo chỉ vì đổi Wi-Fi/5G.']
 elif mode=='backup':lines+=['','Backup nội bộ là root-only; xuất bản mã hóa hoặc tạo bản mới trong Recovery trên Dashboard.']
 return '\n'.join(lines)
