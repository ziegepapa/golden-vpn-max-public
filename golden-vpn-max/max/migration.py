"""Staged, journaled v1.2 dashboard-only migration.
No apt, no WireGuard setup, no firewall/DNS changes. Requires approved bundle.
"""
import contextlib,fcntl,getpass,hashlib,json,os,pwd,shutil,subprocess,sys,tempfile,time,warnings,sqlite3
from pathlib import Path
from safeio import read,write,get,put,mkdir,remove
from model import Model,WG,Refused
from auth import initialize
def L(vi,en,de):
    return {'vi':vi,'de':de}.get(os.environ.get('GOLDEN_LANGUAGE'),en)

ROOT=Path('/var/lib/golden-max')
BASE=Path('/var/lib/golden-clean')
APP=Path('/opt/golden-max-v1.4')
UNITS=Path('/etc/systemd/system')
DASH='golden-clean-dashboard.service'
BACK='golden-clean-backup.service'
BROKER='golden-max-broker.service'
TIMER='golden-clean-backup.timer'
OLD_HASH='e4d218f49b252bbefa37ecd1a17a34aea040ab248f27d85cc3f3e80635d4612b'
SERVICE_HASH='377f3db3e52dab7deb806626695e91bcfc6d466a55e13949dff53d35519520b8'
FIREWALL_HASH='c82ab5700d06080a9426879e1c9344dbf0cec559363cd49dc82f32dec1dfd8ea'
AGENT_NEW=b'[Unit]\nDescription=Golden VPN read-only health agent\nAfter=wg-quick@wg0.service pihole-FTL.service unbound.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 -I /opt/golden-max-v1.4/agent_services.py agent\nUMask=0077\nNoNewPrivileges=yes\n'
AGENT_OLD=AGENT_NEW.replace(b'/opt/golden-max-v1.4/agent_services.py',b'/opt/golden-clean/services.py')
AGENT_TIMER=b'[Unit]\nDescription=Golden VPN health checks\n[Timer]\nOnBootSec=15s\nOnUnitActiveSec=60s\nUnit=golden-clean-agent.service\n[Install]\nWantedBy=timers.target\n'
DASH_OLD=b'''[Unit]
Description=Golden VPN private status dashboard
Requires=wg-quick@wg0.service golden-clean-firewall.service
After=wg-quick@wg0.service golden-clean-firewall.service
[Service]
DynamicUser=yes
ExecStart=/usr/bin/python3 -I /opt/golden-clean/services.py dashboard
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
[Install]
WantedBy=multi-user.target
'''
BACK_OLD=b'''[Unit]
Description=Golden VPN local config backup (not full VPS)
[Service]
Type=oneshot
UMask=0077
ExecStart=/usr/bin/python3 -I /opt/golden-clean/services.py backup
'''
DASH_NEW=b'''[Unit]
Description=Golden VPN Max private dashboard
Requires=wg-quick@wg0.service golden-clean-firewall.service golden-max-broker.service
After=wg-quick@wg0.service golden-clean-firewall.service golden-max-broker.service
[Service]
User=golden-max-web
Group=golden-max-web
ExecStart=/usr/bin/python3 -I /opt/golden-max-v1.4/launch.py web
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_UNIX AF_INET
MemoryMax=96M
TasksMax=24
UMask=0077
[Install]
WantedBy=multi-user.target
'''
BROKER_NEW=b'''[Unit]
Description=Golden VPN restricted root broker
Requires=wg-quick@wg0.service golden-clean-firewall.service
After=wg-quick@wg0.service golden-clean-firewall.service
[Service]
Type=simple
ExecStart=/usr/bin/python3 -I /opt/golden-max-v1.4/launch.py broker
Restart=on-failure
RestartSec=5
RuntimeDirectory=golden-max
RuntimeDirectoryMode=0755
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/etc/wireguard /var/lib/golden-max /var/lib/golden-clean/backups /var/lib/golden-ops-private
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_UNIX AF_NETLINK AF_INET AF_INET6
CapabilityBoundingSet=CAP_NET_ADMIN CAP_DAC_OVERRIDE CAP_CHOWN CAP_FOWNER
MemoryMax=192M
TasksMax=24
[Install]
WantedBy=multi-user.target
'''
BACK_NEW=b'''[Unit]
Description=Golden VPN Max private local config backup
Requires=golden-max-broker.service
After=golden-max-broker.service
[Service]
Type=oneshot
UMask=0077
ExecStart=/usr/bin/python3 -I /opt/golden-max-v1.4/launch.py backup
NoNewPrivileges=yes
'''

def command(*a,check=True):
    r=subprocess.run(a,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=60,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    if check and r.returncode: raise Refused(L('Một bước nâng cấp Dashboard chưa đạt.', 'A Dashboard migration step failed.', 'Ein Dashboard-Migrationsschritt ist fehlgeschlagen.'))
    return r.stdout.decode().strip()
def system(*a,check=True): return command('/usr/bin/systemctl',*a,check=check)
def hashfile(p): return hashlib.sha256(read(p,private=False)).hexdigest()
class Switch:
    def __init__(self,dir,units,svc,probe,invariants):
        self.dir=Path(dir); self.units=Path(units); self.svc=svc; self.probe=probe; self.invariants=invariants; self.j=self.dir/'migration-journal.json'; self.done=self.dir/'migration-done.json'
    def readunit(self,n): return read(self.units/n,private=False)
    def states(self): return {n:{'active':self.svc('is-active',n,check=False),'enabled':self.svc('is-enabled',n,check=False)} for n in (DASH,BACK,BROKER,TIMER)}
    def rollback(self):
        try: d=get(self.j)
        except FileNotFoundError: return
        self.svc('stop',TIMER); self.svc('stop',DASH); self.svc('stop',BROKER,check=False)
        self.svc('disable',BROKER,check=False)
        for n,b in d['units'].items():
            f=self.units/n
            if b is None:
                if f.exists():
                    if self.readunit(n)!=BROKER_NEW: raise Refused(L('Unit mới đã thay đổi; cần Muse kiểm tra.', 'New unit has changed; review required.', 'Neue Unit wurde geändert; Prüfung erforderlich.'))
                    f.unlink(); fd=os.open(self.units,os.O_DIRECTORY); os.fsync(fd); os.close(fd)
            else: write(f,b.encode(),private=False,mode=0o644)
        self.svc('daemon-reload')
        if d['states'][DASH]['enabled']=='enabled': self.svc('enable',DASH)
        else: self.svc('disable',DASH)
        if d['states'][DASH]['active']=='active': self.svc('start',DASH)
        if d['states'][TIMER]['active']=='active': self.svc('start',TIMER)
        if self.states()[TIMER]!=d['states'][TIMER]: raise Refused(L('Timer backup chưa phục hồi.', 'Backup timer has not recovered.', 'Backup-Timer wurde nicht wiederhergestellt.'))
        if self.states()[DASH]!=d['states'][DASH] or self.states()[BACK]!=d['states'][BACK]: raise Refused(L('Trạng thái rollback chưa khớp.', 'Rollback status does not match.', 'Rollback-Status stimmt nicht überein.'))
        if self.invariants()!=d['protected']: raise Refused(L('Dữ liệu được bảo vệ đã thay đổi bên ngoài.', 'Protected data changed externally.', 'Geschützte Daten wurden extern geändert.'))
        if not self.probe(old=True): raise Refused(L('Dashboard cũ chưa qua health check.', 'Old Dashboard failed its health check.', 'Altes Dashboard hat die Gesundheitsprüfung nicht bestanden.'))
        remove(self.j)
    def apply(self):
        if self.done.exists():
            if self.j.exists(): remove(self.j)
            if not self.probe(): raise Refused(L('Dashboard đã được nâng cấp nhưng kiểm tra nền chưa đạt.', 'Dashboard migrated but baseline checks failed.', 'Dashboard migriert, aber Basisprüfungen fehlgeschlagen.'))
            return 'already'
        self.rollback()
        if self.readunit(DASH)!=DASH_OLD or self.readunit(BACK)!=BACK_OLD or (self.units/BROKER).exists(): raise Refused(L('Unit không đúng v1.2 đã duyệt; không ghi đè.', 'Unit differs from reviewed v1.2; not overwritten.', 'Unit weicht von geprüftem v1.2 ab; nicht überschrieben.'))
        states=self.states()
        if states[DASH]!={'active':'active','enabled':'enabled'} or states[BACK]['active'] not in ('inactive','failed') or states[BACK]['enabled'] not in ('static','disabled'): raise Refused(L('Chờ backup cũ hoàn tất và kiểm tra Dashboard.', 'Wait for the old backup to finish and check the Dashboard.', 'Auf Abschluss der alten Sicherung warten und Dashboard prüfen.'))
        if states[TIMER]!={'active':'active','enabled':'enabled'}: raise Refused(L('Timer v1.2 không đúng trạng thái đã duyệt.', 'The v1.2 timer differs from the reviewed state.', 'Der v1.2-Timer weicht vom geprüften Zustand ab.'))
        if not self.probe(old=True): raise Refused(L('Dashboard v1.2 chưa khỏe. Không nâng cấp.', 'The v1.2 Dashboard is unhealthy. Not migrating.', 'Das v1.2-Dashboard ist nicht gesund. Keine Migration.'))
        checkpoint={'units':{DASH:DASH_OLD.decode(),BACK:BACK_OLD.decode(),BROKER:None},'states':states,'protected':self.invariants()}
        put(self.j,checkpoint)
        try:
            # Pause only backup scheduling; journal includes timer state.
            self.svc('stop',TIMER)
            if self.svc('is-active',BACK,check=False) not in ('inactive','failed'): raise Refused(L('Backup đang chạy. Thử lại.', 'Backup is running. Retry later.', 'Sicherung läuft. Später erneut versuchen.'))
            for n,data in ((BROKER,BROKER_NEW),(DASH,DASH_NEW),(BACK,BACK_NEW)):
                write(self.units/n,data,private=False,mode=0o644)
            self.svc('daemon-reload')
            self.svc('enable',BROKER); self.svc('start',BROKER)
            self.svc('restart',DASH)
            if not self.probe(): raise Refused(L('Dashboard mới chưa qua kiểm tra tiến trình/broker.', 'New Dashboard process/broker checks failed.', 'Prüfungen des neuen Dashboard-Prozesses/Brokers fehlgeschlagen.'))
            if self.invariants()!=checkpoint['protected']: raise Refused(L('Phát hiện thay đổi dữ liệu được bảo vệ.', 'Protected data modification detected.', 'Änderung geschützter Daten erkannt.'))
            self.svc('start',TIMER)
            put(self.done,{'version':'1.4','protected_at_migration':checkpoint['protected']})
            remove(self.j); return 'migrated'
        except BaseException:
            self.rollback(); raise

def protected():
    paths=[Path('/etc/wireguard/wg0.conf'),Path('/etc/unbound/unbound.conf.d/golden-clean.conf'),Path('/etc/pihole/pihole.toml'),Path('/opt/golden-clean/firewall.sh'),BASE/'state.json']
    paths+=sorted((BASE/'keys').glob('*'))+sorted((BASE/'clients').glob('*'))
    # Hash only; no contents or locations printed. Pi-hole TOML owner may be pihole.
    if not all(p.is_file() and not p.is_symlink() for p in paths): raise Refused(L('Thiếu cấu hình được bảo vệ.', 'Protected configuration is missing.', 'Geschützte Konfiguration fehlt.'))
    result={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    with sqlite3.connect('file:/etc/pihole/gravity.db?mode=ro',uri=True) as db:
        for table in ('adlist','domainlist'):
            rows=db.execute('SELECT * FROM '+table+' ORDER BY id').fetchmany(10001)
            if len(rows)>10000: raise Refused(L('Chính sách DNS vượt giới hạn.', 'DNS policy exceeds limit.', 'DNS-Richtlinie überschreitet das Limit.'))
            cols=[x[1] for x in db.execute('PRAGMA table_info('+table+')')]
            chosen=[cols.index(k) for k in ('id','type','address','domain','enabled') if k in cols]
            result['dns_'+table]=hashlib.sha256(json.dumps([[r[i] for i in chosen] for r in rows]).encode()).hexdigest()
    return result
def _health_reply(open_url):
    import urllib.error
    loc='http://10.66.66.1:8888/healthz'
    try:
        with open_url(loc,timeout=3) as r:
            code=r.status
            body=json.loads(r.read(4096))
    except urllib.error.HTTPError as e:
        if e.code!=503: raise
        with e:
            code=e.code
            body=json.loads(e.read(4096))
    if (not isinstance(body,dict) or set(body)!={'ok','fresh'}
        or type(body['ok']) is not bool or type(body['fresh']) is not bool
        or code!=(200 if body['ok'] else 503) or (body['ok'] and not body['fresh'])):
        raise Refused(L('Phản hồi sức khỏe Dashboard chưa đúng chuẩn.', 'Unexpected Dashboard health response.', 'Unerwartete Dashboard-Gesundheitsantwort.'))
    return body


def probe(old=False):
    for _ in range(10):
        try:
            import urllib.request
            open_url=urllib.request.build_opener(urllib.request.ProxyHandler({})).open
            body=_health_reply(open_url)
            if old:
                if body['ok']: return True
            else:
                # The legacy agent can run until final_ops installs the Max
                # Agent. Prove the *new* web process and broker transport here,
                # not operational health. finish() still requires a genuine
                # current-boot sample after the Max Agent is installed.
                from broker import rpc
                pid=int(system('show',DASH,'-p','MainPID','--value'))
                if pid<=0: raise Refused(L('Dashboard mới chưa chạy.', 'New Dashboard is not running.', 'Neues Dashboard läuft nicht.'))
                status=Path(f'/proc/{pid}/status').read_text()
                uid=pwd.getpwnam('golden-max-web').pw_uid
                actual=next(x for x in status.splitlines() if x.startswith('Uid:')).split()[1:]
                h=rpc({'method':'HEALTH'})
                if (uid!=0 and len(actual)==4 and all(int(v)==uid for v in actual)
                    and system('is-active',BROKER)=='active'
                    and all(type(h.get(k)) is bool and h[k]==body[k] for k in ('ok','fresh'))):
                    return True
        except Exception: pass
        time.sleep(1)
    return False

def password():
    warnings.filterwarnings('error',category=getpass.GetPassWarning)
    for _ in range(10):
        a=getpass.getpass(L('Mật khẩu admin Dashboard (ít nhất 16 ký tự, không hiện): ', 'Dashboard admin password (at least 16 characters, hidden): ', 'Dashboard-Admin-Passwort (mindestens 16 Zeichen, verborgen): '))
        b=getpass.getpass(L('Nhập lại mật khẩu: ', 'Repeat password: ', 'Passwort wiederholen: '))
        if a==b and 16<=len(a)<=128: return a
        print(L('Mật khẩu không khớp hoặc quá ngắn. Nhập lại.', 'Passwords do not match or are too short. Retry.', 'Passwörter stimmen nicht überein oder sind zu kurz. Erneut eingeben.'))
    raise Refused(L('Chưa tạo được mật khẩu.', 'Password could not be initialized.', 'Passwort konnte nicht eingerichtet werden.'))
def stage(src):
    # Source tree is owned by root, staged in /opt then atomically renamed.
    if APP.exists():
        if APP.is_symlink() or APP.stat().st_uid!=0: raise Refused(L('Thư mục ứng dụng không an toàn.', 'Unsafe application directory.', 'Unsicheres Anwendungsverzeichnis.'))
        for f in src.rglob('*'):
            if f.is_file() and '__pycache__' not in f.parts and f.name!='REVIEW_HOLD':
                target=APP/f.relative_to(src)
                if target.is_symlink() or target.read_bytes()!=f.read_bytes(): raise Refused(L('Ứng dụng staged không khớp gói duyệt.', 'Staged application does not match the reviewed bundle.', 'Bereitgestellte Anwendung stimmt nicht mit geprüftem Paket überein.'))
        return
    tmp=Path(tempfile.mkdtemp(prefix='.golden-max-',dir='/opt'))
    try:
        for f in src.rglob('*'):
            if '__pycache__' in f.parts or f.name=='REVIEW_HOLD': continue
            if f.is_symlink(): raise Refused(L('Gói cài có liên kết.', 'Install bundle contains a link.', 'Installationspaket enthält einen Link.'))
            t=tmp/f.relative_to(src)
            if f.is_dir():
                t.mkdir(mode=0o755,exist_ok=True)
                # The migration runs with umask 077; public code/assets are not secret.
                # Explicit chmod is necessary for the non-root web account.
                t.chmod(0o755)
            elif f.is_file(): t.write_bytes(f.read_bytes()); t.chmod(0o644)
            else: raise Refused(L('Gói cài có file không hợp lệ.', 'Install bundle contains an invalid file.', 'Installationspaket enthält eine ungültige Datei.'))
        tmp.chmod(0o755); os.rename(tmp,APP); fd=os.open('/opt',os.O_DIRECTORY);os.fsync(fd);os.close(fd)
    finally:
        if tmp.exists(): shutil.rmtree(tmp)
def verify_public_assets():
    # Test the actual access as the intended web user before switching units.
    assets=('brand.txt','static/golden-final.css','static/golden-final.js',
            'static/e5-dashboard-card.css','static/e5-dashboard-card.js',
            'static/session.js','static/e5.html','templates/lts.html',
            'templates/device_manager_final.html')
    for rel in assets:
        command('/usr/sbin/runuser','-u','golden-max-web','--','/usr/bin/test','-r',str(APP/rel))

def initial_backup(root=ROOT,svc=system,backup_dir=Path('/var/lib/golden-clean/backups')):
    # A successful v1.4 clean install includes a manifest-protected initial backup.
    # This is authorized solely by the fresh laboratory installer, not Repair.
    from backups import Backups
    marker=Path(root)/'initial-backup-v1.4.json'
    if marker.exists():
        return
    svc('start',BACK)
    b=Backups(backup_dir,lambda:{})
    names=b.archives()
    if not names or not b.verify(names[0]).get('manifest'):
        raise Refused(L('Backup cấu hình đầu tiên chưa được xác minh; giữ nguyên VPN và thử lại.', 'First configuration backup not verified; preserve VPN and retry.', 'Erste Konfigurationssicherung nicht bestätigt; VPN erhalten und erneut versuchen.'))
    put(marker,{'verified':True,'version':'1.4'})

def migrate(src,fresh=False):
    os.umask(0o077)
    if os.geteuid()!=0 or not sys.stdin.isatty(): raise Refused(L('Hãy chạy trong phiên SSH/tmux có sudo.', 'Run in an SSH/tmux session with sudo.', 'In einer SSH/tmux-Sitzung mit sudo ausführen.'))
    if not fresh: raise Refused(L('Chỉ cài Dashboard trên VPS lab mới; không nâng cấp v1.3.', 'Install Dashboard only on a new lab VPS; do not upgrade v1.3.', 'Dashboard nur auf einem neuen Test-VPS installieren; v1.3 nicht aktualisieren.'))
    release=Path('/etc/os-release').read_text()
    if 'ID=ubuntu' not in release or not any('VERSION_ID="'+v+'"' in release for v in ('22.04','24.04')) or os.uname().machine not in ('x86_64','aarch64'): raise Refused(L('Máy cần Ubuntu 22.04/24.04 AMD64/ARM64.', 'Requires Ubuntu 22.04/24.04 AMD64/ARM64.', 'Ubuntu 22.04/24.04 AMD64/ARM64 erforderlich.'))
    mem=next(int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
    if mem<160*1024 or shutil.disk_usage('/').free<200*1024**2: raise Refused(L('RAM hoặc đĩa chưa đủ để nâng cấp an toàn.', 'Insufficient RAM or disk space for safe migration.', 'Zu wenig RAM oder Speicher für sichere Migration.'))
    s=get(BASE/'state.json')
    if s.get('rehearsal_release')!='1.4' or s.get('distribution')!='golden-max-r4-clean' or s.get('profile')!='1' or s['machine']!=Path('/etc/machine-id').read_text().strip() or Path('/opt/wg-golden').exists() or not all(n in s['done'] for n in ('packages','guard','unbound','pihole','wireguard','dns','golden','backup','telegram','export')): raise Refused(L('Máy không phải Golden VPN Clean v1.2 đã hoàn tất phần nội bộ.', 'Host is not a Golden VPN Clean v1.2 system with internal installation completed.', 'Host ist kein Golden VPN Clean v1.2-System mit abgeschlossener interner Installation.'))
    if (not fresh and hashfile(Path('/opt/golden-clean/installer.py'))!=OLD_HASH) or hashfile(Path('/opt/golden-clean/services.py'))!=SERVICE_HASH or hashfile(Path('/opt/golden-clean/firewall.sh'))!=FIREWALL_HASH: raise Refused(L('Chương trình v1.2 không đúng bản đã duyệt.', 'v1.2 program does not match the reviewed version.', 'v1.2-Programm stimmt nicht mit geprüfter Version überein.'))
    if any((UNITS/(n+'.d')).exists() for n in (DASH,BACK,BROKER,TIMER)): raise Refused(L('Unit có override chưa được duyệt.', 'Unit has an unreviewed override.', 'Unit hat einen ungeprüften Override.'))
    for n in (DASH,BACK,TIMER):
        if system('show',n,'-p','DropInPaths','--value') or system('show',n,'-p','FragmentPath','--value')!=str(UNITS/n): raise Refused(L('Unit thực tế có override khác chuẩn.', 'Effective unit contains an unexpected override.', 'Aktive Unit enthält einen unerwarteten Override.'))
    mkdir(ROOT)
    mkdir(Path('/var/lib/golden-ops-private'))
    with open(ROOT/'migration.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        switch=Switch(ROOT,UNITS,system,probe,protected)
        if not switch.done.exists(): switch.rollback()
        if switch.done.exists():
            result=switch.apply(); initial_backup(); return result
        model=Model(ROOT,Path('/etc/wireguard/wg0.conf'),WG(),s['endpoint'])
        model.check(model.readconf())
        profiles={n:read(BASE/'clients'/(n+'.conf')).decode() for n in ('HOME+','Full-Tunnel')}
        model.initialize(profiles)
        if not (ROOT/'auth.json').exists(): initialize(ROOT/'auth.json',password())
        if not (ROOT/'settings.json').exists(): put(ROOT/'settings.json',{'endpoint':s['endpoint'],'telegram':s['profile']=='2','wan':s['wan']})
        try: u=pwd.getpwnam('golden-max-web')
        except KeyError:
            command('/usr/sbin/useradd','--system','--user-group','--no-create-home','--home-dir','/nonexistent','--shell','/usr/sbin/nologin','golden-max-web')
            u=pwd.getpwnam('golden-max-web')
        if u.pw_uid==0 or u.pw_shell!='/usr/sbin/nologin' or u.pw_dir!='/nonexistent': raise Refused(L('Tài khoản web khác chuẩn.', 'Unexpected web service account.', 'Unerwartetes Web-Dienstkonto.'))
        stage(src)
        verify_public_assets()
        result=switch.apply()
        initial_backup()
        print(L('Nâng cấp Dashboard nội bộ đã qua kiểm tra. VPN/DNS chưa bị đổi. Mở Dashboard qua VPN và đăng nhập admin.', 'Internal Dashboard migration checks passed. VPN/DNS unchanged. Open Dashboard via VPN and sign in as admin.', 'Interne Dashboard-Migrationsprüfungen bestanden. VPN/DNS unverändert. Dashboard über VPN öffnen und als Admin anmelden.'))
        return result
