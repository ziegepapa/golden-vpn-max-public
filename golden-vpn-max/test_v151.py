"""Specific regressions for v1.5.1; all data synthetic, no live system."""
import os,time,threading,unittest
from unittest.mock import patch
from pathlib import Path
import test_max as f
from broker import Jobs
from model import WG,Refused
from encrypted_backup import CHUNK
from safeio import read,write
class Maintenance(unittest.TestCase):
 def setUp(self):f.Fixtures.setUp(self)
 def tearDown(self):self.tmp.cleanup() if hasattr(self,'tmp') else None
 def test_viewer_backup_metadata_is_not_sent(self):
  n=self.bc.create()
  self.auth.add_viewer('readtester','synthetic-viewer-password')
  t,c=self.auth.login(self.peer,self.host,self.origin,'readtester','synthetic-viewer-password')
  d=f.Fixtures.req(self,'/api/vpnmax/dashboard/status',t=t,c=c)
  self.assertEqual(d['backup_health']['status'],'PASS')
  self.assertEqual(d['backups'],[])
  self.assertIsNone(d['latest_backup'])
  self.assertNotIn(n,str(d));self.assertNotIn('latest',d['backup_health']);self.assertNotIn('export_latest',d)
 def test_unchanged_backup_age_rechecked_without_verify(self):
  self.bc.create();self.assertEqual(self.api.backup_summary()['status'],'PASS')
  real=time.time()
  with patch.object(self.bc,'verify',side_effect=AssertionError('reverify unchanged')),patch('broker.time.time',return_value=real+37*3600):
   self.assertEqual(self.api.backup_summary()['status'],'CHECK')
  with patch.object(self.bc,'verify',side_effect=AssertionError('reverify unchanged')):
   self.assertEqual(self.api.backup_summary()['status'],'PASS')
 def test_sidecar_hardlink_cannot_use_cache(self):
  n=self.bc.create();self.bc.verify(n)
  side=self.bc.dir/(n+'.sha256');alias=self.bc.dir/'alias'
  os.link(side,alias)
  try:
   with self.assertRaises((Refused,ValueError)):self.bc.verify(n)
  finally:alias.unlink()
 def test_ciphertext_identity_checked_for_every_chunk(self):
  n=self.bc.create()
  from encrypted_backup import Exports
  store=Exports(self.bc.dir/'encrypted-export',self.bc)
  with patch('encrypted_backup.resources'):
   item=store.issue(n,'synthetic phrase for fixture','session-fixture')
  ident=item['id'];token='session-fixture'
  with patch('encrypted_backup.checksum',side_effect=AssertionError('no full read on main loop')):
   self.assertEqual(store.info(ident,token)['sha256'],item['sha256'])
   self.assertTrue(store.chunk(ident,token,0))
  path=store.dir/(ident+'.gvb');raw=read(path)
  write(path,raw[:-1]+bytes([raw[-1]^1]))
  self.assertEqual(store.latest(token)['link_state'],'UNAVAILABLE')
  for fn,args in ((store.info,(ident,token)),(store.chunk,(ident,token,0))):
   with self.assertRaises(Refused):fn(*args)
 def test_internal_jobs_do_not_evict_user_job_or_expose_ids(self):
  lane=Jobs()
  try:
   ident=lane.submit(None,lambda:{'ok':True})
   lane.results[ident]=(('peer','session'),float('inf'),{'ok':True})
   lane.active[1].result(2);lane.poll(self.model)
   for _ in range(35):
    lane.submit(None,lambda:{},internal=True);lane.active[1].result(2);lane.poll(self.model)
   self.assertEqual(lane.lookup(ident,('peer','session'))['job_status'],'DONE')
   self.assertEqual(lane.status()['job_id'],ident)
  finally:lane.pool.shutdown()
 def test_manual_agent_job_returns_id_without_blocking_telegram(self):
  t,c=f.Fixtures.login(self);self.api.jobs=Jobs();self.api.tg_jobs=Jobs()
  event=threading.Event()
  try:
   with patch('broker.run',side_effect=lambda *a,**k:event.wait(3)):
    d=f.Fixtures.req(self,'/api/agent/control','POST',{'action':'run_once'},t,c)
    self.assertEqual(d['job_status'],'RUNNING')
    d2=f.Fixtures.req(self,'/api/telegram/status',t=t,c=c)
    self.api.tg_jobs.active[1].result(2);self.api.tg_jobs.poll(self.model)
    self.assertTrue(self.api.tg_jobs.lookup(d2['job_id'],(self.peer,t))['telegram'] is not None)
    event.set();self.api.jobs.active[1].result(2);self.api.jobs.poll(self.model)
    self.assertEqual(self.api.jobs.lookup(d['job_id'],(self.peer,t))['job_status'],'DONE')
  finally:event.set();self.api.jobs.pool.shutdown();self.api.tg_jobs.pool.shutdown()
 def test_wg_pub_cache_bounded_no_raw_key_and_not_used_for_live_check(self):
  import base64,hashlib
  wg=WG()
  private=base64.b64encode(b'a'*32).decode()
  expected=base64.b64encode(b'b'*32)
  with patch('model.run',return_value=expected+b'\n') as cmd:
   for _ in range(10):self.assertEqual(wg.pub(private),expected.decode())
   self.assertEqual(cmd.call_count,1)
  self.assertEqual(set(wg._public_keys),{hashlib.sha256(private.encode()).digest()})
  self.assertNotIn(private,repr(wg._public_keys))
