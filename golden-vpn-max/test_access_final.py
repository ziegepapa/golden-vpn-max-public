"""Defensive access-policy regression; synthetic peers/HTTP loopback only."""
import http.client
import json
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import test_max
import model
from auth import Denied
from broker import API, ASSET_ADMISSION_ROUTE, PASSWORD_FALLBACK_ROUTE, wireguard_only_mode
from model import Refused
from safeio import get, put, write
import web


class AccessFinal(unittest.TestCase):
    def setUp(self):
        test_max.Fixtures.setUp(self)
        self.model.mutate('create',{'name':'alpha','mode':'split'})
        self.model.mutate('create',{'name':'beta','mode':'full'})
        self.model.mutate('create',{'name':'guest','mode':'split'})
        self.owner='10.66.66.10'
        self.secondary='10.66.66.11'
        self.guest='10.66.66.12'
        d=get(self.model.db)
        for label in ('alpha','beta'):
            d['clients'][label]['dashboard_admin']=True
        put(self.model.db,d)
        self.api=API(self.auth,self.model,self.bc,self.status)

    def req(self,route,peer=None,method='GET',b=None,t='',c=''):
        return self.api.response(route,method,b or {},peer or self.owner,self.host,t,self.origin,c)

    def test_password_fallback_configuration_explicit_boolean(self):
        self.assertTrue(wireguard_only_mode({}))
        self.assertFalse(wireguard_only_mode({'dashboard_password_fallback':True}))
        self.assertTrue(wireguard_only_mode({'dashboard_password_fallback':False}))
        with self.assertRaises(Refused):
            wireguard_only_mode({'dashboard_password_fallback':'true'})

    def test_asset_access_does_not_create_session_and_guest_denied(self):
        self.assertTrue(self.req(ASSET_ADMISSION_ROUTE)['ok'])
        self.assertEqual(self.auth.sessions,{})
        with self.assertRaises(Denied): self.req(ASSET_ADMISSION_ROUTE,self.guest)
        with self.assertRaises(Denied): self.req(PASSWORD_FALLBACK_ROUTE)

    def test_password_session_cannot_access_api_in_wireguard_mode(self):
        token,csrf=self.auth.login(self.owner,self.host,self.origin,'admin','synthetic-password-for-test')
        with self.assertRaises(Denied): self.req('/api/state',t=token,c=csrf)
        self.assertEqual(self.req('/api/session',t=token)['auth_method'],'wireguard')

    def test_owner_token_never_follows_ip_across_key_rotation(self):
        grant=self.req('/api/session')
        self.assertTrue(self.req('/api/state',t=grant['token'])['ok'])
        self.model.mutate('rotate',{'name':'alpha'},self.secondary)
        with self.assertRaises(Denied): self.req('/api/state',t=grant['token'])
        self.owner=next(x['ip'] for x in self.model.state()['clients'] if x['name']=='alpha')
        new=self.req('/api/session')
        self.assertNotEqual(new['token'],grant['token'])
        self.assertTrue(self.req('/api/state',t=new['token'])['ok'])

    def test_legacy_reused_label_is_not_authority(self):
        legacy=self.p/'owner-originals'; legacy.mkdir(0o700)
        p=self.model.build('10.66.66.7','split')['profile']
        write(legacy/'HOME+.conf',p.encode())
        d=get(self.model.db); c=d['clients'].pop('guest')
        c.pop('dashboard_admin');d['clients']['HOME+']=c
        put(self.model.db,d)
        with patch.object(model,'OWNER_DIR',legacy):
            self.assertTrue(self.model.dashboard_grant('HOME+',{'profile':p}))
            self.assertFalse(self.model.dashboard_grant('HOME+',c))
            with self.assertRaises(Denied): self.req('/api/session',self.guest)

    def test_legacy_owner_with_exact_original_matches_without_db_rewrite(self):
        d=get(self.model.db)
        original=self.model.build('10.66.66.7','split')
        pub,peer=self.model.profile(original['profile'])
        all_peers=self.model.check(self.model.readconf());all_peers[pub]=peer
        # Fixture setup writes its own original state, not the software under test.
        from model import render, stripped
        raw=render(self.model.readconf(),all_peers)
        write(self.conf,raw.encode());self.wg.apply(stripped(raw))
        original.pop('dashboard_admin');d['clients']['HOME+']=original;put(self.model.db,d)
        legacy=self.p/'owner-originals';legacy.mkdir(0o700)
        write(legacy/'HOME+.conf',original['profile'].encode())
        before=self.model.db.read_bytes()
        with patch.object(model,'OWNER_DIR',legacy):
            self.assertTrue(self.req('/api/session','10.66.66.7')['ok'])
            self.assertEqual(before,self.model.db.read_bytes())

    def test_dangerous_profile_changes_require_real_confirmation_field(self):
        s=self.req('/api/session')
        for action in ('create','enable','disable','delete','expose','rotate'):
            with self.subTest(action=action),self.assertRaises(Denied):
                self.req('/api/client/'+action,method='POST',b={'name':'guest','confirm':'yes'},t=s['token'],c=s['csrf'])
        with self.assertRaises(Denied):
            self.req('/api/recovery/restore',method='POST',b={'name':'new'},t=s['token'],c=s['csrf'])
        self.assertTrue(self.req('/api/client/disable',method='POST',b={'name':'guest','confirm':True},t=s['token'],c=s['csrf'])['ok'])

    def test_backup_current_password_is_not_required_but_cannot_be_backup_phrase(self):
        s=self.req('/api/session')
        with self.assertRaisesRegex(Refused,'passphrase'):
            self.req('/api/backup/export',method='POST',b={'confirm':True,'passphrase':'synthetic-password-for-test'},t=s['token'],c=s['csrf'])
        name=self.bc.create()
        response=self.req('/api/backup/export',method='POST',b={'confirm':True,'file':name,'passphrase':'synthetic-different-backup-phrase'},t=s['token'],c=s['csrf'])
        self.assertTrue(response['ok'])

    def test_http_owner_guest_public_and_fallback_landing(self):
        class FixtureHandler(web.Handler):
            def setup(inner):
                super().setup()
                # Loopback harness presents a controlled post-WireGuard socket source.
                inner.client_address=(FixtureHandler.peer,0)
        FixtureHandler.peer=self.owner
        api=self.api
        def rpc(q):
            if q.get('method')=='HEALTH': return api.health()
            try: return api.response(**q)
            except Denied: return {'ok':False}

        def request(path,method='GET',body=None,headers=None):
            cn=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=4)
            try:
                cn.request(method,path,body=json.dumps(body) if body is not None else None,headers={'Host':self.host,**(headers or {})})
                result=cn.getresponse()
                return result.status,result.getheader('Set-Cookie'),result.read()
            finally: cn.close()

        with patch.object(web,'rpc',rpc),web.Server(('127.0.0.1',0),FixtureHandler) as srv:
            th=threading.Thread(target=srv.serve_forever,daemon=True); th.start()
            try:
                for peer in (self.owner,self.secondary):
                    FixtureHandler.peer=peer
                    code,cookie,body=request('/healthz')
                    self.assertEqual((code,cookie,json.loads(body)),(200,None,{'ok':True,'fresh':True}))
                    code,cookie,body=request('/')
                    self.assertEqual(code,200)
                    self.assertIn(b'data-view="overview"',body)
                    self.assertIn(b'name="golden-auth" content="wireguard"',body)
                    self.assertNotIn(b'id="loginForm"',body)
                    ck=cookie.split(';',1)[0]
                    self.assertEqual(request('/api/state',headers={'Cookie':ck})[0],200)
                sample=get(self.status)
                put(self.status,{**sample,'time':0})
                code,cookie,body=request('/healthz')
                self.assertEqual((code,cookie,json.loads(body)),(503,None,{'ok':False,'fresh':False}))
                put(self.status,sample)
                FixtureHandler.peer=web.SERVER
                code,cookie,body=request('/healthz')
                self.assertEqual((code,cookie,json.loads(body)),(200,None,{'ok':True,'fresh':True}))
                self.assertEqual(request('/')[0],403)
                for peer in (self.guest,'203.0.113.1'):
                    FixtureHandler.peer=peer
                    for path in ('/','/healthz','/api/state','/static/session.js','/client/alpha.conf'):
                        self.assertEqual(request(path,headers={'Cookie':ck})[0],403)
                # Switch is explicit; same public socket source remains blocked.
                api=API(self.auth,self.model,self.bc,self.status,wireguard_only=wireguard_only_mode({'dashboard_password_fallback':True}))
                self.assertEqual(request('/')[0],403)
                FixtureHandler.peer=self.owner
                code,_,body=request('/')
                self.assertEqual(code,200)
                self.assertIn(b'id="loginForm"',body)
                self.assertEqual(request('/static/session.js')[0],200)
                self.assertEqual(request('/static/golden-final.js')[0],403)
                self.assertEqual(request('/api/state')[0],403)
                self.assertEqual(request('/healthz')[0],403)
                code,cookie,_=request('/api/login','POST',{'username':'admin','password':'synthetic-password-for-test'},{'Origin':self.origin,'Content-Type':'application/json'})
                self.assertEqual(code,200)
                saved_cookie={'Cookie':cookie.split(';',1)[0]}
                self.assertEqual(request('/api/state',headers=saved_cookie)[0],200)
                code,_,body=request('/healthz',headers=saved_cookie)
                self.assertEqual((code,json.loads(body)),(200,{'ok':True,'fresh':True}))
                self.auth.add_viewer('readtester','this-is-synthetic-credential')
                vt,_=self.auth.login(self.owner,self.host,self.origin,'readtester','this-is-synthetic-credential')
                self.assertEqual(request('/healthz',headers={'Cookie':'golden_session='+vt})[0],403)
            finally: srv.shutdown(); th.join()
