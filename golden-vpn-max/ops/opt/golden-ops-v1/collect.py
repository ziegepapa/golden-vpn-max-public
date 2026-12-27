"""Root only; reuse pinned sources and publish only finite labels and counts."""
import os,sys,time,json,signal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import APP,ROOT,guard,active,Stop
from report import unknown,LABELS,STATUS,validate
from safeio import get,write,directory,read
PUBLIC=Path('/var/lib/golden-ops-public/status.json')
def collect(fresh=False):
 guard();sys.path.insert(0,str(APP))
 from broker import API
 from model import Model,WG
 from backups import Backups
 from intelligent import interpret,UNIT_LABELS,sample_extra
 from agent_services import checks
 started=int(time.time()); settings=get(ROOT/'settings.json');model=Model(ROOT,Path('/etc/wireguard/wg0.conf'),WG(),settings['endpoint'])
 # Backups constructor mkdir on existing directory is idempotent but avoid creating anything.
 bd=Path('/var/lib/golden-clean/backups'); backup={'status':'UNKNOWN','evidence':'Chưa xác minh.'}
 if bd.is_dir() and not bd.is_symlink():
  try:
   os.close(directory(bd));obj=object.__new__(Backups);obj.dir=bd;obj.collect=None
   api=API(None,model,obj);backup=api.backup_summary()
  except Exception:pass
 api=API(None,model,None)
 try:
  state=model.state()
 except Exception:state={'unavailable':True,'peers':[]}
 # Broker's read-only Agent path verifies exact status types, age, owner and boot identity.
 h=api.health()

 # Reuse actual Agent evidence; doctor executes the exact same read-only probes once.
 # The freshness reference is taken only after collection finishes. Taking it
 # before checks()/sample_extra() made a healthy extended sample look like it
 # came from the future and forced UNKNOWN. Actual sample timestamps are kept.
 if fresh:
  probe_checks=checks(); extra=sample_extra(); reference=int(time.time())
  sample_time=extra.get('time') if isinstance(extra,dict) else None
  h={'fresh':reference-started<180,'time':sample_time if type(sample_time)==int else reference,
     'checks':probe_checks,'extra':extra}
 else:
  extra=h.get('extra',{})
  if isinstance(extra,dict) and extra.get('version')==1 and type(extra.get('time'))==int and 0<=started-extra['time']<180:
   # Overlay current systemd evidence only. Keep sample age, other checks unchanged.
   h['extra']={**extra,'units':active(UNIT_LABELS)}
  reference=int(time.time())
 # A sample that was fresh when read can cross the unchanged 180-second limit
 # while state/backup/unit evidence is collected. Do not carry it forward.
 if type(h.get('time'))!=int or not 0<=reference-h['time']<180:
  h={**h,'fresh':False}
 i=interpret(h,state,backup,None,now=reference)
 d=unknown(reference);d.update(observed=int(time.time()),sample=h.get('time',0),status=i['status'],backup=backup['status'])
 d['checks']=[{'name':x['title'],'status':x['status']} for x in i['details'] if x['title'] in LABELS and x['status'] in STATUS]
 d['issue']='' if i['status']=='PASS' else i['title'] if i['title'] in LABELS else 'Đọc dữ liệu hệ thống'
 if not state.get('unavailable'):
  s=state['summary'];d.update(peers=s['peers'],online=s['online'],unmanaged=s['peer_only'])
 return validate(d)
def publish():
 # Telegram-only entry point; collect(fresh=...) used by CLI is unchanged.
 from telegram_snapshot import publish_telegram
 publish_telegram()
if __name__=='__main__':
 os.umask(0o022);sys.dont_write_bytecode=True
 try:publish()
 except Exception:sys.exit('Golden Ops: không công bố được trạng thái.')
