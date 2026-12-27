"""Termius operator: read-only by default; one explicitly confirmed bounded start."""
import contextlib,fcntl,getpass,json,os,signal,hashlib,sys,time,urllib.request,stat,socket,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import guard,active,system,Stop,CORE,DASH,BROKER,AGENT,AT,HERE,APP,verify_units
from collect import collect
from report import format_cli_report,format_report,unknown
from safeio import get,put,read,directory
from telegram_api import call,valid_config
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
  if s.st_uid!=0 or stat.S_IMODE(s.st_mode)!=0o600 or s.st_nlink!=1:raise Stop('Lock không an toàn.')
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
def agent_sample():
    # main() and fix --apply validate the deployed applications before use.
    sys.path.insert(0,str(APP))
    from agent_services import current_sample
    data=json.loads(read(Path('/var/lib/golden-clean-status/status.json'),False,limit=256*1024))
    if not current_sample(data):raise Stop('Mẫu Agent không thuộc lượt khởi động này.')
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
 if not sys.stdin.isatty() or input('Nhập '+word+' để xác nhận: ').strip()!=word:raise Stop('Chưa xác nhận; không thay đổi.')
def healthz():
 try:
  op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  with op.open('http://10.66.66.1:8888/healthz',timeout=4) as r:
   d=json.loads(r.read(4096));return r.status==200 and d.get('ok') is True and d.get('fresh') is True
 except Exception:return False
def fix(apply=False):
 target=plan()
 if not target:print('Không có thao tác sửa an toàn đã xác minh. Chạy golden doctor để xem nguyên nhân.');return
 print('Đề xuất: chạy một lần '+('Dashboard' if target==DASH else 'Agent kiểm tra sức khỏe')+'. Không động VPN/DNS hoặc khóa.')
 if not apply:print('Chỉ đề xuất. Muốn thực hiện: sudo golden fix --apply');return
 confirm('START')
 with locked():
  guard()
  if plan()!=target:raise Stop('Điều kiện đã đổi; không thực hiện.')
  begin=time.time();system('start',target,timeout=60)
  ok=healthz() if target==DASH else False
  if target==AGENT:
   try:
    d=agent_sample();ok=d['time']>=int(begin) and all(v is True for v in d['checks'].values()) and len(d['checks'])==6
   except Exception:pass
  print('Đã xác minh thao tác riêng.' if ok else 'Đã yêu cầu start; chưa xác minh phục hồi. Không thử lại tự động.')
def ops_unit_check():
 manifest=json.loads(read(HERE/'baseline.json',False))
 verify_units(manifest['ops_units'])
def telegram(action):
 ops_unit_check()
 if action=='status':
  print('Bot riêng: '+('đang chạy' if active((BOT,))[BOT]=='active' else 'chưa chạy'));return
 if action=='setup':
  if active((BOT,))[BOT] not in ('inactive','failed'):raise Stop('Tắt bot riêng trước khi thay thông tin.')
  if not sys.stdin.isatty():raise Stop('Chỉ nhập trực tiếp trong Termius.')
  print('Dùng bot RIÊNG từ BotFather. Không dùng token cũ. Không dán token vào chat với AI.')
  confirm('BOT-RIENG')
  import warnings
  with warnings.catch_warnings():
   warnings.simplefilter('error', getpass.GetPassWarning)
   token=getpass.getpass('Token (ẩn): ').strip()
  c={'token':token, # The remaining inputs are not credentials.
     'chat':int(input('ID tài khoản/chat riêng: ').strip()),'alerts':input('Báo lỗi đã xác minh và phục hồi [y/N]: ').strip().lower()=='y'}
  if not valid_config(c):raise Stop('Thông tin không đúng mẫu.')
  old=Path('/var/lib/golden-clean/telegram.json')
  if old.exists() and get(old).get('token')==c['token']:raise Stop('Token trùng notifier cũ.')
  me=call(c,'getMe');wh=call(c,'getWebhookInfo');ch=call(c,'getChat',{'chat_id':c['chat']})
  if me.get('is_bot') is not True or wh.get('url')!='' or ch.get('type')!='private' or ch.get('id')!=c['chat']:raise Stop('Không xác minh được bot riêng/chat riêng.')
  put(PRIVATE,c);print('Đã lưu root-only. Chạy sudo golden telegram on để bật.');return
 if action=='on':
  if not valid_config(get(PRIVATE)):raise Stop('Thiếu cấu hình bot riêng.')
  confirm('BAT-TELEGRAM')
  system('start',SNAP,timeout=60);system('enable','--now',TIMER,timeout=15);system('enable','--now',BOT,timeout=15)
  print('Đã yêu cầu bật. Nhắn /menu trong chat riêng để xác minh.')
 elif action=='off':
  system('disable','--now',BOT,TIMER,timeout=30);system('stop',SNAP,timeout=30);print('Đã dừng bot và snapshot riêng. Không đổi notifier cũ.')
 else:raise Stop('Dùng telegram setup/on/off/status.')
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
 raise Stop('Lệnh: golden status | agent | doctor | backup | clients | risk | fix [--apply] | telegram setup/on/off/status')
if __name__=='__main__':
 os.umask(0o077)
 try:main(sys.argv[1:])
 except Stop as e:sys.exit('STOP: '+str(e))
 except (ValueError,KeyboardInterrupt,EOFError,BlockingIOError):sys.exit('Golden Ops: thao tác bị dừng; kiểm tra nền và điều kiện an toàn. Không tự sửa.')
 except Exception:sys.exit('Golden Ops: chưa xác nhận kết quả. Không thử lại thao tác thay đổi tự động.')
