# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing audit trail (`models/audit`, `services/audit`, `[audit]` settings, admin/org/repo/user `audit_logs` pages, `delete_old_audit_events` cron) into a compliance-grade system, all gated by a new `[audit] COMPLIANCE = false` flag. Approach: (1) harden the write path (redaction, fail-closed insert, sequence + hash chain in one transaction, service-account label); (2) add scoped query/NDJSON export services and API endpoints; (3) add durable per-destination delivery cursors with a queue worker delivering NDJSON/HTTPS or RFC 5424/TLS syslog through the existing `modules/egress` policy; (4) replace age-only pruning with a hold- and floor-aware purge that writes chain checkpoints; (5) add verification (service + `gitea admin audit verify` CLI); (6) add admin/org UI and API for management. See [research.md](research.md) for decisions.

## Technical Context

**Language/Version**: Go (version from `go.mod`), TypeScript/Vue only where existing pages need it, Go HTML templates

**Primary Dependencies**: xorm (`models/db`), `modules/queue`, `modules/egress` (outbound policy), `modules/secret` (credential encryption), `services/cron`, chi-based `modules/web`, urfave/cli v3 (`cmd`)

**Storage**: Existing `audit_event` table (extended); new tables `audit_chain_head`, `audit_chain_checkpoint`, `audit_legal_hold`, `audit_retention_policy`, `audit_stream_destination`, `audit_sensitive_field`; DB-agnostic (SQLite, MySQL, PostgreSQL, MSSQL) via a `modelmigration/v29` migration

**Testing**: `go test` unit tests (`models/audit`, `services/audit`, new packages), integration tests in `tests/integration` (extend `admin_audit_test.go`, add org-scope and API tests), `cmd` test for verify command; no e2e unless UI pages are non-trivial

**Target Platform**: Linux/any Gitea server platform; single or multi-instance

**Project Type**: web-service (Go backend + server-rendered templates)

**Performance Goals**: 99.9% of events delivered within 60 s (SC-006); multi-million-row export with constant memory via keyset pagination (SC-008); event write overhead bounded to one extra row lock for sequencing

**Constraints**: Fail-closed write when compliance on (FR-005); append-only API surface (FR-006); no secrets in any output (FR-007/009/010); no behavior change when flag is off (FR-030); bounded memory with durable backlog

**Scale/Scope**: Millions of events; one destination per org, few per site; ~30 FRs across 6 user stories

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The binding rules are the repository's `AGENTS.md` and `docs/guidelines-*.md`, used as the gates:

| Gate | Status |
|------|--------|
| Read-before-code: backend guidelines, testing, development (migrations) | Applied in design |
| Migration only when needed (`modelmigration/`) | Justified: new tables and columns are unavoidable |
| Fewest/fastest tests, extend existing | Plan extends `services/audit`, `admin_audit_test.go` |
| Config documented in `custom/conf/app.example.ini`; locale only `locale_en-US.json` | Planned |
| Swagger regenerated after API changes; `make fmt`/`lint-go`/`lint-templates` | Planned for implementation |
| Prior art (GitHub audit log streaming, GitLab audit event streaming) | Reviewed in research.md |

Result: PASS before and after Phase 1 design. No complexity violations.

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
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/audit.go                 # COMPLIANCE, retention floor/grace, stream tunables
modules/audit/redact/                    # redactor: field names, nesting, credential value shapes (new, pure, unit-testable)
models/audit/                            # Event extensions (Seq, Hash, PrevHash, IsServiceAccount), checkpoint, hold,
                                         #   destination, retention, sensitive-field models; keyset search; hold-aware purge
modelmigration/v29/v370.go               # schema changes (next number after v369)
services/audit/                          # writeEvent (redact→seq→hash→insert, fail-closed), query, export, verify,
                                         #   purge, hold, retention, sensitive-field services
services/audit/stream/                   # cursor-based delivery worker, NDJSON + RFC 5424 formatters, health probe, SSRF-checked dial
services/cron/tasks_extended.go          # replace delete_old_audit_events body; add audit stream health probe task
services/context, routers/common/audit.go  # actor/IP from authenticated identity and trusted-proxy config
routers/api/v1/admin/audit.go            # /admin/audit/*
routers/api/v1/org/audit.go              # /orgs/{org}/audit/*
routers/api/v1/api.go                    # route registration, gated by COMPLIANCE
routers/web/admin/audit.go               # extend existing; settings pages
routers/web/org/setting/audit.go         # extend existing; org destination page
routers/web/shared/audit/                # shared scope-enforcing query helper
routers/web/web.go
cmd/admin_audit.go                       # `gitea admin audit verify`
templates/admin/audit/, templates/org/settings/audit_*.tmpl, options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/, services/audit/*_test.go, models/audit/*_test.go, cmd/admin_audit_test.go
```

**Structure Decision**: Single Go project following Gitea's layered layout (models → services → routers/templates). New logic is placed beside the existing audit code; only the redactor and stream formatter are split into sub-packages to keep them independently testable.

## Complexity Tracking

No constitution violations to justify.
