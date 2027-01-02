# Golden VPN Max v1.5.1 — Public Preview 3.1 Candidate R2

**Tester Only · separate unpublished candidate · 2 January 2027.** Do not install on production. Based on exact earlier Candidate archive SHA-256 `622c2929aab9098ea32e05de848646f87c1d1438865a87bb9e546cf44923bf87`. The previous ZIP, releases, tags and acceptance history are not replaced.

## Narrow change

- StevenBlack GitHub Raw stays primary; jsDelivr HTTPS is the fallback. No cleartext HTTP or new blocklist. CDN data remains sourced from GitHub; it is not an independent official publisher mirror.
- Existing format/header, byte-size, count, shrink and HTTPS/no-redirect checks retained. StevenBlack publisher UTC date must parse; older versions than LKG and same-date differing digests are rejected, as are dates more than 24 hours ahead of the refresh clock. An equal version and identical SHA may switch origin without changing bytes. This is a rollback guard, not a publisher signature or cold-start freshness guarantee.
- Last-known-good cache file, transaction, timer, HaGeZi selection, DNS/VPN/firewall and other runtime files retained. The retired HTTPS URL is accepted only for historical LKG provenance, never downloaded.

## Evidence supplied by the test VPS operator (R1, 2 January)

- Ubuntu 24.04.5 x86_64 Oracle disposable host: 303/303 each umask, total 606/606. Clean Install; Doctor 18/18; 3 distinct confirmed reboots; both iPhone profiles reported working. Timer enabled/active and manual refresh succeeded; unattended daily refresh not observed.
- Real Gravity 283,209 entries, exactly two managed feeds, SQLite integrity ok; doubleclick.net blocked, example.com allowed.
- Injected HaGeZi primary 404 switched to actual GitLab HTTP 200; live Gravity passed. Both/all sources unavailable, empty/corrupt bytes, LKG preservation, rollback/recovery and warning deduplication passed. StevenBlack sbc.io HTTPS no HTTP response (000); no successful live secondary at that time.
- Direct three-origin StevenBlack probe at 17:03 UTC: all returned 200, no redirects, 85,916 publisher domains, 2,597,835 bytes, date 31 December 2026 15:01:11 UTC; all passed R1 validator and matched SHA-256 `dd31f90d261c1027c716c984d0f40bf7c9ee62502ef76309249daab8660bd928`. GitHub Contents API also matched. sbc.io used cleartext HTTP, so excluded. jsDelivr x-jsd-version master, shared cache max age 43,200s, client max age 604,800s, Age 38,885s; zero observed version/content difference from primary at that time. A stale CDN version must not replace a newer LKG.

## R2 acceptance gate

| Check | Status |
| --- | --- |
| Focused blocklist/installer tests | 30/30 on workspace, 9 new freshness/provenance regression tests |
| Debian 13 workspace, both masks | 309/312 each (618/624); exactly three unchanged systemd ordering checks could not initialize because this sandbox lacks /tmp and /run. Not an Ubuntu PASS. |
| Inner manifest, heuristic privacy scan, syntax and application/Ops fingerprints | PASS; 115 inner manifest entries, 114 source text files scanned. |
| New exact Ubuntu 24.04 two-umask suite | Required: 312/312 per umask (624 total); QA run [53329713141](https://github.com/ziegepapa/golden-vpn-max-public/actions/runs/53329713141) on a separate QA branch. Consult its final logs; this test archive does not pre-claim a pass. |
| Live R2 primary-injected-404 to actual jsDelivr, native Gravity, SQLite, DNS, Doctor and healthz | Pending dedicated test VPS execution; successful download alone is not failover PASS |
| Production, other providers, ARM64, unattended timer cadence, client leak/public edge/full iPhone themes, full DR and complete dependency resilience | Not claimed; production prohibited |

Do not publish or promote based on R1 evidence. The R2 test below runs the new standalone module on the existing disposable test deployment and restores its original cache; it is not a new Clean Install of R2. Preserve provider console and snapshot access. No concurrent manual Gravity or cache operations while testing.

## VPS verification, existing golden-vpn-test only

Transfer the R2 ZIP and its sidecar into the test user's home directory, review the separately communicated SHA, then run in that directory:

```bash
(
set -euo pipefail
umask 077
test "$(hostname -s)" = golden-vpn-test
z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_R2_NOT_RELEASED.zip
sha256sum --strict -c "$z.sha256"
unzip -tq "$z"
d=$(mktemp -d "$HOME/golden-preview31-r2.XXXXXX")
unzip -q "$z" -d "$d"
cd "$d/${z%.zip}"
sha256sum --strict -c SHA256SUMS
(cd golden-vpn-max
 python3 -IB pack_manifest.py --check
 bash tests/verify_offline.sh 2>&1 | tee "$HOME/golden-r2-offline.log")
test "$(grep -c '^Ran 312 tests in ' "$HOME/golden-r2-offline.log")" = 2
test "$(grep -cx OK "$HOME/golden-r2-offline.log")" = 2
echo 'PASS: 624/624'

# Review the test script and keep a provider console/snapshot available.
# Stage only the exact manifest-verified test and module, privately as root.
stage=$(sudo mktemp -d /root/golden-r2.XXXXXXXX)
sudo install -m 0600 golden-vpn-max/blocklists.py "$stage/blocklists.py"
sudo install -m 0600 VPS_STEVENBLACK_FAILOVER.py "$stage/VPS_STEVENBLACK_FAILOVER.py"
sudo cmp -s golden-vpn-max/blocklists.py "$stage/blocklists.py"
sudo cmp -s VPS_STEVENBLACK_FAILOVER.py "$stage/VPS_STEVENBLACK_FAILOVER.py"
echo "Private staging: $stage"
sudo /usr/bin/python3 -IB "$stage/VPS_STEVENBLACK_FAILOVER.py" --confirm-disposable-test 2>&1 | tee "$HOME/golden-r2-live-failover.log"
sudo rm -- "$stage/blocklists.py" "$stage/VPS_STEVENBLACK_FAILOVER.py"
sudo rmdir -- "$stage"
)
```

Test injects a 404 only at the primary fetch boundary. jsDelivr is fetched via the actual R2 downloader and validated against existing LKG. Actual Pi-hole Gravity and real DNS/Doctor/healthz are tested. The temporarily paused blocklist timer is resumed only after restoring the old generation and checking Gravity/DNS. Installed module is not modified. A failure (including stale CDN or unreachable origin) is NOT a pass. If rollback cannot be validated, keep the timer paused and inspect using the test VPS console/snapshot; do not blindly restart or delete cache. Return only sanitized result lines; no raw private logs or device secrets.
