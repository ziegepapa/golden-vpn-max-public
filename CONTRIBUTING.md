# Contributing

Thank you for trying Golden. Report reproducible public-preview problems with the release checksum, Ubuntu version, test steps and sanitized output. Do not attach real configurations, backups, logs, QR codes or tokens. See [SECURITY.md](SECURITY.md) for security reports.

Keep behavior and the three themes consistent; tests must cover clean install fixtures, firewall ordering, broker/export authorization and backup/rollback failure paths. Run the existing test suite in a disposable Ubuntu 24.04 environment, never against a live server. Review [the acceptance checklist](ACCEPTANCE.md).

Contribute only material you have the right to license under MIT. Third-party dependencies and data retain their own licenses. For new UI assets record provenance. Keep any credentials or runtime data out of git; use synthetic fixtures.
