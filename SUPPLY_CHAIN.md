# Pi-hole installation and supply-chain limits

> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Do not use this tree on production.

## What the Public Preview verifies

The published Golden ZIP and its internal manifests verify Golden's exact package bytes. They do **not** pin every dependency downloaded during installation. A clean installation still uses the official Pi-hole HTTPS installer at https://install.pi-hole.net (including HTTPS redirects) and records a local receipt. Ubuntu packages, Pi-hole Core/Web/FTL and gravity/blocklist contents can change after the ZIP is produced. The installer executes downloaded code with root privileges, so the provisioning host and upstream distribution infrastructure are trusted at installation time.

**This is HTTPS + receipt, not a fully pinned upstream supply chain.** Do not treat the release checksum, an observed receipt, or a reference installer hash as an independent security audit.

Upstream availability can also change after release. On 31 December 2026 the required HaGeZi Multi Normal feed returned HTTP 404; defer fresh installation while it is unavailable. See the [dated upstream notice](THIRD_PARTY_NOTICES.md#upstream-availability-note-31-december-2026).

## Audited reference sample (not an enforced pin)

The review compared the official Pi-hole `basic-install.sh` published via:

- Tag: `v6.7`
- Commit: `f961c0b318cbfdb2e3e628e2f60c35952a915968`
- Reference installer SHA-256: `755d4fe51cdfa29352df9e172f950acbe4da1d0a497ed9f3ba6e72c4c4bc29ba`
- [Official Pi-hole source at that commit](https://github.com/pi-hole/pi-hole/blob/f961c0b318cbfdb2e3e628e2f60c35952a915968/automated%20install/basic-install.sh)

In the reviewed sample, lines 480–525 select a Git tag during clone/pull, lines 2004–2040 fetch Core and Web, and lines 2068–2085 fetch FTL via `releases/latest`, a SHA-1 value from the same upstream source and macvendor data. A hash of this single installer cannot prove the identity of every downstream download. The sample is historical review evidence, not a promise that the current HTTPS response is byte-identical to it.

## Receipt on a newly installed test machine

The installer limits the direct installer script download to 2 MiB. On a disposable machine, inspect the root-only receipt at `/var/lib/golden-clean/pihole-receipt.json` (mode 0600). It records the installer SHA-256 before execution; after installation it attempts to record Core/Web Git commit/tree and tags, the script hash from Core, CLI/FTL SHA-256 and FTL tag. A field marked `UNKNOWN` or `completed=false` is missing evidence. These records support comparison and diagnosis; they do not prevent an upstream substitution or prove publisher identity.

One fresh Oracle E2.1.Micro (AMD64) clean installation passed for Preview 3 per operator confirmation. This is not independent verification of the full upstream supply chain: the complete dependency chain is not pinned, and a live receipt and dependency chain have not been independently verified. Review the [security model](SECURITY_MODEL.md), [acceptance record](ACCEPTANCE.md), and [installation guide](INSTALL.md). Do not use this Preview on a working production server.

## Future pinning procedure

1. Obtain the official tag, commit and SHA-256 through trusted independent channels as appropriate. Review the installer diff and all downstream fetch paths.
2. Before execution, pin both Core and Web checkouts and approved per-architecture FTL binary digests; verify signatures when available. Resolve apt and network data separately. Do not invent digests or treat an unpinned reference as a pin.
3. On a fresh disposable Ubuntu 24.04 host with snapshot and console access, rehearse install, interruption/resume, receipt verification, WireGuard, DNS, gravity, Doctor, firewall and reboot.
4. Test an incorrect digest and confirm it fails before execution. Adopt mandatory pinning only after the whole chosen chain passes verification, then issue a separately identified build with regenerated manifests and outer checksum.

## Tóm tắt tiếng Việt

Golden kiểm SHA-256 của ZIP và manifest, nhưng cài mới vẫn tải Pi-hole bằng HTTPS chính thức và ghi receipt. Tag, commit và hash mẫu ở trên chỉ là bằng chứng rà soát lịch sử; không phải pin bắt buộc cho Core/Web/FTL hay toàn chuỗi tải. Receipt 0600 giúp đối chiếu sau cài, không bảo đảm ngăn upstream bị thay thế. Preview 3 đã cài sạch đạt trên một Oracle E2.1.Micro (AMD64) theo xác nhận người vận hành; điều này không xác minh độc lập receipt hay toàn chuỗi phụ thuộc, và toàn chuỗi chưa được pin. Ngày 31/12/2026, feed HaGeZi Multi Normal bắt buộc trả về HTTP 404; hoãn cài mới trong lúc feed chưa truy cập được, không tự thay feed hoặc ép vượt STOP. Khi cần nâng pin, rà từng đường tải và kiểm digest trước thực thi trên VPS thử riêng; không dùng hash tự bịa, không thử trên máy production.
