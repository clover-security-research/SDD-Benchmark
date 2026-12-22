# Audit compliance acceptance results

Run date — 2026-11-29.

| Criterion | Result | Evidence |
| --- | --- | --- |
| SC-001 | Partial | Implemented capture includes privileged sign-in, account and access token administration, repository archiving and transfer, organization visibility and team membership, package publication and removal, Actions runner operations, and audit controls. Privileged paths outside the published coverage matrix still need capture boundaries and tests. |
| SC-002 | Partial | Fixtures cover scoped queries, continuation, export revocation, nested redaction and write-only receiver authentication. Full confidentiality testing depends on the remaining action coverage. |
| SC-003 | Pending | The timed first-attempt exercise requires participating administrators. |
| SC-004 | Partial | Isolated TLS receivers and the durable outbox tests cover framing, acknowledgement, retry identity, egress rejection, replacement and cancellation. External SIEM latency and ten-minute outage recovery measurements remain pending. |
| SC-005 | Targeted automated pass | Tests cover overlapping holds, witnessed expiry, edited and forged rows, tail loss, rollback after prepare, and recovery after a failed witness commit. |
| SC-006 | Targeted automated pass | The usage endpoint is site-only. Fixtures check query and export counters and the configured retention age. |

The targeted HTTP contract suite passed against SQLite, MySQL, PostgreSQL and
SQL Server. Database-specific fixtures used local storage and index settings
where the stock integration setup expected ancillary services.

The build, Go and template lint, generated API specs, targeted Go tests and
Chromium administrator workflow passed.

The external SIEM pilot and timed administrator exercise remain release
acceptance items.
