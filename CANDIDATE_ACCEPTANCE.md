> **Historical R1 candidate record (31 December 2026).** The published R1 Candidate and its ZIP are unchanged. This record and its commands concern R1 only. Current R2 status and test-only procedure: [R2 acceptance](R2_ACCEPTANCE.md).

# Preview 3.1 — candidate acceptance record (not released)

31 December 2026. Based on public main merge `b45d281e2cc694e00f2cdcfd4c6354464963da1b`. This is a new candidate archive, not the published Preview 3 or an approved release. Preview 3's 114-file source, 566/566 operator Ubuntu test history, release SHA, tags and acceptance remain untouched. Candidate inner manifest covers 115 entries plus the manifest itself (116 files). No production or Private repository was accessed.

## Observed sources (31 December)

| HTTPS endpoint | HTTP | Version / date | publisher domains | SHA-256 observed |
| --- | --- | --- | ---: | --- |
| HaGeZi former GitHub URL | 404 | — | — | — |
| `https://hagezi-mirror.dnsbunker.org/adblock/multi.txt` | 200 | `2026.1231.1059.06` | 197676 | `1d5ab3f08e8ca15f0988928353efdb61c916453e66d5d5493960e6ee56e31efe` |
| `https://gitlab.com/hagezi/mirror/-/raw/main/dns-blocklists/adblock/multi.txt` | 200 | `2026.1231.0753.15` | 197681 | `b2f01a565b5207afc642687535c035d6aef90a96616ff4b82da3d4eac2178a15` |
| `https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts` | 200 | 30 Dec 2026 22:13:31 UTC | 85360 | `7d2df0caaa43248b1aef6b1bef8a714923f93016b43dd66054524e8790233030` |
| `https://sbc.io/hosts/hosts` | 503 (two direct attempts and candidate downloader) | unverified | — | — |

HaGeZi DNSBunker contained 197682 physical lines / 4,537,566 bytes; GitLab contained 197687 physical lines / 4,537,634 bytes. Their six-line headers matched the actual unique ABP entries. Both are published alternatives; the corresponding version timestamps differ as expected for the independently updated build and daily mirrors. StevenBlack's publisher count of 85360 excludes local special records; 92197 physical lines / 2,580,928 bytes. The old HaGeZi URL was directly confirmed 404; the maintainer's GitLab README reports an account suspension and appeal, without an established cause. Do not equate observed hashes with vendor signatures or assume future content has the same hashes.

## Candidate results, not release claims

| Check | Result |
| --- | --- |
| Direct candidate cache bootstrap (`refresh(..., prepare_only=True)` in a workspace) | PASS: both approved list types validated; primary HaGeZi and primary StevenBlack selected; StevenBlack alternative HTTP 503 recorded; no host DB/service touched |
| Official Pi-hole FTL v6.9.1 (`pihole-FTL-amd64`, SHA-256 `f947fb7801f5de49db32791af0795c70f35f66e993b7afa2fee2e86ccfd68c24`) real `gravity parseList` with official Pi-hole schema, separate throwaway SQLite database | PASS: StevenBlack 85361 exact (1 non-domain ignored); HaGeZi preferred 197676 ABP (0 invalid); HaGeZi alternate 197681 ABP (0 invalid); `PRAGMA integrity_check` = ok. This is only the real FTL import primitive, NOT a running Pi-hole or full `pihole -g` test. |
| Candidate offline tests, available Debian 13 workspace, umask 022 | 300/303; three unchanged systemd fixture tests failed due missing `/tmp`/`/run` environment (`Failed to setup working directory: No such file or directory`) |
| Same exact source, umask 077 | 300/303; same three failures; no skips; 600/606 aggregate. The new fallback/cache/validation/installer regressions passed. |
| Candidate source manifest, secret/PII heuristic scan, syntax and existing application/unit fingerprints | PASS; 114 text files scanned, 115 manifest entries; 77 Python, 9 JavaScript, 6 shell syntax checks. No independent proof of absence of secrets. |
| Official Pi-hole initial executable pin | Both immutable raw URL and codeload archive yielded the same previously reviewed digest `755d4fe51cdfa29352df9e172f950acbe4da1d0a497ed9f3ba6e72c4c4bc29ba`. Cache fallback is constrained to that exact digest. Downstream chain not pinned. |
| Ubuntu 24.04 two-umask suite | NOT RUN; native Ubuntu runner unavailable here. User will run on dedicated VPS. |
| Native Pi-hole Gravity refresh, systemd timer activation, full Clean Install, real rollback, cold-start/resume, reboot, iPhone, DNS leak, other providers/ARM64 | UNVERIFIED for candidate. Do not publish or deploy to production. |
| StevenBlack independent official mirror HTTPS availability and full executable/dependency mirror/cache design | OPEN: HTTPS mirror returns 503; no unsafe cleartext fallback; complete downstream dependency resilience not implemented. |

## VPS test procedure (not production)

Use a new dedicated Ubuntu 24.04 (AMD64 initially) test VPS, with provider snapshot/console and working SSH. Do not run these commands against any existing Golden or production Pi-hole. Transfer the candidate archive and separately supplied SHA-256 sidecar. From the directory containing both, as a normal user:

```bash
set -euo pipefail
umask 077
z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_NOT_RELEASED.zip
sha256sum --strict -c "$z.sha256"
unzip -t "$z"
d=$(mktemp -d "$HOME/golden-preview31-test.XXXXXX")
unzip -q "$z" -d "$d"
cd "$d/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_NOT_RELEASED"
sha256sum --strict -c SHA256SUMS
cd golden-vpn-max
python3 -IB pack_manifest.py --check
python3 -B secret_scan.py
bash tests/verify_offline.sh 2>&1 | tee "$HOME/golden-preview31-offline.log"
python3 -IB pack_manifest.py --check
```

Compare the outer SHA from the sidecar with the separately reported candidate digest. Do not treat a SHA as a publisher signature. STOP if any test fails or output reports an error. The runner must show both `Ran 303 tests` and `OK`, not just the first run. Return the sanitized summary and any failure reason; no logs containing actual private addresses, device profiles, keys or tokens. The existing Preview 3 install guide remains historical: use the **candidate** directory printed above, then follow the clean-host prerequisites and firewall review, not the old release downloads. On a confirmed disposable clean VPS, run `sudo bash install.sh --trial`, select preflight first, then proceed only after reviewing the exact host firewall rules and approval prompt. Stop on any unknown configuration; no bypass.

After a successful candidate install, run the following read-only or explicitly test-host refresh commands. The first update is a real test, not a fixture. The SQLite output includes only managed public list paths, status and row counts.

```bash
sudo -u pihole test -r /var/lib/golden-blocklists/current/hagezi.txt
sudo -u pihole test -r /var/lib/golden-blocklists/current/stevenblack.txt
sudo systemctl status golden-blocklists.timer --no-pager
sudo systemctl start golden-blocklists.service
sudo systemctl status golden-blocklists.service --no-pager
sudo cat /var/lib/golden-blocklists/health.json
sudo pihole -g
sudo sqlite3 -readonly /etc/pihole/gravity.db "SELECT a.address,a.status,COUNT(g.domain) FROM adlist a LEFT JOIN gravity g ON g.adlist_id=a.id WHERE a.address IN ('file:///var/lib/golden-blocklists/current/stevenblack.txt','file:///var/lib/golden-blocklists/current/hagezi.txt') AND a.enabled=1 AND a.type=0 GROUP BY a.id;"
sudo sqlite3 -readonly /etc/pihole/gravity.db 'PRAGMA integrity_check;'
```

Expect exactly two managed rows, status 1 or 2, at least 10000 entries each, integrity `ok`, and DNS policy exactly as before. If you have only a dedicated already-running Pi-hole test VM rather than a new clean Golden VPS, test the candidate's standalone `--prepare-only` first and review the [manual procedure](docs/BLOCKLIST_RESILIENCE.md#later-production-migration-manual-only-after-test-approval) in that isolated environment. This bypasses full Clean Install and cannot be reported as such. Record source versions, sanitized result of native Gravity, timer/health and real outage/restore tests on the disposable host. Preserve console access.

Only after evidence is returned and all gates are satisfied should this candidate be reviewed for a separately named 3.1 release, and the public documentation and Discussion updated. No public release URL exists yet.
