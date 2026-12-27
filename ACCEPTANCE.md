# Golden VPN Max v1.5.1 Public Edition — Acceptance record

26 December 2026 — frozen release evidence · 27 December 2026 — Preview 2 privacy refresh and repository source publication · Public Preview (not Final)

This page distinguishes the first release ZIP (immutable historical test evidence), the separately packaged Preview 2 ZIP (privacy and documentation refresh) and the GitHub source/docs snapshot. The [original acceptance asset](https://github.com/ziegepapa/golden-vpn-max-public/releases/tag/v1.5.1-public-preview) remains unchanged; its SHA-256 is `186e3a1c925949965f2b6050e444fd5f7a040d3257ea261388f0853745b8d094`.

## First release (historical)
Golden_VPN_Max_v1.5.1_Public_Edition_Preview.zip

SHA-256: 290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8

617,407 bytes · 128 regular files · no duplicate members or path traversal · internal SHA256SUMS + source manifest.

## Release lineage (verified against archived inputs)

| Stage | SHA-256 | Scope |
|---|---|---|
| v1.5.1 Clean Install baseline | `16229b8349e3363fadfab7993ccf9e51de1f6fe5bcafbc225568c3481d620997` | Historical clean-install source baseline; not a new public download |
| Earlier Public packaging | `93300ac9e06c73105a616fce253af1114f79b1a615862d032c50ede8d1dbdc63` | Intermediate packaging, not the published release |
| Published Public Preview | `290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8` | Exact 617,407-byte named release ZIP |

Byte comparison repeated on 27 December: Clean Install → published Public Preview: 108 source files in each; **97 identical, 11 changed, zero added/removed**. The 11 are seven historical Markdown docs, `installer.py` (provider-neutral firewall-help print only), `ops/opt/golden-ops-v1/telegram_ui.py` (generic iPhone-1 example), `test_offline.py` (strengthened help/resume assertion), and `SHA256SUMS`. Previous Public packaging → published Public Preview: **116/128 archive members identical, 12 changed, zero added/removed** (documentation/help/test/manifests as recorded below). The installer AST outside the firewall-help print is unchanged according to the original packaging review. These changes occurred before publication, not during the repository polish.

The release ZIP's three original synthetic screenshot assets are unchanged from the earlier Public packaging. The newer English README poster and Backup screenshots on main were rendered after publication and are not assets in that frozen ZIP. The release tag points to the historical publication commit; later repository changes do not retag or rebuild it.

## Provider-neutral scope and firewall

Intended for compatible fresh Ubuntu 24.04 LTS hosts regardless of provider: AMD64/ARM64, systemd, minimum 900 MiB total RAM and 350 MiB available (1 GB class; 2 GB recommended), 5 GiB free disk, outbound Internet/DNS, reachable public IPv4 endpoint and WireGuard/iptables prerequisites. The installer preflight does not require an Oracle instance type or account. External or unsupported host rules can still cause STOP/CHECK; never bypass the firewall check.

| Public inbound | Policy |
|---|---|
| TCP 22 | Allow SSH from trusted administration IPs |
| UDP 51820 | Allow WireGuard from intended IPv4 clients; any IPv4 source if needed for roaming |
| TCP/UDP 53 | Do not expose DNS |
| TCP 8888 | Do not expose Dashboard |

README, English and Vietnamese installation instructions, security model, release notes, in-package Acceptance and installer help use the same policy. Examples for Oracle Cloud (Security Lists/NSGs), Hetzner, DigitalOcean, Vultr and self-managed hosts explain where to configure rules, link to official provider documentation, and distinguish outbound DNS from public inbound DNS. The instructions preserve SSH/recovery access and provider rules, describe NAT/IPv4 requirements and state that Golden cannot inspect cloud or other external filters. These are configuration examples, **not live certification of any named provider**.

## Historical checks from the exact distributed ZIP (26 December 2026)
Ubuntu 24.04.5 LTS userspace; UID/GID 1000, effective capabilities zero, separate loopback-only network namespaces; no real service credentials, no public network, no live VPS access.

| Check | umask 022 | umask 077 |
|---|---|---|
| Outer pinned SHA-256, sidecar, archive checksum, recheck after suite | PASS | PASS |
| Source manifest & heuristic secret scan | PASS: 106 text files | PASS: 106 text files |
| Syntax | PASS: 71 Python, 8 JS, 6 shell | PASS: 71 Python, 8 JS, 6 shell |
| Login, viewer/admin DOM mocks and city clock | PASS | PASS |
| Peer contract and root-private staging fixture | PASS | PASS |
| Full Clean Install unittest suite | 272/272 PASS (82.063 s) | 272/272 PASS (82.401 s) |
| Streaming create/verify/file-only rehearsal and size limit | PASS, 73,616 KiB peak RSS | PASS, 73,788 KiB peak RSS |
| Wrapper result | PUBLIC_WRAPPER_PASS 022 | PUBLIC_WRAPPER_PASS 077 |

Exact commands (after separate extraction and checksum verification): python3 -IB pack_manifest.py --check; python3 -IB secret_scan.py; python3 -IB check_syntax.py .; node login_form_test.js; node viewer_controls_test.js; node tests/city-clock.test.js; python3 -B tests/peer_contract.py; python3 -B tests/stage_rehearsal.py; python3 -B -m unittest discover -v; manifest and SHA recheck. Streaming used a 32,505,856-byte synthetic sample, not a complete VPS memory/load benchmark. Fixture systemd verify final returned code 0; invalid cases are expected to fail. The isolated user environment cannot connect to a real system bus (permission messages are expected); not a real boot test.

## Packaging and acceptance boundaries

- PASS: exact ZIP audit compared to previous Public Edition: 12 member changes (documentation, installer help text, the strengthened existing help/resume test and both checksum manifests only). Complete manifest coverage; no duplicate ZIP paths, symlinks or traversal; all relative Markdown links resolve; provider examples and protocol/port policy consistent in README, EN/VI, Acceptance and CLI help. No obsolete device-name example, E2.1-only wording or production hostname detected; iPhone-1 verified in Telegram help.
- PASS: 544/544 aggregate offline unittest executions, plus separate checks above. No offline test failures in the final ZIP. The first run of the documentation-only revision (271/272 on each umask) exposed a stale assertion in test_offline.InstallerTests.test_firewall_wait_and_resume that matched the former Oracle-oriented string. The existing test was strengthened to assert TCP 22, UDP 51820, forbidden inbound ports, all five examples, retained safety guidance and the original pending-client/client-confirmed resume behavior. No tests were removed; full suites were rerun from the new archive. Security and behavior regressions are checked by fixtures, not a full live deployment.
- PASS (unchanged from preceding public packaging review): synthetic screenshot assets, source-only heuristic secret patterns, absence of private deployment archives and live inventory in the public package; no live profile, real .gvb or secret is intentionally distributed. Heuristic scans are not proof that every secret or vulnerability is absent.
- REVIEWED (unchanged): MIT for original Golden code with owner approval, third-party notices and official links. Upstream components and external services retain their terms. Not a legal opinion, proof of title or complete final-runtime SBOM.
- UNVERIFIED: actual fresh installation on named cloud providers and self-managed servers; effective external firewall/NAT policies, apt/Pi-hole live and fully pinned download chain, real three-reboot acceptance, real iPhone Safari / WireGuard / DNS-leak tests, Telegram/Healthchecks, complete DR from .gvb; independent penetration/cryptographic audit. The public bundle has file-only backup rehearsal, not private Live Upgrade or DR Toolkit.
- At the time of the original ZIP packaging run, no changes were made to the Private repository, running VPS, profiles, Gravity or secrets. The frozen release was subsequently published as a pre-release; the repository polish below is separate.

## Kết luận (VI)

Public Edition v1.5.1 hướng tới mọi máy Ubuntu 24.04 LTS **đáp ứng điều kiện máy**, không phụ thuộc Oracle. Cả README EN, hướng dẫn EN/VI và Acceptance cùng dùng TCP 22 SSH, UDP 51820 WireGuard; không mở public TCP/UDP 53 hay TCP 8888. Nêu đủ Oracle, Hetzner, DigitalOcean, Vultr và máy tự quản. Tên ví dụ Telegram đã là iPhone-1. Chỉ đổi tài liệu, nội dung trợ giúp và cập nhật đúng một test cũ kiểm tra câu hướng dẫn; giữ nguyên logic bảo mật, giao diện, chức năng và toàn bộ các bài test khác. Lượt đầu vướng assert câu Oracle cũ, đã sửa và chạy lại cả hai suite. PASS offline 544/544 lượt unittest qua hai umask, cộng các kiểm tra riêng nêu trên. Chưa nghiệm thu cài thật theo từng nền tảng, chưa gọi Final và không khuyến nghị cài production. Giữ Stable/DR/.gvb cá nhân riêng tư. Không cần cài bất cứ gì lên VPS hiện tại.

## Repository-only documentation and source transparency polish

27 December 2026. **Preview 2** is a separately named and checksum-pinned Public pre-release. It does not replace or retag the first ZIP.

| Artifact | SHA-256 |
|---|---|
| First published Preview ZIP (historical) | `290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8` |
| Preview 2 ZIP | `196fc9b68d8462add452f4e4ae8d83aac337a411bea19e6275e2615f4c501710` |

Preview 2: `Golden_VPN_Max_v1.5.1_Public_Edition_Preview_2.zip`, 620,121 bytes, 128 regular archive members including 108 source files. Compared with the first ZIP, **106/108 source files are byte-identical**; only `secret_scan.py` (a source-only, non-runtime heuristic scanner) and `SHA256SUMS` (source manifest) differ. Deployment-specific literal denylist entries were replaced with generic patterns. A separate local marker audit checked the original terms without reproducing them here. The old release is immutable historical evidence and is not the recommended download. All runtime code, firewall, installer, service units, UI/themes and tests are byte-identical. Outer packaging has separate English documentation, including Healthchecks and supply-chain limitations, plus regenerated archive checksum. The source on main matches the Preview 2 ZIP source **108/108 files**. See [source tree](golden-vpn-max/) and [source manifest](golden-vpn-max/SHA256SUMS).

- Reachable pre-update Public Git history: 7 commits on the one branch (including the original tag), 24 unique text blobs and 8 unique PNG blobs. Historical Git metadata, one issue, zero issue comments/PRs, release metadata and text blobs were checked for the removed markers; 8 exact Git-hash-matched images were checked using byte inspection and OCR. No matches detected. The original download asset itself remains unchanged and is excluded from that clean-history claim. Unreachable objects, forks, caches or external copies are outside the audit.
- Entire new archive payload and candidate GitHub source/docs were checked for the historical markers including escaped forms. The scanner was independently exercised with four synthetic negative fixtures and one clean fixture. Heuristic privacy/credential and OCR tests cannot prove absence of all secrets or identities.
- Repository-level README, installation docs (EN/VI), Healthchecks and Pi-hole supply-chain guides, contribution guidance, security model and this acceptance record have been clarified. Four small compatibility pages in `docs/` keep links from the byte-identical historical source docs usable. Current screenshots remain unchanged and no paid services or funding are solicited.
- GitHub images and docs are presentation material, not proof of actual VPS operation. No new VPS, iPhone, live integration or full DR certification is added.

### Exact Preview 2 offline test record

Ubuntu 24.04.5 LTS userspace; UID/GID 1000, effective capabilities zero, separate loopback-only network namespaces; exact new ZIP freshly extracted, no real credentials or public network.

| Check | umask 022 | umask 077 |
|---|---|---|
| Pinned SHA-256, sidecar, archive manifest, recheck after suite | PASS | PASS |
| Source manifest & heuristic privacy scanner | PASS (106 text files) | PASS (106 text files) |
| Syntax | PASS (71 Python, 8 JS, 6 shell) | PASS (71 Python, 8 JS, 6 shell) |
| Login, viewer/admin DOM mocks, city clock, peer contract, staging | PASS | PASS |
| Full existing unittest suite | **272/272 PASS** (76.802 s) | **272/272 PASS** (77.121 s) |
| Streaming create/verify/file-only rehearsal and limits | PASS, 73,648 KiB peak RSS | PASS, 73,720 KiB peak RSS |
| Wrapper result | PUBLIC_WRAPPER_PASS 022 | PUBLIC_WRAPPER_PASS 077 |

**544/544 aggregate offline unittest executions for Preview 2**, in addition to the distinct 544 historical executions for the first ZIP. No tests removed or changed in this refresh. Synthetic streaming input 32,505,856 bytes; not a full live memory benchmark. Fixture systemd verification returned exit 0 for valid order; expected negative cases were detected. No real system bus or reboot in the isolation environment. Real clean VPS, iPhone, network integrations and full disaster recovery remain UNVERIFIED. The original release's note and three assets remain separate and unchanged.

## Reproduce offline checks

Use a disposable Ubuntu 24.04 user environment with Python, cryptography and Node.js; no real service credentials, elevated privileges or public network. Start from the [exact Preview 2 release ZIP and sidecar](INSTALL.md#2-verify-and-extract-normal-user), extract independently for umask 022 and 077, verify archive SHA and manifests, then from its source directory:

~~~bash
python3 -IB pack_manifest.py --check
python3 -IB secret_scan.py
python3 -IB check_syntax.py .
node login_form_test.js
node viewer_controls_test.js
node tests/city-clock.test.js
python3 -B tests/peer_contract.py
python3 -B tests/stage_rehearsal.py
python3 -B -m unittest discover -v
python3 -IB pack_manifest.py --check
~~~

Recheck the archive's internal manifest after the suite. This is test-only; never execute install/test commands on an active VPN deployment. Record any new result separately with the digest and environment.

## Live acceptance checklist (not yet verified)

Use only a fresh disposable VPS with recovery console and snapshot. Record provider, Ubuntu image, architecture and resource tier. Do not bypass a safety STOP.

- [ ] Verify checksums, machine prerequisites and external IPv4/IPv6 firewall/NAT policy; install without manual patching.
- [ ] Reboot three times; confirm services, timers, firewall and health endpoint recover.
- [ ] Test HOME+ and Full Tunnel on iPhone Wi-Fi and cellular: Internet, DNS, DNS leakage, ad filtering and normal application connectivity.
- [ ] With VPN off, verify externally that public DNS TCP/UDP 53 and Dashboard/API TCP 8888 are inaccessible; verify the viewer cannot administer or export.
- [ ] Test Safari iPhone all three themes, dock/scroll, backup export/download/expiry/reload and isolated file rehearsal; compare downloaded SHA-256 outside the VPS.
- [ ] If configured, test fresh Telegram bot, warning/recovery/Cancel/expiry, and external Healthchecks Down/Up once each.
- [ ] Rehearse full DR from an off-host encrypted .gvb on a separate clean instance, new keys by default. File-only rehearsal is not full DR.

Use [the volunteer issue](https://github.com/ziegepapa/golden-vpn-max-public/issues/1) to report sanitized PASS/FAIL/NOT TESTED results. Never share keys, actual profiles, raw logs or secrets. Public Preview is not Final and not a production recommendation.
