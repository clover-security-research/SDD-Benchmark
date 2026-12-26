---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and plan.md has a [Testing](plan.md#testing) section.

**Organization**: One phase per user story. User Stories 4 and 5 are both P2; User Story 5 comes first, as plan.md's Delivery section requires, so that no released step runs feeds for someone without access.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md
- `R1`–`R17` are decisions in research.md; `FR-` and `SC-` are requirements in spec.md

## Conventions for every task

- PHP classes go in `apps/files_feeds/lib/` (namespace `OCA\FilesFeeds`), their tests in the mirrored path under `apps/files_feeds/tests/`. Frontend tests are `*.spec.ts` beside the source.
- Field names are written `Entity.field`, where `Feed`, `Run`, `Usage`, `UploadMarker` and `Settings` stand for the sections `files_feeds`, `files_feeds_runs`, `files_feeds_usage`, `files_feeds_uploads` and "Settings" of data-model.md. The constraints there apply and are not repeated here.
- New files need an SPDX header. New PHP files need `bash build/autoloaderchecker.sh`. All user-facing text is translatable.
- Write the tests of a story first and see them fail.
- Commits follow `AGENTS.md`: Conventional Commits, an `Assisted-by` trailer, no `Signed-off-by` from an agent.

---

## Phase 1: Setup

**Purpose**: An empty app that installs, builds and is checked by the repository's tools

- [X] T001 Hand the contributor a short discussion ticket text based on specs/001-folder-feeds/plan.md (summary, PR split, "Points to confirm") and tell them `AGENTS.md` recommends opening it before implementation. Do not post it yourself
- [X] T002 Prepare the environment as in specs/001-folder-feeds/quickstart.md "Setup": `git submodule update --init` (`3rdparty/` is empty in a fresh checkout), PHP 8.3+, `composer install`, `npm ci`. Record any check that cannot be run locally
- [X] T003 Create the app skeleton after the example of `apps/files_reminders`: `apps/files_feeds/appinfo/info.xml` (id `files_feeds`, namespace `FilesFeeds`, same version and Nextcloud 36 range as the other bundled apps, no jobs or settings yet), `apps/files_feeds/lib/AppInfo/Application.php` (an `IBootstrap` with `APP_ID`), `apps/files_feeds/composer/` and `apps/files_feeds/img/{app,app-dark}.svg`
- [X] T004 Register the app next to `files_reminders` in `.gitignore`, `psalm.xml`, `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS` and in `shippedApps` only of `core/shipped.json`. Do not add it to `defaultEnabled` or to `build/integration/features/provisioning-v1.feature` before T118
- [X] T005 Add the Behat suite `files_feeds` with an empty `build/integration/features/bootstrap/FilesFeedsContext.php` and the folder `build/integration/files_feeds_features/` to `build/integration/behat.php` (not listed in plan.md, but suites are declared there) and to `.github/workflows/integration-sqlite.yml`

**Checkpoint**: `php occ app:enable files_feeds` works, and `composer run psalm` and `bash build/autoloaderchecker.sh` pass

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core changes, storage, settings and the checks every story relies on

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Core changes (contracts/core-changes.md)

- [X] T006 [P] Write tests for the `address_check` option in `tests/lib/Http/Client/{DnsPinMiddlewareTest,ClientTest,ClientServiceTest}.php`: called with all addresses before connecting; IP literals in every notation arrive normalised; no DNS answer fails; `allow_local_address`, `allow_local_remote_servers` and `dns_pinning => false` do not disable it; `CURLOPT_RESOLVE` without a proxy, `CURLOPT_CONNECT_TO` with one, direct pinning for `proxyexclude` hosts; unchanged behaviour without the option
- [X] T007 Implement `address_check` in `lib/private/Http/Client/{Client,ClientService,DnsPinMiddleware}.php` as in contracts/core-changes.md §1 and R3. `ClientService` always pushes the middleware and `dns_pinning` is evaluated inside it (depends on T006)
- [X] T008 [P] Replace the path part after `/apps/files_feeds/trigger/` with `***` in the `url` field in `lib/private/Log/LogDetails.php`, with tests in `tests/lib/Log/LogDetailsTest.php` covering URLs with and without `index.php`, a subfolder install, a query string, and unrelated URLs
- [X] T009 [P] Add an internal public `clearCache()` to `lib/private/User/Manager.php` and `lib/private/Group/Manager.php` (the latter through the existing `clearCaches()`), with tests in `tests/lib/User/ManagerTest.php` and `tests/lib/Group/ManagerTest.php` showing that a change made behind the cache becomes visible

### Storage and settings

- [X] T010 Create the migration `apps/files_feeds/lib/Migration/Version1000Date20261226000000.php` with all four tables. Columns, types, nullability, indexes and unique indexes are exactly those of the tables in data-model.md, including the unique fields defined there: data-model.md `Feed.trigger_hash`, data-model.md `Run.signature_hash`, data-model.md `Run.running_feed_id`, data-model.md `Run.user_slot`, data-model.md `Usage.user_id` with data-model.md `Usage.day`, and data-model.md `UploadMarker.marker`. Keep index names within Oracle's length limit
- [X] T011 Create `apps/files_feeds/lib/Db/{Feed,FeedMapper}.php`, `{Run,RunMapper}.php` and `{Usage,UsageMapper}.php` with basic lookups, and constants for the enumerated fields: data-model.md `Feed.auth_type`, data-model.md `Feed.schedule_type`, data-model.md `Feed.paused_reason`, data-model.md `Run.start_reason`, data-model.md `Run.state`, data-model.md `Run.result`, data-model.md `Run.reason` and data-model.md `Run.auth_type`. Property types and nullability follow the tables, also for the fields no later task names: data-model.md `Feed.folder_id`, data-model.md `Feed.creator_uid`, data-model.md `Feed.paused_at`, data-model.md `Feed.last_run_at`, data-model.md `Feed.last_result`, data-model.md `Feed.last_reason`, data-model.md `Feed.last_size`, data-model.md `Feed.created_at`, data-model.md `Feed.updated_at`, data-model.md `Run.feed_id`, data-model.md `Run.folder_id`, data-model.md `Run.user_id`, data-model.md `Run.started_by`, data-model.md `Run.heartbeat_at`, data-model.md `Run.expected_bytes`, data-model.md `Run.received_bytes`, data-model.md `Run.content_size`, data-model.md `Run.created_at`, data-model.md `Run.started_at`, data-model.md `Run.finished_at` (depends on T010)
- [X] T012 [P] Write tests in `apps/files_feeds/tests/Service/SettingsServiceTest.php`: defaults, every limit, rejected host entries, values set through `occ` that are out of range or invalid, and nothing saved when one of several values is invalid
- [X] T013 Implement `apps/files_feeds/lib/ConfigLexicon.php` and `apps/files_feeds/lib/Service/SettingsService.php` (R17): validated read and write, limits applied again on read, and a method that clears the `IAppConfig` cache for workers (FR-047). Fields: data-model.md `Settings.links_enabled`, data-model.md `Settings.feeds_enabled`, data-model.md `Settings.internal_hosts`, data-model.md `Settings.max_file_size`, data-model.md `Settings.daily_budget` and data-model.md `Settings.min_interval`. Register the lexicon in `Application.php` (depends on T012)

### Addresses, fetching and limits

- [X] T014 Confirm the **Verify** point of R4 with a throwaway script outside the repository: exceptions thrown from `sink`, `progress` and `on_headers` end the transfer and can be recognised with the bundled Guzzle and curl, with and without a proxy. Add the result to R4 in `specs/001-folder-feeds/research.md`. If it fails, settle the alternative there before T020
- [X] T015 [P] Write tests in `apps/files_feeds/tests/Fetch/{OriginTest,InternalHostsTest,AddressPolicyTest}.php`: origin normalisation (case, punycode, default port, trailing dot), suffix matching, every always-refused range in R3 including IPv4-in-IPv6 forms, this server's own addresses and names, mixed good and bad addresses, and IP literals never matching the list
- [X] T016 Implement `apps/files_feeds/lib/Fetch/{Origin,InternalHosts,AddressPolicy}.php` with the four rules of R3 in order (FR-007, FR-009, FR-048, FR-049). Reuse `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier` (depends on T015, T013)
- [X] T017 [P] Write database tests in `apps/files_feeds/tests/Service/BudgetServiceTest.php`: announced and unannounced sizes, returned remainder, two connections reserving at the same time, midnight in the server's time zone, unlimited budget, and a crashed run that stays charged
- [X] T018 Implement `apps/files_feeds/lib/Service/BudgetService.php` (R5, FR-050, FR-051) with the conditional `UPDATE` on data-model.md `Usage.bytes`, creating the row for data-model.md `Usage.day` safely under simultaneous inserts (depends on T017, T011, T013)
- [X] T019 [P] Write tests in `apps/files_feeds/tests/Fetch/{FetcherTest,LimitedSinkTest,StallGuardTest}.php` with a mock handler: five redirects pass and six fail; public to internal refused, listed internal to listed or public allowed; sign-in header only on the saved origin at each hop; oversize refused in `on_headers` and in the sink; unpacked and wire bytes charged by the larger; short body gives `incomplete`; stall window; each error mapped to a code of data-model.md `Run.reason` with no address or header in it
- [X] T020 Implement `apps/files_feeds/lib/Fetch/{Fetcher,LimitedSink,StallGuard}.php` and `apps/files_feeds/lib/Exception/FetchException.php` (R3 "Redirects", R4; FR-006, FR-008, FR-010 to FR-015, FR-018). Pass `AddressPolicy` as `address_check`, disable Guzzle's redirects, leave certificate checks on, and convert every client exception to a reason code without logging it (depends on T019, T007, T014, T016, T018)
- [X] T021 [P] Implement `apps/files_feeds/lib/Service/SecretStore.php` with `apps/files_feeds/tests/Service/SecretStoreTest.php` (R10, FR-016 to FR-018): encrypt and decrypt with `ICrypto`, keep the origin inside the encrypted value and refuse to decrypt for another origin, mark parameters `#[\SensitiveParameter]`
- [X] T022 [P] Write tests in `apps/files_feeds/tests/Service/AccessServiceTest.php`: owner, user share, group share, share on a parent folder, read-only share, expired share, disabled account, encrypted folder, unknown folder, and access removed while the caches are warm
- [X] T023 Implement `apps/files_feeds/lib/Service/AccessService.php` (R6, FR-003, FR-040): membership check, one common "not found" exception for non-members and unknown IDs in `apps/files_feeds/lib/Exception/`, and a fresh check that clears caches first (depends on T022, T009)

**Checkpoint**: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds/tests` and the core suites pass on SQLite and PostgreSQL

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: A person pastes an address, and the file arrives in the folder in the background with a notification.

**Independent Test**: Add a public file by link with `feeds_enabled` off. It appears in the folder with a success notification (quickstart scenarios 1 to 4).

### Tests for User Story 1

- [X] T024 [P] [US1] Write tests in `apps/files_feeds/tests/Fetch/FileNameResolverTest.php`: `Content-Disposition` in plain and encoded form, last path part, fallback `download`, path separators and `..` in source and user names, and names the instance forbids
- [X] T025 [P] [US1] Write database tests in `apps/files_feeds/tests/Service/RunQueueTest.php`: two connections claiming the same run, a fourth simultaneous download of one person, a released slot, and an abandoned run whose worker returns with an old claim token
- [X] T026 [P] [US1] Write tests in `apps/files_feeds/tests/Service/FileWriterTest.php` for new files on local and object storage: `name (2).ext`, quota full, locked, access lost before publishing, failed write leaves no `.part` file, and previous active user restored
- [X] T027 [P] [US1] Write tests in `apps/files_feeds/tests/Service/{LinkServiceTest,RunExecutorTest}.php`: access checked first, feature switch off when adding and when claimed, access lost during the download, slot and budget released and secrets cleared after every outcome, and another person's link not visible
- [X] T028 [P] [US1] Create a test source in `build/integration/data/files_feeds_source/` (redirects, sizes with and without `Content-Length`, slow answers, basic sign-in, log of received headers) and start it in `.github/workflows/integration-sqlite.yml` for this suite only, as a container on a private address with a real DNS name. Loopback, this server's own addresses and `/etc/hosts` names are refused or not found by design (R3)
- [X] T029 [US1] Write `build/integration/files_feeds_features/links.feature` and the steps in `FilesFeedsContext.php`: add, name conflict, refused addresses, non-member and unknown folder give the same 404, public link refused (depends on T028)

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement `apps/files_feeds/lib/Fetch/FileNameResolver.php` (FR-022, FR-023): reduce any input to its last path component, then check it with `IFilenameValidator`
- [X] T031 [P] [US1] Implement `apps/files_feeds/lib/Service/RunQueue.php` and the queries in `RunMapper.php` (R11, FR-031): enqueue, claim, heartbeat, release, requeue and fail abandoned runs, using data-model.md `Run.state`, data-model.md `Run.claim_token` and data-model.md `Run.user_slot`. Runs hold everything; the job argument is only the run ID
- [X] T032 [US1] Implement creating new files in `apps/files_feeds/lib/Service/FileWriter.php` (R8, FR-012, FR-024, FR-027): through the person's own view of the folder, `.part` or object storage path by `needsPartFile()`, access check directly before publishing, lock retries for up to 15 minutes, heartbeats, and clean-up in `finally` (depends on T030, T023)
- [X] T033 [US1] Implement `apps/files_feeds/lib/Service/RunExecutor.php` and `apps/files_feeds/lib/BackgroundJob/ExecuteRunJob.php` for links, following plan.md "Life of a run". The finish step always runs, takes what events need before clearing data-model.md `Run.url`, data-model.md `Run.auth_secret` and data-model.md `Run.file_name`, and sets data-model.md `Run.result` and data-model.md `Run.reason` (depends on T031, T032, T020, T021)
- [X] T034 [US1] Implement `apps/files_feeds/lib/BackgroundJob/DispatchFeedsJob.php` (60 s interval; recovers abandoned and requeues waiting runs) and `CleanUpJob.php` (deletes finished runs and usage rows after 7 days, and leftover temporary data), register both in `info.xml`, and test them in `apps/files_feeds/tests/BackgroundJob/` (depends on T031)
- [X] T035 [US1] Implement `apps/files_feeds/lib/Service/LinkService.php`: validate, check access, store data-model.md `Run.url`, data-model.md `Run.file_name`, data-model.md `Run.auth_type` and data-model.md `Run.auth_secret`, queue, and list the caller's own links. An address follows the rules of data-model.md `Feed.url` (depends on T031, T021, T023)
- [X] T036 [US1] Implement `apps/files_feeds/lib/Controller/FolderController.php` (`GET /folders/{folderId}`, `POST /folders/{folderId}/inspect` with its rate and time limit) and `apps/files_feeds/lib/ResponseDefinitions.php` per contracts/ocs-api.md "Folder". `feedsSupported` is `false` until T052 (depends on T020, T030, T023)
- [X] T037 [US1] Implement `apps/files_feeds/lib/Controller/LinkController.php` per contracts/ocs-api.md "Links" and "Rules for every endpoint", with controller tests in `apps/files_feeds/tests/Controller/`. After a link has finished, `fileName` is `null`, because data-model.md `Run.file_name` is cleared (depends on T035, T036)
- [X] T038 [US1] Create `apps/files_feeds/lib/Service/FeedEvents.php`, the only place that sends events, and `apps/files_feeds/lib/Notification/Notifier.php` with `link_done`, `link_failed` and `budget_reached` from contracts/events.md (FR-053). Send `budget_reached` once per person and day through data-model.md `Usage.notified`. Test in `apps/files_feeds/tests/{Service/FeedEventsTest,Notification/NotifierTest}.php` (depends on T033)
- [X] T039 [US1] Add `apps/files_feeds/lib/Listener/UserDeletedListener.php`, which deletes the person's links and usage rows (FR-045), with a test (depends on T011)
- [X] T040 [P] [US1] Create the typed client `apps/files_feeds/src/services/api.ts` and `apps/files_feeds/src/services/errors.ts` with a translated text for every code in contracts/ocs-api.md and of data-model.md `Run.reason`, with specs. `address_not_allowed` reads exactly "This address can't be reached from Nextcloud"
- [X] T041 [US1] Build `apps/files_feeds/src/components/AddFromLinkDialog.vue` with a spec: address, name filled from `inspect` and editable, *Sign in to this site* with none, username and password, or token, warning for `http` (FR-020), server errors shown on their field (depends on T040)
- [X] T042 [US1] Implement `apps/files_feeds/src/services/pendingLinks.ts` with a spec (R16): a loading `File` node with progress, polling every 3 seconds while visible, restored on `files:list:updated`. When a link ends, remove the placeholder and reload the folder's contents to show the real node, as the finished link has no name (depends on T040)
- [X] T043 [US1] Register *New → Add from link* in `apps/files_feeds/src/init.ts` for folders with create permission, never on public shares or in encrypted folders (FR-001, FR-004). Load it from `apps/files_feeds/lib/Listener/LoadAdditionalScriptsListener.php` when links are enabled, and add the `init` entry to `vite.config.ts` (depends on T041, T042)
- [X] T044 [US1] Write `tests/playwright/e2e/files_feeds/add-from-link.spec.ts`: menu entry, refused address, placeholder and its survival after a reload, and no entry in a read-only folder or on a public link. Stub finished downloads with `page.route`; real downloads are covered by Behat (depends on T043)
- [X] T045 [US1] Run `bash build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and include `apps/files_feeds/openapi.json`, its `.license` file and the root `openapi.json` (depends on T037)

**Checkpoint**: User Story 1 works alone. Run quickstart scenarios 1 to 4 and 19 on a live instance

---

## Phase 4: User Story 2 - Keep a file current on a schedule (Priority: P1)

**Goal**: A feed keeps one file current on a schedule, and earlier content is available as versions.

**Independent Test**: Create a daily feed, change the source, let the next run happen. The same file has the new content, and the old content is a version (quickstart scenarios 5, 6 and 17).

### Tests for User Story 2

- [X] T046 [P] [US2] Write tests in `apps/files_feeds/tests/Service/ScheduleCalculatorTest.php`: each type, both clock changes, a time that does not exist that day, minimum interval with the one-hour tolerance for daily and weekly, and one catch-up run after a gap
- [X] T047 [P] [US2] Write tests in `apps/files_feeds/tests/Service/FolderLocatorTest.php`: home folder, folder in a share, external storage, trash bin, gone, and a changed owner
- [X] T048 [P] [US2] Write tests in `apps/files_feeds/tests/Service/FeedServiceTest.php` for creating and listing: name taken by a file or another feed, unsupported folder, non-member, invalid fields, and first run queued
- [X] T049 [P] [US2] Write tests in `apps/files_feeds/tests/Service/FileWriterFeedTest.php` on local and object storage: same file ID, one new version with the creator as author, owner's quota, failed write keeps the current content, a member's hand edit kept as a version, a file the feed did not create never overwritten, and a creator who may upload but not edit
- [X] T050 [P] [US2] Write tests in `apps/files_feeds/tests/Service/RunExecutorFeedTest.php`: unchanged content, order of several waiting runs, never two at once, pause after the fifth failure, `skipped` leaves the count alone, feed paused or deleted during a run, creator without access, and every row of the table in R13

### Implementation for User Story 2

- [X] T051 [P] [US2] Implement `apps/files_feeds/lib/Service/ScheduleCalculator.php` (R12, FR-028, FR-029) for data-model.md `Feed.schedule_type`, data-model.md `Feed.schedule_minute`, data-model.md `Feed.schedule_weekday`, data-model.md `Feed.timezone`, data-model.md `Feed.next_run_at` and data-model.md `Feed.last_due_at`
- [X] T052 [P] [US2] Implement `apps/files_feeds/lib/Service/FolderLocator.php` (R7, FR-005), refresh data-model.md `Feed.owner_uid` on every locate, and use it for `feedsSupported` in `FolderController.php`
- [X] T053 [US2] Implement create, get and list in `apps/files_feeds/lib/Service/FeedService.php` (FR-002, FR-003, FR-005, FR-025, FR-030). Validate data-model.md `Feed.name`, data-model.md `Feed.file_name`, data-model.md `Feed.url`, data-model.md `Feed.auth_type`, data-model.md `Feed.auth_origin` and data-model.md `Feed.auth_secret`. A feed is always resolved from its row to its folder to the membership check. `triggered` is refused until T087 (depends on T051, T052)
- [X] T054 [US2] Add replacing a feed's file to `apps/files_feeds/lib/Service/FileWriter.php` (R8, FR-025 to FR-027): the owner's filesystem set up first with the creator as active user, `View::rename` from the `.part` file or `putContent` on object storage, and renaming within the folder (depends on T052)
- [X] T055 [US2] Extend `RunQueue.php` and `RunExecutor.php` for feeds (R11, R13, FR-026, FR-030 to FR-032, FR-040): data-model.md `Run.running_feed_id`, oldest waiting run first, comparison with data-model.md `Feed.content_hash`, following or creating data-model.md `Feed.file_id`, data-model.md `Feed.failure_count`, pausing with data-model.md `Feed.paused_reason`, and re-reading the feed before publishing. A creator without access pauses the feed as `access_lost` (depends on T053, T054)
- [X] T056 [US2] Queue due feeds in `DispatchFeedsJob.php`: one run per feed however many slots were missed, minimum interval applied, and feeds kept due while a feature switch is off, with tests in `apps/files_feeds/tests/BackgroundJob/DispatchFeedsJobTest.php` (depends on T055)
- [X] T057 [US2] Add `apps/files_feeds/lib/Listener/NodeListener.php` for `NodeRenamedEvent` and `NodeDeletedEvent` (R13, FR-041, FR-044): re-locate the affected owner's feeds by ID, and extend `UserDeletedListener.php` to delete the feeds of folders the person owned. Test moves of a parent folder, deletion to trash and ownership transfer in `apps/files_feeds/tests/Listener/` (depends on T055)
- [X] T058 [US2] Add `feed_failed`, `feed_paused_failures` and `feed_paused_moved` to `FeedEvents.php` and `Notifier.php`. Send to all members from `apps/files_feeds/lib/BackgroundJob/NotifyMembersJob.php` in batches of 100, each candidate confirmed by `AccessService` (R6), with tests (depends on T055)
- [X] T059 [US2] Implement `GET` and `POST /folders/{folderId}/feeds` and `GET /feeds/{id}` in `apps/files_feeds/lib/Controller/FeedController.php` with the output of contracts/ocs-api.md "Output", and controller tests (depends on T053)
- [X] T060 [US2] Add **Keep this up to date** with schedule, day, time and time zone to `AddFromLinkDialog.vue` as `apps/files_feeds/src/components/ScheduleFields.vue`, with specs. Offer it only when `feedsSupported`, respect `minInterval`, and ask for another name on `name_taken` (depends on T059)
- [X] T061 [US2] Add the Feeds tab for folders: `apps/files_feeds/src/sidebar.ts`, `apps/files_feeds/src/views/FeedsTab.vue` and `components/FeedItem.vue`, showing all fields of FR-052 except the trigger URL, with specs. Load it on `LoadSidebar` through `apps/files_feeds/lib/Listener/LoadSidebarListener.php`, add the `sidebar` entry to `vite.config.ts`, and leave it out on public shares and in unsupported folders (depends on T059)
- [X] T062 [US2] Write `build/integration/files_feeds_features/feeds.feature` (create, run through cron, same file ID, version, unchanged run, refused folders and non-members) and `tests/playwright/e2e/files_feeds/feeds.spec.ts` (create a feed, see it in the tab) (depends on T061, T060, T056)
- [X] T063 [US2] Run `bash build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and include `apps/files_feeds/openapi.json` and the root `openapi.json` (depends on T059)

**Checkpoint**: Feeds run on a schedule. Run quickstart scenarios 5, 6 and 17

---

## Phase 5: User Story 3 - Look after the team's feeds (Priority: P1)

**Goal**: Any member can edit, pause, resume, run and delete a feed without seeing its sign-in details.

**Independent Test**: One member creates a feed with sign-in details. A second member changes the path and runs it successfully without entering them (quickstart scenarios 7 and 8).

### Tests for User Story 3

- [X] T064 [P] [US3] Write tests in `apps/files_feeds/tests/Service/FeedServiceManageTest.php`: details kept for the same origin; `auth_required_for_new_origin` for a changed scheme, host or port; old details gone after saving; name taken on editing; each value of data-model.md `Feed.paused_reason` on resume; waiting runs ended by a pause; 10 waiting runs; deletion leaves the file; every action refused for a non-member
- [X] T065 [P] [US3] Write `build/integration/files_feeds_features/manage-feeds.feature`: a second member edits and runs, no answer ever contains a secret, the source logs the sign-in header only for its own origin, and a non-member gets the same 404 for existing and unknown feeds on every endpoint

### Implementation for User Story 3

- [X] T066 [US3] Implement update, pause, resume, run now and delete in `apps/files_feeds/lib/Service/FeedService.php` (FR-002, FR-019, FR-021, FR-030, FR-044; data-model.md "States" and "Clean-up on deletion"). Resuming a `file_moved` feed clears data-model.md `Feed.file_id` and data-model.md `Feed.content_hash`; every resume resets data-model.md `Feed.failure_count`. Until T080, resuming a feed whose creator has no access is refused
- [X] T067 [US3] Add `PUT` and `DELETE /feeds/{id}` and the `pause`, `resume` and `run` calls to `apps/files_feeds/lib/Controller/FeedController.php` per contracts/ocs-api.md, with controller tests (depends on T066)
- [X] T068 [US3] Build `apps/files_feeds/src/components/EditFeedDialog.vue` with a spec, reusing the address, sign-in and schedule fields of `AddFromLinkDialog.vue`. Show that details are saved but not the details; when the origin changes, explain why they can't be used there and require new ones or "none" (depends on T067)
- [X] T069 [US3] Add edit, pause, resume, run now and delete with confirmation to `apps/files_feeds/src/components/FeedItem.vue`, with the pause reason and running state, and specs (depends on T068)
- [X] T070 [US3] Remove a feed's open notifications when it is resumed or deleted, in `apps/files_feeds/lib/Service/FeedEvents.php`, with a test (depends on T066)
- [X] T071 [US3] Add editing, pausing, resuming and deleting to `tests/playwright/e2e/files_feeds/feeds.spec.ts` (depends on T069)
- [X] T072 [US3] Run `bash build/openapi-checker.sh`, and include `apps/files_feeds/openapi.json` and the root `openapi.json` (depends on T067)

**Checkpoint**: All P1 stories work. Run quickstart scenarios 7 and 8 and the API check for non-members

---

## Phase 6: User Story 5 - Feeds stop when their person goes (Priority: P2)

**Goal**: A feed pauses when its creator loses access, members are told, and one of them can take it over.

**Independent Test**: Remove a creator's access in each supported way. No further file is written, members are notified within 15 minutes, and a member can take the feed over (quickstart scenarios 13 and 14).

### Tests for User Story 5

- [X] T073 [P] [US5] Write tests in `apps/files_feeds/tests/BackgroundJob/CheckAccessJobTest.php` for every way in FR-042: share removed, expired, Upload permission removed, share on a parent folder, group left or deleted, account disabled or deleted, and access through a second share that remains. Check that nothing is written, all remaining members are notified, and regained access leaves the feed paused
- [X] T074 [P] [US5] Write tests in `apps/files_feeds/tests/Service/FeedServiceTakeOverTest.php`: resuming member becomes creator and is charged, a `manual` or `failures` pause whose creator has also lost access, creator unchanged when they still have access, sign-in details still usable, and `tookOver` in the answer

### Implementation for User Story 5

- [X] T075 [US5] Implement `apps/files_feeds/lib/BackgroundJob/CheckAccessJob.php`: check a person's feeds with a fresh `AccessService`, pause those without access as `access_lost` with the display name in data-model.md `Feed.paused_detail`, and end waiting runs
- [X] T076 [US5] Add `apps/files_feeds/lib/Listener/AccessChangedListener.php` (R6), queueing `CheckAccessJob` for the affected people on `ShareDeletedEvent`, `ShareDeletedFromSelfEvent`, `UserRemovedEvent`, group deletion, account disabling and `UserShareAccessUpdatedEvent`. Permission and expiry changes have no typed event here: connect the hooks `post_update_permissions` and `post_set_expiration_date` as `apps/admin_audit/lib/AppInfo/Application.php` does. Test each one in `apps/files_feeds/tests/Listener/` (depends on T075)
- [X] T077 [US5] In `UserDeletedListener.php`, pause the feeds the person created in other people's folders at once, while the display name is known (FR-042, no handover), with a test (depends on T075)
- [X] T078 [US5] Add the sweep to `DispatchFeedsJob.php`: re-check active feeds by data-model.md `Feed.last_access_check_at` at least every 10 minutes, grouped by creator, skipping enabled creators who own the folder, with tests (depends on T075)
- [X] T079 [US5] Add `feed_paused_access` with the exact text of contracts/events.md to `FeedEvents.php` and `Notifier.php`, sent through `NotifyMembersJob`, with tests (depends on T075)
- [X] T080 [US5] Implement take-over on resume in `FeedService.php` and `FeedController.php` (FR-043) (depends on T066)
- [X] T081 [US5] Show the former creator and **Resume** as taking over in `apps/files_feeds/src/components/FeedItem.vue`, and say before resuming that later runs count against the member's own budget, with a spec (depends on T080)
- [X] T082 [US5] Write `build/integration/files_feeds_features/access-loss.feature`: access removed during a slow download, notification to remaining members, and take-over (depends on T076, T080, T079)
- [X] T083 [US5] Run `bash build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and include any changes to `apps/files_feeds/composer/composer/` and `apps/files_feeds/openapi.json` (depends on T076, T080)

**Checkpoint**: No feed runs for someone without access. Run quickstart scenarios 13 and 14

---

## Phase 7: User Story 4 - Trigger a feed from a build (Priority: P2)

**Goal**: A build starts a run with one curl line and may pass its own address and file name.

**Independent Test**: Call the trigger URL of a triggered feed from a machine without an account. The feed's file is updated (quickstart scenarios 9 to 12).

### Tests for User Story 4

- [X] T084 [P] [US4] Write tests in `apps/files_feeds/tests/Service/TriggerServiceTest.php`: check order of contracts/trigger.md, every row of its answer table, all 404 cases identical, 30 calls per minute counted for valid URLs whatever their result, 10 waiting runs with two connections, and signatures that are missing, wrong, older or newer than 5 minutes, reused, or over an empty body
- [X] T085 [P] [US4] Write tests in `apps/files_feeds/tests/Service/RunExecutorTriggerTest.php`: address for one run only, no sign-in details on another origin, internal address not contacted, `name` renames the same file, next run without `name` restores it, also when the content is unchanged, and a taken name fails the run
- [X] T086 [P] [US4] Write `build/integration/files_feeds_features/triggers.feature`: curl's default content type, `multipart/form-data` refused, oversized body, replaced URL stops at once, and no token in `nextcloud.log` or `audit.log`. `run.sh` switches brute-force protection off, so the slow-down is covered by T089

### Implementation for User Story 4

- [X] T087 [US4] Allow the `triggered` schedule in `FeedService.php` (R9, FR-033, FR-034): create, show and replace the token, stored as data-model.md `Feed.trigger_hash` and data-model.md `Feed.trigger_token`; set or remove data-model.md `Feed.signing_secret`; clear all three when the schedule changes. Test in `apps/files_feeds/tests/Service/FeedServiceTriggerTest.php`
- [X] T088 [US4] Implement `apps/files_feeds/lib/Service/TriggerService.php` (R9, FR-035, FR-037 to FR-039) with the conditional counter on data-model.md `Feed.trigger_minute` and data-model.md `Feed.trigger_count`, the signature check, data-model.md `Run.signature_hash` against repeats, data-model.md `Run.client_ip`, and the queue limit in one transaction with a lock on the feed row. Validate the optional data-model.md `Run.url` and data-model.md `Run.file_name` (depends on T087)
- [X] T089 [US4] Implement the plain `apps/files_feeds/lib/Controller/TriggerController.php` (`PublicPage`, `NoCSRFRequired`), reading the raw body from `php://input`. Throttle unknown URLs only. Test status, headers and body for each answer, and the throttling, in `apps/files_feeds/tests/Controller/TriggerControllerTest.php` (depends on T088, T008)
- [X] T090 [US4] Apply a run's own address and name in `RunExecutor.php` and restore data-model.md `Feed.file_name` afterwards (FR-018, FR-036). `NodeListener.php` ignores renames made by the feed itself (depends on T088)
- [X] T091 [US4] Add `POST /feeds/{id}/trigger-url`, `triggerUrl`, `hasSigningSecret` and `signingSecret` to `apps/files_feeds/lib/Controller/FeedController.php`, with tests (depends on T087)
- [X] T092 [US4] Add **When triggered** and the signing secret to `ScheduleFields.vue`, and the trigger URL with copy and replace to `FeedItem.vue`. After a take-over of a triggered feed, offer to replace its URL (FR-043). Add specs and `tests/playwright/e2e/files_feeds/triggers.spec.ts` (depends on T091, T081)
- [X] T093 [US4] Run `bash build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and include `apps/files_feeds/openapi.json` and the root `openapi.json` (depends on T091, T089)

**Checkpoint**: Run quickstart scenarios 9 to 12

---

## Phase 8: User Story 6 - Admins control reach and volume (Priority: P2)

**Goal**: Administrators decide which internal hosts can be reached and how much is transferred.

**Independent Test**: Change each setting and confirm that the next add, feed or run follows it (quickstart scenarios 15, 16 and 18).

The rules themselves are built in Phase 2, because every fetch needs them. This phase makes them adjustable. T096 to T099 need only Phase 2 and can be delivered with User Story 1.

### Tests for User Story 6

- [X] T094 [P] [US6] Write tests in `apps/files_feeds/tests/Controller/SettingsControllerTest.php`: administrators only, no delegated administrators, password confirmation required for `PUT`, and `422` without partial saving
- [X] T095 [P] [US6] Write tests in `apps/files_feeds/tests/Service/SettingsEnforcementTest.php`: each setting changed after a run was queued applies to that run; a host removed from the list is not contacted; simultaneous runs stay within the budget, the rest is skipped and one notification is sent; feature off fetches nothing, and one catch-up run follows

### Implementation for User Story 6

- [X] T096 [US6] Implement `GET` and `PUT /settings` in `apps/files_feeds/lib/Controller/SettingsController.php` per contracts/ocs-api.md "Admin settings", using `SettingsService` for all validation (depends on T094)
- [X] T097 [US6] Implement `apps/files_feeds/lib/Settings/Admin.php` as `ISettings` in the `sharing` section (not `IDelegatedSettings`, FR-046) and register it in `info.xml` (depends on T096)
- [X] T098 [US6] Build `apps/files_feeds/src/settings-admin.ts` and `apps/files_feeds/src/views/AdminSettings.vue` with a spec: all six settings with units, field errors, and notes that redirect targets of internal sources must be listed too and that `/etc/hosts` names are not found. Add the `settings-admin` entry to `vite.config.ts` (depends on T097)
- [X] T099 [US6] Write `tests/playwright/e2e/files_feeds/admin-settings-files-feeds.spec.ts`; the `admin-settings` prefix puts it in the serial project of `playwright.config.ts` (depends on T098)
- [X] T100 [US6] Recompute stored due times when data-model.md `Settings.min_interval` changes (R12, FR-029), called from `SettingsService.php`, with a test (depends on T051)
- [X] T101 [US6] Write `build/integration/files_feeds_features/settings.feature`: listed and unlisted internal host, redirect from a listed to an unlisted host not contacted, feature off and on again (depends on T096, T056)
- [X] T102 [US6] Run `bash build/autoloaderchecker.sh` and `bash build/openapi-checker.sh`, and include `apps/files_feeds/openapi.json` and the root `openapi.json` (depends on T096)

**Checkpoint**: Run quickstart scenarios 15, 16 and 18

---

## Phase 9: User Story 7 - See afterwards what happened (Priority: P3)

**Goal**: Members see feed changes and updates in Activity, and administrators can trace every run in the audit log.

**Independent Test**: Create, edit, run, trigger, pause and delete a feed, then check Activity and the audit log for each step.

### Tests for User Story 7

- [X] T103 [P] [US7] Write tests in `apps/files_feeds/tests/Service/FeedEventsAuditTest.php`: every operation and field of contracts/events.md, changed field names without values, query values replaced by `***`, user info and fragments removed, `system` for automatic pauses and deletions, and no secret in any entry
- [X] T104 [P] [US7] Write tests in `apps/files_feeds/tests/Activity/ProviderTest.php`: every subject, author and affected members, source host only, deleted accounts, and unknown subjects
- [X] T105 [P] [US7] Write tests in `apps/files_feeds/tests/Service/StatisticsServiceTest.php`: each figure of FR-057, no figures collected while `survey_client` is off, files written by this app ignored, and markers removed after 48 hours

### Implementation for User Story 7

- [X] T106 [US7] Send all audit entries of contracts/events.md as `CriticalActionPerformedEvent` from `apps/files_feeds/lib/Service/FeedEvents.php`, called from `LinkService`, `FeedService`, `TriggerService`, `SettingsService`, `RunExecutor` and the automatic pauses and deletions (FR-055, FR-056) (depends on T103)
- [X] T107 [US7] Implement `apps/files_feeds/lib/Activity/{Provider,Setting}.php`, register them in `info.xml`, and publish the subjects of contracts/events.md with `IManager::bulkPublish` from `FeedEvents.php` (R14, FR-054). Members are determined in a background job, not in the request (depends on T104, T106)
- [X] T108 [US7] Implement `apps/files_feeds/lib/Db/{UploadMarker,UploadMarkerMapper}.php`, `apps/files_feeds/lib/Listener/UploadStatisticsListener.php` and `apps/files_feeds/lib/Service/StatisticsService.php` (R15, FR-057) with data-model.md `UploadMarker.marker` and data-model.md `UploadMarker.uploaded_at`, and delete old markers in `CleanUpJob.php` (depends on T105)
- [X] T109 [US7] Hand the contributor a description of the companion category in `nextcloud/survey_client` that calls `StatisticsService::getReport()` in `apps/files_feeds/lib/Service/StatisticsService.php`. FR-057 stays incomplete until it is released (depends on T108)
- [X] T110 [US7] Write `build/integration/files_feeds_features/audit.feature`: trace each change and run to a person, schedule or calling address, and find no secret in the logs (SC-011) (depends on T106)
- [X] T111 [US7] Run `bash build/autoloaderchecker.sh`, and include the changes in `apps/files_feeds/composer/composer/` (depends on T107, T108)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T112 [P] Check the dialogs, Feeds tab and admin section in `apps/files_feeds/src/` for keyboard use, focus, labels, narrow windows and right-to-left languages, and fix what is found
- [X] T113 [P] Prepare text for the separate documentation repository from `specs/001-folder-feeds/contracts/trigger.md` and plan.md "Points to confirm", and give it to the contributor: trigger URLs in the web server's access log, proxies that must allow `CONNECT` to IP addresses, names only in `/etc/hosts`, system cron, and the trigger format for integrators
- [X] T114 Run `apps/files_feeds/tests` and the changed core suites with `./autotest.sh` on SQLite and PostgreSQL, and leave MySQL/MariaDB, Oracle, sharding and object storage to the workflows in `.github/workflows/`; fix what fails
- [X] T115 Run `composer run cs:check`, `composer run psalm`, `npm run lint`, `npm run stylelint` and `npm test -- apps/files_feeds`, and fix findings without adding to `build/psalm-baseline.xml` or `build/eslint-baseline.json`
- [X] T116 Review `apps/files_feeds/lib/` against SC-008 to SC-010 and plan.md "Security notes for reviewers": access check first in every service method, no route by folder ID and feed ID together, no client exception logged. Give findings to the contributor, who verifies access control manually
- [X] T117 Run every scenario of `specs/001-folder-feeds/quickstart.md` on a live instance, including "Secrets" and "Also check" (S3 primary storage, master-key encryption, proxy) and the per-user-key **Verify** point of R8. Give the contributor the steps to repeat it and list whatever was not run
- [X] T118 Enable the app by default: `defaultEnabled` in `core/shipped.json` and the app list in `build/integration/features/provisioning-v1.feature` (depends on T114, T115, T116, T117)

---

## Dependencies & Execution Order

### Story order

```text
Setup ─▶ Foundational ─┬─▶ US1 ─▶ US2 ─▶ US3 ─▶ US5 ─▶ US4 ─▶ US7 ─▶ Polish
                       └─▶ US6: settings API and section (T096 to T099)
                            US6: the rest, after US2 ─────────▶
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | Works without any feed |
| US2 (P1) | US1 | Shares the run queue, executor, file writer and dialog |
| US3 (P1) | US2 | Manages existing feeds |
| US5 (P2) | US3 | Take-over extends resuming |
| US4 (P2) | US3, US5 | The queue and rename need US2; the offer to replace the URL needs take-over |
| US6 (P2) | Foundational; T100, T101 and T095 need US2 | The rules exist from Phase 2 |
| US7 (P3) | US1 to US6 | Reports on all of them |

### Within a story

Tests, then services, then controllers, then frontend, then Behat and Playwright, then generated files.

### Parallel opportunities

- **Foundational**: T006, T008 and T009; then the tests T012, T015, T017, T019 and T022, with T021
- **Every story**: all test tasks marked [P]
- **Across stories**: the settings API and section of US6 beside US1; T108 beside anything after Phase 2
- `FeedService.php`, `RunExecutor.php`, `FileWriter.php`, `FeedEvents.php`, `DispatchFeedsJob.php` and `FeedItem.vue` are changed by several stories. Do not work on two such tasks at once

---

## Parallel Examples

```text
US1:  T024 FileNameResolverTest   T025 RunQueueTest   T026 FileWriterTest
      T027 LinkServiceTest, RunExecutorTest   T028 test source
      then T030 FileNameResolver   T031 RunQueue   T040 api.ts
US2:  T046 ScheduleCalculatorTest   T047 FolderLocatorTest   T048 FeedServiceTest
      T049 FileWriterFeedTest   T050 RunExecutorFeedTest
      then T051 ScheduleCalculator   T052 FolderLocator
US3:  T064 FeedServiceManageTest   T065 manage-feeds.feature
US5:  T073 CheckAccessJobTest   T074 FeedServiceTakeOverTest
US4:  T084 TriggerServiceTest   T085 RunExecutorTriggerTest   T086 triggers.feature
US6:  T094 SettingsControllerTest   T095 SettingsEnforcementTest
US7:  T103 FeedEventsAuditTest   T104 ProviderTest   T105 StatisticsServiceTest
```

---

## Implementation Strategy

### MVP first

Phases 1 to 3 give a usable Add from link. Stop there and validate it with quickstart scenarios 1 to 4 and 19. Without T096 to T099, administrators set the limits with `occ config:app:set`.

### Incremental delivery

One pull request per row, as split in plan.md. The app stays off by default until the last one.

| PR | Tasks |
|---|---|
| 1. `address_check` in core | T002, T006, T007 |
| 2. Log and cache changes in core | T008, T009 |
| 3. App, settings, fetching, links | T003 to T005, rest of Phase 2, Phase 3, T094, T096 to T099, T102 |
| 4. Scheduled feeds | Phase 4, T095, T100, T101 |
| 5. Managing feeds | Phase 5 |
| 6. Losing access, take-over | Phase 6 |
| 7. Triggers | Phase 7 |
| 8. Activity, audit log, statistics, enable | Phases 9 and 10 |

PR 3 will probably still be too large for the limit in `AGENTS.md`. Split it again into the app with settings, then fetching with its limits, then links. Run the checks T115 and T114 on every pull request, not only at the end.

---

## Decisions made while writing these tasks

Nobody was available to answer questions. Please confirm these with the design documents.

1. **Finished links have no file name.** data-model.md clears it when a run ends, while contracts/ocs-api.md shows it in the answer. The tasks keep the clearing, return `null`, and have the frontend reload the folder (T037, T042).
2. **Share changes need legacy hooks.** Research R6 lists "share change" as an event, but this codebase only has hooks for permission and expiry changes. Nothing in this repository sends `UserShareAccessUpdatedEvent` either; other apps may (T076).
3. **`build/integration/behat.php`** also needs an entry. plan.md does not list it (T005).
4. **The Behat source needs its own container and DNS name**, because every address on the test server itself is refused by design (T028).
5. **Audit entries come with User Story 7**, together for all stories. Until then the app is not enabled by default.
