# Golden VPN Max v1.5.1 Public Edition — Acceptance record

26 December 2026 · Public Preview (not Final)

## Exact release
Golden_VPN_Max_v1.5.1_Public_Edition_Preview.zip

SHA-256: cf4797a827081a6950851ab6b11234beb71b81f4190de935e65a2acea93eae0b

612,768 bytes · 128 regular files · no duplicate members or path traversal · internal SHA256SUMS + source manifest.

Prepared from the pinned v1.5.1 Clean Install ZIP (SHA-256 16229b8349e3363fadfab7993ccf9e51de1f6fe5bcafbc225568c3481d620997). Source tree: 108 original files; 100 unchanged byte-for-byte, seven Markdown docs updated for public scope and one manifest regenerated. Runtime, tests, firewall, units, CSS, JS and templates unchanged. The actual screenshots use the four byte-identical UI runtime files with synthetic API data; PNGs checked for unexpected metadata.

## Fresh checks from the exact published-intent ZIP
Ubuntu 24.04.5 LTS userspace; UID/GID 1000, effective capabilities zero, separate loopback-only network namespaces; no real service credentials, no public network, no live VPS access.

| Check | umask 022 | umask 077 |
|---|---|---|
| Outer pinned SHA-256, sidecar, archive checksum, recheck after suite | PASS | PASS |
| Source manifest & heuristic secret scan | PASS: 106 text files | PASS: 106 text files |
| Syntax | PASS: 71 Python, 8 JS, 6 shell | PASS: 71 Python, 8 JS, 6 shell |
| Login, viewer/admin DOM mocks and city clock | PASS | PASS |
| Peer contract and root-private staging fixture | PASS | PASS |
| Full Clean Install unittest suite | 272/272 PASS (85.358 s) | 272/272 PASS (85.379 s) |
| Streaming create/verify/file-only rehearsal and size limit | PASS, 73,300 KiB peak RSS | PASS, 73,468 KiB peak RSS |
| Wrapper result | PUBLIC_WRAPPER_PASS 022 | PUBLIC_WRAPPER_PASS 077 |

Exact commands (after separate extraction and checksum verification): python3 -IB pack_manifest.py --check; python3 -IB secret_scan.py; python3 -IB check_syntax.py .; node login_form_test.js; node viewer_controls_test.js; node tests/city-clock.test.js; python3 -B tests/peer_contract.py; python3 -B tests/stage_rehearsal.py; python3 -B -m unittest discover -v; manifest and SHA recheck. Streaming used a 32,505,856-byte synthetic sample, not a complete VPS memory/load benchmark. Fixture systemd verify final returned code 0; deliberately invalid cases returned 1. The isolated user environment cannot connect to a real system bus (permission messages are expected); not a real boot test.

## Public packaging & licensing
- PASS: code parity, read-only packaging audit, archive traversal/type verification, extended heuristic secret patterns, known IP/URL review, relative documentation links, three unedited synthetic screenshots. No live inventory, real .gvb, private key/profile, private repository history, actual secret or personal deployment archive detected. Test samples and compatibility pins remain. Secret scanning is not a guarantee of absolute absence.
- REVIEWED: MIT applies to the project's original code with owner approval; third-party license scope documented in THIRD_PARTY_NOTICES.md with official links. Upstream Pi-hole, WireGuard tools, Unbound, lists, packages and external services retain their terms. No upstream binaries or blocklist data are distributed here. This is not a legal opinion, proof of title or complete future-runtime SBOM.
- UNVERIFIED: independent penetration/cryptographic audit, fully pinned Pi-hole download chain, fresh live VPS installation, systemd reboot (3x), actual iPhone Safari / WireGuard / DNS/leak tests, real Telegram/Healthchecks, complete DR from .gvb on a new VPS. The public bundle includes file-only backup rehearsal, not the private DR/upgrade kit.
- No changes were made to the existing private repository, running VPS, VPN profiles, Gravity or secrets. No public GitHub repository was created or published as part of this preparation.

## Kết luận (VI)
PASS 544/544 lượt unittest qua hai umask, cộng các kiểm tra riêng nêu trên. Không có lỗi test offline. Không gọi Final hoặc cam kết an toàn tuyệt đối. Chỉ phát hành dưới nhãn Public Preview; người dùng mới cần dùng VPS thử sạch, đọc giới hạn chuỗi tải Pi-hole và hoàn tất checklist thực tế trong ACCEPTANCE.md. Giữ bản Stable/DR/.gvb cá nhân riêng tư. Không cần cài bất cứ gì lên VPS hiện tại.

The public distribution is ready for owner review and subsequent publication as a GitHub pre-release. It is not a production certification.
