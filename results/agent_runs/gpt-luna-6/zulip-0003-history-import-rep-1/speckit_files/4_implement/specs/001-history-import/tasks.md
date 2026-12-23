---
description: "Task list for history import into an existing organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/history-import-http.md`, `quickstart.md`

**Tests**: Include story-level backend and frontend test tasks for the scenarios and verification suites specified by the feature artifacts.

**Organization**: Tasks are grouped by user story to enable incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it uses different files and has no dependency on incomplete tasks.
- **[Story]**: User story served by the task (US1 through US5).
- Paths are repository-relative and follow the implementation plan.

## Phase 1: Setup

**Purpose**: Establish the server-level rollout switch independently of the upload-size limit.

- [X] T001 Define the `HISTORY_IMPORTS_ENABLED` rollout switch in `zproject/default_settings.py`: keep self-hosted 13.0 opt-in, make the 13.1 self-hosted default enabled, explicitly enable Zulip Cloud, and keep the switch independent of `MAX_WEB_DATA_IMPORT_SIZE_MB`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the durable shared data model and worker scheduling foundation required by every story.

- [X] T002 Add the `HistoryImport` model and `Realm.history_imports_group` field in `zerver/models/history_import.py` and `zerver/models/realms.py`, following `specs/001-history-import/data-model.md` for each field: `HistoryImport.realm`, `HistoryImport.manager`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.archive_kind`, `HistoryImport.archive_reference`, `HistoryImport.archive_sha256`, `HistoryImport.source_credentials_ciphertext`, `HistoryImport.source_credentials_nonce`, `HistoryImport.encryption_version`, `HistoryImport.preview`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.scheduled_start`, `HistoryImport.submitted_at`, `HistoryImport.approved_at`, `HistoryImport.started_at`, `HistoryImport.completed_at`, `HistoryImport.approved_by`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`, `HistoryImport.current_phase`, `HistoryImport.progress_counts`, `HistoryImport.checkpoint`, `HistoryImport.completion_summary`, `HistoryImport.failure_code`, `HistoryImport.failure_message`, `HistoryImport.created_at`, `HistoryImport.updated_at`, and `Realm.history_imports_group`.
- [X] T003 Create rolling-deploy-safe schema migrations for `HistoryImport` and `Realm.history_imports_group` in `zerver/migrations/`.
- [X] T004 Add high-latency worker dispatch and durable due-import claiming in `zerver/worker/deferred_work_high_latency.py` and `zerver/management/commands/start_scheduled_history_imports.py`, passing import IDs and non-secret control fields only.

**Checkpoint**: Persistent import state and durable worker scheduling are ready for story implementation.

---

## Phase 3: User Story 1 - Import history into the current organization (Priority: P1)

**Goal**: Let an authorized manager prepare, preview, submit, schedule, and run a Slack, Mattermost, or Teams import into the existing organization.

**Independent Test**: Complete an import from each supported source into an organization with existing data; verify that it updates the same organization, displays the preview and exclusions, and exposes the status and summary.

### Tests for User Story 1

- [X] T005 [P] [US1] Add backend coverage for source preparation, archive upload and URL handling, preview estimates, exclusions, same-archive URL refresh, and existing-organization targeting in `zerver/tests/test_history_import.py`.
- [X] T006 [P] [US1] Add frontend coverage for archive selection, preview, channel exclusion, submit flow, and import-list status in `web/tests/history_import.test.ts`.

### Implementation for User Story 1

- [X] T007 [P] [US1] Implement bounded HTTPS archive retrieval, redirect and destination validation, digest calculation, restricted temporary staging, and authenticated encryption helpers in `zerver/lib/history_import.py`.
- [X] T008 [US1] Adapt Slack, Mattermost, and Teams converters to prepare an existing-realm import preview with channel collisions, channel and people counts, message/file estimates, and date range in `zerver/data_import/history_import.py`.
- [X] T009 [US1] Implement create, list, detail, submit, and import-page request handling with realm-scoped lookups and safe JSON responses in `zerver/views/history_import.py`.
- [X] T010 [US1] Register the history-import page, approval-page route, and internal JSON routes in `zproject/urls.py`.
- [X] T011 [P] [US1] Add the existing-organization history-import page shell in `templates/zerver/realm_history_import.html`.
- [X] T012 [US1] Implement source selection, upload or HTTPS-link input, preview display, channel exclusion, submission, and status list UI in `web/src/history_import.ts`.
- [X] T013 [US1] Enqueue asynchronous preparation and apply operations, preserve preview state on same-digest archive-link refresh, and handle upload-size errors in `zerver/actions/history_import.py` and `zerver/lib/history_import.py`.

**Checkpoint**: Managers can prepare and submit existing-organization imports and follow their state.

---

## Phase 4: User Story 2 - Control who can import and approve a migration (Priority: P1)

**Goal**: Let owners configure import managers and enforce owner approval, decline, cancellation, and pre-start edit rules.

**Independent Test**: Configure an import-manager group, confirm its members can manage imports, confirm owners control approval of manager-started imports, and confirm ordinary members are denied.

### Tests for User Story 2

- [X] T014 [P] [US2] Add backend coverage for group permissions, owner-only decisions, actor-specific cancellation and edits, and invalid lifecycle transitions in `zerver/tests/test_history_import.py`.
- [X] T015 [P] [US2] Add frontend coverage for the owner approval view and manager/owner action visibility in `web/tests/history_import.test.ts`.

### Implementation for User Story 2

- [X] T016 [P] [US2] Integrate `history_imports_group` into realm permission-setting validation, audit logging, event serialization, and the Administrators default in `zerver/actions/realm_settings.py` and `zerver/views/realm.py`.
- [X] T017 [P] [US2] Expose the history-import group in organization settings UI and settings state in `web/src/settings_config.ts` and `web/src/settings_data.ts`.
- [X] T018 [US2] Implement server-side owner and configured-group authorization plus submit, approve, decline, cancel, schedule-edit, and pre-start archive-refresh transitions in `zerver/actions/history_import.py`.
- [X] T019 [US2] Add approval, decline, cancel, schedule, and archive-refresh JSON handlers with safe state and permission errors in `zerver/views/history_import.py` and `zproject/urls.py`.
- [X] T020 [US2] Send each owner a direct approval request and render a read-only mobile-usable approval page in `zerver/actions/history_import.py` and `templates/zerver/realm_history_import.html`.
- [X] T021 [US2] Add approval, decline, cancellation, schedule-edit, and archive-refresh controls to `web/src/history_import.ts`.

**Checkpoint**: Import permissions and all pre-start approval controls are enforced by the server and usable from the web client.

---

## Phase 5: User Story 3 - Preserve people's identities and access (Priority: P1)

**Goal**: Map source people to existing accounts safely, create missing accounts without invitations, and preserve access and channel membership rules.

**Independent Test**: Import matching and new people with varied source roles and states; verify case-insensitive matching, profiles, role mapping, deactivation, and included-channel subscriptions.

### Tests for User Story 3

- [X] T022 [US3] Add backend coverage for email matching, role mappings, profile preservation, account creation without invitations, deactivation, deleted source users, and channel subscriptions in `zerver/tests/test_history_import.py`.

### Implementation for User Story 3

- [X] T023 [US3] Implement case-insensitive real-email matching and source-role mapping for Slack, Mattermost, and Teams in `zerver/data_import/history_import.py`.
- [X] T024 [US3] Create unmatched accounts without passwords or invitation emails, preserve matched profiles and settings, raise matched roles only when mapped source roles are higher, and preserve deactivation in `zerver/data_import/history_import.py`.
- [X] T025 [US3] Apply included source-channel memberships while omitting members who had left and never reactivating deactivated Zulip users in `zerver/data_import/history_import.py`.

**Checkpoint**: Imported history consistently resolves to the correct active or inactive Zulip identities.

---

## Phase 6: User Story 4 - Find old conversations alongside current ones (Priority: P1)

**Goal**: Merge source channels and direct conversations into existing destinations and write historical messages without normal send side effects.

**Independent Test**: Import threaded and unthreaded channel history and one-to-one and group DMs into an organization with matching destinations; verify destination mapping, membership, topics, authors, timestamps, ordering, reactions, and absence of notifications/unread state.

### Tests for User Story 4

- [X] T026 [US4] Add backend coverage for channel matching and creation, DM reuse, topic conversion, sent-time ordering, supported message state, and suppressed send side effects in `zerver/tests/test_history_import.py`.

### Implementation for User Story 4

- [X] T027 [P] [US4] Resolve channels by case-insensitive name, preserve matched channel settings, and create unmatched channels with supported source metadata in `zerver/data_import/history_import_channels.py`.
- [X] T028 [P] [US4] Resolve one-to-one and group direct conversations to existing recipient groups or create the corresponding groups for mapped participants in `zerver/data_import/history_import_direct_messages.py`.
- [X] T029 [US4] Convert source thread and reply-chain topics, label unthreaded history by source, and write messages with mapped authors and original timestamps through bounded historical bulk insertion in `zerver/data_import/history_import.py`.
- [X] T030 [US4] Preserve supported reactions, custom emoji, and pinned or starred state without replacing same-name organization emoji in `zerver/data_import/history_import.py`.
- [X] T031 [US4] Ensure imported rows create no notifications, unread or Mentions state, edit-history entries, or imported label in `zerver/data_import/history_import.py`.

**Checkpoint**: Imported messages appear in the correct existing or new conversations as historical records.

---

## Phase 7: User Story 5 - Track files and import progress (Priority: P2)

**Goal**: Report import progress and outcomes, preserve source links for unavailable files, and make completion notices and welcome messages explicit.

**Independent Test**: Import downloadable and persistently unavailable files; verify copied attachment ownership, preserved failed-file links and summaries, phase progress, completion notices, and opt-in welcome behavior.

### Tests for User Story 5

- [X] T032 [P] [US5] Add backend coverage for successful and failed attachment retrieval, checkpoint redelivery, progress phases, completion/failure notices, and explicit welcome delivery in `zerver/tests/test_history_import.py`.
- [X] T033 [P] [US5] Add frontend coverage for progress phases, counts, completion summaries, and failed-file details in `web/tests/history_import.test.ts`.

### Implementation for User Story 5

- [X] T034 [P] [US5] Download supported source and external-host attachments with bounded retries, attach stored copies to mapped senders, and retain original links while recording unavailable files in `zerver/data_import/history_import_files.py`.
- [X] T035 [P] [US5] Persist phase counts and atomic replay checkpoints with each bounded import batch and report safe partial completion on failure in `zerver/actions/history_import.py`.
- [X] T036 [US5] Build completion summaries and direct completion/failure notices for the manager and every owner in `zerver/actions/history_import.py`.
- [X] T037 [US5] Implement the explicit post-completion welcome action for newly created accounts in `zerver/actions/history_import.py` and `zerver/views/history_import.py`.
- [X] T038 [US5] Display phase progress, counts, completion summaries, and unavailable files in `web/src/history_import.ts`.

**Checkpoint**: Managers can follow long-running imports and act on a complete, accurate outcome report.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Document the user-facing workflow, verify the existing converters remain unchanged, and validate the integrated feature.

- [X] T039 [P] Document supported archive preparation, approval, scheduling, and file recovery steps in `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx`.
- [X] T040 [P] Add regression coverage confirming the existing new-organization Slack, Mattermost, and Teams importers retain their behavior in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py`, and `zerver/tests/test_microsoft_teams_importer.py`.
- [X] T041 Run the feature quickstart scenarios and verify rollout defaults and upload-limit independence in `specs/001-history-import/quickstart.md` and `zproject/default_settings.py`.
- [X] T042 Validate bounded batches and the one-million-message completion target with a representative load scenario in `zerver/tests/test_history_import.py`.
- [X] T043 Review archive URL validation, credential encryption and deletion, redaction, and key-rotation failure behavior in `zerver/lib/history_import.py` and `zerver/actions/history_import.py`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish the independent rollout setting first.
- **Foundational (Phase 2)**: Depends on Setup; model and worker scheduling block story work.
- **User Stories (Phases 3-7)**: Begin after Phase 2. Identity, conversation, and file handling can be implemented on separate files; the complete end-to-end flow is validated after its contributing stories are integrated.
- **Polish (Phase 8)**: Depends on all desired user stories; security and load validation follow their implementation.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; delivers archive intake, preparation, preview, and import workflow. The end-to-end acceptance scenario uses the identity, conversation, and file handlers delivered in US3-US5.
- **User Story 2 (P1)**: Starts after Phase 2; adds configurable access and owner-controlled transitions around US1's workflow.
- **User Story 3 (P1)**: Starts after Phase 2; provides identity and membership mapping consumed by conversation and file import.
- **User Story 4 (P1)**: Starts after Phase 2 and uses the identity mappings from US3 for authors and participants.
- **User Story 5 (P2)**: Starts after Phase 2 and uses the mapped users and messages from US3-US4 for file ownership and final counts.

### Within Each User Story

- Write the story's backend and frontend tests first and confirm the relevant cases fail before implementation.
- Keep model and migration work in Phase 2 before lifecycle or worker code.
- Within US4, channel and direct-conversation resolvers are independent modules; historical message writing follows both.
- Within US5, attachment handling and lifecycle progress/checkpoint recording are separate modules and can proceed in parallel after their shared data contract is agreed.

### Parallel Opportunities

- T002 creates the model, T003 adds its migration, and T004 builds worker scheduling against the finalized model.
- In US1, T007 and T011 can proceed in parallel; T005 and T006 test files can be authored in parallel.
- In US2, T016 and T017 touch backend settings and web settings files and can proceed in parallel; T014 and T015 test files can also be authored in parallel.
- US3 has a sequential identity-to-account-to-membership pipeline in the same planned importer module; no implementation tasks are marked parallel.
- In US4, T027 and T028 are independent destination resolvers in separate files; T026 tests can be authored independently of implementation.
- In US5, T034 and T035 are separate attachment and lifecycle modules; T032 and T033 test files can be authored in parallel.
- Across stories, US2 permission UI, US3 identity mapping, and US4 destination resolution can be staffed independently after foundational state exists; integration tests should wait until dependencies are present.

## Parallel Examples

### User Story 1

```text
Task: T007 Implement bounded archive retrieval and encryption in zerver/lib/history_import.py
Task: T011 Add the history-import page shell in templates/zerver/realm_history_import.html
```

### User Story 2

```text
Task: T016 Integrate backend realm permission settings in zerver/actions/realm_settings.py and zerver/views/realm.py
Task: T017 Expose the permission group in web/src/settings_config.ts and web/src/settings_data.ts
```

### User Story 3

The identity, account lifecycle, and membership tasks are sequential and share the planned importer module, so this story has no independent implementation pair to run in parallel.

### User Story 4

```text
Task: T027 Resolve channels in zerver/data_import/history_import_channels.py
Task: T028 Resolve direct conversations in zerver/data_import/history_import_direct_messages.py
```

### User Story 5

```text
Task: T034 Download and attach files in zerver/data_import/history_import_files.py
Task: T035 Persist progress and checkpoints in zerver/actions/history_import.py
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 archive intake, conversion preview, exclusion, submission, and status flow.
3. Complete the dependent identity, conversation, authorization, and file handlers needed for a representative end-to-end import (US2-US5).
4. Validate imports for each supported source in an organization that already contains channels, accounts, and messages.

### Incremental Delivery

1. Establish the rollout setting, durable state, and worker scheduling.
2. Deliver archive preparation and preview, then owner and manager controls.
3. Add identity mapping and existing conversation merges.
4. Add file handling, progress, failure summaries, and explicit welcome action.
5. Complete regression checks against the existing new-organization importers and follow `quickstart.md`.

### Parallel Team Strategy

1. Complete the model, its migration, and the worker scheduling foundation.
2. Assign separate contributors to US2 permission controls, US3 identity mapping, and US4 destination resolution.
3. Integrate those components into US1's lifecycle and US5's file/progress pipeline.
4. Run story tests and the quickstart after integration.

## Notes

- Every task is a checkbox with a sequential ID; `[P]` is used only for independent file work, and every user-story task has its story label.
- `data-model.md` is canonical for field constraints; T002 names each `HistoryImport` field and `Realm.history_imports_group` explicitly.
- Story test tasks precede implementation and should demonstrate failing cases before the related code is added.
