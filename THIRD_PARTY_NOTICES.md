# Third-party notices and distribution scope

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
| HaGeZi DNS blocklists (Multi Normal) | GPL-3.0; source-specific rights/terms can apply | [LICENSE](https://github.com/hagezi/dns-blocklists/blob/main/LICENSE), [sources](https://github.com/hagezi/dns-blocklists/blob/main/sources.md) |
| Python | PSF and component licenses | [License](https://docs.python.org/3/license.html) |
| pyca/cryptography | Apache-2.0 OR BSD-3-Clause | [LICENSE](https://github.com/pyca/cryptography/blob/main/LICENSE) |
| Ubuntu / OS packages | Package-specific; see installed /usr/share/doc/<package>/copyright | [Ubuntu packages](https://packages.ubuntu.com/en/noble/) |
| Telegram Bot API | External service; service terms apply | [Bot API](https://core.telegram.org/bots/api) |
| Healthchecks | Optional external service; service terms apply | [Documentation](https://healthchecks.io/docs/) |
| ipify | External IP lookup used during setup | [Project](https://www.ipify.org/) |

Other OS packages requested directly include dnsutils, iptables, qrencode, curl, ca-certificates, git, sqlite3, iproute2, procps, tmux and unbound-anchor, with transitive packages resolved by apt or Pi-hole. Test tools are Python, Node.js and WebKitGTK; not bundled. The UI uses system fonts and inline icons; no external font or image bundle was found.

Sources above checked during preparation. This is a distribution-scope review, not a complete legal opinion, proof of original authorship or exhaustive SBOM of future downloaded binaries. A commercial hosted VPN/DNS service must separately assess upstream data licenses/terms, privacy duties, service terms and applicable laws. Do not copy upstream lists, source or binaries into a new release without the respective notice/source obligations.

MIT text: [Open Source Initiative](https://opensource.org/license/mit).
