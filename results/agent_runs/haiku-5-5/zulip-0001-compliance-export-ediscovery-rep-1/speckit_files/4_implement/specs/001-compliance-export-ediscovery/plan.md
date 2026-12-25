# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` (no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Add a server-side compliance surface to Zulip: a compliance operator role granted by realm owners, legal holds that block deletion and retention archiving of custodians' messages, scoped custodian-based eDiscovery export jobs (including private channels and DMs, and bypassing per-user export consent), encrypted bundles delivered to webhooks or S3-compatible buckets, job management, an append-only compliance audit trail, scoped `compliance_export` automation tokens, and recurring incremental schedules.

Technical approach, grounded in the current code:

- **Holds** are enforced at the single archival choke point, `move_messages_to_archive` in `zerver/lib/retention.py`, which every user deletion, retention run, and account deletion path goes through. Held messages are simply not archived, so they stay in place with their edit history, reactions, and attachments.
- **Export** is a new job pipeline. It reuses the table-serialization machinery in `zerver/lib/export.py` and the import path in `zerver/lib/import_realm.py` so bundles are loadable into a clean instance (FR-024). It does not reuse the existing consent-filtered user selection (`export.py`, around the `allow_private_data_export` filter), because FR-016 forbids consent from affecting inclusion.
- **Jobs, deliveries, and schedules** are database-backed state machines processed by a queue worker (new `@assign_queue` consumer in `zerver/worker/`) and a periodic sweeper. The sweeper drives retry backoff and missed-run catch-up, so state survives restarts (FR-033, FR-058).
- **Audit** is a new, separate append-only table (`ComplianceAuditEntry`), not the existing `RealmAuditLog`, so token activity can be excluded from user-visible listings while still appearing in the compliance trail (FR-053, FR-054).
- **Tokens** are a new `ComplianceExportToken` model with hashed secrets and an explicit scope. They do not reuse `UserProfile.api_key`, which is a single unscoped credential per user.

## Technical Context

**Language/Version**: Python (the version the Zulip server already targets; not changed by this feature); TypeScript only if an admin UI is added (see Open Decisions). Django ORM and Django migrations.

**Primary Dependencies**: Django and the existing Zulip stack (Tornado for realtime events, RabbitMQ-backed queue workers via `zerver/lib/queue.py`), `boto3`/`botocore` (already used in `zerver/lib/upload/s3.py`), `requests` through `zerver/lib/outgoing_http.py`, and a symmetric AEAD implementation for encryption at rest. The encryption library must be confirmed as a declared dependency in the project's Python dependency manifest before use (it appears only transitively today). NEEDS CONFIRMATION, not blocking: the exact dependency-declaration location.

**Storage**: PostgreSQL (new tables under `zerver` app, one migration sequence). Bundle files on local disk under a configured compliance directory, and optionally in the configured S3 upload backend. Bundles are encrypted before they reach either location.

**Testing**: Django test runner via `./tools/test-backend zerver.tests.test_compliance_*`, plus API docs tests (`zerver/tests/test_openapi.py`-style checks) for the new OpenAPI entries. Mypy and lint via `./tools/lint`. No frontend tests in this plan's first increment (see Open Decisions).

**Target Platform**: Linux server deployments of Zulip (self-hosted and Zulip Cloud). No new platform.

**Project Type**: Web service backend (Django REST-style JSON endpoints under `/json/` and `/api/v1/`), with background workers.

**Performance Goals**: A job covering up to 1,000,000 messages completes with no manual intervention and reports progress while it runs (FR-027). Processing is batched (for example, 5,000 message IDs per batch) with a checkpoint so a crash resumes instead of restarting. Exact throughput target: NEEDS MEASUREMENT in Phase 1 quickstart run, not a blocking decision.

**Constraints**:
- Holds must never be disclosed to custodians in any response (FR-010).
- Hold enforcement must not depend on the feature flag, so holds keep working when the feature is off (FR-061).
- Credentials must never be returned, logged, audited, or exported (FR-036).
- Sequential job IDs are allowed, but every request is authorized, and nonexistent and unauthorized resources return the same refusal (FR-005, FR-040, SC-007).
- Bundles are encrypted at rest (FR-042).
- Delivery destinations are HTTPS by default. Unencrypted S3-compatible endpoints require an explicit per-destination opt-in (spec Assumptions).

**Scale/Scope**: One compliance feature area, approximately 8 new models, roughly 20 JSON endpoints, 1 queue worker, 1 periodic sweeper, and 1 export module. Jobs up to 1,000,000 messages each.

## Decisions Made Without Stakeholder Input

Nobody was available to answer questions, so each open choice below was decided here and is recorded so it can be reviewed. Each one is also listed under Open Decisions where it needs a human sign-off before release.

1. **Role representation**: A dedicated grant table, `ComplianceOperatorGrant` (realm, user, granted_by, granted_at, unique per realm and user). This satisfies "each grant records who granted it and when" directly. It is not a realm group setting, because a group setting does not record the grantor and the empty-by-default requirement (FR-006) is simpler to guarantee with a table.
2. **Owners do not hold the role implicitly** (FR-002). Owners can call grant and revoke endpoints only. Those endpoints are owner-only, and the compliance surfaces check for a grant row, not `UserProfile.role`.
3. **Token authorization is evaluated against the minting operator's current grant on every request**. This satisfies FR-051 literally ("only what the minting operator could perform"). The consequence is that revoking the operator's role effectively suspends their tokens without marking them revoked (FR-055 says revoking the role does not by itself revoke tokens). Flagged for security sign-off.
4. **Hold enforcement point**: `move_messages_to_archive` in `zerver/lib/retention.py`, plus a SQL-level `sender_id NOT IN (held users)` filter in the batched retention queries, which keeps retention scans efficient. A held message is never archived, so no deletion event is sent for it. From the custodian's perspective the message simply remains, which reveals nothing about a hold (FR-010).
5. **Hold lookup**: The set of held user IDs for a realm is read from the database per archival batch. This is cheap because hold rows are few. A cache is deferred until measured as necessary.
6. **Export scope**: Participation is authoring a message or being a recipient in a DM or group DM where the custodian posted (spec Assumptions). The export includes all messages in each in-scope conversation within the date range (FR-021). The export does not read `allow_private_data_export`.
7. **Schedule coverage** uses a message-ID watermark (`last_covered_message_id`) rather than timestamps. Each run covers `(previous watermark, current max message ID]`. This avoids gaps and overlaps when messages arrive during a run, and satisfies FR-057 exactly. The date range on a schedule is applied on top of this watermark.
8. **Retry scheduling**: The sweeper sets `next_attempt_at` using 1, 2, 4, 8, 16, 32, 64 minute waits, with at most 8 total attempts (FR-033). The sweeper, not an in-memory timer, drives retries.
9. **Download links**: HMAC-signed, bound to the job and the requesting operator, valid for 5 minutes. On redemption the server re-checks that the signer still holds the grant and that the job is still `completed`/`delivery_failed`/`delivered` with a live bundle. This satisfies "authorized on every request" (FR-040).
10. **Audit immutability**: The `ComplianceAuditEntry` model is append-only at the application layer (no update or delete code paths, no admin registration), and a migration installs a PostgreSQL trigger that rejects `UPDATE` and `DELETE`. Flagged for security review.
11. **Rollout gate**: A new server setting `COMPLIANCE_EXPORT_ENABLED` (default `False`) in `zproject/default_settings.py`. When off, grant, export, delivery, schedule, and token endpoints return the same 404 used for unauthorized access, and the sweeper creates no runs. Hold enforcement does not check the setting.
12. **API surface**: JSON endpoints under `/json/compliance/...`, with the API-key-facing subset documented in `zerver/openapi/zulip.yaml` and the double-entry changelog, because `compliance_export` tokens are API credentials.
13. **Web UI**: Not included in this plan's first increment. The spec describes capabilities, not screens, and AGENTS.md forbids making UX decisions silently. The API is the deliverable; a settings UI is listed as an Open Decision.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles such as `[PRINCIPLE_1_NAME]`). It defines no gates, so there are no constitution violations to evaluate.

The de facto rules are `AGENTS.md`, `.claude/rules/python.md`, `.claude/rules/testing.md`, and `docs/processes/api-design.md`. Checked against them:

| Rule (source) | Status |
|---|---|
| Understand before coding; propose before implementing (AGENTS.md) | Done in this plan; research recorded in research.md |
| Small coherent commits; migrations separate from behavior (AGENTS.md) | Planned; see Phase split in quickstart |
| Security-sensitive code requires discussion (AGENTS.md "When to Pause") | **Triggered**: credentials, encryption, outbound endpoints to customer-chosen addresses, audit immutability. Listed in Open Decisions for review |
| Database migration needed (AGENTS.md, docs/subsystems/schema-migrations.md) | **Triggered**: new tables, plus audit trigger. Migration plan required |
| API change, compatibility review (docs/processes/api-design.md) | **Triggered**: new public endpoints and new credential type. Listed in Open Decisions |
| Behavior change across several subsystems (AGENTS.md) | **Triggered**: retention, deletion, export, auth, workers. Mitigated by holds living at one choke point |
| No Python `Any` without comment; no string-formatted SQL; no N+1 (python.md) | Applies to implementation; planned in data-model and research |
| Tests for every server change (AGENTS.md, testing.md) | Planned per module in Project Structure |

Result: **no hard gate fails**, but several AGENTS.md "pause and discuss" triggers apply. This plan proceeds under the instruction to decide and continue, and every triggered item is recorded in Open Decisions for review before any merge.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: codebase findings and decisions
├── data-model.md        # Phase 1 output: entities, fields, state machines
├── quickstart.md        # Phase 1 output: validation and run guide
├── contracts/
│   └── compliance-api.md  # Phase 1 output: endpoint contract summary
├── checklists/          # Existing
└── tasks.md             # Phase 2 output (/speckit-tasks) — NOT created here
```

### Source Code (repository root)

Zulip is a single Django project. The layout below extends existing directories and follows the file conventions already used for realm export and retention.

```text
zerver/
├── models/
│   └── compliance.py                 # NEW: ComplianceOperatorGrant, LegalHold, LegalHoldCustodian,
│                                     #      ComplianceExportJob (+ custodian/conversation/omission rows),
│                                     #      ComplianceDestination, ComplianceExportSchedule,
│                                     #      ComplianceExportToken, ComplianceAuditEntry
├── migrations/
│   └── 06xx_compliance_export.py     # NEW: schema + audit immutability trigger (separate migration commit)
├── lib/
│   ├── compliance/                   # NEW package
│   │   ├── __init__.py
│   │   ├── permissions.py            # is_compliance_operator(), require_compliance_operator decorator logic
│   │   ├── holds.py                  # active-hold user IDs, hold create/release helpers
│   │   ├── audit.py                  # record_compliance_action(), record_refusal()
│   │   ├── export.py                 # scope resolution, bundle writer (reuses zerver/lib/export.py)
│   │   ├── bundle_crypto.py          # chunked AEAD encrypt/decrypt, DEK wrapping with server key
│   │   ├── delivery.py               # webhook notice, S3 upload + checksum verification, backoff
│   │   ├── tokens.py                 # mint (hash-at-rest), authenticate, revoke
│   │   └── schedule.py               # due-run computation, watermark advance, catch-up
│   ├── retention.py                  # CHANGED: hold filter in move_messages_to_archive and batched queries
│   └── export.py                     # CHANGED (small): expose table writers for reuse; no consent change
├── actions/
│   ├── compliance.py                 # NEW: do_grant/do_revoke operator, do_create_hold, do_release_hold,
│   │                                 #      do_create_export_job, do_delete_export_job, do_mint_token, ...
│   └── message_delete.py             # UNCHANGED behaviour; covered by retention choke point
├── worker/
│   ├── compliance_export.py          # NEW: @assign_queue("compliance_export") consumer for bundle builds
│   └── compliance_delivery.py        # NEW: @assign_queue("compliance_delivery") consumer
├── management/commands/
│   └── process_compliance_work.py    # NEW: periodic sweeper (due deliveries, expiry, schedule runs)
├── views/
│   └── compliance.py                 # NEW: thin JSON views only; authorization via lib/compliance/permissions
├── tests/
│   ├── test_compliance_permissions.py
│   ├── test_compliance_holds.py
│   ├── test_compliance_retention_hold.py
│   ├── test_compliance_export_scope.py
│   ├── test_compliance_export_roundtrip.py
│   ├── test_compliance_bundle_crypto.py
│   ├── test_compliance_delivery.py
│   ├── test_compliance_tokens.py
│   ├── test_compliance_audit.py
│   └── test_compliance_schedule.py
zproject/
├── default_settings.py               # CHANGED: COMPLIANCE_EXPORT_ENABLED = False
└── urls.py                           # CHANGED: /json/compliance/... routes
zerver/openapi/
└── zulip.yaml                        # CHANGED: new compliance endpoints + changelog entries
```

**Structure Decision**: Single Django project, using existing app `zerver`. Business logic lives in `zerver/lib/compliance/` (pure helpers, reusable by actions, views, workers, and tests). State-changing entry points live in `zerver/actions/compliance.py`, following the repo's action-module convention so events and audit writes happen in one place. Views are thin. No new Django app and no separate service, because export, retention, and deletion must share transactions and the message tables with the rest of `zerver`.

## Phase Split (commit plan for implementation)

Recorded here for the `/speckit-tasks` step; implementation is not performed by this command.

1. Prep refactor: expose table writers from `zerver/lib/export.py` without behavior change.
2. Models and migration, including the audit immutability trigger (migration separate from behavior).
3. Setting `COMPLIANCE_EXPORT_ENABLED` and operator grant/revoke.
4. Holds, with the retention and deletion choke-point change and tests.
5. Audit module and refusal logging.
6. Export scope, bundle writer, crypto, and round-trip import test.
7. Job lifecycle endpoints: list, status, download link, delete.
8. Destinations and delivery worker with backoff.
9. Tokens (mint, authenticate, revoke, listing exclusion).
10. Schedules and sweeper.
11. OpenAPI and changelog documentation; help-center article if the feature is user-visible in the UI.

## Open Decisions (for review before merge)

These are the choices above that touch security, API compatibility, or product design. Each has a default in effect so work can proceed; each needs a human sign-off.

1. **Legal review**: Holds are never disclosed to custodians, including after a matter closes (spec Assumptions). Export includes all messages in an in-scope conversation, which exposes non-custodian participants' messages (FR-021). Legal must review both.
2. **Security review of tokens**: Token authorization follows the minter's current grant (Decision 3). Tokens are excluded from session and audit listings while their actions remain in the compliance trail (FR-053, FR-054).
3. **Security review of outbound delivery**: S3-compatible endpoints are customer-chosen addresses, and on-premises stores need private-network reachability. The default is HTTPS for webhooks and for S3 endpoints unless the destination explicitly opts into unencrypted transport. The private-network exception must be scoped to delivery destinations only, and a server-level allowlist or disable switch should be considered. Needs security review for SSRF exposure.
4. **Security review of encryption at rest**: Key management (where the server key comes from, rotation, and DEK wrapping) must be agreed before implementation. Default: a server secret read through the existing secrets configuration, with a key ID stored on each job so rotation is possible.
5. **Audit immutability**: Trigger-based enforcement (Decision 10) and the retention of audit rows after realm deletion need review.
6. **API design review**: New public endpoints and a new credential type under `/api/v1` need the API design process in `docs/processes/api-design.md` before the OpenAPI changes land.
7. **UI scope**: Whether owners and operators need a settings UI in this feature or whether the API alone is the first deliverable. Default: API only.
8. **Retention default**: 30-day bundle expiry for undelivered bundles (FR-043, spec Assumptions). Legal should confirm the "expire unless delivered" reading.
9. **Volume target**: 1,000,000 messages per job (FR-027). Planning default; may be revised after the Phase 1 measurement in quickstart. **Status**: The 10,000-message scale check (T064) has not been run in this increment, so there is no measured throughput yet, and the 1,000,000 target is unverified. Run the quickstart scale check before merge.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New credential type (`compliance_export` tokens) separate from `UserProfile.api_key` | Spec requires scoped, independently revocable tokens excluded from session and audit listings | Reusing `api_key` gives an unscoped, single, non-revocable-per-purpose credential and would expose the operator's full account |
| New separate compliance audit table (not `RealmAuditLog`) | Token activity must be in the compliance trail but excluded from user-visible listings; trail must be immutable | `RealmAuditLog` is shown in existing listings and has no immutability guarantee |
| New queue consumers plus a periodic sweeper | Retries with backoff, missed-run catch-up, and expiry must survive restarts | In-process timers lose state on restart and cannot meet FR-058 |
| Database trigger for audit immutability | Requirement says no product surface, including operators, can change entries | Application-level checks alone can be bypassed by any future code path or direct SQL |
