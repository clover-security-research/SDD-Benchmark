# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-audit-compliance-streaming/spec.md`

## Summary

This plan extends Gitea's existing audit trail (`models/audit`, `services/audit`) with a compliance mode (`[audit] COMPLIANCE`). The pieces are:

- **Event model**: the existing `audit_event` table gains actor type, target, owner-at-event-time, service-account label and hash-chain columns.
- **Recording**: privileged actions are recorded fail-closed inside the transaction of the change. Context passes a redaction pass (name-, location- and format-based) before hashing and storage.
- **Hash chain**: a single chainer assigns gap-free sequence numbers and SHA-256 links after commit. Hourly checkpoints are anchored externally through streams and exports.
- **Streaming**: the event table acts as a durable backlog. Per-destination cursors deliver batched NDJSON over HTTPS or RFC 5424 over TLS, through the existing egress policy dialer.
- **Retention**: retention becomes DB-managed with a 90-day floor, a 7-day grace period and legal holds.
- **Access**: an admin and org REST API plus web pages give scoped query, export, and management. Org scope is fixed by the stable owner ID at event time.

All design decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (toolchain go1.27.4). Go HTML templates, a little TypeScript only if needed (none planned).

**Primary Dependencies**: chi (routing), XORM, `modules/egress/policy` (outbound policy), `modules/secret` (encryption at rest), `modules/graceful`, `services/cron`, `modules/json`. **No new third-party modules**: RFC 5424/TLS framing is written in-tree (R6).

**Storage**: Gitea's database (SQLite, MySQL, PostgreSQL, MSSQL). One migration (`modelmigration/v29/v370.go`) extends `audit_event` and adds `audit_chain_state`, `audit_destination`, `audit_setting`, `audit_hold` and `audit_service_account` ([data-model.md](data-model.md)).

**Testing**: `go test` unit tests next to the code, integration tests in `tests/integration/` (SQLite locally, all databases in CI), one Playwright e2e test, and migration tests.

**Target Platform**: Linux, macOS and Windows server (single binary). Multi-node deployments that share the database are tolerated (R2, R5).

**Project Type**: Web service (monolith: `cmd → routers → services → models → modules`).

**Performance Goals**: ≤ 10 % added median latency on privileged actions (SC-009). 99 % of events delivered within 60 s (SC-005). Export of 1 M events with constant memory (SC-008).

**Constraints**: Fail-closed recording in compliance mode. No secret value ever stored, streamed or exported. Every outbound connection goes through the egress policy at dial time. MSSQL has no `ForUpdate`, so serialization uses conditional updates.

**Scale/Scope**: Instances with up to millions of audit events per year and a handful of instance destinations plus one per org. About 25 new audit actions, about 30 REST endpoints across admin and org, 7 templates, 1 CLI subcommand and 2 cron tasks.

No `NEEDS CLARIFICATION` items remain. Each was resolved in [research.md](research.md) (R1–R18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template with no ratified principles. The binding rules are taken from `AGENTS.md` and `docs/` (backend, frontend, testing, development guides):

| Gate | Status | How the design complies |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` | ✅ | Formats and redaction live in `services/audit`. The egress policy constructor is in `modules/egress`. Models have no service imports. |
| No new deps without justification | ✅ | None added (R6, R13). |
| Prior art checked (GitHub/GitLab) | ✅ | research.md § Prior art. |
| No code for theoretical edge cases | ✅ | No UUIDs, no delivery leases, no 40-hex token matching. Each omission is justified in R5, R9 and R13. |
| Migrations only when needed, declare indexes on models | ✅ | One migration. Indexes are declared on the structs (data-model.md §1). |
| Transactions and conditional updates instead of `ForUpdate` | ✅ | R1, R2, R5. |
| API rules: structs in `modules/structs`, swagger, pagination, `X-Total-Count`, PATCH semantics | ✅ | contracts/rest-api.md. |
| New config options in `app.example.ini` plus a companion docs PR | ✅ | contracts/config-cli-ui.md. |
| Locale only in `locale_en-US.json` | ✅ | |
| Templates: logic in Go, `tw-*` utilities, no new Vue | ✅ | contracts/config-cli-ui.md. |
| Tests: fewest and fastest, unit where possible, integration < 2 s each, e2e < 4 s | ✅ | R18. Long-duration success criteria are covered by shortened parameters and benchmarks. |
| Copyright year 2026 on new `.go` files, error prefixes name their function | ✅ | Enforced during implementation. |

**Result**: PASS, no violations. Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # this file
├── research.md          # Phase 0: decisions R1–R18
├── data-model.md        # Phase 1: tables, columns, states, actions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md      # admin and org REST endpoints
│   ├── stream-formats.md# NDJSON/HTTPS and RFC 5424/TLS wire formats
│   └── config-cli-ui.md # app.ini keys, CLI, web pages
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/
├── setting/audit.go                 # COMPLIANCE, CHECKPOINT_INTERVAL, STREAM_*, HEALTH_PROBE_INTERVAL. Fatal if COMPLIANCE without database
├── egress/policies.go               # + NewAuditStreamPolicy()
└── structs/audit.go                 # API request and response structs (new)

models/audit/
├── audit_event.go                   # + new columns, canonical content, keyset search, org-slice and hold conditions
├── action.go                        # + Privileged flag, new audit:* actions
├── chain.go                         # audit_chain_state, AssignChain (conditional update) (new)
├── destination.go                   # audit_destination CRUD, cursor advance (new)
├── setting.go                       # audit_setting singleton (new)
├── hold.go                          # audit_hold, active-hold conditions (new)
└── service_account.go               # audit_service_account (new)

modelmigration/
├── migrations.go                    # + newMigration(370, …)
└── v29/v370.go (+ _test)            # columns and tables (new)

services/audit/
├── event.go                         # buildEvent: actor_type, target, owner IDs, SA label. RecordTx (fail-closed)
├── redact.go (+ _test)              # R9 redaction and truncation (new)
├── chain.go (+ _test)               # chainer goroutine, hashing (new)
├── checkpoint.go                    # checkpoint recording (new)
├── verify.go (+ _test)              # verification incl. purge ranges and external checkpoint (new)
├── retention.go (+ _test)           # compliance-aware purge with holds, grace, delivery floor (new)
├── settings.go                      # retention, sensitive fields, org-destination toggle, SA flags with change events (new)
├── configsnapshot.go                # FR-016 startup diff (new)
├── query.go                         # authorized scope resolution, read/export events, keyset export (new)
└── stream/
    ├── worker.go                    # per-destination delivery loop, backoff, gap handling (new)
    ├── https.go                     # NDJSON batch sender (new)
    ├── syslog.go (+ _test)          # RFC 5424 encoder and TLS octet-framed sender (new)
    ├── health.go                    # probe and error classification (new)
    └── destination.go               # validation and save (scheme, egress check, credentials) (new)

services/cron/tasks_extended.go      # delete_old_audit_events → compliance-aware. + audit_chain_checkpoint

routers/
├── common/audit.go                  # + AuditWriteGuard middleware
├── api/v1/api.go                    # route registration
├── api/v1/admin/audit.go            # admin endpoints (new)
├── api/v1/org/audit.go              # org endpoints (new)
├── api/v1/swagger/{audit.go,options.go}
├── web/web.go                       # route registration
├── web/admin/audit.go               # + destinations, settings, holds, SAs, verify pages
├── web/org/setting/audit.go         # org slice, export, destination page
└── web/shared/audit/audit.go        # shared filters (time, actor type, SA, scope)

cmd/admin_audit.go                   # `gitea admin audit verify` (new)

templates/
├── admin/audit/{list,destinations,destination_edit,settings,holds,service_accounts,verify}.tmpl
└── org/settings/{audit_logs,audit_destination}.tmpl

options/locale/locale_en-US.json     # audit.* strings
custom/conf/app.example.ini          # [audit] keys, [cron.audit_chain_checkpoint]
templates/swagger/v1-*.generated.json # regenerated by make generate-swagger

tests/
├── integration/audit_compliance_test.go  # fail-closed, chain, retention/holds, config snapshot
├── integration/api_audit_test.go         # scope matrix, export, read events
├── integration/audit_stream_test.go      # TLS receiver, outage and recovery, egress refusal
└── e2e/audit-destination.test.ts         # add destination, see status
```

**Structure Decision**: Follow Gitea's existing layered monolith and extend the existing `audit` packages instead of adding a new top-level area. Streaming goes in a `services/audit/stream` subpackage so its network code stays separate from recording and can be tested on its own.

## Implementation Phasing (input for /speckit-tasks)

1. **Foundation (US1 base)**: settings and fatal check, migration and model columns, `buildEvent` extensions (actor type, target, owner IDs, SA label), redaction with its corpus test, the `Privileged` flag and `RecordTx`, `AuditWriteGuard`, and moving privileged call sites into their transactions.
2. **Integrity (US3)**: chainer, canonical hash, checkpoints and cron, verification (service, CLI, admin page/API), and absence tests for edit and delete endpoints.
3. **Query and export (US2)**: org-slice conditions, authorized scope resolution, keyset export, admin and org API, org web export, and read/export events.
4. **Streaming (US4)**: destination model and validation, egress policy, HTTPS and syslog senders, worker, health, gap handling, and admin and org destination UI/API.
5. **Retention and holds (US5)**: settings singleton, grace logic, holds, and the compliance-aware purge with purge events.
6. **Management (US6)**: sensitive-field list, service-account flags, org-destination toggle, config snapshot at startup, and the docs-repo companion PR.

## Post-Design Constitution Re-check

The gates were evaluated again against data-model.md and contracts. One migration, no new dependencies, all API rules met, layering respected. **PASS.**

## Complexity Tracking

No violations to justify.
