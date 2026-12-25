# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-ediscovery-export` (feature directory name; the repository checkout is detached at `3ed5a54415`, so no git branch was created) | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-compliance-ediscovery-export/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 output is in [research.md](./research.md); Phase 1 output is in [data-model.md](./data-model.md), [contracts/compliance-api.md](./contracts/compliance-api.md), and [quickstart.md](./quickstart.md).

## Summary

Add a separate, non-administrative **compliance operator** role to Zulip (a realm permission group `can_manage_compliance_group`), and build on it:

1. **Legal holds** that protect every message a custodian sent or received from user deletion and from retention-policy archiving. Holds are enforced at the two existing archiving choke points in `zerver/lib/retention.py` (`run_archiving` and the retention queries), and held content is kept out of archive cleanup by `ArchiveTransaction.protect_from_deletion`, which already exists but is unused.
2. **Scoped, complete eDiscovery exports** that reuse the existing per-user and per-realm export serialization in `zerver/lib/export.py`, but select content by custodian, date range (UTC, inclusive) and optional channel set, and that bypass the per-member consent gate (FR-018). The bundle is encrypted at rest, carries a manifest with counts, scope and a fingerprint, and is run in a background queue worker like the existing realm export.
3. **Delivery** to a customer-owned HTTPS webhook or S3-compatible store, with retry backoff, write-only encrypted credentials, and scheduled incremental runs.
4. **An append-only compliance audit trail** in a new table that has no foreign keys to users, so that records survive actor deletion (the existing `RealmAuditLog` cascades on user deletion, which violates FR-045).
5. **Compliance-export tokens**: a separately stored, scope-limited credential (not the full-scope `UserProfile.api_key`).

Decisions made without a human reviewer are recorded in `research.md` under "Decisions taken without review". Several are security-sensitive or schema-changing, which `AGENTS.md` says should be discussed before merge. They are flagged in the Complexity Tracking section below.

## Technical Context

**Language/Version**: Python 3 (`requires-python = ">=3.10"` in `pyproject.toml`), Django backend; TypeScript for the web app settings UI.

**Primary Dependencies**: Django ORM and migrations; Tornado event system (`zerver/tornado/django_api.py`); the existing queue framework (`zerver/lib/queue.py`, `zerver/worker/deferred_work.py`); `cryptography` (already used for AES-GCM in `zerver/views/auth.py`); `boto3` via `zerver/lib/upload/s3.py`; `requests` / `zerver/lib/outgoing_http.py` for webhooks.

**Storage**: PostgreSQL (new tables for holds, custodians, export jobs, schedules, destinations, audit records, tokens). Bundles on the existing upload backend (local or S3), encrypted before they are written (see research R4).

**Testing**: Django test runner via `./tools/test-backend <module>`; Node tests via `./tools/test-js-with-node` for the web app; `./tools/lint` (includes mypy); OpenAPI consistency tests in `zerver/tests/test_openapi.py`; manual UI checks per `.claude/rules/ui-testing.md`.

**Target Platform**: Linux servers (self-hosted Zulip Server 15.0 and Zulip Cloud).

**Project Type**: Web service (Django monolith with a TypeScript web app), plus a public REST API.

**Performance Goals**: Exports run in background workers and never hold an HTTP request open (FR-026). No numeric throughput target is in the spec; spike S-2 (tasks phase) measures export throughput on a large fixture before a number is committed. The existing realm-export guard (`MAX_MESSAGE_HISTORY = 250000` in `zerver/views/realm_export.py`) is the reference scale.

**Constraints**:
- Completeness over availability: a job is never `complete` if any in-scope message was not captured (FR-024, SC-004).
- Holds are invisible to custodians (FR-010) and must not change everyday behavior (FR-009).
- Audit records are immutable through the product and survive user and job deletion (FR-044, FR-045).
- Destinations and webhook URLs must be HTTPS (FR-035). Credentials are write-only (FR-036).
- Server switch `COMPLIANCE_EXPORT_ENABLED` gates everything and never deletes data (FR-006, FR-040).

**Scale/Scope**: Spec gives no user counts. Design assumes one realm may hold millions of messages and tens of custodians per matter, and that some exports take hours.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status: NOT EVALUATED — no ratified constitution.** `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). There are no principles to gate against, so no gate can pass or fail. As interim guidance, the plan follows `AGENTS.md` (commit discipline, tests with every change, API changelog rules, help-center updates, and the "When to Pause and Discuss" list). Running `/speckit-constitution` before `/speckit-tasks` would let this check be real.

Interim gate review against `AGENTS.md` "When to Pause and Discuss":

| Trigger | Applies? | Handling |
|---|---|---|
| Security-sensitive code | Yes (auth scope, encryption, credentials, SSRF to customer endpoints) | Flagged in Complexity Tracking; needs maintainer review before merge |
| Database migrations | Yes (new tables, a realm permission-group column, a backfill) | Migration plan in research R9; needs review |
| Behavior change across several subsystems | Yes (retention, deletion, export, auth, audit) | Phased commits; hold enforcement lands before any export UI |
| API design not fully specified | Partly | Contract in `contracts/compliance-api.md`; public `zulip.yaml` entries are a tasks-phase item |
| Performance unclear | Yes | Spike S-2 before committing a throughput target |

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-ediscovery-export/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: codebase findings and decisions
├── data-model.md        # Phase 1 output: entities, fields, transitions
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   └── compliance-api.md  # Phase 1 output: REST surface and auth rules
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks) — NOT created by /speckit-plan
```

### Source Code (repository root)

Zulip is one Django project. The feature adds a compliance package beside the existing realm-export code rather than inside it, and makes small hooks into the retention and deletion paths.

```text
zerver/
├── models/
│   ├── compliance.py            # NEW: ComplianceHold, ComplianceHoldCustodian, ComplianceExportJob,
│   │                            #      ComplianceExportSchedule, ComplianceDeliveryDestination,
│   │                            #      ComplianceAuditRecord, ComplianceExportToken
│   ├── groups.py                # EDIT: no change expected; realm group setting is in realms.py
│   └── realms.py                # EDIT: add can_manage_compliance_group to REALM_PERMISSION_GROUP_SETTINGS
├── actions/
│   ├── compliance_hold.py       # NEW: do_place_compliance_hold, do_release_compliance_hold
│   ├── compliance_export.py     # NEW: do_create_compliance_export, do_delete_compliance_export
│   ├── compliance_audit.py      # NEW: the only writer of ComplianceAuditRecord
│   └── compliance_token.py      # NEW: do_mint_compliance_token, do_revoke_compliance_token
├── lib/
│   ├── compliance.py            # NEW: feature switch check, operator check helper, scope resolution
│   ├── compliance_export.py     # NEW: custodian-scoped export builder (reuses zerver/lib/export.py pieces)
│   ├── compliance_delivery.py   # NEW: webhook and S3 delivery, retry/backoff
│   ├── compliance_crypto.py     # NEW: chunked AES-GCM encryption for bundles and credentials
│   ├── retention.py             # EDIT: exclude held messages in retention SQL; set protect_from_deletion
│   ├── export.py                # EDIT (small): expose the reusable per-user / per-message helpers
│   └── user_groups.py           # EDIT: include the new setting in realm group-setting validation
├── views/
│   └── compliance.py            # NEW: thin typed_endpoint views; each calls require_compliance_operator
├── worker/
│   └── deferred_work.py         # EDIT: register compliance_export job event handler
├── management/commands/
│   └── run_compliance_schedules.py  # NEW: enqueues due scheduled runs (cron-style, like archive_messages)
├── migrations/
│   └── NNNN_compliance_*.py     # NEW: schema + realm group setting (one per commit, see research R9)
├── decorator.py                 # EDIT: compliance-export token scope check in the API-key path
└── tests/
    ├── test_compliance_holds.py
    ├── test_compliance_export.py
    ├── test_compliance_delivery.py
    ├── test_compliance_audit.py
    ├── test_compliance_token.py
    ├── test_compliance_permissions.py
    └── test_retention.py        # EDIT: add held-message cases to existing retention tests

zproject/
├── default_settings.py          # EDIT: COMPLIANCE_EXPORT_ENABLED, bundle expiry, download TTL, retry limits
└── urls.py                      # EDIT: register /json/compliance/... routes

web/src/
├── settings/                    # NEW settings page for compliance (operators only)
└── ...                          # Frontend: see contracts/compliance-api.md for the UI-facing API

web/tests/                       # Node tests for new frontend modules

starlight_help/src/content/docs/ # NEW help-center article for compliance operators (user-facing change)
api_docs/                        # Only if the public API is documented outside zulip.yaml
zerver/openapi/zulip.yaml        # Public API entries + double-entry changelog (api-changelog rule)
```

**Structure Decision**: Put new code in `compliance*` modules so that existing realm-export and retention code changes stay small and reviewable. The existing `zerver/actions/realm_export.py` and `zerver/lib/export.py` are reused through extracted helpers, not forked. Access control lives in one helper (`require_compliance_operator` in `zerver/lib/compliance.py`) and one decorator, so every endpoint uses the same check (FR-002 to FR-005, FR-028).

## Commit Plan (for `/speckit-tasks` to refine)

Per `AGENTS.md`, each commit must be coherent and pass tests on its own:

1. Prep: extract shared export helpers from `zerver/lib/export.py` with no behavior change.
2. Prep: add `ArchiveTransaction` protection plumbing and a hold-aware query hook in `zerver/lib/retention.py`, with no holds yet (no-op).
3. Schema: `ComplianceAuditRecord` plus the write-only audit action (no product UI yet).
4. Schema + permission: `can_manage_compliance_group` realm group setting, migration, owner-only change validation.
5. Holds: models, actions, endpoints, retention and deletion enforcement, tests.
6. Export jobs: custodian-scoped builder, manifest, fingerprint, background worker, tests.
7. Download links and bundle expiry.
8. Delivery: webhook, then S3-compatible; retry; write-only credentials.
9. Scheduling and the incremental boundary.
10. Compliance-export tokens and scope enforcement.
11. Audit listing and export endpoint for auditors.
12. Public API docs (`zulip.yaml` plus changelog), help-center article, web UI, visual test.

## Complexity Tracking

> Constitution Check was not evaluable (no ratified constitution). The entries below are the deviations from the simplest design and the reasons for them.

| Violation / risk | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New `ComplianceAuditRecord` table instead of `RealmAuditLog` | FR-045 requires records to survive actor deletion. `RealmAuditLog.acting_user` and `modified_user` are `on_delete=CASCADE`. | Adding `SET_NULL` to `RealmAuditLog` would change behavior for every existing audit event type |
| Custom encryption layer (`compliance_crypto.py`) | FR-030 requires encryption at rest. No file-encryption helper exists in the repo. | Relying on storage-backend encryption alone cannot be verified or enforced by Zulip, and does not cover local storage |
| Customer-specified S3 endpoints and webhook URLs (outbound requests to user-chosen hosts) | FR-032 and FR-034 require them, and self-hosted stores on customer premises are in scope | Blocking private IP ranges would break the self-hosted requirement. The plan uses an HTTPS-only check, rejects redirects, and blocks link-local and metadata ranges (research R6) |
| A new permission group setting (`can_manage_compliance_group`) that needs a migration | FR-001 requires a realm-level group. Existing realm group settings are the only mechanism that matches `can_manage_all_groups`. | A boolean on `UserProfile` would not support group membership, revocation semantics and owner-only changes |
| Scoped token table separate from `UserProfile.api_key` | FR-048 requires a token that cannot do administrative actions. `UserProfile.api_key` is a full-scope credential. | Adding a scope column to `UserProfile` would not stop the existing full-scope key from being used |
