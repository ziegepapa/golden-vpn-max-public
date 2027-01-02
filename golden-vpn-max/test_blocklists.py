"""No host DNS, network, or systemd operations: isolated cache/Gravity fixtures."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import blocklists as b


def hagezi(n=3, tag='2026.1'):
    return ('[Adblock Plus]\n! Version: '+tag+'\n! Number of entries: '+str(n)+'\n' +
            ''.join('||d%d.example.invalid^\n'%i for i in range(n))).encode()

def hosts(n=3, tag='31 December 2026 15:01:11 (UTC)'):
    return ('# Title: StevenBlack/hosts\n# Date: '+tag+'\n# Number of unique domains: '+str(n)+'\n'+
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
    def test_stevenblack_cdn_fallback_same_semantics(self):
        primary,secondary=b.SOURCES['stevenblack'][1];self.responses[primary]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh(initial=True));self.assertIn(secondary,self.calls)
        self.assertEqual(secondary, 'https://cdn.jsdelivr.net/gh/StevenBlack/hosts@master/hosts')
        self.assertEqual(b.read_json(self.root/'current'/'manifest.json')['stevenblack']['source'], secondary)
    def test_stevenblack_version_calendar_order_and_invalid_dates(self):
        dates=['31 December 2026 23:59:59 (UTC)', '1 January 2027 00:00:00 (UTC)',
               '10 January 2027 00:00:00 (UTC)', '29 February 2028 12:00:00 (UTC)']
        values=[b.stevenblack_version(x) for x in dates]
        self.assertEqual(values, sorted(values))
        self.assertEqual(values[1]-values[0],1)
        for tag in ('synthetic fixture','29 February 2027 12:00:00 (UTC)',
                    '31 December 2026 25:00:00 (UTC)', '31 December 2026 15:01:11 (CET)'):
            with self.subTest(tag=tag), self.assertRaisesRegex(b.FeedError,'invalid StevenBlack UTC version'):
                fixture_validate('stevenblack',hosts(tag=tag))
    def test_stevenblack_stale_cdn_keeps_lkg_and_alerts_once(self):
        self.refresh(initial=True)
        primary,secondary=b.SOURCES['stevenblack'][1]
        old=self.current('stevenblack')
        old_meta=b.read_json(self.root/'current'/'manifest.json')['stevenblack']
        self.responses[primary]=b.FeedError('HTTP 404')
        self.responses[secondary]=hosts(4,'30 December 2026 15:01:11 (UTC)')
        for _ in range(2):
            self.assertTrue(self.refresh())
            self.assertEqual(self.current('stevenblack'),old)
            self.assertEqual(b.read_json(self.root/'current'/'manifest.json')['stevenblack'],old_meta)
        self.assertEqual(len(self.alerts),1)
        self.assertIn('version older than last-known-good',self.alerts[0])
    def test_stevenblack_stale_primary_uses_newer_real_route_fixture(self):
        self.refresh(initial=True)
        primary,secondary=b.SOURCES['stevenblack'][1]
        self.responses[primary]=hosts(4,'30 December 2026 15:01:11 (UTC)')
        self.responses[secondary]=hosts(5,'1 January 2027 00:00:00 (UTC)')
        self.assertTrue(self.refresh())
        self.assertEqual(self.current('stevenblack'),self.responses[secondary])
        self.assertEqual(b.read_json(self.root/'current'/'manifest.json')['stevenblack']['source'],secondary)
        self.assertEqual(self.alerts,[])
    def test_stevenblack_primary_preferred_even_when_cdn_newer(self):
        primary,secondary=b.SOURCES['stevenblack'][1]
        self.responses[secondary]=hosts(4,'1 January 2027 00:00:00 (UTC)')
        self.refresh(initial=True)
        self.assertEqual(self.current('stevenblack'),self.responses[primary])
    def test_stevenblack_same_version_changed_digest_rejected(self):
        self.refresh(initial=True);before=self.current('stevenblack')
        for url in b.SOURCES['stevenblack'][1]:self.responses[url]=hosts(4)
        self.assertTrue(self.refresh())
        self.assertEqual(self.current('stevenblack'),before)
        self.assertIn('same version has different digest',self.alerts[-1])
    def test_stevenblack_same_version_same_bytes_cdn_accepted(self):
        self.refresh(initial=True);before=self.current('stevenblack')
        primary,secondary=b.SOURCES['stevenblack'][1]
        self.responses[primary]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh())
        self.assertEqual(self.current('stevenblack'),before)
        self.assertEqual(b.read_json(self.root/'current'/'manifest.json')['stevenblack']['source'],secondary)
        self.assertEqual(self.alerts,[])
    def test_stevenblack_future_version_stops_before_first_gravity(self):
        for url in b.SOURCES['stevenblack'][1]:self.responses[url]=hosts(tag='1 January 2099 00:00:00 (UTC)')
        with self.assertRaisesRegex(b.FeedError,'required blocklist missing'):
            self.refresh(initial=True)
        self.assertEqual(self.events,[])
        self.assertIsNone(b.pointer(self.root))
        self.assertIn('outside accepted clock range',self.alerts[0])
    def test_stevenblack_stale_and_hagezi_outage_never_updates_gravity(self):
        self.refresh(initial=True);before=b.pointer(self.root);self.events.clear()
        for url in b.SOURCES['stevenblack'][1]:self.responses[url]=hosts(tag='30 December 2026 15:01:11 (UTC)')
        for url in b.SOURCES['hagezi'][1]:self.responses[url]=b.FeedError('HTTP 404')
        self.assertFalse(self.refresh())
        self.assertEqual(self.events,[]);self.assertEqual(b.pointer(self.root),before)
    def test_stevenblack_retired_https_cache_provenance_not_download_origin(self):
        self.refresh(initial=True);before=self.current('stevenblack')
        path=self.root/b.pointer(self.root)/'manifest.json';meta=b.read_json(path)
        retired=b.RETIRED_CACHE_SOURCES['stevenblack'][0]
        meta['stevenblack']['source']=retired;b.write_json(path,meta)
        self.assertEqual(b.load_generation(self.root,b.pointer(self.root),fixture_validate)[0]['stevenblack'],before)
        with self.assertRaisesRegex(b.FeedError,'unapproved origin'):
            b.download(retired,self.root)
        for url in b.SOURCES['stevenblack'][1]:self.responses[url]=b.FeedError('HTTP 404')
        self.assertTrue(self.refresh());self.assertEqual(self.current('stevenblack'),before)
        self.assertNotIn(retired,self.calls)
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
