"""Private installer rehearsal and WireGuard model/API tests, no host writes."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import installer
import pack_manifest
import stage_bundle
import test_max


class StageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name)/'bundle'
        self.src.mkdir()
        (self.src/'install.sh').write_text('verified fixture')
        (self.src/'max').mkdir()
        (self.src/'max/app').write_text('verified app')
        self.sums = self.src/'SHA256SUMS'
        self.sums.write_text(pack_manifest.manifest(self.src))
        self.src.chmod(0o755)

    def staged(self):
        return stage_bundle.private_bundle(self.src, os.geteuid())

    def test_755_700_readonly_unchanged_private_cleanup(self):
        for mode in (0o755, 0o700, 0o555):
            self.src.chmod(mode)
            with self.staged() as work:
                self.assertEqual(self.src.stat().st_mode & 0o777, mode)
                for p in (work,*work.rglob('*')):
                    self.assertEqual(p.stat().st_mode & 0o777,0o700 if p.is_dir() else 0o600)
                    self.assertEqual(p.stat().st_uid,os.geteuid())
                self.assertEqual(pack_manifest.manifest(work),self.sums.read_text())
            self.assertFalse(work.exists())
        self.src.chmod(0o755)

    def refuse(self):
        with self.assertRaises((ValueError,OSError)):
            with self.staged():
                self.fail('accepted invalid input')

    def test_write_and_bad_digest(self):
        self.src.chmod(0o777)
        self.refuse()
        self.src.chmod(0o755)
        file=self.src/'max/app'
        file.chmod(0o664)
        self.refuse()
        file.chmod(0o644)
        file.write_text('altered')
        self.refuse()

    def test_links_fifo_and_extra(self):
        extra=self.src/'extra'
        for make in (lambda:extra.symlink_to(self.src/'max'),lambda:os.link(self.sums,extra),
                     lambda:os.mkfifo(extra),lambda:extra.write_text('extra')):
            make()
            self.refuse()
            extra.unlink()

    def test_launcher_pin_and_cleanup_on_exception(self):
        pin=hashlib.sha256(Path('stage_bundle.py').read_bytes()).hexdigest()
        self.assertIn(pin,Path('install.sh').read_text())
        with self.assertRaises(RuntimeError):
            with self.staged() as work:
                raise RuntimeError('interrupted')
        self.assertFalse(work.exists())

    def test_install_payload_and_resume_only_in_empty_temp(self):
        import shutil
        for name in ('max','ops'):
            shutil.copytree(name,self.src/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('installer.py','services.py','firewall.sh','final_ops.py'):
            shutil.copyfile(name,self.src/name)
        self.sums.write_text(pack_manifest.manifest(self.src))
        target=self.src.parent/'app'
        with self.staged() as work, patch.object(installer,'HERE',work),patch.object(installer,'APP',target),patch.object(installer,'STATE',self.src.parent/'state'):
            installer.install_programs({})
            installer.install_programs({})
            for name in ('max','ops'):
                self.assertEqual(pack_manifest.manifest(target/name),pack_manifest.manifest(work/name))
            (target/'installer.py').write_text('foreign')
            with self.assertRaises(installer.Stop):installer.install_programs({})


class RiskTests(unittest.TestCase):
    setUp=test_max.Fixtures.setUp
    create=test_max.Fixtures.create
    login=test_max.Fixtures.login
    req=test_max.Fixtures.req

    def test_api_unmanaged_peer_reaches_high_and_recovers(self):
        self.create()
        t,_=self.login()
        def verify(score, number):
            state=self.req('/api/state',t=t)
            row=state['peers'][0]
            self.assertEqual((score,'HIGH' if number else 'LOW'),(row['risk'],row['risk_level']))
            self.assertEqual((35,number),(state['summary']['high_at'],state['summary']['highrisk']))
            a=self.req('/api/agent/state',t=t)['agent']
            self.assertEqual((number,number),(a['summary']['highrisk'],len(a['recommendations'])))
            return row['public_key']
        key=verify(0,0)
        # Keep live and on-disk WireGuard peer, remove only its client record.
        db=test_max.get(self.model.db)
        db['clients']={}
        test_max.put(self.model.db,db)
        verify(35,1)
        self.model.mutate('mute',dict(key=key,duration='1h'))
        verify(15,0)
        self.model.mutate('unmute',dict(key=key))
        verify(35,1)

    def test_two_unmanaged_one_expired_mute(self):
        self.create()
        self.create('beta')
        db=test_max.get(self.model.db)
        k=db['clients']['alpha']['pub']
        db['clients']={}
        db['meta'][k]={'mute':1}
        test_max.put(self.model.db,db)
        self.assertEqual(self.model.state()['summary']['highrisk'],2)
