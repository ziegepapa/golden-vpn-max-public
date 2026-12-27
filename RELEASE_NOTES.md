# v1.5.1 Public Edition — Preview 2

Privacy and documentation refresh: 106/108 source files identical to the first Preview; the non-runtime scanner and source checksum manifest are the only source changes. The first release is preserved. No feature or runtime change. [Preview 2 acceptance and full lineage](ACCEPTANCE.md).

## First Preview (historical)

First public-ready source snapshot, using the existing v1.5.1 Clean Install runtime.

- WireGuard Only, HOME+/Full Tunnel, Pi-hole + Unbound, the three existing themes, VI/DE/EN, existing Doctor/Telegram/Healthchecks and Backup Compact behavior retained.
- Source packaging/privacy review, MIT for original Golden code, upstream notices and public installation instructions.
- Three actual WebKit synthetic previews included.
- This is not a new runtime feature release. One Telegram invalid-name help example uses iPhone-1; installer firewall help and EN/VI guides now use the same provider-neutral policy (TCP 22, UDP 51820; no public TCP/UDP 53 or TCP 8888). Runtime logic is unchanged; the existing help/resume test checks the generic port policy and all five deployment examples. No public live-upgrade or full DR package. No production data. Internal compatibility labels intentionally remain.

Deployment targets include compatible Ubuntu 24.04 LTS servers on Oracle Cloud, Hetzner, DigitalOcean, Vultr and self-managed infrastructure; provider examples do not imply live certification.

Marked **pre-release**: new-server install, three real reboots, client Safari and network integration, and disaster recovery on a fresh machine are still unverified. Read the acceptance and security docs before starting.
