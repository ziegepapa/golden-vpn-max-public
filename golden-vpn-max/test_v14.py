"""Offline v1.4 tests: synthetic model, real AES-GCM, loopback HTTP, no VPS."""
import os,sys,time,tempfile,sqlite3,unittest,json,hashlib,copy,base64,threading,http.client,subprocess
from pathlib import Path
from unittest.mock import patch
import test_max
from auth import Auth,Denied
from model import Refused
from safeio import get,read,write,put,mkdir
from encrypted_backup import Exports,checksum,verified_rehearsal,inspect_tar,CHUNK,crypto
from intelligent import interpret,dns_aggregate,UNIT_LABELS,PROBES
import web,installer

class V14(unittest.TestCase):
    setUp=test_max.Fixtures.setUp
    login=test_max.Fixtures.login
    req=test_max.Fixtures.req
    create=test_max.Fixtures.create
    OLD='synthetic-password-for-test'
    NEW='synthetic-renewed-password'
    V='synthetic-viewer-password'
    PH='synthetic-backup-phrase'
    def post(self,route,body,t,c):
        return self.req(route,'POST',body,t,c)
    def login_as(self,name,phrase):
        return self.auth.login(self.peer,self.host,self.origin,name,phrase)
    def test_password_change_precise_revocation(self):
        self.auth.add_viewer('viewer',self.V)
        vt,_=self.login_as('viewer',self.V)
        before=read(self.conf); dev=read(self.model.db); ventry=get(self.authfile)['accounts']['viewer']; a,c=self.login();b,_=self.login()
        self.assertTrue(self.post('/api/account/password',{'current_password':self.OLD,'password':self.NEW},a,c)['ok'])
        for t in (a,b):
            with self.assertRaises(Denied): self.req('/api/state',t=t)
        with self.assertRaises(Denied): self.login_as('admin',self.OLD)
        self.login_as('admin',self.NEW);self.assertTrue(self.req('/api/state',t=vt)['ok'])
        self.assertEqual(get(self.authfile)['accounts']['viewer'],ventry)
        self.assertEqual((read(self.conf),read(self.model.db)),(before,dev))
        self.assertNotIn(self.NEW.encode(),read(self.authfile))
        self.assertEqual(get(self.authfile)['events'][-1]['action'],'account.admin.password')
    def test_password_reauth_wrong_csrf_and_reuse(self):
        a,c=self.login()
        for body,csrf in [({'current_password':'bad','password':self.NEW},c),({'current_password':self.OLD,'password':self.NEW},'wrong'),({'current_password':self.OLD,'password':self.OLD},c)]:
            with self.assertRaises(Denied): self.post('/api/account/password',body,a,csrf)
        self.assertTrue(self.req('/api/state',t=a)['ok'])
        self.login()
    def test_viewer_lifecycle_and_dedicated_sessions(self):
        a,c=self.login()
        self.post('/api/account/viewer',{'username':'viewer','password':self.V,'current_password':self.OLD},a,c)
        v,vc=self.login_as('viewer',self.V)
        with self.assertRaises(Denied): self.req('/api/account/list',t=v)
        with self.assertRaises(Denied): self.post('/api/account/viewer',{'username':'VIEWER','password':self.NEW,'current_password':self.OLD},a,c)
        with self.assertRaises(Denied): self.post('/api/account/manage',{'username':'admin','action':'delete','current_password':self.OLD,'confirm':True},a,c)
        self.assertEqual(len(self.req('/api/account/list',t=a)['accounts']),2)
        self.post('/api/account/manage',{'username':'viewer','action':'disable','current_password':self.OLD,'confirm':True},a,c)
        with self.assertRaises(Denied): self.req('/api/state',t=v)
        with self.assertRaises(Denied): self.login_as('viewer',self.V)
        self.post('/api/account/manage',{'username':'viewer','action':'enable','current_password':self.OLD,'confirm':True},a,c)
        v,vc=self.login_as('viewer',self.V)
        self.post('/api/account/manage',{'username':'viewer','action':'reset','password':self.NEW,'current_password':self.OLD,'confirm':True},a,c)
        with self.assertRaises(Denied): self.req('/api/state',t=v)
        v,_=self.login_as('viewer',self.NEW)
        self.post('/api/account/revoke',{'username':'viewer','current_password':self.OLD,'confirm':True},a,c)
        with self.assertRaises(Denied): self.req('/api/state',t=v)
        self.post('/api/account/manage',{'username':'viewer','action':'delete','current_password':self.OLD,'confirm':True},a,c)
        self.assertEqual(len(self.req('/api/account/list',t=a)['accounts']),1)
    def test_auth_failure_does_not_replace_credentials(self):
        self.auth.add_viewer('viewer',self.V); t,_=self.login();before=read(self.authfile)
        with patch('auth.put',side_effect=OSError('synthetic disk error')),self.assertRaises(OSError): self.auth.change_admin(self.NEW)
        self.assertEqual(read(self.authfile),before)
        with self.assertRaises(Denied): self.req('/api/state',t=t)
        self.login()
    def test_account_reauth_rate_persists(self):
        t,c=self.login()
        for _ in range(5):
            with self.assertRaises(Denied): self.post('/api/account/password',{'current_password':'bad','password':self.NEW},t,c)
        remote=Auth(self.authfile)
        with self.assertRaises(Denied): remote.login(self.peer,self.host,self.origin,'admin',self.OLD)
    def test_roaming_and_sleep_not_attack(self):
        self.create(); pub=self.model.state()['peers'][0]['public_key']
        now=int(time.time())
        with patch.object(self.wg,'stats',return_value={pub:{'endpoint':'192.0.2.1:51820','hs':now,'rx':1,'tx':1}}): self.model.mutate('trust',{'key':pub})
        with patch.object(self.wg,'stats',return_value={pub:{'endpoint':'192.0.2.2:11111','hs':now-90000,'rx':1,'tx':1}}):
            r=self.model.state()['peers'][0];self.assertTrue(r['endpoint_changed']);self.assertEqual(r['risk'],0);self.assertEqual(r['status'],'STALE');self.assertEqual(r['mode'],'split')
    def test_drift_returns_unknown_without_apply(self):
        self.wg.raw=self.wg.raw.replace('51820','51821')
        t,c=self.login(); count=self.wg.applies
        d=self.req('/api/state',t=t)
        self.assertTrue(d['unavailable']);self.assertNotEqual(d['intelligence']['status'],'PASS');self.assertEqual(self.wg.applies,count)
    def test_newest_bad_not_hidden_by_older(self):
        good=self.bc.create()
        bad=self.bc.create()
        # Explicit mtime reliably newest.
        p=self.bc.dir/bad;os.utime(p,(time.time()+1,time.time()+1));write(p,b'broken')
        self.assertEqual(self.api.backup_summary()['status'],'FAIL')
        self.assertTrue(self.bc.verify(good)['manifest'])
    def test_initial_backup_checkpoint_is_verified_and_idempotent(self):
        from migration import initial_backup,BACK
        calls=[]
        def svc(*args):calls.append(args);self.bc.create()
        initial_backup(self.p,svc,self.bc.dir)
        initial_backup(self.p,svc,self.bc.dir)
        self.assertEqual(calls,[('start',BACK)])
        self.assertTrue(get(self.p/'initial-backup-v1.4.json')['verified'])
    def test_initial_backup_failure_leaves_checkpoint_uncommitted(self):
        from migration import initial_backup
        with self.assertRaises(Refused):
            initial_backup(self.p,lambda *args:None,self.bc.dir)
        self.assertFalse((self.p/'initial-backup-v1.4.json').exists())
    def test_encrypted_export_actual_aes_gcm_ticket_and_rehearsal(self):
        n=self.bc.create();a,c=self.login()
        with patch('encrypted_backup.resources'):
            d=self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)['result']
            self.assertEqual(d['rehearsal'],'ISOLATED_FILES_ONLY')
            path=self.api.exports.dir/(d['id']+'.gvb')
            self.assertEqual(checksum(path),(d['sha256'],d['size']))
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            self.assertNotIn(b'PrivateKey',read(path))
            self.assertEqual(self.req(d['url'],t=a)['sha256'],d['sha256'])
            b,_=self.login()
            with self.assertRaises(Refused):self.req(d['url'],t=b)
            proof=self.post('/api/backup/rehearsal-encrypted',{'id':d['id'],'sha256':d['sha256'],'current_password':self.OLD,'passphrase':self.PH},a,c)['result']
            self.assertEqual(proof['rollback'],'STAGING_REMOVED')
            self.assertEqual(proof['actual_restore'],'NOT_TESTED')
            with self.assertRaises(Refused): self.api.exports.rehearsal(d['id'],a,d['sha256'],'synthetic-wrong-phrase')
            with self.assertRaises(Refused): self.api.exports.rehearsal(d['id'],a,'0'*64,self.PH)
            self.assertFalse(any(p.name.startswith('.work-') for p in self.api.exports.dir.iterdir()))
            self.assertTrue(self.bc.verify(n)['manifest'])
            self.assertNotIn(self.PH.encode(),read(self.authfile))
            self.auth.revoke('admin')
            with self.assertRaises(Denied): self.req(d['url'],t=a)
    def test_export_current_password_and_separate_phrase(self):
        a,c=self.login(); n=self.bc.create()
        with self.assertRaises(Denied):self.post('/api/backup/export',{'file':n,'current_password':'bad','passphrase':self.PH},a,c)
        with self.assertRaises(Refused):self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.OLD},a,c)
        self.assertIsNone(self.api.exports)
    def test_export_expiry_and_tamper(self):
        n=self.bc.create();a,c=self.login()
        with patch('encrypted_backup.resources'):
            d=self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)['result']
        store=self.api.exports;path=store.dir/(d['id']+'.gvb');raw=read(path)
        write(path,raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaises(Refused):store.info(d['id'],a)
        with patch.object(store,'clock',return_value=store.clock()+601):
            store.clean();self.assertFalse(path.exists())
    def test_aead_tamper_even_with_recomputed_ciphertext_checksum(self):
        n=self.bc.create();a,c=self.login()
        with patch('encrypted_backup.resources'):
            d=self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)['result']
            store=self.api.exports;path=store.dir/(d['id']+'.gvb');raw=read(path)
            write(path,raw[:-1]+bytes([raw[-1]^1]))
            forged=checksum(path)[0]
            with self.assertRaises(Refused):
                verified_rehearsal(path,forged,self.PH,store.dir)
            self.assertFalse(any(q.name.startswith('.work-') for q in store.dir.iterdir()))
            self.assertTrue(self.bc.verify(n)['manifest'])
    def test_export_rejects_symlink_and_hardlink(self):
        n=self.bc.create();a,c=self.login()
        src=self.bc.dir/n;other=self.bc.dir/'fixture-other';os.link(src,other)
        with patch('encrypted_backup.resources'),self.assertRaises(Refused):
            self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)
        other.unlink();src.rename(other);src.symlink_to(other)
        with patch('encrypted_backup.resources'),self.assertRaises((Refused,OSError)):
            self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)
        self.assertTrue(other.is_file())
    def test_export_http_stream_admin_and_viewer(self):
        self.auth.add_viewer('viewer',self.V);v,_=self.login_as('viewer',self.V)
        a,c=self.login();n=self.bc.create()
        with patch('encrypted_backup.resources'):
            d=self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)['result']
        def rpc(q):
            try:return self.api.response(**dict(q,peer=self.peer))
            except (Denied,Refused):return {'ok':False}
        with patch.object(web,'peer_ok',return_value=True),patch.object(web,'rpc',side_effect=rpc):
            srv=web.Server(('127.0.0.1',0),web.Handler);th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
            try:
                def fetch(token):
                    con=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
                    con.request('GET',d['url'],headers={'Host':self.host,'Cookie':'golden_session='+token})
                    r=con.getresponse();data=r.read();headers=dict(r.getheaders());con.close();return r.status,data,headers
                self.assertEqual(fetch(v)[0],403)
                status,body,headers=fetch(a);self.assertEqual(status,200)
                self.assertEqual(hashlib.sha256(body).hexdigest(),d['sha256']);self.assertEqual(headers['Cache-Control'],'no-store')
                self.assertTrue(headers['Content-Disposition'].endswith('.gvb"'))
            finally:srv.shutdown();srv.server_close();th.join()
    def test_memory_gate_and_legacy_no_export(self):
        n=self.bc.create();a,c=self.login()
        with patch('encrypted_backup.resources',side_effect=Refused('low memory')),self.assertRaises(Refused):
            self.post('/api/backup/export',{'file':n,'current_password':self.OLD,'passphrase':self.PH},a,c)
        self.assertFalse(any(self.api.exports.dir.iterdir()))
        self.assertTrue(self.bc.verify(n)['manifest'])

class IntelligenceTests(unittest.TestCase):
    def health(self,now=1000):
        return {'fresh':True,'time':now,'checks':dict.fromkeys(PROBES,True),'extra':{'version':1,'time':now,'units':dict.fromkeys(UNIT_LABELS,'active'),'mem_available_mib':300,'disk_free_mib':2000,'dns_policy':True,'dns_aggregate':{'status':'PASS','total':5,'blocked':2,'percent':40,'time':now}}}
    def test_healthy_three_answers_and_scope(self):
        h=self.health();s={'peers':[{'ip':'10.66.66.7','mode':'split','managed':True,'status':'LIVE'}]}
        i=interpret(h,s,{'status':'PASS'},'10.66.66.7',1000)
        self.assertEqual(i['status'],'PASS');self.assertIn('HOME+',i['protection']);self.assertIn('Chưa xác minh',i['protection']);self.assertIn('Không cần làm gì',i['action'])
        s['peers'][0]['mode']='full';self.assertIn('IPv6 bị chặn',interpret(h,s,{'status':'PASS'},'10.66.66.7',1000)['protection'])
    def test_dependency_fault_and_stale(self):
        h=self.health();h['checks']['Unbound']=False;h['checks']['Pi-hole DNS']=False
        i=interpret(h,{}, {'status':'PASS'},'10.66.66.7',1000)
        self.assertEqual(i['title'],'Unbound')
        h['fresh']=False
        i=interpret(h,{}, {'status':'PASS'},'10.66.66.7',1000)
        self.assertEqual(i['status'],'UNKNOWN');self.assertEqual(i['dns']['status'],'UNKNOWN')
    def test_backup_failure_and_resource_watch(self):
        h=self.health();h['extra']['mem_available_mib']=100
        i=interpret(h,{}, {'status':'FAIL','evidence':'newest bad'},'10.66.66.7',1000)
        self.assertEqual(i['title'],'Backup nội bộ')
        self.assertEqual(interpret(h,{}, {'status':'PASS'},'10.66.66.7',1000)['title'],'RAM khả dụng')
    def test_dns_aggregate_privacy_and_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'db'
            with sqlite3.connect(f) as c:
                c.execute('CREATE TABLE counters(id INTEGER,value INTEGER)');c.executemany('INSERT INTO counters VALUES(?,?)',[(0,100),(1,25)])
                c.execute('CREATE TABLE queries(domain,client)');c.execute("INSERT INTO queries VALUES('synthetic.private.example','192.0.2.5')")
            config={'misc.privacylevel':'2','dns.queryLogging':'false','files.database':str(f),'database.maxDBdays':'7'}
            raw=f.read_bytes();s=dns_aggregate(config.get,f)
            self.assertEqual((s['total'],s['blocked'],s['percent']),(100,25,25))
            self.assertNotIn('synthetic.private',json.dumps(s));self.assertEqual(f.read_bytes(),raw)
            for level in ('0','1','3'):
                self.assertEqual(dns_aggregate({**config,'misc.privacylevel':level}.get,f)['status'],'UNKNOWN')
            self.assertEqual(dns_aggregate({**config,'dns.queryLogging':'true'}.get,f)['status'],'UNKNOWN')
            with sqlite3.connect(f) as c:c.execute('UPDATE counters SET value=1 WHERE id=0')
            self.assertEqual(dns_aggregate(config.get,f)['status'],'UNKNOWN')
    def test_trial_entry_requires_explicit_opt_in(self):
        with patch.object(sys,'argv',['installer.py','--bootstrap']),patch.object(installer,'load',side_effect=AssertionError('must not read state')):
            with self.assertRaises(installer.Stop):installer.main()

    def test_confirm_exact_host_without_hardcoded_hostname(self):
        import contextlib,io
        for host in ('vpn-new','fresh-lab.example.net'):
            with (patch.object(installer.socket,'gethostname',return_value=host),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertFalse(installer.confirm_fresh_install(lambda prompt:'INSTALL'))
                self.assertFalse(installer.confirm_fresh_install(lambda prompt:'INSTALL wrong-host'))
                self.assertTrue(installer.confirm_fresh_install(lambda prompt:'INSTALL '+host))
