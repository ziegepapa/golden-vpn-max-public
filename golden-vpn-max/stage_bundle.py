"""Private working copy of the externally SHA-256 verified R4 distribution."""
import contextlib
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


def L(vi,en,de):
    return {'vi':vi,'de':de}.get(os.environ.get('GOLDEN_LANGUAGE'),en)


def validate(st, owners, *, ancestor=False):
    sticky_root = ancestor and st.st_uid == 0 and st.st_mode & stat.S_ISVTX
    if st.st_uid not in owners or (st.st_mode & 0o022 and not sticky_root):
        raise ValueError(L('Chủ sở hữu hoặc quyền ghi không an toàn.', 'Unsafe owner or write permissions.', 'Unsicherer Eigentümer oder Schreibrechte.'))
    if not stat.S_ISDIR(st.st_mode) and not (stat.S_ISREG(st.st_mode) and st.st_nlink == 1):
        raise ValueError(L('Không chấp nhận liên kết hoặc tệp đặc biệt.', 'Links or special files are not allowed.', 'Links oder Spezialdateien sind nicht erlaubt.'))


def copy_tree(directory, target, owners, depth=0):
    if depth > 16:
        raise ValueError(L('Cây thư mục quá sâu.', 'Directory tree is too deep.', 'Verzeichnisbaum ist zu tief.'))
    validate(os.fstat(directory), owners)
    for name in sorted(os.listdir(directory)):
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+\-]*', name) or name == '__pycache__':
            raise ValueError(L('Tên không hợp lệ trong gói.', 'Invalid name in bundle.', 'Ungültiger Name im Paket.'))
        st = os.stat(name, dir_fd=directory, follow_symlinks=False)
        validate(st, owners)
        is_dir = stat.S_ISDIR(st.st_mode)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(name, flags | (os.O_DIRECTORY if is_dir else 0), dir_fd=directory)
        try:
            current = os.fstat(fd)
            validate(current, owners)
            if not os.path.samestat(st, current):
                raise ValueError(L('Nguồn thay đổi trong lúc kiểm tra.', 'Source changed during verification.', 'Quelle hat sich während der Prüfung geändert.'))
            dest = target / name
            if is_dir:
                dest.mkdir(mode=0o700)
                copy_tree(fd, dest, owners, depth + 1)
            else:
                with dest.open('xb') as out:
                    os.fchmod(out.fileno(), 0o600)
                    while chunk := os.read(fd, 131072):
                        out.write(chunk)
        finally:
            os.close(fd)


@contextlib.contextmanager
def private_bundle(source, uid):
    owners = {0, uid}
    source = Path(source).absolute()
    for parent in source.parents:
        validate(parent.lstat(), owners, ancestor=True)
    with tempfile.TemporaryDirectory(prefix='golden-r4-', dir='/tmp' if os.getuid()==0 or Path('/tmp').exists() else tempfile.gettempdir()) as tmp:
        work = Path(tmp)
        work.chmod(0o700)
        st = work.lstat()
        if st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o700:
            raise ValueError(L('Không tạo được thư mục riêng 0700.', 'Cannot create private 0700 directory.', 'Privates 0700-Verzeichnis nicht erstellbar.'))
        fd = os.open(source, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            copy_tree(fd, work, owners)
        finally:
            os.close(fd)
        # Verify the private copy before executing any code from that copy.
        paths = sorted(p for p in work.rglob('*') if p.is_file() and p != work/'SHA256SUMS')
        actual = ''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(work).as_posix()+'\n' for p in paths)
        if not actual or (work/'SHA256SUMS').read_bytes() != actual.encode('ascii') or (work/'REVIEW_HOLD').exists():
            raise ValueError(L('Manifest không khớp hoặc bộ cài bị khóa.', 'Manifest mismatch or installer is locked.', 'Manifest stimmt nicht überein oder Installer ist gesperrt.'))
        yield work


def main():
    if sys.argv[1:] not in (['--trial'],['--rollback-final']) or os.geteuid() != 0 or not sys.stdin.isatty():
        raise SystemExit(L('Cần sudo, TTY và tùy chọn --trial.', 'Requires sudo, TTY and --trial.', 'sudo, TTY und --trial erforderlich.'))
    os.umask(0o077)
    with private_bundle(Path.cwd(), int(os.environ.get('SUDO_UID', '0'))) as work:
        env=dict(os.environ,LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONUTF8='1')
        subprocess.run(['/usr/bin/python3','-IB','pack_manifest.py','--check'],cwd=work,check=True,env=env)
        return subprocess.call(['/usr/bin/python3','-IB','installer.py','--bootstrap','--trial',
                                '--ssh','--user',os.environ.get('SUDO_USER','root'),
                                *(['--rollback-final'] if sys.argv[1:] == ['--rollback-final'] else [])],
                               cwd=work,env=env)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        raise SystemExit('STOP: '+str(err))
