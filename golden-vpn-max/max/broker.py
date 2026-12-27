"""Root service; fixed Unix socket and typed request allowlist. No arbitrary command/path.
The web process cannot read the root state. SO_PEERCRED checks service identity;
the broker itself owns login and session authorization.
"""
import base64, json, os, pwd, re, socket, struct, time, sys, shutil, datetime, select, hashlib, secrets, hmac, subprocess, urllib.request, unicodedata
from zoneinfo import ZoneInfo
from pathlib import Path
from model import Model,WG,Refused,run,name,key,parse,OWNER_PROFILES
from safeio import get,put,read,mkdir,remove
from auth import Auth,Denied
from backups import Backups,collect_live
from traffic import sample
from intelligent import interpret
from agent_services import current_sample
from encrypted_backup import Exports,URL as EXPORT_URL,CHUNK
ROOT=Path('/var/lib/golden-max')
SOCK='/run/golden-max/broker.sock'
STATUS=Path('/var/lib/golden-clean-status/status.json')
UPGRADE_GATE=ROOT/'upgrade-v14-pending'
def upgrade_pending(): return UPGRADE_GATE.exists()
ACTIONS={
'/api/client/create':'create','/api/client/enable':'enable','/api/client/disable':'disable','/api/client/delete':'delete','/api/client/expose':'expose','/api/client/rotate':'rotate',
'/api/peer/rename':'rename','/api/peer/trust':'trust','/api/peer/mute':'mute','/api/peer/unmute':'unmute','/api/device-manager/final/rename':'rename','/api/device-manager/final/trust':'trust','/api/device-manager/final/backup':'mark','/api/device-manager/final/delete':'peer-delete','/api/recovery/restore':'restore'}
GETS={'/api/state','/api/studio/state','/api/device-manager/final','/api/agent/state','/api/agent/events','/api/system/info','/api/vpnmax/dashboard/status','/api/e5/state','/api/account/list','/api/telegram/status','/api/display-name'}
POSTS=set(ACTIONS)|{'/api/job/status','/api/client/config','/api/recovery/preview','/api/agent/control','/api/vpnmax/dashboard/run','/api/account/viewer','/api/logout','/api/account/password','/api/account/manage','/api/account/revoke','/api/backup/export','/api/backup/rehearsal-encrypted','/api/telegram/control','/api/display-name'}
CONFIRMED_WG_ACTIONS=frozenset({'create','enable','disable','delete','expose','rotate','restore'})
PASSWORD_FALLBACK_ROUTE='/_dashboard-password-fallback'
ASSET_ADMISSION_ROUTE='/_dashboard-asset-admission'
DOWNLOAD=re.compile(r'/client/([A-Za-z0-9][A-Za-z0-9_+.-]{0,47})\.(conf|png)(?:~([0-9a-f]{64}))?\Z')

def wireguard_only_mode(settings):
    # A missing option keeps the strict mode. Misconfiguration never silently
    # enables a login form (e.g. "true" is not a boolean).
    value=settings.get('dashboard_password_fallback',False)
    if type(value) is not bool: raise Refused('Cấu hình đăng nhập không hợp lệ.')
    return not value

DEFAULT_DISPLAY_NAME='Golden VPN'
def normalized_display_name(value):
    """One short display label, not a username, hostname or credential."""
    if type(value) is not str or len(value)>128:
        raise Refused('Tên hiển thị cần 1–32 ký tự chữ, số hoặc dấu . _ + - và khoảng trắng.')
    n=unicodedata.normalize('NFC',value).strip(' ')
    if (not 1<=len(n)<=32 or unicodedata.category(n[0])[0] not in ('L','N') or
        any(unicodedata.category(ch)[0] not in ('L','M','N') and ch not in ' ._+-' for ch in n)):
        raise Refused('Tên hiển thị cần 1–32 ký tự chữ, số hoặc dấu . _ + - và khoảng trắng.')
    return n

def display_settings(path):
    # Use the existing root-only backed-up settings; never expose its other fields.
    try:
        d=get(path)
        if type(d) is not dict:raise ValueError
        current=d.get('display_name',DEFAULT_DISPLAY_NAME)
        if normalized_display_name(current)!=current:raise ValueError
        return d,current
    except Exception:
        raise Refused('Chưa xác minh được tên hiển thị. Không ghi đè cài đặt hiện tại.') from None

def metrics():
    # No raw process listing, env, host names or command output.
    values={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        p=line.split()
        if len(p)>=2 and p[0] in ('MemTotal:','MemAvailable:','SwapTotal:','SwapFree:'): values[p[0]]=int(p[1])*1024
    def usage(t,f): return {'percent':round(100*(t-f)/t,1) if t else 0,'total':f'{t/1048576:.0f} MiB','used':f'{(t-f)/1048576:.0f} MiB','free_bytes':f,'used_bytes':t-f,'total_bytes':t}
    disk=shutil.disk_usage('/')
    # load average is not CPU utilization; sample cumulative jiffies across requests.
    cpu=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9])); old=getattr(metrics,'previous',None); metrics.previous=cpu
    diff=[a-b for a,b in zip(cpu,old)] if old else None; pct=round(100*(sum(diff)-diff[3]-diff[4]-diff[7])/sum(diff),1) if diff and all(v>=0 for v in diff) and sum(diff)>0 else None
    return dict(ok=True,cpu={'percent':pct,'steal_percent':round(100*diff[7]/sum(diff),1) if pct is not None else None},ram=usage(values['MemTotal:'],values['MemAvailable:']),swap=usage(values['SwapTotal:'],values['SwapFree:']),disk=usage(disk.total,disk.free),data={'status':'UNKNOWN'},lines=['Load 1/5/15: '+str(os.getloadavg()),'Uptime seconds: '+str(int(float(Path('/proc/uptime').read_text().split()[0])))],time=datetime.datetime.now(ZoneInfo('Europe/Berlin')).strftime('%H:%M:%S'),sample_time=int(time.time()))
TG_TOKEN_RE=re.compile(r'[0-9]{5,16}:[A-Za-z0-9_-]{30,64}\Z')
TG_USERNAME_RE=re.compile(r'[A-Za-z][A-Za-z0-9_]{4,31}\Z')
TG_BOT_UNIT='golden-ops-telegram.service';TG_TIMER_UNIT='golden-ops-snapshot.timer';TG_SNAP_UNIT='golden-ops-snapshot.service'
def tg_valid_config(c):
    return type(c)==dict and set(c)=={'token','chat','alerts'} and type(c['alerts'])==bool and type(c['token'])==str and bool(TG_TOKEN_RE.fullmatch(c['token'])) and type(c['chat'])==int and 0<c['chat']<2**53
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def tg_api_call(token,method,body=None):
    if method not in ('getMe','getWebhookInfo','getChat','getUpdates','sendMessage') or not TG_TOKEN_RE.fullmatch(token or ''):
        raise Refused('Thông tin Telegram không hợp lệ.')
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),_NoRedirect())
        req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=json.dumps(body or {}).encode(),headers={'Content-Type':'application/json'})
        with opener.open(req,timeout=12) as r:
            raw=r.read(1024*1024+1)
            if len(raw)>1024*1024:raise ValueError
            d=json.loads(raw)
        if d.get('ok') is not True:raise ValueError
        return d['result']
    except Exception:
        # Never include the token, URL, Telegram description or raw exception.
        raise Refused('Không xác minh được Telegram. Kiểm tra Bot Token và kết nối rồi thử lại.') from None
def tg_systemctl(*args,timeout=20):
    try:
        r=subprocess.run(['/usr/bin/systemctl',*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'},text=True)
    except Exception:
        raise Refused('Chưa điều khiển được dịch vụ Telegram.') from None
    return r.returncode,r.stdout.strip()
class TelegramSetup:
    """Dashboard setup for the private bot. Secrets stay root-only and are never returned."""
    def __init__(self,private=Path('/var/lib/golden-ops-private'),legacy=Path('/var/lib/golden-clean/telegram.json'),api=tg_api_call,system=tg_systemctl,clock=time.time,pair=None):
        self.private=Path(private);self.config=self.private/'bot.json';self.pending=self.private/'bot-pending.json';self.meta=self.private/'bot-meta.json';self.legacy=Path(legacy)
        self.api=api;self.system=system;self.clock=clock;self.pair=pair or (lambda enable:tg_pair(enable))
    def _read(self,p):
        try:return get(p)
        except FileNotFoundError:return None
        except Exception:raise Refused('Cấu hình Telegram root-only không hợp lệ; không ghi đè.') from None
    def _config(self):
        c=self._read(self.config)
        if c is not None and not tg_valid_config(c):raise Refused('Cấu hình Telegram root-only không hợp lệ; không ghi đè.')
        return c
    def _pending(self,delete_expired=True):
        p=self._read(self.pending)
        if p is None:return None
        valid=(type(p)==dict and set(p)-{'old_pair','old_config','old_meta','switching'}=={'token','alerts','code_hash','created','expires','username','was_running','was_enabled'}
               and TG_TOKEN_RE.fullmatch(p.get('token','')) and type(p.get('alerts'))==bool
               and re.fullmatch(r'[a-f0-9]{64}',p.get('code_hash','')) and type(p.get('created'))==int and type(p.get('expires'))==int
               and TG_USERNAME_RE.fullmatch(p.get('username','')) and type(p.get('was_running'))==bool and type(p.get('was_enabled'))==bool)
        if not valid:raise Refused('Phiên ghép Telegram không hợp lệ; hủy ghép nối rồi thử lại.')
        if self.clock()>=p['expires'] or p.get('switching'):
            self._restore(p)
            return None
        return p
    def _username(self,pending=None):
        if pending:return pending['username']
        m=self._read(self.meta)
        return m.get('username') if type(m)==dict and set(m)=={'username'} and TG_USERNAME_RE.fullmatch(m.get('username','')) else None
    def status(self):
        p=self._pending();c=self._config()
        _,active=self.system('is-active',TG_BOT_UNIT,timeout=5);_,enabled=self.system('is-enabled',TG_BOT_UNIT,timeout=5)
        return {'configured':c is not None,'pending':p is not None,'running':active=='active','enabled':enabled=='enabled',
                'alerts':c['alerts'] if c else None,'bot_username':self._username(p),'pair_expires':p['expires'] if p else None}
    def _stop(self):
        rc,_=self.system('disable','--now',TG_BOT_UNIT,TG_TIMER_UNIT,timeout=30)
        rc2,_=self.system('stop',TG_SNAP_UNIT,timeout=30)
        if rc or rc2:raise Refused('Chưa dừng được bot Telegram hiện tại; không thay cấu hình.')
    def _start(self):
        rc,_=self.system('start',TG_SNAP_UNIT,timeout=60)
        if rc:raise Refused('Đã lưu cấu hình nhưng chưa chạy được mẫu Telegram.')
        rc,_=self.system('enable','--now',TG_TIMER_UNIT,TG_BOT_UNIT,timeout=30)
        if rc:raise Refused('Đã lưu cấu hình nhưng chưa bật được bot Telegram.')
        _,active=self.system('is-active',TG_BOT_UNIT,timeout=5)
        if active!='active':raise Refused('Đã lưu cấu hình nhưng bot Telegram chưa chạy.')
    def setup(self,token,alerts):
        if type(token)!=str or not TG_TOKEN_RE.fullmatch(token) or type(alerts)!=bool:
            raise Refused('Bot Token hoặc lựa chọn cảnh báo không hợp lệ.')
        old=self._read(self.legacy)
        if type(old)==dict and old.get('token')==token:raise Refused('Dùng bot riêng mới; không dùng token bộ gửi cũ.')
        me=self.api(token,'getMe');wh=self.api(token,'getWebhookInfo')
        username=me.get('username') if type(me)==dict else None
        if not type(me)==dict or me.get('is_bot') is not True or not TG_USERNAME_RE.fullmatch(username or '') or not type(wh)==dict or wh.get('url')!='':
            raise Refused('Không xác minh được bot riêng hoặc bot đang dùng webhook.')
        st=self.status()
        if st['pending']:raise Refused('Hủy phiên ghép trước.')
        code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(8));now=int(self.clock())
        mkdir(self.private)
        put(self.pending,{'old_config':self._config(),'old_meta':self._read(self.meta),
                          'old_pair':self._read(TG_PAIR) if self.private==TG_CREDENTIAL.parent else None,
                          'switching':False,'token':token,'alerts':alerts,'code_hash':hashlib.sha256(code.encode()).hexdigest(),
                          'created':now,'expires':now+600,'username':username,'was_running':st['running'],'was_enabled':st['enabled']})
        return {'pair_code':code,'telegram':self.status()}
    def _restore(self,p):
        for path,k in ((self.config,'old_config'),(self.meta,'old_meta')):
            if k not in p:continue
            if p[k] is None:
                if path.exists():remove(path)
            elif self._read(path)!=p[k]:put(path,p[k])
        if 'old_pair' in p and self.private==TG_CREDENTIAL.parent:
            if p['old_pair'] is None:
                if TG_PAIR.exists():remove(TG_PAIR)
            else:put(TG_PAIR,p['old_pair'])
        if p.get('switching') or 'switching' not in p:
            self._stop()
            if p['was_enabled']:
                rc,_=self.system('enable',TG_TIMER_UNIT,TG_BOT_UNIT)
                if rc:raise Refused('Chưa phục hồi lịch bot.')
            if p['was_running']:
                rc,_=self.system('start',TG_TIMER_UNIT,TG_BOT_UNIT)
                if rc:raise Refused('Chưa phục hồi bot.')
        if self.pending.exists():remove(self.pending)
    def recover_pending(self):
        self._pending()
    def pair_chat(self):
        p=self._pending()
        if not p:raise Refused('Mã ghép đã hết hạn.')
        try:return self._commit_chat(p)
        except Exception:
            self._restore(p)
            raise
    def _commit_chat(self,p):
        updates=self.api(p['token'],'getUpdates',{'timeout':0,'limit':100,'allowed_updates':['message']})
        chat=None
        if type(updates)==list:
            for u in updates:
                m=u.get('message') if type(u)==dict else None
                if type(m)!=dict or any(k in m for k in ('forward_origin','forward_date','sender_chat','via_bot','is_automatic_forward')):continue
                a=m.get('from',{});b=m.get('chat',{});text=m.get('text');date=m.get('date')
                if type(a)!=dict or type(b)!=dict or type(text)!=str or type(date)!=int:continue
                match=re.fullmatch(r'/pair ([A-Z2-9]{8})',text.strip())
                if not match or not hmac.compare_digest(hashlib.sha256(match.group(1).encode()).hexdigest(),p['code_hash']):continue
                if a.get('is_bot') is not False or type(a.get('id'))!=int or a.get('id')!=b.get('id') or b.get('type')!='private' or not p['created']-60<=date<=p['expires']:continue
                chat=a['id'];break
        if chat is None:raise Refused('Chưa thấy mã ghép trong chat riêng. Gửi /pair kèm mã rồi kiểm tra lại.')
        ch=self.api(p['token'],'getChat',{'chat_id':chat})
        if type(ch)!=dict or ch.get('type')!='private' or ch.get('id')!=chat:raise Refused('Không xác minh được chat riêng Telegram.')
        if self.clock()>=p['expires']:raise Refused('Mã ghép hết hạn.')
        p['switching']=True
        put(self.pending,p)
        self._stop()
        mkdir(self.private);put(self.config,{'token':p['token'],'chat':chat,'alerts':p['alerts']});put(self.meta,{'username':p['username']})
        self.pair(True);self._start()
        if self.clock()>=p['expires']:raise Refused('Mã ghép hết hạn.')
        remove(self.pending)
        return {'telegram':self.status()}
    def cancel(self):
        p=self._pending()
        if p:self._restore(p)
        return {'telegram':self.status()}
    def on(self):
        if not self._config():raise Refused('Chưa thiết lập bot Telegram.')
        if self._pending():raise Refused('Đang chờ ghép chat; hoàn tất hoặc hủy ghép nối trước.')
        self.pair(True);self._start();return {'telegram':self.status()}
    def off(self):
        if self._pending():self.cancel()
        self._stop();return {'telegram':self.status()}
    def check(self):
        c=self._config()
        if not c:raise Refused('Chưa thiết lập bot Telegram.')
        me=self.api(c['token'],'getMe');ch=self.api(c['token'],'getChat',{'chat_id':c['chat']})
        if type(me)!=dict or me.get('is_bot') is not True or type(ch)!=dict or ch.get('type')!='private' or ch.get('id')!=c['chat']:
            raise Refused('Không xác minh được bot hoặc chat riêng Telegram.')
        self.api(c['token'],'sendMessage',{'chat_id':c['chat'],'text':'✅ Golden Ops đã kết nối. Nhắn /menu để mở trợ lý.','disable_web_page_preview':True})
        return {'telegram':self.status()}
    def control(self,b):
        if type(b)!=dict or b.get('confirm') is not True:raise Refused('Cần xác nhận thao tác Telegram.')
        action=b.get('action')
        if action=='setup' and set(b)=={'action','confirm','token','alerts'}:return self.setup(b['token'],b['alerts'])
        if action in ('pair','cancel','on','off','check') and set(b)=={'action','confirm'}:
            return {'pair':self.pair_chat,'cancel':self.cancel,'on':self.on,'off':self.off,'check':self.check}[action]()
        raise Refused('Thao tác Telegram không hợp lệ.')
class Jobs:
    """One bounded I/O lane. Only the resident main loop commits model audits."""
    def __init__(self):
        import concurrent.futures
        self.pool=concurrent.futures.ThreadPoolExecutor(max_workers=1,thread_name_prefix='golden-io')
        self.active=None
        self.history={}
        self.results={}
    def lookup(self,ident,owner):
        self.prune()
        if not isinstance(ident,str) or ident not in self.results or self.results[ident][0]!=owner:
            raise Refused('Tác vụ không tồn tại hoặc đã hết hạn.')
        return {**self.results[ident][2],'job_id':ident,'job_status':self.history[ident]}
    def prune(self):
        for ident,(_,until,_) in list(self.results.items()):
            if until<time.monotonic() or ident not in self.history:self.results.pop(ident)

    def submit(self,conn,fn,audit=None,internal=False):
        if self.active:raise Refused('Đang xử lý tác vụ khác. Hãy đợi.')
        ident=secrets.token_hex(12)
        socket_copy=conn.dup() if conn else None
        self.active=(ident,self.pool.submit(fn),socket_copy,audit)
        if not internal:
            self.history[ident]='RUNNING'
            if len(self.history)>32:self.history.pop(next(iter(self.history)))
        return ident
    def status(self):
        if not self.history:return {'state':'idle'}
        ident=next(reversed(self.history))
        return {'state':'running' if self.history[ident]=='RUNNING' else 'idle','job_id':ident,'job_status':self.history[ident]}
    def poll(self,model):
        if not self.active:return
        ident,future,conn,audit=self.active
        if not future.done():return
        self.active=None
        try:
            data=future.result()
            if audit:model.record(audit)
            if ident in self.history:self.history[ident]='DONE'
            status='DONE'
        except Exception as e:
            if ident in self.history:self.history[ident]='FAILED'
            status='FAILED'
            data={'ok':False,'error':str(e) if isinstance(e,Refused) else 'Tác vụ chưa xác nhận.'}
        if ident in self.results:
            self.results[ident]=(self.results[ident][0],time.monotonic()+300,data)
        if conn:
            with conn:
                try:exchange(conn,{**data,'job_id':ident,'job_status':status})
                except OSError:pass

def defer(api,fn,audit=None):
    if getattr(api,'jobs',None):
        lane=api.tg_jobs if api.job_route.startswith('/api/telegram/') or audit=='telegram.test' else api.jobs
        ident=lane.submit(None,fn,audit)
        lane.results[ident]=(api.job_owner,float('inf'),{'ok':True})
        return {'ok':True,'job_id':ident,'job_status':'RUNNING'}
    data=fn()
    if audit:api.model.record(audit)
    return data

class API:
    def __init__(self,auth,model,backup,status=STATUS,telegram=False,wireguard_only=True,telegram_setup=None):
        self.auth=auth; self.model=model; self.backup=backup; self.status=status; self.telegram=telegram; self.exports=None; self._backup_cache=None; self.wireguard_only=wireguard_only; self.telegram_setup=telegram_setup or TelegramSetup()
    def health(self):
        try:
            d=json.loads(read(self.status,private=False,limit=256*1024))
            if not current_sample(d): raise ValueError('Agent sample is not from this boot')
            required=('Unbound','Pi-hole DNS','Chặn quảng cáo','Apple allowlist','WireGuard','Tường lửa')
            checks={k:d['checks'][k] for k in required}
            if any(type(value) is not bool for value in checks.values()): raise ValueError('Invalid Agent check')
            extra=d.get('extra')
            return {'ok':all(checks.values()),'fresh':True,'checks':checks,'time':d['time'],
                    'extra':extra if isinstance(extra,dict) else {}}
        except Exception: return {'ok':False,'fresh':False,'checks':{},'time':0}
    def backup_summary(self):
        try:
            names=self.backup.archives()
            if not names: return {'status':'UNKNOWN','evidence':'Chưa có backup nội bộ.','latest':''}
            n=names[0]; p=self.backup.dir/n; sha=p.with_name(n+'.sha256')
            key=(n,self.backup.fingerprint(n))
            if self._backup_cache and self._backup_cache[0]==key:
                cached=self._backup_cache[2]
                if cached['status']=='FAIL':
                    if time.monotonic()-self._backup_cache[1]<60:return dict(cached)
                else:
                    # Re-evaluate the moving age threshold without a second
                    # archive read. A clock correction cannot leave it green.
                    return self.summary_from_manifest(n,cached['manifest'])
            if getattr(self,'jobs',None) and not getattr(self,'_summary_worker',False):
                if not self.jobs.active:
                    self.jobs.submit(None,lambda:self.refresh_summary(n,key),internal=True)
                return {'status':'UNKNOWN','latest':n,'evidence':'Đang xác minh backup.'}
            details=self.backup.verify(n)
            age=time.time()-p.lstat().st_mtime
            result=self.summary_from_manifest(n,details['manifest'])
            self._backup_cache=(key,time.monotonic(),{**result,'manifest':details['manifest']}); return result
        except Exception: return {'status':'FAIL','evidence':'Bản backup mới nhất không qua kiểm tra. Không thay bản lỗi bằng trạng thái xanh của bản cũ.','latest':''}
    def summary_from_manifest(self,n,manifest):
        age=time.time()-(self.backup.dir/n).lstat().st_mtime
        status='PASS' if manifest and 0<=age<=36*3600 else 'CHECK'
        return {'status':status,'evidence':'Đã kiểm tra checksum và manifest.' if status=='PASS' else 'Bản gần nhất cũ hoặc chưa có manifest từng file.','latest':n}
    def refresh_summary(self,n,key):
        try:details=self.backup.verify(n)
        except Exception:
            self._backup_cache=(key,time.monotonic(),{'status':'FAIL','latest':'','evidence':'Backup mới nhất không qua kiểm tra.'})
            raise
        self._backup_cache=(key,time.monotonic(),{**self.summary_from_manifest(n,details['manifest']),'manifest':details['manifest']})
        return {}
    def backup_status(self):
        return self.backup_summary().get('latest','')
    def export_store(self):
        if self.exports is None: self.exports=Exports(self.backup.dir/'encrypted-export',self.backup)
        return self.exports
    def state_safe(self):
        try:
            if getattr(self,'jobs',None):
                import copy
                def stamp():
                    out=[]
                    for path in (self.model.conf,self.model.db):
                        st=path.lstat()
                        out.append((st.st_ino,st.st_ctime_ns,st.st_size))
                    if self.model.journal.exists() or self.model.journal.is_symlink():raise Refused('Giao dịch đang mở.')
                    return tuple(out)
                key=stamp()
                previous=getattr(self,'_verified_state',None)
                if not previous or key!=previous[0] or time.monotonic()-previous[1]>=3:
                    fresh=self.model.state()
                    if stamp()!=key:raise Refused('Cấu hình vừa thay đổi.')
                    self._verified_state=(key,time.monotonic(),fresh)
                state=copy.deepcopy(self._verified_state[2])
            else:state=self.model.state()
            state['audit']=sorted(state.get('audit',[])+self.auth.events,key=lambda e:e.get('time',''),reverse=True)[:120]; return state
        except Exception: return {'ok':True,'unavailable':True,'app':'GOLDEN_VPN_MAX_1.4','summary':{},'peers':[],'clients':[],'devices':[],'recovery':[],'audit':[]}
    def intelligence(self,peer,state=None):
        return interpret(self.health(),self.state_safe() if state is None else state,self.backup_summary(),peer)
    def repair_diagnostics(self):
        # Read-only: no service command, no model mutation, no backup creation, no raw command output.
        h=self.health()
        suggestions={
            'Unbound':'Nhờ Muse kiểm tra trạng thái Unbound và phân giải DNS nội bộ ở 127.0.0.1:5335; không restart từ Dashboard.',
            'Pi-hole DNS':'Kiểm tra Pi-hole FTL, DNS 10.66.66.1 và upstream Unbound từ SSH; giữ cấu hình hiện tại.',
            'Chặn quảng cáo':'Kiểm tra DNS doubleclick.net và gravity DB; chỉ sửa danh sách sau khi xác định nguyên nhân.',
            'Apple allowlist':'Kiểm tra allowlist apple-relay.apple.com và DNS thực tế qua Pi-hole; không xóa allowlist.',
            'WireGuard':'Kiểm tra interface wg0, cổng UDP 51820 và handshake trên iPhone; không tạo lại khóa.',
            'Tường lửa':'Nhờ Muse kiểm tra rule nội bộ chỉ mở VPN/DNS/dashboard đúng phạm vi; không flush hay thay đổi firewall.',
        }
        checks=[]
        for label,proposal in suggestions.items():
            state='UNKNOWN' if not h['fresh'] or label not in h['checks'] else 'PASS' if h['checks'][label] else 'CHECK'
            checks.append({'name':label,'status':state,'proposal':'Không cần thay đổi.' if state=='PASS' else proposal})
        try:
            self.model.check(self.model.readconf())
            checks.append({'name':'WireGuard file/live','status':'PASS','proposal':'File và peer đang chạy khớp; không cần thay đổi.'})
        except Exception:
            checks.append({'name':'WireGuard file/live','status':'UNKNOWN','proposal':'Nhờ Muse đối chiếu cấu hình và live peer qua SSH. Không ghi đè.'})
        try: verified=self.backup_summary()['status']=='PASS'
        except Exception: verified=False
        checks.append({'name':'Backup nội bộ','status':'PASS' if verified else 'UNKNOWN','proposal':'Có bản backup qua xác thực.' if verified else 'Kiểm tra bản backup root-only tại Recovery; chưa xác thực được bản hợp lệ.'})
        return {'diagnostic_only':True,'fresh':h['fresh'],'sample_time':h['time'],
                'status':'PASS' if all(c['status']=='PASS' for c in checks) else 'CHECK',
                'checks':checks,'message':'Chỉ chẩn đoán. Không restart, start, stop hay thay đổi dịch vụ trong Repair.'}
    # Viewer gets only the existing read-only dashboard contract. Keep action
    # codes explicit: integration activity is not public viewer audit metadata.
    VIEWER_AUDIT_ACTIONS=frozenset(ACTIONS.values())|frozenset({
        'expire','profile.access','backup.create','backup.verify','backup.rehearsal',
        'backup.scheduled','backup.export.encrypted','backup.rehearsal.encrypted',
        'account.viewer.create','account.admin.password','account.viewer.enable',
        'account.viewer.disable','account.viewer.reset','account.viewer.delete',
        'account.session.revoke'})
    VIEWER_IPV4=re.compile(r'(?<![0-9])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])')
    @classmethod
    def viewer_label(cls,value):
        if not isinstance(value,str): return value
        def mask(match):
            address=match.group(0)
            return '[địa chỉ ẩn]' if all(int(o)<=255 for o in address.split('.')) else address
        return cls.VIEWER_IPV4.sub(mask,value)
    @classmethod
    def viewer_audit(cls,events):
        return [{'action':e['action'],'time':e['time']} for e in events
                if isinstance(e,dict) and isinstance(e.get('action'),str) and e['action'] in cls.VIEWER_AUDIT_ACTIONS
                and isinstance(e.get('time'),str) and re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',e['time'])]
    @classmethod
    def viewer_state(cls,state):
        # Display-only correlation ID, never a WireGuard key or mutation capability.
        peer_fields=('name','managed','mode','endpoint_changed','status','online','risk','risk_level','muted','reasons','last_seen','handshake_age','activity_age','activity_known','activity_state','last_activity_at','traffic','total_h','rx_h','tx_h','rx','tx','is_backup')
        client_fields=('name','display_name','mode','kind','disabled','exposed','expired','dashboard_admin','online','traffic','expiry_label')
        def rows(items,fields,peers=False):
            visible=[]
            for row in items:
                rid=hashlib.sha256(('golden-viewer-row-v1:'+row['public_key']).encode()).hexdigest()
                item={k:row[k] for k in fields if k in row}
                if peers and row.get('managed') is not True:
                    # Even a custom unmanaged label might contain a host address.
                    item['name']='Peer chưa quản lý · '+rid[:8]
                for label in ('name','display_name'):
                    if label in item: item[label]=cls.viewer_label(item[label])
                visible.append({**item,'row_id':rid})
            return visible
        fields=('ok','unavailable','app','summary','profile_activity','intelligence',
                'observed_at','access_mode','view_mode')
        result={k:state[k] for k in fields if k in state}
        if 'health' in state:
            h=state['health'];result['health']={k:h[k] for k in ('ok','fresh','time','checks') if k in h}
        result['peers']=rows(state['peers'],peer_fields,peers=True)
        for k in ('clients','devices'):result[k]=rows(state[k],client_fields)
        rec_fields=('file','mtime','size','name_guess','archived_name','archive_kind')
        result['recovery']=[{k:cls.viewer_label(r[k]) if k in ('name_guess','archived_name') else r[k]
                             for k in rec_fields if k in r} for r in state.get('recovery',[])]
        result['audit']=cls.viewer_audit(state.get('audit',[]))
        return result

    def response(self,route,method,b,peer,host,token,origin,csrf):
        if upgrade_pending(): raise Refused('Đang kiểm tra nâng cấp. Đợi xác nhận từ bộ cài.')
        if not isinstance(b,dict): raise Refused('Dữ liệu không hợp lệ.')
        if route==PASSWORD_FALLBACK_ROUTE and method=='GET':
            if self.wireguard_only: raise Denied('forbidden')
            self.auth.check_peer(peer,host)
            return {'ok':True}
        if route=='/api/login' and method=='POST':
            if self.wireguard_only: raise Denied('forbidden')
            t,c=self.auth.login(peer,host,origin,b.get('username'),b.get('password')); return {'ok':True,'token':t,'csrf':c}
        if self.wireguard_only:
            public_key=self.model.dashboard_identity(peer)
            if not public_key: raise Denied('forbidden')
            if (route,method)==(ASSET_ADMISSION_ROUTE,'GET'): return {'ok':True}
            if (route,method)==('/healthz','GET'):
                # Intended direct probe from an already-authorized WireGuard owner.
                # Never mint an admin session or disclose diagnostics here.
                self.auth.check_peer(peer,host)
                h=self.health()
                return {'ok':h['ok'],'fresh':h['fresh']}
            try:
                s=self.auth.session(peer,host,token)
                if s.auth_method!='wireguard' or s.role!='admin' or s.wireguard_public_key!=public_key:
                    raise Denied('forbidden')
            except Denied:
                # Only intentional page/session entry may mint an owner session.
                # A password session, stale binding or missing token never authorizes other routes.
                if (route,method)!=('/api/session','GET'): raise
                t,c=self.auth.wireguard_login(peer,host,public_key)
                return {'ok':True,'csrf':c,'role':'admin','auth_method':'wireguard','token':t}
            if (route,method)==('/api/session','GET'):
                return {'ok':True,'csrf':s.csrf,'role':s.role,'auth_method':'wireguard'}
        elif method=='GET' and route in ('/api/session',ASSET_ADMISSION_ROUTE):
            s=self.auth.session(peer,host,token)
            if s.auth_method!='password': raise Denied('forbidden')
            return {'ok':True,'csrf':s.csrf,'role':s.role,'auth_method':'password'}
        elif (route,method)==('/healthz','GET'):
            s=self.auth.session(peer,host,token)
            if s.auth_method!='password' or s.role!='admin': raise Denied('forbidden')
            h=self.health()
            return {'ok':h['ok'],'fresh':h['fresh']}
        elif route in GETS or route in POSTS or DOWNLOAD.fullmatch(route) or EXPORT_URL.fullmatch(route):
            if self.auth.session(peer,host,token).auth_method!='password': raise Denied('forbidden')
        if route=='/api/logout' and method=='POST':
            self.auth.logout(peer,host,token,origin,csrf); return {'ok':True}
        dl=DOWNLOAD.fullmatch(route); export=EXPORT_URL.fullmatch(route)
        if method=='GET' and (route in GETS or dl or export):
            role=self.auth.authorize(peer,host,token,admin=bool(dl or export or route in ('/api/account/list','/api/telegram/status')))
        elif method=='EXPORT_CHUNK' and export:
            self.auth.authorize(peer,host,token,admin=True)
            return {'ok':True,'base64':base64.b64encode(self.export_store().chunk(export[1],token,b.get('offset'))).decode()}
        elif method=='POST' and route in POSTS:
            role=self.auth.authorize(peer,host,token,admin=True,mutation=True,origin=origin,csrf=csrf)
        else: raise Refused('Thao tác không được phép.')
        self.job_route=route
        self.job_owner=(peer,token)
        if route=='/api/job/status':
            ident=b.get('job_id')
            if type(ident)!=str:raise Refused('Thiếu ID.')
            lane=self.tg_jobs if ident in self.tg_jobs.results else self.jobs
            return lane.lookup(ident,self.job_owner)
        if export: return {'ok':True,**self.export_store().info(export[1],token)}
        if dl:
            if not dl[3] or profile_export_info(self.model,dl[1],dl[3])['local_key']:raise Refused('Cần định danh bản xuất hợp lệ.')
            raw=self.model.config(dl[1]).encode()
            if dl[2]=='png': raw=run(['/usr/bin/qrencode','-t','PNG','-o','-'],raw)
            return {'ok':True,'base64':base64.b64encode(raw).decode()}
        if route=='/api/display-name':
            path=self.model.dir/'settings.json'
            settings,current=display_settings(path)
            if method=='GET':return {'ok':True,'display_name':current}
            if set(b)!={'display_name','confirm'} or b['confirm'] is not True:
                raise Refused('Cần xác nhận đổi tên hiển thị.')
            chosen=normalized_display_name(b['display_name'])
            if chosen!=current:
                # Single broker event loop; atomic root-only write preserves all other keys.
                put(path,{**settings,'display_name':chosen})
            return {'ok':True,'result':{'display_name':chosen}}
        if route=='/api/telegram/status':
            return defer(self,lambda:{'ok':True,'telegram':self.telegram_setup.status()})
        if route=='/api/telegram/control':
            return defer(self,lambda:{'ok':True,'result':self.telegram_setup.control(b)},'telegram.'+str(b.get('action')))
        if route in ACTIONS:
            action=ACTIONS[route]
            if self.wireguard_only and action in CONFIRMED_WG_ACTIONS and b.get('confirm') is not True:
                raise Denied('confirmation required')
            return {'ok':True,'result':self.model.mutate(action,b,peer)}
        if route=='/api/client/config':
            if set(b) not in ({'name'},{'name','export_id'},{'name','export_id','format'}) or ('export_id' in b and (type(b['export_id']) is not str or not re.fullmatch(r'[0-9a-f]{64}',b['export_id']))):
                raise Refused('Yêu cầu cấu hình không hợp lệ.')
            info=profile_export_info(self.model,b['name'],b.get('export_id'))
            if 'format' in b:
                if b['format']!='text' or info['local_key']:raise Refused('Không có file cấu hình để tải.')
                return {'ok':True,'result':{'name':info['name'],'export_id':info['export_id'],'text':self.model.config(info['name'])}}
            self.model.record('profile.access')
            return {'ok':True,'result':info}
        if route=='/api/recovery/preview':
            item=get(self.model.db)['deleted'].get(b.get('file'))
            if item is None: raise Refused('Không tìm thấy bản phục hồi.')
            return {'ok':True,'result':{'file':b['file'],'name_guess':'restored-client','config':'Khôi phục chính sách route HOME+/Full Tunnel bằng khóa và IP mới. Bản đã xóa hoặc rotate vẫn lưu root-only; không kích hoạt lại. Sau khi tạo, tải .conf hoặc quét QR mới và nhập vào WireGuard.'}}
        if route=='/api/account/list': return {'ok':True,'accounts':self.auth.account_list()}
        if route in {'/api/account/viewer','/api/account/password','/api/account/manage','/api/account/revoke','/api/backup/export','/api/backup/rehearsal-encrypted'}:
            self.auth.reauth(peer,host,token,b.get('current_password'),confirm=b.get('confirm') is True)
            if route=='/api/account/viewer':
                self.auth.add_viewer(b.get('username'),b.get('password')); action='account.viewer.create'
            elif route=='/api/account/password':
                self.auth.change_admin(b.get('password')); action='account.admin.password'
            elif route=='/api/account/manage':
                if b.get('confirm') is not True: raise Refused('Cần xác nhận thao tác.')
                op=b.get('action')
                if op not in ('enable','disable','reset','delete'): raise Refused('Thao tác không hợp lệ.')
                self.auth.manage_viewer(op,b.get('username'),b.get('password')); action='account.viewer.'+op
            elif route=='/api/account/revoke':
                n=b.get('username')
                if b.get('confirm') is not True or not isinstance(n,str) or n not in self.auth.accounts: raise Refused('Cần xác nhận tài khoản.')
                self.auth.revoke_confirmed(n); action='account.session.revoke'
            elif route=='/api/backup/export':
                if (self.auth.matches_admin_password(b.get('passphrase')) if self.wireguard_only else b.get('passphrase')==b.get('current_password')): raise Refused('Dùng passphrase backup khác mật khẩu Dashboard.')
                return defer(self,lambda:{'ok':True,'result':self.export_store().issue(b.get('file'),b.get('passphrase'),token)},'backup.export.encrypted')
            else:
                return defer(self,lambda:{'ok':True,'result':self.export_store().rehearsal(b.get('id'),token,b.get('sha256'),b.get('passphrase'))},'backup.rehearsal.encrypted')
            # Auth event committed atomically with account state (not peer DB).
            return {'ok':True}
        if route=='/api/system/info':
            d=metrics(); d['data']=getattr(self,'traffic',d['data']); return d
        if route=='/api/e5/state':
            h=self.health(); i=self.intelligence(peer)
            # The clean installer has no legacy E5 state/safe-apply. This adapter reports only
            # verified Agent/server evidence. Missing legacy diagnostics are not a VPN fault.
            status=i['status'] if i['status'] in ('PASS','FAIL','CHECK','UNKNOWN') else 'UNKNOWN'
            if not h['fresh']: status='UNKNOWN'
            outcome='READY' if status=='PASS' else 'CHECK_WARNINGS' if status in ('FAIL','CHECK') else 'NOT_VERIFIED'
            return dict(ok=True,status=status,outcome=outcome,decision='DIAGNOSTIC_ONLY',system='SYSTEM_PASS' if status=='PASS' else 'NEEDS_REVIEW' if status in ('FAIL','CHECK') else 'NOT_VERIFIED',doctor_status='READ_ONLY',legacy_e5_available=False,fresh=h['fresh'],sample_time=h['time'],title=i['title'],reason=i['reason'],action=i['action'],details=i['details'],dashboard={'vpn_ok':None,'local_ok':h['ok']},backup_guard={'pass':self.backup_summary()['status']=='PASS'},endpoint={},time=h['time']*1000,**({'telegram':{'uses_final_agent':self.telegram}} if role!='viewer' else {}))
        if route=='/api/vpnmax/dashboard/status':
            health=self.backup_summary()
            if role=='viewer':
                return {'ok':True,'observed_at':int(time.time()),'job':{'state':'idle'},'latest_backup':None,'backup_health':{k:health[k] for k in ('status','evidence')},'backups':[]}
            n=health.get('latest','')
            return {'ok':True,'observed_at':int(time.time()),'job':self.jobs.status() if getattr(self,'jobs',None) else {'state':'idle'},'latest_backup':{'path':n} if n else None,'backup_health':health,'backups':self.backup.archives(),'export_latest':self.export_store().latest(token)}
        if route in ('/api/vpnmax/dashboard/run','/api/agent/control'):
            act=b.get('action')
            if self.wireguard_only and act=='restore-rehearsal' and b.get('confirm') is not True:
                raise Denied('confirmation required')
            if act in ('backup-now','backup_now'):
                return defer(self,lambda:{'ok':True,'result':{'backup':self.backup.create()}},'backup.create')
            elif act in ('verify-backup','restore-rehearsal'):
                task=self.backup.verify if act=='verify-backup' else self.backup.rehearsal
                return defer(self,lambda:{'ok':True,'result':task(b.get('file') or self.backup.latest())},'backup.verify' if act=='verify-backup' else 'backup.rehearsal')
            elif act=='run_once':
                summary=self.state_safe()['summary']
                def run_agent():
                    run(['/usr/bin/systemctl','start','golden-clean-agent.service'])
                    return {'ok':True,'result':{'health':self.health(),'summary':summary}}
                return defer(self,run_agent)
            elif act in ('status','hygiene'): result={'health':self.health(),'summary':self.model.state()['summary']}
            elif act=='test_telegram' and self.telegram:
                # Existing v1.2 notifier: fixed health-only payload.
                def test_bot():
                    run(['/usr/bin/systemctl','start','golden-clean-telegram.service'])
                    return {'ok':True,'result':{'status':'Đã kiểm tra Telegram.'}}
                return defer(self,test_bot,"telegram.test")
            elif act=='repair-safe':
                result=self.repair_diagnostics(); result['intelligence']=self.intelligence(peer)
            else: raise Refused('Tính năng chưa bật hoặc thao tác không được phép.')
            return {'ok':True,'result':result}
        observed=int(time.time()); state=self.state_safe()
        if route in ('/api/state','/api/studio/state'):
            # Use the validated request peer, not the busiest profile or a client-supplied mode.
            matches=[r for r in state['peers'] if peer and r.get('ip')==peer and r.get('managed') is True]
            state['view_mode']=None
            if not state.get('unavailable') and len(matches)==1:
                r=matches[0]
                clients=[c for c in state['devices'] if c.get('public_key')==r.get('public_key') and c.get('ip')==peer]
                if len(clients)==1 and not any(clients[0].get(k) for k in ('disabled','exposed','expired')) and r.get('mode') in ('split','full') and clients[0].get('mode')==r['mode']:
                    state['view_mode']=r['mode']
            state['health']=self.health(); state['intelligence']=interpret(state['health'],state,self.backup_summary(),peer); state['observed_at']=observed; state['telegram_enabled']=self.telegram; state['access_mode']='WG_ONLY' if self.wireguard_only else 'PASSWORD_FALLBACK'; return self.viewer_state(state) if role=='viewer' else state
        if route=='/api/device-manager/final': return {'ok':True,'peers':(self.viewer_state(state) if role=='viewer' else state)['peers'],'summary':state['summary'],'profile_activity':state.get('profile_activity')}
        if route=='/api/agent/events':
            events=self.viewer_audit(state['audit']) if role=='viewer' else state['audit']
            return {'ok':True,'events':[{'severity':'info','kind':e['action'],'title':'VPN','time':e['time'],'detail':e.get('detail','Đã ghi nhận thao tác.')} for e in events[:20]][::-1]}
        if route=='/api/agent/state':
            h=self.health(); peers=self.viewer_state(state)['peers'] if role=='viewer' else state['peers']; s=dict(state['summary']); s.update(sleeping=sum(r['status']=='RECENT' for r in peers),stale=sum(r['status']=='STALE' for r in peers),never=sum(r['status']=='NEVER' for r in peers),traffic_total_h=f'{sum(r["rx"]+r["tx"] for r in peers)/1048576:.1f} MiB')
            recs=[{'level':'warning','title':r['name'],'detail':', '.join(r['reasons']),'action':'Xem Security Center'} for r in peers if r['risk_level'] in ('HIGH','WATCH')]
            return {'ok':True,'profile_activity':state.get('profile_activity'),'intelligence':self.intelligence(peer,state),'service':{'ok':h['fresh'],'active':'fresh' if h['fresh'] else 'unknown'},'agent':{'firewall_scope':'IPv4/IPv6 iptables compatibility snapshots: filter, nat, raw, mangle, security, all chains and policies. Native nftables, cloud ACLs and other kernel hooks excluded.','safe_mode':True,'updated_at':h['time'],'summary':s,'health':{'score':round(100*sum(h['checks'].values())/len(h['checks'])) if h['checks'] else 0,'level':'good' if h['ok'] else 'check'},'peers':[{k:r[k] for k in ('name','status','risk','last_seen','total_h')} for r in peers],'recommendations':recs}}
        raise Refused('Thao tác không được phép.')

def exchange(sock,obj):
    buf=json.dumps(obj,ensure_ascii=False).encode()
    if len(buf)>4*1024*1024: raise Refused('Dữ liệu vượt giới hạn.')
    sock.sendall(struct.pack('!I',len(buf))+buf)
def receive(sock,limit=65536):
    def exact(n):
        b=bytearray()
        while len(b)<n:
            part=sock.recv(n-len(b))
            if not part: raise EOFError
            b+=part
        return bytes(b)
    size=struct.unpack('!I',exact(4))[0]
    if size>limit: raise Refused('Dữ liệu vượt giới hạn.')
    return json.loads(exact(size))
def rpc(obj,timeout=45):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(timeout); s.connect(SOCK); exchange(s,obj); return receive(s,4*1024*1024)
TG_SOCK='\0golden-max-telegram-devices-v1'
TG_PAIR=ROOT/'telegram-devices-owner.json'
TG_CREDENTIAL=Path('/var/lib/golden-ops-private/bot.json')
def tg_pair(enable):
    if os.geteuid()!=0:raise Denied('forbidden')
    if not enable:
        TG_PAIR.unlink(missing_ok=True)
        return
    chat=get(TG_CREDENTIAL).get('chat')
    if type(chat)!=int or not 0<chat<2**53:raise Denied('Bot riêng chưa được ghép.')
    put(TG_PAIR,{'chat':chat})

def profile_export_info(model,n,expected=None):
    """Metadata only; never return secrets or a raw configuration."""
    n=name(n)
    if model.journal.exists() or model.journal.is_symlink():raise Refused('Có giao dịch thiết bị chưa hoàn tất. Làm mới rồi xác nhận lại.')
    c=get(model.db)['clients'].get(n)
    if not c or c.get('active') is not True or c.get('exposed') is not False or (c.get('expires') and c['expires']<=int(time.time())):
        raise Refused('Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.')
    pub,peer=model.identity(c)
    ident=hashlib.sha256(('golden-device-v1:'+pub).encode()).hexdigest()
    if pub!=c['pub'] or model.check(model.readconf()).get(pub)!=peer or (expected is not None and (type(expected)!=str or not hmac.compare_digest(ident,expected))):
        raise Refused('Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.')
    i,rows=parse(c['profile']); x=rows[0]; local=c.get('client_key') is True
    return {'name':n,'export_id':ident,'local_key':local,
            'device_public_key':pub,'server_public_key':key(x['PublicKey']),
            'address':i['Address'],'dns':i['DNS'],'endpoint':x['Endpoint'],
            'routes':x['AllowedIPs'],'keepalive':int(x['PersistentKeepalive']),
            'conf_url':'' if local else '/client/'+n+'.conf~'+ident,
            'qr_url':'' if local else '/client/'+n+'.png~'+ident}

def tg_device(model,q,peer_uid):
    if peer_uid!=pwd.getpwnam('golden-ops-telegram').pw_uid or peer_uid==0 or upgrade_pending():
        raise Denied('forbidden')
    if type(q)!=dict or set(q)!={'chat','action','args'} or type(q['chat'])!=int or type(q['args'])!=dict:
        raise Denied('forbidden')
    chat=q['chat']
    # Read-only status, independent of write-management pairing. Only the same
    # authorized private chat and DynamicUser may read; all writes still require
    # the existing pairing + intent. Never return the raw model/state response.
    if q['action']=='profile-status':
        if chat<=0 or q['args'] or get(TG_CREDENTIAL).get('chat')!=chat:
            raise Denied('forbidden')
        if model.journal.exists() or model.journal.is_symlink():raise Refused('Chưa xác minh dữ liệu peer.')
        a=model.state()['profile_activity']
        if len(a['profiles'])>228:raise Refused('Danh sách vượt giới hạn an toàn.')
        return {'ok':True,'activity':a}
    if chat<=0 or get(TG_PAIR)!= {'chat':chat} or get(TG_CREDENTIAL).get('chat')!=chat:
        raise Denied('forbidden')
    generation=TG_PAIR.stat().st_ino, TG_PAIR.stat().st_mtime_ns
    if not hasattr(model,'telegram_intents'):model.telegram_intents={}
    intents=model.telegram_intents; now=time.monotonic()
    for token,row in list(intents.items()):
        if now>=row[0] or row[2]!=generation:del intents[token]
    action,b=q['action'],q['args']
    if action=='access' and not b:return {'ok':True}
    def allowed(n,c,d):
        return n not in OWNER_PROFILES and not model.dashboard_grant(n,c) and not d['meta'].get(c['pub'],{}).get('backup')
    def identity(c):
        return hashlib.sha256(('golden-device-v1:'+c['pub']).encode()).hexdigest()
    def current(n):
        model.recovery()
        data=get(model.db);c=data['clients'].get(n)
        if c is None or not allowed(n,c,data):raise Refused('Thiết bị hoặc quyền đã thay đổi. Chọn lại.')
        return c
    if action=='list' and not b:
        model.recovery();data=get(model.db)
        return {'ok':True,'devices':[{'name':n,'id':identity(c),'label':data['meta'].get(c['pub'],{}).get('name',n)} for n,c in sorted(data['clients'].items()) if allowed(n,c,data)]}
    if action=='cancel' and set(b)=={'ticket'} and type(b['ticket'])==str:
        row=intents.get(b['ticket'])
        if row and row[1]==(chat,peer_uid):del intents[b['ticket']]
        return {'ok':True}
    if action in ('prepare-create','prepare-export-create','prepare-revoke'):
        if action=='prepare-export-create' and set(b)=={'name','mode'}:
            n=name(b['name']);mode=b['mode']
            if n in OWNER_PROFILES or mode not in ('split','full'):
                raise Refused('Tên dành riêng hoặc chế độ không hợp lệ.')
            args={'name':n,'mode':mode,'expiry':'forever'};op='create'
        elif action=='prepare-create' and set(b)=={'name','mode','public_key'}:
            n=name(b['name']);mode=b['mode'];pub=key(b['public_key'])
            if n in OWNER_PROFILES or mode not in ('split','full'):raise Refused('Tên dành riêng hoặc chế độ không hợp lệ.')
            args={'name':n,'mode':mode,'public_key':pub};op='telegram-create'
        elif action=='prepare-revoke' and set(b)=={'name','id'} and type(b['id'])==str:
            n=name(b['name']);c=current(n)
            if identity(c)!=b['id']:raise Refused('Thiết bị đã thay đổi. Chọn lại.')
            args={'name':n,'expected_public_key':c['pub']};op='telegram-delete'
        else:raise Denied('forbidden')
        for token,row in list(intents.items()):
            if row[1]==(chat,peer_uid):del intents[token]
        token=secrets.token_urlsafe(24)
        intents[token]=(now+120,(chat,peer_uid),generation,op,args)
        return {'ok':True,'ticket':token}
    if action=='commit' and set(b)=={'ticket'} and type(b['ticket'])==str:
        row=intents.get(b['ticket'])
        if not row or row[1]!=(chat,peer_uid):raise Refused('Xác nhận đã hết hạn. Chọn lại.')
        del intents[b['ticket']]
        _,_,_,op,args=row
        if op=='telegram-delete' and current(args['name'])['pub']!=args['expected_public_key']:
            raise Refused('Thiết bị đã thay đổi. Chọn lại.')
        result=model.mutate(op,args)
        if op=='create':
            # Reuse the normal profile transaction (fresh private key + PSK,
            # unique/retired IP checks, no dashboard grant). Return only public
            # metadata and an identity-bound navigation reference, never config.
            info=profile_export_info(model,args['name'])
            return {'ok':True,'name':info['name'],'export_id':info['export_id'],
                    'parameters':{'address':info['address'],'dns':info['dns'],'server':info['server_public_key'],
                                  'endpoint':info['endpoint'],'routes':info['routes'],'keepalive':info['keepalive']},
                    'device_public_key':info['device_public_key']}
        return {'ok':True,'name':args['name'],**result}
    raise Denied('forbidden')

def doctor_activity(model,q,peer_uid):
    """Aggregates from the same resident model as Dashboard; never return profile identifiers."""
    if peer_uid!=0 or q!={'method':'DOCTOR_ACTIVITY'} or upgrade_pending():
        raise Denied('forbidden')
    if model.journal.exists() or model.journal.is_symlink():
        raise Refused('Chưa xác minh dữ liệu peer.')
    state=model.state()
    a=state['profile_activity']; rows=state['peers']
    if upgrade_pending() or model.journal.exists() or model.journal.is_symlink():
        raise Refused('Chưa xác minh dữ liệu peer.')
    ages=[p['handshake_age'] for p in rows]
    if any(v is not None and (type(v) is not int or v<0) for v in ages):
        raise Refused('Chưa xác minh dữ liệu peer.')
    return {'ok':True,'activity':{'sample_time':a['sample_time'],'window':a['window'],
            'configured':a['configured'],'recent':a['recent'],'unknown':a['unknown'],
            'handshake_peers':len(rows),'handshake_5m':sum(v is not None and v<=300 for v in ages)}}

def serve():
    settings=get(ROOT/'settings.json'); model=Model(ROOT,Path('/etc/wireguard/wg0.conf'),WG(),settings['endpoint'])
    if upgrade_pending():
        if model.journal.exists(): raise Refused('Có giao dịch peer đang chờ.')
    else: model.recovery()
    model.check(model.readconf())
    api=API(Auth(ROOT/'auth.json'),model,Backups(Path('/var/lib/golden-clean/backups'),lambda:collect_live(model)),telegram=settings['telegram'],wireguard_only=wireguard_only_mode(settings))
    api.export_store()
    api.jobs=Jobs()
    api.tg_jobs=Jobs()
    api.tg_jobs.submit(None,lambda:api.telegram_setup.recover_pending() or {},internal=True)
    uid=pwd.getpwnam('golden-max-web').pw_uid; gid=pwd.getpwnam('golden-max-web').pw_gid
    # RuntimeDirectory supplied by systemd, root owned and not web-writable.
    with socket.socket(socket.AF_UNIX) as s, socket.socket(socket.AF_UNIX) as tg:
        tg.bind(TG_SOCK);tg.listen(4)
        try: os.unlink(SOCK)
        except FileNotFoundError: pass
        s.bind(SOCK); os.chown(SOCK,0,gid); os.chmod(SOCK,0o660); s.listen(8); s.settimeout(1)
        last=0; last_activity=0
        while True:
            for lane in (api.jobs,api.tg_jobs):
                lane.poll(model);lane.prune()
            if time.monotonic()-last>30:
                last=time.monotonic()
                try:
                    if not upgrade_pending(): model.mutate('expire',{})
                except Exception: pass
                if not api.tg_jobs.active:
                    api.tg_jobs.submit(None,lambda:api.telegram_setup.recover_pending() or {},internal=True)
                if not api.jobs.active:
                    def maintenance():
                        if api.exports is not None:api.exports.clean()
                        return {}
                    api.jobs.submit(None,maintenance,internal=True)
                try: api.traffic=sample(ROOT/'traffic.json',settings['wan'])
                except Exception: api.traffic={'status':'UNKNOWN'}
            if time.monotonic()-last_activity>=5:
                last_activity=time.monotonic()
                try:
                    if not upgrade_pending(): model.sample_activity()
                except Exception: pass
            ready,_,_=select.select([s,tg],[],[],0.1 if api.jobs.active or api.tg_jobs.active else 1)
            if not ready:continue
            entry=ready[0];c,_=entry.accept()
            with c:
                c.settimeout(3)
                try:
                    _,peer_uid,_=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                    if entry is tg:
                        if peer_uid==0 or peer_uid!=pwd.getpwnam('golden-ops-telegram').pw_uid:raise Denied('forbidden')
                        exchange(c,tg_device(model,receive(c,4096),peer_uid));continue
                    if peer_uid not in (0,uid): raise Denied('forbidden')
                    q=receive(c)
                    if q.get('method')=='HEALTH': result=api.health()
                    elif q.get('method')=='DOCTOR_ACTIVITY': result=doctor_activity(model,q,peer_uid)
                    elif peer_uid==0 and q.get('method')=='BACKUP':
                        if upgrade_pending(): raise Refused('Đang kiểm tra nâng cấp.')
                        api.jobs.submit(c,lambda:{'ok':True,'backup':api.backup.create()},'backup.scheduled')
                        continue
                    else:
                        api.connection=c
                        result=api.response(**q)
                    if result is not None:exchange(c,result)
                except (Denied,Refused) as e:
                    try: exchange(c,{'ok':False,'error':str(e) if isinstance(e,Refused) else 'Không có quyền hoặc phiên hết hạn.'})
                    except Exception: pass
                except Exception:
                    try: exchange(c,{'ok':False,'error':'Chưa thực hiện được. Kiểm tra trạng thái; không tự ghi đè.'})
                    except Exception: pass
if __name__=='__main__':
    os.umask(0o077)
    try:
        if sys.argv[1:]==['backup']:
            if not rpc({'method':'BACKUP'},timeout=180).get('ok'): raise Refused('Backup chưa đạt.')
        elif sys.argv[1:] in (['telegram-devices','on'],['telegram-devices','off']):
            tg_pair(sys.argv[-1]=='on');print('TELEGRAM_DEVICES_'+sys.argv[-1].upper())
        elif not sys.argv[1:]: serve()
        else: raise Refused('Thao tác không được phép.')
    except Exception: sys.exit('Golden VPN: broker hoặc backup chưa đạt.')
