# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-compliance-streaming/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an off-by-default **compliance mode** to Gitea's existing audit trail. When `[audit] COMPLIANCE_MODE` is on, every recorded event is redacted before storage, attributed to an owner so organization owners see exactly their organization's slice, sealed into a SHA-256 hash chain, queryable and exportable through the web UI and a new REST API, forwarded to site and organization stream destinations (HTTPS/NDJSON or TLS syslog) under the instance's outbound network policy, and kept for a site-admin-defined retention period with legal holds and a verifiable, recorded cleanup.

Technical approach, from [research.md](research.md):

- **Extend, don't duplicate**: new columns on `audit_event`; the existing recorder (`services/audit`) gains redaction, owner/target attribution and a unique id. One store, one query function that requires a server-computed slice.
- **Asynchronous sealing**: events are inserted unsealed and sealed in order by a sealer guarded by a conditional update on a single chain-state row, so recording never holds a lock inside the caller's transaction.
- **Cursor-based streaming**: a destination's backlog is "sealed events after its cursor"; no second queue. Delivery reuses `modules/egress` for save-time and dial-time checks, never follows redirects and never stores remote content.
- **Retention that cannot erase quietly**: file-only minimum, 7-day wait on reductions, criteria-free oldest-first cleanup that records itself and a gap table bound to the chain by a digest.
- **Verification** by CLI and by a background run from the admin area.

## Technical Context

**Language/Version**: Go 1.27 (backend); TypeScript, CSS and Go HTML templates (frontend, existing toolchain: Vite, Fomantic UI, Tailwind `tw-*` utilities)

**Primary Dependencies**: chi (routing), XORM + `xorm.io/builder` (database), `modules/egress` and `modules/egress/policy` (outbound policy), `modules/secret` (credential encryption), `modules/globallock`, `models/system` (app state, notices), `services/cron`, `urfave/cli/v3` (commands), Go standard library `crypto/sha256`, `crypto/tls`, `net/http`. **No new Go module dependencies.**

**Storage**: The instance database through XORM (SQLite, PostgreSQL, MySQL, MSSQL). Extended table `audit_event`; new tables `audit_chain_state`, `audit_chain_gap`, `audit_stream_destination`, `audit_legal_hold`; new column `user.is_service_account`; four `app_state` keys. One migration, number 370 in `modelmigration/v29`.

**Testing**: Go unit tests next to the code (`go test`, testify, `unittest` fixtures); integration tests in `tests/integration/` (`make test-integration`); migration test (`make test-migration`); Playwright e2e only where a UI flow cannot be covered by an integration test.

**Target Platform**: Gitea server (single binary; Linux, macOS, Windows), single-process and multi-process/clustered deployments, plus `gitea` CLI processes writing to the same database.

**Project Type**: Web service with server-rendered UI, REST API and CLI (existing monolith).

**Performance Goals**: SC-006 — 99% of events delivered within 60 s on a healthy destination; SC-009 — a known event found with filters in under a minute on 10 million events; SC-010 — no user-noticeable delay added to recorded actions, also while a destination is down; SC-007 — full, ordered catch-up after a 24 h outage.

**Constraints**: Dependency direction `cmd → routers → services → models → modules`; behaviour unchanged with compliance mode off (FR-001); recording must never block or fail the recorded action; no remote content stored or shown; credentials write-only; works on all four databases (no `FOR UPDATE` reliance, no TEXT columns in struct conditions on MSSQL, inserts ≤ 1000 rows); pagination with an `id` tiebreaker.

**Scale/Scope**: Up to 10 million events; one site destination plus one per organization; 173 existing actions to review plus about 25 new ones; about 20 API operations, 9 new web pages/forms, 2 CLI commands, 1 migration.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no principles are ratified, so there are no constitution gates to evaluate (research R21). Nobody was available to ratify one and inventing principles is outside this step. The repository's binding rules — `AGENTS.md` and the guides in `docs/` — are used as the gates instead.

| Gate (source) | Pre-research | Post-design | Notes |
|---------------|--------------|-------------|-------|
| Verify, don't assume (`AGENTS.md`) | PASS | PASS | Baseline in research.md was read from the code; unverified points are marked **Confirm** |
| Check prior art in GitHub and GitLab (`AGENTS.md`) | PASS | PASS | research R20 |
| Package layout and dependency direction (`guidelines-backend.md`) | PASS | PASS | models → `models/audit`; logic → `services/audit`; settings → `modules/setting`; handlers → `routers` |
| Migrations only when needed, via `SyncWithOptions(IgnoreDrop…)`, indexes declared on models (`development.md`, `guidelines-backend.md`) | PASS | PASS | One migration; small state kept in `app_state` to avoid extra tables |
| Read-then-write guarded by conditional `UPDATE` or lock (`guidelines-backend.md`) | PASS | PASS | Chain head and destination cursor use conditional updates |
| API rules: structs in `modules/structs`, swagger, methods/status codes, pagination with `X-Total-Count`, GitHub compatibility (`guidelines-backend.md`) | PASS | PASS with one noted deviation | `POST …/verify` returns 202 and `POST …/holds/{id}/lift` returns 200: both are actions, not object creation (see Complexity Tracking) |
| New config options documented in `app.example.ini` + docs repository (`development.md`) | PASS | PASS | contracts/configuration-and-surfaces.md |
| No code for theoretical edge cases (`AGENTS.md`) | PASS | PASS | Only the spec's listed edge cases are handled |
| Fewest, fastest tests; unit first; integration < 2 s (`AGENTS.md`, `testing.md`) | PASS | PASS | Test plan below |
| Templates: logic in Go, struct data, `tw-*` utilities (`guidelines-backend.md`, `guidelines-frontend.md`) | PASS | PASS | Pages reuse the existing admin/org settings layouts and the shared audit list template |
| Locale: only `locale_en-US.json` (`AGENTS.md`) | PASS | PASS | |
| No new dependencies without justification (`guidelines-backend.md`) | PASS | PASS | None added |

No unjustified violations. No unresolved NEEDS CLARIFICATION.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── event-format.md
│   ├── rest-api.md
│   └── configuration-and-surfaces.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/setting/
└── audit.go                         # + COMPLIANCE_MODE, COMPLIANCE_MIN_RETENTION_DAYS, startup guard
custom/conf/app.example.ini          # + the two options, cron note

modelmigration/
├── migrations.go                    # + migration 370
└── v29/v370.go (+ _test.go)         # audit_event columns, new tables, user.is_service_account

models/audit/
├── audit_event.go                   # new columns, export shape, Slice + extended search options
├── action.go                        # new actions, renamed placeholders
├── chain.go                         # chain state, seal batch, gap table, digest
├── stream_destination.go            # destination model, cursor/health updates
├── legal_hold.go                    # holds, hold condition builder
└── cleanup.go                       # criteria-free batch removal (replaces DeleteOldEvents in compliance mode)
models/user/user.go                  # + IsServiceAccount

services/audit/
├── event.go                         # uuid, owner, target, service-account label, redaction, failure surfacing
├── refs.go, scoped.go               # owner resolution
├── redact.go                        # name and value-shape redaction, truncation
├── sensitive_fields.go              # baseline + custom list
├── access.go                        # Slice from verified permissions, narrowing rules
├── chain.go                         # sealer (trigger + sweep), canonical form, hashing
├── verify.go                        # verifier and result
├── retention.go                     # policy, minimum, pending reduction, cleanup run + cleanup event
├── hold.go                          # place / lift
├── format.go                        # NDJSON and RFC 5424 encoders (extends export.go)
├── compliance.go                    # startup transition recording, service init
└── stream/
    ├── destination.go               # validate, save, retire, delete (records events)
    ├── deliver.go                   # loop, batching, backoff, cursor advance
    ├── transport.go                 # HTTPS client and TLS syslog dialer on the egress policy
    └── health.go                    # probe, failure categories, notices

services/cron/tasks_extended.go      # cleanup task uses the retention service in compliance mode
services/org/…, services/user/…      # remove destination with its organization; record flag changes
routers/init.go                      # start sealer and delivery loop

routers/web/
├── shared/audit/audit.go            # filters (time, target, scope, service account), slice-aware view, export
├── admin/audit.go                   # + stream, retention, holds, sensitive fields, verify, actions pages
├── admin/users.go                   # service-account checkbox
├── org/setting/audit.go             # slice view, export, org destination
└── web.go                           # routes
routers/api/v1/
├── admin/audit.go                   # admin audit-log endpoints
├── org/audit.go                     # org audit-log endpoints
├── admin/user.go                    # service_account in EditUser
├── swagger/                         # options and responses
└── api.go                           # routes and middleware
modules/structs/audit.go             # API request/response structs
services/convert/audit.go            # model → API struct
services/forms/                      # web forms

cmd/admin_audit.go                   # `gitea admin audit verify|actions`

templates/
├── shared/audit/list.tmpl           # new filters and columns
├── admin/audit/{stream,retention,holds,sensitive_fields,verify,actions}.tmpl
├── admin/navbar.tmpl, admin/user/edit.tmpl
└── org/settings/{audit_logs,audit_stream,navbar}.tmpl
options/locale/locale_en-US.json     # new strings
templates/swagger/v1_json.tmpl       # generated

tests/integration/
├── admin_audit_test.go              # extended
└── audit_compliance_test.go         # access matrix, API, retention, holds, streaming
```

**Structure Decision**: The existing Gitea monolith layout is kept. Everything audit-specific stays in the two packages that already own the feature — `models/audit` (persistence) and `services/audit` (logic) — with one new subpackage, `services/audit/stream`, because delivery has its own lifecycle and outbound dependencies. Routers only translate requests; the permission-derived slice is produced in `services/audit/access.go` and consumed by the single query path.

## Design Overview

Details are in the Phase 0/1 artifacts; this section fixes the order and the cross-cutting rules for task generation.

### Build order

1. **Foundation** — settings and startup guard; migration and models; `Slice`-mandatory query; uuid, owner, target and service-account label in the recorder; compliance transition events. *(FR-001–FR-003, FR-022)*
2. **US2 Completeness and redaction** — redaction and truncation in `writeEvent`; rename metadata keys that collide with the sensitive list; never-capture review of all call sites; catalogue inventory and missing actions with old/new values; sensitive-field list management; service-account flag; recording-failure surfacing. *(FR-004–FR-015)*
3. **US1 Query and export** — filters, slice enforcement, organization slice view, web and API listing, keyset export for both areas, export recording. *(FR-016–FR-021, FR-053–FR-055)*
4. **US6 Chain** — sealer, canonical form, integrity values in exports; verifier, CLI and background run. Placed before streaming because streaming delivers sealed events only. *(FR-031–FR-035)*
5. **US3 Site streaming** — destination model and management, HTTPS and syslog transports on the egress policy, delivery loop, backoff, health, notices. *(FR-036–FR-052)*
6. **US4 Organization streaming** — organization destination surfaces and slice delivery; removal with the organization. Shares all safeguards from step 5; it must not ship without them.
7. **US5 Retention and holds** — policy with minimum and waiting period, holds, criteria-free cleanup with gap table and cleanup event, lost-to-retention accounting. *(FR-023–FR-030, FR-033, FR-045)*
8. **Docs and polish** — `app.example.ini`, catalogue page/command, companion documentation change, swagger.

### Cross-cutting security rules

These come straight from the spec's goals and are the things the security review will check; each maps to tests below.

- **Scope**: every read path (list, export, API, stream query) goes through one function whose `Slice` argument is built only from server-side permission checks. Client scope values are `AND`-ed; out-of-authorization scope requests are refused.
- **Confidentiality**: redaction runs before insert, so storage, export and stream can only ever see redacted content. Secrets are passed as presence markers. Destination credentials are encrypted, write-only and absent from events, logs and status.
- **Completeness**: no setting, flag or account attribute is consulted to decide *whether* to record.
- **Integrity**: no update or single-event delete path exists; the chain is unconditional in compliance mode; cleanup takes no criteria and records itself.
- **Outbound**: one policy (`[security]` egress settings) for all destinations, checked on save and on every dial; TLS verification always on; redirects never followed; only failure categories are kept.
- **Availability**: recording, sealing and delivery are decoupled; a failing destination or sealer never delays the recorded action.

### Test plan

| Level | Covers |
|-------|--------|
| Unit, `services/audit` | redaction table (listed, nested, case/separator variants, contains-match, URL userinfo, PEM, bearer values, JWT, live token vs commit id), truncation after redaction, no message placeholder collides with the sensitive list, canonical form and hash stability, NDJSON and syslog encoding with line breaks/quotes/control characters, slice narrowing and refusal rules, retention policy transitions, hold matching |
| Unit, `models/audit` | sealing order and conditional update under concurrent sealers, gap merge and digest, cleanup removes only expired un-held rows, search conditions always include the slice |
| Unit, `services/audit` verifier | intact; altered; missing; inserted/reordered; unsealed; recorded cleanup accepted; gap-table tampering detected; compliance off period reported |
| Unit, `services/audit/stream` | delivery order, batch limits, backoff and cursor on failure, catch-up, retiring destination, no redirect following, policy denial at save and at dial (loopback/private/link-local with default policy, re-resolving name via a stub resolver), failure category mapping, credential never in status or events |
| Unit, `modules/setting` | new options, startup guard |
| Migration | 370 on all databases |
| Integration | access matrix for web and API (site admin, org owner, other org's owner, member, anonymous, public-only token, token without the scope category) across list/export/stream/retention/holds/sensitive-fields/verify; export NDJSON and its audit event; retention minimum/pending/cancel; hold place/lift; service-account flag |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Two deliberate deviations from repository conventions are recorded here so reviewers do not have to rediscover them:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `POST /admin/audit-log/verify` returns 202 and `POST /admin/audit-log/holds/{id}/lift` returns 200, not 201 | Both trigger an action on an existing resource; nothing is created to return | Verification on 10M events outlasts a request, so a synchronous 201 with the result is not possible; modelling "lift" as `PATCH` would suggest holds are editable, which FR-027 rules out |
| Metadata keys of some existing actions are renamed (for example `token` → `name`) even with compliance mode off | FR-011 requires contains-matching on names; keys that hold *names* of tokens, secrets and keys would otherwise be redacted to `***` | Per-key exemptions would reintroduce a way to switch redaction off for a field; keeping two key sets by mode would make the format unstable (FR-052) |

## Open Points for Confirmation

Decided here so work can proceed; none blocks implementation.

1. No constitution is ratified; repository rules were used as gates (research R21).
2. Unkeyed SHA-256 chain so auditors can recompute it; a keyed variant was considered and left out (R6).
3. The destination credential is used for HTTPS only, not for syslog (R13).
4. Renamed metadata keys in existing actions (R10).
5. The privileged-action inventory per subsystem needs the security reviewer's sign-off (R15).
6. SC-011 and SC-012 (security review closure, pilot partners) are release criteria, not implementation tasks.
