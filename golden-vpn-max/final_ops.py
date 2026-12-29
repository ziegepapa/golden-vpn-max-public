"""Install only the local Ops companion of a completed clean bootstrap."""
import hashlib, os, stat
from pathlib import Path
from installer import Stop, STEPS, svc, L
from safeio import directory, get, mkdir, read, write

BASE=Path('/var/lib/golden-clean')
ROOT=Path('/var/lib/golden-max')
SOURCE=Path(__file__).resolve().parent/'ops'
UNITS=Path('/etc/systemd/system')
AGENT=UNITS/'golden-clean-agent.service'
TIMER='golden-clean-agent.timer'
OPS_HOME=Path('/opt/golden-ops-v1')
OPS_PRIVATE=Path('/var/lib/golden-ops-private')
OPS_PUBLIC=Path('/var/lib/golden-ops-public')
# R4.7 repinned Ops baseline for WireGuard Only app files, but the live
# /opt/golden-ops-v1/baseline.json still held the exact R4.3-R4.6 bytes.
# exact_file() rejected that reviewed predecessor, so Ops could never
# finish. Only this exact hash may transition; foreign content is refused.
PREVIOUS_OPS_BASELINE_SHA256={'853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12'}

def exact_file(path, data, mode, previous=None, previous_sha256=()):
    if path.exists() or path.is_symlink():
        old=read(path,False)
        if old==data:
            if stat.S_IMODE(path.stat().st_mode)==mode: return False
            # Idempotent rerun: identical content, only mode drifted.
            # Root cause: installer umask 077 made first-run files
            # 0600/0700 instead of 0644/0755, so rerun rejected its own
            # Ops files. Repair safe mode drift only.
            if path.stat().st_mode & 0o022:
                raise Stop(L('Tệp cài Ops không khớp; không ghi đè.','Ops installation file differs; refusing to overwrite it.','Ops-Installationsdatei weicht ab; Überschreiben verweigert.'))
            os.chmod(path,mode); return True
        reviewed=(previous is not None and old==previous) or hashlib.sha256(old).hexdigest() in set(previous_sha256)
        if not reviewed or path.stat().st_mode & 0o022:
            raise Stop(L('Tệp cài Ops không khớp; không ghi đè.','Ops installation file differs; refusing to overwrite it.','Ops-Installationsdatei weicht ab; Überschreiben verweigert.'))
    write(path,data,private=False,mode=mode)
    os.chmod(path,mode)  # pin exact mode despite installer umask 077
    if stat.S_IMODE(path.stat().st_mode)!=mode:
        raise Stop(L('Tệp cài Ops không khớp; không ghi đè.','Ops installation file differs; refusing to overwrite it.','Ops-Installationsdatei weicht ab; Überschreiben verweigert.'))
    return True

def ensure_dir(path, mode):
    try:
        path.mkdir(mode=mode)
        path.chmod(mode)  # Apply exact read permission despite umask 077.
    except FileExistsError:
        pass
    fd=directory(path,False)
    try:
        st=os.fstat(fd)
        if st.st_uid!=0 or st.st_mode & 0o022:
            raise Stop(L('Thư mục Ops không an toàn.','Unsafe Ops directory.','Unsicheres Ops-Verzeichnis.'))
        if stat.S_IMODE(st.st_mode)!=mode:
            os.fchmod(fd,mode)
    finally:
        os.close(fd)

def install(state):
    disk=get(BASE/'state.json')
    identity=('profile','distribution','machine','done','endpoint','user',
              'rehearsal_release','wan')
    if (any(disk.get(k)!=state.get(k) for k in identity)
        or disk.get('status') not in (None,'pending-client','pending-client-validation','client-confirmed')
        or state.get('profile')!='1'
        or state.get('distribution')!='golden-max-r4-clean'
        or state.get('machine')!=Path('/etc/machine-id').read_text().strip()
        or state.get('done')!=list(STEPS)
        or get(ROOT/'migration-done.json').get('version')!='1.4'):
        raise Stop(L('Ops chỉ dùng với bộ cài sạch đã xác minh.','Ops requires a verified clean installation.','Ops erfordert eine verifizierte Neuinstallation.'))
    from migration import AGENT_NEW, AGENT_OLD, AGENT_TIMER
    ensure_dir(OPS_HOME,0o755)
    mkdir(OPS_PRIVATE)
    ensure_dir(OPS_PUBLIC,0o755)
    for p in (SOURCE/'opt/golden-ops-v1').iterdir():
        exact_file(OPS_HOME/p.name,read(p,False),0o644,
                   previous_sha256=PREVIOUS_OPS_BASELINE_SHA256 if p.name=='baseline.json' else ())
    for p in (SOURCE/'etc/systemd/system').iterdir():
        exact_file(UNITS/p.name,read(p,False),0o644)
    exact_file(AGENT,AGENT_NEW,0o644,AGENT_OLD)
    exact_file(UNITS/TIMER,AGENT_TIMER,0o644)
    exact_file(Path('/usr/local/bin/golden'),read(SOURCE/'usr/local/bin/golden',False),0o755)
    svc('daemon-reload')
    # Never start Telegram or its collector here.
    svc('enable','--now',TIMER)
    svc('start',AGENT.name)
    svc('is-active',TIMER)
