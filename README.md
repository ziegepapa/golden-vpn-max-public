<div align="center">

# Golden VPN Max

**Your network. Your server. Your control.**

Self-hosted WireGuard VPN · Private DNS · Mobile-first dashboard

**v1.5.1 Public Preview** · Ubuntu 24.04 LTS · MIT (Golden code) · VI / DE / EN

**544 / 544 offline test executions passed** · Small-VPS design · No public dashboard

[Download Public Preview](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview) · [Get started](INSTALL.md) · [Tiếng Việt](INSTALL.vi.md) · [Security](SECURITY.md) · [Test evidence](ACCEPTANCE.md)

</div>

> **Public preview, not a production recommendation.** The same v1.5.1 Clean Install runtime is packaged here with public documentation and no personal server data. Offline validation does not replace a real fresh-VPS installation, reboot and iPhone acceptance.

## One compact interface. Three moods.

<table>
<tr><th>Premium</th><th>Jade</th><th>Glass</th></tr>
<tr>
<td><img src="backup-premium.png" alt="Golden VPN Premium theme Backup screen with a gold download button" width="270"></td>
<td><img src="backup-jade.png" alt="Golden VPN Jade theme Backup screen with a green download button" width="270"></td>
<td><img src="backup-glass.png" alt="Golden VPN Glass theme Backup screen with a blue download button" width="270"></td>
</tr>
</table>

*Actual shipped HTML/CSS/JavaScript rendered in WebKit at 390 × 844 using synthetic API responses. No live server data. Not a real iPhone test.*

## What you get

| Everyday use | Under the hood |
|---|---|
| HOME+ and Full Tunnel | WireGuard with distinct client profiles |
| Private DNS and ad filtering | Pi-hole + validating Unbound; StevenBlack + HaGeZi Multi Normal |
| Dashboard on the VPN only | Admin and viewer roles; no new public web endpoint |
| Compact encrypted backup | Internal checks, authenticated .gvb export and isolated file rehearsal |
| Doctor and health snapshots | Firewall exact-check, service status, resource monitoring |
| Optional Telegram alerts and outside heartbeat | Your own bot and optional Healthchecks setup |
| Comfortable on a small VPS | Designed for an E2.1-class server (~1 GB RAM); no performance SLA |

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

1. Use a disposable, freshly provisioned Ubuntu 24.04 VPS with SSH/sudo and a provider console.
2. Download the [**Public Edition release ZIP and its .sha256**](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview), not GitHub's automatic source archive.
3. [Verify and install via SSH](INSTALL.md). First use menu 3 for the machine check. No personal backup or existing VPS credentials are needed.
4. Only after a successful install, import your own new WireGuard profiles securely and open the dashboard at http://10.66.66.1:8888 over WireGuard.

Do not run this on an existing Golden installation. Live Upgrade and personal DR kits are not part of this public package.

**Source distribution:** the verified release ZIP contains the full editable runtime source, tests, original package documentation and internal checksums. This repository landing page presents the project and documentation; use the exact ZIP in Releases for source and installation, not the automatically generated source archive.

## Verified release

| Check | Result |
|---|---|
| Ubuntu 24.04 isolated normal user, umask 022 | 272/272 PASS |
| Ubuntu 24.04 isolated normal user, umask 077 | 272/272 PASS |
| Archive SHA-256, source manifest, heuristic privacy scan | PASS |
| Real fresh VPS, three reboots, iPhone, Telegram, Healthchecks and full DR | Not yet verified |

Expected SHA-256 of the Public Edition Preview ZIP:

~~~text
cf4797a827081a6950851ab6b11234beb71b81f4190de935e65a2acea93eae0b
~~~

[Read the full acceptance report](ACCEPTANCE.md). The checksum verifies exact bytes, not publisher identity.

## Recovery, security and transparency

- Export .gvb files to safe storage outside the VPS. Keep their passphrases separately.
- A successful isolated file rehearsal is **not** a complete disaster recovery. The backup format is documented in golden-vpn-max/BACKUP_FORMAT.md inside the release ZIP.
- Read the [security boundary](SECURITY_MODEL.md), [Pi-hole supply-chain limitation](SUPPLY_CHAIN.md) and [third-party notices](THIRD_PARTY_NOTICES.md) before installation.
- Security issue? Follow [SECURITY.md](SECURITY.md). Never post credentials or live configuration in an issue.

## Support the project

If you find Golden useful, a star, reproducible bug report, translation or contribution is welcome. Paid installation/support or voluntary sponsorship may be considered later; no paid plan, hosted VPN or support SLA is currently offered. See [CONTRIBUTING.md](CONTRIBUTING.md).

Golden's own code is available under the [MIT license](LICENSE). Upstream projects and downloaded lists retain their respective licenses. Golden is independent and is not endorsed by those upstream projects.
