"""Validated, local-only gravity feeds. Network access is HTTPS to fixed origins.

This component handles data, not executable dependencies. The previous known-good
files are never truncated, and an unavailable source cannot empty Gravity.
"""
import argparse
import fcntl
import hashlib
import ipaddress
import json
import os
import re
import sqlite3
import stat
import subprocess
import tempfile
import time
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

CACHE = Path('/var/lib/golden-blocklists')
GRAVITY = Path('/etc/pihole/gravity.db')
MAX_BYTES = 32 * 1024 * 1024
MIN_BYTES = 100_000
MIN_DOMAINS = 10_000
MAX_AGE = 8 * 86400
SOURCES = {
    'stevenblack': ('Golden default', (
        'https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts',
        'https://cdn.jsdelivr.net/gh/StevenBlack/hosts@master/hosts',)),
    'hagezi': ('HaGeZi Multi Normal', (
        'https://hagezi-mirror.dnsbunker.org/adblock/multi.txt',
        'https://gitlab.com/hagezi/mirror/-/raw/main/dns-blocklists/adblock/multi.txt',)),
}
# The retired HTTPS URL is accepted only as historical LKG provenance.
# It is never a download origin; changing the allowlist must not destroy valid cache.
RETIRED_CACHE_SOURCES = {'stevenblack': ('https://sbc.io/hosts/hosts',)}
STEVENBLACK_MONTHS = {month: i for i, month in enumerate((
    'January', 'February', 'March', 'April', 'May', 'June', 'July',
    'August', 'September', 'October', 'November', 'December'), 1)}
MAX_VERSION_CLOCK_SKEW = 86400
OLD_URLS = {
    'stevenblack': SOURCES['stevenblack'][1][0],
    'hagezi': 'https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/multi.txt',
}
DOMAIN = re.compile(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+\Z')
GENERATION = re.compile(r'gen-[a-zA-Z0-9_]{8}\Z')

class FeedError(Exception):
    pass

def stevenblack_version(value):
    # The upstream Date is UTC with an English month, independent of host locale.
    # Preserve the original value in the cache manifest for backward compatibility.
    match = re.fullmatch(r'([0-9]{1,2}) ([A-Za-z]+) ([0-9]{4}) ([0-9]{2}):([0-9]{2}):([0-9]{2}) \(UTC\)', value)
    if not match or match[2] not in STEVENBLACK_MONTHS:
        raise FeedError('invalid StevenBlack UTC version')
    try:
        return int(datetime(int(match[3]), STEVENBLACK_MONTHS[match[2]], int(match[1]),
                            int(match[4]), int(match[5]), int(match[6]),
                            tzinfo=timezone.utc).timestamp())
    except (ValueError, OverflowError):
        raise FeedError('invalid StevenBlack UTC version') from None


def stevenblack_freshness(measured, previous, now):
    version = stevenblack_version(measured['version'])
    if version <= 0 or version > now + MAX_VERSION_CLOCK_SKEW:
        raise FeedError('StevenBlack version outside accepted clock range')
    if previous is not None:
        old_version = stevenblack_version(previous['version'])
        if version < old_version:
            raise FeedError('StevenBlack version older than last-known-good')
        if version == old_version and measured['sha256'] != previous['sha256']:
            raise FeedError('StevenBlack same version has different digest; review required')


def addresses(root=CACHE):
    return tuple(((root / 'current' / (key + '.txt')).as_uri(), label)
                 for key, (label, _) in SOURCES.items())

def validate(key, data, min_bytes=MIN_BYTES, min_domains=MIN_DOMAINS):
    """Reject truncation, HTML, unsupported syntax and mismatched publisher counts."""
    if not min_bytes <= len(data) <= MAX_BYTES or b'\x00' in data:
        raise FeedError('invalid byte size')
    try:
        lines = data.decode('utf-8', errors='strict').splitlines()
    except UnicodeError:
        raise FeedError('not UTF-8') from None
    if not data.endswith(b'\n'):
        raise FeedError('truncated final line')
    domains = set()
    declared = None
    if key == 'hagezi':
        if lines[0] != '[Adblock Plus]':
            raise FeedError('missing Adblock header')
        header = '\n'.join(lines[:10])
        ver = re.search(r'^! Version: ([0-9.]+)$', header, re.M)
        count = re.search(r'^! Number of entries: ([0-9]+)$', header, re.M)
        if not ver or not count:
            raise FeedError('missing version/count')
        declared = int(count[1]); version = ver[1]
        for line in lines[1:]:
            if not line or line.startswith('!'):
                continue
            if not (line.startswith('||') and line.endswith('^') and DOMAIN.fullmatch(line[2:-1])):
                raise FeedError('invalid ABP domain rule')
            domains.add(line[2:-1].lower())
    elif key == 'stevenblack':
        if lines[0] != '# Title: StevenBlack/hosts':
            raise FeedError('missing StevenBlack header')
        header = '\n'.join(lines[:12])
        ver = re.search(r'^# Date: ([^\r\n]+)$', header, re.M)
        count = re.search(r'^# Number of unique domains: ([0-9,]+)$', header, re.M)
        if not ver or not count:
            raise FeedError('missing date/count')
        declared = int(count[1].replace(',', '')); version = ver[1]
        stevenblack_version(version)  # Reject unparseable dates, including malformed CDN data.
        for line in lines:
            fields = line.split('#', 1)[0].split()
            if not fields:
                continue
            if len(fields) != 2:
                raise FeedError('invalid hosts line')
            try:
                ipaddress.ip_address(fields[0])
            except ValueError:
                raise FeedError('invalid hosts address') from None
            if fields[0] == '0.0.0.0' and fields[1] != '0.0.0.0':
                if not DOMAIN.fullmatch(fields[1]):
                    raise FeedError('invalid hosts domain')
                domains.add(fields[1].lower())
    else:
        raise FeedError('unknown feed')
    if declared != len(domains) or len(domains) < min_domains:
        raise FeedError('declared domain count mismatch or below minimum')
    return {'version': version, 'domains': len(domains), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}

def download(url, directory):
    """No redirects, downgrade, user config, unbounded payload or shell execution."""
    if not any(url in urls for _, urls in SOURCES.values()):
        raise FeedError('unapproved origin')
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        dest = Path(tmp) / 'feed'
        try:
            result = subprocess.run(['/usr/bin/curl', '-q', '--proto', '=https', '--tlsv1.2',
                '--connect-timeout', '15', '--max-time', '90', '--max-filesize', str(MAX_BYTES),
                '--silent', '--show-error', '--write-out', '%{http_code}', '--output', str(dest), url],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=100, check=False)
        except (OSError, subprocess.TimeoutExpired):
            raise FeedError('transport timeout or unavailable curl') from None
        code = result.stdout.strip()
        if code != '200':
            raise FeedError('HTTP ' + (code if re.fullmatch(r'\d{3}', code) else 'unknown'))
        if result.returncode or not dest.is_file() or dest.stat().st_size > MAX_BYTES:
            raise FeedError('incomplete or oversized download')
        return dest.read_bytes()

def secure_dir(path):
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o022:
        raise FeedError('unsafe cache directory')

def safe_read(path, limit=MAX_BYTES):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o022 or st.st_nlink != 1 or st.st_size > limit:
            raise FeedError('unsafe cached file')
        result = stream.read(limit + 1)
    if len(result) > limit:
        raise FeedError('oversized cached file')
    return result

def fsync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def atomic(path, content, mode=0o600):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.write-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(content); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, path); fsync_dir(path.parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def read_json(path):
    try:
        return json.loads(safe_read(path, 64 * 1024))
    except FileNotFoundError:
        return {}
    except (ValueError, UnicodeError):
        raise FeedError('invalid cache metadata') from None

def write_json(path, value):
    atomic(path, (json.dumps(value, sort_keys=True) + '\n').encode())

def pointer(root):
    try:
        value = os.readlink(root / 'current')
    except FileNotFoundError:
        return None
    except OSError:
        raise FeedError('invalid current pointer') from None
    if not GENERATION.fullmatch(value):
        raise FeedError('unsafe current pointer')
    return value

def activate(root, name):
    if not GENERATION.fullmatch(name):
        raise FeedError('unsafe generation')
    secure_dir(root / name)
    temp = root / '.next'
    # Only the lock holder owns this reserved name; refuse foreign files.
    if temp.is_symlink():
        temp.unlink()
    elif temp.exists():
        raise FeedError('unsafe pointer staging')
    temp.symlink_to(name)
    os.replace(temp, root / 'current'); fsync_dir(root)

def load_generation(root, name, validator):
    if name is None:
        return {}, {}
    dest = root / name
    secure_dir(dest)
    meta = read_json(dest / 'manifest.json')
    if set(meta) != set(SOURCES):
        raise FeedError('invalid generation metadata')
    data = {}
    for key in SOURCES:
        value = safe_read(dest / (key + '.txt'))
        measured = validator(key, value)
        if any(meta[key].get(k) != v for k, v in measured.items()) or meta[key].get('source') not in (*SOURCES[key][1], *RETIRED_CACHE_SOURCES.get(key, ())):
            raise FeedError('cache digest or provenance mismatch')
        if type(meta[key].get('fetched')) is not int or meta[key]['fetched'] <= 0:
            raise FeedError('invalid cache timestamp')
        data[key] = value
    return data, meta

def create_generation(root, data, meta):
    dest = Path(tempfile.mkdtemp(prefix='gen-', dir=root))
    dest.chmod(0o755)
    for key, content in data.items():
        atomic(dest / (key + '.txt'), content, 0o644)
    write_json(dest / 'manifest.json', meta)
    fsync_dir(root)
    return dest.name

@contextmanager
def locked(root):
    root.mkdir(mode=0o755, exist_ok=True)
    secure_dir(root)
    # Explicit chmod handles installer umask 077; list bytes are public and
    # Pi-hole runs Gravity as the unprivileged pihole account.
    root.chmod(0o755)
    fd = os.open(root / 'refresh.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or st.st_nlink != 1 or st.st_mode & 0o077:
            raise FeedError('unsafe refresh lock')
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)

def verify_gravity(path=GRAVITY, root=CACHE):
    try:
        if path.is_symlink() or not path.is_file():
            return False
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=5)) as db:
            for address, _ in addresses(root):
                if not db.execute('''SELECT 1 FROM adlist AS a
                  JOIN adlist_by_group AS ag ON ag.adlist_id=a.id JOIN "group" AS g ON g.id=ag.group_id
                  WHERE a.address=? AND a.type=0 AND a.enabled=1 AND g.id=0 AND g.enabled=1
                  AND a.status IN (1,2) AND (SELECT COUNT(*) FROM gravity WHERE adlist_id=a.id)>=?''', (address, MIN_DOMAINS)).fetchone():
                    return False
        return True
    except (sqlite3.Error, OSError):
        return False

def update_gravity():
    try:
        return subprocess.run(['/usr/local/bin/pihole', '-g'], stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=900, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

def alert(root, issues, gravity_time, now, errors, emit):
    p = root / 'health.json'
    prev = read_json(p)
    if not gravity_time or now - gravity_time > MAX_AGE:
        issues.append('Gravity age unknown or over 8 days')
    issues = sorted(set(issues))
    if issues != prev.get('issues', []):
        emit(('WARNING: ' + '; '.join(issues) + ' | ' + '; '.join(errors)) if issues else 'Blocklists recovered')
    write_json(p, {'issues': issues, 'last_gravity_success': gravity_time, 'checked': now, 'errors': errors})

def prune(root, keep):
    # Only directories from our own naming scheme, containing exact expected files.
    for item in root.iterdir():
        if item.name in keep or not GENERATION.fullmatch(item.name):
            continue
        secure_dir(item)
        files = list(item.iterdir())
        if set(p.name for p in files) != {'manifest.json', *(key+'.txt' for key in SOURCES)}:
            continue
        for f in files:
            safe_read(f)
        for f in files:
            f.unlink()
        item.rmdir()
    fsync_dir(root)

def refresh(root=CACHE, *, fetch=download, validator=validate, prepare=lambda: None,
            gravity=update_gravity, verify=verify_gravity, initial=False, prepare_only=False, clock=time.time, emit=print):
    """Keep old generation on source failure; never force/remove Gravity's DB.

    Source failures are soft if a verified local generation already exists.
    A first installation with no valid generation must stop before registering lists.
    Native Gravity is transactional; after a failed check restore the local pointer.
    """
    with locked(root):
        now = int(clock())
        pending = read_json(root / 'pending.json')
        if pending:
            # Recover interruption before/after a pointer switch. Both generations
            # were validated before the switch; never trust names from a journal alone.
            old = pending.get('old'); new = pending.get('new')
            if not isinstance(new, str) or not GENERATION.fullmatch(new) or (old is not None and (not isinstance(old, str) or not GENERATION.fullmatch(old))):
                raise FeedError('invalid pending journal')
            if pointer(root) not in (old, new):
                raise FeedError('pending pointer mismatch')
            if old:
                load_generation(root, old, validator); activate(root, old)
            elif pointer(root) is None:
                load_generation(root, new, validator); activate(root, new)
            (root / 'pending.json').unlink(); fsync_dir(root)
        old = pointer(root)
        if prepare_only and old is not None:
            load_generation(root, old, validator)
            raise FeedError('cache already prepared; no changes made')
        data, meta = load_generation(root, old, validator)
        health = read_json(root / 'health.json')
        last_gravity = health.get('last_gravity_success', 0)
        if type(last_gravity) is not int or last_gravity < 0 or last_gravity > now:
            last_gravity = 0
        issues = []; errors = []; fresh = 0
        for key, (label, urls) in SOURCES.items():
            selected = None
            for url in urls:
                try:
                    payload = fetch(url, root)
                    measured = validator(key, payload)
                    if key == 'stevenblack':
                        stevenblack_freshness(measured, meta.get(key), now)
                    # Catch a dramatically shortened list even if its own header
                    # was rewritten to agree with the truncated count.
                    if key in meta and measured['domains'] * 2 < meta[key]['domains']:
                        raise FeedError('more than 50% smaller than last-known-good')
                except (FeedError, OSError) as exc:
                    # Production fetch raises only curated FeedError strings. Do
                    # not stringify OS errors, which may contain local paths.
                    errors.append(label + ' ' + url + ': ' + (str(exc) if isinstance(exc, FeedError) else 'I/O error'))
                    continue
                if selected is None:
                    selected=(payload,{**measured, 'source': url, 'fetched': now})
            if selected is not None:
                data[key],meta[key]=selected
                fresh += 1
            else:
                issues.append(label + ': all configured sources failed or rejected; retaining last-known-good' if key in data else label + ': all configured sources failed or rejected; no last-known-good')
        if set(data) != set(SOURCES):
            alert(root, issues, last_gravity, now, errors, emit)
            raise FeedError('required blocklist missing; no Gravity update performed')
        if not fresh and not initial:
            alert(root, issues, last_gravity, now, errors, emit)
            return False
        new = create_generation(root, data, meta) if fresh else old
        if new != old:
            write_json(root / 'pending.json', {'old': old, 'new': new})
            activate(root, new)
        if prepare_only:
            if new != old:
                (root / 'pending.json').unlink(); fsync_dir(root)
            alert(root, issues, last_gravity, now, errors, emit)
            return True
        success = False
        try:
            prepare()
            success = bool(gravity() and verify())
        finally:
            if not success and old is not None and new != old:
                activate(root, old)
            if new != old:
                (root / 'pending.json').unlink(); fsync_dir(root)
        if not success:
            issues.append('Gravity refresh failed; retained previous cache (check native Gravity output)')
        else:
            last_gravity = now
        alert(root, issues, last_gravity, now, errors, emit)
        prune(root, {pointer(root), old})
        if initial and not success:
            raise FeedError('Gravity update or verification failed; keep checkpoint')
        return success

def main():
    ap = argparse.ArgumentParser(description='Refresh Golden validated blocklist cache (dedicated test host)')
    action = ap.add_mutually_exclusive_group(required=True)
    action.add_argument('--refresh', action='store_true')
    action.add_argument('--prepare-only', action='store_true', help='create validated files without touching Gravity')
    args=ap.parse_args()
    if os.geteuid() != 0:
        raise SystemExit('STOP: root required on a dedicated, approved test deployment')
    try:
        refresh(prepare_only=args.prepare_only)
    except (FeedError, OSError) as exc:
        raise SystemExit('STOP: ' + (str(exc) if isinstance(exc, FeedError) else 'cache I/O failure')) from None

if __name__ == '__main__':
    main()
