"""Exact approved v1.4 fingerprints, refuse other hosts/units or in-progress transactions."""
import hashlib,json,os,stat,subprocess
from pathlib import Path
from safeio import read,get,directory
def L(vi,en,de):
 return {'vi':vi,'de':de}.get(os.environ.get('GOLDEN_LANGUAGE'),en)

APP=Path('/opt/golden-max-v1.4'); ROOT=Path('/var/lib/golden-max'); BASE=Path('/var/lib/golden-clean'); UNITS=Path('/etc/systemd/system'); HERE=Path(__file__).resolve().parent
CORE=('wg-quick@wg0.service','pihole-FTL.service','unbound.service','golden-clean-firewall.service')
DASH='golden-clean-dashboard.service'; BROKER='golden-max-broker.service'; AGENT='golden-clean-agent.service'; AT='golden-clean-agent.timer'; BT='golden-clean-backup.timer'
class Stop(Exception):pass
def sha(raw):return hashlib.sha256(raw).hexdigest()
def system(*args,timeout=8,ok=True):
 r=subprocess.run(['/usr/bin/systemctl',*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
 if ok and r.returncode:raise Stop(L('Systemd chưa xác nhận thao tác.', 'Systemd did not confirm the action.', 'Systemd hat die Aktion nicht bestätigt.'))
 return r.stdout.decode().strip()
def guard(manifest=None, *, final_check=False):
 if os.geteuid()!=0 or (Path('/opt/wg-golden').exists() or Path('/opt/wg-golden').is_symlink()):
  raise Stop(L('Chỉ chạy Golden Ops trên VPS mới được cài bằng bản sạch.', 'Run Golden Ops only on a new VPS installed using the clean bundle.', 'Golden Ops nur auf einem neuen VPS mit dem Neuinstallationspaket ausführen.'))
 for p in (ROOT,BASE):os.close(directory(p))
 s=get(BASE/'state.json'); setting=get(ROOT/'settings.json'); mig=get(ROOT/'migration-done.json')
 if (s.get('machine')!=Path('/etc/machine-id').read_text().strip() or
     s.get('distribution')!='golden-max-r4-clean' or
     not s.get('endpoint') or s.get('endpoint')!=setting.get('endpoint') or
     mig.get('version')!='1.4' or s.get('profile')!='1' or
     setting.get('telegram') is not False or s.get('dns_policy_v12') is not True):
  raise Stop(L('Checkpoint không đúng nền cài sạch.', 'Checkpoint does not match the clean installation baseline.', 'Checkpoint stimmt nicht mit der Neuinstallationsbasis überein.'))
 if any((ROOT/n).exists() or (ROOT/n).is_symlink() for n in ('migration-journal.json','peer-journal.json')):
  raise Stop(L('Có giao dịch đang chờ; không can thiệp.', 'A transaction is pending; no intervention.', 'Eine Transaktion ist ausstehend; kein Eingriff.'))
 gate=ROOT/'upgrade-v14-pending'
 if gate.exists() or gate.is_symlink():
  if not final_check:
   raise Stop(L('Có giao dịch đang chờ; không can thiệp.', 'A transaction is pending; no intervention.', 'Eine Transaktion ist ausstehend; kein Eingriff.'))
  tx=get(BASE/'final-deployment-journal/journal.json')
  if (tx.get('machine')!=s['machine'] or tx.get('phase')!='committing'
      or read(gate)!=('golden-final '+s['machine']+'\n').encode()):
   raise Stop(L('Cổng giao dịch kiểm tra không đúng nguồn.', 'Transaction verification gate does not match its source.', 'Transaktions-Prüfgate stimmt nicht mit der Quelle überein.'))
 elif final_check:
  raise Stop(L('Cổng giao dịch kiểm tra không có.', 'Transaction verification gate missing.', 'Transaktions-Prüfgate fehlt.'))
 m=manifest or json.loads(read(HERE/'baseline.json',False)); expected=m['app']; got={}
 os.close(directory(APP,False))
 for p in APP.rglob('*'):
  n=str(p.relative_to(APP))
  if p.is_symlink():raise Stop(L('Ứng dụng chứa liên kết.', 'Application contains a link.', 'Anwendung enthält einen Link.'))
  if p.is_dir():
   if n not in ('static','templates'):raise Stop(L('Thư mục ứng dụng ngoài manifest.', 'Application directory outside manifest.', 'Anwendungsverzeichnis außerhalb des Manifests.'))
   os.close(directory(p,False));continue
  q=p.lstat()
  if q.st_uid!=0 or stat.S_IMODE(q.st_mode)!=0o644:raise Stop(L('Quyền file khác chuẩn.', 'Unexpected file permissions.', 'Unerwartete Dateirechte.'))
  got[n]=sha(read(p,False))
 if got!=expected:raise Stop(L('SHA ứng dụng khác nền đã duyệt. Không tự đổi pin.', 'Application hash differs from reviewed baseline. Do not change pins automatically.', 'Anwendungs-Hash weicht von geprüfter Basis ab. Pins nicht automatisch ändern.'))
 verify_units(m['units'])
 return 'golden-max-r4-clean'

def verify_units(expected):
 for n,h in expected.items():
  p=UNITS/n
  if sha(read(p,False))!=h or system('show',n,'-p','FragmentPath','--value')!=str(p) or system('show',n,'-p','DropInPaths','--value'):raise Stop(L('Unit khác nền đã duyệt.', 'Unit differs from reviewed baseline.', 'Unit weicht von geprüfter Basis ab.'))

def active(units):
 raw=system('is-active',*units,ok=False).splitlines()
 return dict(zip(units,raw)) if len(raw)==len(units) and all(v in ('active','inactive','failed','activating','deactivating','reloading') for v in raw) else {n:'unknown' for n in units}
