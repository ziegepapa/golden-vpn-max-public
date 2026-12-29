#!/usr/bin/env python3
import contextlib, io, json, os, tempfile, unittest, subprocess, sys
from pathlib import Path
from unittest.mock import patch
import installer as g
import services as svc

class InstallerTests(unittest.TestCase):
    def test_menu_default_and_invalid(self):
        seq=iter(['9',''])
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(g.menu('Test',{'1':'A','2':'B'},ask=lambda _:next(seq)),'1')
    def test_menu_telegram(self):
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(g.menu('Test',{'1':'A','2':'B','3':'C'},ask=lambda _:'2'),'2')
    def test_endpoint_reject(self):
        for v in ('127.0.0.1','10.66.66.1','1.2.3.999','https://foo.org','abc;sh','foo.org:51820','::1','localhost','foo..org'):
            with self.subTest(v=v), self.assertRaises(g.Stop): g.valid_endpoint(v)
    def test_endpoint_valid(self):
        self.assertEqual(g.valid_endpoint('8.8.8.8'),('8.8.8.8',{'8.8.8.8'}))
        def resolver(*a): return [(0,0,0,'',('8.8.4.4',0))]
        self.assertEqual(g.valid_endpoint('vpn.example.com',resolver),('vpn.example.com',{'8.8.4.4'}))
    def test_no_root(self):
        with patch.dict(os.environ,GOLDEN_LANGUAGE='vi'), patch.object(g.os,'geteuid',return_value=1000), self.assertRaisesRegex(g.Stop,'Thiếu quyền'): g.preflight()
    def test_no_ssh(self):
        with patch.object(g.os,'geteuid',return_value=0), self.assertRaisesRegex(g.Stop,'SSH'): g.preflight(ssh=False)
    def test_checkpoint_resume_and_second_install(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            conf=Path(td)/'state.json'; calls=[]; s={'done':[]}
            def f(name):
                def action(_): calls.append(name)
                return action
            handlers={n:f(n) for n in g.STEPS}
            handlers['wireguard']=lambda _: (_ for _ in ()).throw(g.Stop('simulated interruption'))
            persist=lambda x:g.atomic(conf,json.dumps(x))
            with self.assertRaises(g.Stop): g.run_steps(s,handlers,persist)
            self.assertEqual(json.loads(conf.read_text())['done'],list(g.STEPS[:4]))
            self.assertEqual(conf.stat().st_mode & 0o777,0o600)
            handlers['wireguard']=f('wireguard'); restored=json.loads(conf.read_text()); calls.clear()
            g.run_steps(restored,handlers,persist); self.assertEqual(calls,list(g.STEPS[4:]))
            calls.clear(); g.run_steps(json.loads(conf.read_text()),handlers,persist); self.assertEqual(calls,[])
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'config'; g.atomic(p,'one',replace=False); g.atomic(p,'one',replace=False)
            with self.assertRaises(g.Stop):g.atomic(p,'two',replace=False)
            self.assertEqual(p.read_text(),'one')
    def test_profiles(self):
        d=g.make_profiles('vpn.example.com','SERVER_TEST',[('HOME+',7,'TEST_A','PUB_A','PSK_A'),('Full-Tunnel',8,'TEST_B','PUB_B','PSK_B')])
        self.assertIn('AllowedIPs = 10.66.66.0/24',d['HOME+']); self.assertIn('AllowedIPs = 0.0.0.0/0, ::/0',d['Full-Tunnel'])
        for body in d.values(): self.assertEqual(body.count('DNS = 10.66.66.1'),1); self.assertIn('Endpoint = vpn.example.com:51820',body)
        self.assertNotEqual(d['HOME+'],d['Full-Tunnel'])
    def test_firewall_wait_and_resume(self):
        b=io.StringIO(); seq=iter(['2','3'])
        with patch.dict(os.environ,GOLDEN_LANGUAGE='vi'), contextlib.redirect_stdout(b):
            result=g.finish({},check=lambda _: {'internal':True},handshake=lambda:[False,False],ask=lambda _:next(seq))
        self.assertEqual(result,'pending-client')
        text=b.getvalue()
        self.assertIn('CÀI NỘI BỘ ĐÃ QUA',text)
        self.assertIn('cho phép SSH TCP 22 từ IP quản trị tin cậy và WireGuard UDP 51820',text)
        self.assertIn('0.0.0.0/0 nếu cần đổi mạng',text)
        self.assertIn('Không mở DNS TCP/UDP 53 hoặc Dashboard TCP 8888 ra Internet',text)
        for provider in ('Oracle Cloud','Hetzner','DigitalOcean','Vultr','máy tự quản'):
            self.assertIn(provider,text)
        self.assertIn('không flush hay tắt firewall',text)
        self.assertIn('Không thể xác minh firewall ngoài',text)
        self.assertNotIn('Oracle: Networking',text)
        seq=iter([[True,False],[True,True]])
        with contextlib.redirect_stdout(io.StringIO()), patch.object(g.time,'sleep'):
            self.assertEqual(g.finish({},check=lambda _: {'internal':True},handshake=lambda:next(seq),ask=lambda _:'1'),'client-confirmed')
    def test_health_failure_not_complete(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(g.Stop):g.finish({},check=lambda _:{'internal':False},handshake=lambda:[True,True])
    def test_no_telegram_default(self):
        with patch.object(g,'install_service') as mock:
            g.stage_telegram({'profile':'1'}); mock.assert_not_called()
    def test_command_no_echo(self):
        self.assertEqual(g.run(['/bin/cat'],'FAKE_TEST_VALUE\n'),'FAKE_TEST_VALUE')
        with patch.dict(os.environ,GOLDEN_LANGUAGE='vi'), self.assertRaisesRegex(g.Stop,'chưa thành công'):g.run(['/bin/false'])
    def test_firewall_static_policy(self):
        t=Path(__file__).with_name('firewall.sh').read_text()
        self.assertIn('--dport 51820 -j ACCEPT',t); self.assertIn('--dports 53,80,443,5335,8080,8443,8888 -j DROP',t)
        self.assertIn('-i wg0 -s 10.66.66.0/24 -d 10.66.66.1 -p tcp --dport 8888 -j ACCEPT',t)
        self.assertIn('-s 10.66.66.0/24 -o "$WAN" -j MASQUERADE',t); self.assertNotIn('iptables -F',t)
        self.assertIn('169.254.0.0/16 -j DROP',t)
    def test_health_ip(self):
        self.assertFalse(svc.real_ip('0.0.0.0')); self.assertFalse(svc.real_ip('127.0.0.1')); self.assertTrue(svc.real_ip('8.8.8.8'))
if __name__=='__main__':unittest.main(verbosity=2)
