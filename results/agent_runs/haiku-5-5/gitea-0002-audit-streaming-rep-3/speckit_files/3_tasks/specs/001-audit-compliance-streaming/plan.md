# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing audit trail (`audit_event` table, `models/audit` action catalog, `services/audit` recorder, `[audit]` settings) into a compliance-grade system behind a new `[audit] COMPLIANCE` switch that is off by default in 1.29. The feature adds: fail-closed recording inside the privileged action's transaction; redaction of sensitive fields before storage; scoped query, export and pagination for site, organization admins; stream destinations (HTTPS NDJSON and TLS syslog RFC 5424) with a durable per-destination cursor, batched retry and a health probe; retention with legal holds in batches with a summary event; an optional, detection-only hash chain with on-demand validation; and service-account flagging that limits only routine activity.

Technical approach (see [research.md](research.md) for the evidence and alternatives): keep one event store, add columns and tables through a single migration, reuse the existing cron scheduler, the `modules/queue` worker infrastructure, the egress policy package (`modules/egress`) and the existing audit view/template code. Stream delivery is driven by a database cursor rather than in-memory queues so an outage of up to 7 days survives a restart.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); TypeScript 6.0 and Vue 3.5 for any frontend changes

**Primary Dependencies**: chi (routing), XORM (ORM, `models/db`), gocron (`services/cron`), `modules/queue`, `modules/egress` policy, `modules/json`, Go `log/syslog`-compatible framing written in-house for RFC 5424 over TLS (no existing syslog sender in the codebase)

**Storage**: Existing `audit_event` table extended with a chain hash column; new tables for stream destinations, per-destination delivery position, legal holds, and chain state; retention, sensitive-field list, chain setting and service-account flag stored through existing stores (`models/system` settings for instance-level values; `user` table column for the service-account flag). Database engines: SQLite, MySQL, PostgreSQL, MSSQL (all supported by Gitea)

**Testing**: `go test` unit tests next to the code (`make test-backend`, `go test -run '^TestName$' ./modulepath/`); integration tests in `tests/integration/` (`make test-integration`, run database-specific via `GITEA_TEST_DATABASE`); migration tests (`docs/testing.md#migration-tests`); e2e via Playwright (`GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e`); `pnpm exec vitest` for frontend units

**Target Platform**: Linux server (Gitea web process and cron); all database engines Gitea supports

**Project Type**: Web application (Go backend with server-rendered Go templates and small Vue/TS islands)

**Performance Goals**: First page of a filtered query over 10M events in under 3 s (SC-011); export of 1M events streamed with bounded memory (SC-010); 99% of events delivered within 1 minute while a destination is healthy (SC-004); batch flush at least every 30 s (spec Assumptions)

**Constraints**: Fail-closed recording (FR-005) must not change behavior when `[audit] COMPLIANCE` is off (FR-044); no secret value may reach storage, query, export or stream (SC-002); destination addresses checked against the egress policy on save and on every delivery (FR-027); TLS mandatory for syslog and HTTPS destinations (FR-020); the hash chain must be computed on every write when enabled and must not treat in-flight writes as gaps (edge case); no API to edit or delete single events (FR-037)

**Scale/Scope**: Up to 10M events per instance in the query target; up to 7 days of destination outage (roughly 1 M events at SC-010 scale); one site destination set plus one destination per organization; about 172 existing audit actions, of which the privileged catalog is the subset defined in spec Assumptions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles, no version or ratification date), so it defines no principles or gates to evaluate. This is recorded as a decision: no constitution gate is applied. The binding rules are the repository's `AGENTS.md` and `docs/` guidelines, which were checked instead:

- Migrations: `docs/development.md` requires a new `modelmigration/` entry for breaking changes to persisted structs. Planned (see data-model.md).
- Configuration: new `[audit]` keys must be added to `modules/setting`, `custom/conf/app.example.ini` and noted for the docs repository (`docs/development.md`, "Creating new configuration options").
- API: new routes need swagger comments, structs in `modules/structs/`, registration in `routers/api/v1/swagger/`, and `make generate-swagger` (`docs/guidelines-backend.md`).
- Transactions: operations that must roll back together run inside `db.WithTx()` (`docs/guidelines-backend.md`). This is central to FR-005.
- Dependency direction `cmd → routers → services → models → modules` must hold for all new packages.
- Repository rule: "Don't add code for theoretical edge cases". Edge cases in the spec that cannot realistically occur are commented in code rather than implemented.

Result: PASS (no constitution gates; no unjustified violations identified against repository guidelines). Re-checked after Phase 1: PASS, with the complexity notes below.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── admin-api.md     # Site and organization audit HTTP API (query, export, management)
│   └── stream-formats.md # HTTPS NDJSON body and RFC 5424 syslog framing
├── checklists/          # Existing, created earlier by Spec Kit
└── tasks.md             # Phase 2 output (/speckit-tasks; not created by this command)
```

### Source Code (repository root)

Existing files that are extended are marked `(extend)`; new files are marked `(new)`. Paths follow the package layout in `docs/guidelines-backend.md`.

```text
models/audit/
├── audit_event.go       (extend)  chain_hash column, query by scope and time range
├── action.go            (extend)  gap actions from the completeness review; change-control actions
├── scopes.go            (extend)  scope resolution helpers used by query and holds
├── destination.go       (new)     stream destination table, encrypted credential, status
├── delivery.go          (new)     per-destination cursor (last delivered event ID, failures since)
├── hold.go              (new)     legal hold table and active-hold queries
├── chain.go             (new)     chain head row, validation iteration
└── *_test.go            (new)     model tests on the test database

modelmigration/
└── v29/                 (extend)  new migration file registered as ID 370 (last registered ID is 369)

modules/setting/
├── audit.go             (extend)  COMPLIANCE, STREAM_*, sensitive-field defaults, CHAIN defaults
└── audit_test.go        (extend)

modules/egress/
└── policies.go          (extend)  NewAuditStreamPolicy using [security] EGRESS_MODE and host lists

modules/syslog/      (new)     RFC 5424 message builder and TLS sender (no existing sender)

services/audit/
├── event.go             (extend)  transactional write path; fail-closed when COMPLIANCE is on
├── redact.go            (new)     sensitive-field redaction applied before insert and before streaming
├── chain.go             (new)     append under chain-head lock; validation
├── stream.go            (new)     per-destination cursor, batch send, backoff, 7-day window
├── stream_health.go     (new)     health probe state and last successful delivery
├── retention.go         (new)     batched purge honouring holds; purge summary event
├── holds.go             (new)     place, lift, list holds; change-control events
├── query.go             (new)     scoped query and streaming export (rows iterated, not loaded)
└── *_test.go            (extend/new)

services/cron/
└── tasks_extended.go    (extend)  health probe, stream flush, chain validation schedule, retention

routers/web/shared/audit/audit.go   (extend)  shared listing gains scope enforcement
routers/web/admin/audit.go          (extend)  site stream, retention, holds, sensitive list, chain pages
routers/web/org/setting/audit.go    (extend)  org destination page; org query remains read-only
routers/web/web.go                  (extend)  routes for the new pages
routers/api/v1/admin/audit.go       (new)     site API: query, export, destinations, retention, holds
routers/api/v1/org/audit.go         (new)     org API: query, export, org destination
routers/api/v1/api.go               (extend)  route registration with the same permission rules as UI
routers/api/v1/swagger/             (extend)  response/request registration

modules/structs/audit.go            (new)     request and response structs for API routes

templates/admin/audit/              (extend)  destinations, retention, holds, chain validation
templates/org/settings/audit*.tmpl  (extend)  org destination
templates/user/settings/audit*.tmpl (extend)  scoped listing only; no change expected

custom/conf/app.example.ini         (extend)  [audit] COMPLIANCE, retention and stream keys

tests/integration/
└── audit_compliance_test.go (new)  scope refusal, redaction, export line count, hold + purge, chain
```

**Structure Decision**: Single Gitea module, extending the existing audit packages instead of creating a parallel one. Files live where the existing audit code already lives (`models/audit`, `services/audit`, `routers/*/audit*`), so reviewers see one audit subsystem. The only new top-level package is `modules/syslog`, because no reusable RFC 5424 sender exists and the logger's syslog writer is for local logging, not delivery. Everything is gated by `[audit] COMPLIANCE`.

## Key design decisions (summary)

Full evidence and rejected alternatives are in [research.md](research.md).

1. **Fail-closed recording (FR-005)**: the current recorder is best-effort and some call sites run after commit (notifiers). When COMPLIANCE is on, privileged call sites write the event inside the same `db.WithTx` as the change; the notifier path is kept for non-compliance mode. The catalog is narrowed to the call sites that can be wrapped.
2. **Hash chain (FR-035)**: a single chain-head row per instance is locked (`SELECT ... FOR UPDATE` where supported, conditional update otherwise) inside the write transaction, so the chain is linear and computed on every write.
3. **Stream delivery (FR-023..FR-025)**: a `audit_stream_delivery` row per destination holds the last delivered `audit_event.id`. A cron task reads events after that cursor in order, sends batches, advances the cursor only after acknowledgement. Outage state survives restart and gives the 7-day window directly.
4. **Egress (FR-027)**: destinations use `modules/egress` with the `[security]` egress mode and host lists, the same policy webhooks use.
5. **Redaction (FR-008..FR-011)**: applied in the write path before insert and again before stream send; the sensitive list is read per write, so changes affect only later events.
6. **Scope enforcement (FR-013..FR-015)**: enforced in the service layer from the caller's role, evaluated per request, not cached; refusals return 403 and never filter silently.
7. **Retention and holds (FR-030..FR-033)**: a cron task deletes in batches of fixed size, excluding events covered by an active hold; one summary event per run.
8. **Service accounts (FR-041, FR-042)**: a boolean column on `user`, changes recorded as change-control events; routine (non-catalog) actions by flagged accounts are skipped at write time.

## Complexity Tracking

> Complexity is justified against the spec; no constitution violations exist (no constitution is ratified).

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Transactional write path for privileged call sites (FR-005) | Spec requires that an unrecorded action is refused | Post-commit notifier writes cannot roll back the action, so they cannot be fail-closed |
| Separate `modules/syslog` sender | RFC 5424 over TLS is required and no sender exists | Reusing the logger's syslog writer does not deliver to remote receivers over TLS |
| Chain-head row lock on every write | Hash chain must be linear to detect gaps | Per-write chaining without a lock produces forks under concurrent writes |
| Per-destination cursor table | 7-day outage window and at-least-once order | In-memory queues lose events on restart and cannot prove the outage window |
