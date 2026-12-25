# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend the existing audit trail with an optional compliance mode: complete and redacted events, organization-wide queries, tamper evidence, streaming to a SIEM, and governed retention with legal holds.

The central decision is **when an event is written**. Today events are written after the change has committed, and failures are only logged. In compliance mode, events are queued in the caller's transaction and written just before it commits, under one lock that also extends an HMAC chain. This single step provides:

- **Refusal on failure**: if the event cannot be written, the change rolls back.
- **Integrity from the first event**: no unprotected window.
- **Reliable streaming**: sequence numbers have no gaps and follow commit order, so each destination only needs a cursor.

The largest part of the work is not new code but moving ~190 existing recording calls into the transactions they describe.

## Technical Context

**Language/Version**: Go 1.27, TypeScript and Go templates for the few UI changes

**Primary Dependencies**: Existing only: XORM, chi, `modules/egress`, `modules/secret`, `modules/globallock`, `services/cron`, `services/mailer`. Standard library for HMAC, TLS and syslog framing. **No new dependency**

**Storage**: SQLite, PostgreSQL, MySQL and MSSQL. Extends `audit_event` and `user`, adds eight tables. A spool directory under `APP_DATA_PATH` for events that could not be stored

**Testing**: `go test`, `tests/integration`, `make test-migration`, one Playwright file

**Target Platform**: All platforms Gitea supports, single node or cluster (clusters use the Redis global lock)

**Project Type**: Web service with server-rendered UI, REST API and command line

**Performance Goals**: At most 10% added to privileged actions; first page of a one-month query in 3 seconds with 10 million events; 99% of events delivered in 60 seconds

**Constraints**: No behavior change with compliance mode off. Existing action names and export keys stay stable. No secrets in any output. No unapproved outbound connection

**Scale/Scope**: 10 million events, exports of 1 million, one site stream plus one per organization, ~190 call sites in ~80 files

All unknowns are resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from the repository's binding rules: `AGENTS.md` and the guides in `docs/`.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Dependencies flow `cmd → routers → services → models → modules` | Pass | Pass. Code that sends mail is in subpackages, because the mailer imports `services/audit` |
| Prior art in GitHub and GitLab checked | Pass | Pass. Cursor paging, stable event ids and separate site and organization streams match |
| Transactions through `db.WithTx`, conditional updates or locks for read-then-write | Pass | Pass. Lock order is policy, then chain |
| Migrations only where needed, indexes declared on models | Pass | Pass |
| API guidelines: Swagger, structs, status codes, `page`/`limit`, `X-Total-Count` | Pass | **Deviation**, justified below |
| No code for theoretical edge cases | Pass | Pass. Each mechanism traces to a requirement |
| No new dependency without justification | Pass | Pass. None |
| Fewest, fastest tests; unit tests preferred | Pass | Pass. Clock-dependent rules are unit tested |
| New settings in `app.example.ini` and the documentation repository | Pass | Pass. Companion pull request planned |
| English locale only | Pass | Pass |

**Result**: no unjustified violation. Filling in the constitution is recommended but does not block this feature.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── configuration-and-cli.md
│   ├── event-catalog.md
│   └── event-format.md
├── checklists/requirements.md
└── tasks.md                      # created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`.

```text
modules/setting/audit.go            # COMPLIANCE_MODE, INTEGRITY_KEY[_URI], MIN_RETENTION_DAYS
modules/structs/audit.go          + # API bodies

models/db/context.go                # BeforeCommit and AfterCommit hooks
models/audit/
├── action.go                       # recording mode, field declarations, new actions
├── audit_event.go                  # new columns, JSON shape, keyset search
├── chain.go                      + # state, segments
├── policy.go, hold.go            + # retention, pending changes, holds
├── stream.go                     + # destinations
└── purge.go, verification.go     +
models/user/user.go                 # is_service_account
modelmigration/v29/                 # schema, legacy org_id

services/audit/                     # imported by all services, so kept light
├── event.go                        # queue in transaction, typed Target and Change values
├── redact.go                     +
├── chain.go                      + # canonical encoding, MAC, append
├── spool.go                      + # durable fallback and replay
├── query.go                      + # authorized scope, cursor
├── export.go                       # NDJSON with end marker
├── notifier.go                     # only non-privileged content events remain
├── integrity/                    + # verify, checkpoint
├── governance/                   + # policy, holds, pending changes, purge, mode changes
└── stream/                       + # workers, HTTPS, syslog, health
services/mailer/mail_audit.go     +
services/cron/tasks_extended.go     # existing task calls the new purge

routers/init.go                     # startup check, spool replay, stream workers
routers/api/v1/admin/audit.go     +
routers/api/v1/org/audit.go       +
routers/web/admin/audit.go, routers/web/org/setting/audit.go
routers/web/shared/audit/
cmd/admin_audit.go                + # verify, checkpoint
cmd/generate.go                     # AUDIT_INTEGRITY_KEY

templates/admin/audit/, templates/org/settings/, templates/shared/audit/, templates/mail/
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/integration/audit_compliance_test.go +
tests/e2e/audit.test.ts                    +
```

In addition, recording calls move into transactions across `services/`, `routers/` and `cmd/`.

**Structure Decision**: Keep the existing layers and packages. `services/audit` stays small because nearly every service imports it. Features that need the mailer or run in the background are subpackages.

## Delivery Order

Each step can be merged on its own. Nothing is visible to users until compliance mode is enabled, and the setting is documented only when step 5 is done.

| Step | Content | Stories | Depends on |
|------|---------|---------|------------|
| 1 | Settings, migration, transaction hooks, catalog declarations, redaction, chain append, spool | 1, 3 | |
| 2 | Move call sites, by area: accounts and authentication; organizations; repositories; packages and Actions; administration and CLI. Add missing events | 1 | 1 |
| 3 | Verification, checkpoints, CLI | 3 | 1 |
| 4 | Query, export, API, site and organization pages | 2 | 1 |
| 5 | Policy, holds, pending changes, purge, mode changes, mail | 5 | 1, 3 |
| 6 | Site stream: HTTPS, syslog, health, draining | 4 | 1, 5 (mail) |
| 7 | Organization streams | 6 | 4, 6 |
| 8 | Service accounts and filter | 7 | 4 |
| 9 | Documentation, benchmarks on all databases, security review | All | All |

Step 5 comes before streaming although both are P2, because the existing cleanup would otherwise break the chain.

## Requirement Coverage

| Requirements | Design | Step |
|--------------|--------|------|
| FR-001, FR-002 | [R1](research.md), [R11](research.md), [configuration](contracts/configuration-and-cli.md) | 1, 5 |
| FR-003 to FR-010, FR-012 | [R4](research.md), [R10](research.md), [event catalog](contracts/event-catalog.md), [event format](contracts/event-format.md) | 1, 2 |
| FR-011 | [R1, R2](research.md) | 1, 2 |
| FR-013 to FR-020 | [R5](research.md) | 1, 4 |
| FR-021 to FR-029 | [R6](research.md), [API](contracts/api.md) | 4 |
| FR-030 to FR-042 | [R7](research.md), [API](contracts/api.md), `audit_stream` in the [data model](data-model.md) | 6, 7 |
| FR-043, FR-044 | [Event catalog](contracts/event-catalog.md), access table in the [API](contracts/api.md) | 3 to 8 |
| FR-045 to FR-051 | [R8](research.md), holds and pending changes in the [data model](data-model.md) | 5 |
| FR-052 to FR-055 | [R3](research.md), [commands](contracts/configuration-and-cli.md) | 1, 3 |
| FR-056 | Failed verification: banner on all Admin → Audit pages, [notification (R9)](research.md), log left untouched | 3 (banner), 5 (mail) |
| FR-057 | [R12](research.md), [API](contracts/api.md) | 4 to 8 |
| FR-058, FR-059 | `is_service_account` in the [data model](data-model.md), `service_accounts` filter | 8 |
| FR-060 | Companion pull request in the documentation repository | 9 |

## Test Strategy

| Requirement | Test |
|-------------|------|
| Every privileged action is recorded on each route (SC-001) | Table-driven integration test over the catalog. Fails for an entry without a case |
| A call outside its transaction | Panic in tests while compliance mode is on |
| Refusal when recording fails (FR-011) | Hook returns an error; assert the change is absent, once per call-site area and for each function with filesystem steps |
| No secrets (SC-002) | Planted values, then search of the table, API, export, stream and captured log |
| No scope leak (SC-003) | Matrix of role × route × scope × token permission |
| Tampering (SC-004) | Unit tests for each kind of change, with and without purges and holds |
| Delivery (SC-006, SC-007) | Local TLS receivers; forbidden addresses use a listener that must see no connection |
| Holds (SC-008) | Property-style unit test comparing the purge query with a simple Go predicate |
| Mode off | Existing audit tests pass unmodified |

## Main Risks

| Risk | Response |
|------|----------|
| All privileged actions share one lock at commit | Lock held only for the final writes. Benchmark in step 1, before call sites move |
| A call site is missed | Panic in tests, catalog coverage test, security review |
| Files changed inside a transaction that then fails to commit | `audit.Flush` before the filesystem step |
| Database full or down blocks administration | Intended and documented. Recovery is an operator task |
| Loss of the integrity key | Documented backup. Reported as unverifiable, never as valid |
| Schedule: feature freeze is 5 February 2027 | Steps 1 to 5 form a coherent release. Steps 6 to 8 can follow |

## Decisions to Confirm

Made without a product owner. None blocks the work.

1. Gitea does not start in compliance mode without an explicit integrity key.
2. Webhook, mirror and stream addresses in events are reduced to scheme, host and port.
3. Redirects from a stream destination are treated as failures.
4. Organization, repository and user views hide events past the retention age, so that holds stay confidential.
5. Re-enabling organization streaming does not restart existing streams.
6. Failed sign-ins are recorded individually, so password guessing against real accounts grows the log.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| API lists use cursors, without `page` and `X-Total-Count` | FR-025 forbids skipped or repeated events; SC-009 limits time at 10 million events | Offsets shift when rows are purged or added, and an exact count scans the filtered set |
| Commit hooks in `models/db` | FR-011 needs the event and the change to commit together | Compensating for ~190 different changes is error-prone. Writing earlier holds the chain lock through long transactions |
| Eight new tables | Chain state, segments, policy, holds, pending changes, streams, purges and verifications have different lifetimes and access | JSON in system settings cannot be locked, indexed or verified safely |
| File spool besides the database | FR-011 requires durable storage when the database refuses a write that cannot be undone | `modules/queue` may be in memory or in Redis |
