"""Clean guard flow must review real external rule sets before continuing."""
import hashlib, os, socket, stat, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import installer as g

BASE=b'iptables filter -A INPUT -p tcp -m tcp --dport 22 -j ACCEPT\n'
EXTRA=b'iptables filter -N InstanceServices\niptables filter -A OUTPUT -d 169.254.0.0/16 -j InstanceServices\n'

class ApprovalTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name)
  self.paths=(self.root/'firewall.approved',self.root/'firewall.extended.approved')
  self.rules=[BASE,EXTRA]
  self.shown=[]
 def review(self,option):return self.rules[('--review','--review-extra').index(option)]
 def check(self):
  return all(p.is_file() and not p.is_symlink() and p.read_bytes()==r and stat.S_IMODE(p.stat().st_mode)==0o600 for p,r in zip(self.paths,self.rules))
 def accept(self,prompt):
  digest=hashlib.sha256(len(self.rules[0]).to_bytes(8,'big')+b''.join(self.rules)).hexdigest()
  self.assertIn(digest[:12],prompt)
  return 'APPROVE '+socket.gethostname()+' '+digest[:12]
 def gate(self,ask):
  return g.approve_clean_firewall(self.root,ask,self.review,self.check,self.shown.append)
 def test_manual_approval_exact_and_idempotent(self):
  self.gate(self.accept)
  self.assertTrue(self.check())
  self.assertIn(BASE.decode().strip(),self.shown)
  self.assertIn(EXTRA.decode().strip(),self.shown)
  self.gate(lambda _:self.fail('already approved must not prompt'))
 def test_refusal_keeps_files_absent(self):
  with self.assertRaises(g.Stop):self.gate(lambda _: '')
  self.assertFalse(any(p.exists() for p in self.paths))
 def test_changed_during_prompt_stops(self):
  def change(prompt):
   answer=self.accept(prompt);self.rules[1]+=b'iptables filter -A OUTPUT -j DROP\n';return answer
  with self.assertRaises(g.Stop):self.gate(change)
  self.assertFalse(any(p.exists() for p in self.paths))
 def test_unsafe_approval_and_mismatch_not_overwritten(self):
  p=self.paths[0];p.symlink_to(self.root/'foreign')
  with self.assertRaises(g.Stop):self.gate(self.accept)
  self.assertTrue(p.is_symlink());p.unlink()
  p.write_bytes(b'old');p.chmod(0o600)
  with self.assertRaises(g.Stop):self.gate(self.accept)
  self.assertEqual(p.read_bytes(),b'old')
 def test_partial_exact_recovery_requires_manual_approval(self):
  p=self.paths[0];p.write_bytes(BASE);p.chmod(0o600)
  with self.assertRaises(g.Stop):self.gate(lambda _: '')
  self.assertEqual(p.read_bytes(),BASE);self.assertFalse(self.paths[1].exists())
  self.gate(self.accept);self.assertTrue(self.check())
 def test_postcheck_fail_cleans_only_new(self):
  p=self.paths[0];p.write_bytes(BASE);p.chmod(0o600)
  with self.assertRaises(g.Stop):
   g.approve_clean_firewall(self.root,self.accept,self.review,lambda:False,self.shown.append)
  self.assertEqual(p.read_bytes(),BASE);self.assertFalse(self.paths[1].exists())
 def test_real_guard_flow_halts_before_sysctl_and_no_checkpoint(self):
  s={'wan':'eth0','done':[]}
  with patch.object(g,'atomic') as atomic,patch.object(g,'install_service'),patch.object(g,'svc'),patch.object(g,'approve_clean_firewall',side_effect=g.Stop('declined')),patch.object(g,'run') as command:
   with self.assertRaises(g.Stop):g.run_steps(s,handlers={n:(g.stage_guard if n=='guard' else (lambda _:None)) for n in ('packages','guard')},persist=lambda _:None)
   self.assertEqual(s['done'],['packages'])
   self.assertFalse(any(str(c.args[0]).startswith('/etc/sysctl') for c in atomic.call_args_list))
   command.assert_not_called()

if __name__=='__main__':unittest.main()
