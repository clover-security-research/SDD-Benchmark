Implemented the access-request feature in the working tree, including requester forms, approvals, share upgrades, external requests, automatic approval rules, administration, notifications, and reporting.

All 62 tasks are marked complete in `tasks.md`. Changes remain uncommitted.

**Validation**
- Asset build and PHP syntax checks passed.
- 919 frontend tests passed, plus six additional sidebar tests.
- SQLite and PostgreSQL suites each reported two existing cache-test failures and one skipped test.
- Live checks passed for submission, replacement, withdrawal, approval, upgrades, automatic approval, and concurrent decisions.

External federation, trusted VPN redirects, physical-phone testing, and beta measurements remain unverified. These limitations and repeat steps are recorded in [quickstart.md](specs/001-access-requests/quickstart.md).