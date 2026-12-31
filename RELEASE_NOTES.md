# Golden VPN Max v1.5.1 — Public Preview 3

> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Do not use this tree on production.

**International Clean Install Fix** · Ubuntu 24.04 LTS · Public pre-release (not Final).

- English defaults for installer, Dashboard, Doctor and Telegram; VI and DE retained.
- Explicit human review/approval of ordered host firewall snapshots; fail closed on unknown or changed rules. More specific safe failure diagnostics.
- Same tested Lab runtime, themes, firewall engine, DNS policy, WireGuard profile behavior, service ordering and backup cryptography. No live upgrade or private DR kit.
- Actual fresh Ubuntu 24.04.5 AMD64 clean install on Oracle E2.1.Micro passed without manual code/rule repair, per operator. Both WireGuard profiles recorded handshakes; operator confirms client-confirmed, English Doctor 18/18, healthy fresh healthz, Dashboard by IP/domain and Full Tunnel Internet through VPS.
- Actual Ubuntu offline suite: 283/283 per umask (566/566 total). Earlier Debian workspace still recorded 280/283 per umask because three systemd verification tests failed environment setup. The unchanged tests passed on actual Ubuntu, with expected negative-cycle exits and final exit 0. No skipped tests.
- Still unverified on this build: three real reboots, full iPhone three-theme/DNS leak/public edge checks, live encrypted .gvb export/download/rehearsal, Telegram and Healthchecks, other providers and full DR.

See [Acceptance](ACCEPTANCE.md) and [sanitized evidence](docs/EVIDENCE.md) in the named ZIP. It contains the same inner source as the checksum-pinned Lab; outer documentation/checksums have been refreshed. Earlier releases are preserved. Volunteer testing on disposable new VPSs only; no paid services or donations.
