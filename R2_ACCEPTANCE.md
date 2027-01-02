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

## Clean test host

Check the ZIP digest against the value above and run `sha256sum --strict -c <filename>.zip.sha256` using the actual filename. Extract into a fresh directory, enter the extracted root and run `sha256sum --strict -c SHA256SUMS`. Stop on any mismatch. Review [host prerequisites](INSTALL.md) and ignore historical Preview 3 download commands. From golden-vpn-max run `python3 -IB pack_manifest.py --check`, then `sudo bash install.sh --trial` on the disposable host only. Select 3 for preflight first. Review the firewall rules before installing. Never expose DNS or Dashboard publicly.
