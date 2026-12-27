"""Opt-in local reports. No raw peers, DNS logs, credentials or external monitor."""
import calendar,datetime as dt,hashlib
from zoneinfo import ZoneInfo
from telegram_view import validate,integer,fields,STATES,ITEMS
from telegram_monitor import coherent,open_ids,valid_state,GROUPS,LEGACY_GROUPS

ZONE=ZoneInfo('Europe/Berlin')
LIMIT=65536
MAX_DAYS=62
KINDS=('daily','monthly')

def local(now):return dt.datetime.fromtimestamp(now,ZONE)
def previous_month(day):return (day.replace(day=1)-dt.timedelta(days=1)).strftime('%Y-%m')
def owner(chat):return hashlib.sha256(('golden-report-v1:'+str(chat)).encode()).hexdigest()
def initial(chat):
    return {'schema':1,'owner':owner(chat),'enabled':dict.fromkeys(KINDS,False),
            'reserved':dict.fromkeys(KINDS,''),'armed':0,'last_sample':0,'days':{}}
def date_key(value,month=False):
    if type(value)!=str:return False
    try:
        x=dt.date.fromisoformat(value+'-01' if month else value)
        return value==(x.strftime('%Y-%m') if month else x.isoformat())
    except ValueError:return False

def valid_day(k,r):
    keys=('last','samples','hours','resource_n','cpu_n','cpu_tenths','ram_sum','disk_sum',
          'disk_last','disk_time','backup','issues')
    if not date_key(k) or not fields(r,keys):return False
    if not integer(r['last'],1) or local(r['last']).date().isoformat()!=k:return False
    if not integer(r['samples'],1,100000) or not integer(r['hours'],0,(1<<24)-1):return False
    if not integer(r['resource_n'],0,24) or r['resource_n']!=r['hours'].bit_count():return False
    if not integer(r['cpu_n'],0,r['resource_n']) or not integer(r['cpu_tenths'],0,1000*r['cpu_n']):return False
    if not all(integer(r[x]) for x in ('ram_sum','disk_sum','disk_last','disk_time')) or r['disk_time']>r['last']:return False
    if (r['resource_n']==0 and any(r[x] for x in ('ram_sum','disk_sum','disk_last','disk_time'))) or (r['resource_n'] and not r['disk_time']):return False
    b=r['backup']
    if b is not None:
        if not fields(b,('observed','archive_time','integrity','job','age','timer')):return False
        if not integer(b['observed'],1,r['last']) or not integer(b['archive_time'],0,b['observed']):return False
        if any(type(b[x])!=str or b[x] not in STATES for x in ('integrity','job','age','timer')):return False
        if b['integrity']=='PASS' and not b['archive_time']:return False
    issues=r['issues']
    return type(issues)==list and all(type(x)==str and x in (*GROUPS,'monitor') for x in issues) and issues==sorted(set(issues))

def valid(s):
    try:
        if not fields(s,initial(0)) or type(s['schema'])!=int or s['schema']!=1:return False
        if type(s['owner'])!=str or len(s['owner'])!=64 or any(x not in 'abcdef0123456789' for x in s['owner']):return False
        if not fields(s['enabled'],KINDS) or any(type(v)!=bool for v in s['enabled'].values()):return False
        if not fields(s['reserved'],KINDS) or any(not (s['reserved'][k]=='' or date_key(s['reserved'][k],k=='monthly')) for k in KINDS):return False
        if not integer(s['armed']) or not integer(s['last_sample']):return False
        days=s['days']
        if type(days)!=dict or len(days)>MAX_DAYS or any(not valid_day(k,r) or r['last']>s['last_sample'] for k,r in days.items()):return False
        if not s['enabled']['monthly'] and (days or s['armed'] or s['last_sample']):return False
        return True
    except (TypeError,ValueError,KeyError,OverflowError,OSError):return False

def new_day(t):
    return {'last':t,'samples':0,'hours':0,'resource_n':0,'cpu_n':0,'cpu_tenths':0,
            'ram_sum':0,'disk_sum':0,'disk_last':0,'disk_time':0,'backup':None,'issues':[]}

def observe(s,d,mon,now,boot):
    """Deduplicate actual observations; hourly resource bins and no raw timestamps per flow."""
    if not s['enabled']['monthly'] or not valid_state(mon):return False
    d=coherent(validate(d,now,boot),mon,boot)
    t=d['observed']
    if not t or t<s['armed'] or t<=s['last_sample']:return False
    day=local(t);k=day.date().isoformat()
    r=s['days'].setdefault(k,new_day(t));r['last']=t;r['samples']=min(r['samples']+1,100000)
    issues=open_ids(mon)+(['monitor'] if mon['monitor_open'] else [])
    r['issues']=sorted(set(r['issues'])|set(issues))
    data=d['resources']
    if data is not None:
        bit=1<<day.hour
        # A repeated DST hour / repeated snapshot is not a second hour of evidence.
        if not r['hours']&bit:
            r['hours']|=bit;r['resource_n']+=1
            r['ram_sum']+=data['ram_available'];r['disk_sum']+=data['disk_free']
            if data['cpu_pct'] is not None:
                r['cpu_n']+=1;r['cpu_tenths']+=round(data['cpu_pct']*10)
        r['disk_last']=data['disk_free'];r['disk_time']=t
    b=d['backup'];c=d['checks']
    if b is not None:
        r['backup']={'observed':t,'archive_time':b['archive_time'],'integrity':b['integrity'],'job':b['job'],
                     'age':c['backup_age'],'timer':c['backup_timer']}
    s['last_sample']=t
    s['days']={k:x for k,x in sorted(s['days'].items())[-MAX_DAYS:]}
    return True

def monthly_text(s,period):
    """Describe only observed days, distinguish samples from whole-month coverage."""
    year,month=map(int,period.split('-'));total=calendar.monthrange(year,month)[1]
    rows={k:r for k,r in s['days'].items() if k.startswith(period+'-')}
    head=f'📅 Tổng kết {month:02d}/{year} · {len(rows)}/{total} ngày có mẫu'
    if not rows:return head+'\nChưa có dữ liệu lịch sử. Không kết luận backup, sự cố hoặc xu hướng.'
    days=list(sorted(rows.items()))
    backups=[r['backup'] for _,r in days if r['backup'] is not None]
    b=backups[-1] if backups else None
    if b:
        date=local(b['observed']).strftime('%d/%m')
        bk=f"Backup ({date}): lần chạy {STATES[b['job']].lower()} · toàn vẹn {STATES[b['integrity']].lower()}"
        if b['age']!='PASS' or b['timer']!='PASS':bk+=' · cần đối chiếu lịch/độ mới'
    else:bk='Backup: chưa xác minh trong kỳ'
    disks=[r for _,r in days if r['disk_time']]
    disk=f"Đĩa trống ({local(disks[-1]['disk_time']):%d/%m}): {disks[-1]['disk_last']/1024:.1f} GiB" if disks else 'Đĩa trống: chưa xác minh'
    affected=sum(bool(r['issues']) for _,r in days)
    all_issues=sorted({x for _,r in days for x in r['issues']})
    labels=[GROUPS[x][0] if x in GROUPS else 'giám sát Agent' for x in all_issues]
    issues=f'Sự cố: {affected} ngày có ghi nhận' + (' · '+', '.join(labels[:4])+(' +' + str(len(labels)-4) if len(labels)>4 else '') if labels else ' trong các ngày có mẫu')
    # Compare well-sampled daily means in the first and last seven calendar days.
    eligible=[(int(k[-2:]),r) for k,r in days if r['resource_n']>=12]
    first=[r for n,r in eligible if n<=7];last=[r for n,r in eligible if n>total-7]
    if len(eligible)*5>=total*4 and len(first)>=5 and len(last)>=5:
        def avg(rs,k,n):
            return sum(r[k]/r[n] for r in rs)/len(rs)
        ram=avg(last,'ram_sum','resource_n')-avg(first,'ram_sum','resource_n')
        space=(avg(last,'disk_sum','resource_n')-avg(first,'disk_sum','resource_n'))/1024
        trend=f'Đầu → cuối kỳ (trung bình mẫu): RAM khả dụng {ram:+.0f} MiB · đĩa trống {space:+.1f} GiB'
        if all(r['cpu_n']>=12 for r in first+last):
            cpu=(avg(last,'cpu_tenths','cpu_n')-avg(first,'cpu_tenths','cpu_n'))/10
            trend+=f' · CPU {cpu:+.1f} điểm %'
        else:trend+=' · CPU chưa đủ mẫu'
    else:trend='Xu hướng: chưa đủ mẫu theo giờ/ngày để kết luận.'
    return '\n'.join((head,bk,disk,issues,trend,'Chỉ thống kê mẫu đã thu; không xác nhận phục hồi ngoài VPS.'))

class Store:
    def __init__(self,path,chat,read,write):
        self.path=path;self.chat=chat;self.read=read;self.write=write
    def load(self):
        try:s=self.read(self.path,LIMIT)
        except FileNotFoundError:return initial(self.chat)
        if not valid(s):raise ValueError('report state')
        # Re-pairing another chat cannot inherit schedules or historical aggregates.
        if s['owner']!=owner(self.chat):return initial(self.chat)
        # Keep v1's file schema and issue IDs readable after rollback. Only
        # supplement history for the same owner + same opt-in epoch.
        try:x=self.read(self.path.with_name(self.path.name+'.aio-extra'),LIMIT)
        except FileNotFoundError:return s
        extras=set(GROUPS)-set(LEGACY_GROUPS)
        if type(x)!=dict or set(x)!= {'owner','armed','days'} or type(x['days'])!=dict or len(x['days'])>MAX_DAYS:raise ValueError('extra report state')
        if any(not date_key(k) or type(v)!=list or not all(type(a)==str and a in extras for a in v) or v!=sorted(set(v)) for k,v in x['days'].items()):raise ValueError('extra report issues')
        if x['owner']==s['owner'] and x['armed']==s['armed'] and s['enabled']['monthly']:
            for k,issues in x['days'].items():
                if k in s['days']:s['days'][k]['issues']=sorted(set(s['days'][k]['issues'])|set(issues))
        return s
    def save(self,s):
        if not valid(s):raise ValueError('report state')
        extras=set(GROUPS)-set(LEGACY_GROUPS)
        self.write(self.path.with_name(self.path.name+'.aio-extra'),{'owner':s['owner'],'armed':s['armed'],'days':{k:[a for a in r['issues'] if a in extras] for k,r in s['days'].items()}})
        self.write(self.path,{**s,'days':{k:{**r,'issues':[a for a in r['issues'] if a not in extras]} for k,r in s['days'].items()}})
    def settings(self):return self.load()['enabled']
    def set_enabled(self,kind,value,now):
        if kind not in KINDS or type(value)!=bool:raise ValueError('setting')
        s=self.load()
        if s['enabled'][kind]!=value:
            s['enabled'][kind]=value
            if kind=='monthly':
                s.update(days={},last_sample=0,armed=now if value else 0)
                if value:s['reserved'][kind]=max(s['reserved'][kind],previous_month(local(now).date()))
            elif value and local(now).hour>=8:
                s['reserved'][kind]=max(s['reserved'][kind],local(now).date().isoformat())
            self.save(s)
        return s['enabled']
    def tick(self,c,d,mon,now,boot,api):
        # The only recipient comes from the same authorized bot credential.
        if c.get('chat')!=self.chat or not valid_state(mon):raise ValueError('report authority')
        s=self.load();d=coherent(validate(d,now,boot),mon,boot)
        if observe(s,d,mon,now,boot):self.save(s)
        t=local(now);day=t.date();period=previous_month(day)
        if not 8<=t.hour<10:return
        # Reserve each at-most-once attempt durably, before any network call.
        for kind,key,eligible in (('daily',day.isoformat(),True),('monthly',period,day.day==1)):
            if not eligible or not s['enabled'][kind] or key<=s['reserved'][kind]:continue
            if kind=='daily':
                from telegram_ui import compact,ACTIONS
                from telegram_monitor import verdict
                title=compact(d,'status',now,boot,mon)[0]
                msg='☀️ Báo sáng\n'+title
                focus=open_ids(mon) or [k for k in GROUPS if verdict(d,k)=='FAIL']
                cmd=ACTIONS.get(focus[0],'doctor') if focus else 'agent' if not d['agent_sample'] or mon['monitor_open'] else 'status'
                label={'status':'Xem tổng quan','doctor':'Xem chẩn đoán','risk':'Xem bảo mật','dashboard':'Xem Dash','agent':'Xem Agent','backup':'Xem Backup','resources':'Xem Tài nguyên'}[cmd]
            else:
                msg=monthly_text(s,period);cmd='resources';label='Xem Tài nguyên'
            from telegram_ui import inline
            s['reserved'][kind]=key;self.save(s)
            try:api(c,'sendMessage',{'chat_id':self.chat,'text':msg,'reply_markup':inline([(label,'a:'+cmd)]),'disable_web_page_preview':True,'protect_content':True})
            except Exception:pass # An ambiguous send is never retried. Next period is independent.
