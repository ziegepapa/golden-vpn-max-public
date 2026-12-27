"""Read-only, bounded sampling and deterministic explanations. No actions, no telemetry."""
import os,sqlite3,stat,subprocess,time,shutil
from pathlib import Path
UNIT_LABELS=('wg-quick@wg0.service','pihole-FTL.service','unbound.service','golden-clean-firewall.service','golden-clean-dashboard.service','golden-max-broker.service','golden-clean-agent.timer','golden-clean-backup.timer')
PROBES=('Unbound','Pi-hole DNS','Chặn quảng cáo','Apple allowlist','WireGuard','Tường lửa')
UNIT_HELP={
    'wg-quick@wg0.service':('Kết nối VPN','Kiểm tra WireGuard và cổng VPN. Giữ nguyên khóa thiết bị.'),
    'pihole-FTL.service':('DNS và chặn quảng cáo','Kiểm tra Pi-hole sau khi xác nhận Unbound; giữ allowlist Apple.'),
    'unbound.service':('DNS upstream','Kiểm tra Unbound ở 127.0.0.1:5335 trước khi thay đổi DNS.'),
    'golden-clean-firewall.service':('Tường lửa VPN','Nhờ Muse kiểm tra rule nội bộ; không xóa hoặc sửa rule tự động.'),
    'golden-clean-dashboard.service':('Trang quản trị','Làm mới Dashboard; nếu vẫn lỗi, nhờ Muse kiểm tra dịch vụ web.'),
    'golden-max-broker.service':('Bộ quản lý VPN','Dừng thao tác quản trị; nhờ Muse kiểm tra broker, không tạo lại profile.'),
    'golden-clean-agent.timer':('Kiểm tra sức khỏe tự động','Nhờ Muse kiểm tra lịch Agent; không dựa vào báo cáo đã cũ.'),
    'golden-clean-backup.timer':('Lịch backup tự động','Mở Recovery kiểm tra bản gần nhất; nhờ Muse kiểm tra lịch backup.')
}

DB=Path('/etc/pihole/pihole-FTL.db')
def output(argv,timeout=3):
    try:
        p=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=timeout,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
        # systemctl is-active returns nonzero for inactive; stdout still valid.
        return p.stdout.strip() if p.returncode==0 or argv[0]=='/usr/bin/systemctl' else None
    except (OSError,subprocess.TimeoutExpired): return None

def dns_aggregate(config,db=DB,active=True,now=time.time):
    """Only documented aggregate counters, no query table, even when present."""
    no={'status':'UNKNOWN','reason':'Không có bộ đếm ẩn danh phù hợp; không bật log DNS.'}
    try:
        if not active or config('misc.privacylevel')!='2' or config('dns.queryLogging')!='false' or config('files.database') not in (str(db),'"'+str(db)+'"'): return no
        days=config('database.maxDBdays')
        if not days or not days.isdecimal() or not 1<=int(days)<=7: return no
        s=db.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1: return no
        with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=0.5) as conn:
            conn.execute('PRAGMA query_only=ON')
            def authorizer(action,arg1,arg2,*_):
                if action==sqlite3.SQLITE_SELECT or (action==sqlite3.SQLITE_READ and arg1=='counters' and arg2 in ('id','value')): return sqlite3.SQLITE_OK
                return sqlite3.SQLITE_DENY
            conn.set_authorizer(authorizer)
            deadline=time.monotonic()+1
            conn.set_progress_handler(lambda:int(time.monotonic()>deadline),1000)
            rows=conn.execute('SELECT id,value FROM counters WHERE id IN (0,1) LIMIT 3').fetchall()
        d=dict(rows)
        if len(rows)!=2 or set(d)!={0,1} or any(type(v)!=int or not 0<=v<=2**53-1 for v in d.values()) or d[1]>d[0]: return no
        return {'status':'PASS','total':d[0],'blocked':d[1],'percent':round(d[1]*100/d[0],1) if d[0] else None,'time':int(now()),'scope':'Tích lũy của database FTL hiện tại (có thể đặt lại; không phải hôm nay).','privacy':'Chỉ bộ đếm, không đọc bảng truy vấn.'}
    except (OSError,ValueError,TypeError,sqlite3.Error): return no

def sample_extra():
    now=int(time.time())
    raw=output(['/usr/bin/systemctl','is-active',*UNIT_LABELS])
    lines=(raw or '').splitlines()
    units={n:(v if v in ('active','inactive','failed','activating','deactivating') else 'UNKNOWN') for n,v in zip(UNIT_LABELS,lines)} if len(lines)==len(UNIT_LABELS) else {}
    try:
        values={x.split(':')[0]:int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith(('MemAvailable:','MemTotal:'))}
        mem=values['MemAvailable']//1024; disk=shutil.disk_usage('/').free//(1024**2)
    except Exception: mem=disk=None
    config=lambda name:output(['/usr/bin/pihole-FTL','--config',name],timeout=2)
    dns=dns_aggregate(config,active=units.get('pihole-FTL.service')=='active')
    try:
        # Only exact configured allow/block entries and their default-group association.
        with sqlite3.connect('file:/etc/pihole/gravity.db?mode=ro',uri=True,timeout=0.5) as db:
            group=db.execute('SELECT enabled FROM "group" WHERE id=0').fetchone()==(1,)
            policy=group and all(db.execute('SELECT 1 FROM domainlist d JOIN domainlist_by_group g ON d.id=g.domainlist_id WHERE d.type=? AND d.domain=? AND d.enabled=1 AND g.group_id=0',(typ,domain)).fetchone() is not None for typ,domain in ((0,'apple-relay.apple.com'),(1,'doubleclick.net')))
    except Exception: policy=None
    return {'version':1,'time':now,'units':units,'mem_available_mib':mem,'disk_free_mib':disk,'dns_policy':policy,'dns_aggregate':dns}

def interpret(health,state,backup,peer,now=None):
    """No client-end-to-end claims; fixed priority/one action, evidence and freshness."""
    now=int(time.time() if now is None else now); extra=health.get('extra') or {}
    fresh=health.get('fresh') is True
    efresh=fresh and extra.get('version')==1 and type(extra.get('time'))==int and 0<=now-extra['time']<180
    checks=health.get('checks') or {}; units=extra.get('units',{}) if efresh else {}
    issues=[]; details=[]
    def add(status,title,evidence,action,priority):
        item={'status':status,'title':title,'evidence':evidence,'action':action,'priority':priority}
        details.append(item)
        if status!='PASS': issues.append(item)
    if not fresh: add('UNKNOWN','Chưa có báo cáo sức khỏe mới','Agent chưa có mẫu hợp lệ trong 3 phút.','Bấm làm mới; nếu vẫn chưa rõ, kiểm tra Agent qua SSH.',0)
    else:
        def probe(k,action,priority):
            v=checks.get(k)
            add('PASS' if v is True else 'FAIL' if v is False else 'UNKNOWN',k,'Kiểm tra nội bộ '+('đạt.' if v is True else 'chưa đạt.' if v is False else 'thiếu dữ liệu.'),action,priority)
        probe('WireGuard','Kiểm tra trạng thái interface và cổng VPN; không tạo lại khóa.',1)
        probe('Tường lửa','Kiểm tra cấu hình firewall chỉ đọc; không xóa hoặc sửa rule.',2)
        probe('Unbound','Kiểm tra DNS upstream Unbound trước, không restart WireGuard.',3)
        probe('Pi-hole DNS','Kiểm tra Pi-hole và đường DNS nội bộ.',4)
        probe('Apple allowlist','Kiểm tra allowlist Apple và liên kết nhóm DNS.',6)
        probe('Chặn quảng cáo','Kiểm tra gravity và tên miền quảng cáo mẫu.',7)
    if efresh:
        for unit in UNIT_LABELS:
            v=units.get(unit,'UNKNOWN')
            # The core probe already reports DNS/WG/firewall; still record distinct unit evidence.
            label,help_text=UNIT_HELP[unit]
            add('PASS' if v=='active' else 'FAIL' if v in ('inactive','failed') else 'UNKNOWN',label,'Trạng thái dịch vụ/lịch '+unit+': '+v,help_text,5)
        for k,title,threshold in (('mem_available_mib','RAM khả dụng',160),('disk_free_mib','Dung lượng đĩa trống',1024)):
            v=extra.get(k); valid=type(v)==int and v>=0
            add('CHECK' if valid and v<threshold else 'PASS' if valid else 'UNKNOWN',title,(str(v)+' MiB' if valid else 'Chưa đo được.'),'Kiểm tra tài nguyên trước khi chạy backup.',8)
        v=extra.get('dns_policy')
        add('PASS' if v is True else 'FAIL' if v is False else 'UNKNOWN','Nhóm DNS mặc định','Liên kết allow/block nhóm mặc định '+('đạt.' if v is True else 'chưa xác nhận.'),'Kiểm tra liên kết nhóm DNS; không xóa allowlist.',6)
    else: add('UNKNOWN','Dịch vụ và tài nguyên','Chưa có mẫu mở rộng mới.','Đợi lần kiểm tra Agent tiếp theo rồi làm mới.',5)
    if state.get('unavailable'): add('UNKNOWN','Cấu hình peer','Không đọc hoặc đối chiếu được file/live WireGuard.','Kiểm tra cấu hình peer chỉ đọc qua SSH; không ghi đè.',1)
    else:
        unregistered=sum(r.get('managed') is False for r in state.get('peers',[]))
        if unregistered: add('CHECK','Peer chưa được quản lý',str(unregistered)+' peer đang có trong WireGuard nhưng chưa có cấu hình client quản lý.','Xem Security Center, đối chiếu thiết bị của bạn; không tự xóa.',8)
    if backup.get('status')!='PASS':
        add(backup.get('status','UNKNOWN'),'Backup nội bộ',backup.get('evidence','Chưa xác thực bản mới nhất.'),'Mở Recovery và kiểm tra bản backup mới nhất.',9)
    else: add('PASS','Backup nội bộ',backup.get('evidence','Bản mới nhất đã verify.'),'Không cần thay đổi.',9)
    # Do not let a low priority unknown hide a confirmed failure; dependency order for failures.
    rank={'FAIL':0,'CHECK':1,'UNKNOWN':2}
    issues.sort(key=lambda i:(rank.get(i['status'],3),i['priority']))
    main=issues[0] if issues else None
    system=('Lỗi cần kiểm tra' if any(i['status']=='FAIL' for i in issues) else 'Cần chú ý' if any(i['status']=='CHECK' for i in issues) else 'Chưa xác minh đầy đủ' if issues else 'Hệ thống nội bộ hoạt động tốt')
    current=next((r for r in state.get('peers',[]) if r.get('ip')==peer),None)
    if current and current.get('mode') in ('split','full'):
        mode=current['mode']; route='HOME+: mạng VPN và DNS; Internet khác đi trực tiếp.' if mode=='split' else 'Full Tunnel: IPv4 dự kiến qua VPN; IPv6 bị chặn theo profile.'
        if current.get('status')=='LIVE': protection=route+' Hoạt động WireGuard gần đây. Chưa xác minh đường Internet/DNS thực tế trên máy khách.'
        else: protection=route+' Chưa có handshake mới; trạng thái bảo vệ thiết bị chưa xác nhận.'
    else: protection='Chưa xác định được profile của thiết bị đang xem; handshake không chứng minh toàn bộ lưu lượng.'
    if main: action=main['action']; reason=main['evidence']; title=main['title']
    elif not current or current.get('status')!='LIVE': action='Bật profile cần thử, mở Dashboard rồi kiểm tra lại.'; reason='Chưa xác nhận hoạt động WireGuard gần đây của thiết bị.'; title='Kiểm tra thiết bị'
    else: action='Không cần làm gì trên máy chủ. Nếu vừa nhập profile mới, thử IP/DNS trên iPhone.'; reason='Các kiểm tra phía máy chủ đã đạt.'; title='Bình thường'
    dns=extra.get('dns_aggregate',{}) if efresh else {}
    if dns.get('status')!='PASS': dns={'status':'UNKNOWN','reason':'Chưa có bộ đếm DNS ẩn danh mới; không bật log hoặc API.'}
    return {'status':main['status'] if main else 'PASS','system':system,'protection':protection,'action':action,'reason':reason,'title':title,'sample_time':health.get('time',0),'details':details,'dns':dns}
