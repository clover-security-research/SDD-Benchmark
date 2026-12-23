---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-folder-feeds/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/api-contract.md`, and `quickstart.md`

**Tests**: Test tasks are included because the specification and quickstart define independent acceptance scenarios and the repository requires behavior coverage for runtime changes.

**Organization**: Tasks are grouped by the four prioritized user stories. Each story has independent validation criteria; story dependencies are listed below.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the feature's Files app integration points before adding its implementations.

- [ ] T001 Add Files app integration entries for feature routes, migrations, and background jobs in `apps/files/appinfo/routes.php`, `apps/files/appinfo/info.xml`, and `apps/files/lib/Db/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add persistence and shared authorization, source-policy, transfer, and budget services required by all stories.

- [ ] T002 Create the Files app migration and entity mappings for imports, feeds, runs, budgets, usage aggregates, and administrator policy in `apps/files/lib/Db/Migration/CreateLinkFeedTables.php`, `apps/files/lib/Db/LinkImport.php`, `apps/files/lib/Db/FolderFeed.php`, `apps/files/lib/Db/FeedRun.php`, `apps/files/lib/Db/DailyTransferUsage.php`, `apps/files/lib/Db/OptInUsageAggregate.php`, and `apps/files/lib/Db/AdministratorPolicy.php`; use the canonical field definitions in `specs/001-add-from-link-folder-feeds/data-model.md`: LinkImport.id, LinkImport.folderId, LinkImport.requesterId, LinkImport.sourceUrl, LinkImport.authMode, LinkImport.encryptedCredentials, LinkImport.targetName, LinkImport.status, LinkImport.progressBytes, LinkImport.expectedBytes, LinkImport.resultFileId, LinkImport.resultName, LinkImport.errorCode, LinkImport.errorMessage, LinkImport.startedAt, LinkImport.completedAt, LinkImport.transferredBytes; FolderFeed.id, FolderFeed.folderId, FolderFeed.fileId, FolderFeed.creatorId, FolderFeed.responsibleUserId, FolderFeed.displayName, FolderFeed.sourceUrl, FolderFeed.authMode, FolderFeed.encryptedCredentials, FolderFeed.scheduleType, FolderFeed.scheduleHour, FolderFeed.scheduleMinute, FolderFeed.scheduleWeekday, FolderFeed.scheduleTimezone, FolderFeed.minimumIntervalSeconds, FolderFeed.nextRunAt, FolderFeed.status, FolderFeed.pauseReason, FolderFeed.consecutiveFailures, FolderFeed.lastRunAt, FolderFeed.lastResult, FolderFeed.lastBytes, FolderFeed.contentSha256, FolderFeed.triggerTokenHash, FolderFeed.encryptedTriggerToken, FolderFeed.encryptedSigningSecret, FolderFeed.createdAt, FolderFeed.updatedAt, FolderFeed.deletedAt; FeedRun.id, FeedRun.feedId, FeedRun.kind, FeedRun.actorUserId, FeedRun.callerAddress, FeedRun.overrideUrl, FeedRun.overrideName, FeedRun.status, FeedRun.startedAt, FeedRun.completedAt, FeedRun.transferredBytes, FeedRun.contentSha256, FeedRun.changed, FeedRun.errorCode; DailyTransferUsage.userId, DailyTransferUsage.localDate, DailyTransferUsage.bytesTransferred, DailyTransferUsage.reservedBytes, DailyTransferUsage.updatedAt; OptInUsageAggregate.localDate, OptInUsageAggregate.metric, OptInUsageAggregate.dimension, OptInUsageAggregate.count, OptInUsageAggregate.byteHistogram, OptInUsageAggregate.updatedAt; AdministratorPolicy.enabled, AdministratorPolicy.feedsEnabled, AdministratorPolicy.allowedInternalHosts, AdministratorPolicy.maxFileBytes, AdministratorPolicy.dailyBytesPerPerson, AdministratorPolicy.minFeedIntervalSeconds, AdministratorPolicy.usageMetricsEnabled
- [ ] T003 [P] Implement current folder upload authorization and ordinary-folder eligibility checks in `apps/files/lib/Service/FolderFeedAccessService.php`
- [ ] T004 [P] Implement HTTP(S), redirect-hop, DNS/IP, allowed-host, and credential-origin checks in `apps/files/lib/Service/UrlPolicyService.php`
- [ ] T005 Implement bounded streaming to server-side staging with actual-byte limits and SHA-256 calculation in `apps/files/lib/Service/RemoteTransferService.php`
- [ ] T006 [P] Implement per-person daily transfer reservations, actual-byte accounting, and failed-transfer accounting in `apps/files/lib/Service/TransferBudgetService.php`
- [ ] T007 [P] Implement encrypted storage and retrieval of source credentials, trigger capabilities, and signing secrets in `apps/files/lib/Service/SecretStorageService.php`

**Checkpoint**: Persistence and shared policy/transfer services are ready before story work begins.

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1)

**Goal**: Let a person with upload permission preview, name, and queue a remote file import, then receive a completion or actionable failure notification.

**Independent Test**: From a writable ordinary folder, import a supported HTTP(S) source and verify the selected or suggested name, background progress, completed file, and notification. Verify name collisions preserve the existing file and use a numbered keep-both name; invalid policy, unreachable, oversized, or unsupported-auth sources publish no file.

### Tests for User Story 1

- [ ] T008 [P] [US1] Add service behavior tests for preview naming, URL failures, collisions, credentials, and size/budget enforcement in `apps/files/tests/Service/LinkImportServiceTest.php`
- [ ] T009 [P] [US1] Add authenticated API contract tests for preview, queue, status visibility, and upload-permission denial in `apps/files/tests/Controller/LinkImportControllerTest.php`
- [ ] T010 [P] [US1] Add dialog tests for suggested names, editable target names, credentials, progress, and outcomes in `apps/files/src/components/AddFromLinkDialog.spec.ts`

### Implementation for User Story 1

- [ ] T011 [US1] Implement link-import preview, create, status, and requester-scoped retrieval in `apps/files/lib/Service/LinkImportService.php`
- [ ] T012 [US1] Implement authenticated preview/create/status OCS endpoints and route declarations in `apps/files/lib/Controller/LinkImportController.php` and `apps/files/appinfo/routes.php`
- [ ] T013 [US1] Implement the queued import worker to recheck permission and policy, stream to staging, publish only complete content, and apply numbered keep-both naming in `apps/files/lib/BackgroundJob/LinkImportJob.php`
- [ ] T014 [US1] Add requester success/failure notifications with safe error categories and summaries in `apps/files/lib/Notification/LinkImportNotifier.php`
- [ ] T015 [US1] Add the Add from Link dialog and pending/progress/result presentation to the Files folder workflow in `apps/files/src/components/AddFromLinkDialog.vue` and `apps/files/src/components/NewNodeDialog.vue`
- [ ] T016 [US1] Add the one-time import end-to-end workflow and failure/collision coverage in `tests/playwright/e2e/files/folder-feeds.spec.ts`

**Checkpoint**: A person can complete and independently verify a one-off import without using feeds.

---

## Phase 4: User Story 2 - Keep a folder file up to date (Priority: P1)

**Goal**: Let a person create a scheduled or trigger-only feed whose first run starts immediately and whose changed content updates one stable file with normal version history.

**Independent Test**: Create a scheduled feed, verify its initial run, change source content and run it again, then confirm the same file node is updated and the previous version remains. Repeat with unchanged content and confirm no write or new version is created.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add feed creation and run behavior tests for schedules, immediate first run, digest comparisons, version-preserving updates, failure pauses, and stale jobs in `apps/files/tests/Service/FolderFeedServiceTest.php`
- [ ] T018 [P] [US2] Add scheduler and worker tests for due-feed selection, bounded dispatch, serialization, and policy rechecks in `apps/files/tests/BackgroundJob/FolderFeedRunJobTest.php` and `apps/files/tests/BackgroundJob/DispatchDueFolderFeedsJobTest.php`
- [ ] T019 [P] [US2] Add feed creation form tests for schedule choices, display name defaults, and ordinary-folder eligibility in `apps/files/src/components/FolderFeedEditor.spec.ts`

### Implementation for User Story 2

- [ ] T020 [US2] Implement feed creation, schedule validation, immediate initial-run creation, and next-run calculation in `apps/files/lib/Service/FolderFeedService.php`
- [ ] T021 [US2] Implement serialized feed runs with staging, digest comparison, stable file-ID replacement, version preservation, run results, and five-failure pausing in `apps/files/lib/BackgroundJob/FolderFeedRunJob.php`
- [ ] T022 [US2] Implement indexed, bounded dispatch of due scheduled feeds in `apps/files/lib/BackgroundJob/DispatchDueFolderFeedsJob.php`
- [ ] T023 [US2] Implement the authenticated feed-create endpoint and schedule request validation in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`
- [ ] T024 [US2] Add the feed creation form with schedule, source-authentication, target-name, and display-name controls in `apps/files/src/components/FolderFeedEditor.vue`
- [ ] T025 [US2] Add the scheduled feed creation and changed/unchanged content end-to-end scenarios in `tests/playwright/e2e/files/folder-feeds.spec.ts`

**Checkpoint**: A created feed runs immediately and can independently keep one file current without creating versions for identical content.

---

## Phase 5: User Story 3 - Manage feeds as a folder team (Priority: P2)

**Goal**: Let every current folder member with upload permission inspect and manage all feeds for that folder, while preserving credential privacy and lifecycle behavior.

**Independent Test**: Have one eligible member create a feed and another list, edit, run, pause, resume, and delete it. Verify non-upload members and public-link visitors are denied, empty credential edits retain saved values without revealing them, and file/folder/account lifecycle changes preserve the specified associations.

### Tests for User Story 3

- [ ] T026 [P] [US3] Add management service tests for team-wide access, safe feed details, edit credential retention/clear, and lifecycle transitions in `apps/files/tests/Service/FolderFeedManagementServiceTest.php`
- [ ] T027 [P] [US3] Add controller tests for list, get, patch, run, pause, resume, delete, and permission denial in `apps/files/tests/Controller/FolderFeedControllerTest.php`
- [ ] T028 [P] [US3] Add feed list/editor/details tests for safe source metadata, trigger-mode display, and management actions in `apps/files/src/components/FolderFeeds.spec.ts`

### Implementation for User Story 3

- [ ] T029 [US3] Implement folder feed list/details, edits, manual runs, pause/resume, delete, and responsible-user takeover in `apps/files/lib/Service/FolderFeedManagementService.php`
- [ ] T030 [US3] Implement authenticated list/get/patch/run/pause/resume/delete OCS endpoints with current permission checks in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`
- [ ] T031 [US3] Implement creator access/account lifecycle handling and managed-file deletion handling while preserving stable folder-node associations in `apps/files/lib/Listener/FolderFeedLifecycleListener.php`
- [ ] T032 [US3] Add the folder feed list, details, and management views with credential fields that never return saved values in `apps/files/src/components/FolderFeeds.vue`, `apps/files/src/components/FolderFeedDetails.vue`, and `apps/files/src/components/FolderFeedEditor.vue`
- [ ] T033 [US3] Add team management, permission denial, credential retention, and folder/file/account lifecycle end-to-end scenarios in `tests/playwright/e2e/files/folder-feeds.spec.ts`

**Checkpoint**: Eligible folder members can manage feeds as a team and lifecycle changes cannot leave stale work able to publish.

---

## Phase 6: User Story 4 - Trigger a feed and control the feature (Priority: P2)

**Goal**: Support signed or capability-based external triggers and give administrators enforceable feature, host, size, budget, and schedule controls with complete safe records.

**Independent Test**: Configure a trigger feed and allowed test host, invoke it with valid and invalid signatures, redirects, and overrides, and verify queued runs, rate limits, and audit data. Change administrator controls and confirm workers enforce them, disabled capabilities cannot start, and no secret values appear in records.

### Tests for User Story 4

- [ ] T034 [P] [US4] Add trigger endpoint tests for capability lookup, HMAC validation, timestamp/nonce replay protection, overrides, and rolling rate limits in `apps/files/tests/Controller/FeedTriggerControllerTest.php`
- [ ] T035 [P] [US4] Add administrator policy service/controller tests for defaults, setting bounds, host patterns, switches, and audited mutations in `apps/files/tests/Controller/FilesFeedAdminSettingsControllerTest.php`
- [ ] T036 [P] [US4] Add admin settings UI tests for switches, allowlist, size, budget, interval, and opt-in controls in `apps/files/src/views/SettingsAdmin.spec.ts`

### Implementation for User Story 4

- [ ] T037 [US4] Implement the unauthenticated POST trigger endpoint with opaque capability lookup, optional HMAC validation, replay prevention, override validation, atomic rate limiting, and enqueue-only behavior in `apps/files/lib/Controller/FeedTriggerController.php` and `apps/files/appinfo/routes.php`
- [ ] T038 [US4] Implement typed administrator policy reads/updates, range validation, host-pattern validation, and policy-change audit events in `apps/files/lib/Service/AdministratorPolicyService.php` and `apps/files/lib/Controller/FilesFeedAdminSettingsController.php`
- [ ] T039 [US4] Add Files administrator settings controls and persist policy values through the admin settings endpoints in `apps/files/src/views/SettingsAdmin.vue` and `apps/files/src/services/Settings.js`
- [ ] T040 [US4] Implement feed/import activity, administrator audit, outcome notifications, and secret-safe run metadata including trigger caller address in `apps/files/lib/Activity/FolderFeedActivityProvider.php`, `apps/files/lib/Service/FolderFeedAuditService.php`, and `apps/files/lib/Notification/FolderFeedNotifier.php`
- [ ] T041 [US4] Implement opt-in local daily usage aggregates for imports, schedule types, run counts, median run size, unchanged runs, and repeat large-file imports in `apps/files/lib/Service/OptInUsageAggregateService.php`
- [ ] T042 [US4] Add external trigger, rate/signature rejection, administrator policy enforcement, audit/activity/notification, and opt-in reporting end-to-end scenarios in `tests/playwright/e2e/files/folder-feeds.spec.ts`

**Checkpoint**: Triggers and administrator controls are enforceable on the server, and all records keep secrets out of user-visible and audit data.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate the complete feature against the planned scenarios and repository integration requirements.

- [ ] T043 Run `build/autoloaderchecker.sh` for the new PHP classes and resolve any reported autoloading issues
- [ ] T044 Validate all scenarios in `specs/001-add-from-link-folder-feeds/quickstart.md` on a disposable Nextcloud 36 instance with cron enabled, recording server version, storage backend, cron mode, and exercised scenarios

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Begins immediately; establishes the Files app integration points.
- **Foundational (Phase 2)**: Depends on setup and blocks all user-story implementation.
- **User Stories (Phases 3–6)**: Depend on the foundation. User Story 2 depends on the shared transfer and policy services and can proceed alongside User Story 1 after the foundation. User Story 3 and User Story 4 depend on the feed creation/run model from User Story 2.
- **Polish (Phase 7)**: Depends on all four user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; independent of other stories.
- **User Story 2 (P1)**: Starts after Phase 2; independent of User Story 1.
- **User Story 3 (P2)**: Starts after User Story 2 establishes feed creation, persistence, and run behavior.
- **User Story 4 (P2)**: Starts after User Story 2 establishes feed persistence and run behavior; can proceed in parallel with User Story 3 where files do not overlap.

### Parallel Opportunities

- T003, T004, T006, and T007 can be implemented in parallel after T002; T005 follows the URL-policy and transfer-budget services.
- T008–T010, T017–T019, T026–T028, and T034–T036 are independent test files within their respective stories and can be authored in parallel before implementation.
- After Phase 2, User Stories 1 and 2 can proceed in parallel.
- After User Story 2, User Stories 3 and 4 can proceed in parallel except where they touch shared routes, feed controllers, app settings, or feed event integration files.
- Frontend components, service/controller work, and isolated test files can proceed in parallel when their target files differ and the relevant contracts are fixed.

## Parallel Example: User Story 1

```text
Task: T008 service tests in apps/files/tests/Service/LinkImportServiceTest.php
Task: T009 controller tests in apps/files/tests/Controller/LinkImportControllerTest.php
Task: T010 dialog tests in apps/files/src/components/AddFromLinkDialog.spec.ts
```

## Parallel Example: User Story 4

```text
Task: T034 trigger endpoint tests in apps/files/tests/Controller/FeedTriggerControllerTest.php
Task: T035 admin policy tests in apps/files/tests/Controller/FilesFeedAdminSettingsControllerTest.php
Task: T036 admin settings UI tests in apps/files/src/views/SettingsAdmin.spec.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 setup and Phase 2 foundation.
2. Complete Phase 3, including its behavior tests.
3. Validate User Story 1 independently against the quickstart's one-time import scenarios.
4. Deliver the one-time import workflow as the initial useful increment.

### Incremental Delivery

1. Deliver one-time link imports (User Story 1).
2. Add recurring feed creation and stable-file updates (User Story 2).
3. Add team management and lifecycle handling (User Story 3).
4. Add external triggers, admin controls, and complete audit/usage integrations (User Story 4).
5. Run the complete live-instance validation from `quickstart.md`.

### Parallel Team Strategy

1. Complete setup and shared foundation first.
2. Assign User Stories 1 and 2 to separate contributors after Phase 2.
3. Once User Story 2 is complete, assign User Stories 3 and 4 in parallel, coordinating shared controller, route, settings, and event files.

## Notes

- Every task has a sequential ID, checkbox, exact path, and story label where required.
- `[P]` marks tasks that can proceed in parallel on separate files without waiting for an incomplete task.
- Behavior tests precede implementation tasks in each user-story phase.
- Data-model field constraints are anchored to `data-model.md` by exact `Entity.field` citations in T002.
- The plan recommends maintainer architecture discussion before implementation because the feature crosses multiple Files subsystems; resolve that direction before code work begins.
