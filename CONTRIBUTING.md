# Contributing

> **[Preview 3.1 R2 — Tester Only](R2_ACCEPTANCE.md)** · Preview 3 instructions and counts below are historical. Use the R2 download and verification steps above.

Thank you for trying Golden. Share volunteer test feedback in the [Preview 3 Discussion](https://github.com/ziegepapa/golden-vpn-max-public/discussions/2). Report reproducible public-preview problems with the release checksum, Ubuntu version, test steps and sanitized output. Do not attach real configurations, backups, logs, QR codes or tokens. See [SECURITY.md](SECURITY.md) for security reports.

## Browse and contribute

The [source snapshot](golden-vpn-max/) contains 116 R2 files including its manifest.

Keep behavior and the three themes consistent; tests must cover clean install fixtures, firewall ordering, broker/export authorization and backup/rollback failure paths. Run the existing test suite in a disposable Ubuntu 24.04 environment, never against a live server. The source manifest describes the Preview 3 source snapshot; for intended source edits, review the diff and regenerate a manifest only for a separately identified build. Review the [live acceptance results and remaining unverified checks](ACCEPTANCE.md#live-clean-install--oracle-cloud-e21micro). Preview 3 remains a public pre-release, not Final or production-ready.

Contribute only material you have the right to license under MIT. Third-party dependencies and data retain their own licenses. For new UI assets record provenance. Keep any credentials or runtime data out of git; use synthetic fixtures.
