"""Private iPhone console. No privileged action except the fixed broker protocol."""
import json,re,socket,struct,secrets,time,base64,html
from urllib.parse import quote
from telegram_view import (MENU_ITEMS,STATES,boot_tag,validate,render,profile_label,
                          recent_profiles,age,stamp,ALIAS_PROBES,KEYS)
from telegram_monitor import verdict,open_ids,GROUPS,coherent,recovery_label
from telegram_api import MissingMessage
from telegram_locale import navigation_aliases,localize_text
SOCK='\0golden-max-telegram-devices-v1'
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_+.-]{0,47}\Z')
MAX_AGE=120
FLOW_TTL=300
ACTIONS={'upstream':'doctor','dns':'doctor','firewall':'risk','backup_job':'backup',
         'vpn':'doctor','dashboard':'dashboard','broker':'doctor','ads':'doctor','apple':'doctor','policy':'doctor','monitor':'agent','backup_integrity':'backup','backup_timer':'backup','backup_age':'backup','agent_timer':'agent','disk':'resources','ram':'resources','cpu':'resources','gravity':'doctor'}
# Old-machine UX (STEP6C/6D): persistent compact reply keyboard, short labels,
# no duplicate inline main menu. Inline buttons only for subflows/confirm.
MAIN_ITEMS=(('🏠 Tổng quan','status'),('🩺 Chẩn đoán','doctor'),('📱 Thiết bị','clients'),('🛡️ Bảo mật','risk'),('🤖 Agent','agent'),('📊 Tài nguyên','resources'),('💾 Backup','backup'),('🌐 Dash','dashboard'))
MAIN_KEYBOARD={'keyboard':[[{'text':label} for label,_ in MAIN_ITEMS[i:i+2]] for i in range(0,8,2)],
 'resize_keyboard':True,'is_persistent':True,'input_field_placeholder':'Chạm một nút…'}
NAV_TEXT={**{label.split(' ',1)[1]:mode for label,mode in MAIN_ITEMS},**{label:mode for label,mode in MAIN_ITEMS},**{label:mode for label,mode in MENU_ITEMS},
 '/start':'menu','/menu':'menu','/help':'menu','Menu':'menu','⬅️ Menu':'menu','Back':'menu','⬅️ Main Menu':'menu',
 'Quay lại':'menu','⬅️ Quay lại':'menu','‹ Quay lại':'menu','🏠 Menu':'menu'}
CANCEL_TEXT={'/cancel','Hủy','hủy','Huỷ','huỷ','❌ Hủy','Cancel','cancel'}
NAV_TEXT=navigation_aliases(NAV_TEXT)
CANCEL_TEXT |= {localize_text(k,lang) for k in CANCEL_TEXT for lang in ('en','de')}
def rpc(chat,action,args=None):
    raw=json.dumps({'chat':chat,'action':action,'args':args or {}}).encode()
    if len(raw)>4096:raise ValueError
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(35);s.connect(SOCK)
        _,uid,_=struct.unpack('3i',s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        if uid!=0:raise ValueError
        s.sendall(struct.pack('!I',len(raw))+raw)
        with s.makefile('rb') as f:
            n,=struct.unpack('!I',f.read(4))
            if n>(65536 if action=='profile-status' else 32768):raise ValueError
            res=json.loads(f.read(n))
    if type(res)!=dict or res.get('ok') is not True:raise ValueError
    return res

def inline(*rows):
    def item(label,cmd):
        row={'text':label,'url':cmd} if cmd.startswith('http://') else {'text':label,'callback_data':cmd}
        if label.startswith('Thu hồi '):row['style']='danger'
        elif label=='Xác nhận tạo':row['style']='primary'
        return row
    return {'inline_keyboard':[[item(label,cmd) for label,cmd in row] for row in rows]}


def public_block(v,pub=None):
    # A config-shaped public reference, not an importable .conf. Never serialize
    # whole broker replies or arbitrary keys, even when supplied by a fixture.
    fields=('address','dns','server','endpoint','routes','keepalive')
    if any(not isinstance(v[k],(str,int)) or not 1<=len(str(v[k]))<=256 or any(ord(c)<32 for c in str(v[k])) for k in fields):
        raise ValueError('invalid public parameters')
    lines=['[Interface]','Address = '+str(v['address']),'DNS = '+str(v['dns'])]
    if pub is not None:
        if not public_key(pub):raise ValueError('invalid device public key')
        lines.append('# DevicePublicKey = '+pub)
    return '\n'.join(lines+['','[Peer]','PublicKey = '+str(v['server']),'Endpoint = '+str(v['endpoint']),
                             'AllowedIPs = '+str(v['routes']),'PersistentKeepalive = '+str(v['keepalive'])])

def public_buttons(block):
    # Telegram CopyTextButton has a 256-character limit. Longer blocks use
    # the native copy action on one preformatted message, never split fields.
    return [[{'text':'Sao chép thông số','copy_text':{'text':block}}]] if 1<=len(block)<=256 else []

def export_links(n,ident):
    if not NAME.fullmatch(n) or '..' in n or not re.fullmatch(r'[0-9a-f]{64}',ident):raise ValueError('profile identity')
    prefix='http://golden-vpn.home.arpa:8888/#vpn/devices/export/'+quote(n,safe='')+'/'+ident+'/'
    return [[{'text':'Mở cấu hình đầy đủ','url':prefix+'text'}]]

def activity_valid(a,now):
    """Only the broker's exact small read-only contract; no stale fallback."""
    if type(a)!=dict or set(a)!={'sample_time','window','configured','recent','unknown','unmanaged','profiles'}:return False
    if type(a['sample_time'])!=int or not 0<=now-a['sample_time']<15 or a['window']!=60:return False
    if any(type(a[k])!=int or not 0<=a[k]<=10000 for k in ('configured','recent','unknown','unmanaged')):return False
    rows=a['profiles'];sample=a['sample_time']
    if type(rows)!=list or len(rows)!=a['configured'] or len(rows)>228:return False
    ids=set()
    for r in rows:
        if type(r)!=dict or set(r)!={'id','label','mode','state','at'} or type(r['id'])!=str or not re.fullmatch('[a-f0-9]{64}',r['id']) or r['id'] in ids:return False
        ids.add(r['id'])
        if type(r['label'])!=str or profile_label(r['label'])!=r['label'] or r['mode'] not in ('split','full'):return False
        if r['state'] not in ('ACTIVE','IDLE','NEVER','UNKNOWN','DISABLED','EXPOSED','EXPIRED'):return False
        at=r['at']
        if r['state'] in ('ACTIVE','IDLE'):
            if type(at)!=int or not 0<at<=sample or (sample-at<=60)!=(r['state']=='ACTIVE'):return False
        elif at is not None:return False
    return (a['recent']==sum(r['state']=='ACTIVE' for r in rows) and
            a['unknown']==sum(r['state']=='UNKNOWN' for r in rows))

def profile_report(a,mode,now,detail=False):
    if not activity_valid(a,now):
        return '📱 Thiết bị\nChưa xác minh danh sách. Mất tín hiệu dữ liệu không đồng nghĩa VPN hỏng.',1
    rows=sorted(a['profiles'],key=lambda x:(x['state']!='ACTIVE',-(x['at'] or 0),x['id']))
    pages=max(1,(len(rows)+1)//2)
    page=int(mode.split('_')[1]) if '_' in mode else 1
    page=max(1,min(page,pages))
    out=[f"📱 {a['recent']}/{a['configured']} profile hoạt động gần đây (60 giây)"]
    for x in rows[(page-1)*2:page*2]:
        label=x['label'];kind='HOME+' if x['mode']=='split' else 'Full Tunnel'
        if re.sub(r'[^a-z0-9]','',label.lower())!=re.sub(r'[^a-z0-9]','',kind.lower()):label+=' · '+kind
        state=x['state'];t=x['at']
        if state in ('ACTIVE','IDLE'):
            sec=a['sample_time']-t
            elapsed='vừa xong' if sec<5 else age(t,a['sample_time'])+' trước'
            status=elapsed if state=='ACTIVE' else 'Đang nghỉ · '+elapsed
        else:status={'NEVER':'chưa ghi nhận hoạt động','UNKNOWN':'Chưa xác minh','DISABLED':'đã tắt','EXPOSED':'đánh dấu lộ khóa','EXPIRED':'hết hạn'}[state]
        out.append(('🟢' if state=='ACTIVE' else '⚪')+' '+label+' · '+status)
    if a['unmanaged']:out.append(f"Peer chưa quản lý: {a['unmanaged']} (không tính vào profile).")
    if a['unknown']:out.append(f"Chưa xác minh: {a['unknown']} profile.")
    if detail:out+=['Đo hoạt động máy chủ trong 60 giây; không xác nhận Internet/DNS.', 'Profile nghỉ không phải lỗi. Lịch sử thu hồi: Dashboard.', '/reconnect · báo kết nối lại.']
    return '\n'.join(out),pages

def compact(d,mode,now,boot,mon,activity=None):
    d=coherent(validate(d,now,boot),mon,boot);c=d['checks'];r=d['resources'];b=d['backup'];cl=d['clients']
    reds=open_ids(mon);pending=[k for k in GROUPS if k not in reds and verdict(d,k)=='FAIL']
    if mode=='menu':mode='status'
    if mode.startswith('clients'):
        return profile_report(activity,mode,now)
    if mode=='status':
        raw=render(d,mode,now,boot,mon).splitlines()
        if raw[0]=='🟢 Không cần làm gì':return raw[0]+'\nVPN, DNS và backup nội bộ đạt.',1
        if reds:
            k=reds[0];phase=recovery_label(d,mon,k)
            extra=next((x for x in raw if x.startswith('Còn ')),None)
            rest=(' · '+extra.split(':',1)[0]) if extra else ''
            if extra and ':' in extra:rest+=': '+extra.split(':',1)[1].split(' — ',1)[0].strip()+('…' if ';' in extra else '.')
            step=GROUPS[k][2] if phase=='Chưa đạt' else 'Chờ mẫu mới; chưa đóng sự cố.'
            if verdict(d,'dashboard')!='PASS' or verdict(d,'vpn')!='PASS':step='Mở Termius. '+step
            return raw[0]+'\n'+phase+rest+'\n'+step,1
        return '\n'.join(raw[:3] if len(raw)>2 and raw[2].startswith(('Chưa đủ','Việc cần','Còn cần')) else raw[:2]),1
    if mode=='doctor':
        if reds or pending:
            k=(reds or pending)[0];phase=recovery_label(d,mon,k) or '1 mẫu chưa đạt, chờ xác nhận'
            if phase=='Chưa đạt':phase+=' (đã xác nhận qua 2 mẫu)'
            step=GROUPS[k][2]
            if verdict(d,'dashboard')!='PASS' or verdict(d,'vpn')!='PASS':step='Mở Termius. '+step
            evidence=('WireGuard vẫn chạy theo mẫu. ' if k in ('upstream','dns') and c['wg_unit']=='PASS' else 'Mẫu đã thu; ')+'nguyên nhân gốc chưa xác minh.'
            return '🩺 '+GROUPS[k][0]+': '+phase+'.\n'+evidence+'\n'+step,1
        keys=('vpn','upstream','dns','firewall','dashboard','agent_timer','ads','apple','policy','broker','gravity')
        if all(verdict(d,k)=='PASS' for k in keys) and d['agent_sample']:
            return '🩺 Kiểm tra lõi đạt theo mẫu đã thu.\nWireGuard, DNS, tường lửa, Dashboard và lịch Agent đạt.\nKhông chạy phép thử trực tiếp từ Telegram.',1
        return '🩺 Chưa xác minh đủ kiểm tra.\nChờ mẫu Agent mới hoặc mở Termius.\nĐây là báo cáo mẫu đã thu.',1
    if mode=='risk':
        boundary={'WG_ONLY':'WireGuard Only theo cấu hình','PASSWORD_FALLBACK':'Có fallback mật khẩu','UNKNOWN':'Chưa xác minh quyền Dashboard'}[d['dashboard_mode']]
        if cl is None:peers='Chưa xác minh peer.'
        elif cl['unmanaged'] or cl['exposed'] or cl['expired']:peers=f"Đối chiếu: {cl['unmanaged']} peer chưa quản lý · {cl['exposed']} lộ khóa (đánh dấu) · {cl['expired']} hết hạn."
        else:peers='Không có peer chưa quản lý hoặc profile bị đánh dấu.'
        return f"🛡️ Tường lửa: {STATES[verdict(d,'firewall')]}\n{boundary}.\n{peers}",1
    if mode=='agent':
        if not d['agent_sample']:head='🤖 Chưa có mẫu Agent đáng tin cậy.'
        else:
            passed=sum(c[k]=='PASS' for k in ALIAS_PROBES)
            head=f"🤖 {passed}/6 kiểm tra lõi đạt theo mẫu"
        return head+'\n'+('Mẫu mới nhất: '+age(d['agent_sample'],now)+' trước.' if d['agent_sample'] else 'Mất mẫu không đồng nghĩa VPN hỏng.')+'\nLịch kiểm tra: '+STATES[c['agent_timer']]+'.',1
    if mode=='resources':
        if r is None:return '📊 Tài nguyên chưa xác minh.\nChờ mẫu CPU, RAM, swap và đĩa mới.',1
        low=[label for k,label in [('ram','RAM'),('disk','đĩa'),('cpu','CPU')] if c[k] in ('CHECK','FAIL') or k in reds]
        heading='Cần theo dõi '+', '.join(low) if low else 'Chưa xác minh CPU' if c['cpu']=='UNKNOWN' else 'RAM và đĩa đủ theo ngưỡng'
        cpu='chưa xác minh' if r['cpu_pct'] is None else f"{r['cpu_pct']:.1f}%"
        return f"📊 {heading}\nCPU {cpu} · RAM còn {r['ram_available']} MiB\nSwap {r['swap_used']} MiB · Đĩa còn {r['disk_free']/1024:.1f} GiB",1
    if mode=='backup':
        opens=[k for k in reds if k.startswith('backup')]
        if opens:title='💾 '+GROUPS[opens[0]][0]+': '+recovery_label(d,mon,opens[0])
        else:title='💾 Backup nội bộ đạt' if b and b['job']=='PASS' and b['integrity']=='PASS' and c['backup_timer']==c['backup_age']=='PASS' else '💾 Backup cần xem' if b else '💾 Backup chưa xác minh'
        proof=f"Lần chạy: {STATES[b['job']]} · Toàn vẹn: {STATES[b['integrity']]}" if b else 'Chưa xác minh lần chạy và toàn vẹn.'
        return '\n'.join((title,proof,'Ngoài VPS: chưa xác minh · Phục hồi: chưa xác minh.')),1
    if mode=='dashboard':
        ok=verdict(d,'dashboard')=='PASS' and verdict(d,'vpn')=='PASS' and d['dashboard_mode']=='WG_ONLY'
        return ('🌐 Dashboard nội bộ\nBật WireGuard bằng profile quản trị rồi mở Dashboard.' if ok else
                '🌐 Chưa xác minh đường quản trị WireGuard Only.\nMở Termius để kiểm tra; không mở cổng công cộng.'),1
    return 'Chưa hỗ trợ mục này.',1

DOCTOR_KEYS=('vpn','upstream','dns','firewall','ads','apple','policy','dashboard','broker','agent_timer','gravity')
def doctor_detail(d,now,boot,mon):
    # Detail is separate from the 2-3 line Diagnosis screen: one sample time,
    # passing groups summarised as a count, only non-passing groups named.
    d=coherent(validate(d,now,boot),mon,boot)
    reds=open_ids(mon);pending=[k for k in DOCTOR_KEYS if k not in reds and verdict(d,k)=='FAIL']
    passed=[k for k in DOCTOR_KEYS if verdict(d,k)=='PASS']
    issues=[]
    for k in DOCTOR_KEYS:
        v=verdict(d,k)
        if v=='PASS' and k not in reds:continue
        tag=recovery_label(d,mon,k) or (STATES[v]+(' (chờ mẫu xác nhận)' if v=='FAIL' else ''))
        issues.append(GROUPS[k][0]+': '+tag)
    if reds or pending:
        head='🩺 Chi tiết chẩn đoán — '+GROUPS[(reds or pending)[0]][0]+': '+(recovery_label(d,mon,(reds or pending)[0]) or 'chờ mẫu xác nhận')
    elif issues:head='🩺 Chi tiết chẩn đoán — chưa xác minh đầy đủ'
    else:head='🩺 Chi tiết chẩn đoán — không có lỗi đã xác nhận'
    lines=[head,f"{len(passed)}/{len(DOCTOR_KEYS)} nhóm kiểm tra lõi đạt theo mẫu đã thu; không chạy kiểm tra trực tiếp từ Telegram."]
    lines.append('Cần xem: '+'; '.join(issues)+'.' if issues else 'Không có nhóm nào chưa đạt hoặc chưa xác minh trong mẫu này.')
    if reds or pending:
        step=GROUPS[(reds or pending)[0]][2]
        if verdict(d,'dashboard')!='PASS' or verdict(d,'vpn')!='PASS':step='Mở Termius. '+step
        lines.append('Nguyên nhân gốc chưa xác minh. '+step)
    lines.append('Mẫu Agent: '+(stamp(d['agent_sample'])+' · giờ Đức' if d['agent_sample'] else 'chưa xác minh'))
    return '\n'.join(lines)

def public_key(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9+/]{43}=',value):return False
    try:
        raw=base64.b64decode(value,validate=True)
        return len(raw)==32 and any(raw) and base64.b64encode(raw).decode()==value
    except ValueError:return False

def principal(m,chat,now,check_date=True):
    if type(m)!=dict or any(k in m for k in ('forward_origin','forward_date','sender_chat','via_bot','is_automatic_forward')):return False
    a=m.get('from',{});b=m.get('chat',{});t=m.get('date')
    return (type(a)==dict and type(b)==dict and type(a.get('id'))==int and a['id']==chat and a.get('is_bot') is False
            and b.get('type')=='private' and type(b.get('id'))==int and b['id']==chat
            and (not check_date or type(t)==int and 0<=now-t<=MAX_AGE))

class UI:
    def __init__(self,chat,backend=rpc,reports=None,session_started=True):
        self.chat=chat;self.backend=backend;self.message=None;self.flow={};self.now=0;self.last=None;self.editable=False;self.reports=reports;self.settings_token=None
        # After an upgrade/restart the bot passes session_started=False: queued
        # inline buttons from the previous process must not resurrect an
        # add/revoke/report flow. Read-only navigation still works; action
        # buttons unlock after the owner sends a fresh message (e.g. /menu).
        self.session_started=session_started
    def reset_flow(self,keep_settings=False):
        ticket=self.flow.pop('ticket',None);self.flow={}
        if not keep_settings:self.settings_token=None
        if ticket:
            try:self.backend(self.chat,'cancel',{'ticket':ticket})
            except Exception:pass
    def prepare(self,api,c,action,args):
        try:return self.backend(self.chat,'prepare-'+action,args)['ticket']
        except Exception:
            self.reset_flow()
            self.push(api,c,'⚪ Không xác minh được thiết bị hoặc quyền đã đổi. Chọn lại thiết bị.',inline([('‹ Thiết bị','v:clients')]))
            return None
    def push(self,api,c,text,keys,replace=True,parse_mode=None):
        body={'chat_id':self.chat,'text':text,'reply_markup':keys,'disable_web_page_preview':True}
        if parse_mode=='HTML':body['parse_mode']='HTML'
        if 'keyboard' in keys or not self.editable:replace=False
        if self.message is not None and replace:
            if body==self.last:return
            try:api(c,'editMessageText',dict(body,message_id=self.message))
            except MissingMessage:self.message=None
        if self.message is None or not replace:
            result=api(c,'sendMessage',dict(body,protect_content=True))
            self.message=result['message_id'] if type(result)==dict and type(result.get('message_id'))==int else None
        self.editable=self.message is not None and 'inline_keyboard' in keys
        self.last=body
    def screens(self,api,c,d,mon,now,boot,mode='menu'):
        self.reset_flow()
        detail=mode.startswith('detail:')
        if detail:mode=mode[7:]
        activity=None
        if mode.startswith('clients'):
            try:
                activity=self.backend(self.chat,'profile-status',{})['activity']
                if self.backend is rpc:now=int(time.time())
            except Exception:pass
        if detail:
            txt=profile_report(activity,mode,now,True)[0] if mode.startswith('clients') else doctor_detail(d,now,boot,mon) if mode=='doctor' else render(d,mode,now,boot,mon)
            if mode=='status':txt='\n'.join(line for line in txt.splitlines() if not line.startswith('Kết nối gần đây:'))
            if mode=='agent':txt+='\nNếu cả VPS mất mạng hoặc tắt, bot cùng VPS không thể gửi cảnh báo. Kiểm tra qua OCI/Termius.'
            self.push(api,c,txt,inline([('‹ Quay lại','v:'+mode)]));return
        txt,pages=compact(d,mode,now,boot,mon,activity)
        if mode=='menu':
            self.push(api,c,txt,MAIN_KEYBOARD);return
        if mode.startswith('clients'):
            rows=[[('＋ Thêm thiết bị','start:add'),('Quản lý','start:manage')]]
            page=int(mode.split('_')[1]) if '_' in mode else 1;nav=[]
            if page>1:nav.append(('‹ Trang trước','v:clients'+('_'+str(page-1) if page>2 else '')))
            if page<pages:nav.append(('Trang sau ›','v:clients_'+str(page+1)))
            nav.append(('Chi tiết','d:'+mode))
            rows.append(nav);self.push(api,c,txt,inline(*rows),replace=False);return
        if mode=='dashboard' and verdict(d,'dashboard')=='PASS' and verdict(d,'vpn')=='PASS' and d['dashboard_mode']=='WG_ONLY':
            self.push(api,c,txt,inline([('Mở Dashboard','http://golden-vpn.home.arpa:8888/'),('Chi tiết','d:dashboard')]));return
        # The persistent reply keyboard is installed by /menu. Only contextual
        # details/actions are inline; no duplicate main navigation.
        rows=[]
        if mode=='agent':rows.append([('Cài đặt báo cáo','start:reports')])
        if mode=='status' and open_ids(mon):
            focus=ACTIONS.get(open_ids(mon)[0],'doctor')
            rows.append([('Xem '+{'doctor':'chẩn đoán','risk':'bảo mật','agent':'Agent','backup':'Backup','dashboard':'Dash','resources':'tài nguyên'}[focus],'a:'+focus)])
        rows.append([('Chi tiết','d:'+mode)])
        self.push(api,c,txt,inline(*rows),replace=False)
    def report_settings(self,api,c,now):
        self.reset_flow()
        try:
            flags=self.reports.settings()
        except Exception:
            self.push(api,c,'⚪ Chưa xác minh cài đặt báo cáo. Không tự bật lại.',inline([('‹ Agent','v:agent')]));return
        token=secrets.token_urlsafe(12);self.settings_token=(token,now+120)
        rows=[]
        for kind,name in (('daily','Báo sáng'),('monthly','Tổng kết tháng')):
            rows.append([(('Tắt ' if flags[kind] else 'Bật ')+name,'r:'+token+':'+kind+':'+('off' if flags[kind] else 'on'))])
        rows.append([('‹ Agent','v:agent')])
        self.push(api,c,'🤖 Báo cáo tự chọn\nBáo sáng: '+('Bật' if flags['daily'] else 'Tắt')+' · Tổng kết tháng: '+('Bật' if flags['monthly'] else 'Tắt')+'\n08:00 giờ Đức; tổng kết vào ngày 1. Không gửi bù ngoài 08–10h.',inline(*rows))
    def step(self,api,c,phase,title,*rows,**kwargs):
        ident=secrets.token_urlsafe(12)
        previous=self.flow.get('until',self.now+FLOW_TTL)
        self.flow={'phase':phase,'until':previous,'id':ident,**kwargs}
        rows=tuple([(label,'f:'+ident+':'+act) for label,act in row] for row in rows)
        cancel=('Hủy','f:'+ident+':cancel')
        if phase=='revoke' and len(rows)==1 and len(rows[0][0][0])<=24:
            self.push(api,c,title,inline([cancel,*rows[0]]))
        else:self.push(api,c,title,inline(*rows,[cancel]))
    def begin(self,api,c,action):
        self.reset_flow()
        try:self.backend(self.chat,'access',{})
        except Exception:
            self.push(api,c,'🔒 Quản lý qua Telegram chưa được cấp quyền hoặc chưa xác minh được máy chủ. Không có thay đổi.',inline([('Chi tiết','d:clients'),('‹ Thiết bị','v:clients')]))
            return
        if action=='add':
            self.step(api,c,'name','➕ Thiết bị mới\nMuốn tải file .conf hoặc sao chép cấu hình đầy đủ? Chọn Tạo file cấu hình.\nHoặc nhập tên để dùng khóa tạo trên iPhone.',[('Tạo file cấu hình','managed')])
        else:self.manage(api,c,0)
    def manage(self,api,c,page):
        try:rows=self.backend(self.chat,'list',{})['devices']
        except Exception:
            self.reset_flow();self.push(api,c,'Chưa xác minh quản lý thiết bị. Không có thay đổi.',inline([('‹ Thiết bị','v:clients')]));return
        if not rows:
            self.push(api,c,'Không có profile thường có thể thu hồi. Profile quản trị được bảo vệ.',inline([('Chi tiết','d:clients'),('‹ Thiết bị','v:clients')]))
            return
        start=page*6;shown=rows[start:start+6]
        buttons=[[(profile_label(x.get('label',x['name'])) if profile_label(x.get('label',x['name']))!='Profile ẩn' else 'Profile '+str(start+i+1),'item'+str(i))] for i,x in enumerate(shown)]
        if page:buttons.append([('‹ Trang trước','prev')])
        if start+6<len(rows):buttons.append([('Trang sau ›','next')])
        buttons.append([('Chi tiết','detail')])
        self.step(api,c,'select','Quản lý thiết bị\nChọn profile thường muốn thu hồi.',*buttons,items=shown,page=page)
    def typed(self,api,c,text):
        f=self.flow
        if f['phase']=='name':
            if not NAME.fullmatch(text) or '..' in text or profile_label(text)=='Profile ẩn':
                self.step(api,c,'name','Tên chưa hợp lệ. Dùng chữ, số hoặc dấu gạch; ví dụ iPhone-1.',managed=f.get('managed',False));return
            self.step(api,c,'mode','➕ '+text+' · '+('2/3' if f.get('managed') else '2/4')+'\nChọn chế độ VPN.',
                      [('HOME+','split'),('Full Tunnel','full')],name=text,managed=f.get('managed',False))
        elif f['phase']=='key':
            if not public_key(text):
                self.step(api,c,'key','Chưa đúng Interface Public Key. Dán đúng dòng Public Key trong mục Interface trên iPhone. Không gửi Private Key, PresharedKey/PSK hoặc file.',name=f['name'],mode=f['mode']);return
            mode='HOME+' if f['mode']=='split' else 'Full Tunnel'
            ticket=self.prepare(api,c,'create',{'name':f['name'],'mode':f['mode'],'public_key':text})
            if not ticket:return
            self.step(api,c,'create','Xác nhận tạo · 4/4\n'+f['name']+' · '+mode+'\nInterface Public Key (iPhone): đã nhận, không hiện lại.\nProfile thường, không cấp quyền Dashboard. Xác nhận để nhận Peer Public Key (máy chủ) và thông số nhập tay.',[('Xác nhận tạo','yes')],name=f['name'],mode=f['mode'],ticket=ticket)
    def transition(self,api,c,cmd):
        f=self.flow
        if not f or self.now>f['until']:return False
        head,_,action=cmd[2:].partition(':')
        if not secrets.compare_digest(head,f['id']):return False
        phase=f['phase']
        if action=='cancel':
            self.reset_flow();self.push(api,c,'Đã hủy. VPN không thay đổi.',inline([('‹ Thiết bị','v:clients')]));return True
        if phase=='name' and action=='managed' and not f.get('managed'):
            self.step(api,c,'name','➕ Tạo file cấu hình · 1/3\nNhập tên thiết bị. Khóa riêng và PSK chỉ lưu trên VPS; tải qua Dashboard admin.',managed=True)
            return True
        if phase=='mode' and action in ('split','full'):
            if f.get('managed'):
                ticket=self.prepare(api,c,'export-create',{'name':f['name'],'mode':action})
                if not ticket:return True
                self.step(api,c,'create','Xác nhận tạo · 3/3\n'+f['name']+' · '+('HOME+' if action=='split' else 'Full Tunnel')+'\nProfile thường, không quyền Dashboard. Tải file hoặc sao chép cấu hình qua Dashboard.',[('Xác nhận tạo','yes')],name=f['name'],mode=action,ticket=ticket,managed=True)
                return True
            self.step(api,c,'key','🔑 Interface Public Key · 3/4\nTrên iPhone: WireGuard → + → Tạo từ đầu.\nSao chép đúng dòng Public Key trong mục Interface (khóa của iPhone) và dán vào đây.\nKhông gửi Private Key, PresharedKey/PSK hoặc file. Peer Public Key là khóa máy chủ, bot trả sau khi xác nhận — không dán khóa đó ở bước này.',
                      name=f['name'],mode=action)
        elif phase=='select' and action in ('prev','next'):
            self.manage(api,c,max(0,f['page']+(1 if action=='next' else -1)))
        elif phase=='select' and re.fullmatch(r'item[0-5]',action):
            i=int(action[-1])
            if i>=len(f['items']):return False
            x=f['items'][i];label=profile_label(x.get('label',x['name']))
            if label=='Profile ẩn':
                self.flow={};self.push(api,c,'Tên profile không thể hiện an toàn trong chat. Không thu hồi.',inline([('‹ Thiết bị','v:clients')]));return True
            ticket=self.prepare(api,c,'revoke',{'name':x['name'],'id':x['id']})
            if not ticket:return True
            self.step(api,c,'revoke','Thu hồi '+label+'?\nThiết bị này sẽ mất quyền VPN. Các thiết bị khác giữ nguyên.',[(('Thu hồi '+label)[:60],'yes')],target=x,ticket=ticket)
        elif phase in ('create','revoke') and action=='yes':
            self.flow={} # Confirmation consumed before any RPC or Telegram retry.
            try:result=self.backend(self.chat,'commit',{'ticket':f['ticket']})
            except Exception:
                self.push(api,c,'⚪ Thiết bị có thể đã thay đổi hoặc chưa xác minh. Làm mới rồi xác nhận lại; không bấm lại nút cũ.' if phase=='revoke' else '⚪ Máy chủ chưa xác nhận thao tác. Không bấm lại; mở Thiết bị để đối chiếu.',inline([('Xem thiết bị','v:clients')]))
                return True
            if phase=='create':
                v=result['parameters']
                managed=f.get('managed',False)
                block=public_block(v,result['device_public_key'] if managed else None)
                label=html.escape(profile_label(result['name']))
                mode='HOME+' if f['mode']=='split' else 'Full Tunnel'
                txt=f"✅ Đã tạo {label} · {mode}\nThông số công khai · sao chép cả khối.\n<pre>{html.escape(block)}</pre>\n"
                if managed:
                    txt+="Không phải file .conf. Khóa riêng và PSK chỉ qua Dashboard admin."
                else:
                    txt+="Giữ khóa Interface trên iPhone. PSK để trống cho profile khóa cục bộ này."
                keys=public_buttons(block)+(export_links(result['name'],result['export_id']) if managed else [])+[[{'text':'‹ Thiết bị','callback_data':'v:clients'}]]
                self.push(api,c,txt,{'inline_keyboard':keys},parse_mode='HTML');return True
            else:txt='✅ Đã thu hồi '+profile_label(f.get('target',{}).get('label',result['name']))+'. Các profile khác không bị đổi.'
            self.push(api,c,txt,inline([('‹ Thiết bị','v:clients')]))
        else:return False
        return True
    def handle(self,u,c,api,now,boot,d,mon,mode=None):
        self.now=now
        if self.flow and now>self.flow['until']:self.reset_flow()
        if 'message' in u:
            m=u['message']
            if not principal(m,self.chat,now):return
            txt=m.get('text','')
            if type(txt)!=str:return
            txt=txt.strip()
            self.session_started=True
            # Navigation/cancel always wins over a waiting flow; never swallow it.
            if txt in CANCEL_TEXT or mode=='cancel':
                self.reset_flow();self.push(api,c,'Đã hủy. VPN không thay đổi.',MAIN_KEYBOARD)
            elif mode:
                self.reset_flow();self.screens(api,c,d,mon,now,boot,mode)
            elif txt in KEYS and KEYS[txt] in {x[1] for x in MAIN_ITEMS}:
                self.reset_flow();self.screens(api,c,d,mon,now,boot,KEYS[txt])
            elif txt in NAV_TEXT:
                self.reset_flow();self.screens(api,c,d,mon,now,boot,NAV_TEXT[txt])
            elif self.flow and txt and len(txt)<=128 and not txt.startswith('/'):
                self.typed(api,c,txt)
            elif txt:
                # Any other command (including menu-button variants) or stray
                # text clears a waiting flow instead of being swallowed by it.
                had=bool(self.flow);self.reset_flow();self.push(api,c,'Chạm một nút bên dưới.'+(' Luồng đang chờ đã hủy.' if had else ''),MAIN_KEYBOARD)
            return
        q=u.get('callback_query',{})
        if type(q)!=dict:return
        m=q.get('message',{})
        if type(m)!=dict:return
        shape={'from':q.get('from'),'chat':m.get('chat')}
        cmd=q.get('data');qid=q.get('id');mid=m.get('message_id');sender=m.get('from',{})
        if not principal(shape,self.chat,now,False) or type(cmd)!=str or len(cmd.encode())>64 or type(qid)!=str or type(mid)!=int:
            return
        if type(sender)!=dict or sender.get('is_bot') is not True or any(k in m for k in ('forward_origin','forward_date','sender_chat','via_bot','is_automatic_forward')):return
        if not self.session_started and cmd.startswith(('start:','f:','r:')):
            self.reset_flow(keep_settings=True)
            api(c,'answerCallbackQuery',{'callback_query_id':qid,'text':'Nút cũ đã hết hạn sau khi khởi động lại. Gõ /menu rồi chọn lại.'});return
        if cmd.startswith('a:') and cmd[2:] in set(ACTIONS.values())|{'status','resources'}:
            self.reset_flow()
            api(c,'answerCallbackQuery',{'callback_query_id':qid})
            self.screens(api,c,d,mon,now,boot,cmd[2:]);return
        if mid!=self.message:
            if self.message is None and cmd.startswith(('v:','d:')):self.message=mid;self.editable=True
            else:
                self.reset_flow(keep_settings=True)
                api(c,'answerCallbackQuery',{'callback_query_id':qid,'text':'Nút đã hết hạn. Mở /menu.'});return
        api(c,'answerCallbackQuery',{'callback_query_id':qid})
        if cmd.startswith(('v:','d:')):
            target=cmd[2:]
            if target not in {x[1] for x in MENU_ITEMS}|{'menu'} and not re.fullmatch(r'clients_(?:[2-9]|[1-9]\d|1[01]\d)',target):return
            self.reset_flow();self.screens(api,c,d,mon,now,boot,('detail:' if cmd.startswith('d:') else '')+target)
        elif cmd=='start:reports':
            self.report_settings(api,c,now)
        elif cmd.startswith('r:'):
            parts=cmd.split(':')
            if len(parts)!=4 or not self.settings_token or now>self.settings_token[1] or not secrets.compare_digest(parts[1],self.settings_token[0]) or parts[2] not in ('daily','monthly') or parts[3] not in ('on','off'):
                self.reset_flow(keep_settings=True);return
            self.settings_token=None
            try:self.reports.set_enabled(parts[2],parts[3]=='on',now)
            except Exception:
                self.push(api,c,'Chưa xác minh thay đổi báo cáo.',inline([('‹ Agent','v:agent')]));return
            self.report_settings(api,c,now)
        elif cmd in ('start:add','start:manage'):
            self.begin(api,c,cmd[6:])
        elif cmd.startswith('f:'):
            if self.flow.get('phase')=='select' and cmd in {'f:'+self.flow['id']+':detail','f:'+self.flow['id']+':menu'}:
                self.reset_flow();self.screens(api,c,d,mon,now,boot,'menu' if cmd.endswith(':menu') else 'detail:clients');return
            if not self.transition(api,c,cmd):
                self.reset_flow(keep_settings=True)
                self.push(api,c,'Xác nhận đã hết hạn hoặc đã xử lý. Không gửi lại thao tác.',inline([('‹ Thiết bị','v:clients')]))
