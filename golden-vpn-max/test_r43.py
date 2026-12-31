"""R4.1 checkpoint resume regressions; synthetic files only, no host writes."""
import fcntl, hashlib, json, os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g
from test_clean_adlists import fixture_refresh

OLD={rel:('old-'+rel).encode() for rel in g.PROGRAM_TRANSACTION}
NEW={rel:('new-'+rel).encode() for rel in g.PROGRAM_TRANSACTION}
OTHER={'max/app.py':b'same app','ops/tool.py':b'same ops','firewall.sh':b'same firewall'}

class ResumeR41Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.app=root/'app'; self.state=root/'state'; self.here=root/'here'
        for rel,data in {**NEW,**OTHER}.items():
            p=self.here/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        for rel,data in {**OLD,**OTHER}.items():
            p=self.app/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
        self.state.mkdir()
        (self.state/'state.json').write_text(json.dumps({'done':['packages','guard','unbound','pihole','wireguard'],'endpoint':'192.0.2.97'}))
        (self.state/'keys').mkdir(); (self.state/'keys/client-7').write_text('sentinel-key')
        (self.state/'clients').mkdir(); (self.state/'clients/HOME+.conf').write_text('sentinel-profile')
        self.hashes={rel:hashlib.sha256(data).hexdigest() for rel,data in OLD.items()}
    def patches(self):
        return patch.multiple(g,APP=self.app,STATE=self.state,HERE=self.here,
            PREVIOUS_INSTALLER_SHA=self.hashes['installer.py'],R41_PROGRAM_SHA256=self.hashes,
            PROGRAM_TRANSITIONS={'R4.1':self.hashes,'R4.3':{}})
    def assert_old(self):
        for rel,data in OLD.items(): self.assertEqual((self.app/rel).read_bytes(),data)
    def assert_new(self):
        for rel,data in NEW.items(): self.assertEqual((self.app/rel).read_bytes(),data)
    def assert_preserved(self):
        self.assertEqual((self.state/'keys/client-7').read_text(),'sentinel-key')
        self.assertEqual((self.state/'clients/HOME+.conf').read_text(),'sentinel-profile')
        self.assertIn('192.0.2.97',(self.state/'state.json').read_text())
    def test_resume_r41_through_dns_stage(self):
        journal_modes=[]
        real_atomic=g.atomic_bytes
        def observe(path,data,mode=0o600,replace=True):
            if Path(path).name=='journal.json':
                journal_modes.append((Path(path).parent.stat().st_mode&0o777,mode))
            return real_atomic(path,data,mode,replace)
        state=json.loads((self.state/'state.json').read_text())
        with self.patches(),patch.object(g,'atomic_bytes',side_effect=observe):
            g.install_programs(state)
        self.assert_new(); self.assert_preserved(); self.assertEqual(journal_modes[0],(0o700,0o600))
        self.assertFalse((self.state/'program-upgrade-journal').exists())
        seen=[]
        def execute(args,**kw):
            if args[0]=='pihole': seen.append(args)
            return subprocess.CompletedProcess(args,0,'93.184.216.34\n')
        with patch.object(g.subprocess,'run',side_effect=execute),patch.object(g,'unit'),patch.object(g.blocklists,'refresh',side_effect=fixture_refresh),patch.object(g,'seed_default_adlists'),patch.object(g,'verify_default_adlists',return_value=True),patch.object(g,'apply_dns_policy'):
            g.stage_dns(state)
        self.assertEqual(seen,[['pihole','-g']]); self.assertTrue(state['dns_policy_v12'])
    def test_foreign_hash_blocked(self):
        (self.app/'installer.py').write_bytes(b'foreign')
        with self.patches(),self.assertRaises(g.Stop): g.install_programs({})
        self.assertEqual((self.app/'installer.py').read_bytes(),b'foreign')
        for rel in g.PROGRAM_TRANSACTION[1:]:
            self.assertEqual((self.app/rel).read_bytes(),OLD[rel])
        self.assert_preserved()
    def test_interrupted_transaction_rolls_back_all_four(self):
        real_atomic=g.atomic_bytes; replaced=[]
        def fail_second(path,data,mode=0o600,replace=True):
            path=Path(path)
            if self.app in path.parents and path.relative_to(self.app).as_posix() in g.PROGRAM_TRANSACTION:
                replaced.append(path)
                if len(replaced)==2: raise OSError('simulated interruption')
            return real_atomic(path,data,mode,replace)
        with self.patches(),patch.object(g,'atomic_bytes',side_effect=fail_second),self.assertRaises(OSError):
            g.install_programs({})
        self.assert_old(); self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())
    def test_journal_recovery_after_process_interruption(self):
        journal=self.state/'program-upgrade-journal'; journal.mkdir(mode=0o700)
        entries=[]
        for i,rel in enumerate(g.PROGRAM_TRANSACTION):
            (journal/f'{i}.bak').write_bytes(OLD[rel])
            (journal/f'{i}.bak').chmod(0o600)
            entries.append({'path':rel,'backup':f'{i}.bak','mode':0o600 if rel.startswith('ops/') else 0o644,
                            'old_sha256':self.hashes[rel],'new_sha256':hashlib.sha256(NEW[rel]).hexdigest()})
        (journal/'journal.json').write_text(json.dumps({'from':'R4.1','to':'R4.3','phase':'committing','files':entries}))
        (journal/'journal.json').chmod(0o600)
        (self.app/'installer.py').write_bytes(NEW['installer.py'])
        (self.app/'services.py').write_bytes(NEW['services.py'])
        with self.patches(): g.install_programs({})
        self.assert_new(); self.assert_preserved()
        self.assertFalse(journal.exists())
    def test_run_lock_held_stops_safely(self):
        lock=open(self.state/'run.lock','a+'); self.addCleanup(lock.close)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with self.patches(),self.assertRaisesRegex(g.Stop,'Installer is already running'):
            g.install_programs({})
        self.assert_old(); self.assert_preserved()
        self.assertFalse((self.state/'program-upgrade-journal').exists())

if __name__=='__main__': unittest.main(verbosity=2)
