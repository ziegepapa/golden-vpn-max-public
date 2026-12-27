#!/usr/bin/env python3
import json, os, re, sys, time, subprocess, tempfile, tarfile, urllib.request, urllib.parse, ipaddress, hashlib, io, sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.dont_write_bytecode=True
STATE=Path('/var/lib/golden-clean')
STATUS=Path('/var/lib/golden-clean-status/status.json')
SERVER='10.66.66.1'


BOOT_ID=Path('/proc/sys/kernel/random/boot_id')
BOOT_ID_FORMAT=re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')


def boot_id():
    """Unexposed local boot identity; never reuse an old boot's sample."""
    value=BOOT_ID.read_text(encoding='ascii').strip()
    if not BOOT_ID_FORMAT.fullmatch(value):
        raise ValueError('Invalid kernel boot ID')
    return value


def current_sample(sample):
    return (type(sample.get('time')) is int
            and 0<=time.time()-sample['time']<180
            and sample.get('boot_id')==boot_id())

def cmd(*args):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,text=True,timeout=12)
        return p.stdout.strip() if p.returncode==0 else None
    except Exception: return None

def atomic(p,data,mode=0o600):
    fd,tmp=tempfile.mkstemp(prefix='.golden-',dir=p.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,'w') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def dns(host,port,name):
    return cmd('dig','@'+host,'-p',str(port),name,'A','+short','+time=4','+tries=1')

def real_ip(v):
    for line in (v or '').splitlines():
        try:
            if ipaddress.IPv4Address(line).is_global: return True
        except ValueError: pass
    return False

def checks():
    active=lambda s: cmd('systemctl','is-active',s)=='active'
    gravity=cmd('sqlite3','/etc/pihole/gravity.db','SELECT count(*) FROM gravity;') or ''
    allow=cmd('sqlite3','/etc/pihole/gravity.db',"SELECT count(*) FROM domainlist WHERE domain='apple-relay.apple.com' AND type=0 AND enabled=1;")
    return {'Unbound':active('unbound') and real_ip(dns('127.0.0.1',5335,'example.com')),
            'Pi-hole DNS':active('pihole-FTL') and real_ip(dns(SERVER,53,'example.com')) and dns(SERVER,53,'golden-vpn.home.arpa')==SERVER,
            'Chặn quảng cáo':dns(SERVER,53,'doubleclick.net')=='0.0.0.0' and gravity.isdigit() and int(gravity)>0,
            'Apple allowlist':allow=='1' and real_ip(dns(SERVER,53,'apple-relay.apple.com')),
            'WireGuard':active('wg-quick@wg0') and cmd('wg','show','wg0','listen-port')=='51820',
            'Tường lửa':active('golden-clean-firewall') and cmd('/opt/golden-clean/firewall.sh','--check') is not None}

def agent():
    d={'boot_id':boot_id(),'time':int(time.time()),'checks':checks()}
    try:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from intelligent import sample_extra
        d['extra']=sample_extra()
    except Exception: d['extra']={}
    atomic(STATUS,json.dumps(d,ensure_ascii=False),0o644)

def dashboard():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_GET(self):
            if self.path not in ('/','/healthz'): self.send_error(404); return
            try:
                d=json.loads(STATUS.read_text()); fresh=current_sample(d)
            except Exception: d={'checks':{}}; fresh=False
            good=fresh and bool(d['checks']) and all(d['checks'].values())
            if self.path=='/healthz': body=json.dumps({'ok':good,'fresh':fresh}).encode(); content='application/json'; code=200 if good else 503
            else:
                import html
                rows=''.join('<li>'+html.escape(str(k))+': '+('PASS' if v else 'Chưa đạt')+'</li>' for k,v in d['checks'].items())
                body=('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Golden VPN</title><style>body{font:17px system-ui;max-width:640px;margin:32px auto;padding:20px}li{padding:9px 0;border-bottom:1px solid #ddd}</style><h1>Golden VPN</h1><p>'+('Hệ thống nội bộ bình thường' if good else 'Cần kiểm tra hệ thống')+'</p><ul>'+rows+'</ul><p>Dashboard chỉ đọc, truy cập qua VPN.</p></html>').encode(); content='text/html; charset=utf-8'; code=200
            self.send_response(code); self.send_header('Content-Type',content); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
    class QuietServer(ThreadingHTTPServer):
        def handle_error(self,*args): pass
    QuietServer((SERVER,8888),Handler).serve_forever()

def backup():
    dest=STATE/'backups'; dest.mkdir(mode=0o700,exist_ok=True)
    # Only Golden VPN config; no whole VPS, no recursive backups. Root-only local plaintext.
    paths=['/etc/wireguard/wg0.conf','/etc/unbound/unbound.conf.d/golden-clean.conf','/etc/pihole/pihole.toml','/etc/sysctl.d/91-golden-clean.conf','/opt/golden-clean/wan']
    paths += [str(p) for p in (STATE/'clients').glob('*.conf')]
    paths += [str(p) for p in Path('/etc/systemd/system').glob('golden-clean-*') if p.is_file()]
    paths += [str(p) for p in Path('/opt/golden-clean').glob('*') if p.is_file()]
    paths += ['/etc/systemd/system/wg-quick@wg0.service.d/golden-clean.conf','/etc/systemd/system/pihole-FTL.service.d/golden-clean.conf']
    with sqlite3.connect('file:/etc/pihole/gravity.db?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        policy={name:[dict(r) for r in db.execute('SELECT * FROM '+name)] for name in ('adlist','domainlist')}
    policy_bytes=json.dumps(policy,ensure_ascii=False).encode()
    if (STATE/'telegram.json').exists(): paths.append(str(STATE/'telegram.json'))
    paths=sorted(set(paths))
    name=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'.tar.gz'
    fd,tmp=tempfile.mkstemp(dir=dest,prefix='.tmp-'); os.close(fd)
    try:
        with tarfile.open(tmp,'w:gz') as t:
            for p in paths:
                if not Path(p).is_file() or Path(p).is_symlink(): raise RuntimeError('missing config')
                t.add(p,arcname=p.lstrip('/'),recursive=False)
            meta=tarfile.TarInfo('golden-dns-policy.json'); meta.mode=0o600; meta.size=len(policy_bytes); t.addfile(meta,io.BytesIO(policy_bytes))
        with tarfile.open(tmp,'r:gz') as t:
            if len(t.getmembers())!=len(paths)+1: raise RuntimeError('incomplete')
            for m in t:
                with t.extractfile(m) as f:
                    while f.read(65536): pass
        h=hashlib.sha256(Path(tmp).read_bytes()).hexdigest()
        os.replace(tmp,dest/name); atomic(dest/(name+'.sha256'),h+'  '+name+'\n')
        for p in sorted(dest.glob('*.tar.gz'),reverse=True)[7:]:
            p.unlink(); p.with_name(p.name+'.sha256').unlink(missing_ok=True)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def verify_latest_backup():
    try:
        p=max((STATE/'backups').glob('*.tar.gz'),key=lambda f:f.name)
        sha=p.with_name(p.name+'.sha256').read_text().split()[0]
        with p.open('rb') as f:
            h=hashlib.sha256()
            for b in iter(lambda:f.read(65536),b''): h.update(b)
        return h.hexdigest()==sha and p.stat().st_mode&0o077==0
    except Exception: return False

def telegram():
    c=json.loads((STATE/'telegram.json').read_text()); d=json.loads(STATUS.read_text())
    if time.time()-d['time']>180: status='Chưa có báo cáo sức khỏe mới.'
    else: status='Golden VPN: '+('Nội bộ bình thường.' if all(d['checks'].values()) else 'Cần kiểm tra hệ thống.')
    previous=STATE/'telegram.status'; last=STATE/'telegram.last'
    if previous.exists() and previous.read_text()==status and last.exists() and time.time()-last.stat().st_mtime<86400:
        # Verify bot credentials without sending repeated status messages.
        method='getChat'; payload={'chat_id':c['chat']}
    else: method='sendMessage'; payload={'chat_id':c['chat'],'text':status}
    req=urllib.request.Request('https://api.telegram.org/bot'+c['token']+'/'+method,data=urllib.parse.urlencode(payload).encode())
    with urllib.request.urlopen(req,timeout=12) as r:
        if not json.loads(r.read(65536)).get('ok'): raise RuntimeError('Telegram failed')
    if method=='sendMessage': atomic(previous,status)
    atomic(last,str(int(time.time())))

if __name__=='__main__':
    os.umask(0o077)
    try: {'agent':agent,'dashboard':dashboard,'backup':backup,'telegram':telegram}[sys.argv[1]]()
    except Exception: print('Golden VPN: kiểm tra dịch vụ chưa đạt.',file=sys.stderr); sys.exit(1)
