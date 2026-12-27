import os,sys,resource,tempfile,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'max'))
from backups import Backups,MAX,file_blocks,Refused
class Streaming(unittest.TestCase):
 def test_peak(self):
  subprocess.run([sys.executable,'-B',__file__],check=True,timeout=90)
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);src=root/'sample'
  with src.open('wb') as out:
   os.fchmod(out.fileno(),0o600)
   for i in range(248):out.write(os.urandom(131072))
  def collect():
   yield 'sample',file_blocks(src,os.geteuid(),True,{})
  b=Backups(root/'backup',collect)
  name=b.create()
  assert b.verify(name)['manifest']
  print('RSS create KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'input',src.stat().st_size)
  assert b.rehearsal(name)['entries']==1
  print('RSS through rehearsal KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
  with src.open('ab') as out:out.truncate(MAX+1)
  try:b.create()
  except Refused:pass
  else:raise AssertionError('limit')
  assert b.archives()==[name] and not list(b.dir.glob('.build-*'))
