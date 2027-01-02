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

[Download the named R2 ZIP and matching .sha256](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3.1-r2). The original NOT_RELEASED filename and packaging-time pending notes are preserved to keep the tested bytes unchanged. This dated record supersedes those pending results. Do not use the automatic GitHub source archives or run the maintainer-only failover harness on a fresh install.

ZIP SHA-256 `5fd6ff4e23ee586072ed7687fd31ef6f3c70200d2ef11fedb4024a2dbde4dd69`

Report sanitized PASS, FAIL or STOPPED results in [Discussion #2](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2). Never share keys, QR codes, addresses or credentials.

[Installation guide](https://github.com/ziegepapa/golden-vpn-max-public/blob/v1.5.1-public-preview.3.1-r2/INSTALL.md) · [Evidence](https://github.com/ziegepapa/golden-vpn-max-public/blob/v1.5.1-public-preview.3.1-r2/docs/EVIDENCE.md) · [Security model](https://github.com/ziegepapa/golden-vpn-max-public/blob/v1.5.1-public-preview.3.1-r2/SECURITY_MODEL.md)