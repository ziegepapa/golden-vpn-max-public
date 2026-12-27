"""Transactional upgrade of the completed R4.7 installation and its real services."""
import contextlib, fcntl, hashlib, json, os, re, shutil, stat
from pathlib import Path
from safeio import directory, get, put, read, remove, write

LIVE=Path('/opt/golden-max-v1.4')
OPS=Path('/opt/golden-ops-v1')
ROOT=Path('/var/lib/golden-max')
UNITS=Path('/etc/systemd/system')
CLI=Path('/usr/local/bin/golden')
DASH='golden-clean-dashboard.service'
BROKER='golden-max-broker.service'
TIMER='golden-clean-backup.timer'
BACK='golden-clean-backup.service'
OPS_TIMER='golden-ops-snapshot.timer'
OPS_SNAP='golden-ops-snapshot.service'
CODE=('installer.py','services.py','firewall.sh','final_ops.py','deployed_upgrade.py','transition_pins.json')
LIMIT=16*1024*1024

def digest(data): return hashlib.sha256(data).hexdigest()

def qualified(p, private=False):
    """Use the ownership of the running installer; production entry requires root."""
    fd=directory(p,private)
    os.close(fd)

def regular(p, private=False):
    raw=read(p,private,limit=LIMIT)
    st=p.lstat()
    if st.st_uid!=os.geteuid() or st.st_mode & 0o7022:
        raise ValueError('Tệp, chủ hoặc quyền phiên bản khác chuẩn.')
    mode=stat.S_IMODE(st.st_mode)
    if mode not in ((0o600,) if private else (0o400,0o440,0o444,0o600,0o640,0o644,0o700,0o750,0o755)):
        raise ValueError('Quyền phiên bản khác chuẩn.')
    return raw,mode

@contextlib.contextmanager
def lock(p, create=False):
    qualified(p.parent,True)
    flags=os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK
    if create: flags|=os.O_CREAT
    with os.fdopen(os.open(p,flags,0o600),'r+b') as handle:
        s=os.fstat(handle.fileno())
        if (not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.geteuid()
            or stat.S_IMODE(s.st_mode)!=0o600):
            raise ValueError('Tệp khóa không an toàn.')
        try: fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise ValueError('Đang có bộ cài hoặc thao tác Ops chạy.') from None
        yield

def contents(root, layouts, extra=(), allow_cache=False):
    """Return exact known payload; never execute or copy unlisted content."""
    qualified(root)
    names=set().union(*(set(x) for x in layouts))
    dirs={parent.as_posix() for name in names for parent in Path(name).parents if parent!=Path('.')}
    result={}
    for p in root.rglob('*'):
        name=p.relative_to(root).as_posix()
        if p.is_symlink(): raise ValueError('Cây tệp chứa liên kết.')
        if p.is_dir():
            if name in dirs or allow_cache and p.name=='__pycache__' and name.rpartition('/')[0] in dirs|{''}:
                qualified(p); continue
            raise ValueError('Thư mục ngoài danh sách cho phép.')
        if name in extra:
            regular(p); continue
        if name in names:
            result[name]=regular(p); continue
        if allow_cache and p.parent.name=='__pycache__' and re.fullmatch(r'[A-Za-z0-9_]+\.cpython-\d{2,3}\.pyc',p.name):
            regular(p); continue
        raise ValueError('Tệp ngoài danh sách cho phép.')
    return result

def expected(actual,*variants):
    return any({k:digest(x[0]) for k,x in actual.items()}==v for v in variants)

def source_tree(root):
    result={p:(root/p).read_bytes() for p in CODE}
    for d in ('max','ops'):
        for p in (root/d).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                result[p.relative_to(root).as_posix()]=p.read_bytes()
    return result

def plan(g, s, pins, source):
    desired_stage={k:(v,0o600 if k.startswith('ops/') else 0o755 if k=='firewall.sh' else 0o644) for k,v in source.items()}
    desired_app={k[4:]:(v,0o644) for k,v in source.items() if k.startswith('max/')}
    prefix='ops/opt/golden-ops-v1/'
    desired_ops={k[len(prefix):]:(v,0o644) for k,v in source.items() if k.startswith(prefix)}
    def hashes(items): return {k:digest(v[0]) for k,v in items.items()}
    out={}
    for role,base,want,prev,extra,cache in [
        ('stage',g.APP,desired_stage,[pins['R4.7 staging'],pins['R4.8 staging']],('wan',),True),
        ('app',LIVE,desired_app,[pins['deployed app R4.6'],pins['deployed app R4.7']],(),False),
        ('ops',OPS,desired_ops,[pins['deployed ops pre-R4.7'],pins['deployed ops R4.7']],(),True)]:
        current=contents(base,[want,*prev],extra,cache)
        if not expected(current,hashes(want),*prev):
            raise ValueError('Fingerprint không đúng trên '+role+'. Không ghi đè.')
        if role=='stage' and regular(base/'wan')[0]!=(s['wan']+'\n').encode():
            raise ValueError('Cấu hình giao diện mạng không khớp checkpoint.')
        for name,(new,mode) in want.items():
            item=current.get(name)
            # Do not rewrite files already identical with safe permission.
            if item is not None and item[0]==new:
                if role=='app' and item[1]!=mode: raise ValueError('Quyền ứng dụng thực khác fingerprint.')
                continue
            old,oldmode=item or (None,None)
            out[role+'/'+name]=(base/name,old,oldmode,new,mode)
    command_bytes=source['ops/usr/local/bin/golden']
    if regular(CLI)[0]!=command_bytes or not regular(CLI)[1]&0o100:
        raise ValueError('Lệnh Golden Ops khác fingerprint.')
    return out

def verify_units(g,pins):
    for name,value in pins['units'].items():
        p=UNITS/name
        if digest(regular(p)[0])!=value:
            raise ValueError('Unit không đúng fingerprint: '+name)
        if (g.svc('show',name,'-p','FragmentPath','--value')!=str(p)
            or g.svc('show',name,'-p','DropInPaths','--value')!=''):
            raise ValueError('Unit có override chưa duyệt: '+name)

def verify_boot_units(g):
    approved={'wg-quick@wg0.service':g.WG_UNIT,
              'wg-quick@wg0.service.d/golden-clean.conf':g.WG_DROPIN,
              'pihole-FTL.service.d/golden-clean.conf':g.PIHOLE_DROPIN}
    for path,text in approved.items():
        if regular(UNITS/path)[0]!=text.encode():
            raise ValueError('Reboot: unit hoặc drop-in khác bản đã duyệt.')
    wg='wg-quick@wg0.service'
    for name in (wg,'pihole-FTL.service'):
        if g.svc('show',name,'-p','DropInPaths','--value').split()!=[str(UNITS/(name+'.d')/'golden-clean.conf')]:
            raise ValueError('Reboot: có drop-in chưa được duyệt.')
    if (g.svc('show',wg,'-p','FragmentPath','--value')!=str(UNITS/wg)
        or 'nss-lookup.target' in g.svc('show',wg,'-p','After','--value').split()
        or wg not in g.svc('show','pihole-FTL.service','-p','After','--value').split()):
        raise ValueError('Reboot: đồ thị đang nạp không đúng cấu hình đã duyệt.')
    for name in (wg,'pihole-FTL.service','unbound.service','golden-clean-firewall.service',BROKER,DASH,
                 'golden-clean-agent.timer',TIMER):
        if g.svc('is-enabled',name)!='enabled':
            raise ValueError('Reboot: unit chưa được bật: '+name)

def check_state(g,s):
    if (get(g.STATE/'state.json')!=s or s.get('status')!='client-confirmed'
        or s.get('machine')!=Path('/etc/machine-id').read_text().strip()
        or s.get('done')!=list(g.STEPS) or s.get('dns_policy_v12') is not True
        or get(ROOT/'migration-done.json').get('version')!='1.4'
        or get(ROOT/'settings.json').get('endpoint')!=s.get('endpoint')):
        raise ValueError('Checkpoint hoàn tất không đúng nguồn.')
    for p in (ROOT/'peer-journal.json',ROOT/'migration-journal.json',
              g.STATE/'program-upgrade-journal',Path('/opt/wg-golden')):
        if p.exists() or p.is_symlink(): raise ValueError('Có bản cũ hoặc giao dịch khác đang chờ.')

def journal_areas(g,source):
    known={}
    for k,data in source.items():
        known['stage/'+k]=(g.APP/k,data)
        if k.startswith('max/'):
            known['app/'+k[4:]]=(LIVE/k[4:],data)
        if k.startswith('ops/opt/golden-ops-v1/'):
            rel=k.removeprefix('ops/opt/golden-ops-v1/')
            known['ops/'+rel]=(OPS/rel,data)
    return known

def old_hashes(pins,key):
    role,rel=key.split('/',1)
    names={'stage':('R4.7 staging','R4.8 staging'),
           'app':('deployed app R4.6','deployed app R4.7'),
           'ops':('deployed ops pre-R4.7','deployed ops R4.7')}[role]
    return {pins[n].get(rel) for n in names}

def load_journal(g,j,source,pins,s):
    qualified(j,True)
    meta=json.loads(regular(j/'journal.json',True)[0])
    if (not isinstance(meta,dict) or meta.get('machine')!=s.get('machine')
        or meta.get('phase') not in ('prepared','committing','committed','rolling-back')
        or type(meta.get('entries')) is not list or not meta['entries']
        or type(meta.get('timers')) is not dict or set(meta['timers'])!={TIMER,OPS_TIMER}
        or not all(type(v) is bool for v in meta['timers'].values())):
        raise ValueError('Nhật ký chuyển tiếp không đúng định dạng.')
    known=journal_areas(g,source)
    prepared=[];seen=set();declared={}
    expected_files={'journal.json'}
    for idx,e in enumerate(meta['entries']):
        if not isinstance(e,dict) or set(e)!={'key','old','new','mode'}:
            raise ValueError('Mục nhật ký không đúng định dạng.')
        key=e['key']
        if key in seen or key not in known or e['old'] not in old_hashes(pins,key) or e['new']!=digest(known[key][1]):
            raise ValueError('Nhật ký không khớp fingerprint.')
        seen.add(key); path,new=known[key]; qualified(path.parent)
        old=None
        if e['old'] is not None:
            filename=f'{idx}.bak'; expected_files.add(filename)
            old=regular(j/filename,True)[0]
            if digest(old)!=e['old'] or e['mode'] not in (0o400,0o440,0o444,0o600,0o640,0o644,0o700,0o750,0o755):
                raise ValueError('Bản quay lui không khớp.')
        elif e['mode'] is not None:
            raise ValueError('Mục mới có quyền cũ không hợp lệ.')
        try: actual=regular(path)[0]
        except FileNotFoundError: actual=None
        if actual not in (old,new):
            raise ValueError('Tệp được quản lý đã thay đổi ngoài giao dịch.')
        prepared.append((path,old,e['mode'],new,actual))
        declared[key]=e['old']
    if {p.name for p in j.iterdir()}!=expected_files:
        raise ValueError('Nhật ký có mục không dự kiến.')
    for role,base,prev,extra,cache in [
        ('stage',g.APP,[pins['R4.7 staging'],pins['R4.8 staging']],('wan',),True),
        ('app',LIVE,[pins['deployed app R4.6'],pins['deployed app R4.7']],(),False),
        ('ops',OPS,[pins['deployed ops pre-R4.7'],pins['deployed ops R4.7']],(),True)]:
        desired={k.split('/',1)[1]:digest(v[1]) for k,v in known.items() if k.startswith(role+'/')}
        actual=contents(base,[desired,*prev],extra,cache)
        before={k:digest(v[0]) for k,v in actual.items()}
        for key,value in declared.items():
            area,rel=key.split('/',1)
            if area==role:
                if value is None: before.pop(rel,None)
                else: before[rel]=value
        if before not in [desired,*prev]:
            raise ValueError('Không khôi phục được đầy đủ fingerprint trước giao dịch.')
        needed={rel for rel in set(before)|set(desired) if before.get(rel)!=desired.get(rel)}
        if {key.split('/',1)[1] for key in declared if key.startswith(role+'/')}!=needed:
            raise ValueError('Nhật ký thiếu hoặc thừa mục trong giao dịch.')
    return meta,prepared

def make_journal(g,j,changes,s,timers):
    import tempfile
    temp=Path(tempfile.mkdtemp(prefix='.final-journal-',dir=g.STATE))
    try:
        entries=[]
        for i,(key,(path,old,oldmode,new,mode)) in enumerate(changes.items()):
            if old is not None: write(temp/f'{i}.bak',old)
            entries.append(dict(key=key,old=digest(old) if old is not None else None,new=digest(new),mode=oldmode))
        meta=dict(machine=s['machine'],phase='prepared',entries=entries,timers=timers)
        put(temp/'journal.json',meta)
        os.rename(temp,j); g._fsync_dir(g.STATE)
        return meta
    finally:
        if temp.exists(): shutil.rmtree(temp)

def gate_start(gate,s):
    raw=('golden-final '+s['machine']+'\n').encode()
    if gate.exists() or gate.is_symlink():
        if regular(gate,True)[0]!=raw: raise ValueError('Cổng giao dịch khác nguồn.')
    else: write(gate,raw)

def pause(g,timers):
    for n,on in timers.items():
        if on: g.svc('stop',n)
    for n in (BACK,OPS_SNAP):
        if g.svc_status(n) not in ('inactive','failed'):
            raise ValueError('Backup hoặc snapshot đang chạy. Giữ nguyên, thử lại sau.')

def web_start(g):
    g.svc('start',BROKER)
    g.svc('start',DASH)

def timer_restore(g,timers):
    for n,on in timers.items():
        if on:
            g.svc('start',n)
            if g.svc_status(n)!='active': raise ValueError('Không phục hồi timer: '+n)

def clear_journal(g,j):
    import tempfile
    # Retire the entire recovery record atomically. An interruption during
    # cleanup must never leave a visible journal with missing backups.
    retired=Path(tempfile.mkdtemp(prefix='.final-retired-',dir=g.STATE))
    os.rename(j,retired/'journal')
    g._fsync_dir(g.STATE)
    shutil.rmtree(retired)
    g._fsync_dir(g.STATE)

def rollback(g,j,gate,s,pins,source):
    meta,files=load_journal(g,j,source,pins,s)
    gate_start(gate,s)
    pause(g,meta['timers'])
    g.svc('stop',DASH);g.svc('stop',BROKER)
    meta['phase']='rolling-back'; put(j/'journal.json',meta)
    for path,old,mode,new,actual in files:
        if old is None:
            if actual is not None: _unlink(g,path)
        elif actual!=old or regular(path)[1]!=mode:
            g.atomic_bytes(path,old,mode)
    for path,old,mode,_,__ in files:
        if old is None:
            if path.exists() or path.is_symlink(): raise ValueError('Tệp mới còn tồn tại sau rollback.')
        elif regular(path)!=(old,mode):
            raise ValueError('Tệp quay lui chưa khớp giá trị cũ.')
    web_start(g)
    timer_restore(g,meta['timers'])
    if any(g.svc_status(n)!='active' for n in (DASH,BROKER)):
        raise ValueError('Dịch vụ cũ chưa hoạt động sau rollback.')
    remove(gate)
    clear_journal(g,j)

def _unlink(g,path):
    regular(path);path.unlink();g._fsync_dir(path.parent)

def protected_snapshot():
    from migration import protected
    protected_hashes=protected()
    for name in ('devices.json','settings.json'):
        protected_hashes[name]=digest(read(ROOT/name))
    return protected_hashes

def verify_owner_policy(s):
    from broker import wireguard_only_mode
    from model import Model, WG, OWNER_PROFILES
    settings=get(ROOT/'settings.json')
    if not wireguard_only_mode(settings):
        raise ValueError('Chế độ mật khẩu dự phòng đang bật; không tự đổi cài đặt.')
    model=Model(ROOT,Path('/etc/wireguard/wg0.conf'),WG(),s['endpoint'])
    owner_ids=[model.dashboard_identity(addr.split('/')[0]) for addr in OWNER_PROFILES.values()]
    if len(owner_ids)!=2 or not all(owner_ids) or len(set(owner_ids))!=2:
        raise ValueError('Không xác minh được chính xác hai profile Admin hiện có; không cấp thêm quyền.')

def verify_ops_runtime(g):
    # Exercise the installed guard itself, not just its JSON copied to staging.
    script=("import sys; sys.path.insert(0,'/opt/golden-ops-v1'); "
            "from guard import guard; print(guard(final_check=(sys.argv[1]=='locked')))")
    stage='locked' if (ROOT/'upgrade-v14-pending').exists() else 'normal'
    observed=g.run(['/usr/bin/python3','-IB','-c',script,stage],timeout=45,ok=True)
    if observed!='golden-max-r4-clean':
        raise ValueError('Ops guard thực tế không chấp nhận fingerprint. Không commit.')

def health_probe(g,s):
    from migration import probe
    result=g.health(s)
    if not probe(): raise ValueError('Dashboard/broker mới không qua kiểm tra tiến trình.')
    bad=[k for k,v in result.items() if v is not True]
    if bad or not result:
        raise ValueError('Chưa qua kiểm tra nội bộ: '+(', '.join(bad) if bad else 'không có mẫu')+'.')
    verify_ops_runtime(g)
    if g.svc_status('golden-clean-agent.timer')!='active':
        raise ValueError('Lịch Agent chưa hoạt động.')

def install(g,s,rollback_only=False):
    j=g.STATE/'final-deployment-journal'
    gate=ROOT/'upgrade-v14-pending'
    source=source_tree(g.HERE)
    pins=json.loads(source['transition_pins.json'])
    with lock(g.STATE/'run.lock',True),lock(ROOT/'migration.lock'):
        check_state(g,s); verify_units(g,pins); verify_boot_units(g)
        if j.exists() or j.is_symlink():
            meta,_=load_journal(g,j,source,pins,s)
            if meta['phase']!='committed' or rollback_only:
                rollback(g,j,gate,s,pins,source)
                if rollback_only:return 'rolled-back'
            elif gate.exists() or gate.is_symlink():
                gate_start(gate,s);remove(gate)
        elif rollback_only:
            raise ValueError('Không có snapshot giao dịch để quay lui.')
        if gate.exists() or gate.is_symlink():
            raise ValueError('Còn cổng giao dịch khác. Không thay chương trình.')
        changes=plan(g,s,pins,source)
        if not changes:
            verify_owner_policy(s)
            health_probe(g,s)
            return 'already'
        if j.exists(): raise ValueError('Tệp thay đổi sau transaction đã commit.')
        states={n:g.svc_status(n) for n in (TIMER,OPS_TIMER)}
        if not all(v in ('active','inactive') for v in states.values()):
            raise ValueError('Không xác minh được trạng thái timer.')
        timers={n:v=='active' for n,v in states.items()}
        if not timers[TIMER] or any(g.svc_status(n)!='active' for n in (BROKER,DASH)):
            raise ValueError('Bộ đang chạy khác trạng thái đã xác nhận. Không đổi.')
        verify_owner_policy(s)
        before=protected_snapshot()
        meta=make_journal(g,j,changes,s,timers)
        try:
            gate_start(gate,s)
            try:
                pause(g,timers)
            except Exception:
                # Pending backup need not be interrupted. No code or services
                # were stopped except timers; release the temporary gate.
                timer_restore(g,timers);remove(gate);clear_journal(g,j)
                raise
            g.svc('stop',DASH);g.svc('stop',BROKER)
            if protected_snapshot()!=before:
                raise ValueError('Dữ liệu thay đổi trước khi bắt đầu; không thay chương trình.')
            meta['phase']='committing';put(j/'journal.json',meta)
            for path,_,__,data,mode in changes.values():
                g.atomic_bytes(path,data,mode)
            if plan(g,s,pins,source):
                raise ValueError('Fingerprint sau triển khai không đầy đủ.')
            verify_units(g,pins)
            web_start(g)
            health_probe(g,s)
            if protected_snapshot()!=before:
                raise ValueError('Dữ liệu được bảo vệ đã thay đổi; không commit.')
            timer_restore(g,timers)
            meta['phase']='committed';put(j/'journal.json',meta)
            remove(gate)
        except BaseException:
            if j.exists():
                try: rollback(g,j,gate,s,pins,source)
                except Exception:
                    raise ValueError('Quay lui chưa xác minh; giữ journal để phục hồi.') from None
            raise
        return 'applied'
