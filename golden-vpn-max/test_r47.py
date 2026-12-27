import unittest
from pathlib import Path
from test_max import Fixtures
from broker import API
from auth import Auth,Denied
from safeio import get,put
import installer,web

class R47(unittest.TestCase):
    def setUp(self):
        Fixtures.setUp(self); self.create=lambda n='alpha',mode='split',expiry='forever':Fixtures.create(self,n,mode,expiry); self.create('alpha'); self.create('beta','full')
        self.api=API(self.auth,self.model,self.bc,self.status)  # default WireGuard Only
        d=get(self.model.db)
        # alpha=10.66.66.10 HOME-like, beta=10.66.66.11 Full-like; grant both owner profiles
        for n in ('alpha','beta'): d['clients'][n]['dashboard_admin']=True
        put(self.model.db,d)
    def session(self,peer):
        return self.api.response('/api/session','GET',{},peer,self.host,'',self.origin,'')
    def test_both_profiles_bypass_password_and_password_login_disabled(self):
        for peer in ('10.66.66.10','10.66.66.11'):
            d=self.session(peer); self.assertTrue(d['ok']); self.assertEqual(d['role'],'admin'); self.assertEqual(d['auth_method'],'wireguard'); self.assertTrue(d['token'])
            with self.assertRaises(Denied):
                self.api.response('/api/login','POST',{'username':'admin','password':'synthetic-password-for-test'},peer,self.host,'',self.origin,'')
    def test_non_admin_and_public_peer_denied(self):
        self.create('guest')  # 10.66.66.12, dashboard_admin=False by default
        for peer in ('10.66.66.12','10.66.66.99','203.0.113.9','10.66.66.1'):
            with self.assertRaises(Denied): self.session(peer)
            with self.assertRaises(Denied):
                self.api.response('/api/state','GET',{},peer,self.host,'',self.origin,'')
    def test_csrf_and_dangerous_confirmation_retained(self):
        d=self.session('10.66.66.10'); t,c=d['token'],d['csrf']
        with self.assertRaises(Denied):
            self.api.response('/api/account/revoke','POST',{'username':'admin','confirm':True},'10.66.66.10',self.host,t,self.origin,'wrong')
        with self.assertRaises(Denied):  # no confirmation dialog result
            self.api.response('/api/account/revoke','POST',{'username':'admin'},'10.66.66.10',self.host,t,self.origin,c)
        self.assertTrue(self.api.response('/api/account/revoke','POST',{'username':'admin','confirm':True},'10.66.66.10',self.host,t,self.origin,c)['ok'])
    def test_reboot_logic_new_broker_session(self):
        api2=API(Auth(self.authfile),self.model,self.bc,self.status)
        d=api2.response('/api/session','GET',{},'10.66.66.11',self.host,'',self.origin,'')
        self.assertTrue(d['ok'])
    def test_bind_firewall_and_transition_pins(self):
        self.assertEqual(web.SERVER,'10.66.66.1')
        fw=Path('firewall.sh').read_text()
        self.assertIn('-i wg0 -s 10.66.66.0/24 -d 10.66.66.1 -p tcp --dport 8888 -j ACCEPT',fw)
        self.assertIn('--dports 53,80,443,5335,8080,8443,8888 -j DROP',fw)
        self.assertEqual(installer.R46_PROGRAM_SHA256['installer.py'],'68cff05b7a2507b26737f066e7daa042e16b4f18f8e35fe1b2b5a3596187ab93')
        self.assertEqual(installer.R45_WGONLY_PROGRAM_SHA256['installer.py'],'cbb9181abf150c51c5d3c771eefc083ffd0e2613eec652ac442cd967d13f3efc')
        self.assertEqual(set(installer.R46_PROGRAM_SHA256),set(installer.R45_WGONLY_PROGRAM_SHA256))
    def test_reboot_ordering_cycle_broken(self):
        # Upstream: wg After nss-lookup; pihole Before nss-lookup.
        # The full wg instance omits the template's nss-lookup edge.
        self.assertNotIn('nss-lookup',installer.WG_UNIT)
        self.assertIn('After=golden-clean-firewall.service wg-quick@wg0.service',installer.PIHOLE_DROPIN)
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); calls=[]
            for rel,text in (('wg-quick@wg0.service.d/golden-clean.conf',installer.WG_DROPIN),('pihole-FTL.service.d/golden-clean.conf',installer.PIHOLE_DROPIN_OLD)):
                p=root/rel; p.parent.mkdir(parents=True); p.write_text(text)
            marker=root/'migration-done.json';marker.write_text('{"version":"1.4"}')
            installer.ensure_boot_units({'done':['wireguard','dns','golden']},root=root,execute=lambda *a:calls.append(a),marker=marker)
            self.assertEqual((root/'pihole-FTL.service.d/golden-clean.conf').read_text(),installer.PIHOLE_DROPIN)
            starts=[a[1] for a in calls if a[0]=='start']
            self.assertEqual(starts,['golden-clean-firewall.service','wg-quick@wg0.service','unbound.service','pihole-FTL.service','golden-max-broker.service','golden-clean-dashboard.service'])
if __name__=='__main__': unittest.main()
