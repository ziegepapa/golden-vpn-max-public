from pathlib import Path
import os,sys,stat,subprocess,tempfile,shutil,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stage_bundle as sb
from unittest.mock import patch
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'r4-test'
    shutil.copytree(Path.cwd(),root)
    os.chdir(root)
    expected=hashlib.sha256(Path('stage_bundle.py').read_bytes()).hexdigest()
    assert expected in Path('install.sh').read_text()
    for mode in [0o755,0o700]:
        root.chmod(mode)
        seen=[]
        def bootstrap(argv,cwd,env=None):
            assert env and env.get('LANG')=='C.UTF-8' and env.get('LC_ALL')=='C.UTF-8'
            seen.append(cwd)
            assert cwd!=root and stat.S_IMODE(cwd.stat().st_mode)==0o700
            assert argv[2:]==['installer.py','--bootstrap','--trial','--ssh','--user','trial']
            assert all(stat.S_IMODE(p.stat().st_mode)==(0o700 if p.is_dir() else 0o600) for p in cwd.rglob('*'))
            return 0
        uid=os.geteuid()
        with patch.object(sys,'argv',['-c','--trial']),patch.object(sys.stdin,'isatty',return_value=True),patch.dict(os.environ,SUDO_UID=str(uid),SUDO_USER='trial'),patch.object(sb.subprocess,'call',side_effect=bootstrap):
            # Simulate root gate only, then use real UID for all FS checks.
            with patch.object(os,'geteuid',side_effect=[0,uid]):
                assert sb.main()==0
        assert len(seen)==1 and not seen[0].exists() and stat.S_IMODE(root.stat().st_mode)==mode
        print('PASS launcher companion with simulated TTY/root gate. Source %03o unchanged -> 0700 workspace, 0600 copies, isolated python3 manifest, bootstrap arguments, cleanup'%mode)
