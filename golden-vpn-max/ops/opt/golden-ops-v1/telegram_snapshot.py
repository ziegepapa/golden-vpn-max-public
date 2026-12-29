"""Root collector for Telegram only. Existing unit, no extra privileges, no writes except sanitized snapshot."""
import hashlib,datetime,http.client,json,os,shutil,subprocess,sys,time,tarfile,sqlite3,stat
from pathlib import Path
from guard import APP,ROOT,guard,active
from safeio import get,read,directory,write
from telegram_view import blank,validate,boot_tag,ALIAS_PROBES,UNIT_KEYS,integer,fresh,resources_valid,clients_valid,profile_label,profiles_valid
PUBLIC=Path('/var/lib/golden-ops-public/status.json')
BACKUP=Path('/var/lib/golden-clean/backups')
def attempt(fn,*args):
 try:return fn(*args)
 except Exception:return None
def unit_status(v):
 return 'PASS' if v=='active' else 'FAIL' if v in ('inactive','failed') else 'UNKNOWN'
def probe_status(v):
 return 'PASS' if v is True else 'FAIL' if v is False else 'UNKNOWN'
def local_dashboard():
 # Only check local HTTP response contract; 503 with valid health JSON proves
 # the web/broker path responds, not that health itself is green.
 conn=http.client.HTTPConnection('10.66.66.1',8888,timeout=3)
 try:
  conn.request('GET','/healthz',headers={'Host':'10.66.66.1:8888','Connection':'close'})
  with conn.getresponse() as r:
   raw=r.read(4097)
   if len(raw)>4096:return 'UNKNOWN'
   d=json.loads(raw)
   if type(d)!=dict or set(d)!= {'ok','fresh'} or any(type(v)!=bool for v in d.values()):return 'UNKNOWN'
   return 'PASS' if (r.status==200 and d['ok'] and d['fresh']) or (r.status==503 and not d['ok']) else 'UNKNOWN'
 except ConnectionRefusedError:return 'FAIL'
 except Exception:return 'UNKNOWN'
 finally:conn.close()
def client_counts(model,parse,ipset,clock=time.time):
 # Model.check uses fixed read-only wg showconf. Only bounded names, mode, state, timestamps and opaque digests leave root.
 raw=model.readconf(); live=model.check(raw); before=get(model.db)
 stats=model.wg.stats(); now=int(clock())
 if set(live)!=set(stats) or model.readconf()!=raw or get(model.db)!=before or model.journal.exists() or model.journal.is_symlink():return None
 if type(before.get('clients'))!=dict or len(before['clients'])>10000 or len(live)>10000:return None
 c={'home':{'configured':0,'active':0,'recent':0,'latest':0},'full':{'configured':0,'active':0,'recent':0,'latest':0},'unmanaged':0,'unmanaged_recent':0,'exposed':0,'expired':0,'sample_time':now}
 def handshake(pub):
  h=stats[pub]['hs']
  if not integer(h,0,now):raise ValueError('bad handshake')
  return h
 def recent(h):return bool(h and now-h<=300)
 managed=set();rows=[]
 def identity(pub):return hashlib.sha256(('golden-telegram-profile-v1:'+pub).encode()).hexdigest()
 for name,x in before['clients'].items():
  i,p=parse(x['profile']); ips=ipset(i['Address'])
  if len(p)!=1:raise ValueError('profile')
  mode={'10.66.66.0/24':'home','0.0.0.0/0, ::/0':'full'}[p[0]['AllowedIPs']]
  if len(ips)!=(1 if mode=='home' else 2):raise ValueError('profile mode')
  pub=x['pub']; enabled=x['active']; exposed=x['exposed']; expires=x['expires']
  if pub in managed or type(enabled)!=bool or type(exposed)!=bool or not integer(expires):raise ValueError('profile identity')
  managed.add(pub); q=c[mode]; q['configured']+=1
  c['exposed']+=int(exposed); c['expired']+=int(bool(expires and expires<=now))
  if enabled!=(pub in live):raise ValueError('file/live mismatch')
  h=None
  if pub in live:
   if live[pub]['ips']!=ips:raise ValueError('profile mismatch')
   h=handshake(pub);q['active']+=1;q['recent']+=int(recent(h));q['latest']=max(q['latest'],h)
  rows.append({'id':identity(pub),'label':profile_label(before.get('meta',{}).get(pub,{}).get('name',name)),'mode':mode,'state':'ACTIVE' if enabled else 'EXPOSED' if exposed else 'EXPIRED' if expires and expires<=now else 'DISABLED','hs':h})
 for x in before.get('deleted',{}).values():
  # Old archives can also represent rotation; only explicit new revoke evidence.
  if 'revoked_name' not in x:continue
  _,p=parse(x['profile']);mode={'10.66.66.0/24':'home','0.0.0.0/0, ::/0':'full'}[p[0]['AllowedIPs']]
  rows.append({'id':identity(x['pub']),'label':profile_label(x['revoked_name']),'mode':mode,'state':'REVOKED','hs':None})
 for pub in set(live)-managed:
  c['unmanaged']+=1;c['unmanaged_recent']+=int(recent(handshake(pub)))
 if model.readconf()!=raw or get(model.db)!=before or model.journal.exists() or model.journal.is_symlink():return None
 return {**c,'profiles':rows} if clients_valid(c) and profiles_valid(rows,c) else None
def cpu_ticks():
 p=Path('/proc/stat').read_text().splitlines()[0].split()
 if p[0]!='cpu' or len(p)<9:raise ValueError('bad cpu')
 return list(map(int,p[1:9]))
def resources():
 a=attempt(cpu_ticks);time.sleep(.20); b=attempt(cpu_ticks);pct=None
 if a is not None and b is not None:
  delta=[y-x for x,y in zip(a,b)]
  if min(delta)>=0 and sum(delta)>0:pct=round(100*(sum(delta)-delta[3]-delta[4]-delta[7])/sum(delta),1)
 mem={}
 for l in Path('/proc/meminfo').read_text().splitlines():
  k,_,v=l.partition(':')
  if k in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):
   bits=v.split()
   if len(bits)!=2 or bits[1]!='kB':raise ValueError('meminfo')
   mem[k]=int(bits[0])
 disk=shutil.disk_usage('/')
 r={'steal_pct':round(100*delta[7]/sum(delta),1) if pct is not None else None,'cpu_pct':pct,'cpu_count':os.cpu_count(),'load':list(os.getloadavg()),'ram_total':mem['MemTotal']//1024,'ram_available':mem['MemAvailable']//1024,'swap_total':mem['SwapTotal']//1024,'swap_used':(mem['SwapTotal']-mem['SwapFree'])//1024,'disk_total':disk.total//1048576,'disk_free':disk.free//1048576}
 return r if resources_valid(r) else None
def properties(unit,keys):
 # Explicit UTC for stable timestamps; no user-supplied argv.
 r=subprocess.run(['/usr/bin/systemctl','show',unit,*['--property='+k for k in keys]],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=4,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C','TZ':'UTC'},text=True)
 if r.returncode:return {}
 p=dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)
 return {k:p.get(k,'') for k in keys}
def epoch(s):
 try:return int(datetime.datetime.strptime(s,'%a %Y-%m-%d %H:%M:%S UTC').replace(tzinfo=datetime.timezone.utc).timestamp())
 except (TypeError,ValueError,OverflowError):return 0
def backup_details(Backups,Refused,dir=BACKUP,clock=time.time,props=properties):
 b={'archive_time':0,'integrity':'UNKNOWN','manifest':None,'job_time':0,'job':'UNKNOWN','next_time':0}
 try:
  os.close(directory(dir))
  obj=object.__new__(Backups);obj.dir=dir;obj.collect=None
  names=obj.archives()
  if names:
   n=names[0]; p=dir/n; stamp=int(p.lstat().st_mtime)
   # Always check newest; never substitute an older good archive.
   b['archive_time']=stamp if integer(stamp,1,int(clock())) else 0
   try:
    details=obj.verify(n)
    if type(details.get('manifest'))==bool:
     b['manifest']=details['manifest'];b['integrity']='PASS' if details['manifest'] and b['archive_time'] else 'CHECK'
   except (Refused,FileNotFoundError,tarfile.TarError,json.JSONDecodeError):b['integrity']='FAIL'
   except Exception:b['integrity']='UNKNOWN'
 except Exception:pass
 try:
  p=props('golden-clean-backup.service',('ExecMainExitTimestamp','Result','ExecMainCode','ExecMainStatus','ActiveState'))
  job=epoch(p.get('ExecMainExitTimestamp')); now=int(clock())
  if integer(job,1,now):
   b['job_time']=job
   if p.get('ActiveState') in ('inactive','failed'):
    if p.get('Result')=='success' and p.get('ExecMainCode')=='1' and p.get('ExecMainStatus')=='0':b['job']='PASS'
    elif p.get('Result') and p['Result']!='success':b['job']='FAIL'
 except Exception:pass
 try:
  p=props('golden-clean-backup.timer',('NextElapseUSecRealtime','ActiveState'))
  nxt=epoch(p.get('NextElapseUSecRealtime')); now=int(clock())
  if p.get('ActiveState')=='active' and integer(nxt,now+1,now+366*86400):b['next_time']=nxt
 except Exception:pass
 return b
def gravity_status(path=Path('/etc/pihole/gravity.db'),clock=time.time):
 # No list URL/content leaves root. Immutable read only, do not inspect a live
 # WAL or a replaced database. Compare file identity across the observation.
 try:
  now=int(clock())
  def signature():
   if path.is_symlink() or any(Path(str(path)+suffix).exists() or Path(str(path)+suffix).is_symlink() for suffix in ('-wal','-journal','-shm')):raise ValueError
   s=path.stat()
   if not stat.S_ISREG(s.st_mode):raise ValueError
   return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
  sig=signature()
  with __import__('contextlib').closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True,timeout=1)) as db:
   db.execute('PRAGMA trusted_schema=OFF')
   db.execute('PRAGMA query_only=ON')
   rows=db.execute("SELECT value FROM info WHERE property='updated'").fetchall()
   counts=db.execute("SELECT status,COUNT(*) FROM adlist WHERE enabled=1 GROUP BY status").fetchall()
  if sig!=signature() or len(rows)!=1:return 'UNKNOWN'
  value=rows[0][0]
  if type(value) not in (int,str) or not str(value).isascii() or not str(value).isdigit() or len(str(value))>16:return 'UNKNOWN'
  updated=int(value)
  if not 0<updated<=now:return 'UNKNOWN'
  if now-updated>8*86400 or any(status in (3,4) and n>0 for status,n in counts):return 'FAIL'
  return 'PASS' if counts and all(status in (1,2) and n>0 for status,n in counts) else 'UNKNOWN'
 except (OSError,ValueError,TypeError,sqlite3.Error,OverflowError):return 'UNKNOWN'

def build(health,units,mode,clients,res,backup,dashboard,observed,boot,gravity='UNKNOWN'):
 d=blank();clients=dict(clients) if clients is not None else None
 profiles=clients.pop('profiles',None) if clients is not None else None
 d.update(observed=observed,boot=boot,dashboard_mode=mode,clients=clients,profiles=profiles,resources=res,backup=backup)
 c=d['checks'];c['gravity']=gravity if gravity in ('PASS','FAIL') else 'UNKNOWN'
 for k,unit in UNIT_KEYS.items():c[k]=unit_status(units.get(unit))
 c['dash_local']=dashboard if dashboard in ('PASS','FAIL') else 'UNKNOWN'
 if health.get('fresh') is True and fresh(health.get('time'),observed):
  d['agent_sample']=health['time']
  checks=health.get('checks',{})
  for k,label in ALIAS_PROBES.items():c[k]=probe_status(checks.get(label))
  extra=health.get('extra') or {}
  if type(extra)==dict and extra.get('version')==1 and fresh(extra.get('time'),observed):
   d['extra_sample']=extra['time'];c['policy']=probe_status(extra.get('dns_policy'))
 return validate(d,observed,boot)
def collect_telegram():
 # Same pinned Guard and same app functions as CLI, but separate from Doctor.
 guard();sys.path.insert(0,str(APP))
 from broker import API,wireguard_only_mode
 from model import Model,WG,parse,ipset,Refused
 from backups import Backups
 settings=get(ROOT/'settings.json');model=Model(ROOT,Path('/etc/wireguard/wg0.conf'),WG(),settings['endpoint'])
 mode=attempt(wireguard_only_mode,settings)
 mode='WG_ONLY' if mode is True else 'PASSWORD_FALLBACK' if mode is False else 'UNKNOWN'
 h=API(None,model,None).health()
 units=attempt(active,tuple(UNIT_KEYS.values())) or {}
 counts=attempt(client_counts,model,parse,ipset)
 res=attempt(resources); bk=attempt(backup_details,Backups,Refused)
 dashboard=local_dashboard()
 # Reject snapshot if a management transaction appeared after the initial guard.
 if any((ROOT/n).exists() or (ROOT/n).is_symlink() for n in ('migration-journal.json','peer-journal.json','upgrade-v14-pending')):return blank()
 gravity=gravity_status()
 return build(h,units,mode,counts,res,bk,dashboard,int(time.time()),boot_tag(),gravity)
from telegram_locale import localize_text,selected_language

def publish_telegram():
 d=attempt(collect_telegram) or blank()
 d=validate(d)
 write(PUBLIC,json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),private=False,mode=0o644)
 print(localize_text('Golden Ops: ảnh chụp Telegram đã cập nhật.' if d['observed'] else 'Golden Ops: chưa xác minh dữ liệu Telegram.', selected_language()))
