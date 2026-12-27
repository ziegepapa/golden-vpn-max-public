import tempfile, unittest, os
from pathlib import Path
import installer as g

class DNSPreflightTests(unittest.TestCase):
    def test_exact_oracle_ubuntu_output(self):
        g.check_listeners('''udp UNCONN 0      0       127.0.0.53%lo:53  0.0.0.0:* users:(("systemd-resolve",pid=649,fd=13))
tcp LISTEN 0      4096    127.0.0.53%lo:53  0.0.0.0:* users:(("systemd-resolve",pid=649,fd=14))''')
    def test_other_stub_formats(self):
        for host in ('127.0.0.53','127.0.0.54','127.0.0.54%lo'):
            g.check_listeners(f'tcp LISTEN 0 1 {host}:53 *:* users:(("systemd-resolved",pid=1,fd=2))')
    def test_real_conflicts_not_exempt(self):
        for host,port,owner in [('0.0.0.0',53,'systemd-resolve'),('[::]',53,'systemd-resolve'),('127.0.0.1',53,'dnsmasq'),('127.0.0.53%lo',53,'dnsmasq'),('127.0.0.53%eth0',53,'systemd-resolve'),('127.0.0.53%lo',8888,'systemd-resolve'),('0.0.0.0',51820,'other')]:
            with self.subTest(host=host,port=port,owner=owner),self.assertRaises(g.Stop): g.check_listeners(f'tcp LISTEN 0 1 {host}:{port} *:* users:(("{owner}",pid=1,fd=2))')
    def test_unknown_or_mixed_owner_blocked(self):
        for owners in ('','users:(("systemd-resolve",pid=1,fd=2),("other",pid=3,fd=4))'):
            with self.assertRaises(g.Stop):g.check_listeners(f'tcp LISTEN 0 1 127.0.0.53%lo:53 *:* {owners}')
    def fixture(self,root):
        r=root/'resolv.conf'; stub=root/'stub'; up=root/'upstream'
        stub.write_text('nameserver 127.0.0.53\n'); up.write_text('nameserver 10.0.0.2\n'); r.symlink_to(stub.name)
        return r,up,stub
    def good(self,cmd,**kwargs):
        return 'active' if cmd[0]=='systemctl' else '8.8.8.8'
    def test_dns_link_transition_and_repeat(self):
        with tempfile.TemporaryDirectory() as td:
            r,up,stub=self.fixture(Path(td));g.prepare_host_dns(r,up,stub,self.good)
            self.assertEqual(r.resolve(),up);self.assertEqual(stub.read_text(),'nameserver 127.0.0.53\n');g.prepare_host_dns(r,up,stub,self.good);self.assertEqual(r.resolve(),up)
    def test_dns_link_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            r,up,stub=self.fixture(Path(td)); old=os.readlink(r)
            with self.assertRaises(g.Stop):g.prepare_host_dns(r,up,stub,lambda cmd,**kw:'active' if cmd[0]=='systemctl' else None)
            self.assertEqual(os.readlink(r),old)
    def test_no_upstream_no_write(self):
        with tempfile.TemporaryDirectory() as td:
            r,up,stub=self.fixture(Path(td));up.write_text('nameserver 127.0.0.53\n')
            with self.assertRaises(g.Stop):g.prepare_host_dns(r,up,stub,self.good)
            self.assertEqual(r.resolve(),stub)
    def test_custom_stub_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            r,up,stub=self.fixture(Path(td));r.unlink();r.write_text('nameserver 127.0.0.53\n')
            with self.assertRaises(g.Stop):g.prepare_host_dns(r,up,stub,self.good)
            self.assertFalse(r.is_symlink());self.assertEqual(r.read_text(),'nameserver 127.0.0.53\n')
    def test_custom_working_dns_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            r,up,stub=self.fixture(Path(td));r.unlink();r.write_text('nameserver 10.0.0.2\n');g.prepare_host_dns(r,up,stub,self.good);self.assertFalse(r.is_symlink());self.assertEqual(r.read_text(),'nameserver 10.0.0.2\n')
if __name__=='__main__':unittest.main(verbosity=2)
