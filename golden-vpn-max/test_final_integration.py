"""Fresh release assembly and dependency-boundaries, never starts host services."""
import importlib, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer
import test_max
import migration
import final_ops
from build_fingerprint import fingerprints

class Integrations(unittest.TestCase):
    def test_installer_agent_timer_pins_match_exact_units(self):
        with patch.object(installer,'install_service') as install, patch.object(installer,'svc'), patch.object(Path,'mkdir'), patch.object(Path,'chmod'):
            installer.stage_golden({})
        units={c.args[0]:c.args[1].encode() for c in install.call_args_list}
        self.assertEqual(units['golden-clean-agent.service'],migration.AGENT_OLD)
        self.assertEqual(units['golden-clean-agent.timer'],migration.AGENT_TIMER)
        self.assertEqual(units[migration.DASH],migration.DASH_OLD)
        with patch.object(installer,'install_service') as install, patch.object(installer,'svc'):
            installer.stage_backup({})
        units={c.args[0]:c.args[1].encode() for c in install.call_args_list}
        self.assertEqual(units[migration.BACK],migration.BACK_OLD)
        import hashlib
        self.assertEqual(hashlib.sha256(units[migration.TIMER]).hexdigest(),fingerprints()['units'][migration.TIMER])

    def test_manifest_matches_fresh_app_and_ops(self):
        pins=json.loads(Path('ops/opt/golden-ops-v1/baseline.json').read_text())
        self.assertEqual(pins,fingerprints())
        self.assertEqual(pins['app']['static/golden-final.css'],'5b7ddd019d097c09812f942fcaba54f88ffaa3d67e1062e53cd3c21fbe213f1c')
        self.assertEqual(pins['app']['static/golden-final.js'],'676c0f886a93a1495d13f5edf4221cb58ec26aeac84ec7fee0c6f6cf06a716b4')

    def test_no_legacy_bot_enabled_even_if_requested(self):
        with patch.object(installer,'svc') as calls:
            installer.stage_telegram({'profile':'1'})
            with self.assertRaises(installer.Stop): installer.stage_telegram({'profile':'2'})
            calls.assert_not_called()

    def test_companion_rejects_non_release_checkpoint_before_write(self):
        with patch.object(final_ops,'get',return_value={}),patch.object(final_ops,'ensure_dir') as mkdir:
            with self.assertRaises(installer.Stop): final_ops.install({})
            mkdir.assert_not_called()

    def test_fresh_ops_installs_only_its_units_without_bot_start(self):
        sample={'profile':'1','distribution':'golden-max-r4-clean','machine':'test-machine','done':list(installer.STEPS)}
        with patch.object(final_ops,'get',side_effect=[sample,{'version':'1.4'}]),patch.object(final_ops,'ensure_dir'),patch.object(final_ops,'mkdir'),patch.object(final_ops,'exact_file') as write,patch.object(final_ops,'read',return_value=b'fixture'),patch.object(final_ops,'SOURCE',Path('ops').resolve()),patch.object(Path,'read_text',return_value='test-machine'),patch.object(final_ops,'svc') as svc:
            final_ops.install(sample)
        cmds=[c.args for c in svc.call_args_list]
        self.assertEqual(cmds,[('daemon-reload',),('enable','--now',final_ops.TIMER),('start',final_ops.AGENT.name),('is-active',final_ops.TIMER)])
        self.assertEqual(sum(c.args[0]==Path('/usr/local/bin/golden') and c.args[2]==0o755 for c in write.call_args_list),1)

    def test_refuse_foreign_files_and_symlinks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/'service'; p.write_bytes(b'other')
            with self.assertRaises(installer.Stop): final_ops.exact_file(p,b'new',0o644,b'old')
            self.assertEqual(p.read_bytes(),b'other')
            p.unlink(); p.symlink_to(root/'not-a-file')
            with self.assertRaises(OSError): final_ops.exact_file(p,b'new',0o644,b'old')
            self.assertTrue(p.is_symlink())

    def test_manifest_notices_unlisted_extra_and_rejects_symlink(self):
        from pack_manifest import manifest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'normal.txt').write_text('known')
            original=manifest(root)
            (root/'SHA256SUMS').write_text(original)
            self.assertEqual(original,manifest(root))
            extra=root/'extra.py'
            extra.write_text('# Extra file')
            self.assertNotEqual(original,manifest(root))
            extra.unlink()
            extra.symlink_to(root/'normal.txt')
            with self.assertRaises(ValueError): manifest(root)
