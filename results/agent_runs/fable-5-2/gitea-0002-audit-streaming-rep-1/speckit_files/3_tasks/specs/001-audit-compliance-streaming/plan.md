# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn Gitea's existing audit trail into a compliance-grade record, behind `[audit] COMPLIANCE = false`.

The existing `audit_event` table, action catalogue and `audit.Record` call sites are extended rather than replaced:

- **Record**: each event additionally stores a stable UUID, the owner of its scope at event time, actor kind, service-account marker and target. Context is limited to keys declared per action and passes three redaction layers (never captured, sensitive names, credential patterns) before storage and again on every output.
- **Integrity**: each event gets a keyed MAC at insert and is sealed into a single ordered chain shortly after. Cleanup records exactly which sequence ranges it removed, so the chain stays verifiable and a deletion cannot pass as cleanup. Validation is available in Admin → Audit, the API and `gitea admin audit verify`.
- **Access**: one query service with a mandatory entitlement (`site` or one organization) derived on the server; request parameters only narrow it. Keyset-paged query and progressive NDJSON export under `/admin/audit/…` and `/orgs/{org}/audit/…`, mirrored in the web interface.
- **Streaming**: the sealed event table is the outbox. A dispatcher delivers batches per destination from a stored cursor to HTTPS (NDJSON) or syslog over TLS (RFC 5424/5425), at-least-once, in order, with back-off, health status and explicit gap notices. Every connection goes through the instance egress policy at connect time; redirects are not followed and responses are not read back.
- **Retention and holds**: retention period set by site admins with a floor defined only in `app.ini`; age-only cleanup that skips events under an active legal hold; holds can be lifted, never deleted.

Decisions and their alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (backend); TypeScript, Go HTML templates and CSS for the web interface

**Primary Dependencies**: chi (routing), XORM and `xorm.io/builder` (database), existing `modules/egress` (outbound policy), `modules/globallock`, `modules/secret`, `modules/graceful`, `services/cron`, Fomantic UI/Tailwind helpers. Go standard library for `crypto/hmac`, `crypto/hkdf`, `crypto/tls`, `net/http`. `github.com/google/uuid` moves from indirect to direct for UUIDv7. No other new dependency.

**Storage**: The instance database through XORM (SQLite, PostgreSQL, MySQL, MSSQL). One migration: new columns on `audit_event` and `user`, new tables `audit_chain_state`, `audit_stream_destination`, `audit_legal_hold`. Policy values in the existing system settings store, operational state in the existing app state store.

**Testing**: Go unit tests next to the code (`go test`), integration tests in `tests/integration`, migration test in `modelmigration/v29`. No new e2e test planned; the screens are server-rendered forms covered by integration tests.

**Target Platform**: Gitea server on Linux, macOS, Windows; single process or several processes sharing one database.

**Project Type**: Web service with server-rendered web interface, REST API and CLI (existing monolith).

**Performance Goals**: First page of a filtered query over 1,000,000 events in under 3 s (SC-004); 99% of events at a healthy destination within 60 s (SC-005); recording adds no outbound I/O and at most one short extra transaction to the request.

**Constraints**: Recording and delivery problems must not block or fail user actions. All four databases supported, so no `FOR UPDATE` reliance and no inserts above 1000 rows per statement. Outbound connections only through the egress policy. With compliance mode off, behavior is unchanged.

**Scale/Scope**: Millions of events per instance, tens of destinations, a handful of holds. About 25 new API routes, 9 web screens, 1 CLI command, ~25 new catalogue actions, review of ~250 existing actions for declared context keys.

No item is left as NEEDS CLARIFICATION; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are the binding repository rules from `AGENTS.md` and `docs/`, which the user's instructions require this feature to follow.

| Gate | Source | Status before research | Status after design |
|---|---|---|---|
| Read the area guides before designing | `AGENTS.md` | Pass — backend, development and testing guides read; the frontend guide is to be read before template/TS work | Pass |
| Check GitHub and GitLab prior art | `AGENTS.md` | Pass — see research, "Prior art" | Pass |
| Dependency direction `cmd → routers → services → models → modules` | `guidelines-backend.md` | Pass | Pass — streaming lives in `services/audit/stream` and imports `services/audit`, not the reverse |
| Avoid migrations unless the alternative is a workaround | `development.md` | Justified — see Complexity Tracking | Justified |
| Read-then-write guarded by conditional update or lock | `guidelines-backend.md` | Pass | Pass — chain head and stream cursors use both |
| Paginated queries have a unique tiebreaker | `guidelines-backend.md` | Pass | Pass — ordered by `id` |
| API: structs in `modules/structs`, Swagger, `page`/`limit`, `X-Total-Count`, method/status conventions | `guidelines-backend.md` | Pass | Pass — see [contracts/api.md](contracts/api.md) |
| New settings documented in `app.example.ini` and the docs repository | `development.md` | Pass — planned | Pass |
| No code for theoretical edge cases | `AGENTS.md` | Pass | Pass — `SECRET_KEY` rotation tooling and provider-specific envelopes left out and noted |
| Only `locale_en-US.json` edited | `AGENTS.md` | Pass | Pass |
| Fewest, fastest tests; unit first | `AGENTS.md`, `testing.md` | Pass | Pass — see research R18 |
| `go.mod` changes justified | `guidelines-backend.md` | Pass | Pass — one indirect dependency becomes direct |

No unjustified violation. Gate result: **PASS**.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── event-format.md
│   └── config-cli-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/setting/
└── audit.go                       # + COMPLIANCE, MIN_RETENTION_DAYS, compliance defaults and validation

custom/conf/app.example.ini        # + [audit] keys, cron note

models/audit/
├── action.go                      # catalogue: declared context keys, target descriptor, new actions
├── audit_event.go                 # new columns, search options (entitlement, time, target, keyset), cleanup with holds
├── chain.go                       # chain state, sealing queries, ordered iteration for verification
├── stream_destination.go          # destination model, cursor and health updates
└── legal_hold.go                  # hold model, active-hold condition builder

models/user/user.go                # + IsServiceAccount

modelmigration/
├── migrations.go                  # register migration
└── v29/v370.go (+ _test.go)       # columns and tables (number = next free at implementation time)

services/audit/
├── event.go                       # enrich (uuid, owner, actor kind, target), declared-key filter, failure counter
├── redact.go                      # baseline list, name matching, credential patterns, URL sanitizer, truncation
├── integrity.go                   # key derivation, canonical encoding, MAC, seal, verify
├── serialize.go                   # event JSON, NDJSON writer, RFC 5424 message
├── query.go                       # entitlement, filter validation, keyset paging, export
├── retention.go                   # effective retention, cleanup with prune record and stream gaps
├── hold.go                        # place, lift, list
├── policy.go                      # retention and sensitive-field settings, service-account flag
├── notifier.go                    # + transfer-out event
└── stream/
    ├── destination.go             # validation, create/update/enable/remove, credential handling
    ├── dispatcher.go              # tick/notify loop, per-destination lock, back-off, cursor, gap notice, health
    ├── sender_https.go            # NDJSON POST through the egress transport
    ├── sender_syslog.go           # TLS dial through the egress dialer, octet-counted frames
    └── failure.go                 # error classification and admin/org category mapping

services/cron/tasks_extended.go    # cleanup task uses services/audit retention in compliance mode
services/org/org.go                # remove the organization's destination on deletion

modules/structs/audit.go           # API request and response types

routers/api/v1/
├── api.go                         # route groups, compliance gate, token scopes
├── admin/audit.go                 # events, export, streams, retention, holds, sensitive fields, service accounts, integrity, health
├── org/audit.go                   # events, export, stream
└── swagger/                       # option and response registration

routers/web/
├── web.go                         # route groups, compliance gate
├── admin/audit_compliance.go      # Admin → Audit screens
├── org/setting/audit_compliance.go# Org → Audit screens
└── shared/audit/                  # shared filter parsing and export for the new screens

templates/
├── admin/audit/                   # events, streams, retention, redaction, service_accounts, integrity, health
├── admin/navbar.tmpl              # Audit section
├── org/settings/audit/            # events, stream
├── org/settings/navbar.tmpl       # Audit entry
└── shared/audit/                  # event table and filter form for the new screens

options/locale/locale_en-US.json   # new strings
templates/swagger/v1_json.tmpl     # regenerated

cmd/admin_audit.go                 # gitea admin audit verify
cmd/admin.go                       # register subcommand
cmd/web.go                         # start the dispatcher

tests/integration/
├── admin_audit_test.go            # extended
└── audit_compliance_test.go       # authorization matrix, export, streaming, policy refusal, retention and holds
```

**Structure Decision**: The feature stays inside the existing monolith layout. Models and catalogue in `models/audit`, business logic in `services/audit`, outbound delivery isolated in the new sub-package `services/audit/stream` so that the many packages importing `services/audit` for `Record` do not pull in network code and no import cycle arises. Routers follow the existing split (`routers/api/v1/{admin,org}`, `routers/web/{admin,org/setting,shared/audit}`). Existing audit pages and their routes are left untouched.

## Design overview

### Recording path

1. `audit.Record` resolves actor, impersonator, origin and address as today.
2. Context keys not declared for the action are dropped and logged; URLs are sanitized; name and pattern redaction and truncation run; the message is rendered from the redacted values.
3. The event gets its UUID, owner, actor kind, service-account marker and target. In compliance mode the MAC is computed.
4. The row is inserted in the caller's context. On failure the in-process failure counter is incremented.
5. If the caller is not inside a transaction, pending events are sealed inline; the dispatcher is notified either way.

### Background work

One dispatcher goroutine per process, started from `cmd/web.go` under the graceful manager, only in compliance mode. Each tick: flush the failure counter, seal pending events, then deliver for each due destination under its own try-lock. The daily cron task runs the cleanup.

### Authorization

| Surface | Gate | Entitlement passed to the query service |
|---|---|---|
| API `/admin/audit/…`, web `/-/admin/audit/…` | site admin | `site` |
| API `/orgs/{org}/audit/…`, web `/org/{org}/settings/audit/…` | owner of `{org}` | `org:<id of {org}>` |

Org surfaces expose events and the organization's own destination only. A filter that names a scope outside the entitlement is refused with 403.

### User story coverage

| Story | Main components |
|---|---|
| US1 Record | `services/audit/{event,redact}.go`, catalogue, `user.is_service_account` |
| US2 Query and export | `services/audit/query.go`, API and web routers, `serialize.go` |
| US3 Site streaming | `services/audit/stream`, `modules/egress` |
| US4 Integrity | `services/audit/integrity.go`, `models/audit/chain.go`, CLI |
| US5 Retention and holds | `services/audit/{retention,hold,policy}.go`, cron |
| US6 Org streaming | `services/audit/stream` with `owner_id`, org routers, coarse failure categories |

### Rollout

- Migration is additive; existing rows get empty new columns and are reported as not covered by the chain.
- `COMPLIANCE = false` by default; with it off no new code path runs except writing the additional attribution columns.
- `app.example.ini` documents the two new keys; a companion change to the configuration cheat sheet in the documentation repository is required by `docs/development.md`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Database migration (guideline: avoid unless the alternative is a workaround) | Owner at event time, target, service-account marker and chain position must be filterable and immutable per event; destinations with cursors and legal holds need durable, queryable state | Storing these in the JSON metadata or in app state is not indexable, cannot be enforced in queries (scope isolation, hold exclusion), and would not meet the one-million-event query goal |
| Sealing decoupled from insert (two-step write) | Events may be inserted inside the caller's transaction; a single ordered chain is required across processes | Chaining inside the insert holds the chain head lock until the caller commits, which serializes unrelated requests and can deadlock them — recording would then fail user actions |
