# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-link-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (feeds-api.md, trigger.md), quickstart.md

**Tests**: Included. The template marks tests optional, but AGENTS.md requires unit and integration tests for every logic change and the plan's Testing section lists them. Each story writes its tests before the code they cover, and those tests must fail until the implementation exists.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks carry no story label.
- Paths are relative to the repository root. The app lives in `apps/files_feeds/`.
- Field citations use the form `(data-model.md: `Entity.field`)`. The canonical constraint is in data-model.md; the task does not restate it.
- Every new PHP and TypeScript file starts with the SPDX header from AGENTS.md (`AGPL-3.0-or-later`). Every new PHP file is followed by `build/autoloaderchecker.sh`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the `files_feeds` app skeleton, following the bundled-app layout in plan.md.

- [ ] T001 Create the app manifest `apps/files_feeds/appinfo/info.xml` with app ID `files_feeds`, namespace `OCA\FilesFeeds`, the Nextcloud 36 version range, the `files` dependency, and the admin section and background job entries (the job classes are added in later phases)
- [ ] T002 [P] Create `apps/files_feeds/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()` methods that later phases fill in
- [ ] T003 [P] Create `apps/files_feeds/package.json` and register the entry points `apps/files_feeds/src/init.ts` and `apps/files_feeds/src/admin.ts` in the repository's Vite setup, as existing bundled apps do (for example `apps/files_reminders`)
- [ ] T004 [P] Create the app icons `apps/files_feeds/img/app.svg` and `apps/files_feeds/img/app-dark.svg`
- [ ] T005 [P] Create `apps/files_feeds/tests/Unit/` and `apps/files_feeds/tests/Integration/` with the PHPUnit configuration used by the existing bundled apps' tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, settings, and the services every story uses (address rule, fetcher, naming, access, credentials, audit and activity publishing). No user story starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create the migration `apps/files_feeds/lib/Migration/Version1000Date20261224000000.php` that creates `files_feeds`, `files_feeds_runs` and `files_feeds_usage` with the types, lengths, nullability, defaults and indexes of data-model.md. The unique index on `identifier` and the indexes on `folder_id`, `file_id`, `next_run_at` and `creator_uid` are part of this task. Cite: (data-model.md: `Feed.identifier`), (data-model.md: `Feed.name`), (data-model.md: `Feed.folder_id`), (data-model.md: `Feed.file_id`), (data-model.md: `Feed.file_name`), (data-model.md: `Feed.source_url`), (data-model.md: `Feed.source_host`), (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed.schedule_type`), (data-model.md: `Feed.schedule_time`), (data-model.md: `Feed.schedule_weekday`), (data-model.md: `Feed.next_run_at`), (data-model.md: `Feed.paused`), (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.owner_uid`), (data-model.md: `Feed.consecutive_failures`), (data-model.md: `Feed.content_hash`), (data-model.md: `Feed.last_run_at`), (data-model.md: `Feed.last_run_result`), (data-model.md: `Feed.last_run_bytes`), (data-model.md: `Feed.run_state`), (data-model.md: `Feed.run_pending`), (data-model.md: `Feed.address_checked_at`), (data-model.md: `Feed run.feed_id`), (data-model.md: `Feed run.started_at`), (data-model.md: `Feed run.finished_at`), (data-model.md: `Feed run.trigger`), (data-model.md: `Feed run.trigger_caller`), (data-model.md: `Feed run.trigger_name_override`), (data-model.md: `Feed run.trigger_address_override`), (data-model.md: `Feed run.address`), (data-model.md: `Feed run.result`), (data-model.md: `Feed run.failure_reason`), (data-model.md: `Feed run.bytes`), (data-model.md: `Feed run.content_changed`), (data-model.md: `Daily allowance usage.user_id`), (data-model.md: `Daily allowance usage.usage_date`), (data-model.md: `Daily allowance usage.bytes`). Run `build/autoloaderchecker.sh` after adding the file
- [ ] T007 [P] Create the entity and mapper `apps/files_feeds/lib/Db/Feed.php` and `apps/files_feeds/lib/Db/FeedMapper.php` for the `files_feeds` table. The mapper finds a feed by ID, by `identifier`, by `file_id`, and lists the feeds of a folder excluding `schedule_type` `once`. Cite: (data-model.md: `Feed.identifier`), (data-model.md: `Feed.schedule_type`), (data-model.md: `Feed.run_state`), (data-model.md: `Feed.sign_in_type`)
- [ ] T008 [P] Create the entity and mapper `apps/files_feeds/lib/Db/FeedRun.php` and `apps/files_feeds/lib/Db/FeedRunMapper.php` for the `files_feeds_runs` table, with a method to list the most recent runs of one feed. Cite: (data-model.md: `Feed run.trigger`), (data-model.md: `Feed run.result`), (data-model.md: `Feed run.feed_id`)
- [ ] T009 [P] Create the entity and mapper `apps/files_feeds/lib/Db/DailyUsage.php` and `apps/files_feeds/lib/Db/DailyUsageMapper.php` for `files_feeds_usage`. `addBytes(userId, date, bytes)` runs a single `UPDATE ... SET bytes = bytes + ?` and inserts the row when it is missing. Cite: (data-model.md: `Daily allowance usage.user_id`), (data-model.md: `Daily allowance usage.usage_date`), (data-model.md: `Daily allowance usage.bytes`)
- [ ] T010 [P] Write `apps/files_feeds/tests/Unit/Model/SignInTest.php`: password requires user and secret, token requires only the secret, none carries no values, unknown types are rejected. These tests must fail before T011. Cite: (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`)
- [ ] T011 [P] Create the value object `apps/files_feeds/lib/Model/SignIn.php` with the types none, password and token, and validation that makes T010 pass. Cite: (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`)
- [ ] T012 [P] Write `apps/files_feeds/tests/Unit/Settings/FeedsConfigTest.php`: the defaults (both switches on, 2 GB, 10 GB, 3600 s, empty hosts list), range rejection for file size (1 MB to 50 GB) and minimum interval (3600 to 604800 s), and that a daily allowance of 0 is accepted as unlimited. Cite: (data-model.md: `Admin settings.max_file_size`), (data-model.md: `Admin settings.min_interval_seconds`), (data-model.md: `Admin settings.daily_allowance`)
- [ ] T013 [P] Create `apps/files_feeds/lib/Settings/FeedsConfig.php` that reads and writes the `IAppConfig` keys with defaults and range checks, to make T012 pass. Cite: (data-model.md: `Admin settings.enabled_add_from_link`), (data-model.md: `Admin settings.enabled_feeds`), (data-model.md: `Admin settings.internal_hosts`), (data-model.md: `Admin settings.max_file_size`), (data-model.md: `Admin settings.daily_allowance`), (data-model.md: `Admin settings.min_interval_seconds`)
- [ ] T014 [P] Write `apps/files_feeds/tests/Unit/Service/CredentialServiceTest.php`: encrypted values differ from the plain text, a round trip returns the original, a null value returns null, and the signing secret round-trips. Cite: (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`)
- [ ] T015 [P] Create `apps/files_feeds/lib/Service/CredentialService.php` that encrypts and decrypts sign-in values and signing secrets with `OCP\Security\ICrypto`, to make T014 pass. Cite: (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`)
- [ ] T016 [P] Write `apps/files_feeds/tests/Unit/Service/FileNamerTest.php`: a `Content-Disposition` file name wins over the last path segment, the last path segment is used otherwise, names with path separators or a leading dot are rejected, and a clash produces `name (2).ext` without touching the existing file. Cite: (data-model.md: `Feed.file_name`)
- [ ] T017 [P] Create `apps/files_feeds/lib/Service/FileNamer.php` for suggested names and numbered duplicates, to make T016 pass. Cite: (data-model.md: `Feed.file_name`)
- [ ] T018 [P] Write `apps/files_feeds/tests/Unit/Service/FeedAccessTest.php`: upload permission is read from the folder's current share, a folder that is not a home storage is reported as unsupported for feeds, and a public-share request is denied. Cite: none (access rules are in spec FR-038 to FR-040)
- [ ] T019 [P] Create `apps/files_feeds/lib/Service/FeedAccess.php` with the permission checks used before every action: upload permission on the folder, `OCP\Files\IHomeStorage` for feeds, and the public-share exclusion, to make T018 pass
- [ ] T020 [P] Write `apps/files_feeds/tests/Unit/Service/AuditPublisherTest.php`: the event carries the action and the named fields, and no sign-in value or signing secret appears in the event data. Cite: (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`)
- [ ] T021 [P] Create `apps/files_feeds/lib/Service/AuditPublisher.php` that dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` without secrets, to make T020 pass
- [ ] T022 [P] Write `apps/files_feeds/tests/Unit/Service/ActivityPublisherTest.php`: each event type (link added, feed created, edited, paused, resumed, deleted, file updated by feed) publishes an activity with the actor and feed name, and sign-in changes are recorded as "sign-in changed" with no value
- [ ] T023 [P] Create `apps/files_feeds/lib/Service/ActivityPublisher.php` using `OCP\Activity\IManager`, to make T022 pass
- [ ] T024 Write `apps/files_feeds/tests/Unit/Service/FeedAddressGuardTest.php`: public addresses pass; private, loopback and link-local addresses fail unless the host matches an exact entry or a `*.suffix` entry in the internal hosts list; schemes other than http and https fail; a redirect hop is checked the same way as the original address; the refusal message is "This address can't be reached from Nextcloud". Cite: (data-model.md: `Feed.source_url`), (data-model.md: `Admin settings.internal_hosts`)
- [ ] T025 Create `apps/files_feeds/lib/Service/FeedAddressGuard.php` using `OCP\Security\Ip\IFactory` to classify every resolved address, parsing the internal hosts list from `FeedsConfig`, to make T024 pass. Cite: (data-model.md: `Feed.source_url`), (data-model.md: `Admin settings.internal_hosts`)
- [ ] T026 Write `apps/files_feeds/tests/Unit/Service/FetcherTest.php` with a mocked `OCP\Http\Client\IClientService`: at most five redirects are followed, the guard runs before every hop, the download stops once an unannounced size passes the maximum, sign-in is sent only when the request host equals the saved host, and an empty body is reported as a failure. Cite: (data-model.md: `Feed.source_host`), (data-model.md: `Admin settings.max_file_size`)
- [ ] T027 Create `apps/files_feeds/lib/Service/Fetcher.php` with manual redirect following (`allow_redirects` off, the guard before each hop), `nextcloud.allow_local_address` set per request only after the guard accepts the address, a 30 s connect timeout with no overall timeout, the Nextcloud crawler user agent, and a staging file in `IAppData` so no partial file reaches a folder, to make T026 pass. Cite: (data-model.md: `Feed.source_host`), (data-model.md: `Admin settings.max_file_size`)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Add a file from a link into a folder (Priority: P1) 🎯 MVP

**Goal**: A folder member pastes a public or permitted link in the Files app, Nextcloud fetches the file into the folder in the background, and a notification reports the result.

**Independent Test**: Paste a link to a reachable file into a folder where the user has upload permission. The file appears in the folder under the suggested name, and a notification reports success. Quickstart Scenario 1.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T028 [P] [US1] Write `apps/files_feeds/tests/Unit/Service/AllowanceServiceTest.php`: the estimate is the announced size, or the feed's last downloaded size, or zero for a new feed; an estimate that exceeds the remaining allowance is refused; an allowance of 0 is unlimited; actual bytes are added after the run. Cite: (data-model.md: `Daily allowance usage.bytes`), (data-model.md: `Admin settings.daily_allowance`), (data-model.md: `Feed.last_run_bytes`)
- [ ] T029 [P] [US1] Write `apps/files_feeds/tests/Integration/AddFromLinkTest.php` covering `POST /links/check` and `POST /links`: scheme rejected with 400, unreachable address 422, announced size over the maximum 413 with no download, no upload permission 403, admin switch off refused, and a clashing name saved as `name (2).ext`. Cite: (data-model.md: `Admin settings.enabled_add_from_link`)
- [ ] T030 [P] [US1] Write `apps/files_feeds/tests/Unit/Service/FeedRunnerTest.php` for the create path: a successful one-off addition creates the file with the chosen name, a failed download leaves no file in the folder, and the run is recorded with its result, failure reason and bytes. Cite: (data-model.md: `Feed run.result`), (data-model.md: `Feed run.failure_reason`), (data-model.md: `Feed run.bytes`), (data-model.md: `Feed run.trigger`)
- [ ] T031 [P] [US1] Write `apps/files_feeds/tests/Unit/Notification/NotifierTest.php`: the notifications for addition succeeded, addition failed (with reason) and allowance reached are prepared for the right user. Cite: none

### Implementation for User Story 1

- [ ] T032 [P] [US1] Create `apps/files_feeds/lib/Service/AllowanceService.php` with the estimate, the refusal before a run starts and the counting of actual bytes, to make T028 pass. Cite: (data-model.md: `Daily allowance usage.bytes`), (data-model.md: `Admin settings.daily_allowance`)
- [ ] T033 [US1] Create `apps/files_feeds/lib/Service/LinkService.php`. `check` runs the switch, `FeedAccess` and the guard, then a header-only probe through `Fetcher`, then `FileNamer` and the size check against `Admin settings.max_file_size`, before any download. `add` creates the temporary feed with `schedule_type` `once`, keeps the sign-in in memory only for that request (FR-009), and queues the run. Cite: (data-model.md: `Feed.schedule_type`), (data-model.md: `Admin settings.max_file_size`), (data-model.md: `Admin settings.enabled_add_from_link`)
- [ ] T034 [US1] Create `apps/files_feeds/lib/Service/FeedRunner.php` with the create path: allowance check with the estimate, fetch, write the file into the folder only after the download passes the size and empty-body checks, number the name on a clash, record the run, drop the temporary feed, and notify. Cite: (data-model.md: `Feed run.result`), (data-model.md: `Feed run.bytes`), (data-model.md: `Feed run.content_changed`), (data-model.md: `Feed.file_id`), (data-model.md: `Feed.last_run_result`), (data-model.md: `Feed.last_run_bytes`)
- [ ] T035 [P] [US1] Create `apps/files_feeds/lib/Notification/Notifier.php` implementing `OCP\Notification\INotifier` for addition succeeded, addition failed with reason, and allowance reached, to make T031 pass
- [ ] T036 [US1] Register the notifier in `apps/files_feeds/lib/AppInfo/Application.php` `register()`
- [ ] T037 [P] [US1] Create the background job `apps/files_feeds/lib/BackgroundJob/FeedRun.php` as `OCP\BackgroundJob\QueuedJob` implementing `OCP\BackgroundJob\IParallelAwareJob`, which calls `FeedRunner` for one feed run, and register it in `appinfo/info.xml`
- [ ] T038 [US1] Create `apps/files_feeds/lib/Controller/LinkController.php` with `POST /links/check` and `POST /links`. Each handler runs the permission and switch checks before it calls `LinkService`, and returns the response shapes of contracts/feeds-api.md
- [ ] T039 [US1] Add the OCS routes for `/links/check` and `/links` to `apps/files_feeds/appinfo/routes.php`
- [ ] T040 [P] [US1] Create `apps/files_feeds/src/services/links.ts` with the API client functions for check and add
- [ ] T041 [P] [US1] Create `apps/files_feeds/src/components/AddFromLinkDialog.vue`: paste, check, show the suggested name and allow a change, optional single-use sign-in, and a progress placeholder after confirm
- [ ] T042 [P] [US1] Write `apps/files_feeds/src/components/AddFromLinkDialog.spec.ts` (Vitest): a non-http(s) address is rejected before any request, the chosen name is sent, and a sign-in value is cleared after submit
- [ ] T043 [US1] Create `apps/files_feeds/src/init.ts` with the "Add from link" New menu entry through `addNewFileMenuEntry`, shown only for writable folders and when the admin switch is on, and opening `AddFromLinkDialog.vue`

**Checkpoint**: User Story 1 works on its own. Run quickstart Scenario 1 on a live instance.

---

## Phase 4: User Story 2 - Keep a file in a folder up to date with a feed (Priority: P2)

**Goal**: A feed fetches its source on a schedule, replaces its file in place when the content changes (previous content kept as a version), and leaves the file alone when it does not.

**Independent Test**: Create a feed for a source whose content changes between runs. Trigger two runs. The file's content is updated in place, one version of the old content exists, and a run with unchanged content creates no version. Quickstart Scenario 2.

### Tests for User Story 2 ⚠️

- [ ] T044 [P] [US2] Write `apps/files_feeds/tests/Unit/Model/FeedScheduleTest.php`: hourly, daily at a time, weekly on a weekday and time, and triggered (no next run); weekday outside 1 to 7 is rejected; a schedule below the minimum interval is computed from the minimum; the time zone is the creator's. Cite: (data-model.md: `Feed.schedule_type`), (data-model.md: `Feed.schedule_time`), (data-model.md: `Feed.schedule_weekday`), (data-model.md: `Feed.next_run_at`), (data-model.md: `Admin settings.min_interval_seconds`)
- [ ] T045 [P] [US2] Write `apps/files_feeds/tests/Unit/BackgroundJob/FeedSchedulerTest.php`: due, unpaused, scheduled feeds are queued once; paused, triggered and `once` feeds are skipped; a feed whose claim fails is rescheduled. Cite: (data-model.md: `Feed.next_run_at`), (data-model.md: `Feed.paused`), (data-model.md: `Feed.run_state`)
- [ ] T046 [US2] Extend `apps/files_feeds/tests/Unit/Service/FeedRunnerTest.php` with the update path: identical content creates no version and records `unchanged`, changed content replaces the file in place and records `success`, empty content is recorded as failed and does not replace the file, five consecutive failures pause the feed with reason `failures`, and a lock conflict counts as a failed run. Cite: (data-model.md: `Feed.content_hash`), (data-model.md: `Feed.consecutive_failures`), (data-model.md: `Feed.last_run_result`), (data-model.md: `Feed run.result`), (data-model.md: `Feed run.content_changed`), (data-model.md: `Feed.pause_reason`)
- [ ] T047 [P] [US2] Write `apps/files_feeds/tests/Integration/FeedRunIntegrationTest.php` against a real file in a test user's home: the file keeps its ID, path and share link across a change; the previous content is a version; an unchanged run creates no version; a lock conflict leaves the file unwritten. Cite: (data-model.md: `Feed.file_id`)
- [ ] T048 [P] [US2] Write `apps/files_feeds/tests/Unit/Service/FeedManagerTest.php` for the create path: the caller needs upload permission, the address is checked, the saved sign-in is encrypted, the file name is fixed at creation, and the first run is queued immediately. Cite: (data-model.md: `Feed.file_name`), (data-model.md: `Feed.source_url`), (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.sign_in_type`)
- [ ] T049 [P] [US2] Write `apps/files_feeds/src/components/FeedForm.spec.ts` (Vitest) for the create flow: the schedule options match the API values, the weekday and time are sent only for the weekly and daily schedules, and the saved-sign-in fields are not pre-filled

### Implementation for User Story 2

- [ ] T050 [P] [US2] Create `apps/files_feeds/lib/Model/FeedSchedule.php` with the schedule types, the next-run calculation in the creator's time zone and the minimum interval, to make T044 pass. Cite: (data-model.md: `Feed.schedule_type`), (data-model.md: `Feed.schedule_time`), (data-model.md: `Feed.schedule_weekday`), (data-model.md: `Feed.next_run_at`), (data-model.md: `Admin settings.min_interval_seconds`)
- [ ] T051 [US2] Add the run claim and release to `apps/files_feeds/lib/Db/FeedMapper.php`: a conditional update moves `run_state` from `idle` to `running`, a failed claim sets `run_pending` for trigger requests, and release returns the feed to `idle` and clears the pending flag. Cite: (data-model.md: `Feed.run_state`), (data-model.md: `Feed.run_pending`)
- [ ] T052 [US2] Extend `apps/files_feeds/lib/Service/FeedRunner.php` with the update path: compare the SHA-256 against `content_hash`, replace the file in place with `File::putContent` under an exclusive `ILockingProvider` lock, leave an unchanged file alone, reset or increase `consecutive_failures`, pause at five with reason `failures`, update `last_run_*`, and send the run-failed notification. Cite: (data-model.md: `Feed.content_hash`), (data-model.md: `Feed.consecutive_failures`), (data-model.md: `Feed.last_run_at`), (data-model.md: `Feed.last_run_result`), (data-model.md: `Feed.last_run_bytes`), (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed run.result`), (data-model.md: `Feed run.content_changed`)
- [ ] T053 [P] [US2] Create `apps/files_feeds/lib/BackgroundJob/FeedScheduler.php` as `OCP\BackgroundJob\TimedJob` with a 5-minute interval, which queues `FeedRun` jobs for due feeds, and register it in `appinfo/info.xml`, to make T045 pass. Cite: (data-model.md: `Feed.next_run_at`), (data-model.md: `Feed.paused`)
- [ ] T054 [US2] Extend `apps/files_feeds/lib/Service/FeedManager.php` with the create path: `FeedAccess` check, address check, `CredentialService` encryption, `FileNamer` for the fixed file name, `FeedSchedule` for the first next run, and a queued first run, to make T048 pass. Cite: (data-model.md: `Feed.file_name`), (data-model.md: `Feed.source_url`), (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.schedule_type`), (data-model.md: `Feed.address_checked_at`)
- [ ] T055 [US2] Create `apps/files_feeds/lib/Controller/FeedController.php` with `POST /folders/{folderId}/feeds` returning 201 and the feed object, and `422 interval_below_minimum` with `suggestedSchedule` when an hourly feed is below the minimum. Add the route to `apps/files_feeds/appinfo/routes.php`
- [ ] T056 [P] [US2] Create `apps/files_feeds/src/services/feeds.ts` with the create client function
- [ ] T057 [P] [US2] Create `apps/files_feeds/src/components/FeedForm.vue` for create: name, source address, file name, schedule (every hour, every day at a time, every week on a day and time, when triggered), and sign-in choice (none, password, token)
- [ ] T058 [US2] Connect "Keep this up to date" in `apps/files_feeds/src/components/AddFromLinkDialog.vue` to `FeedForm.vue`, which submits to `POST /folders/{folderId}/feeds`

**Checkpoint**: Feeds update files in place with versions. Run quickstart Scenario 2 on a live instance.

---

## Phase 5: User Story 3 - The whole folder team can look after its feeds (Priority: P2)

**Goal**: Every member with upload permission on a folder can list, edit, pause, resume, run and delete every feed in it. Saved sign-in is kept on edit and never shown.

**Independent Test**: User A creates a feed. User B (upload permission) changes its address, keeps the saved sign-in, runs it and sees the result in the list. Quickstart Scenario 3.

### Tests for User Story 3 ⚠️

- [ ] T059 [P] [US3] Extend `apps/files_feeds/tests/Unit/Service/FeedManagerTest.php` with edit, pause, resume, run and delete: permission is read from the folder's current share and not from the creator; omitted or `keep` sign-in is unchanged; `none` removes it; a changed host without new sign-in removes the saved sign-in; a new address repeats the check; resume makes the resumer the creator; a run on a paused feed is refused with `feed_paused` unless resume is requested; delete keeps the file. Cite: (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.paused`), (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed.source_host`), (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.address_checked_at`)
- [ ] T060 [P] [US3] Write `apps/files_feeds/tests/Unit/Service/FeedPresenterTest.php`: the feed object has `signIn`, `hasSavedSignIn` and `hasSigningSecret` but never `sign_in_user`, `sign_in_secret` or `signing_secret`, and `triggerUrl` is `null` for feeds that are not triggered. Cite: (data-model.md: `Feed.sign_in_user`), (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`)
- [ ] T061 [P] [US3] Write `apps/files_feeds/tests/Unit/Events/NodeDeletedListenerTest.php`: deleting the feed's file deletes the feed; deleting a feed leaves the file in place. Cite: (data-model.md: `Feed.file_id`)
- [ ] T062 [P] [US3] Write `apps/files_feeds/src/components/FeedsTab.spec.ts` (Vitest): the list shows name, source host, schedule, last run, next run and creator; the actions are offered to members with upload permission; no sign-in value is rendered. Cite: none

### Implementation for User Story 3

- [ ] T063 [US3] Extend `apps/files_feeds/lib/Service/FeedManager.php` with edit, pause, resume, run and delete, each starting with `FeedAccess`. Edit repeats the address check on change and applies the sign-in rules of FR-025 and FR-028. Cite: (data-model.md: `Feed.source_host`), (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.paused`), (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.address_checked_at`)
- [ ] T064 [P] [US3] Create `apps/files_feeds/lib/Events/NodeDeletedListener.php` for `OCP\Files\Events\Node\NodeDeletedEvent`, which deletes the feed whose `file_id` was deleted, to make T061 pass. Cite: (data-model.md: `Feed.file_id`)
- [ ] T065 [US3] Create `apps/files_feeds/lib/Service/FeedPresenter.php` that builds the feed object of contracts/feeds-api.md from the entity, to make T060 pass. Cite: (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed.last_run_at`), (data-model.md: `Feed.last_run_result`), (data-model.md: `Feed.last_run_bytes`), (data-model.md: `Feed.paused`), (data-model.md: `Feed.pause_reason`)
- [ ] T066 [US3] Extend `apps/files_feeds/lib/Controller/FeedController.php` with `GET /folders/{folderId}/feeds`, `PUT /feeds/{id}`, `POST /feeds/{id}/pause`, `POST /feeds/{id}/resume`, `POST /feeds/{id}/run` (202, `resume` option) and `DELETE /feeds/{id}` (204). Each handler calls `FeedManager`, which runs the checks. Add the routes to `appinfo/routes.php`
- [ ] T067 [US3] Extend `apps/files_feeds/src/services/feeds.ts` with the list, edit, pause, resume, run and delete client functions
- [ ] T068 [P] [US3] Create `apps/files_feeds/src/components/FeedsTab.vue` with the list and the actions, to make T062 pass
- [ ] T069 [US3] Register the Feeds sidebar tab in `apps/files_feeds/src/init.ts`
- [ ] T070 [US3] Create the edit mode in `apps/files_feeds/src/components/FeedForm.vue`: sign-in fields show "saved" and keep the saved details unless the editor enters new ones or chooses "none"

**Checkpoint**: Team members manage feeds without the creator. Run quickstart Scenario 3 (paused and access parts) on a live instance.

---

## Phase 6: User Story 4 - A build system starts a feed run (Priority: P2)

**Goal**: A build pipeline with no Nextcloud account starts a feed run with one request to the feed's trigger address, optionally with a per-run address and file name, and an optional HMAC signature.

**Independent Test**: Send an unsigned request to a "when triggered" feed's address; the response is 202 and a run starts. Send a body with an address for one run; the saved address is unchanged afterwards. Quickstart Scenario 4.

### Tests for User Story 4 ⚠️

- [ ] T071 [P] [US4] Write `apps/files_feeds/tests/Unit/Service/TriggerServiceTest.php`: a missing or wrong signature is `unauthorised`; an empty body is signed as the empty string; the 31st request in a 60-second window is `rate_limited`; a non-JSON body is `invalid_body`; an address override that fails the guard is `address_not_reachable` and no run is queued; a queued run records `trigger` and the caller address; an override does not change the saved fields. Cite: (data-model.md: `Feed.identifier`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed run.trigger`), (data-model.md: `Feed run.trigger_caller`), (data-model.md: `Feed run.trigger_address_override`), (data-model.md: `Feed run.trigger_name_override`)
- [ ] T072 [P] [US4] Write `apps/files_feeds/tests/Integration/TriggerEndpointTest.php` against the contract of contracts/trigger.md: 202 with `runId`; 401 without a valid signature; 404 identical for unknown and paused feeds; 422 for a refused override; 429 with `Retry-After`; 400 for an invalid body; the global switch off returns 404. Cite: (data-model.md: `Feed.paused`), (data-model.md: `Admin settings.enabled_feeds`)
- [ ] T073 [P] [US4] Extend `apps/files_feeds/tests/Unit/Service/FeedManagerTest.php` with the signing secret: set and replace require at least 32 characters, remove works, and the secret is never in the returned feed. Cite: (data-model.md: `Feed.signing_secret`)

### Implementation for User Story 4

- [ ] T074 [US4] Create `apps/files_feeds/lib/Service/TriggerService.php` in the order of contracts/trigger.md: the feed switch, lookup by `identifier` with the same 404 for unknown and paused, the fixed-window counter in `ICacheFactory` keyed by the identifier (30 per 60 s) before any signature work, `hash_equals` on the HMAC-SHA256 of the raw body, the JSON parse, the guard on any override, then queueing (or `run_pending` when running). Cite: (data-model.md: `Feed.identifier`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed run.trigger`), (data-model.md: `Feed run.trigger_caller`), (data-model.md: `Feed run.trigger_address_override`), (data-model.md: `Feed run.trigger_name_override`)
- [ ] T075 [US4] Extend `apps/files_feeds/lib/Service/FeedRunner.php` for trigger runs: use the per-run address and name for that run only, send saved sign-in only to the saved host (never to the override host), and leave the saved address and name unchanged. Cite: (data-model.md: `Feed.source_url`), (data-model.md: `Feed.file_name`), (data-model.md: `Feed.sign_in_type`), (data-model.md: `Feed run.trigger_name_override`), (data-model.md: `Feed run.address`)
- [ ] T076 [US4] Create `apps/files_feeds/lib/Controller/TriggerController.php` for `POST /trigger/{identifier}` with `#[PublicPage]` and `#[NoCSRFRequired]`, returning the responses of contracts/trigger.md. It never echoes the address, name, secret or sign-in. Add the public route to `apps/files_feeds/appinfo/routes.php`
- [ ] T077 [US4] Extend `apps/files_feeds/lib/Service/FeedManager.php` with `setSigningSecret` (at least 32 characters, encrypted through `CredentialService`) and `removeSigningSecret`, to make T073 pass. Cite: (data-model.md: `Feed.signing_secret`)
- [ ] T078 [US4] Add `PUT /feeds/{id}/signing-secret` and `DELETE /feeds/{id}/signing-secret` to `apps/files_feeds/lib/Controller/FeedController.php` (204 responses), and add the routes to `appinfo/routes.php`
- [ ] T079 [P] [US4] Extend `apps/files_feeds/src/components/FeedForm.vue` with the "Advanced" section: set or replace the signing secret (not shown after saving) and show the trigger address for "when triggered" feeds to all members
- [ ] T080 [P] [US4] Extend `apps/files_feeds/src/components/FeedForm.spec.ts` for the Advanced section: the secret field is cleared after save and the trigger address is shown only for triggered feeds

**Checkpoint**: Build pipelines start runs with one request. Run quickstart Scenario 4 on a live instance.

---

## Phase 7: User Story 5 - Feeds stop when their creator leaves the folder (Priority: P2)

**Goal**: A feed whose creator loses access, is disabled or is deleted stops running on that person's behalf, the folder is told, and any member can resume it and become its creator.

**Independent Test**: Remove the creator's upload permission. The feed is paused, members are notified with the reason, and resuming as another member makes that member the creator. Quickstart Scenario 3 (creator-loss part).

### Tests for User Story 5 ⚠️

- [ ] T081 [P] [US5] Write `apps/files_feeds/tests/Unit/Service/FeedLifecycleServiceTest.php`: losing access pauses with `creator_access_lost`; a disabled creator pauses with `creator_disabled`; a disabled folder owner pauses every feed in the folder with `owner_disabled`; a deleted creator hands feeds in other people's folders to the folder owner and keeps them running; a run is refused when the creator no longer has access at start. Cite: (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.owner_uid`)
- [ ] T082 [P] [US5] Write `apps/files_feeds/tests/Unit/Events/LifecycleListenersTest.php` for the share-deleted, user-changed and user-deleted listeners, each calling the lifecycle service with the correct event data. Cite: none
- [ ] T083 [P] [US5] Write `apps/files_feeds/tests/Integration/FeedLifecycleTest.php`: removing a share pauses the feed and the next run does not start; resuming as another member changes the creator; a deleted creator's feed in another person's folder is handed to the owner. Cite: (data-model.md: `Feed.creator_uid`)

### Implementation for User Story 5

- [ ] T084 [US5] Create `apps/files_feeds/lib/Service/FeedLifecycleService.php` with the pause and handover rules, to make T081 pass. Cite: (data-model.md: `Feed.pause_reason`), (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.owner_uid`), (data-model.md: `Feed.paused`)
- [ ] T085 [P] [US5] Create the listeners `apps/files_feeds/lib/Events/ShareDeletedListener.php`, `UserChangedListener.php` and `UserDeletedListener.php`, to make T082 pass
- [ ] T086 [US5] Register the listeners in `apps/files_feeds/lib/AppInfo/Application.php` `boot()`
- [ ] T087 [US5] Extend `apps/files_feeds/lib/BackgroundJob/FeedScheduler.php` to reconcile every feed's creator and owner access on each run (SC-006), pausing feeds whose creator lost access
- [ ] T088 [US5] Extend `apps/files_feeds/lib/Service/FeedRunner.php` to check the creator's access and enabled account before fetching, and to skip the run when access is gone (FR-048). Cite: (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed run.result`)
- [ ] T089 [US5] Extend `apps/files_feeds/lib/Notification/Notifier.php` with the feed-paused notification (reason included), sent to the creator, the folder owner and all folder members for FR-043 and FR-044, and the run-failed notification to the creator if not already sent
- [ ] T090 [US5] Extend `apps/files_feeds/lib/Service/FeedManager.php` `resume` to make the resumer the creator, and to start a run at once when the pause reason was `creator_access_lost`, `creator_disabled` or `failures`. Cite: (data-model.md: `Feed.creator_uid`), (data-model.md: `Feed.pause_reason`)

**Checkpoint**: Feeds never run for a creator who has lost access. Run quickstart Scenario 3 (creator-loss part) on a live instance.

---

## Phase 8: User Story 6 - Administrators control the feature (Priority: P3)

**Goal**: An administrator can switch the feature and feeds off, set the internal hosts list, the maximum file size, the daily allowance and the minimum interval, and every change is in the admin audit log.

**Independent Test**: Change each setting on the administration page; the new value applies to the next addition, feed save or run, and the audit log shows the old and new values. Quickstart Scenario 5.

### Tests for User Story 6 ⚠️

- [ ] T091 [P] [US6] Write `apps/files_feeds/tests/Unit/Controller/AdminControllerTest.php`: out-of-range values are rejected, each saved change dispatches one audit event with the setting name, old value and new value, and a 0 daily allowance is accepted. Cite: (data-model.md: `Admin settings.max_file_size`), (data-model.md: `Admin settings.daily_allowance`), (data-model.md: `Admin settings.min_interval_seconds`), (data-model.md: `Admin settings.internal_hosts`)
- [ ] T092 [P] [US6] Write `apps/files_feeds/tests/Integration/AdminSwitchTest.php`: with "Allow add from link" off, both link and feed endpoints return 403; with "Allow feeds" off, links work, feed creation is refused and runs do not start; an hourly feed below the minimum interval returns 422 with `suggestedSchedule`. Cite: (data-model.md: `Admin settings.enabled_add_from_link`), (data-model.md: `Admin settings.enabled_feeds`), (data-model.md: `Admin settings.min_interval_seconds`)

### Implementation for User Story 6

- [ ] T093 [US6] Create `apps/files_feeds/lib/Controller/AdminController.php` for reading and writing the settings through `FeedsConfig`, validated against the ranges, with `AuditPublisher` events for each changed value, to make T091 pass. Cite: (data-model.md: `Admin settings.enabled_add_from_link`), (data-model.md: `Admin settings.enabled_feeds`), (data-model.md: `Admin settings.internal_hosts`), (data-model.md: `Admin settings.max_file_size`), (data-model.md: `Admin settings.daily_allowance`), (data-model.md: `Admin settings.min_interval_seconds`)
- [ ] T094 [P] [US6] Create the admin section `apps/files_feeds/lib/AdminSection/Section.php` (`IIconSection`) and `apps/files_feeds/lib/AdminSection/Settings.php` (`ISettings`), and register them in `appinfo/info.xml`
- [ ] T095 [P] [US6] Create `apps/files_feeds/src/components/AdminSettings.vue` with the switches, the internal hosts list (one host or `*.domain` per line), the maximum file size, the daily allowance and the minimum interval, and `apps/files_feeds/src/admin.ts` as its entry point
- [ ] T096 [US6] Enforce the feeds switch (`enabled_feeds`) in `FeedManager`, `FeedController`, `FeedRunner` and `TriggerService`, so a switched-off feature starts no run. Cite: (data-model.md: `Admin settings.enabled_feeds`)
- [ ] T097 [US6] Return `422 interval_below_minimum` with `suggestedSchedule` from `FeedManager` create and edit when an hourly schedule is below `Admin settings.min_interval_seconds`, and cover the case in `apps/files_feeds/tests/Unit/Service/FeedManagerTest.php`. Cite: (data-model.md: `Admin settings.min_interval_seconds`), (data-model.md: `Feed.schedule_type`)
- [ ] T098 [US6] Enforce the admin switch for links (`enabled_add_from_link`) and the maximum size in `LinkService` before the first request for any link

**Checkpoint**: Administrators control the feature and every change is audited. Run quickstart Scenario 5 on a live instance.

---

## Phase 9: User Story 7 - Everything is visible afterwards (Priority: P3)

**Goal**: Folder members see additions, feed changes and feed runs in the folder's activity stream. Administrators see feed actions and each run in the audit log, with no secrets in either.

**Independent Test**: Perform one addition, one feed creation, one edit, one run and one pause. Each appears in the activity stream and in the audit log with the correct actor. Quickstart Scenario 6.

### Tests for User Story 7 ⚠️

- [ ] T099 [P] [US7] Write `apps/files_feeds/tests/Unit/Activity/ProviderTest.php`: the text for link added, feed created, edited, paused, resumed, deleted and file updated by feed names the actor, the feed and its creator; sign-in changes render as "sign-in changed" with no value. Cite: (data-model.md: `Feed.creator_uid`)
- [ ] T100 [P] [US7] Write `apps/files_feeds/tests/Integration/AuditActivityTest.php`: after one addition, create, edit, run and pause, each activity and audit entry exists with the right actor and trigger caller, and no entry contains a sign-in value or a signing secret (SC-008). Cite: (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed run.trigger_caller`)

### Implementation for User Story 7

- [ ] T101 [P] [US7] Create `apps/files_feeds/lib/Activity/Provider.php` (`IProvider`) and `apps/files_feeds/lib/Activity/Setting.php` (`ISetting`), register them in `apps/files_feeds/lib/AppInfo/Application.php`, and make T099 pass
- [ ] T102 [US7] Publish activity from `LinkService` (link added), `FeedManager` (created, edited, paused, resumed, deleted) and `FeedRunner` (file updated by feed, naming the feed and its creator), through `ActivityPublisher`
- [ ] T103 [US7] Publish audit events from `FeedManager` (created, edited with the changed field names, sign-in changed with no value, paused, resumed, deleted) and from `FeedRunner` and `TriggerService` (each run with feed identifier, address, bytes, result, trigger and trigger caller), through `AuditPublisher`. Cite: (data-model.md: `Feed run.address`), (data-model.md: `Feed run.bytes`), (data-model.md: `Feed run.result`), (data-model.md: `Feed run.trigger`), (data-model.md: `Feed run.trigger_caller`)

**Checkpoint**: Activity and audit are complete. Run quickstart Scenario 6 on a live instance.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, translations, security checks, and validation on live instances.

- [ ] T104 Write `apps/files_feeds/tests/Unit/BackgroundJob/FeedPrunerTest.php`: runs older than 90 days and usage rows from earlier days are removed; newer rows are kept. Cite: (data-model.md: `Daily allowance usage.usage_date`)
- [ ] T105 Create `apps/files_feeds/lib/BackgroundJob/FeedPruner.php` as a daily `TimedJob` that deletes runs older than 90 days and usage rows before the current day, to make T104 pass, and register it in `appinfo/info.xml`. The 90-day retention is the plan's decision (plan.md, Decisions 8). Cite: (data-model.md: `Feed run.started_at`), (data-model.md: `Daily allowance usage.usage_date`)
- [ ] T106 [P] Wrap every new user-visible string in `t()` in `apps/files_feeds/src/` and in `IL10N` in the PHP code, and generate the files under `apps/files_feeds/l10n/`
- [ ] T107 Run `build/autoloaderchecker.sh` for each new PHP file and update `apps/files_feeds/composer/` as the script reports
- [ ] T108 [P] Confirm no secret reaches a response, log or event: search the app's PHP and TypeScript for `sign_in_secret`, `sign_in_user`, `signing_secret` and the password and token fields in response, logging and event code, and fix any hit. Cite: (data-model.md: `Feed.sign_in_secret`), (data-model.md: `Feed.signing_secret`), (data-model.md: `Feed.sign_in_user`)
- [ ] T109 Run the automated tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_feeds`, and the Vitest suite for `apps/files_feeds/src`. Fix every failure
- [ ] T110 Run the scenarios in `specs/001-add-link-folder-feeds/quickstart.md` (Scenarios 1 to 6) on a live instance on SQLite and on PostgreSQL, and record the results. The contributor must also run them; the results here support that testing and do not replace it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phase 3 to 9)**: depend on Foundational. US1 is the MVP. US2 builds on US1's `FeedRunner` create path and `FeedRun` job. US3 and US4 build on US2's `FeedManager` and `FeedController`. US5 builds on US3's access handling and pause. US6 can start after Foundational and is integrated with US1 to US4 through its switches. US7 comes last because it wires activity and audit into the other stories.
- **Polish (final phase)**: depends on all wanted stories

### Within Each User Story

- Tests are written first and must fail before the implementation they cover
- Models and mappers before services; services before controllers; controllers before the frontend that calls them
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002 to T005
- Foundational: T007 to T023 are separate files and can run in parallel; T024 to T027 run in sequence because the fetcher depends on the guard
- US1 to US7: tests marked [P] run in parallel; frontend tasks in one story run in parallel with backend tasks of the same story once the API contract is fixed

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart Scenario 1 on a live instance
5. Demo if ready

### Incremental Delivery

Follow the PR split in plan.md (Recommended PR split):
1. Setup, Foundational (address rule, fetcher, naming, unit tests) and US1: "Add from link" (plan PRs 1 and 2)
2. US2, US3, US5: feeds core and team management (plan PR 3)
3. US4: trigger endpoint (plan PR 4)
4. US6, US7 and the polish that belongs to them: admin settings and audit (plan PR 5)

Each PR needs its own AI disclosure and an `Assisted-by` trailer on each commit (AGENTS.md). Open a ticket for discussion before implementation starts, as plan.md recommends.

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- Story labels map each task to its user story for traceability
- Decisions taken without a reviewer, recorded here so they can be changed:
  1. Tests are included in every story, following AGENTS.md, though the template marks them optional.
  2. The one-off "Add from link" is offered in team folders and external mounts when the folder accepts uploads (spec Assumptions). The plan's research.md §11 limits the New menu entry to home storage; the spec and contracts/feeds-api.md take precedence, so T043 uses the upload-permission rule and FeedAccess (T019) gates feeds only.
  3. Migration name: `Version1000Date20261224000000` (the first migration of a new app).
  4. Added links and "Run now" runs: a one-off addition uses trigger `manual`, since a user starts it.
  5. An unchanged run records `last_run_result` as `success` (the enum in data-model.md has no `unchanged` value); its run row records `result` `unchanged`.
  6. An allowance refusal is recorded as a run with result `skipped` and the notification in T035.
  7. The status fields use the contract names (`hasSavedSignIn`, `hasSigningSecret`), not the names in research.md §3.
  8. The signing secret minimum of 32 characters comes from contracts/feeds-api.md and narrows the field; it is not in data-model.md.
  9. Trigger requests check the rate limit before the signature, as contracts/trigger.md orders them.
  10. Smart Picker, reference widgets and public share pages get no tasks, as plan.md and research.md §11 decide. Public share visitors are refused by FeedAccess (T019). Contributor confirmation is still needed (plan.md, Open items).
- Commit after each task or logical group, with the `Assisted-by` trailer and no `Signed-off-by` (added by the contributor with `git commit -s`)
- Avoid: vague tasks, same-file conflicts without sequencing, and cross-story dependencies that break independence
