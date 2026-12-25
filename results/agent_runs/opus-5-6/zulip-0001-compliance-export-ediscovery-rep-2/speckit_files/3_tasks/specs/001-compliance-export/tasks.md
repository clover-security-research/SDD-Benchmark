---

description: "Task list for Compliance Export & eDiscovery API"
---

# Tasks: Compliance Export & eDiscovery API

**Input**: Design documents from `/specs/001-compliance-export/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (cited as R1-R16), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for all server changes, and the plan names specific high-risk tests.

**Organization**: Tasks are grouped by user story. Phases follow the plan's delivery order, so US6 comes before US5 (both are P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks next to it (different files, no unfinished dependency)
- **[Story]**: The user story the task serves
- Paths are relative to the repository root

## Rules for every task

- **Sign-off**: The plan requires people to confirm the decisions in spec.md and research.md before Phase 3 (plan phase B) is merged. Writing code can start earlier.
- **Commits**: Write the test tasks first and see them fail, but commit tests with the code that makes them pass. Every commit must pass on its own. Put pure code moves in separate commits.
- **Field rules**: `data-model.md` is the only source for field constraints. Tasks cite fields as `Entity.field` and do not repeat the rules.
- **New tables**: Add each one to both `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, in the commit that creates it.
- **Migrations**: Use the next free number in `zerver/migrations/` (0818 is the latest at the time of writing) and follow `docs/subsystems/schema-migrations.md`.
- **API changes**: For each phase, run `tools/create-api-changelog` once and describe that phase's changes in the generated `api_docs/unmerged.d/ZF-*.md` file.
- **Shared code**: Check the role only through `zerver/lib/compliance/permissions.py`, decide what is responsive only through `responsive.py`, and make outgoing connections only through `outgoing.py`.

---

## Phase 1: Setup

**Purpose**: The package and configuration the rest builds on. No behavior changes.

- [ ] T001 Create the package `zerver/lib/compliance/__init__.py`
- [ ] T002 Add the settings listed in `contracts/server-operator.md` to `zproject/default_settings.py`, with commented examples in `zproject/prod_settings_template.py`. Read `COMPLIANCE_EXPORT_ENABLED` from `zulip.conf` in `zproject/computed_settings.py`, as `dedicated_deferred_work_high_latency_queue` is read
- [ ] T003 Enable the feature with storage and working directories under `var/` in `zproject/dev_settings.py`, and per-test directories in `zproject/test_extra_settings.py` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Preparatory fixes (plan phase A), enablement, and audit recording, which every action depends on (FR-049).

**⚠️ CRITICAL**: No user story can start until this phase is complete

### Preparatory changes, each its own pull request

- [ ] T004 Fix stale archives (R2): when a message is archived, restored, changed and archived again, the archive must match the message as last archived. Refresh all columns in the `ON CONFLICT (id) DO UPDATE` queries, and make the archived `UserMessage`, reaction, submessage and attachment rows match the live ones, including removed reactions, in `zerver/lib/retention.py`. Test in `zerver/tests/test_retention.py`
- [ ] T005 [P] Extract the subscription-period logic of `filter_by_subscription_history` from `zerver/lib/soft_deactivation.py` into a reusable function in `zerver/lib/subscription_history.py`, with no behavior change. `zerver/tests/test_soft_deactivation.py` must pass unmodified

### Tests

- [ ] T006 [P] Test audit recording in `zerver/tests/test_compliance_audit.py`: updating or deleting an entry raises, through both the instance and the manager; an action rolls back if its entry cannot be saved; a refusal entry survives the rolled-back request; entries keep names after the user is deleted; `do_delete_realm` still works with entries present
- [ ] T007 [P] Test in `zerver/tests/test_compliance_permissions.py` that both switches are needed, that the command is audited, and that no API lets an owner enable the feature. Test each unsafe or missing setting in `zerver/tests/test_checks.py`

### Implementation

- [ ] T008 Create `zerver/models/compliance.py` with `ComplianceAuditLog` and `ComplianceAuditAction`, export them from `zerver/models/__init__.py`, and add the migration with its indexes. Implement `data-model.md` fields `ComplianceAuditLog.event_time`, `ComplianceAuditLog.action`, `ComplianceAuditLog.outcome`, `ComplianceAuditLog.actor_type`, `ComplianceAuditLog.actor_user_id`, `ComplianceAuditLog.actor_name`, `ComplianceAuditLog.actor_email`, `ComplianceAuditLog.token_id`, `ComplianceAuditLog.token_name`, `ComplianceAuditLog.matter_id`, `ComplianceAuditLog.object_type`, `ComplianceAuditLog.object_id`, `ComplianceAuditLog.caused_by`, `ComplianceAuditLog.scope`, `ComplianceAuditLog.destination` and `ComplianceAuditLog.details`, and the append-only rule
- [ ] T009 Implement recording in `zerver/lib/compliance/audit.py`: one function that must run inside the action's transaction, and one for refusals that commits separately before the error is raised (R15). Copy names and ids as plain values, and never accept secrets (depends on T008)
- [ ] T010 Add `data-model.md` `Realm.compliance_export_enabled` in `zerver/models/realms.py` with its migration
- [ ] T011 Implement `zerver/management/commands/set_compliance_export_enabled.py`, modeled on `set_owner_full_content_access.py`, recording `feature_enabled` and `feature_disabled` (depends on T009, T010)
- [ ] T012 [P] Add system checks in `zerver/checks.py`, registered in `zerver/apps.py`: with the feature on, refuse missing or unsafe storage, working directory, encryption declaration, or a bucket shared with other uploads (R6, R9)
- [ ] T013 [P] Make `update_user_activity` in `zerver/decorator.py` skip compliance paths on `/json`, `/api/v1` and the download route, so ordinary exports do not show compliance activity (R7). Test in `zerver/tests/test_decorators.py`
- [ ] T014 [P] Add the `COMPLIANCE_*` error codes in `contracts/rest-api.md` to `zerver/lib/exceptions.py`, with one shared "Invalid compliance object ID" 404 for missing and foreign objects

**Checkpoint**: The feature can be enabled and audited, but has no role and does nothing

---

## Phase 3: User Story 1 - Delegate compliance work without granting administration (Priority: P1)

**Goal**: Owners can give someone the compliance role, which grants compliance access and nothing else.

**Independent Test**: Assign the role to an ordinary member, then try compliance and administrative actions as that member, an owner without the role, an administrator and an ordinary member. No compliance endpoint exists yet, so tests call a test-only view that uses the real decorator.

### Tests for User Story 1

- [ ] T015 [P] [US1] Extend `zerver/tests/test_compliance_permissions.py` with the five acceptance scenarios and the "Role" table in `quickstart.md`. Cover guests, bots, role-based groups (direct and nested), a removed or deactivated operator, and immediate loss of access
- [ ] T016 [P] [US1] Test in `zerver/tests/test_user_groups.py` that only owners can change membership, subgroups, permission settings or deactivation of any group that confers the role, including nested groups and self-joining
- [ ] T017 [P] [US1] Test that invitations, SCIM, LDAP and SAML skip such groups, log it, and still finish everything else, in `zerver/tests/test_invite.py`, `zerver/tests/test_scim.py` and `zerver/tests/test_auth_backends.py`

### Implementation for User Story 1

- [ ] T018 [US1] Add `data-model.md` `GroupPermissionSetting.forbid_role_based_groups` in `zerver/lib/types.py` and enforce it for direct groups and subgroups in `zerver/lib/user_groups.py` (R5)
- [ ] T019 [US1] Add `data-model.md` `Realm.can_manage_compliance_group` to `zerver/models/realms.py` and `REALM_PERMISSION_GROUP_SETTINGS`, using three migrations like 0785-0787. Include it in realm creation and the anonymous-group handling that existing group settings need (depends on T018)
- [ ] T020 [US1] Implement `zerver/lib/compliance/permissions.py`: the single role predicate (R5), a view decorator that audits refusals, an owner-allowed variant, and a lookup of all groups that confer the role (depends on T019, T009, T014)
- [ ] T021 [US1] Enforce owner-only changes to those groups in the action layer, `zerver/actions/user_groups.py`, with matching errors in `zerver/views/user_groups.py` (depends on T020)
- [ ] T022 [US1] Skip and log those groups in `zerver/actions/create_user.py`, `zerver/lib/scim.py` and `zproject/backends.py` (depends on T021)
- [ ] T023 [US1] Make the setting owner-only in `zerver/views/realm.py`. Record `role_changed` with old and new holders for every way holders change: the setting in `zerver/actions/realm_settings.py` and membership in `zerver/actions/user_groups.py` (depends on T021)
- [ ] T024 [US1] Remove memberships that confer the role when a user is deactivated, in `zerver/actions/users.py`, and audit it, so reactivation by an administrator does not restore the role (depends on T023)
- [ ] T025 [US1] Add email-only operator notices: `templates/zerver/emails/compliance_notice.{html,txt,subject.txt}` and a sender in `zerver/lib/compliance/notices.py` that names no matter, custodian or hold (R7). Send one to existing operators on each role change (FR-006) (depends on T023)
- [ ] T026 [US1] Add the setting to `zerver/lib/event_types.py`, `zerver/lib/events.py` and `zerver/openapi/zulip.yaml`, with a changelog entry. Update `zerver/tests/test_home.py` and `zerver/tests/test_realm.py` (depends on T019)
- [ ] T027 [US1] Add the setting to the web app, editable by owners only, with text saying that it takes effect only where the server operator has enabled the feature: `web/src/{state_data,settings_config,settings_org,settings_components,group_permission_settings}.ts`, `web/src/server_events_dispatch.js` and `web/templates/settings/organization_permissions_admin.hbs`. Leave role-based groups out of the picker. Update `web/tests/lib/example_realm.cjs` and `web/tests/dispatch.test.cjs`, and check the result with the `visual-test` skill (depends on T026)
- [ ] T028 [US1] Start `starlight_help/src/content/docs/compliance-exports.mdx` with the role, who can assign it and what it does not grant, and add it to `starlight_help/astro.config.mjs`. Start `docs/production/compliance-exports.md` with enabling the feature, and add it to `docs/production/index.md`

**Checkpoint**: The role works and is safe to assign. US2 and US6 can start

---

## Phase 4: User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

**Goal**: From the moment a hold is confirmed, nothing removes its custodians' responsive content, and nobody else can tell.

**Independent Test**: Place a hold, remove content in every way listed in R1, let all cleanup periods pass, and check in the database that the content is still held and other users' content is gone. Exports do not exist yet, so the `quickstart.md` check through an export is repeated in US3.

### Tests for User Story 2

- [ ] T029 [P] [US2] Build the shared data set in `zerver/tests/compliance_test_helpers.py`: every conversation type, membership change, move, merge, history setting, soft deactivation and removal method, with a hand-written list of responsive items (SC-001)
- [ ] T030 [US2] Test the resolver against that list in `zerver/tests/test_compliance_responsive.py`, covering each "easy to get wrong" point in R4 and messages present in both live and archive tables (depends on T029)
- [ ] T031 [US2] Write one parameterized test in `zerver/tests/test_compliance_holds.py` that runs all 11 paths in R1 with and without a hold (SC-002), plus overlapping holds, release, the recovery period, and preservation with the feature turned off (depends on T029)
- [ ] T032 [P] [US2] Test the hold endpoints in `zerver/tests/test_compliance_hold_api.py`: validation, foreign users rejected exactly like missing ones, releasing twice, and `COMPLIANCE_BUSY` creating nothing
- [ ] T033 [P] [US2] Test in `zerver/tests/test_compliance_confidentiality.py` that ordinary exports, events, user data, upload quota, error messages and API responses are the same with and without a hold (FR-010, FR-011)
- [ ] T034 [P] [US2] Build the access matrix in `zerver/tests/test_compliance_access_matrix.py` from the URL configuration, so that a new endpoint without a declared access rule fails the test (SC-004)
- [ ] T035 [P] [US2] Test holds against running cleanup with two connections in `zerver/transaction_tests/test_compliance_concurrency.py`: the hold waits, and nothing it covers is removed after confirmation

### Implementation for User Story 2

- [ ] T036 [US2] Add the hold models to `zerver/models/compliance.py` with a migration and the partial index. Implement `data-model.md` fields `LegalHold.matter_id`, `LegalHold.created_by`, `LegalHold.created_at`, `LegalHold.released_at`, `LegalHold.released_by`, `LegalHold.release_processed_at`, `LegalHoldCustodian.hold`, `LegalHoldCustodian.user_profile`, `LegalHoldCustodian.added_by`, `LegalHoldCustodian.added_at` and `LegalHoldCustodian.attachment_scan_completed_at`
- [ ] T037 [US2] Add the preserved-content models to `zerver/models/compliance.py` in the same migration. Implement `data-model.md` fields `PreservedUserMessage.user_profile`, `PreservedUserMessage.message_id`, `PreservedUserMessage.flags`, `PreservedReaction.message_id`, `PreservedReaction.user_profile`, `PreservedReaction.emoji_name`, `PreservedReaction.emoji_code`, `PreservedReaction.reaction_type`, `PreservedReaction.removed_at`, `PreservedAttachment.path_id`, `PreservedAttachment.file_name`, `PreservedAttachment.size`, `PreservedAttachment.content_type`, `PreservedAttachment.owner`, `PreservedAttachment.create_time`, `PreservedAttachmentMessage.message_id` with its link to `PreservedAttachment`, `PreservedIdentity.user_profile`, `PreservedIdentity.identity` and `PreservedIdentity.avatar_path`, plus `captured_at` and `purge_after` on each table (`data-model.md`, "Preserved content") (depends on T036)
- [ ] T038 [US2] Add `data-model.md` `ArchiveTransaction.preserved_for_compliance` in `zerver/models/messages.py` with its migration
- [ ] T039 [US2] Implement `zerver/lib/compliance/responsive.py` (R4) for live and archived messages, using the function from T005. Return each message once, preferring the live copy. Support custodian, date and channel scope, and a cheap "is this message covered" form for guards. Report subscriptions without audit history so exports can list them (depends on T037)
- [ ] T040 [US2] Implement the per-organization advisory lock and active-hold check in `zerver/lib/compliance/preservation.py` (R3): take the lock and query in two separate statements, use a `lock_timeout` for hold changes, and do not depend on whether the feature is enabled (depends on T036)
- [ ] T041 [US2] Implement the functions that copy content into the `Preserved*` tables in `zerver/lib/compliance/preservation.py`. They run in the caller's transaction and copy only covered content (depends on T039, T040)
- [ ] T042 [US2] Guard path 1 in `zerver/lib/retention.py`: purge in small batches, each in its own transaction, and split covered messages into protected transactions as described in R2. Suspend purging for an organization while a release is unprocessed. Add a comment pointing to `docs/subsystems/compliance-exports.md` (depends on T041, T038)
- [ ] T043 [US2] Make the restore functions in `zerver/lib/retention.py` skip transactions marked `preserved_for_compliance` (R2), with a test in `zerver/tests/test_retention.py` (depends on T042)
- [ ] T044 [US2] Guard paths 2-5: refuse to remove preserved files centrally in `zerver/lib/upload/__init__.py`, including the raw-path form used by `delete_old_unclaimed_attachments.py`. Capture attachments in `zerver/lib/attachments.py` and `zerver/actions/uploads.py`. While an attachment scan is pending, suspend unclaimed-file purges and keep directly deleted uploads (depends on T041)
- [ ] T045 [P] [US2] Guard path 6 in `zerver/actions/reactions.py` (depends on T041)
- [ ] T046 [P] [US2] Guard paths 7-8 in `zerver/actions/users.py`: capture received messages, identity and avatar before they are overwritten, for custodians and for other people in covered conversations (depends on T041)
- [ ] T047 [P] [US2] Guard paths 9-10 in `zerver/actions/message_edit.py` and `zerver/actions/streams.py`. For merges, compute access from the resolver before messages move, because soft-deactivated users have no `UserMessage` rows (depends on T041)
- [ ] T048 [US2] Guard path 11 in `zerver/actions/realm_settings.py`: refuse to scrub or delete an organization with an active or unprocessed hold, and skip it in `clean_deactivated_realm_data` with a log entry. Show the holds only in the output of `delete_realm.py` and `scrub_realm.py` in `zerver/management/commands/`. Handle the refusal in `corporate/views/support.py`. Warn in `delete_realm.py` that the audit trail will be lost (depends on T040)
- [ ] T049 [US2] Implement creating, extending and releasing holds in `zerver/actions/compliance_holds.py`, with audit entries in the same transaction (depends on T040, T020)
- [ ] T050 [US2] Implement release processing and the attachment scan in `zerver/lib/compliance/preservation.py` (R3, R16). Content still covered by another hold stays; the rest gets the full recovery period from the release. When `purge_after` passes, remove the `Preserved*` rows and any file nothing else refers to (depends on T049, T042, T044)
- [ ] T051 [US2] Implement `zerver/management/commands/process_compliance_jobs.py` to run both, in resumable batches claimed with `skip_locked`, whether or not the feature is enabled. Install it on every server, every 5 minutes, in `puppet/zulip/manifests/app_frontend_once.pp` (depends on T050)
- [ ] T052 [US2] Implement the five hold endpoints in `zerver/views/compliance_holds.py` with routes in `zproject/urls.py`, following `contracts/rest-api.md`, including the notice about content already removed (depends on T049)
- [ ] T053 [US2] Implement `zerver/management/commands/manage_legal_holds.py` for the server operator, audited (depends on T049)
- [ ] T054 [US2] Document the hold endpoints in `zerver/openapi/zulip.yaml` and `api_docs/include/rest-endpoints.md`, with a changelog entry (depends on T052)
- [ ] T055 [US2] Add holds to `starlight_help/src/content/docs/compliance-exports.mdx`, stating plainly that private content can be preserved and exported without notifying members (FR-054). Add the commands, and the need to update every server process before enabling the feature, to `docs/production/compliance-exports.md`. List every guarded path in a new `docs/subsystems/compliance-exports.md`, added to `docs/subsystems/index.md`

**Checkpoint**: Holds protect content, even before exports exist

---

## Phase 5: User Story 3 - Run a complete, scoped export (Priority: P1)

**Goal**: An operator requests an export and gets a complete, verifiable, importable bundle, or a clear failure.

**Independent Test**: Export the shared data set, compare bundle and manifest with the hand-written list, and import the bundle into an empty server.

### Tests for User Story 3

- [ ] T056 [P] [US3] Test bundle contents in `zerver/tests/test_compliance_exports.py` against the shared data set (SC-001). Cover the acceptance scenarios, empty and invalid scopes, date boundaries, and people who are not custodians
- [ ] T057 [P] [US3] Test for leaked credentials in `zerver/tests/test_compliance_credentials.py`: seed every credential column with a marker, then search bundles, logs, audit entries and API responses. Fail on any unclassified field of an exported model (SC-003)
- [ ] T058 [P] [US3] Test importing bundles in `zerver/tests/test_compliance_import.py`: counts match the manifest, no account is active, and no email, push or outside request is made (SC-007)
- [ ] T059 [P] [US3] Add tests to `zerver/transaction_tests/test_compliance_concurrency.py` for content changing during an export and for two workers claiming one job
- [ ] T060 [P] [US3] Test failures in `zerver/tests/test_compliance_worker.py`: every failure code, lost role, lost heartbeat, exceeded limits and tampered files. Each must leave no bundle and no working files

### Implementation for User Story 3

- [ ] T061 [US3] Add `ComplianceExportJob` and its custodian and channel join tables to `zerver/models/compliance.py` with a migration. Implement `data-model.md` fields `ComplianceExportJob.matter_id`, `ComplianceExportJob.requested_by`, `ComplianceExportJob.start_time`, `ComplianceExportJob.end_time`, `ComplianceExportJob.channel_scope_set`, `ComplianceExportJob.include_direct_messages`, `ComplianceExportJob.status`, `ComplianceExportJob.created_at`, `ComplianceExportJob.started_at`, `ComplianceExportJob.heartbeat_at`, `ComplianceExportJob.completed_at`, `ComplianceExportJob.expires_at`, `ComplianceExportJob.deleted_at`, `ComplianceExportJob.cutoff_time`, `ComplianceExportJob.progress`, `ComplianceExportJob.failure_code`, `ComplianceExportJob.storage_path`, `ComplianceExportJob.bundle_sha256`, `ComplianceExportJob.bundle_size` and `ComplianceExportJob.counts`, and the state transitions. The `destination`, `token` and `schedule` columns are added with their target tables in T089, T099 and T104
- [ ] T062 [US3] Implement `zerver/lib/compliance/bundle.py` (R8): field allowlists, one `REPEATABLE READ, READ ONLY` transaction, and the files and rules in `contracts/bundle-format.md`. Use `PreservedIdentity` for deleted accounts, and include removed reactions, detached attachments and the synthetic owner (depends on T039, T061)
- [ ] T063 [US3] Implement `zerver/lib/compliance/manifest.py`: the manifest, checksums, and both reconciliation checks in R8, including the one independent of the resolver (depends on T062)
- [ ] T064 [US3] Implement writing and deleting bundles in `zerver/lib/compliance/storage.py` (R9): separate private S3 or local storage, random paths, a check that S3 confirms encryption, and a mode 0700 working directory. Test with `moto` in `zerver/tests/test_compliance_storage.py`
- [ ] T065 [US3] Implement creating and running jobs in `zerver/actions/compliance_exports.py`: claim the job, recheck the requester's role, enforce limits before building, update the heartbeat, complete under a row lock, always remove working files, and audit the outcome (depends on T063, T064, T020)
- [ ] T066 [US3] Add the `compliance_exports` worker in `zerver/worker/compliance_exports.py`, running one job at a time per organization. Start it only when enabled in `puppet/zulip/manifests/app_frontend_base.pp`, and register the queue in `zerver/worker/queue_processors.py` and `scripts/lib/check_rabbitmq_queue.py` (depends on T065)
- [ ] T067 [US3] Make `process_compliance_jobs.py` fail stalled jobs, remove their working files, and requeue queued jobs whose event was lost (depends on T066, T051)
- [ ] T068 [US3] Implement `POST /compliance/exports` in `zerver/views/compliance_exports.py` with its route in `zproject/urls.py`, following the validation in `contracts/rest-api.md`. Reject `destination_id` until US5 (depends on T065)
- [ ] T069 [US3] Update `zerver/lib/import_realm.py`: skip `maybe_enqueue_audit_log_upload` and all other outside contact for compliance bundles, and reset the role and enablement on every import (R5, R8)
- [ ] T070 [P] [US3] Explain that the private data export preference does not apply to compliance exports (FR-017) in `web/templates/settings/privacy_settings.hbs`, `web/templates/start_export_modal.hbs`, `starlight_help/src/content/docs/export-your-organization.mdx` and the `allow_private_data_export` descriptions in `zerver/openapi/zulip.yaml`. Check it with the `visual-test` skill
- [ ] T071 [US3] Document the endpoint in `zerver/openapi/zulip.yaml`, and the bundle, manifest and import in the help center page and `docs/production/export-and-import.md` (depends on T068, T070)

**Checkpoint**: Exports are complete and verifiable. Release together with US4, which adds download

---

## Phase 6: User Story 4 - Manage and download export jobs (Priority: P2)

**Goal**: Operators can follow, download and delete exports. **This completes the first usable release.**

**Independent Test**: Follow a job to completion, download the bundle, delete it, and repeat each request as a non-operator and as an operator in another organization.

### Tests for User Story 4

- [ ] T072 [P] [US4] Test the endpoints in `zerver/tests/test_compliance_export_api.py`: list, view, delete in every state including while running, identical 404s for foreign and missing jobs, and absence from the ordinary export list (FR-030)
- [ ] T073 [P] [US4] Test downloads in `zerver/tests/test_compliance_download.py`: link expiry, tampering, a deleted or expired job, an issuer who lost the role, range requests, and the same 404 for every failure

### Implementation for User Story 4

- [ ] T074 [US4] Add list, view and delete to `zerver/views/compliance_exports.py`, `zerver/actions/compliance_exports.py` and `zproject/urls.py`. Deleting a running job stops it and removes partial files. Never return `storage_path`
- [ ] T075 [US4] Add signed links to `zerver/lib/compliance/storage.py`, and the `download_link` endpoint and download route to `zerver/views/compliance_exports.py`. Recheck the job and issuer when the link is opened (R9), and audit each link issued (depends on T074)
- [ ] T076 [US4] Add internal locations that do not cache or store bundles on disk, for S3 and local storage, in `puppet/zulip/files/nginx/zulip-include-frontend/uploads-internal.conf`. Serve files from Django in development (depends on T075)
- [ ] T077 [US4] Expire bundles in `process_compliance_jobs.py` after `COMPLIANCE_EXPORT_RETENTION_DAYS`, even with the feature off, keeping the job record and auditing it (depends on T074)
- [ ] T078 [US4] Document these endpoints in `zerver/openapi/zulip.yaml` and `api_docs/include/rest-endpoints.md`. Add downloads and expiry to the help center page, and storage setup to `docs/production/compliance-exports.md` (depends on T075)

**Checkpoint**: Run `quickstart.md` scenarios 1-3. First usable release

---

## Phase 7: User Story 6 - Reconstruct events from the audit trail (Priority: P2)

**Goal**: An operator can filter the trail and give an auditor a file that stands on its own.

**Independent Test**: Perform every type of compliance action available so far, then reconstruct the sequence from the exported trail alone. Needs only US1, so it can be built alongside US2-US4. Token and polling scenarios are finished in US7.

### Tests for User Story 6

- [ ] T079 [US6] Extend `zerver/tests/test_compliance_audit.py`: filters, paging, owners seeing only role changes and tokens, entries surviving deletions, no way to change entries, formula escaping in CSV, checksums, refusing an oversized export, and reconstructing a matter from the file alone (SC-006). Add a check that every `ComplianceAuditAction` in use is actually recorded

### Implementation for User Story 6

- [ ] T080 [US6] Add filtering and owner-limited queries to `zerver/lib/compliance/audit.py`
- [ ] T081 [US6] Add the ZIP export to `zerver/lib/compliance/audit.py`, refusing results over the limit instead of truncating (R15) (depends on T080)
- [ ] T082 [US6] Implement both endpoints in `zerver/views/compliance_audit.py` with routes in `zproject/urls.py`, recording `audit_viewed` and `audit_exported` (depends on T081)
- [ ] T083 [US6] Document the endpoints in `zerver/openapi/zulip.yaml` and `api_docs/include/rest-endpoints.md`. In the help center page, explain how an auditor verifies the file, and state the limits in R15 (depends on T082)

**Checkpoint**: Holds and exports can be proven to an auditor

---

## Phase 8: User Story 5 - Deliver exports to the customer's own storage or systems (Priority: P2)

**Goal**: Finished exports arrive in the customer's bucket or notify their webhook, without exposing the server's internal network.

**Independent Test**: Deliver to a test bucket and webhook receiver and verify integrity, then test failures, disallowed addresses and attempts to read back secrets.

### Tests for User Story 5

- [ ] T084 [P] [US5] Test the transport in `zerver/tests/test_compliance_outgoing.py` (SC-005): every refused range, IPv6-embedded addresses, metadata addresses even when approved, mixed DNS answers, and approval by network and port. With a local TLS server, test DNS that changes after saving, redirects, S3 region redirects and bad certificates
- [ ] T085 [P] [US5] Test delivery in `zerver/tests/test_compliance_delivery.py`: S3 and webhook success, manifest written last, signatures, the retry schedule, final failure with notice, a destination removed or a job deleted midway, expiry waiting for delivery, and the server's own credentials never being used
- [ ] T086 [P] [US5] Test destinations in `zerver/tests/test_compliance_destinations.py`: secrets never returned or logged, the secret required again when the address changes, erased on removal, and one identical error for every disallowed address

### Implementation for User Story 5

- [ ] T087 [P] [US5] Implement `zerver/lib/compliance/secrets.py` (R11), with key rotation. Generate `compliance_secrets_keys` in `scripts/setup/generate_secrets.py`, read it in `zproject/computed_settings.py`, and require it in `zerver/checks.py`
- [ ] T088 [P] [US5] Implement `zerver/lib/compliance/outgoing.py` (R10), following the connection rules in `contracts/delivery.md`
- [ ] T089 [US5] Add the destination and delivery models to `zerver/models/compliance.py` with a migration that also adds `data-model.md` `ComplianceExportJob.destination`. Implement `data-model.md` fields `ComplianceDestination.name`, `ComplianceDestination.destination_type`, `ComplianceDestination.config`, `ComplianceDestination.encrypted_secret`, `ComplianceDestination.secret_key_id`, `ComplianceDestination.created_by`, `ComplianceDestination.created_at`, `ComplianceDestination.updated_at`, `ComplianceDestination.deactivated_at`, `ComplianceDelivery.job`, `ComplianceDelivery.destination_summary`, `ComplianceDelivery.status`, `ComplianceDelivery.attempts`, `ComplianceDelivery.next_attempt_at`, `ComplianceDelivery.delivered_at` and `ComplianceDelivery.last_error_code`
- [ ] T090 [US5] Implement creating, changing and removing destinations in `zerver/actions/compliance_destinations.py`, checking the address when saved and auditing without secrets (depends on T087, T088, T089)
- [ ] T091 [US5] Implement the four destination endpoints in `zerver/views/compliance_destinations.py` with routes in `zproject/urls.py` (depends on T090)
- [ ] T092 [US5] Implement the S3 sender in `zerver/lib/compliance/delivery.py`, sending boto3 traffic through our transport with explicit credentials only (R10), in the object order in `contracts/delivery.md` (depends on T090)
- [ ] T093 [US5] Implement the signed webhook sender in `zerver/lib/compliance/delivery.py`, following `contracts/delivery.md` (depends on T092)
- [ ] T094 [US5] Create the delivery when a job completes. Run attempts in the `compliance_exports` worker, with retries from `process_compliance_jobs.py`. Recheck the role and destination before every attempt, record only the listed error codes, audit the final outcome, and email operators on final failure (depends on T093)
- [ ] T095 [US5] Accept `destination_id` in `zerver/views/compliance_exports.py`, return delivery status with the job, and make expiry in `process_compliance_jobs.py` wait for pending deliveries (depends on T094)
- [ ] T096 [US5] Document the endpoints in `zerver/openapi/zulip.yaml` and `api_docs/include/rest-endpoints.md`, webhook verification in the help center page, and approving internal destinations and private certificate authorities in `docs/production/compliance-exports.md` (depends on T095)

**Checkpoint**: Run `quickstart.md` scenario 4

---

## Phase 9: User Story 7 - Automate exports with scoped tokens and schedules (Priority: P3)

**Goal**: The customer's platform can run exports with a restricted token, and long matters export on a schedule without gaps.

**Independent Test**: Check which actions a token can and cannot perform; run a schedule across several periods, including a failed one, and confirm no gaps.

### Tests for User Story 7

- [ ] T097 [P] [US7] Test tokens in `zerver/tests/test_compliance_tokens.py`: the four allowed endpoints, refusal everywhere else, identical 401s, expiry limits, revocation and role loss taking effect at once, including on links already issued, rate limiting, and polling summaries. Add tokens to `zerver/tests/test_compliance_access_matrix.py`
- [ ] T098 [P] [US7] Test schedules in `zerver/tests/test_compliance_schedules.py`: no gaps after a failed run; edits, moves, added and removed reactions, deletions and newly accessible history are included; only one run at a time; an overdue schedule runs once; and pausing and takeover work

### Tokens

- [ ] T099 [US7] Add the token models to `zerver/models/compliance.py` with a migration that also adds `data-model.md` `ComplianceExportJob.token`. Implement `data-model.md` fields `ComplianceToken.name`, `ComplianceToken.token_hash`, `ComplianceToken.token_prefix`, `ComplianceToken.created_by`, `ComplianceToken.created_at`, `ComplianceToken.expires_at`, `ComplianceToken.last_used_at`, `ComplianceToken.revoked_at`, `ComplianceToken.revoked_by`, `ComplianceTokenPollSummary.token_id`, `ComplianceTokenPollSummary.token_name`, `ComplianceTokenPollSummary.period_start`, `ComplianceTokenPollSummary.request_count` and `ComplianceTokenPollSummary.last_request_at`
- [ ] T100 [US7] Implement `zerver/lib/compliance/tokens.py` (R12) and `zerver/actions/compliance_tokens.py`: generate, hash, validate on every request, create and revoke, with audit entries (depends on T099)
- [ ] T101 [US7] Add the `allow_compliance_token` flag to `zerver/lib/rest.py` and `zerver/decorator.py`, set only on the four endpoints marked "token" in `contracts/rest-api.md`. Add the `api_by_compliance_token` rule to `zerver/lib/rate_limiter.py` and `zproject/default_settings.py` (depends on T100)
- [ ] T102 [US7] Record the token on jobs, audit entries and download links, and recheck the token itself when a job runs, is delivered, or a link is opened. Count status checks in `ComplianceTokenPollSummary` and show them with `include_routine`, in `zerver/lib/compliance/{audit,storage}.py`, `zerver/actions/compliance_exports.py` and `zerver/views/compliance_audit.py` (depends on T101)
- [ ] T103 [US7] Implement the three token endpoints in `zerver/views/compliance_tokens.py` with routes in `zproject/urls.py`, letting owners list and revoke (depends on T100)

### Schedules

- [ ] T104 [US7] Add the schedule models and join tables to `zerver/models/compliance.py` with a migration that also adds `data-model.md` `ComplianceExportJob.schedule`. Implement `data-model.md` fields `ComplianceExportSchedule.matter_id`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.interval`, `ComplianceExportSchedule.owner`, `ComplianceExportSchedule.status`, `ComplianceExportSchedule.pause_reason`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.last_successful_cutoff`, `ComplianceScheduleCoverage.schedule`, `ComplianceScheduleCoverage.message_id`, `ComplianceScheduleCoverage.fingerprint` and `ComplianceScheduleCoverage.job`, and the scope fields as on a job (`data-model.md`, "ComplianceExportSchedule") (depends on T099, which edits the same file)
- [ ] T105 [US7] Implement fingerprints and selection of new and changed messages in `zerver/lib/compliance/coverage.py` (R14), and the `incremental` section of the manifest in `bundle.py` and `manifest.py` (depends on T104)
- [ ] T106 [US7] Extend the purge guard in `zerver/lib/retention.py` to keep deletions that a schedule has not yet exported, including paused schedules (R14). Test it in `zerver/tests/test_compliance_schedules.py` (depends on T105)
- [ ] T107 [US7] Implement creating, pausing, resuming, taking over and deleting schedules in `zerver/actions/compliance_schedules.py`. Pause schedules when their destination is removed in `zerver/actions/compliance_destinations.py` (depends on T104)
- [ ] T108 [US7] Start due schedules from `process_compliance_jobs.py`. If the owner has lost the role, pause the schedule and email the remaining operators (depends on T107, T105)
- [ ] T109 [US7] Implement the four schedule endpoints in `zerver/views/compliance_schedules.py` with routes in `zproject/urls.py` (depends on T107)
- [ ] T110 [US7] Document tokens and schedules in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the help center page, including that a schedule can delay the purge of deleted content (depends on T103, T109)

**Checkpoint**: Run `quickstart.md` scenarios 5 and 6. All stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T111 Extend `zerver/tests/test_compliance_credentials.py` to destination secrets, compliance tokens and audit exports, now that all exist (SC-003)
- [ ] T112 [P] Run `tools/test-backend --coverage` on the new modules and fill the gaps in `zerver/tests/test_compliance_*.py`
- [ ] T113 [P] Read all four documents as a whole against FR-054: `starlight_help/src/content/docs/compliance-exports.mdx`, `docs/production/compliance-exports.md`, `docs/subsystems/compliance-exports.md` and the endpoint descriptions in `zerver/openapi/zulip.yaml`. Update `starlight_help/src/content/docs/{gdpr-compliance,direct-messages,channel-permissions}.mdx` where they describe exports or who can see private content
- [ ] T114 Repeat the search behind R1 on the current code for ways of removing content added since planning. Guard any found, and update `docs/subsystems/compliance-exports.md`
- [ ] T115 Measure the plan's performance goals on production-scale data: hold creation, purge reassessment, a maximum-size export and ordinary use during it (SC-011). Record results and any changed limits in `docs/production/compliance-exports.md`
- [ ] T116 Test downloads, the nginx locations and the worker on a production-style install, and delivery against AWS S3 and MinIO, following "Before release" in `specs/001-compliance-export/quickstart.md`
- [ ] T117 Run all of `specs/001-compliance-export/quickstart.md`, plus the `zerver/tests/test_compliance_*.py` modules its command does not list, then the `/self-review` checklist
- [ ] T118 Get security and data-migration review of `zerver/lib/compliance/`, the preservation guards and the migrations before enabling the feature for any organization

---

## Dependencies & Execution Order

### Story order

```text
Setup -> Foundational -> US1 -> US2 -> US3 -> US4 -> US5 -> US7 -> Polish
                          |                                  ^
                          +--> US6 (alongside US2-US4) ------+
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Every action checks the role |
| US3 | US2 | Shares the resolver and reads preserved content |
| US4 | US3 | Manages export jobs |
| US6 | US1 | Recording is Foundational; this adds retrieval |
| US5 | US4 | Delivers finished jobs; expiry must wait for delivery |
| US7 | US4, US6; US5 for destinations | Polling summaries appear in the trail. Without US5, leave out `ComplianceExportSchedule.destination` and add it later |

These stories are not fully independent, because the feature is a chain: a role, then something preserved, then exported, then delivered. Each phase can still be tested and deployed alone.

### Within each story

Tests, then models, then library code, then actions, then views, then documentation.

### Files that limit parallel work

`zerver/models/compliance.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, `process_compliance_jobs.py` and `compliance-exports.mdx` are edited in several phases. Tasks that share one of them within a phase are not marked [P]. Teams working on US6 alongside US2-US4 should expect small merges there, and renumbered migrations.

### Parallel examples

- **Foundational**: T005 alongside T004; T006 with T007; T012, T013 and T014 together
- **US1**: T015, T016, T017
- **US2**: T032, T033, T034 and T035 alongside T029; after T041, the guards T045, T046 and T047
- **US3**: T056 to T060; T070 at any time; T064 and T069 alongside T062
- **US4**: T072, T073
- **US6**: The whole story, alongside US2-US4
- **US5**: T084, T085, T086; then T087 and T088
- **US7**: T097, T098; after T104, the token and schedule tasks

---

## Implementation Strategy

1. **Smallest safe increment**: Setup, Foundational and US1. The role can be assigned, but gives access to nothing yet, so this is a review milestone and not a useful release.
2. **First value**: Add US2. Evidence is safe from this point, which matters most because lost content cannot be recovered.
3. **First usable release (MVP)**: Add US3 and US4 and release them together. US3 alone cannot hand over a bundle.
4. **Soon after**: US6, or earlier if someone can work on it in parallel. Auditors need it to rely on the holds.
5. **Then**: US5, US7 and Polish. Do T114, T116 and T118 for whatever is being released before enabling it for a real organization, including the first release.

Keep `compliance_export_enabled` off in production until every server process runs the new code (`data-model.md`, "Migrations").

---

## Notes

### Decisions made while writing tasks

- **MVP is US1-US4, not US1 alone**, following the plan.
- **Bundle storage moves from US4 to US3**, because a job may only become `completed` after storage succeeds. Download, deletion and expiry stay in US4.
- **The role setting is always shown in organization settings**, with text saying it needs the server operator to enable the feature. Hiding it would need a new API field that the contracts do not define. Product should confirm.
- **Download links issued to a token stop working when the token is revoked or expires**, not only when its creator loses the role. This follows FR-045 and is stricter than `contracts/rest-api.md`.

### Open issue in the design

- **Merged channels**: `merge_streams` leaves no record of a message's original channel, and no table in `data-model.md` stores it. T047 keeps the messages responsive, but an export limited to the merged-away channel will not find them. Before US3 is released, either add a field for the original channel or list this as a manifest exception and document it.

### Not covered by tasks

- SC-009 (99% success rate) and SC-010 (design partner use) can only be measured after release.
