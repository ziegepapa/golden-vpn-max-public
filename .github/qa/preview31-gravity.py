#!/usr/bin/env python3
"""Disposable GitHub-hosted Ubuntu runner and official Pi-hole container ONLY."""
import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time
import ipaddress

if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted':
    raise SystemExit('Refuse outside GitHub-hosted disposable runner')
source = pathlib.Path(sys.argv[1]).resolve()
data = pathlib.Path(sys.argv[2]).resolve()
container = sys.argv[3]
if not container.startswith('golden-preview31-') or not data.is_dir():
    raise SystemExit('Invalid disposable lab identity')
sys.path.insert(0, str(source))
sys.dont_write_bytecode = True
import blocklists as b
import installer

root = b.CACHE
assert os.geteuid() == 0 and root == pathlib.Path('/var/lib/golden-blocklists')
assert root.is_dir() and not list(root.iterdir()), 'Not an empty test cache'
db = data / 'gravity.db'
assert db.is_file() and not db.is_symlink()


def docker(*args):
    return subprocess.run(['docker', 'exec', container, *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300).stdout


def snapshot():
    with sqlite3.connect(db.as_uri()+'?mode=ro', uri=True, timeout=10) as con:
        integrity = con.execute('PRAGMA integrity_check').fetchone()[0]
        rows = con.execute('''SELECT a.address,a.status,COUNT(g.domain) FROM adlist a
            LEFT JOIN gravity g ON g.adlist_id=a.id WHERE a.enabled=1 AND a.type=0
            GROUP BY a.id ORDER BY a.address''').fetchall()
        total = con.execute('SELECT COUNT(*) FROM adlist').fetchone()[0]
    assert integrity == 'ok', integrity
    assert total == 2 and len(rows) == 2, (total, rows)
    assert {r[0] for r in rows} == {x[0] for x in b.addresses()}
    assert all(r[1] in (1, 2) and r[2] >= b.MIN_DOMAINS for r in rows), rows
    assert b.verify_gravity(db) and installer.verify_default_adlists(db)
    print('GRAVITY SQLite integrity=ok, exactly two managed rows:', json.dumps(rows), flush=True)
    return rows


def dns_checks():
    blocked = docker('dig', '@127.0.0.1', 'doubleclick.net', 'A', '+short', '+time=5', '+tries=2').strip()
    allowed = docker('dig', '@127.0.0.1', 'example.com', 'A', '+short', '+time=5', '+tries=2').strip()
    assert blocked == '0.0.0.0', 'Blocked DNS sample did not return 0.0.0.0: '+blocked
    assert any(ipaddress.ip_address(x).version == 4 and ipaddress.ip_address(x).is_global for x in allowed.splitlines()), 'Allowed DNS sample not resolved: '+allowed
    print('DNS actual loopback: doubleclick.net BLOCKED (0.0.0.0), example.com ALLOWED (public A)', flush=True)


calls = []

def gravity():
    # Native pihole is executed exclusively within the isolated container.
    calls.append('native gravity')
    result = subprocess.run(['docker', 'exec', container, 'pihole', '-g'], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    print('NATIVE pihole -g exit:', result.returncode, flush=True)
    print(result.stdout[-12000:], flush=True)
    return result.returncode == 0


print('Official container versions:', docker('pihole', 'version'), docker('pihole-FTL', '-v'), flush=True)
# Live HTTP checks use the exact candidate downloader/validator. Store bytes only
# inside this lab, never as public workflow artifacts.
responses = {}
live_errors = []
for key, (_, urls) in b.SOURCES.items():
    for url in urls:
        try:
            raw = b.download(url, root)
            observed = b.validate(key, raw)
            responses[url] = raw
            print('LIVE HTTP 200 validated', url, json.dumps(observed), flush=True)
        except (b.FeedError, OSError) as exc:
            responses[url] = b.FeedError(str(exc))
            live_errors.append(url)
            print('LIVE FAILED', url, str(exc), flush=True)


def transport(mapping):
    def fetch(url, folder):
        value = mapping[url]
        if isinstance(value, Exception):
            raise value
        return value
    return fetch


alerts = []

def emit(message):
    alerts.append(message)
    print('HEALTH:', message, flush=True)


def refresh(mapping, *, first=False, gravity_callback=gravity):
    return b.refresh(root=root, fetch=transport(mapping), initial=first,
                     prepare=(lambda: installer.seed_default_adlists(db)) if first else (lambda: None),
                     gravity=gravity_callback, verify=lambda: b.verify_gravity(db), emit=emit)


def meta():
    return b.read_json(root / 'current' / 'manifest.json')


def current(key):
    return hashlib.sha256((root / 'current' / (key + '.txt')).read_bytes()).hexdigest()


hp, hs = b.SOURCES['hagezi'][1]
sp, ss = b.SOURCES['stevenblack'][1]
assert any(isinstance(responses[u], bytes) for u in (hp, hs)), 'No live HaGeZi source'
assert any(isinstance(responses[u], bytes) for u in (sp, ss)), 'No live StevenBlack source'
assert refresh(responses, first=True), 'Initial cache and native Gravity failed'
snapshot()
docker('su', '-s', '/bin/sh', 'pihole', '-c', 'test -r /var/lib/golden-blocklists/current/hagezi.txt && test -r /var/lib/golden-blocklists/current/stevenblack.txt')
print('PASS read permission for actual pihole user', flush=True)
dns_checks()

# All subsequent transport outages are deterministic injected errors at the
# candidate fetch boundary; the downloader above is the real HTTP evidence.
# Gravity and SQLite are real in every successful refresh below.
if isinstance(responses[hs], bytes):
    assert refresh({**responses, hp: b.FeedError('HTTP 404')})
    assert meta()['hagezi']['source'] == hs
    snapshot()
    print('PASS injected HaGeZi primary 404 -> actual GitLab payload -> native Gravity', flush=True)
else:
    print('UNVERIFIED HaGeZi alternate live payload unavailable', flush=True)
if isinstance(responses[hp], bytes):
    assert refresh({**responses, hs: b.FeedError('HTTP 404')})
    assert meta()['hagezi']['source'] == hp
    snapshot()
    print('PASS injected HaGeZi secondary 404 -> actual primary -> native Gravity', flush=True)
if isinstance(responses[ss], bytes):
    assert refresh({**responses, sp: b.FeedError('HTTP 404')})
    assert meta()['stevenblack']['source'] == ss
    snapshot()
    print('PASS injected StevenBlack primary 404 -> actual mirror -> native Gravity', flush=True)
else:
    print('UNVERIFIED StevenBlack live secondary unavailable; fixture test only', flush=True)

outage = {**responses, hp: b.FeedError('HTTP 404'), hs: b.FeedError('HTTP 404')}
old = current('hagezi')
assert refresh(outage) and current('hagezi') == old
snapshot()
warning_count = len(alerts)
assert refresh(outage) and current('hagezi') == old and len(alerts) == warning_count
snapshot()
print('PASS repeated HaGeZi outage retains validated bytes and emits no repeat warning', flush=True)
corrupt = {**responses, hp: b'', hs: b'<html>invalid feed</html>\n'}
assert refresh(corrupt) and current('hagezi') == old
snapshot()
print('PASS empty/invalid feeds rejected, native Gravity retains cached entries', flush=True)

all_down = {u: b.FeedError('HTTP 404') for u in responses}
old_generation = b.pointer(root)
old_data = {key: current(key) for key in b.SOURCES}
old_rows = snapshot()
num_calls = len(calls)
assert refresh(all_down) is False
assert b.pointer(root) == old_generation and len(calls) == num_calls
assert {key: current(key) for key in b.SOURCES} == old_data
assert snapshot() == old_rows
print('PASS all four origins down: no Gravity invocation, previous cache/DB intact', flush=True)
dns_checks()

# Before the native update is invoked, simulate a failed Gravity command. The
# candidate must roll the atomic generation pointer back and keep live DB.
assert refresh(responses, gravity_callback=lambda: False) is False
assert b.pointer(root) == old_generation and snapshot() == old_rows
assert {key: current(key) for key in b.SOURCES} == old_data
print('PASS atomic pointer rollback on injected Gravity failure (DB not touched)', flush=True)

# Simulate an interrupted transaction after switching to a complete generation.
old_bytes, old_meta = b.load_generation(root, old_generation, b.validate)
new_gen = b.create_generation(root, old_bytes, old_meta)
b.write_json(root / 'pending.json', {'old': old_generation, 'new': new_gen})
b.activate(root, new_gen)
assert refresh(all_down) is False
assert b.pointer(root) == old_generation and snapshot() == old_rows
print('PASS recovery from interrupted journaled atomic switch', flush=True)

assert refresh(responses)
snapshot()
dns_checks()
print('PASS source recovery: native Gravity and DNS revalidated', flush=True)
assert b.read_json(root/'health.json')['issues'] == [], 'Expected recovered health on at least one source per list'

# Distinct status for an unavailable live endpoint; never label it a pass.
if live_errors:
    print('LIVE ORIGIN ACCEPTANCE INCOMPLETE:', ', '.join(live_errors), flush=True)
    raise SystemExit(2)
print('ALL ISOLATED GRAVITY AND LIVE SOURCE GATES PASSED', flush=True)
