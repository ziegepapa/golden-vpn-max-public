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

## Historical evidence for Preview 3

# Public Preview 3 — sanitized acceptance evidence

Date: 28 December 2026. Target: one dedicated fresh Oracle Cloud E2.1.Micro, AMD64, Ubuntu 24.04.5 LTS (952 MiB RAM). No production system, private release, endpoint, hostname, client keys, bot credentials, or live backup is included in this record.

## Evidence provenance

- Exact laboratory ZIP SHA-256: `8572baf148c5e1745d186e44d5c909236776b54216d1f0fc4e87b47542d98f92`. The operator supplied the checksum and Termius results. The named Public Preview 3 ZIP repackages the identical verified inner source and tests; only outer public documentation, evidence and its archive manifest are changed.
- Fresh-image output: cloud-init completed, existing Golden/Pi-hole paths absent, available RAM 716 MiB and free disk 46 GiB. External known digest, sidecar and internal checksums matched.
- First staging rehearsal of this candidate halted with `ValueError: Unsafe owner or write permissions.` The initial extraction inherited umask 002 (directories 0775); this was reproduced locally. A fresh extraction under 022 resolved the unsafe modes without altering the source or relaxing staging validation.
- Operator terminal reported the English installer, an explicit ordered firewall snapshot hash and exact manual APPROVE prompt, and then the iPhone validation checkpoint. A preceding mistyped confirmation stopped safely before installation; the copied exact ASCII confirmation succeeded. No manual program or firewall-rule repair was needed or reported. This is authorized review/approval, not automatic approval of unknown rules.

## Offline test transcript excerpts — actual Ubuntu

```text
PASS: 112 text files, heuristic patterns; no real keys/tokens/personal branding detected. Not proof of absence of every secret.
PASS syntax: {'.py': 75, '.js': 9, '.sh': 6, 'inline': 0}
PASS: actual Dashboard translator EN default, VI/DE, mutation/reload preference and verbatim text
PASS launcher companion with simulated TTY/root gate. Source 755 unchanged -> 0700 workspace, 0600 copies, isolated python3 manifest, bootstrap arguments, cleanup
PASS launcher companion with simulated TTY/root gate. Source 700 unchanged -> 0700 workspace, 0600 copies, isolated python3 manifest, bootstrap arguments, cleanup
Ran 283 tests in 191.949s
OK
Ran 283 tests in 191.475s
OK
POST_TEST_CHECKSUM_PASS
OFFLINE_SUITE_PASS
```

The runner used 022 then 077 in one verified extraction, not two separately extracted archives. Fixture streaming through rehearsal peaked at 73,984 KiB with 32,505,856 bytes of synthetic input. Not a production load benchmark.

## Three systemd checks (each umask)

| Test | Earlier Debian workspace | Actual Ubuntu operator log |
|---|---|---|
| test_effective_foreign_drop_in_can_reintroduce_cycle | FAIL: environment setup, not an observed product cycle | PASS: foreign-drop-in exit 1, expected ordering cycle detected |
| test_original_cycle_detected | FAIL: environment setup | PASS: old-nss exit 1, expected ordering cycle detected |
| test_plan_and_vendor_fixture_is_acyclic | FAIL: environment setup | PASS: final fixture exit 0 |

Earlier workspace: 280/283 each, 560/566 aggregate, not a full pass. The three failures reproduced on unmodified Preview 2 and emitted `Failed to setup working directory: No such file or directory`; normal /tmp and /run paths were unavailable. On actual Ubuntu the same tests ran in user/fixture mode, not a live system-manager boot. Both runs printed the expected negative-case ordering cycle involving nss-lookup.target and the positive final exit 0. No checks skipped, weakened, or relabeled. Therefore actual Ubuntu fixture suite: 566/566, while the earlier environment remains recorded as failed. Neither suite proves reboot behavior.

## Live client evidence

Installer transcript, before final operator confirmation:

```text
PASS: both profiles have recorded handshakes. The VPS cannot independently verify Safari or DNS on the iPhone.
Have you tested the iPhone?
1. Both profiles open Dashboard by IP and domain, and Full Tunnel reaches the Internet via the VPS IP
2. Not fully tested; keep checkpoint (Enter)
```

Subsequent maintainer/operator attestation (28 December): clean install completed, client-confirmed; English Doctor V2 18/18 Pass; healthz ok/fresh; both HOME+ and Full Tunnel handshakes; Dashboard by IP/domain and Full Tunnel Internet egress through the test VPS passed. Host firewall passed without manual repair. No separate raw Doctor/healthz/checkpoint completion output was supplied with this attestation; do not present it as an independently captured log. No three-reboot evidence for this exact candidate was supplied. No live external DNS/ad-block/leak test, public-port probe, complete iPhone three-theme acceptance, real encrypted export/hash/rehearsal, Telegram or Healthchecks proof was supplied. These remain unverified separately, even though offline fixtures and server-side Doctor checks passed.

No Final or production recommendation. One Oracle test VM is not certification of every provider.
