# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing audit trail (`models/audit`, `services/audit`, `audit_event` table, `[audit] RECORD_OUTPUT`) into a compliance-grade system behind a new `[audit] COMPLIANCE = false` flag. The approach adds, on top of the existing recorder: a central redaction pass applied at write and again at read/export/stream; a sensitive-field list; actor-type/credential/service-account attribution and old/new change context; a scope-enforced JSON API (`/api/v1/admin/audit`, `/api/v1/orgs/{org}/audit`) with NDJSON streaming export; stream destinations (HTTPS NDJSON, RFC 5424 over TLS) delivered from a durable DB-backed outbox through the existing egress policy; retention + legal holds in the existing cron task; an optional hash chain with checkpoints and a verify command/endpoint; and Admin → Audit / Org → Audit pages. Nothing is mutable through the application: no edit/delete operation exists, only retention purge.

## Technical Context

**Language/Version**: Go (version from `go.mod`), Go templates, TypeScript/Vue only for small page interactions (existing pages are server-rendered)

**Primary Dependencies**: xorm (`models/db`), chi-based router, `modules/egress` policy (SSRF/network policy), `modules/queue` / cron service, `modules/secret` (credential encryption with `setting.SecretKey`), `modules/json`, stdlib `crypto/sha256`, `crypto/tls`

**Storage**: Application DB (SQLite/MySQL/PostgreSQL/MSSQL). New tables via a numbered migration in `modelmigration/v29` (next ID 370). Extends `audit_event`; adds `audit_stream_destination`, `audit_stream_outbox`, `audit_legal_hold`, `audit_chain_checkpoint`; adds a service-account flag column on `user`; retention days and sensitive-field additions are stored in `system_setting`.

**Testing**: `go test` unit tests in `models/audit`, `services/audit`, `modules/...`; integration tests in `tests/integration` (extend `admin_audit_test.go`; sqlite-fast, <2s each); no e2e beyond one page smoke if needed

**Target Platform**: Gitea server (Linux/macOS/Windows), all supported DBs

**Project Type**: Web service (Go backend + server-rendered templates)

**Performance Goals**: Export first byte within seconds and a month of org events in <5 min (keyset-paginated streaming, never fully loaded); event write adds one insert (plus chain update when enabled)

**Constraints**: All new behavior inert when `COMPLIANCE=false`; store failures surfaced (logged at error + counted/visible in admin), never silent; at-least-once delivery, ordered per destination; outbound only through egress policy including redirects/DNS; TLS mandatory

**Scale/Scope**: Hundreds of thousands to millions of events; handful of destinations; one org destination per org

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates. The repository's `AGENTS.md` and `docs/guidelines-*.md` act as the governing rules and are applied instead:

| Rule | Status |
|------|--------|
| Backend guidelines (Go, error prefix naming, modern Go, copyright year) | Planned compliance |
| Config via `modules/setting` + `custom/conf/app.example.ini` docs | Planned |
| Migrations numbered in `modelmigration/v29` with test | Planned |
| `make generate-swagger` after API changes; swagger structs in `routers/api/v1/swagger` | Planned |
| Locale strings only in `locale_en-US.json` | Planned |
| Fewest/fastest tests, extend existing | Planned |
| Prior art (GitHub audit-log streaming, GitLab audit event streaming) | Reviewed in research.md |

Result: PASS (re-checked after Phase 1; no violations, Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── audit-api.md
│   └── stream-formats.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/audit.go              # add COMPLIANCE, CHAIN, stream/outbox limits
modules/audit/redact/                 # pure redaction (field list, free text, URL creds) + tests
models/audit/                         # extend Event; new: destination, outbox, hold, checkpoint, chain, query (keyset)
modelmigration/v29/v370.go            # tables, columns (+ test)
models/user/                          # IsServiceAccount flag
services/audit/                       # redact+chain in writeEvent; actor type; change context; hold-aware purge; verify
services/audit/stream/                # outbox worker, HTTPS NDJSON + RFC 5424 renderers, health probe, SSRF policy
services/cron/tasks_extended.go       # hold-aware retention task, probe task
modules/egress/policies.go            # NewAuditStreamPolicy (redirect + DNS safe)
routers/api/v1/admin/audit.go         # admin query/export/destinations/retention/holds/sensitive/verify
routers/api/v1/org/audit.go           # org query/export/destination
routers/api/v1/swagger + modules/structs/audit.go
routers/web/admin/audit*.go, routers/web/org/setting/audit*.go
templates/admin/audit/, templates/org/settings/audit*.tmpl
options/locale/locale_en-US.json
cmd/admin_audit.go                    # `gitea admin audit verify`
tests/integration/audit_*_test.go
```

**Structure Decision**: Single Go project following the existing audit layout (model → service → router), with pure logic (redaction, RFC 5424 rendering, chain hashing) in isolated packages so it is unit-testable without a DB.

## Complexity Tracking

No constitution violations to justify.
