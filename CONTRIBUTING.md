# Contributing

Thank you for trying Golden. Report reproducible public-preview problems with the release checksum, Ubuntu version, test steps and sanitized output. Do not attach real configurations, backups, logs, QR codes or tokens. See [SECURITY.md](SECURITY.md) for security reports.

## Browse and contribute

The [source snapshot](golden-vpn-max/) matches the privacy-reviewed Preview 2 release source directory (108/108 files; the scanner and source manifest differ from the first Preview ZIP), including its [source manifest](golden-vpn-max/SHA256SUMS). Read the current [installation guide](INSTALL.md) before testing. Fork the Public repository and propose scoped changes via pull requests; describe the change, impact, and relevant test evidence. Do not edit the existing published release or claim modified source is the tested release. For baseline reproduction use the named ZIP and [offline verification instructions](ACCEPTANCE.md#reproduce-offline-checks).

Keep behavior and the three themes consistent; tests must cover clean install fixtures, firewall ordering, broker/export authorization and backup/rollback failure paths. Run the existing test suite in a disposable Ubuntu 24.04 environment, never against a live server. The source manifest describes the Preview 2 source snapshot; for intended source edits, review the diff and regenerate a manifest only for a separately identified build. Review the [live acceptance checklist](ACCEPTANCE.md#live-acceptance-checklist-not-yet-verified).

Contribute only material you have the right to license under MIT. Third-party dependencies and data retain their own licenses. For new UI assets record provenance. Keep any credentials or runtime data out of git; use synthetic fixtures.
