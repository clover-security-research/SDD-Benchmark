---

description: "Task list for importing history into an existing organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/webapp-api.md, quickstart.md

**Tests**: Focused backend and frontend tests are included, following the feature's testing plan, quickstart scenarios, and user-story independent test criteria.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an incremental outcome.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits separate files and has no unfinished task dependency.
- **[Story]**: User story this task implements (US1, US2, US3).
- Each task includes the relevant repository file path.

## Path Conventions

- Backend code and tests: `zerver/`
- Web application code and tests: `web/`
- Help center content: `starlight_help/src/content/docs/`
- Feature design documents: `specs/001-history-import/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the server-level rollout control before implementing import workflows.

- [X] T001 Add `HISTORY_IMPORTS_ENABLED`, enabled by default on Cloud and self-hosted opt-in beginning with Server 13.0 while remaining disabled by default through the 13.1 availability milestone, in `zproject/default_settings.py` and `puppet/zulip/manifests/app_frontend_base.pp`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable records, secure staging, and queue integration required by all user stories.

- [X] T002 Create the history import, channel, person, message, and file models and their migration in `zerver/models/history_import.py` and `zerver/migrations/`; implement the canonical fields and constraints in `data-model.md` for `HistoryImport.realm`, `HistoryImport.source`, `HistoryImport.created_by`, `HistoryImport.approved_by`, `HistoryImport.status`, `HistoryImport.phase`, `HistoryImport.archive_kind`, `HistoryImport.archive_reference`, `HistoryImport.archive_sha256`, `HistoryImport.encrypted_source_credentials`, `HistoryImport.preview`, `HistoryImport.previewed_at`, `HistoryImport.submitted_at`, `HistoryImport.approved_at`, `HistoryImport.declined_by`, `HistoryImport.declined_at`, `HistoryImport.scheduled_start`, `HistoryImport.started_at`, `HistoryImport.completed_at`, `HistoryImport.failed_at`, `HistoryImport.cancelled_at`, `HistoryImport.cancelled_by`, `HistoryImport.checkpoint`, `HistoryImport.progress_counts`, `HistoryImport.result_summary`, `HistoryImport.failure_code`, `HistoryImport.created_at`, `HistoryImport.updated_at`, `HistoryImportChannel.history_import`, `HistoryImportChannel.source_channel_id`, `HistoryImportChannel.source_name`, `HistoryImportChannel.source_description`, `HistoryImportChannel.source_privacy`, `HistoryImportChannel.target_stream`, `HistoryImportChannel.excluded`, `HistoryImportChannel.source_member_ids`, `HistoryImportChannel.preview_action`, `HistoryImportPerson.history_import`, `HistoryImportPerson.source_person_id`, `HistoryImportPerson.source_email`, `HistoryImportPerson.source_name`, `HistoryImportPerson.source_avatar`, `HistoryImportPerson.source_timezone`, `HistoryImportPerson.source_role`, `HistoryImportPerson.source_is_active`, `HistoryImportPerson.target_user`, `HistoryImportPerson.resolution`, `HistoryImportMessage.history_import`, `HistoryImportMessage.source_message_id`, `HistoryImportMessage.source_channel`, `HistoryImportMessage.target_message`, `HistoryImportMessage.source_sent_at`, `HistoryImportMessage.source_thread_id`, `HistoryImportMessage.write_state`, `HistoryImportFile.history_import`, `HistoryImportFile.source_file_id`, `HistoryImportFile.source_url`, `HistoryImportFile.target_attachment`, `HistoryImportFile.status`, `HistoryImportFile.attempt_count`, and `HistoryImportFile.last_error_code`.
- [X] T003 Implement encrypted credential storage, secret redaction, temporary archive staging and cleanup, HTTPS archive validation, bounded fetching, and destination/redirect checks in `zerver/lib/history_import.py`.
- [X] T004 Add high-latency queue event dispatch and worker entry points that carry only import IDs and work checkpoints in `zerver/actions/history_import.py` and `zerver/worker/deferred_work_high_latency.py`.
- [X] T005 Add focused tests for encryption, redaction, archive-link validation, unsafe destinations, and staging cleanup in `zerver/tests/test_history_import.py`.

**Checkpoint**: Shared records and safe asynchronous processing primitives are available to all stories.

---

## Phase 3: User Story 1 - Prepare and submit a history import (Priority: P1)

**Goal**: An authorized manager can prepare a Slack, Mattermost, or Teams import, review its preview, exclude channels, select a start time, and submit it for the appropriate approval.

**Independent Test**: Prepare an import from an upload and an HTTPS link; verify the preview counts and date range, exclude a channel, submit as a non-owner and obtain owner approval, and submit as an owner without a second approval.

### Tests for User Story 1

- [X] T006 [P] [US1] Test source/archive validation, preview counts and date range, exclusions, owner/non-owner submission transitions, and approval requests in `zerver/tests/test_history_import.py`.
- [ ] T007 [P] [US1] Test source selection, archive input, preview rendering, channel exclusion, and submission states in `web/tests/settings_history_import.test.cjs`.

### Implementation for User Story 1

- [X] T008 [US1] Implement source-specific archive parsing and staged preview generation for Slack, Mattermost, and Microsoft Teams using `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, `zerver/data_import/microsoft_teams.py`, and `zerver/lib/history_import.py`.
- [X] T009 [US1] Implement create/preview, retrieve-preview, and pre-submission exclusion operations with upload limits, linked-archive handling, provider credential intake, and server-side authorization in `zerver/views/history_import.py` and `zerver/actions/history_import.py`.
- [X] T010 [US1] Generate preview channel create/merge candidates, person match/create counts, message/file estimates, and date range in `zerver/lib/history_import.py`.
- [X] T011 [US1] Implement explicit lifecycle transitions for preview submission, owner approval/decline, and immediate or scheduled start selection in `zerver/actions/history_import.py`; notify every owner of non-owner submissions without exposing archive links or credentials.
- [X] T012 [US1] Build the source, archive/credential, preview, exclusion, schedule, and submit experience in `web/src/settings_history_import.ts`, `web/templates/settings/history_imports_admin.hbs`, and `web/templates/settings_overlay.hbs`.

**Checkpoint**: Managers can prepare and submit a reviewed import, and owners can approve or decline non-owner submissions.

---

## Phase 4: User Story 2 - Find legacy conversations in the existing organization (Priority: P1)

**Goal**: Imported people, channels, direct messages, historical messages, reactions, and available files appear in the existing organization with their source attribution and timestamps.

**Independent Test**: Complete an import fixture containing matching and new people/channels, current channel memberships, threads, non-threaded messages, direct messages, reactions, emoji, pins, and both retrievable and unavailable files; verify target placement, author/time, retained settings, and absence of normal message side effects.

### Tests for User Story 2

- [X] T013 [P] [US2] Test identity and role mapping, channel merge/create and subscriptions, DM reuse, historical message flags/idempotency, threads/reactions/emoji/pins, and file outcomes in `zerver/tests/test_history_import.py`.

### Implementation for User Story 2

- [X] T014 [US2] Implement person resolution and account creation using case-insensitive real email, per-source role mapping, source profile fields for new accounts, deactivation handling, and preservation of matched profiles and higher roles in `zerver/lib/history_import.py` and `zerver/actions/history_import.py`.
- [X] T015 [US2] Implement case-insensitive channel mapping, create-versus-merge behavior, source privacy/description for new channels, existing channel setting preservation, and subscriptions for current source members only in `zerver/lib/history_import.py` and `zerver/actions/history_import.py`.
- [X] T016 [US2] Resolve direct and group direct-message conversations by canonical participant set, reusing an existing Zulip conversation where available, in `zerver/lib/history_import.py`.
- [ ] T017 [P] [US2] Adapt source converters to stage message bodies, source timestamps, thread/topic mappings, reactions, custom emoji, pins/stars, and attachments while omitting excluded channels in `zerver/data_import/slack_message_conversion.py`, `zerver/data_import/mattermost.py`, `zerver/data_import/microsoft_teams.py`, and `zerver/data_import/microsoft_teams_message_conversion.py`.
- [X] T018 [US2] Implement the chronological, bounded historical message writer with source-to-target idempotency records and historical `UserMessage` flags; prevent notification, unread, mention, bot-trigger, and edit-history side effects in `zerver/lib/history_import.py`.
- [X] T019 [P] [US2] Implement bounded-retry file retrieval with source credentials where required, configured upload storage, message source-link fallback, and per-file outcomes in `zerver/lib/history_import.py`.
- [ ] T020 [US2] Implement resumable archive, conversion, file-retrieval, writing, and finalization batches with durable checkpoints, monotonic counters, partial failure summaries, and credential cleanup in `zerver/worker/deferred_work_high_latency.py` and `zerver/actions/history_import.py`.

**Checkpoint**: A completed import places historical conversations and files into the existing organization without duplicating existing identity/settings or producing ordinary message-send effects.

---

## Phase 5: User Story 3 - Keep import authority and progress visible (Priority: P2)

**Goal**: Owners control import permissions and lifecycle authority while import managers can monitor schedules, phases, progress, and outcomes.

**Independent Test**: Verify owner-configured group permission defaults to Administrators; owners and import managers can see only authorized records and perform allowed actions; due imports start once; progress and terminal summaries reach the import manager and all owners; other members cannot inspect or change imports.

### Tests for User Story 3

- [X] T021 [P] [US3] Test permission-group defaults and changes, realm isolation, record visibility, approval/schedule/link-refresh/cancel authorization, atomic due-job claims, and completion/failure summaries in `zerver/tests/test_history_import.py`.
- [ ] T022 [P] [US3] Test import history visibility, progress/status rendering, schedule controls, and permission settings in `web/tests/settings_history_import.test.cjs`.

### Implementation for User Story 3

- [X] T023 [US3] Add the owner-configurable `can_manage_history_imports_group` realm permission, Administrators default, and `UserProfile` permission helper in `zerver/models/realms.py`, `zerver/models/users.py`, and `zerver/actions/realm_settings.py`.
- [X] T024 [US3] Implement owner-wide versus creator-only list/detail access and enforce feature-flag, realm, record, and transition checks across status, approval, scheduling, link refresh, cancellation, and announcement operations in `zerver/views/history_import.py`.
- [X] T025 [US3] Implement checksum-aware archive-link refresh, schedule updates, pre-start cancellation, and atomic due-import claims and enqueueing in `zerver/actions/history_import.py` and `zerver/worker/deferred_work_high_latency.py`.
- [X] T026 [US3] Implement phase progress and result summaries, completion/failure notifications to the manager and all owners, and an explicitly initiated user-authored organization announcement in `zerver/actions/history_import.py` and `zerver/views/history_import.py`.
- [X] T027 [US3] Complete the import history/status and owner permission settings interface, including submitter/approver/schedule, progress counts, and terminal results in `web/src/settings_history_import.ts` and `web/templates/settings/history_imports_admin.hbs`.

**Checkpoint**: Import authority, scheduling, progress, and outcomes are visible and enforced for each role.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete required user documentation and validate the integrated feature against the design scenarios.

- [X] T028 Add “Import history into an existing organization” and link the Slack, Mattermost, and Teams import articles to it where applicable in `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx`, `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx`, and `starlight_help/src/content/docs/import-from-microsoft-teams.mdx`.
- [ ] T029 Validate million-message batching, resumability, cleanup, and failure recovery against the scenarios in `specs/001-history-import/quickstart.md`; tune batch boundaries in `zerver/lib/history_import.py` and `zerver/worker/deferred_work_high_latency.py`.
- [ ] T030 Run focused backend tests, web client tests, lint for changed Python/TypeScript files, and the settings-flow manual walkthrough from `specs/001-history-import/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 is required before exposing any workflow and can start immediately.
- **Foundational (Phase 2)**: T002-T005 depend on setup; the model, secure staging, and queue primitives block the story phases.
- **User Stories (Phases 3-5)**: All depend on Phase 2. US1 and US2 are both P1 and can proceed in parallel after the foundation, with overlapping source-converter edits sequenced after T008 establishes the preview input contract; US3 is P2 and can proceed after the foundation, with some UI integration naturally following US1.
- **Polish (Phase 6)**: Depends on implementation of the relevant user stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another user story.
- **US2 (P1)**: Starts after Phase 2; no dependency on another user story, though it consumes the shared archive and lifecycle records.
- **US3 (P2)**: Starts after Phase 2; its status/history UI integrates with the import workflow from US1 and processing outcomes from US2.

### Within Each User Story

- Implementations depend on the foundational models, staging, and queue primitives.
- Tests marked `[P]` can be authored independently in their separate test files; implementation tasks may use parallel work only when they touch separate files and have no unfinished dependencies.
- For US2, person/channel mapping and converter adaptation can proceed in parallel; the historical writer depends on staged conversion data, and worker orchestration depends on writer and file-processing boundaries.
- For US3, permission defaults, lifecycle authorization, scheduling, and UI can be split by their listed files after foundational records exist.

### Parallel Opportunities

- T003 and T005 can proceed independently of model implementation after the feature setting is established.
- Within US1, T006 and T007 are independent test files; T008/T010 can be developed separately from the view and UI tasks once shared staging is available.
- Within US2, T017 converter adaptation and T019 file retrieval can proceed in parallel after the staged input contract is established. Person/channel/DM mapping and message writing share service files and should be sequenced.
- Within US3, T021 and T022 are independent test files; T023 and T027 can proceed in parallel, while lifecycle operations require the permission helper for final authorization integration.
- The help center update T028 can be developed independently from backend work.

## Parallel Examples by User Story

### User Story 1

```bash
Task: "Add backend scenario coverage in zerver/tests/test_history_import.py"
Task: "Add web scenario coverage in web/tests/settings_history_import.test.cjs"
```

### User Story 2

```bash
Task: "Adapt source converters in zerver/data_import/"
Task: "Implement file retrieval in zerver/lib/history_import.py"
```

### User Story 3

```bash
Task: "Add backend authorization and scheduling coverage in zerver/tests/test_history_import.py"
Task: "Add web permission and status coverage in web/tests/settings_history_import.test.cjs"
```

## Parallel Example: User Story 2

```bash
# After the foundation, these mapping/conversion tasks can proceed separately:
Task: "Resolve people and account roles in zerver/lib/history_import.py and zerver/actions/history_import.py"
Task: "Map channels and current memberships in zerver/lib/history_import.py and zerver/actions/history_import.py"
Task: "Adapt source conversion outputs in zerver/data_import/ and zerver/lib/history_import.py"

# Integrate staged data into historical writes and file retrieval after those interfaces are defined:
Task: "Write historical messages idempotently in zerver/lib/history_import.py"
Task: "Retrieve files and record fallbacks in zerver/lib/history_import.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1) so an authorized manager can preview, exclude, submit, and obtain owner approval.
3. Validate US1 independently using its backend and web tests.
4. Continue to US2 for the value of importing history into the organization; US1 alone does not write imported conversations.

### Incremental Delivery

1. Complete setup and foundations.
2. Complete US1 to deliver a safe, reviewable import request flow.
3. Complete US2 to deliver imported people, channels, conversations, messages, and files.
4. Complete US3 to deliver permission configuration, monitoring, schedule controls, and outcomes.
5. Complete documentation and integrated validation.

### Parallel Team Strategy

1. Complete Phase 1 and foundational model/staging/queue work together.
2. After Phase 2, assign US1 and US2 to separate contributors; US3 can begin its permission model and test work in parallel.
3. Integrate lifecycle and processing status contracts before completing the shared settings page.
4. Run the integrated quickstart walkthrough after all story checkpoints pass.

## Notes

- Every implementation task includes repository paths and is scoped to the design documents.
- `[P]` marks only tasks that can proceed concurrently without depending on incomplete work in the same files.
- Data-model field constraints are cited in T002; implementers should treat `data-model.md` as canonical.
- Imports are one-time, completed imports have no rollback, and no new public OpenAPI contract is part of this feature.
