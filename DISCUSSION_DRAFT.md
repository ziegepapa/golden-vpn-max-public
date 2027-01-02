# Draft for Discussion #2 — do not post before R2 approval

Preview 3.1 Candidate R2 is under targeted verification. The existing Candidate and release remain unchanged.

On 2 January, the disposable Oracle Ubuntu 24.04.5 x86_64 test deployment confirmed R1 Clean Install, 606/606 tests, three reboots, Doctor 18/18, both iPhone profiles (operator report), and live Gravity/DNS with validated LKG and HaGeZi failover. StevenBlack sbc.io HTTPS returned no HTTP response; cleartext HTTP will not be used. The direct jsDelivr HTTPS probe returned 200, passed the validator, and matched the primary's SHA and 85,916-domain file. R2 replaces only the StevenBlack fallback and adds a publisher-date anti-rollback guard. jsDelivr is a CDN for GitHub-hosted content, not a fully independent official mirror; cached data may lag.

R2's own Ubuntu regression and live failover results must be recorded before promotion. Tester Only, disposable VPS only, not production or Final. Keep the existing download and SHA unchanged until a separately named candidate is approved.
