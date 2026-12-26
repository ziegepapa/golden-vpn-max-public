# Clean Install on a new VPS

**Experimental install only.** Ubuntu 24.04, SSH with a TTY, a non-root account with sudo, provider console access and a disposable fresh instance. Keep a snapshot/backup you can restore through the provider. Do not run this bundle on a configured VPN, DNS server or previous Golden deployment. No old .gvb, bot token or profile is needed. The installer will generate new WireGuard credentials on the new server.

## 1. Prepare
Allow SSH only according to your provider's access policy, and UDP 51820 for WireGuard. Do not expose TCP/UDP 53 or TCP 8888 to the public Internet. Provider security lists/NSGs are not accessible to Golden's host-firewall checks. Read [SECURITY_MODEL.md](SECURITY_MODEL.md) and [SUPPLY_CHAIN.md](SUPPLY_CHAIN.md).

Transfer both named release files to your home directory (e.g. with Termius SFTP). Use the pinned SHA-256 from the release announcement via a trusted channel, in addition to the sidecar. A checksum alone is not publisher authentication. No signature is provided.

## 2. Verify and extract (normal user)
~~~bash
cd "$HOME"
sha256sum --strict -c Golden_VPN_Max_v1.5.1_Public_Edition_Preview.zip.sha256
~~~
Only continue on OK.
~~~bash
(
  set -euo pipefail
  umask 077
  cd "$HOME"
  z=Golden_VPN_Max_v1.5.1_Public_Edition_Preview.zip
  sha256sum --strict -c "$z.sha256"
  d=$(mktemp -d "$HOME/golden-public.XXXXXX")
  unzip -q "$z" -d "$d"
  cd "$d/Golden_VPN_Max_v1.5.1_Public_Edition_Preview"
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

The installer doesn't provide a public HTTPS dashboard, full IPv6 Internet or a public DNS resolver. Clean Install is not yet live-certified.
