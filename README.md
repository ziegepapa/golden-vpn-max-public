<div align="center">

# Golden VPN Max

**Your network. Your server. Your control.**

Self-hosted WireGuard VPN · Private DNS · Mobile-first dashboard

**v1.5.1 Public Preview 2** · Ubuntu 24.04 LTS · MIT (Golden code) · VI / DE / EN

**544 / 544 offline test executions passed** · Provider-neutral VPS · No public dashboard

*Preview for disposable test servers — real clean-install validation is still pending.*

[Download Public Preview 2](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.2) · [Get started](INSTALL.md) · [Browse source](golden-vpn-max/) · [Tiếng Việt](INSTALL.vi.md) · [Security](SECURITY.md) · [Test evidence](ACCEPTANCE.md) · [Volunteer testing](https://github.com/ziegepapa/golden-vpn-max-public/issues/1)

</div>

![Golden VPN Max v1.5.1 Public Preview — Jade VPN, Premium Overview, and Glass Server & DNS](golden-vpn-max-public-preview-poster.png)

*Actual shipped dashboard rendered with English selected and synthetic data; Jade VPN, Premium Overview and Glass Server & DNS. Not a real iPhone or live server test.*

> **Public preview, not a production recommendation.** The v1.5.1 Clean Install runtime is packaged here with generic help text, public documentation and no personal server data. Designed for compatible Ubuntu 24.04 LTS servers regardless of hosting provider; live compatibility has not yet been certified. Offline validation does not replace a real fresh-VPS installation, reboot and iPhone acceptance.

> **Calling volunteer testers!** Help validate the Public Preview on a disposable Ubuntu 24.04 VPS. [Join the test call / Tham gia thử nghiệm](https://github.com/ziegepapa/golden-vpn-max-public/issues/1). Feedback is welcome; no payment is requested.

## What you get

| Everyday use | Under the hood |
|---|---|
| HOME+ and Full Tunnel | Split-tunnel or IPv4 full-tunnel WireGuard profiles |
| Private DNS and ad filtering | Pi-hole + validating Unbound; StevenBlack + HaGeZi Multi Normal |
| Dashboard on the VPN only | Admin and viewer roles; no new public web endpoint |
| Compact encrypted backup | Internal checks, authenticated .gvb export and isolated file rehearsal |
| Doctor and health snapshots | Ordered host firewall verification, service status and resource monitoring |
| Optional Telegram alerts and external heartbeat | Your own bot and optional Healthchecks setup |
| Comfortable on a small VPS | Targets modest servers (1 GB RAM minimum, 2 GB recommended); no performance SLA |

<details>
<summary><strong>Encrypted Backup &amp; Recovery</strong> — view the three dashboard themes</summary>

Download an encrypted `.gvb` export and rehearse file recovery in isolation without writing to the running system. An isolated rehearsal is not a full disaster-recovery test.

<table>
<tr><th>Premium</th><th>Jade</th><th>Glass</th></tr>
<tr>
<td><img src="backup-premium.png" alt="Golden VPN Premium — encrypted backup, verified recovery and download ready" width="250"></td>
<td><img src="backup-jade.png" alt="Golden VPN Jade — encrypted backup, verified recovery and download ready" width="250"></td>
<td><img src="backup-glass.png" alt="Golden VPN Glass — encrypted backup, verified recovery and download ready" width="250"></td>
</tr>
</table>

*Actual shipped English UI rendered in WebKit at 390 × 720 using synthetic API responses. The displayed verification and recovery status is sample data, not a live system or iPhone test.*

</details>

## How it fits together

~~~mermaid
flowchart LR
  D[Phone / computer] -->|WireGuard UDP 51820| W[WireGuard on your VPS]
  W -->|Authorized admin peer| A[Private dashboard]
  W -->|DNS 10.66.66.1| P[Pi-hole]
  P --> U[Unbound]
  W -->|Full Tunnel IPv4| I[Internet]
  A --> B[Privileged broker]
  B --> C[Backup / config]
  O[Optional local monitoring] -->|Outbound| T[Telegram / Healthchecks]
~~~

HOME+ routes the VPN subnet and private DNS through WireGuard; ordinary Internet traffic goes directly. Full Tunnel routes IPv4 through WireGuard and blocks tunneled IPv6 instead of providing IPv6 Internet. DNS and dashboard ports must not be public.

## Start here

1. Use a disposable, freshly provisioned Ubuntu 24.04 LTS server with SSH/sudo and recovery console access. AMD64 or ARM64, systemd, a publicly reachable IPv4 endpoint, and the [machine prerequisites](INSTALL.md) are required.
2. Download the [**Public Edition release ZIP and its .sha256**](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.2), not GitHub's automatic source archive.
3. [Verify and install via SSH](INSTALL.md). First use menu 3 for the machine check. Use your own new server's SSH credentials; no previous Golden backup or maintainer's credentials are needed.
4. Only after a successful install, import your own new WireGuard profiles securely and open the dashboard at http://10.66.66.1:8888 over WireGuard.

Do not run this on an existing Golden installation. Live Upgrade and personal DR kits are not part of this public package.

## Public firewall: the same policy for every provider

| Public inbound | Protocol / port | Policy |
|---|---|---|
| SSH | TCP 22 | Allow from trusted administration IPs |
| WireGuard | UDP 51820 | Allow from intended clients (any IPv4 source if roaming requires it) |
| DNS | TCP/UDP 53 | Do not expose |
| Dashboard | TCP 8888 | Do not expose |

DNS and the dashboard are reached through WireGuard, not through public port forwarding. No public HTTP/HTTPS endpoint is needed. Apply the inbound policy at the applicable cloud firewall or self-managed network edge while preserving SSH access, connection replies and required outbound traffic.

**Provider-neutral:** Oracle Cloud, Hetzner, DigitalOcean, Vultr and self-managed servers are examples of deployment targets, not a list of certified providers. See the [provider-by-provider firewall guide (EN)](INSTALL.md#1-prepare) or [hướng dẫn firewall (VI)](INSTALL.vi.md#1-chuẩn-bị). The host exact-check cannot inspect external network rules. Do not disable or flush existing firewalls to bypass a STOP.

## Browse the source

[**Explore the source and tests**](golden-vpn-max/) · [Source checksums](golden-vpn-max/SHA256SUMS) · [Contributing](CONTRIBUTING.md)

The `golden-vpn-max/` directory on `main` is the privacy-reviewed **Preview 2** source snapshot, matching the corresponding ZIP source 108/108 files. Compared with the [first published Preview](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview), 106/108 source files are byte-identical; only `secret_scan.py` (non-runtime privacy scanner) and `SHA256SUMS` changed. Runtime, tests, service units and all three themes are unchanged. The first release is kept as historical evidence, not silently replaced. Use the **named Preview 2 release ZIP** for installation and reproducible release testing, not GitHub's automatic source archive or a moving branch. See [Acceptance](ACCEPTANCE.md#repository-only-documentation-and-source-transparency-polish).

## Verified release — Preview 2

| Check | Result |
|---|---|
| Ubuntu 24.04 isolated normal user, umask 022 | 272/272 PASS |
| Ubuntu 24.04 isolated normal user, umask 077 | 272/272 PASS |
| Archive SHA-256, source manifest, heuristic privacy scan | PASS |
| Real clean installation by provider, three reboots, iPhone, network integrations and full DR | Not yet verified |

Verify the published archive digest directly, then verify the accompanying sidecar (both files must be in the current directory):

~~~bash
z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_2.zip
printf '%s  %s\n' '196fc9b68d8462add452f4e4ae8d83aac337a411bea19e6275e2615f4c501710' "$z" | sha256sum --strict -c - &&
  sha256sum --strict -c "$z.sha256"
~~~

Continue only if both checks report OK. [Full extraction and installation instructions](INSTALL.md#2-verify-and-extract-normal-user).

[Read the full acceptance report](ACCEPTANCE.md). The checksum verifies exact bytes, not publisher identity.

## Recovery, security and transparency

- Export .gvb files to safe storage outside the VPS. Keep their passphrases separately.
- A successful isolated file rehearsal is **not** a complete disaster recovery. The [backup format](golden-vpn-max/BACKUP_FORMAT.md) is also included in the release ZIP.
- Read the [security boundary](SECURITY_MODEL.md), [Pi-hole supply-chain limitation](SUPPLY_CHAIN.md) and [third-party notices](THIRD_PARTY_NOTICES.md) before installation.
- Security issue? Follow [SECURITY.md](SECURITY.md). Never post credentials or live configuration in an issue.

## Support the project

Golden is a free community project in Public Preview. **Volunteer testing is the current priority.** Stars, sanitized bug reports, translations and source contributions are welcome. [Join the test call](https://github.com/ziegepapa/golden-vpn-max-public/issues/1) or read [CONTRIBUTING.md](CONTRIBUTING.md). No donations, paid installation, hosted VPN or support SLA are offered.

Golden's own code is available under the [MIT license](LICENSE). Upstream projects and downloaded lists retain their respective licenses. Golden is independent and is not endorsed by those upstream projects.
