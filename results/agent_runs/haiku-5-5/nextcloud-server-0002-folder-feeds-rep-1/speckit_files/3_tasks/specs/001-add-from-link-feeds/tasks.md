# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit tests for every logic change and a regression-style test that fails without the logic, and plan.md (Testing, Constitution Check) names the PHPUnit and Vitest files. Test tasks are listed before the implementation they cover in each phase. Where a test task is marked "extend", it adds cases to a file created by an earlier task.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P2) so each story can be implemented, tested and delivered on its own.

**Citations**: Constrained fields are cited as `data-model.md` → `Entity.field` (or the admin settings table key). The constraint itself is not restated.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, from spec.md. Setup, Foundational and Polish tasks have no story label
- All paths are relative to the repository root. The app root is `apps/files_feeds/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton and register it as enabled by default

- [ ] T001 Create `apps/files_feeds/appinfo/info.xml` with id `files_feeds`, min and max version 36, background-jobs and settings sections, following `apps/files_reminders/appinfo/info.xml`
- [ ] T002 [P] Create `apps/files_feeds/lib/AppInfo/Application.php` as an `IBootstrap` implementation with empty `register()` and `boot()` bodies; registrations are added in later phases
- [ ] T003 [P] Add `files_feeds` to the `shippedApps` list and to the default-enabled list in `core/shipped.json` (FR-065)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database layer, address rules, admin settings, transfer budget and notifications. Every user story uses these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 [P] Create entity `apps/files_feeds/lib/Db/Feed.php` with every column of `data-model.md` → `Feed` (including `Feed.source_url`, `Feed.network_class`, `Feed.file_name`, `Feed.schedule_type`, `Feed.run_state`, `Feed.pending_run`, `Feed.auth_type`, `Feed.trigger_token`, `Feed.consecutive_failures`, `Feed.next_run_at`, `Feed.paused`)
- [ ] T005 [P] Create `apps/files_feeds/lib/Db/FeedMapper.php` with `findDue()` (filtered by `Feed.paused`, `Feed.run_state`, `Feed.next_run_at` in batches), `findByFolder()`, `findByTriggerToken()` (`Feed.trigger_token`), and a conditional-update method `claimRun()` that moves `Feed.run_state` from `idle` to `queued` or sets `Feed.pending_run` when busy (research D4)
- [ ] T006 [P] Create entity `apps/files_feeds/lib/Db/Run.php` and mapper `apps/files_feeds/lib/Db/RunMapper.php` for `data-model.md` → `Run`, including `Run.feed_id` (nullable), `Run.started_by`, `Run.caller_ip`, `Run.source`, `Run.result`, `Run.reason`, `Run.bytes`
- [ ] T007 [P] Create entity `apps/files_feeds/lib/Db/Usage.php` and mapper `apps/files_feeds/lib/Db/UsageMapper.php` for `data-model.md` → `Transfer Usage`, with an atomic increment method (create the row if missing, then add to `Usage.bytes`)
- [ ] T008 Create migration `apps/files_feeds/lib/Migration/Version1000Date20261224120000.php` creating `oc_files_feeds_feeds`, `oc_files_feeds_runs` and `oc_files_feeds_usage` with the columns, indexes and primary key in `data-model.md` (Feed indexes, Run indexes, Transfer Usage primary key `(user_id, day)`)
- [ ] T009 [P] Create exceptions in `apps/files_feeds/lib/Exception/`: `AddressRejectedException.php`, `BudgetExceededException.php`, `FileLockedException.php`, `FeedNotFoundException.php`, `InvalidInputException.php`
- [ ] T010 [P] Write `apps/files_feeds/tests/Unit/Service/AddressGuardTest.php`: scheme must be http or https (`Feed.source_url`), userinfo refused, public host accepted, private host refused unless it matches `internal_hosts` by exact name or domain suffix, refusal message "This address can't be reached from Nextcloud", `redact()` keeps scheme, host and path only (research D13)
- [ ] T011 Implement `apps/files_feeds/lib/Service/AddressGuard.php`: parse URL, resolve A and AAAA with `dns_get_record`, classify with `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier`, return the result as `network_class` (`data-model.md` → `Feed.network_class`) plus the resolved IPs for pinning, and provide `redact()`. Read `internal_hosts` (`data-model.md` → Internal Hosts List and limits) from `AdminSettings`
- [ ] T012 [P] Write `apps/files_feeds/tests/Unit/Service/AdminSettingsTest.php`: each key in `data-model.md` → Internal Hosts List and limits is read with its default and refused with the allowed range when outside it (`max_file_size`, `min_interval`, `daily_budget`), boolean switches `link_enabled` and `feeds_enabled` default to true
- [ ] T013 Implement `apps/files_feeds/lib/Service/AdminSettings.php` on `IAppConfig` with typed getters and range-checked setters for the six keys in `data-model.md` → Internal Hosts List and limits. Audit events are added in US6
- [ ] T014 [P] Write `apps/files_feeds/tests/Unit/Service/BudgetServiceTest.php`: check uses `data-model.md` → `Transfer Usage.bytes` plus the expected size against `daily_budget` (`data-model.md` → Internal Hosts List and limits; 0 means unlimited), the charge is atomic per `Transfer Usage.user_id` and `Transfer Usage.day`, and rows older than seven days are removed
- [ ] T015 Implement `apps/files_feeds/lib/Service/BudgetService.php` with `canFit()`, `charge()` (uses `UsageMapper`) and `purgeOlderThan()`
- [ ] T016 [P] Write `apps/files_feeds/tests/Unit/Notification/NotifierTest.php`: each of the six subjects (`link_added_ok`, `link_added_failed`, `feed_run_failed`, `feed_paused`, `budget_reached`, `creator_lost_access`) renders its own text and parameters and rejects unknown subjects
- [ ] T017 Implement `apps/files_feeds/lib/Notification/Notifier.php` (`INotifier`) for the six subjects in FR-062
- [ ] T018 [P] Create `apps/files_feeds/lib/Activity/Provider.php` and `apps/files_feeds/lib/Activity/Setting.php` for folder activity types `link_added`, `feed_created`, `feed_edited`, `feed_paused`, `feed_resumed`, `feed_deleted`, `file_updated_by_feed` (FR-060)
- [ ] T019 Register the notifier, activity provider and activity setting in `apps/files_feeds/lib/AppInfo/Application.php`

**Checkpoint**: Foundation ready. Address rules, settings, budget, notifications and the database layer exist, so user stories can start.

---

## Phase 3: User Story 1 - Add a file from a link into a folder (Priority: P1) 🎯 MVP

**Goal**: From the New menu, paste an http or https link and Nextcloud downloads the file into the folder in the background, then notifies the user.

**Independent Test**: Paste a public https file address into a folder where the user has Upload permission. The file appears under the suggested name and the user gets a ready notification (quickstart.md section 4).

### Tests for User Story 1

- [ ] T020 [P] [US1] Write `apps/files_feeds/tests/Unit/Service/FileNameSuggesterTest.php`: `filename*` and `filename` from Content-Disposition, fallback to the decoded last path segment, separators removed, empty result falls back to a default name, `name (2).ext` when the name exists (`Feed.file_name`)
- [ ] T021 [P] [US1] Write `apps/files_feeds/tests/Unit/Service/DownloaderTest.php`: refused before transfer when Content-Length exceeds `max_file_size` (`data-model.md` → Internal Hosts List and limits), stream stops past the cap when no length is announced and the temp file is removed, connect timeout 30 s and overall timeout 0, every redirect hop passes `AddressGuard`, at most five hops, pinned addresses passed as `CURLOPT_RESOLVE`, proxy settings applied, no partial file on failure
- [ ] T022 [P] [US1] Write `apps/files_feeds/tests/Unit/Service/RunServiceTest.php` (link cases; later stories extend it): one-off link outcomes: refused address gives `failed` with reason "address refused", oversize gives `failed` with reason "size limit exceeded", interrupted download leaves nothing in the folder, success writes with suffix and records `Run.result` `updated`, `Run.started_by` `link`, `Run.bytes`, and charges `Transfer Usage` for the user who added the link
- [ ] T023 [P] [US1] Write `apps/files_feeds/tests/Unit/Controller/FeedsControllerLinkTest.php`: `POST /links/check` returns `scheme_not_allowed` without any request, `address_refused` with the message, 403 before any check when the caller lacks `Permission.CREATE`, 503 when `link_enabled` is false, `POST /links` returns 202 with a run id, 400 with error code for refused input

### Implementation for User Story 1

- [ ] T024 [P] [US1] Implement `apps/files_feeds/lib/Service/FileNameSuggester.php` (Content-Disposition parse, last path segment, separator removal, `Folder::getNonExistingName()` for the numeric suffix; `Feed.file_name` is non-empty and has no path separators)
- [ ] T025 [US1] Implement `apps/files_feeds/lib/Service/Downloader.php`: stream with a byte counter into an `ITempManager` file, size cap from `max_file_size`, redirect handling through `AddressGuard`, `nextcloud.allow_local_address` set so only the app's check runs, `CURLOPT_RESOLVE` pinning, connect timeout 30 s, proxy from `IClientService`
- [ ] T026 [US1] Implement `apps/files_feeds/lib/Service/RunService.php` for one-off links: budget check, download, write with `Folder::getNonExistingName()`, `Run` row with `Run.result`, `Run.reason`, `Run.bytes`, `Run.source` (redacted), `Run.started_by` `link`; notify `link_added_ok` or `link_added_failed`; emit `link_added` activity; permission check again before the write
- [ ] T027 [US1] Implement `apps/files_feeds/lib/BackgroundJob/RunFeedJob.php` as a `QueuedJob` that accepts a one-off link payload (folder id, url, file name, creator uid, run id) and calls `RunService`
- [ ] T028 [US1] Implement `apps/files_feeds/lib/Controller/FeedsController.php` actions `checkLink()` (`POST /links/check`) and `addLink()` (`POST /links`): resolve folder through the user folder, check `Permission.CREATE` first, check `link_enabled`, validate `Feed.source_url` through `AddressGuard`, queue `RunFeedJob`, return 202 or the error body from `contracts/feeds-api.md`
- [ ] T029 [US1] Create `apps/files_feeds/appinfo/routes.php` with the OCS routes `POST /api/v1/links/check` and `POST /api/v1/links` (session-authenticated)
- [ ] T030 [US1] Implement `apps/files_feeds/lib/Listener/LoadAdditionalScriptsListener.php` on `OCA\Files\Event\LoadAdditionalScriptsEvent`, loading the files_feeds script and initial state `link_enabled` and `feeds_enabled`; register it in `apps/files_feeds/lib/AppInfo/Application.php`
- [ ] T031 [US1] Create `apps/files_feeds/src/newMenu/addFromLink.ts`: New-menu entry, enabled only with `Permission.CREATE`, hidden on public shares and when `link_enabled` is false
- [ ] T032 [US1] Create `apps/files_feeds/src/init.ts` calling `addNewFileMenuEntry()` with the entry, and add the `files_feeds` entries to `vite.config.ts`
- [ ] T033 [US1] Create `apps/files_feeds/src/components/AddFromLinkDialog.vue`: URL field with debounced live check (`POST /links/check`), suggested file name shown and editable, problem text shown before Add, Add posts to `POST /links` and reports the queued state
- [ ] T034 [P] [US1] Write `apps/files_feeds/src/components/AddFromLinkDialog.spec.ts` (Vitest): scheme error shown without a request, refused address message shown, file name editable, Add disabled while the check fails

**Checkpoint**: User Story 1 works on its own. Links can be added and notifications sent.

---

## Phase 4: User Story 2 - Keep a file in a folder up to date (Priority: P1)

**Goal**: A folder member creates a feed on a schedule. The feed fetches its address on each run, replaces its file in place when the content changed, and leaves the file alone when unchanged.

**Independent Test**: Create an hourly feed for a changing link. After the first run the file exists. After the source changes and the next run, the same file has the new content and the old content is a version (quickstart.md section 5).

### Tests for User Story 2

- [ ] T035 [P] [US2] Write `apps/files_feeds/tests/Unit/Service/ScheduleCalculatorTest.php`: hourly next run, daily and weekly next run at `Feed.schedule_time` in the instance default time zone, weekday 1 to 7 (`Feed.schedule_weekday`), `Feed.next_run_at` never closer than `min_interval` (`data-model.md` → Internal Hosts List and limits) to the last run, trigger feeds have no `Feed.next_run_at`
- [ ] T036 [P] [US2] Write `apps/files_feeds/tests/Unit/Service/CredentialStoreTest.php`: basic credentials stored as encrypted JSON (`Feed.auth_secret`), bearer token stored encrypted, signing secret encrypted (`Feed.signing_secret`), `hasCredentials` true without returning the value, empty secret on edit keeps the stored value, auth type `none` clears it
- [ ] T037 [P] [US2] Write `apps/files_feeds/tests/Unit/Service/FeedServiceTest.php` (create cases; later stories extend it): create stores `Feed.network_class` and `Feed.address_checked_at` from `AddressGuard`, `Feed.file_name` fixed at creation, `Feed.creator_uid` and `Feed.owner_uid_at_creation` set, basic or bearer without a secret refused, `Feed.name` length limit, schedule validation (`Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`), schedule under `min_interval` refused with code `min_interval`, the first run is queued (`Feed.run_state` `queued`), the caller's `Permission.CREATE` is checked before anything else, `feeds_enabled` false refused
- [ ] T038 [P] [US2] Extend `apps/files_feeds/tests/Unit/Service/RunServiceTest.php` with feed-run cases: unchanged `Feed.content_hash` gives `unchanged` with no write and no version, changed content is written with `File::putContent()` on `Feed.file_id` (found by id), first run creates the file and stores `Feed.file_id`, `Feed.last_bytes` and `Feed.last_run_at` updated, `Feed.consecutive_failures` reset on `updated` and `unchanged`, a locked file gives `failed` with reason "file is locked" and no overwrite (FR-051), `Feed.run_state` returns to `idle`, a `Feed.pending_run` causes one more run only
- [ ] T039 [P] [US2] Write `apps/files_feeds/tests/Unit/BackgroundJob/SchedulerJobTest.php`: picks due feeds only (`Feed.paused` false, `Feed.run_state` `idle`, `Feed.next_run_at` not in the future), claims each with `FeedMapper::claimRun()` so one queued job per feed, respects the batch size, skips all work when `feeds_enabled` is false
- [ ] T040 [P] [US2] Write `apps/files_feeds/tests/Unit/Listener/NodeDeletedListenerTest.php`: deleting the file with `Feed.file_id` deletes the feed and creates no file; other nodes are ignored

### Implementation for User Story 2

- [ ] T041 [US2] Implement `apps/files_feeds/lib/Service/ScheduleCalculator.php` (see T035 for the cited fields)
- [ ] T042 [US2] Implement `apps/files_feeds/lib/Service/CredentialStore.php` on `ICrypto` for `Feed.auth_secret` and `Feed.signing_secret`, with the "keep on empty edit" and "none clears" rules
- [ ] T043 [US2] Implement `apps/files_feeds/lib/Service/FeedService.php` create path: check `Permission.CREATE` and `feeds_enabled` first, run `AddressGuard` and store `Feed.network_class` and `Feed.address_checked_at`, set `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.next_run_at` through `ScheduleCalculator`, store credentials through `CredentialStore`, set `Feed.run_state` to `queued` and enqueue `RunFeedJob`, dispatch `feed_created` activity and `CriticalActionPerformedEvent` for the feed created
- [ ] T044 [US2] Extend `apps/files_feeds/lib/Service/RunService.php` for feed runs: compare `Feed.content_hash` (SHA-256 of the temp file), replace with `putContent()` on `Feed.file_id`, first run creates the named file with suffix and stores `Feed.file_id`, lock check and "file is locked" failure, `Feed.last_result`, `Feed.last_bytes`, `Feed.last_run_at`, `Feed.consecutive_failures`, `Feed.run_state` back to `idle` or re-queued when `Feed.pending_run` is set, charge `Transfer Usage` to `Feed.creator_uid`, record `Run.result` and `Run.started_by` (`schedule` or `run_now`), dispatch `file_updated_by_feed` activity and `feed_run_failed` notification on failure, write run audit entry (`Run.feed_id`, redacted address, bytes, result)
- [ ] T045 [US2] Extend `apps/files_feeds/lib/BackgroundJob/RunFeedJob.php` to accept a `feedId` payload and call `RunService` for a feed run
- [ ] T046 [US2] Implement `apps/files_feeds/lib/BackgroundJob/SchedulerJob.php` as a `TimedJob` with a 300 s interval: find due feeds with `FeedMapper::findDue()`, claim each with `claimRun()`, queue `RunFeedJob`; register in `Application.php`
- [ ] T047 [US2] Implement `apps/files_feeds/lib/Listener/NodeDeletedListener.php` on the Files node-deleted event: delete the feed when its `Feed.file_id` node is removed; register in `Application.php`
- [ ] T048 [US2] Implement `apps/files_feeds/lib/Controller/FeedsController.php` action `createFeed()` (`POST /feeds`): check `Permission.CREATE` first, refuse group folders and external mounts when "Keep this up to date" is used (FR-064, 403), validate with `FeedService`, return 201 with the feed object without any credential value
- [ ] T049 [US2] Add the `POST /api/v1/feeds` route to `apps/files_feeds/appinfo/routes.php`
- [ ] T050 [P] [US2] Create `apps/files_feeds/src/components/FeedForm.vue`: name, schedule choice (every hour, every day at a time, every week on a day and time, when triggered), sign-in type (none, basic, bearer), credentials and optional signing secret for trigger feeds
- [ ] T051 [P] [US2] Write `apps/files_feeds/src/components/FeedForm.spec.ts` (Vitest): schedule options offered, weekly needs weekday and time, basic and bearer need a secret on create, the secret field is never pre-filled
- [ ] T052 [US2] Update `apps/files_feeds/src/components/AddFromLinkDialog.vue` with the "Keep this up to date" option that shows `FeedForm.vue`, hides the option for group folders and external mounts (FR-064), and posts to `POST /feeds`
- [ ] T053 [US2] Confirm `AddFromLinkDialog.vue` hides "Keep this up to date" when the user lacks `Permission.CREATE` (FR-026)

**Checkpoint**: User Stories 1 and 2 work. Feeds update their file in place and keep versions.

---

## Phase 5: User Story 3 - The whole team manages the folder's feeds (Priority: P2)

**Goal**: Every folder member sees the folder's feeds and can run, pause, resume, edit and delete them. A feed that fails five times in a row is paused and its creator and folder owner are notified.

**Independent Test**: As a second folder member, open the Feeds tab of a folder created by someone else, change the source address, run it now, and see the result in the list (quickstart.md section 6).

### Tests for User Story 3

- [ ] T054 [P] [US3] Extend `apps/files_feeds/tests/Unit/Service/FeedServiceTest.php` with edit cases: changing `Feed.source_url` re-runs `AddressGuard` and refuses a private host before save, omitted `auth` keeps the stored secret, `auth` type `none` clears it, basic without a new secret refused with 400, the response never contains `auth_secret` or `signing_secret`, the audit entry says "sign-in changed" without the value
- [ ] T055 [P] [US3] Extend `FeedServiceTest.php` with pause, resume and delete cases: pause on a paused feed refused with 409, resume sets `Feed.creator_uid` to the caller and resets `Feed.consecutive_failures`, resume needs `Permission.CREATE` (403), delete requires `Permission.CREATE`, each change writes a folder activity entry and a `CriticalActionPerformedEvent`
- [ ] T056 [P] [US3] Extend `apps/files_feeds/tests/Unit/Service/RunServiceTest.php`: the fifth consecutive failure sets `Feed.paused` and `Feed.pause_reason` "five failed runs", notifies `Feed.creator_uid` and the folder owner, a run request while `Feed.run_state` is `queued` or `running` sets `Feed.pending_run` and queues no second job (FR-018)
- [ ] T057 [P] [US3] Write `apps/files_feeds/tests/Unit/Controller/FeedsControllerTest.php` (feed endpoints): 403 for each mutating endpoint without `Permission.CREATE`, `POST /feeds/{id}/runs` returns 202 `queued` or `pending`, 409 when paused, `GET /folders/{folderId}/feeds` needs read access only

### Implementation for User Story 3

- [ ] T058 [US3] Extend `apps/files_feeds/lib/Service/FeedService.php` with edit (`Feed.source_url`, `Feed.schedule_*`, `Feed.name`, credentials; `Feed.file_name` not accepted), pause (`Feed.paused`, `Feed.pause_reason` "paused by {name}"), resume (creator change, failure reset) and delete, each with its activity and audit entry
- [ ] T059 [US3] Extend `apps/files_feeds/lib/Service/RunService.php` with the five-failure auto-pause (`Feed.consecutive_failures` threshold, `Feed.paused`, `Feed.pause_reason`) and its notifications to `Feed.creator_uid` and the folder owner
- [ ] T060 [US3] Extend `apps/files_feeds/lib/Controller/FeedsController.php` with `listFeeds()` (`GET /folders/{folderId}/feeds`), `editFeed()` (`PATCH /feeds/{feedId}`), `pauseFeed()`, `resumeFeed()`, `runFeed()` (`POST /feeds/{feedId}/runs`), `listRuns()` (`GET /feeds/{feedId}/runs`), `deleteFeed()` (`DELETE /feeds/{feedId}`); each checks `Permission.CREATE` (or read access for list) before the operation
- [ ] T061 [US3] Add the routes for these endpoints to `apps/files_feeds/appinfo/routes.php`
- [ ] T062 [P] [US3] Create `apps/files_feeds/src/components/FeedList.vue`: name, source host, schedule, last run (time, result, size), next run, creator, and actions Run now, Pause or Resume, Edit, Delete
- [ ] T063 [P] [US3] Write `apps/files_feeds/src/components/FeedList.spec.ts` (Vitest): columns rendered from the API shape, paused feeds show their `pauseReason`, Run now shows the pending state
- [ ] T064 [US3] Create `apps/files_feeds/src/sidebar/feedsTab.ts` with `registerSidebarTab()`, enabled only for folders where the user has `Permission.CREATE`, showing `FeedList.vue`; register it in `apps/files_feeds/src/init.ts`
- [ ] T065 [US3] Update `apps/files_feeds/src/components/FeedForm.vue` for edit mode: show "credentials saved" when `hasCredentials`, leave the secret field empty to keep it, never show a stored value

**Checkpoint**: User Stories 1 to 3 work for a whole folder team.

---

## Phase 6: User Story 4 - A build system or instrument triggers a feed (Priority: P2)

**Goal**: A "when triggered" feed can be started by a public POST to its trigger address, with an optional address and file name for that run only, an optional HMAC signature, and a rate limit of 30 per minute.

**Independent Test**: Create a "when triggered" feed, POST to its trigger address without a login, get 202, and see the file updated. Then POST a body with another address and see that run fetch that address while the saved address stays the same (quickstart.md section 7).

### Tests for User Story 4

- [ ] T066 [P] [US4] Write `apps/files_feeds/tests/Unit/Service/SignatureVerifierTest.php`: valid `sha256=` lowercase HMAC-SHA256 over the raw body with `Feed.signing_secret` passes, wrong or missing signature refused, comparison is constant time (`hash_equals`), uppercase hex refused
- [ ] T067 [P] [US4] Write `apps/files_feeds/tests/Unit/Service/TriggerRateLimiterTest.php`: 30 requests allowed in one minute, the 31st refused with seconds left for `Retry-After`, window resets after a minute, unsigned requests count (`Feed.trigger_window_start`, `Feed.trigger_window_count`)
- [ ] T068 [P] [US4] Extend `FeedServiceTest.php` with trigger feed cases: `Feed.trigger_token` is 256-bit from `ISecureRandom` and unique, `Feed.next_run_at` is null, `triggerAddress` is returned, only trigger feeds get a token
- [ ] T069 [P] [US4] Write `apps/files_feeds/tests/Unit/Controller/TriggerControllerTest.php`: check order 404 (missing or paused), 429, 401, 400, 202; empty body uses the saved address and name; `url` override goes through `AddressGuard` and does not change `Feed.source_url`; `fileName` override does not change the saved name; invalid JSON gives `invalid_body`; invalid name gives `invalid_file_name`; `Run.started_by` `trigger` with `Run.caller_ip`; no session or CSRF check
- [ ] T070 [P] [US4] Extend `RunServiceTest.php` with credential host binding (research D8): credentials sent only when the request host equals the host of `Feed.source_url`; trigger override on another host and redirects to another host carry no credentials

### Implementation for User Story 4

- [ ] T071 [US4] Implement `apps/files_feeds/lib/Service/SignatureVerifier.php` with `hash_hmac('sha256', ...)` over the raw body and `hash_equals`
- [ ] T072 [US4] Implement `apps/files_feeds/lib/Service/TriggerRateLimiter.php` as a conditional update of `Feed.trigger_window_start` and `Feed.trigger_window_count`, one-minute fixed window
- [ ] T073 [US4] Extend `FeedService.php` for trigger feeds: generate `Feed.trigger_token` with `ISecureRandom` (256-bit), store it, return `triggerAddress` only to folder members
- [ ] T074 [US4] Extend `RunService.php` with per-run overrides (`url`, `fileName`) that do not write back to `Feed.source_url` or `Feed.file_name`, and the credential host-binding rule for `Feed.auth_type`
- [ ] T075 [US4] Implement `apps/files_feeds/lib/Controller/TriggerController.php` with `run(string $token)`, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection]` on the 401 path; order: `FeedMapper::findByTriggerToken()` (404), `TriggerRateLimiter` (429 with `Retry-After`), `SignatureVerifier` when `Feed.signing_secret` is set (401), optional JSON body validation (400), `claimRun()` and 202 `queued` or `pending`
- [ ] T076 [US4] Add the public route `POST /trigger/{token}` to `apps/files_feeds/appinfo/routes.php`
- [ ] T077 [US4] Show the trigger address with a copy button in `apps/files_feeds/src/components/FeedList.vue` and `FeedForm.vue` for trigger feeds, visible to all folder members (FR-025)

**Checkpoint**: User Stories 1 to 4 work. Build pipelines can trigger runs.

---

## Phase 7: User Story 5 - Feeds stop when their person goes (Priority: P2)

**Goal**: A feed runs for its creator only while that creator keeps access. If access is lost, or the account is disabled, the feed is paused and members are told. If the account is deleted, the feed goes to the folder owner.

**Independent Test**: Remove the creator's Upload permission on a shared folder. Within one schedule cycle the feed is paused and other members are notified with the feed name and former creator. A member resumes it and becomes the creator (quickstart.md section 10).

### Tests for User Story 5

- [ ] T078 [P] [US5] Write `apps/files_feeds/tests/Unit/Listener/UserChangedListenerTest.php`: disabling an account pauses that user's feeds with `Feed.pause_reason` "creator account disabled" and notifies folder members (`creator_lost_access`); enabling does nothing
- [ ] T079 [P] [US5] Write `apps/files_feeds/tests/Unit/Listener/UserDeletedListenerTest.php`: feeds of the deleted user in folders owned by someone else get `Feed.creator_uid` set to the folder owner, `Feed.schedule_*` and `Feed.next_run_at` unchanged, `Feed.paused` stays false
- [ ] T080 [P] [US5] Write `apps/files_feeds/tests/Unit/Listener/ShareDeletedListenerTest.php`: removing the creator's share pauses the feed with "creator lost access", and the notification names the feed and the former creator
- [ ] T081 [P] [US5] Extend `SchedulerJobTest.php`: each due feed's creator is checked for Upload permission, a feed whose creator lost access is paused and not queued, the sweep runs the check even without an event (SC-007)
- [ ] T082 [P] [US5] Extend `FeedServiceTest.php`: a member with `Permission.CREATE` resumes a paused feed and becomes `Feed.creator_uid`; the new creator's budget is charged for later runs (FR-048)

### Implementation for User Story 5

- [ ] T083 [US5] Add the shared creator-access check to `apps/files_feeds/lib/Service/FeedService.php` (`checkCreatorAccess()`), reused by the sweep, the share listener and the run path (no second copy)
- [ ] T084 [US5] Implement `apps/files_feeds/lib/Listener/UserChangedListener.php` (account disabled → pause creator feeds, notify members)
- [ ] T085 [US5] Implement `apps/files_feeds/lib/Listener/UserDeletedListener.php` (hand feeds to the folder owner, keep schedule, do not pause)
- [ ] T086 [US5] Implement `apps/files_feeds/lib/Listener/ShareDeletedListener.php` calling `checkCreatorAccess()` for feeds created by the share recipient in that folder
- [ ] T087 [US5] Extend `apps/files_feeds/lib/BackgroundJob/SchedulerJob.php` to call `checkCreatorAccess()` for each due feed before claiming it
- [ ] T088 [US5] Register the three listeners for `UserChangedEvent`, `UserDeletedEvent` and `ShareDeletedEvent` in `apps/files_feeds/lib/AppInfo/Application.php`

**Checkpoint**: User Stories 1 to 5 work. Feeds do not run unattended for a person who lost access.

---

## Phase 8: User Story 6 - Administrators control the feature (Priority: P2)

**Goal**: An administrator switches the feature and feed creation on or off, maintains the internal hosts list, sets size, budget and minimum interval limits, and every change is audited.

**Independent Test**: Turn "Allow feeds" off; creation disappears and feeds stop running. Turn it back on, set a daily budget smaller than a feed's file, and the run is skipped and the creator notified (quickstart.md section 3 and 9).

### Tests for User Story 6

- [ ] T089 [P] [US6] Extend `apps/files_feeds/tests/Unit/Service/AdminSettingsTest.php`: each change dispatches `CriticalActionPerformedEvent` with old and new values, removing a host from `internal_hosts` (`data-model.md` → Internal Hosts List and limits) pauses feeds that use it with `Feed.pause_reason` "internal host removed" and notifies members, raising `min_interval` moves scheduled feeds whose `Feed.next_run_at` is too close to the new minimum, trigger-only feeds are untouched (FR-059)
- [ ] T090 [P] [US6] Write `apps/files_feeds/tests/Unit/Controller/AdminSettingsControllerTest.php`: GET returns the six keys, PUT refuses an out-of-range value with the allowed range and saves nothing (400), non-admin gets 403 before any change

### Implementation for User Story 6

- [ ] T091 [US6] Extend `apps/files_feeds/lib/Service/AdminSettings.php` with audit events per changed key, the internal-host removal pause, and the min-interval move of `Feed.next_run_at`
- [ ] T092 [US6] Implement `apps/files_feeds/lib/Controller/AdminSettingsController.php` with `#[AuthorizedAdminSetting]` for GET and PUT `/admin/settings`
- [ ] T093 [US6] Implement `apps/files_feeds/lib/Settings/Admin.php` (`IDelegatedSettings`), register it in `apps/files_feeds/appinfo/info.xml`, add the admin routes to `apps/files_feeds/appinfo/routes.php`
- [ ] T094 [US6] Create `apps/files_feeds/src/admin/main.ts` and `apps/files_feeds/src/admin/AdminSettings.vue` with the switches, internal hosts textarea (one entry per line), and limits; add its entry to `vite.config.ts`
- [ ] T095 [US6] Enforce the switches: `link_enabled` (`data-model.md` → Internal Hosts List and limits) false hides the New-menu entry everywhere and returns 503 for links; `feeds_enabled` false hides "Keep this up to date" and returns 503 for feed creation; `SchedulerJob` skips all runs while `feeds_enabled` is false. Extend `SchedulerJobTest.php` with that case

**Checkpoint**: All six user stories work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, quality gates and live validation

- [ ] T096 [P] Write `apps/files_feeds/tests/Unit/BackgroundJob/CleanupJobTest.php`: `Transfer Usage` rows older than seven days are removed (`Transfer Usage.day`), `Run` rows older than 30 days are removed (research D12), newer rows are kept
- [ ] T097 Implement `apps/files_feeds/lib/BackgroundJob/CleanupJob.php` as a daily `TimedJob` calling `BudgetService::purgeOlderThan()` and the run cleanup in `RunMapper`; register in `Application.php`
- [ ] T098 Check that all user-visible strings use `IL10N` in PHP and `@nextcloud/l10n` in Vue, and that no new code comment describes the change process (AGENTS.md)
- [ ] T099 Run `build/autoloaderchecker.sh` after the new PHP classes are added (AGENTS.md)
- [ ] T100 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds`, then `pgsql` before merge; run `npm test -- apps/files_feeds`; run the repository's PHP and TypeScript lint and style checks on the app
- [ ] T101 Verify every new file has the AGPL-3.0-or-later SPDX header (AGENTS.md)
- [ ] T102 Validate on a live Nextcloud 36 instance using quickstart.md sections 3 to 13, and record the instance version, database and results for the pull request description (AGENTS.md, Tests)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational. This is the MVP
- **US2 (Phase 4)**: depends on US1 (`Downloader.php`, `RunService.php`, `RunFeedJob.php`, `AddFromLinkDialog.vue`)
- **US3 (Phase 5)**: depends on US2 (feed records, `RunService` feed path)
- **US4 (Phase 6)**: depends on US2 (feed runs); independent of US3 apart from shared `FeedsController.php` and `FeedList.vue` (T077)
- **US5 (Phase 7)**: depends on US3 (resume and creator change) and US2 (scheduler)
- **US6 (Phase 8)**: depends on Foundational (`AdminSettings.php`); its switches (T095) touch code from US1 and US2
- **Polish (Final Phase)**: after all stories

### Within Each Story

- Tests (marked `[P]`) come before the implementation they cover
- Service before controller, controller before route, route before frontend
- Frontend tasks use the API shape in `contracts/feeds-api.md` and `contracts/trigger-api.md`

### Parallel Opportunities

- Phase 2: T004, T005, T006, T007 (entities and mappers) and T009 in parallel; T010 and T012 and T014 and T016 (tests) in parallel
- US1: T020, T021, T022, T023 (tests) in parallel; T024 with T025; T033 with T034
- US2: T035 to T040 (tests) in parallel; T050 and T051 in parallel
- US3: T054 to T057 (tests) in parallel; T062 and T063 in parallel
- US4: T066 to T070 (tests) in parallel
- US5: T078 to T082 (tests) in parallel
- Different stories can run in parallel once their dependencies are merged, for example US4 and US5 after US3, or US6 after Foundational

---

## Parallel Example: User Story 2

```bash
# Tests for US2 together (different files):
Task: "T035 ScheduleCalculatorTest.php"
Task: "T036 CredentialStoreTest.php"
Task: "T037 FeedServiceCreateTest.php"
Task: "T039 SchedulerJobTest.php"
Task: "T040 NodeDeletedListenerTest.php"

# Frontend for US2 together:
Task: "T050 FeedForm.vue"
Task: "T051 FeedForm.spec.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1 and 2 (Setup and Foundational)
2. Phase 3 (US1): add a file from a link, with notifications
3. Stop and validate with quickstart.md section 4

### Incremental Delivery

1. US1 → MVP: one-off links
2. US2 → scheduled feeds that update in place (the second P1 story)
3. US3 and US4 → team management and trigger endpoint
4. US5 and US6 → lifecycle and admin controls
5. Polish → retention, quality gates, live validation before the pull request

### Scope Notes

- Out of scope for release 36 (spec Assumptions): archive unpacking, dated-file retention, a feed badge in the file list, listing subfolder feeds on the parent
- Open points in plan.md (folder owner disabled or deleted, run retention of 30 days, address redaction, trigger rate limit counting unsigned requests, proxy residual risk, sign-in host binding, and the stored-check reuse) are implemented as planned and remain for reviewer confirmation

---

## Completion Summary

- **Total tasks**: 102
- **Per story**: Setup 3 (T001–T003), Foundational 16 (T004–T019), US1 15 (T020–T034), US2 19 (T035–T053), US3 12 (T054–T065), US4 12 (T066–T077), US5 11 (T078–T088), US6 7 (T089–T095), Polish 7 (T096–T102)
- **Story labels**: US1 15, US2 19, US3 12, US4 12, US5 11, US6 7 (tasks with a story label: 76)
- **MVP scope**: Phases 1 to 3 (User Story 1, T001 to T034)
- **Format check**: every task starts with `- [ ]`, has an ID, uses `[P]` only where parallelizable, carries `[USn]` only in story phases, and names a file path or a concrete file-level action
