"""Synthetic filesystem and services; no root commands, no external traffic."""
import json, os, sys, tempfile, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'max'))
import installer as g
import migration
import deployed_upgrade as tr

class Deployed(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.tmp=Path(temp.name)
        stack=ExitStack();self.addCleanup(stack.close)
        self.app,self.live,self.ops,self.root,self.state,self.src=(self.tmp/n for n in ('staged','live','ops','root','state','source'))
        for p in (self.app,self.live,self.ops,self.root,self.state,self.src):p.mkdir(mode=0o700)
        cli=self.tmp/'golden'
        for name,val in [('CLI',cli),('LIVE',self.live),('OPS',self.ops),('ROOT',self.root)]:stack.enter_context(patch.object(tr,name,val))
        for name in ('check_state','verify_units','verify_boot_units','verify_owner_policy'):stack.enter_context(patch.object(tr,name))
        self.probe=stack.enter_context(patch.object(tr,'health_probe'))
        self.protected=stack.enter_context(patch.object(tr,'protected_snapshot',return_value={'config':'fixture-hash'}))
        self.s={'machine':'fixture-machine','status':'client-confirmed','wan':'ens3'}
        self.file(self.root/'migration.lock',b'',0o600)
        self.file(self.state/'state.json',json.dumps(self.s).encode(),0o600)
        self.file(self.state/'keys/client-7',b'synthetic',0o600)
        self.file(self.state/'clients/HOME+.conf',b'fixture profile',0o600)
        self.file(self.app/'wan',b'ens3\n',0o600)
        self.file(cli,b'golden-command',0o755)
        self.stage_old={'installer.py':b'r47','services.py':b'services','firewall.sh':b'firewall','final_ops.py':b'old ops installer',
                        'ops/opt/golden-ops-v1/baseline.json':b'new manifest from R4.7','ops/usr/local/bin/golden':b'golden-command',
                        'max/broker.py':b'broker r47'}
        self.live_old={'broker.py':b'broker r46'}
        self.ops_old={'baseline.json':b'old r46 manifest'}
        def hs(d): return {k:tr.digest(v) for k,v in d.items()}
        self.pins={'R4.7 staging':hs(self.stage_old),'R4.8 staging':hs(dict(self.stage_old,**{'installer.py':b'r48'})),
                   'deployed app R4.6':hs(self.live_old),'deployed app R4.7':hs({'broker.py':b'broker r47'}),
                   'deployed ops pre-R4.7':hs(self.ops_old),'deployed ops R4.7':hs({'baseline.json':b'new manifest from R4.7'}),'units':{}}
        new=dict(self.stage_old,**{'installer.py':b'Final installer','final_ops.py':b'Final Ops','max/broker.py':b'Final broker',
                 'ops/opt/golden-ops-v1/baseline.json':b'Final Ops pins','deployed_upgrade.py':b'Final deployment',
                 'transition_pins.json':json.dumps(self.pins).encode()})
        for base,data in [(self.app,self.stage_old),(self.live,self.live_old),(self.ops,self.ops_old),(self.src,new)]:
            for name,v in data.items():self.file(base/name,v,0o644)
        self.calls=[]
        self.states={tr.DASH:'active',tr.BROKER:'active',tr.TIMER:'active',tr.BACK:'inactive',tr.OPS_TIMER:'inactive',tr.OPS_SNAP:'inactive'}
        def svc(action,name):
            self.calls.append((action,name)); self.states[name]='active' if action=='start' else 'inactive'
        self.g=SimpleNamespace(APP=self.app,STATE=self.state,HERE=self.src,svc=svc,svc_status=lambda u:self.states[u],
                               atomic_bytes=g.atomic_bytes,_fsync_dir=g._fsync_dir)

    @staticmethod
    def file(p,data,mode):
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data);p.chmod(mode)

    def untouched(self):
        self.assertEqual((self.state/'state.json').read_bytes(),json.dumps(self.s).encode())
        self.assertEqual((self.state/'keys/client-7').read_bytes(),b'synthetic')
        self.assertEqual((self.state/'clients/HOME+.conf').read_bytes(),b'fixture profile')

    def complete(self):
        return tr.install(self.g,self.s)

    def test_completed_upgrade_real_paths_then_idempotent_and_manual_rollback(self):
        self.assertEqual(self.complete(),'applied')
        self.assertEqual((self.live/'broker.py').read_bytes(),b'Final broker')
        self.assertEqual((self.ops/'baseline.json').read_bytes(),b'Final Ops pins')
        self.assertEqual((self.app/'installer.py').read_bytes(),b'Final installer')
        self.assertEqual((self.state/'final-deployment-journal').stat().st_mode&0o777,0o700)
        self.assertEqual((self.state/'final-deployment-journal/journal.json').stat().st_mode&0o777,0o600)
        self.untouched()
        count=len(self.calls)
        self.assertEqual(self.complete(),'already')
        self.assertEqual(len(self.calls),count)
        self.assertEqual(tr.install(self.g,self.s,rollback_only=True),'rolled-back')
        self.assertEqual((self.live/'broker.py').read_bytes(),b'broker r46')
        self.assertEqual((self.ops/'baseline.json').read_bytes(),b'old r46 manifest')
        self.assertFalse((self.app/'deployed_upgrade.py').exists())
        self.assertFalse((self.root/'upgrade-v14-pending').exists())
        self.untouched()
        self.assertTrue(all('wireguard' not in unit and 'wg-quick' not in unit for _,unit in self.calls))

    def test_unknown_deployed_hash_refuses_before_service_or_files(self):
        self.file(self.live/'broker.py',b'foreign',0o644)
        with self.assertRaisesRegex(ValueError,'Fingerprint'):self.complete()
        self.assertEqual(self.calls,[])
        self.assertEqual((self.app/'installer.py').read_bytes(),b'r47')
        self.untouched()

    def test_foreign_staged_executable_refused_before_any_change(self):
        self.file(self.app/'unexpected.py',b'foreign',0o644)
        with self.assertRaisesRegex(ValueError,'cho phép'):self.complete()
        self.assertEqual(self.calls,[])
        self.untouched()

    def test_failure_after_switch_recovers_runtime_ops_and_program(self):
        self.probe.side_effect=ValueError('fixture health failed')
        with self.assertRaisesRegex(ValueError,'fixture health failed'):
            self.complete()
        self.assertEqual((self.live/'broker.py').read_bytes(),b'broker r46')
        self.assertEqual((self.ops/'baseline.json').read_bytes(),b'old r46 manifest')
        self.assertEqual((self.app/'installer.py').read_bytes(),b'r47')
        self.assertEqual(self.states[tr.TIMER],'active')
        self.assertFalse((self.root/'upgrade-v14-pending').exists())
        self.untouched()

    def test_backup_busy_disarms_gate_without_stopping_services(self):
        self.states[tr.BACK]='active'
        with self.assertRaisesRegex(ValueError,'đang chạy'):
            self.complete()
        self.assertEqual(self.calls,[('stop',tr.TIMER),('start',tr.TIMER)])
        self.assertFalse((self.root/'upgrade-v14-pending').exists())
        self.assertFalse((self.state/'final-deployment-journal').exists())
        self.untouched()

    def test_unknown_journal_before_any_writes(self):
        self.assertEqual(self.complete(),'applied')
        j=self.state/'final-deployment-journal'
        self.file(j/'999.bak',b'foreign',0o600)
        self.calls.clear()
        with self.assertRaisesRegex(ValueError,'dự kiến'):
            tr.install(self.g,self.s,rollback_only=True)
        self.assertEqual(self.calls,[])
        self.assertEqual((self.live/'broker.py').read_bytes(),b'Final broker')
        self.untouched()

    def test_interrupted_after_actual_partial_replace_recovers_and_reapplies(self):
        src=tr.source_tree(self.src)
        j=self.state/'final-deployment-journal'
        self.tmp.chmod(0o700)
        changes=tr.plan(self.g,self.s,self.pins,src)
        meta=tr.make_journal(self.g,j,changes,self.s,{tr.TIMER:True,tr.OPS_TIMER:False})
        tr.gate_start(self.root/'upgrade-v14-pending',self.s)
        meta['phase']='committing'
        tr.put(j/'journal.json',meta)
        for path,_,__,data,mode in list(changes.values())[:3]:
            self.g.atomic_bytes(path,data,mode)
        self.assertEqual(self.complete(),'applied')
        self.assertEqual((self.app/'installer.py').read_bytes(),b'Final installer')
        self.assertEqual((self.live/'broker.py').read_bytes(),b'Final broker')
        self.assertFalse((self.root/'upgrade-v14-pending').exists())
        self.untouched()

    def test_exact_r48_staging_variant_supported(self):
        self.file(self.app/'installer.py',b'r48',0o644)
        self.assertEqual(self.complete(),'applied')
        self.assertEqual((self.ops/'baseline.json').read_bytes(),b'Final Ops pins')
        self.untouched()

    def test_installed_ops_guard_result_required(self):
        self.g.run=lambda *args,**kwargs: None
        with self.assertRaisesRegex(ValueError,'Ops guard'):
            tr.verify_ops_runtime(self.g)
        tr.gate_start(self.root/'upgrade-v14-pending',self.s)
        def successful(args,**kw):
            self.assertEqual(args[-1],'locked')
            self.assertEqual(args[0],'/usr/bin/python3')
            return 'golden-max-r4-clean'
        self.g.run=successful
        tr.verify_ops_runtime(self.g)

    def test_run_lock_holds_before_any_writes(self):
        with tr.lock(self.state/'run.lock',True):
            with self.assertRaisesRegex(ValueError,'Đang có'):
                self.complete()
        self.assertEqual(self.calls,[])
        self.untouched()
