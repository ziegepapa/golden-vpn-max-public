"""No host DNS, network, or systemd operations: isolated cache/Gravity fixtures."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import blocklists as b


def hagezi(n=3, tag='2026.1'):
    return ('[Adblock Plus]\n! Version: '+tag+'\n! Number of entries: '+str(n)+'\n' +
            ''.join('||d%d.example.invalid^\n'%i for i in range(n))).encode()

def hosts(n=3):
    return ('# Title: StevenBlack/hosts\n# Date: synthetic fixture\n# Number of unique domains: '+str(n)+'\n'+
            ''.join('0.0.0.0 d%d.example.invalid\n'%i for i in range(n))).encode()

def fixture_validate(key,data):
    return b.validate(key,data,min_bytes=1,min_domains=3)

class BlocklistCache(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'cache'; self.events=[]; self.alerts=[]
        self.urls={url: key for key,(_,urls) in b.SOURCES.items() for url in urls}
        self.responses={url:(hosts() if key=='stevenblack' else hagezi()) for url,key in self.urls.items()}
        self.calls=[]; self.now=2000000000; self.gravity_ok=True; self.verify_ok=True
    def fetch(self,url,root):
        self.calls.append(url)
        data=self.responses[url]
        if isinstance(data,Exception): raise data
        return data
    def gravity(self):
        self.events.append('gravity'); return self.gravity_ok
    def verify(self):
        self.events.append('verify'); return self.verify_ok
    def refresh(self,initial=False):
        return b.refresh(self.root,fetch=self.fetch,validator=fixture_validate,initial=initial,
            prepare=lambda:self.events.append('prepare'),gravity=self.gravity,verify=self.verify,
            clock=lambda:self.now,emit=self.alerts.append)
    def current(self,key): return (self.root/'current'/(key+'.txt')).read_bytes()
    def test_prepare_only_does_not_touch_gravity(self):
        self.assertTrue(b.refresh(self.root,fetch=self.fetch,validator=fixture_validate,prepare_only=True,
            prepare=lambda:self.events.append('prepare'),gravity=self.gravity,verify=self.verify,
            clock=lambda:self.now,emit=self.alerts.append))
        self.assertEqual(self.events,[]);self.assertEqual(self.current('hagezi'),hagezi())
    def test_primary_404_falls_back_and_fresh_install_passes(self):
        primary,secondary=b.SOURCES['hagezi'][1]
        self.responses[primary]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh(initial=True)); self.assertIn(secondary,self.calls)
        self.assertEqual(self.events,['prepare','gravity','verify']);self.assertEqual(self.alerts,[])
        self.assertEqual(b.read_json(self.root/'current'/'manifest.json')['hagezi']['source'],secondary)
    def test_secondary_404_primary_works_without_warning(self):
        primary,secondary=b.SOURCES['hagezi'][1]
        self.responses[secondary]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh(initial=True));self.assertIn(secondary,self.calls);self.assertEqual(self.alerts,[])
    def test_both_404_initial_stop_no_registration_or_gravity(self):
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=b.FeedError('HTTP 404')
        with self.assertRaisesRegex(b.FeedError,'required blocklist missing'):self.refresh(initial=True)
        self.assertEqual(self.events,[]);self.assertIsNone(b.pointer(self.root));self.assertEqual(len(self.alerts),1)
    def test_both_404_lkg_keeps_files_and_debounces_then_recovers(self):
        self.assertTrue(self.refresh(initial=True)); before=self.current('hagezi'); self.events.clear()
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh());self.assertEqual(self.current('hagezi'),before)
        self.assertTrue(self.refresh());self.assertEqual(len(self.alerts),1)
        self.responses[b.SOURCES['hagezi'][1][0]]=hagezi(4,'2026.2')
        self.assertTrue(self.refresh()); self.assertNotEqual(self.current('hagezi'),before)
        self.assertEqual(self.alerts[-1],'Blocklists recovered')
    def test_all_sources_down_never_runs_gravity_and_keeps_generation(self):
        self.refresh(initial=True);before=b.pointer(self.root);self.events.clear()
        for url in self.responses:self.responses[url]=b.FeedError('HTTP 404')
        self.assertFalse(self.refresh());self.assertEqual(self.events,[]);self.assertEqual(b.pointer(self.root),before)
        self.now+=b.MAX_AGE+1;self.refresh();self.assertIn('over 8 days',self.alerts[-1])
    def test_empty_corrupt_or_count_mismatch_uses_secondary(self):
        primary,secondary=b.SOURCES['hagezi'][1]
        for invalid in (b'',b'<html>not a feed</html>\n',hagezi().replace(b'entries: 3',b'entries: 9')):
            self.responses[primary]=invalid; self.assertTrue(self.refresh(initial=True));self.assertEqual(self.current('hagezi'),self.responses[secondary])
    def test_large_shrink_rejected_even_with_matching_count(self):
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=hagezi(10)
        self.refresh(initial=True);before=self.current('hagezi')
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=hagezi(3)
        self.assertTrue(self.refresh());self.assertEqual(self.current('hagezi'),before)
    def test_both_invalid_keep_cache(self):
        self.refresh(initial=True);before=self.current('hagezi')
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=b'<html>error</html>\n'
        self.assertTrue(self.refresh());self.assertEqual(self.current('hagezi'),before)
    def test_stevenblack_official_fallback_same_semantics(self):
        primary,secondary=b.SOURCES['stevenblack'][1];self.responses[primary]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh(initial=True));self.assertIn(secondary,self.calls)
    def test_gravity_failure_restores_previous_generation(self):
        self.refresh(initial=True);before=b.pointer(self.root)
        self.responses[b.SOURCES['hagezi'][1][0]]=hagezi(4);self.gravity_ok=False
        self.assertFalse(self.refresh());self.assertEqual(b.pointer(self.root),before);self.assertIn('Gravity refresh failed',self.alerts[-1])
    def test_gravity_db_gate_failure_restores_previous_generation(self):
        self.refresh(initial=True);before=b.pointer(self.root);self.verify_ok=False
        self.assertFalse(self.refresh());self.assertEqual(b.pointer(self.root),before)
    def test_corrupt_local_generation_never_accepted(self):
        self.refresh(initial=True);self.events.clear();(self.root/'current'/'hagezi.txt').write_bytes(b'')
        with self.assertRaises(b.FeedError):self.refresh()
        self.assertEqual(self.events,[])
    def test_symlink_escape_refused(self):
        self.root.mkdir(); (self.root/'current').symlink_to('/tmp')
        with self.assertRaisesRegex(b.FeedError,'unsafe current'):self.refresh()
    def test_actual_production_minimum_rejects_small_fixture(self):
        with self.assertRaises(b.FeedError):b.validate('hagezi',hagezi())
    def test_pending_recovery_preserves_previous_generation(self):
        self.refresh(initial=True);old=b.pointer(self.root);data,meta=b.load_generation(self.root,old,fixture_validate)
        new=b.create_generation(self.root,data,meta);b.write_json(self.root/'pending.json',{'old':old,'new':new});b.activate(self.root,new)
        for url in self.responses:self.responses[url]=b.FeedError('HTTP 404')
        self.assertFalse(self.refresh());self.assertEqual(b.pointer(self.root),old)
