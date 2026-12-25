# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/history-import-api.md, quickstart.md

**Tests**: Included. AGENTS.md requires tests for all server changes, and plan.md names the test modules to create. Each story's test task is written before its implementation tasks and must fail first.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1, US2, US3, US4 are P1; US5, US6, US7 are P2; US8 is P3) so each story can be implemented and tested on its own.

**Blocking decision**: research.md D1 (message ordering, FR-033) is unresolved. Tasks marked **[BLOCKED: D1]** must not be implemented until the product decision is recorded in research.md. All other tasks can proceed.

**Security gate**: research.md D5 (outbound requests) and the role-elevation flow in spec.md Assumptions are security-sensitive. Tasks T011 and T012 are implemented, but no file or archive download code may be enabled outside development until the security review in T088 is complete.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions
- Entity field citations use the form `data-model.md` `Entity.field`

## Path Conventions

Zulip is a Django monolith with a TypeScript web app. Paths follow plan.md "Source Code". New files are marked NEW in plan.md; files not listed there are marked **(plan addition)**.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Behavior-neutral preparation. Commit separately from all feature code (plan.md Phased delivery, step 1).

- [X] T001 Refactor the converters so they return export records in memory without creating a realm, changing no behavior, in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`. Existing self-serve tests in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` must pass unchanged (FR-052).
- [X] T002 [P] Create the empty package `zerver/lib/history_import/__init__.py` (plan.md Source Code, NEW package).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, models, migration, group setting, audit types, access control, and outbound policy. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Add `HISTORY_IMPORT_ENABLED` to `zproject/default_settings.py` (off by default for self-hosted, on for Zulip Cloud settings) and to `zproject/dev_settings.py` (on for development) (FR-049; research.md D10).
- [X] T004 Find the existing per-organization feature mechanism (`git grep` for per-realm beta or feature flags) and add the design-partner flag for history import in `zerver/models/realms.py` (FR-051; research.md D10).
- [X] T005 Add the `can_import_history_group` `GroupPermissionSetting` to `Realm` in `zerver/models/realms.py`. Default to the Administrators group and make it changeable only by owners, following `can_manage_billing_group` (FR-050; research.md D10).
- [X] T006 [P] Create `zerver/models/history_imports.py` with `HistoryImport`, `HistoryImportBatch` and `HistoryImportSourceRecord` as specified in `data-model.md`. Use enums for `HistoryImport.source` (`slack`, `mattermost`, `microsoft_teams`), `HistoryImport.archive_kind` (`upload`, `link`), `HistoryImport.status` (the state machine in `data-model.md`), `HistoryImport.current_phase` (`downloading_archive`, `converting`, `downloading_files`, `writing`) and `HistoryImportSourceRecord.kind` (`message`, `file`, `reaction_target`). Add the unique constraints `HistoryImportBatch` (`history_import`, `sequence`) and `HistoryImportSourceRecord` (`realm`, `source`, `source_key`, `kind`) (data-model.md).
- [X] T007 Generate the migration in `zerver/migrations/` for the new tables and the `Realm` group setting and flag, as one backward-compatible migration with nullable columns and no backfill (data-model.md Migration plan, steps 1 and 3). Follow `docs/subsystems/schema-migrations.md`.
- [X] T008 Add the eight history import values to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`: `history_import_created`, `history_import_submitted`, `history_import_approved`, `history_import_declined`, `history_import_started`, `history_import_completed`, `history_import_failed`, `history_import_cancelled` (FR-048; contracts/history-import-api.md Audit log entries).
- [X] T009 Create the access and feature-gate helpers in `zerver/actions/history_import.py` (NEW): `can_manage_history_imports` returns true for organization owners and members of `Realm.can_import_history_group`. It refuses when `HISTORY_IMPORT_ENABLED` or the per-organization flag is off (FR-002, FR-049, FR-051; contracts/history-import-api.md Access).
- [X] T010 [P] Write `zerver/tests/test_history_import_access.py` (plan addition). Cover owners, group members, a plain administrator not in the group, a member, the disabled server setting, the disabled per-organization flag, and that only owners can change `can_import_history_group` (FR-050).
- [X] T011 Create `zerver/lib/history_import/outbound.py` (NEW): an https-only HTTP session for archive links and file URLs. Resolve the host once and reject link-local (`169.254.0.0/16`, `fe80::/10`), cloud metadata and loopback (`127.0.0.0/8`, `::1`) addresses. Permit RFC 1918 ranges, as research.md D5 decides. Connect to the checked address while keeping the original host for SNI and certificate checks. Re-apply the same checks to each redirect, cap redirects, and set timeouts and a maximum response size (research.md D5 items 1 to 5). **SECURITY-SENSITIVE**: see the gate in the header.
- [X] T012 [P] Write `zerver/tests/test_history_import_outbound.py` (NEW per plan.md). Cover: a `http://` link is refused; a link-local address is refused, including after a redirect; a loopback address is refused; a host name that resolves to a refused address is refused (DNS rebinding); a credential is never sent to a host outside the source vendor's hosts (FR-039).

**Checkpoint**: Settings, models, migration, group setting, audit types, access helpers and outbound policy exist and are tested. User story work can start.

---

## Phase 3: User Story 1 - Start an import and review what it will do (Priority: P1) 🎯 MVP

**Goal**: An import manager starts an import from an upload or an https archive link, the background preview is computed and shown, and the manager can exclude channels. No message is written.

**Independent Test**: Start an import against a sample export with known channels, people and roles. Check that the preview reports the expected counts, merges and role changes, and that no `Message` row is created (spec US1 independent test).

### Tests for User Story 1

- [ ] T013 [P] [US1] Write `zerver/tests/test_history_import_preview.py` covering the spec US1 scenarios: the import appears with status `previewing`, then the preview is complete and the manager is notified; a source channel is shown as "create" or "merge" with the existing channel's name; `excluded_source_channels` removes a channel from the preview; estimates (`estimates` in `data-model.md` Preview) match the sample; no `Message` rows are created; an https-only archive link is accepted and an `http://` link is refused (`HistoryImport.archive_link`).

### Implementation for User Story 1

- [ ] T014 [US1] Create `zerver/data_import/history_import_source.py` (NEW). It fetches the archive for an upload or an https link through `zerver/lib/history_import/outbound.py` into a new temporary directory, detects the source format, and derives source person and channel keys. It deletes the temporary directory in a `finally` block (research.md D3; FR-006). It persists nothing.
- [ ] T015 [US1] Create `zerver/lib/history_import/matching.py` (NEW). Match source people by email, ignoring case (FR-022). Match source channels by name, ignoring case (FR-029). Record ambiguous email matches and two source channels matching one Zulip channel as `blocking_issues` (spec Edge Cases; research.md D4).
- [ ] T016 [US1] Create `zerver/lib/history_import/preview.py` (NEW). Compute the preview JSON keys `channels`, `people`, `role_changes`, `subscriptions`, `estimates`, `duplicates`, `outbound_hosts` and `blocking_issues` as defined in `data-model.md` Preview (FR-009 to FR-012). Store the result in `HistoryImport.preview`.
- [ ] T017 [US1] Implement start-import logic in `zerver/actions/history_import.py`: create the `HistoryImport` with `source`, `archive_kind`, `created_by` and status `setting_up`, then move it to `previewing`. Store an https `archive_link` (`HistoryImport.archive_link`). For uploads, store `archive_upload_path` in the upload backend and enforce `MAX_WEB_DATA_IMPORT_SIZE_MB` (`HistoryImport.archive_upload_path`; data-model.md Validation rules; FR-004, FR-005).
- [ ] T018 [US1] Create `zerver/lib/history_import/credentials.py` (NEW). Encrypt the source credentials with the server's existing secret mechanism, and decrypt them for the preview and run. Confirm the mechanism first, as data-model.md's open decision requires (`HistoryImport.credentials`; FR-047).
- [ ] T019 [US1] Add the `history_import_preview` handler in `zerver/worker/deferred_work_high_latency.py` (research.md D8). It runs T014 and T016 and stores `HistoryImport.preview`. It then sends the "preview ready" direct message to the import manager (contracts/history-import-api.md Notifications), and the message is written by `zerver/lib/history_import/summary.py` (NEW).
- [ ] T020 [US1] Create `zerver/views/history_import.py` (NEW) with `GET /json/history_imports` (list), `POST /json/history_imports` (start), and `GET /json/history_imports/{history_import_id}` (detail). The detail view returns only `archive_link_host`, never the full link or credentials (`HistoryImport.credentials`; FR-047). Register the routes in `zproject/urls.py`. Use the access helper from T009.
- [ ] T021 [US1] Add `PATCH /json/history_imports/{history_import_id}` for `excluded_source_channels` only while the status is `previewing` or `awaiting_approval`. Each key must refer to a channel present in the archive (`HistoryImport.excluded_source_channels`; FR-013; contracts/history-import-api.md Update).
- [ ] T022 [US1] Create the settings page `web/src/settings/history_import.ts` (NEW). It lists imports, and has a start form with a source selector, an upload or https-link input, and the credential fields each source needs. Register it in the organization settings (`web/src/settings_config.ts`, confirm the location first) and add its template under `web/templates/settings/`.
- [ ] T023 [US1] Extend `web/src/settings/history_import.ts` to show the preview: channels to create or merge, people matched and new, role changes, estimated messages, files and date range, and an exclude checkbox per channel (FR-009, FR-010, FR-012, FR-013).
- [ ] T024 [P] [US1] Add web tests in `web/tests/history_import.test.ts` (NEW) for the preview view model and exclusion logic. Run them with `./tools/test-js-with-node`.
- [ ] T025 [US1] Visually check the import list, start form and preview with the visual-test skill (`.claude/skills/visual-test/SKILL.md`) at desktop and narrow widths, in light and dark themes (`.claude/rules/ui-testing.md`).

**Checkpoint**: User Story 1 works on its own: an import can be started and previewed, and nothing is written to the organization.

---

## Phase 4: User Story 2 - Owners approve or decline imports and choose when they run (Priority: P1)

**Goal**: Non-owner submissions go to owners for approval. Owners approve, decline or cancel, and approved imports run at their scheduled start.

**Independent Test**: Submit an import as a non-owner administrator. Check that owners receive the approval request, that nothing starts before approval, and that an approved import starts at its scheduled time with no further action.

### Tests for User Story 2

- [ ] T026 [P] [US2] Write `zerver/tests/test_history_import_approval.py` covering spec US2 scenarios 1 to 6: a non-owner submission moves to `awaiting_approval` and DMs every owner (FR-014); an owner submission moves to `approved` (FR-015); approval records `approved_by` and `approved_at`; decline writes nothing and records `declined_by` and `declined_at` (FR-020, FR-021); the scheduled start can change while the approval stands (`HistoryImport.scheduled_start`); cancellation is refused once `running`; the import manager can cancel before approval and owners can cancel after it (FR-019); an approved import still runs after the manager loses permission (spec Assumptions "Permission lifecycle"); an approver cannot be the creator.

### Implementation for User Story 2

- [ ] T027 [US2] Implement submit in `zerver/actions/history_import.py`. Require the preview to be complete and `HistoryImport.preview` `blocking_issues` to be empty. Non-owner submissions move to `awaiting_approval`, and owner submissions move to `approved` (contracts/history-import-api.md Submit; FR-014, FR-015).
- [ ] T028 [US2] Implement approve, decline and cancel in `zerver/actions/history_import.py`. Record `approved_by` and `approved_at`, `declined_by` and `declined_at`, and `cancelled_by` and `cancelled_at` (`HistoryImport.approved_by`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`; FR-021). Approval is owner-only and the approver must not be the creator (contracts/history-import-api.md Approve, Decline, Cancel).
- [ ] T029 [US2] Write audit log entries for submit, approve, decline and cancel using the `AuditLogEventType` values from T008, recording `history_import_id` and summary counts (FR-048).
- [ ] T030 [US2] Extend `zerver/lib/history_import/summary.py` to send the approval request to every owner with the preview summary and Approve and Decline links (FR-014; contracts/history-import-api.md Notifications).
- [ ] T031 [US2] Allow `HistoryImport.scheduled_start` to be set or cleared through `PATCH` in `zerver/views/history_import.py` and `zerver/actions/history_import.py`. Store it in UTC and accept an offset-aware ISO 8601 value. Null means start as soon as approved. Refuse changes once the status is `running` (FR-016, FR-018; data-model.md Validation rules, time zones).
- [ ] T032 [US2] Queue the `history_import_run` event for the approved `HistoryImport.scheduled_start`, using the existing delayed-processing mechanism in `zerver/lib/queue.py`. Confirm the mechanism first. Start immediately when `scheduled_start` is null (FR-017).
- [ ] T033 [US2] Enforce the limit of two concurrent runs per server in `zerver/actions/history_import.py`. Move `HistoryImport.status` from `approved` to `running` only while fewer than two imports are running, using a database row lock so it holds across worker processes. Other approved imports wait (FR-053; research.md D8).
- [ ] T034 [US2] Add the approval endpoints `POST /json/history_imports/{id}/submit`, `/approve`, `/decline` and `/cancel` to `zerver/views/history_import.py` and `zproject/urls.py` (contracts/history-import-api.md).
- [ ] T035 [US2] Add the approve, decline, cancel and schedule controls, and the status column, to `web/src/settings/history_import.ts`. Show owner-only controls only to owners (FR-016, FR-019).

**Checkpoint**: User Stories 1 and 2 work together: a submitted import is approved or declined and runs at its scheduled time.

---

## Phase 5: User Story 3 - Imported history reads as if it had always been in Zulip (Priority: P1)

**Goal**: Imported messages are written in committed batches of 5,000 with their original sent time, matched sender, topic and conversation. No notifications, mentions or edit history are created.

**Dependency**: The writes use channel creation and merging (Phase 7, US5) and account matching (Phase 6, US4). Implement those write tasks before running the US3 tests.

**Independent Test**: Import a sample export into an organization with existing messages in the same channel and DM pair. Check topics, DM joins, original timestamps and that no notifications were generated.

### Tests for User Story 3

- [ ] T036 [P] [US3] Write `zerver/tests/test_history_import_write.py` covering spec US3 scenarios 1 to 7: messages go into the merged channel; a Slack thread or Mattermost reply chain is one topic; a non-thread message is under topic "imported from <source>"; a source DM joins the existing DM conversation; a group DM keeps its participants; no notification, email, push or unread badge and no Mentions entry is created (SC-005); no edit history entry is created; reactions, pinned and starred state carry over (FR-036).

### Implementation for User Story 3

- [ ] T037 [US3] Create `zerver/lib/history_import/write.py` (NEW), the batch writer. Each batch holds up to 5,000 messages (`HistoryImportBatch.message_count`), and runs in one transaction that also creates its `HistoryImportBatch` row with `committed_at` and its `HistoryImportSourceRecord` rows. Unique `HistoryImportBatch.sequence` per import. A resumed run skips committed sequences (FR-046; research.md D7).
- [ ] T038 [US3] In `zerver/lib/history_import/write.py`, bulk-insert `Message` and `UserMessage` rows with the original `date_sent` and flags set so that nothing is unread, mentioned or alerting. Never use `do_send_messages` (FR-034; plan.md Constraints). Create `HistoryImportSourceRecord` rows with `kind` `message` and `zulip_message_id` set (`HistoryImportSourceRecord.zulip_message_id`, `HistoryImportSourceRecord.source_key`; research.md D9).
- [ ] T039 [US3] In `zerver/lib/history_import/write.py`, assign topics: Slack threads and Mattermost reply chains become one topic, and other messages get the topic "imported from <source>" (FR-031).
- [ ] T040 [US3] In `zerver/lib/history_import/write.py`, send source DMs into the existing Zulip DM conversation with the same participants, and create one only when none exists. Group DMs keep their participants (FR-032).
- [ ] T041 [US3] In `zerver/lib/history_import/write.py`, carry over reactions and custom emoji that the converters support. Where an organization emoji has the same name, keep the existing organization emoji (FR-036, FR-037).
- [ ] T042 [US3] In `zerver/lib/history_import/write.py`, carry over pinned and starred state where the source format supports it (FR-036).
- [ ] T043 [US3] **[BLOCKED: D1]** Order imported messages by sent time relative to existing messages in the same channel and topic (FR-033; spec US3 scenario 1). This cannot be implemented until the product decision in research.md D1 is recorded. Do not choose an option silently.
- [ ] T044 [US3] Add the `history_import_run` handler in `zerver/worker/deferred_work_high_latency.py`. It moves the import from `approved` to `running`, then to `completed` or `failed`, runs the batch writer, and writes `current_phase` `writing` (research.md D8; data-model.md `HistoryImport.current_phase`).

**Checkpoint**: Message writes work for everything except the ordering in T043. That ordering stays blocked until D1 is decided.

---

## Phase 6: User Story 4 - People keep their access, and offboarding is respected (Priority: P1)

**Goal**: Source people are matched by email. Unmatched people get new accounts without passwords. Deactivated accounts stay deactivated. Roles are raised only, and only after approval.

**Independent Test**: Import an export with a matched active person, a matched person deactivated in Zulip, an unmatched person, a source owner and a source guest, then check each outcome.

### Tests for User Story 4

- [ ] T045 [P] [US4] Write `zerver/tests/test_history_import_people.py` covering spec US4 scenarios 1 to 7: a matched active account (with different email letter case) keeps its name, avatar, time zone and settings; a matched deactivated account stays deactivated (SC-004); an unmatched person gets an active account with no password and no invitation email; a Member matched to a source Administrator becomes Administrator only after approval; an Administrator matched to a source Member stays Administrator (FR-025); source channel members who left are not subscribed (FR-030); a source deactivated or deleted person is created or kept deactivated (FR-027); a source person without an email gets a placeholder that cannot sign in (spec Edge Cases); duplicate email matches block submission.

### Implementation for User Story 4

- [ ] T046 [US4] Create `zerver/lib/history_import/people.py` (NEW, plan addition). It creates unmatched accounts through the existing account-creation helper in `zerver/lib/create_user.py`, active, with no password and no invitation email. It takes the source name, avatar and time zone (FR-023, FR-026).
- [ ] T047 [US4] In `zerver/lib/history_import/people.py`, leave matched accounts unchanged except for role and subscriptions. Keep the existing name, avatar, time zone and settings (FR-026). Keep deactivated accounts deactivated, whatever the source status (FR-024, FR-027; SC-004).
- [ ] T048 [US4] In `zerver/lib/history_import/people.py`, set the role after approval only, to the higher of the current role and the role mapped from the source, per the role table in the PRD §8.2 (FR-025). Never lower a role. Confirm the PRD table is available to the repository before coding, since it is not in the repo. This is a security-sensitive change (spec Assumptions "Role elevation").
- [ ] T049 [US4] In `zerver/lib/history_import/people.py`, give a source person without an email a placeholder account that shows the source name and cannot sign in (spec Edge Cases).
- [ ] T050 [US4] In `zerver/lib/history_import/people.py`, subscribe source channel members to the imported Zulip channel. Do not subscribe people who had left the source channel (FR-030).

**Checkpoint**: People are matched and written per the rules, and role changes happen only after approval.

---

## Phase 7: User Story 5 - Source channels merge with matching Zulip channels (Priority: P2)

**Goal**: Source channels merge into existing channels with the same name (case-insensitive), keeping their settings. Unmatched channels are created. Excluded channels are skipped entirely.

**Independent Test**: Import an export with three source channels: one that matches an existing channel with different case, one with no match, and one excluded. Check one merge, one creation and one skipped channel.

### Tests for User Story 5

- [ ] T051 [P] [US5] Write `zerver/tests/test_history_import_channels.py` covering spec US5 scenarios 1 to 4: "Design" merges into existing "design" with no new channel; a matched private channel stays private and its settings are unchanged; an unmatched channel is created with the source name, description and privacy; an excluded channel gets nothing created, merged or subscribed; two source channels matching one Zulip channel block submission (spec Edge Cases).

### Implementation for User Story 5

- [ ] T052 [US5] In `zerver/lib/history_import/write.py` (or a helper it calls), create unmatched channels through the existing channel-creation action in `zerver/actions/streams.py`, with the source name, description and privacy (FR-029). Confirm the action name first. Do not bypass the action.
- [ ] T053 [US5] In `zerver/lib/history_import/write.py`, merge matched channels without changing their settings (FR-029). Re-check each match at run time, and create a channel if no active match remains (spec Edge Cases).
- [ ] T054 [US5] Subscribe the members of each channel to the channel that receives its messages, using the subscription action in `zerver/actions/streams.py`. Apply the private-channel additions shown in `HistoryImport.preview` `subscriptions` only after approval (FR-030; spec Assumptions "Subscription changes").
- [ ] T055 [US5] Skip excluded source channels in the write path and in the preview totals (FR-013; spec US5 scenario 4).

**Checkpoint**: Channel merge, creation and exclusion behave as specified and are tested.

---

## Phase 8: User Story 6 - Files stay available after the source is shut down (Priority: P2)

**Goal**: Files on any host the export references are copied into Zulip, owned by the message's sender. Failed files keep their link and are listed in the summary.

**Independent Test**: Import an export whose messages reference a vendor-domain file, a customer-domain file and an unreachable host. Check that the first two are stored in Zulip and the third stays a link and is listed in the summary.

**Security gate**: File downloads may not be enabled outside development until the security review in T088 is complete.

### Tests for User Story 6

- [ ] T056 [P] [US6] Write `zerver/tests/test_history_import_files.py` covering spec US6 scenarios 1 to 3: a vendor-domain file is copied and owned by the sender; a customer-domain file is copied the same way; a file that fails after retries keeps its original link, the run continues, and the summary lists it with its reason (SC-007); a non-https file URL is not fetched and is listed (FR-041); credentials are sent only to the source vendor's hosts (FR-039).

### Implementation for User Story 6

- [ ] T057 [US6] Create `zerver/lib/history_import/files.py` (NEW). Download each file through `zerver/lib/history_import/outbound.py` with retries, and store it in Zulip's upload backend owned by the message's sender. Link the imported message to the Zulip copy (FR-038, FR-040). Non-https URLs are left as links (FR-041). Credentials go only to the source vendor's hosts (FR-039).
- [ ] T058 [US6] In `zerver/lib/history_import/files.py`, record each file that cannot be stored, with its reason, in the completion summary (`HistoryImport.summary`). A failed file does not fail the run (FR-042; SC-007).
- [ ] T059 [US6] In `zerver/lib/history_import/write.py`, write the file links for imported messages and create `HistoryImportSourceRecord` rows with `kind` `file` (`HistoryImportSourceRecord.kind`; data-model.md).
- [ ] T060 [US6] Count files for `HistoryImport.preview` `estimates` and `outbound_hosts` in `zerver/lib/history_import/preview.py` (FR-012; research.md D5 item 6).

**Checkpoint**: Files are copied or listed with a reason, and the outbound policy is applied.

---

## Phase 9: User Story 7 - Track progress and learn the outcome (Priority: P2)

**Goal**: The page shows progress by phase, and the import manager and owners get a completion or failure message. Failed runs resume from the last committed batch. Credentials and temporary files are deleted when they are no longer needed.

**Independent Test**: Run an import while watching the page. Check that phases and counts advance, and that the summary matches the organization's counts afterward.

### Tests for User Story 7

- [ ] T061 [P] [US7] Write `zerver/tests/test_history_import_progress.py` (NEW, plan addition) covering spec US7 scenarios 1 to 3 and FR-044 to FR-047: `history_import` events go to the import manager and owners only; `phase_counts` advance; the completion summary counts match the writes; a failed run sets `failure_reason`, notifies the manager and owners, and resumes from the last committed batch after a link change; credentials are deleted on completion and on permanent failure (`HistoryImport.credentials`); the temporary directory is removed.

### Implementation for User Story 7

- [ ] T062 [US7] Add the `history_import` event type in `zerver/lib/events.py`, sent to the import manager and organization owners on status or phase change, and at a bounded interval during writes (FR-043; contracts/history-import-api.md Events; `docs/subsystems/events-system.md`).
- [ ] T063 [US7] Handle the `history_import` event in `web/src/server_events_dispatch.ts` and update `web/src/settings/history_import.ts` without a page reload (FR-043).
- [ ] T064 [US7] Update `HistoryImport.current_phase` (`downloading_archive`, `converting`, `downloading_files`, `writing`) and `HistoryImport.phase_counts` in the worker steps (`zerver/worker/deferred_work_high_latency.py`, `zerver/lib/history_import/write.py`, `zerver/lib/history_import/files.py`) (FR-043).
- [ ] T065 [US7] Build the completion summary in `zerver/lib/history_import/summary.py` (channels created and merged, accounts created and matched, messages and files imported, files not downloaded) and store it in `HistoryImport.summary`. Send it as a direct message to the import manager and every owner (FR-044; SC-003).
- [ ] T066 [US7] On failure, set `HistoryImport.status` to `failed` and `HistoryImport.failure_reason`. Notify the import manager and owners, and write the `history_import_failed` audit entry (FR-045, FR-048; contracts/history-import-api.md Error handling).
- [ ] T067 [US7] Add `POST /json/history_imports/{history_import_id}/resume` to `zerver/views/history_import.py` and `zproject/urls.py`. It resumes from the last committed batch once the archive link is replaced. **Decision (not in the contract)**: resume is allowed for `failed` imports whose failure is resumable, and the contract is updated in T089 (FR-045; spec Edge Cases).
- [ ] T068 [US7] Delete `HistoryImport.credentials` and `HistoryImport.archive_upload_path` when the run completes or fails permanently, and keep credentials for resumable failures (FR-047; data-model.md open decision on deleted credentials).
- [ ] T069 [US7] Delete the temporary archive directory on completion and on failure (research.md D3).
- [ ] T070 [US7] Write the `history_import_started` and `history_import_completed` audit entries with summary counts (FR-048).
- [ ] T071 [US7] Add the progress view, phase counts, summary and Resume button to `web/src/settings/history_import.ts`.

**Checkpoint**: Progress, summary, failure and resume work, and secrets are removed when they are no longer needed.

---

## Phase 10: User Story 8 - Keep archive links working until the run starts (Priority: P3)

**Goal**: The import manager can replace an expired archive link before the run starts, and the import keeps its preview, approval and schedule.

**Independent Test**: Create an import with an archive link that will expire before its scheduled start. Update the link before the start, and check that the run uses the new link and keeps its approval.

### Tests for User Story 8

- [ ] T072 [P] [US8] Add tests for link replacement to `zerver/tests/test_history_import_approval.py`. Cover: a new https link keeps `preview`, `approved_by`, `approved_at` and `scheduled_start` (spec US8 scenario 1); an `http://` link is refused (`HistoryImport.archive_link`); a change once the status is `running` is refused (spec US8 scenario 2; FR-019); a change on a resumable `failed` import is accepted (T067 decision).

### Implementation for User Story 8

- [ ] T073 [US8] Accept `archive_link` in `PATCH /json/history_imports/{history_import_id}` in `zerver/views/history_import.py` and `zerver/actions/history_import.py`. Require https (`HistoryImport.archive_link`; FR-005). Allow the change before the run and on resumable failures. Re-run the preview check, which re-downloads the archive, and keep the existing preview, approval and schedule (FR-007).
- [ ] T074 [US8] Add the archive link control to `web/src/settings/history_import.ts`, shown only while the change is allowed.

**Checkpoint**: All eight user stories are implemented and tested.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, rollout, verification and review gates.

- [ ] T075 [P] Write the help center article `starlight_help/src/content/docs/import-history.md` and update related articles, following `docs/documentation/helpcenter.md` (plan.md D11; spec Assumptions "Help center").
- [ ] T076 [P] Confirm that the `/json/history_imports` endpoints are not exposed in the public API. If they are, update `zerver/openapi/zulip.yaml`, the changelog and the API docs per `.claude/rules/api-changelog.md` (research.md D11).
- [ ] T077 Run `./tools/lint` on every changed file, including mypy (AGENTS.md Testing Requirements).
- [ ] T078 Run `./tools/test-backend zerver.tests.test_history_import_access zerver.tests.test_history_import_preview zerver.tests.test_history_import_people zerver.tests.test_history_import_channels zerver.tests.test_history_import_write zerver.tests.test_history_import_approval zerver.tests.test_history_import_files zerver.tests.test_history_import_outbound zerver.tests.test_history_import_progress`. Run `zerver.tests.test_history_import_write` and `zerver.tests.test_history_import_files` only after D1 and the security review are complete.
- [ ] T079 Run `./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer` and confirm the self-serve flow is unchanged (FR-052).
- [ ] T080 Run `./tools/test-js-with-node` and confirm the web tests pass.
- [ ] T081 [P] Visually check the complete Import history page (all states, errors and narrow widths) with the visual-test skill, in light and dark themes.
- [ ] T082 Walk through `specs/001-history-import/quickstart.md` scenarios 1 to 8 and record each result.
- [ ] T083 Check the migration against `docs/subsystems/schema-migrations.md` and confirm whether the migration review process applies (data-model.md Migration plan).
- [ ] T084 Verify that every commit follows the phase split in plan.md "Phased delivery and commit plan". Keep T001 in its own commit, and keep moves separate from changes.
- [ ] T085 Run `/self-review` (`.claude/skills/self-review/SKILL.md`) before opening a PR, and prefix the PR title with `[ai]`.
- [ ] T086 [P] Confirm the three converters' output in `zerver/data_import/` still matches the self-serve import tests after T001 (FR-052; research.md "What the existing code does").
- [ ] T087 Check the ordering decision in research.md D1 before enabling any run. Record the decision there and update T043.
- [ ] T088 **Security review gate**: have a security reviewer sign off on research.md D5 (outbound policy, DNS pinning, RFC 1918 choice, host approval in the preview) and the role-elevation flow (spec Assumptions). No file or archive download code may be enabled outside development until this review is complete (AGENTS.md "When to Pause and Discuss").
- [ ] T089 Update `specs/001-history-import/contracts/history-import-api.md` to add the resume endpoint (T067) and the failed-import link replacement (T073), and to record the excluded-channel re-approval rule from its Notes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 must land before any feature code.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Priority order is P1 (US1 to US4), then P2 (US5 to US7), then P3 (US8).
  - US1 and US2 are independent of the write path. Their tests run without any message written.
  - US3 needs the channel and people writes from US5 and US4 before its tests can run.
  - US6 and US7 need the write path from US3.
  - US8 needs US1 and US2.
- **Polish (Final Phase)**: Depends on the stories being built. T088 and T087 gate enabling runs and file downloads outside development.

### Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after US1 (uses the preview and the submit flow).
- **US3 (P1)**: Starts after US4 and US5 writes exist. Ordering (T043) is blocked on D1.
- **US4 (P1)**: Starts after US1 (uses the matching in T015).
- **US5 (P2)**: Starts after US1 (uses the matching in T015).
- **US6 (P2)**: Starts after US3 (file links are written with messages) and T011.
- **US7 (P2)**: Starts after US3 (the run) and US2 (approval).
- **US8 (P3)**: Starts after US1 and US2.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before services, services before endpoints, endpoints before the web UI.

### Parallel Opportunities

- T002, T006, T010 and T012 are in different files and can run in parallel.
- Within each story, the test task marked [P] runs in parallel with the story's other test tasks.
- T024, T081 and T086 are independent and can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests first, in parallel with each other
Task: "T013 Write zerver/tests/test_history_import_preview.py"

# Then, in parallel where the files differ
Task: "T014 Create zerver/data_import/history_import_source.py"
Task: "T015 Create zerver/lib/history_import/matching.py"
Task: "T018 Create zerver/lib/history_import/credentials.py"
Task: "T022 Create web/src/settings/history_import.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (T001 to T002).
2. Complete Phase 2 (T003 to T012). This is the gate for everything else.
3. Complete Phase 3 (US1). The preview works and nothing is written.
4. **Stop and validate**: check the preview against a sample export and the quickstart scenario 1.

### Incremental Delivery

1. Foundational, then US1: start and preview. Preview-only, so it can ship with "run not available yet" (plan.md Phase 2 and 3 note).
2. US2: approval and scheduling.
3. US4 and US5: people and channel writes.
4. US3: message writes, once D1 is decided (T043).
5. US6: files, once T088 is complete.
6. US7 and US8: progress, resume and link replacement.
7. Polish and rollout.

### Decisions Made Without Input

Nobody was available to answer questions, so these choices were made and are recorded here for review:

1. **Tests included**: AGENTS.md requires tests, and plan.md names the test modules.
2. **D1 left blocked**: the ordering task (T043) is not implemented. The product decision is not made here, because research.md says not to pick it silently. Message writes proceed without ordering.
3. **D5 implemented as recommended** (link-local, metadata and loopback refused; RFC 1918 allowed; host pinning), with a mandatory security review (T088) before enabling downloads outside development.
4. **Resume and failed-import link replacement allowed** (T067, T073). The contract said link changes are allowed only before the run, but FR-045 needs resumable failures to be fixed.
5. **Plan additions**: `zerver/lib/history_import/people.py`, `zerver/tests/test_history_import_access.py` and `zerver/tests/test_history_import_progress.py`. Each is marked in the tasks above.
6. **Excluded-channel changes after approval** require a new submission and approval (contracts/history-import-api.md Notes; recorded in T089).
7. **T001 converter refactor not needed**: the converters in `zerver/data_import/` already produce records without writing to the database. `zerver/data_import/import_util.py` builds unsaved `Realm` and `UserProfile` objects, and the write happens only in `do_import_realm`. The preview can convert into a temporary directory (research D3), so no code change was made for T001.
8. **T004 per-organization flag**: no existing per-realm feature-flag mechanism was found (`git grep` for realm feature flags in `zerver/models` returned nothing). The flag is `Realm.history_import_enabled` (default false, not user-facing). Added in migration `0819_history_import_models`.
9. **T005 owner-only changes**: `can_import_history_group` is added to the owner-only list in `zerver/views/realm.py`, matching `can_manage_billing_group`. The default is the Administrators system group.
10. **T007 migration**: three migrations, following the nullable add, backfill, then non-null pattern. `0819_history_import_models`, `0820_set_default_value_for_can_import_history_group`, `0821_alter_realm_can_import_history_group`.
11. **T011 pinned connections**: the connection goes to the checked address through a `PinnedAddressAdapter` while TLS keeps the original host name. Proxy environment variables are ignored, so they cannot bypass the address check.
12. **Feature level**: the API change is recorded as `ZF-3068d8` in `api_docs/unmerged.d/` and `zerver/openapi/zulip.yaml`, with "New in Zulip 14.0", since `version.py` is 14.0-dev.


---

## Task Summary

- Total tasks: 89
- Setup: 2 (T001 to T002)
- Foundational: 10 (T003 to T012)
- US1: 13 (T013 to T025)
- US2: 10 (T026 to T035)
- US3: 9 (T036 to T044), of which T043 is blocked on D1
- US4: 6 (T045 to T050)
- US5: 5 (T051 to T055)
- US6: 5 (T056 to T060)
- US7: 11 (T061 to T071)
- US8: 3 (T072 to T074)
- Polish: 15 (T075 to T089)
