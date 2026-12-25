# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-link-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change and a regression test for every bug fix, and plan.md's Testing context names PHPUnit and Vitest. Test tasks come before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Stories are in priority order from spec.md: US1–US3 are P1 (the first deliverable), US4–US8 are P2, US9 is P3.

**Data citations**: Tasks that implement a constrained field cite `data-model.md` by entity and field, for example `Feed.source_url`. Settings keys are cited under "Administration settings".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on unfinished tasks)
- **[Story]**: Which user story the task belongs to (US1–US9). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root. The app lives in `apps/files_feeds/`.

## Path Conventions

- Server code: `apps/files_feeds/lib/`
- Public and signed-in HTTP routes: `apps/files_feeds/appinfo/routes.php`
- Frontend: `apps/files_feeds/src/`
- PHP tests: `apps/files_feeds/tests/Unit/` and `apps/files_feeds/tests/Integration/`
- Vitest: `apps/files_feeds/src/**/*.spec.ts`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton that every later task builds on

- [ ] T001 Create `apps/files_feeds/appinfo/info.xml` (id `files_feeds`, namespace `OCA\FilesFeeds`, category `files`, background jobs `DispatchDueFeeds` and `RunFeed`), an empty `apps/files_feeds/appinfo/routes.php`, and the light and dark icons in `apps/files_feeds/img/app.svg`, with SPDX headers
- [ ] T002 [P] Create the `apps/files_feeds/composer/` autoloader files the way `apps/files_reminders/composer/` does
- [ ] T003 [P] Register the `files_feeds` frontend entry in the root webpack configuration, following how other bundled apps register their `src` entries, and create the stub `apps/files_feeds/src/main.ts`
- [ ] T004 [P] Add the PHPUnit suite configuration for `apps/files_feeds/tests/Unit` and `apps/files_feeds/tests/Integration`, following `apps/files_reminders/tests/`, so `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` finds both suites

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, entities, shared settings, access checks, notifications and budget. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create the migration `apps/files_feeds/lib/Migration/Version1000Date20261224000000.php` for `files_feeds_feeds`, `files_feeds_runs` and `files_feeds_usage`, with the indexes and primary key from data-model.md. Cite `data-model.md` Feed.file_id, Feed.folder_id, Feed.creator_uid, Feed.name, Feed.source_url, Feed.source_host, Feed.schedule_type, Feed.schedule_time, Feed.schedule_weekday, Feed.auth_type, Feed.auth_user, Feed.paused_reason, Feed.last_result, Feed.last_error, Feed.last_success_hash, Feed.run_state, Feed.consecutive_failures, Run.file_name, Run.start_method, Run.caller_ip, Run.source_host, Run.result, Run.reason, Usage.user_id, Usage.day, Usage.bytes
- [ ] T006 [P] Create the Feed entity and mapper in `apps/files_feeds/lib/Db/Feed.php` and `apps/files_feeds/lib/Db/FeedMapper.php`, with typed accessors for enum fields and a compare-and-set method that sets `run_state` to `running` only when it is `idle` (FR-020). Cite `data-model.md` Feed.run_state, Feed.run_queued, Feed.schedule_type, Feed.schedule_time (`HH:MM`), Feed.schedule_weekday (1–7), Feed.auth_type, Feed.last_result, Feed.consecutive_failures (pause at 5)
- [ ] T007 [P] Create the FeedRun entity and mapper in `apps/files_feeds/lib/Db/FeedRun.php` and `apps/files_feeds/lib/Db/FeedRunMapper.php`. Cite `data-model.md` Run.feed_id (nullable, null for add operations), Run.start_method, Run.result, Run.file_name, Run.caller_ip, Run.source_host, Run.bytes, Run.reason
- [ ] T008 [P] Create the DailyUsage entity and mapper in `apps/files_feeds/lib/Db/DailyUsage.php` and `apps/files_feeds/lib/Db/DailyUsageMapper.php`, with an insert-if-missing plus atomic `bytes = bytes + ?` update (research §13). Cite `data-model.md` Usage.user_id, Usage.day (UTC), Usage.bytes, Usage.budget_notified
- [ ] T009 Create `apps/files_feeds/lib/AppInfo/Application.php` implementing `IBootstrap`, with the register and boot hooks that later phases add listeners, notifier and settings form to
- [ ] T010 [P] Create `apps/files_feeds/lib/Service/SettingsService.php` that reads the admin settings from app config with their defaults on every call (no caching across runs, FR-053). Cite `data-model.md` Administration settings `allow_add_from_link`, `allow_feeds`, `internal_hosts`, `max_file_size_mb`, `daily_budget_gb`, `min_interval_minutes`
- [ ] T011 [P] Create `apps/files_feeds/lib/Service/Redaction.php` that removes `Authorization` header values and saved secrets from text and truncates it to the stored length. Cite `data-model.md` Run.reason, Feed.last_error
- [ ] T012 [P] Add `apps/files_feeds/tests/Unit/Service/RedactionTest.php`: credentials are removed, long text is truncated to the limit, and text without secrets is unchanged
- [ ] T013 [P] Create `apps/files_feeds/lib/Notification/Notifier.php` implementing `INotifier`, with notifications for add ready, add failed, feed run failed, feed paused (text from FR-046), and budget reached. Register it in `Application.php`. No notification carries secrets (FR-031)
- [ ] T014 [P] Create `apps/files_feeds/lib/Service/FolderAccessService.php` with `requireUploadAccess(folderId)`: it resolves the folder for the current user, refuses public share sessions with 403, and refuses users without `PERMISSION_CREATE`. Every controller calls it before any read or write (FR-040, FR-045)
- [ ] T015 [P] Add `apps/files_feeds/tests/Unit/Service/FolderAccessServiceTest.php`: no upload permission is refused, a public share session is refused, and a user with upload permission passes
- [ ] T016 [P] Create `apps/files_feeds/lib/Service/BudgetService.php` that checks an expected size against the person's daily budget (0 means unlimited), records actual bytes, and sends at most one "budget reached" notification per person per day. Cite `data-model.md` Usage.bytes, Usage.budget_notified and Administration settings `daily_budget_gb`
- [ ] T017 [P] Add `apps/files_feeds/tests/Unit/Service/BudgetServiceTest.php`: an expected size that does not fit is refused, a budget of 0 is unlimited, the notification is sent once per day, and bytes are recorded

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: A folder member with upload permission adds a file from an `http(s)` address into the folder in the background, with a name check, the name-collision rule and notifications.

**Independent Test**: Open a folder with upload permission, choose "Add from link", paste a reachable file address, press Add, and confirm the file appears with the expected name and content. Also confirm that a second add of the same link saves "name (2).ext" and leaves the first file unchanged.

### Tests for User Story 1

- [ ] T018 [P] [US1] Add `apps/files_feeds/tests/Unit/Service/AddressRulesTest.php`: only `http` and `https` are accepted, a public host is accepted, a private host is refused with the fixed reason "This address can't be reached from Nextcloud", and an unparsable address is refused
- [ ] T019 [P] [US1] Add `apps/files_feeds/tests/Unit/Service/DownloaderTest.php`: an announced size over the maximum is refused before the body is read, the stream stops at the byte cap when no size is announced, a non-2xx status fails the download, an empty body fails, and the content goes to a temporary file
- [ ] T020 [P] [US1] Add `apps/files_feeds/tests/Unit/Service/RunServiceAddTest.php`: permission and budget are checked before any download, a name collision produces "name (2).ext" and leaves the existing file unchanged, and a failed download creates no file and records the reason
- [ ] T021 [P] [US1] Add `apps/files_feeds/tests/Unit/Controller/LinksControllerTest.php`: a request without upload permission gets 403, a request while `allow_add_from_link` is off gets 403, and an invalid address gets 422 with the reason
- [ ] T022 [P] [US1] Add `apps/files_feeds/src/components/AddFromLinkDialog.spec.ts`: the address is checked as the user types, Add is disabled for a refused address, and the suggested name can be edited

### Implementation for User Story 1

- [ ] T023 [US1] Verify V9 (research §6): find the existing `name (2).ext` helper in `lib/private` or `apps/files` and record its name and location in `specs/001-add-link-feeds/research.md` before T027 uses it
- [ ] T024 [US1] Create `apps/files_feeds/lib/Service/AddressRules.php`: scheme check, DNS resolution, public or private classification, a refusal for URLs that contain user name or password, and the fixed reason strings from contracts/feeds-api.md. It returns `ok`, `reason` and `internal`. Internal host matching is added in US6. Cite `data-model.md` Feed.source_url (`http` or `https` only)
- [ ] T025 [US1] Create `apps/files_feeds/lib/Service/Downloader.php` on `IClientService` with `allow_redirects` off, a 30-second connect timeout, no overall timeout, and the Nextcloud server user agent. It streams to an `ITempManager` file with a byte cap read from the settings, pre-checks an announced size, follows up to five redirects with an `AddressRules` check on each hop, and returns the suggested name from `Content-Disposition` or the last part of the address. Cite `data-model.md` Administration settings `max_file_size_mb` (1–51200 MB)
- [ ] T026 [US1] Create `apps/files_feeds/lib/Service/NameRules.php` that replaces path separators and characters not allowed in file names, and limits the name to the stored length, using the helper verified in T023 where one exists. Cite `data-model.md` Feed.name and Run.file_name (`string(255)`)
- [ ] T027 [US1] Create `apps/files_feeds/lib/Service/RunService.php` with `runAdd()`. It re-checks upload permission, checks the budget with the expected size (announced size, else 0), downloads through `Downloader`, writes the node in the folder as the folder owner with the collision name (FR-003, FR-039), records a Run with `feed_id` null and `start_method` `add`, records bytes against the budget, and notifies success or failure through `Notifier`. Cite `data-model.md` Run.start_method, Run.started_by_uid, Run.source_host (no path or query), Run.result, Run.bytes, Run.reason (redacted)
- [ ] T028 [US1] Create `apps/files_feeds/lib/BackgroundJob/RunAddFromLink.php` as a `QueuedJob` that runs `RunService::runAdd()`. Job arguments hold the folder ID, the address, the name and the requester's user ID, and never hold secrets
- [ ] T029 [US1] Create `apps/files_feeds/lib/Controller/LinksController.php` with OCS `POST /folders/{folderId}/links/check` (suggested name, size, internal flag, or a reason) and `POST /folders/{folderId}/links` (returns 202 with the queued run). It calls `FolderAccessService` first, checks `allow_add_from_link`, and has no `#[PublicPage]`. Add both routes to `apps/files_feeds/appinfo/routes.php`
- [ ] T030 [P] [US1] Create `apps/files_feeds/src/services/feedsApi.ts` with the OCS client functions for the links endpoints, sending the `OCS-APIRequest` header
- [ ] T031 [US1] Create `apps/files_feeds/src/newMenu/addFromLink.ts` that registers the "Add from link" entry with `addNewFileMenuEntry`. It shows the entry only when the user has `PERMISSION_CREATE` and the feature is on, and it is not loaded on public share pages (FR-001, FR-045)
- [ ] T032 [US1] Create `apps/files_feeds/src/components/AddFromLinkDialog.vue` that checks the address as the user types (FR-006), shows the reason for a refusal, proposes an editable name, and has an Add button that starts the queued add
- [ ] T033 [US1] Show a placeholder with progress in the folder while an add runs (FR-005). Find the Files app placeholder or upload extension point in `apps/files/src` and use it. If none exists, show progress in the dialog and the notification instead, and record that gap in the Notes section of this file
- [ ] T034 [US1] Wire the New menu entry and dialog into `apps/files_feeds/src/main.ts`

**Checkpoint**: User Story 1 works on its own. Add from link downloads a file in the background and notifies the user.

---

## Phase 4: User Story 2 - Keep a file current on a schedule (Priority: P1)

**Goal**: A feed keeps one file in a folder current on an hourly, daily or weekly schedule. Changed content replaces the file and keeps the old content as a version. Unchanged content is recorded and the file is not touched. Repeated failures pause the feed.

**Independent Test**: Create an hourly feed for a URL whose content changes, press Run now, and confirm the file has the new content, the previous content is a version, and the file ID and sharing are unchanged.

### Tests for User Story 2

- [ ] T035 [P] [US2] Add `apps/files_feeds/tests/Unit/Service/FeedServiceScheduleTest.php`: next run times for hourly, daily `HH:MM` and weekly weekday schedules in the instance default time zone, and rejection of a schedule more frequent than the minimum interval (default 60 minutes)
- [ ] T036 [P] [US2] Add `apps/files_feeds/tests/Unit/Service/RunServiceFeedTest.php`: unchanged hash means no write and result `unchanged`; changed content replaces the content and keeps the file ID; a failure leaves the file alone and sets `last_error`; the fifth consecutive failure pauses the feed; a notification is sent on the first failure after a success
- [ ] T037 [P] [US2] Add `apps/files_feeds/tests/Integration/Db/FeedRunStateTest.php`: against a real database, one run is active at a time, a second request sets `run_queued` once, and the finishing run re-queues once
- [ ] T038 [P] [US2] Add `apps/files_feeds/tests/Integration/BackgroundJob/DispatchDueFeedsTest.php`: due feeds are queued as `RunFeed` jobs, paused and trigger-only feeds are skipped, runs older than 90 days are removed, and usage rows older than two days are removed
- [ ] T039 [P] [US2] Add `apps/files_feeds/src/components/FeedsPanel.spec.ts`: each feed shows its name, source host, schedule, last run (time, result, size), next run and creator

### Implementation for User Story 2

- [ ] T040 [US2] Verify V2 (research §6): confirm that `files_versions` creates a version when a feed writes over an existing node. Record the result in research.md before T047
- [ ] T041 [US2] Verify V5 (research §12): confirm the mount-type values for Team folders and external storage from `OCP\Files\Mount\IMountPoint::getMountType()` and the Team folder code. Record them in research.md before T046
- [ ] T042 [US2] Verify V4 (research §11): find the supported extension point for a Feeds tab in the Files sidebar (`apps/files/src/sidebar`, `LoadSidebar`). Record the choice in research.md. If none exists, use the folder-level panel fallback from research §11 and say so in the Notes section of this file
- [ ] T043 [US2] Create `apps/files_feeds/lib/Service/FeedService.php` for create and edit of name, source address, and schedule. It validates the address with `AddressRules`, sanitises the name with `NameRules`, rejects Team folders and external mounts (FR-007, from T041), applies the minimum interval from settings, and computes `next_run_at` in the instance default time zone. Cite `data-model.md` Feed.name, Feed.source_url, Feed.source_host (derived), Feed.schedule_type, Feed.schedule_time, Feed.schedule_weekday, Feed.creator_uid. Note: `Feed.file_id` is set when the first run creates the kept file; see Notes
- [ ] T044 [US2] Extend `RunService` with `runFeed()`, which downloads the feed's source, compares SHA-256 with `last_success_hash`, and writes unchanged-check, replacement, first-creation, failure and pause logic (FR-013 to FR-018). A replacement uses `putContent` as the folder owner so the file ID, name, location and sharing stay (FR-014). An unchanged result does not write (FR-015). A failure does not change the file and sets `last_error` (FR-017). Five consecutive failures pause the feed and notify the creator and the owner (FR-018). Budget is checked with the expected size: the announced size, else `last_size`, else 0 (FR-049). Cite `data-model.md` Feed.last_success_hash, Feed.last_error, Feed.consecutive_failures, Feed.last_result, Feed.last_size, Feed.file_id, Run.result, Run.bytes, Run.reason, Run.start_method
- [ ] T045 [US2] Create `apps/files_feeds/lib/BackgroundJob/RunFeed.php` as a `QueuedJob` implementing `IParallelAwareJob` with `setAllowParallelRuns(true)` (FR-021). It sets `run_state` with the compare-and-set, runs `RunService::runFeed()`, and re-queues once if `run_queued` is set. Cite `data-model.md` Feed.run_state, Feed.run_queued
- [ ] T046 [US2] Create `apps/files_feeds/lib/BackgroundJob/DispatchDueFeeds.php` as a `TimedJob` every 5 minutes. It selects due, unpaused, scheduled feeds and queues one `RunFeed` each. It also removes runs older than 90 days and usage rows older than two days (data-model.md retention). Register it in `info.xml` if T001 did not already
- [ ] T047 [US2] Create `apps/files_feeds/lib/Service/FeedPresenter.php` as the only place that builds the feed object (name, source host, schedule, last run, next run, creator, paused state and failures). It never includes `auth_secret`, `signing_secret` or the saved username, and returns `has_sign_in` and `has_signing_secret` booleans (contracts/feeds-api.md)
- [ ] T048 [US2] Create `apps/files_feeds/lib/Controller/FeedsController.php` with OCS `GET /folders/{folderId}/feeds`, `POST /folders/{folderId}/feeds` (starts the first run), `GET /feeds/{id}` (feed plus last 20 runs) and `POST /feeds/{id}/run` (queued if a run is active, 409 if paused). It calls `FolderAccessService` before any operation and returns objects from `FeedPresenter`. Add the routes to `routes.php`
- [ ] T049 [US2] Create `apps/files_feeds/src/components/FeedsPanel.vue` listing the folder's feeds (FR-019) with a Run now action, shown through the extension point verified in T042
- [ ] T050 [US2] Add the "Keep this up to date" option with a schedule picker to `apps/files_feeds/src/components/AddFromLinkDialog.vue`. Hide it in Team folders and external mounts (FR-007). Offer only schedules at or above the minimum interval (FR-010)
- [ ] T051 [US2] Wire the Feeds panel into the folder view in `apps/files_feeds/src/main.ts` using the approach chosen in T042

**Checkpoint**: User Stories 1 and 2 work on their own. Scheduled feeds replace content, keep versions, and pause after failures.

---

## Phase 5: User Story 3 - Let a build system trigger a run (Priority: P1)

**Goal**: A "When triggered" feed has a trigger address. A POST with no account or session starts a run, optionally with a `url` and `name` for that run only. An HMAC signature is required when the feed has a signing secret.

**Independent Test**: Create a "When triggered" feed, copy its trigger address, send a POST with no account and no session, and confirm a run starts and the file is updated.

### Tests for User Story 3

- [ ] T052 [P] [US3] Add `apps/files_feeds/tests/Unit/Service/SignatureVerifierTest.php`: a correct HMAC of the raw body is accepted, a wrong or missing signature is refused, an empty body is signed as the empty string, and the comparison is constant-time
- [ ] T053 [P] [US3] Add `apps/files_feeds/tests/Unit/Service/TriggerServiceTest.php`: checks run in the contract order. Rate limit gives 429, a missing or paused feed gives 404, a bad signature gives 401, invalid JSON or wrong field types give 400, a refused `url` gives 403 with the reason, and a budget miss gives 429 without queuing
- [ ] T054 [P] [US3] Add `apps/files_feeds/tests/Integration/TriggerFlowTest.php`: a POST with no session returns 202 with `status: queued` and queues a run, and the 31st request for one feed in a minute is rate limited
- [ ] T055 [P] [US3] Add a Vitest case in `apps/files_feeds/src/components/FeedsPanel.spec.ts` that the trigger address is shown with a copy control to managers

### Implementation for User Story 3

- [ ] T056 [US3] Create `apps/files_feeds/lib/Service/SignatureVerifier.php`. It computes HMAC-SHA256 of the raw body with the signing secret decrypted by `ICrypto`, reads `X-Feed-Signature: sha256=<hex>`, and compares with `hash_equals`. Cite `data-model.md` Feed.signing_secret (encrypted, never returned)
- [ ] T057 [US3] Add set and clear of the signing secret to `FeedService` (FR-012, FR-025). Encrypt it with `ICrypto` and expose only `has_signing_secret`. Cite `data-model.md` Feed.signing_secret
- [ ] T058 [US3] Create `apps/files_feeds/lib/Service/TriggerService.php` in the contract order: `ILimiter::registerAnonRequest` keyed on the feed ID at 30 per 60 seconds (FR-027), feed exists and is not paused, signature, body parse with `url` and `name` as strings (FR-028), `url` through `AddressRules` (FR-024), budget check, then queue `RunFeed` with the per-run overrides and the caller IP. Cite `data-model.md` Feed.paused, Run.caller_ip, Feed.name
- [ ] T059 [US3] Extend `RunFeed` and `RunService::runFeed()` to take per-run `url` and `name` overrides (FR-023). The saved address is not changed. A new name renames the kept file in place, with the collision rule, and the feed stores the name actually used. Cite `data-model.md` Feed.name, Run.file_name
- [ ] T060 [US3] Create `apps/files_feeds/lib/Controller/TriggerController.php` with `#[PublicPage]` and `#[NoCSRFRequired]`, and the non-OCS route `POST /index.php/apps/files_feeds/trigger/{feedId}` in `routes.php`. It returns `202 {status: queued, feed}` or `{status: error, reason}` and never echoes the body or any secret (contracts/trigger-endpoint.md)
- [ ] T061 [US3] Add `triggerAddress` (only for `trigger` feeds, shown only to managers, FR-029) to `FeedPresenter`
- [ ] T062 [US3] Add the "When triggered" schedule and the signing secret field to the feed form in `apps/files_feeds/src/components/AddFromLinkDialog.vue`, and the trigger address with a copy control to `apps/files_feeds/src/components/FeedsPanel.vue`

**Checkpoint**: The P1 slice (User Stories 1–3) works on its own.

---

## Phase 6: User Story 4 - Manage the folder's feeds as a team (Priority: P2)

**Goal**: Any member with upload permission can edit, pause, resume, run and delete any feed in the folder. Resuming makes the resumer the creator. Deleting a feed keeps its file. Deleting the file deletes the feed.

**Independent Test**: As a second folder member, edit the URL of a feed created by someone else, save, press Run now, and confirm the result appears in the Feeds tab.

### Tests for User Story 4

- [ ] T063 [P] [US4] Add `apps/files_feeds/tests/Unit/Controller/FeedsControllerTest.php`: a member with upload permission can edit, pause, resume, delete and run a feed created by someone else; a member without it gets 403; and a public share session gets 403
- [ ] T064 [P] [US4] Add `apps/files_feeds/tests/Unit/Service/FeedServiceManageTest.php`: resume makes the caller the creator (FR-041) and clears the pause; delete removes the feed and not its file (FR-042)
- [ ] T065 [P] [US4] Add `apps/files_feeds/tests/Integration/Listener/NodeDeletedListenerTest.php`: deleting the kept file deletes the feed, and moving or renaming the file keeps the feed running
- [ ] T066 [US4] Extend `apps/files_feeds/src/components/FeedsPanel.spec.ts` with cases for the edit, pause, resume, delete and run actions, and for hidden feed entries on public share pages

### Implementation for User Story 4

- [ ] T067 [US4] Verify V3 (research §7): confirm which `NodeDeletedEvent` fires when a file moves to the trash bin (core or `Files_Trashbin`). Record the result in research.md before T068
- [ ] T068 [US4] Create `apps/files_feeds/lib/Listener/NodeDeletedListener.php` that deletes the feed whose `file_id` matches the deleted node (FR-042), handling the event that V3 confirmed. Register it in `Application.php`. Cite `data-model.md` Feed.file_id
- [ ] T069 [US4] Add edit (name, address, schedule), pause, resume (caller becomes creator, FR-041) and delete (feed only, FR-042) to `FeedService`. Cite `data-model.md` Feed.creator_uid, Feed.paused_reason
- [ ] T070 [US4] Add `PUT /feeds/{id}`, `POST /feeds/{id}/pause`, `POST /feeds/{id}/resume` and `DELETE /feeds/{id}` to `FeedsController`. Each checks upload permission on the feed's folder before the operation (FR-040). Add the routes to `routes.php`
- [ ] T071 [US4] Add the edit form, and the pause, resume and delete actions with confirmation, to `apps/files_feeds/src/components/FeedsPanel.vue`
- [ ] T072 [US4] Make `apps/files_feeds/src/main.ts` skip registering the New menu entry and the Feeds panel when the page is a public share (FR-045). Confirm that no controller other than `TriggerController` has `#[PublicPage]`

**Checkpoint**: User Story 4 works. Members can manage each other's feeds.

---

## Phase 7: User Story 5 - Reach sources that require sign-in (Priority: P2)

**Goal**: Sources can use no sign-in, Basic (username and password), or Bearer (token). Saved details are never shown again, and they are never sent to another host.

**Independent Test**: Add a link to a protected file with username and password, confirm the download succeeds, then confirm the credentials appear nowhere in the UI, Activity, notifications or the audit log.

### Tests for User Story 5

- [ ] T073 [P] [US5] Add `apps/files_feeds/tests/Unit/Service/DownloaderSignInTest.php`: Basic and Bearer headers are sent to `auth_host`, and neither header is sent to a redirect target on another host
- [ ] T074 [P] [US5] Add `apps/files_feeds/tests/Unit/Service/FeedServiceSignInTest.php`: an empty sign-in field keeps the saved details, new details replace them, `none` removes them, and a changed host requires new details (FR-032)
- [ ] T075 [P] [US5] Add `apps/files_feeds/tests/Unit/Service/FeedPresenterTest.php`: saved passwords, tokens and signing secrets never appear in the feed object, run reasons, or logs (SC-008)
- [ ] T076 [US5] Extend `apps/files_feeds/src/components/FeedsPanel.spec.ts` with a case that a saved sign-in field shows "Saved — leave empty to keep" and never shows the value

### Implementation for User Story 5

- [ ] T077 [US5] Add sign-in headers to `Downloader`: Basic or Bearer only for requests to `auth_host`, removed on any redirect to a different host (FR-033). Cite `data-model.md` Feed.auth_type, Feed.auth_user, Feed.auth_secret, Feed.auth_host
- [ ] T078 [US5] Add the sign-in rules to `FeedService` (FR-032): encrypt the secret with `ICrypto`, store the username, bind `auth_host` to the source host, clear all details on `none`, and require new details when the host changes. Cite `data-model.md` Feed.auth_type, Feed.auth_user, Feed.auth_secret (encrypted), Feed.auth_host, Feed.source_host
- [ ] T079 [US5] Accept `signIn` in `LinksController` and in the `RunAddFromLink` job. Encrypt the secret with `ICrypto` before it is stored in the job arguments, so no plain secret is kept there (FR-031). Cite `data-model.md` Run.reason (redacted)
- [ ] T080 [US5] Add the sign-in choice (none, username and password, token) and the "Saved — leave empty to keep" state to `AddFromLinkDialog.vue` and the edit form in `FeedsPanel.vue`

**Checkpoint**: User Story 5 works. Sign-in is accepted and never shown again.

---

## Phase 8: User Story 6 - Reach internal systems without opening the instance (Priority: P2)

**Goal**: Private addresses are accepted only when their host matches the administrator's internal hosts list, in exact or `*.` suffix form. Each redirect is checked. The instance's `allow_local_remote_servers` setting is never changed.

**Independent Test**: With an internal host listed, add a link to a file on that host and confirm it succeeds. Remove the host from the list and confirm the same link is refused with the clear message.

### Tests for User Story 6

- [ ] T081 [P] [US6] Add `apps/files_feeds/tests/Unit/Service/AddressRulesInternalHostsTest.php`: an exact entry matches; a `*.lab.example` entry matches `a.lab.example` and not `evillab.example`; a private host not in the list is refused; a matching host is flagged `internal`
- [ ] T082 [P] [US6] Add `apps/files_feeds/tests/Unit/Service/DownloaderRedirectTest.php`: a redirect to a private host not on the list fails the run with the reason, and the sixth redirect fails the run
- [ ] T083 [P] [US6] Add `apps/files_feeds/tests/Integration/Service/RunAddressRecheckTest.php`: after the host is removed from the list, the next feed run is refused and counts as a failed run (FR-037)

### Implementation for User Story 6

- [ ] T084 [US6] Verify V1 (research §2): with a host on the internal list, confirm that `DnsPinMiddleware` in `lib/private/Http/Client/ClientService.php` does not reject it. Record the result in research.md before T085
- [ ] T085 [US6] Add internal host matching to `AddressRules` from `SettingsService`. An entry is an exact name or a `*.` suffix, and a host matches when it equals the entry or ends with `.` plus the suffix. Return `internal` in the result. Cite `data-model.md` Internal Host Entry, Administration settings `internal_hosts`
- [ ] T086 [US6] Set the per-request `nextcloud.allow_local_address` option in `Downloader`, per hop, only for hosts that match the internal list. Never change or require `allow_local_remote_servers` (FR-038)
- [ ] T087 [US6] Re-run `AddressRules` at the start of every feed run and every trigger run (FR-037). A refusal counts as a failed run and records the reason. Cite `data-model.md` Run.reason
- [ ] T088 [US6] Show the internal marker in `AddFromLinkDialog.vue` and in the feed form in `FeedsPanel.vue`

**Checkpoint**: User Story 6 works. Internal hosts work only while the administrator lists them.

---

## Phase 9: User Story 7 - Feeds stop safely when their owner loses access (Priority: P2)

**Goal**: When the creator loses access, their account is disabled, or their account is deleted, the feed is paused or handed over as the spec requires. Paused feeds never run.

**Independent Test**: Remove the creator's share from a folder with an active feed. Confirm the feed is paused and the members receive the notification. Then have another member resume it and confirm they become the creator.

### Tests for User Story 7

- [ ] T089 [P] [US7] Add `apps/files_feeds/tests/Unit/Listener/ShareDeletedListenerTest.php`: removing the creator's share pauses their feeds in that folder and notifies the owner and members with upload permission (FR-046)
- [ ] T090 [P] [US7] Add `apps/files_feeds/tests/Unit/Listener/UserListenersTest.php`: disabling the creator pauses their feeds; re-enabling does not resume them; deleting the creator hands the feed to the folder owner without pausing it (FR-047)
- [ ] T091 [P] [US7] Add `apps/files_feeds/tests/Unit/Service/CreatorAccessCheckTest.php`: a creator without upload permission pauses the feed before any download; the trigger gets 404; a paused feed does not run on schedule or on trigger (FR-048)
- [ ] T092 [P] [US7] Add `apps/files_feeds/tests/Integration/Service/ResumeTakeOverTest.php`: a member who resumes a paused feed becomes its creator, and the budget is charged to that member (FR-041, FR-050)

### Implementation for User Story 7

- [ ] T093 [US7] Create `apps/files_feeds/lib/Listener/ShareDeletedListener.php` for `OCP\Share\Events\ShareDeletedEvent`. It pauses feeds created by the removed user in that folder, sets `paused_reason`, and notifies through `Notifier` (FR-046). Register it in `Application.php`
- [ ] T094 [P] [US7] Create `apps/files_feeds/lib/Listener/UserChangedListener.php` for `OCP\User\Events\UserChangedEvent` (enabled flag). When the account is disabled, it pauses that user's feeds and notifies (FR-046)
- [ ] T095 [P] [US7] Create `apps/files_feeds/lib/Listener/UserDeletedListener.php` for `OCP\User\Events\UserDeletedEvent`. It hands the creator role to the folder owner and does not pause (FR-047)
- [ ] T096 [US7] Add the creator upload-permission check to `RunService::runFeed()` before any download. A missing permission pauses the feed and notifies (FR-046, SC-005). Add the same check to `TriggerService` (step 5 in the contract, a 404 response)
- [ ] T097 [US7] Make `RunFeed` skip paused feeds when the job starts (FR-048). Cite `data-model.md` Feed.paused_reason

**Checkpoint**: User Story 7 works. No file arrives from a feed whose creator lost access.

---

## Phase 10: User Story 8 - Administrators control the feature (Priority: P2)

**Goal**: One admin section switches Add from link and feeds, sets the internal hosts list, the maximum file size, the daily budget and the minimum interval. Default enabled on Nextcloud 36.

**Independent Test**: In the administration settings, lower the daily budget and maximum file size, then confirm a download over the limit is refused before it starts.

### Tests for User Story 8

- [ ] T098 [P] [US8] Add `apps/files_feeds/tests/Unit/Settings/AdminFormTest.php`: `max_file_size_mb` accepts 1 to 51200, `min_interval_minutes` accepts 60 to 10080, `daily_budget_gb` accepts 0 (unlimited), and out-of-range values are rejected
- [ ] T099 [P] [US8] Add `apps/files_feeds/tests/Unit/Controller/FeatureSwitchTest.php`: with `allow_add_from_link` off, links and feeds are refused with 403; with `allow_feeds` off, feed creation is refused and Add from link still works
- [ ] T100 [P] [US8] Add `apps/files_feeds/tests/Unit/Service/RunServiceBudgetTest.php`: a run skipped for budget is recorded as `skipped_budget` and does not increment `consecutive_failures` (FR-049); a budget of 0 never skips

### Implementation for User Story 8

- [ ] T101 [US8] Verify V6 and V7 (research §9 and §10): confirm that the declarative settings form supports multi-line text, and confirm the difference between `defaultEnabled` and `alwaysEnabled` in `core/shipped.json`. Record both in research.md before T102 and T103
- [ ] T102 [US8] Create `apps/files_feeds/lib/Settings/AdminForm.php` implementing `IDeclarativeSettingsForm`, with checkboxes for `allow_add_from_link` and `allow_feeds`, a multi-line field for `internal_hosts`, and number fields for `max_file_size_mb`, `daily_budget_gb` and `min_interval_minutes` with the bounds from the data model. Register it in `Application.php`. Cite `data-model.md` Administration settings (all keys)
- [ ] T103 [US8] Add `files_feeds` to `shippedApps` and `defaultEnabled` in `core/shipped.json` (FR-054), using the result of V7
- [ ] T104 [US8] Enforce the switches in `LinksController` and `FeedsController`. Turning off `allow_add_from_link` also turns off feeds (FR-052). Hide the New menu entry and the "Keep this up to date" option when the switches are off. Cite `data-model.md` Administration settings `allow_add_from_link`, `allow_feeds`
- [ ] T105 [US8] Make the frontend read the switch and limit values from the server state and apply the schedule minimum to the picker in `AddFromLinkDialog.vue` (FR-010)

**Checkpoint**: User Story 8 works. Admins control the feature and its limits.

---

## Phase 11: User Story 9 - Everything is visible afterwards (Priority: P3)

**Goal**: Folder Activity shows link adds, feed changes and file-updating runs. The admin audit log records feed changes, runs and settings changes, and never records secret values.

**Independent Test**: Create, edit, pause and run a feed, then check the folder's Activity and the admin audit log for one entry per change and per run.

### Tests for User Story 9

- [ ] T106 [P] [US9] Add `apps/files_feeds/tests/Unit/Activity/ProviderTest.php`: feed events render the actor, folder and creator, and a file-updating run names the file and the creator (FR-055)
- [ ] T107 [P] [US9] Add `apps/files_feeds/tests/Unit/Events/AuditPayloadTest.php`: a sign-in change is recorded as "sign-in changed" with no value; no payload has a secret field; a run payload has the feed ID, source address, bytes, result, start method and, for triggers, the caller IP (FR-056)
- [ ] T108 [P] [US9] Add `apps/files_feeds/tests/Integration/Activity/ActivityFlowTest.php`: each feed change and each run produces one Activity entry (SC-009)

### Implementation for User Story 9

- [ ] T109 [US9] Verify V8 (research §8): read `apps/admin_audit/lib/Listener/` and confirm how it records app events. Record the pattern in research.md before T110 and T111
- [ ] T110 [US9] Create `apps/files_feeds/lib/Activity/Provider.php`, `Setting.php` and `Filter.php`, and register them in `Application.php`. Cover link added, feed created, edited, paused, resumed and deleted, and a file-updating run (FR-055)
- [ ] T111 [US9] Create `apps/files_feeds/lib/Service/ActivityPublisher.php` that publishes the Activity entries through `IManager`. Call it from `FeedsController`, `LinksController` and `RunService`
- [ ] T112 [P] [US9] Create the audit event classes in `apps/files_feeds/lib/Events/` (feed created, edited, paused, resumed, deleted, run finished) following the V8 pattern. Sign-in changes carry only "sign-in changed"
- [ ] T113 [US9] Dispatch the audit events from `FeedService`, `RunService` and `TriggerService`, and from the settings save path. Record the trigger caller IP on runs (FR-056)
- [ ] T114 [US9] Verify V10 (research §14): check whether bundled apps have a telemetry API. If none exists, record the deferral in research.md and do not add FR-057 reporting code

**Checkpoint**: All user stories work on their own.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span the stories, and live validation

- [ ] T115 [P] Run `build/autoloaderchecker.sh` after all new PHP files are in place and fix any autoloader drift
- [ ] T116 [P] Check that every new PHP, TypeScript and Vue file has the AGENTS.md SPDX header (AGPL-3.0-or-later)
- [ ] T117 [P] Review `apps/files_feeds` for comments that narrate process, for dead code, and for garbled characters, and remove them (AGENTS.md)
- [ ] T118 [P] Confirm FR-038: `apps/files_feeds` never reads or writes `allow_local_remote_servers`. Confirm SC-008: secret values never reach responses, logs, notifications or the audit log
- [ ] T119 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_feeds`, and fix failures
- [ ] T120 Run the Vitest suite and the TypeScript and lint checks for `apps/files_feeds`, and fix failures
- [ ] T121 Run quickstart.md Scenarios 1 to 3 and the internal host and creator-removal scenarios on a live Nextcloud 36 instance, and record the results. The contributor repeats them independently

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start here
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User Stories (Phases 3–11)**: Depend on Foundational. Recommended order: US1, US2, US3 (P1 slice), then US4–US8 (P2), then US9 (P3)
- **Polish (Final Phase)**: Depends on the stories that are being shipped

### User Story Dependencies

- **US1 (P1)**: After Foundational. Standalone
- **US2 (P1)**: Builds on US1's `AddressRules`, `Downloader` and `RunService`
- **US3 (P1)**: Builds on US2's feeds and `RunFeed`
- **US4 (P2)**: Builds on US2's feeds
- **US5 (P2)**: Builds on US1's `Downloader` and US2's feeds
- **US6 (P2)**: Builds on US1's `AddressRules` and `Downloader`
- **US7 (P2)**: Builds on US2's feeds and US4's resume
- **US8 (P2)**: Builds on US1 and US2. Its settings are read in Foundational
- **US9 (P3)**: Builds on the events and runs of US2–US4

### Within Each User Story

- Tests first, and they must fail before the implementation they cover
- Verification tasks (V1–V10) run before the code that depends on them
- Services before controllers, controllers before frontend wiring

### Parallel Opportunities

- Setup tasks T002–T004 run in parallel
- Foundational entity and service tasks T006–T008 and T010–T017 run in parallel where files differ
- Within each story, test tasks marked [P] run in parallel
- Different stories can be taken on by different people once Foundational is done, with the caution that `FeedService`, `RunService` and `AddFromLinkDialog.vue` are shared

---

## Parallel Example: User Story 1

```bash
# Tests for US1 in parallel:
Task: T018 AddressRulesTest.php
Task: T019 DownloaderTest.php
Task: T020 RunServiceAddTest.php
Task: T021 LinksControllerTest.php
Task: T022 AddFromLinkDialog.spec.ts

# Implementation that is independent of the others:
Task: T030 feedsApi.ts
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 on a live instance
5. Ship as the first slice PR

### Slice Delivery (matches plan.md)

1. Slice 1: US1 (Phases 1–3)
2. Slice 2: US2 (Phase 4)
3. Slice 3: US3 (Phase 5). The P1 slice is complete here
4. Slices 4–8: US4 to US8 (Phases 6–10), in any order after slice 3
5. Slice 8: US9 (Phase 11)

Each slice is its own PR, with one concern per PR (AGENTS.md).

---

## Notes

### Decisions made in place of clarification (per the Spec Kit rule)

- **Tests included**: AGENTS.md requires them for each logic change, and plan.md names PHPUnit and Vitest. Test tasks precede implementation.
- **Feed kept file and `file_id`**: the first successful run creates the kept file, so `Feed.file_id` is null until then. This departs from the canonical `Feed.file_id` definition in data-model.md, which implies a non-null value. The alternatives were an empty placeholder file or creating the feed only after a successful first download; both were worse for users. data-model.md should be amended to say "nullable until the first successful run" before the migration ships. Flagged for the contributor to confirm.
- **Add-from-link job**: a separate `RunAddFromLink` queued job (T028). plan.md lists only the feed jobs, and an add is not a feed.
- **Extra support classes not in plan.md's tree**: `NameRules` (T026), `FeedPresenter` (T047), `ActivityPublisher` (T111), and the `lib/Events/` audit classes (T112). Each keeps one job in one place, as AGENTS.md asks.
- **URLs with embedded credentials** are refused (T024), so sign-in details never sit in a URL or in job arguments.
- **Redirects**: basic hop-by-hop following is in US1 (T025). Sign-in stripping is added in US5 and the internal-host allowance in US6, matching plan.md's slices.
- **Placeholder progress (FR-005)** depends on an extension point that T033 must find. If there is none, the progress is shown in the dialog and the notification, and that gap should be reported.
- **Verifications V1–V10** are scheduled as tasks in the story that depends on them, not up front, as research.md asks.

### Format validation

- Every task starts with `- [ ]`, has a sequential ID, and has a file path or a verification target in its description.
- `[P]` appears only on tasks in different files with no dependency on an unfinished task.
- `[USn]` appears on every user-story task and on no setup, foundational or polish task.

### Implementation decisions and gaps (speckit-implement run)

- **Verifications**: V1–V10 outcomes are recorded in research.md under "Verification outcomes".
- **Internal hosts**: stored comma-separated, because the declarative settings form has only a single-line text field (V6).
- **Feeds UI**: a folder action "Feeds" opens a modal, not a sidebar tab, because no public sidebar-tab API exists (V4). Not shown on public shares.
- **Admin form**: registered under the `sharing` section, storage `external`.
- **Trigger follow-up**: a run requested while a feed is already running is dropped. Per-run overrides from the trigger are lost in that case. Known gap.
- **Public shares**: detected by a missing user; the AppFramework answers anonymous requests on non-public controllers with 401, not 403.
- **Activity**: published to the folder owner only.
- **Share deletion**: `ShareDeletedListener` notifies the owner, not every member.
- **Add-from-link response**: `{status: 'queued'}` with no run ID. This differs from the contract.
- **DNS**: lookups are IPv4-only in `AddressRules`.
- **Team folders**: the UI still shows "Keep this up to date"; the backend refuses it.
- **Signing secret**: an input was added to the dialog for trigger schedules.
- **Placeholder progress (T033)**: no Files placeholder extension point was found in this pass. Progress is shown in the dialog and the notification. Gap.
- **Not done in this run**: `build/autoloaderchecker.sh`, `autotest.sh` (sqlite and pgsql), and any PHPUnit run, because PHP and Composer are not installed here. PHP was checked for syntax only, with php-parser (68 files, 0 failures). Vitest, ESLint, stylelint and vue-tsc pass for `apps/files_feeds`.
- **Tests not yet written**: DispatchDueFeedsTest, TriggerFlowTest, FeedsControllerTest, NodeDeletedListenerTest, FeatureSwitchTest, ProviderTest, ActivityFlowTest, the lifecycle listener and CreatorAccessCheck tests, the Downloader sign-in redirect test, and a sixth-redirect case.
- **Live validation (T121)**: not possible in this environment.
