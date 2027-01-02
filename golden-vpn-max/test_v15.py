import unittest,threading,time
from unittest.mock import patch
import test_max as f
from broker import Jobs
from model import Refused
from safeio import get,put
import migration,installer
class Operations(unittest.TestCase):
 def setUp(self):f.Fixtures.setUp(self)
 def test_ledger(self):
  for count in (100,103):
   for action in ('delete','telegram-delete','rotate'):
    n='x'+str(count)+action
    f.Fixtures.create(self,n)
    d=get(self.model.db);c=d['clients'][n]
    d['deleted']={str(i):dict(c,time=1) for i in range(count)}
    put(self.model.db,d)
    self.model.mutate(action,{'name':n,'expected_public_key':c['pub']})
    self.assertNotIn(c['pub'],self.wg.stats())
    after=get(self.model.db)
    self.assertEqual(len(after['deleted']),count)
    self.assertNotIn(c['pub'],str(after['retired']))
    self.assertTrue(after['retired']['keys'] and after['retired']['ips'])
    after['deleted']={};put(self.model.db,after)
    with self.assertRaises(Refused):self.model.mutate('telegram-create',{'name':'replay','mode':'split','public_key':c['pub']})
 def test_reject_inactive_downloads(self):
  t,c=f.Fixtures.login(self)
  def call(path,body=None):return f.Fixtures.req(self,path,'POST' if body else 'GET',body,t,c)
  for state in ('disable','expose','expired'):
   f.Fixtures.create(self,state)
   info=call('/api/client/config',{'name':state})['result']
   with self.assertRaises(Refused):call('/client/'+state+'.conf')
   if state=='expired':
    d=get(self.model.db);d['clients'][state]['expires']=1;put(self.model.db,d)
   else:self.model.mutate(state,{'name':state})
   for url in ('conf_url','qr_url'):
    with self.assertRaises(Refused):call(info[url])
   with self.assertRaises(Refused):call('/api/client/config',{'name':state,'export_id':info['export_id'],'format':'text'})
 def test_worker_limit(self):
  jobs=Jobs();event=threading.Event()
  try:
   ident=jobs.submit(None,lambda:event.wait(3))
   with self.assertRaises(Refused):jobs.submit(None,lambda:None)
   event.set();jobs.active[1].result(4);jobs.poll(self.model)
   self.assertEqual(jobs.history[ident],'DONE')
  finally:event.set();jobs.pool.shutdown()
 def test_verify_cache(self):
  n=self.bc.create()
  with patch('encrypted_backup.inspect_tar',side_effect=AssertionError):self.assertTrue(self.bc.verify(n)['manifest'])
 def test_verified_snapshot(self):
  self.api.jobs=Jobs()
  with patch.object(self.model,'state',wraps=self.model.state) as read:
   self.api.state_safe();self.api.state_safe()
   self.assertEqual(read.call_count,1)
   f.Fixtures.create(self,'one')
   self.assertEqual(len(self.api.state_safe()['clients']),1)
   self.assertEqual(read.call_count,2)
  self.api.jobs.pool.shutdown()
 def test_independent_lanes(self):
  token,csrf=f.Fixtures.login(self)
  def post(path,b):return f.Fixtures.req(self,path,'POST',b,token,csrf)
  event=threading.Event()
  a=self.api.jobs=Jobs();t=self.api.tg_jobs=Jobs()
  try:
   with patch.object(self.bc,'create',side_effect=lambda:event.wait(12)):
    job=post('/api/agent/control',{'action':'backup-now'})
    ident=job['job_id']
    self.assertEqual(post('/api/job/status',{'job_id':ident})['job_status'],'RUNNING')
    with self.assertRaises(Refused):a.lookup(ident,('other','session'))
    telegram=f.Fixtures.req(self,'/api/telegram/status',t=token,c=csrf)
    t.active[1].result(4);t.poll(self.model)
    self.assertIn('telegram',post('/api/job/status',{'job_id':telegram['job_id']}))
    self.assertFalse(a.active[1].done())
    event.set();a.active[1].result(4);a.poll(self.model)
    self.assertEqual(post('/api/job/status',{'job_id':ident})['job_status'],'DONE')
  finally:event.set();a.pool.shutdown();t.pool.shutdown()
 def test_sandbox(self):
  self.assertIn(b'ProtectSystem=strict',migration.BROKER_NEW)
  self.assertIn(b'/var/lib/golden-ops-private',next(l for l in migration.BROKER_NEW.splitlines() if l.startswith(b'ReadWritePaths=')))
 def test_https_receipt(self):
  import json,hashlib
  sample=b'test fixture'
  def mock_run(args,**kw):
   self.assertEqual(args[-1],installer.PIHOLE_INSTALLER_SOURCES[0])
   self.assertEqual(args[args.index('--proto-redir')+1],'=https')
   (self.p/args[-2]).write_bytes(sample)
   return ''
  with patch.object(installer,'STATE',self.p),patch.object(installer,'run',mock_run),patch.object(installer,'PIHOLE_INSTALLER_SHA',hashlib.sha256(sample).hexdigest()):
   installer.fetch_pihole(self.p/'test.sh')
   receipt=json.loads((self.p/'pihole-receipt.json').read_text())
   self.assertFalse(receipt['verified_chain'])
   self.assertEqual(receipt['sha256'],hashlib.sha256(sample).hexdigest())
 def test_pihole_pin_fallback_and_cache(self):
  import hashlib,io,tarfile
  sample=b'fixture pinned bytes'
  def mock_run(args,**kw):
   if args[-1]==installer.PIHOLE_INSTALLER_SOURCES[0]:return None
   with tarfile.open(args[-2],'w:gz') as archive:
    info=tarfile.TarInfo('pi-hole-'+installer.PIHOLE_INSTALLER_COMMIT+'/automated install/basic-install.sh');info.size=len(sample)
    archive.addfile(info,io.BytesIO(sample))
   return ''
  dest=self.p/'test.sh'
  with patch.object(installer,'STATE',self.p),patch.object(installer,'PIHOLE_INSTALLER_SHA',hashlib.sha256(sample).hexdigest()):
   with patch.object(installer,'run',mock_run):installer.fetch_pihole(dest)
   self.assertEqual(dest.read_bytes(),sample)
   with patch.object(installer,'run',return_value=None):installer.fetch_pihole(dest)
   dest.write_bytes(b'wrong')
   with patch.object(installer,'run',return_value=None),self.assertRaises(installer.Stop):installer.fetch_pihole(dest)
   self.assertEqual(dest.read_bytes(),b'wrong')

class Sampling(unittest.TestCase):
 def test_cpu_steal(self):
  import broker
  from pathlib import Path
  original=Path.read_text
  values=iter(['cpu 0 0 0 0 0 0 0 0','cpu 15 0 5 10 0 0 0 70'])
  def sample(path,*a,**kw):
   if str(path)=='/proc/stat':return next(values)
   return original(path,*a,**kw)
  with patch.object(Path,'read_text',sample),patch.object(broker.metrics,'previous',None,create=True):
   broker.metrics()
   self.assertEqual(broker.metrics()['cpu'],{'percent':20.0,'steal_percent':70.0})
 def test_wg_sampling(self):
  import model
  wg=model.WG()
  with patch.object(model,'run',return_value=b'fixture') as cmd,patch.object(model.time,'monotonic',side_effect=[0,2,3]):
   wg.stats();wg.stats();self.assertEqual(cmd.call_count,1)
   wg.stats();self.assertEqual(cmd.call_count,2)
  self.assertEqual(model.LIVE_WINDOW,60)
 def test_static_order_only(self):
  # Explicit edges only. The systemd-analyze tests still run separately.
  from graphlib import TopologicalSorter,CycleError
  from test_r49_boot import unit_source
  def order(units):
   edges=TopologicalSorter()
   for path,raw in units.items():
    unit=path.split('.d/')[0]
    for line in (raw.decode() if isinstance(raw,bytes) else raw).splitlines():
     kind,_,value=line.partition('=')
     if kind=='After':edges.add(unit,*value.split())
     if kind=='Before':
      for later in value.split():edges.add(later,unit)
   return list(edges.static_order())
  units=unit_source()
  plan=order(units)
  self.assertLess(plan.index('golden-clean-firewall.service'),plan.index('wg-quick@wg0.service'))
  self.assertLess(plan.index('wg-quick@wg0.service'),plan.index('pihole-FTL.service'))
  units['wg-quick@wg0.service.d/99-local.conf']='After=nss-lookup.target'
  with self.assertRaises(CycleError):order(units)
