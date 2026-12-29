"""Termius operator: read-only by default; one explicitly confirmed bounded start."""
import contextlib,fcntl,getpass,json,os,signal,hashlib,sys,time,urllib.request,stat,socket,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import guard,active,system,Stop,CORE,DASH,BROKER,AGENT,AT,HERE,APP,verify_units
from collect import collect
from report import format_cli_report,format_report,unknown
from safeio import get,put,read,directory,write
from telegram_api import call,valid_config
from telegram_locale import LANGUAGE as TELEGRAM_LANGUAGE, LANGUAGES, selected_language
def L(vi,en,de):
 return {'vi':vi,'de':de}.get(os.environ.get('GOLDEN_LANGUAGE'),en)

PRIVATE=Path('/var/lib/golden-ops-private/bot.json')
BOT='golden-ops-telegram.service';TIMER='golden-ops-snapshot.timer';SNAP='golden-ops-snapshot.service'
LOCK=Path('/var/lib/golden-max/migration.lock')
class Deadline(BaseException):pass
def expired(*_):raise Deadline
@contextlib.contextmanager
def locked():
 read(LOCK)
 with os.fdopen(os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
  s=os.fstat(f.fileno())
  if s.st_uid!=0 or stat.S_IMODE(s.st_mode)!=0o600 or s.st_nlink!=1:raise Stop(L('Lock không an toàn.', 'Unsafe lock.', 'Unsichere Sperrdatei.'))
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
def agent_sample():
    # main() and fix --apply validate the deployed applications before use.
    sys.path.insert(0,str(APP))
    from agent_services import current_sample
    data=json.loads(read(Path('/var/lib/golden-clean-status/status.json'),False,limit=256*1024))
    if not current_sample(data):raise Stop(L('Mẫu Agent không thuộc lượt khởi động này.', 'Agent sample is from a different boot.', 'Agent-Stichprobe stammt von einem anderen Start.'))
    return data
def plan():
 units=active((*CORE,BROKER,DASH,AT,AGENT))
 if not all(units[n]=='active' for n in (*CORE,BROKER,AT)):return None
 if units[DASH] in ('inactive','failed') and system('is-enabled',DASH,ok=False)=='enabled':return DASH
 # Existing health evidence must actually be stale; do not start an in-progress job.
 if units[DASH]=='active' and units[AGENT] in ('inactive','failed'):
  try:
   agent_sample();stale=False
  except Exception:stale=True
  if stale:return AGENT
 return None
def confirm(word):
 if not sys.stdin.isatty() or input(L('Nhập ', 'Type ', 'Eingeben: ')+word+L(' để xác nhận: ', ' to confirm: ', ' zur Bestätigung: ')).strip()!=word:raise Stop(L('Chưa xác nhận; không thay đổi.', 'Not confirmed; no changes made.', 'Nicht bestätigt; keine Änderungen.'))
def healthz():
 try:
  op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  with op.open('http://10.66.66.1:8888/healthz',timeout=4) as r:
   d=json.loads(r.read(4096));return r.status==200 and d.get('ok') is True and d.get('fresh') is True
 except Exception:return False
def fix(apply=False):
 target=plan()
 if not target:print(L('Không có thao tác sửa an toàn đã xác minh. Chạy golden doctor để xem nguyên nhân.', 'No verified safe repair action available. Run golden doctor for details.', 'Keine bestätigte sichere Reparatur verfügbar. golden doctor für Details ausführen.'));return
 print(L('Đề xuất: chạy một lần ', 'Suggested one-time start: ', 'Vorgeschlagener einmaliger Start: ')+('Dashboard' if target==DASH else L('Agent kiểm tra sức khỏe', 'Health agent', 'Gesundheitsagent'))+L('. Không động VPN/DNS hoặc khóa.', '. VPN/DNS and keys will not be changed.', '. VPN/DNS und Schlüssel bleiben unverändert.'))
 if not apply:print(L('Chỉ đề xuất. Muốn thực hiện: sudo golden fix --apply', 'Suggestion only. To proceed: sudo golden fix --apply', 'Nur Vorschlag. Zum Ausführen: sudo golden fix --apply'));return
 confirm('START')
 with locked():
  guard()
  if plan()!=target:raise Stop(L('Điều kiện đã đổi; không thực hiện.', 'Conditions changed; action not performed.', 'Bedingungen geändert; Aktion nicht ausgeführt.'))
  begin=time.time();system('start',target,timeout=60)
  ok=healthz() if target==DASH else False
  if target==AGENT:
   try:
    d=agent_sample();ok=d['time']>=int(begin) and all(v is True for v in d['checks'].values()) and len(d['checks'])==6
   except Exception:pass
  print(L('Đã xác minh thao tác riêng.', 'The isolated action was verified.', 'Die isolierte Aktion wurde bestätigt.') if ok else L('Đã yêu cầu start; chưa xác minh phục hồi. Không thử lại tự động.', 'Start requested; recovery not verified. No automatic retry.', 'Start angefordert; Wiederherstellung nicht bestätigt. Kein automatischer Versuch.'))
def ops_unit_check():
 manifest=json.loads(read(HERE/'baseline.json',False))
 verify_units(manifest['ops_units'])
def telegram_language(language):
 ops_unit_check()
 if language not in LANGUAGES:raise Stop(L('Ngôn ngữ phải là en, vi hoặc de.', 'Language must be en, vi or de.', 'Sprache muss en, vi oder de sein.'))
 # A non-secret, root-owned display preference only. No bot token, chat,
 # authorization, state, callbacks, service unit or alert policy is changed.
 previous=os.umask(0o022)
 try:write(TELEGRAM_LANGUAGE,(language+'\n').encode('ascii'),private=False,mode=0o644)
 finally:os.umask(previous)
 print(L('Ngôn ngữ Telegram: ', 'Telegram language: ', 'Telegram-Sprache: ')+selected_language(TELEGRAM_LANGUAGE))

def telegram(action):
 ops_unit_check()
 if action=='status':
  print(L('Bot riêng: ', 'Private bot: ', 'Privater Bot: ')+(L('đang chạy', 'running', 'läuft') if active((BOT,))[BOT]=='active' else L('chưa chạy', 'not running', 'läuft nicht')));return
 if action=='setup':
  if active((BOT,))[BOT] not in ('inactive','failed'):raise Stop(L('Tắt bot riêng trước khi thay thông tin.', 'Disable the private bot before changing its configuration.', 'Privaten Bot vor Konfigurationsänderung deaktivieren.'))
  if not sys.stdin.isatty():raise Stop(L('Chỉ nhập trực tiếp trong Termius.', 'Enter directly in your SSH terminal only.', 'Nur direkt im SSH-Terminal eingeben.'))
  print(L('Dùng bot RIÊNG từ BotFather. Không dùng token cũ. Không dán token vào chat với AI.', 'Use a PRIVATE bot from BotFather. Do not reuse the old token or paste tokens into AI chat.', 'PRIVATEN Bot von BotFather verwenden. Altes Token nicht wiederverwenden oder in KI-Chat einfügen.'))
  confirm(L('BOT-RIENG','PRIVATE-BOT','PRIVATE-BOT'))
  import warnings
  with warnings.catch_warnings():
   warnings.simplefilter('error', getpass.GetPassWarning)
   token=getpass.getpass(L('Token (ẩn): ', 'Token (hidden): ', 'Token (verborgen): ')).strip()
  c={'token':token, # The remaining inputs are not credentials.
     'chat':int(input(L('ID tài khoản/chat riêng: ', 'Private account/chat ID: ', 'Private Konto-/Chat-ID: ')).strip()),'alerts':input(L('Báo lỗi đã xác minh và phục hồi [y/N]: ', 'Verified failure and recovery alerts [y/N]: ', 'Bestätigte Fehler- und Wiederherstellungsmeldungen [y/N]: ')).strip().lower()=='y'}
  if not valid_config(c):raise Stop(L('Thông tin không đúng mẫu.', 'Invalid configuration format.', 'Ungültiges Konfigurationsformat.'))
  old=Path('/var/lib/golden-clean/telegram.json')
  if old.exists() and get(old).get('token')==c['token']:raise Stop(L('Token trùng notifier cũ.', 'Token matches the old notifier.', 'Token stimmt mit altem Notifier überein.'))
  me=call(c,'getMe');wh=call(c,'getWebhookInfo');ch=call(c,'getChat',{'chat_id':c['chat']})
  if me.get('is_bot') is not True or wh.get('url')!='' or ch.get('type')!='private' or ch.get('id')!=c['chat']:raise Stop(L('Không xác minh được bot riêng/chat riêng.', 'Private bot/chat could not be verified.', 'Privater Bot/Chat konnte nicht bestätigt werden.'))
  put(PRIVATE,c);print(L('Đã lưu root-only. Chạy sudo golden telegram on để bật.', 'Saved root-only. Run sudo golden telegram on to enable.', 'Root-only gespeichert. Mit sudo golden telegram on aktivieren.'));return
 if action=='on':
  if not valid_config(get(PRIVATE)):raise Stop(L('Thiếu cấu hình bot riêng.', 'Private bot configuration missing.', 'Konfiguration des privaten Bots fehlt.'))
  confirm(L('BAT-TELEGRAM','ENABLE-TELEGRAM','ENABLE-TELEGRAM'))
  system('start',SNAP,timeout=60);system('enable','--now',TIMER,timeout=15);system('enable','--now',BOT,timeout=15)
  print(L('Đã yêu cầu bật. Nhắn /menu trong chat riêng để xác minh.', 'Start requested. Send /menu in private chat to verify.', 'Start angefordert. /menu im privaten Chat senden, um zu prüfen.'))
 elif action=='off':
  system('disable','--now',BOT,TIMER,timeout=30);system('stop',SNAP,timeout=30);print(L('Đã dừng bot và snapshot riêng. Không đổi notifier cũ.', 'Private bot and snapshot stopped. Old notifier unchanged.', 'Privater Bot und Snapshot angehalten. Alter Notifier unverändert.'))
 else:raise Stop(L('Dùng telegram setup/on/off/status.', 'Use telegram setup/on/off/status.', 'telegram setup/on/off/status verwenden.'))
def broker_activity():
 # Existing internal socket. Require kernel-verified root server and short, bounded exchange.
 sys.path.insert(0,str(APP))
 from broker import SOCK,exchange,receive
 with socket.socket(socket.AF_UNIX) as s:
  s.settimeout(2.5);s.connect(SOCK)
  _,uid,_=struct.unpack('3i',s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
  if uid!=0:return None
  exchange(s,{'method':'DOCTOR_ACTIVITY'})
  return receive(s,1024)
def main(args):
 guard()
 cmd=args[0] if args else 'status'
 if cmd in ('status','agent','doctor','backup','risk','clients') and len(args)<=1:
  signal.signal(signal.SIGALRM,expired);signal.alarm(48)
  try:
   d=collect(fresh=cmd=='doctor')
   a=None
   try:a=broker_activity()
   except Exception:pass
  except (Exception,Deadline):d=unknown();a=None
  finally:signal.alarm(0)
  print(format_cli_report(d,a,'doctor' if cmd in ('agent','risk') else cmd))
  return
 if cmd in ('fix','repair-safe') and args in ([cmd],[cmd,'--apply']):return fix(len(args)==2)
 if cmd=='telegram' and len(args)==2:
  with locked():guard();return telegram(args[1])
 if cmd=='telegram' and len(args)==3 and args[1]=='language':
  with locked():guard();return telegram_language(args[2])
 raise Stop(L('Lệnh: golden status | agent | doctor | backup | clients | risk | fix [--apply] | telegram setup/on/off/status | telegram language en/vi/de', 'Commands: golden status | agent | doctor | backup | clients | risk | fix [--apply] | telegram setup/on/off/status | telegram language en/vi/de', 'Befehle: golden status | agent | doctor | backup | clients | risk | fix [--apply] | telegram setup/on/off/status | telegram language en/vi/de'))
if __name__=='__main__':
 os.umask(0o077)
 try:main(sys.argv[1:])
 except Stop as e:sys.exit('STOP: '+str(e))
 except (ValueError,KeyboardInterrupt,EOFError,BlockingIOError):sys.exit(L('Golden Ops: thao tác bị dừng; kiểm tra nền và điều kiện an toàn. Không tự sửa.', 'Golden Ops: operation stopped; check baseline and safety conditions. No automatic repair.', 'Golden Ops: Vorgang angehalten; Basis und Sicherheitsbedingungen prüfen. Keine automatische Reparatur.'))
 except Exception:sys.exit(L('Golden Ops: chưa xác nhận kết quả. Không thử lại thao tác thay đổi tự động.', 'Golden Ops: result not verified. No automatic retry of changes.', 'Golden Ops: Ergebnis nicht bestätigt. Keine automatische Wiederholung von Änderungen.'))
