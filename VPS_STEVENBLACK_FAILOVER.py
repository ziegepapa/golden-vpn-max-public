#!/usr/bin/env python3
"""Real R2 failover test, only on the confirmed disposable test VPS.

Pause the existing blocklist timer, use the candidate module without installing
it, and restore the original cache and native Gravity before resuming the timer.
"""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import sys
import time

if (sys.argv[1:] != ['--confirm-disposable-test'] or os.geteuid() != 0
        or socket.gethostname().split('.')[0] != 'golden-vpn-test'):
    raise SystemExit('STOP: only the confirmed disposable golden-vpn-test as root')
stage = Path(__file__).resolve().parent
if stage.stat().st_uid != 0 or stage.stat().st_mode & 0o077:
    raise SystemExit('STOP: use a private root-owned staging directory')
sys.path.insert(0, str(stage))
import blocklists as b

BASELINE = '711c98d1ac32143da007011c73491ffcb7d0569c93917704f6d234af581ba782'
installed = Path('/opt/golden-clean/blocklists.py')
if (installed.is_symlink() or not installed.is_file()
        or hashlib.sha256(installed.read_bytes()).hexdigest() != BASELINE):
    raise SystemExit('STOP: installed blocklists module is not the previous Candidate')
primary, secondary = b.SOURCES['stevenblack'][1]
if secondary != 'https://cdn.jsdelivr.net/gh/StevenBlack/hosts@master/hosts':
    raise SystemExit('STOP: wrong candidate module')


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def run(args, timeout=60, env=None):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=timeout, check=True, env=env).stdout.strip()


def active(unit):
    return subprocess.run(['systemctl', 'is-active', '--quiet', unit], check=False).returncode == 0


def safety(label):
    require(b.verify_gravity(), 'managed Gravity rows missing')
    with sqlite3.connect(b.GRAVITY.as_uri()+'?mode=ro', uri=True, timeout=10) as db:
        integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
        rows = db.execute('''SELECT a.address,a.status,COUNT(g.domain)
            FROM adlist a LEFT JOIN gravity g ON g.adlist_id=a.id
            WHERE a.enabled=1 AND a.type=0 GROUP BY a.id ORDER BY a.address''').fetchall()
        total = db.execute('SELECT COUNT(*) FROM gravity').fetchone()[0]
    require(integrity == 'ok', 'SQLite integrity failed')
    require(len(rows) == 2 and {r[0] for r in rows} == {x[0] for x in b.addresses()}
            and all(r[1] in (1, 2) and r[2] >= b.MIN_DOMAINS for r in rows),
            'unexpected active Gravity lists')
    blocked = run(['dig', '@10.66.66.1', 'doubleclick.net', 'A', '+short', '+time=5', '+tries=2'])
    allowed = run(['dig', '@10.66.66.1', 'example.com', 'A', '+short', '+time=5', '+tries=2'])
    require(blocked == '0.0.0.0', 'DNS blocking failed')
    require(any(ipaddress.ip_address(x).version == 4 and ipaddress.ip_address(x).is_global
                for x in allowed.splitlines()), 'DNS allowed sample failed')
    health = {}
    for _ in range(15):
        try:
            health = json.loads(run(['curl','-q','-fsS','--noproxy','*','--max-time','5',
                                    'http://10.66.66.1:8888/healthz'], timeout=10))
        except (ValueError, subprocess.SubprocessError):
            health = {}
        if health.get('ok') is True and health.get('fresh') is True:
            break
        time.sleep(5)
    require(health.get('ok') is True and health.get('fresh') is True, 'healthz not healthy/fresh')
    report = run(['/usr/local/bin/golden', 'doctor'], env={**os.environ,'GOLDEN_LANGUAGE':'en'})
    passes = len(re.findall(r'^\s*•\s+[^\n]+:\s+Pass\s*$', report, re.M))
    require(passes == 18, 'Doctor did not report all 18 checks passing')
    print(f'{label}: Gravity rows={total}; per-list counts={[r[2] for r in rows]}; '
          'SQLite=ok; DNS blocked/allowed=PASS; Doctor=18/18; healthz=ok/fresh', flush=True)


timer = 'golden-blocklists.timer'
service = 'golden-blocklists.service'
require(active(timer), 'blocklist timer not active before test')
require(not active(service), 'blocklist service already running; retry after completion')
run(['systemctl', 'stop', timer])
old = None
original_health = None
calls = 0
test_error = None
restored = False
try:
    require(not active(service), 'blocklist service became active; no test performed')
    with b.locked(b.CACHE):
        require(not (b.CACHE/'pending.json').exists(), 'pending refresh exists; no test performed')
        old = b.pointer(b.CACHE)
        require(old is not None, 'no verified pre-existing generation')
        _, oldmeta = b.load_generation(b.CACHE, old, b.validate)
        original_health = b.safe_read(b.CACHE/'health.json', 65536)
    safety('BASELINE')
    print('Original generation:', old, flush=True)
    print('Module SHA-256:', hashlib.sha256((stage/'blocklists.py').read_bytes()).hexdigest(), flush=True)
    downloaded = {}

    def fetch(url, folder):
        if url == primary:
            print('Injected primary failure: HTTP 404', flush=True)
            raise b.FeedError('HTTP 404 (injected)')
        payload = b.download(url, folder)
        key = next(k for k,(_,urls) in b.SOURCES.items() if url in urls)
        measured = b.validate(key, payload)
        downloaded[url] = measured
        print('Live HTTPS 200:', url, json.dumps(measured, sort_keys=True), flush=True)
        return payload

    def gravity():
        global calls
        calls += 1
        result = b.update_gravity()
        print('Native Gravity command:', 'PASS' if result else 'FAIL', flush=True)
        return result

    require(b.refresh(fetch=fetch, gravity=gravity), 'candidate refresh failed')
    current = b.read_json(b.CACHE/'current'/'manifest.json')
    require(secondary in downloaded and current['stevenblack']['source'] == secondary,
            'CDN not selected (possibly stale); LKG protection is not a failover PASS')
    require(current['stevenblack']['sha256'] == downloaded[secondary]['sha256'],
            'live CDN digest not selected')
    require(b.stevenblack_version(current['stevenblack']['version']) >=
            b.stevenblack_version(oldmeta['stevenblack']['version']), 'version rollback')
    require(calls == 1, 'unexpected Gravity invocation count')
    require(not b.read_json(b.CACHE/'health.json')['issues'], 'refresh health issues')
    safety('FAILOVER')
    print('PASS: injected GitHub primary 404 -> actual jsDelivr HTTPS -> native Gravity', flush=True)
except Exception as exc:
    test_error = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
    print('FAIL/STOP:', test_error, flush=True)
finally:
    try:
        # The installed older Candidate does not know the CDN provenance.
        # Restore its exact previous pointer and refresh native Gravity.
        if old is not None and original_health is not None:
            with b.locked(b.CACHE):
                require(not (b.CACHE/'pending.json').exists(), 'pending transaction; operator review required')
                b.load_generation(b.CACHE, old, b.validate)
                if b.pointer(b.CACHE) != old:
                    b.activate(b.CACHE, old)
            if calls:
                require(b.update_gravity(), 'rollback native Gravity failed')
            require(b.pointer(b.CACHE) == old, 'old generation not restored')
            safety('RESTORED')
            with b.locked(b.CACHE):
                b.atomic(b.CACHE/'health.json', original_health)
            restored = True
        elif calls == 0:
            restored = True
    except Exception as exc:
        print('ROLLBACK STOP:', str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__, flush=True)
    if restored:
        run(['systemctl','start',timer])
        require(active(timer), 'timer failed to resume')
        print('Original timer resumed; installed module unchanged', flush=True)
    else:
        print('STOP: timer remains paused; use provider console/snapshot and inspect cache before resuming', flush=True)
if test_error or not restored:
    raise SystemExit(1)
print('PASS: real R2 failover and restoration on disposable test VPS', flush=True)
