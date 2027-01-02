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

# Golden VPN Max v1.5.1 Public Preview 3 — Acceptance



Evidence dated 28 December 2026 · [Preview 3 released 29 December 2026](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3) · International Clean Install Fix · **Public pre-release; not Final or production-ready.**

## Scope and lineage

Preview 3 repackages the byte-identical inner source/test tree of the tested International Clean Install Lab (SHA-256 `8572baf148c5e1745d186e44d5c909236776b54216d1f0fc4e87b47542d98f92`). The new named archive and sidecar are separate from the Lab and both previous releases. Its own digest is published outside the archive to avoid a self-hash. Only outer documentation/evidence/checksums are updated after testing. No new runtime change, upgrade path, or skipped test is introduced by this packaging step.

First Preview SHA-256: `290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8`. Preview 2 SHA-256: `196fc9b68d8462add452f4e4ae8d83aac337a411bea19e6275e2615f4c501710`. Preview 2's unattended clean install on a fresh Oracle host **failed** at firewall snapshot verification; manual review/approval and resumption were required. Its later healthy server checks and three reboots are not inherited as Preview 3 evidence.

Preview 3 introduces English-default presentation (installer, dashboard, Doctor, Telegram; retains VI/DE), explicit review/approval of ordered host firewall snapshots, and safe diagnostic messages with regression tests. No firewall rule engine, crypto format, service-unit ordering, DNS policy, WireGuard profile or theme design changes. The independent provider firewall is outside host exact-check coverage.

## Actual Ubuntu test record

| Check | Result |
|---|---|
| Exact Lab SHA, internal manifest and post-test checksum | PASS (operator transcript) |
| Heuristic secret/PII scan and syntax | PASS (112 text files; heuristic only) |
| Earlier Debian workspace suite, 022 and 077 | 280/283 each; three systemd environment failures per mask |
| Ubuntu 24.04.5 AMD64, 022 and 077 | 283/283 each; 566/566 executions, actual operator test output |
| Three systemd fixture tests per mask | Earlier Debian FAIL (working-directory setup/environment); actual Ubuntu PASS, invalid foreign/old ordering exit 1 as expected, final exit 0 |
| Installer staging permissions | Initial unsafe inherited umask 002 refused; fresh extraction under 022 passed, without bypass |

Full offline detail and exact transcript excerpts: [Evidence](docs/EVIDENCE.md). The actual Ubuntu fixture result does not override or conceal the earlier failed environment, and is not proof of system reboot.

## Live clean install — Oracle Cloud E2.1.Micro

| Gate | Result and boundary |
|---|---|
| Fresh Ubuntu 24.04.5 LTS AMD64 installation | PASS; operator attestation, supported by clean image and installer transcript. Integrated explicit human firewall approval; no manual code/rule repair. |
| Installer internal checks (9 checks) | Reached client-confirmation gate; operator confirms completion (9/9 required by gate). |
| Installer default English and client-confirmed status | PASS; English transcript and operator confirmation |
| Doctor V2 English | PASS 18/18, operator attestation (17 mandatory checks plus local backup integrity). No separate final raw Doctor output supplied. |
| Host firewall / healthz | PASS per operator (healthz ok/fresh); final raw output not supplied. No public external firewall probe claimed. |
| HOME+ and Full Tunnel handshake | PASS 2/2, installer transcript |
| Dashboard via VPN IP and hostname, Full Tunnel Internet via VPS IPv4 | PASS, operator attestation |
| Live DNS / ad blocking | Server-side Doctor reported PASS; independent iPhone DNS, leak and public port tests UNVERIFIED |
| Three actual reboots with recovery of this release | UNVERIFIED; no Preview 3 reboot evidence supplied |
| Dashboard all three themes on real iPhone | UNVERIFIED as full device/theme test; synthetic render and localization fixtures only |
| Encrypted .gvb export, download SHA and isolated rehearsal | UNVERIFIED on live host; offline fixture passes are separate |
| Private Telegram and external Healthchecks Down/Up | UNVERIFIED; no dedicated bot/check created for this candidate |
| Full DR, other providers/ARM64, independent security audit | UNVERIFIED |

Operator attestations are explicitly distinguished from captured transcripts in [Evidence](docs/EVIDENCE.md). Public Preview is a free community test release, not a claim of comprehensive certification. Do not install on production or upgrade an existing Golden host.

## Reproduce the offline suite

Verify the named release ZIP and sidecar against the separately published digest, extract as a normal user under umask 022 or 077, check outer SHA256SUMS, then cd golden-vpn-max and run:

~~~bash
python3 -IB pack_manifest.py --check
bash tests/verify_offline.sh
python3 -IB pack_manifest.py --check
~~~

The runner uses both umasks. Do not run these fixtures as root or supply credentials; they use local subprocesses and fixture sockets. Verify outer hashes again. Complete remaining device, reboot, backup and external integration checks only on disposable VPSs. See [installation](INSTALL.md), [security](SECURITY_MODEL.md) and [external heartbeat](HEALTHCHECKS.md).

## Named Public Preview 3 archive

`Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3.zip`

SHA-256: `869632cd3f88976b3b467fccb9938acd8923155ae393670a5bd05d93a5bf37b4`
