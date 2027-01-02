#!/usr/bin/env python3
"""Golden VPN Max: fresh, dedicated lab VPS only."""
import stat, argparse, hashlib, ipaddress, json, os, pathlib, pwd, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request, tarfile
from contextlib import closing
from pathlib import Path
SAFE_PATH='/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/sbin:/usr/local/bin'
PORT=51820
NET='10.66.66.0/24'
SERVER='10.66.66.1'
V6='fd66:66:66::'
APP=Path('/opt/golden-clean')
STATE=Path('/var/lib/golden-clean')
CONFIG=STATE/'state.json'
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.pycache_prefix='/dev/null'
sys.path.insert(0,str(HERE))
import blocklists
# Locale affects presentation only; never profile, state, rule or command values.
def L(vi,en,de):
    return {'vi':vi,'de':de}.get(os.environ.get('GOLDEN_LANGUAGE'),en)

PREVIOUS_INSTALLER_SHA='72d16ec2f11024ecf27f607cfbc353e7076b0782b89a4ab402f5aed2d0e3bfc9'
R43_INSTALLER_SHA='a160dc227920bdf0da606ac1832570e9c152f06303ebc7a6194caac0142c781a'
# Exact R4.1 program files permitted to resume into R4.3. Any other
# pre-existing program content is foreign and must not be overwritten.
R41_PROGRAM_SHA256={
 'installer.py':PREVIOUS_INSTALLER_SHA,
 'services.py':'f4bf646013014861c3a63969a3ecdf01ceb271e7870faa45b60f6ca15c54d549',
 'max/migration.py':'89bfa160748c791a418eb327571444d5542bd1ed53f27debe56c714839e449fa',
 'ops/opt/golden-ops-v1/baseline.json':'204b56aac1f3b7260cbdb1fe098b93223dada599af02261954c333fde4664ec4',
 'final_ops.py':'ca78a04cd2b6a773c16017a05f5fce82b93dc4315f693448457efcd7e8b52957',
}
R43_PROGRAM_SHA256={
 'installer.py':R43_INSTALLER_SHA,
 'final_ops.py':'ca78a04cd2b6a773c16017a05f5fce82b93dc4315f693448457efcd7e8b52957',
}
R44_PROGRAM_SHA256={
 'installer.py':'a4b515a9c36d270ba5be50d2a3683ed14ae34c652644d3533dd9dadd4799b18e',
 'final_ops.py':'0961c8dfc74355aa49fbf1b96de17bc9978393d8ac13255aaadacc53c306e89e',
}
R45_PROGRAM_SHA256={
 'installer.py':'cbb9181abf150c51c5d3c771eefc083ffd0e2613eec652ac442cd967d13f3efc',
 'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f',
}
UTF8_LOCALE='C.UTF-8'
PROGRAM_TRANSACTION=tuple(R41_PROGRAM_SHA256)
R45_WGONLY_PROGRAM_SHA256={'installer.py':'cbb9181abf150c51c5d3c771eefc083ffd0e2613eec652ac442cd967d13f3efc',
 'max/auth.py':'dc6e02fd5596d4570f03fe05227b9fafce900db00664acb036ebda02cf89168d',
 'max/auth_boundary.py':'e3da98ed3840d6395af36fc5a2cbb0a09f3cd79ab402c20d3db00072f32838cf',
 'max/broker.py':'2bd8a5b6adb7e05f5a6932c2513f0a4722113b01df39bf5fba12f413d08a50d5',
 'max/model.py':'387f7720c4f319091c57134cf571603124b5dcf1f65aea83da12655561e18ee0',
 'max/web.py':'5ba898209ac90483cf931bec476ce62b723d0b20684b5fe2d7d1df85218ca773',
 'max/static/session.js':'2501ce62e45c87503cd5b3601bae0f421d61af2c353ce7b9fb74edb82bc698cd',
 'ops/opt/golden-ops-v1/baseline.json':'853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12',
 'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f',
}
R46_PROGRAM_SHA256={'installer.py':'68cff05b7a2507b26737f066e7daa042e16b4f18f8e35fe1b2b5a3596187ab93',
 'max/auth.py':'dc6e02fd5596d4570f03fe05227b9fafce900db00664acb036ebda02cf89168d',
 'max/auth_boundary.py':'e3da98ed3840d6395af36fc5a2cbb0a09f3cd79ab402c20d3db00072f32838cf',
 'max/broker.py':'2bd8a5b6adb7e05f5a6932c2513f0a4722113b01df39bf5fba12f413d08a50d5',
 'max/model.py':'387f7720c4f319091c57134cf571603124b5dcf1f65aea83da12655561e18ee0',
 'max/web.py':'5ba898209ac90483cf931bec476ce62b723d0b20684b5fe2d7d1df85218ca773',
 'max/static/session.js':'2501ce62e45c87503cd5b3601bae0f421d61af2c353ce7b9fb74edb82bc698cd',
 'ops/opt/golden-ops-v1/baseline.json':'853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12',
 'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f',
}
# Exact live R4.7 state: installer transition applied, final_ops still R4.5
# bytes because R4.7 did not change final_ops.py.
R47_PROGRAM_SHA256={'installer.py':'ebd398f907d6763d3c7c60e5a5ab3d1008a1fce3d75b8f0b59207ecc94812c60',
 'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f',
}
PROGRAM_TRANSITIONS={'R4.1':R41_PROGRAM_SHA256,'R4.3':R43_PROGRAM_SHA256,'R4.4':R44_PROGRAM_SHA256,'R4.5':R45_PROGRAM_SHA256,'R4.5-wgonly':R45_WGONLY_PROGRAM_SHA256,'R4.6':R46_PROGRAM_SHA256,'R4.7':R47_PROGRAM_SHA256}
# A completed client validation is a legitimate checkpoint state, not a
# foreign installation. Exact program hashes still gate every transition;
# unknown statuses remain rejected.
ALLOWED_CHECKPOINT_STATUSES={None,'pending-client','pending-client-validation','client-confirmed'}
DNS_POLICY=((0,'apple-relay.apple.com'),(1,'doubleclick.net'))
GRAVITY=Path('/etc/pihole/gravity.db')
DEFAULT_ADLISTS=blocklists.addresses()
STEPS=('packages','guard','unbound','pihole','wireguard','dns','golden','backup','telegram','export')
class Stop(Exception): pass

def utf8_env(base=None):
    """Fixed UTF-8 locale for user-facing installer/tmux processes.

    Never inherit a caller locale and never force LC_ALL=C here: tmux
    replaces non-ASCII Vietnamese text with underscores when its client
    or session is not UTF-8, even if SSH passed C.UTF-8 to install.sh.
    Internal command parsing in run() keeps LC_ALL=C separately.
    """
    return dict(os.environ if base is None else base,PATH=SAFE_PATH,
                LANG=UTF8_LOCALE,LC_ALL=UTF8_LOCALE,PYTHONUTF8='1')

def tmux_installer_command():
    # -u forces the tmux client into UTF-8 mode; -e seeds a new session;
    # the explicit env in the pane command also covers attaching to a
    # session created by an older installer with a C locale.
    return ['tmux','-u','-L','golden-clean','new-session','-A',
            '-e','LANG='+UTF8_LOCALE,'-e','LC_ALL='+UTF8_LOCALE,
            '-e','PYTHONUTF8=1','-e','GOLDEN_LANGUAGE='+L('vi','en','de'),'-s','golden-install',
            'exec env LANG='+UTF8_LOCALE+' LC_ALL='+UTF8_LOCALE+
            ' PYTHONUTF8=1 GOLDEN_LANGUAGE='+L('vi','en','de')+' /usr/bin/python3 -I /opt/golden-clean/installer.py']

def run(args, data=None, timeout=120, env=None, ok=False, no_tty=False):
    try:
        p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=timeout,env=dict(os.environ if env is None else env,LC_ALL='C',PATH=SAFE_PATH),stdin=subprocess.DEVNULL if data is None else None,start_new_session=no_tty)
    except FileNotFoundError:
        if ok: return None
        raise Stop((L('Thiếu lệnh: ', 'Missing command: ', 'Fehlender Befehl: ') + str(args[0]) + L('. Bấm 1 để thử lại.', '. Press 1 to retry.', '. Zum Wiederholen 1 drücken.'))) from None
    except subprocess.TimeoutExpired:
        if ok: return None
        raise Stop((L('Lệnh ', 'Command ', 'Befehl ') + str(args[0]) + L(' quá thời gian (', ' timed out (', ' Zeitüberschreitung (') + str(timeout) + L('s). Bấm 1 để thử lại.', 's). Press 1 to retry.', 's). Zum Wiederholen 1 drücken.'))) from None
    except OSError:
        if ok: return None
        raise Stop((L('Không thể chạy lệnh ', 'Cannot run command ', 'Befehl kann nicht ausgeführt werden: ') + str(args[0]) + L('. Bấm 1 để thử lại.', '. Press 1 to retry.', '. Zum Wiederholen 1 drücken.'))) from None
    if p.returncode:
        if ok: return None
        raise Stop(L('Một bước cài đặt chưa thành công. Bấm 1 để thử lại.', 'An installation step failed. Press 1 to retry.', 'Ein Installationsschritt ist fehlgeschlagen. Zum Wiederholen 1 drücken.'))
    return p.stdout.strip()

def atomic_bytes(p,data,mode=0o600,replace=True):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_symlink(): raise Stop(L('Phát hiện liên kết không an toàn. Dùng VPS sạch.', 'Unsafe link detected. Use a clean VPS.', 'Unsicherer Link erkannt. Einen neuen VPS verwenden.'))
    if not replace and p.exists():
        if p.read_bytes()==data: return
        raise Stop(L('Có tệp khác cấu hình dự kiến. Dùng VPS sạch; không ghi đè.', 'A file differs from the expected configuration. Use a clean VPS; do not overwrite it.', 'Eine Datei weicht von der erwarteten Konfiguration ab. Neuen VPS verwenden; nicht überschreiben.'))
    fd,tmp=tempfile.mkstemp(prefix='.golden-',dir=p.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,p)
        d=os.open(p.parent,os.O_DIRECTORY); os.fsync(d); os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def atomic(p,s,mode=0o600,replace=True):
    atomic_bytes(p,s.encode(),mode,replace)

def save(s): atomic(CONFIG,json.dumps(s,ensure_ascii=False,indent=2)+'\n')
def load(): return json.loads(CONFIG.read_text()) if CONFIG.exists() else None

def menu(title, choices, default='1', ask=input):
    while True:
        print('\n'+title)
        for k,v in choices.items(): print(k+'. '+v+(' (Enter)' if k==default else ''))
        v=ask(L('Chọn số: ', 'Choose a number: ', 'Nummer wählen: ')).strip() or default
        if v in choices: return v
        print(L('Chọn một số trong danh sách.', 'Choose a number from the list.', 'Eine Nummer aus der Liste wählen.'))

def valid_endpoint(value, resolve=socket.getaddrinfo):
    v=value.strip().lower().rstrip('.')
    try:
        ip=ipaddress.ip_address(v)
        if ip.version!=4 or not ip.is_global: raise ValueError
        return v,{str(ip)}
    except ValueError:
        if re.fullmatch(r'[0-9.]+',v): raise Stop(L('IP phải là IPv4 công khai.', 'The IP must be a public IPv4 address.', 'Die IP muss eine öffentliche IPv4-Adresse sein.')) from None
    if len(v)>253 or '.' not in v or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',x) for x in v.split('.')): raise Stop(L('Nhập IPv4 hoặc tên miền, không kèm https, cổng hay đường dẫn.', 'Enter an IPv4 address or domain without https, a port or a path.', 'IPv4-Adresse oder Domain ohne https, Port oder Pfad eingeben.'))
    try: ips={a[4][0] for a in resolve(v,None,socket.AF_INET,socket.SOCK_DGRAM)}
    except OSError: raise Stop(L('Tên miền chưa phân giải. Nhập IPv4 công khai của VPS.', 'The domain did not resolve. Enter the public IPv4 address of the VPS.', 'Die Domain konnte nicht aufgelöst werden. Öffentliche IPv4-Adresse des VPS eingeben.')) from None
    if not ips or not all(ipaddress.ip_address(x).is_global for x in ips): raise Stop(L('Tên miền phải trỏ đến IPv4 công khai.', 'The domain must resolve to a public IPv4 address.', 'Die Domain muss auf eine öffentliche IPv4-Adresse auflösen.'))
    return v,ips

def public_ip():
    try:
        with urllib.request.urlopen('https://api.ipify.org',timeout=8) as r: v=r.read(80).decode().strip()
        ip=ipaddress.ip_address(v)
        if ip.version==4 and ip.is_global: return str(ip)
    except Exception: pass
    return None

def check_listeners(output):
    """Only the Ubuntu resolved loopback stub is exempt; never a wildcard DNS socket."""
    for line in output.splitlines():
        parts=line.split()
        if len(parts)<5: continue
        host,_,port=parts[4].rpartition(':')
        if port not in ('53','80','443','5335','51820','8888','8080','8443'): continue
        owners=re.findall(r'\("([^"\n]+)",pid=\d+,fd=\d+\)',line)
        if (port=='53' and host in ('127.0.0.53','127.0.0.54','127.0.0.53%lo','127.0.0.54%lo')
                and owners and all(x in ('systemd-resolve','systemd-resolved') for x in owners)):
            continue
        raise Stop((L('Cổng ', 'Port ', 'Port ') + str(port) + L(' đang được dịch vụ khác dùng. Hãy dùng VPS sạch.', ' is already used by another service. Use a clean VPS.', ' wird bereits von einem anderen Dienst verwendet. Neuen VPS nutzen.')))

def prepare_host_dns(resolv=Path('/etc/resolv.conf'), upstream=Path('/run/systemd/resolve/resolv.conf'), stub=Path('/run/systemd/resolve/stub-resolv.conf'), execute=run):
    """Keep the host's provider DNS reachable when upstream Pi-hole disables its stub.
    Only migrate the standard resolved symlink; never overwrite a custom resolv.conf.
    Validate actual DNS before allowing the Pi-hole install. No resolver stop here.
    """
    def works():
        answer=execute(['dig','github.com','A','+short','+time=4','+tries=1'],ok=True) or ''
        return bool(re.search(r'^\d+\.\d+\.\d+\.\d+$',answer,re.M) and execute(['getent','ahostsv4','github.com'],ok=True))
    def replace_link(target):
        # Private temp directory, same filesystem, atomic replacement of the link itself.
        with tempfile.TemporaryDirectory(prefix='.golden-dns-',dir=resolv.parent) as tmp:
            link=Path(tmp)/'link'; link.symlink_to(target); os.replace(link,resolv)
    if not resolv.is_symlink() or resolv.resolve()!=stub:
        if re.search(r'^\s*nameserver\s+127\.0\.0\.(53|54)(?:\s|$)',resolv.read_text(),re.M):
            raise Stop(L('DNS máy dùng cấu hình stub tùy chỉnh. Dừng để Muse kiểm tra; không ghi đè.', 'The host uses a custom DNS stub configuration. Stop and review it; do not overwrite.', 'Der Host verwendet eine eigene DNS-Stub-Konfiguration. Anhalten und prüfen; nicht überschreiben.'))
        if not works(): raise Stop(L('DNS máy chưa hoạt động. Bấm 1 để thử lại.', 'Host DNS is not working. Press 1 to retry.', 'Host-DNS funktioniert nicht. Zum Wiederholen 1 drücken.'))
        return
    if execute(['systemctl','is-active','systemd-resolved'],ok=True)!='active':
        raise Stop(L('DNS mặc định của Ubuntu chưa hoạt động. Dừng để Muse kiểm tra.', 'Default Ubuntu DNS is not working. Stop and investigate.', 'Ubuntu-Standard-DNS funktioniert nicht. Anhalten und prüfen.'))
    try:
        servers=[x.split()[1] for x in upstream.read_text().splitlines() if x.split()[:1]==['nameserver'] and len(x.split())>=2]
        if not any(not ipaddress.ip_address(x).is_loopback and not ipaddress.ip_address(x).is_unspecified for x in servers): raise ValueError
    except (OSError,ValueError):
        raise Stop(L('Chưa có DNS upstream của VPS. Không đổi cấu hình DNS; bấm 1 để thử lại.', 'No host DNS upstream is available. DNS configuration was not changed; press 1 to retry.', 'Kein DNS-Upstream verfügbar. DNS-Konfiguration unverändert; zum Wiederholen 1 drücken.')) from None
    old=os.readlink(resolv)
    replace_link(str(upstream))
    try:
        if not works(): raise Stop(L('DNS upstream chưa hoạt động. Đã khôi phục cấu hình cũ; bấm 1 để thử lại.', 'DNS upstream is not working. The old configuration was restored; press 1 to retry.', 'DNS-Upstream funktioniert nicht. Alte Konfiguration wiederhergestellt; zum Wiederholen 1 drücken.'))
    except BaseException:
        replace_link(old)
        raise

def preflight(existing=False, ssh=True):
    if os.geteuid()!=0: raise Stop(L('Thiếu quyền quản trị. Đăng nhập bằng tài khoản có sudo.', 'Administrative privileges are required. Log in using an account with sudo.', 'Administratorrechte erforderlich. Mit einem sudo-Konto anmelden.'))
    if not ssh: raise Stop(L('Hãy đăng nhập SSH trực tiếp vào VPS mới, không qua VPN cũ.', 'Connect by SSH directly to the new VPS, not via an old VPN.', 'Direkt per SSH mit dem neuen VPS verbinden, nicht über ein altes VPN.'))
    release=dict(x.split('=',1) for x in Path('/etc/os-release').read_text().splitlines() if '=' in x)
    if release.get('ID','').strip('"')!='ubuntu' or release.get('VERSION_ID','').strip('"') not in ('22.04','24.04'): raise Stop(L('Hãy tạo VPS Ubuntu 22.04 hoặc 24.04.', 'Use an Ubuntu 22.04 or 24.04 VPS.', 'Einen VPS mit Ubuntu 22.04 oder 24.04 verwenden.'))
    if os.uname().machine not in ('x86_64','aarch64'): raise Stop(L('Hãy chọn VPS AMD64 hoặc ARM64.', 'Use an AMD64 or ARM64 VPS.', 'Einen AMD64- oder ARM64-VPS verwenden.'))
    if Path('/proc/1/comm').read_text().strip()!='systemd': raise Stop(L('Hãy dùng VPS đầy đủ có systemd, không dùng container.', 'Use a full VPS with systemd, not a container.', 'Einen vollständigen VPS mit systemd verwenden, keinen Container.'))
    mem={x.split(':')[0]:int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith(('MemTotal:','MemAvailable:'))}
    if mem.get('MemTotal',0)<900*1024 or mem.get('MemAvailable',0)<350*1024: raise Stop(L('RAM chưa đủ. Chọn VPS từ 1 GB RAM, khuyến nghị 2 GB.', 'Insufficient RAM. Use a VPS with at least 1 GB RAM; 2 GB recommended.', 'Zu wenig RAM. Mindestens 1 GB RAM verwenden; 2 GB empfohlen.'))
    if shutil.disk_usage('/').free<5*1024**3: raise Stop(L('Ổ đĩa còn ít. Hãy dành ít nhất 5 GiB trống.', 'Insufficient free disk space. Keep at least 5 GiB free.', 'Zu wenig freier Speicher. Mindestens 5 GiB freihalten.'))
    if run(['getent','ahostsv4','github.com'],ok=True) is None: raise Stop(L('DNS hiện tại không hoạt động. Chọn VPS có kết nối Internet bình thường.', 'Current DNS is not working. Use a VPS with a working Internet connection.', 'Aktuelles DNS funktioniert nicht. VPS mit funktionierender Internetverbindung verwenden.'))
    routes=run(['ip','-j','route','get','1.1.1.1']); wan=json.loads(routes)[0]['dev']
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,15}',wan) or wan=='wg0': raise Stop(L('Không xác định được mạng Internet trực tiếp. Hãy dùng VPS sạch.', 'Cannot identify direct Internet connectivity. Use a clean VPS.', 'Direkte Internetverbindung nicht erkennbar. Neuen VPS verwenden.'))
    if existing: return wan
    footprints=(Path('/etc/pihole'),Path('/opt/wg-golden'),Path('/etc/wg-golden.env'),
                Path('/opt/golden-max-v1.3'),Path('/opt/golden-max-v1.4'),
                Path('/opt/golden-ops-v1'),Path('/var/lib/golden-max'),APP,STATE)
    if any(p.exists() or p.is_symlink() for p in footprints) or any(Path('/etc/wireguard').glob('*.conf')) or shutil.which('pihole',path=SAFE_PATH):
        raise Stop(L('Máy đã có VPN/DNS hoặc dữ liệu cũ. Hãy dùng VPS sạch.', 'Existing VPN/DNS or old data found. Use a clean VPS.', 'Vorhandenes VPN/DNS oder alte Daten erkannt. Neuen VPS verwenden.'))
    if 'Status: active' in (run(['ufw','status'],ok=True) or ''): raise Stop(L('Máy có UFW đang bật. Dùng VPS sạch với firewall mặc định của nhà cung cấp.', "UFW is active. Use a clean VPS with the provider's default firewall.", 'UFW ist aktiv. Neuen VPS mit Standard-Firewall des Anbieters verwenden.'))
    for r in json.loads(run(['ip','-j','route','show'])):
        dst=r.get('dst','default')
        if dst!='default' and ipaddress.ip_network(dst,strict=False).overlaps(ipaddress.ip_network(NET)): raise Stop(L('Mạng máy chủ trùng mạng VPN. Hãy chọn VPS khác.', 'The host network overlaps the VPN network. Use a different VPS.', 'Das Host-Netz überschneidet sich mit dem VPN-Netz. Anderen VPS verwenden.'))
    check_listeners(run(['ss','-H','-lntup']))
    return wan

def apt(*pkgs):
    env=dict(os.environ,DEBIAN_FRONTEND='noninteractive',NEEDRESTART_MODE='a')
    opts=['apt-get','-o','DPkg::Lock::Timeout=180','-o','Acquire::Retries=3']
    if run([*opts,'-o','APT::Update::Error-Mode=any','update'],timeout=600,env=env,ok=True) is None:
        raise Stop(L('APT không cập nhật được metadata có chữ ký. Kiểm tra mirror Ubuntu chính thức; không ép dùng metadata cũ.', 'APT could not refresh signed metadata. Check official Ubuntu mirrors; do not force stale metadata.', 'APT konnte signierte Metadaten nicht aktualisieren. Offizielle Ubuntu-Spiegel prüfen; keine veralteten Metadaten erzwingen.'))
    if run([*opts,'install','-y','--no-install-recommends',*pkgs],timeout=1800,env=env,ok=True) is None:
        raise Stop(L('APT không tải/cài được gói đã xác thực; giữ checkpoint.', 'APT could not download/install authenticated packages; keep checkpoint.', 'APT konnte authentifizierte Pakete nicht laden/installieren; Checkpoint behalten.'))

WG_DROPIN='[Unit]\nRequires=golden-clean-firewall.service\nAfter=golden-clean-firewall.service\n'
# Pi-hole upstream unit has Before=nss-lookup.target while wg-quick has
# After=nss-lookup.target. Pi-hole must also start after wg0 to bind
# 10.66.66.1, which formed wg -> nss-lookup -> pihole -> wg cycle and
# systemd deleted the wg-quick job at reboot. Ordering dependencies cannot
# be cleared by a drop-in, so WG_UNIT below is a full
# instance override without nss-lookup, preserving firewall -> wg -> pihole.
PIHOLE_DROPIN='[Unit]\nRequires=golden-clean-firewall.service wg-quick@wg0.service unbound.service\nAfter=golden-clean-firewall.service wg-quick@wg0.service unbound.service\n'
PIHOLE_DROPIN_OLD='[Unit]\nRequires=golden-clean-firewall.service wg-quick@wg0.service unbound.service\nAfter=golden-clean-firewall.service wg-quick@wg0.service unbound.service\n'
WG_UNIT='''[Unit]
Description=WireGuard via wg-quick(8) for %I
After=network-online.target golden-clean-firewall.service
Wants=network-online.target
Requires=golden-clean-firewall.service
Documentation=man:wg-quick(8) man:wg(8)
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/wg-quick up %i
ExecStop=/usr/bin/wg-quick down %i
Environment=WG_ENDPOINT_RESOLUTION_RETRIES=infinity
[Install]
WantedBy=multi-user.target
'''
def svc(*args): return run(['systemctl',*args],timeout=120)
def svc_status(name):
    result=run(['systemctl','is-active',name],ok=True)
    if result=='active': return 'active'
    return run(['systemctl','show',name,'-p','ActiveState','--value'],ok=True) or 'unknown'

BOOT_UNITS_ROOT=Path('/etc/systemd/system')
BOOT_MIGRATION_DONE=Path('/var/lib/golden-max/migration-done.json')


def _boot_path_mode(path, *, directory=False, missing=False):
    import stat
    try:
        info=path.lstat()
    except FileNotFoundError:
        if missing: return None
        raise Stop(L('Thiếu đường dẫn systemd hoặc dấu mốc Dashboard.', 'Missing systemd path or Dashboard marker.', 'Systemd-Pfad oder Dashboard-Markierung fehlt.')) from None
    good_kind=stat.S_ISDIR(info.st_mode) if directory else (stat.S_ISREG(info.st_mode) and info.st_nlink==1)
    if not good_kind or info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise Stop(L('Đường dẫn systemd hoặc dấu mốc Dashboard không an toàn.', 'Unsafe systemd path or Dashboard marker.', 'Unsicherer Systemd-Pfad oder Dashboard-Markierung.'))
    return info.st_mode


def _boot_migration_done(marker):
    path=Path(marker)
    if _boot_path_mode(path,missing=True) is None:
        return False
    _boot_path_mode(path.parent,directory=True)
    try: result=json.loads(path.read_text())
    except (OSError,ValueError):
        raise Stop(L('Dấu mốc Dashboard không đọc được.', 'Cannot read the Dashboard marker.', 'Dashboard-Markierung nicht lesbar.')) from None
    if not isinstance(result,dict) or result.get('version')!='1.4':
        raise Stop(L('Dấu mốc Dashboard không đúng phiên bản.', 'Unexpected Dashboard marker version.', 'Unerwartete Version der Dashboard-Markierung.'))
    return True


def ensure_boot_units(s,root=BOOT_UNITS_ROOT,execute=None,marker=None):
    execute=execute or svc
    done=set(s.get('done',[]))
    if 'wireguard' not in done: return
    root=Path(root)
    _boot_path_mode(root,directory=True)
    completed='golden' in done and _boot_migration_done(BOOT_MIGRATION_DONE if marker is None else marker)
    plan=[]
    for rel,text,old in (('wg-quick@wg0.service',WG_UNIT,None),('wg-quick@wg0.service.d/golden-clean.conf',WG_DROPIN,WG_DROPIN),
                         ('pihole-FTL.service.d/golden-clean.conf',PIHOLE_DROPIN,PIHOLE_DROPIN_OLD)):
        path=root/rel
        _boot_path_mode(path.parent,directory=True,missing=True)
        mode=_boot_path_mode(path,missing=True)
        current=path.read_bytes() if mode is not None else None
        if current is not None and current not in (text.encode(),old.encode() if old is not None else None):
            raise Stop(L('Unit systemd khác cấu hình dự kiến; không ghi đè.', 'Systemd unit differs from expected configuration; not overwritten.', 'Systemd-Unit weicht von der erwarteten Konfiguration ab; nicht überschrieben.'))
        if current!=text.encode():
            plan.append((path,text))
    # Do not let a local/template/volatile override silently reintroduce
    # After=nss-lookup.target. systemctl has the complete effective search path.
    for name in ('wg-quick@wg0.service','pihole-FTL.service'):
        allowed=str(root/(name+'.d')/'golden-clean.conf')
        paths=execute('show',name,'-p','DropInPaths','--value')
        if isinstance(paths,str) and any(p!=allowed for p in paths.split()):
            raise Stop(L('Unit systemd có drop-in ngoài bộ cài; không sửa.', 'Systemd unit has an external drop-in; not changed.', 'Systemd-Unit hat ein externes Drop-in; unverändert.'))
    for path,text in plan:
        atomic(path,text,0o644)
    # A previous interruption can leave approved bytes on disk with an old
    # manager graph. Reload even on an otherwise idempotent repeat.
    execute('daemon-reload')
    units=['golden-clean-firewall.service','wg-quick@wg0.service','unbound.service']
    if 'dns' in done: units.append('pihole-FTL.service')
    # 'golden' is the legacy provisioning stage, not proof the broker unit
    # has been installed. Let migrate() own first service start.
    if completed: units += ['golden-max-broker.service','golden-clean-dashboard.service']
    for u in units: execute('enable',u)
    for u in units: execute('start',u)
def unit(name,text): atomic(Path('/etc/systemd/system')/name,text,0o644,replace=False)
def install_service(name,text,start=True):
    unit(name,text); svc('daemon-reload')
    if '[Install]' in text: svc('enable',name)
    if start: svc('start',name)

def stage_packages(s): apt('wireguard-tools','dnsutils','iptables','qrencode','curl','ca-certificates','git','sqlite3','python3','iproute2','procps','python3-cryptography')

def _firewall_snapshot(script, option):
    # Read-only mode of the exact reviewed script. Never parse by executing rules.
    try:
        p=subprocess.run(['/bin/bash',str(script),option],stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         env=dict(os.environ,PATH=SAFE_PATH,LC_ALL='C'),timeout=55)
    except (OSError,subprocess.TimeoutExpired):
        raise Stop(L('Không đọc được firewall. Kiểm tra iptables/ip6tables; chưa phê duyệt rule nào.', 'Firewall review unavailable. Check iptables/ip6tables; no rules were approved.', 'Firewall-Prüfung nicht verfügbar. iptables/ip6tables prüfen; keine Regeln genehmigt.')) from None
    if p.returncode!=0 or len(p.stdout)>131072:
        raise Stop(L('Rà soát firewall thất bại: chain quản lý, quyền đọc bảng hoặc định dạng snapshot không đúng. Không flush hoặc phê duyệt trạng thái này.', 'Firewall review failed: managed rules, table access or snapshot format do not match. Do not flush or approve this state.', 'Firewall-Prüfung fehlgeschlagen: verwaltete Regeln, Tabellenzugriff oder Snapshot-Format stimmen nicht. Nicht leeren oder genehmigen.'))
    if any(c!=10 and not 32<=c<=126 for c in p.stdout) or (p.stdout and not p.stdout.endswith(b'\n')):
        raise Stop(L('Kết quả firewall chứa ký tự không hỗ trợ. Chưa phê duyệt rule nào.', 'Firewall review contains unsupported characters. No rules were approved.', 'Firewall-Prüfung enthält nicht unterstützte Zeichen. Keine Regeln genehmigt.'))
    return p.stdout

def _approval_bytes(path):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError:
        raise Stop(L('Đường dẫn phê duyệt firewall không an toàn. Không thay đổi phê duyệt.', 'Unsafe firewall approval path. No approval was changed.', 'Unsicherer Firewall-Genehmigungspfad. Keine Genehmigung geändert.')) from None
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_gid!=os.getegid()
            or st.st_nlink!=1 or stat.S_IMODE(st.st_mode)!=0o600 or st.st_size>131072):
            raise Stop(L('File phê duyệt firewall không an toàn. Yêu cầu file thường root-only (0600).', 'Unsafe firewall approval file. Expected a root-only regular file (0600).', 'Unsichere Firewall-Genehmigungsdatei. Reguläre root-only-Datei (0600) erforderlich.'))
        data=f.read(131073)
        if len(data)>131072:
            raise Stop(L('File phê duyệt firewall quá lớn.', 'Firewall approval file is too large.', 'Firewall-Genehmigungsdatei zu groß.'))
        return data

def approve_clean_firewall(root=None,ask=input,review=None,check=None,show=print):
    """First clean-install guard only; no rule edits and no silent approval.
    Existing, unsafe, or changed approvals are never overwritten.
    """
    root=APP if root is None else Path(root)
    script=root/'firewall.sh'
    review=review or (lambda option:_firewall_snapshot(script,option))
    check=check or (lambda:run(['/bin/bash',str(script),'--check'],ok=True) is not None)
    if check():
        return
    paths=(root/'firewall.approved',root/'firewall.extended.approved')
    options=('--review','--review-extra')
    old=tuple(_approval_bytes(p) for p in paths)
    seen=tuple(review(o) for o in options)
    if any(a is not None and a!=b for a,b in zip(old,seen)):
        raise Stop(L('Firewall khác bản đã phê duyệt. Dừng và rà soát chính sách máy chủ; không ghi đè phê duyệt.', 'Firewall differs from an existing approval. Stop and review the host policy; do not overwrite approvals.', 'Firewall weicht von bestehender Genehmigung ab. Host-Richtlinie prüfen; Genehmigungen nicht überschreiben.'))
    if all(a is not None for a in old) or not any(seen):
        raise Stop(L('Firewall exact-check thất bại dù không có rule mới để duyệt. Kiểm tra chain quản lý và quyền file.', 'Firewall exact-check failed despite no new rules to approve. Check the managed chains and file permissions.', 'Firewall-Exact-Check fehlgeschlagen, obwohl keine neuen Regeln vorliegen. Verwaltete Chains und Dateirechte prüfen.'))
    # The digest binds both ordered sets, not just a count or provider name.
    digest=hashlib.sha256(len(seen[0]).to_bytes(8,'big')+seen[0]+seen[1]).hexdigest()
    show(L('\nRà soát firewall: chính sách nền bên ngoài chain Golden quản lý.', '\nFirewall review: existing host policy outside the Golden-managed chains.', '\nFirewall-Prüfung: bestehende Host-Richtlinie außerhalb der Golden-Chains.'))
    for title,data in zip((L('Rule nền', 'Base rules', 'Basisregeln'),L('Bảng và chain mở rộng', 'Extended tables and chains', 'Erweiterte Tabellen und Chains')),seen):
        show(title+':')
        show(data.decode('ascii').rstrip() if data else L('(trống)', '(empty)', '(leer)'))
    show(L('Đối chiếu từng rule với chính sách nhà cung cấp hoặc máy tự quản. Giữ nguyên SSH và dịch vụ nhà cung cấp.', 'Review every rule against your provider or self-managed policy. Keep SSH and provider services intact.', 'Jede Regel mit Anbieter- oder eigener Richtlinie vergleichen. SSH und Anbieterdienste erhalten.'))
    show(L('Không phê duyệt rule lạ. Không mở DNS 53 hoặc Dashboard 8888 ra Internet.', 'Do not approve unfamiliar rules. Do not expose DNS 53 or Dashboard 8888 on the public Internet.', 'Unbekannte Regeln nicht genehmigen. DNS 53 oder Dashboard 8888 nicht im Internet freigeben.'))
    show(L('Firewall cloud, NAT ngoài VPS và rule nftables riêng không nằm trong kiểm tra này.', 'Cloud firewalls, external NAT and unrelated native nftables rules are outside this review.', 'Cloud-Firewalls, externes NAT und separate native nftables-Regeln sind nicht Teil dieser Prüfung.'))
    show(L('SHA-256 snapshot: ', 'Snapshot SHA-256: ', 'Snapshot-SHA-256: ')+digest)
    token='APPROVE '+socket.gethostname()+' '+digest[:12]
    if ask(L('Nhập ', 'Type ', 'Eingeben: ')+token+L(' để phê duyệt đúng các rule theo thứ tự này; Enter để dừng: ', ' to approve these exact ordered rules, or press Enter to stop: ', ' zur Genehmigung exakt dieser geordneten Regeln, oder Enter zum Anhalten: '))!=token:
        raise Stop(L('Chưa phê duyệt firewall. Giữ nguyên firewall và checkpoint hiện có.', 'Firewall approval declined. The existing firewall and checkpoint are preserved.', 'Firewall-Genehmigung abgelehnt. Vorhandene Firewall und Checkpoint bleiben erhalten.'))
    if tuple(review(o) for o in options)!=seen or tuple(_approval_bytes(p) for p in paths)!=old:
        raise Stop(L('Firewall hoặc file phê duyệt thay đổi trong lúc rà soát. Không lưu phê duyệt mới.', 'Firewall or approval files changed during review. No new approval was saved.', 'Firewall oder Genehmigungsdateien wurden während der Prüfung geändert. Keine neue Genehmigung gespeichert.'))
    created=[]
    try:
        for path,prior,data in zip(paths,old,seen):
            if prior is not None:continue
            # Atomic publication of an exclusive, private file; never replace an approval.
            with tempfile.TemporaryDirectory(prefix='.firewall-approval-',dir=root) as tmp:
                candidate=Path(tmp)/'snapshot'
                with candidate.open('xb') as f:
                    os.fchmod(f.fileno(),0o600);f.write(data);f.flush();os.fsync(f.fileno())
                os.link(candidate,path,follow_symlinks=False)
                created.append(path)
                candidate.unlink()
            _fsync_dir(root)
        if not check():
            raise Stop(L('Firewall thay đổi hoặc exact-check vẫn lỗi. Không giữ phê duyệt mới.', 'Firewall changed or exact-check still failed. New approvals were not retained.', 'Firewall geändert oder Exact-Check weiterhin fehlgeschlagen. Neue Genehmigungen nicht behalten.'))
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        _fsync_dir(root)
        raise
    show(L('PASS: firewall exact-check; chỉ lưu dữ liệu phê duyệt root-only.', 'PASS: firewall exact-check; only root-only approval metadata was saved.', 'PASS: Firewall-Exact-Check; nur root-only-Genehmigungsdaten gespeichert.'))

def require_approved_firewall():
    if run(['/bin/bash',str(APP/'firewall.sh'),'--check'],ok=True) is None:
        raise Stop(L('Firewall exact-check thất bại ở checkpoint hiện có. Đối chiếu rule hiện tại và snapshot đã duyệt; không flush hay tự phê duyệt thay đổi.', 'Firewall exact-check failed on the existing checkpoint. Review the current rules and approved snapshot; never flush or auto-approve drift.', 'Firewall-Exact-Check am vorhandenen Checkpoint fehlgeschlagen. Aktuelle Regeln und genehmigten Snapshot prüfen; nie leeren oder Abweichungen automatisch genehmigen.'))

def stage_guard(s):
    atomic(APP/'wan',s['wan']+'\n',replace=False)
    install_service('golden-clean-firewall.service','''[Unit]
Description=Golden VPN private network guard
After=netfilter-persistent.service network-online.target
Wants=network-online.target
Before=wg-quick@wg0.service pihole-FTL.service
[Service]
Type=oneshot
ExecStart=/opt/golden-clean/firewall.sh
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
''')
    svc('restart','golden-clean-firewall.service')
    approve_clean_firewall()
    atomic('/etc/sysctl.d/91-golden-clean.conf','net.ipv4.ip_forward=1\n',0o644,replace=False)
    run(['sysctl','-w','net.ipv4.ip_forward=1'])

def prepare_unbound_anchor(root=Path('/var/lib/unbound/root.key')):
    account=pwd.getpwnam('unbound')
    directory=root.parent
    directory.mkdir(mode=0o755,parents=True,exist_ok=True)
    if directory.is_symlink() or not directory.is_dir():
        raise Stop(L('Thư mục DNSSEC không an toàn.', 'Unsafe DNSSEC directory.', 'Unsicheres DNSSEC-Verzeichnis.'))
    if root.is_symlink() or (root.exists() and not root.is_file()):
        raise Stop(L('Tệp DNSSEC root.key không an toàn.', 'Unsafe DNSSEC root.key file.', 'Unsichere DNSSEC-Datei root.key.'))
    if not root.exists() or root.stat().st_size==0:
        # unbound-anchor returns 1 when it updates the anchor; validate the file
        # and the running resolver below rather than treating 1 as a failure.
        with tempfile.TemporaryDirectory(prefix='.golden-anchor-',dir=directory) as tmp:
            candidate=Path(tmp)/'root.key'
            run(['unbound-anchor','-a',str(candidate)],timeout=120,ok=True)
            if candidate.is_symlink() or not candidate.is_file() or not candidate.stat().st_size:
                raise Stop(L('unbound-anchor chưa tạo được DNSSEC root.key.', 'unbound-anchor could not create DNSSEC root.key.', 'unbound-anchor konnte DNSSEC root.key nicht erzeugen.'))
            os.chown(candidate,account.pw_uid,account.pw_gid)
            candidate.chmod(0o644)
            os.replace(candidate,root)
    os.chown(directory,account.pw_uid,account.pw_gid)
    os.chown(root,account.pw_uid,account.pw_gid)
    root.chmod(0o644)


def stage_unbound(s):
    Path('/etc/unbound/unbound.conf.d').mkdir(parents=True,mode=0o755,exist_ok=True)
    Path('/etc/unbound').chmod(0o755); Path('/etc/unbound/unbound.conf.d').chmod(0o755)
    atomic('/etc/unbound/unbound.conf.d/golden-clean.conf','''server:
    interface: 127.0.0.1
    port: 5335
    do-ip4: yes
    do-ip6: no
    access-control: 127.0.0.0/8 allow
    hide-identity: yes
    hide-version: yes
    harden-glue: yes
    harden-dnssec-stripped: yes
    edns-buffer-size: 1232
    prefetch: yes
''',0o644,replace=False)
    apt('unbound','unbound-anchor'); prepare_unbound_anchor(); run(['unbound-checkconf']); svc('enable','unbound'); svc('restart','unbound')
    if svc('is-active','unbound')!='active': raise Stop(L('Unbound chưa hoạt động.', 'Unbound is not running.', 'Unbound läuft nicht.'))
    if not dns_answer('127.0.0.1','example.com',5335): raise Stop(L('Unbound chưa phân giải được DNS. Bấm 1 để thử lại.', 'Unbound did not resolve DNS. Press 1 to retry.', 'Unbound konnte DNS nicht auflösen. Zum Wiederholen 1 drücken.'))
    signed=run(['dig','@127.0.0.1','-p','5335','cloudflare.com','A','+dnssec','+time=4','+tries=1'])
    if not re.search(r'^;; flags:.*\bad\b',signed,re.M): raise Stop(L('Unbound chưa xác nhận DNSSEC.', 'Unbound did not validate DNSSEC.', 'Unbound konnte DNSSEC nicht validieren.'))
    bogus=run(['dig','@127.0.0.1','-p','5335','dnssec-failed.org','A','+dnssec','+time=4','+tries=1'])
    if 'status: SERVFAIL' not in bogus: raise Stop(L('Unbound chưa từ chối DNSSEC lỗi.', 'Unbound did not reject invalid DNSSEC.', 'Unbound hat ungültiges DNSSEC nicht abgelehnt.'))

# The previously reviewed official Pi-hole v6.7 reference. This pins the
# initial executable only (not its subsequent Core/Web/FTL/APT downloads).
PIHOLE_INSTALLER_COMMIT='f961c0b318cbfdb2e3e628e2f60c35952a915968'
PIHOLE_INSTALLER_SHA='755d4fe51cdfa29352df9e172f950acbe4da1d0a497ed9f3ba6e72c4c4bc29ba'
PIHOLE_INSTALLER_SOURCES=(
    'https://raw.githubusercontent.com/pi-hole/pi-hole/'+PIHOLE_INSTALLER_COMMIT+'/automated%20install/basic-install.sh',
    'https://codeload.github.com/pi-hole/pi-hole/tar.gz/'+PIHOLE_INSTALLER_COMMIT,
)
def file_digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()

def pihole_receipt(script,complete=False,source=None):
    # Evidence, never an authorization to run an untrusted file.
    if complete and source is None:
        source=json.loads((STATE/'pihole-receipt.json').read_text()).get('source','UNKNOWN')
    report={'source':source or 'UNKNOWN','installer_pin':PIHOLE_INSTALLER_COMMIT,'sha256':file_digest(script),
            'verified_chain':False,'completed':complete,'time':int(time.time())}
    if complete:
        for label,root in [('core','/etc/.pihole'),('web','/var/www/html/admin')]:
            def git(*args):
                return run(['git','-c','safe.directory='+root,'-C',root,*args],ok=True,timeout=15) or 'UNKNOWN'
            report[label]={'version':git('describe','--tags','--always'),'commit':git('rev-parse','HEAD'),
                           'tree':git('rev-parse','HEAD^{tree}')}
        for label,path in [('ftl','/usr/bin/pihole-FTL'),('cli','/usr/local/bin/pihole')]:
            f=Path(path)
            report[label]={'sha256':file_digest(f) if f.is_file() else 'UNKNOWN'}
        report['ftl']['version']=run(['pihole-FTL','tag'],ok=True) or 'UNKNOWN'
        core_script=Path('/etc/.pihole/automated install/basic-install.sh')
        if core_script.is_file():report['core']['installer_sha256']=file_digest(core_script)
    atomic(STATE/'pihole-receipt.json',json.dumps(report,sort_keys=True)+'\n')

def fetch_pihole(installer):
    # Download only the reviewed bytes. Both official GitHub routes share a
    # publisher/account failure domain. Cache use requires the same exact pin.
    for i,url in enumerate(PIHOLE_INSTALLER_SOURCES):
        with tempfile.TemporaryDirectory(dir=STATE) as folder:
            tmp=Path(folder)/'download'
            result=run(['curl','-q','--proto','=https','--proto-redir','=https','--tlsv1.2','-fLsS','--max-time','90','--max-filesize','2097152','-o',str(tmp),url],timeout=100,ok=True)
            if result is None or not tmp.is_file() or not 0<tmp.stat().st_size<=2*1024*1024:
                continue
            try:
                if i==0: data=tmp.read_bytes()
                else:
                    with tarfile.open(tmp,'r:gz') as archive:
                        member=archive.getmember('pi-hole-'+PIHOLE_INSTALLER_COMMIT+'/automated install/basic-install.sh')
                        if not member.isfile() or not 0<member.size<=2*1024*1024: continue
                        with archive.extractfile(member) as f: data=f.read(2*1024*1024+1)
            except (OSError,KeyError,tarfile.TarError):
                continue
            if hashlib.sha256(data).hexdigest()!=PIHOLE_INSTALLER_SHA: continue
            atomic_bytes(installer,data)
            pihole_receipt(installer,source=url)
            return
    try:
        cached=blocklists.safe_read(installer,2*1024*1024)
    except (OSError,blocklists.FeedError): cached=b''
    if cached and hashlib.sha256(cached).hexdigest()==PIHOLE_INSTALLER_SHA:
        pihole_receipt(installer,source='verified cache')
        return
    raise Stop(L('Không tải được bộ cài Pi-hole đúng SHA từ cả hai nguồn; cache không hợp lệ.', 'Both official Pi-hole installer routes failed or did not match the pinned SHA; no verified cache.', 'Beide offiziellen Pi-hole-Installer-Quellen fehlgeschlagen oder SHA stimmt nicht; kein verifizierter Cache.'))

def stage_pihole(s):
    prepare_host_dns()
    p=Path('/etc/pihole/pihole.toml')
    if not p.exists(): atomic(p,'[dns]\nupstreams = ["127.0.0.1#5335"]\ninterface = "lo"\nlisteningMode = "BIND"\nqueryLogging = false\n[misc]\nprivacylevel = 2\n[database]\nmaxDBdays = 7\n[webserver]\nport = ""\n',0o640)
    if not shutil.which('pihole-FTL',path=SAFE_PATH) or not shutil.which('pihole',path=SAFE_PATH) or not Path('/etc/pihole/gravity.db').exists():
        installer=STATE/'pihole-install.sh'
        fetch_pihole(installer)
        run(['bash',str(installer),'--unattended'],timeout=1800,env=dict(os.environ,DEBIAN_FRONTEND='noninteractive',NEEDRESTART_MODE='a'),no_tty=True)
        pihole_receipt(installer,True)
    run(['pihole-FTL','--config','webserver.port','']); svc('stop','pihole-FTL')
    if not run(['getent','ahostsv4','github.com'],ok=True): raise Stop(L('DNS máy chưa hoạt động sau bước Pi-hole. Bấm 1 để thử lại.', 'Host DNS is not working after Pi-hole setup. Press 1 to retry.', 'Host-DNS funktioniert nach Pi-hole-Setup nicht. Zum Wiederholen 1 drücken.'))

def key(path,gen):
    if not path.exists(): atomic(path,run(['wg',gen])+'\n',replace=False)
    v=path.read_text().strip()
    if not re.fullmatch(r'[A-Za-z0-9+/]{43}=',v): raise Stop(L('Khóa VPN không hợp lệ. Không tự tạo đè khóa cũ.', 'Invalid VPN key. Existing keys will not be overwritten.', 'Ungültiger VPN-Schlüssel. Vorhandene Schlüssel werden nicht überschrieben.'))
    return v

def make_profiles(endpoint,server_pub,records):
    result={}
    for name,i,priv,pub,psk in records:
        addr=f'10.66.66.{i}'
        allowed=NET if name=='HOME+' else '0.0.0.0/0, ::/0'
        ipv6='' if name=='HOME+' else f', {V6}{i}/128'
        result[name]=f'[Interface]\nPrivateKey = {priv}\nAddress = {addr}/32{ipv6}\nDNS = {SERVER}\n\n[Peer]\nPublicKey = {server_pub}\nPresharedKey = {psk}\nEndpoint = {endpoint}:{PORT}\nAllowedIPs = {allowed}\nPersistentKeepalive = 25\n'
    return result

def stage_wireguard(s):
    k=STATE/'keys'; k.mkdir(mode=0o700,exist_ok=True)
    priv=key(k/'server','genkey'); pub=run(['wg','pubkey'],priv+'\n')
    records=[]
    for name,i in (('HOME+',7),('Full-Tunnel',8)):
        c=key(k/f'client-{i}','genkey'); p=run(['wg','pubkey'],c+'\n'); psk=key(k/f'psk-{i}','genpsk'); records.append((name,i,c,p,psk))
    config=f'[Interface]\nAddress = {SERVER}/24, {V6}1/64\nListenPort = {PORT}\nPrivateKey = {priv}\n'
    for name,i,c,p,psk in records:
        ips=f'10.66.66.{i}/32'+(f', {V6}{i}/128' if i==8 else '')
        config+=f'\n# {name}\n[Peer]\nPublicKey = {p}\nPresharedKey = {psk}\nAllowedIPs = {ips}\n'
    Path('/etc/wireguard').mkdir(mode=0o700,exist_ok=True)
    atomic('/etc/wireguard/wg0.conf',config,replace=False)
    for n,body in make_profiles(s['endpoint'],pub,records).items():
        f=STATE/'clients'/f'{n}.conf'; f.parent.mkdir(mode=0o700,exist_ok=True); atomic(f,body,replace=False)
        png=f.with_suffix('.png'); run(['qrencode','-t','PNG','-o',str(png)],body); png.chmod(0o600)
    atomic('/etc/systemd/system/wg-quick@wg0.service',WG_UNIT,0o644,replace=False)
    unit('wg-quick@wg0.service.d/golden-clean.conf',WG_DROPIN)
    svc('daemon-reload'); svc('enable','wg-quick@wg0'); svc('start','wg-quick@wg0')

def dns_answer(host,name,port=53):
    r=run(['dig','@'+host,'-p',str(port),name,'A','+short','+time=4','+tries=1'],ok=True)
    if r is None: return False
    return any(re.fullmatch(r'\d+\.\d+\.\d+\.\d+',v) and v!='0.0.0.0' for v in r.splitlines())

def policy_present(db):
    if db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()!=(1,): return False
    for typ,domain in DNS_POLICY:
        row=db.execute('SELECT id,enabled FROM domainlist WHERE type=? AND domain=?',(typ,domain)).fetchone()
        if not row or row[1]!=1 or not db.execute('SELECT 1 FROM domainlist_by_group WHERE domainlist_id=? AND group_id=0',(row[0],)).fetchone(): return False
    return True

def write_dns_policy(path=GRAVITY):
    """Use documented Pi-hole domain/group tables, not the disabled HTTP API."""
    path=Path(path)
    if path.is_symlink() or not path.is_file(): raise Stop(L('Không tìm thấy cơ sở dữ liệu DNS chuẩn. Giữ nguyên tiến độ để kiểm tra.', 'Expected DNS database not found. Keep the checkpoint for review.', 'Erwartete DNS-Datenbank fehlt. Checkpoint zur Prüfung beibehalten.'))
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=10)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()!=(1,): raise Stop(L('Nhóm DNS mặc định chưa hoạt động. Giữ tiến độ để kiểm tra.', 'Default DNS group is not active. Keep the checkpoint for review.', 'Standard-DNS-Gruppe ist nicht aktiv. Checkpoint zur Prüfung beibehalten.'))
                for typ,domain in DNS_POLICY:
                    row=db.execute('SELECT id,enabled FROM domainlist WHERE type=? AND domain=?',(typ,domain)).fetchone()
                    if row is None:
                        db.execute('INSERT INTO domainlist(type,domain,enabled,comment) VALUES(?,?,1,?)',(typ,domain,'Golden default'))
                        row=db.execute('SELECT id,enabled FROM domainlist WHERE type=? AND domain=?',(typ,domain)).fetchone()
                    elif row[1]!=1:
                        # Existing explicit user-disabled entries are not silently re-enabled.
                        raise Stop(L('Một quy tắc DNS mặc định đã bị tắt. Giữ nguyên để Muse kiểm tra.', 'A default DNS rule is disabled. Preserve it for review.', 'Eine Standard-DNS-Regel ist deaktiviert. Zur Prüfung unverändert lassen.'))
                    db.execute('INSERT OR IGNORE INTO domainlist_by_group(domainlist_id,group_id) VALUES(?,0)',(row[0],))
                if not policy_present(db): raise Stop(L('Chưa xác nhận được chính sách DNS. Không đánh dấu hoàn thành.', 'DNS policy could not be verified. Not marked complete.', 'DNS-Richtlinie konnte nicht geprüft werden. Nicht als abgeschlossen markiert.'))
    except sqlite3.Error:
        raise Stop(L('Cơ sở dữ liệu DNS không đúng định dạng hoặc đang bận. Bấm 1 để thử lại.', 'DNS database has an unexpected format or is busy. Press 1 to retry.', 'DNS-Datenbank hat ein unerwartetes Format oder ist belegt. Zum Wiederholen 1 drücken.')) from None

def verify_dns_policy(path=GRAVITY):
    try:
        with closing(sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
            return policy_present(db)
    except (sqlite3.Error,OSError): return False

def apply_dns_policy():
    write_dns_policy()
    # HUP reloads gravity and DNS cache without enabling a web/API listener or restarting FTL.
    svc('kill','--kill-who=main','--signal=HUP','pihole-FTL.service')
    from services import real_ip
    for attempt in range(5):
        apple=run(['dig','@'+SERVER,'apple-relay.apple.com','A','+short','+time=4','+tries=1'],ok=True)
        blocked=run(['dig','@'+SERVER,'doubleclick.net','A','+short','+time=4','+tries=1'],ok=True)
        if verify_dns_policy() and real_ip(apple) and blocked=='0.0.0.0': return
        if attempt<4: time.sleep(2)
    raise Stop(L('Chính sách DNS chưa được xác nhận. Bấm 1 để thử lại; không cài lại từ đầu.', 'DNS policy not verified. Press 1 to retry; do not reinstall.', 'DNS-Richtlinie nicht bestätigt. Zum Wiederholen 1 drücken; nicht neu installieren.'))

def resume_dns_policy(s,persist=save):
    if 'dns' not in s['done'] or s.get('dns_policy_v12') is True: return
    print(L('Đang thực hiện: hoàn thiện chính sách DNS từ checkpoint', 'Working: complete DNS policy from checkpoint', 'In Arbeit: DNS-Richtlinie vom Checkpoint vervollständigen'),flush=True)
    apply_dns_policy()
    if 'backup' in s['done']:
        svc('start','golden-clean-backup.service')
        from services import verify_latest_backup
        if not verify_latest_backup(): raise Stop(L('Backup cấu hình mới chưa được xác minh. Bấm 1 để thử lại.', 'New configuration backup not verified. Press 1 to retry.', 'Neue Konfigurationssicherung nicht geprüft. Zum Wiederholen 1 drücken.'))
    s['dns_policy_v12']=True; persist(s)

def seed_default_adlists(path=GRAVITY):
    # Only the clean DNS stage calls this; do not modify pre-existing choices.
    path=Path(path)
    if path.is_symlink() or not path.is_file(): raise Stop(L('Chưa có cơ sở dữ liệu Gravity chuẩn.', 'Expected Gravity database is missing.', 'Erwartete Gravity-Datenbank fehlt.'))
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=10)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()!=(1,):
                    raise Stop(L('Nhóm Gravity mặc định chưa bật.', 'Default Gravity group is disabled.', 'Standard-Gravity-Gruppe ist deaktiviert.'))
                for (key,_),(address,label) in zip(blocklists.SOURCES.items(),DEFAULT_ADLISTS):
                    # Pi-hole may have seeded its stock StevenBlack URL. Within
                    # the dedicated clean stage, retain its row/group/comment,
                    # replacing only the exact old URL with the stable local file.
                    old=blocklists.OLD_URLS[key]
                    if db.execute('SELECT id FROM adlist WHERE address=? AND type=0',(old,)).fetchone():
                        if db.execute('SELECT id FROM adlist WHERE address=? AND type=0',(address,)).fetchone():
                            raise Stop('Duplicate legacy/local Gravity list; review on the disposable test host.')
                        db.execute('UPDATE adlist SET address=? WHERE address=? AND type=0',(address,old))
                    db.execute('INSERT INTO adlist(address,enabled,comment,type) VALUES(?,1,?,0) ON CONFLICT(address,type) DO NOTHING',(address,label))
                    row=db.execute('SELECT id,enabled FROM adlist WHERE address=? AND type=0',(address,)).fetchone()
                    if not row or row[1]!=1 or not db.execute('SELECT 1 FROM adlist_by_group WHERE adlist_id=? AND group_id=0',(row[0],)).fetchone():
                        raise Stop(L('Danh sách ', 'List ', 'Liste ')+label+L(' đã bị tắt hoặc không thuộc nhóm mặc định; không ghi đè.', ' is disabled or not in the default group; not overwritten.', ' ist deaktiviert oder nicht in der Standardgruppe; nicht überschrieben.'))
    except sqlite3.Error:
        raise Stop(L('Chưa đăng ký được danh sách Gravity. Giữ nguyên tiến độ và bấm 1 để thử lại.', 'Could not register the Gravity list. Keep the checkpoint and press 1 to retry.', 'Gravity-Liste konnte nicht registriert werden. Checkpoint behalten und 1 drücken.')) from None

def verify_default_adlists(path=GRAVITY,minimum=blocklists.MIN_DOMAINS):
    path=Path(path)
    if path.is_symlink() or not path.is_file(): return False
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
            for address,_ in DEFAULT_ADLISTS:
                active=db.execute('''SELECT 1 FROM adlist AS a
                    JOIN adlist_by_group AS ag ON ag.adlist_id=a.id
                    JOIN "group" AS g ON g.id=ag.group_id
                    WHERE a.address=? AND a.type=0 AND a.enabled=1 AND g.id=0 AND g.enabled=1
                      AND a.status IN (1,2) AND (SELECT COUNT(*) FROM gravity WHERE adlist_id=a.id)>=?''',(address,minimum)).fetchone()
                if not active: return False
    except sqlite3.Error: return False
    return True

def stage_dns(s):
    for k,v in [('dns.upstreams','["127.0.0.1#5335"]'),('dns.interface','wg0'),('dns.listeningMode','BIND'),('dns.queryLogging','false'),('misc.privacylevel','2'),('database.maxDBdays','7'),('dns.hostRecord','golden-vpn.home.arpa,10.66.66.1'),('dns.blocking.mode','NULL'),('webserver.port','')]: run(['pihole-FTL','--config',k,v])
    unit('pihole-FTL.service.d/golden-clean.conf',PIHOLE_DROPIN)
    svc('daemon-reload'); svc('enable','pihole-FTL'); svc('restart','pihole-FTL')
    try:
        blocklists.refresh(initial=True, prepare=seed_default_adlists,
            gravity=lambda: run(['pihole','-g'],timeout=900,ok=True) is not None,
            verify=verify_default_adlists)
    except (blocklists.FeedError,OSError) as exc:
        raise Stop(L('Lỗi nguồn blocklist; giữ checkpoint: ', 'Blocklist/Gravity source failure; keep checkpoint: ', 'Blocklisten-/Gravity-Quellenfehler; Checkpoint behalten: ')+(str(exc) if isinstance(exc,blocklists.FeedError) else 'cache I/O failure')) from None
    apply_dns_policy()
    if not dns_answer(SERVER,'example.com'): raise Stop(L('Pi-hole chưa phân giải được DNS qua VPN. Bấm 1 để thử lại.', 'Pi-hole did not resolve DNS through the VPN. Press 1 to retry.', 'Pi-hole konnte DNS nicht über VPN auflösen. Zum Wiederholen 1 drücken.'))
    install_blocklist_timer()
    s['dns_policy_v12']=True

def install_blocklist_timer():
    install_service('golden-blocklists.service', '''[Unit]
Description=Golden validated blocklist refresh
After=network-online.target pihole-FTL.service
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I /opt/golden-clean/blocklists.py --refresh
UMask=0077
NoNewPrivileges=yes
TimeoutStartSec=1800
''',False)
    install_service('golden-blocklists.timer', '''[Unit]
Description=Daily Golden validated blocklist refresh
[Timer]
OnCalendar=daily
RandomizedDelaySec=30m
Persistent=true
Unit=golden-blocklists.service
[Install]
WantedBy=timers.target
''')

def stage_golden(s):
    # The fresh migration installs the R4 application before starting its Agent.
    Path('/var/lib/golden-clean-status').mkdir(mode=0o755,exist_ok=True); Path('/var/lib/golden-clean-status').chmod(0o755)
    legacy_agent='[Unit]\nDescription=Golden VPN read-only health agent\nAfter=wg-quick@wg0.service pihole-FTL.service unbound.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 -I /opt/golden-clean/services.py agent\nUMask=0077\nNoNewPrivileges=yes\n'
    install_service('golden-clean-agent.service',legacy_agent,False)
    svc('start','golden-clean-agent.service')
    install_service('golden-clean-agent.timer','[Unit]\nDescription=Golden VPN health checks\n[Timer]\nOnBootSec=15s\nOnUnitActiveSec=60s\nUnit=golden-clean-agent.service\n[Install]\nWantedBy=timers.target\n')
    install_service('golden-clean-dashboard.service','''[Unit]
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
''')

def stage_backup(s):
    install_service('golden-clean-backup.service','''[Unit]
Description=Golden VPN local config backup (not full VPS)
[Service]
Type=oneshot
UMask=0077
ExecStart=/usr/bin/python3 -I /opt/golden-clean/services.py backup
''',False)
    install_service('golden-clean-backup.timer','''[Unit]
Description=Golden VPN daily local config backup
[Timer]
OnCalendar=daily
Persistent=true
[Install]
WantedBy=timers.target
''')
    svc('start','golden-clean-backup.service')

def stage_telegram(s):
    # Kept as a checkpoint name. Never configure the legacy outbound notifier.
    if s.get('profile') != '1':
        raise Stop(L('Chỉ cài bot riêng Golden Ops sau khi hoàn tất VPN.', 'Set up the private Golden Ops bot only after VPN installation is complete.', 'Privaten Golden-Ops-Bot erst nach Abschluss der VPN-Installation einrichten.'))
    
def stage_export(s):
    # Root-only originals. Export copies only into the authenticated SSH user's private folder.
    u=pwd.getpwnam(s['user']); h=os.open(u.pw_dir,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        try: os.mkdir('Golden-VPN-iPhone',0o700,dir_fd=h)
        except FileExistsError: pass
        d=os.open('Golden-VPN-iPhone',os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=h)
        try:
            st=os.fstat(d)
            if st.st_uid not in (0,u.pw_uid) or st.st_mode&0o077: raise Stop(L('Thư mục xuất profile có quyền không an toàn. Dùng VPS sạch.', 'Unsafe profile export directory permissions. Use a clean VPS.', 'Unsichere Rechte des Profil-Exportverzeichnisses. Neuen VPS verwenden.'))
            for f in (STATE/'clients').iterdir():
                if f.suffix not in ('.conf','.png'): continue
                raw=f.read_bytes()
                try: fd=os.open(f.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=d)
                except FileExistsError:
                    fd=os.open(f.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
                    import stat
                    with os.fdopen(fd,'rb') as o:
                        if not stat.S_ISREG(os.fstat(o.fileno()).st_mode) or os.fstat(o.fileno()).st_uid not in (0,u.pw_uid) or os.fstat(o.fileno()).st_mode&0o077 or o.read(len(raw)+1)!=raw: raise Stop(L('Tệp xuất đã tồn tại và khác bản gốc. Không ghi đè.', 'An exported file already exists and differs from the original. Not overwritten.', 'Exportdatei existiert bereits und weicht vom Original ab. Nicht überschrieben.'))
                    continue
                with os.fdopen(fd,'wb') as o: o.write(raw); o.flush(); os.fsync(o.fileno()); os.fchown(o.fileno(),u.pw_uid,u.pw_gid)
            os.fchown(d,u.pw_uid,u.pw_gid)
        finally: os.close(d)
    finally: os.close(h)

def run_steps(s, handlers=None, persist=save):
    handlers=handlers or {x:globals()['stage_'+x] for x in STEPS}
    for n in STEPS:
        if n in s['done']: continue
        print(L('Đang thực hiện: ', 'Working: ', 'In Arbeit: ')+{'packages':L('gói nền', 'base packages', 'Basispakete'),'guard':L('tường lửa riêng', 'private firewall', 'private Firewall'),'unbound':'Unbound','pihole':'Pi-hole','wireguard':L('WireGuard và hai profile', 'WireGuard and two profiles', 'WireGuard und zwei Profile'),'dns':L('chính sách DNS', 'DNS policy', 'DNS-Richtlinie'),'golden':L('Golden agent và dashboard', 'Golden agent and dashboard', 'Golden-Agent und Dashboard'),'backup':L('backup cấu hình nội bộ', 'local configuration backup', 'lokale Konfigurationssicherung'),'telegram':L('Telegram (nếu chọn)', 'Telegram (optional)', 'Telegram (optional)'),'export':L('xuất profile iPhone', 'export iPhone profiles', 'iPhone-Profile exportieren')}[n],flush=True)
        try: handlers[n](s)
        except Stop: raise
        except Exception: raise Stop(L('Bước vừa hiển thị chưa hoàn thành. Bấm 1 để thử lại hoặc 2 để giữ tiến độ.', 'The displayed step did not complete. Press 1 to retry or 2 to keep the checkpoint.', 'Der angezeigte Schritt wurde nicht abgeschlossen. 1 zum Wiederholen oder 2 zum Behalten des Checkpoints drücken.')) from None
        s['done'].append(n); persist(s)

def health(s):
    from services import checks
    svc('start','golden-clean-agent.service')
    result=checks(); result['Apple allowlist']=result['Apple allowlist'] and verify_dns_policy(); result['dashboard']=run(['curl','-fsS','--max-time','5',f'http://{SERVER}:8888/healthz'],ok=True) is not None
    from services import verify_latest_backup
    result['backup']=verify_latest_backup()
    try: result['agent']=time.time()-json.loads(Path('/var/lib/golden-clean-status/status.json').read_text())['time']<180
    except Exception: result['agent']=False
    return result

def handshakes():
    out=run(['wg','show','wg0','latest-handshakes'],ok=True) or ''
    expected=[]
    for i in (7,8): expected.append(run(['wg','pubkey'],(STATE/'keys'/f'client-{i}').read_text()))
    observed={l.split()[0]:int(l.split()[1]) for l in out.splitlines() if len(l.split())==2}
    return [observed.get(k,0)>0 for k in expected]

def firewall_help():
    print((L('\nNếu chưa kết nối được từ iPhone: mở UDP ', '\nIf the iPhone cannot connect: open UDP ', '\nWenn das iPhone keine Verbindung aufbaut: UDP ') + str(PORT) + L(' tại firewall nhà cung cấp.\nNguyên tắc chung: cho phép SSH TCP 22 từ IP quản trị tin cậy và WireGuard UDP ', ' at the provider firewall.\nGeneral rule: allow SSH TCP 22 from trusted administrator IPs and WireGuard UDP ', ' an der Anbieter-Firewall freigeben.\nGrundregel: SSH TCP 22 von vertrauenswürdigen Administrator-IP-Adressen und WireGuard UDP ') + str(PORT) + L(' từ IPv4 thiết bị; 0.0.0.0/0 nếu cần đổi mạng. Không mở DNS TCP/UDP 53 hoặc Dashboard TCP 8888 ra Internet.\nVí dụ: Oracle Cloud (Security Lists/NSG), Hetzner (Cloud Firewall), DigitalOcean (Cloud Firewall), Vultr (Firewall Group), máy tự quản (router/firewall mạng ngoài). Gắn rule đúng máy; xem docs/INSTALL.vi.md trong gói.\nGiữ quyền SSH, rule nhà cung cấp và kết nối đi ra thiết yếu; không flush hay tắt firewall. Không thể xác minh firewall ngoài từ chính VPS; thử handshake trên thiết bị thật.', ' from the device IPv4 address; 0.0.0.0/0 if roaming is needed. Never expose DNS TCP/UDP 53 or Dashboard TCP 8888 to the Internet.\nExamples: Oracle Cloud (Security Lists/NSG), Hetzner (Cloud Firewall), DigitalOcean (Cloud Firewall), Vultr (Firewall Group), self-managed servers (router/external firewall). Apply the rules to the correct host; see docs/INSTALL.md in the bundle.\nPreserve SSH, provider rules and essential outbound connectivity; do not flush or disable the firewall. External firewall policy cannot be verified from the VPS alone; test a handshake on a real device.', ' von der IPv4-Adresse des Geräts erlauben; 0.0.0.0/0 bei wechselnden Netzen. DNS TCP/UDP 53 und Dashboard TCP 8888 niemals im Internet freigeben.\nBeispiele: Oracle Cloud (Security Lists/NSG), Hetzner (Cloud Firewall), DigitalOcean (Cloud Firewall), Vultr (Firewall Group), selbstverwaltete Server (Router/externe Firewall). Regeln dem richtigen Host zuordnen; siehe docs/INSTALL.md im Paket.\nSSH, Anbieter-Regeln und notwendige ausgehende Verbindungen erhalten; Firewall nicht leeren oder deaktivieren. Externe Firewalls lassen sich vom VPS allein nicht prüfen; Handshake am echten Gerät testen.')))

def finish(s, check=health, handshake=handshakes, ask=input):
    h=check(s)
    labels={'Chặn quảng cáo':L('Chặn quảng cáo','Ad blocking','Werbeblockierung'),'Tường lửa':L('Tường lửa','Firewall','Firewall')}
    for name,v in h.items(): print(('PASS: ' if v else L('CHƯA ĐẠT: ', 'FAIL: ', 'FEHLER: '))+labels.get(name,name))
    if not all(h.values()): raise Stop(L('Kiểm tra nội bộ chưa đạt. Bấm 1 để kiểm tra lại; không cài lại từ đầu.', 'Internal checks failed. Press 1 to recheck; do not reinstall.', 'Interne Prüfungen fehlgeschlagen. 1 zum erneuten Prüfen drücken; nicht neu installieren.'))
    print(L('Bot riêng Telegram mặc định tắt. Sau nghiệm thu, xem README nếu muốn bật.', 'The private Telegram bot is disabled by default. See README after acceptance if you want to enable it.', 'Der private Telegram-Bot ist standardmäßig deaktiviert. Nach Abnahme siehe README zur Aktivierung.'))
    print(L('\nCÀI NỘI BỘ ĐÃ QUA KIỂM TRA. Từ SFTP tài khoản SSH của bạn, tải hai file .conf trong thư mục Golden-VPN-iPhone ở thư mục nhà. Mở từng file bằng ứng dụng WireGuard. Không gửi file cho ai. HOME+ dùng DNS VPN; Full Tunnel đưa IPv4 qua VPN và chặn IPv6 (không hỗ trợ Internet IPv6). Bật từng profile rồi mở http://10.66.66.1:8888 và http://golden-vpn.home.arpa:8888 trong Safari. Khi bật Full Tunnel, mở https://api.ipify.org để kiểm tra IP của VPS.', '\nINTERNAL INSTALLATION CHECKS PASSED. Using your SSH account over SFTP, download both .conf files in Golden-VPN-iPhone in your home directory. Open each file in WireGuard. Do not share the files. HOME+ uses VPN DNS; Full Tunnel routes IPv4 via the VPN and blocks IPv6 (IPv6 Internet is not supported). Enable each profile and open http://10.66.66.1:8888 and http://golden-vpn.home.arpa:8888 in Safari. With Full Tunnel enabled, open https://api.ipify.org to verify the VPS IP address.', '\nINTERNE INSTALLATIONSPRÜFUNGEN BESTANDEN. Beide .conf-Dateien über SFTP mit dem SSH-Konto aus Golden-VPN-iPhone im Home-Verzeichnis laden. Jede Datei in WireGuard öffnen. Dateien nicht weitergeben. HOME+ nutzt VPN-DNS; Full Tunnel leitet IPv4 über VPN und blockiert IPv6 (kein IPv6-Internet). Jedes Profil aktivieren und http://10.66.66.1:8888 sowie http://golden-vpn.home.arpa:8888 in Safari öffnen. Mit aktivem Full Tunnel https://api.ipify.org öffnen und VPS-IP prüfen.'))
    while True:
        a,b=handshake()
        if a and b:
            print(L('PASS: Cả hai profile từng handshake. Không thể tự chứng minh Safari và DNS trên iPhone từ VPS.', 'PASS: both profiles have recorded handshakes. The VPS cannot independently verify Safari or DNS on the iPhone.', 'PASS: Beide Profile haben Handshakes aufgezeichnet. Der VPS kann Safari und DNS auf dem iPhone nicht selbst prüfen.'))
            c=menu(L('Đã thử trên iPhone?', 'Have you tested the iPhone?', 'Wurde das iPhone getestet?'),{'1':L('Cả hai profile mở được dashboard bằng IP và tên miền, Full Tunnel ra Internet qua IP VPS', 'Both profiles open Dashboard by IP and domain, and Full Tunnel reaches the Internet via the VPS IP', 'Beide Profile öffnen das Dashboard über IP und Domain; Full Tunnel erreicht das Internet über die VPS-IP'),'2':L('Chưa thử đủ, giữ tiến độ', 'Not fully tested; keep checkpoint', 'Nicht vollständig getestet; Checkpoint behalten')},'2',ask)
            return 'client-confirmed' if c=='1' else 'pending-client-validation'
        print(L('Còn một việc: kết nối thử hai profile. ', 'One step remains: connect both profiles. ', 'Ein Schritt fehlt: beide Profile verbinden. ')+(L('HOME+ đã handshake. ', 'HOME+ handshake recorded. ', 'HOME+-Handshake aufgezeichnet. ') if a else L('HOME+ chưa handshake. ', 'HOME+ handshake not recorded. ', 'Kein HOME+-Handshake aufgezeichnet. '))+(L('Full Tunnel đã handshake.', 'Full Tunnel handshake recorded.', 'Full-Tunnel-Handshake aufgezeichnet.') if b else L('Full Tunnel chưa handshake.', 'Full Tunnel handshake not recorded.', 'Kein Full-Tunnel-Handshake aufgezeichnet.')))
        firewall_help()
        v=menu(L('Kiểm tra từ iPhone', 'Test from iPhone', 'Vom iPhone testen'),{'1':L('Đã mở cổng/kết nối xong, kiểm tra lại', 'Ports opened/connected; recheck', 'Ports freigegeben/verbunden; erneut prüfen'),'2':L('Xem lại hướng dẫn', 'Show instructions again', 'Anleitung erneut anzeigen'),'3':L('Kết thúc, giữ trạng thái để quay lại', 'Exit and keep checkpoint for later', 'Beenden und Checkpoint für später behalten')},'3',ask)
        if v=='3': print(L('Đã lưu tiến độ. Dùng lại lệnh duy nhất khi muốn kiểm tra tiếp.', 'Checkpoint saved. Run the original installation command to resume.', 'Checkpoint gespeichert. Zum Fortsetzen ursprünglichen Installationsbefehl ausführen.')); return 'pending-client'
        if v=='2': continue
        time.sleep(2)

def setup(s):
    if 'endpoint' not in s:
        default=public_ip()
        while True:
            try:
                val=input((L('IP công khai hoặc domain endpoint [', 'Public IP or endpoint domain [', 'Öffentliche IP oder Endpoint-Domain [') + str(default or L('nhập IP', 'enter IP', 'IP eingeben')) + ']: ')).strip() or default or ''
                host,ips=valid_endpoint(val)
                if default and ips!={default}: raise Stop(L('Endpoint không trỏ duy nhất tới IP công khai của VPS. Nhập lại IP/domain.', 'Endpoint does not resolve exclusively to the VPS public IP. Enter IP/domain again.', 'Endpoint löst nicht ausschließlich zur öffentlichen VPS-IP auf. IP/Domain erneut eingeben.'))
                if not default: raise Stop(L('Chưa xác minh được IPv4 công khai. Kiểm tra kết nối Internet rồi thử lại.', 'Public IPv4 address could not be verified. Check Internet connectivity, then retry.', 'Öffentliche IPv4-Adresse nicht bestätigt. Internetverbindung prüfen, dann erneut versuchen.'))
                s['endpoint']=host; save(s); break
            except Stop as e:
                print(e)
                if menu(L('Tiếp tục?', 'Continue?', 'Fortfahren?'),{'1':L('Nhập lại', 'Enter again', 'Erneut eingeben'),'2':L('Dừng và giữ tiến độ', 'Stop and keep checkpoint', 'Anhalten und Checkpoint behalten')},'1')=='2': return False
    return True

def _sha256(data): return hashlib.sha256(data).hexdigest()

def _fsync_dir(path):
    fd=os.open(path,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def _program_files():
    """Return {relative path: (source, destination, mode)} for installed code."""
    files={}
    for tree,mode in (('max',0o644),('ops',0o600)):
        root=HERE/tree
        if not root.exists(): continue
        if root.is_symlink(): raise Stop(L('Gói cài có liên kết không an toàn.', 'Unsafe link in installation bundle.', 'Unsicherer Link im Installationspaket.'))
        for f in sorted(root.rglob('*')):
            if '__pycache__' in f.parts: continue
            if f.is_symlink() or not (f.is_dir() or f.is_file()):
                raise Stop(L('Gói cài có liên kết không an toàn.', 'Unsafe link in installation bundle.', 'Unsicherer Link im Installationspaket.'))
            if f.is_file():
                rel=f.relative_to(HERE).as_posix(); files[rel]=(f,APP/rel,mode)
    additional=('transition_pins.json','deployed_upgrade.py') if (HERE/'transition_pins.json').is_file() else ()
    if (HERE/'blocklists.py').is_file(): additional+=('blocklists.py',)
    for name in ('installer.py','services.py','firewall.sh','final_ops.py',*additional):
        f=HERE/name
        if f.is_symlink() or not f.is_file(): raise Stop(L('Gói cài thiếu tệp chương trình chuẩn.', 'Expected program file missing from installation bundle.', 'Erwartete Programmdatei fehlt im Installationspaket.'))
        files[name]=(f,APP/name,0o755 if name=='firewall.sh' else 0o644)
    return files

def _check_destination(path):
    # Refuse symlinked destination or any symlinked parent below APP.
    try: rel=path.relative_to(APP)
    except ValueError: raise Stop(L('Đường dẫn chương trình không an toàn.', 'Unsafe program path.', 'Unsicherer Programmpfad.')) from None
    cur=APP
    if cur.is_symlink(): raise Stop(L('Thư mục chương trình không an toàn.', 'Unsafe program directory.', 'Unsicheres Programmverzeichnis.'))
    for part in rel.parts:
        cur=cur/part
        if cur.is_symlink(): raise Stop(L('Phát hiện liên kết không an toàn. Dùng VPS sạch.', 'Unsafe link detected. Use a clean VPS.', 'Unsicherer Link erkannt. Einen neuen VPS verwenden.'))

def _journal_dir(): return STATE/'program-upgrade-journal'

def _legacy_journal_directory(journal):
    try:
        st=journal.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or stat.S_IMODE(st.st_mode)!=0o700:
        raise Stop(L('Nhật ký nâng cấp chương trình không an toàn.', 'Unsafe program upgrade journal.', 'Unsicheres Programm-Upgrade-Journal.'))
    return True

def _legacy_read(path, private=False, limit=16*1024*1024):
    # The installer runs as root. No links, special files, foreign owners
    # or unbounded reads in a journal recovery.
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        st=os.fstat(stream.fileno())
        mode=stat.S_IMODE(st.st_mode)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.geteuid() or
            (mode!=0o600 if private else mode & ~0o755) or st.st_size>limit):
            raise Stop(L('Tệp nhật ký hoặc chương trình không an toàn.', 'Unsafe journal or program file.', 'Unsichere Journal- oder Programmdatei.'))
        data=stream.read(limit+1)
        if len(data)>limit:
            raise Stop(L('Tệp nhật ký hoặc chương trình vượt giới hạn.', 'Journal or program file exceeds size limit.', 'Journal- oder Programmdatei überschreitet Größenlimit.'))
        return data,mode

def _legacy_destination(rel):
    dest=APP/rel
    _check_destination(dest)
    for parent in reversed(dest.relative_to(APP).parents):
        st=(APP/parent).lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode & 0o022:
            raise Stop(L('Thư mục chương trình không an toàn.', 'Unsafe program directory.', 'Unsicheres Programmverzeichnis.'))
    return dest

# Verified package-side recovery pins from R4.2/R4.7/R4.8 evidence.
_LEGACY_MODERN_COMMON={
    'services.py':'377f3db3e52dab7deb806626695e91bcfc6d466a55e13949dff53d35519520b8',
    'max/migration.py':'7d6f0dcbff5fe647d31115f513da062c053fc5113c9459d9f6f96abf5bcca994',
    'ops/opt/golden-ops-v1/baseline.json':'853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12',
}
_LEGACY_WG_ONLY={
    **_LEGACY_MODERN_COMMON,
    'max/auth.py':'e5f2e9253383cde9e421b46fc20d1a1137bad8e5bb75206d670fae6ccf2a36a4',
    'max/auth_boundary.py':'2cfac100081a72b37155eb3b4061a14f362218c6d124b6585366229bc2f92c35',
    'max/broker.py':'16e0b1266d6d5b802e9dba9aa11f7dba5804513b8a41e1c394afd8bbf2403f97',
    'max/model.py':'a6e53058664adf2398e65f29a5a50a72d5d38ec9296a0b0f54545cd6b76c294d',
    'max/web.py':'fb7c08934ba3a433aee94683015640f39f055e11b897421cb45b82149731c54c',
    'max/static/session.js':'562ca7bfb73775fcea2723404aefcca4df18ee9ecf401eea6e9b07c2e9c5874a',
    'ops/opt/golden-ops-v1/baseline.json':'f373724ef2326e1649d536ca7d41a8c4f924846bf35a13266cc35d2487c83116',
}
_LEGACY_TARGET_PINS={
    'R4.3':{**_LEGACY_MODERN_COMMON,**R43_PROGRAM_SHA256},
    'R4.4':{**_LEGACY_MODERN_COMMON,**R44_PROGRAM_SHA256},
    'R4.5':{**_LEGACY_MODERN_COMMON,**R45_PROGRAM_SHA256},
    'R4.6':{**_LEGACY_MODERN_COMMON,**R46_PROGRAM_SHA256},
    'R4.7':{**_LEGACY_WG_ONLY,**R47_PROGRAM_SHA256},
    'R4.8':{
        **_LEGACY_WG_ONLY,
        'installer.py':'231dcaab82bbea628e866e7c216892099cc7bc98f7a764a7a5ca8b897fe3599c',
        'final_ops.py':'106d21ed483f33f495da301680010ca08e04d2df760397ced0632450eb7638a3',
    },
}

def _legacy_target_known(target,rel,digest):
    if digest==_LEGACY_TARGET_PINS.get(target,{}).get(rel): return True
    # Current reviewed bundle (or independently pinned fixture). Do not
    # accept any new hash supplied only by mutable journal metadata.
    try: content,_=_legacy_read(HERE/rel)
    except (OSError,Stop): return False
    return digest==_sha256(content)

def _legacy_entry_mode(rel):
    return 0o600 if rel.startswith('ops/') else (0o755 if rel=='firewall.sh' else 0o644)

def _legacy_fields(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError('duplicate key')
        out[k]=v
    return out

def _legacy_plan(journal,meta):
    """Validate all records and bytes before returning an executable restore plan."""
    if not isinstance(meta,dict) or set(meta)!={'from','to','phase','files'}:
        raise Stop(L('Nhật ký nâng cấp chương trình không đúng định dạng.', 'Unexpected program upgrade journal format.', 'Unerwartetes Format des Programm-Upgrade-Journals.'))
    source,target,phase,entries=(meta[k] for k in ('from','to','phase','files'))
    if (not isinstance(source,str) or not isinstance(target,str) or not isinstance(phase,str)
        or phase not in ('prepared','committing','committed')
        or not isinstance(entries,list) or not 1<=len(entries)<=32):
        raise Stop(L('Nhật ký nâng cấp chương trình không đúng trạng thái.', 'Unexpected program upgrade journal status.', 'Unerwarteter Status des Programm-Upgrade-Journals.'))
    expected=PROGRAM_TRANSITIONS.get(source)
    historical={'R4.1':{'R4.3'},'R4.3':{'R4.4'},'R4.4':{'R4.5'},'R4.5':{'R4.6'},
                'R4.5-wgonly':{'R4.7'},'R4.6':{'R4.7'}}
    if not expected or (target!='R4.8' and target not in historical.get(source,())):
        raise Stop(L('Nhật ký nâng cấp chương trình không đúng định dạng.', 'Unexpected program upgrade journal format.', 'Unerwartetes Format des Programm-Upgrade-Journals.'))
    allowed=[set(expected)]
    if (source,target) in (('R4.1','R4.3'),('R4.5-wgonly','R4.7'),('R4.6','R4.7')):
        allowed.append(set(expected)-{'final_ops.py'})
    seen=set()
    backups=set()
    for entry in entries:
        base={'path','backup','mode','old_sha256','new_sha256'}
        if not isinstance(entry,dict) or set(entry) not in (base,base|{'old_mode'}):
            raise Stop(L('Nhật ký nâng cấp chương trình không đúng định dạng.', 'Unexpected program upgrade journal format.', 'Unerwartetes Format des Programm-Upgrade-Journals.'))
        rel,backup,mode,old,new=(entry[k] for k in ('path','backup','mode','old_sha256','new_sha256'))
        old_mode=entry.get('old_mode',mode)
        if (not isinstance(rel,str) or rel not in expected or rel in seen
            or not isinstance(backup,str) or re.fullmatch(r'(?:[0-9]|[12][0-9]|3[01])\.bak',backup) is None
            or backup in backups or type(mode) is not int or mode!=_legacy_entry_mode(rel)
            or type(old_mode) is not int or old_mode not in (0o600,0o644,0o700,0o755)
            or old!=expected[rel] or not isinstance(new,str) or re.fullmatch(r'[0-9a-f]{64}',new) is None
            or not _legacy_target_known(target,rel,new)):
            raise Stop(L('Nhật ký nâng cấp chương trình không khớp tệp đã duyệt.', 'Program upgrade journal does not match approved files.', 'Programm-Upgrade-Journal stimmt nicht mit genehmigten Dateien überein.'))
        seen.add(rel); backups.add(backup)
    if seen not in allowed or backups!={f'{i}.bak' for i in range(len(entries))}:
        raise Stop(L('Nhật ký nâng cấp chương trình không đầy đủ.', 'Program upgrade journal is incomplete.', 'Programm-Upgrade-Journal ist unvollständig.'))
    if any(p.name not in backups|{'journal.json'} and
           not re.fullmatch(r'\.golden-[a-zA-Z0-9_]{8}',p.name)
           for p in journal.iterdir()):
        raise Stop(L('Có tệp không thuộc nhật ký nâng cấp.', 'Unexpected file outside the upgrade journal.', 'Unerwartete Datei außerhalb des Upgrade-Journals.'))
    plan=[]
    for entry in entries:
        rel=entry['path']; dest=_legacy_destination(rel)
        try:
            current,cur_mode=_legacy_read(dest)
            cur_sha=_sha256(current)
            old_sha=expected[rel]; new_sha=entry['new_sha256']
            if cur_sha not in (old_sha,new_sha):
                raise Stop(L('Chương trình đã thay đổi ngoài nhật ký; không quay lui.', 'Program changed outside the journal; rollback refused.', 'Programm außerhalb des Journals geändert; Rollback abgelehnt.'))
            if phase=='committed':
                if cur_sha!=new_sha or cur_mode!=entry['mode']:
                    raise Stop(L('Chương trình mới chưa khớp nhật ký đã cam kết.', 'New program does not match committed journal.', 'Neues Programm stimmt nicht mit dem bestätigten Journal überein.'))
                # In the committed case removal may already have removed a
                # backup. Never change destination files in this case.
                try: data,_=_legacy_read(journal/entry['backup'],private=True)
                except FileNotFoundError: continue
                if _sha256(data)!=old_sha:
                    raise Stop(L('Bản sao chương trình cũ không khớp fingerprint.', 'Old program copy does not match its fingerprint.', 'Alte Programmkopie stimmt nicht mit dem Fingerabdruck überein.'))
                continue
            try: data,_=_legacy_read(journal/entry['backup'],private=True)
            except FileNotFoundError:
                # A crash while removing a successfully rolled-back journal
                # can leave records but not backups. Trust only already
                # restored files with matching pinned bytes and mode.
                if cur_sha==old_sha and cur_mode==entry.get('old_mode',entry['mode']):
                    continue
                raise Stop(L('Thiếu bản sao chương trình cũ để quay lui.', 'Old program copy required for rollback is missing.', 'Alte für das Rollback erforderliche Programmkopie fehlt.')) from None
        except OSError:
            raise Stop(L('Không đọc được tệp của nhật ký nâng cấp.', 'Cannot read a file in the upgrade journal.', 'Datei im Upgrade-Journal nicht lesbar.')) from None
        if _sha256(data)!=old_sha:
            raise Stop(L('Bản sao chương trình cũ không khớp fingerprint.', 'Old program copy does not match its fingerprint.', 'Alte Programmkopie stimmt nicht mit dem Fingerabdruck überein.'))
        mode=entry.get('old_mode',entry['mode'])
        plan.append((dest,data,mode,current,cur_mode))
    return plan

def _remove_journal(journal):
    if _legacy_journal_directory(journal):
        shutil.rmtree(journal)
        _fsync_dir(STATE)

def _restore_journal(journal,meta):
    if not _legacy_journal_directory(journal):
        raise Stop(L('Thiếu nhật ký nâng cấp chương trình.', 'Program upgrade journal is missing.', 'Programm-Upgrade-Journal fehlt.'))
    for dest,data,mode,current,cur_mode in _legacy_plan(journal,meta):
        if current!=data or cur_mode!=mode:
            atomic_bytes(dest,data,mode)
        if _legacy_read(dest)!=(data,mode):
            raise Stop(L('Quay lui chương trình cũ chưa đạt.', 'Rollback of old program failed verification.', 'Rollback des alten Programms konnte nicht bestätigt werden.'))

def _recover_program_transaction():
    journal=_journal_dir()
    if not _legacy_journal_directory(journal): return
    try:
        raw,_=_legacy_read(journal/'journal.json',private=True,limit=65536)
    except FileNotFoundError:
        # Metadata is fsynced before any destination change. Remove only
        # reviewed kinds of orphan staging files if metadata was never set.
        for p in journal.iterdir():
            if not re.fullmatch(r'(?:(?:[0-9]|[12][0-9]|3[01])\.bak|\.golden-[a-zA-Z0-9_]{8})',p.name):
                raise Stop(L('Có tệp không thuộc nhật ký nâng cấp.', 'Unexpected file outside the upgrade journal.', 'Unerwartete Datei außerhalb des Upgrade-Journals.'))
            try: _legacy_read(p,private=True)
            except OSError: raise Stop(L('Nhật ký nâng cấp chương trình không an toàn.', 'Unsafe program upgrade journal.', 'Unsicheres Programm-Upgrade-Journal.')) from None
        _remove_journal(journal)
        return
    except OSError:
        raise Stop(L('Nhật ký nâng cấp chương trình không an toàn.', 'Unsafe program upgrade journal.', 'Unsicheres Programm-Upgrade-Journal.')) from None
    try: meta=json.loads(raw,object_pairs_hook=_legacy_fields)
    except (UnicodeError,ValueError):
        raise Stop(L('Nhật ký nâng cấp chương trình không đọc được.', 'Program upgrade journal cannot be read.', 'Programm-Upgrade-Journal nicht lesbar.')) from None
    _restore_journal(journal,meta)
    _remove_journal(journal)

def _run_program_transaction(files,source='R4.1',paths=None):
    paths=tuple(paths or PROGRAM_TRANSACTION)
    journal=_journal_dir()
    if _legacy_journal_directory(journal): raise Stop(L('Nhật ký nâng cấp chương trình đang chờ xử lý.', 'Program upgrade journal is pending.', 'Programm-Upgrade-Journal wartet auf Verarbeitung.'))
    expected=PROGRAM_TRANSITIONS.get(source)
    if not expected or len(paths)!=len(expected) or set(paths)!=set(expected):
        raise Stop(L('Danh sách chương trình nâng cấp không đúng nền đã duyệt.', 'Program upgrade list does not match the reviewed baseline.', 'Programm-Upgrade-Liste stimmt nicht mit der geprüften Basis überein.'))
    old_and_new=[]
    for rel in paths:
        src,dest,mode=files[rel]
        if dest!=_legacy_destination(rel) or mode!=_legacy_entry_mode(rel):
            raise Stop(L('Đường dẫn chương trình không an toàn.', 'Unsafe program path.', 'Unsicherer Programmpfad.'))
        old,old_mode=_legacy_read(dest); new,_=_legacy_read(src)
        if _sha256(old)!=expected[rel] or old_mode not in (0o600,0o644,0o700,0o755):
            raise Stop(L('Chương trình không đúng fingerprint đã duyệt.', 'Program does not match reviewed fingerprint.', 'Programm stimmt nicht mit dem geprüften Fingerabdruck überein.'))
        old_and_new.append((rel,dest,mode,old,old_mode,new))
    journal.mkdir(mode=0o700); journal.chmod(0o700); _fsync_dir(STATE)
    entries=[]
    try:
        for index,(rel,dest,mode,old,old_mode,new) in enumerate(old_and_new):
            backup_name=f'{index}.bak'
            atomic_bytes(journal/backup_name,old,0o600)
            entries.append({'path':rel,'backup':backup_name,'mode':mode,'old_mode':old_mode,
                            'old_sha256':_sha256(old),'new_sha256':_sha256(new)})
        meta={'from':source,'to':'R4.8','phase':'prepared','files':entries}
        atomic(journal/'journal.json',json.dumps(meta,ensure_ascii=False,indent=2)+'\n',0o600)
        meta['phase']='committing'
        atomic(journal/'journal.json',json.dumps(meta,ensure_ascii=False,indent=2)+'\n',0o600)
        for rel,dest,mode,old,old_mode,new in old_and_new:
            atomic_bytes(dest,new,mode)
        for rel,dest,mode,old,old_mode,new in old_and_new:
            if _legacy_read(dest)!=(new,mode):
                raise Stop(L('Nâng cấp chương trình R4.8 chưa khớp kiểm tra cuối.', 'R4.8 program upgrade did not pass final verification.', 'R4.8-Programm-Upgrade hat die Abschlussprüfung nicht bestanden.'))
        meta['phase']='committed'
        atomic(journal/'journal.json',json.dumps(meta,ensure_ascii=False,indent=2)+'\n',0o600)
    except BaseException:
        # Never roll a malformed or foreign journal back. Validate the
        # metadata on disk before deciding whether work was committed.
        try:
            _recover_program_transaction()
        except BaseException:
            raise Stop(L('Nâng cấp chương trình bị ngắt; giữ nhật ký để quay lui.', 'Program upgrade interrupted; keep journal for rollback.', 'Programm-Upgrade unterbrochen; Journal für Rollback behalten.')) from None
        raise
    _remove_journal(journal)

def install_programs(s):
    """Install code, or resume only exact reviewed R4.1/R4.3/R4.4/R4.5/R4.6/R4.7 checkpoints.

    run.lock is held for the whole validation/transaction so an old tmux
    installer cannot continue while program files are being replaced. The
    checkpoint, keys, profiles and service configuration are never touched.
    """
    import fcntl
    STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if STATE.is_symlink(): raise Stop(L('Thư mục checkpoint không an toàn.', 'Unsafe checkpoint directory.', 'Unsicheres Checkpoint-Verzeichnis.'))
    lock_path=STATE/'run.lock'
    if lock_path.is_symlink(): raise Stop(L('Tệp khóa bộ cài không an toàn.', 'Unsafe installer lock file.', 'Unsichere Installer-Sperrdatei.'))
    fd=os.open(lock_path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    lock=os.fdopen(fd,'a+')
    try:
        os.fchmod(lock.fileno(),0o600)
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop(L('Đang có bộ cài chạy. Quay lại bằng lệnh cài ban đầu.', 'Installer is already running. Reconnect using the original installation command.', 'Installer läuft bereits. Mit ursprünglichem Installationsbefehl erneut verbinden.')) from None
        APP.mkdir(mode=0o755,exist_ok=True)
        if APP.is_symlink(): raise Stop(L('Thư mục chương trình không an toàn.', 'Unsafe program directory.', 'Unsicheres Programmverzeichnis.'))
        APP.chmod(0o755)
        _recover_program_transaction()
        if s.get('status') not in ALLOWED_CHECKPOINT_STATUSES:
            raise Stop(L('Không ghi đè bộ cài khác. Dùng VPS thử sạch.', 'Another installer will not be overwritten. Use a clean test VPS.', 'Ein anderer Installer wird nicht überschrieben. Neuen Test-VPS verwenden.'))
        if HERE==APP: return
        files=_program_files()
        for src,dest,mode in files.values(): _check_destination(dest)
        existing={rel:dest for rel,(src,dest,mode) in files.items() if dest.exists()}
        differing={rel for rel,dest in existing.items()
                   if not dest.is_file() or dest.read_bytes()!=files[rel][0].read_bytes()}
        if differing:
            transition=None
            for source,expected in PROGRAM_TRANSITIONS.items():
                if differing!=set(expected): continue
                if not all(rel in existing and existing[rel].is_file() and
                           _sha256(existing[rel].read_bytes())==expected[rel]
                           for rel in expected): continue
                if not all(rel in existing for rel in files if rel not in expected): continue
                transition=source; break
            if transition is None:
                raise Stop(L('Không ghi đè bộ cài khác. Dùng VPS thử sạch.', 'Another installer will not be overwritten. Use a clean test VPS.', 'Ein anderer Installer wird nicht überschrieben. Neuen Test-VPS verwenden.'))
            _run_program_transaction(files,transition,tuple(PROGRAM_TRANSITIONS[transition]))
        for rel,(src,dest,mode) in files.items():
            if not dest.exists():
                atomic_bytes(dest,src.read_bytes(),mode,replace=False)
    finally:
        lock.close()

def migration_structurally_complete(done=Path('/var/lib/golden-max/migration-done.json'),
                                    units=('golden-clean-dashboard.service','golden-max-broker.service',
                                           'golden-clean-agent.timer','golden-clean-backup.timer'),
                                    execute=run, opener=None):
    """Structural rerun check: migration done, units active, Dashboard HTTP
    responding (200 or 503 health JSON); agent truth gated by finish()."""
    try:
        if json.loads(Path(done).read_text()).get('version')!='1.4': return False
    except Exception: return False
    for unit in units:
        if execute(['systemctl','is-active',unit],ok=True)!='active': return False
    try:
        import urllib.error
        open_url=opener or urllib.request.build_opener(urllib.request.ProxyHandler({})).open
        try:
            with open_url(f'http://{SERVER}:8888/healthz',timeout=5) as r:
                body=json.loads(r.read(4096))
        except urllib.error.HTTPError as e:
            if e.code!=503: return False
            body=json.loads(e.read(4096))
        return isinstance(body,dict) and 'ok' in body and 'fresh' in body
    except Exception: return False

def install_diagnostics():
    """Report bounded, read-only gate diagnostics, never raw logs or secrets."""
    units=('wg-quick@wg0.service','pihole-FTL.service','unbound.service',
           'golden-clean-firewall.service','golden-clean-dashboard.service',
           'golden-max-broker.service','golden-clean-agent.timer','golden-clean-backup.timer')
    print(L('Chẩn đoán chỉ đọc:', 'Read-only diagnostics:', 'Schreibgeschützte Diagnose:'))
    for unit in units:
        result=run(['systemctl','show','-p','LoadState','-p','ActiveState','--value',unit],ok=True)
        status=(result or '').splitlines()
        allowed={'loaded','not-found','masked','error','bad-setting','active','inactive','failed','activating','deactivating','reloading','maintenance'}
        print(unit+': '+(', '.join(status) if status and all(k in allowed for k in status) else 'UNKNOWN'))
    print('Firewall exact-check: '+('PASS' if run(['/bin/bash',str(APP/'firewall.sh'),'--check'],ok=True) is not None else 'FAIL'))
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://{SERVER}:8888/healthz',timeout=5) as response:
            print('Dashboard healthz HTTP '+str(response.status))
    except urllib.error.HTTPError as error:
        print('Dashboard healthz HTTP '+str(error.code))
    except (OSError,ValueError):
        print('Dashboard healthz: UNKNOWN')
    print(L('Kiểm tra service lỗi và firewall đã phê duyệt; không tự sửa hoặc xóa rule.',
            'Review any failed service and the approved firewall; do not repair automatically or flush rules.',
            'Fehlerhafte Dienste und genehmigte Firewall prüfen; nicht automatisch reparieren oder Regeln leeren.'))

def confirm_fresh_install(ask=input):
    host=socket.gethostname()
    print(L('Chỉ cài trên VPS thử CÀI SẠCH. Máy sẽ được cấu hình VPN, DNS và tường lửa.', 'Install only on a CLEAN test VPS. VPN, DNS and firewall will be configured.', 'Nur auf einem NEUEN Test-VPS installieren. VPN, DNS und Firewall werden konfiguriert.'))
    return ask((L('Nhập INSTALL ', 'Type INSTALL ', 'INSTALL eingeben: ') + str(host) + L(' để cài trên đúng VPS này: ', ' to install on this exact VPS: ', ' zur Installation auf genau diesem VPS: '))) == 'INSTALL '+host

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--bootstrap',action='store_true')
    ap.add_argument('--rollback-final',action='store_true')
    ap.add_argument('--trial',action='store_true')
    ap.add_argument('--ssh',action='store_true')
    ap.add_argument('--user',default='root')
    args=ap.parse_args()
    os.umask(0o077)
    if args.bootstrap:
        if not (args.trial and os.geteuid()==0 and args.ssh and sys.stdin.isatty()):
            raise Stop(L('Cần chạy install.sh --trial bằng sudo trong phiên SSH trực tiếp.', 'Run install.sh --trial with sudo in a direct SSH session.', 'install.sh --trial mit sudo in einer direkten SSH-Sitzung ausführen.'))
        s=load()
        if s and (s.get('rehearsal_release')!='1.4' or s.get('distribution')!='golden-max-r4-clean' or s.get('profile')!='1'): raise Stop(L('Không nâng cấp hoặc ghi đè máy v1.3. Dùng VPS thử sạch.', 'Do not upgrade or overwrite a v1.3 host. Use a clean test VPS.', 'Keinen v1.3-Host aktualisieren oder überschreiben. Neuen Test-VPS verwenden.'))
        if args.rollback_final and not s:
            raise Stop(L('Chưa có checkpoint để quay lui.', 'No checkpoint exists for rollback.', 'Kein Checkpoint für Rollback vorhanden.'))
        if not s:
            p=menu(L('Golden VPN — bộ cài sạch (bản review)', 'Golden VPN — clean installer (Public Preview)', 'Golden VPN — Neuinstallation (Public Preview)'),{'1':L('Cài Golden VPN Max đầy đủ', 'Install Golden VPN Max', 'Golden VPN Max installieren'),'3':L('Chỉ kiểm tra máy, không cài', 'Check the host only; do not install', 'Nur Host prüfen; nicht installieren')})
            try: wan=preflight(ssh=args.ssh)
            except Stop as e: print(e); return 1
            print(L('PASS: điều kiện máy cơ bản, DNS và cổng nội bộ.', 'PASS: basic host requirements, DNS and local ports.', 'PASS: Grundanforderungen, DNS und lokale Ports.'))
            if p=='3': print(L('Chưa cài gì. Firewall cloud và iPhone chưa kiểm tra được.', 'Nothing was installed. Cloud firewall and iPhone have not been verified.', 'Nichts installiert. Cloud-Firewall und iPhone noch nicht geprüft.')); return 0
            if not confirm_fresh_install():
                print(L('Đã dừng, chưa cài hoặc đổi cấu hình.', 'Stopped; no installation or configuration changes.', 'Angehalten; keine Installation oder Konfigurationsänderung.')); return 2
            s={'profile':p,'wan':wan,'user':args.user,'done':[],'machine':Path('/etc/machine-id').read_text().strip(),'rehearsal_release':'1.4','distribution':'golden-max-r4-clean'}
            temp=Path(tempfile.mkdtemp(prefix='.golden-clean-',dir=STATE.parent))
            atomic(temp/'state.json',json.dumps(s,ensure_ascii=False)+'\n')
            os.rename(temp,STATE)
            rootfd=os.open(STATE.parent,os.O_DIRECTORY); os.fsync(rootfd); os.close(rootfd)
        if not args.ssh: raise Stop(L('Hãy đăng nhập SSH trực tiếp.', 'Connect via direct SSH.', 'Direkt per SSH verbinden.'))
        if s['user']!=args.user: raise Stop(L('Hãy quay lại bằng tài khoản SSH đã bắt đầu cài.', 'Return using the SSH account that started installation.', 'Mit dem SSH-Konto zurückkehren, das die Installation begonnen hat.'))
        if s['machine']!=Path('/etc/machine-id').read_text().strip(): raise Stop(L('Checkpoint không thuộc máy này.', 'Checkpoint does not belong to this host.', 'Checkpoint gehört nicht zu diesem Host.'))
        if s.get('status')=='client-confirmed':
            hostname=socket.gethostname()
            if hostname!='golden-vpn-r41-test':
                raise Stop(L('Chỉ áp dụng chuyển tiếp này trên golden-vpn-r41-test.', 'This historical transition is restricted to golden-vpn-r41-test.', 'Dieser historische Übergang ist auf golden-vpn-r41-test beschränkt.'))
            action='ROLLBACK' if args.rollback_final else 'UPGRADE'
            if input((L('Nhập ', 'Type ', 'Eingeben: ') + str(action) + ' ' + str(hostname) + ': '))!=f'{action} {hostname}':
                print(L('Đã dừng, chưa thay đổi chương trình.', 'Stopped; program unchanged.', 'Angehalten; Programm unverändert.'));return 2
            sys.path.insert(0,str(HERE/'max'))
            from deployed_upgrade import install as upgrade
            try:
                result=upgrade(sys.modules[__name__],s,rollback_only=args.rollback_final)
            except (OSError,ValueError) as err:
                raise Stop(L('Chuyển tiếp Final: ', 'Historical program transition: ', 'Historischer Programmübergang: ')+str(err)) from None
            if result=='rolled-back':
                print(L('Đã quay lui chương trình; không đổi VPN, khóa/profile hay checkpoint.', 'Program rolled back; VPN, keys/profiles and checkpoint unchanged.', 'Programm zurückgesetzt; VPN, Schlüssel/Profile und Checkpoint unverändert.'))
            else:
                print(L('Kiểm tra nội bộ đạt. Checkpoint client-confirmed được giữ nguyên; chưa nghiệm thu reboot hoặc iPhone phiên bản này.', 'Internal checks passed. Client-confirmed checkpoint retained; reboot/iPhone not yet verified for this version.', 'Interne Prüfungen bestanden. Client-confirmed-Checkpoint erhalten; Neustart/iPhone für diese Version noch nicht geprüft.'))
            return 0
        if args.rollback_final: raise Stop(L('Chỉ quay lui Final khi checkpoint đã client-confirmed.', 'Historical rollback requires a client-confirmed checkpoint.', 'Historisches Rollback erfordert einen Client-confirmed-Checkpoint.'))
        if not shutil.which('tmux',path=SAFE_PATH):
            print(L('Đang chuẩn bị tmux. Chưa tắt SSH ở bước ngắn này.', 'Preparing tmux. SSH remains connected during this short step.', 'tmux wird vorbereitet. SSH bleibt bei diesem kurzen Schritt verbunden.'),flush=True)
            apt('tmux')
        install_programs(s)
        return subprocess.call(tmux_installer_command(),env=utf8_env())
    import fcntl
    lock=open(STATE/'run.lock','a')
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: raise Stop(L('Đang có bộ cài chạy. Quay lại bằng lệnh cài ban đầu.', 'Installer is already running. Reconnect using the original installation command.', 'Installer läuft bereits. Mit ursprünglichem Installationsbefehl erneut verbinden.')) from None
    s=load()
    if not s or (s.get('rehearsal_release')!='1.4' or s.get('distribution')!='golden-max-r4-clean') or s['machine']!=Path('/etc/machine-id').read_text().strip(): raise Stop(L('Checkpoint không thuộc máy này. Dùng VPS sạch.', 'Checkpoint does not belong to this host. Use a clean VPS.', 'Checkpoint gehört nicht zu diesem Host. Neuen VPS verwenden.'))
    while True:
        try:
            if not setup(s): return 0
            current_wan=json.loads(run(['ip','-j','route','get','1.1.1.1']))[0]['dev']
            if current_wan!=s['wan']: raise Stop(L('Card mạng đã thay đổi. Giữ nguyên checkpoint để Muse kiểm tra.', 'Network interface changed. Preserve the checkpoint for review.', 'Netzwerkschnittstelle hat sich geändert. Checkpoint zur Prüfung behalten.'))
            if 'guard' in s['done']: require_approved_firewall()
            ensure_boot_units(s); resume_dns_policy(s); run_steps(s)
            sys.path.insert(0,str(APP/'max'))
            from migration import migrate
            try:
                migrate(APP/'max',fresh=True)
            except Exception:
                # After a completed first run migrate() re-probes /healthz,
                # which is 503 whenever any transient Agent check is false,
                # even though Dashboard/broker/Agent/Ops are structurally
                # healthy. That blocked reaching finish(), the real gate.
                if not migration_structurally_complete():
                    install_diagnostics()
                    raise Stop(L('Dashboard, Agent hoặc Ops chưa qua kiểm tra. Giữ nguyên VPN và checkpoint.', 'Dashboard migration not verified. VPN and checkpoint preserved.', 'Dashboard-Migration nicht bestätigt. VPN und Checkpoint erhalten.')) from None
                print(L('Dashboard/Agent/Ops đã cài từ lần chạy trước; kiểm tra sức khỏe đầy đủ ở bước cuối.', 'Dashboard/Agent/Ops were installed earlier; full health checks follow at the final step.', 'Dashboard/Agent/Ops wurden zuvor installiert; vollständige Gesundheitsprüfung folgt im letzten Schritt.'))
            try:
                from final_ops import install
                install(s)
            except Exception:
                install_diagnostics()
                raise Stop(L('Ops chưa qua kiểm tra. Giữ nguyên VPN và checkpoint.', 'Ops installation not verified. VPN and checkpoint preserved.', 'Ops-Installation nicht bestätigt. VPN und Checkpoint erhalten.')) from None
            previous_status=s.get('status')
            observed=finish(s)
            if previous_status!='client-confirmed':
                s['status']=observed; save(s)
            if s['status']=='client-confirmed': print(L('Cài nội bộ đạt, hai handshake đã ghi nhận, người dùng đã xác nhận thử iPhone. Hãy xóa bản profile trong thư mục tải sau khi nhập vào WireGuard.', 'Internal installation passed, both handshakes recorded, and iPhone testing confirmed by the operator. Delete downloaded profile copies after importing them into WireGuard.', 'Interne Installation bestanden, beide Handshakes aufgezeichnet und iPhone-Test vom Bediener bestätigt. Heruntergeladene Profilkopien nach dem Import in WireGuard löschen.'))
            return 0
        except Stop as e:
            print('\n'+str(e))
            if menu(L('Xử lý', 'Recovery options', 'Wiederherstellungsoptionen'),{'1':L('Thử lại bước hiện tại', 'Retry current step', 'Aktuellen Schritt wiederholen'),'2':L('Dừng và giữ tiến độ', 'Stop and keep checkpoint', 'Anhalten und Checkpoint behalten')},'2')=='2': return 2

if __name__=='__main__':
    if (HERE/'REVIEW_HOLD').exists(): sys.exit(L('Bản review chưa cho phép cài.', 'This review bundle cannot be installed.', 'Dieses Review-Paket kann nicht installiert werden.'))
    try: sys.exit(main() or 0)
    except Stop as e: print(str(e)); sys.exit(2)
    except (KeyboardInterrupt,EOFError): print(L('\nĐã ngắt. Chạy lại lệnh cài để tiếp tục checkpoint.', '\nInterrupted. Run the original installation command to resume from the checkpoint.', '\nUnterbrochen. Zum Fortsetzen vom Checkpoint ursprünglichen Installationsbefehl ausführen.')); sys.exit(2)
    except Exception: print(L('\nBộ cài gặp tình huống chưa được hỗ trợ. Không tự sửa hệ thống. Hãy giữ VPS thử nghiệm để Muse kiểm tra.', '\nUnsupported installer state. No automatic repair. Keep the test VPS for review.', '\nNicht unterstützter Installer-Zustand. Keine automatische Reparatur. Test-VPS zur Prüfung behalten.')); sys.exit(2)
