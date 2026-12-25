# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the existing audit trail (`models/audit`, `services/audit`) into a compliance-grade system behind `[audit] COMPLIANCE`, off by default. The existing `audit_event` table is extended, not replaced: each event gains a stable identifier, an actor kind, a service-account marker, the owner of its target at event time, and an integrity value. Recording goes through one pipeline that redacts once before storage, serialises writes on a single state row so that row order is commit order, and links each event to its predecessor with SHA-256. On top of that store sit: a query and NDJSON export API for site admins and organization owners whose slice is fixed by the route, cursor-based at-least-once streaming to an HTTPS or syslog-over-TLS destination per instance and per organization under the instance's existing egress policy, an administrable retention age with a deployment-configured floor and legal holds, verification from the admin pages, the API and `gitea admin audit verify`, and server-rendered management pages. Service accounts are the existing bot user type: always recorded, marked, and filterable by readers.

Design decisions and their rationale are in [research.md](research.md) (D1–D20); entities in [data-model.md](data-model.md); external interfaces in [contracts/](contracts/); validation in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Go 1.27 (backend, `go.mod`); TypeScript and Go HTML templates (frontend, existing toolchain)

**Primary Dependencies**: chi router and the project's `web` wrapper, XORM with `xorm.io/builder`, `modules/egress` (outbound policy), `modules/secret` (credential encryption), `modules/globallock`, `modules/graceful`, `services/cron`, `prometheus/client_golang` (already direct). Standard library `crypto/sha256`, `crypto/hmac`, `crypto/tls`, `net/http`. No new dependency.

**Storage**: The instance database through XORM (SQLite, MySQL, PostgreSQL, MSSQL). One migration (370): new columns and two indexes on `audit_event`; new tables `audit_chain_state`, `audit_chain_purge`, `audit_stream_destination`, `audit_legal_hold`, `audit_setting`.

**Testing**: Go unit tests next to the code (`go test`), integration tests in `tests/integration` (`make test-integration#TestName`), migration test in `modelmigration/v29`. No new e2e test: the pages are plain forms over logic covered by integration tests.

**Target Platform**: Self-hosted Gitea server on Linux, macOS and Windows; single process or several processes sharing one database.

**Project Type**: Web service with server-rendered pages, REST API and admin command line (existing monolith).

**Performance Goals**: SC-005: 99% of events at a healthy destination within 60 s. SC-008: first page of an actor-and-week query in under 3 s at ten million events. Recording adds one row update and one hash per privileged action.

**Constraints**: With compliance mode off, no behavioural or measurable performance change (SC-010). Works on all four databases without `FOR UPDATE`. Every outbound connection goes through the egress policy at dial time; no redirects; TLS verification cannot be disabled. Recording never fails the action it records. No interface mutates a stored event.

**Scale/Scope**: Up to ten million stored events; one instance destination and one per organization; a handful of active holds. About 10 new API route groups, 6 pages, 5 tables, about 20 new actions, plus a call-site review of the 173 existing actions for secrets and old/new context.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: no principles have been ratified, so it defines no gates. The binding project rules are `AGENTS.md` and the guides under `docs/`; they are used as the gates.

| Gate (source) | Pre-research | Post-design |
|---------------|--------------|-------------|
| Dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`) | Pass | Pass: models hold tables and conditions, `services/audit` holds redaction, chain, stream, retention; routers only bind and authorize |
| Schema changes through a numbered migration, indexes also declared on the model (`docs/guidelines-backend.md`) | Pass | Pass: migration 370, model structs carry the same tags |
| Portable SQL: no `FOR UPDATE`, unique tiebreaker in paginated queries | Pass | Pass: serialisation by a row update (D6); order is `timestamp_unix, id` |
| `go.mod` changes must be justified | Pass | Pass: none |
| API modelled on GitHub where possible; swagger regenerated | Pass | Pass with a noted deviation: paths are fixed by FR-019 (`/admin/audit/…`, `/orgs/{org}/audit/…`); paging follows Gitea's `page`/`limit` |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | Pass | Pass: research.md §2 |
| No code for theoretical edge cases (`AGENTS.md`) | Pass | Pass: each mechanism maps to a requirement or a listed edge case; see Complexity Tracking for the two heaviest |
| Fewest, fastest tests; extend existing ones; unit where isolated (`AGENTS.md`, `docs/testing.md`) | Pass | Pass: pure logic unit-tested; integration tests grouped in one file with subtests, collector via `httptest` |
| Config options documented in `custom/conf/app.example.ini` (`docs/development.md`) | Pass | Pass: three new keys |
| Only `locale_en-US.json` edited | Pass | Pass |
| Templates: `tw-*` utilities, logic in Go (`docs/guidelines-frontend.md`, `guidelines-backend.md`) | Pass | Pass: handlers prepare typed view data |

No violations. The gate result is unchanged after Phase 1.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file
├── research.md          # Phase 0: decisions D1–D20
├── data-model.md        # Phase 1: tables, rules, new actions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md      # Routes, authorization, payloads
│   ├── event-format.md  # Event object, NDJSON, syslog, integrity value
│   └── config-cli-web.md # app.ini keys, CLI, pages, metrics
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/setting/
└── audit.go                     # COMPLIANCE, RETENTION_MIN_DAYS, INTEGRITY_CHAIN (+ audit_test.go)

models/audit/
├── audit_event.go               # new columns, search options (time, target, kind, owner), purge query
├── action.go                    # new actions
├── chain.go                     # audit_chain_state, audit_chain_purge
├── stream.go                    # audit_stream_destination
├── hold.go                      # audit_legal_hold and its coverage condition
└── setting.go                   # audit_setting

modelmigration/v29/
└── v370.go                      # (+ v370_test.go); registered in modelmigration/migrations.go

services/audit/
├── event.go                     # writeEvent pipeline: kind, owner, redact, serialise, chain, insert
├── redact.go                    # name-based and value-pattern redaction, size cap
├── wire.go                      # event object, JSON line, canonical form, RFC 5424 message
├── chain.go                     # append, seal, verify
├── query.go                     # filter parsing and scope resolution shared by API and pages
├── export.go                    # NDJSON streaming export (existing file extended)
├── retention.go                 # retention setting, holds, purge with markers
├── stream.go                    # destination management, validation, change notification
├── stream_forwarder.go          # cursor loop, backoff, probe
├── stream_transport.go          # HTTPS and syslog-TLS senders, failure categories
└── metrics.go                   # Prometheus collectors

services/cron/tasks_extended.go  # cleanup uses services/audit retention in compliance mode
modules/egress/policies.go       # reused as is (NewSecurityPolicy)

routers/api/v1/
├── api.go                       # route registration and compliance gate
├── admin/audit.go               # /admin/audit/*
└── org/audit.go                 # /orgs/{org}/audit/*
modules/structs/audit.go         # API request and response types
routers/api/v1/swagger/          # response and option registrations

routers/web/
├── web.go                       # route registration
├── shared/audit/audit.go        # list filters extended
├── admin/audit.go               # stream, retention, holds, redaction, integrity pages
└── org/setting/audit.go         # organization stream page, owner slice

templates/
├── admin/audit/                 # stream.tmpl, retention.tmpl, sensitive_fields.tmpl, integrity.tmpl
├── admin/navbar.tmpl            # Audit group
├── org/settings/                # audit_stream.tmpl, navbar.tmpl
└── shared/audit/                # list filters, destination form partial

cmd/admin_audit.go               # gitea admin audit verify
routers/init.go                  # start the forwarder
options/locale/locale_en-US.json
custom/conf/app.example.ini
templates/swagger/               # generated

tests/integration/
└── audit_compliance_test.go     # authorization and scope, stream, retention, verify, catalogue
```

**Structure Decision**: The feature extends the existing `audit` packages at each layer of the monolith (`modules/setting` → `models/audit` → `services/audit` → `routers` → `cmd`), following the dependency direction of `docs/guidelines-backend.md`. No new top-level package is introduced; all business logic lands in `services/audit`, which is the only caller of the new model functions.

## Implementation phases

Order follows the priorities of the specification; each phase is independently testable. `/speckit-tasks` breaks these down.

1. **Foundation**: settings and startup validation (D1); migration and models; compliance gate helpers for API and web.
2. **Record (US1, P1)**: `writeEvent` pipeline with actor kind, service marker, owner, event id (D3, D4, D15); redaction (D5); serialised recording (D6); wire format. Review of existing `audit.Record` call sites for secrets and old/new context; completeness catalogue and missing actions (D20).
3. **Query and export (US2, P1)**: search options, scope resolution, API routes and scopes (D16), export with export event, page filters (D17).
4. **Integrity (US5, P2)**: chain append, seal, purge markers, resume events, verification in service, API, page and CLI (D7, D8, D19). Placed before retention because the purge must write markers.
5. **Retention and holds (US4, P2)**: retention setting with floor, holds, purge condition, purge and gap events, cron integration (D14).
6. **Instance stream (US3, P2)**: destination model and validation, policy (D11), transports (D10), forwarder (D9), health and probe (D12), change notification (D13).
7. **Organization stream (US6, P3)**: organization routes and page, reduced health view, site-admin listing and disable.
8. **Service-account filter (US7, P3)**: `actor_kind=human|service` in API and pages, filter notice; verification that type changes are admin-only and recorded.
9. **Operations**: metrics and overview figures (D18), `app.example.ini`, locale strings, swagger, lint.

## Risks

| Risk | Mitigation |
|------|------------|
| `audit.Record` called inside a long caller transaction holds the chain row and can deadlock (D6) | List call sites inside `db.WithTx` during phase 2 and move them after the commit; integration test with concurrent recorders |
| Call-site review for FR-003 and FR-007 is broad (173 actions) | Corpus test (SC-002) and catalogue test (SC-001) fail the build on a missed site |
| `SECRET_KEY` rotation invalidates seals and stored credentials (D7) | Verification reports a distinct `seal` failure; destination credentials must be re-entered, as for webhooks |
| Syslog has no acknowledgement (D10) | Documented limitation; HTTPS recommended in the on-page help |
| Unfiltered totals on ten million rows are slow | SC-008 concerns a filtered first page, served by the new composite index |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two mechanisms go beyond the simplest reading of the specification and are recorded here for reviewers:

| Mechanism | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Sealed purge markers and a sealed chain head (D7, D8) | FR-038 requires verification to tell a sanctioned purge from a removal, and holds make purges non-contiguous | An unsealed "chain starts at event N" value can be rewritten by whoever deleted the events |
| Cleanup waits, up to 24 h, for the latest retention or hold change to reach the instance destination (D14) | The "shortening retention" edge case requires the change to be streamed before the cleanup it enables | Ordering inside one transaction only proves the change is stored, not that the external copy has it |
