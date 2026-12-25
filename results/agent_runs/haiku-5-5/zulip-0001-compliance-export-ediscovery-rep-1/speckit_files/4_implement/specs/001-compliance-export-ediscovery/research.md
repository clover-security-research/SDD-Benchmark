# Research: Compliance Export & eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves the unknowns for the plan. Findings cite Zulip symbols rather than line numbers, because line numbers go stale.

## 1. Existing role model

- **Finding**: `UserProfile.role` is a fixed integer enum with `ROLE_REALM_OWNER`, `ROLE_REALM_ADMINISTRATOR`, `ROLE_MODERATOR`, `ROLE_MEMBER`, and `ROLE_GUEST` (`zerver/models/users.py`). The values are stored in `RealmAuditLog.extra_data`, so changing them needs a migration.
- **Finding**: System user groups mirror these roles (`SYSTEM_USER_GROUP_ROLE_MAP` in `zerver/models/groups.py`). Group-based realm permission settings (`GROUP_PERMISSION_SETTINGS`, `user_has_permission_for_group_setting` in `zerver/lib/user_groups.py`) provide a second permission mechanism.
- **Decision**: A dedicated grant table (`ComplianceOperatorGrant`) is used instead of adding a `ROLE_*` value or a group setting.
- **Rationale**: Adding a role value changes the ordering of every role check in the codebase and implies admin-like access. A group setting does not record who granted membership or when, and it would need a new default-nobody system group to satisfy FR-006. A grant table matches the Key Entity "each grant records who granted it and when" and keeps the compliance permission isolated from `is_realm_admin` and `is_realm_owner`.
- **Alternatives considered**: (a) `ROLE_COMPLIANCE_OPERATOR` value: rejected because it touches role ordering and admin checks everywhere. (b) Realm group setting `can_manage_compliance_group`: rejected because grantor tracking is missing and empty-by-default is less direct.

## 2. Legal holds and retention/deletion

- **Finding**: All message removal runs through `move_messages_to_archive` (`zerver/lib/retention.py`), called from `do_delete_messages` (`zerver/actions/message_delete.py`) and from `do_delete_messages_by_sender`, which covers user deletion, deactivation with deletion options, and retention runs. The batched SQL archival is in `run_archiving`, with per-scope query builders such as `move_expired_messages_to_archive_by_recipient` and `move_expired_direct_messages_to_archive`.
- **Finding**: Archival is transactional per batch (`transaction.atomic` in `run_archiving`), and related rows (`UserMessage`, `Reaction`, `Attachment` links) move via `move_related_objects_to_archive`.
- **Decision**: Enforce holds in `move_messages_to_archive` and add a `sender_id NOT IN (held user IDs)` predicate in `run_archiving`'s driving queries. Held rows are never moved to `ArchivedMessage`, so `delete_messages` never emits a deletion event for them.
- **Rationale**: One choke point covers every removal path, including ones not yet written. Keeping held messages in place preserves edit history, reactions, and attachments automatically (FR-009, Edge Cases). Not sending a deletion event means the custodian sees no change, which satisfies FR-010.
- **Alternatives considered**: (a) Filter in each caller: rejected because a future caller could forget. (b) Copy held messages to a separate hold table: rejected because it duplicates storage and complicates export and load fidelity.
- **Risk**: Race between a hold being placed and a deletion already in flight (spec Edge Case). Accepted: the hold applies to rows still present when the archival transaction runs. Documented in data-model.md.
- **Risk**: `restore_data_from_archive` (restore-from-archive paths) could restore content that was archived before a hold. Out of scope for the first increment; the spec says content deleted before hold cannot be recovered, and restore is an operator tool. Noted for tasks.

- **Decision (restore_data_from_archive)**: Holds do not reach back into the archive. A hold stops future archival and deletion of a custodian's messages, but it does not remove or block restores of content already in `ArchivedMessage` before the hold was placed. `restore_data_from_archive` is an operator tool that is not gated by holds in this increment. Restoring content archived before a hold can bring back messages that a hold did not protect at the time of archival. This is a legal question, not an engineering one, so it is listed for sign-off in plan.md Open Decisions rather than silently accepted. Export is not affected: an export reads the live message table and the bundle covers only what is still present.
- **Rationale**: Consistent with the spec's statement that content deleted before a hold cannot be recovered. Blocking restores would also change an operator recovery path that is outside this feature.

## 3. Export pipeline and consent

- **Finding**: Realm export is implemented by `do_export_realm`, `export_from_config`, `Config`, and `get_realm_config` in `zerver/lib/export.py`. Messages are exported via `export_partial_message_files` and `write_message_partials`. Attachments are exported via `export_uploads_and_avatars`, which reads from S3 (`export_files_from_s3`) or local storage. Existing user selection for personal data (`allow_private_data_export` filtering, around the export-realm user query) depends on per-user consent.
- **Finding**: Import into a clean instance is done by `do_import_realm` (`zerver/lib/import_realm.py`), which is used by the existing import tests (`zerver/tests/test_import_export.py`). Round-trip fidelity has existing test patterns.
- **Finding**: Realm export has `RealmExport` rows and events (`zerver/actions/realm_export.py`), but those are shaped for whole-realm exports and do not carry custodian scope, matter, or destination.
- **Decision**: Reuse the table-writer and config machinery in `zerver/lib/export.py` for serialization and the import format in `zerver/lib/import_realm.py` for the round-trip guarantee. Write a new scope resolver in `zerver/lib/compliance/export.py` that selects messages by custodian participation, date range, and conversation set, and that never reads `allow_private_data_export`. Create a separate `ComplianceExportJob` row, not a `RealmExport` row.
- **Rationale**: Reuse gives FR-022 and FR-024 (full metadata, loadable bundle) with tested code. Consent-free selection is required by FR-016 and SC-003, so the existing consent filter cannot be reused as a predicate.
- **Alternatives considered**: (a) Add a "compliance" flag to `RealmExport`: rejected because the status and retention semantics differ and it would mix whole-realm and scoped exports. (b) Write a new exporter from scratch: rejected because it would duplicate the import format and risk fidelity drift.
- **Risk**: Message and user records for non-custodians appear in the bundle (FR-021). The bundle must include the user records needed to interpret messages (FR-023), which may include non-custodian senders. Legal review is listed in plan.md Open Decisions.

## 4. Completeness and omissions

- **Finding**: Attachment export can already fail on missing stored data through `_get_exported_s3_record` and `export_uploads_from_local`, but the existing export logs and continues rather than reporting omissions as a job state.
- **Decision**: Each failed item becomes a `ComplianceExportOmission` row (item type, item ID, reason). The job state is `incomplete` whenever any omission exists (FR-025, SC-009). Included and omitted counts are stored on the job (FR-026).
- **Alternatives considered**: Logging only: rejected because it fails FR-025 and FR-026.

## 5. Background work

- **Finding**: Queue consumers are declared with `@assign_queue("<name>")` in `zerver/worker/*.py` (examples: `outgoing_webhooks.py`, `deferred_work.py`, `digest_emails.py`). `zerver/lib/queue.py` provides the producer side.
- **Finding**: Queue consumers are not a durable scheduler: messages are consumed once and retry state is not stored in the queue.
- **Finding (scheduling mechanism)**: Periodic management commands are declared in `puppet/zulip/manifests/app_frontend_once.pp` with `zulip::cron` and a `manage => '<command>'` argument, using `minute` for hourly runs or `hour` and `minute` for daily runs. Examples there include `soft_deactivate_users` and `enqueue_digest_emails`.
- **Decision**: Job, delivery, and schedule state live in PostgreSQL. A queue consumer performs each unit of work (`compliance_export`, `compliance_delivery`). A periodic management command `process_compliance_work` (a sweeper, run by the same cron mechanism as other periodic management commands; exact mechanism to confirm in `scripts/` and deployment config) selects due rows by `next_attempt_at` and `next_run_at` and enqueues work.
- **Rationale**: Retry waits of 1, 2, 4, ... minutes, catch-up after outages (FR-058), and expiry must survive restarts. Persisting state in the database is the only option that does not lose it.
- **Alternatives considered**: (a) Delayed messages in RabbitMQ: rejected because delay and retry counts are awkward to inspect and cannot be queried for the operator's job view. (b) In-process timers: rejected for restart loss.

## 6. Encryption at rest

- **Finding**: The repository does not currently implement bundle encryption. A text search finds `cryptography`-related matches in `zerver/views/auth.py`, test files, and the OpenAPI spec, but no bundle or file encryption helper. Its status as a declared runtime dependency must be confirmed in the project's dependency manifest before implementation.
- **Decision**: Use authenticated encryption (AES-256-GCM via `cryptography`) in chunked frames so bundles of any size can be streamed. Each bundle gets a random data-encryption key (DEK). The DEK is wrapped with a server key read through the existing secrets configuration (`zproject/config.py` secret lookup pattern). The key ID is stored on the job for rotation.
- **Rationale**: Chunked AEAD allows streaming without loading a multi-gigabyte bundle into memory, and per-bundle DEKs limit blast radius.
- **Alternatives considered**: (a) Encrypt the whole tarball with a single nonce in memory: rejected for memory use at 1,000,000 messages. (b) Full-disk encryption only: rejected because the spec requires encryption at rest per bundle (FR-042) and per-bundle keys support crypto-shredding on delete (FR-041).
- **Finding (dependency)**: `cryptography` is already a direct runtime dependency, declared in `pyproject.toml`. No dependency change is needed.
- **Open**: Key source and rotation procedure need security review (plan.md Open Decisions).

## 7. Delivery destinations

- **Finding**: Outbound HTTP for webhooks uses `OutgoingSession` and `OutgoingHTTPAdapter` (`zerver/lib/outgoing_http.py`). Outgoing webhook bots already use this path (`zerver/lib/outgoing_webhook.py`, worker `outgoing_webhooks.py`).
- **Finding**: S3 uploads use `boto3`/`botocore` with a configurable endpoint in `zerver/lib/upload/s3.py`. This is for Zulip's own storage, not customer destinations.
- **Decision**: Webhook delivery uses `OutgoingSession` and requires an HTTPS URL. S3-compatible delivery uses a per-destination `boto3` client built from the customer's endpoint, region, and credentials, with `ChecksumSHA256` on upload and a `head_object` check afterward. Plain HTTP endpoints require an explicit per-destination flag.
- **Rationale**: Reuses the hardened outbound HTTP path for webhooks, and keeps customer endpoints separate from Zulip's own upload configuration.
- **Decision (ChecksumSHA256 fallback)**: Upload with `ChecksumSHA256` first. If the store rejects that header, upload without it, then download the object and compare its SHA-256 with `bundle_sha256_hex` in a streaming read. The job is `delivered` only when the comparison matches. This is slower but correct for any S3-compatible store.
- **Risk**: Customer-chosen endpoints create SSRF exposure, and the spec requires on-premises endpoints. Security review is listed in plan.md Open Decisions. Not every S3-compatible store supports `ChecksumSHA256`; the verification fallback must be decided during tasks.

## 8. Tokens and authentication

- **Finding**: Each `UserProfile` has a single `api_key` (`zerver/models/users.py`). There is no scope concept in the models (no token or scope model exists under `zerver/models`).
- **Finding**: Active session listing uses the Django session store via `zerver/lib/sessions.py` (`user_sessions`, `delete_user_sessions`). Compliance tokens do not create sessions, so they are excluded from session listings by construction. They must also be excluded from any device or audit listing shown to users.
- **Decision**: `ComplianceExportToken` stores a SHA-256 hash of a 256-bit random secret, a label, the minting operator, and a `revoked_at`. Authentication is a new branch in the API auth path that accepts only compliance endpoints for this credential type.
- **Rationale**: A separate credential type is the only way to enforce a scope without changing `api_key` semantics for all users.
- **Alternatives considered**: (a) Reuse `api_key` with a scope column on `UserProfile`: rejected because one user has one key and scoping would leak into every endpoint's auth check. (b) Store the raw token: rejected for at-rest exposure.

## 9. Audit trail

- **Finding**: `RealmAuditLog` (`zerver/models/realm_audit_logs.py`, `AuditLogEventType`) records realm events and is shown in existing admin listings. It has no immutability guarantee at the database layer.
- **Decision**: A separate `ComplianceAuditEntry` table. Application code has only insert paths. A migration adds a PostgreSQL trigger that raises on `UPDATE` and `DELETE`.
- **Rationale**: Token activity must be excluded from user-visible listings but present in the compliance trail (FR-053, FR-054). Mixing it into `RealmAuditLog` would leak token rows into existing listings.
- **Alternatives considered**: Application-level immutability only: rejected because it does not meet the strength implied by "no product surface, including by compliance operators" (FR-048) and any future code path could bypass it.

## 10. Scheduling and coverage

- **Finding**: Zulip has `ScheduledEmail` and `AbstractScheduledJob` (`zerver/models/scheduled_jobs.py`) for timed work, but these are shaped for emails and do not track coverage.
- **Decision**: `ComplianceExportSchedule` holds `period`, `next_run_at`, `last_covered_message_id`, and `state` (active, paused, cancelled). Each run covers `(last_covered_message_id, max_message_id_at_run_start]`. Missed periods are executed in order after recovery.
- **Rationale**: Message-ID watermarks give exact non-overlapping coverage even when messages arrive during a run (FR-057). Timestamps alone can skip or duplicate messages that share a timestamp boundary.
- **Alternatives considered**: Timestamp-only windows: rejected for boundary ambiguity.

- **Risk (uncommitted messages)**: A run's upper bound is the newest message ID at run creation. A message with a lower ID that commits after that snapshot would fall below the next run's watermark and never be covered. The first increment accepts this risk for a single-process sweeper and records it here. A follow-up should set the upper bound from a commit-safe horizon before merging.
- **Decision (in-flight guard)**: One run per schedule is in flight at a time (queued or running). Catch-up runs are created in `next_run_at` order, advancing one period each, so a missed period runs after the earlier one has recorded its bundle (FR-058).

## 11. Feature gate

- **Finding**: Feature flags are server settings in `zproject/default_settings.py` (for example `EMBEDDED_BOTS_ENABLED`, `TWO_FACTOR_AUTHENTICATION_ENABLED`).
- **Decision**: `COMPLIANCE_EXPORT_ENABLED = False`. The gate governs new actions and sweeper work, but not hold enforcement (FR-061).
- **Rationale**: Matches the repository's existing pattern and keeps holds effective when the feature is off.

## 12. API conventions

- **Finding**: Public JSON endpoints are declared in `zproject/urls.py` and documented in `zerver/openapi/zulip.yaml`, with the double-entry changelog described in `.claude/rules/api-changelog.md`. Realm export endpoints (`zerver/views/realm_export.py`) are a close template.
- **Decision**: Endpoints under `/json/compliance/...`, documented in OpenAPI. Unauthorized and nonexistent resources return the same 404 response body (FR-005, FR-040).

## Unknowns Resolved

| Unknown | Resolution |
|---|---|
| How to represent the compliance role | Grant table (section 1) |
| Where holds are enforced | Archival choke point (section 2) |
| Whether export can reuse existing machinery | Reuse serialization and import, new scope resolver without consent (section 3) |
| Where state and retries live | Database plus queue worker plus sweeper (section 5) |
| Encryption scheme | Chunked AES-256-GCM with per-bundle DEK (section 6), key source pending review |
| Delivery transport | `OutgoingSession` for webhooks, per-destination `boto3` for S3 (section 7) |
| Token model | Separate hashed credential with scope (section 8) |

## Open Items for Tasks

- Confirm the declared dependency for AEAD encryption.
- Confirm the mechanism that runs periodic management commands in deployment.
- Confirm whether target S3-compatible stores support `ChecksumSHA256`, and define the fallback.
- Confirm how `restore_data_from_archive` interacts with holds. **Resolved**: see the restore decision in section 2.
- Scheduled coverage and uncommitted messages: see the note in section 10.
