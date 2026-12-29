"""R4.5 regressions: exact live R4.3 hashes, both checkpoint statuses.

Live evidence (the acceptance VPS): installed installer.py/final_ops.py were
exact R4.3, services.py/migration.py/baseline.json unchanged, yet R4.4
rejected with 'Không ghi đè bộ cài khác' because the checkpoint status was
client-confirmed. Synthetic fixtures only; no host writes.
"""
import fcntl, hashlib, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g
sys.path.insert(0,str(Path(__file__).parent/'max'))
import final_ops

LIVE_R43={
 'installer.py':'a160dc227920bdf0da606ac1832570e9c152f06303ebc7a6194caac0142c781a',
 'services.py':'377f3db3e52dab7deb806626695e91bcfc6d466a55e13949dff53d35519520b8',
 'final_ops.py':'ca78a04cd2b6a773c16017a05f5fce82b93dc4315f693448457efcd7e8b52957',
 'max/migration.py':'7d6f0dcbff5fe647d31115f513da062c053fc5113c9459d9f6f96abf5bcca994',
 'ops/opt/golden-ops-v1/baseline.json':'853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12',
}
OLD={'installer.py':b'r43-installer','final_ops.py':b'r43-final-ops'}
NEW={'installer.py':b'r45-installer','final_ops.py':b'r45-final-ops'}
OTHER={'services.py':b'same services','firewall.sh':b'same firewall',
       'max/migration.py':b'same migration','ops/tool.py':b'same ops'}

class LiveHashTests(unittest.TestCase):
    def test_transition_constants_match_live_r43(self):
        self.assertEqual(g.R43_PROGRAM_SHA256,
            {k:LIVE_R43[k] for k in ('installer.py','final_ops.py')})
        here=Path(__file__).parent
        self.assertEqual(hashlib.sha256((here/'services.py').read_bytes()).hexdigest(),
                         LIVE_R43['services.py'])
        predecessors=json.loads((here/'transition_pins.json').read_text())
        self.assertEqual(predecessors['R4.7 staging']['max/migration.py'],
                         LIVE_R43['max/migration.py'])
    def test_r44_transition_constants(self):
        self.assertEqual(g.R44_PROGRAM_SHA256,{
            'installer.py':'a4b515a9c36d270ba5be50d2a3683ed14ae34c652644d3533dd9dadd4799b18e',
            'final_ops.py':'0961c8dfc74355aa49fbf1b96de17bc9978393d8ac13255aaadacc53c306e89e'})

class StatusTransitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.app=root/'app'; self.state=root/'state'
        self.here=root/'here'
        for rel,data in {**NEW,**OTHER}.items():
            p=self.here/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        for rel,data in {**OLD,**OTHER}.items():
            p=self.app/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        self.state.mkdir()
        self.base={'profile':'1','distribution':'golden-max-r4-clean',
            'rehearsal_release':'1.4','machine':'m','user':'ubuntu','wan':'ens3',
            'endpoint':'192.0.2.97','done':list(g.STEPS),'dns_policy_v12':True}
        (self.state/'keys').mkdir(); (self.state/'keys/client-7').write_text('sentinel-key')
        (self.state/'clients').mkdir()
        (self.state/'clients/HOME+.conf').write_text('sentinel-profile')
        self.hashes={rel:hashlib.sha256(d).hexdigest() for rel,d in OLD.items()}
    def checkpoint(self,status):
        cp=dict(self.base,status=status)
        (self.state/'state.json').write_text(json.dumps(cp)); return cp
    def patches(self):
        return patch.multiple(g,APP=self.app,STATE=self.state,HERE=self.here,
            PROGRAM_TRANSITIONS={'R4.3':self.hashes})
    def assert_preserved(self,cp):
        self.assertEqual((self.state/'keys/client-7').read_text(),'sentinel-key')
        self.assertEqual((self.state/'clients/HOME+.conf').read_text(),'sentinel-profile')
        self.assertEqual(json.loads((self.state/'state.json').read_text()),cp)
    def transition(self,status):
        cp=self.checkpoint(status)
        with self.patches(): g.install_programs(dict(cp))
        for rel,data in NEW.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        for rel,data in OTHER.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved(cp)
        self.assertFalse((self.state/'program-upgrade-journal').exists())
        # Rerun is a no-op (idempotent) for the same status.
        with self.patches(): g.install_programs(dict(cp))
        self.assert_preserved(cp)
    def test_pending_client_validation_transitions(self):
        self.transition('pending-client-validation')
    def test_client_confirmed_transitions(self):
        self.transition('client-confirmed')
    def test_unknown_status_rejected(self):
        cp=self.checkpoint('foreign-status')
        with self.patches(),self.assertRaises(g.Stop): g.install_programs(dict(cp))
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved(cp)
    def test_foreign_hash_rejected_even_when_client_confirmed(self):
        cp=self.checkpoint('client-confirmed')
        (self.app/'installer.py').write_bytes(b'foreign')
        with self.patches(),self.assertRaises(g.Stop): g.install_programs(dict(cp))
        self.assertEqual((self.app/'installer.py').read_bytes(),b'foreign')
        self.assertEqual((self.app/'final_ops.py').read_bytes(),OLD['final_ops.py'])
        self.assert_preserved(cp)
    def test_interrupted_transaction_rolls_back_client_confirmed(self):
        cp=self.checkpoint('client-confirmed'); real=g.atomic_bytes; replaced=[]
        def fail_second(path,data,mode=0o600,replace=True):
            path=Path(path)
            if self.app in path.parents and path.relative_to(self.app).as_posix() in OLD:
                replaced.append(path)
                if len(replaced)==2: raise OSError('simulated interruption')
            return real(path,data,mode,replace)
        with self.patches(),patch.object(g,'atomic_bytes',side_effect=fail_second),\
                self.assertRaises(OSError):
            g.install_programs(dict(cp))
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved(cp)
        self.assertFalse((self.state/'program-upgrade-journal').exists())
    def test_run_lock_held_stops_safely_client_confirmed(self):
        cp=self.checkpoint('client-confirmed')
        lock=open(self.state/'run.lock','a+'); self.addCleanup(lock.close)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with self.patches(),self.assertRaisesRegex(g.Stop,'Installer is already running'):
            g.install_programs(dict(cp))
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved(cp)

class FinalOpsStatusTests(unittest.TestCase):
    def sample(self):
        return {'profile':'1','distribution':'golden-max-r4-clean','machine':'test-machine',
                'done':list(g.STEPS),'endpoint':'192.0.2.97','user':'ubuntu',
                'rehearsal_release':'1.4','wan':'ens3'}
    def run_install(self,status):
        sample=self.sample(); disk=dict(sample,status=status)
        with patch.object(final_ops,'get',side_effect=[disk,{'version':'1.4'}]),\
             patch.object(final_ops,'ensure_dir'),patch.object(final_ops,'mkdir'),\
             patch.object(final_ops,'exact_file'),patch.object(final_ops,'read',return_value=b'x'),\
             patch.object(final_ops,'SOURCE',Path('ops').resolve()),\
             patch.object(Path,'read_text',return_value='test-machine'),\
             patch.object(final_ops,'svc'):
            final_ops.install(dict(sample,status=status))
    def test_client_confirmed_accepted(self): self.run_install('client-confirmed')
    def test_pending_client_validation_accepted(self):
        self.run_install('pending-client-validation')
    def test_unknown_status_rejected(self):
        with self.assertRaises(g.Stop): self.run_install('foreign-status')

if __name__=='__main__': unittest.main(verbosity=2)
