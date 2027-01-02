# Golden VPN Max

Run your own WireGuard VPN with Pi-hole filtering and Unbound DNS on a small Ubuntu 24.04 VPS. Free, open-source software for people who want to manage their own network from an iPhone.

**[Download Preview 3.1 R2 ZIP](https://github.com/ziegepapa/golden-vpn-max-public/releases/download/v1.5.1-public-preview.3.1-r2/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_R2_NOT_RELEASED.zip)** · [SHA-256 file](https://github.com/ziegepapa/golden-vpn-max-public/releases/download/v1.5.1-public-preview.3.1-r2/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3_1_CANDIDATE_R2_NOT_RELEASED.zip.sha256) · [Release notes](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3.1-r2)

**Tester Only.** Use a fresh disposable x86_64 VPS. This pre-release is not Final. Keep it off production servers.

[Installation guide](INSTALL.md) · [Tiếng Việt](INSTALL.vi.md) · [Source](golden-vpn-max/) · [Acceptance](ACCEPTANCE.md) · [Evidence](docs/EVIDENCE.md) · [Security model](SECURITY_MODEL.md)

![Jade VPN devices, Premium overview and Glass server dashboard](dashboard-r2.jpg)

*Actual dashboard renders with sample data at mobile dimensions. Open a full-size backup view in [Jade](backup-jade.png), [Premium](backup-premium.png) or [Glass](backup-glass.png).*

## What you control

- Manage WireGuard profiles and check server health from a VPN-only dashboard.
- Filter DNS with two blocklists, automatic fallback and a last-known-good local cache.
- Export encrypted backups and opt into Telegram notifications or Healthchecks monitoring.

## Install on a disposable VPS

1. Read the [installation guide](INSTALL.md) and check the firewall requirements. Keep DNS and the dashboard private.
2. Download both files above. Verify the ZIP and internal checksums before running any code. The original filename includes `NOT_RELEASED` to preserve the tested bytes.
3. From the verified `golden-vpn-max` directory, run `sudo bash install.sh --trial`. Choose **3** for preflight, then rerun and choose **1** only after reviewing the host. Stop if anything is unfamiliar.

**ZIP SHA-256**

```text
5fd6ff4e23ee586072ed7687fd31ef6f3c70200d2ef11fedb4024a2dbde4dd69
```

## What passed on 2 January 2027

| Test | Result |
| --- | --- |
| [R2 Ubuntu 24.04 CI](https://github.com/ziegepapa/golden-vpn-max-public/actions/runs/53329713141) | 624/624 · 312 per umask |
| Oracle x86_64 · earlier Candidate | Clean Install PASS · 3/3 reboots |
| HaGeZi · earlier Candidate | DNSBunker fault → live GitLab PASS |
| StevenBlack · R2 on the same VPS | Simulated Raw 404 → live jsDelivr HTTPS → Gravity PASS |
| R2 native checks | 283,209 Gravity rows · SQLite OK · DNS PASS · Doctor 18/18 |
| Cache and recovery | Empty/corrupt feeds rejected, warnings deduplicated and recovery verified on R1. Stale data rejected in R2 regression tests. |

jsDelivr caches GitHub content over HTTPS and may lag the primary. It is not an independent publisher mirror. R2 was staged on the existing test VPS. A fresh R2 install and three reboots were not repeated. Unattended timer execution needs further observation. Other providers, ARM64 and an independent security audit remain unverified.

[Share a test result in Discussion #2](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2) with your Ubuntu version and PASS, FAIL or STOPPED. Omit IPs, hostnames, keys, tokens and QR codes.
