"""R4.4 rerun regressions: completed R4.3 first run, then rerun.
Synthetic fixtures only; no host writes, no services started.
"""
import fcntl, hashlib, io, json, os, stat, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch
import installer as g
sys.path.insert(0,str(Path(__file__).parent/'max'))
import final_ops

R43={'installer.py':b'r43-installer','final_ops.py':b'r43-final-ops'}
NEW={'installer.py':b'r44-installer','final_ops.py':b'r44-final-ops'}
OTHER={'services.py':b'same services','firewall.sh':b'same firewall',
       'max/migration.py':b'same migration','ops/tool.py':b'same ops'}

class RerunR43Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.app=root/'app'; self.state=root/'state'; self.here=root/'here'
        for rel,data in {**NEW,**OTHER}.items():
            p=self.here/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        for rel,data in {**R43,**OTHER}.items():
            p=self.app/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        self.state.mkdir()
        self.checkpoint={'profile':'1','distribution':'golden-max-r4-clean',
            'rehearsal_release':'1.4','machine':'m','user':'ubuntu','wan':'ens3',
            'endpoint':'192.0.2.97','done':list(g.STEPS),'dns_policy_v12':True,
            'status':'pending-client-validation'}
        (self.state/'state.json').write_text(json.dumps(self.checkpoint))
        (self.state/'keys').mkdir(); (self.state/'keys/client-7').write_text('sentinel-key')
        (self.state/'clients').mkdir(); (self.state/'clients/HOME+.conf').write_text('sentinel-profile')
        self.hashes={rel:hashlib.sha256(d).hexdigest() for rel,d in R43.items()}
    def patches(self):
        return patch.multiple(g,APP=self.app,STATE=self.state,HERE=self.here,
            PROGRAM_TRANSITIONS={'R4.1':g.R41_PROGRAM_SHA256,'R4.3':self.hashes})
    def assert_preserved(self):
        self.assertEqual((self.state/'keys/client-7').read_text(),'sentinel-key')
        self.assertEqual((self.state/'clients/HOME+.conf').read_text(),'sentinel-profile')
        self.assertEqual(json.loads((self.state/'state.json').read_text()),self.checkpoint)
    def test_r43_completed_run_transitions_to_r44(self):
        with self.patches(): g.install_programs(dict(self.checkpoint))
        for rel,data in NEW.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        for rel,data in OTHER.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
        with self.patches(): g.install_programs(dict(self.checkpoint))
        self.assert_preserved()
    def test_foreign_r43_hash_blocked(self):
        (self.app/'installer.py').write_bytes(b'foreign')
        with self.patches(),self.assertRaises(g.Stop):
            g.install_programs(dict(self.checkpoint))
        self.assertEqual((self.app/'installer.py').read_bytes(),b'foreign')
        self.assertEqual((self.app/'final_ops.py').read_bytes(),R43['final_ops.py'])
        self.assert_preserved()
    def test_interrupted_r43_transaction_rolls_back(self):
        real=g.atomic_bytes; replaced=[]
        def fail_second(path,data,mode=0o600,replace=True):
            path=Path(path)
            if self.app in path.parents and path.relative_to(self.app).as_posix() in R43:
                replaced.append(path)
                if len(replaced)==2: raise OSError('simulated interruption')
            return real(path,data,mode,replace)
        with self.patches(),patch.object(g,'atomic_bytes',side_effect=fail_second),\
                self.assertRaises(OSError):
            g.install_programs(dict(self.checkpoint))
        for rel,data in R43.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
    def test_run_lock_held_stops_safely(self):
        lock=open(self.state/'run.lock','a+'); self.addCleanup(lock.close)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with self.patches(),self.assertRaisesRegex(g.Stop,'Installer is already running'):
            g.install_programs(dict(self.checkpoint))
        for rel,data in R43.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()

class StructuralRerunTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.done=Path(self.tmp.name)/'migration-done.json'
        self.done.write_text(json.dumps({'version':'1.4'}))
    def execute(self,args,ok=False): return 'active'
    def test_healthz_503_still_structurally_complete(self):
        def opener(url,timeout=5):
            raise urllib.error.HTTPError(url,503,'Service Unavailable',{},
                                         io.BytesIO(b'{"ok":false,"fresh":true}'))
        self.assertTrue(g.migration_structurally_complete(
            self.done,execute=self.execute,opener=opener))
    def test_healthz_200_structurally_complete(self):
        class Resp:
            def __enter__(self): return self
            def __exit__(self,*a): return False
            def read(self,n=-1): return b'{"ok":true,"fresh":true}'
        self.assertTrue(g.migration_structurally_complete(
            self.done,execute=self.execute,opener=lambda url,timeout=5:Resp()))
    def test_inactive_unit_or_missing_done_rejected(self):
        self.assertFalse(g.migration_structurally_complete(
            self.done,execute=lambda a,ok=False:'inactive',
            opener=lambda url,timeout=5:None))
        self.done.write_text(json.dumps({'version':'1.3'}))
        self.assertFalse(g.migration_structurally_complete(
            self.done,execute=self.execute,opener=lambda url,timeout=5:None))
    def test_dashboard_unreachable_rejected(self):
        def opener(url,timeout=5): raise OSError('connection refused')
        self.assertFalse(g.migration_structurally_complete(
            self.done,execute=self.execute,opener=opener))

class FinalOpsRerunTests(unittest.TestCase):
    def sample(self):
        return {'profile':'1','distribution':'golden-max-r4-clean','machine':'test-machine',
                'done':list(g.STEPS),'endpoint':'192.0.2.97','user':'ubuntu',
                'rehearsal_release':'1.4','wan':'ens3'}
    def test_status_drift_between_disk_and_memory_accepted(self):
        sample=self.sample(); disk=dict(sample,status='pending-client-validation')
        with patch.object(final_ops,'get',side_effect=[disk,{'version':'1.4'}]),\
             patch.object(final_ops,'ensure_dir'),patch.object(final_ops,'mkdir'),\
             patch.object(final_ops,'exact_file'),patch.object(final_ops,'read',return_value=b'x'),\
             patch.object(final_ops,'SOURCE',Path('ops').resolve()),\
             patch.object(Path,'read_text',return_value='test-machine'),\
             patch.object(final_ops,'svc'):
            final_ops.install(dict(sample))
    def test_identity_drift_rejected(self):
        sample=self.sample()
        disk=dict(sample,endpoint='203.0.113.9',status='pending-client-validation')
        with patch.object(final_ops,'get',side_effect=[disk,{'version':'1.4'}]),\
             patch.object(final_ops,'ensure_dir') as mkdir,\
             self.assertRaises(g.Stop):
            final_ops.install(dict(sample))
        mkdir.assert_not_called()
    def test_exact_file_mode_drift_repaired_content_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'unit'; p.write_bytes(b'same'); p.chmod(0o600)
            self.assertTrue(final_ops.exact_file(p,b'same',0o644))
            self.assertEqual(p.read_bytes(),b'same')
            self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o644)
            self.assertFalse(final_ops.exact_file(p,b'same',0o644))
            p.chmod(0o666)
            with self.assertRaises((g.Stop,ValueError)):
                final_ops.exact_file(p,b'same',0o644)
    def test_exact_file_create_under_umask077_then_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'golden'; old=os.umask(0o077)
            try:
                self.assertTrue(final_ops.exact_file(p,b'cli',0o755))
                self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o755)
                self.assertFalse(final_ops.exact_file(p,b'cli',0o755))
                q=Path(d)/'unit'
                self.assertTrue(final_ops.exact_file(q,b'unit',0o644))
                self.assertEqual(stat.S_IMODE(q.stat().st_mode),0o644)
                self.assertFalse(final_ops.exact_file(q,b'unit',0o644))
            finally: os.umask(old)

if __name__=='__main__': unittest.main(verbosity=2)
