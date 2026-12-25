# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing database audit trail (`audit_event`, `models/audit`, `services/audit`) into a compliance-grade record. The work adds: organization scope stored on each event at record time, redaction before storage, a database-backed stream outbox that forwards events to one site destination and one destination per organization (HTTPS or TLS syslog), retention with legal holds, an optional hash chain with on-demand validation, and service-account flags that exclude routine events while counting them. Everything sits behind one site-level setting that is off by default (FR-081). When it is off, recording, viewing, retention and export behave as they do today.

Technical approach: keep the database as the source of truth and make streaming a cursor over `audit_event` rather than an in-memory queue, so a restart or a long outage loses nothing. Reuse the existing audit UI pages, the cron registry, the egress policy used by webhooks, the `modules/secret` encryption helper and `models/system` settings.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); Go `html/template` for pages, with TypeScript/Vue only where an existing page needs it

**Primary Dependencies**: XORM (`models/db`), chi router (`routers/web`), `services/cron` task registry, `services/notify` notifier, `modules/egress` policies, `modules/secret` (AES, keyed by `SECRET_KEY`), `modules/graceful` for the stream worker lifecycle. No new third-party modules are planned; RFC 5424 framing is small enough to implement in-tree.

**Storage**: Relational database through XORM on SQLite (default), MySQL/MariaDB, PostgreSQL and MSSQL. New tables and columns need a migration in `modelmigration/` (next id 370).

**Testing**: `go test` unit tests (`make test-backend`, single test `make test-backend#TestName`), integration tests in `tests/integration/` (`make test-integration`, existing `admin_audit_test.go`), Playwright e2e (`GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`), migration tests in `modelmigration/`.

**Target Platform**: Gitea server binary on Linux, macOS and Windows, self-hosted, with a single or multi-instance deployment against a shared database.

**Project Type**: Web application (server with web UI, API and CLI in one binary). The feature touches the web UI and the background cron/worker layer. It adds no public API v1 routes (see Decisions).

**Performance Goals**: 95% of events reach a healthy destination within 60 s of recording (SC-004); an NDJSON export of 1M events starts delivering within 5 s (SC-007); the daily purge completes without holding one long write lock on large tables.

**Constraints**: Off by default behind a site setting (FR-081). No product interface may edit or delete an event (FR-050). Secrets never enter storage or streams (FR-041, FR-003). Stream destinations must pass the instance outbound policy on save and on every connection (FR-018). Each new DB-persisted struct needs a migration. Integration tests under 2 s, e2e under 4 s (AGENTS.md).

**Scale/Scope**: Assumed one instance with up to a few million audit rows and tens of thousands of new events per day. The spec does not give a volume figure, so this is an assumption to confirm in the security review. Seven user stories, 40+ functional requirements, one stream destination per scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It has no ratified principles or gates, so there is nothing to fail. The repository's `AGENTS.md` is used as the governing rule set instead:

| Rule (AGENTS.md) | How this plan complies |
|---|---|
| Verify before claiming | Repo facts in this plan were checked: org audit page filters only `ScopeOrganization` (`routers/web/org/setting/audit.go`); no syslog code exists; `modules/secret` and `models/system` exist; latest migration is 369. |
| Read the docs for each area | Backend, testing and development guides were read. Frontend guide applies to the template work in Phase E. |
| Migrations for DB-persisted structs | Migration 370 covers new columns and tables. |
| New config options update `app.example.ini` and the docs cheat sheet | Plan lists the `[audit]` keys; the companion docs PR is a task. |
| Swagger only when API v1 changes | No API v1 changes are planned, so `make generate-swagger` is not required. |
| No code for unrealistic edge cases | Plan covers the realistic cases (concurrent commits, one bad event in a batch, multi-instance workers, purge with holds). Others are deferred to the spec's Assumptions. |
| Fewest, fastest tests | Each catalog action gets one assertion via a table test; redaction and chain checks are unit tests; only flows that cross the DB or HTTP boundary become integration tests. |

**Gate result**: PASS (no violations, nothing to justify beyond the Complexity Tracking table).

## Decisions

These choices were made without a reviewer (per the task). The reasoning is in [research.md](research.md).

1. **Feature gate**: one site setting `[audit] COMPLIANCE_ENABLED`, default `false`. All new behaviour (redaction, org scope column, streams, holds, chain, service accounts, 365-day default) is gated. With it off, recording and pages stay as they are.
2. **Org scope stored on the event**: an `organization_id` column is written at record time for org-scoped events and for repository events in org-owned repositories. Repository transfers do not rewrite it (spec Edge Cases).
3. **Streams read the database**: each destination has a cursor over `audit_event.id`. There is no in-memory queue, so restarts and outages lose nothing.
4. **Late commits**: the cursor waits up to 30 s for a missing id before skipping it, because rolled-back inserts leave holes and concurrent commits can land out of order on PostgreSQL and MySQL.
5. **Per-event isolation**: when a batch is rejected, it is split to isolate the bad event. A single event that keeps failing is parked on a retry list until the 72-hour window ends, then counted as undeliverable. The cursor advances past parked events, so the rest of the stream continues (spec Edge Cases).
6. **Multi-instance coordination**: a stream worker takes a lease on its destination row before sending, so only one instance delivers per destination.
7. **Credentials**: stored encrypted with `modules/secret` under `SECRET_KEY`, write-only in the UI, sent as an HTTP header for HTTPS destinations.
8. **Outbound policy**: the existing `egress.NewWebhookPolicy()` (which honours `[webhook] ALLOWED_HOST_LIST`/`[security]`) is used for HTTPS destinations. Its dial hook is used for syslog TCP. The spec says "the instance's outbound policy"; the webhook policy is the closest existing policy for admin-configured outbound destinations. Confirm in review.
9. **Redaction before build**: sensitive keys are removed from metadata before the message is rendered, so the message text cannot carry the value either. Only new events are affected (FR-042).
10. **Routine vs privileged**: every action is privileged unless it is explicitly marked routine. Unmarked or new actions are recorded (fail-closed).
11. **Hash chain**: SHA-256 over a canonical encoding of the event fields and the previous hash. The chain head is a single row updated in the same transaction as the insert, which serializes writers while tamper-evidence is on. Hashes exclude the autoincrement id.
12. **Purge and chain**: a purge records each deleted contiguous id range in `audit_purge_range`. Validation accepts a link across a recorded range and reports any unexplained hole as the first break.
13. **No API v1 surface**: query and export extend the existing web routes (`/admin/monitor/audit_logs`, `/org/{org}/settings/audit_logs`) with a scope filter. Stream destinations, holds, retention, sensitive fields and tamper controls live in the admin audit page and org audit settings (FR-080).
14. **Default retention**: 365 days when the feature is on and `RETENTION_DAYS` is not set in `app.ini`; the existing 30-day default otherwise (Assumptions).

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/
│   ├── audit-query.md        # Query, scope and export rules for the web routes
│   └── stream-delivery.md    # Outbound HTTPS batch and RFC 5424 syslog formats
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing files are extended; new files are listed with `(new)`.

```text
models/audit/
├── audit_event.go            # + organization_id, prev_hash, hash columns; org-aware search
├── action.go                 # + routine flag per action; catalog coverage helper
├── stream.go                 # (new) stream destination, cursor, parked-event tables and queries
├── legal_hold.go             # (new) legal hold table and covered-event predicate
├── purge.go                  # (new) batched purge that honours holds, records purge ranges
├── chain.go                  # (new) chain head table and read/update in a transaction
├── service_account.go        # (new) service-account flag and excluded-event counter
└── sensitive_field.go        # (new) sensitive-field list (stored in models/system)

modelmigration/v29/
└── v370.go                   # (new) migration 370: audit_event columns, new tables

modules/setting/
└── audit.go                  # + COMPLIANCE_ENABLED; default retention 365 when enabled and unset

modules/egress/
└── policies.go               # reuse NewWebhookPolicy; no new policy

services/audit/
├── event.go                  # redaction call before build; organization scope; chain append
├── redact.go                 # (new) recursive sensitive-key redaction
├── chain.go                  # (new) fingerprint computation and validation walk
├── integrity.go              # (new) on-demand validation, returns first break
├── service_account.go        # (new) routine-event exclusion and counting
├── change.go                 # (new) change-control events (destinations, holds, settings)
└── stream/                   # (new) background delivery package
    ├── worker.go             # cursor, batching, lease, retry, parking
    ├── https.go              # JSON batch POST with credential header
    ├── syslog.go             # RFC 5424 over TLS, octet-counted framing
    └── health.go             # periodic health check, last success and last error

services/cron/
└── tasks_extended.go         # delete_old_audit_events now uses the hold-aware purge; add audit_stream_health task

routers/web/admin/audit.go            # + stream, retention, holds, sensitive-field, tamper and service-account pages
routers/web/org/setting/audit.go      # + org stream destination (admin of org only)
routers/web/shared/audit/audit.go     # scope filter by organization_id; refuse instance scope for org admins
routers/web/web.go                    # new routes under admin monitor audit and org settings audit
routers/web/shared/audit/             # reuse for export (NDJSON stream unchanged)

templates/admin/audit/                # stream, retention, hold, sensitive-field, integrity panels (new partials)
templates/org/settings/audit_logs.tmpl # stream destination form, scope-limited

options/locale/locale_en-US.json      # new strings only (other locales synced automatically)
custom/conf/app.example.ini           # [audit] COMPLIANCE_ENABLED and related keys

tests/integration/admin_audit_test.go # extend: scope, redaction, export, hold-aware purge
services/audit/*_test.go              # unit tests for redaction, chain, syslog framing, routine filter
```

**Structure Decision**: Stay within the existing layering (`cmd → routers → services → models → modules`). Streaming logic is a service sub-package, so models hold only queries and tables. Routers stay thin and call services; the templates reuse `templates/admin/audit/list.tmpl` and `templates/org/settings/audit_logs.tmpl`.

## Phases

The order follows dependencies, not the spec's priority labels. Story 1 (streaming) needs the scope column and redaction from Stories 2 and 3, so those land first.

- **Phase A: Foundation.** Feature setting, migration 370, org scope column and backfill, catalog routine flags, and the catalog coverage test (SC-001).
- **Phase B: Redaction and recording.** Sensitive-field list, recursive redaction before build, change-control events (FR-060), credential-by-id check (FR-003).
- **Phase C: Scoped reads.** Org-aware query, instance-scope refusal for org admins, NDJSON export scope (US2).
- **Phase D: Streaming (P1).** Destination storage with encrypted credentials, outbound policy on save and dial, cursor worker with lease, batching, retry, parking, HTTPS and syslog senders, health task, org destinations (US1, US4).
- **Phase E: Retention and holds (P2).** Hold table, hold-aware batched purge, purge ranges, retention UI (US5).
- **Phase F: Tamper-evidence (P2).** Chain state, hash on write when enabled, validation walk, purge-aware validation (US6).
- **Phase G: Service accounts (P3).** Flag, routine exclusion at record time, excluded-event counter, audit of flag changes (US7).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Database-backed stream cursor with a 30 s hole wait and parking list | Spec requires no gaps across outages and per-event isolation (SC-004, Edge Cases) | An in-memory queue loses events on restart; a plain "send everything after id N" skips late-committed rows |
| Chain-head row locked per write | Spec requires a chain where each event depends on the previous one (FR-051) | Hashing without serialization produces forks under concurrent inserts |
| `audit_purge_range` rows | Purge must keep the remaining events verifiable (FR-053) while holds keep older ones | Deleting only a prefix would keep events that must be purged; deleting holes silently breaks the chain |
| Lease row per destination | Multi-instance deployments would otherwise duplicate deliveries (at-least-once is allowed, but doubling traffic is not) | Running the worker on one instance only needs operator setup that is easy to get wrong |
