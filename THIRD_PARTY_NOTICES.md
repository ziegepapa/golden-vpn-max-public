# Third-party notices and distribution scope

> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Do not use this tree on production.

Golden VPN Max's own original code, documentation and UI assets are offered under MIT, with the project owner's approval. Upstream names identify interoperability only, not endorsement.

This source distribution invokes or downloads the following separate projects at installation or runtime. It does not contain their binaries, upstream installer, OS image, third-party blocklist contents or upstream repository checkout. Their own terms apply to those components; the MIT file does not relicense upstream code or data.

| Component | Upstream license or terms | Official source |
|---|---|---|
| WireGuard userspace tools | GPL-2.0 | [COPYING](https://git.zx2c4.com/wireguard-tools/tree/COPYING) |
| Pi-hole Core | EUPL-1.2 | [LICENSE](https://github.com/pi-hole/pi-hole/blob/master/LICENSE) |
| Pi-hole Web | EUPL-1.2 | [LICENSE](https://github.com/pi-hole/web/blob/master/LICENSE) |
| Pi-hole FTL | EUPL-1.2; included dependencies have own notices | [LICENSE](https://github.com/pi-hole/FTL/blob/master/LICENSE) |
| Unbound | BSD-3-Clause | [LICENSE](https://github.com/NLnetLabs/unbound/blob/master/LICENSE) |
| StevenBlack hosts | MIT; individual input sources may have terms | [license.txt](https://github.com/StevenBlack/hosts/blob/master/license.txt) |
| HaGeZi DNS blocklists (Multi Normal) | GPL-3.0; source-specific rights/terms can apply | [LICENSE (GitLab mirror)](https://gitlab.com/hagezi/mirror/-/blob/main/LICENSE), [sources (GitLab mirror)](https://gitlab.com/hagezi/mirror/-/blob/main/sources.md) |
| Python | PSF and component licenses | [License](https://docs.python.org/3/license.html) |
| pyca/cryptography | Apache-2.0 OR BSD-3-Clause | [LICENSE](https://github.com/pyca/cryptography/blob/main/LICENSE) |
| Ubuntu / OS packages | Package-specific; see installed /usr/share/doc/<package>/copyright | [Ubuntu packages](https://packages.ubuntu.com/en/noble/) |
| Telegram Bot API | External service; service terms apply | [Bot API](https://core.telegram.org/bots/api) |
| Healthchecks | Optional external service; service terms apply | [Documentation](https://healthchecks.io/docs/) |
| ipify | External IP lookup used during setup | [Project](https://www.ipify.org/) |

Other OS packages requested directly include dnsutils, iptables, qrencode, curl, ca-certificates, git, sqlite3, iproute2, procps, tmux and unbound-anchor, with transitive packages resolved by apt or Pi-hole. Test tools are Python, Node.js and WebKitGTK; not bundled. The UI uses system fonts and inline icons; no external font or image bundle was found.

Sources above checked during preparation. This is a distribution-scope review, not a complete legal opinion, proof of original authorship or exhaustive SBOM of future downloaded binaries. A commercial hosted VPN/DNS service must separately assess upstream data licenses/terms, privacy duties, service terms and applicable laws. Do not copy upstream lists, source or binaries into a new release without the respective notice/source obligations.

## Upstream availability note (31 December 2026)

The original HaGeZi GitHub license and source-reference pages and the exact Multi Normal feed used by the frozen Preview 3 installer (`https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/multi.txt`) returned HTTP 404 in a direct check on 31 December 2026. The [HaGeZi GitLab mirror](https://gitlab.com/hagezi/mirror) and its license/source pages were accessible. These are documentation references only, not a replacement feed approved for Golden.

The Preview 3 installer requires Gravity data from both default lists. A fresh install can STOP during DNS setup if HaGeZi remains unavailable. Defer a fresh installation while the required feed is unavailable; if a STOP occurs, keep the checkpoint and report the sanitized result. Do not replace the feed, edit the installer/manifest, or bypass the gate to make the named release proceed. No new live install or alternative-feed test was performed on 31 December. The 28 December acceptance record and the 29 December published ZIP remain unchanged.

MIT text: [Open Source Initiative](https://opensource.org/license/mit).
