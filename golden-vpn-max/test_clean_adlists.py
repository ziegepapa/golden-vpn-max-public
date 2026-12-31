"""Isolated Pi-hole v6 schema subset; no access to the host DNS or network."""
import contextlib, sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g

def fixture_refresh(**kw):
    kw['prepare']()
    if not (kw['gravity']() and kw['verify']()):
        raise g.blocklists.FeedError('Gravity has no data for both StevenBlack and HaGeZi')
    return True

SCHEMA = """
CREATE TABLE "group"(id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL);
INSERT INTO "group" VALUES(0,1);
CREATE TABLE adlist(id INTEGER PRIMARY KEY, address TEXT NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT 1, comment TEXT, status INTEGER NOT NULL DEFAULT 0,
  type INTEGER NOT NULL DEFAULT 0, UNIQUE(address,type));
CREATE TABLE adlist_by_group(adlist_id INTEGER REFERENCES adlist(id), group_id INTEGER REFERENCES "group"(id),
  PRIMARY KEY(adlist_id,group_id));
CREATE INDEX idx_adlist_by_group_gid ON adlist_by_group(group_id,adlist_id);
CREATE TABLE gravity(domain TEXT NOT NULL, adlist_id INTEGER NOT NULL REFERENCES adlist(id));
CREATE INDEX idx_gravity ON gravity(adlist_id,domain);
CREATE TRIGGER tr_adlist_add AFTER INSERT ON adlist BEGIN
  INSERT INTO adlist_by_group VALUES(NEW.id,0);
END;
"""

class CleanAdlists(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'gravity.db'
        with contextlib.closing(sqlite3.connect(self.path)) as db:
            db.executescript(SCHEMA)

    def sql(self, stmt, args=()):
        with contextlib.closing(sqlite3.connect(self.path)) as db,db:
            return db.execute(stmt,args).fetchall()

    def test_exact_urls_repeat_and_keep_existing_rows(self):
        self.sql("INSERT INTO adlist(address,comment) VALUES(?,?)",(g.DEFAULT_ADLISTS[0][0],'own comment'))
        self.sql("INSERT INTO adlist(address,enabled) VALUES('https://example.invalid/other',0)")
        for _ in range(2): g.seed_default_adlists(self.path)
        self.assertEqual(self.sql("SELECT address,enabled,comment FROM adlist ORDER BY id"),[
          (g.DEFAULT_ADLISTS[0][0],1,'own comment'),
          ('https://example.invalid/other',0,None),
          (g.DEFAULT_ADLISTS[1][0],1,'HaGeZi Multi Normal')])
        self.assertEqual(self.sql('SELECT COUNT(*) FROM adlist_by_group WHERE group_id=0'),[(3,)])

    def test_no_checkpoint_equivalent_when_source_has_no_data(self):
        g.seed_default_adlists(self.path)
        self.assertFalse(g.verify_default_adlists(self.path,minimum=1))
        self.sql("INSERT INTO gravity SELECT 'ads.example.invalid',id FROM adlist WHERE id=1")
        self.sql("UPDATE adlist SET status=CASE id WHEN 1 THEN 1 ELSE 4 END")
        self.assertFalse(g.verify_default_adlists(self.path,minimum=1))
        self.sql("UPDATE adlist SET status=1")
        self.assertFalse(g.verify_default_adlists(self.path,minimum=1))
        self.sql("INSERT INTO gravity SELECT '||tracking.example.invalid^',id FROM adlist WHERE id=2")
        self.assertTrue(g.verify_default_adlists(self.path,minimum=1))
        self.sql("UPDATE adlist SET status=3 WHERE id=2")
        self.assertFalse(g.verify_default_adlists(self.path,minimum=1))
        self.sql("DELETE FROM adlist_by_group WHERE adlist_id=2")
        self.assertFalse(g.verify_default_adlists(self.path,minimum=1))

    def test_migrate_stock_url_in_place_without_duplicate(self):
        self.sql("INSERT INTO adlist(address,comment) VALUES(?,?)",(g.blocklists.OLD_URLS['stevenblack'],'stock'))
        g.seed_default_adlists(self.path)
        self.assertEqual(self.sql('SELECT address,comment FROM adlist ORDER BY id'),[(g.DEFAULT_ADLISTS[0][0],'stock'),(g.DEFAULT_ADLISTS[1][0],'HaGeZi Multi Normal')])

    def test_reject_disabled_without_adding_other_list(self):
        self.sql("INSERT INTO adlist(address,enabled) VALUES(?,0)",(g.DEFAULT_ADLISTS[1][0],))
        with self.assertRaises(g.Stop): g.seed_default_adlists(self.path)
        self.assertEqual(self.sql('SELECT address,enabled FROM adlist'),[(g.DEFAULT_ADLISTS[1][0],0)])

    def test_stage_retries_without_marking_dns_done(self):
        events=[]
        def cmd(args,**kw):
            if args==['pihole','-g']:events.append('gravity')
            return ''
        state={}
        with patch.object(g.blocklists,'refresh',side_effect=fixture_refresh),patch.object(g,'run',side_effect=cmd),patch.object(g,'svc'),patch.object(g,'unit'),\
             patch.object(g,'seed_default_adlists',side_effect=lambda:events.append('seed')),\
             patch.object(g,'apply_dns_policy',side_effect=lambda:events.append('policy')),\
             patch.object(g,'verify_default_adlists',side_effect=[False,True]),\
             patch.object(g,'dns_answer',return_value=True):
            with self.assertRaisesRegex(g.Stop,'StevenBlack and HaGeZi'):
                g.stage_dns(state)
            self.assertNotIn('dns_policy_v12',state)
            g.stage_dns(state)
        self.assertTrue(state['dns_policy_v12'])
        self.assertEqual(events,['seed','gravity','seed','gravity','policy'])
