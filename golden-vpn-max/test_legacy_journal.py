"""Private fixtures: no service commands or system filesystem access."""
import json,os,stat,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import installer as g

class HardenedLegacyJournal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.state=root/'state'; self.state.mkdir()
        self.app=root/'app'; self.app.mkdir()
        self.here=root/'same-release'; self.here.mkdir()
        self.journal=self.state/'program-upgrade-journal'; self.journal.mkdir(0o700)
        self.paths=['installer.py','final_ops.py']
        self.old={p:('old:'+p).encode() for p in self.paths}
        self.new={p:('new:'+p).encode() for p in self.paths}
        self.foreign=b'not the verified prior package'
        self.meta={'from':'R4.7','to':'R4.8','phase':'committing','files':[]}
        for n,p in enumerate(self.paths):
            (self.app/p).write_bytes(self.new[p]); (self.app/p).chmod(0o644)
            (self.here/p).write_bytes(self.new[p]); (self.here/p).chmod(0o644)
            b=self.journal/f'{n}.bak'; b.write_bytes(self.old[p]); b.chmod(0o600)
            self.meta['files'].append(dict(path=p,backup=b.name,mode=0o644,old_mode=0o600,
                                          old_sha256=g._sha256(self.old[p]),new_sha256=g._sha256(self.new[p])))
        self.patch=patch.multiple(g,APP=self.app,STATE=self.state,HERE=self.here,
             PROGRAM_TRANSITIONS={'R4.7':{p:g._sha256(self.old[p]) for p in self.paths}})
        self.patch.start(); self.addCleanup(self.patch.stop)
    def write_meta(self):
        p=self.journal/'journal.json'
        p.write_text(json.dumps(self.meta)); p.chmod(0o600)
    def assert_no_change(self):
        for p in self.paths:
            self.assertEqual((self.app/p).read_bytes(),self.new[p])
            self.assertEqual(stat.S_IMODE((self.app/p).stat().st_mode),0o644)
        self.assertTrue(self.journal.exists())
    def denied(self):
        with patch.object(g,'atomic_bytes') as write, self.assertRaises(g.Stop):
            g._recover_program_transaction()
        write.assert_not_called()
        self.assert_no_change()
    def test_incomplete_journal_rejected_before_first_write(self):
        self.meta['files'].pop(); self.write_meta(); self.denied()
    def test_duplicate_path_rejected_before_first_write(self):
        self.meta['files'][1]['path']=self.paths[0]; self.write_meta(); self.denied()
    def test_self_declared_old_hash_is_not_a_pin(self):
        data=self.foreign; (self.journal/'1.bak').write_bytes(data)
        self.meta['files'][1]['old_sha256']=g._sha256(data)
        self.write_meta(); self.denied()
    def test_self_declared_new_hash_is_not_a_pin(self):
        self.meta['files'][1]['new_sha256']=g._sha256(self.foreign)
        self.write_meta(); self.denied()
    def test_group_readable_journal_never_restores(self):
        self.write_meta(); self.journal.chmod(0o750); self.denied()
    def test_foreign_journal_owner_never_restores(self):
        self.write_meta()
        with patch.object(g.os,'geteuid',return_value=os.geteuid()+1):
            self.denied()
    def test_group_readable_backup_never_restores(self):
        self.write_meta(); (self.journal/'1.bak').chmod(0o640); self.denied()
    def test_hardlinked_backup_never_restores(self):
        self.write_meta()
        os.link(self.journal/'1.bak',self.journal.parent/'link')
        self.denied()
    def test_symlinked_destination_never_restores(self):
        self.write_meta()
        f=self.app/self.paths[1]; f.unlink(); f.symlink_to(self.here/self.paths[1])
        self.denied()
    def test_foreign_mode_never_applied(self):
        self.meta['files'][1]['old_mode']=0o4755
        self.write_meta(); self.denied()
    def test_actual_rollback_restores_both_bytes_and_modes(self):
        self.write_meta()
        g._recover_program_transaction()
        self.assertFalse(self.journal.exists())
        for p in self.paths:
            self.assertEqual((self.app/p).read_bytes(),self.old[p])
            self.assertEqual(stat.S_IMODE((self.app/p).stat().st_mode),0o600)
    def test_interrupted_cleanup_after_rollback_is_safe(self):
        self.write_meta()
        p=self.app/self.paths[0]; p.write_bytes(self.old[self.paths[0]]);p.chmod(0o600)
        (self.journal/'0.bak').unlink()
        g._recover_program_transaction()
        self.assertFalse(self.journal.exists())
        for p in self.paths:
            self.assertEqual((self.app/p).read_bytes(),self.old[p])
    def test_committed_receipt_does_not_restore(self):
        self.meta['phase']='committed'; self.write_meta(); (self.journal/'0.bak').unlink()
        g._recover_program_transaction()
        self.assertFalse(self.journal.exists())
        for p in self.paths:
            self.assertEqual((self.app/p).read_bytes(),self.new[p])
