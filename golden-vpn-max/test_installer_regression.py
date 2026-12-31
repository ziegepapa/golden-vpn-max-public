"""Offline regressions: no system DNS, package or service writes."""
import os, re, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import installer as g
from test_clean_adlists import fixture_refresh
import services

class InstallerRegression(unittest.TestCase):
    def test_launcher_path_and_dns_stage(self):
        path=re.search(r'^export PATH=(.*)$',Path('install.sh').read_text(),re.M)[1]
        self.assertEqual(path,g.SAFE_PATH)
        seen=[]
        def execute(args,**kw):
            self.assertEqual(kw['env']['PATH'],path)
            if args[0]=='pihole':
                self.assertIn('/usr/local/bin',path.split(':'))
                self.assertEqual(args,['pihole','-g']); seen.append('/usr/local/bin/pihole')
            return subprocess.CompletedProcess(args,0,'93.184.216.34\n')
        s={}
        with patch.dict(os.environ,PATH=path),patch.object(g.subprocess,'run',side_effect=execute),patch.object(g,'unit'),patch.object(g.blocklists,'refresh',side_effect=fixture_refresh),patch.object(g,'seed_default_adlists'),patch.object(g,'verify_default_adlists',return_value=True),patch.object(g,'apply_dns_policy') as policy:
            g.stage_dns(s)
        self.assertEqual(seen,['/usr/local/bin/pihole']); self.assertTrue(s['dns_policy_v12']); policy.assert_called_once()
    def test_apt_signed_metadata_failure_stops_before_install(self):
        with patch.object(g,'run',return_value=None) as execute,self.assertRaisesRegex(g.Stop,'signed metadata'):
            g.apt('synthetic-package')
        self.assertEqual(execute.call_count,1)
        self.assertIn('APT::Update::Error-Mode=any',execute.call_args.args[0])
    def test_apt_signed_metadata_then_install_with_retry(self):
        with patch.object(g,'run',return_value='') as execute:g.apt('synthetic-package')
        self.assertEqual(execute.call_count,2)
        self.assertIn('Acquire::Retries=3',execute.call_args.args[0])
        self.assertIn('install',execute.call_args.args[0])
    def test_missing_and_timeout(self):
        with patch.dict(os.environ,GOLDEN_LANGUAGE='vi'), self.assertRaisesRegex(g.Stop,'Thiếu lệnh: golden-nonexistent-command'):
            g.run(['golden-nonexistent-command'])
        with patch.dict(os.environ,GOLDEN_LANGUAGE='vi'), self.assertRaisesRegex(g.Stop,'quá thời gian'):
            g.run(['/bin/sleep','1'],timeout=.01)
    def test_anchor_missing_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'unbound/root.key'
            def anchor(args,**kw):
                self.assertEqual(args[:2],['unbound-anchor','-a']); Path(args[2]).write_text('synthetic trust anchor fixture')
            with patch.object(g.pwd,'getpwnam',return_value=SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())),patch.object(g,'run',side_effect=anchor) as execute:
                g.prepare_unbound_anchor(root); g.prepare_unbound_anchor(root)
                self.assertEqual(execute.call_count,1)
            self.assertEqual(root.stat().st_mode&0o777,0o644); self.assertEqual(root.stat().st_uid,os.getuid()); self.assertEqual(root.stat().st_gid,os.getgid())
    def test_anchor_failure(self):
        with tempfile.TemporaryDirectory() as d,patch.object(g.pwd,'getpwnam',return_value=SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())),patch.object(g,'run',return_value=None):
            with self.assertRaisesRegex(g.Stop,'root.key'): g.prepare_unbound_anchor(Path(d)/'root.key')
    def test_services_safe_path(self):
        with patch.object(services.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'ok')) as execute:
            self.assertEqual(services.cmd('dig'),'ok'); self.assertEqual(execute.call_args.kwargs['env']['PATH'],g.SAFE_PATH)
