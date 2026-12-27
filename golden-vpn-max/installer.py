#!/usr/bin/env python3
"""Golden VPN Max: fresh, dedicated lab VPS only."""
import stat, argparse, hashlib, ipaddress, json, os, pathlib, pwd, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request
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
DEFAULT_ADLISTS=(
    ('https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts','Golden default'),
    ('https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/multi.txt','HaGeZi Multi Normal'),
)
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
            '-e','PYTHONUTF8=1','-s','golden-install',
            'exec env LANG='+UTF8_LOCALE+' LC_ALL='+UTF8_LOCALE+
            ' PYTHONUTF8=1 /usr/bin/python3 -I /opt/golden-clean/installer.py']

def run(args, data=None, timeout=120, env=None, ok=False, no_tty=False):
    try:
        p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=timeout,env=dict(os.environ if env is None else env,LC_ALL='C',PATH=SAFE_PATH),stdin=subprocess.DEVNULL if data is None else None,start_new_session=no_tty)
    except FileNotFoundError:
        if ok: return None
        raise Stop(f'Thiếu lệnh: {args[0]}. Bấm 1 để thử lại.') from None
    except subprocess.TimeoutExpired:
        if ok: return None
        raise Stop(f'Lệnh {args[0]} quá thời gian ({timeout}s). Bấm 1 để thử lại.') from None
    except OSError:
        if ok: return None
        raise Stop(f'Không thể chạy lệnh {args[0]}. Bấm 1 để thử lại.') from None
    if p.returncode:
        if ok: return None
        raise Stop('Một bước cài đặt chưa thành công. Bấm 1 để thử lại.')
    return p.stdout.strip()

def atomic_bytes(p,data,mode=0o600,replace=True):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_symlink(): raise Stop('Phát hiện liên kết không an toàn. Dùng VPS sạch.')
    if not replace and p.exists():
        if p.read_bytes()==data: return
        raise Stop('Có tệp khác cấu hình dự kiến. Dùng VPS sạch; không ghi đè.')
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
        v=ask('Chọn số: ').strip() or default
        if v in choices: return v
        print('Chọn một số trong danh sách.')

def valid_endpoint(value, resolve=socket.getaddrinfo):
    v=value.strip().lower().rstrip('.')
    try:
        ip=ipaddress.ip_address(v)
        if ip.version!=4 or not ip.is_global: raise ValueError
        return v,{str(ip)}
    except ValueError:
        if re.fullmatch(r'[0-9.]+',v): raise Stop('IP phải là IPv4 công khai.') from None
    if len(v)>253 or '.' not in v or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',x) for x in v.split('.')): raise Stop('Nhập IPv4 hoặc tên miền, không kèm https, cổng hay đường dẫn.')
    try: ips={a[4][0] for a in resolve(v,None,socket.AF_INET,socket.SOCK_DGRAM)}
    except OSError: raise Stop('Tên miền chưa phân giải. Nhập IPv4 công khai của VPS.') from None
    if not ips or not all(ipaddress.ip_address(x).is_global for x in ips): raise Stop('Tên miền phải trỏ đến IPv4 công khai.')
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
        raise Stop(f'Cổng {port} đang được dịch vụ khác dùng. Hãy dùng VPS sạch.')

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
            raise Stop('DNS máy dùng cấu hình stub tùy chỉnh. Dừng để Muse kiểm tra; không ghi đè.')
        if not works(): raise Stop('DNS máy chưa hoạt động. Bấm 1 để thử lại.')
        return
    if execute(['systemctl','is-active','systemd-resolved'],ok=True)!='active':
        raise Stop('DNS mặc định của Ubuntu chưa hoạt động. Dừng để Muse kiểm tra.')
    try:
        servers=[x.split()[1] for x in upstream.read_text().splitlines() if x.split()[:1]==['nameserver'] and len(x.split())>=2]
        if not any(not ipaddress.ip_address(x).is_loopback and not ipaddress.ip_address(x).is_unspecified for x in servers): raise ValueError
    except (OSError,ValueError):
        raise Stop('Chưa có DNS upstream của VPS. Không đổi cấu hình DNS; bấm 1 để thử lại.') from None
    old=os.readlink(resolv)
    replace_link(str(upstream))
    try:
        if not works(): raise Stop('DNS upstream chưa hoạt động. Đã khôi phục cấu hình cũ; bấm 1 để thử lại.')
    except BaseException:
        replace_link(old)
        raise

def preflight(existing=False, ssh=True):
    if os.geteuid()!=0: raise Stop('Thiếu quyền quản trị. Đăng nhập bằng tài khoản có sudo.')
    if not ssh: raise Stop('Hãy đăng nhập SSH trực tiếp vào VPS mới, không qua VPN cũ.')
    release=dict(x.split('=',1) for x in Path('/etc/os-release').read_text().splitlines() if '=' in x)
    if release.get('ID','').strip('"')!='ubuntu' or release.get('VERSION_ID','').strip('"') not in ('22.04','24.04'): raise Stop('Hãy tạo VPS Ubuntu 22.04 hoặc 24.04.')
    if os.uname().machine not in ('x86_64','aarch64'): raise Stop('Hãy chọn VPS AMD64 hoặc ARM64.')
    if Path('/proc/1/comm').read_text().strip()!='systemd': raise Stop('Hãy dùng VPS đầy đủ có systemd, không dùng container.')
    mem={x.split(':')[0]:int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith(('MemTotal:','MemAvailable:'))}
    if mem.get('MemTotal',0)<900*1024 or mem.get('MemAvailable',0)<350*1024: raise Stop('RAM chưa đủ. Chọn VPS từ 1 GB RAM, khuyến nghị 2 GB.')
    if shutil.disk_usage('/').free<5*1024**3: raise Stop('Ổ đĩa còn ít. Hãy dành ít nhất 5 GiB trống.')
    if run(['getent','ahostsv4','github.com'],ok=True) is None: raise Stop('DNS hiện tại không hoạt động. Chọn VPS có kết nối Internet bình thường.')
    routes=run(['ip','-j','route','get','1.1.1.1']); wan=json.loads(routes)[0]['dev']
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,15}',wan) or wan=='wg0': raise Stop('Không xác định được mạng Internet trực tiếp. Hãy dùng VPS sạch.')
    if existing: return wan
    footprints=(Path('/etc/pihole'),Path('/opt/wg-golden'),Path('/etc/wg-golden.env'),
                Path('/opt/golden-max-v1.3'),Path('/opt/golden-max-v1.4'),
                Path('/opt/golden-ops-v1'),Path('/var/lib/golden-max'),APP,STATE)
    if any(p.exists() or p.is_symlink() for p in footprints) or any(Path('/etc/wireguard').glob('*.conf')) or shutil.which('pihole',path=SAFE_PATH):
        raise Stop('Máy đã có VPN/DNS hoặc dữ liệu cũ. Hãy dùng VPS sạch.')
    if 'Status: active' in (run(['ufw','status'],ok=True) or ''): raise Stop('Máy có UFW đang bật. Dùng VPS sạch với firewall mặc định của nhà cung cấp.')
    for r in json.loads(run(['ip','-j','route','show'])):
        dst=r.get('dst','default')
        if dst!='default' and ipaddress.ip_network(dst,strict=False).overlaps(ipaddress.ip_network(NET)): raise Stop('Mạng máy chủ trùng mạng VPN. Hãy chọn VPS khác.')
    check_listeners(run(['ss','-H','-lntup']))
    return wan

def apt(*pkgs):
    env=dict(os.environ,DEBIAN_FRONTEND='noninteractive',NEEDRESTART_MODE='a')
    run(['apt-get','-o','DPkg::Lock::Timeout=180','update'],timeout=600,env=env)
    run(['apt-get','-o','DPkg::Lock::Timeout=180','install','-y','--no-install-recommends',*pkgs],timeout=1800,env=env)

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
        raise Stop('Thiếu đường dẫn systemd hoặc dấu mốc Dashboard.') from None
    good_kind=stat.S_ISDIR(info.st_mode) if directory else (stat.S_ISREG(info.st_mode) and info.st_nlink==1)
    if not good_kind or info.st_uid!=os.geteuid() or info.st_mode&0o022:
        raise Stop('Đường dẫn systemd hoặc dấu mốc Dashboard không an toàn.')
    return info.st_mode


def _boot_migration_done(marker):
    path=Path(marker)
    if _boot_path_mode(path,missing=True) is None:
        return False
    _boot_path_mode(path.parent,directory=True)
    try: result=json.loads(path.read_text())
    except (OSError,ValueError):
        raise Stop('Dấu mốc Dashboard không đọc được.') from None
    if not isinstance(result,dict) or result.get('version')!='1.4':
        raise Stop('Dấu mốc Dashboard không đúng phiên bản.')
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
            raise Stop('Unit systemd khác cấu hình dự kiến; không ghi đè.')
        if current!=text.encode():
            plan.append((path,text))
    # Do not let a local/template/volatile override silently reintroduce
    # After=nss-lookup.target. systemctl has the complete effective search path.
    for name in ('wg-quick@wg0.service','pihole-FTL.service'):
        allowed=str(root/(name+'.d')/'golden-clean.conf')
        paths=execute('show',name,'-p','DropInPaths','--value')
        if isinstance(paths,str) and any(p!=allowed for p in paths.split()):
            raise Stop('Unit systemd có drop-in ngoài bộ cài; không sửa.')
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
    atomic('/etc/sysctl.d/91-golden-clean.conf','net.ipv4.ip_forward=1\n',0o644,replace=False)
    run(['sysctl','-w','net.ipv4.ip_forward=1'])

def prepare_unbound_anchor(root=Path('/var/lib/unbound/root.key')):
    account=pwd.getpwnam('unbound')
    directory=root.parent
    directory.mkdir(mode=0o755,parents=True,exist_ok=True)
    if directory.is_symlink() or not directory.is_dir():
        raise Stop('Thư mục DNSSEC không an toàn.')
    if root.is_symlink() or (root.exists() and not root.is_file()):
        raise Stop('Tệp DNSSEC root.key không an toàn.')
    if not root.exists() or root.stat().st_size==0:
        # unbound-anchor returns 1 when it updates the anchor; validate the file
        # and the running resolver below rather than treating 1 as a failure.
        with tempfile.TemporaryDirectory(prefix='.golden-anchor-',dir=directory) as tmp:
            candidate=Path(tmp)/'root.key'
            run(['unbound-anchor','-a',str(candidate)],timeout=120,ok=True)
            if candidate.is_symlink() or not candidate.is_file() or not candidate.stat().st_size:
                raise Stop('unbound-anchor chưa tạo được DNSSEC root.key.')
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
    if svc('is-active','unbound')!='active': raise Stop('Unbound chưa hoạt động.')
    if not dns_answer('127.0.0.1','example.com',5335): raise Stop('Unbound chưa phân giải được DNS. Bấm 1 để thử lại.')
    signed=run(['dig','@127.0.0.1','-p','5335','cloudflare.com','A','+dnssec','+time=4','+tries=1'])
    if not re.search(r'^;; flags:.*\bad\b',signed,re.M): raise Stop('Unbound chưa xác nhận DNSSEC.')
    bogus=run(['dig','@127.0.0.1','-p','5335','dnssec-failed.org','A','+dnssec','+time=4','+tries=1'])
    if 'status: SERVFAIL' not in bogus: raise Stop('Unbound chưa từ chối DNSSEC lỗi.')

# Offline approval only. Release engineering replaces both values together.
def file_digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()

def pihole_receipt(script,complete=False):
    # Evidence, never an authorization to run an untrusted file.
    report={'source':'https://install.pi-hole.net','sha256':file_digest(script),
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
    with tempfile.TemporaryDirectory(dir=STATE) as folder:
        tmp=Path(folder)/'basic-install.sh'
        run(['curl','-q','--proto','=https','--proto-redir','=https','--tlsv1.2','-fLsS','--max-time','90','--max-filesize','2097152','-o',str(tmp),'https://install.pi-hole.net'],timeout=100)
        if not tmp.is_file() or not 0<tmp.stat().st_size<=2*1024*1024:raise Stop('Kích thước bộ cài Pi-hole bất thường.')
        atomic_bytes(installer,tmp.read_bytes())
    pihole_receipt(installer)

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
    if not run(['getent','ahostsv4','github.com'],ok=True): raise Stop('DNS máy chưa hoạt động sau bước Pi-hole. Bấm 1 để thử lại.')

def key(path,gen):
    if not path.exists(): atomic(path,run(['wg',gen])+'\n',replace=False)
    v=path.read_text().strip()
    if not re.fullmatch(r'[A-Za-z0-9+/]{43}=',v): raise Stop('Khóa VPN không hợp lệ. Không tự tạo đè khóa cũ.')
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
    if path.is_symlink() or not path.is_file(): raise Stop('Không tìm thấy cơ sở dữ liệu DNS chuẩn. Giữ nguyên tiến độ để kiểm tra.')
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=10)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()!=(1,): raise Stop('Nhóm DNS mặc định chưa hoạt động. Giữ tiến độ để kiểm tra.')
                for typ,domain in DNS_POLICY:
                    row=db.execute('SELECT id,enabled FROM domainlist WHERE type=? AND domain=?',(typ,domain)).fetchone()
                    if row is None:
                        db.execute('INSERT INTO domainlist(type,domain,enabled,comment) VALUES(?,?,1,?)',(typ,domain,'Golden default'))
                        row=db.execute('SELECT id,enabled FROM domainlist WHERE type=? AND domain=?',(typ,domain)).fetchone()
                    elif row[1]!=1:
                        # Existing explicit user-disabled entries are not silently re-enabled.
                        raise Stop('Một quy tắc DNS mặc định đã bị tắt. Giữ nguyên để Muse kiểm tra.')
                    db.execute('INSERT OR IGNORE INTO domainlist_by_group(domainlist_id,group_id) VALUES(?,0)',(row[0],))
                if not policy_present(db): raise Stop('Chưa xác nhận được chính sách DNS. Không đánh dấu hoàn thành.')
    except sqlite3.Error:
        raise Stop('Cơ sở dữ liệu DNS không đúng định dạng hoặc đang bận. Bấm 1 để thử lại.') from None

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
    raise Stop('Chính sách DNS chưa được xác nhận. Bấm 1 để thử lại; không cài lại từ đầu.')

def resume_dns_policy(s,persist=save):
    if 'dns' not in s['done'] or s.get('dns_policy_v12') is True: return
    print('Đang thực hiện: hoàn thiện chính sách DNS từ checkpoint',flush=True)
    apply_dns_policy()
    if 'backup' in s['done']:
        svc('start','golden-clean-backup.service')
        from services import verify_latest_backup
        if not verify_latest_backup(): raise Stop('Backup cấu hình mới chưa được xác minh. Bấm 1 để thử lại.')
    s['dns_policy_v12']=True; persist(s)

def seed_default_adlists(path=GRAVITY):
    # Only the clean DNS stage calls this; do not modify pre-existing choices.
    path=Path(path)
    if path.is_symlink() or not path.is_file(): raise Stop('Chưa có cơ sở dữ liệu Gravity chuẩn.')
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=10)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()!=(1,):
                    raise Stop('Nhóm Gravity mặc định chưa bật.')
                for address,label in DEFAULT_ADLISTS:
                    db.execute('INSERT INTO adlist(address,enabled,comment,type) VALUES(?,1,?,0) ON CONFLICT(address,type) DO NOTHING',(address,label))
                    row=db.execute('SELECT id,enabled FROM adlist WHERE address=? AND type=0',(address,)).fetchone()
                    if not row or row[1]!=1 or not db.execute('SELECT 1 FROM adlist_by_group WHERE adlist_id=? AND group_id=0',(row[0],)).fetchone():
                        raise Stop('Danh sách '+label+' đã bị tắt hoặc không thuộc nhóm mặc định; không ghi đè.')
    except sqlite3.Error:
        raise Stop('Chưa đăng ký được danh sách Gravity. Giữ nguyên tiến độ và bấm 1 để thử lại.') from None

def verify_default_adlists(path=GRAVITY):
    path=Path(path)
    if path.is_symlink() or not path.is_file(): return False
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
            for address,_ in DEFAULT_ADLISTS:
                active=db.execute('''SELECT 1 FROM adlist AS a
                    JOIN adlist_by_group AS ag ON ag.adlist_id=a.id
                    JOIN "group" AS g ON g.id=ag.group_id
                    WHERE a.address=? AND a.type=0 AND a.enabled=1 AND g.id=0 AND g.enabled=1
                      AND a.status IN (1,2,3) AND EXISTS (SELECT 1 FROM gravity WHERE adlist_id=a.id)''',(address,)).fetchone()
                if not active: return False
    except sqlite3.Error: return False
    return True

def stage_dns(s):
    for k,v in [('dns.upstreams','["127.0.0.1#5335"]'),('dns.interface','wg0'),('dns.listeningMode','BIND'),('dns.queryLogging','false'),('misc.privacylevel','2'),('database.maxDBdays','7'),('dns.hostRecord','golden-vpn.home.arpa,10.66.66.1'),('dns.blocking.mode','NULL'),('webserver.port','')]: run(['pihole-FTL','--config',k,v])
    unit('pihole-FTL.service.d/golden-clean.conf',PIHOLE_DROPIN)
    svc('daemon-reload'); svc('enable','pihole-FTL'); svc('restart','pihole-FTL')
    seed_default_adlists()
    run(['pihole','-g'],timeout=900)
    apply_dns_policy()
    if not verify_default_adlists():
        raise Stop('Gravity chưa có dữ liệu cho cả StevenBlack và HaGeZi Multi Normal. Kiểm tra mạng ra ngoài rồi bấm 1 để thử lại.')
    if not dns_answer(SERVER,'example.com'): raise Stop('Pi-hole chưa phân giải được DNS qua VPN. Bấm 1 để thử lại.')
    s['dns_policy_v12']=True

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
        raise Stop('Chỉ cài bot riêng Golden Ops sau khi hoàn tất VPN.')
    
def stage_export(s):
    # Root-only originals. Export copies only into the authenticated SSH user's private folder.
    u=pwd.getpwnam(s['user']); h=os.open(u.pw_dir,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        try: os.mkdir('Golden-VPN-iPhone',0o700,dir_fd=h)
        except FileExistsError: pass
        d=os.open('Golden-VPN-iPhone',os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=h)
        try:
            st=os.fstat(d)
            if st.st_uid not in (0,u.pw_uid) or st.st_mode&0o077: raise Stop('Thư mục xuất profile có quyền không an toàn. Dùng VPS sạch.')
            for f in (STATE/'clients').iterdir():
                if f.suffix not in ('.conf','.png'): continue
                raw=f.read_bytes()
                try: fd=os.open(f.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=d)
                except FileExistsError:
                    fd=os.open(f.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
                    import stat
                    with os.fdopen(fd,'rb') as o:
                        if not stat.S_ISREG(os.fstat(o.fileno()).st_mode) or os.fstat(o.fileno()).st_uid not in (0,u.pw_uid) or os.fstat(o.fileno()).st_mode&0o077 or o.read(len(raw)+1)!=raw: raise Stop('Tệp xuất đã tồn tại và khác bản gốc. Không ghi đè.')
                    continue
                with os.fdopen(fd,'wb') as o: o.write(raw); o.flush(); os.fsync(o.fileno()); os.fchown(o.fileno(),u.pw_uid,u.pw_gid)
            os.fchown(d,u.pw_uid,u.pw_gid)
        finally: os.close(d)
    finally: os.close(h)

def run_steps(s, handlers=None, persist=save):
    handlers=handlers or {x:globals()['stage_'+x] for x in STEPS}
    for n in STEPS:
        if n in s['done']: continue
        print('Đang thực hiện: '+{'packages':'gói nền','guard':'tường lửa riêng','unbound':'Unbound','pihole':'Pi-hole','wireguard':'WireGuard và hai profile','dns':'chính sách DNS','golden':'Golden agent và dashboard','backup':'backup cấu hình nội bộ','telegram':'Telegram (nếu chọn)','export':'xuất profile iPhone'}[n],flush=True)
        try: handlers[n](s)
        except Stop: raise
        except Exception: raise Stop('Bước vừa hiển thị chưa hoàn thành. Bấm 1 để thử lại hoặc 2 để giữ tiến độ.') from None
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
    print(f'''\nNếu chưa kết nối được từ iPhone: mở UDP {PORT} tại firewall nhà cung cấp.
Nguyên tắc chung: cho phép SSH TCP 22 từ IP quản trị tin cậy và WireGuard UDP {PORT} từ IPv4 thiết bị; 0.0.0.0/0 nếu cần đổi mạng. Không mở DNS TCP/UDP 53 hoặc Dashboard TCP 8888 ra Internet.
Ví dụ: Oracle Cloud (Security Lists/NSG), Hetzner (Cloud Firewall), DigitalOcean (Cloud Firewall), Vultr (Firewall Group), máy tự quản (router/firewall mạng ngoài). Gắn rule đúng máy; xem docs/INSTALL.vi.md trong gói.
Giữ quyền SSH, rule nhà cung cấp và kết nối đi ra thiết yếu; không flush hay tắt firewall. Không thể xác minh firewall ngoài từ chính VPS; thử handshake trên thiết bị thật.''')

def finish(s, check=health, handshake=handshakes, ask=input):
    h=check(s)
    for name,v in h.items(): print(('PASS: ' if v else 'CHƯA ĐẠT: ')+name)
    if not all(h.values()): raise Stop('Kiểm tra nội bộ chưa đạt. Bấm 1 để kiểm tra lại; không cài lại từ đầu.')
    print('Bot riêng Telegram mặc định tắt. Sau nghiệm thu, xem README nếu muốn bật.')
    print('\nCÀI NỘI BỘ ĐÃ QUA KIỂM TRA. Từ SFTP tài khoản SSH của bạn, tải hai file .conf trong thư mục Golden-VPN-iPhone ở thư mục nhà. Mở từng file bằng ứng dụng WireGuard. Không gửi file cho ai. HOME+ dùng DNS VPN; Full Tunnel đưa IPv4 qua VPN và chặn IPv6 (không hỗ trợ Internet IPv6). Bật từng profile rồi mở http://10.66.66.1:8888 và http://golden-vpn.home.arpa:8888 trong Safari. Khi bật Full Tunnel, mở https://api.ipify.org để kiểm tra IP của VPS.')
    while True:
        a,b=handshake()
        if a and b:
            print('PASS: Cả hai profile từng handshake. Không thể tự chứng minh Safari và DNS trên iPhone từ VPS.')
            c=menu('Đã thử trên iPhone?',{'1':'Cả hai profile mở được dashboard bằng IP và tên miền, Full Tunnel ra Internet qua IP VPS','2':'Chưa thử đủ, giữ tiến độ'},'2',ask)
            return 'client-confirmed' if c=='1' else 'pending-client-validation'
        print('Còn một việc: kết nối thử hai profile. '+('HOME+ đã handshake. ' if a else 'HOME+ chưa handshake. ')+('Full Tunnel đã handshake.' if b else 'Full Tunnel chưa handshake.'))
        firewall_help()
        v=menu('Kiểm tra từ iPhone',{'1':'Đã mở cổng/kết nối xong, kiểm tra lại','2':'Xem lại hướng dẫn','3':'Kết thúc, giữ trạng thái để quay lại'},'3',ask)
        if v=='3': print('Đã lưu tiến độ. Dùng lại lệnh duy nhất khi muốn kiểm tra tiếp.'); return 'pending-client'
        if v=='2': continue
        time.sleep(2)

def setup(s):
    if 'endpoint' not in s:
        default=public_ip()
        while True:
            try:
                val=input(f'IP công khai hoặc domain endpoint [{default or "nhập IP"}]: ').strip() or default or ''
                host,ips=valid_endpoint(val)
                if default and ips!={default}: raise Stop('Endpoint không trỏ duy nhất tới IP công khai của VPS. Nhập lại IP/domain.')
                if not default: raise Stop('Chưa xác minh được IPv4 công khai. Kiểm tra kết nối Internet rồi thử lại.')
                s['endpoint']=host; save(s); break
            except Stop as e:
                print(e)
                if menu('Tiếp tục?',{'1':'Nhập lại','2':'Dừng và giữ tiến độ'},'1')=='2': return False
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
        if root.is_symlink(): raise Stop('Gói cài có liên kết không an toàn.')
        for f in sorted(root.rglob('*')):
            if '__pycache__' in f.parts: continue
            if f.is_symlink() or not (f.is_dir() or f.is_file()):
                raise Stop('Gói cài có liên kết không an toàn.')
            if f.is_file():
                rel=f.relative_to(HERE).as_posix(); files[rel]=(f,APP/rel,mode)
    additional=('transition_pins.json','deployed_upgrade.py') if (HERE/'transition_pins.json').is_file() else ()
    for name in ('installer.py','services.py','firewall.sh','final_ops.py',*additional):
        f=HERE/name
        if f.is_symlink() or not f.is_file(): raise Stop('Gói cài thiếu tệp chương trình chuẩn.')
        files[name]=(f,APP/name,0o755 if name=='firewall.sh' else 0o644)
    return files

def _check_destination(path):
    # Refuse symlinked destination or any symlinked parent below APP.
    try: rel=path.relative_to(APP)
    except ValueError: raise Stop('Đường dẫn chương trình không an toàn.') from None
    cur=APP
    if cur.is_symlink(): raise Stop('Thư mục chương trình không an toàn.')
    for part in rel.parts:
        cur=cur/part
        if cur.is_symlink(): raise Stop('Phát hiện liên kết không an toàn. Dùng VPS sạch.')

def _journal_dir(): return STATE/'program-upgrade-journal'

def _legacy_journal_directory(journal):
    try:
        st=journal.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or stat.S_IMODE(st.st_mode)!=0o700:
        raise Stop('Nhật ký nâng cấp chương trình không an toàn.')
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
            raise Stop('Tệp nhật ký hoặc chương trình không an toàn.')
        data=stream.read(limit+1)
        if len(data)>limit:
            raise Stop('Tệp nhật ký hoặc chương trình vượt giới hạn.')
        return data,mode

def _legacy_destination(rel):
    dest=APP/rel
    _check_destination(dest)
    for parent in reversed(dest.relative_to(APP).parents):
        st=(APP/parent).lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode & 0o022:
            raise Stop('Thư mục chương trình không an toàn.')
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
        raise Stop('Nhật ký nâng cấp chương trình không đúng định dạng.')
    source,target,phase,entries=(meta[k] for k in ('from','to','phase','files'))
    if (not isinstance(source,str) or not isinstance(target,str) or not isinstance(phase,str)
        or phase not in ('prepared','committing','committed')
        or not isinstance(entries,list) or not 1<=len(entries)<=32):
        raise Stop('Nhật ký nâng cấp chương trình không đúng trạng thái.')
    expected=PROGRAM_TRANSITIONS.get(source)
    historical={'R4.1':{'R4.3'},'R4.3':{'R4.4'},'R4.4':{'R4.5'},'R4.5':{'R4.6'},
                'R4.5-wgonly':{'R4.7'},'R4.6':{'R4.7'}}
    if not expected or (target!='R4.8' and target not in historical.get(source,())):
        raise Stop('Nhật ký nâng cấp chương trình không đúng định dạng.')
    allowed=[set(expected)]
    if (source,target) in (('R4.1','R4.3'),('R4.5-wgonly','R4.7'),('R4.6','R4.7')):
        allowed.append(set(expected)-{'final_ops.py'})
    seen=set()
    backups=set()
    for entry in entries:
        base={'path','backup','mode','old_sha256','new_sha256'}
        if not isinstance(entry,dict) or set(entry) not in (base,base|{'old_mode'}):
            raise Stop('Nhật ký nâng cấp chương trình không đúng định dạng.')
        rel,backup,mode,old,new=(entry[k] for k in ('path','backup','mode','old_sha256','new_sha256'))
        old_mode=entry.get('old_mode',mode)
        if (not isinstance(rel,str) or rel not in expected or rel in seen
            or not isinstance(backup,str) or re.fullmatch(r'(?:[0-9]|[12][0-9]|3[01])\.bak',backup) is None
            or backup in backups or type(mode) is not int or mode!=_legacy_entry_mode(rel)
            or type(old_mode) is not int or old_mode not in (0o600,0o644,0o700,0o755)
            or old!=expected[rel] or not isinstance(new,str) or re.fullmatch(r'[0-9a-f]{64}',new) is None
            or not _legacy_target_known(target,rel,new)):
            raise Stop('Nhật ký nâng cấp chương trình không khớp tệp đã duyệt.')
        seen.add(rel); backups.add(backup)
    if seen not in allowed or backups!={f'{i}.bak' for i in range(len(entries))}:
        raise Stop('Nhật ký nâng cấp chương trình không đầy đủ.')
    if any(p.name not in backups|{'journal.json'} and
           not re.fullmatch(r'\.golden-[a-zA-Z0-9_]{8}',p.name)
           for p in journal.iterdir()):
        raise Stop('Có tệp không thuộc nhật ký nâng cấp.')
    plan=[]
    for entry in entries:
        rel=entry['path']; dest=_legacy_destination(rel)
        try:
            current,cur_mode=_legacy_read(dest)
            cur_sha=_sha256(current)
            old_sha=expected[rel]; new_sha=entry['new_sha256']
            if cur_sha not in (old_sha,new_sha):
                raise Stop('Chương trình đã thay đổi ngoài nhật ký; không quay lui.')
            if phase=='committed':
                if cur_sha!=new_sha or cur_mode!=entry['mode']:
                    raise Stop('Chương trình mới chưa khớp nhật ký đã cam kết.')
                # In the committed case removal may already have removed a
                # backup. Never change destination files in this case.
                try: data,_=_legacy_read(journal/entry['backup'],private=True)
                except FileNotFoundError: continue
                if _sha256(data)!=old_sha:
                    raise Stop('Bản sao chương trình cũ không khớp fingerprint.')
                continue
            try: data,_=_legacy_read(journal/entry['backup'],private=True)
            except FileNotFoundError:
                # A crash while removing a successfully rolled-back journal
                # can leave records but not backups. Trust only already
                # restored files with matching pinned bytes and mode.
                if cur_sha==old_sha and cur_mode==entry.get('old_mode',entry['mode']):
                    continue
                raise Stop('Thiếu bản sao chương trình cũ để quay lui.') from None
        except OSError:
            raise Stop('Không đọc được tệp của nhật ký nâng cấp.') from None
        if _sha256(data)!=old_sha:
            raise Stop('Bản sao chương trình cũ không khớp fingerprint.')
        mode=entry.get('old_mode',entry['mode'])
        plan.append((dest,data,mode,current,cur_mode))
    return plan

def _remove_journal(journal):
    if _legacy_journal_directory(journal):
        shutil.rmtree(journal)
        _fsync_dir(STATE)

def _restore_journal(journal,meta):
    if not _legacy_journal_directory(journal):
        raise Stop('Thiếu nhật ký nâng cấp chương trình.')
    for dest,data,mode,current,cur_mode in _legacy_plan(journal,meta):
        if current!=data or cur_mode!=mode:
            atomic_bytes(dest,data,mode)
        if _legacy_read(dest)!=(data,mode):
            raise Stop('Quay lui chương trình cũ chưa đạt.')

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
                raise Stop('Có tệp không thuộc nhật ký nâng cấp.')
            try: _legacy_read(p,private=True)
            except OSError: raise Stop('Nhật ký nâng cấp chương trình không an toàn.') from None
        _remove_journal(journal)
        return
    except OSError:
        raise Stop('Nhật ký nâng cấp chương trình không an toàn.') from None
    try: meta=json.loads(raw,object_pairs_hook=_legacy_fields)
    except (UnicodeError,ValueError):
        raise Stop('Nhật ký nâng cấp chương trình không đọc được.') from None
    _restore_journal(journal,meta)
    _remove_journal(journal)

def _run_program_transaction(files,source='R4.1',paths=None):
    paths=tuple(paths or PROGRAM_TRANSACTION)
    journal=_journal_dir()
    if _legacy_journal_directory(journal): raise Stop('Nhật ký nâng cấp chương trình đang chờ xử lý.')
    expected=PROGRAM_TRANSITIONS.get(source)
    if not expected or len(paths)!=len(expected) or set(paths)!=set(expected):
        raise Stop('Danh sách chương trình nâng cấp không đúng nền đã duyệt.')
    old_and_new=[]
    for rel in paths:
        src,dest,mode=files[rel]
        if dest!=_legacy_destination(rel) or mode!=_legacy_entry_mode(rel):
            raise Stop('Đường dẫn chương trình không an toàn.')
        old,old_mode=_legacy_read(dest); new,_=_legacy_read(src)
        if _sha256(old)!=expected[rel] or old_mode not in (0o600,0o644,0o700,0o755):
            raise Stop('Chương trình không đúng fingerprint đã duyệt.')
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
                raise Stop('Nâng cấp chương trình R4.8 chưa khớp kiểm tra cuối.')
        meta['phase']='committed'
        atomic(journal/'journal.json',json.dumps(meta,ensure_ascii=False,indent=2)+'\n',0o600)
    except BaseException:
        # Never roll a malformed or foreign journal back. Validate the
        # metadata on disk before deciding whether work was committed.
        try:
            _recover_program_transaction()
        except BaseException:
            raise Stop('Nâng cấp chương trình bị ngắt; giữ nhật ký để quay lui.') from None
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
    if STATE.is_symlink(): raise Stop('Thư mục checkpoint không an toàn.')
    lock_path=STATE/'run.lock'
    if lock_path.is_symlink(): raise Stop('Tệp khóa bộ cài không an toàn.')
    fd=os.open(lock_path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    lock=os.fdopen(fd,'a+')
    try:
        os.fchmod(lock.fileno(),0o600)
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop('Đang có bộ cài chạy. Quay lại bằng lệnh cài ban đầu.') from None
        APP.mkdir(mode=0o755,exist_ok=True)
        if APP.is_symlink(): raise Stop('Thư mục chương trình không an toàn.')
        APP.chmod(0o755)
        _recover_program_transaction()
        if s.get('status') not in ALLOWED_CHECKPOINT_STATUSES:
            raise Stop('Không ghi đè bộ cài khác. Dùng VPS thử sạch.')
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
                raise Stop('Không ghi đè bộ cài khác. Dùng VPS thử sạch.')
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

def confirm_fresh_install(ask=input):
    host=socket.gethostname()
    print('Chỉ cài trên VPS thử CÀI SẠCH. Máy sẽ được cấu hình VPN, DNS và tường lửa.')
    return ask(f'Nhập INSTALL {host} để cài trên đúng VPS này: ') == 'INSTALL '+host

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
            raise Stop('Cần chạy install.sh --trial bằng sudo trong phiên SSH trực tiếp.')
        s=load()
        if s and (s.get('rehearsal_release')!='1.4' or s.get('distribution')!='golden-max-r4-clean' or s.get('profile')!='1'): raise Stop('Không nâng cấp hoặc ghi đè máy v1.3. Dùng VPS thử sạch.')
        if args.rollback_final and not s:
            raise Stop('Chưa có checkpoint để quay lui.')
        if not s:
            p=menu('Golden VPN — bộ cài sạch (bản review)',{'1':'Cài Golden VPN Max đầy đủ','3':'Chỉ kiểm tra máy, không cài'})
            try: wan=preflight(ssh=args.ssh)
            except Stop as e: print(e); return 1
            print('PASS: điều kiện máy cơ bản, DNS và cổng nội bộ.')
            if p=='3': print('Chưa cài gì. Firewall cloud và iPhone chưa kiểm tra được.'); return 0
            if not confirm_fresh_install():
                print('Đã dừng, chưa cài hoặc đổi cấu hình.'); return 2
            s={'profile':p,'wan':wan,'user':args.user,'done':[],'machine':Path('/etc/machine-id').read_text().strip(),'rehearsal_release':'1.4','distribution':'golden-max-r4-clean'}
            temp=Path(tempfile.mkdtemp(prefix='.golden-clean-',dir=STATE.parent))
            atomic(temp/'state.json',json.dumps(s,ensure_ascii=False)+'\n')
            os.rename(temp,STATE)
            rootfd=os.open(STATE.parent,os.O_DIRECTORY); os.fsync(rootfd); os.close(rootfd)
        if not args.ssh: raise Stop('Hãy đăng nhập SSH trực tiếp.')
        if s['user']!=args.user: raise Stop('Hãy quay lại bằng tài khoản SSH đã bắt đầu cài.')
        if s['machine']!=Path('/etc/machine-id').read_text().strip(): raise Stop('Checkpoint không thuộc máy này.')
        if s.get('status')=='client-confirmed':
            hostname=socket.gethostname()
            if hostname!='golden-vpn-r41-test':
                raise Stop('Chỉ áp dụng chuyển tiếp này trên golden-vpn-r41-test.')
            action='ROLLBACK' if args.rollback_final else 'UPGRADE'
            if input(f'Nhập {action} {hostname}: ')!=f'{action} {hostname}':
                print('Đã dừng, chưa thay đổi chương trình.');return 2
            sys.path.insert(0,str(HERE/'max'))
            from deployed_upgrade import install as upgrade
            try:
                result=upgrade(sys.modules[__name__],s,rollback_only=args.rollback_final)
            except (OSError,ValueError) as err:
                raise Stop('Chuyển tiếp Final: '+str(err)) from None
            if result=='rolled-back':
                print('Đã quay lui chương trình; không đổi VPN, khóa/profile hay checkpoint.')
            else:
                print('Kiểm tra nội bộ đạt. Checkpoint client-confirmed được giữ nguyên; chưa nghiệm thu reboot hoặc iPhone phiên bản này.')
            return 0
        if args.rollback_final: raise Stop('Chỉ quay lui Final khi checkpoint đã client-confirmed.')
        if not shutil.which('tmux',path=SAFE_PATH):
            print('Đang chuẩn bị tmux. Chưa tắt SSH ở bước ngắn này.',flush=True)
            apt('tmux')
        install_programs(s)
        return subprocess.call(tmux_installer_command(),env=utf8_env())
    import fcntl
    lock=open(STATE/'run.lock','a')
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: raise Stop('Đang có bộ cài chạy. Quay lại bằng lệnh cài ban đầu.') from None
    s=load()
    if not s or (s.get('rehearsal_release')!='1.4' or s.get('distribution')!='golden-max-r4-clean') or s['machine']!=Path('/etc/machine-id').read_text().strip(): raise Stop('Checkpoint không thuộc máy này. Dùng VPS sạch.')
    while True:
        try:
            if not setup(s): return 0
            current_wan=json.loads(run(['ip','-j','route','get','1.1.1.1']))[0]['dev']
            if current_wan!=s['wan']: raise Stop('Card mạng đã thay đổi. Giữ nguyên checkpoint để Muse kiểm tra.')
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
                    raise Stop('Dashboard, Agent hoặc Ops chưa qua kiểm tra. Giữ nguyên VPN và checkpoint.') from None
                print('Dashboard/Agent/Ops đã cài từ lần chạy trước; kiểm tra sức khỏe đầy đủ ở bước cuối.')
            try:
                from final_ops import install
                install(s)
            except Exception: raise Stop('Ops chưa qua kiểm tra. Giữ nguyên VPN và checkpoint.') from None
            previous_status=s.get('status')
            observed=finish(s)
            if previous_status!='client-confirmed':
                s['status']=observed; save(s)
            if s['status']=='client-confirmed': print('Cài nội bộ đạt, hai handshake đã ghi nhận, người dùng đã xác nhận thử iPhone. Hãy xóa bản profile trong thư mục tải sau khi nhập vào WireGuard.')
            return 0
        except Stop as e:
            print('\n'+str(e))
            if menu('Xử lý',{'1':'Thử lại bước hiện tại','2':'Dừng và giữ tiến độ'},'2')=='2': return 2

if __name__=='__main__':
    if (HERE/'REVIEW_HOLD').exists(): sys.exit('Bản review chưa cho phép cài.')
    try: sys.exit(main() or 0)
    except Stop as e: print(str(e)); sys.exit(2)
    except (KeyboardInterrupt,EOFError): print('\nĐã ngắt. Chạy lại lệnh cài để tiếp tục checkpoint.'); sys.exit(2)
    except Exception: print('\nBộ cài gặp tình huống chưa được hỗ trợ. Không tự sửa hệ thống. Hãy giữ VPS thử nghiệm để Muse kiểm tra.'); sys.exit(2)
