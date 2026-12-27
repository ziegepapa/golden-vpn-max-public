"""Transactional WireGuard peer model, constrained to v1.2's address plan.
No subprocess is executed by importing this module. Root-only DB holds profile secrets.
"""
import base64, copy, hashlib, ipaddress, re, secrets, time, subprocess, os
from pathlib import Path
from safeio import get,put,read,write,remove
NET=ipaddress.ip_network('10.66.66.0/24')
V6=ipaddress.ip_network('fd66:66:66::/64')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}\Z')
ENDPOINT=re.compile(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}\Z')
EXP={'forever':0,'1d':86400,'7d':604800,'30d':2592000,'90d':7776000}
OWNER_PROFILES={'HOME+':'10.66.66.7/32','Full-Tunnel':'10.66.66.8/32'}
OWNER_DIR=Path('/var/lib/golden-clean/clients')
LIVE_WINDOW=60
ACTIVITY_SAMPLE_INTERVAL=5
class Refused(Exception): pass

def activity_state(known, age, hs):
    """Server-observed activity, not client availability; 60 seconds inclusive."""
    if known is not True: return 'UNKNOWN'
    if type(age) is int and age >= 0:
        return 'ACTIVE' if age <= LIVE_WINDOW else 'IDLE'
    return 'NEVER' if hs == 0 else 'UNKNOWN'

def public_profile_label(value):
    # Same privacy policy as Telegram snapshot. Unmanaged names may contain IPs.
    if type(value) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_+-]{0,23}',value) and not re.search(r'(?i)token|secret|password|privatekey|endpoint|[0-9]{6}',value):
        return value
    return 'Profile ẩn'

def profile_activity(clients,peers,now):
    """One canonical, allowlisted managed-profile view for Dash and Telegram.
    Disabled profiles count in the denominator; unmanaged peers are separate.
    No IPs, endpoints, configuration, tokens, or WireGuard keys in this view.
    """
    by_key={p['public_key']:p for p in peers}
    rows=[]
    for c in clients:
        p=by_key.get(c['public_key'])
        state='EXPOSED' if c['exposed'] else 'EXPIRED' if c['expired'] else 'DISABLED' if c['disabled'] else p['activity_state'] if p else 'UNKNOWN'
        at=p['last_activity_at'] if p and state in ('ACTIVE','IDLE') else None
        rows.append({'id':hashlib.sha256(('golden-polish-profile:'+c['public_key']).encode()).hexdigest(),
                     'label':public_profile_label(c['display_name']), 'mode':c['mode'],
                     'state':state, 'at':at})
    rows.sort(key=lambda r:(r['state']!='ACTIVE',-(r['at'] or 0),r['id']))
    return {'sample_time':now,'window':LIVE_WINDOW,'configured':len(rows),
            'recent':sum(r['state']=='ACTIVE' for r in rows),
            'unknown':sum(r['state']=='UNKNOWN' for r in rows),
            'unmanaged':sum(not p['managed'] for p in peers),'profiles':rows}


# This is a review priority, never a probability or confirmation of compromise.
UNMANAGED_POINTS = 35
MUTE_DISCOUNT = 20
HIGH_AT = UNMANAGED_POINTS
WATCH_AT = 25

def peer_priority(managed, muted):
    score = max(0, (0 if managed else UNMANAGED_POINTS) - (MUTE_DISCOUNT if muted else 0))
    return score, ('HIGH' if score >= HIGH_AT else 'WATCH' if score >= WATCH_AT else 'LOW')


def name(v):
    if not isinstance(v,str) or not NAME.fullmatch(v) or '..' in v: raise Refused('Tên chỉ dùng chữ, số, dấu + - _ .')
    return v
def key(v):
    if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9+/]{43}=',v): raise Refused('Khóa không hợp lệ.')
    try: raw=base64.b64decode(v,validate=True)
    except ValueError: raise Refused('Khóa không hợp lệ.') from None
    if len(raw)!=32 or not any(raw) or base64.b64encode(raw).decode()!=v: raise Refused('Khóa không hợp lệ.')
    return v
def parse(raw):
    parts=[]; section=None
    for line in raw.splitlines():
        l=line.partition('#')[0].strip()
        if not l: continue
        if l in ('[Interface]','[Peer]'):
            section={}; parts.append((l,section)); continue
        if section is None or '=' not in l: raise Refused('Cấu hình VPN khác chuẩn.')
        k,v=map(str.strip,l.split('=',1))
        if k in section: raise Refused('Cấu hình VPN có trường trùng.')
        section[k]=v
    if not parts or parts[0][0]!='[Interface]' or any(s!='[Peer]' for s,_ in parts[1:]): raise Refused('Cấu hình VPN khác chuẩn.')
    return parts[0][1],[v for _,v in parts[1:]]
def ipset(s):
    try:
        nets=[ipaddress.ip_network(x.strip()) for x in s.split(',')]
        if len(nets) not in (1,2) or nets[0].version!=4 or nets[0].prefixlen!=32 or nets[0].network_address not in NET or nets[0].network_address in (NET.network_address,NET.broadcast_address,NET.network_address+1): raise ValueError
        if len(nets)==2 and (nets[1].version!=6 or nets[1].prefixlen!=128 or nets[1].network_address not in V6 or int(nets[1].network_address)-int(V6.network_address)!=int(str(int(nets[0].network_address)-int(NET.network_address)),16)): raise ValueError
        return tuple(map(str,nets))
    except (ValueError,TypeError,AttributeError): raise Refused('Địa chỉ VPN ngoài chuẩn v1.2.') from None
def peer_map(raw,live=False):
    iface, peers=parse(raw)
    if not live and (set(iface)!={'PrivateKey','Address','ListenPort'} or iface['Address']!='10.66.66.1/24, fd66:66:66::1/64' or iface['ListenPort']!='51820'):
        raise Refused('Máy dùng cấu hình WireGuard khác chuẩn v1.2.')
    found={}; used=set()
    for p in peers:
        permitted={'PublicKey','PresharedKey','AllowedIPs','Endpoint','PersistentKeepalive'} if live else {'PublicKey','PresharedKey','AllowedIPs'}
        if set(p)-permitted or not {'PublicKey','AllowedIPs'}<=set(p): raise Refused('Peer ngoài chuẩn.')
        pub=key(p['PublicKey']); ips=ipset(p['AllowedIPs']); psk=key(p['PresharedKey']) if 'PresharedKey' in p else ''
        if pub in found or used.intersection(ips): raise Refused('Peer hoặc IP trùng.')
        used.update(ips); found[pub]={'ips':ips,'psk':psk}
    return iface,found
def render(raw, peers):
    # Preserve the interface section verbatim. Existing peer-only comments are not semantic.
    head=re.split(r'(?m)^\s*\[Peer\]\s*$',raw,maxsplit=1)[0].rstrip()
    # Do not retain a stale name comment at the end of interface section.
    head=re.sub(r'(?m)\n# [^\n]*$','',head).rstrip()
    return head+'\n'+''.join('\n[Peer]\nPublicKey = '+p+'\n'+('PresharedKey = '+x['psk']+'\n' if x['psk'] else '')+'AllowedIPs = '+', '.join(x['ips'])+'\n' for p,x in peers.items())
def stripped(raw):
    i,p=peer_map(raw); return '[Interface]\nPrivateKey = '+i['PrivateKey']+'\nListenPort = '+i['ListenPort']+'\n'+''.join('\n[Peer]\nPublicKey = '+k+'\n'+('PresharedKey = '+v['psk']+'\n' if v['psk'] else '')+'AllowedIPs = '+', '.join(v['ips'])+'\n' for k,v in p.items())

def run(argv,raw=None,fd=()):
    r=subprocess.run(argv,input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=12,pass_fds=fd,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    if r.returncode: raise Refused('Thao tác hệ thống chưa thành công.')
    return r.stdout
class WG:
    def pub(self,private):
        private=key(private)
        ident=hashlib.sha256(private.encode()).digest()
        cache=self.__dict__.setdefault('_public_keys',{})
        if ident not in cache:
            pub=key(run(['/usr/bin/wg','pubkey'],(private+'\n').encode()).decode().strip())
            if len(cache)>=256:cache.pop(next(iter(cache)))
            cache[ident]=pub
        return cache[ident]
    def gen(self): return key(run(['/usr/bin/wg','genkey']).decode().strip())
    def psk(self): return key(run(['/usr/bin/wg','genpsk']).decode().strip())
    def get(self): return run(['/usr/bin/wg','showconf','wg0']).decode()
    def apply(self,raw):
        self.__dict__.pop('_sample',None)
        fd=os.memfd_create('golden-wg',os.MFD_CLOEXEC)
        try:
            os.write(fd,raw.encode()); os.lseek(fd,0,os.SEEK_SET)
            run(['/usr/bin/wg','syncconf','wg0','/proc/self/fd/'+str(fd)],fd=(fd,))
        finally: os.close(fd)
    def stats(self):
        now=time.monotonic()
        if hasattr(self,'_sample') and now-self._sample[0]<3:return self._sample[1]
        rows={}
        for line in run(['/usr/bin/wg','show','wg0','dump']).decode().splitlines()[1:]:
            p=line.split('\t')
            if len(p)!=8: raise Refused('Không đọc được peer.')
            # Never keep dump private key or PSK in response.
            rows[key(p[0])]={'endpoint':'' if p[2]=='(none)' else p[2], 'hs':int(p[4]),'rx':int(p[5]),'tx':int(p[6])}
        self._sample=(now,rows)
        return rows

class Model:
    def __init__(self,dir,conf,wg,endpoint):
        self.dir=Path(dir); self.conf=Path(conf); self.wg=wg
        if not isinstance(endpoint,str) or not ENDPOINT.fullmatch(endpoint) or '..' in endpoint: raise Refused('Endpoint chưa hợp lệ.')
        self.endpoint=endpoint; self.db=self.dir/'devices.json'; self.journal=self.dir/'peer-journal.json'; self._activity={}
    def readconf(self): return read(self.conf).decode()
    def check(self,raw):
        i,p=peer_map(raw); live,lp=peer_map(self.wg.get(),True)
        if live.get('PrivateKey')!=i['PrivateKey'] or live.get('ListenPort')!=i['ListenPort'] or lp!=p: raise Refused('Cấu hình file và peer đang chạy khác nhau. Không ghi đè.')
        return p
    def profile(self,config):
        i,p=parse(config)
        if len(p)!=1 or set(i)!={'PrivateKey','Address','DNS'} or set(p[0])!={'PublicKey','PresharedKey','Endpoint','AllowedIPs','PersistentKeepalive'}: raise Refused('Profile ngoài chuẩn.')
        x=p[0]; ips=ipset(i['Address']); pub=self.wg.pub(i['PrivateKey']); key(x['PresharedKey'])
        if x['PublicKey']!=self.wg.pub(peer_map(self.readconf())[0]['PrivateKey']) or x['Endpoint']!=self.endpoint+':51820' or i['DNS']!='10.66.66.1' or x['PersistentKeepalive']!='25': raise Refused('Profile không thuộc VPN này.')
        if x['AllowedIPs'] not in ('10.66.66.0/24','0.0.0.0/0, ::/0') or (len(ips)==2)!=(x['AllowedIPs'].startswith('0.')): raise Refused('Profile ngoài chuẩn.')
        return pub,{'ips':ips,'psk':x['PresharedKey']}
    def identity(self,c):
        if c.get('client_key') is not True:
            return self.profile(c['profile'])
        i,p=parse(c['profile'])
        pub=key(c['pub'])
        if len(p)!=1 or set(i)!={'Address','DNS'} or i['DNS']!='10.66.66.1' or c.get('dashboard_admin') is not False:
            raise Refused('Profile khóa cục bộ ngoài chuẩn.')
        ips=ipset(i['Address'])
        expected=self.client_parameters(ips)
        if c['profile']!=expected['template']:
            raise Refused('Thông số thiết bị đã thay đổi.')
        return pub,{'ips':ips,'psk':''}
    def client_parameters(self,ips):
        full=len(ips)==2
        fields={'address':', '.join(ips),'dns':'10.66.66.1','server':self.wg.pub(peer_map(self.readconf())[0]['PrivateKey']),
                'endpoint':self.endpoint+':51820','routes':'0.0.0.0/0, ::/0' if full else '10.66.66.0/24','keepalive':25}
        fields['template']=('[Interface]\nAddress = {address}\nDNS = {dns}\n\n[Peer]\nPublicKey = {server}\n'
                            'Endpoint = {endpoint}\nAllowedIPs = {routes}\nPersistentKeepalive = {keepalive}\n').format(**fields)
        return fields
    def initialize(self,profiles):
        raw=self.readconf(); peers=self.check(raw)
        if self.db.exists(): return
        d={'clients':{},'meta':{},'deleted':{},'audit':[]}
        for n,config in profiles.items():
            n=name(n); pub,p=self.profile(config)
            if peers.get(pub)!=p: raise Refused('Profile hiện tại không khớp WireGuard.')
            d['clients'][n]={'profile':config,'pub':pub,'active':True,'exposed':False,'expires':0,'dashboard_admin':n in OWNER_PROFILES}
        put(self.db,d)
    def audit(self,d,act):
        # not user input, no names/keys, no command output
        d['audit']=(d['audit']+[{'time':time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),'action':act,'target':'VPN','severity':'info','remote':'admin','detail':'Đã kiểm tra / ghi nhận'}])[-120:]
    def recovery(self):
        try: j=get(self.journal)
        except FileNotFoundError: return
        current=self.readconf()
        if current not in (j['old'],j['new']): raise Refused('Có thay đổi ngoài giao dịch; cần kiểm tra thủ công.')
        li,lp=peer_map(self.wg.get(),True); oi,op=peer_map(j['old']); ni,np=peer_map(j['new'])
        if li.get('PrivateKey')!=oi['PrivateKey'] or li.get('ListenPort')!=oi['ListenPort'] or any(k not in op and k not in np or v not in (op.get(k),np.get(k)) for k,v in lp.items()): raise Refused('Live peer thay đổi ngoài giao dịch.')
        # Roll back, never guess commit. On reboot live config may be old or new.
        self.wg.apply(j['old_live']); self.check(j['old'])
        write(self.conf,j['old'].encode()); put(self.db,j['db']); remove(self.journal)
    def commit(self,old,new,before,after,revoking=False):
        self.check(old)
        if revoking and get(self.db)!=before: raise Refused('Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.')
        if old==new:
            put(self.db,after); return
        peer_map(new)
        old_live=self.wg.get()
        put(self.journal,{'old':old,'new':new,'old_live':old_live,'db':before})
        try:
            self.wg.apply(stripped(new)); self.check(new)
            if self.readconf()!=old: raise Refused('File VPN thay đổi bên ngoài.')
            write(self.conf,new.encode()); put(self.db,after); remove(self.journal)
        except BaseException:
            self.recovery(); raise
    def build(self,ip,mode):
        if mode not in ('split','full'): raise Refused('Chọn HOME+ hoặc Full Tunnel.')
        priv=self.wg.gen(); pub=self.wg.pub(priv); psk=self.wg.psk(); i=int(ip.split('.')[-1])
        ips=ip+'/32'+(f', fd66:66:66::{i}/128' if mode=='full' else '')
        raw=f'[Interface]\nPrivateKey = {priv}\nAddress = {ips}\nDNS = 10.66.66.1\n\n[Peer]\nPublicKey = {self.wg.pub(peer_map(self.readconf())[0]["PrivateKey"])}\nPresharedKey = {psk}\nEndpoint = {self.endpoint}:51820\nAllowedIPs = '+('0.0.0.0/0, ::/0' if mode=='full' else '10.66.66.0/24')+'\nPersistentKeepalive = 25\n'
        return {'profile':raw,'pub':pub,'active':True,'exposed':False,'expires':0,'dashboard_admin':False}
    def mutate(self,op,b,actor=''):
        self.recovery(); raw=self.readconf(); peers=self.check(raw); before=get(self.db); d=copy.deepcopy(before); cs=d['clients']; now=int(time.time())
        def label_taken(label,except_pub=None):
            return any(c['pub']!=except_pub and label.casefold() in
                       (n.casefold(),d['meta'].get(c['pub'],{}).get('name',n).casefold())
                       for n,c in cs.items())
        def protected(pub,offline_only=False):
            row=self.wg.stats().get(pub,{})
            if d['meta'].get(pub,{}).get('backup') or (offline_only and row.get('hs') and now-row['hs']<=86400): raise Refused('Thiết bị đang hoạt động hoặc được đánh dấu dự phòng; không xóa/đổi khóa.')
            if actor and pub in peers and actor+'/32' in peers[pub]['ips']: raise Refused('Không vô hiệu hóa thiết bị đang quản trị.')
        def free(p):
            if any(set(p['ips'])&set(x['ips']) for x in peers.values()): raise Refused('IP đã được sử dụng.')
        def retired(value):
            return hashlib.sha256(('golden-retired-v1:'+value).encode()).hexdigest()
        ledger=d.setdefault('retired',{'keys':[],'ips':[]})
        def retire(c):
            for field,values in [('keys',[c['pub']]),('ips',ipset(parse(c['profile'])[0]['Address']))]:
                ledger[field]=sorted(set(ledger[field])|{retired(x) for x in values})
        def occupied_identities():
            # Archived keys and addresses are retired for allocation, including disabled clients.
            # Rotation retires its previous IP; Recovery always allocates another IP.
            used={a for p in peers.values() for a in p['ips']}
            keys=set(peers)
            for c in cs.values():
                used.update(ipset(parse(c['profile'])[0]['Address']))
                keys.add(key(c['pub']))
            for c in d['deleted'].values():
                i,_=parse(c['profile'])
                used.update(ipset(i['Address']))
                keys.add(key(c['pub']) if 'pub' in c else self.wg.pub(i['PrivateKey']))
            keys.add(self.wg.pub(peer_map(raw)[0]['PrivateKey']))
            return used,keys
        def allocate():
            used,_=occupied_identities()
            for i in range(10,255):
                addr=f'10.66.66.{i}'
                if addr+'/32' not in used and retired(addr+'/32') not in ledger['ips']: return addr
            raise Refused('Hết IP chưa từng được lưu trong kho phục hồi. Không dùng lại IP cũ; cần quản trị từ SSH.')
        def new_identity(pub):
            _,keys=occupied_identities()
            if pub in keys or retired(pub) in ledger['keys']: raise Refused('Khóa mới trùng khóa hiện tại hoặc đã thu hồi. Không ghi đè.')
        def archive(c,revoked_name=None):
            retire(c)
            if len(d['deleted'])>=100:return None
            ident=secrets.token_hex(12); d['deleted'][ident]={'profile':c['profile'],'pub':c['pub'],'time':now,'exposed':c['exposed']}
            if revoked_name is not None: d['deleted'][ident]['revoked_name']=revoked_name
            if c.get('client_key') is True: d['deleted'][ident].update(client_key=True,dashboard_admin=False)
            return ident
        if op=='telegram-create':
            n=name(b.get('name')); mode=b.get('mode'); pub=key(b.get('public_key'))
            if n in OWNER_PROFILES or mode not in ('split','full'):
                raise Refused('Tên dành riêng hoặc chế độ không hợp lệ.')
            if n in cs:
                c=cs[n]
                if c.get('client_key') is True and c.get('pub')==pub and c.get('active') is True:
                    _,p=self.identity(c)
                    if peers.get(pub)==p and (len(p['ips'])==2)==(mode=='full'):
                        params=self.client_parameters(p['ips']);del params['template']
                        return {'name':n,'parameters':params}
                raise Refused('Tên đã được dùng.')
            if label_taken(n):raise Refused('Tên hiển thị đã được sử dụng.')
            if len(cs)>=128:raise Refused('Đã đạt giới hạn profile.')
            new_identity(pub); ip=allocate(); i=int(ip.split('.')[-1])
            ips=(ip+'/32',)+( (f'fd66:66:66::{i}/128',) if mode=='full' else ())
            params=self.client_parameters(ips)
            c={'profile':params.pop('template'),'pub':pub,'active':True,'exposed':False,
               'expires':0,'dashboard_admin':False,'client_key':True}
            p={'ips':ips,'psk':''};free(p)
            peers[pub]=p;cs[n]=c
        elif op=='create':
            n=name(b.get('name')); exp=b.get('expiry','forever')
            if label_taken(n) or len(cs)>=128 or exp not in EXP: raise Refused('Tên đã tồn tại hoặc giới hạn profile/thời hạn.')
            c=self.build(allocate(),b.get('mode')); c['expires']=now+EXP[exp] if EXP[exp] else 0
            pub,p=self.profile(c['profile']); free(p)
            new_identity(pub)
            peers[pub]=p; cs[n]=c
        elif op=='restore':
            n=name(b.get('name')); ident=b.get('file')
            if not isinstance(ident,str) or label_taken(n) or ident not in d['deleted'] or len(cs)>=128: raise Refused('Bản phục hồi không hợp lệ hoặc tên trùng.')
            item=d['deleted'][ident]
            # Do not revive revoked/rotated/private keys. Restore settings with a fresh identity, no live overwrite.
            _,oldp=self.identity(item); mode='full' if len(oldp['ips'])==2 else 'split'
            c=self.build(allocate(),mode); pub,p=self.profile(c['profile']); free(p); new_identity(pub); peers[pub]=p; cs[n]=c
        elif op in ('disable','enable','delete','telegram-delete','expose','rotate'):
            n=name(b.get('name')); c=cs.get(n)
            if op in ('delete','telegram-delete') and (c is None or type(b.get('expected_public_key')) is not str or b['expected_public_key']!=c['pub']):
                raise Refused('Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.')
            if c is None: raise Refused('Không tìm thấy client.')
            pub=c['pub']; actual,p=self.identity(c)
            if op in ('delete','telegram-delete') and (actual!=pub or c['active']!=(pub in peers) or (pub in peers and peers[pub]!=p)):
                raise Refused('Thiết bị đã thay đổi. Làm mới rồi xác nhận lại.')
            if op in ('disable','delete','telegram-delete','expose','rotate'): protected(pub)
            if op in ('delete','telegram-delete') and (n in OWNER_PROFILES or self.dashboard_grant(n,c)):
                raise Refused('Không thu hồi profile quản trị.')
            if op=='enable':
                if retired(pub) in ledger['keys'] or c['exposed'] or c['expires'] and c['expires']<=now: raise Refused('Client hết hạn hoặc lộ khóa. Hãy tạo/đổi khóa.')
                if not c['active']: free(p); peers[pub]=p; c['active']=True
            elif op=='rotate':
                archive(c); peers.pop(pub,None); new=self.build(allocate(),'full' if len(p['ips'])==2 else 'split')
                new['expires']=c['expires']; new['dashboard_admin']=self.dashboard_grant(n,c)
                if new['expires'] and new['expires']<=now: raise Refused('Client hết hạn.')
                _,np=self.profile(new['profile']); free(np); new_identity(new['pub']); peers[new['pub']]=np; cs[n]=new; alias=d['meta'].pop(pub,{}).get('name')
                if alias:d['meta'].setdefault(new['pub'],{})['name']=alias
            else:
                peers.pop(pub,None); c['active']=False
                if op=='expose': c['exposed']=True
                if op in ('delete','telegram-delete'): archive(c,d['meta'].get(pub,{}).get('name',n)); del cs[n]; d['meta'].pop(pub,None)
        elif op=='expire':
            for c in cs.values():
                if c['active'] and c['expires'] and c['expires']<=now: peers.pop(c['pub'],None); c['active']=False
            if d==before: return {}
        elif op in ('rename','trust','mute','unmute','mark','peer-delete'):
            pub=key(b.get('public_key',b.get('key')))
            if pub not in peers and not (op=='rename' and any(c['pub']==pub for c in cs.values())): raise Refused('Không tìm thấy peer.')
            m=d['meta'].setdefault(pub,{})
            if op=='rename':
                label=name(b.get('name'))
                # A display alias must not make two managed devices indistinguishable.
                if label_taken(label,pub):raise Refused('Tên hiển thị đã được sử dụng.')
                m['name']=label
            elif op=='trust':
                val=self.wg.stats().get(pub,{}).get('endpoint','')
                if not val: raise Refused('Peer chưa có endpoint.')
                m['trusted']=val
            elif op=='mark':
                if type(b.get('enabled')) is not bool: raise Refused('Giá trị không hợp lệ.')
                m['backup']=b['enabled']
            elif op=='mute':
                durations={'1h':3600,'24h':86400,'forever':-1}
                if b.get('duration') not in durations: raise Refused('Thời hạn không hợp lệ.')
                v=durations[b['duration']]; m['mute']=-1 if v==-1 else now+v
            elif op=='unmute': m.pop('mute',None)
            else:
                if b.get('confirm')!='DELETE' or any(c['pub']==pub for c in cs.values()): raise Refused('Xóa client từ menu quản lý client.')
                protected(pub,offline_only=True); peers.pop(pub); d['meta'].pop(pub,None)
        else: raise Refused('Thao tác không được phép.')
        self.audit(d,op); new=render(raw,peers) if peers!=peer_map(raw)[1] else raw
        self.commit(raw,new,before,d,revoking=True) if op in ('delete','telegram-delete') else self.commit(raw,new,before,d)
        if op=='telegram-create':return {'name':n,'parameters':params}
        if op=='restore':
            return {'name':n,'mode':mode,'ip':p['ips'][0].split('/')[0],'message':'Đã tạo profile với khóa và IP mới. Tải file .conf hoặc quét QR mới, nhập vào WireGuard và thử kết nối. Không dùng lại profile cũ.'}
        return {'name':n} if op in ('create','rotate') else {}
    def observe_activity(self,stat,now=None):
        """Track handshake/traffic changes in memory; no secrets or disk state.

        A peer is live only with a handshake or counter change in the last
        60 seconds. The first sample after broker restart is explicitly
        unknown for traffic history, avoiding a false disconnect label.
        """
        now=int(time.time() if now is None else now)
        seen={}
        for pub,a in stat.items():
            hs=a.get('hs'); rx=a.get('rx'); tx=a.get('tx')
            if any(type(x) is not int or x<0 for x in (hs,rx,tx)) or hs>now:raise Refused('Chưa xác minh bộ đếm peer.')
            old=self._activity.get(pub)
            if old is None:
                row={'hs':hs,'rx':rx,'tx':tx,'last_activity':hs or None,'first_seen':now,'known':bool(hs and now-hs<=LIVE_WINDOW)}
            else:
                row=dict(old); changed=hs>old['hs'] or rx>old['rx'] or tx>old['tx']
                reset=rx<old['rx'] or tx<old['tx']
                gap=now-old['sampled_at']
                counter_changed=rx>old['rx'] or tx>old['tx']
                if reset or hs<old['hs'] or (row['last_activity'] or 0)>now or gap<0 or (gap>LIVE_WINDOW and counter_changed):
                    row['last_activity']=hs or None; row['first_seen']=now; row['known']=bool(hs and now-hs<=LIVE_WINDOW)
                elif changed:
                    row['last_activity']=now if rx>old['rx'] or tx>old['tx'] else hs; row['known']=True
                elif now-row['first_seen']>=LIVE_WINDOW:
                    row['known']=True
                row.update(hs=hs,rx=rx,tx=tx)
            if hs and (row['last_activity'] is None or hs>row['last_activity']):
                row['last_activity']=hs
            row['sampled_at']=now
            seen[pub]=row
        self._activity=seen
        return {pub:{'activity_age':max(0,now-row['last_activity']) if row['last_activity'] else None,
                     'activity_known':bool(row['known'] or (row['last_activity'] and now-row['last_activity']<=LIVE_WINDOW)),
                     'last_activity_at':row['last_activity']} for pub,row in seen.items()}
    def sample_activity(self,now=None):
        return self.observe_activity(self.wg.stats(),now)
    def dashboard_grant(self,n,c):
        if 'dashboard_admin' in c:
            return c['dashboard_admin'] is True
        # The pre-WireGuard-Only DB did not store grants. A reused label does
        # not inherit access. Match the root-only original owner profile bytes.
        if n not in OWNER_PROFILES:
            return False
        try:
            expected=read(OWNER_DIR/(n+'.conf'),limit=16384)
            profile=c.get('profile')
            return isinstance(profile,str) and profile.encode()==expected and OWNER_PROFILES[n] in ipset(parse(profile)[0]['Address'])
        except Exception:
            return False
    def dashboard_identity(self,peer):
        # The firewall only passes wg0 for remote HTTP. The source /32 is
        # accepted by WireGuard only from the public key configured for it.
        try:
            peers=self.check(self.readconf()); d=get(self.db); now=int(time.time())
            for n,c in d['clients'].items():
                candidate=c.get('pub')
                if peer+'/32' not in peers.get(candidate,{}).get('ips',()): continue
                if not self.dashboard_grant(n,c) or c.get('active') is not True or c.get('exposed') is not False or (c.get('expires') and c['expires']<=now): continue
                pub,p=self.profile(c['profile'])
                if pub==candidate and peers.get(pub)==p: return pub
        except Exception: return None
        return None
    def dashboard_admin(self,peer):
        return self.dashboard_identity(peer) is not None
    def record(self,act):
        d=get(self.db); self.audit(d,act); put(self.db,d)
    def config(self,n):
        d=get(self.db); c=d['clients'].get(name(n))
        if not c: raise Refused('Không tìm thấy profile.')
        if c.get('client_key') is True: raise Refused('Khóa riêng nằm trên thiết bị; không có file cấu hình để tải.')
        self.audit(d,'profile.access'); put(self.db,d)
        return c['profile']
    def state(self):
        raw=self.readconf(); peers=self.check(raw); d=get(self.db); stat=self.wg.stats(); now=int(time.time()); 
        if set(stat)!=set(peers):raise Refused('Chưa xác minh dữ liệu peer.')
        activity=self.observe_activity(stat,now)
        managed={c['pub']:n for n,c in d['clients'].items()}
        rows=[]
        for pub,p in peers.items():
            a=stat.get(pub,{}); hs=a.get('hs',0); age=max(0,now-hs); act=activity.get(pub,{'activity_age':age if hs else None,'activity_known':bool(hs and age<=LIVE_WINDOW),'last_activity_at':hs or None}); status='NEVER' if not hs else 'LIVE' if activity_state(act['activity_known'],act['activity_age'],hs)=='ACTIVE' else 'RECENT' if age<=86400 else 'STALE'
            m=d['meta'].get(pub,{}); ip=p['ips'][0].split('/')[0]; n=m.get('name',managed.get(pub,'Device '+ip)); ep=a.get('endpoint',''); trusted=m.get('trusted',''); changed=bool(trusted and ep and ep.rsplit(':',1)[0]!=trusted.rsplit(':',1)[0])
            muted=m.get('mute',0)==-1 or m.get('mute',0)>now
            risk,level=peer_priority(pub in managed, muted)
            reasons=['Peer chưa có profile quản lý'] if pub not in managed else []
            if changed: reasons.append('Endpoint đổi (có thể do chuyển Wi-Fi/5G)')
            if status in ('NEVER','STALE'): reasons.append('Chưa kết nối' if status=='NEVER' else 'Không hoạt động gần đây')
            if muted: reasons.append('Muted')
            rx=a.get('rx',0); tx=a.get('tx',0)
            rows.append(dict(public_key=pub,name=n,ip=ip,managed=pub in managed,mode=('full' if len(p['ips'])==2 else 'split') if pub in managed else 'unknown',allowed_ips=', '.join(p['ips']),endpoint=ep,trusted_endpoint=trusted,trusted_host=trusted,endpoint_changed=changed,status=status,online=status=='LIVE',risk=risk,risk_level=level,muted=muted,reasons=reasons,last_seen=f'{age//60}m' if hs else 'Never',handshake_age=age if hs else None,activity_age=act['activity_age'],activity_known=act['activity_known'],activity_state=activity_state(act['activity_known'],act['activity_age'],hs),last_activity_at=act['last_activity_at'],traffic=f'{(rx+tx)/1048576:.1f} MiB',total_h=f'{(rx+tx)/1048576:.1f} MiB',rx_h=f'{rx/1048576:.1f} MiB',tx_h=f'{tx/1048576:.1f} MiB',rx=rx,tx=tx,is_backup=bool(m.get('backup')),can_trust=bool(ep and ep!=trusted),can_delete=status in ('NEVER','STALE') and pub not in managed and not m.get('backup')))
        clients=[]
        for n,c in d['clients'].items():
            i,_=parse(c['profile']); ip=ipset(i['Address'])[0].split('/')[0]; r=next((x for x in rows if x['public_key']==c['pub']),{})
            clients.append(dict(name=n,display_name=d['meta'].get(c['pub'],{}).get('name',n),mode='full' if len(ipset(i['Address']))==2 else 'split',kind='client',ip=ip,subtitle=ip,public_key=c['pub'],conf_url='' if c.get('client_key') is True or not c['active'] or c['exposed'] or (c['expires'] and c['expires']<=now) else '/client/'+n+'.conf~'+hashlib.sha256(('golden-device-v1:'+c['pub']).encode()).hexdigest(),disabled=not c['active'],exposed=c['exposed'],expired=bool(c['expires'] and c['expires']<=now),dashboard_admin=self.dashboard_grant(n,c),online=r.get('online',False),traffic=r.get('traffic',''),expiry_label=time.strftime('%Y-%m-%d',time.gmtime(c['expires'])) if c['expires'] else 'Forever'))
        rec=[dict(file=k,mtime=time.strftime('%Y-%m-%d %H:%M',time.gmtime(c['time'])),size=len(c['profile']),ip='',name_guess='restored-client',archived_name=public_profile_label(c.get('revoked_name')) if 'revoked_name' in c else None,archive_kind='REVOKED' if 'revoked_name' in c else 'ARCHIVED') for k,c in d['deleted'].items()]
        summary=dict(clients=len(clients),peers=len(rows),devices=len(clients)+sum(r['public_key'] not in managed for r in rows),peer_only=sum(r['public_key'] not in managed for r in rows),online=sum(r['online'] for r in rows),highrisk=sum(r['risk_level']=='HIGH' for r in rows),high_at=HIGH_AT,watch_at=WATCH_AT,recovery=len(rec))
        return dict(ok=True,app='GOLDEN_VPN_MAX_1.4',clients=clients,devices=clients,peers=rows,recovery=rec,audit=d['audit'][::-1],summary=summary,profile_activity=profile_activity(clients,rows,now))
