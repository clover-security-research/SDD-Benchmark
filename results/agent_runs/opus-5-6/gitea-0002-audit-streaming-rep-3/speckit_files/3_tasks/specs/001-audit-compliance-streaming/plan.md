# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's audit trail with an opt-in compliance mode: a complete and redacted record, scoped queries and exports, streaming to HTTPS or TLS syslog, retention with legal holds, and a keyed tamper-evident chain.

The approach, with reasons in [research.md](research.md):

- **Recording joins the action's transaction**, so an action that cannot be recorded does not happen. Actions the database cannot roll back, such as Git pushes, write an intent first.
- **A background sequencer numbers and links events** about a second later, so requests never wait on a shared lock.
- **The audit table is the delivery queue.** Each destination keeps a cursor, which survives restarts and long outages.
- **Cleanup leaves authenticated markers**, so verification can tell retention from tampering.
- **With the mode off, nothing changes**: new actions, columns, pages and endpoints are inactive.

## Technical Context

**Language/Version**: Go 1.27; Go HTML templates; TypeScript only where existing helpers do not suffice

**Primary Dependencies**: XORM, chi and existing modules (`egress`, `secret`, `globallock`, `graceful`, `setting`). No new dependencies.

**Storage**: SQLite, PostgreSQL, MySQL/MariaDB, MSSQL. `audit_event` and `user` gain columns; nine tables are added ([data-model.md](data-model.md)).

**Testing**: `go test`, integration tests on all four databases, migration tests, one Playwright file

**Target Platform**: Gitea server, single node or several nodes sharing a database

**Project Type**: Web application (existing monolith)

**Performance Goals**: privileged actions at most 10% slower; first page within 2 s for 95% of filtered queries at 10 million events; 99% of events delivered within 60 s

**Constraints**: no request waits on the sequencer or on delivery; no outbound connection outside the egress policy; the integrity key never leaves server configuration; `services/audit` stays a leaf package, as most services import it

**Scale/Scope**: 10 million events, up to 5 destinations per owner, about 190 existing record calls to convert, about 60 new actions

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it sets no gates. `AGENTS.md` and `docs/guidelines-backend.md` are used instead.

| Rule | Before design | After design |
|---|---|---|
| Dependencies flow `cmd → routers → services → models → modules` | Pass | Pass. Mail and notices live in `services/audit/compliance`, not in the leaf package. |
| Check GitHub and GitLab first | Pass | Pass, see research R6 |
| Database transactions through `db.WithTx`, guard read-then-write with a lock or conditional update | Pass | Pass, one locked state row |
| Avoid migrations unless the alternative is a workaround | Pass | Pass, additive only |
| Existing API conventions | Pass | Two deviations, see Complexity Tracking |
| No code for theoretical edge cases | Pass | Pass. Key replacement and private certificate options are left out. |
| Fewest, fastest tests | Pass | Pass, unit tests first |
| New options in `app.example.ini` and the documentation repository | Pass | Pass, companion documentation PR needed |
| Only `locale_en-US.json` edited | Pass | Pass |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # endpoints, permissions, pages
│   ├── configuration.md
│   ├── event-format.md
│   ├── event-inventory.md   # actions to add or complete
│   └── stream-delivery.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/audit.go                # COMPLIANCE, MIN_RETENTION_DAYS, INTEGRITY_KEY[_URI]
modules/structs/audit.go                # API types
modelmigration/v29/                     # two migrations

models/audit/
├── action.go                           # new actions; compliance-only and after-the-fact flags
├── audit_event.go                      # new columns, filters, keyset paging, JSON format
├── chain.go                            # state row, purge ranges
├── intent.go  stream.go  retention.go  hold.go
└── redaction_field.go  verification.go  daily_stat.go
models/user/user.go                     # IsServiceAccount

services/audit/                         # leaf package, used by all services
├── event.go                            # Record*, buildEvent
├── transaction.go                      # WithTx, WithIntent, ErrAuditUnavailable
├── redact.go                           # field names, addresses, credential patterns, size limits
├── mac.go                              # canonical encoding, subkeys
├── gap.go                              # after-the-fact failures
└── notifier.go                         # emptied and removed
services/audit/compliance/              # background work and management
├── init.go                             # activation, switching off, startup checks
├── sequencer.go  checkpoint.go  verify.go  reconcile.go
├── retention.go                        # policy, holds, cleanup
├── alert.go                            # mail and system notices
└── stream/                             # worker, https, syslog, probe, draining

services/**, routers/**, cmd/**         # record calls moved into transactions; new events
services/cron/tasks_extended.go         # cleanup task
services/mailer/mail_audit.go  templates/mail/audit/

routers/common/                         # 503 mapping; re-raise http.ErrAbortHandler
routers/init.go                         # start compliance after models, before serving
routers/api/v1/admin/audit.go  routers/api/v1/org/audit.go  routers/api/v1/shared/audit.go
routers/web/admin/audit*.go  routers/web/org/setting/audit*.go  routers/web/shared/audit/
templates/admin/audit/  templates/org/settings/audit*  templates/shared/audit/
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/audit-events.md                    # published inventory

tests/integration/audit_*_test.go
tests/e2e/audit.test.ts
```

**Structure Decision**: Follow the existing layers. `services/audit` stays small because nearly every service imports it. Anything needing mail, egress or background workers goes into `services/audit/compliance`, which only `routers`, `services/cron` and the few services that end destinations (organization deletion) call. Where such a service would create an import cycle, it changes the rows through `models/audit` and the worker picks them up.

## Implementation Order

Each phase can be reviewed and merged by itself. The mode stays undocumented until phase 6 ends.

1. **Foundation**: settings, migrations, new columns, MACs, sequencer, `WithTx` and `WithIntent`, gaps, redaction, activation. This includes the chain (US5), since adding it later would leave early events unprotected.
2. **Complete record (US1)**: convert existing calls, then add missing actions, one area per pull request. Remove the notifier. Publish the inventory. Switch on the check for unprotected record calls.
3. **Query and export (US2)**: model filters, API, pages, export.
4. **Retention and holds (US4)**: before streaming, so cleanup cannot remove events from the chain without ranges.
5. **Streaming (US3, then US6)**: worker and HTTPS, syslog, draining, health and alerts, organization destinations.
6. **Verification, usage and release checks (US5)**: verification job, usage page, benchmarks, security review.

Until phase 4 lands, cleanup does nothing in compliance mode.

## Security Design

| Risk | Control |
|---|---|
| Reading another organization's events | One function builds the scope condition from the authorized organization ID. API, pages, export and streams all use it, and it has no default that returns everything. |
| Counts leaking through the chain | `sequence`, `mac` and totals are left out of organization outputs; cursors are event IDs |
| Requests to internal addresses | `egress` policy at connection time, no redirects, general error categories for organization owners |
| Credential disclosure | Encrypted, write-only, tied to scheme, host and port; private keys and header values are never logged |
| Log injection | JSON escaping everywhere, ASCII-only syslog messages, control characters escaped before storage, template escaping on pages |
| Site admin erasing evidence | Minimum age, 7-day delay, mail plus notice plus banner, event sent before a destination stops, delivery resumes from the cursor after re-enabling |
| Store access | Keyed record and chain values, authenticated purge ranges and policy digest, off-instance checkpoints |
| Cross-site requests | New pages use the existing form and cross-origin protection; all changes are `POST` |
| Secrets in the log | Redaction in the only function that builds events, before storage |

Limits to state in the documentation: control of the server or its configuration defeats local protection; an event can be deleted unnoticed in the second before it is linked; syslog cannot confirm receipt; failed sign-ins let outsiders grow the log.

## Test Strategy

| Criterion | How |
|---|---|
| SC-001 | Table-driven integration test over the inventory by entry point, and the check for unprotected record calls in all tests |
| SC-002 | Unit tests for redaction with a fake-secret corpus, plus one integration test that searches the raw table, export and a receiver |
| SC-003 | Integration matrix: every audit route by site admin, owner, member, outsider, and restricted and public-only tokens |
| SC-005, SC-011 | Go benchmarks beside the existing ones, run by hand at 10 million rows and recorded in the pull request |
| SC-006, SC-007 | Worker tests with a TLS test server and a controllable clock: outage, restart, duplicate, slow neighbor |
| SC-008 | Unit tests that alter rows in every way listed in US5, and an untouched log with holds and concurrent cleanup |
| SC-009 | Tests of retention and hold rules with a controllable clock, including a hold placed between cleanup batches |
| SC-010 | Dial-level tests: private address, redirect, name that resolves differently the second time |
| FR-005 | Failing insert through an XORM hook for one database action, one Git push and one failed sign-in |
| FR-038 | Existing audit tests pass unchanged with the mode off |

SC-004 and SC-012 need people and are checked in the pilot.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Event list uses cursors and no `X-Total-Count`, unlike other list endpoints | FR-015 forbids skipped or repeated events while new ones arrive | Page numbers shift with every new event, and counting 10 million rows endangers SC-005 |
| `PUT /admin/audit/retention` returns 200 with a body, not 204 | A reduction takes effect 7 days later and the caller needs the date | A second request could already see another admin's change |
| Nine new tables | Each has a different lifetime or writer | Storing policy and state as JSON in system settings loses row locking and per-row authentication |
| About 190 call sites change | Refusing an unrecorded action requires sharing its transaction | Recording afterwards is today's behavior and fails FR-005 |

## Risks and Open Points

- **Converting call sites is most of the work** and touches many services. Splitting it by area keeps reviews small; the enforcement check goes last.
- **Import cycles** are likely when notifier events move into services such as `services/issue`. `services/audit` must not import any of them.
- **Deadlocks on SQLite** if an intent is written inside a transaction. `WithIntent` returns an error when called in one.
- **Rolling upgrades**: a node without compliance mode, or with another key, writes events that look inserted. All nodes must be switched together, which the documentation must say.
- **The seven deviations from the PRD** in the specification still need product confirmation. Changing FR-005 or FR-032 would alter phase 1, so confirm those first.
