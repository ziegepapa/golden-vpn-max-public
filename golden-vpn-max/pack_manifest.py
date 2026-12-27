"""Generate or check the complete portable bundle file list; no runtime includes."""
import argparse, hashlib, re
from pathlib import Path

FILE=Path('SHA256SUMS')
ALLOWED=re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.\-/+]*\Z')

def manifest(root=Path('.')):
    lines=[]
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise ValueError('Unsafe bundle entry: '+str(rel))
        if p.is_dir() or rel==FILE:
            continue
        if not ALLOWED.fullmatch(rel.as_posix()) or any(x.startswith('.') or x=='__pycache__' for x in rel.parts):
            raise ValueError('Unexpected bundle entry: '+str(rel))
        lines.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+rel.as_posix()+'\n')
    return ''.join(lines)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    try:
        text=manifest()
        if args.check:
            if FILE.is_symlink() or FILE.read_text('ascii')!=text:
                raise ValueError('Manifest or bundle files differ.')
        else:
            print(text,end='')
    except (ValueError,OSError) as exc:
        raise SystemExit('STOP: '+str(exc))
