"""Private chat; authenticated, delegated device operations only."""
import json,os,sys,time,stat,secrets,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from telegram_api import call,valid_config
from telegram_locale import localize_text,selected_language,navigation_aliases
from telegram_view import validate,blank,render,KEYS,MENU,boot_tag,reply_markup,profile_text,integer
from telegram_monitor import new_state,valid_state,update,event_current,reserve,message,coherent,LEGACY_GROUPS,GROUPS
from safeio import read
PUBLIC=Path('/var/lib/golden-ops-public/status.json')
def authorized(update,chat,now):
 if type(update)!=dict or set(update)!={'update_id','message'}:return None
 m=update['message']
 if type(m)!=dict or any(k in m for k in ('forward_origin','forward_date','sender_chat','via_bot','is_automatic_forward')):return None
 a=m.get('from',{});b=m.get('chat',{});t=m.get('date')
 if type(a)!=dict or type(b)!=dict or type(a.get('id'))!=int or a.get('id')!=chat or a.get('is_bot') is not False or type(b.get('id'))!=int or b.get('id')!=chat or b.get('type')!='private' or type(t)!=int or not 0<=now-t<=120:return None
 text=m.get('text')
 if type(text)!=str:return None
 extra={'🏠 Tổng quan':'status','🩺 Chẩn đoán':'doctor','📱 Thiết bị':'clients','🛡️ Bảo mật':'risk','🤖 Agent':'agent','📊 Tài nguyên':'resources','🌐 Dash':'dashboard','/cancel':'cancel','Hủy':'cancel','hủy':'cancel','Huỷ':'cancel','huỷ':'cancel','❌ Hủy':'cancel','Cancel':'cancel','Menu':'menu','⬅️ Menu':'menu','Back':'menu','⬅️ Main Menu':'menu','Quay lại':'menu','⬅️ Quay lại':'menu'}
 from telegram_ui import NAV_TEXT
 text=text.strip()
 # Telegram menu buttons may send /menu@BotName; accept that exact form for
 # known commands only (arguments still do not authorise a command).
 m=re.fullmatch(r'(/\w+)@[A-Za-z0-9_]+',text)
 if m:text=m.group(1)
 return navigation_aliases(extra).get(text,NAV_TEXT.get(text,KEYS.get(text)))
def snapshot():
 try:return validate(json.loads(read(PUBLIC,False,limit=65536,owners={0})))
 except Exception:return blank()
def reply(mode,d=None,state=None,now=None,boot=None):
 return render(snapshot() if d is None else d,mode,now,boot,state)
def state_get(p,limit=4096):
 # systemd DynamicUser StateDirectory may be a managed symlink. Retain the
 # original opened-directory owner/0700 validation, and nofollow on state files.
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:
  q=os.fstat(fd)
  if q.st_uid!=os.geteuid() or q.st_mode&0o077:raise ValueError('state dir')
  with os.fdopen(os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
   q=os.fstat(f.fileno())
   if q.st_uid!=os.geteuid() or q.st_mode&0o077 or q.st_nlink!=1 or not stat.S_ISREG(q.st_mode):raise ValueError('state')
   raw=f.read(limit+1)
   if len(raw)>limit:raise ValueError('state size')
   return json.loads(raw)
 finally:os.close(fd)
def state_put(p,d):
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);tmp='.tmp-'+secrets.token_hex(12)
 try:
  q=os.fstat(fd)
  if q.st_uid!=os.geteuid() or q.st_mode&0o077:raise ValueError('state dir')
  with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd),'wb') as f:
   f.write(json.dumps(d).encode());f.flush();os.fsync(f.fileno())
  os.replace(tmp,p.name,src_dir_fd=fd,dst_dir_fd=fd);os.fsync(fd)
 finally:
  try:os.unlink(tmp,dir_fd=fd)
  except FileNotFoundError:pass
  os.close(fd)
# Opt-in independent of incident alerts. Persist only opaque identity + timestamp.
RECONNECT_GAP=900
RECONNECT_COVERAGE=300
def reconnect_state(p):
 try:s=state_get(p,32768)
 except FileNotFoundError:return {'enabled':False,'boot':'','sample':0,'armed_at':0,'seen':{}}
 if type(s)!=dict or set(s)!={'enabled','boot','sample','armed_at','seen'} or type(s['enabled'])!=bool or type(s['boot'])!=str or not re.fullmatch(r'(?:[a-f0-9]{64})?',s['boot']) or not integer(s['sample']) or not integer(s['armed_at']) or type(s['seen'])!=dict or len(s['seen'])>128 or any(type(k)!=str or not re.fullmatch('[a-f0-9]{64}',k) or not integer(h,0,s['sample']) for k,h in s['seen'].items()):
  raise ValueError('reconnect state')
 return s
def reconnect_tick(c,p,d,api=call,clock=time.time,boot=None,toggle=None):
 now=int(clock());b=boot_tag() if boot is None else boot
 s=reconnect_state(p);d=validate(d,now,b);events=[]
 if toggle is not None and toggle!=s['enabled']:
  s={'enabled':toggle,'boot':'','sample':0,'armed_at':now,'seen':{}}
  state_put(p,s)
 if not s['enabled']:return False
 if d['profiles'] is None:
  if s['sample']:state_put(p,{'enabled':True,'boot':'','sample':0,'armed_at':s['armed_at'],'seen':{}})
  return True
 sample=d['clients']['sample_time']
 if s['boot']==b and sample<=s['sample']:return True
 # No inference across reboot, monitoring gaps, first enable, or ambiguous state.
 continuous=s['boot']==b and 0<sample-s['sample']<=RECONNECT_COVERAGE
 seen={}
 for x in d['profiles']:
  if x['state']!='ACTIVE':continue
  ident=x['id'];h=x['hs'];old=s['seen'].get(ident)
  seen[ident]=h
  if continuous and old and h>old and h-old>=RECONNECT_GAP and h>max(s['sample'],s['armed_at']) and 0<=now-h<=300:
   events.append('📱 '+profile_text(x)+' vừa kết nối lại. Handshake mới; chưa xác nhận Internet trên thiết bị.')
 # Reserve all attempts before sending. A crash or ambiguous API result never replays.
 state_put(p,{'enabled':True,'boot':b,'sample':sample,'armed_at':s['armed_at'],'seen':seen})
 for msg in events:
  try:api(c,'sendMessage',{'chat_id':c['chat'],'text':msg,'reply_markup':__import__('telegram_ui').MAIN_KEYBOARD,'disable_web_page_preview':True})
  except Exception:pass
 return True
def reconnect_text(enabled):
 return ('📱 Báo kết nối lại: '+('BẬT' if enabled else 'TẮT')+
         '\nBáo một lần khi có handshake mới sau ít nhất 15 phút không bắt tay, nếu có mẫu liên tục. Không báo offline, không báo khi vừa bật.'+
         '\n/reconnect_on — bật · /reconnect_off — tắt.')
def report_store(state,chat):
 from telegram_reports import Store
 return Store(state.with_name('smart-ux-reports-v1.json'),chat,state_get,state_put)
def native_observation(c,mp,d,api,now,b):
 # A broken local state must not trap /menu or accidentally show green.
 try:return d,notify(c,mp,d,api,lambda:now,b,native=True)
 except DeliveryError:
  try:return d,load_monitor(mp)
  except Exception:return blank(),new_state()
 except Exception:return blank(),new_state()
def poll(c,state,api=call,clock=time.time,boot=None,source=snapshot,ui=None):
 try:o=state_get(state)['offset']
 except FileNotFoundError:o=0
 if type(o)!=int or not 0<=o<2**53:raise ValueError('state')
 batch=api(c,'getUpdates',{'offset':o,'timeout':20,'allowed_updates':['message','callback_query'] if ui else ['message'],'limit':25})
 if type(batch)!=list or len(batch)>25:raise ValueError('updates')
 for u in batch:
  uid=u.get('update_id') if type(u)==dict else None
  if type(uid)!=int or not 0<=uid<2**53-1:raise ValueError('update id')
  if uid<o:continue
  mode=authorized(u,c['chat'],int(clock()))
  if ui and mode not in ('reconnect','reconnect_on','reconnect_off'):
   if ui.reports is None:ui.reports=report_store(state,c['chat'])
   now=int(clock());b=boot_tag() if boot is None else boot
   d=validate(source(),now,b)
   mp=state.with_name('smart-monitor-v2.json')
   d,mon=native_observation(c,mp,d,api,now,b)
   try:ui.handle(u,c,api,now,b,d,mon,mode)
   except Exception:pass # Never re-run a confirmation after an ambiguous delivery.
  elif mode:
   # Only acknowledge after Telegram confirms successful send. Retry read-only response on failure.
   # Process the same observation before answering so /status and alert state agree.
   now=int(clock());b=boot_tag() if boot is None else boot
   d=validate(source(),now,b)
   if ui:d,mon=native_observation(c,state.with_name('smart-monitor-v2.json'),d,api,now,b)
   else:
    try:mon=notify(c,state.with_name('smart-monitor-v2.json'),d,api,lambda:now,b)
    except DeliveryError:mon=load_monitor(state.with_name('smart-monitor-v2.json'))
   rp=state.with_name('reconnect-v1.json')
   if mode in ('reconnect','reconnect_on','reconnect_off'):
    try:
     enabled=reconnect_tick(c,rp,d,api,lambda:now,b,toggle=True if mode=='reconnect_on' else False if mode=='reconnect_off' else None)
     txt=reconnect_text(enabled)
    except Exception:txt='Báo kết nối lại: Chưa xác minh cài đặt. Không gửi thông báo khi state không hợp lệ.'
   else:
    txt=reply(mode,d,mon,now,b)
    if mode.startswith('clients'):
     try:txt=txt.replace('Báo kết nối lại: /reconnect (cài đặt).','Báo kết nối lại: '+('BẬT' if reconnect_state(rp)['enabled'] else 'TẮT')+' · /reconnect để đổi.')
     except Exception:txt=txt.replace('Báo kết nối lại: /reconnect (cài đặt).','Báo kết nối lại: Chưa xác minh.')
   if ui:
    from telegram_ui import inline
    ui.reset_flow();ui.push(api,c,txt,inline([('‹ Thiết bị','v:clients')]))
   else:api(c,'sendMessage',{'chat_id':c['chat'],'text':txt,'reply_markup':reply_markup(mode,d,mon),'disable_web_page_preview':True})
  o=uid+1;state_put(state,{'offset':o})
class DeliveryError(Exception):pass
def extra_path(p):
 return p.with_name(p.name+'.aio-extra')
def load_monitor(p):
 try:old=state_get(p,32768)
 except FileNotFoundError:
  # Extra written before base on a first tick. Preserve it if it exists.
  old=legacy_projection(new_state())
 if type(old)!=dict or type(old.get('incidents'))!=dict or set(old['incidents'])!=set(LEGACY_GROUPS):raise ValueError('monitor state')
 s={**old,'incidents':{**new_state()['incidents'],**old['incidents']}}
 extra_keys=set(GROUPS)-set(LEGACY_GROUPS)
 try:x=state_get(extra_path(p),32768)
 except FileNotFoundError:x=None
 if x is not None:
  if type(x)!=dict or set(x)!= {'boot','incidents','pending'} or type(x['incidents'])!=dict or set(x['incidents'])!=extra_keys or type(x['pending'])!=list:raise ValueError('extra monitor state')
  if any(type(e)!=dict or e.get('id') not in extra_keys for e in x['pending']):raise ValueError('extra pending')
  s['incidents'].update(x['incidents']);s['pending']=old['pending']+x['pending']
  if x['boot']!=s['boot']:
   for k in extra_keys:s['incidents'][k].update(bad={},good=None,marks={})
 if not valid_state(s):raise ValueError('monitor state')
 return s
def legacy_projection(s):
 return {**s,'incidents':{k:s['incidents'][k] for k in LEGACY_GROUPS},'pending':[e for e in s['pending'] if e['id'] in LEGACY_GROUPS or e['id']=='monitor']}
def save_monitor(p,s):
 extra_keys=set(GROUPS)-set(LEGACY_GROUPS)
 # Commit reservation for new groups before any delivery. Old file remains
 # schema-compatible with rollback and its own at-most-once reservations.
 state_put(extra_path(p),{'boot':s['boot'],'incidents':{k:s['incidents'][k] for k in extra_keys},'pending':[e for e in s['pending'] if e['id'] in extra_keys]})
 state_put(p,legacy_projection(s))
def notify(c,p,d,api=call,clock=time.time,boot=None,native=False):
 """Persist state before any send. Pending independent events survive process
 death until individually reserved; a reserved attempt is never replayed."""
 now=int(clock());b=boot_tag() if boot is None else boot;d=validate(d,now,b)
 s=load_monitor(p);before=json.dumps(s,sort_keys=True);d=coherent(d,s,b)
 update(s,d,now,b,c['alerts'])
 if json.dumps(s,sort_keys=True)!=before:save_monitor(p,s)
 error=False
 for e in list(s['pending']):
  # Wait for current corroborating evidence; a newer transition cancels old events.
  if not event_current(s,d,e,now):continue
  msg=message(s,d,e,now,compact=True) if native else message(s,d,e,now)
  buttons=reply_markup('alert',d,s,e)
  if native:
   from telegram_ui import inline,ACTIONS
   focus=next(iter(__import__('telegram_monitor').open_ids(s)),e['id']) if e['kind']=='RECOVER' else e['id']
   mode=ACTIONS.get(focus,'doctor')
   label={'backup':'Xem Backup','risk':'Xem bảo mật','agent':'Xem Agent','doctor':'Xem chẩn đoán','dashboard':'Xem Dash','resources':'Xem tài nguyên'}[mode]
   buttons=inline([(label,'a:'+mode)])
  reserve(s,e);save_monitor(p,s)
  try:api(c,'sendMessage',{'chat_id':c['chat'],'text':msg,'reply_markup':buttons,'disable_web_page_preview':True})
  except Exception:error=True
 if error:raise DeliveryError('Telegram delivery not confirmed')
 return s
def main():
 os.umask(0o077)
 c=json.loads((Path(os.environ['CREDENTIALS_DIRECTORY'])/'bot.json').read_text())
 if not valid_config(c):raise ValueError('config')
 from telegram_ui import UI
 p=Path(os.environ['STATE_DIRECTORY'])/'offset.json';delay=2
 store=report_store(p,c['chat']);ui=UI(c['chat'],reports=store,session_started=False)  # stale inline buttons from before this process cannot resurrect a flow
 while True:
  try:
   now=int(time.time());b=boot_tag();d,mon=native_observation(c,p.with_name("smart-monitor-v2.json"),snapshot(),call,now,b)
   try:store.tick(c,d,mon,now,b,call)
   except Exception:pass # fail closed for corrupt settings/history, keep menu operational
   poll(c,p,ui=ui)
   try:reconnect_tick(c,p.with_name('reconnect-v1.json'),snapshot())
   except Exception:pass # isolated from incident monitoring
   delay=2
  except Exception:
   print(localize_text('Golden Ops Telegram: kết nối chưa xác nhận; thử lại có giới hạn.',selected_language()),flush=True)
   time.sleep(delay);delay=min(60,delay*2)
if __name__=='__main__':
 try:main()
 except Exception:sys.exit(localize_text('Golden Ops Telegram: không khởi động được.',selected_language()))
