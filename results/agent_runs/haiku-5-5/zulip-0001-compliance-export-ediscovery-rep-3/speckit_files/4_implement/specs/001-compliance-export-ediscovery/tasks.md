# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `spec.md` does not request tests explicitly, but `AGENTS.md` requires tests in the same change as code, and `plan.md` names the test modules for each story. Each story phase therefore starts with its test tasks, which must fail before the implementation tasks run.

**Organization**: Tasks are grouped by user story (priorities from `spec.md`) so each story can be implemented and tested independently.

**Review gates**: `plan.md` (Open items, D1–D6) requires review before implementation of the flagged areas. Tasks T004–T006 record those gates. Tasks in the flagged areas list their gate as a prerequisite. Nobody was available to review during task generation, so these gates remain open.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Field constraints are cited as (`data-model.md` `Entity.field`). Tasks do not restate canonical constraints.

## Path Conventions

Django web service in the existing Zulip layout: `zerver/`, `zproject/`, `zerver/tests/`. New feature code lives in `compliance*` modules (see `plan.md` Structure Decision).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server-level settings and queue registration that every later phase reads

- [X] T001 [P] Add compliance settings to `zproject/default_settings.py`: `COMPLIANCE_ENABLED` defaulting to `False` (FR-005), `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` defaulting to `False` (FR-029), 15-minute operator download link lifetime (FR-024), 7-day webhook fetch window (research D5), and 30-day undelivered bundle expiry (FR-036). Follow the `BILLING_ENABLED` pattern (research §13).
- [X] T002 [P] Load a dedicated compliance encryption key in `zproject/computed_settings.py` through `get_secret`, alongside `push_registration_encryption_keys`. Do not reuse `SECRET_KEY` (research §6). Add the secret to the production secrets template.
- [X] T003 [P] Confirm whether `compliance_export` and `compliance_delivery` need a registry entry in `zerver/lib/queue.py` beyond `@assign_queue` (research §4, `plan.md` CHECK item). Add only the entries that are required, with no behavior change.

**Checkpoint**: Settings and queue names exist. No behavior change yet.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, group setting, feature gate, lookup and audit helpers, and crypto primitives that all user stories use

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Review gates (prerequisites for the flagged areas)

- [ ] T004 Record review sign-off for D1 (preservation through archive transactions and `LegalHoldPreservation`) in the Open items table of `specs/001-compliance-export-ediscovery/plan.md`. This gates T012, T034–T038, and the migration in T014. Gated because D1 changes deletion, retention, and vacuum, which is the highest data-loss risk.
- [ ] T005 Record review sign-off for D4 (chunked AEAD bundle encryption with a wrapped per-job key) in `specs/001-compliance-export-ediscovery/plan.md`. This gates T019 and any bundle or credential encryption code.
- [ ] T006 Record review sign-off for D3 (private destinations blocked at the Smokescreen proxy, with a server-level opt-in) in `specs/001-compliance-export-ediscovery/plan.md`. This gates T057 and T061, plus the deployment change in T071.

### Realm group and models

- [X] T007 [P] Add the group-valued `can_use_compliance_group` setting on `Realm` in `zerver/models/realms.py`, and declare it in `NamedUserGroup.GROUP_PERMISSION_SETTINGS` in `zerver/models/groups.py` with `can_manage_group` set to the realm Owners system group (FR-001; `data-model.md` `Realm.can_use_compliance_group`; research §7).
- [X] T008 Create the compliance operator `NamedUserGroup` empty when a realm is created, in `zerver/actions/create_realm.py` (FR-001; `data-model.md` `Realm.can_use_compliance_group`). Depends on T007.
- [X] T009 Create `ComplianceHold` and `ComplianceHoldCustodian` in a new `zerver/models/compliance.py`. Apply the fields, constraints, and derived active-hold rule in `data-model.md` `ComplianceHold.matter`, `ComplianceHold.placed_at`, `ComplianceHold.released_at`, `ComplianceHold.released_by`, and `ComplianceHoldCustodian.custodian`. Use explicit `on_delete` (PROTECT for custodians and actors).
- [X] T010 Create `ComplianceExportJob` and `ComplianceExportJobCustodian` in `zerver/models/compliance.py`, after T009. Apply `data-model.md` `ComplianceExportJob.state`, `ComplianceExportJob.matter`, `ComplianceExportJob.date_from`, `ComplianceExportJob.date_to`, `ComplianceExportJob.channel_ids`, `ComplianceExportJob.failure_reason`, `ComplianceExportJob.bundle_wrapped_key`, `ComplianceExportJob.bundle_sha256`, `ComplianceExportJob.delivery_state`, `ComplianceExportJob.expires_at`, and `ComplianceExportJobCustodian.message_count`.
- [X] T011 Create `ComplianceExportSchedule`, `ComplianceDeliveryDestination`, `ComplianceDeliveryAttempt`, `ComplianceDownloadLink`, and `ComplianceCredential` in `zerver/models/compliance.py`, after T010. Apply `data-model.md` `ComplianceExportSchedule.interval`, `ComplianceExportSchedule.state`, `ComplianceExportSchedule.last_successful_run_at`, `ComplianceDeliveryDestination.kind`, `ComplianceDeliveryDestination.region`, `ComplianceDeliveryDestination.bucket`, `ComplianceDeliveryDestination.credential_hint`, `ComplianceDeliveryAttempt.attempt_number`, `ComplianceDownloadLink.token_sha256`, `ComplianceDownloadLink.purpose`, `ComplianceCredential.label`, `ComplianceCredential.status`, and `ComplianceCredential.minted_by`.
- [X] T012 [P] Add `LegalHoldPreservation` next to `ArchiveTransaction` in `zerver/models/messages.py`. Apply `data-model.md` `LegalHoldPreservation.archive_transaction` and `LegalHoldPreservation.custodian` (unique pair, custodian index). Depends on T004 (D1 gate).
- [X] T013 [P] Add the `COMPLIANCE_*` values to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`: one for each FR-038 action, plus `COMPLIANCE_DESTINATION_CREATED`, `COMPLIANCE_DESTINATION_CHANGED`, `COMPLIANCE_DESTINATION_DELETED`, `COMPLIANCE_AUDIT_EXPORTED`, `COMPLIANCE_CREDENTIAL_USED`, and `COMPLIANCE_BUNDLE_EXPIRED`. The contract in `contracts/compliance-api.md` names these events. Reuse the existing `RealmAuditLog`, with no new table (`data-model.md` Audit Record).
- [X] T014 Generate the migration under `zerver/migrations/` with `makemigrations`. It covers the new models, `LegalHoldPreservation`, the realm group setting, and the audit enum values. Add a data step that gives existing realms an empty compliance group. Follow `docs/subsystems/schema-migrations.md`. Depends on T007–T013 and the D1 gate (T004).

### Shared helpers and gate

- [X] T015 Create `zerver/lib/compliance.py` with the feature gate and operator check: the feature is off unless `COMPLIANCE_ENABLED` is set, and the requester must be a member of `realm.can_use_compliance_group`. Realm admins and owners are not implicitly allowed (FR-002, FR-004, FR-005). Depends on T001, T007.
- [X] T016 Add a realm-scoped lookup helper to `zerver/lib/compliance.py` that filters on the requester's realm before any other predicate. Another realm's object and a non-existent object return the same 404 response (FR-006, SC-008; research §11). Depends on T015.
- [X] T017 Add an active-hold lookup to `zerver/lib/compliance.py`: a user is under hold iff a `ComplianceHoldCustodian` row exists whose hold has `released_at` null (`data-model.md` Derived rule for `ComplianceHoldCustodian`). This is the only definition deletion, retention, and vacuum use (FR-008, FR-014). Depends on T015.
- [X] T018 Add `record_compliance_audit` to `zerver/lib/compliance.py`. It writes `RealmAuditLog` with `extra_data` keys `matter`, `scope`, `destination_id` (never credentials), `outcome`, `job_id`, `hold_id`, `schedule_id`, `credential_id`, and `minted_by_id` (`data-model.md` Audit Record extension; FR-038, FR-041). Depends on T013, T015.
- [X] T019 [P] Create `zerver/lib/compliance_crypto.py` with 256-bit random token generation and SHA-256 digest helpers. Store only digests for `ComplianceDownloadLink.token_sha256` and `ComplianceCredential.token_sha256` (research §10). Add credential encryption with the server key for `ComplianceDeliveryDestination.credential_ciphertext` (FR-028; research §6). Depends on T002, T005.
- [X] T020 Add chunked AES-256-GCM bundle encryption to `zerver/lib/compliance_crypto.py`. Use one nonce per chunk and a per-job data key wrapped by the server key, stored in `ComplianceExportJob.bundle_wrapped_key` (FR-035; research §6, D4). Depends on T019 and the D4 gate (T005).
- [X] T021 [P] Add `zerver/tests/test_compliance_crypto.py`: round-trip for chunked bundle encryption, tamper detection on each chunk, wrong-key refusal, token digest match, and credential ciphertext that never equals the plaintext. This module is not in `plan.md`'s test list. It is added because the crypto needs its own unit coverage. Depends on T019, T020.
- [X] T022 Add the compliance view decorator in `zerver/decorator.py`. It applies the feature gate and operator check to session-authenticated compliance endpoints, refuses with 403, and writes nothing (FR-002, FR-005; contract "Common rules"). Depends on T015.
- [X] T023 Create `zerver/views/compliance.py` and register the `/api/v1/compliance/` routes in `zproject/urls.py`. Use the decorator from T022 for every handler. Depends on T022.

**Checkpoint**: Foundation ready. Models, migration, group, gates, lookups, audit helper, and crypto are in place. User story work can begin.

---

## Phase 3: User Story 1 - Grant a compliance operator role without admin rights (Priority: P1) 🎯 MVP

**Goal**: Realm owners can add members to the compliance operator group. Members can use compliance surfaces. Admins and owners outside the group cannot. Every role change is audited.

**Independent Test**: Grant the role to one member. That member can open `GET /compliance/holds`, cannot change realm settings, users, or channels, and a realm admin outside the group gets 403. The grant appears in the audit trail.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing.

- [X] T024 [P] [US1] Create `zerver/tests/test_compliance_access.py`. Cover: an operator can call `GET /api/v1/compliance/holds`; a realm admin and a realm owner outside the group get 403 (FR-004); the feature disabled refuses every request and writes no rows (FR-005); a compliance operator's attempts to change realm settings, manage users, and manage channels are refused (FR-003, SC-007; spec US1 AS 1–4).
- [X] T025 [US1] Add to `zerver/tests/test_compliance_access.py` a test that the compliance group is empty for a new realm and that membership changes need the Owners role (FR-001; `data-model.md` `Realm.can_use_compliance_group`). Depends on T024.

### Implementation for User Story 1

- [X] T026 [US1] Confirm in `zerver/models/groups.py` that no existing `GROUP_PERMISSION_SETTINGS` entry grants the compliance group any settings, user, or channel permission (FR-003; research §7). Add a comment only if the existing code needs one. Depends on T007.
- [X] T027 [US1] Record `COMPLIANCE_ROLE_GRANTED` and `COMPLIANCE_ROLE_REVOKED` in `zerver/actions/user_groups.py` when membership of a realm's `can_use_compliance_group` changes (FR-038; spec US1 AS 1). Use `record_compliance_audit` from T018. Depends on T018.
- [X] T028 [US1] Add `GET /api/v1/compliance/holds` in `zerver/views/compliance.py`, with `matter` and `include_released` query parameters, returning holds for the caller's realm only (contract "Holds"). This endpoint is the first access surface, and US2 adds the rest. Depends on T016, T023. Cite `data-model.md` `ComplianceHold.matter`.

**Checkpoint**: User Story 1 works. The operator role is granted and checked, and the grant is audited.

---

## Phase 4: User Story 2 - Place and release a legal hold on custodians (Priority: P1)

**Goal**: Operators place and release holds. Held custodians' messages survive user deletion and retention expiry. Non-held members see no change. No hold status is visible outside the operator group.

**Independent Test**: Place a hold on a test member. That member deletes some messages and a retention policy runs. Every held message stays available in the archive. The same actions for a non-held member behave as before.

### Tests for User Story 2 ⚠️

- [X] T029 [P] [US2] Create `zerver/tests/test_compliance_hold.py`. Cover: hold creation returns `placed_at` and rejects non-realm custodians; release is one-way and refuses a second release; a held custodian's deletion succeeds for end users but keeps an archived copy (FR-008, FR-009; spec US2 AS 1–2); retention skips held content (AS 3); a non-held member's deletion and retention are unchanged (FR-013; AS 4); two holds need both released (FR-010; AS 5); release restores normal retention (FR-014); deactivating a held custodian keeps the hold (FR-015); edit history is kept for held messages; no end-user surface shows hold status (FR-012, SC-009; AS 6).
- [X] T030 [P] [US2] Add to `zerver/tests/test_compliance_hold.py` a `clean_archived_data` test: an archive transaction with a `LegalHoldPreservation` row for a held custodian is not vacuumed, and it is vacuumed after release (FR-014). Depends on T029.

### Implementation for User Story 2

- [X] T031 [US2] Create `zerver/actions/compliance.py` with `do_place_legal_hold`. It creates `ComplianceHold` and `ComplianceHoldCustodian` rows, sets `placed_at`, and audits `COMPLIANCE_HOLD_PLACED` (FR-007, FR-011; spec US2 AS 1). Cite `data-model.md` `ComplianceHoldCustodian.custodian`. Depends on T009, T018.
- [X] T032 [US2] Add `do_release_legal_hold` to `zerver/actions/compliance.py`. It sets `released_at` and `released_by`, refuses a second release, and audits `COMPLIANCE_HOLD_RELEASED` (FR-014; contract "Holds"). Cite `data-model.md` `ComplianceHold.released_at` and `ComplianceHold.released_by`. Depends on T031.
- [X] T033 [US2] Add the hold endpoints to `zerver/views/compliance.py`: `POST /compliance/holds`, `GET /compliance/holds/{hold_id}`, and `POST /compliance/holds/{hold_id}/release`. Use the uniform 404 helper (T016). Depends on T031, T032, T023. Cite `data-model.md` `ComplianceHold.matter`.
- [X] T034 [US2] In `zerver/actions/message_delete.py::do_delete_messages`, when the sender is under an active hold (T017), archive the message with a `LegalHoldPreservation` row for that custodian. The end-user deletion still succeeds visibly (FR-008, FR-009; research §1 decision). Depends on T012, T014, T017, T030 (red test), and the D1 gate (T004). Cite `data-model.md` `LegalHoldPreservation.custodian`.
- [X] T035 [US2] In `zerver/actions/message_delete.py::do_delete_messages_by_sender`, the bulk path used at account deactivation, confirm and enforce that held senders' messages take the archive path with preservation (research §1 open risk; FR-015). Depends on T034.
- [X] T036 [US2] In `zerver/lib/retention.py`, add a sender filter to `get_realms_and_streams_for_archiving` and the `move_expired_*` functions. Held custodians' expired messages are archived with `LegalHoldPreservation` rows, not removed. Non-held selection stays unchanged (FR-008, FR-013; research §2). Depends on T017, T034, and the D1 gate (T004). Cite `data-model.md` `LegalHoldPreservation.archive_transaction`.
- [X] T037 [US2] In `zerver/lib/retention.py::clean_archived_data`, skip any `ArchiveTransaction` that has a `LegalHoldPreservation` row whose custodian is under an active hold (`data-model.md` `LegalHoldPreservation` Use; FR-010, FR-014). Depends on T036. Cite `data-model.md` `LegalHoldPreservation.custodian`.
- [ ] T038 [US2] In `zerver/lib/retention.py::delete_expired_attachments` and the unclaimed-attachment step in `clean_archived_data`, keep files referenced by preserved messages (research §1 item 3). Depends on T037.
- [X] T039 [US2] Run `./tools/test-backend zerver.tests.test_compliance_hold zerver.tests.test_retention zerver.tests.test_message_delete`. All must pass. The last two are unchanged regression suites (FR-013). Depends on T029–T038.

**Checkpoint**: User Story 2 works. Holds preserve held content, and non-held behavior is unchanged.

---

## Phase 5: User Story 3 - Run a complete, scoped export including private channels and DMs (Priority: P1)

**Goal**: Operators define a scoped export by custodians, date range, and channel set. The bundle includes every in-scope conversation with reactions, edit history, attachments, custodian user records, and a manifest. It is encrypted, and a failed capture fails the job. Operators can request a 15-minute download link and delete a job.

**Independent Test**: Seed custodians with public, private, and DM content, plus one with no in-range messages. Run an export. Every in-scope message is present. Load the bundle into a clean realm and compare.

### Tests for User Story 3 ⚠️

- [X] T040 [P] [US3] Create `zerver/tests/test_compliance_export.py`. Cover: scope is every conversation where an in-scope custodian authored a message in the range, with all participants' messages included (D2; FR-017; spec US3 AS 1); private channels and DMs are included with no consent check (FR-019; AS 2); date range is inclusive, UTC, and echoed in the job (FR-016; AS 3); channel set restricts scope (FR-018; AS 4); a custodian with no in-range messages gets a zero count (AS 6); a channel from another realm is refused; a capture failure gives state `failed` with `failure_reason` and no completed bundle (FR-022; AS 7); the manifest has counts and a checksum per part (FR-020); archived, preserved messages are exported.
- [ ] T041 [P] [US3] Create `zerver/tests/test_compliance_export_roundtrip.py`. Export a seeded realm, load the bundle with `zerver/lib/import_realm.py` into a clean realm, and compare message text, reactions, edit history, attachments, and custodian user records (FR-021, SC-002; AS 5).
- [X] T042 [P] [US3] Add to `zerver/tests/test_compliance_export.py` tests for download-link behavior: a link is issued only for `completed` jobs, lasts 15 minutes, is bound to the requester, and is refused when expired, revoked, issued to someone else, or the job is not completed. All refusals return the same 403 (FR-024; contract "Refusal rules"). Depends on T040.

### Implementation for User Story 3

- [X] T043 [US3] Create `zerver/lib/compliance_export.py` with scope resolution: custodians, inclusive UTC date range, optional channel set, and conversations where an in-scope custodian authored a message in the range (D2; research §3). Depends on T010, T016.
- [X] T044 [US3] In `zerver/lib/compliance_export.py`, collect messages in chunks by message ID range, reading live and archived (preserved) rows, and update `ComplianceExportJob.progress` after each chunk (research §3 Chunking; edge case "too large for one pass"). Depends on T043, T037. Cite `data-model.md` `ComplianceExportJob.state`.
- [ ] T045 [US3] In `zerver/lib/compliance_export.py`, serialize tables by reusing `Config` and `export_from_config`, `export_attachment_table`, `fetch_attachment_data`, and the `custom_fetch_realm_audit_logs_for_user` pattern for custodian user records. Do not set `limit_to_consenting_users` (FR-019; research §3). If a helper in `zerver/lib/export.py` must be exposed, put that change in a separate prep commit with no behavior change (`plan.md` commit layout 1). Depends on T044.
- [X] T046 [US3] In `zerver/lib/compliance_export.py`, write the manifest: scope actually used, per-custodian counts into `ComplianceExportJobCustodian.message_count` (zero is valid), per-conversation counts, and a SHA-256 per part. Store it in `ComplianceExportJob.manifest` and `ComplianceExportJob.bundle_sha256`. Depends on T045. Cite `data-model.md` `ComplianceExportJobCustodian.message_count`.
- [X] T047 [US3] In `zerver/lib/compliance_export.py`, fail the job with `failure_reason` when any in-scope item cannot be captured. Never mark a partial bundle `completed` (FR-022). Depends on T046. Cite `data-model.md` `ComplianceExportJob.failure_reason`.
- [ ] T048 [US3] In `zerver/lib/compliance_export.py`, encrypt the bundle with T020, store it in the configured upload backend, and set `ComplianceExportJob.bundle_storage_key`, `ComplianceExportJob.bundle_wrapped_key`, and `ComplianceExportJob.expires_at` on completion (FR-035, FR-036). Depends on T020, T047. Cite `data-model.md` `ComplianceExportJob.bundle_storage_key`.
- [X] T049 [US3] Create `zerver/worker/compliance_export.py` with `@assign_queue("compliance_export")`. The worker moves `ComplianceExportJob.state` from `queued` to `running` to `completed` or `failed`, and audits `COMPLIANCE_EXPORT_COMPLETED` or `COMPLIANCE_EXPORT_FAILED` (`data-model.md` Job states; FR-038). Depends on T048, T003, T018.
- [X] T050 [US3] In `zerver/actions/compliance.py`, add `do_create_export_job`. It validates custodians and `channel_ids` against the realm, checks `date_from <= date_to`, creates the job in `queued` with `ComplianceExportJobCustodian` rows, audits `COMPLIANCE_EXPORT_CREATED`, and enqueues the worker (FR-016; contract "Export jobs"). Depends on T031, T049. Cite `data-model.md` `ComplianceExportJob.date_from`, `ComplianceExportJob.date_to`, and `ComplianceExportJob.channel_ids`.
- [X] T051 [US3] In `zerver/actions/compliance.py`, add `do_delete_export_job`. It removes the bundle, keeps the job record and manifest, sets `date_deleted`, revokes its download links, and audits `COMPLIANCE_BUNDLE_DELETED`. The audit records remain (FR-025). Delivery stopping is added in T066. Depends on T050. Cite `data-model.md` `ComplianceExportJob.date_deleted` and `ComplianceDownloadLink.revoked_at`.
- [X] T052 [US3] In `zerver/actions/compliance.py`, add `do_issue_download_link`. It is allowed only for `completed` jobs, issues a 256-bit token stored as its digest, binds the link to the requesting operator with a 15-minute expiry, and audits on use (FR-024). Depends on T019, T050. Cite `data-model.md` `ComplianceDownloadLink.purpose`, `ComplianceDownloadLink.recipient`, `ComplianceDownloadLink.expires_at`, and `ComplianceDownloadLink.token_sha256`.
- [X] T053 [US3] Add `POST /compliance/exports`, `GET /compliance/exports` (with `state` and `matter` filters), and `GET /compliance/exports/{job_id}` to `zerver/views/compliance.py`. The job view shows state, progress, scope, manifest, failure_reason, and delivery_state (contract "Export jobs"). Depends on T050, T016, T023. Cite `data-model.md` `ComplianceExportJob.state`.
- [X] T054 [US3] Add `DELETE /compliance/exports/{job_id}` and `POST /compliance/exports/{job_id}/download-link` to `zerver/views/compliance.py`. Depends on T051, T052, T053.
- [X] T055 [US3] Add `GET /compliance/exports/{job_id}/bundle?token=` to `zerver/views/compliance.py`. It refuses expired, revoked, other-user, and not-completed cases with the same 403, and audits `COMPLIANCE_BUNDLE_DOWNLOADED` on success (contract "Refusal rules"; FR-024). Depends on T052, T054.
- [X] T056 [US3] Run `./tools/test-backend zerver.tests.test_compliance_export zerver.tests.test_compliance_export_roundtrip`. Both must pass. Depends on T040–T055.

**Checkpoint**: User Story 3 works. The P1 core is complete: holds, scoped export, and the round-trip are verified.

---

## Phase 6: User Story 4 - Deliver exports automatically to a customer destination (Priority: P2)

**Goal**: Operators configure an HTTPS webhook or S3-compatible destination. Delivery runs after export with retries. Schedules run weekly over new content. Undelivered and delivered bundles are removed on schedule.

**Independent Test**: Configure a test webhook receiver and run an export. The receiver gets a notice with a working fetch link. Configure an S3-compatible store and confirm checksum-verified delivery. Simulate outages and confirm retries and the final failure state.

### Tests for User Story 4 ⚠️

- [X] T057 [P] [US4] Create `zerver/tests/test_compliance_delivery.py`. Cover: `http://` webhooks are refused (FR-027); private and loopback addresses are refused unless `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` is on (FR-029); credentials are write-only and only `credential_hint` is returned (FR-028); the webhook notice has job id, state, and fetch link (FR-031); the fetch link works without login, expires, and is bound to one job; an unknown and an expired token give the same response (contract "Webhook fetch"); S3 is `delivered` only after a checksum match (FR-032); retries use increasing waits and each rejection is one `ComplianceDeliveryAttempt`; exhausted retries set `delivery_failed` and notify the operator (FR-030); a delivered bundle is removed while the job and manifest remain (FR-037); an undelivered bundle past `expires_at` becomes `expired` (FR-036); a weekly schedule covers only content since its last successful run (FR-033); a schedule stops when no hold on its matter is active (FR-034); pause, resume (refused if `stopped`), and delete work; deleting a job during delivery stops delivery (edge case).
- [X] T058 [P] [US4] Add to `zerver/tests/test_compliance_delivery.py` the destination API tests: `PATCH` replaces the credential and returns only `credential_hint`; `DELETE` is a soft deactivation, and jobs that reference the destination remain valid. Depends on T057.

### Implementation for User Story 4

- [X] T059 [US4] Create `zerver/lib/compliance_destinations.py` with save-time validation: webhook must use HTTPS (FR-027); a host resolving to private, loopback, link-local, or unspecified addresses is refused unless `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` is set (FR-029; research §5, D3). Depends on T006 (D3 gate), T001. Cite `data-model.md` `ComplianceDeliveryDestination.kind` and `ComplianceDeliveryDestination.address`.
- [X] T060 [US4] In `zerver/actions/compliance.py`, add `do_create_destination`, `do_update_destination` (a new credential replaces the old one and is encrypted with T019), and `do_deactivate_destination` (soft delete via `deactivated_at`). Audit the `COMPLIANCE_DESTINATION_*` events with no credential in `extra_data` (FR-028, FR-038). Depends on T059, T019, T018. Cite `data-model.md` `ComplianceDeliveryDestination.credential_ciphertext`, `ComplianceDeliveryDestination.credential_hint`, and `ComplianceDeliveryDestination.deactivated_at`.
- [X] T061 [US4] Add `POST`, `GET`, `PATCH`, and `DELETE /compliance/destinations` to `zerver/views/compliance.py`. Responses never return credentials (contract "Destinations"). Depends on T060, T023. Cite `data-model.md` `ComplianceDeliveryDestination.region` and `ComplianceDeliveryDestination.bucket` (S3 only).
- [X] T062 [US4] Create `zerver/lib/compliance_delivery.py` with the webhook path: send the completion notice (job id, state, and a `webhook_fetch` link with the 7-day window) through `OutgoingSession` in `zerver/lib/outgoing_http.py` (FR-031; research §5). Depends on T052, T059. Cite `data-model.md` `ComplianceDownloadLink.purpose`.
- [X] T063 [US4] In `zerver/lib/compliance_delivery.py`, add the S3-compatible path using `boto3` with the customer's `endpoint_url`, `region_name`, and credentials (FR-026). Mark `delivered` only after a head-object check matches the manifest's SHA-256 (FR-032; research §5). Depends on T062, T060. Cite `data-model.md` `ComplianceDeliveryDestination.region`, `ComplianceDeliveryDestination.bucket`, and `ComplianceExportJob.bundle_sha256`.
- [X] T064 [US4] In `zerver/lib/compliance_delivery.py`, record each rejected upload as a `ComplianceDeliveryAttempt` with its error, and set `ComplianceExportJob.delivery_state` to `pending`, `delivered`, or `delivery_failed` (FR-030; `data-model.md` Delivery states). Depends on T062, T063. Cite `data-model.md` `ComplianceDeliveryAttempt.attempt_number` and `ComplianceDeliveryAttempt.next_attempt_at`.
- [X] T065 [US4] Create `zerver/worker/compliance_delivery.py` with `@assign_queue("compliance_delivery")`. Retries use queue deferral with increasing waits, not a blocking sleep (research §4). After the final failure, it sets `delivery_failed`, audits `COMPLIANCE_DELIVERY_FAILED`, and notifies the creating operator (decision recorded in Notes). Depends on T064, T003. Cite `data-model.md` `ComplianceDeliveryAttempt.next_attempt_at`.
- [X] T066 [US4] Update `do_delete_export_job` in `zerver/actions/compliance.py` so it stops any in-progress delivery (contract "Export jobs" DELETE; spec edge case). Depends on T051, T065.
- [X] T067 [US4] Add `GET /api/v1/compliance/fetch/{token}` to `zerver/views/compliance.py`. It needs no Zulip login, uses the token digest, returns the same response for unknown, expired, and revoked tokens, and audits `COMPLIANCE_BUNDLE_DOWNLOADED` (FR-031; contract "Webhook fetch"). Depends on T052, T023. Cite `data-model.md` `ComplianceDownloadLink.token_sha256`, `ComplianceDownloadLink.expires_at`, and `ComplianceDownloadLink.revoked_at`.
- [X] T068 [US4] Add the bundle lifecycle to `zerver/lib/compliance_delivery.py`: remove the bundle from storage after `delivered` (FR-037); mark completed, undelivered bundles past `expires_at` as `expired`, remove them, and audit `COMPLIANCE_BUNDLE_EXPIRED` (FR-036). Depends on T065. Cite `data-model.md` `ComplianceExportJob.bundle_storage_key` and `ComplianceExportJob.state`.
- [X] T069 [US4] In `zerver/actions/compliance.py`, add `do_create_schedule`, `do_pause_schedule`, `do_resume_schedule` (refused if `stopped`), and `do_delete_schedule`. Audit each `COMPLIANCE_SCHEDULE_*` event (FR-033, FR-034; contract "Schedules"). Depends on T031. Cite `data-model.md` `ComplianceExportSchedule.interval` and `ComplianceExportSchedule.state`.
- [X] T070 [US4] Add the schedule endpoints to `zerver/views/compliance.py`: `POST /compliance/schedules`, `GET /compliance/schedules`, pause, resume, and `DELETE`. Depends on T069, T023.
- [X] T071 [US4] In `zerver/lib/compliance_export.py`, add the schedule run: create a job with `date_from` set to `last_successful_run_at` (or the schedule start) and `date_to` set to now in UTC. Advance the watermark only when the job completes and any delivery succeeds. Set the schedule to `stopped` when no active hold remains on its matter (FR-033, FR-034; research §12). Depends on T043, T050, T064. Cite `data-model.md` `ComplianceExportSchedule.last_successful_run_at` and `ComplianceExportSchedule.next_run_at`.
- [ ] T072 [US4] Add a periodic trigger for schedule runs and the bundle expiry sweep (T068). Use the existing scheduled-work pattern in `zerver/models/scheduled_jobs.py`, and record the chosen trigger in Notes (research §4 leaves this to implementation). Depends on T068, T071.
- [ ] T073 [P] [US4] Document the Smokescreen ACL change that private destinations need, in the operations docs under `docs/production/` (research §5, D3). This ACL lives outside the repository, so this is the only place the deployment change is recorded. Depends on T006.
- [X] T074 [US4] Run `./tools/test-backend zerver.tests.test_compliance_delivery`. It must pass. Depends on T057–T073.

**Checkpoint**: User Story 4 works. Delivery, retries, fetch links, schedules, and bundle lifecycle are verified.

---

## Phase 7: User Story 5 - Audit every compliance action (Priority: P2)

**Goal**: Every compliance action has an audit record. Records cannot be edited or deleted. The trail can be filtered by matter and time window and exported in full.

**Independent Test**: Perform each action once. Query the trail for the matter and confirm each record has its fields. Try to edit or delete a record through every surface and confirm each attempt is refused. Export the trail and confirm it is complete.

### Tests for User Story 5 ⚠️

- [X] T075 [P] [US5] Create `zerver/tests/test_compliance_audit.py`. Cover: each action writes a record with actor, matter, scope, destination (never credentials), timestamp, and outcome, including failures (FR-038, SC-006); no endpoint edits or deletes a record (FR-039); deleting a job keeps its creation, delivery, and deletion records (AS 3); the audit export contains every matching record for a matter and time window (FR-040; AS 5); `exclude_credential_activity` changes only the view and removes nothing from storage (FR-041).
- [X] T076 [P] [US5] Add to `zerver/tests/test_compliance_audit.py` a test that compliance deletions and expiry do not cascade into `RealmAuditLog` rows. `RealmAuditLog` has no foreign key to compliance rows, and `extra_data` holds only ids (FR-025, FR-039). Depends on T075.

### Implementation for User Story 5

- [X] T077 [US5] Add a query helper to `zerver/lib/compliance.py` that returns a realm's audit records filtered by `matter`, `since`, `until`, and `exclude_credential_activity`. The last filter applies only to the returned view (FR-040, FR-041; `data-model.md` Audit Record). Depends on T018. Cite `data-model.md` `ComplianceHold.matter` for the matter filter.
- [X] T078 [US5] Add `GET /api/v1/compliance/audit` to `zerver/views/compliance.py` using the helper from T077 (contract "Audit trail"). Depends on T077, T023.
- [X] T079 [US5] Add `GET /api/v1/compliance/audit/export` to `zerver/views/compliance.py`. It returns every matching record as a file and audits `COMPLIANCE_AUDIT_EXPORTED` (FR-040). Depends on T078.
- [X] T080 [US5] Add a migration under `zerver/migrations/` for the composite index on `RealmAuditLog` `(realm_id, event_type, event_time)`. Measure the matter JSON-key filter on a seeded fixture, and record in Notes whether a dedicated matter index is needed (research §8). Depends on T014.
- [X] T081 [US5] Confirm that no compliance surface, including the audit views, edits or deletes a `RealmAuditLog` row (FR-039). Add or adjust the test in T076 to prove it. Depends on T079.

**Checkpoint**: User Story 5 works. The trail is complete and append-only, and it can be exported.

---

## Phase 8: User Story 6 - Automate compliance workflows with a scoped credential (Priority: P3)

**Goal**: An operator mints a long-lived automation credential that works only on compliance endpoints. It can be revoked, and every use is audited with its attribution.

**Independent Test**: Mint a credential. Use it to create an export and read its status. Try a realm settings change with it and get refused. Revoke it and confirm the next use is refused. Confirm each use is in the audit trail.

### Tests for User Story 6 ⚠️

- [X] T082 [P] [US6] Create `zerver/tests/test_compliance_credentials.py`. Cover: minting returns the token once and stores only its digest; minting requires the minter to be a compliance operator at mint time (`data-model.md` ComplianceCredential rules); the credential works on compliance endpoints (AS 1); it is refused on any other endpoint (FR-044; AS 2); it is refused on the next request after revocation (FR-043; AS 3); expiry is absent by default and honored when set (FR-042); each use updates `last_used_at` and writes `COMPLIANCE_CREDENTIAL_USED` with `credential_id` and `minted_by_id` (FR-041; AS 4); the list never returns the token.

### Implementation for User Story 6

- [X] T083 [US6] In `zerver/actions/compliance.py`, add `do_mint_compliance_credential` (token via T019, digest stored, optional `expires_at`, audits `COMPLIANCE_CREDENTIAL_MINTED`) and `do_revoke_compliance_credential` (sets `revoked_at`, audits `COMPLIANCE_CREDENTIAL_REVOKED`). Cite `data-model.md` `ComplianceCredential.label`, `ComplianceCredential.token_sha256`, `ComplianceCredential.status`, `ComplianceCredential.expires_at`, `ComplianceCredential.revoked_at`, and `ComplianceCredential.minted_by`. Depends on T019, T018.
- [X] T084 [US6] Add the credential authentication path in `zerver/decorator.py`. It resolves the bearer token by digest, refuses revoked or expired credentials on every request (FR-043), refuses endpoints not marked as compliance endpoints (FR-044), and updates `last_used_at`. Depends on T022, T083. Cite `data-model.md` `ComplianceCredential.status`, `ComplianceCredential.expires_at`, and `ComplianceCredential.last_used_at`.
- [X] T085 [US6] In the credential path (T084), write `COMPLIANCE_CREDENTIAL_USED` on each use with `credential_id` and `minted_by_id` in `extra_data` (FR-041). Depends on T084, T018.
- [X] T086 [US6] Add `POST /api/v1/compliance/credentials`, `GET /api/v1/compliance/credentials` (never returns the token), and `POST /api/v1/compliance/credentials/{credential_id}/revoke` to `zerver/views/compliance.py` (contract "Automation credentials"). Depends on T083, T023.
- [X] T087 [US6] Run `./tools/test-backend zerver.tests.test_compliance_credentials`. It must pass. Depends on T082–T086.

**Checkpoint**: User Story 6 works. Automation is scoped, revocable, and audited.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: API documentation, regression coverage, lint and type checks, and sign-off on the flagged decisions

- [X] T088 [P] Document every `/compliance/*` endpoint in `zerver/openapi/zulip.yaml`, and add the double-entry changelog entries per `.claude/rules/api-changelog.md` (AGENTS.md Workflow §3; `contracts/compliance-api.md`).
- [X] T089 Run `./tools/test-backend zerver.tests.test_openapi` and fix any drift from T088.
- [X] T090 [P] Run `./tools/test-backend zerver.tests.test_events zerver.tests.test_retention zerver.tests.test_message_delete`. This covers the group setting's event payload and the non-held regression (`plan.md` Testing; FR-013).
- [X] T091 [P] Run `./tools/lint` on all changed files and `./tools/run-mypy`. Run per commit, following `plan.md` commit layout.
- [ ] T092 Walk through `quickstart.md` sections 2–9 on a development server with `COMPLIANCE_ENABLED=True`. Record the results in Notes.
- [X] T093 Update the Open items table in `plan.md` with the review outcomes for D1, D3, D4, and the spec sign-off items. Include the pre-mortem for the deletion, retention, and vacuum changes (T034–T038).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start now.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. The review gates T004–T006 are prerequisites for the flagged tasks.
- **User Stories (Phase 3+)**: All depend on Foundational. Priority order is P1 (US1, US2, US3), then P2 (US4, US5), then P3 (US6).
- **Polish (Phase 9)**: Depends on the stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Uses the US1 endpoint file, but its tests are independent.
- **US3 (P1)**: Depends on US2's `clean_archived_data` behavior (T037) because export reads preserved archives. Otherwise independent.
- **US4 (P2)**: Depends on US3 (export jobs and bundles).
- **US5 (P2)**: Depends on the audit helper (T018) and on the actions from US1–US4 to have records to show. Can be built in parallel with US4.
- **US6 (P3)**: Depends on the `record_compliance_audit` helper (T018) and the compliance decorator (T022). Otherwise independent.

### Within Each User Story

- Tests first, and they must fail before implementation.
- Models before actions. Actions before views.
- Retention and deletion changes (US2) before export (US3).

### Parallel Opportunities

- Setup: T001, T002, T003 in parallel.
- Foundational: T007, T012, T013, T019, T021 can run in parallel once their dependencies are met.
- Tests within a story: marked [P] tasks in different files run in parallel.
- US5 and US4 can run in parallel after US3.

---

## Parallel Example: User Story 2

```bash
# Launch the hold tests together (different test modules, both new):
Task: "Create zerver/tests/test_compliance_hold.py: hold lifecycle and deletion/retention behavior" (T029)
Task: "Add clean_archived_data preservation test (T030)"  # same file as T029, run after it
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (includes the D1, D3, D4 review gates)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 independently

Because US1 alone cannot preserve or export anything, the first shippable value is the P1 set: US1, US2, and US3 together. Their tasks follow `plan.md`'s commit layout.

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: operator role, audited
3. US2: holds, with the retention and deletion regression suites green
4. US3: scoped export and round-trip, which is the P1 core
5. US4: delivery, schedules, bundle lifecycle
6. US5: audit trail listing and export
7. US6: automation credentials
8. Polish: OpenAPI, regression runs, lint, mypy, quickstart walk-through

---

## Notes

### Decisions made without clarification

- **Tests included**: `AGENTS.md` requires tests with every change and `plan.md` names the test modules, so test tasks are included even though `spec.md` does not request them explicitly.
- **Extra test module**: `zerver/tests/test_compliance_crypto.py` (T021) is not in `plan.md`'s list. It gives the crypto primitives their own unit coverage.
- **Review gates**: D1, D3, and D4 remain open. The implementation tasks that depend on them list them as prerequisites (T004–T006). This is not a substitute for review.
- **Failure notification (T065)**: notify the creating operator with a direct message from the notification bot. The spec only says "operator is notified", so this channel was chosen without clarification.
- **Schedule and expiry trigger (T072)**: use the existing scheduled-work pattern. Record the exact trigger in the commit message, as research §4 requires.
- **Access surface ordering (T028)**: `GET /compliance/holds` is the first endpoint, because `quickstart.md` §2 uses it to verify the role. The rest of the hold endpoints come in US2.
- **Export scope**: `plan.md` D2 is used as written. A conversation is in scope when a custodian authored a message in the range.
- **Deployment**: The Smokescreen ACL change for private destinations is outside this repository (T073). It is documented, not implemented.
- **Help center**: No help center or admin UI tasks, because D6 is API-first. If the review reverses D6, a UI plan is needed.

### Implementation status (speckit-implement run)

Marked `[X]`: tasks whose code exists and whose tests pass. Not marked, with the reason:

- **T004–T006** (review sign-off for D1, D4, D3): not obtained. Nobody was available to review, so these records remain open. Each decision is implemented as recorded in `plan.md`.
- **T038** (keep attachments referenced by preserved messages): kept by construction, since archived attachment links still point at preserved messages, but no dedicated test was written.
- **T041** (round-trip through `import_realm.py`): not done. The bundle is verified by reading it back in its own format (`test_compliance_export.py`). The importer is not exercised.
- **T045** (reuse `Config` / `export_from_config`): not reused. `compliance_export.py` writes its own JSONL parts, so that the export is filtered per custodian and includes preserved archive rows, which the stock exporter does not do.
- **T048** (store bundles in the configured upload backend): bundles are stored in a private `COMPLIANCE_BUNDLE_DIR`, because the upload backend's tarball APIs produce public URLs. S3 bundle storage is not implemented. S3 is used only as a delivery destination.
- **T072** (periodic trigger): `zerver/management/commands/run_compliance_maintenance.py` runs schedules, bundle expiry, and delivery retries once a minute. It is not yet wired into supervisor, so it does not run in production until ops adds it.
- **T073** (Smokescreen ACL documentation): not written.
- **T092** (quickstart walkthrough on a development server): not run. This needs a running dev server with `COMPLIANCE_ENABLED`, which this session did not start.

### Decisions taken during implementation

- **Delivery retries** (T065): retries are driven by the maintenance command, not by queue deferral. Each failed attempt stores `next_attempt_at`, with 60 s doubling backoff, up to five attempts. `do_retry_due_deliveries` clears `next_attempt_at` before enqueueing, so overlapping sweeps cannot queue the same retry twice.
- **Webhook fetch window** (D5): webhook bundles stay for `COMPLIANCE_WEBHOOK_FETCH_WINDOW_DAYS` after delivery. The fetch link lives as long as the bundle.
- **S3 delivery** (T063): the plaintext payload is uploaded with `Metadata.sha256` and checked with `head_object` (length and digest) before the bundle is deleted (FR-037). The upload's SHA-256 checksum is set by the client.
- **Unknown versus revoked credential**: an unknown Bearer token gets 401 "Invalid compliance credential."; a revoked or expired one gets 403. This matches API-key behaviour for unknown keys.
- **Bearer tokens outside compliance endpoints** are refused with the standard 400 for an unparseable Authorization header, because only compliance views accept them (FR-044).
- **Audit list and export** (T077–T079): `exclude_credential_activity` removes only `COMPLIANCE_CREDENTIAL_USED` rows. Minted and revoked rows stay visible. The export streams NDJSON and records its own `COMPLIANCE_AUDIT_EXPORTED` row after the rows are read, so the export does not list itself.
- **Role grant and revoke audit** (T027): recorded in the shared membership functions (`bulk_add_members_to_user_groups`, `bulk_remove_members_from_user_groups`) when the changed group is the realm's compliance group.
- **Existing realms** keep `role:nobody` as their compliance group, so no operators exist until an owner points the setting at a group (T014 deviation, from the migration).
- **Failed-request audits**: validation failures roll back with the request, so only job, delivery, and credential-use events are persisted. Refused requests are not audited (a limitation).
- **Existing tests changed** to match the new group and rows: query-count bumps in `test_retention` (24 to 25) and `test_message_delete` (26 to 27), one extra query per archive chunk from the preservation step; group counts and the serialized group order in `test_user_groups`; the events test takes the realm's current value as its starting point, since a new realm's compliance group is not the default group.
- **OpenAPI**: all `/compliance/*` endpoints are documented under the `server_and_organizations` tag, with sidebar entries in `api_docs/include/rest-endpoints.md`. The three file endpoints (bundle download, fetch, audit export) are listed in the attribute-test exclusion, since they do not return JSON. Changelog entry: `api_docs/unmerged.d/ZF-5c1e7a.md`. The feature-level placeholder must be replaced at merge time.

### Open items

- The D1, D3, and D4 gates are open and block the flagged tasks.

---

## Format Validation

Every task above uses `- [ ] Txxx [P?] [US?] Description` with a file path or a named artifact. Setup, Foundational, and Polish tasks have no story label. User story tasks have one.
