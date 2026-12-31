> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Do not use this tree on production.

> **PUBLIC PREVIEW 3:** Disposable clean test machine only. Not Final or production-ready. Verify the named release ZIP hash. Do not test by upgrading a running Golden VPS.

> **Upstream availability (31 December 2026):** The required HaGeZi Multi Normal feed returned HTTP 404. Defer fresh installation while it is unavailable; Preview 3 can STOP at DNS/Gravity setup. Do not substitute a feed or bypass checks. See the [dated upstream notice](THIRD_PARTY_NOTICES.md#upstream-availability-note-31-december-2026).

## International installer and firewall approval

- Default interface, installer, Doctor and outgoing Telegram messages are English. For Vietnamese or German installation, explicitly select `sudo env GOLDEN_LANGUAGE=vi bash install.sh --trial` or `sudo env GOLDEN_LANGUAGE=de bash install.sh --trial`. Dashboard language is selected in Settings. For CLI use `sudo env GOLDEN_LANGUAGE=vi golden doctor` (or de). For Telegram use `sudo golden telegram language en` (or vi/de), a local display preference, not an authorization change.
- With existing provider rules, the installer displays the ordered base and extended firewall snapshots before enabling forwarding/DNS. Compare each line with the machine's authorized policy. If the displayed rules are all known and expected, type the exact `APPROVE hostname digest` phrase displayed by the installer. If any rule is unknown, press Enter to stop. Never copy approval from a different host.
- This explicitly saves root-only snapshot metadata, not imported firewall rules. A changed snapshot or unsafe file stops the install. Existing approval files are never overwritten. Return using the same installer to resume; investigate unfamiliar drift rather than disabling firewall checks.
- Keep provider console and direct SSH available, with TCP 22 from trusted sources and UDP 51820 from intended clients. Never expose DNS TCP/UDP 53 or Dashboard TCP 8888, including IPv6. Golden cannot verify external provider policy. No flush, no automatic approval of unfamiliar rules.

# Clean Install on a new VPS

**Experimental install only.** Intended for compatible fresh Ubuntu 24.04 LTS servers on any provider, including self-managed infrastructure. No Oracle account or Oracle-specific instance type is required. A clean Oracle E2.1.Micro installation passed per operator; other providers and full acceptance remain unverified.

Prerequisites:
- Dedicated full VM or physical host (AMD64 or ARM64), with systemd as PID 1 and kernel/network privileges for WireGuard and iptables/ip6tables; not a restricted container.
- At least 1 GB RAM (preflight requires 900 MiB total and 350 MiB available), 2 GB recommended, and at least 5 GiB free disk space.
- Working DNS and outbound Internet; a routable public IPv4 endpoint (or domain resolving to it). If detected, the installer requires the endpoint to agree with the host's public IPv4. No overlap with 10.66.66.0/24.
- SSH with a TTY, a non-root account with sudo, recovery console access and a recoverable provider snapshot or offline system backup.

Use a disposable fresh instance. Do not run this bundle on a configured VPN, DNS server or previous Golden deployment. No old .gvb, bot token or profile is needed. The installer will generate new WireGuard credentials on the new server.

## 1. Prepare
Apply this **inbound** policy to the public Internet-facing interface of your server, regardless of provider. Use the actual destination ports and a stateful firewall where available.

| Service | Protocol / destination port | Public inbound rule |
|---|---|---|
| SSH administration | TCP 22 | Allow; restrict source to your trusted admin IP/CIDR where possible |
| WireGuard | UDP 51820 | Allow IPv4 from intended clients; use 0.0.0.0/0 if roaming clients need arbitrary source IPs |
| Private DNS | TCP/UDP 53 | Do not allow |
| Dashboard | TCP 8888 | Do not allow |

- Do not expose DNS or Dashboard to the public Internet, including through IPv6 or NAT/port forwarding. Access them inside WireGuard at 10.66.66.1. No public HTTP/HTTPS port is required.
- Prefer default-deny unsolicited inbound at the cloud/network edge, keeping established/related replies, required ICMP/PMTU and management access. Avoid broad allow-all ingress. Preserve outbound connectivity for OS updates, HTTPS downloads, DNS resolution (Unbound needs TCP/UDP 53 outbound), time sync, VPN client forwarding and optional Telegram/Healthchecks.
- Before changing any edge firewall, keep the current SSH session and recovery console available. Verify a second SSH session works. Do not remove essential provider rules or blindly copy/import firewall snapshots.

### Examples: where to apply the policy

| Environment | Where to configure the same rules |
|---|---|
| Oracle Cloud (OCI) | [Security Lists](https://docs.oracle.com/en-us/iaas/Content/Network/Concepts/securitylists.htm) associated with the subnet and/or Network Security Groups attached to the instance VNIC. Check all applicable allow rules; keep Oracle's required instance-service/metadata rules intact. |
| Hetzner Cloud | [Cloud Firewall](https://docs.hetzner.com/cloud/firewalls/overview/) assigned to the server directly or by labels. |
| DigitalOcean | [Cloud Firewall](https://docs.digitalocean.com/products/networking/firewalls/getting-started/quickstart/) assigned to the target Droplet. |
| Vultr | [Firewall Group](https://docs.vultr.com/products/network/firewall-groups/management/link) linked to the instance. |
| Self-managed VM / physical server | On the Internet-facing router or upstream network firewall; if behind NAT, forward UDP 51820 to this server, and TCP 22 only if remote SSH is needed and restricted to trusted sources. Never forward port 53 or 8888. Use a reachable public IPv4; shared CGNAT without inbound forwarding is insufficient. If directly Internet-facing with no upstream firewall, arrange equivalent reviewed host ingress policy before public exposure. |

These are configuration examples, not evidence that these providers have passed live acceptance. Console labels and available features vary; consult the provider's docs.

Golden manages and checks its own host iptables/ip6tables rules. It cannot inspect external cloud security lists, NSGs, firewall groups, routers, NAT or other packet filters outside its checked host tables. Active UFW, unsupported host rules, existing services or any unfamiliar firewall snapshot can cause a safety STOP or CHECK. Use a fresh compatible machine and review its host policy without disabling protections; do not flush rules, turn off UFW on an existing server, or automatically approve unrelated rules. Preserve provider-supplied link-local rules. If the machine cannot meet the exact-check, stop rather than bypass it. Read [SECURITY_MODEL.md](SECURITY_MODEL.md) and [SUPPLY_CHAIN.md](SUPPLY_CHAIN.md).

Transfer both named release files to your home directory (e.g. with Termius SFTP). Use the pinned SHA-256 published in the [Preview 3 release](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview.3) via a trusted channel, in addition to the sidecar. A checksum alone is not publisher authentication. No signature is provided.

## 2. Verify and extract (normal user)
~~~bash
cd "$HOME"
z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3.zip
read -r -p 'SHA-256 published separately in the Preview 3 release: ' expected
[[ $expected =~ ^[0-9a-f]{64}$ ]] &&
  printf '%s  %s\n' "$expected" "$z" | sha256sum --strict -c - &&
  sha256sum --strict -c "$z.sha256"
~~~
Only continue on OK.
~~~bash
(
  set -euo pipefail
  umask 077
  cd "$HOME"
  z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3.zip
  read -r -p 'SHA-256 published separately in the Preview 3 release: ' expected
  [[ $expected =~ ^[0-9a-f]{64}$ ]]
  printf '%s  %s\n' "$expected" "$z" | sha256sum --strict -c -
  sha256sum --strict -c "$z.sha256"
  d=$(mktemp -d "$HOME/golden-public.XXXXXX")
  unzip -q "$z" -d "$d"
  cd "$d/Golden_VPN_Max_v1.5.1_Public_Edition_Preview_3"
  sha256sum --strict --quiet -c SHA256SUMS
  cd golden-vpn-max
  python3 -IB pack_manifest.py --check
  python3 -IB secret_scan.py
  printf 'VERIFIED DIRECTORY: %s\n' "$PWD"
)
~~~
Keep that verified directory and use it in the next step. If a command fails, STOP.

## 3. Machine preflight and installation (separate steps)
Change into the exact printed directory. In Termius, in an interactive SSH shell:
~~~bash
sudo bash install.sh --trial
~~~
Select **3** to check the machine without installing, then exit. On a confirmed disposable clean VPS, rerun the same command and select **1**, verify the displayed hostname and type the requested confirmation. Supply your new VPS endpoint. Read each prompt. The installer uses a private verified staging copy and tmux. A STOP is a safety gate: do not flush firewall rules, force pins or delete state to make it proceed. If interrupted, consult the installer checkpoint and rerun the same verified installer with the same SSH user on the same host if directed. This is not a full OS rollback; restore the provider snapshot if needed.

## 4. Use and verify
- Use SFTP to transfer only your newly generated HOME+ and Full Tunnel .conf files from ~/Golden-VPN-iPhone/ to your own device. Import in WireGuard. Keep private profiles private; remove download copies once safely imported.
- Open http://10.66.66.1:8888 while connected with a trusted admin profile, check both tunnel modes and DNS, and confirm the dashboard and DNS are inaccessible publicly.
- Optionally configure a new bot via Dashboard and a new external check via [HEALTHCHECKS.md](HEALTHCHECKS.md). Never reuse someone else's secrets.
- Verify firewall, Doctor, service/timer status, endpoint connectivity, anti-leak behavior, iPhone UI, alerts and three reboots with the [acceptance checklist](ACCEPTANCE.md). Export and verify an encrypted backup outside this server.
- Treat old labels in internal paths and checkpoints as compatibility identifiers, not a command to install an older version.

The installer doesn't provide a public HTTPS dashboard, full IPv6 Internet or a public DNS resolver. Clean Install passed on one Oracle test VM; full acceptance and wider compatibility remain unverified.
