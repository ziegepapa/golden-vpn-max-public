"""R4.8 regressions: live R4.7 Ops baseline transition.

Live evidence (the acceptance VPS): R4.7 installer transition applied
(installer.py ebd398..., final_ops.py still R4.5 d70555...), services and
healthz healthy, wg override installed, but installer repeatedly stopped
with 'Ops chưa qua kiểm tra'. Root cause: R4.7 repinned
ops/opt/golden-ops-v1/baseline.json (853cca... -> f37372...) while
final_ops.exact_file() refused any differing pre-existing Ops file, so
the reviewed R4.3-R4.6 baseline in /opt/golden-ops-v1 could never update.
Synthetic fixtures only; no VPS/production access.
"""
import fcntl, hashlib, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'max'))
import installer as g
import final_ops

LIVE_R47={'installer.py':'ebd398f907d6763d3c7c60e5a5ab3d1008a1fce3d75b8f0b59207ecc94812c60',
          'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f'}
OLD_BASELINE_SHA='853cca74c353ac8df32c9385d9d9e8c26ba7d8d3dae33508a6059759377fbd12'
R48_BASELINE_SHA='f373724ef2326e1649d536ca7d41a8c4f924846bf35a13266cc35d2487c83116'
NEW_BASELINE_SHA=hashlib.sha256((Path(__file__).parent/'fingerprint.json').read_bytes()).hexdigest()
OLD={'installer.py':b'r47-installer','final_ops.py':b'r45-final-ops'}
NEW={'installer.py':b'r48-installer','final_ops.py':b'r48-final-ops'}
OTHER={'services.py':b'same services','firewall.sh':b'same firewall',
       'max/migration.py':b'same migration','ops/tool.py':b'same ops'}

class OpsBaselineTransitionTests(unittest.TestCase):
    def test_previous_baseline_pin_is_exact_live_hash(self):
        self.assertEqual(final_ops.PREVIOUS_OPS_BASELINE_SHA256,{OLD_BASELINE_SHA})
        here=Path(__file__).parent
        digest=hashlib.sha256((here/'ops/opt/golden-ops-v1/baseline.json').read_bytes()).hexdigest()
        self.assertEqual(digest,NEW_BASELINE_SHA)
        self.assertEqual(json.loads((here/'transition_pins.json').read_text())['deployed ops R4.7']['baseline.json'],R48_BASELINE_SHA)
    def test_reviewed_old_baseline_updates_then_rerun_idempotent(self):
        here=Path(__file__).parent
        new=(here/'ops/opt/golden-ops-v1/baseline.json').read_bytes()
        # Any bytes hashing to the reviewed predecessor behave identically;
        # use a synthetic predecessor pinned through the same code path.
        old=b'{"reviewed":"r43-r46-baseline"}\n'
        pin={hashlib.sha256(old).hexdigest()}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'baseline.json'; p.write_bytes(old); p.chmod(0o644)
            self.assertTrue(final_ops.exact_file(p,new,0o644,previous_sha256=pin))
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),NEW_BASELINE_SHA)
            self.assertFalse(final_ops.exact_file(p,new,0o644,previous_sha256=pin))
    def test_foreign_baseline_and_writable_mode_rejected(self):
        here=Path(__file__).parent
        new=(here/'ops/opt/golden-ops-v1/baseline.json').read_bytes()
        old=b'{"reviewed":"r43-r46-baseline"}\n'
        pin={hashlib.sha256(old).hexdigest()}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'baseline.json'; p.write_bytes(b'foreign'); p.chmod(0o644)
            with self.assertRaises(g.Stop):
                final_ops.exact_file(p,new,0o644,previous_sha256=pin)
            self.assertEqual(p.read_bytes(),b'foreign')
            p.write_bytes(old); p.chmod(0o666)
            with self.assertRaises((g.Stop,ValueError)):  # safeio rejects writable first
                final_ops.exact_file(p,new,0o644,previous_sha256=pin)
            self.assertEqual(p.read_bytes(),old)
    def test_install_passes_baseline_pin_only_for_baseline(self):
        sample={'profile':'1','distribution':'golden-max-r4-clean',
            'rehearsal_release':'1.4','machine':'m','user':'ubuntu','wan':'ens3',
            'endpoint':'192.0.2.97','done':list(g.STEPS),
            'status':'client-confirmed','dns_policy_v12':True}
        calls=[]
        def fake_exact(path,data,mode,previous=None,previous_sha256=()):
            calls.append((Path(path).name,set(previous_sha256))); return False
        with patch.object(final_ops,'get',side_effect=[dict(sample),{'version':'1.4'}]),\
             patch.object(final_ops,'ensure_dir'),patch.object(final_ops,'mkdir'),\
             patch.object(final_ops,'exact_file',side_effect=fake_exact),\
             patch.object(final_ops,'read',return_value=b'x'),\
             patch.object(final_ops,'SOURCE',Path('ops').resolve()),\
             patch.object(Path,'read_text',return_value='m'),\
             patch.object(final_ops,'svc'):
            final_ops.install(dict(sample))
        pins=dict(calls)
        self.assertEqual(pins['baseline.json'],{OLD_BASELINE_SHA})
        for name,pin in pins.items():
            if name!='baseline.json': self.assertEqual(pin,set(),name)

class R47TransitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.app=root/'app'; self.state=root/'state'
        self.here=root/'here'
        for rel,data in {**NEW,**OTHER}.items():
            p=self.here/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        for rel,data in {**OLD,**OTHER}.items():
            p=self.app/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        self.state.mkdir()
        self.cp={'profile':'1','distribution':'golden-max-r4-clean',
            'rehearsal_release':'1.4','machine':'m','user':'ubuntu','wan':'ens3',
            'endpoint':'192.0.2.97','done':list(g.STEPS),
            'status':'client-confirmed','dns_policy_v12':True}
        (self.state/'state.json').write_text(json.dumps(self.cp))
        (self.state/'keys').mkdir(); (self.state/'keys/client-7').write_text('sentinel-key')
        (self.state/'clients').mkdir()
        (self.state/'clients/HOME+.conf').write_text('sentinel-profile')
        self.hashes={rel:hashlib.sha256(d).hexdigest() for rel,d in OLD.items()}
    def patches(self):
        return patch.multiple(g,APP=self.app,STATE=self.state,HERE=self.here,
            PROGRAM_TRANSITIONS={'R4.7':self.hashes})
    def assert_preserved(self):
        self.assertEqual((self.state/'keys/client-7').read_text(),'sentinel-key')
        self.assertEqual((self.state/'clients/HOME+.conf').read_text(),'sentinel-profile')
        self.assertEqual(json.loads((self.state/'state.json').read_text()),self.cp)
    def test_transition_constants_match_live_r47(self):
        self.assertEqual(g.R47_PROGRAM_SHA256,LIVE_R47)
        self.assertEqual(g.PROGRAM_TRANSITIONS['R4.7'],LIVE_R47)
        # Direct R4.5/R4.6 -> R4.8 must include final_ops in differing set.
        self.assertEqual(g.R46_PROGRAM_SHA256['final_ops.py'],LIVE_R47['final_ops.py'])
        self.assertEqual(g.R45_WGONLY_PROGRAM_SHA256['final_ops.py'],LIVE_R47['final_ops.py'])
    def test_r47_to_r48_transition_and_rerun(self):
        with self.patches(): g.install_programs(dict(self.cp))
        for rel,data in NEW.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
        with self.patches(): g.install_programs(dict(self.cp))
        self.assert_preserved()
    def test_foreign_hash_rejected(self):
        (self.app/'final_ops.py').write_bytes(b'foreign')
        with self.patches(),self.assertRaises(g.Stop): g.install_programs(dict(self.cp))
        self.assertEqual((self.app/'installer.py').read_bytes(),OLD['installer.py'])
        self.assertEqual((self.app/'final_ops.py').read_bytes(),b'foreign')
        self.assert_preserved()
    def test_interrupted_transaction_rolls_back(self):
        real=g.atomic_bytes; replaced=[]
        def fail_second(path,data,mode=0o600,replace=True):
            path=Path(path)
            if self.app in path.parents and path.relative_to(self.app).as_posix() in OLD:
                replaced.append(path)
                if len(replaced)==2: raise OSError('simulated interruption')
            return real(path,data,mode,replace)
        with self.patches(),patch.object(g,'atomic_bytes',side_effect=fail_second),\
                self.assertRaises(OSError):
            g.install_programs(dict(self.cp))
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
    def test_run_lock_held_stops_safely(self):
        lock=open(self.state/'run.lock','a+'); self.addCleanup(lock.close)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with self.patches(),self.assertRaisesRegex(g.Stop,'Installer is already running'):
            g.install_programs(dict(self.cp))
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
    def test_wgonly_reboot_utf8_pins_retained(self):
        self.assertNotIn('nss-lookup',g.WG_UNIT)
        self.assertIn('After=golden-clean-firewall.service wg-quick@wg0.service',g.PIHOLE_DROPIN)
        self.assertEqual(g.utf8_env({})['LC_ALL'],'C.UTF-8')
        fw=Path('firewall.sh').read_text()
        self.assertIn('-i wg0 -s 10.66.66.0/24 -d 10.66.66.1 -p tcp --dport 8888 -j ACCEPT',fw)

if __name__=='__main__': unittest.main(verbosity=2)
