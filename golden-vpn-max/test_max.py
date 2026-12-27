import base64, tempfile,sys,unittest,os,json,hashlib,copy,io,tarfile,threading,http.client,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'max'))
from model import Model,Refused,peer_map,stripped,key,ipset
from safeio import mkdir,read,write,get,put
from auth import Auth,initialize,Denied
from backups import Backups
from broker import API,ACTIONS,GETS,POSTS
import web,migration
from traffic import sample

def fakekey(n):return base64.b64encode(hashlib.sha256(('fixture-'+str(n)).encode()).digest()).decode()
class FakeWG:
    def __init__(self): self.i=0; self.raw=''; self.fail=False; self.applies=0
    def pub(self,k):return fakekey(k)
    def gen(self):self.i+=1;return fakekey(self.i)
    def psk(self):return self.gen()
    def get(self):return self.raw
    def apply(self,raw):
        self.applies+=1;self.raw=raw
        if self.fail:self.fail=False;raise Refused('simulated partial live failure')
    def stats(self):return {k:{'endpoint':'','hs':0,'rx':16,'tx':8} for k in peer_map(self.raw,True)[1]}
class Fixtures(unittest.TestCase):
    def setUp(self):
        previous_umask=os.umask(0o077); self.addCleanup(os.umask,previous_umask)
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
        import broker
        gate=patch.object(broker,'UPGRADE_GATE',self.p/'upgrade-v14-pending')
        gate.start();self.addCleanup(gate.stop)
        self.assertFalse(broker.upgrade_pending())
        self.wg=FakeWG();self.conf=self.p/'wg0.conf';self.raw='[Interface]\nAddress = 10.66.66.1/24, fd66:66:66::1/64\nListenPort = 51820\nPrivateKey = '+fakekey(900)+'\n'
        write(self.conf,self.raw.encode());self.wg.raw=stripped(self.raw)
        self.model=Model(self.p,self.conf,self.wg,'vpn.example.test');self.model.initialize({})
        self.authfile=self.p/'auth.json';initialize(self.authfile,'synthetic-password-for-test');self.auth=Auth(self.authfile)
        self.peer='10.66.66.20';self.host='10.66.66.1:8888';self.origin='http://'+self.host
        self.bc=Backups(self.p/'backups',lambda:{'etc/wireguard/wg0.conf':read(self.conf),'fixture.json':b'{}'})
        from agent_services import boot_id
        self.status=self.p/'status.json';put(self.status,{'boot_id':boot_id(),'time':int(time.time()),'checks':{k:True for k in ('Unbound','Pi-hole DNS','Chặn quảng cáo','Apple allowlist','WireGuard','Tường lửa')}})
        put(self.p/'settings.json',{'endpoint':'vpn.example.test','wan':'fixture0','telegram':False,'dashboard_password_fallback':True})
        self.telegram_private=self.p/'telegram';mkdir(self.telegram_private)
        self.telegram_fixture=broker.TelegramSetup(private=self.telegram_private,legacy=self.p/'legacy-telegram.json',system=lambda *a,**k:(1,'inactive'))
        self.api=API(self.auth,self.model,self.bc,self.status,wireguard_only=False,telegram_setup=self.telegram_fixture)  # legacy password-fallback fixture; R4.7 default covered in test_r47
    def login(self):return self.auth.login(self.peer,self.host,self.origin,'admin','synthetic-password-for-test')
    def req(self,route,method='GET',b=None,t='',c='',origin=None):
        return self.api.response(route,method,b or {},self.peer,self.host,t,origin or self.origin,c)
    def create(self,n='alpha',mode='split',expiry='forever'):return self.model.mutate('create',{'name':n,'mode':mode,'expiry':expiry})
    def test_isolated_upgrade_gate_blocks_reads_and_writes(self):
        import broker
        t,c=self.login()
        self.assertTrue(self.req('/api/state',t=t)['ok'])
        broker.UPGRADE_GATE.write_text('fixture')
        for path,method,b in (('/api/state','GET',{}),('/api/client/create','POST',{'name':'gate-test','mode':'split'})):
            with self.assertRaises(Refused):self.req(path,method,b,t,c)
        broker.UPGRADE_GATE.unlink()
        self.assertTrue(self.req('/api/state',t=t)['ok'])
        self.assertNotIn('gate-test',get(self.model.db)['clients'])
    def test_auth_no_auto_admin(self):
        for p in GETS:
            with self.assertRaises(Denied): self.req(p)
    def test_viewer_and_admin(self):
        self.auth.add_viewer('viewer','synthetic-viewer-password')
        t,c=self.auth.login(self.peer,self.host,self.origin,'viewer','synthetic-viewer-password')
        self.assertTrue(self.req('/api/state',t=t)['ok'])
        for p in POSTS-{'/api/logout'}:
            with self.assertRaises(Denied):self.req(p,'POST',t=t,c=c)
        with self.assertRaises(Denied):self.req('/client/alpha.conf',t=t)
    def test_login_no_get_fallback(self):
        self.assertIn('method="post" action="/api/login"',web.LOGIN)
        self.assertIn('type="submit" disabled',web.LOGIN)
        self.assertIn('<noscript>',web.LOGIN)
    def test_viewer_page_server_guard(self):
        for file in set(web.PAGES.values()):
            html,_=web.page(file,{'csrf':'synthetic','role':'viewer'})
            self.assertIn('<body data-golden-role="viewer">',html)
            self.assertIn('body[data-golden-role="viewer"] [data-admin-only]{display:none!important}',html)
            self.assertIn('name="golden-role" content="viewer"',html)
        html,_=web.page('lts.html',{'csrf':'synthetic','role':'admin'})
        self.assertIn('<body data-golden-role="admin">',html)
        for tab in ('overview','vpn','server','settings'):
            self.assertIn(f'data-view="{tab}"',html)
        script=(Path(__file__).parent/'max/static/golden-final.js').read_text()
        self.assertIn('profile:"settings/profile"',script)
        self.assertIn('data-admin-only',script)
        self.assertIn('repair-safe',script)
    def test_csrf_origin_host_peer(self):
        t,c=self.login()
        with self.assertRaises(Denied):self.req('/api/client/create','POST',{},t,'wrong')
        with self.assertRaises(Denied):self.req('/api/client/create','POST',{},t,c,'http://evil.test')
        with self.assertRaises(Denied):self.auth.authorize(self.peer,'evil.test',t)
        with self.assertRaises(Denied):self.auth.authorize('10.66.66.21',self.host,t)
    def test_revocation(self):
        t,c=self.login();self.req('/api/logout','POST',t=t,c=c)
        with self.assertRaises(Denied):self.req('/api/state',t=t)
    def test_restart_rate(self):
        for n in range(5):
            with self.assertRaises(Denied): self.auth.login(self.peer,self.host,self.origin,'admin','bad')
        b=Auth(self.authfile)
        with self.assertRaises(Denied):b.login(self.peer,self.host,self.origin,'admin','synthetic-password-for-test')
    def test_session_timeout(self):
        t,c=self.login()
        with patch.object(self.auth,'clock',return_value=time.time()+901):
            with self.assertRaises(Denied):self.req('/api/state',t=t)
    def test_hash_salt(self):
        raw=read(self.authfile);self.assertNotIn(b'synthetic-password-for-test',raw)
        entry=get(self.authfile)['accounts']['admin'];self.assertEqual(len(entry['salt']),64)
    def test_create_and_unique(self):
        self.create();self.create('beta','full')
        d=self.model.state();self.assertEqual(d['summary']['peers'],2);self.assertEqual(len({r['ip'] for r in d['peers']}),2)
        self.assertIn('0.0.0.0/0, ::/0',self.model.config('beta'))
        with self.assertRaises(Refused):self.create()
    def test_names_and_ip(self):
        for n in ('../etc','a/b','a\nX','--x','a..b','<img>'):
            with self.assertRaises(Refused):self.create(n)
        for ip in ('10.66.66.1/32','10.66.66.255/32','0.0.0.0/0','10.66.66.10/32, fd66:66:66::11/128'):
            with self.assertRaises(Refused):ipset(ip)
        with self.assertRaises(Refused):key('abc')
    def test_disable_enable_rotate_delete_restore(self):
        self.create();self.model.mutate('disable',{'name':'alpha'});self.assertEqual(self.model.state()['summary']['peers'],0)
        self.model.mutate('enable',{'name':'alpha'});old=self.model.config('alpha')
        self.model.mutate('rotate',{'name':'alpha'});self.assertNotEqual(old,self.model.config('alpha'))
        self.model.mutate('delete',{'name':'alpha','expected_public_key':get(self.model.db)['clients']['alpha']['pub']});self.assertEqual(self.model.state()['summary']['peers'],0)
        ident=next(iter(get(self.model.db)['deleted']))
        self.model.mutate('restore',{'name':'beta','file':ident});self.assertEqual(self.model.state()['summary']['peers'],1);self.assertNotEqual(old,self.model.config('beta'))
    def test_expose_and_expire(self):
        self.create(expiry='1d');self.model.mutate('expose',{'name':'alpha'})
        with self.assertRaises(Refused):self.model.mutate('enable',{'name':'alpha'})
        self.create('beta',expiry='1d')
        d=get(self.model.db);d['clients']['beta']['expires']=1;put(self.model.db,d);self.model.mutate('expire',{})
        self.assertEqual(self.model.state()['summary']['peers'],0)
    def test_peer_metadata_backup_protect(self):
        self.create();pub=self.model.state()['peers'][0]['public_key']
        self.model.mutate('rename',{'key':pub,'name':'Fixture'})
        self.model.mutate('mark',{'public_key':pub,'enabled':True})
        self.assertEqual(self.model.state()['peers'][0]['name'],'Fixture')
        with self.assertRaises(Refused):self.model.mutate('delete',{'name':'alpha','expected_public_key':get(self.model.db)['clients']['alpha']['pub']})
    def test_self_disconnect(self):
        self.create();addr=self.model.state()['peers'][0]['ip']
        with self.assertRaises(Refused):self.model.mutate('disable',{'name':'alpha'},addr)
    def test_live_failure_rolls_both(self):
        raw=read(self.conf);before=read(self.model.db);live=self.wg.raw
        self.wg.fail=True
        with self.assertRaises(Refused):self.create()
        self.assertTrue(raw==read(self.conf) and before==read(self.model.db) and live==self.wg.raw)
        self.assertFalse(self.model.journal.exists())
    def test_db_failure_rollback(self):
        before=read(self.model.db);old=read(self.conf);live=self.wg.raw
        import model
        real=model.put;once=[True]
        def fail(p,d):
            if p==self.model.db and once[0]:once[0]=False;raise OSError('fixture')
            return real(p,d)
        with patch('model.put',side_effect=fail),self.assertRaises(OSError):self.create()
        self.assertTrue(before==read(self.model.db) and old==read(self.conf) and live==self.wg.raw)
    def test_crash_recovery(self):
        before=get(self.model.db);original=self.wg.raw
        self.create();new=self.conf.read_text();put(self.model.journal,{'old':self.raw,'new':new,'old_live':original,'db':before})
        self.model.recovery();self.assertEqual(self.model.state()['summary']['peers'],0)
    def test_drift_refused(self):
        self.wg.raw=self.wg.raw.replace('51820','51821')
        with self.assertRaises(Refused):self.create()
    def test_symlink_and_hardlink(self):
        p=self.p/'linked';p.symlink_to(self.conf)
        with self.assertRaises(OSError):read(p)
        p.unlink();os.link(self.conf,p)
        with self.assertRaises(ValueError):read(self.conf)
        with self.assertRaises(ValueError):write(self.conf,b'bad')
    def test_redaction_and_route_contract(self):
        self.create();t,c=self.login();private=self.model.config('alpha').split('PrivateKey = ')[1].splitlines()[0]
        self.bc.create()
        for p in GETS:
            d=self.req(p,t=t);self.assertTrue(d.get('ok',True))
            raw=json.dumps(d);self.assertNotIn(private,raw);self.assertNotIn('PresharedKey',raw);self.assertNotIn('PrivateKey',raw)
        q=self.req('/api/client/config','POST',{'name':'alpha'},t,c)
        self.assertNotIn(private,json.dumps(q))
        with self.assertRaises(Refused):self.req('/client/alpha.conf',t=t)
        d=self.req(q['result']['conf_url'],t=t);self.assertIn(private,base64.b64decode(d['base64']).decode())
        # all route names in source contract present; aliases and /healthz handled by web.
        rows=(Path(__file__).parent/'ROUTE_CONTRACT.tsv').read_text().splitlines()[1:]
        for row in rows:
            path,method,*_=row.split('\t')
            self.assertTrue(path in GETS|POSTS|set(web.PAGES)|{'/healthz','/client/<name>.conf','/client/<name>.png','/backup-export/<id>.gvb'},path)
    def test_backup_manifest_and_permissions(self):
        n=self.bc.create();self.assertTrue(self.bc.verify(n)['manifest'])
        self.assertEqual((self.bc.dir/n).stat().st_mode&0o777,0o600)
        self.assertEqual(self.bc.rehearsal(n)['rehearsal'],'ISOLATED_FILES_ONLY')
        self.assertFalse(any(p.name.startswith('.restore-test-') for p in self.bc.dir.iterdir()))
        write(self.bc.dir/n,b'bad')
        with self.assertRaises(Refused):self.bc.verify(n)
    def test_backup_traversal(self):
        n='20260101T000000Z.tar.gz';buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode='w:gz') as t:
            m=tarfile.TarInfo('../evil');m.size=1;t.addfile(m,io.BytesIO(b'x'))
        raw=buf.getvalue();write(self.bc.dir/n,raw);write(self.bc.dir/(n+'.sha256'),(hashlib.sha256(raw).hexdigest()+'  '+n).encode())
        with self.assertRaises(Refused):self.bc.rehearsal(n)
        self.assertFalse((self.p/'evil').exists())
    def test_retention(self):
        for i in range(8):self.bc.create()
        self.assertEqual(len(self.bc.archives()),7)
    def test_traffic_counters(self):
        root=self.p/'net'; stats=root/'wan'/'statistics';stats.mkdir(parents=True)
        boot=self.p/'boot';boot.write_text('fixture-boot')
        for field in ('rx_bytes','tx_bytes'):(stats/field).write_text('100')
        data=sample(self.p/'traffic.json','wan',root,boot,now=lambda:1000)
        self.assertIn('0.000 GiB',data['all'])
        for field in ('rx_bytes','tx_bytes'):(stats/field).write_text('150')
        sample(self.p/'traffic.json','wan',root,boot,now=lambda:1010)
        self.assertEqual(get(self.p/'traffic.json')['all'],100)
        boot.write_text('fixture-reboot')
        for field in ('rx_bytes','tx_bytes'):(stats/field).write_text('20')
        sample(self.p/'traffic.json','wan',root,boot,now=lambda:1020)
        self.assertEqual(get(self.p/'traffic.json')['all'],140)
        self.assertEqual(get(self.p/'traffic.json')['gaps'],1)
    def test_repair_read_only(self):
        t,c=self.login(); self.bc.create()
        config=read(self.conf); db=read(self.model.db); live=self.wg.raw; count=self.wg.applies
        with patch('broker.run',side_effect=AssertionError('Repair executed a command')):
            d=self.req('/api/vpnmax/dashboard/run','POST',{'action':'repair-safe'},t,c)['result']
            self.assertTrue(d['diagnostic_only']); self.assertEqual(d['status'],'PASS')
            self.assertEqual(len(d['checks']),8)
            self.assertEqual(self.req('/api/agent/control','POST',{'action':'repair-safe'},t,c)['result'],d)
            h=get(self.status); h['checks']['Unbound']=False; put(self.status,h)
            d=self.req('/api/vpnmax/dashboard/run','POST',{'action':'repair-safe'},t,c)['result']
            self.assertEqual(d['status'],'CHECK')
            self.assertEqual(d['checks'][0]['status'],'CHECK')
            self.assertIn('127.0.0.1:5335',d['checks'][0]['proposal'])
            h['time']=1; put(self.status,h)
            d=self.req('/api/vpnmax/dashboard/run','POST',{'action':'repair-safe'},t,c)['result']
            self.assertFalse(d['fresh']); self.assertEqual(d['checks'][0]['status'],'UNKNOWN')
        self.assertTrue(config==read(self.conf) and db==read(self.model.db) and live==self.wg.raw and count==self.wg.applies)
    def test_recovery_new_ip_key_policy_preserves_live_and_archive(self):
        for mode in ('split','full'):
            n='old-'+mode; live='live-'+mode
            self.create(n,mode); self.create(live,mode)
            original=get(self.model.db)['clients'][n]
            old_pub,old_peer=self.model.profile(original['profile'])
            self.model.mutate('rotate',{'name':n})
            rotated=get(self.model.db)['clients'][n]
            self.model.mutate('delete',{'name':n,'expected_public_key':get(self.model.db)['clients'][n]['pub']})
            before=get(self.model.db); peers=peer_map(self.wg.raw,True)[1]
            archives=before['deleted']
            ident=next(k for k,v in archives.items() if v['profile']==original['profile'])
            result=self.model.mutate('restore',{'name':'new-'+mode,'file':ident})
            new=get(self.model.db); new_pub,new_peer=self.model.profile(new['clients']['new-'+mode]['profile'])
            self.assertNotEqual(new_pub,old_pub); self.assertNotEqual(new_pub,rotated['pub'])
            self.assertFalse(set(old_peer['ips'])&set(new_peer['ips']))
            self.assertEqual(len(new_peer['ips']),2 if mode=='full' else 1)
            self.assertEqual(result['mode'],mode); self.assertIn('nhập vào WireGuard',result['message'])
            self.assertEqual(new['deleted'],archives)
            self.assertEqual(self.model.db.stat().st_mode&0o777,0o600)
            after=peer_map(self.wg.raw,True)[1]
            for k,v in peers.items():self.assertEqual(after[k],v)
    def test_recovery_refuses_reused_public_key(self):
        self.create(); old=get(self.model.db)['clients']['alpha']; private=old['profile'].split('PrivateKey = ')[1].splitlines()[0]
        self.model.mutate('delete',{'name':'alpha','expected_public_key':get(self.model.db)['clients']['alpha']['pub']}); ident=next(iter(get(self.model.db)['deleted']))
        before=read(self.model.db); conf=read(self.conf); live=self.wg.raw
        with patch.object(self.wg,'gen',return_value=private),self.assertRaises(Refused):
            self.model.mutate('restore',{'name':'beta','file':ident})
        self.assertTrue(before==read(self.model.db) and conf==read(self.conf) and live==self.wg.raw)
    def test_web_integration_cookie_csrf(self):
        def fake_rpc(q):
            try:return self.api.response(**q)
            except Denied:return {'ok':False,'error':'Denied'}
            except Refused:return {'ok':False,'error':'Refused'}
        # Loopback synthetic only, no real VPN bind. Patch peer mapping inside this isolated test.
        with patch.object(web,'peer_ok',return_value=True),patch.object(web,'rpc',side_effect=lambda q:fake_rpc(dict(q,peer=self.peer))):
            srv=web.Server(('127.0.0.1',0),web.Handler);th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
            try:
                def request(method,path,b=None,headers=None):
                    c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
                    h={'Host':self.host};h.update(headers or {})
                    c.request(method,path,json.dumps(b) if b is not None else None,h);r=c.getresponse();out=(r.status,dict(r.getheaders()),r.read());c.close();return out
                status,h,_=request('GET','/api/state');self.assertEqual(status,403)
                status,h,_=request('POST','/api/login',{'username':'admin','password':'synthetic-password-for-test'},{'Origin':self.origin,'Content-Type':'application/json'});self.assertEqual(status,200)
                cookie=h['Set-Cookie'];self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie);self.assertNotIn('Secure',cookie)
                headers={'Cookie':cookie.split(';')[0]}
                status,h,body=request('GET','/',headers=headers);self.assertEqual(status,200);self.assertIn(b'Golden VPN',body);self.assertIn('nonce-',h['Content-Security-Policy'])
                status,_,body=request('GET','/api/session',headers=headers);csrf=json.loads(body)['csrf']
                headers.update({'Origin':self.origin,'Content-Type':'application/json'})
                self.assertEqual(request('POST','/api/client/create',{'name':'a','mode':'split'},headers)[0],403)
                headers['X-Golden-CSRF']=csrf;self.assertEqual(request('POST','/api/client/create',{'name':'a','mode':'split'},headers)[0],200)
                self.assertEqual(request('GET','/api/state',headers={'Host':'evil.test'})[0],400)
            finally:srv.shutdown();srv.server_close();th.join()
class MigrationFixtures(unittest.TestCase):
    def setUp(self):
        previous_umask=os.umask(0o077); self.addCleanup(os.umask,previous_umask)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.u=self.p/'units';mkdir(self.u)
        write(self.u/migration.DASH,migration.DASH_OLD);write(self.u/migration.BACK,migration.BACK_OLD)
        self.state={migration.DASH:['active','enabled'],migration.BACK:['inactive','static'],migration.BROKER:['inactive','disabled'],migration.TIMER:['active','enabled']};self.commands=[];self.fail=False
        self.sw=migration.Switch(self.p,self.u,self.svc,lambda old=False:old or not self.fail,lambda:{'protected':'synthetic invariant'})
    def svc(self,act,n=None,check=True):
        self.commands.append((act,n))
        if act=='is-active':return self.state[n][0]
        if act=='is-enabled':return self.state[n][1]
        if act in ('start','restart'):self.state[n][0]='active'
        if act=='stop':self.state[n][0]='inactive'
        if act=='enable':self.state[n][1]='enabled'
        if act=='disable':self.state[n][1]='disabled'
        return ''
    def test_stage_public_modes_under_private_umask(self):
        import stat
        src=self.p/'source';src.mkdir()
        (src/'static').mkdir();(src/'templates').mkdir()
        (src/'static'/'fixture.js').write_text('fixture')
        (src/'templates'/'fixture.html').write_text('fixture')
        actual=tempfile.mkdtemp
        app=self.p/'app'
        with patch.object(migration,'APP',app),patch.object(migration.tempfile,'mkdtemp',side_effect=lambda **kw:actual(prefix=kw['prefix'],dir=self.p)):
            migration.stage(src)
        for directory in (app,app/'static',app/'templates'):
            self.assertEqual(stat.S_IMODE(directory.stat().st_mode),0o755)
        for file in (app/'static'/'fixture.js',app/'templates'/'fixture.html'):
            self.assertEqual(stat.S_IMODE(file.stat().st_mode),0o644)
    def test_public_asset_probe_fail_closed(self):
        with patch.object(migration,'command') as cmd:
            migration.verify_public_assets()
            self.assertEqual(cmd.call_count,9)
            self.assertTrue(all(call.args[:5]==('/usr/sbin/runuser','-u','golden-max-web','--','/usr/bin/test') and call.args[5]=='-r' for call in cmd.call_args_list))
        with patch.object(migration,'command',side_effect=Refused('fixture')):
            with self.assertRaises(Refused): migration.verify_public_assets()
    def test_migration_and_idempotent(self):
        self.assertEqual(self.sw.apply(),'migrated');self.assertEqual(read(self.u/migration.DASH,False),migration.DASH_NEW)
        self.commands.clear();self.assertEqual(self.sw.apply(),'already');self.assertEqual(self.commands,[])
    def test_rollback_health_failure(self):
        self.fail=True
        with self.assertRaises(Refused):self.sw.apply()
        self.assertEqual(read(self.u/migration.DASH,False),migration.DASH_OLD)
        self.assertEqual(read(self.u/migration.BACK,False),migration.BACK_OLD)
        self.assertFalse((self.u/migration.BROKER).exists());self.assertFalse(self.sw.j.exists())
        self.assertFalse(any(n and any(x in n for x in ('wireguard','wg-quick','pihole','unbound','firewall')) for _,n in self.commands))
    def test_interrupted_switch_resume(self):
        d={'units':{migration.DASH:migration.DASH_OLD.decode(),migration.BACK:migration.BACK_OLD.decode(),migration.BROKER:None},'states':self.sw.states(),'protected':{'protected':'synthetic invariant'}}
        put(self.sw.j,d);write(self.u/migration.DASH,migration.DASH_NEW);write(self.u/migration.BROKER,migration.BROKER_NEW)
        self.sw.rollback();self.assertEqual(read(self.u/migration.DASH,False),migration.DASH_OLD)
        self.assertEqual(self.sw.apply(),'migrated')
    def test_foreign_unit_refused(self):
        write(self.u/migration.DASH,b'foreign')
        with self.assertRaises(Refused):self.sw.apply()
        self.assertEqual(read(self.u/migration.DASH,False),b'foreign')
if __name__=='__main__':unittest.main(verbosity=2)
