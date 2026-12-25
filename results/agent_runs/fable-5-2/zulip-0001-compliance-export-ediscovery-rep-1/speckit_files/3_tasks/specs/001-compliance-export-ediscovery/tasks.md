---

description: "Task list for the Compliance Export & eDiscovery API feature"
---

# Tasks: Compliance Export & eDiscovery API

**Input**: Design documents from `/specs/001-compliance-export-ediscovery/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md names a test
module for every story, quickstart.md states what each module must
demonstrate, and the repository rules in `AGENTS.md` require tests in the same
commit as the code they cover. Test tasks are therefore listed with each
story and land together with that story's implementation, not strictly before
it.

**Organization**: Tasks are grouped by user story. Stories are in the spec's
priority order (US1, US2 are P1; US3, US4, US5 are P2; US6 is P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow the layout in plan.md
("Project Structure"): `zerver/models/`, `zerver/lib/`, `zerver/actions/`,
`zerver/views/`, `zerver/tests/`, `zproject/`, `web/`, `docs/`,
`starlight_help/`.

Short references used in task descriptions:

- **R1 to R14**: decisions in `specs/001-compliance-export-ediscovery/research.md`.
- **`contracts/<file>`**: files in `specs/001-compliance-export-ediscovery/contracts/`.
- **`data-model.md` `Entity.field`**: the canonical definition of that field
  in `specs/001-compliance-export-ediscovery/data-model.md`. Field types,
  lengths, nullability, enum values, and rules are taken from there and are
  not repeated here.

## Review gates (not tasks)

plan.md ("Review gates before implementation") lists six items that need a
human decision: the security review, the Data & Retention working group
review, reconciliation with PRD §6.5, the departure from PRD §6.6, visibility
of role holders, and Zulip Cloud plan gating. No task below can close them.
The tasks proceed on the defaults plan.md assumes; nothing should be merged
until the gates are closed. T082 carries them into the pull request.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here.

1. **Test tasks are included**, for the reasons under "Tests" above.
2. **`ComplianceExportJob` is built up across stories.** data-model.md
   defines it as one table, but three of its foreign keys point at models
   that belong to later stories. US2 creates the table without them; US4
   adds the delivery and schedule fields (T049) and US6 adds the token field
   (T069), each with its own migration. This avoids creating tables in US2
   that nothing uses until later.
3. **US1's independent test is completed in US2.** The spec's test for US1
   lists compliance export jobs, but the job table and its endpoints belong
   to US2 in plan.md's sequence. US1 verifies the role with the
   authorization helper and decorators directly (T017); the end-to-end
   "operator gets an empty list, administrator is refused" check is part of
   T033.
4. **All `AuditLogEventType` values are added once, in Phase 2** (T005),
   since they are one contiguous block in one file. Each `do_*` action
   writes its own audit row from the story that introduces it (FR-045); US5
   adds retrieval and refusal records.
5. **The hourly command and its cron entry are created in US2** (T030),
   because bundle expiry and starting waiting jobs need them. plan.md lists
   the cron entry with US4; US3, US4, and US6 each extend the command.
6. **The two prep refactors from plan.md step 1 are in Phase 2** to keep
   plan.md's commit order, although only US2 and later need them.

<!-- Sample tasks from the template have been replaced with the tasks below. -->

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the starting point and add the server configuration every later phase reads

- [ ] T001 Confirm the development environment is provisioned and record a clean baseline by running the regression set listed in `specs/001-compliance-export-ediscovery/quickstart.md` ("Automated validation", second `./tools/test-backend` line) plus `./tools/test-js-with-node`
- [ ] T002 Add the eight `COMPLIANCE_EXPORT_*` and `COMPLIANCE_TOKEN_*` settings with the defaults in `contracts/server-configuration.md` to `zproject/default_settings.py`, document them in `zproject/prod_settings_template.py`, and reject at startup the values that contract says are rejected in `zproject/computed_settings.py`
- [ ] T003 Add `compliance_export_secret_key` to `scripts/setup/generate_secrets.py` and load it in `zproject/computed_settings.py` (R6, R10), with the test settings needed for `./tools/test-backend` in `zproject/test_extra_settings.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared pieces that every story writes to or builds on

**⚠️ CRITICAL**: T004, T005, and T006 block every user story. T007 and T008 are no-behavior-change prep that blocks US2 and the stories that depend on it.

- [ ] T004 [P] Add `ComplianceOperatorRequiredError` (code `COMPLIANCE_OPERATOR_REQUIRED`) and `ComplianceExportDisabledError` (code `COMPLIANCE_EXPORT_DISABLED`) with their `ErrorCode` values to `zerver/lib/exceptions.py`, with the status codes and messages in `contracts/rest-api.md` ("Authorization classes")
- [ ] T005 [P] Add the nineteen event types defined in data-model.md `AuditLogEventType` (values 1101 to 1119, names exactly as listed there) to `zerver/models/realm_audit_logs.py`
- [ ] T006 Create `zerver/lib/compliance.py` with one function that writes a compliance `RealmAuditLog` row, accepting only the `extra_data` keys listed in data-model.md "Audit record (`RealmAuditLog` row)" and storing object references as plain ids (FR-046, FR-049); cover it in new `zerver/tests/test_compliance_audit.py` (depends on T005)
- [ ] T007 [P] Prep refactor with no behavior change in `zerver/lib/export.py`: extract the seams that let a caller supply the message id set and the table allowlist (R5); `zerver/tests/test_import_export.py` and `zerver/tests/test_realm_export.py` must pass unmodified
- [ ] T008 [P] Add private bundle store, read (streaming), and delete methods under `compliance_exports/<realm_id>/<random>/` to `zerver/lib/upload/base.py`, `zerver/lib/upload/local.py`, and `zerver/lib/upload/s3.py` (R6; `contracts/server-configuration.md` "Storage"), with tests in `zerver/tests/test_upload_local.py` and `zerver/tests/test_upload_s3.py`

**Checkpoint**: Foundation ready. US1 can start; it gates the other stories.

---

## Phase 3: User Story 1 - Owner delegates compliance work without granting administration (Priority: P1) 🎯 MVP

**Goal**: An owner-assigned compliance role that is empty by default, grants nothing else, and is the single gate for every compliance capability, together with the server-level switch.

**Independent Test**: An owner sets `can_manage_compliance_group` to a non-administrator; an administrator who is not an owner cannot; named groups, subgroups, guests, and bots are rejected as values; the authorization helper accepts the operator and refuses everyone else, and refuses everyone when `COMPLIANCE_EXPORT_ENABLED` is off; the operator is still refused on administrator endpoints. (The "list export jobs" half of the spec's test becomes runnable with T033; see decision 3.)

### Implementation for User Story 1

- [ ] T009 [US1] Add the flag defined in data-model.md `GroupPermissionSetting.require_direct_user_members` to `zerver/lib/types.py`, expose it through `get_server_supported_permission_settings` and enforce the validation data-model.md gives under `Realm` ("Validation") in `zerver/lib/user_groups.py` (R1), with tests in `zerver/tests/test_user_groups.py`
- [ ] T010 [US1] Add the setting defined in data-model.md `Realm.can_manage_compliance_group` to `zerver/models/realms.py` (`REALM_PERMISSION_GROUP_SETTINGS`), with the add-nullable, backfill-to-Nobody, make-non-null migrations data-model.md describes in `zerver/migrations/`, and make new realms get the default wherever existing group settings are initialized (depends on T009)
- [ ] T011 [US1] Require an owner to change `can_manage_compliance_group` in `zerver/views/realm.py`, and write a `COMPLIANCE_ROLE_MEMBERSHIP_CHANGED` row with `added_user_ids` and `removed_user_ids` through the T006 function from `zerver/actions/realm_settings.py` (`contracts/rest-api.md` "Role"; FR-002, FR-045)
- [ ] T012 [US1] Report the setting in `POST /register` and `realm` `update_dict` events in `zerver/lib/events.py` and `zerver/lib/event_schema.py`, with `zerver/tests/test_events.py` coverage
- [ ] T013 [US1] Document the `PATCH /realm` parameter, the `realm_can_manage_compliance_group` register field, the event field, and `require_direct_user_members` in `zerver/openapi/zulip.yaml`, with the changelog entry in `api_docs/changelog.md` and the `API_FEATURE_LEVEL` bump in `version.py`, following `.claude/rules/api-changelog.md` (R14)
- [ ] T014 [US1] Add `access_compliance_operator` plus the `require_compliance_operator` and `require_compliance_operator_or_owner` decorators to `zerver/lib/compliance.py`: check `settings.COMPLIANCE_EXPORT_ENABLED`, then `has_permission("can_manage_compliance_group")`, in the order `contracts/rest-api.md` gives; expose the underlying check for background callers; add the shared realm-scoped object lookup that raises one "Invalid compliance object ID" error for both "other organization" and "does not exist" (FR-003, FR-005, FR-006, FR-007)
- [ ] T015 [P] [US1] Add `can_manage_compliance_group` to the organization permissions panel using the existing group-setting pill widget restricted to user pills, editable by owners only, hidden when the server setting is off (R13): `web/src/settings_config.ts`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/group_permission_settings.ts`, `web/src/state_data.ts`, `web/src/server_events_dispatch.js`, `web/templates/settings/organization_permissions_admin.hbs`
- [ ] T016 [US1] Node tests for T015 in `web/tests/settings_org.test.cjs`, `web/tests/settings_data.test.cjs`, and `web/tests/dispatch.test.cjs`, with fixtures in `web/tests/lib/example_realm.cjs` and `web/tests/lib/example_settings.cjs`; verify the panel with the `/visual-test` skill per `.claude/rules/ui-testing.md`
- [ ] T017 [US1] Create `zerver/tests/test_compliance_role.py` covering the `test_compliance_role` row of the quickstart.md table (using the decorators on a test view for the cases that need an endpoint), acceptance scenarios 1 to 6 of US1 as far as they do not need a token, and the owner-only and audit cases in `zerver/tests/test_realm.py`
- [ ] T018 [P] [US1] Document the role: new `docs/production/compliance-exports.md` (server switch, settings from T002, the secret from T003, who can assign the role, that role holders are visible to all users) linked from `docs/production/index.md`; update `starlight_help/src/content/docs/user-roles.mdx` and `starlight_help/src/content/docs/manage-permissions.mdx` per `docs/documentation/helpcenter.md`

**Checkpoint**: The role can be assigned, is enforced by one helper, and is audited.

---

## Phase 4: User Story 2 - Operator runs a complete, scoped export and retrieves it (Priority: P1)

**Goal**: Create a scoped export, watch its status, download the encrypted bundle through a 5-minute link, and delete it; the bundle is complete for its scope, free of credentials, and importable.

**Independent Test**: In a realm with public channels, private channels, and direct messages, create an export for two custodians and a date range; the bundle contains exactly the in-scope conversations, no forbidden field name, and imports into a clean realm (quickstart.md "2. Export and download").

### Implementation for User Story 2

- [ ] T019 [US2] Create `ComplianceExportJob` in new `zerver/models/compliance.py` with its migration in `zerver/migrations/`, export it from `zerver/models/__init__.py`, and add its tables to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`. Fields, indexes, and state rules as defined in data-model.md: `ComplianceExportJob.realm`, `ComplianceExportJob.requested_by`, `ComplianceExportJob.custodians`, `ComplianceExportJob.channels`, `ComplianceExportJob.include_direct_messages`, `ComplianceExportJob.date_range_start`, `ComplianceExportJob.date_range_end`, `ComplianceExportJob.matter_reference`, `ComplianceExportJob.status`, `ComplianceExportJob.failure_reason`, `ComplianceExportJob.result`, `ComplianceExportJob.bundle_path`, `ComplianceExportJob.bundle_nonce`, `ComplianceExportJob.wrapped_bundle_key`, `ComplianceExportJob.sha256sum_hex`, `ComplianceExportJob.tarball_size_bytes`, `ComplianceExportJob.bundle_expires_at`, `ComplianceExportJob.date_requested`, `ComplianceExportJob.date_started`, `ComplianceExportJob.date_completed`, `ComplianceExportJob.date_failed`, `ComplianceExportJob.date_deleted`. Task-specific narrowing: this task defines only the `status` values REQUESTED, STARTED, SUCCEEDED, FAILED, EXPIRED, DELETED; the delivery states and the remaining fields arrive in T049 and T069 (decision 2)
- [ ] T020 [US2] Add `ComplianceExportScope` and its validation to `zerver/lib/compliance.py`, applying the rules in data-model.md `ComplianceExportJob` ("Validation at creation") and the edge cases in spec.md (duplicates collapsed, empty list rejected, deactivated users and organization bots allowed, cross-realm accounts rejected, one error message for unknown and foreign ids); add the job serializer producing the job object in `contracts/rest-api.md` without the destination, schedule, and token keys (FR-015, FR-023)
- [ ] T021 [US2] Create `zerver/lib/compliance_export.py` with the in-scope message id selection over live `Message` rows defined in R4: direct message conversations by participation, channels by subscription intervals reconstructed from `RealmAuditLog`, the channel set as an intersection, `date_sent` range with inclusive start and exclusive end, and the list of requested channels that contributed nothing (FR-016, FR-017). Resolve the two R4 "to confirm in implementation" points (1:1 direct message `Recipient` representation; query plans)
- [ ] T022 [US2] In `zerver/lib/compliance_export.py`, write the bundle through the T007 seams from the table allowlist in `contracts/bundle-format.md`: custodians as full records, other participants as stubs, only contributing channels, the minimum organization rows the importer needs (established by the T034 round trip, per R5 "Risk"), `compliance_manifest.json`, and the job `result` with counts, `empty`, `out_of_scope_channel_ids`, and `not_included` (FR-018, FR-020, FR-021, FR-022)
- [ ] T023 [US2] In `zerver/lib/compliance_export.py`, scan every JSON file for the forbidden key names in `contracts/bundle-format.md` ("Fields never included") before the tarball is sealed and fail the job with `credential_check_failed` on a hit (FR-019)
- [ ] T024 [P] [US2] Create `zerver/lib/compliance_storage.py`: secretstream encryption of the tarball with a per-bundle key, wrapping of that key with `compliance_export_secret_key`, store and delete through the T008 methods, streaming decryption, and `TimestampSigner` download tokens bound to job id and data-model.md `ComplianceExportJob.bundle_nonce` with the lifetime from `COMPLIANCE_EXPORT_DOWNLOAD_LINK_SECONDS` (R6; FR-027, FR-029)
- [ ] T025 [US2] Create `zerver/actions/compliance.py` with `do_create_compliance_export` (row, `COMPLIANCE_EXPORT_CREATED` audit row, and queue event to `high_latency_queue_name()` in one transaction), `do_issue_compliance_export_download_link` (`COMPLIANCE_EXPORT_DOWNLOAD_LINK_ISSUED`), and `do_delete_compliance_export` (removes ciphertext, wrapped key, and nonce; keeps the row; `COMPLIANCE_EXPORT_DELETED`), following the transitions in data-model.md `ComplianceExportJob` ("States") (FR-024, FR-028)
- [ ] T026 [US2] Add `handle_compliance_export_event` to `zerver/actions/compliance.py`: re-check authorization with the T014 function and fail with `not_authorized` if it fails; mark a job already started as failed with `worker_interrupted`; run T021 to T024 with `processes=1`; re-read the job status at the phase boundaries in R7 and discard output if it was deleted; remove partial output on any error; write `COMPLIANCE_EXPORT_COMPLETED` or `COMPLIANCE_EXPORT_FAILED`; set `bundle_expires_at` from `COMPLIANCE_EXPORT_RETENTION_DAYS` (FR-005, FR-025, FR-026)
- [ ] T027 [US2] Dispatch the `compliance_export` event type to `handle_compliance_export_event` in `zerver/worker/deferred_work.py` and `zerver/worker/deferred_work_high_latency.py`, the way `realm_export` is dispatched
- [ ] T028 [US2] Enforce limits (R7; FR-030): `COMPLIANCE_EXPORT_MAX_CONCURRENT_PER_REALM` at worker start (the job stays `waiting`), `COMPLIANCE_EXPORT_MAX_REQUESTS_PER_DAY` at creation (code `RATE_LIMIT_HIT`), and the message-count and upload-size ceiling the API-triggered organization export uses (`too_large`), in `zerver/actions/compliance.py` and `zerver/lib/compliance.py`
- [ ] T029 [US2] Create `zerver/views/compliance.py` and register in `zproject/urls.py`, each behind `require_compliance_operator`: `POST /compliance/exports` (without `delivery` and `schedule`), `GET /compliance/exports` (filters, `anchor`, `limit`), `GET /compliance/exports/{job_id}`, `DELETE /compliance/exports/{job_id}`, `POST /compliance/exports/{job_id}/download`; and the unauthenticated `GET /compliance/exports/bundle/{token}` that re-reads the job on every request and returns an undifferentiated 404 for every failure listed in `contracts/rest-api.md`. List and read write no audit row (FR-047)
- [ ] T030 [US2] Create `zerver/management/commands/process_compliance_exports.py` with two steps from R8: start waiting jobs, and expire bundles past `bundle_expires_at` (remove ciphertext and wrapped key, write `COMPLIANCE_EXPORT_BUNDLE_EXPIRED`); it does neither when `COMPLIANCE_EXPORT_ENABLED` is off. Add the hourly cron entry in `puppet/zulip/manifests/app_frontend_once.pp` and list the command in `docs/production/management-commands.md`
- [ ] T031 [US2] Document the six endpoints from T029 in `zerver/openapi/zulip.yaml` from `contracts/rest-api.md` ("Export jobs"), with `api_docs/changelog.md` and `version.py` updates and the sidebar entry the API docs require; `zerver/tests/test_openapi.py` must pass

### Tests for User Story 2

- [ ] T032 [P] [US2] Create `zerver/tests/test_compliance_export.py` covering the `test_compliance_export` row of the quickstart.md table and US2 acceptance scenarios 1 to 5 and 9, including an export that matches nothing and a custodian who was in a private channel for only part of the range
- [ ] T033 [P] [US2] Create `zerver/tests/test_compliance_jobs.py` covering the `test_compliance_jobs` row of the quickstart.md table and US2 acceptance scenarios 7, 8, 10, and 11; add to `zerver/tests/test_compliance_role.py` the end-to-end cases from US1's independent test (operator gets `{"exports": []}`, administrator without the role is refused) and one test that iterates every URL pattern under `compliance/` and asserts refusal when `COMPLIANCE_EXPORT_ENABLED` is off
- [ ] T034 [US2] Add to `zerver/tests/test_import_export.py` a round-trip test per scope shape (custodians only, with date range, with channel set) that imports the bundle into a fresh realm and reads the conversations (acceptance scenario 6; SC-004), and a completeness test modeled on the `NON_EXPORTED_TABLES` assertion that fails when a table or sensitive-looking field has no explicit allow or exclude decision (plan.md "Risks and pre-mortem")
- [ ] T035 [P] [US2] Extend `docs/production/compliance-exports.md` (bundle storage, encryption, retention, limits, the hourly command, losing the secret key), cross-reference it from `docs/production/export-and-import.md`, and add `starlight_help/src/content/docs/compliance-exports.mdx` with its sidebar entry per `docs/documentation/helpcenter.md`

**Checkpoint**: US1 and US2 together are a usable product: an operator can export and retrieve.

---

## Phase 5: User Story 3 - Operator places and releases a legal hold (Priority: P2)

**Goal**: Content of custodians under an active hold survives deletion, retention, and account removal, is visible only through compliance exports, and returns to normal rules after release.

**Independent Test**: Place a hold on a custodian, delete one of their messages, let retention expire another, run the vacuum, export, and find both in the bundle; release the hold, run the command and the vacuum, and confirm the content is gone (quickstart.md "3. Hold").

### Implementation for User Story 3

- [ ] T036 [US3] Add `ComplianceLegalHold`, `ComplianceLegalHoldCustodian`, and `ComplianceHeldAttachment` to `zerver/models/compliance.py` and the flag to `zerver/models/messages.py`, with migrations in `zerver/migrations/`, exports in `zerver/models/__init__.py`, and `NON_EXPORTED_TABLES` entries in `zerver/lib/export.py`. Fields, constraints, and indexes as defined in data-model.md: `ComplianceLegalHold.realm`, `ComplianceLegalHold.matter_reference`, `ComplianceLegalHold.custodians`, `ComplianceLegalHold.placed_by`, `ComplianceLegalHold.placed_at`, `ComplianceLegalHold.released_by`, `ComplianceLegalHold.released_at`; `ComplianceLegalHoldCustodian.hold`, `ComplianceLegalHoldCustodian.user_profile`, `ComplianceLegalHoldCustodian.realm`; `ComplianceHeldAttachment.realm`, `ComplianceHeldAttachment.path_id`, `ComplianceHeldAttachment.file_name`, `ComplianceHeldAttachment.content_type`, `ComplianceHeldAttachment.size`, `ComplianceHeldAttachment.owner`, `ComplianceHeldAttachment.message_ids`, `ComplianceHeldAttachment.create_time`, `ComplianceHeldAttachment.removed_at`; `ArchiveTransaction.protected_for_legal_hold`
- [ ] T037 [US3] Create `zerver/lib/compliance_holds.py` with the "user is under hold" lookup and the held-content predicates over `ArchivedMessage` and attachments (sender is a held custodian, or the recipient is a direct message conversation that includes one), as plan.md "Legal hold" defines; the predicates do not consult `COMPLIANCE_EXPORT_ENABLED` (R2)
- [ ] T038 [US3] Add `do_place_legal_hold` and `do_release_legal_hold` to `zerver/actions/compliance.py` applying the rules in data-model.md `ComplianceLegalHold` ("Rules"), writing `COMPLIANCE_HOLD_PLACED` and `COMPLIANCE_HOLD_RELEASED` rows, and sending no events and no notifications (FR-008, FR-012, FR-013)
- [ ] T039 [US3] Add `POST /compliance/holds`, `GET /compliance/holds`, and `POST /compliance/holds/{hold_id}/release` to `zerver/views/compliance.py` and `zproject/urls.py` behind `require_compliance_operator`, with the hold serializer in `zerver/lib/compliance.py`, per `contracts/rest-api.md` ("Holds") (FR-014)
- [ ] T040 [US3] In `clean_archived_data` in `zerver/lib/retention.py`, before deleting a batch of expired transactions, move held `ArchivedMessage` rows to a new transaction as data-model.md `ArchiveTransaction.protected_for_legal_hold` specifies; the rest of the batch is deleted as today (R3 enforcement point 1; FR-009, FR-011)
- [ ] T041 [US3] In `remove_attachment` in `zerver/lib/attachments.py` and in `zerver/management/commands/delete_old_unclaimed_attachments.py`, keep the stored file of held content and record a `ComplianceHeldAttachment` row while removing the user-visible `Attachment` row as today; exclude held files from upload quota accounting (R3 enforcement point 2; FR-010, FR-012)
- [ ] T042 [US3] Carry out the R3 "to confirm in implementation" audit: `git grep` for direct `.delete()` calls on `Message`, `ArchivedMessage`, `Attachment`, and `ArchivedAttachment` querysets outside the paths in the R3 table, and route any user-reachable one through T040 or T041 in `zerver/lib/retention.py` or `zerver/lib/attachments.py`; record paths found to be out of scope in `docs/production/compliance-exports.md`
- [ ] T043 [US3] Add the hold-release step from R8 to `zerver/management/commands/process_compliance_exports.py`: clear both flags on `protected_for_legal_hold` transactions with no held rows left, and delete `ComplianceHeldAttachment` rows and files no longer held; this step runs even when `COMPLIANCE_EXPORT_ENABLED` is off (`contracts/server-configuration.md` "Scheduled work")
- [ ] T044 [US3] Extend `zerver/lib/compliance_export.py` to select in-scope held `ArchivedMessage` rows and `ComplianceHeldAttachment` files, write them in the same record format as live ones, and report them as `deleted_message_ids` in `compliance_manifest.json` and `deleted_message_count` in the job `result` (R5; FR-018)
- [ ] T045 [US3] Document the three hold endpoints in `zerver/openapi/zulip.yaml` with `api_docs/changelog.md` and `version.py` updates

### Tests for User Story 3

- [ ] T046 [P] [US3] Create `zerver/tests/test_compliance_holds.py` covering the `test_compliance_holds` row of the quickstart.md table and US3 acceptance scenarios 1 to 9: one test per user-facing deletion route under hold asserting exportability after the vacuum; two holds with one released; removal after the last release; `/register` state, API responses, events, and upload space totals for the custodian compared with and without a hold
- [ ] T047 [P] [US3] Extend `zerver/tests/test_retention.py`, `zerver/tests/test_attachments.py`, and `zerver/tests/test_delete_unclaimed_attachments.py` to show that without a hold the vacuum and attachment cleanup remove exactly what they remove today, and that an administrator's own `protect_from_deletion` is never cleared by release
- [ ] T048 [P] [US3] Add `starlight_help/src/content/docs/legal-holds.mdx` with its sidebar entry, update `starlight_help/src/content/docs/message-retention-policy.mdx` and `starlight_help/src/content/docs/delete-a-message.mdx`, and extend `docs/production/compliance-exports.md` (what is held, what is not, interaction with `archive_messages`, `restore_messages`, `scrub_realm`, `delete_realm`, and user deletion, per `contracts/server-configuration.md`)

**Checkpoint**: Holds preserve content invisibly and exports include it.

---

## Phase 6: User Story 4 - Operator has exports delivered automatically (Priority: P2)

**Goal**: A completed export is pushed to an S3-compatible bucket or announced with a signed HTTPS notice, with bounded retries, and can recur on a schedule; destinations on internal addresses are rejected unless the server operator allowed them.

**Independent Test**: Bucket delivery to a mocked object store arrives; a completion notice arrives and verifies; destinations that are not HTTPS or resolve to loopback, link-local, private, or metadata addresses are rejected with no connection made (quickstart.md "4. Delivery").

### Implementation for User Story 4

- [ ] T049 [US4] Add `ComplianceExportDestination` and `ComplianceExportSchedule` to `zerver/models/compliance.py`, add the delivery fields to `ComplianceExportJob`, with migrations in `zerver/migrations/` and `NON_EXPORTED_TABLES` entries in `zerver/lib/export.py`. Fields and state rules as defined in data-model.md: `ComplianceExportDestination.realm`, `ComplianceExportDestination.type`, `ComplianceExportDestination.endpoint_url`, `ComplianceExportDestination.region`, `ComplianceExportDestination.bucket`, `ComplianceExportDestination.key_prefix`, `ComplianceExportDestination.encrypted_credentials`, `ComplianceExportDestination.created_by`, `ComplianceExportDestination.date_created`; `ComplianceExportSchedule.realm`, `ComplianceExportSchedule.owner`, `ComplianceExportSchedule.custodians`, `ComplianceExportSchedule.channels`, `ComplianceExportSchedule.include_direct_messages`, `ComplianceExportSchedule.matter_reference`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.frequency_days`, `ComplianceExportSchedule.status`, `ComplianceExportSchedule.suspended_reason`, `ComplianceExportSchedule.window_start`, `ComplianceExportSchedule.last_successful_run_end`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.date_created`, `ComplianceExportSchedule.date_deleted`; `ComplianceExportJob.destination`, `ComplianceExportJob.schedule`, `ComplianceExportJob.delivery_failure_category`, `ComplianceExportJob.delivery_attempts`, `ComplianceExportJob.next_delivery_attempt_at`, `ComplianceExportJob.date_delivered`, and the DELIVERED and DELIVERY_FAILED values of `ComplianceExportJob.status`
- [ ] T050 [US4] Create `zerver/lib/compliance_delivery.py` with `validate_compliance_destination()` per R9 layer 1 and `contracts/completion-notice.md` ("Destination rules"), reading the operator's `[http_proxy] allow_addresses` and `allow_ranges` through a setting computed in `zproject/computed_settings.py`; add `ComplianceDestinationNotAllowedError` (code `COMPLIANCE_DESTINATION_NOT_ALLOWED`, no detail about what the host resolved to) to `zerver/lib/exceptions.py` (FR-032)
- [ ] T051 [US4] In `zerver/lib/compliance_delivery.py`, encrypt and decrypt destination secrets with `SecretBox` under `compliance_export_secret_key` into data-model.md `ComplianceExportDestination.encrypted_credentials`, generate the notice signing secret, and add the destination serializer whose only output is the serialized form data-model.md gives for `ComplianceExportDestination` (R10; FR-034)
- [ ] T052 [US4] In `zerver/lib/compliance_delivery.py`, send the completion notice with `OutgoingSession(role="compliance_export")`, no redirects, a 10-second timeout, and the body and `X-Zulip-Compliance-Signature` header in `contracts/completion-notice.md`; refuse when production has no outgoing proxy (R9 layer 2; FR-033, FR-036)
- [ ] T053 [US4] In `zerver/lib/compliance_delivery.py`, push the decrypted bundle with a `boto3` client built only from the destination's values (explicit credentials, `endpoint_url`, path-style addressing, proxy configuration, never the server's own storage settings), using the object key, metadata, and operations in `contracts/completion-notice.md` ("Bucket push") (FR-031, FR-033)
- [ ] T054 [US4] In `zerver/lib/compliance_delivery.py`, map every notice and bucket outcome to the fixed categories and the temporary or permanent classification in R9 and the outcome tables of `contracts/completion-notice.md`, never storing or logging response bodies, headers, or destination exception text (FR-035). Resolve the R9 "to confirm in implementation" point on how proxy denials surface through `botocore`
- [ ] T055 [US4] Add `handle_compliance_export_delivery_event` to `zerver/actions/compliance.py` and dispatch `compliance_export_delivery` in `zerver/worker/deferred_work.py` and `zerver/worker/deferred_work_high_latency.py`: queue the first attempt when a job with a destination completes, re-check authorization and re-validate the destination before every attempt, apply the retry schedule in `contracts/completion-notice.md` bounded by `COMPLIANCE_EXPORT_MAX_DELIVERY_ATTEMPTS`, write one `COMPLIANCE_EXPORT_DELIVERED` or `COMPLIANCE_EXPORT_DELIVERY_FAILED` row per final outcome, and null one-off destination credentials at the final state (FR-037)
- [ ] T056 [US4] Accept `delivery` and `schedule` on `POST /compliance/exports` in `zerver/views/compliance.py` and `do_create_compliance_export` in `zerver/actions/compliance.py`: validate the destination before any row exists, return `delivery_signing_secret` once and `schedule_id`, write `COMPLIANCE_SCHEDULE_CREATED`, include `destination` in the job serializer and audit rows (address and bucket only), and extend `do_delete_compliance_export` to stop pending delivery and remove one-off destination credentials (FR-028, FR-034, FR-038)
- [ ] T057 [US4] Add `do_take_over_compliance_export_schedule` and `do_delete_compliance_export_schedule` to `zerver/actions/compliance.py` with the transitions in data-model.md `ComplianceExportSchedule` ("State") and their audit rows, and the endpoints `GET /compliance/export_schedules`, `POST /compliance/export_schedules/{schedule_id}/take_over`, and `DELETE /compliance/export_schedules/{schedule_id}` in `zerver/views/compliance.py` and `zproject/urls.py` per `contracts/rest-api.md` ("Schedules") (FR-039)
- [ ] T058 [US4] Extend `zerver/management/commands/process_compliance_exports.py` with the remaining R8 steps in order: suspend schedules whose owner fails authorization (`COMPLIANCE_SCHEDULE_SUSPENDED`, `owner_not_authorized`), create jobs for due schedules covering `(last_successful_run_end, run_time]` and advance that only when a run completes, queue due delivery retries, and on expiry abandon a pending retry with category `expired`
- [ ] T059 [US4] Document the `delivery` and `schedule` parameters, the `destination` object, and the three schedule endpoints in `zerver/openapi/zulip.yaml` with `api_docs/changelog.md` and `version.py` updates

### Tests for User Story 4

- [ ] T060 [P] [US4] Create `zerver/tests/test_compliance_delivery.py` covering the `test_compliance_delivery` row of the quickstart.md table and US4 acceptance scenarios 1 to 10, using `responses` and the S3 mocks the upload tests use: rejection at save and at delivery for each forbidden address class with no outbound request made, a redirect not followed, the retry schedule stopping at the limit with the bundle still downloadable, no credential in any response, audit row, or captured log line, consecutive schedule windows, and suspension and take-over
- [ ] T061 [P] [US4] Extend `docs/production/compliance-exports.md` with delivery (the outgoing proxy requirement, allowing an on-premises object store through `[http_proxy]`, that development mode has only the application check, failure categories, retries, schedules) and add delivery, notice verification, and schedules to `starlight_help/src/content/docs/compliance-exports.mdx`

**Checkpoint**: Exports reach customer destinations without manual handling.

---

## Phase 7: User Story 5 - Auditor confirms what happened (Priority: P2)

**Goal**: Operators and owners can retrieve a complete, filterable, immutable compliance audit trail, including refused attempts.

**Independent Test**: Perform one of each compliance action available, retrieve `GET /compliance/audit_log`, and find each exactly once with actor, time, matter, scope, and destination and no credentials; a user who is neither operator nor owner is refused.

### Implementation for User Story 5

- [ ] T062 [US5] Add the audit record serializer and query to `zerver/lib/compliance.py`: only event types 1101 to 1119, mapped to the `event_type` names in `contracts/rest-api.md` ("Audit trail"), inapplicable keys omitted, filters for time range, exact matter reference, actor, and event types, newest first with `anchor` and `limit` and `found_oldest`. Resolve the R12 "to confirm in implementation" point on index use
- [ ] T063 [US5] Add `GET /compliance/audit_log` to `zerver/views/compliance.py` and `zproject/urls.py` behind `require_compliance_operator_or_owner`; reading writes no record, and no endpoint updates or deletes records (FR-048, FR-049)
- [ ] T064 [US5] Record refusals: in `zerver/lib/compliance.py`, when an authenticated user of the realm fails authorization on create-export or download, write `COMPLIANCE_REQUEST_REFUSED` with `refused_action` before raising and outside any transaction that would roll back, limited by a dedicated rate-limit domain added to `zproject/default_settings.py` (`DEFAULT_RATE_LIMITING_RULES`); mark the two views in `zerver/views/compliance.py`; record the background case (requester lost the role before a run or delivery) from `zerver/actions/compliance.py` (R12; FR-045)
- [ ] T065 [US5] Document `GET /compliance/audit_log` in `zerver/openapi/zulip.yaml` with `api_docs/changelog.md` and `version.py` updates

### Tests for User Story 5

- [ ] T066 [US5] Extend `zerver/tests/test_compliance_audit.py` to cover the `test_compliance_audit` row of the quickstart.md table and US5 acceptance scenarios 1 and 3 to 6 for every action implemented so far: exactly one record per action, no credential or message content in any record, records surviving deletion of the job, hold, and schedule, listing and status polling writing nothing, refusal records rate limited, and each filter
- [ ] T067 [P] [US5] Add a test to `zerver/tests/test_audit_log.py` (or `zerver/tests/test_import_export.py` where the organization export of `RealmAuditLog` is tested) confirming existing audit log consumers handle the new event types
- [ ] T068 [P] [US5] Add the audit trail (who can read it, filters, what each record contains, that it cannot be altered) to `starlight_help/src/content/docs/compliance-exports.mdx` and `docs/production/compliance-exports.md`

**Checkpoint**: Every compliance action so far is retrievable from the audit trail.

---

## Phase 8: User Story 6 - External system drives compliance work with a scoped token (Priority: P3)

**Goal**: A bearer token limited to the five export job operations, acting as its minter, listed without its value, and dead on revocation, expiry, role loss, or deactivation.

**Independent Test**: Mint a token, create an export and read its status with it, see it refused on a non-compliance request and on hold and token endpoints, revoke it and see it refused everywhere (quickstart.md "5. Token").

### Implementation for User Story 6

- [ ] T069 [US6] Add `ComplianceToken` to `zerver/models/compliance.py` and the token reference to `ComplianceExportJob`, with migrations in `zerver/migrations/` and the `NON_EXPORTED_TABLES` entry in `zerver/lib/export.py`. Fields and validity rule as defined in data-model.md: `ComplianceToken.realm`, `ComplianceToken.minted_by`, `ComplianceToken.description`, `ComplianceToken.token_digest`, `ComplianceToken.date_created`, `ComplianceToken.expires_at`, `ComplianceToken.last_used`, `ComplianceToken.revoked_at`, `ComplianceToken.revoked_by`, `ComplianceToken.expiry_audited`; `ComplianceExportJob.compliance_token`
- [ ] T070 [US6] Add token generation (`zcx_<token id>_<43 url-safe random characters>`, only the digest stored per data-model.md `ComplianceToken.token_digest`), constant-time verification, the validity rule from data-model.md `ComplianceToken`, the throttled update of data-model.md `ComplianceToken.last_used`, and the token serializer with the `status` values in `contracts/rest-api.md` ("Tokens") to `zerver/lib/compliance.py` (R11; FR-041, FR-042)
- [ ] T071 [US6] Add the `allow_compliance_token` view flag to `rest_dispatch` in `zerver/lib/rest.py`: accept `Authorization: Bearer zcx_…` only on flagged views under `/api/v1`, set the request's user to the minter, run the T014 helper, and record the token on `RequestNotes` in `zerver/lib/request.py`; every unflagged view and every `/json` view answers `401` `UNAUTHORIZED` (FR-040)
- [ ] T072 [US6] Flag the five job operations from T029 with `allow_compliance_token` in `zproject/urls.py`; in `zerver/views/compliance.py` and `zerver/actions/compliance.py`, reject `schedule` on token requests, set data-model.md `ComplianceExportJob.compliance_token`, and add `compliance_token_id` to every audit row written during a token request, including refusals (FR-044)
- [ ] T073 [US6] Add `do_mint_compliance_token` and `do_revoke_compliance_token` to `zerver/actions/compliance.py` (`COMPLIANCE_TOKEN_MINTED`, `COMPLIANCE_TOKEN_REVOKED`; lifetime bounded by `COMPLIANCE_TOKEN_DEFAULT_LIFETIME_DAYS` and `COMPLIANCE_TOKEN_MAX_LIFETIME_DAYS`) and the endpoints `POST /compliance/tokens` (operator), `GET /compliance/tokens` (operator or owner), and `DELETE /compliance/tokens/{token_id}` (minter or owner; other operators get the shared not-found error) in `zerver/views/compliance.py` and `zproject/urls.py` (FR-043)
- [ ] T074 [US6] Add the token-expiry step from R8 to `zerver/management/commands/process_compliance_exports.py`: one `COMPLIANCE_TOKEN_EXPIRED` row per expired token, guarded by data-model.md `ComplianceToken.expiry_audited`
- [ ] T075 [US6] Document the bearer credential, the three token endpoints, and `compliance_token_id` on jobs and audit records in `zerver/openapi/zulip.yaml` with `api_docs/changelog.md` and `version.py` updates

### Tests for User Story 6

- [ ] T076 [P] [US6] Create `zerver/tests/test_compliance_tokens.py` covering the `test_compliance_tokens` row of the quickstart.md table and US6 acceptance scenarios 1 to 5, including a test that iterates every URL pattern in `zproject/urls.py` and asserts the token is rejected everywhere except the five job operations (plan.md "Risks and pre-mortem")
- [ ] T077 [US6] Extend `zerver/tests/test_compliance_audit.py` with US5 acceptance scenario 2 and US6 acceptance scenario 6: token actions attributed to the minter and marked with the token, ten status polls writing nothing, token create, download, and delete each recorded once, and records surviving token revocation; extend `zerver/tests/test_compliance_role.py` with the token half of US1 acceptance scenario 5
- [ ] T078 [P] [US6] Add automation tokens (minting, the five permitted operations, listing, revocation, expiry) to `starlight_help/src/content/docs/compliance-exports.mdx` and `docs/production/compliance-exports.md`

**Checkpoint**: All six user stories are functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span every story

- [ ] T079 [P] Add a cross-story test to `zerver/tests/test_compliance_audit.py` that runs the whole quickstart.md walkthrough sequence under captured logging and asserts no access key, signing secret, token value, or download URL appears in any log line, response, or audit row (SC-005)
- [ ] T080 Run the full "Automated validation" block of `specs/001-compliance-export-ediscovery/quickstart.md` (`./tools/lint`, both `./tools/test-backend` lines, `./tools/test-js-with-node`, `./tools/test-migrations`) and bring backend coverage to complete for every new file under `zerver/` using the `/fix-backend-coverage` skill
- [ ] T081 Run the "Manual walkthrough" sections 1 to 5 of `specs/001-compliance-export-ediscovery/quickstart.md` against `./tools/run-dev` and fix any divergence between behavior and `contracts/rest-api.md` in `zerver/views/compliance.py` or `zerver/openapi/zulip.yaml`
- [ ] T082 Run the `/self-review` skill over the branch, confirm each commit follows plan.md "Implementation sequence" and passes lint and tests on its own, and draft the pull request description with the `/pr-description` skill, listing the six open review gates from `specs/001-compliance-export-ediscovery/plan.md` and the unverified "Production-like checks" from quickstart.md as items for human reviewers

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. T004 to T006 block all stories; T007 and T008 block US2.
- **US1 (Phase 3)**: Depends on T004 to T006. Blocks every other story, because every compliance endpoint and background run goes through T014 and the setting from T010.
- **US2 (Phase 4)**: Depends on US1, T007, T008.
- **US3 (Phase 5)**: Depends on US1. T044 and the export assertions in T046 also depend on US2.
- **US4 (Phase 6)**: Depends on US2.
- **US5 (Phase 7)**: Depends on US1. T064 and the job cases in T066 depend on US2; hold and delivery cases are covered to the extent US3 and US4 are present.
- **US6 (Phase 8)**: Depends on US2. T077 depends on US5.
- **Polish (Phase 9)**: Depends on every story being delivered.

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┬─► US4
                              │        ├─► US6 ◄─ US5 (T077 only)
                              │        └─► US3 (T044, T046 export checks)
                              ├─► US3 (T036 to T043)
                              └─► US5 (T062, T063)
```

Unlike the template's default, the stories are not independent of each other:
the spec itself makes the role the gate for everything (US1) and builds
delivery, tokens, and held-content export on the export job (US2). US3, US4,
US5, and US6 are independent of one another apart from T077.

### Within Each User Story

- Models and migrations before libraries; libraries before actions; actions before views; views before OpenAPI entries.
- Tests are written with the implementation they cover and committed with it.
- Each migration task must be rebased onto the latest migration in `zerver/migrations/` when it is implemented; stories that run in parallel will need their migration dependencies re-linearized.
- Each OpenAPI task bumps `API_FEATURE_LEVEL` once; parallel stories must re-number on merge.

### Shared files

Tasks touching these files cannot run in parallel with each other even across stories: `zerver/models/compliance.py`, `zerver/lib/compliance.py`, `zerver/actions/compliance.py`, `zerver/views/compliance.py`, `zproject/urls.py`, `zerver/lib/compliance_export.py`, `zerver/management/commands/process_compliance_exports.py`, `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `version.py`, `docs/production/compliance-exports.md`, `starlight_help/src/content/docs/compliance-exports.mdx`, `zerver/tests/test_compliance_audit.py`.

### Parallel Opportunities

- Phase 2: T004, T005, T007, T008 in parallel; T006 after T005.
- US1: T015 (web) and T018 (docs) in parallel with the backend chain T009 → T014.
- US2: T024 (storage) in parallel with T020 → T023; T032, T033, T035 in parallel once T029 is done.
- US3: T046, T047, T048 in parallel once T044 is done.
- US4: T060 and T061 in parallel once T058 is done.
- After US2: US3, US4, and US6 can be staffed separately, subject to "Shared files" above.

---

## Parallel Example: User Story 2

```bash
# While the scope and export chain (T020 → T023) is in progress:
Task: "T024 Create zerver/lib/compliance_storage.py (encryption, storage, download tokens)"

# Once the endpoints (T029) exist:
Task: "T032 Create zerver/tests/test_compliance_export.py"
Task: "T033 Create zerver/tests/test_compliance_jobs.py and extend zerver/tests/test_compliance_role.py"
Task: "T035 Extend docs/production/compliance-exports.md and add the help center article"
```

## Parallel Example: User Story 1

```bash
# Alongside the backend chain (T009 → T014):
Task: "T015 Add can_manage_compliance_group to the organization permissions panel in web/src/"
Task: "T018 Document the role in docs/production/compliance-exports.md and the help center"
```

---

## Implementation Strategy

### MVP First

US1 alone gives an assignable, audited role with nothing behind it, so the
smallest release that delivers value is **US1 plus US2** (both P1):

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1) and validate with T017 and quickstart.md "1. Role" steps 2, 3, and 5.
3. Complete Phase 4 (US2).
4. **STOP and VALIDATE**: T032 to T034 and quickstart.md "1. Role" and "2. Export and download".
5. Hold for the review gates before any merge.

### Incremental Delivery

1. Setup + Foundational + US1 + US2 → MVP.
2. US3 → holds preserve content; exports include held content.
3. US4 → delivery and schedules.
4. US5 → audit trail retrieval and refusal records.
5. US6 → automation tokens.
6. Polish.

Each step leaves earlier stories working, and each commit follows plan.md
"Implementation sequence": tests, OpenAPI entries, and documentation land in
the commit of the code they describe.

### Parallel Team Strategy

1. One developer takes Setup, Foundational, and US1 (with a second on T015, T016, T018).
2. US2 follows, with storage (T024) and tests split off.
3. After US2: one developer each on US3, US4, and US5 → US6, coordinating on the shared files, migration order, and feature level.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- A task is not a commit. Group tasks into commits as plan.md "Implementation sequence" and `AGENTS.md` ("Commit Discipline") require: prep refactors alone, and each behavior change with its tests and documentation.
- Field constraints are defined once, in data-model.md; when a task and data-model.md seem to disagree, data-model.md is right, except for the narrowing stated in T019.
- Points the research marked "to confirm in implementation" are assigned: R3 to T042, R4 to T021, R5 to T022 and T034, R9 to T054, R12 to T062.
- quickstart.md "Production-like checks" need a production-style install with Smokescreen and are not covered by any task; T082 reports them as outstanding.
- `.specify/memory/constitution.md` is the unfilled template, so it adds no constraints; the gates used are those plan.md took from `AGENTS.md`.
