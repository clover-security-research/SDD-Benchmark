---
description: "Task list for adding link imports and folder feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-link-import-feeds/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/feeds-api.md`, `research.md`, `quickstart.md`

**Organization**: Tasks are grouped by the six user stories in priority order. The plan explicitly calls for PHP, core HTTP client, and frontend behavior tests, so test tasks are included.

## Phase 1: Setup

**Purpose**: Add the persistence and runtime registration points needed by the feature in the existing Files app.

- [X] T001 Add the app migration creating import, feed, run, and UTC transfer-usage tables with the indexes and unique constraints in `apps/files/lib/Migration/Version20261222120000.php`.
- [X] T002 Register the feature's queued jobs, timed feed dispatcher, and lifecycle event listeners in `apps/files/appinfo/info.xml` and `apps/files/lib/AppInfo/Application.php`.

## Phase 2: Foundational

**Purpose**: Complete shared persistence, access checks, outbound fetch policy, and transfer accounting required by all stories.

- [X] T003 [P] Implement `LinkImport` entity and mapper in `apps/files/lib/Db/LinkImport.php` and `apps/files/lib/Db/LinkImportMapper.php`; apply the canonical rules for `LinkImport.requester_uid`, `LinkImport.folder_file_id`, `LinkImport.encrypted_source_url`, `LinkImport.source_host`, `LinkImport.target_name`, `LinkImport.auth_kind`, `LinkImport.encrypted_auth`, `LinkImport.state`, `LinkImport.bytes_received`, `LinkImport.bytes_reserved`, `LinkImport.result_node_id`, `LinkImport.safe_error_code`, `LinkImport.created_at`, `LinkImport.started_at`, and `LinkImport.completed_at` from `specs/001-link-import-feeds/data-model.md`.
- [X] T004 [P] Implement `FolderFeed` entity and mapper in `apps/files/lib/Db/FolderFeed.php` and `apps/files/lib/Db/FolderFeedMapper.php`; apply the canonical rules for `FolderFeed.folder_file_id`, `FolderFeed.managed_file_id`, `FolderFeed.encrypted_source_url`, `FolderFeed.source_host`, `FolderFeed.target_name`, `FolderFeed.auth_kind`, `FolderFeed.encrypted_auth`, `FolderFeed.schedule_type`, `FolderFeed.schedule_time`, `FolderFeed.schedule_weekday`, `FolderFeed.schedule_timezone`, `FolderFeed.next_run_at`, `FolderFeed.state`, `FolderFeed.paused_reason`, `FolderFeed.responsible_uid`, `FolderFeed.trigger_token_hash`, `FolderFeed.encrypted_trigger_token`, `FolderFeed.encrypted_signing_secret`, `FolderFeed.consecutive_failures`, `FolderFeed.active_run_id`, `FolderFeed.active_run_expires_at`, `FolderFeed.last_run_at`, `FolderFeed.last_outcome`, `FolderFeed.last_transfer_bytes`, `FolderFeed.created_by_uid`, `FolderFeed.created_at`, and `FolderFeed.updated_at` from `specs/001-link-import-feeds/data-model.md`.
- [X] T005 [P] Implement `FeedRun` entity and mapper in `apps/files/lib/Db/FeedRun.php` and `apps/files/lib/Db/FeedRunMapper.php`; apply the canonical rules for `FeedRun.feed_id`, `FeedRun.run_type`, `FeedRun.requested_by_uid`, `FeedRun.state`, `FeedRun.encrypted_source_url_override`, `FeedRun.target_name_override`, `FeedRun.bytes_received`, `FeedRun.bytes_reserved`, `FeedRun.content_changed`, `FeedRun.safe_error_code`, `FeedRun.queued_at`, `FeedRun.started_at`, and `FeedRun.completed_at` from `specs/001-link-import-feeds/data-model.md`.
- [X] T006 [P] Implement `TransferUsage` entity and mapper in `apps/files/lib/Db/TransferUsage.php` and `apps/files/lib/Db/TransferUsageMapper.php`; apply the canonical rules for `TransferUsage.user_uid`, `TransferUsage.day_utc`, `TransferUsage.bytes_used`, `TransferUsage.bytes_reserved`, and `TransferUsage.updated_at` from `specs/001-link-import-feeds/data-model.md`.
- [X] T007 Implement server-side folder authorization in `apps/files/lib/Service/LinkImportAuthorization.php`; resolve folder nodes, reject public-share sessions and unsupported mounts, and check current create permission before every folder-scoped read or mutation.
- [X] T008 Add the request-scoped `nextcloud.allowed_local_hosts` option to `lib/public/Http/Client/IClient.php`, `lib/private/Http/Client/Client.php`, `lib/private/Http/Client/ClientService.php`, and `lib/private/Http/Client/DnsPinMiddleware.php`; preserve global host checks, validate each redirect, scope credentials to the original origin, and force DNS pinning for approved local destinations.
- [X] T009 Add focused core client tests in `tests/lib/Http/Client/ClientTest.php` and `tests/lib/Http/Client/DnsPinMiddlewareTest.php` for rejected unapproved local destinations, approved host matching and DNS pinning, mixed DNS answers, independently checked redirects, cross-origin credential stripping, and pinning when global DNS pinning is disabled.
- [X] T010 Implement validated feature settings and source destination policy in `apps/files/lib/Service/LinkImportSettings.php` and `apps/files/lib/Service/SourcePolicy.php`; apply the canonical rules for `link_imports_enabled`, `feeds_enabled`, `approved_internal_hosts`, `max_file_size_bytes`, `daily_budget_bytes`, and `minimum_feed_interval_seconds` from `specs/001-link-import-feeds/data-model.md`, and validate HTTP(S) URLs, URL user-info, internal-host patterns, and every resolved redirect destination.
- [X] T011 Implement bounded streaming and atomic per-user budget reservation/accounting in `apps/files/lib/Service/SourceFetcher.php` and `apps/files/lib/Service/TransferBudget.php`; reject announced oversize responses before reading, enforce observed bytes while streaming, stage to temporary storage, charge UTC-day usage to the responsible user, and release unused reservations.

**Checkpoint**: Shared persistence and server policy are ready; user story work can proceed independently after these tasks.

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: Let an eligible folder member queue a one-time remote-file import, select a safe file name, and see a private completion result.

**Independent Test**: On a configured instance, import a permitted small file into an eligible folder, verify its chosen or suggested name and completion status, then verify conflicts preserve both files and a public-share visitor or non-writer cannot create an import.

### Tests for User Story 1

- [ ] T012 [P] [US1] Add controller and authorization behavior tests in `apps/files/tests/Controller/LinkImportControllerTest.php` for valid creation, status ownership, disabled feature, missing create permission, public shares, and unsupported mounts.
- [ ] T013 [P] [US1] Add import worker behavior tests in `apps/files/tests/BackgroundJob/ImportFileJobTest.php` for response filename fallback, conflicting target names, failed/oversized/unknown-length transfers, budget skips, cleanup of partial data, and secret redaction.
- [X] T014 [P] [US1] Add dialog and Files new-menu tests in `apps/files/src/components/LinkImportDialog.spec.ts` and `apps/files/src/newMenu/AddFromLink.spec.ts` for name suggestion/editing, optional credentials, permission visibility, and public-share exclusion.

### Implementation for User Story 1

- [X] T015 [US1] Implement queued import creation and private status retrieval at `apps/files/lib/Controller/LinkImportController.php` and register `POST /link-imports` plus `GET /link-imports/{importId}` in `apps/files/appinfo/routes.php` using `specs/001-link-import-feeds/contracts/feeds-api.md`.
- [X] T016 [US1] Implement import persistence, filename suggestion and validation, job enqueueing, and requester-only status serialization in `apps/files/lib/Service/LinkImportService.php`; encrypt source URL and auth values, and clear their ciphertext at terminal state.
- [X] T017 [US1] Implement the queued transfer worker in `apps/files/lib/BackgroundJob/ImportFileJob.php`; recheck feature settings, requester permission, folder identity, URL policy, and limits before fetching and publishing through Files APIs with `Folder::getNonExistingName()` for conflicts.
- [X] T018 [US1] Add success, failure, oversized, and budget-skip notifications for one-time imports in `apps/files/lib/Notification/LinkImportNotifier.php` and `apps/files/lib/AppInfo/Application.php`.
- [X] T019 [US1] Add the eligible-folder “Add from Link” action and import dialog in `apps/files/src/newMenu/AddFromLink.vue` and `apps/files/src/components/LinkImportDialog.vue`, including suggested filename display, editable name, supported sign-in fields, and queued-result feedback.
- [X] T020 [US1] Add OCS client methods for creating an import and polling its status in `apps/files/src/services/linkImports.ts`.

**Checkpoint**: A member can complete and observe an isolated import without creating a feed.

## Phase 4: User Story 2 - Keep a folder file current (Priority: P1)

**Goal**: Create recurring or trigger-only feeds, run the initial fetch immediately, and update a stable managed file only when bytes change.

**Independent Test**: Create a daily feed for a controlled source, verify the immediate first run, change the source and confirm the same file is updated with a prior version, then run unchanged content and confirm no new version is created.

### Tests for User Story 2

- [ ] T021 [P] [US2] Add schedule and feed-creation behavior tests in `apps/files/tests/Service/FeedScheduleServiceTest.php` and `apps/files/tests/Controller/FolderFeedControllerTest.php` for hourly, daily, weekly, trigger-only, timezone/DST calculation, minimum interval enforcement, encrypted settings, credential preservation, and immediate initial-run queueing.
- [ ] T022 [P] [US2] Add run-worker behavior tests in `apps/files/tests/BackgroundJob/RunFeedJobTest.php` for transactional single-run claims, failure recovery, first-file creation, stable file identity, changed-content versioning, unchanged-content no-op, and revalidation before publish.
- [X] T023 [P] [US2] Add create/edit feed UI tests in `apps/files/src/components/FeedEditor.spec.ts` for schedule choices, filename editing, and credential/signing-secret keep, replace, and clear controls.

### Implementation for User Story 2

- [X] T024 [P] [US2] Implement schedule validation and UTC next-run calculation for hourly, daily, and ISO-weekly schedules in `apps/files/lib/Service/FeedScheduleService.php`, preserving selected local wall time through daylight-saving changes.
- [X] T025 [US2] Implement feed creation and edit services in `apps/files/lib/Service/FolderFeedService.php`; encrypt source URLs and credentials, preserve omitted credentials, handle explicit removal, validate schedule and filename, and enqueue the initial run immediately.
- [X] T026 [US2] Implement feed-run queuing and transactional active-run claims in `apps/files/lib/Service/FeedRunService.php`, with durable `FeedRun` rows and run types for initial, scheduled, manual, and triggered runs.
- [X] T027 [US2] Implement the feed transfer and publish worker in `apps/files/lib/BackgroundJob/RunFeedJob.php`; stage complete responses, create the first managed file only after success, update the existing node through ordinary Files APIs only when content differs, and retain standard versions, quota, locks, sharing, and trash behavior.
- [X] T028 [US2] Implement due-feed dispatch and queued job registration in `apps/files/lib/BackgroundJob/DispatchDueFeeds.php` and `apps/files/appinfo/info.xml`; enqueue only active due feeds and calculate the next run after completion.
- [X] T029 [US2] Implement the feed create/edit form and schedule display in `apps/files/src/components/FeedEditor.vue` and `apps/files/src/services/feeds.ts`.

**Checkpoint**: A feed can create and maintain one ordinary folder file independently of team-wide management and external triggers.

## Phase 5: User Story 3 - Manage feeds as a folder team (Priority: P1)

**Goal**: Let every current folder member with create permission inspect and manage all feeds in that folder, including another member’s feeds.

**Independent Test**: Have User A create a feed and User B with create permission list, inspect, edit, run, pause, resume, and delete it; verify a user without permission is denied, and folder rename/move does not detach it.

### Tests for User Story 3

- [ ] T030 [P] [US3] Add folder-wide access and feed-management endpoint tests in `apps/files/tests/Controller/FolderFeedControllerTest.php` for list/detail/run-history/edit/run/pause/resume/delete, non-creator managers, revoked permissions, public-share denial, and feed/file cleanup.
- [X] T031 [P] [US3] Add folder feed panel tests in `apps/files/src/components/FolderFeeds.spec.ts` for feed summaries, history, next run, creator/responsible user, and all available management actions.

### Implementation for User Story 3

- [X] T032 [US3] Implement folder feed listing, feed detail, and run-history endpoints in `apps/files/lib/Controller/FolderFeedController.php`, serializing only safe fields and applying `LinkImportAuthorization` for every request.
- [X] T033 [US3] Implement edit, immediate run, pause, resume, and delete actions in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`; preserve folder-wide management rules and reject run requests for paused feeds.
- [X] T034 [US3] Implement file-deletion cleanup for associated feeds and run history in `apps/files/lib/Listener/FeedFileDeletedListener.php`, while retaining audit events and stable folder/file IDs across folder moves and renames.
- [X] T035 [US3] Implement the folder feed list and run-history panel in `apps/files/src/components/FolderFeeds.vue` and attach it to the Files folder UI in `apps/files/src/views/FolderView.vue`.
- [X] T036 [US3] Add feed list, detail, edit, run, pause, resume, delete, and history methods in `apps/files/src/services/feeds.ts` and connect them to `apps/files/src/components/FolderFeeds.vue`.

**Checkpoint**: Feed access follows current folder create permission, not feed ownership.

## Phase 6: User Story 4 - Start a feed from an outside system (Priority: P2)

**Goal**: Expose a run-only trigger capability for active trigger-only feeds, with optional run-specific source/name overrides, optional signatures, and atomic rate limiting.

**Independent Test**: Trigger an active feed without a Nextcloud session using its bearer token; verify saved values are used by default, overrides affect only one run, invalid signatures and paused feeds queue nothing, and the 31st request in a rolling minute is rate-limited.

### Tests for User Story 4

- [ ] T037 [P] [US4] Add anonymous trigger endpoint tests in `apps/files/tests/Controller/FeedTriggerControllerTest.php` for bearer authorization, trigger-only/active-state checks, malformed body and 64 KiB limit, run-only overrides, and no-session operation.
- [ ] T038 [P] [US4] Add signing, replay-window, and concurrent rate-limit tests in `apps/files/tests/Service/FeedTriggerSecurityTest.php` for HMAC-SHA-256, ±300-second timestamps, constant-time signature checks, and 30 requests per rolling 60 seconds.
- [X] T039 [P] [US4] Add trigger setup and token display tests in `apps/files/src/components/FeedEditor.spec.ts` and `apps/files/src/components/FolderFeeds.spec.ts` for optional signing configuration and authorized access to the trigger endpoint/token.

### Implementation for User Story 4

- [X] T040 [US4] Implement trigger capability token generation, hash lookup, encrypted authorized readback, optional signing-secret encryption, and signature validation in `apps/files/lib/Service/FeedTriggerService.php`.
- [X] T041 [US4] Implement atomic per-feed rolling-window request limits in `apps/files/lib/Service/FeedTriggerRateLimiter.php` and return the required retry interval when the limit is reached.
- [X] T042 [US4] Implement the unauthenticated run-only trigger endpoint in `apps/files/lib/Controller/FeedTriggerController.php` and register `POST /feeds/trigger` in `apps/files/appinfo/routes.php`; validate body shape, preserve overrides only for the run, enforce source policy in the worker, and return no feed details.
- [X] T043 [US4] Add signing-secret setup and authorized trigger capability display to `apps/files/src/components/FeedEditor.vue` and `apps/files/src/components/FolderFeeds.vue`, keeping the secret write-only and token out of logs/history.

**Checkpoint**: An outside system can start a run but cannot read or manage a feed.

## Phase 7: User Story 5 - Keep imports within administrative limits and visible (Priority: P2)

**Goal**: Give administrators controls for feature availability and limits, and provide users/admins with notifications, folder activity, and secret-safe audit history.

**Independent Test**: Change each administrator setting, verify disabled actions and destination/size/budget/interval limits across imports and feed runs, then review notifications, folder activity, and audit records for an action without secret values.

### Tests for User Story 5

- [ ] T044 [P] [US5] Add admin settings authorization, validation, defaults, and enforcement tests in `apps/files/tests/Controller/LinkImportAdminControllerTest.php` and `apps/files/tests/Service/LinkImportSettingsTest.php` for host-pattern validation, switches, positive maximum size, zero-as-unlimited budget, and minimum interval.
- [ ] T045 [P] [US5] Add concurrent transfer reservation and actual-byte accounting tests in `apps/files/tests/Service/TransferBudgetTest.php` for known/unknown sizes, over-budget skips, mid-stream cutoff, UTC day buckets, and release of unused reservations.
- [X] T046 [P] [US5] Add admin settings UI and audit redaction tests in `apps/files/src/views/LinkImportAdminSettings.spec.ts` and `apps/files/tests/Service/FeedAuditServiceTest.php` for administrator-only controls and secret redaction.

### Implementation for User Story 5

- [X] T047 [US5] Implement admin-authorized settings read/update endpoints in `apps/files/lib/Controller/LinkImportAdminController.php` and `apps/files/appinfo/routes.php`; apply the canonical rules for `link_imports_enabled`, `feeds_enabled`, `approved_internal_hosts`, `max_file_size_bytes`, `daily_budget_bytes`, and `minimum_feed_interval_seconds` from `specs/001-link-import-feeds/data-model.md` and audit every settings change.
- [X] T048 [US5] Implement the administrator settings page in `apps/files/lib/Settings/AdminLinkImportSettings.php` and `apps/files/src/views/LinkImportAdminSettings.vue`, exposing master/feed switches, approved internal host patterns, maximum file size, per-user daily budget, and minimum feed interval.
- [X] T049 [US5] Enforce administrator switches and minimum intervals again in import/feed request handlers, due dispatch, and workers in `apps/files/lib/Service/LinkImportSettings.php`, `apps/files/lib/Service/LinkImportService.php`, and `apps/files/lib/Service/FolderFeedService.php`.
- [X] T050 [US5] Implement folder activity entries for feed create/edit/pause/resume/delete/run in `apps/files/lib/Activity/FeedActivityProvider.php` and `apps/files/lib/Activity/FeedActivitySetting.php`, with actor and safe outcome fields only.
- [X] T051 [US5] Implement secret-safe administrative audit dispatch and feed failure/lifecycle/budget notifications in `apps/files/lib/Service/FeedAuditService.php`, `apps/files/lib/Notification/FeedNotifier.php`, and `apps/files/lib/AppInfo/Application.php`.

**Checkpoint**: Administrators can enable and bound the feature; activity and audit reveal actions without source URLs or secrets.

## Phase 8: User Story 6 - Handle responsibility and access changes (Priority: P2)

**Goal**: Pause feeds when their responsible creator becomes ineligible, notify folder members, and assign responsibility on eligible resume or creator deletion.

**Independent Test**: Remove a feed creator’s folder create permission or disable the account and confirm the feed pauses and members are notified; resume as another eligible member and confirm responsibility changes; delete a creator and confirm eligible folder-owner takeover.

### Tests for User Story 6

- [ ] T052 [P] [US6] Add user/folder lifecycle tests in `apps/files/tests/Listener/FeedCreatorLifecycleListenerTest.php` for lost permission, disabled account, account deletion reassignment, unavailable owner pause, queued-run revalidation, and notifications.
- [ ] T053 [P] [US6] Add resume responsibility behavior tests in `apps/files/tests/Service/FolderFeedServiceTest.php` for current permission checks and reassignment to the eligible member resuming a creator-lifecycle pause.

### Implementation for User Story 6

- [X] T054 [US6] Implement creator permission-loss and account-disable handling in `apps/files/lib/Listener/FeedCreatorAccessListener.php`; pause affected feeds with the correct reason, clear next-run state, and notify relevant folder members.
- [X] T055 [US6] Implement creator-deletion responsibility transfer and no-owner fallback in `apps/files/lib/Listener/FeedCreatorDeletedListener.php`; assign the active folder owner when eligible or pause with `owner_unavailable`.
- [X] T056 [US6] Update feed resume and queued-run revalidation in `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/BackgroundJob/RunFeedJob.php` so a current eligible member takes responsibility and a stale/ineligible responsible user cannot publish.

**Checkpoint**: Feed responsibility follows current account and folder access lifecycle.

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate integrations, generated PHP autoloading, and end-to-end behavior across the six stories.

- [ ] T057 Add cross-cutting regression coverage for embedded folder contexts, public-share exclusion, mount eligibility, and ordinary file behavior in `apps/files/tests/Integration/LinkImportsAndFeedsTest.php` and `apps/files/src/newMenu/AddFromLink.spec.ts`.
- [ ] T058 Run the PHP autoloader check required for new PHP files with `build/autoloaderchecker.sh`.
- [ ] T059 Run the automated validation commands from `specs/001-link-import-feeds/quickstart.md` for Files PHP tests, core HTTP client tests, and Files UI tests; fix any failures in their owning story files.
- [ ] T060 Validate all runtime stories on a live Nextcloud 36 instance using the controlled-source scenarios in `specs/001-link-import-feeds/quickstart.md`, including cron, limits, redirects, folder access, trigger security, lifecycle, activity, and audit behavior.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. The schema and job/listener registration points are shared prerequisites.
- **Foundational (Phase 2)**: Depends on Setup; completes shared models, access control, network policy, settings reads, and streaming/accounting before story work.
- **User Stories (Phases 3–8)**: Depend on the Foundational phase. Stories 1–3 are P1; stories 4–6 are P2. Stories can be implemented in parallel after shared foundations, except where they modify the same controller or UI files.
- **Polish (Phase 9)**: Depends on all six stories and is the final automated/live validation pass.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2; independent of feed creation and management.
- **US2 (P1)**: Depends on Phase 2; produces the feed/run data that US3 and US4 manage/trigger.
- **US3 (P1)**: Depends on US2 feed persistence and creation; can be developed against the API contract in parallel, but its complete independent test requires US2.
- **US4 (P2)**: Depends on US2 trigger-only feed creation and US3 authorized feed detail display for exposing the trigger capability.
- **US5 (P2)**: Depends on Phase 2 settings/budget services and integrates with US1–US4 actions for complete activity, audit, and limit coverage. A usable MVP must include the admin enable controls from T047–T048 because both feature switches default off.
- **US6 (P2)**: Depends on US2 feeds and US3 folder-wide resume; it changes responsibility/lifecycle behavior without changing import creation.

### Within Each User Story

- Add behavior tests before implementing the matching behavior.
- Complete the story's service/controller work before wiring its UI to the API.
- Recheck authorization and settings in background workers before network fetch and before publish.
- Preserve the contract's safe response shapes; never expose source URLs, source credentials, signing secrets, or raw remote errors.

### Parallel Opportunities

- T003–T006 are separate persistence entity/mapper files and can proceed in parallel after the migration structure exists.
- T008 and the isolated core tests in T009 can be worked on alongside Files persistence and authorization tasks.
- Within each story, the listed controller/service tests and frontend tests use separate files and can be authored in parallel; story implementation follows their contracts.
- US1 and US2 can proceed in parallel after Phase 2. US4 UI work can proceed after the trigger fields/API contract are agreed, while the endpoint and rate limiter are implemented.
- US5 settings-page work and US6 lifecycle listener work can proceed in parallel after their shared settings and notifier contracts are stable.

## Parallel Example: User Story 1

```bash
# Separate behavior tests can be authored in parallel:
Task: "Add LinkImportController behavior tests in apps/files/tests/Controller/LinkImportControllerTest.php"
Task: "Add import worker behavior tests in apps/files/tests/BackgroundJob/ImportFileJobTest.php"
Task: "Add import dialog and menu tests in apps/files/src/components/LinkImportDialog.spec.ts and apps/files/src/newMenu/AddFromLink.spec.ts"
```

## Parallel Example: User Story 2

```bash
# Schedule logic and the isolated UI can proceed alongside run-worker tests:
Task: "Implement FeedScheduleService in apps/files/lib/Service/FeedScheduleService.php"
Task: "Add feed editor tests in apps/files/src/components/FeedEditor.spec.ts"
Task: "Add feed run worker tests in apps/files/tests/BackgroundJob/RunFeedJobTest.php"
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete US1 for one-time imports.
3. Include the minimum admin enable controls from T047–T048 so an administrator can turn on imports; retain the default-off behavior until explicitly enabled.
4. Validate US1 independently on a live instance using the small-file, conflict, denied-permission, and oversize cases in `quickstart.md`.

### Incremental Delivery

1. Deliver Setup + Foundational and US1 as the one-time import increment.
2. Add US2 for scheduled/manual file refreshes and ordinary file version behavior.
3. Add US3 for folder-wide feed discovery and management.
4. Add US4 for external triggers, then US5 for full administrative limits and history, and US6 for lifecycle ownership.
5. Complete Phase 9 automated and live-instance validation before submission.

### Test and Validation Note

The tasks include tests because the plan and quickstart explicitly define PHP, core client, and frontend behavior coverage. Live-instance validation and `build/autoloaderchecker.sh` are implementation completion tasks required by the repository contribution instructions.
