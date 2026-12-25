# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend Gitea's existing audit trail (`models/audit`, `services/audit`, table `audit_event`, UI under `/-/admin/monitor/audit_logs` and org/repo/user settings) into a compliance-grade system behind `[audit] COMPLIANCE = false`. The existing trail already records many events and renders them in the UI; it lacks redaction, outcome/denied events, service-account marking, scoped query/export APIs, a hash chain, durable streaming, admin-editable retention, legal holds and management UI. The approach (details in [research.md](research.md)):

- Add columns to `audit_event` (sequence, org scope, outcome, service-account marker, hash, prev hash) and new tables for chain state, checkpoints, destinations, holds.
- Redact and sanitize centrally in `services/audit` before insert, with the same function applied again on read and stream paths.
- Assign sequence and hash inside the insert transaction against a single chain-state row; failed inserts go to a persistent retry queue with an admin alert.
- Stream with a per-destination durable cursor (outbox) over `audit_event.seq`, delivered by a graceful-shutdown background worker; SSRF control through `modules/egress`.
- Expose REST endpoints (`/api/v1/admin/audit/...`, `/api/v1/orgs/{org}/audit/...`) and web pages (`/-/admin/audit`, `/org/{org}/settings/audit`), all unregistered when the flag is off.

## Technical Context

**Language/Version**: Go (version per `go.mod`), Go templates + Fomantic UI for pages (no new Vue)

**Primary Dependencies**: xorm, chi-based `routers`, `modules/queue`, `modules/egress` (host policy), `modules/secret` (credential encryption), `modules/graceful`, `services/cron`; standard library `crypto/sha256`, `crypto/tls`, `log/syslog` is NOT used (RFC 5424 formatted by hand over `crypto/tls`)

**Storage**: Gitea DB (SQLite, MySQL, PostgreSQL, MSSQL) via a new migration `v28` (next number after 355); admin-editable settings in `system_setting`

**Testing**: `go test` unit tests (models, services), integration tests in `tests/integration` (sqlite), one Playwright e2e for the admin page

**Target Platform**: Linux server, same as Gitea

**Project Type**: Web service (Go backend with server-rendered UI)

**Performance Goals**: first page of a filtered query < 5 s on 10M events; export of 1M events streaming in constant memory; 99% of events delivered < 30 s with a healthy destination

**Constraints**: recording must not block or fail user actions beyond the single insert; streaming off the request path; flag off means no behavior change and no reachable routes; all DB types supported

**Scale/Scope**: ~10M-row table; tens of destinations; one chain per instance

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so no project principles are ratified. The binding rules are therefore `AGENTS.md` and the `docs/guidelines-*.md` and `testing.md` guides. Gates:

| Gate | Status |
|---|---|
| Build on existing structure and conventions (models/services/routers/templates, `gitea.dev/...` imports, `audit_model` aliasing) | Pass |
| Migrations per `docs/development.md` (new `modelmigration/v28/v356.go`, registered in `migrations.go`) | Pass |
| Config options documented in `custom/conf/app.example.ini` | Pass |
| Locale strings only in `locale_en-US.json` | Pass |
| API changes followed by `make generate-swagger`; swagger structs in `modules/structs` | Pass |
| No code for theoretical edge cases; fewest, fastest tests | Pass (tests list in quickstart) |
| Security spec items conflicting with the PRD are resolved in spec Assumptions | Pass |

**Post-design re-check**: Pass. No violations, so Complexity Tracking is empty. One deviation worth noting is the single chain-state row, which serializes audit writes; it is chosen deliberately for a strict chain (see research R3).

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
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
modules/setting/audit.go                  # + COMPLIANCE, CHAIN, MIN_RETENTION_DAYS, stream tunables
modules/egress/policies.go                # + NewAuditStreamPolicy
modules/structs/audit.go                  # API request/response structs (swagger)

modelmigration/v28/v356.go (+ _test)      # columns, new tables
modelmigration/migrations.go              # register 356

models/audit/
├── audit_event.go                        # new columns, keyset search, owner-org filter
├── action.go                             # new actions (audit.*, service_account.*, retention/hold/destination)
├── chain.go                              # chain state, checkpoint, hash computation, validation
├── destination.go                        # stream destination CRUD + cursor/health
├── hold.go                               # legal hold CRUD, purge query honoring holds
└── *_test.go
models/user/user.go                       # IsServiceAccount column

services/audit/
├── event.go                              # writeEvent: redact, sanitize, chain insert, outcome, retry queue
├── redact.go                             # name- and pattern-based redaction, sensitive list
├── sanitize.go                           # control chars, truncation, NDJSON/RFC5424 encoding
├── retry.go                              # persistent retry queue + alert
├── query.go                              # authorized scoped query + export iterator
├── chain.go                              # validate on demand
├── retention.go                          # purge honoring holds, checkpoints, settings
├── stream/                               # worker, https + syslog senders, backoff, health probe
└── *_test.go

services/cron/tasks_extended.go           # retention task under COMPLIANCE, stream health probe
routers/api/v1/admin/audit.go             # site-level API
routers/api/v1/org/audit.go               # org-level API
routers/api/v1/api.go                     # routes (only when COMPLIANCE)
routers/web/admin/audit.go                # admin pages + forms
routers/web/org/setting/audit.go          # org page + destination form
routers/web/web.go                        # routes (only when COMPLIANCE)
routers/api/v1/{admin,org,repo}/..., routers/web/...  # denied-outcome hooks in permission middleware

templates/admin/audit/*.tmpl, templates/org/settings/audit*.tmpl, templates/admin/navbar.tmpl
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/integration/audit_compliance_test.go
tests/e2e/admin-audit.test.ts
```

**Structure Decision**: Extend the existing audit packages in place (no new top-level package) because the trail, UI and cron already live there; only streaming gets a sub-package, since it holds its own goroutines and network code.

## Complexity Tracking

No constitution violations to justify.
