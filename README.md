> **QA branch only — proposed Preview 3.1 Candidate R2.** Not an approved release. The inner source is for regression testing only; the archived Preview 3/R1 material below is historical.

> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Current candidate results and VPS procedure: [Candidate acceptance](CANDIDATE_ACCEPTANCE.md). Do not use this tree on production.

<div align="center">

# Golden VPN Max

**Your network. Your server. Your control.**

Self-hosted WireGuard VPN · Private DNS · Mobile-first dashboard

**v1.5.1 Public Preview 3 — International Clean Install Fix** · Ubuntu 24.04 LTS · MIT (Golden code) · EN (default) / VI / DE

**566 / 566 actual Ubuntu offline test executions passed** · Oracle E2.1.Micro clean install passed (operator-confirmed) · VPN-only dashboard by design

*Public pre-release for disposable test servers — not Final or production-ready.*

[Download Public Preview 3](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3) · [Get started](INSTALL.md) · [Browse source](golden-vpn-max/) · [Tiếng Việt](INSTALL.vi.md) · [Security](SECURITY.md) · [Test evidence](ACCEPTANCE.md) · [Volunteer testing](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2)

</div>

![Golden VPN Max v1.5.1 Public Preview — Jade VPN, Premium Overview, and Glass Server & DNS](golden-vpn-max-public-preview-poster.png)

*Actual shipped dashboard rendered with English selected and synthetic data; Jade VPN, Premium Overview and Glass Server & DNS. Not a real iPhone or live server test.*

> **Public Preview, not a production recommendation.** English-default installer, Dashboard, Doctor and Telegram; VI/DE retained. The installer requires explicit human review and approval of ordered host firewall snapshots; unknown rules are not automatically approved. One Oracle E2.1.Micro clean install passed without manual code or rule repair per operator; other providers, reboot and complete integration checks are not yet verified.

> **Upstream availability (31 December 2026):** The HaGeZi Multi Normal feed used by this frozen release returned HTTP 404. Fresh installation may STOP at DNS/Gravity setup; defer installation while the required feed is unavailable. Do not substitute feeds or bypass a STOP. See the [dated upstream notice](THIRD_PARTY_NOTICES.md#upstream-availability-note-31-december-2026).

> **Calling volunteer testers!** Help validate the Public Preview on a disposable Ubuntu 24.04 VPS. [Join the test call / Tham gia thử nghiệm](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2). Feedback is welcome; no payment is requested.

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
2. Download the [**Public Edition release ZIP and its .sha256**](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3), not GitHub's automatic source archive.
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

The source directory contains the 114-file source/test tree byte-identical to the tested International Clean Install Lab and the named Preview 3 release ZIP. The first Preview and Preview 2 releases remain unchanged. Review [Acceptance](ACCEPTANCE.md) and [sanitized evidence](docs/EVIDENCE.md) for precise provenance.

## Acceptance — Preview 3

| Check | Result |
|---|---|
| Actual Ubuntu 24.04.5, umask 022 / 077 | 283/283 each (566/566) |
| Earlier Debian workspace, three systemd tests each mask | 280/283 each; environment setup failed; same three passed on actual Ubuntu in user/fixture mode |
| Fresh Oracle E2.1.Micro install, English Doctor V2 18/18, healthz ok/fresh | PASS per operator confirmation |
| HOME+ and Full Tunnel, Dashboard and Internet | Both handshakes captured; client testing operator-confirmed |
| Three real reboots for this release, full iPhone theme/DNS leak/public edge testing | Not verified |
| Live encrypted .gvb export/rehearsal, Telegram, Healthchecks, full DR | Not verified |
| Other providers/ARM64, independent security audit | Not verified |

Verify the separate public release ZIP against the published digest, then verify the sidecar (both files must be present):

~~~bash
z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3.zip
printf '%s  %s\n' \
  '869632cd3f88976b3b467fccb9938acd8923155ae393670a5bd05d93a5bf37b4' "$z" | sha256sum --strict -c - &&
  sha256sum --strict -c "$z.sha256"
~~~

[Full extraction and installation instructions](INSTALL.md#2-verify-and-extract-normal-user). [Acceptance and evidence](ACCEPTANCE.md). The checksum verifies exact bytes, not publisher identity.

## Recovery, security and transparency

- Export .gvb files to safe storage outside the VPS. Keep their passphrases separately.
- A successful isolated file rehearsal is **not** a complete disaster recovery. The [backup format](golden-vpn-max/BACKUP_FORMAT.md) is also included in the release ZIP.
- Read the [security boundary](SECURITY_MODEL.md), [Pi-hole supply-chain limitation](SUPPLY_CHAIN.md) and [third-party notices](THIRD_PARTY_NOTICES.md) before installation.
- Security issue? Follow [SECURITY.md](SECURITY.md). Never post credentials or live configuration in an issue.

## Support the project

Golden is a free community project in Public Preview. **Volunteer testing is the current priority.** Stars, sanitized bug reports, translations and source contributions are welcome. [Join the test call](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2) or read [CONTRIBUTING.md](CONTRIBUTING.md). No donations, paid installation, hosted VPN or support SLA are offered.

Golden's own code is available under the [MIT license](LICENSE). Upstream projects and downloaded lists retain their respective licenses. Golden is independent and is not endorsed by those upstream projects.
