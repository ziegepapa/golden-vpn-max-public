# Golden VPN Max v1.5.1 Public Edition — Acceptance record

26 December 2026 · Provider-neutral documentation revision · Public Preview (not Final)

## Exact release
Golden_VPN_Max_v1.5.1_Public_Edition_Preview.zip

SHA-256: 290ad3a33206bada5ad6a04798b8d9b2d8d3ac84721109e5123d2c35fb0f58e8

617,407 bytes · 128 regular files · no duplicate members or path traversal · internal SHA256SUMS + source manifest.

Prepared from the pinned v1.5.1 Clean Install ZIP (SHA-256 16229b8349e3363fadfab7993ccf9e51de1f6fe5bcafbc225568c3481d620997), via the previous Public Edition (SHA-256 93300ac9e06c73105a616fce253af1114f79b1a615862d032c50ede8d1dbdc63). Source tree: 108 original files; 97 unchanged byte-for-byte, seven Markdown docs updated for public scope, one generic Telegram help example label (iPhone-1), one provider-neutral installer firewall-help message, one strengthened help/resume test and one manifest regenerated. The installer AST outside that single help print is unchanged. All other runtime code, tests, firewall, units, CSS, JS and templates unchanged. The three prior synthetic WebKit screenshot images are byte-identical to the previous Public Edition.

## Provider-neutral scope and firewall

Intended for compatible fresh Ubuntu 24.04 LTS hosts regardless of provider: AMD64/ARM64, systemd, minimum 900 MiB total RAM and 350 MiB available (1 GB class; 2 GB recommended), 5 GiB free disk, outbound Internet/DNS, reachable public IPv4 endpoint and WireGuard/iptables prerequisites. The installer preflight does not require an Oracle instance type or account. External or unsupported host rules can still cause STOP/CHECK; never bypass the firewall check.

| Public inbound | Policy |
|---|---|
| TCP 22 | Allow SSH from trusted administration IPs |
| UDP 51820 | Allow WireGuard from intended IPv4 clients; any IPv4 source if needed for roaming |
| TCP/UDP 53 | Do not expose DNS |
| TCP 8888 | Do not expose Dashboard |

README, English and Vietnamese installation instructions, security model, release notes, in-package Acceptance and installer help use the same policy. Examples for Oracle Cloud (Security Lists/NSGs), Hetzner, DigitalOcean, Vultr and self-managed hosts explain where to configure rules, link to official provider documentation, and distinguish outbound DNS from public inbound DNS. The instructions preserve SSH/recovery access and provider rules, describe NAT/IPv4 requirements and state that Golden cannot inspect cloud or other external filters. These are configuration examples, **not live certification of any named provider**.

## Fresh checks from the exact distributed ZIP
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
- No changes were made to the existing Private repository, running VPS, profiles, Gravity or secrets. The Public GitHub repository was not updated in this revision.

## Kết luận (VI)

Public Edition v1.5.1 hướng tới mọi máy Ubuntu 24.04 LTS **đáp ứng điều kiện máy**, không phụ thuộc Oracle. Cả README EN, hướng dẫn EN/VI và Acceptance cùng dùng TCP 22 SSH, UDP 51820 WireGuard; không mở public TCP/UDP 53 hay TCP 8888. Nêu đủ Oracle, Hetzner, DigitalOcean, Vultr và máy tự quản. Tên ví dụ Telegram đã là iPhone-1. Chỉ đổi tài liệu, nội dung trợ giúp và cập nhật đúng một test cũ kiểm tra câu hướng dẫn; giữ nguyên logic bảo mật, giao diện, chức năng và toàn bộ các bài test khác. Lượt đầu vướng assert câu Oracle cũ, đã sửa và chạy lại cả hai suite. PASS offline 544/544 lượt unittest qua hai umask, cộng các kiểm tra riêng nêu trên. Chưa nghiệm thu cài thật theo từng nền tảng, chưa gọi Final và không khuyến nghị cài production. Giữ Stable/DR/.gvb cá nhân riêng tư. Không cần cài bất cứ gì lên VPS hiện tại.

Suitable for consideration as a Public Preview pre-release, pending separate publication of the exact newly verified archive. Not a production certification.
