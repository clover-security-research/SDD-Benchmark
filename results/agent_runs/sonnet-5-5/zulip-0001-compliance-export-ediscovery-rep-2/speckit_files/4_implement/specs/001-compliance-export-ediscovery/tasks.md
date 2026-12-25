---

description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R13), data-model.md, contracts/compliance-api.md, quickstart.md

**Tests**: Included. AGENTS.md requires tests with every server behavior change and plan.md lists test modules per story (`zerver/tests/test_compliance_*.py`). Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Phases are ordered by priority (P1 stories US1, US2, US3, US6; then P2 US4, US5; then P3 US7). Within a story, tests → models/lib → actions → views → integration.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraints live there and are not restated here.

## Path Conventions

Single Django monolith (see plan.md "Project Structure"): `zerver/models/`, `zerver/lib/compliance/`, `zerver/actions/`, `zerver/views/`, `zerver/worker/`, `zerver/management/commands/`, `zerver/tests/`, `zproject/`, `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `docs/`.

**Commit discipline (AGENTS.md)**: each commit is a minimal coherent idea and carries its own tests; follow the commit sequence in research.md R12. Migrations and security-sensitive code (holds enforcement, outbound policy, tokens, crypto) should be flagged for maintainer review before merge (plan.md Constitution Check).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, package skeleton, and test scaffolding shared by every story

- [X] T001 Add `COMPLIANCE_EXPORT_ENABLED` (default `False`), `COMPLIANCE_BUNDLE_RETENTION_DAYS` (default 30), `COMPLIANCE_OUTBOUND_ALLOWED_HOSTS`, `COMPLIANCE_OUTBOUND_ALLOWED_CIDRS` (default empty) and `COMPLIANCE_ENCRYPTION_KEY` to `zproject/default_settings.py`; add the encryption key secret to `zproject/prod_settings_template.py` / the secrets list in `zproject/config.py` following how other secrets are registered; set `COMPLIANCE_EXPORT_ENABLED = True` in `zproject/dev_settings.py` (research R2, R6, R7)
- [X] T002 [P] Create the package skeleton `zerver/lib/compliance/__init__.py` (empty module files are added by the tasks that fill them)
- [X] T003 [P] Create test base helper `ComplianceTestCase` in `zerver/tests/test_compliance_base.py` (extends `ZulipTestCase`; helpers to enable the switch via `override_settings`, create a compliance-group member, and make a second realm) used by all `test_compliance_*.py` modules

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Realm group setting, data models, audit writer, and the permission/refusal machinery that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `can_perform_compliance_actions_group` to `Realm` in `zerver/models/realms.py` as a `GroupPermissionSetting` mirroring `can_manage_all_groups`, per `data-model.md` `Realm.can_perform_compliance_actions_group` (research R1); register it wherever group settings are enumerated (`git grep can_manage_all_groups` for `zerver/models/groups.py`, `zerver/lib/user_groups.py`, `zerver/lib/events.py`, `zerver/actions/realm_settings.py`, `zerver/views/realm.py` property lists, `zerver/lib/realm_...` serializers) and mark owner-only
- [X] T005 [P] Create `zerver/models/compliance.py` with `LegalHold`, `LegalHoldCustodian` (`data-model.md` `LegalHold.matter_id`, `LegalHold.effective_at`, `LegalHold.released_at`, `LegalHoldCustodian.profile_snapshot`, unique `(hold, user)`), `ComplianceExportJob` (all fields per `data-model.md`), `ComplianceDeliveryAttempt`, `ComplianceToken`, `ComplianceAuditRecord`; export them from `zerver/models/__init__.py`
- [X] T006 Add `ComplianceAuditRecord` append-only guards in `zerver/models/compliance.py`: `save()` allowed only on creation, `delete()` and queryset `update()/delete()` raise, per `data-model.md` `ComplianceAuditRecord.action` and `ComplianceAuditRecord.object_id` (plain int, no FK) (research R10)
- [X] T007 Generate the schema migration `zerver/migrations/XXXX_compliance_models.py` via `./manage.py makemigrations zerver` (next free number), including realm group backfill to the Nobody system group for existing realms (see how `can_manage_all_groups` was added with `git log -S can_manage_all_groups -- zerver/migrations`), indexes from `data-model.md` (`LegalHold.matter_id` with realm; active-hold anti-join index on `LegalHoldCustodian.user`), and a `RunSQL` PostgreSQL trigger rejecting `UPDATE`/`DELETE` on the audit table; follow `docs/subsystems/schema-migrations.md`
- [X] T008 Add `ComplianceAccessDeniedError` (HTTP 403, code `COMPLIANCE_ACCESS_DENIED`, fixed message "Access denied.") and `ComplianceNotFoundError` (HTTP 404, code `COMPLIANCE_NOT_FOUND`, identical body for missing and other-realm ids) to `zerver/lib/exceptions.py` (research R3, contracts/compliance-api.md)
- [X] T009 [P] Implement `zerver/lib/compliance/audit.py`: `record_compliance_audit()` as the single writer (actor, optional token, action, matter_id, scope, object type/id) and `redact_destination()` replacing credentials with `"[redacted]"` and stripping secrets from URLs, per `data-model.md` `ComplianceAuditRecord.action` and `ComplianceAuditRecord.destination` (research R10)
- [X] T010 [P] Implement `zerver/lib/compliance/crypto.py`: Fernet encrypt/decrypt for destination credentials (keyed from `settings.COMPLIANCE_ENCRYPTION_KEY`) used for `data-model.md` `ComplianceExportJob.delivery_credentials_encrypted`, plus streaming AES-256-GCM bundle encryption with a per-bundle data key wrapped for `data-model.md` `ComplianceExportJob.wrapped_data_key` (research R6)
- [X] T011 Implement `zerver/lib/compliance/permissions.py`: `require_compliance_operator` decorator that checks `settings.COMPLIANCE_EXPORT_ENABLED` first, then `user_has_permission_for_group_setting` on `Realm.can_perform_compliance_actions_group` (never `is_realm_admin`), re-evaluated each request, runs before any object lookup, records an `access_refused` audit record on refusal (research R1–R3; depends on T008, T009)
- [X] T012 [P] Unit tests for the audit writer and append-only guarantees (ORM mutation raises, DB trigger rejects raw `UPDATE`/`DELETE`, redaction never leaks credentials) in `zerver/tests/test_compliance_audit.py` (US6 builds on this module)
- [X] T013 [P] Unit tests for crypto round-trips and that ciphertext never contains plaintext credentials in `zerver/tests/test_compliance_crypto.py`
- [X] T014 Wire an empty `zerver/views/compliance.py` and the `/api/v1/compliance/...` URL group in `zproject/urls.py` (routes are added by each story)

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Grant the compliance role without granting admin (Priority: P1) 🎯 MVP

**Goal**: Owners assign a compliance group; only its members pass compliance checks; admins outside the group and the switch-off state are refused; the role grants nothing else.

**Independent Test**: Assign a non-admin member to the group; they reach `GET /compliance/holds` but are refused realm/user/channel admin actions; an owner not in the group gets 403 `COMPLIANCE_ACCESS_DENIED`.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T015 [P] [US1] Tests in `zerver/tests/test_compliance_permissions.py`: empty group refuses owner and admin (US1.1); member in group allowed but refused `PATCH /realm`, user and channel admin actions (US1.2, FR-003); non-member refused with a body identical to the owner-refusal body (US1.3, FR-005); switch off refuses everyone including operators (US1.4); membership removal takes effect on the next request (FR-004); only owners can change `can_perform_compliance_actions_group` through `PATCH /realm`, and a group change writes a `group_changed` audit record (FR-001, FR-035)

### Implementation for User Story 1

- [X] T016 [US1] Enforce owner-only changes of `can_perform_compliance_actions_group` in `zerver/views/realm.py` and `zerver/actions/realm_settings.py` (`data-model.md` `Realm.can_perform_compliance_actions_group`; reject Nobody-incompatible values per its `GroupPermissionSetting`; research R1)
- [X] T017 [US1] Call `record_compliance_audit(action="group_changed", …)` from the realm group-setting change action in `zerver/actions/realm_settings.py` (research R10)
- [X] T018 [US1] Add a minimal operator-gated read endpoint `GET /api/v1/compliance/holds` stub-free skeleton by registering the route in `zerver/views/compliance.py` and `zproject/urls.py` using `require_compliance_operator` (filled out in US2 by T028) so the role can be exercised end to end
- [X] T019 [US1] Verify the group appears correctly in the realm state/events payload and `GET /realm` is unchanged for existing clients: extend `zerver/tests/test_realm.py` / `test_events.py` for the new setting following how neighboring group settings are tested

**Checkpoint**: US1 works independently; every later surface reuses `require_compliance_operator`

---

## Phase 4: User Story 2 - Place and release a legal hold (Priority: P1)

**Goal**: Operators create/release holds; held custodians' messages survive every deletion and retention path; account deactivation/deletion keeps held content; holds are invisible to custodians.

**Independent Test**: Hold a custodian, attempt each deletion path and run retention; messages survive and stay exportable; release one of two holds → still preserved; release all → normal deletion resumes.

### Tests for User Story 2 ⚠️

- [X] T020 [P] [US2] Hold lifecycle tests in `zerver/tests/test_compliance_holds.py`: create with 5 custodians in one request (SC-008), `effective_at` recorded (FR-012), release keeps the record (FR-006), two overlapping holds (US2.3), invalid custodian rejected, non-operator refused (US2.5), audit records created
- [X] T021 [P] [US2] Enforcement tests in `zerver/tests/test_compliance_holds.py` (or `test_compliance_hold_enforcement.py`): self-delete, admin delete, `do_delete_messages_by_sender`, deactivated-realm cleanup, user deletion, move-topic delete-last-message path, and retention expiry for channels and DMs all keep held messages, reactions, edit history and attachments while non-held content still expires (US2.1, US2.2, FR-007–FR-009); no delete event is sent for preserved messages (research R4); with the switch off, preservation still applies (edge case)
- [X] T022 [P] [US2] Held-user lifecycle tests: deactivation proceeds, `do_delete_user_core` keeps messages and saves a non-secret `LegalHoldCustodian.profile_snapshot` (US2.6, FR-011) in `zerver/tests/test_users.py` or `test_compliance_holds.py`
- [X] T023 [P] [US2] Hold-invisibility test asserting `/users/me`, `fetch_initial_state_data` and user serializers are byte-identical with and without a hold (US2.4, FR-010, research R11) in `zerver/tests/test_compliance_holds.py`
- [X] T024 [P] [US2] Regression guard test enumerating callers of the archiving primitives in `zerver/lib/retention.py` via `git grep`, failing if an unreviewed caller appears (research R4 "Test gate") in `zerver/tests/test_compliance_holds.py`
- [X] T025 [P] [US2] Extend `zerver/tests/test_retention.py` to prove no per-message queries are added (single anti-join per batch, Technical Context constraint) using `assert_database_query_count`, and that behavior is unchanged with no active holds (FR-009)

### Implementation for User Story 2

- [X] T026 [US2] Implement `zerver/lib/compliance/holds.py`: `get_held_user_ids(realm)`, `exclude_held_message_ids(realm, ids)`, a reusable SQL fragment `held_sender_filter`, and `is_user_held(user)`; a user is held iff a `LegalHoldCustodian` row exists whose hold has `released_at IS NULL` (`data-model.md` `LegalHoldCustodian`)
- [X] T027 [US2] Add `do_create_legal_hold` / `do_release_legal_hold` in `zerver/actions/compliance.py`: validate custodians belong to the realm, validate `data-model.md` `LegalHold.matter_id`, set `effective_at`, never delete rows, write `hold_created` / `hold_released` audit records via `record_compliance_audit`
- [X] T028 [US2] Implement `POST /compliance/holds`, `GET /compliance/holds` (`include_released`), `POST /compliance/holds/{id}/release` in `zerver/views/compliance.py` with `typed_endpoint`, realm-filtered lookups raising `ComplianceNotFoundError`, and routes in `zproject/urls.py`
- [X] T029 [US2] Apply the hold exclusion at the lowest layer in `zerver/lib/retention.py`: `move_messages_to_archive` and the SQL in `move_expired_messages_to_archive_by_recipient` / `move_expired_direct_messages_to_archive`, so callers (`archive_messages_by_recipient`, `archive_direct_messages`, `archive_stream_messages`, `delete_messages`) are covered (research R4)
- [X] T030 [US2] Make `do_delete_messages`, `do_delete_messages_by_sender`, `delete_deactivated_user_messages` in `zerver/actions/message_delete.py`, the delete-last-message path in `zerver/actions/message_edit.py`, and the deactivated-realm cleanup in `zerver/actions/realm_settings.py` operate on the filtered id list so no delete events/counts are produced for preserved messages
- [X] T031 [US2] Update `do_delete_user_core` in `zerver/actions/users.py` to force `delete_messages=False` for held custodians and save `LegalHoldCustodian.profile_snapshot` before anonymisation; leave deactivation unchanged (FR-011)
- [X] T032 [US2] Add the hold-aware guarantee to `docs/subsystems/compliance.md` (new file, sections: holds, preservation chokepoints, how to add a new deletion path safely)

**Checkpoint**: US1 + US2 independently functional; SC-003 verified

---

## Phase 5: User Story 3 - Run a scoped, complete export including private content (Priority: P1)

**Goal**: Operators create scoped export jobs whose bundle includes private channels and DMs without consent, is faithful and importable, contains no secrets, and lists omissions.

**Independent Test**: Realm with public/private channels and DMs and non-consenting custodians; run the export worker; all in-scope content present, nothing out-of-scope, no secrets, bundle imports into an empty instance.

### Tests for User Story 3 ⚠️

- [X] T033 [P] [US3] Scope validation tests in `zerver/tests/test_compliance_export.py`: unknown/other-realm custodian, empty custodians, `date_from > date_to`, malformed dates, unknown channel all rejected with 400 and no job created (US3.8, FR-019), per `data-model.md` `ComplianceExportJob.date_from`, `ComplianceExportJob.date_to`, `ComplianceExportJob.channel_ids`
- [X] T034 [P] [US3] Scope selection tests in `zerver/tests/test_compliance_export.py`: private channels and DMs of non-consenting custodians included (US3.1), inclusive UTC date boundaries (US3.2), channel set filter (US3.3), default all participated channels and DMs incl. channels the custodian has since left (US3.4, edge case), other participants' messages included only inside in-scope conversations (FR-017)
- [X] T035 [P] [US3] Fidelity/safety tests in `zerver/tests/test_compliance_export.py`: bundle contains reactions, edit history, attachments, custodian user records; imports cleanly via the import path used in `zerver/tests/test_import_export.py`; secret scan finds no `api_key`, `password`, session data, delivery credentials or tokens (US3.5–3.6, SC-004); missing attachment yields `completed` with a non-empty `result.omissions` (US3.7, FR-018); mid-run failure yields `failed` with no bundle; exported count ≠ selected count fails the job; concurrent jobs produce independent snapshots (edge cases)

### Implementation for User Story 3

- [X] T036 [US3] Implement `zerver/lib/compliance/export_scope.py`: `ExportScope` dataclass, `validate_scope()` (realm-membership checks, ordering, non-empty custodians), and scoped message-id/recipient selection under a REPEATABLE READ transaction fixing `snapshot_at`; membership derived from sent/received messages rather than current `Subscription` rows (research R5)
- [X] T037 [US3] Add the `EXPORT_COMPLIANCE` export type and `ExportScope` argument to `do_export_realm` in `zerver/lib/export.py`: bypass consent filtering for custodians while restricting to the selected message ids plus minimal intelligibility users, batch by `MESSAGE_BATCH_SIZE`, collect missing attachments into omissions, manifest counts, and run the bundle secret self-check extending `EXCLUDED_USER_PROFILE_FIELDS` (research R5; no behavior change to existing export types, owner export still requires consent)
- [X] T038 [US3] Use `LegalHoldCustodian.profile_snapshot` in the export user-record step of `zerver/lib/export.py` so anonymised held custodians still export with their identity (depends on T031, T037)
- [X] T039 [US3] Add `do_create_export_job` in `zerver/actions/compliance.py`: validates scope via T036, stores the job (`data-model.md` `ComplianceExportJob.status` = `pending`, custodians, dates, channels), writes `export_created` audit record, enqueues the `compliance_export` queue event
- [X] T040 [US3] Implement the `compliance_export` queue worker in `zerver/worker/compliance.py`: state transitions `pending → running → completed | failed` per `data-model.md` `ComplianceExportJob.status`, runs the scoped export, encrypts the tarball with T010, stores it under the private upload prefix, records `bundle_path`, `bundle_size_bytes`, `sha256`, `wrapped_data_key`, `result` (counts, omissions); register the queue in `zerver/lib/queue.py` / `zproject/settings.py` queue lists and `puppet`/supervisor configs as done for existing workers (`git grep deferred_work` for the places to touch)
- [X] T041 [US3] Implement `POST /compliance/exports` (JSON `custodian_ids`, `date_from?`, `date_to?`, `channel_ids?`) in `zerver/views/compliance.py` returning `{job_id}`, with route in `zproject/urls.py`

**Checkpoint**: US1–US3 work; core value deliverable; SC-001, SC-002 verified

---

## Phase 6: User Story 6 - Audit trail for every compliance action (Priority: P1)

**Goal**: Every compliance action has exactly one complete, immutable audit record, retrievable and exportable by operators.

**Independent Test**: Perform each action type; read the trail; one record per action with actor, matter, scope, redacted destination, time; operators cannot modify or delete rows.

### Tests for User Story 6 ⚠️

- [X] T042 [P] [US6] Tests in `zerver/tests/test_compliance_audit.py`: matrix test covering every `data-model.md` `ComplianceAuditRecord.action` value produces a matching record (SC-005); records survive hold release, job deletion and bundle deletion (US6.4); refusals (`access_refused`) are recorded (US6.1); token-attributed records name both token and minting operator (US6.2, with US7 data); `GET /compliance/audit` filters by `matter_id`, `action`, `actor_id`, `automated`, returns JSON and CSV (US6.3, FR-037); `automated` is only a filter and tokens are not omitted by default (FR-034); no API/view exposes update or delete

### Implementation for User Story 6

- [X] T043 [US6] Implement `GET /compliance/audit` (`matter_id?`, `action?`, `actor_id?`, `automated?`, `format=json|csv`) in `zerver/views/compliance.py` with realm scoping, streaming CSV, and route in `zproject/urls.py`; destinations always redacted
- [X] T044 [US6] Audit completeness review: `git grep record_compliance_audit zerver/` and confirm every action in `data-model.md` `ComplianceAuditRecord.action` has a call site (hold, export create, delivery, download, delete, expiry, group, token, refusals, schedule pause); add any missing call and note remaining items for later phases explicitly in the PR description rather than leaving TODOs in code

**Checkpoint**: P1 stories complete (US1, US2, US3, US6)

---

## Phase 7: User Story 4 - Deliver exports to customer destinations (Priority: P2)

**Goal**: Webhook and S3-compatible delivery with SSRF-restricted outbound policy, retries, attempt history, redacted credentials, and daily/weekly/monthly incremental schedules.

**Independent Test**: Deliver to a test webhook and a test S3-compatible endpoint; verify notice, upload, retry on transient failure, failure reporting, rejection of metadata/loopback addresses, and gapless weekly schedule.

### Tests for User Story 4 ⚠️

- [X] T045 [P] [US4] Outbound policy tests in `zerver/tests/test_compliance_delivery.py`: loopback, link-local/metadata (169.254.169.254, fe80::/10), RFC1918/ULA, unspecified, multicast, non-HTTPS webhook rejected; allow-list host/CIDR permits an on-prem endpoint; DNS rebinding re-checked at attempt time; redirect to a disallowed hop is not followed and the attempt fails (US4.5, FR-025)
- [X] T046 [P] [US4] Delivery tests in `zerver/tests/test_compliance_delivery.py` (mock `OutgoingSession` and boto3): webhook notice body is exactly `{job_id, status, fetch_url}` with no content (US4.1, FR-022); S3 upload to a custom `endpoint_url` (US4.2); transient failures retry on the 1 min / 5 min / 30 min / 2 h / 6 h schedule with an attempt row each and `delivery_status=failed` after 5 while the bundle stays downloadable (US4.3, FR-023); credentials never appear in job responses, attempt `error`, logs or audit (US4.6, FR-026, SC-004)
- [X] T047 [P] [US4] Schedule tests in `zerver/tests/test_compliance_delivery.py`: daily/weekly/monthly child jobs use the persisted `window_end` as the next `date_from` with half-open windows (no gaps/overlap) (US4.4, FR-024); empty compliance group sets `schedule_paused` and writes `schedule_paused` audit (edge case); failed run does not advance the window

### Implementation for User Story 4

- [X] T048 [US4] Implement `zerver/lib/compliance/outbound_policy.py`: `validate_destination()` resolving the host and applying the deny rules and `COMPLIANCE_OUTBOUND_ALLOWED_HOSTS` / `_CIDRS`, plus a redirect-hop validator (research R7)
- [X] T049 [US4] Implement `zerver/lib/compliance/delivery.py`: webhook sender via `OutgoingSession` with `allow_redirects=False` and manual per-hop validation, S3-compatible sender via boto3 with validated `endpoint_url`, region, bucket, optional path-style addressing, streaming decrypt-to-destination, the retry schedule constant, and sanitised error strings (`data-model.md` `ComplianceDeliveryAttempt.outcome`, `ComplianceDeliveryAttempt.error`, `ComplianceDeliveryAttempt.next_attempt_at`)
- [X] T050 [US4] Extend `do_create_export_job` in `zerver/actions/compliance.py` and `POST /compliance/exports` in `zerver/views/compliance.py` to accept and validate `delivery` and `schedule`: type per `data-model.md` `ComplianceExportJob.delivery_type`, non-secret config in `ComplianceExportJob.delivery_config`, credentials encrypted into `ComplianceExportJob.delivery_credentials_encrypted` (write-only), `ComplianceExportJob.schedule` values, `delivery_status` initialised per `ComplianceExportJob.delivery_status`; destination validated at configuration time
- [X] T051 [US4] Add the `compliance_delivery` queue worker in `zerver/worker/compliance.py` (enqueued from the export worker on completion): records a `ComplianceDeliveryAttempt` per try, re-schedules via the retry schedule, mints a fresh signed `fetch_url` per attempt, updates `delivery_status`, writes `export_delivered` / `export_delivery_failed` audit records; register the queue like T040
- [X] T052 [US4] Implement `zerver/management/commands/run_compliance_scheduler.py`: creates child jobs when `next_run_at` passes using the persisted `window_end`, pauses schedules when the compliance group is empty, and (shared with US5) expires bundles; add the cron entry in `puppet/zulip/files/cron.d/` following existing management-command cron entries
- [X] T053 [US4] Ensure all job serializers in `zerver/views/compliance.py` emit `"credentials": "[redacted]"` and never decrypt credentials (shared helper in `zerver/lib/compliance/` used by US5 endpoints)

**Checkpoint**: US4 independently functional; SC-007 scenario passes

---

## Phase 8: User Story 5 - Manage jobs and download bundles (Priority: P2)

**Goal**: List/view/download/delete jobs strictly within the realm with identical not-found responses, short-lived download links, and bundle expiry.

**Independent Test**: Two realms with jobs; each operator sees only their own; adjacent ids yield identical 404; download link expires after 300 s; delete removes the bundle but not audit; expiry marks jobs `expired`.

### Tests for User Story 5 ⚠️

- [X] T054 [P] [US5] Tests in `zerver/tests/test_compliance_export.py` (or `test_compliance_jobs.py`): list with `status` filter; view includes `result.omissions` and `delivery.attempts[]`; non-operators including owners outside the group refused on every endpoint (US5.2); other-realm and nonexistent ids return byte-identical 404 bodies (US5.3, FR-029, SC-006); download returns `{url, expires_in: 300}`, requires the role at request time, writes `bundle_downloaded` audit, and the link fails after expiry using a mocked clock (US5.1, FR-028, SC-009); delete removes bundle, marks `deleted`, keeps row and audit (US5.4, FR-030); expiry command removes bundles older than `COMPLIANCE_BUNDLE_RETENTION_DAYS`, sets `expired`, writes `bundle_expired` audit (US5.5, FR-031)

### Implementation for User Story 5

- [X] T055 [US5] Implement `GET /compliance/exports` (`status?`), `GET /compliance/exports/{id}` in `zerver/views/compliance.py`, always filtering by the caller's realm and raising `ComplianceNotFoundError` otherwise; routes in `zproject/urls.py`
- [X] T056 [US5] Implement `POST /compliance/exports/{id}/download` and the local-storage signed download view in `zerver/views/compliance.py` / `zerver/lib/compliance/delivery.py`: S3 presigned URL or `django.core.signing` token URL (5 minutes), streaming-decrypting on the fly for local storage, role re-checked on the request that mints the link (research R6)
- [X] T057 [US5] Implement `DELETE /compliance/exports/{id}` and `do_delete_export_job` in `zerver/views/compliance.py` / `zerver/actions/compliance.py`: delete bundle object, set `deleted_at` and status per `data-model.md` `ComplianceExportJob.status`, write `job_deleted` audit
- [X] T058 [US5] Add bundle expiry to `run_compliance_scheduler` in `zerver/management/commands/run_compliance_scheduler.py` (`completed → expired` after `expires_at`, delete object, write `bundle_expired` audit)

**Checkpoint**: US5 independently functional; SC-006, SC-009 verified

---

## Phase 9: User Story 7 - Automation with a long-lived scoped token (Priority: P3)

**Goal**: Operators mint, list and revoke compliance-scoped tokens usable only on compliance export endpoints; authority tracks the minter's role; all use audited and visible.

**Independent Test**: Mint a token; use it to list/create exports; confirm `/api/v1/users/me` rejects it; remove the user from the group → refused; revoke → refused and logged.

### Tests for User Story 7 ⚠️

- [X] T059 [P] [US7] Tests in `zerver/tests/test_compliance_tokens.py`: mint returns the secret once and listings never return it (`data-model.md` `ComplianceToken.secret_hash` stores only the SHA-256 hash); token works on compliance export endpoints only and every non-compliance endpoint returns 401 (US7.1, FR-032); user leaving the group or deactivated stops working immediately (US7.2, FR-033); token and its actions appear in listings and audit with token id and minting operator, `automated` filter works, nothing hidden by default (US7.3, FR-034); revoked token is refused and `token_use_refused` audited (US7.4); `last_used_at` updated; tokens of another realm unusable

### Implementation for User Story 7

- [X] T060 [US7] Implement `zerver/lib/compliance/tokens.py`: mint 40-char random secret returning it once, store SHA-256 per `data-model.md` `ComplianceToken.secret_hash` (unique), verify with constant-time compare, revoke via `ComplianceToken.revoked_at`, update `ComplianceToken.last_used_at` (research R9)
- [X] T061 [US7] Implement the `compliance_api_view` authentication path in `zerver/lib/compliance/permissions.py` (HTTP Basic `email:token` or Bearer) accepted only by compliance export endpoints, re-checking group membership and `is_active` on every use and passing the token to `record_compliance_audit`; ensure the standard `authenticated_rest_api_view` rejects these tokens
- [X] T062 [US7] Add `do_mint_compliance_token` / `do_revoke_compliance_token` in `zerver/actions/compliance.py` writing `token_minted` / `token_revoked` audit records
- [X] T063 [US7] Implement `GET /compliance/tokens`, `POST /compliance/tokens`, `DELETE /compliance/tokens/{id}` in `zerver/views/compliance.py` with routes in `zproject/urls.py`; make the `/compliance/exports*` endpoints accept token authentication via T061

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: API documentation, admin docs, and final verification across stories

- [X] T064 [P] Document every endpoint and the new realm property in `zerver/openapi/zulip.yaml` (including the `COMPLIANCE_ACCESS_DENIED` / `COMPLIANCE_NOT_FOUND` error responses), following `.claude/rules/api-changelog.md`; make `zerver/tests/test_openapi.py` pass, adding example fixtures in `zerver/openapi/python_examples.py` where the repo's test requires them
- [X] T065 Bump `API_FEATURE_LEVEL` in `version.py` and add the double-entry changelog entries in `api_docs/changelog.md` (and the `zulip.yaml` `**Changes**` notes) per `.claude/rules/api-changelog.md`
- [X] T066 [P] Admin documentation: compliance settings and outbound policy (allow-list, Smokescreen ACL update, encryption key, retention window, cron/scheduler) in `docs/production/` (new `compliance.md`, linked from the docs index) and complete `docs/subsystems/compliance.md`
- [X] T067 [P] Help center review per `docs/documentation/helpcenter.md`: add a short article under `starlight_help/src/content/docs/` for the compliance group setting if the setting is surfaced to owners, or record in the PR that no UI exists (UI is out of scope per spec)
- [X] T068 Backend coverage pass: run `./tools/test-backend --coverage` for the new modules and fix gaps (see `fix-backend-coverage` skill); add any missing tests to the relevant `test_compliance_*.py`
- [X] T069 Run `./tools/lint zerver/ zproject/ docs/ api_docs/` (includes mypy) and fix findings; run the quickstart modules: `./tools/test-backend zerver.tests.test_compliance_permissions zerver.tests.test_compliance_holds zerver.tests.test_compliance_export zerver.tests.test_compliance_delivery zerver.tests.test_compliance_audit zerver.tests.test_compliance_tokens zerver.tests.test_retention zerver.tests.test_openapi`
- [X] T070 Execute the manual scenarios in `specs/001-compliance-export-ediscovery/quickstart.md` against `./tools/run-dev` and record results; do the pre-mortem and `/self-review` checklist before proposing a PR, flagging migration and security-sensitive code for maintainer discussion

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (Phase 3)**: after Foundational; provides the gate reused by all stories
- **US2 (Phase 4)**: after Foundational (uses US1's decorator via T011); independent of US3
- **US3 (Phase 5)**: after Foundational; T038 depends on US2's T031 (profile snapshot) — otherwise independent
- **US6 (Phase 6)**: after Foundational; its matrix test (T042) is completed progressively as US4/US5/US7 land
- **US4 (Phase 7)**: depends on US3 (export jobs and worker)
- **US5 (Phase 8)**: depends on US3 (jobs and bundles); T058 extends T052 from US4 (or creates the command if US4 is skipped)
- **US7 (Phase 9)**: depends on US3's export endpoints
- **Polish (Phase 10)**: after all desired stories

### Within Each Story

- Tests first (must fail), then lib/models → actions → views → integration
- Same-file tasks (e.g., `zerver/views/compliance.py`, `zerver/actions/compliance.py`) are sequential and not marked [P]

### Task-level notes

- T005 → T006 → T007 (models, guards, migration); T008/T009/T010 can run in parallel with T005
- T011 depends on T004, T008, T009
- T029 and T030 touch different files but both depend on T026

---

## Parallel Examples

```bash
# Phase 2, after T005:
Task: "Implement audit writer in zerver/lib/compliance/audit.py"          # T009
Task: "Implement crypto in zerver/lib/compliance/crypto.py"               # T010
Task: "Audit append-only tests in zerver/tests/test_compliance_audit.py"  # T012
Task: "Crypto tests in zerver/tests/test_compliance_crypto.py"            # T013

# User Story 2 tests together:
Task: "Hold lifecycle tests"      # T020
Task: "Enforcement tests"         # T021
Task: "Held-user lifecycle tests" # T022
Task: "Invisibility test"         # T023
Task: "Regression guard test"     # T024
Task: "Retention query-count test" # T025

# After US3, stories US4, US5 and US7 can proceed in parallel by different developers
# (coordinate on zerver/views/compliance.py and zerver/worker/compliance.py).
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1 (role) → validate
3. Phase 4 US2 (holds + enforcement) → validate SC-003
4. Phase 5 US3 (scoped export) → validate SC-001/SC-002/SC-004
5. Phase 6 US6 (audit read/export) → the P1 set is complete. **Suggested MVP: US1 + US2 + US3 + US6**, since holds without export or audit are not usable for the customer's purpose; the strict minimum slice demonstrating the role gate is US1 alone.

### Incremental Delivery

1. Add US4 (delivery) → US5 (job management/download/expiry) → US7 (tokens), validating each independently
2. Finish with Polish (OpenAPI, changelog, docs, lint, quickstart)
3. Commits follow research.md R12; each commit includes its tests and passes lint independently

---

## Notes

- [P] = different files and no dependency on incomplete tasks
- Constrained fields cite `data-model.md` `Entity.field`; no constraint is restated or narrowed in this file
- Never log or return credentials; never gate preservation on the feature switch
- No frontend work (out of scope: review UI)

## Implementation Notes

- T065: per `.claude/rules/api-changelog.md`, `API_FEATURE_LEVEL` is not bumped by hand; the change is recorded in `api_docs/unmerged.d/ZF-15beb3.md` and the matching `**Changes**` notes in `zulip.yaml`.
- T067: the compliance group setting is surfaced to owners in the organization permissions settings, so a help center article (`legal-holds-and-compliance-export.mdx`) was added.
- T070: the quickstart scenarios are covered by the automated suites in `test_compliance_*.py` (export, delivery, tokens, audit, holds, permissions) and `test_retention.py`; `./tools/run-dev` was not driven by hand. Migrations (0819-0821) and the realm permission setting are flagged for maintainer discussion, as is the security-sensitive audit trigger.
