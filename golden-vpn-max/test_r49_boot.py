"""Static service ordering + offline systemd engine checks (no service starts)."""
import ast
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

import installer as g


class BootPreflight(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.marker=self.root/'migration-done.json'
        self.done={'done':['wireguard','dns','golden']}
        self.calls=[]
        self.foreign=''
        self.wg=self.root/'wg-quick@wg0.service'

    def execute(self,*a):
        self.calls.append(a)
        return self.foreign if a[:2]==('show','wg-quick@wg0.service') else ''

    def apply(self):
        g.ensure_boot_units(self.done,self.root,self.execute,marker=self.marker)

    def test_foreign_last_destination_rejected_before_first_write(self):
        bad=self.root/'pihole-FTL.service.d/golden-clean.conf'
        bad.parent.mkdir()
        bad.write_text('Foreign unit\n')
        with self.assertRaises(g.Stop): self.apply()
        self.assertFalse(self.wg.exists())
        self.assertEqual(self.calls,[])

    def test_symlink_parent_or_broad_permissions_rejected_without_writes(self):
        path=self.root/'pihole-FTL.service.d'
        path.symlink_to(self.root/'does-not-exist',target_is_directory=True)
        with self.assertRaises(g.Stop): self.apply()
        self.assertFalse(self.wg.exists())
        path.unlink()
        path.mkdir(mode=0o700)
        path.chmod(0o777)
        with self.assertRaises(g.Stop): self.apply()
        self.assertFalse(self.wg.exists())

    def test_foreign_effective_drop_in_rejected_before_writes(self):
        self.foreign='/run/systemd/system/wg-quick@wg0.service.d/override.conf'
        with self.assertRaises(g.Stop): self.apply()
        self.assertFalse(self.wg.exists())
        self.assertTrue(all(a[0]=='show' for a in self.calls))

    def test_no_broker_start_before_migration_and_approved_rerun_idempotent(self):
        self.apply()
        self.assertNotIn(('start','golden-max-broker.service'),self.calls)
        self.assertNotIn(('start','golden-clean-dashboard.service'),self.calls)
        before=self.wg.stat()
        self.marker.write_text('{"version":"1.4"}')
        self.calls.clear()
        self.apply()
        self.assertIn(('start','golden-max-broker.service'),self.calls)
        self.assertIn(('start','golden-clean-dashboard.service'),self.calls)
        now=self.wg.stat()
        self.assertEqual((before.st_ino,before.st_mtime_ns),(now.st_ino,now.st_mtime_ns))
        self.assertEqual(stat.S_IMODE(now.st_mode),0o644)

    def test_invalid_migration_marker_prevents_mutation(self):
        self.marker.write_text('{"version":"alien"}')
        with self.assertRaises(g.Stop): self.apply()
        self.assertFalse(self.wg.exists())
        self.assertEqual(self.calls,[])


def unit_source():
    """Only ordering from vendor stand-ins; actual product directives from code."""
    root=Path(__file__).resolve().parent
    found={}
    for f in ('installer.py','max/migration.py'):
        for n in ast.parse((root/f).read_bytes()).body:
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name):
                try: found[n.targets[0].id]=ast.literal_eval(n.value)
                except (ValueError,TypeError): pass
            if isinstance(n,ast.FunctionDef) and n.name in {'stage_guard','stage_backup'}:
                for x in ast.walk(n):
                    if isinstance(x,ast.Call) and getattr(x.func,'id','')=='install_service':
                        found[ast.literal_eval(x.args[0])]=ast.literal_eval(x.args[1])
    product={
        'wg-quick@wg0.service':g.WG_UNIT,
        'wg-quick@wg0.service.d/golden-clean.conf':g.WG_DROPIN,
        'pihole-FTL.service.d/golden-clean.conf':g.PIHOLE_DROPIN,
        'golden-clean-firewall.service':found['golden-clean-firewall.service'],
        'golden-clean-dashboard.service':found['DASH_NEW'],
        'golden-max-broker.service':found['BROKER_NEW'],
        'golden-clean-agent.service':found['AGENT_NEW'],
        'golden-clean-agent.timer':found['AGENT_TIMER'],
        'golden-clean-backup.service':found['BACK_NEW'],
        'golden-clean-backup.timer':found['golden-clean-backup.timer'],
    }
    product['pihole-FTL.service']=('[Unit]\nDescription=Pi-hole ordering fixture\n'
        'Wants=network-online.target nss-lookup.target\nAfter=network-online.target\n'
        'Before=nss-lookup.target\n[Service]\nType=simple\nExecStart=/bin/true\n'
        '[Install]\nWantedBy=multi-user.target\n')
    product['unbound.service']=('[Unit]\nDescription=Unbound ordering fixture\n'
        'Wants=nss-lookup.target\nAfter=network.target\nBefore=nss-lookup.target\n'
        '[Service]\nType=simple\nExecStart=/bin/true\n[Install]\nWantedBy=multi-user.target\n')
    return product


class VerifySystemd(unittest.TestCase):
    def verify_case(self,prior=False,foreign=False):
        with tempfile.TemporaryDirectory(prefix='golden-boot-') as td:
            fixture=Path(td)
            userrun=fixture/'run'
            userrun.mkdir(mode=0o700)
            source=unit_source()
            for name,data in source.items():
                p=fixture/name
                p.parent.mkdir(exist_ok=True)
                if isinstance(data,bytes): data=data.decode()
                # Exact product ordering and dependency clauses; only replace
                # executables not necessarily present in the test environment.
                data=re.sub(r'(?m)^Exec(Start|Stop)=.*$',r'Exec\1=/bin/true',data)
                if prior and name=='wg-quick@wg0.service':
                    data=data.replace(
                        'After=network-online.target','After=nss-lookup.target network-online.target'
                    ).replace('Wants=network-online.target','Wants=network-online.target nss-lookup.target')
                p.write_text(data)
            if foreign:
                (fixture/'wg-quick@wg0.service.d/99-local.conf').write_text(
                    '[Unit]\nAfter=nss-lookup.target\nWants=nss-lookup.target\n')
            for n in ('network.target','network-online.target','nss-lookup.target','multi-user.target',
                      'timers.target','sockets.target','default.target','basic.target','sysinit.target',
                      'shutdown.target','paths.target','umount.target'):
                (fixture/n).write_text('[Unit]\nDescription=Ordering fixture\nDefaultDependencies=no\n')
            multi=fixture/'multi-user.target.wants';multi.mkdir()
            timers=fixture/'timers.target.wants';timers.mkdir()
            for name in ('pihole-FTL.service','unbound.service','wg-quick@wg0.service',
                         'golden-clean-firewall.service','golden-clean-dashboard.service','golden-max-broker.service',
                         'golden-clean-agent.timer','golden-clean-backup.timer'):
                d=timers if name.endswith('.timer') else multi
                (d/name).symlink_to(fixture/name)
            analyze=shutil.which('systemd-analyze')
            self.assertIsNotNone(analyze,'systemd-analyze is required for the ordering test')
            args=['verify','--man=no',str(fixture/'golden-clean-dashboard.service'),
                  'multi-user.target','timers.target','pihole-FTL.service','unbound.service',
                  'golden-clean-agent.service','golden-clean-backup.service']
            env={**os.environ,'HOME':str(fixture),'SYSTEMD_UNIT_PATH':str(fixture),'XDG_RUNTIME_DIR':str(userrun),'LC_ALL':'C'}
            bubble=shutil.which('bwrap')
            options=['--unshare-user','--uid','0','--gid','0','--ro-bind','/','/','--tmpfs','/run','--bind','/tmp','/tmp']
            # No service executes under verify. First prefer a real system
            # manager's dependency rules in a private namespace; only fall
            # back to the same graph with user-manager parsing if isolated
            # system mode cannot be provisioned by this environment.
            namespace=(bubble is not None and subprocess.run([bubble,*options,'/bin/true'],
                       env=env,capture_output=True,timeout=10).returncode==0)
            cmd=([bubble,*options,analyze] if namespace else [analyze,'--user'])+args
            r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=20)
            transcript=r.stdout+r.stderr
            mode='system/private-namespace' if namespace else 'user/fixture'
            case='old-nss' if prior else 'foreign-drop-in' if foreign else 'final'
            print(f'\n[boot verify {case}; {mode}] exit={r.returncode}\n{transcript}',end='')
            if prior or foreign:
                self.assertNotEqual(r.returncode,0,transcript)
                self.assertIn('ordering cycle',transcript.lower())
                self.assertIn('nss-lookup.target',transcript)
            else:
                self.assertEqual(r.returncode,0,transcript)
                self.assertNotIn('ordering cycle',transcript.lower())

    def test_plan_and_vendor_fixture_is_acyclic(self):
        self.verify_case()

    def test_original_cycle_detected(self):
        self.verify_case(prior=True)

    def test_effective_foreign_drop_in_can_reintroduce_cycle(self):
        self.verify_case(foreign=True)
