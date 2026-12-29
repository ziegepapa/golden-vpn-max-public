"""One sanitized status contract for terminal and private Telegram, no credentials or paths."""
import datetime,time
from zoneinfo import ZoneInfo
STATUS={'PASS':'Đạt','FAIL':'Chưa đạt','CHECK':'Cần kiểm tra','UNKNOWN':'Chưa xác minh'}
HEAD={'PASS':'🟢 Hệ thống máy chủ hoạt động tốt','FAIL':'🔴 Hệ thống cần kiểm tra','CHECK':'🟡 Hệ thống cần chú ý','UNKNOWN':'⚪ Chưa xác minh đầy đủ'}
LABELS=('WireGuard','Tường lửa','Unbound','Pi-hole DNS','Apple allowlist','Chặn quảng cáo','Kết nối VPN','DNS và chặn quảng cáo','DNS upstream','Tường lửa VPN','Trang quản trị','Bộ quản lý VPN','Kiểm tra sức khỏe tự động','Lịch backup tự động','RAM khả dụng','Dung lượng đĩa trống','Nhóm DNS mặc định','Cấu hình peer','Peer chưa được quản lý','Backup nội bộ','Chưa có báo cáo sức khỏe mới','Dịch vụ và tài nguyên','Đọc dữ liệu hệ thống')
ACTIONS={'WireGuard':'Kiểm tra kết nối VPN qua Termius; giữ nguyên khóa.','Tường lửa':'Kiểm tra firewall; không tự sửa rule.','Unbound':'Kiểm tra Unbound trước Pi-hole.','Pi-hole DNS':'Kiểm tra DNS nội bộ và upstream.','Apple allowlist':'Kiểm tra allowlist Apple; không xóa.','Chặn quảng cáo':'Kiểm tra DNS mẫu và gravity.','Trang quản trị':'Mở Dashboard; nếu không được, chạy golden doctor trong Termius.','Bộ quản lý VPN':'Chạy golden doctor; không tự khởi động lại broker.','Backup nội bộ':'Kiểm tra bản mới nhất trong Recovery.','Peer chưa được quản lý':'Đối chiếu thiết bị trong Security Center, không tự xóa.','Cấu hình peer':'Chạy golden doctor, không ghi đè cấu hình.','Chưa có báo cáo sức khỏe mới':'Chạy golden doctor trong Termius.','RAM khả dụng':'Kiểm tra tài nguyên trước khi chạy backup.','Dung lượng đĩa trống':'Kiểm tra dung lượng đĩa.','Đọc dữ liệu hệ thống':'Chạy golden doctor trong Termius.'}
SCOPE='Kiểm tra phía máy chủ, handshake trong 5 phút. Kết nối gần đây không chứng minh đường Internet/DNS trên iPhone.'
# Finite operator report presentation: internal validation fields remain unchanged.
CLI_TRANSLATIONS={'Đạt': ('Pass', 'Bestanden'), 'Chưa đạt': ('Fail', 'Fehlgeschlagen'), 'Cần kiểm tra': ('Needs review', 'Prüfen'), 'Chưa xác minh': ('Unverified', 'Nicht bestätigt'), '🟢 Hệ thống máy chủ hoạt động tốt': ('🟢 Server is healthy', '🟢 Server ist in Ordnung'), '🔴 Hệ thống cần kiểm tra': ('🔴 Server needs attention', '🔴 Server muss geprüft werden'), '🟡 Hệ thống cần chú ý': ('🟡 Server needs review', '🟡 Server erfordert Aufmerksamkeit'), '⚪ Chưa xác minh đầy đủ': ('⚪ Not fully verified', '⚪ Nicht vollständig bestätigt'), 'Tường lửa': ('Firewall', 'Firewall'), 'Chặn quảng cáo': ('Ad blocking', 'Werbeblockierung'), 'Kết nối VPN': ('VPN connectivity', 'VPN-Verbindung'), 'DNS và chặn quảng cáo': ('DNS and ad blocking', 'DNS und Werbeblockierung'), 'Tường lửa VPN': ('VPN firewall', 'VPN-Firewall'), 'Trang quản trị': ('Dashboard', 'Dashboard'), 'Bộ quản lý VPN': ('VPN manager', 'VPN-Verwaltung'), 'Kiểm tra sức khỏe tự động': ('Automatic health checks', 'Automatische Gesundheitsprüfungen'), 'Lịch backup tự động': ('Scheduled backups', 'Geplante Sicherungen'), 'RAM khả dụng': ('Available RAM', 'Verfügbarer RAM'), 'Dung lượng đĩa trống': ('Free disk space', 'Freier Speicherplatz'), 'Nhóm DNS mặc định': ('Default DNS group', 'Standard-DNS-Gruppe'), 'Cấu hình peer': ('Peer configuration', 'Peer-Konfiguration'), 'Peer chưa được quản lý': ('Unmanaged peer', 'Nicht verwalteter Peer'), 'Backup nội bộ': ('Local backup', 'Lokale Sicherung'), 'Chưa có báo cáo sức khỏe mới': ('No fresh health report', 'Kein aktueller Gesundheitsbericht'), 'Dịch vụ và tài nguyên': ('Services and resources', 'Dienste und Ressourcen'), 'Đọc dữ liệu hệ thống': ('System data read', 'Systemdaten lesen'), 'Kiểm tra kết nối VPN qua Termius; giữ nguyên khóa.': ('Check the VPN connection via SSH; preserve keys.', 'VPN-Verbindung per SSH prüfen; Schlüssel beibehalten.'), 'Kiểm tra firewall; không tự sửa rule.': ('Check the firewall; do not modify rules automatically.', 'Firewall prüfen; Regeln nicht automatisch ändern.'), 'Kiểm tra Unbound trước Pi-hole.': ('Check Unbound before Pi-hole.', 'Unbound vor Pi-hole prüfen.'), 'Kiểm tra DNS nội bộ và upstream.': ('Check local DNS and upstream.', 'Lokales DNS und Upstream prüfen.'), 'Kiểm tra allowlist Apple; không xóa.': ('Check the Apple allowlist; do not delete it.', 'Apple-Allowlist prüfen; nicht löschen.'), 'Kiểm tra DNS mẫu và gravity.': ('Check sample DNS and Gravity.', 'DNS-Stichprobe und Gravity prüfen.'), 'Mở Dashboard; nếu không được, chạy golden doctor trong Termius.': ('Open Dashboard; if unavailable, run golden doctor via SSH.', 'Dashboard öffnen; falls nicht verfügbar, golden doctor per SSH ausführen.'), 'Chạy golden doctor; không tự khởi động lại broker.': ('Run golden doctor; do not restart the broker automatically.', 'golden doctor ausführen; Broker nicht automatisch neu starten.'), 'Kiểm tra bản mới nhất trong Recovery.': ('Check the latest backup in Recovery.', 'Neueste Sicherung in Recovery prüfen.'), 'Đối chiếu thiết bị trong Security Center, không tự xóa.': ('Check devices in Security Center; do not delete automatically.', 'Geräte im Security Center prüfen; nicht automatisch löschen.'), 'Chạy golden doctor, không ghi đè cấu hình.': ('Run golden doctor; do not overwrite configuration.', 'golden doctor ausführen; Konfiguration nicht überschreiben.'), 'Chạy golden doctor trong Termius.': ('Run golden doctor via SSH.', 'golden doctor per SSH ausführen.'), 'Kiểm tra tài nguyên trước khi chạy backup.': ('Check resources before running a backup.', 'Ressourcen vor der Sicherung prüfen.'), 'Kiểm tra dung lượng đĩa.': ('Check disk space.', 'Speicherplatz prüfen.'), 'Kiểm tra phía máy chủ, handshake trong 5 phút. Kết nối gần đây không chứng minh đường Internet/DNS trên iPhone.': ('Server-side checks; handshake within 5 minutes. Recent connectivity does not verify Internet or DNS on the iPhone.', 'Serverseitige Prüfungen; Handshake innerhalb von 5 Minuten. Kürzliche Verbindung bestätigt nicht Internet oder DNS auf dem iPhone.'), ' hoạt động gần đây': (' recently active', ' kürzlich aktiv'), ' · Chưa xác minh: ': (' · Unverified: ', ' · Nicht bestätigt: '), 'Kiểm tra lõi phía máy chủ. Cảnh báo tài nguyên kéo dài/Gravity theo dõi riêng trong Telegram. Hoạt động trong 60 giây theo bộ đếm hoặc handshake, cùng nguồn với Dashboard. Không xác minh Internet/DNS trên iPhone.': ('Server-side core checks. Sustained resource/Gravity alerts are monitored separately in Telegram. Activity within 60 seconds is based on counters or handshakes, using the same source as Dashboard. Does not verify Internet/DNS on the iPhone.', 'Serverseitige Kernprüfungen. Anhaltende Ressourcen-/Gravity-Warnungen werden separat in Telegram überwacht. Aktivität innerhalb von 60 Sekunden basiert auf Zählern oder Handshakes, aus derselben Quelle wie das Dashboard. Internet/DNS auf dem iPhone wird nicht geprüft.'), ' kết nối gần đây': (' recently connected', ' kürzlich verbunden'), 'Chưa có mẫu hợp lệ': ('No valid sample', 'Keine gültige Stichprobe'), 'Backup nội bộ: ': ('Local backup: ', 'Lokale Sicherung: '), 'Mẫu: ': ('Sample: ', 'Stichprobe: '), 'Bạn không cần làm gì trên máy chủ.': ('No server action needed.', 'Keine Aktion am Server nötig.'), 'Việc cần làm: ': ('Recommended action: ', 'Empfohlene Aktion: '), 'Mở Dashboard hoặc chạy golden doctor qua Termius.': ('Open Dashboard or run golden doctor via SSH.', 'Dashboard öffnen oder golden doctor per SSH ausführen.'), 'Chẩn đoán riêng · handshake trong 5 phút: ': ('Separate diagnostic · handshakes within 5 minutes: ', 'Separate Diagnose · Handshakes innerhalb von 5 Minuten: '), 'Chi tiết kiểm tra:': ('Check details:', 'Prüfdetails:'), 'Không cảnh báo chỉ vì đổi Wi-Fi/5G.': ('Switching Wi-Fi/5G alone does not trigger alerts.', 'Ein Wechsel zwischen WLAN und 5G allein löst keine Warnung aus.'), 'Peer chưa quản lý: ': ('Unmanaged peers: ', 'Nicht verwaltete Peers: '), 'Backup nội bộ là root-only; xuất bản mã hóa hoặc tạo bản mới trong Recovery trên Dashboard.': ('Local backup is root-only; export an encrypted copy or create a new backup in Dashboard Recovery.', 'Lokale Sicherung ist nur für root zugänglich; verschlüsselte Kopie exportieren oder neue Sicherung im Dashboard unter Recovery erstellen.')}
def localize_cli(text,language=None):
 import os,re
 language=language or os.environ.get('GOLDEN_LANGUAGE','en')
 if language=='vi':return text
 col=1 if language=='de' else 0
 pattern='|'.join(re.escape(k) for k in sorted(CLI_TRANSLATIONS,key=len,reverse=True))
 return re.sub(pattern,lambda m:CLI_TRANSLATIONS[m[0]][col],text)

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
 return localize_cli(_format_report(d,mode,now,live=True,activity=validated_activity(activity,now)))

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
