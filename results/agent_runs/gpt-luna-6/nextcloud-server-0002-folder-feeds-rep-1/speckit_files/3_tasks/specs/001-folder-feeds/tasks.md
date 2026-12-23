---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/folder-feeds-api.md](contracts/folder-feeds-api.md), [quickstart.md](quickstart.md)

**Tests**: Behavior tests are included as required by repository contribution guidance and the implementation plan. Run live-instance acceptance checks from `quickstart.md` before submission.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment after shared prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task edits a separate file and has no dependency on incomplete tasks
- **[Story]**: User story associated with the task (US1–US6)
- Task descriptions name the implementation or test file to change

## Path Conventions

This feature extends the existing `apps/files` PHP and Vue application and adds an audit consumer under `apps/admin_audit`.

---

## Phase 1: Setup (Shared Persistence)

**Purpose**: Add app-owned storage for imports, feeds, run history, and per-user daily transfer accounting.

- [ ] T001 Add a schema migration in `apps/files/lib/Migration/Version2004Date20261222000000.php` for the four feature tables and indexes. Use the canonical definitions in `data-model.md` for Link Import.id, Link Import.requester_uid, Link Import.folder_id, Link Import.folder_view_uid, Link Import.folder_owner_uid, Link Import.source_url_ciphertext, Link Import.source_host, Link Import.file_name, Link Import.status, Link Import.bytes_received, Link Import.declared_size, Link Import.target_file_id, Link Import.failure_code, Link Import.created_at, Link Import.started_at, Link Import.finished_at; Feed.id, Feed.folder_id, Feed.folder_view_uid, Feed.folder_owner_uid, Feed.file_id, Feed.file_name, Feed.source_url_ciphertext, Feed.source_host, Feed.credential_type, Feed.credential_ciphertext, Feed.responsible_uid, Feed.created_by_uid, Feed.schedule_type, Feed.schedule_value, Feed.next_run_at, Feed.status, Feed.consecutive_failures, Feed.trigger_token_hash, Feed.trigger_secret_ciphertext, Feed.run_lock_until, Feed.created_at, Feed.updated_at; Feed Run.id, Feed Run.feed_id, Feed Run.start_kind, Feed Run.actor_uid, Feed Run.caller_ip, Feed Run.override_host, Feed Run.override_file_name, Feed Run.status, Feed Run.bytes_received, Feed Run.content_hash, Feed Run.failure_code, Feed Run.started_at, Feed Run.finished_at; and Transfer Budget.user_uid, Transfer Budget.bucket_date, Transfer Budget.bytes_used, Transfer Budget.bytes_reserved, and the unique Transfer Budget(user_uid, bucket_date) key.
- [ ] T002 [P] Add migration coverage in `apps/files/tests/Migration/Version2004Date20261222000000Test.php` for table creation, nullable columns, indexes, unique daily-budget key, and rollback behavior.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared source validation, settings access, transfer accounting, and domain-event contracts before story work starts.

- [ ] T003 [P] Add behavior tests in `apps/files/tests/Service/FeedSourcePolicyTest.php` for HTTP(S) validation, DNS-resolved public/private addresses, administrator host allowlists, redirect revalidation, and credential stripping after a host change.
- [ ] T004 Implement source validation in `apps/files/lib/Service/FeedSourcePolicy.php` using the platform HTTP client protections and the source-address rules in `spec.md` and `research.md`.
- [ ] T005 [P] Add behavior tests in `apps/files/tests/Service/TransferBudgetServiceTest.php` for instance-local day buckets, unlimited zero budget, atomic reservations, partial-transfer accounting, and release of unused reservations.
- [ ] T006 Implement transactional daily byte reservation and settlement in `apps/files/lib/Service/TransferBudgetService.php`, persisting Transfer Budget.user_uid, Transfer Budget.bucket_date, Transfer Budget.bytes_used, and Transfer Budget.bytes_reserved as defined in `data-model.md`.
- [ ] T007 [P] Add behavior tests in `apps/files/tests/Service/FeedSettingsServiceTest.php` for defaults, bounds, feature switches, allowed-host normalization, and minimum intervals.
- [ ] T008 Implement shared setting reads, defaults, and validation in `apps/files/lib/Service/FeedSettingsService.php` using the Feed Settings.link_imports_enabled, Feed Settings.feeds_enabled, Feed Settings.allowed_internal_hosts, Feed Settings.maximum_file_size, Feed Settings.daily_transfer_budget, and Feed Settings.minimum_feed_interval definitions in `data-model.md`.
- [ ] T009 Define typed import/feed activity and audit events in `apps/files/lib/Event/LinkImportEvent.php` and `apps/files/lib/Event/FolderFeedEvent.php` with actor, feed/import context, sanitized source, transferred bytes, start method, result, and optional trigger caller IP fields; exclude source query strings, credentials, signing secrets, and trigger tokens.

**Checkpoint**: Persistence and shared policy/accounting services are ready for the user stories.

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: Let an authorized folder member inspect an HTTP(S) source, choose a safe filename, queue a background import, and receive progress and a final outcome.

**Independent Test**: Follow the import steps in `quickstart.md`; verify a valid file arrives without overwriting a collision, progress and completion are visible, and unsupported, disallowed, oversized, or inaccessible sources fail clearly. Verify public-share visitors cannot submit imports.

### Tests for User Story 1

- [ ] T010 [P] [US1] Add controller and import lifecycle tests in `apps/files/tests/Controller/LinkImportControllerTest.php` for folder authorization, source inspection, queued status, requester-only status reads, and safe failure codes.
- [ ] T011 [P] [US1] Add background transfer tests in `apps/files/tests/BackgroundJob/LinkImportJobTest.php` for byte limits, budget exhaustion, partial failure cleanup, collision naming, and normal file-node writes.
- [ ] T012 [P] [US1] Add import dialog behavior tests in `apps/files/src/components/FolderFeeds/ImportFromLinkDialog.spec.ts` for suggested/edited names, pending progress, and success/failure feedback.

### Implementation for User Story 1

- [ ] T013 [US1] Implement import persistence operations in `apps/files/lib/Db/LinkImportMapper.php` using Link Import.id, Link Import.requester_uid, Link Import.folder_id, Link Import.folder_view_uid, Link Import.folder_owner_uid, Link Import.source_url_ciphertext, Link Import.source_host, Link Import.file_name, Link Import.status, Link Import.bytes_received, Link Import.declared_size, Link Import.target_file_id, Link Import.failure_code, Link Import.created_at, Link Import.started_at, and Link Import.finished_at from `data-model.md`.
- [ ] T014 [US1] Implement the authenticated inspect, create, and requester-status OCS actions in `apps/files/lib/Controller/LinkImportController.php` and register their routes in `apps/files/appinfo/routes.php`; require signed-in folder add permission and enforce the master import switch before queueing.
- [ ] T015 [US1] Implement bounded source metadata inspection in `apps/files/lib/Service/LinkSourceInspectionService.php` and asynchronous transfer/publish behavior in `apps/files/lib/BackgroundJob/LinkImportJob.php`; recheck permission and source policy, reserve and account actual bytes, write with Files node APIs, and choose a free `(2)`-style name without exposing partial output.
- [ ] T016 [US1] Emit import events, format them in `apps/files/lib/Activity/FolderFeedActivityProvider.php`, and notify requesters through `apps/files/lib/Notification/LinkImportNotifier.php`; register the activity provider in `apps/files/lib/AppInfo/Application.php` and use safe failure codes and redacted source addresses.
- [ ] T017 [US1] Implement the import API client in `apps/files/src/services/linkImports.ts` and the folder import dialog in `apps/files/src/components/FolderFeeds/ImportFromLinkDialog.vue`; connect the dialog to the Files new-file menu in `apps/files/src/composables/useNewFileMenuActions.ts` and hide it for public-share contexts.

**Checkpoint**: One-time imports work independently from feed creation and management.

---

## Phase 4: User Story 2 - Keep a folder file current (Priority: P1)

**Goal**: Create scheduled feeds that start immediately, update one stable file only when content changes, retain prior versions, and pause after repeated failures.

**Independent Test**: Follow the scheduled-feed steps in `quickstart.md`; confirm immediate first retrieval, changed content creates a version on the same file, unchanged content creates no version, schedules respect the minimum interval, and the fifth consecutive failure pauses and notifies.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add schedule calculation tests in `apps/files/tests/Service/FeedScheduleServiceTest.php` for hourly, daily, weekly, instance timezone, and minimum-interval behavior.
- [ ] T019 [P] [US2] Add feed-run tests in `apps/files/tests/BackgroundJob/FolderFeedRunJobTest.php` for immediate initial runs, changed/unchanged hashes, file versioning, overlapping-run exclusion, and five-failure pause behavior.
- [ ] T020 [P] [US2] Add feed creation and schedule form tests in `apps/files/src/components/FolderFeeds/FeedCreateForm.spec.ts` for schedule values, filename selection, and too-short interval feedback.

### Implementation for User Story 2

- [ ] T021 [US2] Implement schedule parsing and next-run calculation in `apps/files/lib/Service/FeedScheduleService.php`, storing Feed.schedule_type, Feed.schedule_value, and Feed.next_run_at from `data-model.md` in the instance timezone and respecting the configured minimum interval.
- [ ] T022 [US2] Implement feed creation persistence in `apps/files/lib/Db/FolderFeedMapper.php` for Feed.id, Feed.folder_id, Feed.folder_view_uid, Feed.folder_owner_uid, Feed.file_id, Feed.file_name, Feed.source_url_ciphertext, Feed.source_host, Feed.credential_type, Feed.credential_ciphertext, Feed.responsible_uid, Feed.created_by_uid, Feed.schedule_type, Feed.schedule_value, Feed.next_run_at, Feed.status, Feed.consecutive_failures, Feed.trigger_token_hash, Feed.trigger_secret_ciphertext, Feed.run_lock_until, Feed.created_at, and Feed.updated_at as defined in `data-model.md`; implement feed creation in `apps/files/lib/Service/FolderFeedService.php` and authenticated `POST /folders/{folderId}/feeds` in `apps/files/lib/Controller/FolderFeedController.php`, register its route in `apps/files/appinfo/routes.php`, and queue the initial run.
- [ ] T023 [US2] Implement run history persistence in `apps/files/lib/Db/FolderFeedRunMapper.php` using Feed Run.id, Feed Run.feed_id, Feed Run.start_kind, Feed Run.actor_uid, Feed Run.caller_ip, Feed Run.override_host, Feed Run.override_file_name, Feed Run.status, Feed Run.bytes_received, Feed Run.content_hash, Feed Run.failure_code, Feed Run.started_at, and Feed Run.finished_at from `data-model.md`.
- [ ] T024 [US2] Implement the bounded feed transfer worker in `apps/files/lib/BackgroundJob/FolderFeedRunJob.php`; recheck feed status, responsible-user permission, source policy, size and budget, lock one run per feed, compare content hashes before writing, update the same file node through Files APIs, and emit run outcome events.
- [ ] T025 [US2] Implement one-minute due-feed dispatch and job registration in `apps/files/lib/BackgroundJob/DispatchDueFolderFeedsJob.php` and `apps/files/lib/AppInfo/Application.php`; record run outcomes, pause after five consecutive failures, and notify the creator and folder owner.
- [ ] T026 [US2] Implement feed creation UI in `apps/files/src/components/FolderFeeds/FeedCreateForm.vue` and connect it to `apps/files/src/services/folderFeeds.ts`; support filename selection, hourly/daily/weekly/triggered schedules, credential setup, trigger-signing choice, and the authenticated creation endpoint.

**Checkpoint**: Scheduled and manually requested runs preserve the current file and its version history correctly.

---

## Phase 5: User Story 3 - Maintain feeds as a folder member (Priority: P1)

**Goal**: Let every folder member with add-file permission view and manage all folder feeds while keeping saved credentials and signing secrets private.

**Independent Test**: As a second authorized folder member, list and edit a feed, retain credentials by leaving fields empty, replace or remove them explicitly, run/pause/resume/delete the feed, and verify the resuming member becomes responsible. Confirm public-share visitors see no management controls.

### Tests for User Story 3

- [ ] T027 [P] [US3] Add authorization, CRUD, action, secret-preservation, and feed-file deletion tests in `apps/files/tests/Controller/FolderFeedControllerTest.php` and `apps/files/tests/Listener/FolderFeedNodeListenerTest.php` for any eligible folder member and forbidden public-share access.
- [ ] T028 [P] [US3] Add feed-management component tests in `apps/files/src/components/FolderFeeds/FolderFeedsPanel.spec.ts` for list metadata, credential keep/replace/remove behavior, copyable trigger URL display, and run/pause/resume/delete actions.

### Implementation for User Story 3

- [ ] T029 [US3] Implement feed management service behavior in `apps/files/lib/Service/FolderFeedService.php`, including `ICrypto` storage for complete source URLs and credentials, explicit keep/replace/remove secret actions, secure trigger capability creation, and responsibility reassignment on resume.
- [ ] T030 [US3] Implement authenticated feed list/read/edit/run/pause/resume/delete actions in `apps/files/lib/Controller/FolderFeedController.php` and register their routes in `apps/files/appinfo/routes.php`; check folder add permission before each action, omit saved source/credentials/signing secret/token hash from read models, and emit activity/audit events for feed changes and actions.
- [ ] T031 [US3] Implement the feed management API client in `apps/files/src/services/folderFeeds.ts` and panel in `apps/files/src/components/FolderFeeds/FolderFeedsPanel.vue`; show required feed metadata and trigger URL, support edits and actions, and mount it from `apps/files/src/views/FilesList.vue` only for authenticated members with add-file permission.
- [ ] T032 [US3] Remove a feed when its current file node is deleted and preserve its folder-node association across moves and renames in `apps/files/lib/Listener/FolderFeedNodeListener.php`, registering the listener in `apps/files/lib/AppInfo/Application.php`.

**Checkpoint**: Feed management is shared by eligible folder members and does not disclose saved secrets.

---

## Phase 6: User Story 5 - Control feed access and resource use (Priority: P1)

**Goal**: Give administrators controls for feature switches, internal hosts, file size, daily transfer budgets, and minimum feed interval, with audit coverage for settings and feed activity.

**Independent Test**: Follow the policy checks in `quickstart.md`; verify each setting changes import/feed behavior, limits stop or reject work, and audit records contain required actor/source/bytes/result/start details without secrets.

### Tests for User Story 5

- [ ] T033 [P] [US5] Add administrator settings endpoint and UI tests in `apps/files/tests/Controller/FeedSettingsControllerTest.php` and `apps/files/src/views/SettingsAdmin.spec.ts` for admin-only access, validation bounds, default values, and immediate policy effect.
- [ ] T034 [P] [US5] Add audit consumer tests in `apps/admin_audit/tests/Listener/FolderFeedEventListenerTest.php` for import/feed/settings outcomes, required metadata, and secret redaction.

### Implementation for User Story 5

- [ ] T035 [US5] Implement administrator settings OCS read/update actions in `apps/files/lib/Controller/FeedSettingsController.php` and add routes in `apps/files/appinfo/routes.php`; require administrator permission and publish settings-change events.
- [ ] T036 [US5] Implement admin policy controls in `apps/files/src/views/SettingsAdmin.vue` using `apps/files/src/services/folderFeeds.ts`, exposing both switches, allowed internal hosts, maximum size, daily budget, and minimum interval with the specified defaults and bounds.
- [ ] T037 [US5] Register a typed Files feed/import event consumer in `apps/admin_audit/lib/Listener/FolderFeedEventListener.php` and `apps/admin_audit/lib/AppInfo/Application.php`; write settings, import, feed, and run outcomes to audit with actor, feed, sanitized source, bytes, result, start method, and trigger caller IP where present.

**Checkpoint**: Administrators can enforce resource and network policy, and required events are available in the audit log.

---

## Phase 7: User Story 4 - Start a feed from an outside system (Priority: P2)

**Goal**: Allow unauthenticated external systems to trigger an active feed through a narrow capability URL, with optional run-only overrides, optional HMAC signing, and per-feed rate limits.

**Independent Test**: Follow the trigger checks in `quickstart.md`; verify saved-source requests queue, valid overrides affect one run only, invalid signatures and paused/unknown feeds queue nothing, and requests above 30 per minute are limited.

### Tests for User Story 4

- [ ] T038 [P] [US4] Add public trigger endpoint tests in `apps/files/tests/Controller/FolderFeedTriggerControllerTest.php` for accepted requests, exact-body HMAC verification, constant-time signature comparison, run-only overrides, paused/unknown feeds, redacted responses, and per-feed rate limiting.

### Implementation for User Story 4

- [ ] T039 [US4] Implement the anonymous POST endpoint in `apps/files/lib/Controller/FolderFeedTriggerController.php` and register `/feed-trigger/{triggerToken}` in `apps/files/appinfo/routes.php`; accept only the token and run request, validate overrides, enforce optional `X-Nextcloud-Feed-Signature`, and return only queued run ID/status.
- [ ] T040 [US4] Connect accepted trigger calls to `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/BackgroundJob/FolderFeedRunJob.php` with `trigger` start metadata, per-run source/name overrides, caller IP capture, and a 30-per-minute limiter keyed per feed.

**Checkpoint**: External triggers enqueue runs without exposing folder or feed management data.

---

## Phase 8: User Story 6 - Handle changes to feed responsibility (Priority: P2)

**Goal**: Pause feeds when their responsible user is disabled or loses add-file permission, notify folder members, support takeover on resume, and hand feeds to a folder owner when the creator is deleted.

**Independent Test**: Follow the responsibility checks in `quickstart.md`; remove upload permission, disable a responsible account, and delete a creator account. Verify appropriate pauses, notices, and ownership transfer, then resume as another member and confirm future budget charges use that member.

### Tests for User Story 6

- [ ] T041 [P] [US6] Add responsibility transition tests in `apps/files/tests/Listener/FeedResponsibilityListenerTest.php` for permission revocation, account disablement, account deletion handoff, notifications, and budget-responsible user updates.

### Implementation for User Story 6

- [ ] T042 [US6] Implement feed pause, responsibility handoff, and folder-member notifications for permission/account lifecycle events in `apps/files/lib/Listener/FeedResponsibilityListener.php`; register supported listeners in `apps/files/lib/AppInfo/Application.php` and recheck responsibility in queued runs.

**Checkpoint**: A feed cannot continue writing under a disabled or unauthorized responsible account, and eligible members can take over.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated implementation and required live behavior.

- [ ] T043 [P] Update `specs/001-folder-feeds/quickstart.md` with any finalized UI labels or deployment prerequisites needed to reproduce the implemented flows.
- [ ] T044 Run `build/autoloaderchecker.sh` after adding the new PHP files and resolve any reported autoloading issues.
- [ ] T045 Validate the implemented feature on a live Nextcloud 36 instance by completing every applicable scenario in `specs/001-folder-feeds/quickstart.md`; record any scenario that cannot be exercised.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Schema migration and migration coverage can begin immediately; no user-story implementation can use persistence before the migration exists.
- **Foundational (Phase 2)**: Depends on the shared schema; source policy, transfer accounting, settings, and event contracts block all story implementation.
- **User Stories (Phases 3–8)**: Begin after Phase 2. Implement in priority order for incremental delivery; each story has its own tests and independent acceptance criteria.
- **Polish (Phase 9)**: Depends on all selected stories being integrated; the live acceptance pass covers the full feature.

### User Story Dependencies

- **US1 (P1)**: Depends on shared source policy, settings, budget accounting, events, and persistence. It is the MVP and can be validated without feed setup.
- **US2 (P1)**: Depends on shared prerequisites; creates feeds and implements scheduled run processing.
- **US3 (P1)**: Depends on the feed model from US2 for CRUD management and current-file cleanup; credential/read-model protection can be validated independently once a feed exists.
- **US5 (P1)**: Depends on shared settings and event contracts; administrator controls and audit consumption may be developed alongside user-facing stories.
- **US4 (P2)**: Depends on feed creation and management from US2/US3 to create and administer triggered feeds; trigger execution is a separate anonymous route.
- **US6 (P2)**: Depends on the feed responsibility model and resume flow from US2/US3; lifecycle listeners add pause and account-deletion transitions.

### Within Each User Story

- Add the story's behavior tests before its implementation tasks.
- Implement persistence and core services before controller/UI integration that uses them.
- Keep authorization and policy checks in server-side services/controllers and repeat checks in background workers.
- Complete each story's independent test criteria before moving to the next priority increment.

### Parallel Opportunities

- Phase 1 migration and migration coverage are separate files and can be authored in parallel.
- In Phase 2, source-policy, budget, and settings tests are in separate files; their implementations can proceed independently after their tests establish expected behavior.
- Within a story, the test files marked `[P]` can be prepared in parallel; frontend tests can proceed separately from PHP tests.
- US1 UI work can proceed in parallel with PHP import implementation after the OCS contract is agreed.
- US2 schedule logic and frontend form work can proceed separately; the run worker depends on the feed mapper and schedule model.
- US3 management UI work can proceed separately from the management controller/service once the API contract is stable.
- US4 endpoint validation tests can proceed in parallel with the controller route implementation.
- US5 settings UI and audit consumer work can proceed separately after the settings API and event contract are stable.
- US6 listener tests can be authored separately from listener implementation.

---

## Parallel Example: User Story 1

```text
Task: T010 LinkImportController behavior tests in apps/files/tests/Controller/LinkImportControllerTest.php
Task: T011 LinkImportJob behavior tests in apps/files/tests/BackgroundJob/LinkImportJobTest.php
Task: T012 ImportFromLinkDialog UI tests in apps/files/src/components/FolderFeeds/ImportFromLinkDialog.spec.ts
```

## Parallel Example: User Story 2

```text
Task: T018 FeedScheduleService tests in apps/files/tests/Service/FeedScheduleServiceTest.php
Task: T019 FolderFeedRunJob tests in apps/files/tests/BackgroundJob/FolderFeedRunJobTest.php
Task: T020 FeedCreateForm UI tests in apps/files/src/components/FolderFeeds/FeedCreateForm.spec.ts
```

## Parallel Example: User Story 3

```text
Task: T027 FolderFeedController tests in apps/files/tests/Controller/FolderFeedControllerTest.php
Task: T028 FolderFeedsPanel UI tests in apps/files/src/components/FolderFeeds/FolderFeedsPanel.spec.ts
```

## Parallel Example: User Story 4

```text
Task: T033 FolderFeedTriggerController tests in apps/files/tests/Controller/FolderFeedTriggerControllerTest.php
```

## Parallel Example: User Story 5

```text
Task: T036 Feed settings API/UI tests in apps/files/tests/Controller/FeedSettingsControllerTest.php and apps/files/src/views/SettingsAdmin.spec.ts
Task: T037 Admin audit consumer tests in apps/admin_audit/tests/Listener/FolderFeedEventListenerTest.php
```

## Parallel Example: User Story 6

```text
Task: T041 Feed responsibility listener tests in apps/files/tests/Listener/FeedResponsibilityListenerTest.php
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Shared persistence.
2. Complete Phase 2: Foundational policy, budget, settings, and event contracts.
3. Complete Phase 3: User Story 1.
4. Validate the one-time import independent test criteria on a live instance.

### Incremental Delivery

1. Complete shared persistence and foundational services.
2. Add US1 for one-time imports and validate it independently.
3. Add US2 for recurring feeds and changed/unchanged updates.
4. Add US3 for shared folder management and credential privacy.
5. Add US5 for administrator controls and audit coverage.
6. Add US4 for external triggers and US6 for responsibility lifecycle changes.
7. Complete cross-cutting checks and live-instance validation.

### Parallel Team Strategy

After Phase 2, US1, US2, and US5 can begin in parallel against the documented contracts. US3 follows feed creation interfaces; US4 and US6 follow the feed lifecycle interfaces from US2/US3.

---

## Notes

- `[P]` tasks touch separate files and have no dependency on incomplete tasks.
- User-story labels map directly to `spec.md`.
- `data-model.md` remains the canonical source for field constraints; implementing tasks cite the corresponding entity fields.
- Before implementation starts, discuss the cross-app audit boundary, shared-folder ownership model, and outbound-request policy in a project ticket as recommended in `research.md`.
