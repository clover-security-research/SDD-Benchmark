# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-log-streaming` (directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-audit-log-streaming/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn Gitea's existing audit record into a compliance-grade system: fail-closed recording, a complete scoped query and export, streaming to one site and one organization destination, retention with legal holds and purge records, redaction of sensitive fields, an optional hash chain with on-demand verification, and service-account flags. The feature is gated by a new `[audit] COMPLIANCE_ENABLED` setting, default off.

The approach extends what exists. `models/audit` already has the event table, action catalog, actor and impersonator fields, origin and IP capture, paginated listings and an NDJSON export, and `services/cron` already runs a retention cleanup. The plan adds: a transactional recording path that returns errors; commit-ordered sequence numbers from a single-row head table; a hash over each stored event; per-owner stream cursors driven by a cron job; redaction before storage; and an `organization_id` column for org scoping. All decisions and their alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), HTML templates, and TypeScript only where an existing page needs client behavior.

**Primary Dependencies**: Existing Gitea packages only: `models/db` (XORM, `WithTx`), `modules/egress` (`NewWebhookPolicy`), `modules/secret` (`EncryptSecret`), `services/cron`, `services/notify`, `modules/reqctx`. No new Go modules. The Go standard library covers SHA-256 and TLS, and RFC 5424 framing is written by hand (decision 7).

**Storage**: Database (SQLite by default; MySQL, PostgreSQL and MSSQL are supported). Seven table changes: columns on `audit_event`, and new tables for chain head, stream destinations, legal holds, purge records, sensitive fields and service accounts. Runtime settings use the existing `system` settings store.

**Testing**: `go test` unit tests next to the code, integration tests with `models/unittest` fixtures on SQLite, migration tests (`make test-migration`), Vitest only if TypeScript changes, and Playwright end-to-end tests (`GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`).

**Target Platform**: Gitea server on Linux (primary), with the same behavior on other supported platforms. Web UI and REST API.

**Project Type**: Web service (Gitea): server-rendered web UI plus REST API.

**Performance Goals**: 95% of events delivered within 60 seconds under normal conditions (FR-019). Stream batches of up to 500 events, or 5 seconds of accumulation. Health probe every 5 minutes. A month of one organization's events exported within 10 minutes (SC-009). Status reflects a failed destination within 5 minutes (SC-008).

**Constraints**:
- Fail-closed: a privileged action is refused when its event cannot be stored, when compliance recording is on (FR-007).
- Secrets never stored, shown or streamed (FR-008 to FR-010, SC-002).
- TLS only for streams (FR-023). Addresses pass the outbound egress policy at save time and at each delivery (FR-025).
- Credentials are encrypted at rest and write-only (FR-024).
- Events are never edited or removed except by retention, and retention never removes events under an active hold (FR-016, FR-029).
- Compliance surfaces are unavailable when the operator has not enabled them (FR-038).
- `audit_event` grows without bound between retention cleanups, so queries need indexes on `(organization_id, timestamp_unix)` and the unique `sequence`.

**Scale/Scope**: Existing audit call sites: 193 `audit.Record*` calls in 91 files. The feature adds about 12 new routes under `/api/v1/admin/audit` and `/api/v1/orgs/{org}/audit`, and about 8 new web pages or tabs. Event catalog changes: one new action (`user:authentication:fail:password`). Each privileged call site inside a transaction is migrated (see Phase 2 scope).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are placeholders. No constitutional gate can be checked, so this section evaluates against the repository rules in `AGENTS.md` and `docs/`, which are the binding rules here.

| Rule source | Check | Status |
|---|---|---|
| `AGENTS.md`: verify before claiming | Every gap in research.md §2 was checked against the code (G1 to G12) | PASS |
| `AGENTS.md`: prior art in GitHub and GitLab | research.md §13 | PASS (GitHub and GitLab sources cited; `gh` is not installed here, so the GitHub search was web-only) |
| `AGENTS.md`: no speculative edge-case code | Stream start point, undelivered events beyond retention and stalled destinations are decided explicitly in research.md, not coded for hypothetical cases | PASS |
| `docs/development.md`: migrations only when needed | New columns and tables are required by the hash chain, org scoping and holds; no simpler alternative exists (research §4, §6, §9) | PASS, justified in Complexity Tracking |
| `docs/development.md`: new config options | `COMPLIANCE_ENABLED` needs `custom/conf/app.example.ini` and a companion cheat-sheet PR in the docs repository | PLANNED (Phase 2) |
| `docs/guidelines-backend.md`: transactions | Fail-closed uses `db.WithTx`; the chain head is claimed with a conditional `UPDATE`, not `ForUpdate` | PASS |
| `docs/guidelines-backend.md`: API structs and pagination | New bodies in `modules/structs/`; list endpoints paginated | PLANNED |
| `docs/testing.md`: single-test commands and fast tests | Unit tests preferred for redaction, hash input and framing; integration tests for cleanup and tamper detection | PLANNED |
| Spec: fail-closed (FR-007) requires a rollback-capable insert | Recording moves into the action's transaction for privileged actions | PASS with a tracked risk (research §3, post-commit notifier sites) |

**Result**: No violations that stop the plan. One justified complexity item (migrations) and one tracked risk (post-commit fail-closed) are recorded below.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-log-streaming/
├── spec.md                 # Feature specification
├── plan.md                 # This file (/speckit-plan command output)
├── research.md             # Phase 0: decisions, gaps and alternatives
├── data-model.md           # Phase 1: tables, fields, states, migration plan
├── quickstart.md           # Phase 1: validation scenarios
├── contracts/
│   ├── event-record.md     # Event JSON shared by API, export and stream
│   ├── stream-delivery.md  # HTTPS NDJSON and syslog RFC 5424 receiver contract
│   └── http-api.md         # Web and REST routes, access rules, errors
├── checklists/
│   └── requirements.md     # Spec quality checklist
└── tasks.md                # Phase 2 output (/speckit-tasks command, not created here)
```

### Source Code (repository root)

Extends the existing audit packages. Paths marked **new** are added; the rest are modified.

```text
models/audit/
├── audit_event.go          # modified: sequence, organization_id, prev_hash, hash; org filter; export id
├── action.go               # modified: user:authentication:fail:password
├── chain.go                # new: hash input, head claim, verification read
├── legal_hold.go           # new: hold model, coverage query, lift
├── destination.go          # new: stream destination model, cursor, status
├── purge.go                # new: purge record model
├── sensitive.go            # new: admin-added sensitive field rules
└── service_account.go      # new: service account flag

services/audit/
├── event.go                # modified: RecordRequired (returns error); writeEvent uses it
├── redact.go               # new: sensitive-field and URL user-info redaction before rendering
├── chain.go                # new: hash computation and verification walk
├── retention.go            # new: cleanup with holds, batches, purge record
├── stream.go               # new: delivery batches, cursor, backoff, 24-hour stall
├── stream_https.go         # new: NDJSON POST, egress check, credential header
├── stream_syslog.go        # new: RFC 5424 framing over TLS
├── probe.go                # new: 5-minute reachability probe
└── *_test.go               # new and extended unit tests

services/cron/
└── tasks_extended.go       # modified: cleanup uses retention service; new stream and probe tasks

modules/setting/
└── audit.go                # modified: COMPLIANCE_ENABLED; compliance-mode defaults

modules/structs/
└── audit.go                # new: API request and response bodies

routers/api/v1/
├── admin/audit.go          # new: site routes
├── org/audit.go            # new: org routes
└── api.go                  # modified: register routes when compliance is enabled

routers/web/
├── admin/audit.go          # modified: settings, destination, holds, fields, verify, service accounts
├── org/setting/audit.go    # modified: org destination
├── shared/audit/audit.go   # modified: organization_id scoping; compliance gate
└── web.go                  # modified: new routes

modelmigration/
├── v29/                    # new migration files (ids 370 onward), registered in migrations.go
└── migrations.go           # modified: migration list

templates/admin/audit/      # modified: tabs and forms (destination, holds, fields, verify, service accounts)
templates/org/settings/     # modified: audit destination page
options/locale/locale_en-US.json  # new strings only (other locales sync automatically)
custom/conf/app.example.ini       # new [audit] COMPLIANCE_ENABLED entry
tests/e2e/                  # new Playwright scenarios for admin query and org denial
```

**Structure Decision**: Keep every change inside the existing audit packages and the admin, org and user routers. A separate audit service would duplicate the 193 call sites and split the record. Stream delivery and probes run as cron tasks, which is how Gitea runs its other periodic work, so no new process or goroutine lifecycle is needed.

## Phases

### Phase 0: Research (done)

All NEEDS CLARIFICATION items in Technical Context are resolved in [research.md](research.md). Decisions to confirm in the security review are listed in research §14. No technical question is left open.

### Phase 1: Design and contracts (done)

- [data-model.md](data-model.md): tables and columns, states, relationships, migration steps.
- [contracts/event-record.md](contracts/event-record.md): event JSON used by API, export and stream, redaction marker, hash input.
- [contracts/stream-delivery.md](contracts/stream-delivery.md): HTTPS and syslog wire formats, retry and status rules.
- [contracts/http-api.md](contracts/http-api.md): routes, access rules, error codes.
- [quickstart.md](quickstart.md): ten validation scenarios mapped to user stories and success criteria.

### Phase 2: Scope of implementation (for `/speckit-tasks`, not created here)

Ordered by dependency. `tasks.md` will hold the task list.

1. **Foundation**: migration for the new columns and tables, backfill of `organization_id`, `COMPLIANCE_ENABLED` setting, `app.example.ini` entry.
2. **Recording**: `RecordRequired`; redaction (sensitive fields and URL user info) before message rendering; `id` in export; `user:authentication:fail:password` and the sign-in path; service-account gate.
3. **Transactional migration of privileged call sites**: move each privileged action that is recorded after commit into its transaction (research §3). Generate the inventory from the 193 call sites first, then convert in batches.
4. **Integrity**: sequence claim in the event transaction; hash and `prev_hash`; verification walk and the tamper cases in quickstart scenario 8.
5. **Retention**: holds, cleanup in batches with holds, purge record, runtime retention setting, compliance default 365.
6. **Streaming**: destinations model, egress check, HTTPS NDJSON sender, RFC 5424 syslog over TLS, cursor and backoff, 24-hour stall, 5-minute probe, status fields.
7. **Access**: `organization_id` scoping for org views and API; 403 for instance scope and other orgs; 404 for non-admins; compliance route gate.
8. **API and UI**: routes in `routers/api/v1` and the web routers; swagger regeneration; admin and org pages; locale strings.
9. **Tests and docs**: unit, integration, migration and e2e tests; the docs-repository companion PR; PR description with before and after screenshots for UI changes (AGENTS.md).

## Decisions made without a human reviewer

The task brief said no one could answer questions, so these were decided and are recorded here and in research.md. Each is listed for the security review.

1. Fail-closed applies to privileged actions that run inside a transaction. Post-commit notifier sites are converted one by one; any left out are reported (research §3).
2. Sensitive-field matching is exact and case-insensitive, not substring (research §5).
3. Stream destinations start at the current sequence, so the history is not sent (research §7).
4. Compliance mode defaults retention to 365 days. The non-compliance ini default of 30 is unchanged (research §9).
5. The routine-event exclusion matches nothing yet, because the catalog has no routine actions (research §12).
6. Non-admins get 404 for audit routes; instance-scope requests from org admins get 403 (research §4).
7. Compliance mode hides the existing admin audit list unless enabled, following FR-038's literal reading (research §10).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Migrations for new columns and seven table changes (`docs/development.md` asks to avoid migrations) | Hash chain sequence and hash, `organization_id` for scoping, holds, purge records, destinations and service accounts have no place in the current schema | Storing them in `system` settings would not support per-event columns, indexed scoping or transactional cursors |
| Transactional recording across privileged call sites | FR-007 requires the action to fail when its record fails, so the record must commit with the action | A post-commit insert cannot refuse the action. Changing all 193 call sites' signatures was rejected for scope |
| Sequence claim serializes privileged actions through one row | Commit-ordered sequence is needed for chain verification and for streaming cursors without a per-event outbox | An in-process mutex fails with several instances on one database. `FOR UPDATE` is not portable to MSSQL (docs) |
| Retention default changes to 365 in compliance mode | Spec FR-027 and assumptions | Keeping 30 would contradict the spec; the non-compliance default is unchanged |
| Tracked risk: post-commit notifier recording not fail-closed until converted | Notifier callbacks run after commit and return nothing | Changing the notifier interface affects every notifier in the codebase |
