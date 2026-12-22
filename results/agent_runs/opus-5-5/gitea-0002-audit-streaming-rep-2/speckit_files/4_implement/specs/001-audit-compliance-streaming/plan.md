# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-audit-compliance-streaming/spec.md`

## Summary

The plan builds a compliance mode on top of Gitea's existing database audit log (`models/audit`, `services/audit`). It's behind `[audit] COMPLIANCE`, which is off by default. When the mode is on, the system:

- records every privileged action with a redacted, size-bounded context, an actor kind and an owning organization
- seals events asynchronously into a SHA-256 hash chain, with checkpoints that are streamed off-box
- exposes scoped query and export through the API, the web UI and NDJSON
- delivers events in order and at least once to HTTPS (NDJSON) and TLS syslog (RFC 5424/5425) destinations, using per-destination database cursors behind the existing egress policy
- purges only events that are past retention, not under a legal hold, and already delivered, and only after a 7-day grace period for any change that reduces protection

The approach follows the existing Gitea layering (`cmd → routers → services → models → modules`). It reuses `modules/egress`, `modules/secret`, `modules/globallock`, `modules/queue`, `config.Option` system settings, notices and the cron framework. No new third-party dependencies are added. Research decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`). Go HTML templates, plus small TypeScript only if needed (none planned).

**Primary Dependencies**:

- chi routing, XORM
- existing modules: `modules/egress/policy`, `modules/secret`, `modules/globallock`, `modules/queue`, `modules/json`, `modules/setting/config`, `services/cron`, `services/notify`
- standard library `crypto/sha256`, `crypto/tls`

There are no new `go.mod` entries.

**Storage**:

- SQLite, MySQL, PostgreSQL and MSSQL through XORM. Migration 370 extends `audit_event` and adds `audit_chain_head`, `audit_stream_destination` and `audit_legal_hold`.
- Dynamic settings go in `system_setting`.
- A persistent level queue, `audit_record_retry`, is used for recording failures.

**Testing**:

- `go test` unit tests next to the code
- integration tests in `tests/integration`, with `httptest.NewTLSServer` receivers
- one Playwright e2e test (`tests/e2e/audit-destinations.test.ts`)
- `make test-migration`

**Target Platform**: Linux, macOS and Windows server (single binary). Multi-node deployments share a database and use the redis global lock.

**Project Type**: Web service (monolith: backend plus server-rendered frontend)

**Performance Goals**:

- 95% of events delivered within 60 s (SC-005)
- exports of 1M events in constant memory (FR-016)
- actor/org/30-day query and export in under 2 min at 10M events (SC-007)

**Constraints**:

- No more than 5% added p95 latency on audited actions (SC-008), so sealing and delivery stay off the request path.
- Only TLS transports are allowed.
- Every outbound dial is policy-checked.
- Secrets never appear in any output.

**Scale/Scope**:

- About 200 existing action types, plus about 20 new ones.
- Up to 10M stored events.
- One instance destination or more, and one destination per org.

No NEEDS CLARIFICATION items remain. All were resolved in [research.md](research.md), R1–R15.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below come from the project's binding rules in `AGENTS.md` and `docs/guidelines-*.md`.

| Gate | Source | Pre-design | Post-design |
|---|---|---|---|
| Layering `cmd → routers → services → models → modules`, with no reverse imports | guidelines-backend | ✅ The design puts redaction, sealing, delivery and verification in `services/audit`, the tables in `models/audit` and the policy addition in `modules/egress/policy` | ✅ |
| API: structs in `modules/structs`, swagger registered, `page`/`limit` + `X-Total-Count`, GitHub-like where it applies | guidelines-backend | ✅ | ✅ [contracts/api.md](contracts/api.md). Snapshot paging keeps `page`/`limit` |
| Config options added to `app.example.ini`, with a docs-repo companion PR | development.md | ✅ | ✅ [contracts/config.md](contracts/config.md) |
| Migrations only when needed; migration-created indexes declared on models | development.md, guidelines-backend | ✅ New tables are unavoidable. Retention and sensitive fields reuse `system_setting`, and service accounts reuse `UserTypeBot`, so neither needs a migration. | ✅ |
| No `ForUpdate` reliance (SQLite/MSSQL); read-then-write guarded by conditional `UPDATE` | guidelines-backend | ✅ R2, R8 | ✅ |
| Paginated queries have a unique tiebreaker | guidelines-backend | ✅ `seq` is unique | ✅ |
| No `go.mod` changes without justification | guidelines-backend | ✅ None | ✅ |
| Prior art checked in GitHub and GitLab | AGENTS.md | ✅ research "Prior art" | ✅ |
| No code for theoretical edge cases; edge cases that matter are decided and recorded | AGENTS.md | ✅ The 40-hex/SHA overlap and the sealing window are recorded with reasons | ✅ |
| Locale only in `locale_en-US.json` | AGENTS.md | ✅ | ✅ |
| Sizes written as multiplications, error prefixes name the function, modern Go | AGENTS.md | ✅ Applies to implementation | ✅ |
| Fewest and fastest tests: unit-first, integration under 2 s, e2e under 4 s | AGENTS.md, testing.md | ✅ R15 | ✅ [quickstart.md](quickstart.md) |
| Templates: logic in Go, struct data, `tw-*` utilities | guidelines-backend, guidelines-frontend | ✅ [contracts/ui.md](contracts/ui.md) | ✅ |

**Result**: PASS, with no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R15
├── data-model.md        # Phase 1: tables, columns, states
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api.md           # REST API v1 endpoints and shapes
│   ├── stream-formats.md# HTTPS NDJSON and RFC 5424/5425 syslog
│   ├── cli.md           # gitea admin audit verify / purge --dry-run
│   ├── config.md        # [audit] app.ini options, cron tasks
│   └── ui.md            # Admin and org pages
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

Files with no tag are new. Files tagged `(ext)` already exist and are extended.

```text
modules/setting/audit.go                  (ext) COMPLIANCE, MIN_RETENTION, GRACE, ORG_STREAM_ALLOWED_HOST_LIST, SYSLOG_SD_ID
modules/setting/config.go                 (ext) Audit config.Options: retention, sensitive_fields
modules/egress/policies.go                (ext) NewAuditStreamPolicy, NewAuditOrgStreamPolicy
modules/egress/policy/policy.go           (ext) WithBase(*Policy) option
modules/structs/audit.go                  API request/response structs
custom/conf/app.example.ini               (ext) [audit] docs

models/audit/audit_event.go               (ext) actor_kind, owner_id, seq, prev_hash, chain_hash; JSON fields; scoped/snapshot search options
models/audit/action.go                    (ext) new system:audit:* / organization:audit:* actions
models/audit/actor_kind.go                ActorKind enum
models/audit/chain.go                     AuditChainHead, canonical hash, seal helpers
models/audit/destination.go               StreamDestination
models/audit/hold.go                      LegalHold + protective conditions
models/audit/purge.go                     eligibility builder + batched delete
modelmigration/v29/v370.go(+_test)        migration 370
modelmigration/migrations.go              (ext) register 370

services/audit/event.go                   (ext) actor_kind/owner_id, redaction, truncation, failure fallback
services/audit/redact.go                  name + format masking (R5)
services/audit/access.go                  server-side scope resolution (R4)
services/audit/query.go                   snapshot listing + keyset export (R3)
services/audit/export.go                  (ext) streaming export
services/audit/sealer.go                  async chain sealing + checkpoints (R2, R6)
services/audit/verify.go                  chain verification (R6)
services/audit/compliance.go              startup enable/disable detection, Init/graceful wiring (R1)
services/audit/retention.go               retention policy + Purge (R7)
services/audit/hold.go                    hold add/lift
services/audit/stream/deliverer.go        per-destination cursor loop (R8)
services/audit/stream/https.go            NDJSON sender
services/audit/stream/syslog.go           RFC 5424 encoder + RFC 5425 TLS sender
services/audit/stream/destination.go      CRUD, validation, test send, health, notices
services/audit/retry.go                   audit_record_retry queue (R10)
services/cron/tasks_extended.go           (ext) compliance purge, audit_stream_health
services/org/org.go                       (ext) remove org destination on delete

routers/api/v1/api.go                     (ext) /admin/audit/*, /orgs/{org}/audit/*
routers/api/v1/admin/audit.go             admin handlers
routers/api/v1/org/audit.go               org handlers
routers/api/v1/swagger/{audit.go,options.go} (ext) swagger registrations
routers/web/shared/audit/audit.go         (ext) compliance-mode scoped/snapshot listing, new filters, read auditing
routers/web/admin/audit.go                (ext) destinations, retention, holds, fields, verify
routers/web/org/setting/audit.go          (ext) export, destination page
routers/web/repo/setting/audit.go         (ext) org-owner restriction in compliance mode
routers/web/web.go                        (ext) routes
services/forms/audit_form.go              web forms
templates/admin/audit/{list,destinations,destination_edit,retention,holds,sensitive_fields,verify}.tmpl
templates/org/settings/{audit_logs,audit_destination}.tmpl (ext/new)
options/locale/locale_en-US.json          (ext) audit.* keys

cmd/admin.go                              (ext) register "audit" subcommand
cmd/admin_audit.go                        verify, purge --dry-run

tests/integration/audit_compliance_test.go
tests/e2e/audit-destinations.test.ts
```

**Structure decision**: this is a single Gitea monolith, and the code goes into the existing `models/audit`, `services/audit` and `routers/*/audit` locations. Only the streaming transport gets its own subpackage, `services/audit/stream`. It owns network code and its own tests, and keeping it separate stops `services/audit`, which ~300 call sites import, from pulling in TLS and HTTP clients.

## Phase Overview (for /speckit-tasks)

Each phase can be tested on its own and maps to a user-story priority.

1. **Foundation (P1, US1)**:
   - config switch and validation
   - migration 370
   - `actor_kind` and `owner_id` population
   - redaction and truncation
   - recording-failure fallback
   - new action catalogue entries
   - startup enable/disable recording
2. **Scoped query and export (P1, US2)**:
   - `access.go` and snapshot query
   - API listing and export
   - web filters and export for admin and org
   - read auditing
   - repo-page restriction
3. **Integrity (P2, US5)**: sealer, checkpoints, verify (service, CLI, admin UI)
4. **Streaming (P2, US3)**:
   - egress `WithBase` and policies
   - destination model and CRUD with encrypted credentials
   - HTTPS and syslog senders
   - deliverer, health cron and notices
5. **Retention and holds (P2, US4)**: retention policy with grace, holds, compliance purge, purge event, dry-run CLI
6. **Management UI and change control (P3, US6)**: admin and org pages, sensitive-field management, auditing of every config change with old and new values
7. **Docs and polish**: `app.example.ini`, swagger, lint, docs-repo companion PR

Integrity (3) comes before streaming (4), because delivery reads sealed `seq` order. Retention (5) depends on destination cursors from (4).

## Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Sealer lags under burst load, delaying delivery and listing | Batched sealing (1,000 per transaction), triggered by insert notification. The lag is measured as `max(id) - id at head` and exposed in admin health. |
| Lost global lock produces two sealers or deliverers | Conditional `UPDATE … WHERE seq = expected / cursor_seq = expected` makes each step idempotent (R2, R8) |
| Over-redaction hides useful context | End-of-key matching instead of substring matching (R5). Table tests cover common identifier keys (`token_name`, `token_scope`, `secret` name fields). |
| An existing call site passes a secret value in a non-sensitive key | Format masking catches known credential shapes. The SC-002 seeded-value integration test covers all secret-bearing flows. |
| Legacy events sealed late give false assurance | The first-enable event carries `unprotected_since`. Verification and the UI show the gap (R1). |
| Purge query cost at 10M rows | Batched deletes of 10,000 IDs, using the `(owner_id, seq)` and `timestamp_unix` indexes. The query runs daily. |

## Complexity Tracking

No constitution or guideline violations need justifying.
