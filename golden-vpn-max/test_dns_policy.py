import contextlib, hashlib, io, sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g

SCHEMA='''
CREATE TABLE "group" (id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL);
INSERT INTO "group" VALUES(0,1),(1,1);
CREATE TABLE domainlist (id INTEGER PRIMARY KEY, type INTEGER NOT NULL, domain TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, comment TEXT, UNIQUE(domain,type));
CREATE TABLE domainlist_by_group (domainlist_id INTEGER REFERENCES domainlist(id), group_id INTEGER REFERENCES "group"(id), PRIMARY KEY(domainlist_id,group_id));
CREATE TRIGGER domainlist_default AFTER INSERT ON domainlist BEGIN INSERT INTO domainlist_by_group VALUES(NEW.id,0); END;
'''
class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.db=self.root/'gravity.db'
        self.sql(SCHEMA,script=True)
    def sql(self,cmd,script=False):
        with contextlib.closing(sqlite3.connect(self.db)) as c, c:
            if script: c.executescript(cmd); return
            return c.execute(cmd).fetchall()
    def test_api_off_policy_insert_and_repeat(self):
        self.sql("INSERT INTO domainlist(type,domain,comment) VALUES(3,'unrelated','untouched')")
        self.assertFalse(g.verify_dns_policy(self.db))
        g.write_dns_policy(self.db); self.assertTrue(g.verify_dns_policy(self.db))
        before=self.sql('SELECT * FROM domainlist ORDER BY id'); g.write_dns_policy(self.db)
        self.assertEqual(self.sql('SELECT * FROM domainlist ORDER BY id'),before)
        self.assertIn((1,3,'unrelated',1,'untouched'),before)
        self.assertEqual(len(before),3)
    def test_default_group_link_repair(self):
        g.write_dns_policy(self.db)
        self.sql('DELETE FROM domainlist_by_group WHERE group_id=0')
        self.assertFalse(g.verify_dns_policy(self.db));g.write_dns_policy(self.db)
        self.assertTrue(g.verify_dns_policy(self.db))
    def test_disabled_rule_holds_and_rolls_back(self):
        self.sql("INSERT INTO domainlist(type,domain,enabled) VALUES(1,'doubleclick.net',0)")
        with self.assertRaises(g.Stop): g.write_dns_policy(self.db)
        self.assertEqual(self.sql('SELECT domain,enabled FROM domainlist'),[('doubleclick.net',0)])
    def test_disabled_group_holds(self):
        self.sql('UPDATE "group" SET enabled=0 WHERE id=0')
        with self.assertRaises(g.Stop):g.write_dns_policy(self.db)
        self.assertEqual(self.sql('SELECT * FROM domainlist'),[])
    def test_missing_schema_rolls_back(self):
        self.sql('DROP TRIGGER domainlist_default');self.sql('DROP TABLE domainlist_by_group')
        with self.assertRaises(g.Stop):g.write_dns_policy(self.db)
        self.assertEqual(self.sql('SELECT * FROM domainlist'),[])
    def test_missing_db_not_created(self):
        p=self.root/'missing.db'
        with self.assertRaises(g.Stop):g.write_dns_policy(p)
        self.assertFalse(p.exists())
    def test_reload_and_verify_no_web_api(self):
        replies=['apple-relay.mask.apple-dns.net.\n17.248.248.110','0.0.0.0']
        with patch.object(g,'write_dns_policy'),patch.object(g,'svc') as svc,patch.object(g,'run',side_effect=replies) as run,patch.object(g,'verify_dns_policy',return_value=True):g.apply_dns_policy()
        svc.assert_called_once_with('kill','--kill-who=main','--signal=HUP','pihole-FTL.service')
        self.assertTrue(all(c.args[0][0]=='dig' for c in run.call_args_list))
    def test_dns_answer_without_policy_never_passes(self):
        with patch.object(g,'write_dns_policy'),patch.object(g,'svc'),patch.object(g,'run',side_effect=['17.248.248.110','0.0.0.0']*5),patch.object(g,'verify_dns_policy',return_value=False),patch.object(g.time,'sleep'):
            with self.assertRaises(g.Stop):g.apply_dns_policy()
    def test_resume_only_policy_backup_and_no_second_repair(self):
        s={'done':list(g.STEPS)}; changes=[]
        with patch.object(g,'apply_dns_policy') as apply,patch.object(g,'svc') as svc,patch('services.verify_latest_backup',return_value=True), contextlib.redirect_stdout(io.StringIO()):
            g.resume_dns_policy(s,lambda state:changes.append(dict(state)))
            g.resume_dns_policy(s,lambda state:changes.append(dict(state)))
        apply.assert_called_once(); svc.assert_called_once_with('start','golden-clean-backup.service')
        self.assertEqual(s['done'],list(g.STEPS));self.assertTrue(s['dns_policy_v12']);self.assertEqual(len(changes),1)
    def test_resume_backup_failure_keeps_checkpoint_unmarked(self):
        s={'done':list(g.STEPS)}
        with patch.object(g,'apply_dns_policy'),patch.object(g,'svc'),patch('services.verify_latest_backup',return_value=False),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(g.Stop):g.resume_dns_policy(s,lambda state:self.fail('unexpected save'))
        self.assertNotIn('dns_policy_v12',s)
    def test_fresh_no_repair_before_dns(self):
        with patch.object(g,'apply_dns_policy') as apply:g.resume_dns_policy({'done':['packages']},lambda s:self.fail('unexpected save'))
        apply.assert_not_called()
    def fixture_upgrade(self):
        app=self.root/'app';app.mkdir(); state=self.root/'state';state.mkdir(); here=self.root/'here';here.mkdir()
        for name,old,new in [('installer.py','old-reviewed','new-reviewed'),('services.py','same service','same service'),('firewall.sh','same firewall','same firewall')]:
            (app/name).write_text(old);(here/name).write_text(new)
        (here/'final_ops.py').write_text('fresh-only companion')
        return app,state,here
    def test_same_version_idempotent_but_legacy_refused(self):
        app,state,here=self.fixture_upgrade()
        with patch.multiple(g,APP=app,STATE=state,HERE=here,PREVIOUS_INSTALLER_SHA=hashlib.sha256(b'old-reviewed').hexdigest()),patch.object(g.subprocess,'call',return_value=1):
            with self.assertRaises(g.Stop): g.install_programs({'done':list(g.STEPS)})
            self.assertEqual((app/'installer.py').read_text(),'old-reviewed')
            (app/'installer.py').write_text('new-reviewed')
            g.install_programs({'done':list(g.STEPS)});g.install_programs({'done':list(g.STEPS)})
        self.assertEqual((app/'installer.py').read_text(),'new-reviewed');self.assertEqual((app/'services.py').read_text(),'same service')
    def test_unknown_version_refused(self):
        app,state,here=self.fixture_upgrade()
        with patch.multiple(g,APP=app,STATE=state,HERE=here),self.assertRaises(g.Stop):g.install_programs({})
        self.assertEqual((app/'installer.py').read_text(),'old-reviewed')
    def test_active_session_refused(self):
        app,state,here=self.fixture_upgrade()
        with patch.multiple(g,APP=app,STATE=state,HERE=here,PREVIOUS_INSTALLER_SHA=hashlib.sha256(b'old-reviewed').hexdigest()),patch.object(g.subprocess,'call',return_value=0),self.assertRaises(g.Stop):g.install_programs({})
        self.assertEqual((app/'installer.py').read_text(),'old-reviewed')
    def test_confirmed_install_refused(self):
        app,state,here=self.fixture_upgrade()
        with patch.multiple(g,APP=app,STATE=state,HERE=here,PREVIOUS_INSTALLER_SHA=hashlib.sha256(b'old-reviewed').hexdigest()),self.assertRaises(g.Stop):g.install_programs({'status':'client-confirmed'})
        self.assertEqual((app/'installer.py').read_text(),'old-reviewed')
if __name__=='__main__':unittest.main(verbosity=2)
