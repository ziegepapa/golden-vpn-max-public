"""R4.6 regressions: UTF-8 tmux locale + exact R4.5 transition.

Live evidence: Vietnamese installer text rendered as underscores in tmux
despite LANG/LC_ALL=C.UTF-8 passed to install.sh, because the bootstrap
forced LC_ALL=C for the tmux client/session. Synthetic fixtures only.
"""
import fcntl, hashlib, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g

R45={'installer.py':'cbb9181abf150c51c5d3c771eefc083ffd0e2613eec652ac442cd967d13f3efc',
     'final_ops.py':'d705552b1bee1d5141a967f7dbe149d456660e50ffd01090d6ff5607a84bc25f'}
OLD={'installer.py':b'r45-installer','final_ops.py':b'r45-final-ops'}
NEW={'installer.py':b'r46-installer','final_ops.py':b'r46-final-ops'}
OTHER={'services.py':b'same services','firewall.sh':b'same firewall',
       'max/migration.py':b'same migration','ops/tool.py':b'same ops'}

class Utf8LocaleTests(unittest.TestCase):
    def test_utf8_env_forces_utf8_and_safe_path(self):
        env=g.utf8_env({'LANG':'C','LC_ALL':'C','PATH':'/tmp/evil','KEEP':'1'})
        self.assertEqual(env['LANG'],'C.UTF-8')
        self.assertEqual(env['LC_ALL'],'C.UTF-8')
        self.assertEqual(env['PYTHONUTF8'],'1')
        self.assertEqual(env['PATH'],g.SAFE_PATH)
        self.assertEqual(env['KEEP'],'1')
    def test_tmux_command_forces_utf8_client_session_and_pane(self):
        cmd=g.tmux_installer_command()
        self.assertEqual(cmd[:2],['tmux','-u'])
        for item in ('LANG=C.UTF-8','LC_ALL=C.UTF-8','PYTHONUTF8=1'):
            self.assertIn(item,cmd)
        pane=cmd[-1]
        for item in ('LANG=C.UTF-8','LC_ALL=C.UTF-8','PYTHONUTF8=1',
                     '/usr/bin/python3 -I /opt/golden-clean/installer.py'):
            self.assertIn(item,pane)
        self.assertNotIn('LC_ALL=C ',pane+' ')
    def test_install_sh_and_stage_bundle_export_utf8(self):
        here=Path(__file__).parent
        self.assertIn('export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUTF8=1',
                      (here/'install.sh').read_text())
        stage=(here/'stage_bundle.py').read_text()
        self.assertIn("LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONUTF8='1'",stage)
        # install.sh pin must match the shipped stage_bundle.py bytes.
        digest=hashlib.sha256((here/'stage_bundle.py').read_bytes()).hexdigest()
        self.assertIn(digest,(here/'install.sh').read_text())
    def test_internal_run_keeps_c_locale_for_parsing(self):
        # run() output parsing stays deterministic; only user-facing
        # tmux/installer processes get UTF-8.
        seen={}
        class P: returncode=0; stdout='ok\n'
        def fake(*a,**k): seen.update(k); return P()
        with patch.object(g.subprocess,'run',side_effect=fake):
            self.assertEqual(g.run(['true']),'ok')
        self.assertEqual(seen['env']['LC_ALL'],'C')
        self.assertEqual(seen['env']['PATH'],g.SAFE_PATH)

class R45TransitionTests(unittest.TestCase):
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
            PROGRAM_TRANSITIONS={'R4.5':self.hashes})
    def assert_preserved(self):
        self.assertEqual((self.state/'keys/client-7').read_text(),'sentinel-key')
        self.assertEqual((self.state/'clients/HOME+.conf').read_text(),'sentinel-profile')
        self.assertEqual(json.loads((self.state/'state.json').read_text()),self.cp)
    def test_transition_constants_match_r45(self):
        self.assertEqual(g.R45_PROGRAM_SHA256,R45)
    def test_r45_to_r46_transition_and_rerun(self):
        with self.patches(): g.install_programs(dict(self.cp))
        for rel,data in NEW.items(): self.assertEqual((self.app/rel).read_bytes(),data)
        self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
        with self.patches(): g.install_programs(dict(self.cp))
        self.assert_preserved()
    def test_foreign_hash_rejected(self):
        (self.app/'installer.py').write_bytes(b'foreign')
        with self.patches(),self.assertRaises(g.Stop): g.install_programs(dict(self.cp))
        self.assertEqual((self.app/'installer.py').read_bytes(),b'foreign')
        self.assertEqual((self.app/'final_ops.py').read_bytes(),OLD['final_ops.py'])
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

if __name__=='__main__': unittest.main(verbosity=2)
