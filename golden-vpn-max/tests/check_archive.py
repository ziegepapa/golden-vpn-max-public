"""Verify a trusted local trial ZIP against a separately verified sidecar.
Rehearse extraction and private staging as the current user, never bootstrap.
Run from the root of the verified extracted tree with python3 -B.
"""
from pathlib import Path
import ast, hashlib, json, os, re, stat, subprocess, sys, tempfile, zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stage_bundle

zpath=Path(sys.argv[1])
digest=hashlib.sha256(zpath.read_bytes()).hexdigest()
assert digest==Path(str(zpath)+'.sha256').read_text().split()[0]
print('PASS ZIP SHA-256',digest,flush=True)
with zipfile.ZipFile(zpath) as z, tempfile.TemporaryDirectory() as d:
    names=z.namelist()
    assert len(set(names))==len(names) and not z.testzip()
    assert all(n.startswith('golden-vpn-max/') and '..' not in Path(n).parts and not stat.S_ISLNK(z.getinfo(n).external_attr>>16) for n in names)
    print('PASS CRC, links, duplicate and path checks',len(names),flush=True)
    for mask,mode in ((0o022,0o755),(0o077,0o700)):
        target=Path(d)/str(mask)
        last=os.umask(mask)
        try:
            z.extractall(target)
            root=target/'golden-vpn-max'
            with stage_bundle.private_bundle(root,os.geteuid()) as work:
                assert stat.S_IMODE(work.stat().st_mode)==0o700
                assert stat.S_IMODE(root.stat().st_mode)==mode
                for cmd in (['/usr/bin/python3','-IB','pack_manifest.py','--check'],
                            [sys.executable,'-B','secret_scan.py']):
                    subprocess.run(cmd,cwd=work,check=True)
            assert not work.exists()
            print('PASS %03o -> %03o private 700 manifest and cleanup'%(mask,mode),flush=True)
        finally:
            os.umask(last)
    pins=json.loads((root/'ops/opt/golden-ops-v1/baseline.json').read_text())
    sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert pins['app']=={str(p.relative_to(root/'max')):sha(p) for p in (root/'max').rglob('*') if p.is_file()}
    assert pins['ops_units']=={p.name:sha(p) for p in (root/'ops/etc/systemd/system').iterdir()}
    migration=(root/'max/migration.py').read_text()
    for k,n in [('SERVICE_HASH','services.py'),('FIREWALL_HASH','firewall.sh')]:
        assert re.search("^"+k+"='([0-9a-f]{64})'",migration,re.M)[1]==sha(root/n)
    print('PASS',len(pins['app']),'application pins,',len(pins['ops_units']),'Ops units, services and firewall')
    py=list(root.rglob('*.py'))
    for p in py:ast.parse(p.read_text(),feature_version=(3,10))
    print("PASS Python 3.10 syntax parse",len(py),"files (not an OS compatibility test)")
    assert not [n for n in names if n.lower().endswith(('.pem','.key','.tar.gz','.gvb','.conf','.db','.sqlite','.env'))]
    print('PASS excluded real-credential file types')
