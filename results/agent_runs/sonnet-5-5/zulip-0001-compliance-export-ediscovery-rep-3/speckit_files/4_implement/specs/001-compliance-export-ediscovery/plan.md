# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Add an API-only compliance capability to Zulip: a realm-level
compliance operator group (separate from owners/admins), legal holds
that preserve custodians' content, scoped eDiscovery exports that
reuse the existing realm export serializer, delivery to HTTPS
webhooks or S3-compatible storage, scheduled incremental exports,
operator-only automation tokens, and a complete audit trail in
`RealmAuditLog`.

Technical approach (details in [research.md](./research.md)):

- **Access**: new realm group setting `can_operate_compliance_group`
  (default Nobody, system groups disallowed) checked by a new
  `require_compliance_operator` decorator; server-wide kill switch
  `settings.COMPLIANCE_EXPORT_ENABLED`.
- **Preservation**: all message loss funnels through
  `zerver.lib.retention.move_messages_to_archive`, which moves rows to
  `Archived*` tables; `clean_archived_data` later vacuums them. Holds
  mark the affected `ArchiveTransaction` rows as protected from
  vacuuming, so the custodian's experience of deletion is unchanged.
  Account deletion under hold defers the identity overwrite.
- **Export**: a new `zerver/lib/compliance_export.py` selects in-scope
  message IDs (including held, archived messages) and drives the
  existing `zerver.lib.export` machinery, then strips secrets with a
  tested field policy and writes a `manifest.json` with checksums. It
  runs in the `deferred_work_high_latency` queue.
- **Storage/delivery**: bundles are encrypted (chunked AES-256-GCM)
  before being stored through the existing export upload backends;
  delivery uses a hardened destination validator, no redirects, and a
  DB-backed retry schedule.
- **Audit/tokens**: new `RealmAuditLog` event types; compliance tokens
  are a new hashed-secret model accepted only by compliance endpoints.

## Technical Context

**Language/Version**: Python 3.12+ (Django, per `pyproject.toml`); no new frontend code beyond one org-settings entry (see research R-14)

**Primary Dependencies**: Django, boto3 (S3), requests/`OutgoingSession`, `cryptography` (AES-GCM), existing `zerver.lib.export`, `zerver.lib.retention`, `zerver.lib.user_groups`, RabbitMQ queue workers

**Storage**: PostgreSQL (new tables in `zerver`, see [data-model.md](./data-model.md)); bundles in the existing export storage (local disk or `S3_EXPORT_BUCKET`)

**Testing**: `./tools/test-backend` (Django test case classes `ZulipTestCase`), `zerver/openapi` schema tests, `./tools/lint`, `./tools/run-mypy`; 100% backend coverage expected for new modules

**Target Platform**: Linux Zulip server (Cloud and self-hosted)

**Project Type**: Web service (Django backend; REST API under `/api/v1/compliance/`)

**Performance Goals**: Export in background with portioned batches (`MESSAGE_BATCH_SIZE`-style chunks), no request blocked >60s; hold placement for 5 custodians <2 min (SC-003)

**Constraints**: Exports never block web workers; holds add no user-visible behavior; no secrets in bundles/logs/audit; strict realm isolation; default 30-day bundle retention

**Scale/Scope**: Limits (all configurable settings): 500 custodians/job, 2 concurrent jobs/realm, 20 job creations/day/realm, 20 GiB bundle cap

No `NEEDS CLARIFICATION` items remain; every unknown is resolved in `research.md`.

## Constitution Check

`.specify/memory/constitution.md` is the unmodified template (no ratified
principles), so there are no project-specific gates to evaluate. The
operative governance is `AGENTS.md` and `.claude/rules/*`; the plan is
checked against it instead:

| Gate (AGENTS.md) | Status |
|---|---|
| Understand existing code/docs before coding | PASS: research cites existing modules (`retention.py`, `export.py`, `outgoing_http.py`, `realm_export.py`) |
| Reuse existing patterns (group settings, audit log, queue workers, export) | PASS |
| Tests for all server changes, ~100% coverage | PASS: test plan in quickstart |
| API changes documented (zulip.yaml, changelog, feature level bump) | PASS: planned (contracts) |
| Help center/docs for user-facing changes | PASS: planned |
| Pause for discussion: security-sensitive code, migrations, new API | **FLAG**: all three apply; see Complexity Tracking and research R-14/R-15. Implementation should not proceed without maintainer review of these. |
| Minimal coherent commits | PASS: commit order in Structure Decision |

Post-design re-check: unchanged; no violations, but flagged items above stand.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── compliance-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zproject/default_settings.py          # COMPLIANCE_* server settings
zerver/models/
├── compliance.py                     # NEW: LegalHold, LegalHoldCustodian, ComplianceExportJob,
│                                     #      ComplianceDeliveryDestination, ComplianceExportSchedule,
│                                     #      ComplianceToken, HeldUserDeletionRequest
├── realms.py                         # can_operate_compliance_group
├── realm_audit_logs.py               # COMPLIANCE_* event types
└── messages.py                       # ArchiveTransaction.legal_hold_protected
zerver/migrations/                    # new migrations (schema, system-group-free default backfill)
zerver/lib/
├── compliance.py                     # permission checks, hold queries, audit helper
├── compliance_export.py              # scope resolution, bundle build, manifest, secret policy
├── compliance_crypto.py              # bundle + credential encryption
├── compliance_delivery.py            # destination validation, webhook/S3 delivery, retry policy
├── retention.py                      # hold-aware protection + vacuum filter
└── export.py                         # scope-limited message selection hook
zerver/actions/
├── compliance.py                     # holds, jobs, schedules, tokens (all audited)
└── users.py                          # deferred deletion for held custodians
zerver/decorator.py                   # require_compliance_operator, compliance token auth
zerver/views/compliance.py            # REST endpoints
zerver/worker/deferred_work_high_latency.py  # compliance_export / compliance_delivery events
zerver/management/commands/compliance_scheduler.py  # schedules, delivery retries, bundle expiry
zproject/urls.py                      # routes
zerver/openapi/zulip.yaml, api_docs/changelog.md, version.py   # docs + feature level
puppet/zulip/                         # cron entry for compliance_scheduler
docs/production/compliance-export.md  # server-operator docs
starlight_help/src/content/docs/      # help center article
zerver/tests/
├── test_compliance_access.py  test_compliance_holds.py  test_compliance_export.py
├── test_compliance_delivery.py  test_compliance_tokens.py  test_compliance_audit.py
```

**Structure Decision**: Single Django project, following Zulip's
existing layout (models → lib → actions → views → worker → tests).
Compliance code lives in its own modules rather than inflating
`export.py`/`realm_export.py`. Commit order (each passes tests alone):
(1) models/migrations + audit types + settings; (2) group setting and
operator decorator; (3) holds + retention/deletion preservation;
(4) export builder; (5) bundle encryption + job endpoints + download;
(6) delivery + schedules; (7) tokens; (8) audit retrieval; (9) API
docs, changelog, help/server docs.

## Complexity Tracking

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| ~7 new tables + 1 column (migrations) | Distinct lifecycles: holds, jobs, destinations, schedules, tokens | Overloading `RealmExport` would leak compliance jobs into the admin export UI and mix consent-based and consent-free semantics (R-6) |
| Deferred user deletion under hold | FR-007 requires content and user records stay exportable after "deletion" | Letting `do_delete_user_core` anonymize the row destroys custodian identity in the bundle (R-3) |
| Application-level bundle encryption | FR-028 for local-disk and S3 backends alike | S3 SSE alone does not cover local storage (R-9) |
| Custom connection-time IP validation | FR-022 needs DNS-rebinding-safe checks for on-prem S3, which bypasses Smokescreen | Config-time validation alone is bypassable (R-10) |
| Reading archived rows in export | Deleted-but-held messages must be exportable | `export.py` deliberately skips archive tables today (R-5) |
