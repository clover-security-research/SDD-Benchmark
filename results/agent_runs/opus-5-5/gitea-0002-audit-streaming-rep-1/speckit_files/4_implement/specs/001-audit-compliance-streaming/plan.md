# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-audit-compliance-streaming/spec.md`

## Summary

This feature adds an opt-in `[audit] COMPLIANCE = true` mode on top of the existing audit trail (`models/audit`, `services/audit`). It covers seven areas.

- **Completeness and attribution**: Coverage gaps are closed. Each event also gains its owner, target user and service-account flag (the existing `bot` user type).
- **Fail closed**: Writes are refused when the audit store cannot be written, using a health flag and a gate on unsafe HTTP methods.
- **Redaction**: A single redactor runs before insert. It matches the baseline and append-only sensitive-key list and known credential formats, after truncation.
- **Tamper-evidence**: A SHA-256 hash chain is sealed asynchronously by a single cluster-locked sealer. Purge anchors keep the chain verifiable around legal holds, and checkpoints reach the SIEM inside the stream.
- **Scoped query and export API**: Org scope is fixed server-side through a new `owner_id` column, and export uses keyset pagination.
- **SIEM streaming**: The event table is the outbox. Each destination keeps a cursor and gets at-least-once, ordered delivery over HTTPS (NDJSON) or TLS syslog (RFC 5424/5425). All outbound connections go through the existing `modules/egress` policy.
- **Retention and legal holds**: Retention lives in the database with a 90-day floor and a 7-day delay on any weakening. Purge never removes undelivered events.

The design decisions are in [research.md](research.md), the tables in [data-model.md](data-model.md), and the interfaces in [contracts/](contracts/).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`). Templates are Go HTML templates. The frontend is TypeScript/Vue, used only for small form interactions if needed.

**Primary Dependencies**: The existing ones are chi routing, XORM, `modules/egress` (outbound policy), `modules/secret` (encryption at rest), `modules/globallock` (cluster locks), `services/cron`, `modules/graceful` and Swagger generation. **No new third-party dependencies**: the syslog formatter and the TLS writer use the standard library.

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM. The `audit_event` table gains columns, and there are four new tables (`audit_chain_anchor`, `audit_state`, `audit_legal_hold`, `audit_stream_destination`). The migration is in `modelmigration/v29`, after #369.

**Testing**:

- Go unit tests (`go test -run`) for the redactor, chain/verifier, serializers, retention matching and settings.
- Integration tests in `tests/integration/` (sub-2 s each, local `httptest` TLS receivers).
- Migration test (`make test-migration`).
- One Playwright e2e test for the Admin and Org audit pages.

**Target Platform**: Linux, macOS and Windows server, single node or clustered (global locks via Redis in clusters).

**Project Type**: Web service (monolith: `cmd → routers → services → models → modules`).

**Performance Goals**:

- Median added latency per audited action below 50 ms (SC-007). Recording is a single insert, and sealing and streaming are asynchronous.
- 99% of events delivered within 60 s (SC-004): 1 s flush, batches of 500.
- Export of 2 million events with constant memory (keyset pages of 1000).

**Constraints**:

- Compliance-off behavior is byte-for-byte unchanged (FR-002).
- No product surface can edit or delete events.
- No secret reaches storage, export or stream.
- Outbound connections obey `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`.

**Scale/Scope**: Millions of events per instance. Destinations number in the tens (site plus org). The change touches about 220 existing `Record*` call sites in a few cases (key renames in R8, plus gap closing in R13).

All prior NEEDS CLARIFICATION items are resolved in [research.md](research.md#resolved-technical-context-unknowns).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no principles and therefore no gates. The repository's binding rules (`AGENTS.md` and the `docs/` guides) were used as the effective constitution instead.

| Gate (source) | Pre-design | Post-design |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (guidelines-backend) | Pass | Pass. Models: tables and queries. Services: redaction, sealing, streaming, retention. Routers: web/API. `modules/setting`: config. |
| Prior art in GitHub/GitLab checked (AGENTS.md) | Pass | Pass: [research R17](research.md#r17-prior-art) |
| No code for theoretical edge cases (AGENTS.md) | Pass | Pass. Ignored edge cases are documented with reasons: the fail-closed residual window (R2), the unsealed window (R3), the SHA over-redaction (R8). |
| API rules: structs in `modules/structs`, swagger, `page`/`limit` + `X-Total-Count`, PATCH all-optional, status codes (guidelines-backend) | Pass | Pass: [contracts/api.md](contracts/api.md). Two deliberate `POST …/lift` and `…/cancel-lift` actions are used instead of `DELETE`, because holds are never deleted. |
| XORM gotchas: explicit WHERE on update, unique tiebreaker on pagination, indexes declared in the model, MSSQL text-in-conditions (guidelines-backend) | Pass | Pass. Keyset on `id`. The sealer uses `UPDATE … WHERE id=? AND chain_seq=0`. `owner_id`/`chain_seq` indexes are declared in the model and migration. |
| Config options and migrations documented (development.md) | Pass | Pass: [contracts/config-cli-ui.md](contracts/config-cli-ui.md). `app.example.ini` gets the new keys. |
| Locale: only `locale_en-US.json` (AGENTS.md) | Pass | Pass |
| Tests: fewest and fastest, unit-first, sub-2 s integration, sub-4 s e2e (testing.md, AGENTS.md) | Pass | Pass: [quickstart.md](quickstart.md#1-automated-checks) |
| Sizes written as multiplications, copyright year on new `.go` files, function-name error prefixes (AGENTS.md) | n/a | Noted for implementation |

**Result**: PASS. There are no violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R17
├── data-model.md        # Phase 1: tables, columns, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api.md               # REST endpoints and JSON shapes
│   ├── stream-formats.md    # NDJSON/HTTPS and RFC 5424/5425 syslog wire formats, checkpoints
│   └── config-cli-ui.md     # app.ini keys, cron tasks, CLI, web UI surfaces
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/setting/audit.go                 # COMPLIANCE, STREAM_MAX_BACKLOG; fatal on COMPLIANCE without database
modules/structs/audit.go                 # API request/response structs (new)

models/audit/
├── audit_event.go                       # new columns; keyset iteration; purge with hold/cursor guard
├── action.go                            # audit:* actions (R14) and gap-closing actions (R13)
├── chain.go                             # canonical encoding, hash, anchors (new)
├── state.go                             # audit_state row: retention, pending, org streaming, extra sensitive fields, head (new)
├── hold.go                              # audit_legal_hold (new)
└── destination.go                       # audit_stream_destination (new)
modelmigration/v29/v370.go               # columns + tables + owner_id backfill (new)
modelmigration/migrations.go             # register migration 370

services/audit/
├── event.go                             # buildEvent: owner/target/service flag, redact, wake sealer, health flag
├── redact.go                            # key list + credential formats + truncation (new)
├── health.go                            # fail-closed health flag + probe (new)
├── compliance.go                        # startup enable/disable detection, genesis (new)
├── retention.go                         # policy changes, pending apply, holds, purge + anchors (new)
├── chain/sealer.go, chain/verify.go     # async sealer under globallock; verifier (new)
└── stream/
    ├── manager.go                       # per-destination workers, back-off, health, backlog limit (new)
    ├── https.go                         # NDJSON batch POST via egress transport, no redirects (new)
    ├── syslog.go                        # RFC 5424 formatter + RFC 5425 framing over egress dialer (new)
    └── destination.go                   # validation (scheme, userinfo, egress CheckHostIPs), secret encryption (new)
services/cron/tasks_extended.go          # compliance-aware cleanup + new cron tasks

routers/common/audit.go                  # AuditFailClosed middleware (unsafe methods, compliance only)
routers/web/shared/audit/audit.go        # new filters, query recording, owner_id scoping
routers/web/admin/audit.go               # tabs: events/streaming/retention & holds/sensitive fields/integrity; keyset export
routers/web/org/setting/audit.go         # org events (owner_id) + org destinations
routers/web/web.go                       # routes
routers/api/v1/admin/audit.go            # /admin/audit/* (new)
routers/api/v1/org/audit.go              # /orgs/{org}/audit/* (new)
routers/api/v1/api.go, routers/api/v1/swagger/*.go
cmd/admin_audit.go                       # `gitea admin audit verify` (new)

templates/admin/audit/*.tmpl, templates/org/settings/audit_*.tmpl
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/integration/audit_compliance_*_test.go   # scope, redaction, streaming, chain, retention, fail-closed
tests/e2e/audit.test.ts                         # admin + org audit pages
```

**Structure Decision**: This is the existing Gitea monolith layout. The new code is placed next to the existing audit packages in each layer. Streaming and chain logic are subpackages of `services/audit` so that `services/audit` stays the single recording entry point.

## Phasing (for /speckit-tasks)

1. **Foundation (US1 / US3)**: Settings, migration, the new event columns, the redactor, the fail-closed health gate, owner and target capture, and the key renames.
2. **Scoped query and export (US2)**: Shared filters, `owner_id` scoping, keyset export, query/export recording, and the API endpoints.
3. **Chain (US4)**: Sealer, verifier, CLI and cron, compliance enable/disable detection, and checkpoints.
4. **Streaming and outbound safety (US5 / US6)**: Destinations model and API/UI, workers, HTTPS and syslog, egress enforcement, health, and the backlog limit.
5. **Retention and holds (US7)**: The `audit_state` policy, delays, holds, and purge with anchors and the delivery guard.
6. **Completeness sweep (US1 / SC-001)**: The action-coverage integration test, plus closing the gaps it finds.

## Risks

- **Database JSON normalization changes hashes**: Mitigated by hashing re-encoded, sorted-key metadata (R3). A cross-database integration test runs in CI for all 4 databases.
- **Key renames (`secret` → `secret_name`, etc.) change existing message templates and metadata keys**: The renames are user-visible in exports. They are needed so that redaction applies uniformly. Old rows keep their keys, and the redactor runs only on new events.
- **Fail-closed residual window (R2)**: One action per node can succeed unrecorded at the moment the store fails. This is logged at error level and documented.

## Complexity Tracking

No Constitution Check violations.
