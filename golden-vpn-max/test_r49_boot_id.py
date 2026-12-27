"""Current-boot proof, status privacy and old-to-new Dashboard rendezvous."""
import io
import json
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import test_max
import agent_services as agent
import broker
import migration

BOOT_A='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
BOOT_B='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'


class AgentBootSample(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.status=self.root/'status.json'
        self.boot=self.root/'boot_id'
        self.boot.write_text(BOOT_A+'\n')
        self.api=broker.API(None,None,None,self.status)
        p=patch.object(agent,'BOOT_ID',self.boot)
        p.start()
        self.addCleanup(p.stop)
        self.checks={k:True for k in ('Unbound','Pi-hole DNS','Chặn quảng cáo','Apple allowlist','WireGuard','Tường lửa')}

    def generate(self):
        with patch.object(agent,'STATUS',self.status),patch.object(agent,'checks',return_value=self.checks),patch('intelligent.sample_extra',return_value={}):
            agent.agent()

    def test_quick_reboot_invalidates_green_snapshot_immediately(self):
        self.generate()
        old=json.loads(self.status.read_text())
        self.assertEqual(old['boot_id'],BOOT_A)
        green=self.api.health()
        self.assertTrue(green['ok'])
        self.assertTrue(green['fresh'])
        self.assertNotIn(BOOT_A,json.dumps(green))
        self.boot.write_text(BOOT_B+'\n')
        self.assertFalse(self.api.health()['ok'])
        self.assertFalse(self.api.health()['fresh'])
        self.assertEqual(self.api.health()['checks'],{})
        self.assertLess(time.time()-old['time'],180) # formerly accepted
        self.generate()
        self.assertTrue(self.api.health()['fresh'])
        self.assertTrue(self.api.health()['ok'])
        self.assertEqual(json.loads(self.status.read_text())['boot_id'],BOOT_B)

    def test_missing_or_invalid_boot_id_never_yields_green(self):
        self.status.write_text(json.dumps({'time':int(time.time()),'checks':self.checks}))
        self.assertFalse(self.api.health()['fresh'])
        self.generate()
        self.boot.write_text('broken')
        self.assertFalse(self.api.health()['fresh'])
        with self.assertRaises(ValueError): self.generate()

    def test_current_failed_probe_is_fresh_but_not_green(self):
        self.checks['Pi-hole DNS']=False
        self.generate()
        result=self.api.health()
        self.assertTrue(result['fresh'])
        self.assertFalse(result['ok'])
        self.assertFalse(result['checks']['Pi-hole DNS'])

    def test_rejects_malformed_check_or_noninteger_sample_age(self):
        self.generate()
        sample=json.loads(self.status.read_text())
        sample['checks']['Pi-hole DNS']='true'
        self.status.write_text(json.dumps(sample))
        self.assertFalse(self.api.health()['fresh'])
        sample['checks']['Pi-hole DNS']=True
        sample['time']=str(sample['time'])
        self.status.write_text(json.dumps(sample))
        self.assertFalse(self.api.health()['fresh'])


class Response(io.BytesIO):
    def __init__(self,status,body):
        self.status=status
        super().__init__(json.dumps(body).encode())


class MigrationProbe(unittest.TestCase):
    def test_503_json_has_typed_state_for_structural_probe(self):
        msg={'ok':False,'fresh':False}
        def handler(loc,timeout):
            raise urllib.error.HTTPError(loc,503,'no sample',{},Response(503,msg))
        self.assertEqual(migration._health_reply(handler),msg)
        for status,data in ((503,{'ok':True,'fresh':True}), (200,{'ok':False,'fresh':False}),
                            (200,{'ok':True,'fresh':False}), (503,{'ok':False,'fresh':'false'}),
                            (503,{'ok':False})):
            with self.subTest(status=status,data=data):
                with self.assertRaises(migration.Refused):
                    migration._health_reply(lambda *a,**kw:Response(status,data))

    def test_legacy_requires_green_but_new_checks_nonroot_web_and_active_broker(self):
        pending={'ok':False,'fresh':False}
        uid_record='Name: python3\nUid:\t800\t800\t800\t800\n'
        with patch.object(migration,'_health_reply',return_value=pending), \
             patch.object(migration,'system',side_effect=lambda *a:'12345' if a[0]=='show' else 'active'), \
             patch.object(migration.pwd,'getpwnam',return_value=type('SyntheticUser',(),{'pw_uid':800})()), \
             patch.object(Path,'read_text',return_value=uid_record), \
             patch('broker.rpc',return_value={**pending,'checks':{}}) as rpc, \
             patch.object(migration.time,'sleep') as sleep:
            self.assertTrue(migration.probe())
            rpc.assert_called_once_with({'method':'HEALTH'})
            sleep.assert_not_called()
            self.assertFalse(migration.probe(old=True))
        with patch.object(migration,'_health_reply',return_value=pending), \
             patch.object(migration,'system',side_effect=lambda *a:'12345' if a[0]=='show' else 'active'), \
             patch.object(migration.pwd,'getpwnam',return_value=type('SyntheticUser',(),{'pw_uid':800})()), \
             patch.object(Path,'read_text',return_value=uid_record.replace('800','0')), \
             patch('broker.rpc',return_value=pending), patch.object(migration.time,'sleep'):
            self.assertFalse(migration.probe())

    def test_structural_probe_rejects_mismatched_broker_evidence(self):
        with patch.object(migration,'_health_reply',return_value={'ok':False,'fresh':False}), \
             patch.object(migration,'system',side_effect=lambda *a:'12345' if a[0]=='show' else 'active'), \
             patch.object(migration.pwd,'getpwnam',return_value=type('SyntheticUser',(),{'pw_uid':800})()), \
             patch.object(Path,'read_text',return_value='Uid:\t800\t800\t800\t800\n'), \
             patch('broker.rpc',return_value={'ok':True,'fresh':True}), patch.object(migration.time,'sleep'):
            self.assertFalse(migration.probe())
