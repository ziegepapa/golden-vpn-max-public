# Contributing

> **Preview 3.1 development candidate — NOT RELEASED.** This tree contains the separate blocklist resilience candidate; Preview 3 claims below are historical evidence for the frozen December 29 release, not this candidate. See the [design and pending acceptance](docs/BLOCKLIST_RESILIENCE.md). Do not use this tree on production.

Thank you for trying Golden. Share volunteer test feedback in the [Preview 3 Discussion](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2). Report reproducible public-preview problems with the release checksum, Ubuntu version, test steps and sanitized output. Do not attach real configurations, backups, logs, QR codes or tokens. See [SECURITY.md](SECURITY.md) for security reports.

## Browse and contribute

The [source snapshot](golden-vpn-max/) matches the tested International Clean Install Lab and the named Preview 3 release source directory (114/114 files), including its [source manifest](golden-vpn-max/SHA256SUMS). The previous privacy-reviewed Preview 2 snapshot matched its release source directory (108/108 files; the scanner and source manifest differed from the first Preview ZIP). Read the current [installation guide](INSTALL.md) before testing. Fork the Public repository and propose scoped changes via pull requests; describe the change, impact, and relevant test evidence. Do not edit existing published releases or claim modified source is the tested release. For baseline reproduction use the named Preview 3 ZIP and sidecar and [offline verification instructions](ACCEPTANCE.md#reproduce-the-offline-suite).

Keep behavior and the three themes consistent; tests must cover clean install fixtures, firewall ordering, broker/export authorization and backup/rollback failure paths. Run the existing test suite in a disposable Ubuntu 24.04 environment, never against a live server. The source manifest describes the Preview 3 source snapshot; for intended source edits, review the diff and regenerate a manifest only for a separately identified build. Review the [live acceptance results and remaining unverified checks](ACCEPTANCE.md#live-clean-install--oracle-cloud-e21micro). Preview 3 remains a public pre-release, not Final or production-ready.

Contribute only material you have the right to license under MIT. Third-party dependencies and data retain their own licenses. For new UI assets record provenance. Keep any credentials or runtime data out of git; use synthetic fixtures.
