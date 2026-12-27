"""Simulated iptables executable; no host firewall operation."""
import json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path
MOCK='''#!/usr/bin/python3
import json,os,sys
from pathlib import Path
p=Path(os.environ['FAKE_IPTABLES_STATE']); d=json.loads(p.read_text()) if p.exists() else {}
a=sys.argv[1:]; a.remove('-w'); table='filter'
if '-t' in a:
 i=a.index('-t');table=a[i+1];del a[i:i+2]
builtins={'filter':('INPUT','FORWARD','OUTPUT'),'nat':('PREROUTING','INPUT','OUTPUT','POSTROUTING'),'raw':('PREROUTING','OUTPUT'),'mangle':('PREROUTING','INPUT','FORWARD','OUTPUT','POSTROUTING'),'security':('INPUT','FORWARD','OUTPUT')}[table]
key=Path(sys.argv[0]).name+':'+table; chains=d.setdefault(key,{c:[] for c in builtins})
op=a[0];c=a[1] if len(a)>1 else None;r=a[2:]
if op=='-S' and c is None:
 for n in builtins:print('-P '+n+' '+d.get('policies',{}).get(key+':'+n,'ACCEPT'))
 for n in chains:
  if n not in builtins:print('-N '+n)
 for n,rules in chains.items():
  for rule in rules:print('-A '+n+' '+' '.join(rule))
 sys.exit(0)
if op=='-N':
 if c in chains: sys.exit(1)
 chains[c]=[]
elif op=='-L': sys.exit(0 if c in chains else 1)
elif op=='-C':sys.exit(0 if r in chains.get(c,[]) else 1)
elif op=='-S':
 if c not in chains:sys.exit(1)
 for rule in chains[c]: print('-A '+c+' '+' '.join(rule))
 sys.exit(0)
elif op=='-A':chains[c].append(r)
elif op=='-I':chains[c].insert(int(r[0])-1,r[1:])
else:sys.exit(2)
p.write_text(json.dumps(d,sort_keys=True));sys.exit(0)
'''
class FirewallTests(unittest.TestCase):
 def test_apply_twice_and_check(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td); wan=root/'wan'; wan.write_text('eth0\n'); state=root/'state.json'
   for name in ('iptables','ip6tables'):
    f=root/name; f.write_text(MOCK); f.chmod(0o755)
   sh=root/'firewall.sh'; sh.write_text(Path(__file__).with_name('firewall.sh').read_text().replace('/opt/golden-clean/wan',str(wan)).replace('/opt/golden-clean/firewall.approved',str(root/'firewall.approved')).replace('/opt/golden-clean/firewall.extended.approved',str(root/'firewall.extended.approved')))
   env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],FAKE_IPTABLES_STATE=str(state))
   def run(*a):return subprocess.run(['bash',str(sh),*a],env=env,capture_output=True,timeout=100)
   self.assertEqual(run().returncode,0); before=state.read_bytes(); self.assertEqual(run().returncode,0); self.assertEqual(state.read_bytes(),before)
   self.assertEqual(run('--check').returncode,0); self.assertEqual(state.read_bytes(),before)
   d=json.loads(before); f=d['iptables:filter']; self.assertEqual(f['INPUT'][0],['-j','GOLDEN_CLEAN_IN']); self.assertEqual(f['FORWARD'][0],['-j','GOLDEN_CLEAN_FWD'])
   self.assertEqual(len([r for r in f['GOLDEN_CLEAN_IN'] if r[-1]=='ACCEPT' and '51820' in r]),1)
   self.assertFalse(any('51820' in r for r in d['ip6tables:filter']['GOLDEN_CLEAN_IN']))
   # External DNS guard missing must not pass a health check, and check must not write.
   f['GOLDEN_CLEAN_IN'].remove(['-p','udp','-m','multiport','--dports','53,5335','-j','DROP']);state.write_text(json.dumps(d)); before=state.read_bytes()
   self.assertNotEqual(run('--check').returncode,0); self.assertEqual(state.read_bytes(),before)
if __name__=='__main__':unittest.main(verbosity=2)

class ExactOrder(unittest.TestCase):
 def test_drift_is_read_only(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);wan=root/'wan';wan.write_text('eth0\n');state=root/'state.json'
   for n in ('iptables','ip6tables'):
    f=root/n;f.write_text(MOCK);f.chmod(0o755)
   sh=root/'firewall.sh';sh.write_text(Path('firewall.sh').read_text().replace('/opt/golden-clean/wan',str(wan)).replace('/opt/golden-clean/firewall.approved',str(root/'firewall.approved')).replace('/opt/golden-clean/firewall.extended.approved',str(root/'firewall.extended.approved')))
   env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],FAKE_IPTABLES_STATE=str(state))
   def attempt(*args):return subprocess.run(['bash',str(sh),*args],env=env,capture_output=True,timeout=100)
   self.assertEqual(attempt().returncode,0)
   original=state.read_bytes()
   for table,chain,op in [('iptables:filter','GOLDEN_CLEAN_IN','reverse'),('ip6tables:filter','GOLDEN_CLEAN_IN','reverse'),('iptables:filter','GOLDEN_CLEAN_FWD','reverse'),('iptables:filter','INPUT','insert'),('ip6tables:filter','FORWARD','duplicate'),('iptables:nat','POSTROUTING','duplicate'),('iptables:filter','GOLDEN_CLEAN_IN','insert')]:
    with self.subTest(table=table,chain=chain,op=op):
     d=json.loads(original);rules=d[table][chain]
     if op=='reverse':rules.reverse()
     elif op=='duplicate':rules.append(rules[0])
     else:rules.insert(1,['-p','tcp','--dport','8888','-j','ACCEPT'])
     state.write_text(json.dumps(d));before=state.read_bytes()
     self.assertNotEqual(attempt('--check').returncode,0)
     self.assertEqual(state.read_bytes(),before)

   for bin in ('iptables','ip6tables'):
    for table,chain in [('filter','OUTPUT'),('nat','PREROUTING'),('nat','INPUT'),('nat','OUTPUT'),('raw','OUTPUT'),('mangle','FORWARD'),('security','INPUT')]:
     with self.subTest(bin=bin,table=table,chain=chain):
      d=json.loads(original); key=bin+':'+table
      if key not in d:d[key]={k:[] for k in {'nat':('PREROUTING','INPUT','OUTPUT','POSTROUTING'),'filter':('INPUT','FORWARD','OUTPUT'),'raw':('PREROUTING','OUTPUT'),'mangle':('PREROUTING','INPUT','FORWARD','OUTPUT','POSTROUTING'),'security':('INPUT','FORWARD','OUTPUT')}[table]}
      d[key][chain].append(['-j','DROP'])
      state.write_text(json.dumps(d));before=state.read_bytes()
      self.assertNotEqual(attempt('--check').returncode,0)
      self.assertEqual(state.read_bytes(),before)
      self.assertIn((bin+' '+table+' -A '+chain+' -j DROP').encode(),attempt('--review-extra').stdout)
      self.assertEqual(state.read_bytes(),before)
   d=json.loads(original);d['iptables:filter']['EXTRA_EMPTY']=[]
   state.write_text(json.dumps(d));before=state.read_bytes();self.assertNotEqual(attempt('--check').returncode,0)
   self.assertEqual(state.read_bytes(),before)
   d=json.loads(original);d['policies']={'ip6tables:filter:OUTPUT':'DROP'}
   state.write_text(json.dumps(d));before=state.read_bytes();self.assertNotEqual(attempt('--check').returncode,0)
   self.assertEqual(state.read_bytes(),before)
   state.write_bytes(original)
   (root/'firewall.extended.approved').symlink_to(root/'missing')
   self.assertNotEqual(attempt('--check').returncode,0)
   self.assertEqual(state.read_bytes(),original)
   (root/'firewall.extended.approved').unlink()
   # Emulate root ownership only in this mock, retain all other mode/path/link checks.
   sh.write_text(sh.read_text().replace('st.st_uid==0 and st.st_gid==0','st.st_uid==os.geteuid() and st.st_gid==os.getegid()'))
   d=json.loads(original)
   d['iptables:filter']['INPUT'].append(['-p','icmp','-j','ACCEPT'])
   d['iptables:filter']['OUTPUT'].append(['-p','icmp','-j','ACCEPT'])
   state.write_text(json.dumps(d));before=state.read_bytes()
   base=root/'firewall.approved';base.write_bytes(attempt('--review').stdout);base.chmod(0o600)
   ext=root/'firewall.extended.approved';ext.write_bytes(attempt('--review-extra').stdout);ext.chmod(0o600)
   self.assertEqual(base.read_text(),'iptables filter -A INPUT -p icmp -j ACCEPT\n')
   self.assertEqual(ext.read_text(),'iptables filter -A OUTPUT -p icmp -j ACCEPT\n')
   self.assertEqual(attempt('--check').returncode,0)
   self.assertEqual(state.read_bytes(),before)
   ext.chmod(0o644);self.assertNotEqual(attempt('--check').returncode,0)
   ext.chmod(0o600);ext.write_text('iptables filter -A OUTPUT -j ACCEPT\n');self.assertNotEqual(attempt('--check').returncode,0)
   self.assertEqual(state.read_bytes(),before)
