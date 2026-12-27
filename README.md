<div align="center">

# Golden VPN Max

**Your network. Your server. Your control.**

Self-hosted WireGuard VPN · Private DNS · Mobile-first dashboard

**v1.5.1 Public Preview** · Ubuntu 24.04 LTS · MIT (Golden code) · VI / DE / EN

**544 / 544 offline test executions passed** · Provider-neutral VPS · No public dashboard

*Preview for disposable test servers — real clean-install validation is still pending.*

[Download Public Preview](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview) · [Get started](INSTALL.md) · [Tiếng Việt](INSTALL.vi.md) · [Security](SECURITY.md) · [Test evidence](ACCEPTANCE.md) · [Volunteer testing](https://github.com/ziegepapa/golden-vpn-max-public/issues/1)

</div>

![Golden VPN Max v1.5.1 Public Preview — Jade VPN, Premium Overview, and Glass Server & DNS](golden-vpn-max-public-preview-poster.png)

*Actual shipped dashboard rendered with English selected and synthetic data; Jade VPN, Premium Overview and Glass Server & DNS. Not a real iPhone or live server test.*

> **Public preview, not a production recommendation.** The v1.5.1 Clean Install runtime is packaged here with generic help text, public documentation and no personal server data. Designed for compatible Ubuntu 24.04 LTS servers regardless of hosting provider; live compatibility has not yet been certified. Offline validation does not replace a real fresh-VPS installation, reboot and iPhone acceptance.

> **Calling volunteer testers!** Help validate the Public Preview on a disposable Ubuntu 24.04 VPS. [Join the test call / Tham gia thử nghiệm](https://github.com/ziegepapa/golden-vpn-max-public/issues/1). Feedback is welcome; no payment is requested.

## What you get

| Everyday use | Under the hood |
|---|---|
| HOME+ and Full Tunnel | WireGuard with distinct client profiles |
| Private DNS and ad filtering | Pi-hole + validating Unbound; StevenBlack + HaGeZi Multi Normal |
| Dashboard on the VPN only | Admin and viewer roles; no new public web endpoint |
| Compact encrypted backup | Internal checks, authenticated .gvb export and isolated file rehearsal |
| Doctor and health snapshots | Firewall exact-check, service status, resource monitoring |
| Optional Telegram alerts and outside heartbeat | Your own bot and optional Healthchecks setup |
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

HOME+ is a split tunnel; Full Tunnel routes IPv4 and blocks tunneled IPv6 instead of providing IPv6 Internet. DNS and dashboard ports must not be public.

## Start here

1. Use a disposable, freshly provisioned Ubuntu 24.04 LTS server with SSH/sudo and recovery console access. AMD64 or ARM64, systemd, a publicly reachable IPv4 endpoint, and the [machine prerequisites](INSTALL.md) are required.
2. Download the [**Public Edition release ZIP and its .sha256**](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview), not GitHub's automatic source archive.
3. [Verify and install via SSH](INSTALL.md). First use menu 3 for the machine check. No personal backup or existing VPS credentials are needed.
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

**Source distribution:** the verified release ZIP contains the full editable runtime source, tests, original package documentation and internal checksums. This repository landing page presents the project and documentation. Use the exact ZIP in Releases for source and installation, not the automatically generated source archive.

## Verified release

| Check | Result |
|---|---|
| Ubuntu 24.04 isolated normal user, umask 022 | 272/272 PASS |
| Ubuntu 24.04 isolated normal user, umask 077 | 272/272 PASS |
| Archive SHA-256, source manifest, heuristic privacy scan | PASS |
| Real clean installation by provider, three reboots, iPhone, network integrations and full DR | Not yet verified |

Expected SHA-256 of the Public Edition Preview ZIP:

~~~text
290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8
~~~

[Read the full acceptance report](ACCEPTANCE.md). The checksum verifies exact bytes, not publisher identity.

## Recovery, security and transparency

- Export .gvb files to safe storage outside the VPS. Keep their passphrases separately.
- A successful isolated file rehearsal is **not** a complete disaster recovery. The backup format is documented in golden-vpn-max/BACKUP_FORMAT.md inside the release ZIP.
- Read the [security boundary](SECURITY_MODEL.md), [Pi-hole supply-chain limitation](SUPPLY_CHAIN.md) and [third-party notices](THIRD_PARTY_NOTICES.md) before installation.
- Security issue? Follow [SECURITY.md](SECURITY.md). Never post credentials or live configuration in an issue.

## Support the project

If you find Golden useful, a star, reproducible bug report, translation or contribution is welcome. **Volunteer testing is the current priority.** GitHub Sponsors and Ko-fi are planned but funding is not active: no payments, paid installation, hosted VPN or support SLA are offered. See [CONTRIBUTING.md](CONTRIBUTING.md).

Golden's own code is available under the [MIT license](LICENSE). Upstream projects and downloaded lists retain their respective licenses. Golden is independent and is not endorsed by those upstream projects.
