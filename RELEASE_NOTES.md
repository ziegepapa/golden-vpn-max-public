# Golden VPN Max

Run your own WireGuard VPN with Pi-hole filtering and Unbound DNS on a small Ubuntu 24.04 VPS. Free, open-source software for people who want to manage their own network from an iPhone.

**[Download Preview 3.1 R2 ZIP](https://github.com/ziegepapa/golden-vpn-max-public/releases/download/v1.5.1-public-preview.3.1-r2/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_R2_NOT_RELEASED.zip)** · [SHA-256 file](https://github.com/ziegepapa/golden-vpn-max-public/releases/download/v1.5.1-public-preview.3.1-r2/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_R2_NOT_RELEASED.zip.sha256) · [Release notes](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3.1-r2)

**Tester Only.** Use a fresh disposable x86_64 VPS. This pre-release is not Final. Keep it off production servers.

| Test | Result |
| --- | --- |
| [R2 Ubuntu 24.04 CI](https://github.com/ziegepapa/golden-vpn-max-public/actions/runs/53329713141) | 624/624 · 312 per umask |
| Oracle x86_64 · earlier Candidate | Clean Install PASS · 3/3 reboots |
| HaGeZi · earlier Candidate | DNSBunker fault → live GitLab PASS |
| StevenBlack · R2 on the same VPS | Simulated Raw 404 → live jsDelivr HTTPS → Gravity PASS |
| R2 native checks | 283,209 Gravity rows · SQLite OK · DNS PASS · Doctor 18/18 |
| Cache and recovery | Empty/corrupt feeds rejected, warnings deduplicated and recovery verified on R1. Stale data rejected in R2 regression tests. |

jsDelivr caches GitHub content over HTTPS and may lag the primary. It is not an independent publisher mirror. R2 was staged on the existing test VPS. A fresh R2 install and three reboots were not repeated. Unattended timer execution needs further observation. Other providers, ARM64 and an independent security audit remain unverified.

**Golden VPN Max v1.5.1 — Public Preview 3.1 R2 · Tester Only · 2 January 2027**

Use a fresh disposable Ubuntu 24.04 x86_64 VPS only. No production or in-place upgrades. This is a pre-release, not Final. Preview 3's HaGeZi URL returned 404. Earlier releases remain unchanged.

- R2 [Ubuntu 24.04 suite](https://github.com/ziegepapa/golden-vpn-max-public/actions/runs/53329713141) passed 312/312 under each umask (022 and 077), 624/624 total. Regression tests covered stale versions, conflicting same-date hashes, invalid dates and last-known-good retention.
- On the disposable Oracle Ubuntu 24.04.5 x86_64 installation, the operator injected a GitHub Raw 404 into the R2 module. Actual jsDelivr HTTPS returned 200 and 85,916 publisher domains. Native Gravity passed with 283,209 rows across two lists. SQLite integrity was OK, DNS blocked doubleclick.net and allowed example.com, Doctor passed 18/18 and healthz was OK/fresh. The original cache was restored and the timer resumed.
- Earlier Candidate on that VPS passed Clean Install, three reboots, operator-reported iPhone profiles, HaGeZi failover to live GitLab, last-known-good retention, empty/corrupt feed rejection, recovery and repeat-warning suppression. R2 was tested as a staged module on this installation. A full R2 reinstall and reboot sequence were not repeated.
- jsDelivr is an HTTPS CDN for GitHub-hosted StevenBlack content. Its cache can lag GitHub. It is not a fully independent official mirror. R2 rejects older StevenBlack publisher dates than the validated cache. The first install has no previous version to compare.
- Unattended daily refresh needs further observation. Other providers, ARM64 and an independent security audit remain unverified.

[Download the named R2 ZIP and matching .sha256](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3.1-r2). The original NOT_RELEASED filename and packaging-time pending notes are preserved to keep the tested bytes unchanged. This dated record supersedes those pending results. Do not use the automatic GitHub source archives or run the maintainer-only failover harness on a fresh install.

ZIP SHA-256 `5fd6ff4e23ee586072ed7687fd31ef6f3c70200d2ef11fedb4024a2dbde4dd69`

Report sanitized PASS, FAIL or STOPPED results in [Discussion #2](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2). Never share keys, QR codes, addresses or credentials.

---

# Golden VPN Max v1.5.1 — Public Preview 3



**International Clean Install Fix** · Ubuntu 24.04 LTS · Public pre-release (not Final).

- English defaults for installer, Dashboard, Doctor and Telegram; VI and DE retained.
- Explicit human review/approval of ordered host firewall snapshots; fail closed on unknown or changed rules. More specific safe failure diagnostics.
- Same tested Lab runtime, themes, firewall engine, DNS policy, WireGuard profile behavior, service ordering and backup cryptography. No live upgrade or private DR kit.
- Actual fresh Ubuntu 24.04.5 AMD64 clean install on Oracle E2.1.Micro passed without manual code/rule repair, per operator. Both WireGuard profiles recorded handshakes; operator confirms client-confirmed, English Doctor 18/18, healthy fresh healthz, Dashboard by IP/domain and Full Tunnel Internet through VPS.
- Actual Ubuntu offline suite: 283/283 per umask (566/566 total). Earlier Debian workspace still recorded 280/283 per umask because three systemd verification tests failed environment setup. The unchanged tests passed on actual Ubuntu, with expected negative-cycle exits and final exit 0. No skipped tests.
- Still unverified on this build: three real reboots, full iPhone three-theme/DNS leak/public edge checks, live encrypted .gvb export/download/rehearsal, Telegram and Healthchecks, other providers and full DR.

See [Acceptance](ACCEPTANCE.md) and [sanitized evidence](docs/EVIDENCE.md) in the named ZIP. It contains the same inner source as the checksum-pinned Lab; outer documentation/checksums have been refreshed. Earlier releases are preserved. Volunteer testing on disposable new VPSs only; no paid services or donations.
