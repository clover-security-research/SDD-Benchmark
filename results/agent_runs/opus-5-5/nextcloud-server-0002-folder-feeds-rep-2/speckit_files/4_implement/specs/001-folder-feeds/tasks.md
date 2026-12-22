---

description: "Task list for implementing Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (`AGENTS.md` → *Tests*, plan.md gate G5, research.md R15) require behaviour tests for every logic change. Each story therefore starts with test tasks that are written first and must fail before implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single bundled app inside the server monorepo (plan.md → *Structure Decision*): backend `apps/files/lib/`, backend tests `apps/files/tests/`, frontend `apps/files/src/` (Vitest specs next to the sources), Behat `build/integration/`.
- PHP namespace `OCA\Files\…`; test namespace `OCA\Files\Tests\…`. Every new file gets the SPDX header `SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors` / `SPDX-License-Identifier: AGPL-3.0-or-later`.
- **Citation convention** for data-model.md fields: `Feed.<column>` = §1 table `files_feeds`, `LinkImport.<column>` = §2 table `files_link_imports`, `FeedUsage.<column>` = §3 table `files_feed_usage`, `FeedRun.<field>` = §4 *Feed run*, `FeedSettings.<key>` = §5 *Feed settings*. Constraints are defined there and are not repeated here unless a task narrows them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App metadata, configuration keys and shared enums that every slice uses

- [X] T001 Bump the Files app version to `4.0.0-dev.1` in `apps/files/appinfo/info.xml` so the new migration runs on `occ upgrade` (research.md R14)
- [X] T002 [P] Declare the six admin settings in `apps/files/lib/ConfigLexicon.php` with the types and defaults of data-model.md `FeedSettings.link_import_enabled`, `FeedSettings.feeds_enabled`, `FeedSettings.feeds_internal_hosts`, `FeedSettings.link_import_max_size`, `FeedSettings.link_import_daily_budget`, `FeedSettings.feeds_min_interval` (range validation happens in T015, not in the lexicon)
- [X] T003 [P] Create the result and reason enums in `apps/files/lib/Feeds/RunResult.php` (backed string enums `RunResult`, `FailureCode`, `PauseReason`, `RunStart`) covering exactly the values of data-model.md `Feed.last_result` (*Run results*), `Feed.pause_reason` (*Pause reasons*), `LinkImport.error_code` and `FeedRun.start`; include a helper telling whether a result resets, increments or leaves `Feed.fail_count` unchanged (data-model.md *Run results*, last paragraph)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Delivery slice 1 (plan.md): schema, network guard, fetcher, limiting sink, budget, settings, permission checks and the event fan-out used by every story. Pure backend, fully unit tested.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T004 [P] Unit tests for typed settings access and validation (defaults, 1 MiB–50 GiB max size, budget ≥ 0 with 0 = unlimited, 3600–604800 interval, host entries normalised: lower-case, IDN→ASCII, trailing dot removed; IPs/CIDR/ports/inner wildcards rejected) in `apps/files/tests/Feeds/FeedSettingsTest.php`
- [X] T005 [P] Unit tests for the address policy in `apps/files/tests/Feeds/Net/AddressGuardTest.php`: data-provider table of public / private / CGNAT / ULA / loopback / link-local incl. `169.254.169.254` and `fe80::/10` / unspecified / multicast / IPv4-mapped / NAT64 addresses × host on/off the internal hosts list; `*.suffix` matching any depth but not the bare suffix; case and trailing-dot insensitivity; locally-classified host names (`*.internal`, single label) refused when not listed; non-`http(s)` schemes and `user:pass@` refused; result independent of `allow_local_remote_servers` (FR-025, FR-027)
- [X] T006 [P] Unit tests for the fetcher in `apps/files/tests/Feeds/Net/SourceFetcherTest.php` with a mocked `IClientService`: `CURLOPT_RESOLVE` pin equals the checked IPs, protocols limited to http/https, `allow_redirects=false`, up to 5 redirects followed with a fresh guard check per hop and the 6th failing with `too_many_redirects`, sign-in header only sent while (scheme, host, port) equals the saved source and dropped after an `https`→`http` downgrade, `connect_timeout=30` / `timeout=0` / low-speed abort, HEAD→ranged GET fallback on 405/501, `Content-Disposition` name extraction (final component only, sanitised, fallback to URL segment then `download`), 4xx/5xx → `http_error`, 401/403 → `auth_rejected` (FR-016, FR-026, FR-036, research.md R2/R3)
- [X] T007 [P] Unit tests for the limiting sink in `apps/files/tests/Feeds/Transfer/LimitedSinkTest.php`: SHA-256 equals `hash()` of the full content, write returns 0 and records `too_large` once the max size is passed, records `budget_reached` when the reservation fails, heartbeat callback throttled to 30 s, temp file removed on close/failure (FR-006, FR-035, SC-008)
- [X] T008 [P] DB tests (`@group DB`) for atomic budget reservation in `apps/files/tests/Feeds/Transfer/BudgetServiceTest.php`: insert-on-first-use, conditional reservation never exceeds the budget, budget 0 means unlimited, `canStart()` uses announced size else last size else 0, removal of rows older than 7 days (FR-035)
- [X] T009 [P] DB tests for `FeedUsageMapper` (unique per user and day, reserve/insert race, `deleteOlderThan`) in `apps/files/tests/Db/FeedUsageMapperTest.php`
- [X] T010 [P] Unit tests for URL redaction (`scheme://host[:port]/path`, user-info and query values removed, fragment dropped) in `apps/files/tests/Feeds/Net/UrlRedactorTest.php`
- [X] T011 [P] Unit tests for permission checks in `apps/files/tests/Feeds/FeedPermissionServiceTest.php`: add-from-link needs CREATE; feeds need CREATE+UPDATE; refused on federated shares, team folders, external storage and with per-user-key encryption (master key allowed); creator check fails for disabled/unknown users; folder resolved in the acting user's view (FR-001, FR-028, FR-029, FR-033)
- [X] T012 [P] Unit tests for the event fan-out helpers in `apps/files/tests/Feeds/FeedEventPublisherTest.php`: audit helper dispatches `CriticalActionPerformedEvent` with `obfuscateParameters=false`; notification helper creates one notification per distinct recipient; member resolution = folder owner + `IShareManager::getAccessList()` users filtered through the feed permission check; secret-looking parameters are rejected by an assertion guard

### Implementation for Foundational

- [X] T013 Create migration `apps/files/lib/Migration/Version4000Date20261212000000.php` creating all three tables with the columns, types, nullability, defaults and indexes of data-model.md: `Feed.id`, `Feed.folder_id`, `Feed.owner_id`, `Feed.creator_id`, `Feed.name`, `Feed.source_url`, `Feed.file_id`, `Feed.file_name`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.signing_secret`, `Feed.trigger_token_hash`, `Feed.trigger_token`, `Feed.schedule_type`, `Feed.schedule_minute`, `Feed.schedule_hour`, `Feed.schedule_weekday`, `Feed.timezone`, `Feed.next_run_at`, `Feed.paused`, `Feed.pause_reason`, `Feed.fail_count`, `Feed.run_state`, `Feed.run_heartbeat`, `Feed.run_pending`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_error`, `Feed.last_size`, `Feed.last_content_hash`, `Feed.created_at`, `Feed.updated_at` (indexes per data-model.md §1 *Indexes*); `LinkImport.id`, `LinkImport.user_id`, `LinkImport.folder_id`, `LinkImport.source_url`, `LinkImport.file_name`, `LinkImport.auth_type`, `LinkImport.auth_secret`, `LinkImport.status`, `LinkImport.bytes_total`, `LinkImport.bytes_done`, `LinkImport.result_file_id`, `LinkImport.error_code`, `LinkImport.created_at`, `LinkImport.updated_at`; `FeedUsage.id`, `FeedUsage.user_id`, `FeedUsage.day`, `FeedUsage.bytes` with unique index `files_feed_usage_ud`. Task-specific narrowing: index names ≤ 27 chars and booleans declared nullable with default `false` for Oracle compatibility (research.md R14); the "unique where not null" rule of `Feed.file_id` is enforced in `FeedMapper` (T054) because partial unique indexes are not portable
- [X] T014 [P] Create entity `apps/files/lib/Db/FeedUsage.php` and mapper `apps/files/lib/Db/FeedUsageMapper.php` (atomic conditional `UPDATE … WHERE bytes + :n <= :budget`, insert-on-first-use with unique-violation retry, `deleteOlderThan(int $day)`) for data-model.md `FeedUsage.user_id`, `FeedUsage.day` (UTC `YYYYMMDD`), `FeedUsage.bytes` (makes T009 pass)
- [X] T015 [P] Implement typed settings service `apps/files/lib/Feeds/FeedSettings.php` (getters via `IAppConfig`/lexicon, `validate(array $partial): void` throwing a field-scoped exception, `isLinkImportEnabled()`, `areFeedsEnabled()` = master switch AND feeds switch, `matchesInternalHost(string $host)`) enforcing data-model.md `FeedSettings.link_import_enabled`, `FeedSettings.feeds_enabled`, `FeedSettings.feeds_internal_hosts`, `FeedSettings.link_import_max_size`, `FeedSettings.link_import_daily_budget`, `FeedSettings.feeds_min_interval` (makes T004 pass)
- [X] T016 [P] Implement `apps/files/lib/Feeds/Net/UrlRedactor.php` (makes T010 pass)
- [X] T017 Implement `apps/files/lib/Feeds/Net/AddressGuard.php`: URL parsing for data-model.md `Feed.source_url` / `LinkImport.source_url` rules (scheme, host, no user-info, length), DNS resolution like `OC\Http\Client\DnsPinMiddleware` (A/AAAA/CNAME, IP literals used directly), classification via `OC\Net\IpAddressClassifier` (+ `getMappedIpv4()`) and `OC\Net\HostnameClassifier`, host list matching through `FeedSettings`; returns a `CheckedAddress` value object (scheme, host, port, list of allowed IPs) or throws `UnreachableAddressException` with error code `unreachable` / `unsupported_scheme` / `credentials_in_url` / `invalid_url` (depends on T015; makes T005 pass)
- [X] T018 Implement `apps/files/lib/Feeds/Transfer/BudgetService.php` (`remaining(string $uid)`, `canStart(string $uid, ?int $expected)`, `reserve(string $uid, int $bytes): bool`, `cleanup()`), charging per data-model.md `FeedUsage.bytes` and `FeedSettings.link_import_daily_budget` (depends on T014, T015; makes T008 pass)
- [X] T019 Implement PSR-7 sink `apps/files/lib/Feeds/Transfer/LimitedSink.php` wrapping an `ITempManager` temp file: incremental SHA-256, max-size check against `FeedSettings.link_import_max_size`, per-chunk `BudgetService::reserve()`, throttled heartbeat/progress callback, `getFailure(): ?FailureCode`, `getHash()`, `getSize()`, temp file cleanup in `close()` (depends on T018; makes T007 pass)
- [X] T020 Implement `apps/files/lib/Feeds/Net/SourceFetcher.php` on top of `IClientService`: `probe(url, auth, savedSource)` (HEAD / ranged GET → reachable, suggested name, announced size, error) and `download(url, auth, savedSource, LimitedSink)` with manual redirects, per-hop `AddressGuard` + `CURLOPT_RESOLVE` pin, `nextcloud.allow_local_address=true`, `on_headers` refusal for non-2xx or announced size above max/remaining budget, auth scoping, timeouts per research.md R2 item 7; name suggestion through `IFilenameValidator::sanitizeFilename()` (depends on T017, T019; makes T006 pass)
- [X] T021 Implement `apps/files/lib/Feeds/FeedPermissionService.php` (`assertCanAddLink(IUser, int $folderId): Folder`, `assertCanManageFeeds(IUser, int $folderId): Folder`, `canManageFeeds(string $uid, int $folderId): bool`, `isFolderFeedEligible(Folder)`, `assertCreatorMayRun(Feed)`) resolving nodes via `IRootFolder::getUserFolder($uid)->getFirstNodeById()` and throwing a not-found exception for non-members (depends on T015; makes T011 pass)
- [X] T022 Implement fan-out helpers in `apps/files/lib/Feeds/FeedEventPublisher.php` (`audit(string $message, array $params)`, `notify(array $uids, string $subject, array $params, string $objectType, string $objectId)`, `getFeedMembers(int $folderId, string $ownerId): string[]`); story phases add the concrete event methods (depends on T021; makes T012 pass)
- [X] T023 Run `build/autoloaderchecker.sh` and commit the regenerated `apps/files/composer/composer/autoload_classmap.php` and `autoload_static.php`

**Checkpoint**: Foundation ready – network safety, limits, permissions and schema are in place and unit tested; user story implementation can now begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads a file from an HTTP(S) address into the current folder in the background, with pre-check, name suggestion, optional sign-in, placeholder progress and a success/failure notification (delivery slice 2).

**Independent Test**: With feeds disabled by the admin, add a file from a public address and from an admin-approved internal address into a personal folder and into a folder shared with upload permission; the file arrives with the expected name and content, a second add of the same name yields `name (2).ext`, and a notification is received (quickstart.md scenarios 1–5, 11).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T024 [P] [US1] DB tests for `LinkImportMapper` (find by id and user, stale rows query, delete finished rows) in `apps/files/tests/Db/LinkImportMapperTest.php`
- [X] T025 [P] [US1] Unit tests in `apps/files/tests/Feeds/LinkImportServiceTest.php`: `check()` delegates to fetcher and never writes; `create()` refuses when master switch off, folder not creatable, address refused, announced size too large or budget exhausted; `run()` writes via `getNonExistingName()` + `newFile()` as the requester (keep-both, never overwrites), user-chosen name wins over suggested name, too-large / budget / http errors leave no file, secret wiped and status final after run (US1 scenarios 1–6, FR-004–FR-007)
- [X] T026 [P] [US1] Unit tests for the queued job (`importId` argument, missing row is a no-op, delegates to `LinkImportService::run()`) in `apps/files/tests/BackgroundJob/ImportLinkTest.php`
- [X] T027 [P] [US1] Controller tests in `apps/files/tests/Controller/LinkImportControllerTest.php`: `POST /link/check` result shape, `POST /link/imports` 202 / 400 error codes / 403 `link_import_disabled` / 404 for read-only or unknown folder, `GET /link/imports/{id}` only for the requester (404 otherwise); response never contains sign-in values (contracts/ocs-api.md)
- [X] T028 [P] [US1] Extend `apps/files/tests/Notification/NotifierTest.php` for subjects `link_import_succeeded` and `link_import_failed` (translated reason per failure code)
- [X] T029 [P] [US1] Vitest spec for the menu entry `enabled()` logic (CREATE permission, capability on, not public share, not federated) in `apps/files/src/newMenu/addFromLink.spec.ts`
- [X] T030 [P] [US1] Vitest spec for the OCS client and placeholder polling (`checkLink`, `createLinkImport`, `getLinkImport`, poll stops on `done`/`failed`) in `apps/files/src/services/Feeds.spec.ts`

### Implementation for User Story 1

- [X] T031 [P] [US1] Create entity `apps/files/lib/Db/LinkImport.php` and mapper `apps/files/lib/Db/LinkImportMapper.php` for data-model.md `LinkImport.user_id`, `LinkImport.folder_id`, `LinkImport.source_url`, `LinkImport.file_name`, `LinkImport.auth_type`, `LinkImport.auth_secret`, `LinkImport.status`, `LinkImport.bytes_total`, `LinkImport.bytes_done`, `LinkImport.result_file_id`, `LinkImport.error_code`, `LinkImport.created_at`, `LinkImport.updated_at`; `jsonSerialize()` must exclude `LinkImport.auth_secret` (makes T024 pass)
- [X] T032 [US1] Implement `apps/files/lib/Feeds/LinkImportService.php`: `check()`, `create()` (permission via `FeedPermissionService::assertCanAddLink()`, guard, size and `BudgetService::canStart()` pre-checks, `ICrypto::encrypt()` of `LinkImport.auth_secret`, enqueue `ImportLink`), `run()` (status transitions of `LinkImport.status`, progress updates of `LinkImport.bytes_done` throttled to 2 s / 1 MiB, download into `LimitedSink`, write through the requester's view using `IUserSession::setVolatileActiveUser()`, keep-both name, map exceptions to `LinkImport.error_code`, wipe `LinkImport.auth_secret`, notify via publisher), `cleanup()` for finished rows (after fetch or 1 h) and stale rows (24 h) per `LinkImport.updated_at` (depends on T031; makes T025 pass)
- [X] T033 [US1] Implement queued job `apps/files/lib/BackgroundJob/ImportLink.php` (makes T026 pass)
- [X] T034 [US1] Add notification subjects `link_import_succeeded` / `link_import_failed` to `apps/files/lib/Notification/Notifier.php` and a `notifyLinkImport()` method to `apps/files/lib/Feeds/FeedEventPublisher.php` (makes T028 pass)
- [X] T035 [US1] Add response/request types (`FilesLinkCheck`, `FilesLinkImport`, `FilesAuth`) to `apps/files/lib/ResponseDefinitions.php`
- [X] T036 [US1] Implement `apps/files/lib/Controller/LinkImportController.php` (OCS, `#[ApiRoute]`, `#[NoAdminRequired]`, `#[UserRateLimit]` 30/60 for check and 20/60 for imports, error mapping per contracts/ocs-api.md *Common error mapping*); the `feedId` + `auth.type = keep` variant of `/link/check` is added in US3 (T073) (depends on T032, T035; makes T027 pass)
- [X] T037 [US1] Add the `files.link_import` capability (`enabled`, `feeds`, `max_size`, `min_interval`, logged-in users only) to `apps/files/lib/Capabilities.php` and cover it in `apps/files/tests/CapabilitiesTest.php` (create the test if missing)
- [X] T038 [US1] Call `LinkImportService::cleanup()` from a new `TimedJob` stub `apps/files/lib/BackgroundJob/FeedScheduler.php` (interval 300 s, `TIME_SENSITIVE`) and register it in `apps/files/appinfo/info.xml`; US2 extends this job with feed scheduling
- [X] T039 [P] [US1] Implement OCS client functions `checkLink`, `createLinkImport`, `getLinkImport`, `pollLinkImport` in `apps/files/src/services/Feeds.ts` using `@nextcloud/axios` + `generateOcsUrl` (makes T030 pass)
- [X] T040 [P] [US1] Create sign-in input component (none / username & password / token, optional "Saved — leave empty to keep" placeholder mode for edits) in `apps/files/src/components/AddFromLink/SourceAuthInput.vue`
- [X] T041 [US1] Create `apps/files/src/components/AddFromLink/AddFromLinkDialog.vue` (`NcDialog`: URL field with debounced check and "This address can't be reached from Nextcloud" message, editable suggested name, `SourceAuthInput`, **Add** button; feed section slot left for US2) (depends on T039, T040)
- [X] T042 [US1] Create menu entry `apps/files/src/newMenu/addFromLink.ts` (`enabled()` per contracts/ui-and-events.md, opens the dialog, emits a loading placeholder node via `files:node:created`, polls every 2 s, replaces it with the real node or removes it on failure) and register it in `apps/files/src/init.ts` (depends on T041; makes T029 pass)
- [X] T043 [US1] Regenerate `apps/files/openapi.json` (`composer run openapi`) and the generated TypeScript types used by `apps/files/src/services/Feeds.ts`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Keep a file in a folder up to date on a schedule (Priority: P1)

**Goal**: *Keep this up to date* turns a link into a feed with an hourly/daily/weekly/triggered schedule; the first run starts immediately, later runs replace the file in place only when content changed, five consecutive failures pause the feed (delivery slice 3).

**Independent Test**: Create a daily feed on a test source, change the source content, run the schedule; the same file id/share link holds the new content and the old content is a version; run again unchanged – no new version, no mtime change (quickstart.md scenarios 6–8, 18, 20, 22 first half).

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Unit tests for next-run computation in `apps/files/tests/Feeds/ScheduleTest.php`: hourly at minute of creation, daily at time, weekly on ISO weekday, DST spring-forward/fall-back in `Europe/Berlin`, `triggered` → null, interval vs `feeds_min_interval` (FR-008, FR-009)
- [X] T045 [P] [US2] DB tests for `FeedMapper` in `apps/files/tests/Db/FeedMapperTest.php`: `findDue()` uses (`paused`, `next_run_at`), `findByFolder()`, `findByFileId()`, `findByCreator()`, atomic `claimRun()` (stale heartbeat after 10 min), `releaseRun()`, atomic `markPending()`/`clearPending()`, uniqueness of non-null `file_id`
- [X] T046 [P] [US2] Unit tests in `apps/files/tests/Feeds/FeedServiceTest.php` for `create()`: feeds switch off → refused, folder not eligible (team folder / external) → refused, interval below minimum → `interval_too_short`, invalid name → `invalid_name`, timezone from creator's `core/timezone` else instance default, sign-in encrypted, first run enqueued with start `create`; and `recordResult()`: fail count reset/increment/unchanged per result, 5th consecutive failure pauses with reason `failures` and notifies creator + owner
- [X] T047 [P] [US2] Unit tests in `apps/files/tests/Feeds/FeedRunnerTest.php`: run-time creator check (disabled user / lost permission → pause `creator_lost_access`, no fetch; FR-029), feeds or master switch off → no run, budget pre-check → `skipped:budget` + notification, first write uses keep-both name and stores `file_id`, unchanged hash → no write and no mtime change, changed hash → `putContent()` on the node fetched **by `file_id` only** under exclusive lock, `LockedException` → `file_locked`, quota → `no_space`, `ForbiddenException` → `forbidden`, partial download never reaches the folder, `file_name` mirrors renames inside the folder, run claim prevents a second concurrent run (FR-010, FR-011, FR-019, FR-031)
- [X] T048 [P] [US2] Unit tests for the jobs in `apps/files/tests/BackgroundJob/RunFeedTest.php` (argument handling, claim lost → exit, pending flag cleared) and `apps/files/tests/BackgroundJob/FeedSchedulerTest.php` (enqueues due feeds once, advances `next_run_at` even while switches are off, housekeeping: usage cleanup, link import cleanup, feeds whose folder no longer exists anywhere are deleted)
- [X] T049 [P] [US2] Controller tests for `POST /feeds` (201 shape of `FeedResponse` without secrets, 400 codes, 403 `feeds_disabled` / `folder_not_allowed`, 404 for read-only callers) in `apps/files/tests/Controller/FeedControllerTest.php`
- [X] T050 [P] [US2] Unit tests for the file-deletion part of the lifecycle listener (feed file deleted → feed deleted; folder moved/renamed → no change) in `apps/files/tests/Listener/FeedLifecycleListenerTest.php`
- [X] T051 [P] [US2] Extend `apps/files/tests/Notification/NotifierTest.php` for `feed_run_failed`, `feed_paused` (reason `failures`) and `feed_budget_reached`
- [X] T052 [P] [US2] Vitest spec for `FeedScheduleInput.vue` (options below `min_interval` hidden, `triggered` always shown, emitted `Schedule` objects match contracts/ocs-api.md) in `apps/files/src/components/AddFromLink/FeedScheduleInput.spec.ts`

### Implementation for User Story 2

- [X] T053 [P] [US2] Create entity `apps/files/lib/Db/Feed.php` for all data-model.md §1 columns (`Feed.folder_id` … `Feed.updated_at`); secrets `Feed.auth_secret`, `Feed.signing_secret`, `Feed.trigger_token` are excluded from any serialisation
- [X] T054 [US2] Create mapper `apps/files/lib/Db/FeedMapper.php` with the queries of T045; `claimRun()` implements the atomic claim on `Feed.run_state` / `Feed.run_heartbeat`, `markPending()` the atomic flag on `Feed.run_pending`, `findDue()` the index on `Feed.paused` + `Feed.next_run_at`, and inserts/updates guard the "unique where not null" rule of `Feed.file_id` (depends on T053; makes T045 pass)
- [X] T055 [P] [US2] Implement `apps/files/lib/Feeds/Schedule.php` (value object + `nextRun(DateTimeImmutable $after): ?int`, `intervalSeconds()`, `fromRequest(array)` validating data-model.md `Feed.schedule_type`, `Feed.schedule_minute`, `Feed.schedule_hour`, `Feed.schedule_weekday`, `Feed.timezone` against `FeedSettings.feeds_min_interval`) (makes T044 pass)
- [X] T056 [US2] Implement `apps/files/lib/Feeds/FeedService.php` with `create()`, `enqueueRun(Feed, RunStart, ?string $actor, ?string $ip, ?string $url, ?string $name)` (uses `markPending()`; at most one follow-up), `recordResult()` (updates `Feed.last_run_at`, `Feed.last_result`, `Feed.last_error`, `Feed.last_size`, `Feed.last_content_hash`, `Feed.fail_count`; pauses at 5 with `Feed.pause_reason = failures`), `pause()` used by system paths; validation of `Feed.source_url`, `Feed.file_name`, `Feed.name`, `Feed.auth_type`, `Feed.auth_secret` per data-model.md *Validation rules*; `Feed.owner_id` from the folder's storage owner (depends on T054, T055; makes T046 pass)
- [X] T057 [US2] Implement `apps/files/lib/Feeds/FeedRunner.php`: claim → `FeedPermissionService::assertCreatorMayRun()` → switches → budget pre-check (expected size per FR-035) → `SourceFetcher::download()` into `LimitedSink` (heartbeat refreshes `Feed.run_heartbeat`) → compare with `Feed.last_content_hash` → first write (keep-both, set `Feed.file_id`) or locked in-place `putContent()` via the creator's view → `FeedService::recordResult()` → release; per-run `url`/`name` overrides are accepted as parameters but only wired in US4 (depends on T056; makes T047 pass)
- [X] T058 [US2] Implement queued job `apps/files/lib/BackgroundJob/RunFeed.php` with arguments of data-model.md `FeedRun.feedId`, `FeedRun.start`, `FeedRun.actor`, `FeedRun.ip`, `FeedRun.url`, `FeedRun.name` (depends on T057)
- [X] T059 [US2] Extend `apps/files/lib/BackgroundJob/FeedScheduler.php` to enqueue due feeds via `FeedService::enqueueRun(…, RunStart::Schedule)`, advance `Feed.next_run_at`, skip while switches are off, and run housekeeping (`BudgetService::cleanup()`, orphaned feeds whose folder is gone from filecache and trash) (depends on T056, T058; makes T048 pass)
- [X] T060 [US2] Create `apps/files/lib/Listener/FeedLifecycleListener.php` handling `NodeDeletedEvent` for feed files (delete feed) and register it in `apps/files/lib/AppInfo/Application.php` (makes T050 pass)
- [X] T061 [US2] Add notification subjects `feed_run_failed`, `feed_paused` (failures), `feed_budget_reached` to `apps/files/lib/Notification/Notifier.php` and corresponding methods to `apps/files/lib/Feeds/FeedEventPublisher.php`, called from `FeedService`/`FeedRunner` (makes T051 pass)
- [X] T062 [US2] Add `FilesFeed` / `FilesSchedule` types to `apps/files/lib/ResponseDefinitions.php` and a feed→`FeedResponse` serializer (`apps/files/lib/Feeds/FeedResponseFormatter.php`) that exposes only `authType` and `hasSigningSecret` (FR-014)
- [X] T063 [US2] Implement `apps/files/lib/Controller/FeedController.php` with `GET /feeds?folderId=` (needed to show the created feed) and `POST /feeds` (`#[NoAdminRequired]`, `#[UserRateLimit(limit: 60, period: 60)]`, permission check before any action) (depends on T056, T062; makes T049 pass)
- [X] T064 [P] [US2] Create `apps/files/src/components/AddFromLink/FeedScheduleInput.vue` (makes T052 pass)
- [X] T065 [US2] Add the *Keep this up to date* section and **Create feed** button to `apps/files/src/components/AddFromLink/AddFromLinkDialog.vue` (shown only when the `feeds` capability is on and the folder has CREATE+UPDATE and is not team folder/external) and `createFeed()`/`listFeeds()` to `apps/files/src/services/Feeds.ts` (depends on T064)
- [X] T066 [US2] Regenerate `apps/files/openapi.json` and the TypeScript types; run `build/autoloaderchecker.sh`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Look after the team's feeds (Priority: P2)

**Goal**: Every member with upload+edit permission sees all feeds of a folder in a **Feeds** sidebar tab and can edit, run, pause, resume and delete them without seeing saved sign-in; editing what a feed fetches or resuming makes the member the creator (delivery slice 4).

**Independent Test**: User A creates a feed with saved sign-in in a folder shared with user B (upload+edit); B sees it, edits its path on the same host, runs, pauses, resumes and deletes it without ever seeing the sign-in; read-only user C sees nothing and gets 404 (quickstart.md scenarios 9, 10).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Extend `apps/files/tests/Feeds/FeedServiceTest.php` with the data-model.md *Edit rules* table: same source + empty sign-in → kept; source change without sign-in → `auth_required`; new sign-in / `none` → replaced / cleared; URL / sign-in / file name change by non-creator → editor becomes creator with refreshed timezone and next run; display name / schedule change → creator unchanged; `pause()` manual, `resume()` → caller becomes creator and `fail_count = 0` after permission check; `delete()` keeps the file; `runNow()` refused when paused
- [X] T068 [P] [US3] Extend `apps/files/tests/Controller/FeedControllerTest.php` for `PUT /feeds/{id}`, `DELETE /feeds/{id}`, `POST /feeds/{id}/run` (202, repeated → 202, paused → 400), `/pause`, `/resume`; 404 for read-only users and unknown ids; sign-in never in responses
- [X] T069 [P] [US3] Extend `apps/files/tests/Controller/LinkImportControllerTest.php` for `/link/check` with `feedId` + `auth.type = keep` (uses saved sign-in only when the source is unchanged, 404 when caller lacks feed permission)
- [X] T070 [P] [US3] Vitest spec for the tab in `apps/files/src/views/FeedsSidebarTab.spec.ts` (renders list fields of FR-037, action buttons call the client, sign-in placeholder shown in edit, tab disabled without CREATE+UPDATE or on public shares)

### Implementation for User Story 3

- [X] T071 [US3] Add `update()`, `pause()`, `resume()`, `delete()`, `runNow()` to `apps/files/lib/Feeds/FeedService.php` implementing data-model.md *Edit rules* and *State transitions* for `Feed.source_url`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.file_name`, `Feed.name`, `Feed.creator_id`, `Feed.timezone`, `Feed.next_run_at`, `Feed.paused`, `Feed.pause_reason`, `Feed.fail_count`; a `file_name` edit renames the existing `Feed.file_id` node only if the new name is free (makes T067 pass)
- [X] T072 [US3] Add `PUT /feeds/{id}`, `DELETE /feeds/{id}`, `POST /feeds/{id}/run`, `/pause`, `/resume` to `apps/files/lib/Controller/FeedController.php`, each resolving the feed then calling `FeedPermissionService::assertCanManageFeeds()` before acting (depends on T071; makes T068 pass)
- [X] T073 [US3] Support `feedId` + `auth.type = keep` in `apps/files/lib/Controller/LinkImportController.php` and `apps/files/lib/Feeds/LinkImportService.php::check()` (makes T069 pass)
- [X] T074 [P] [US3] Add `updateFeed`, `deleteFeed`, `runFeed`, `pauseFeed`, `resumeFeed` to `apps/files/src/services/Feeds.ts`
- [X] T075 [US3] Create `apps/files/src/views/FeedsSidebarTab.vue` (list with name, source host, schedule incl. time zone, last run time/result/size, next run, creator; Edit dialog reusing `SourceAuthInput` in keep mode and `FeedScheduleInput`; Run now / Pause / Resume / Delete with confirmation) (depends on T074; makes T070 pass)
- [X] T076 [US3] Register the tab via `registerSidebarTab()` in `apps/files/src/sidebar/feedsTab.ts` (folders only, CREATE+UPDATE, not public share, `feeds` capability) and import it from `apps/files/src/init.ts`

**Checkpoint**: User Stories 1, 2 and 3 work independently

---

## Phase 6: User Story 4 - Start a feed run from a build system (Priority: P2)

**Goal**: *When triggered* feeds get an unguessable trigger address that a CI job can call without a session, optionally with a same-source per-run URL and a file name, optionally HMAC-signed, rate limited per feed and per IP (delivery slice 5).

**Independent Test**: Create a triggered feed, `curl -X POST` its trigger address from a shell → 202 and a run follows; repeat with a same-host artefact URL, with another host (400), with a signing secret (correct 202 / wrong 401), loop 40 calls (429 after 30), regenerate and call the old address (404) (quickstart.md scenarios 12–17).

### Tests for User Story 4 ⚠️

- [X] T077 [P] [US4] Unit tests for signature verification (`sha256=` prefix, HMAC over `timestamp + "." + rawBody`, empty body, ±300 s window, `hash_equals`) in `apps/files/tests/Feeds/TriggerSignatureTest.php`
- [X] T078 [P] [US4] Controller tests in `apps/files/tests/Controller/FeedTriggerControllerTest.php` covering the full response matrix and check order of contracts/trigger-endpoint.md: unknown / regenerated / paused / deleted / switches off → identical 404 body + brute-force attempt registered; per-feed limit 30/min → 429; signature 401 cases; body > 8 KiB, unknown keys, `other_source`, `unreachable`, `invalid_name` (`/`, `\`, `..`, invalid), `name_taken` → 400 and nothing queued; valid → 202 and exactly one pending run; response never contains feed id or secrets
- [X] T079 [P] [US4] Extend `apps/files/tests/Feeds/FeedServiceTest.php` for trigger tokens (generated when a feed becomes `triggered`, cleared when it stops, regenerate replaces hash and ciphertext, lookup by `sha256` + `hash_equals`) and signing secret set (min. 16 chars) / replace / remove
- [X] T080 [P] [US4] Extend `apps/files/tests/Feeds/FeedRunnerTest.php` for per-run overrides: override URL re-checked by `AddressGuard` at run time and must keep the saved (scheme, host, port), saved address unchanged, rename to the override name after a successful download only, name taken by another node at run time → `name_conflict` with no other file touched
- [X] T081 [P] [US4] Extend `apps/files/tests/Controller/FeedControllerTest.php` for `POST /feeds/{id}/trigger-token` (only triggered feeds) and `PUT /feeds/{id}/signing-secret` (value never returned, `hasSigningSecret` toggles)

### Implementation for User Story 4

- [X] T082 [P] [US4] Implement `apps/files/lib/Feeds/TriggerSignature.php` (makes T077 pass)
- [X] T083 [US4] Add trigger token and signing secret handling to `apps/files/lib/Feeds/FeedService.php`: token from `ISecureRandom` (43 alphanumeric chars) stored in data-model.md `Feed.trigger_token_hash` and `Feed.trigger_token`, signing secret in `Feed.signing_secret` (task narrowing: minimum 16 characters, per contracts/ocs-api.md); `findActiveByToken()`, `regenerateToken()`, `setSigningSecret()`; schedule changes to/from `triggered` create/clear the token; `FeedResponseFormatter` exposes `triggerUrl` built with `IURLGenerator::linkToRouteAbsolute()` (makes T079 pass)
- [X] T084 [US4] Wire per-run `url`/`name` overrides into `apps/files/lib/Feeds/FeedRunner.php` (same-source check, run-time `AddressGuard`, rename via `$file->move()` after a successful download, update `Feed.file_name`) (makes T080 pass)
- [X] T085 [US4] Implement `apps/files/lib/Controller/FeedTriggerController.php` (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[FrontpageRoute(verb: 'POST', url: '/api/v1/feeds/trigger/{token}')]`, `#[AnonRateLimit(limit: 120, period: 60)]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`, per-feed `ILimiter::registerAnonRequest('files_feed_trigger_' . $id, 30, 60, 'feed')`, raw body from `php://input`, check order per contract, `FeedService::enqueueRun(…, RunStart::Trigger, ip: IRequest::getRemoteAddress())`, JSON responses without session) (depends on T082, T083, T084; makes T078 pass)
- [X] T086 [US4] Add `POST /feeds/{id}/trigger-token` and `PUT /feeds/{id}/signing-secret` to `apps/files/lib/Controller/FeedController.php` (makes T081 pass)
- [X] T087 [P] [US4] Add `regenerateTriggerToken` and `setSigningSecret` to `apps/files/src/services/Feeds.ts`
- [X] T088 [US4] Extend `apps/files/src/views/FeedsSidebarTab.vue` with the trigger address (copy via clipboard, *Regenerate trigger address* with confirmation) and *Advanced → Signing secret* (set/replace/remove, shows only "set"/"not set"); extend `apps/files/src/views/FeedsSidebarTab.spec.ts` accordingly (depends on T087)
- [X] T089 [US4] Regenerate `apps/files/openapi.json` and TypeScript types; run `build/autoloaderchecker.sh`

**Checkpoint**: Triggered feeds work end to end from a shell

---

## Phase 7: User Story 5 - Admin controls and reaching internal systems (Priority: P2)

**Goal**: Admins configure the master switch, feeds switch, internal hosts list, max file size, daily budget and minimum interval in *Admin settings → Files*, every change is validated and audit-logged with old/new value, and the switches take effect everywhere (delivery slice 6, settings part).

**Independent Test**: Change each setting and verify its effect on the dialog, scheduled runs and the audit log; a listed internal host is reachable while an unlisted one is refused, without touching `allow_local_remote_servers` (quickstart.md scenarios 3, 4, 20, 21).

### Tests for User Story 5 ⚠️

- [X] T090 [P] [US5] Controller tests in `apps/files/tests/Controller/FeedSettingsControllerTest.php`: GET shape; PUT partial update; first invalid field → 400 with `field` + `error` and nothing saved; one audit event per changed key with old and new value; unchanged keys produce no audit event
- [X] T091 [P] [US5] Unit tests for the admin initial state in `apps/files/tests/Settings/AdminSettingsTest.php` (feed settings provided to the frontend)
- [X] T092 [P] [US5] Switch-enforcement tests: master switch off → `LinkImportController` 403 `link_import_disabled`, `FeedController` 403, capability `enabled=false`; feeds off → `POST /feeds` 403 `feeds_disabled`, capability `feeds=false`; existing feeds keep their state and resume running when switched back on — add cases to `apps/files/tests/Controller/LinkImportControllerTest.php`, `apps/files/tests/Controller/FeedControllerTest.php` and `apps/files/tests/BackgroundJob/FeedSchedulerTest.php`
- [X] T093 [P] [US5] Vitest spec for `apps/files/src/components/FeedsAdminSection.spec.ts` (unit conversion GiB↔bytes, host list one per line, inline validation errors from the API)

### Implementation for User Story 5

- [X] T094 [US5] Implement admin-only `apps/files/lib/Controller/FeedSettingsController.php` (`GET`/`PUT /feeds/settings`, `PUT` with `#[PasswordConfirmationRequired]`) validating through `FeedSettings::validate()` all of data-model.md `FeedSettings.link_import_enabled`, `FeedSettings.feeds_enabled`, `FeedSettings.feeds_internal_hosts`, `FeedSettings.link_import_max_size`, `FeedSettings.link_import_daily_budget`, `FeedSettings.feeds_min_interval`, saving, and emitting an audit entry per changed key via `FeedEventPublisher` (makes T090 pass)
- [X] T095 [US5] Provide the feed settings as initial state in `apps/files/lib/Settings/AdminSettings.php` (makes T091 pass)
- [X] T096 [US5] Make sure every entry point checks the switches before acting (`LinkImportService`, `FeedService::create()`/`update()`/`resume()`/`runNow()`, `FeedScheduler`, `FeedTriggerController`, `apps/files/lib/Capabilities.php`) and fix any gap found by T092 (makes T092 pass)
- [X] T097 [P] [US5] Create `apps/files/src/components/FeedsAdminSection.vue` (`NcSettingsSection` "Add from link and feeds": two switches, textarea for internal hosts, size/budget inputs in GiB, minimum interval select) and add `getFeedSettings`/`saveFeedSettings` to `apps/files/src/services/Feeds.ts` (makes T093 pass)
- [X] T098 [US5] Include `FeedsAdminSection` in `apps/files/src/views/SettingsAdmin.vue`
- [X] T099 [US5] Regenerate `apps/files/openapi.json`; run `build/autoloaderchecker.sh`

**Checkpoint**: Admin controls fully effective and audited

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P3)

**Goal**: A feed pauses and all folder members are notified when its creator loses access (share removed/expired/reduced, group removal, account disabled/deleted), when the folder is trashed or the file is moved out; any member resuming takes it over (delivery slice 7, lifecycle part).

**Independent Test**: User A creates a feed in user C's folder; remove A's share (separately: lower permission, remove from group, expire share, disable A, delete A); each time the feed pauses before its next run and members are notified; user B resumes it and becomes creator (quickstart.md scenarios 19, 22).

### Tests for User Story 6 ⚠️

- [X] T100 [P] [US6] Extend `apps/files/tests/Listener/FeedLifecycleListenerTest.php`: `ShareDeletedEvent` and `UserRemovedEvent` re-check affected creators and pause with `creator_lost_access`; `UserChangedEvent` (`enabled` → false) and `BeforeUserDeletedEvent` pause **all** feeds of that creator without reassigning them; `NodeDeletedEvent` of a folder into the trash → `folder_trashed`; `NodeRenamedEvent` of a feed file out of its folder → `file_moved_out`; rename inside the folder and folder moves → no change; feeds of unaffected creators untouched
- [X] T101 [P] [US6] Extend `apps/files/tests/Notification/NotifierTest.php` for `feed_paused` with reasons `creator_lost_access` ("… because {person} no longer has access. Resume it to take it over."), `folder_trashed`, `file_moved_out`, sent to all remaining members
- [X] T102 [P] [US6] Extend `apps/files/tests/Feeds/FeedRunnerTest.php` for US6 scenario 3: permission removed through a path without an event (share expiry, permission reduction) → paused at run start with member notification, nothing fetched, `Feed.last_result = paused:lost_access`

### Implementation for User Story 6

- [X] T103 [US6] Extend `apps/files/lib/Listener/FeedLifecycleListener.php` with the user, group, share and node events of research.md R10 and register them in `apps/files/lib/AppInfo/Application.php`; pausing sets data-model.md `Feed.paused`, `Feed.pause_reason`, `Feed.next_run_at` (null while paused) via `FeedService::pause()` (makes T100 pass)
- [X] T104 [US6] Add member notification for lost access / folder trashed / file moved out to `apps/files/lib/Feeds/FeedEventPublisher.php` and `apps/files/lib/Notification/Notifier.php`, and use it from `FeedRunner`'s run-time check (makes T101, T102 pass)
- [X] T105 [US6] Show the pause reason and a "Resume to take over" hint for paused feeds in `apps/files/src/views/FeedsSidebarTab.vue` (extend `FeedsSidebarTab.spec.ts`)

**Checkpoint**: No feed runs on behalf of someone without access

---

## Phase 9: User Story 7 - Everything is visible afterwards (Priority: P3)

**Goal**: Folder members see every link add, feed action and feed file update in Activity; admins find every feed change and run in the audit log, never with secrets or query values (delivery slices 6–7, Activity and audit parts).

**Independent Test**: Perform each feed action and a run of each start type (schedule, Run now, trigger) and verify the Activity and audit entries; grep the audit log and Activity for the sign-in, token and secret values – nothing found (quickstart.md scenario 23).

### Tests for User Story 7 ⚠️

- [X] T106 [P] [US7] Unit tests for the Activity provider in `apps/files/tests/Activity/FeedProviderTest.php`: every subject of contracts/ui-and-events.md *Activity* renders with rich parameters (actor, feed, file, host, creator, previous creator); unknown subjects throw `UnknownActivityException`
- [X] T107 [P] [US7] Extend `apps/files/tests/Feeds/FeedEventPublisherTest.php`: Activity published to every member with feed permission (not read-only members), object = folder; no Activity for `unchanged` runs (SC-010); audit entries for created/edited (changed field names, "sign-in changed", "signing secret changed", "trigger address regenerated")/deleted/paused/resumed/run/one-off download with the parameters of contracts/ui-and-events.md *Admin audit log*; source logged through `UrlRedactor`; serialised parameters never contain sign-in, token or secret values
- [X] T108 [P] [US7] Extend `apps/files/tests/Feeds/FeedServiceTest.php`, `apps/files/tests/Feeds/FeedRunnerTest.php` and `apps/files/tests/Feeds/LinkImportServiceTest.php` to assert the publisher is called once per action/run with the right start type (`schedule`, `manual` with user, `trigger` with client IP, `create`)

### Implementation for User Story 7

- [X] T109 [P] [US7] Create `apps/files/lib/Activity/FeedProvider.php` and `apps/files/lib/Activity/Settings/FeedChanged.php` (type `files_feeds`, stream on, mail off) and register both in `apps/files/appinfo/info.xml` (makes T106 pass)
- [X] T110 [US7] Add Activity and audit methods to `apps/files/lib/Feeds/FeedEventPublisher.php` (`linkAdded`, `feedCreated`, `feedEdited`/`feedTakenOver` with changed field names, `feedPaused`, `feedResumed`, `feedDeleted`, `feedFileUpdated`, `runFinished`, `linkImportFinished`) (makes T107 pass)
- [X] T111 [US7] Call the publisher from `apps/files/lib/Feeds/FeedService.php`, `apps/files/lib/Feeds/FeedRunner.php`, `apps/files/lib/Feeds/LinkImportService.php` and `apps/files/lib/Listener/FeedLifecycleListener.php` (makes T108 pass)
- [X] T112 [US7] Run `build/autoloaderchecker.sh`

**Checkpoint**: All user stories are independently functional and observable

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Integration tests, static analysis and live validation across all stories

- [X] T113 [P] Behat context `build/integration/features/bootstrap/FeedsContext.php` (OCS helpers for link check/import, feed CRUD, trigger calls with optional signature, admin settings) and add it to the `files` suite (`->addContext(...)`) in `build/integration/behat.php`
- [X] T114 Behat feature `build/integration/files_features/feeds.feature` covering the permission matrix (owner, upload+edit member, read-only member, public link visitor), the trigger HTTP contract (202/400/401/404/429) and switch behaviour, using a source server on a private network listed as internal host (research.md R15) (depends on T113)
- [X] T115 [P] Run Psalm (`composer run psalm`) and php-cs-fixer (`composer run cs:fix`) on `apps/files/lib` and `apps/files/tests` and fix findings
- [X] T116 [P] Run ESLint/stylelint and `npx vitest run apps/files/src` and fix findings
- [X] T117 Verify `apps/files/openapi.json` is up to date with `build/openapi-checker.sh` and that `build/autoloaderchecker.sh` reports no diff
- [X] T118 Run the PHP suites on both databases: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests`
- [X] T119 Security review pass over `apps/files/lib/Feeds/Net/`, `apps/files/lib/Controller/FeedTriggerController.php` and all serialisers: no secret in responses/logs/exceptions, every controller checks permissions before acting, every connection and redirect goes through `AddressGuard` (SC-006, SC-007); report any vulnerability to the contributor for HackerOne, not as a GitHub issue
- [X] T120 Walk through all 23 scenarios of `specs/001-folder-feeds/quickstart.md` on a live instance and record the outcome for the contributor
- [X] T121 Prepare the stacked PR split along plan.md *Delivery slices* (Phase 2 → US1 → US2 → US3 → US4 → US5 → US6+US7) with `feat(files): …` commits carrying the `Assisted-by:` trailer and no agent `Signed-off-by`; remind the contributor to open the discussion ticket first

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies – can start immediately
- **Foundational (Phase 2)**: Depends on Setup – BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2 (Phase 4)**: Depends on Foundational; reuses US1's dialog (T041), `SourceAuthInput` (T040), `Feeds.ts` (T039), `ResponseDefinitions.php` (T035) and the `FeedScheduler` stub (T038)
- **US3 (Phase 5)**: Depends on US2 (feeds must exist)
- **US4 (Phase 6)**: Depends on US2; UI parts (T088) depend on US3's tab (T075)
- **US5 (Phase 7)**: Backend parts depend on Foundational only; T092/T096 verify switch handling in US1–US4 code, so run after the stories that exist at that time
- **US6 (Phase 8)**: Depends on US2 (listener, runner) and US3 (resume = take-over)
- **US7 (Phase 9)**: Depends on US1–US3 (call sites); trigger start type needs US4
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependency Graph

```text
Setup → Foundational ─┬─> US1 (MVP) ──> US2 ──┬─> US3 ──┬─> US4 (UI part)
                      │                       │         └─> US6
                      │                       └─> US4 (backend)
                      └─> US5 (backend; switch checks re-verified after each story)
US1..US4 ──> US7 ──> Polish
```

### Within Each User Story

- Tests are written first and must fail before implementation
- Entities/mappers before services, services before jobs and controllers, controllers before frontend clients and components
- OpenAPI regeneration and autoloader check close each story
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 and T003
- Foundational: all tests T004–T012 in parallel; then T014, T015, T016 in parallel; T017–T022 follow their listed dependencies
- US1: tests T024–T030 in parallel; T031, T039, T040 in parallel
- US2: tests T044–T052 in parallel; T053, T055, T064 in parallel
- US3: tests T067–T070 in parallel; T074 in parallel with backend T071–T073
- US4: tests T077–T081 in parallel; T082 and T087 in parallel
- US5: tests T090–T093 in parallel; frontend T097 in parallel with backend T094–T096; US5 backend can be developed alongside US1
- US6/US7: tests in parallel; T109 in parallel with T103
- Polish: T113, T115, T116 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "DB tests for LinkImportMapper in apps/files/tests/Db/LinkImportMapperTest.php"
Task: "Unit tests in apps/files/tests/Feeds/LinkImportServiceTest.php"
Task: "Unit tests for the queued job in apps/files/tests/BackgroundJob/ImportLinkTest.php"
Task: "Controller tests in apps/files/tests/Controller/LinkImportControllerTest.php"
Task: "Vitest spec in apps/files/src/newMenu/addFromLink.spec.ts"

# Then the independent building blocks:
Task: "Create LinkImport entity and mapper in apps/files/lib/Db/"
Task: "Implement OCS client functions in apps/files/src/services/Feeds.ts"
Task: "Create SourceAuthInput.vue in apps/files/src/components/AddFromLink/"
```

## Parallel Example: User Story 2

```bash
Task: "Unit tests for next-run computation in apps/files/tests/Feeds/ScheduleTest.php"
Task: "DB tests for FeedMapper in apps/files/tests/Db/FeedMapperTest.php"
Task: "Unit tests in apps/files/tests/Feeds/FeedRunnerTest.php"
Task: "Vitest spec in apps/files/src/components/AddFromLink/FeedScheduleInput.spec.ts"

Task: "Create entity apps/files/lib/Db/Feed.php"
Task: "Implement apps/files/lib/Feeds/Schedule.php"
Task: "Create apps/files/src/components/AddFromLink/FeedScheduleInput.vue"
```

## Parallel Example: User Story 4

```bash
Task: "Unit tests in apps/files/tests/Feeds/TriggerSignatureTest.php"
Task: "Controller tests in apps/files/tests/Controller/FeedTriggerControllerTest.php"
Task: "Implement apps/files/lib/Feeds/TriggerSignature.php"
Task: "Add regenerateTriggerToken and setSigningSecret to apps/files/src/services/Feeds.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL – network safety and limits block all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1–5 and 11 on a live instance
5. Open as the first PRs of the stack (slice 1, then slice 2)

### Incremental Delivery

1. Setup + Foundational → slice 1 PR (backend only, tests)
2. US1 → slice 2 PR (MVP: Add from link)
3. US2 → slice 3 PR (scheduled feeds)
4. US3 → slice 4 PR (Feeds tab, shared management)
5. US4 → slice 5 PR (trigger)
6. US5 (+ US7 audit) → slice 6 PR (admin settings)
7. US6 + US7 Activity → slice 7 PR (lifecycle, Activity)

Each slice stays well below the "several thousand lines" guidance and is reviewable on its own.

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A on US1 → US2 → US3; Developer B on US5 backend, then US4 backend once US2's `FeedService` exists; Developer C on frontend pieces as their APIs land
3. US6 and US7 after US3

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps the task to its user story for traceability
- Decision recorded (no one available to confirm): tests are included for every story because the repository rules make them mandatory, even though the spec does not explicitly request TDD
- Decision recorded: the migration creates all three tables in Phase 2 (plan.md specifies one migration file), while the entities/mappers for `files_link_imports` and `files_feeds` are created in the story that first uses them
- Decision recorded: Activity and audit emission are concentrated in US7 (plan.md slices 6–7); US1–US4 deliver notifications only, so their independent tests do not depend on Activity
- Decision recorded: the run-time creator check (FR-029) is implemented in US2's runner (T057) because no feed may ever run without it; US6 adds event-driven pausing and member notifications on top
- Opening the discussion ticket and the PRs is up to the contributor; agents do not open them on their own initiative
- Commit after each task or logical group; stop at any checkpoint to validate the story independently

### Implementation notes (`/speckit-implement`)

- Decision recorded: the new attribute ORM (`OCP\AppFramework\ORM`) is used for the three entities; mappers stay non-final so services can be unit tested with mocks
- Decision recorded: `AddressGuard` reuses core `IpAddressClassifier`/`HostnameClassifier` (as `DnsPinMiddleware` and files_external do) with `@psalm-suppress InternalMethod` instead of duplicating the address ranges
- Decision recorded: attribute routes drop underscores in controller names, so the trigger route is `files.feedtrigger.trigger`
- Decision recorded: controllers take a nullable user id because they are built before the login middleware runs; anonymous OCS calls now get 401 instead of a `TypeError` (found by the Behat run, covered by unit tests)
- Decision recorded: federated folders are detected in the UI through the `nc:is-federated` DAV property; the TypeScript API types are handwritten because the files app does not generate them
- Decision recorded: saving admin settings uses strict password confirmation
- Decision recorded: `FeedsContext` defines its own status step to avoid ambiguous steps with the shared traits; scenarios needing a real source server are pending unless `FEEDS_SOURCE_URL`/`FEEDS_SOURCE_HOST` are set
- T114: live run of `files_features/feeds.feature` on sqlite: 11 passed, 1 pending (source server not configured)
- T115: Psalm (PHP 8.4) reports no issues in the new code; php-cs-fixer clean on all changed PHP files
- T116: ESLint and stylelint clean on changed frontend files; `vitest run apps/files/src` 49 files / 406 tests pass
- T117: openapi.json, openapi-full.json and openapi-administration.json regenerated and root openapi.json merged; files autoloader classmap regenerates with no diff (`build/autoloaderchecker.sh` needs composer ≥ 2.9.2 locally, so the classmap was dumped in the CI container instead)
- T118: `apps/files/tests` on sqlite: 625 tests pass. PostgreSQL was not available in this environment; the contributor must run the pgsql suite
- T119: security pass done: responses go through `FeedResponseFormatter` (no auth, token or secret fields), every controller resolves and checks permissions before acting, every hop (including redirects) goes through `AddressGuard`, credentials in URLs are rejected, sign-in details are only sent as headers to the saved origin. One gap was fixed: failed fetches logged the transport exception whose message contains the full address (including query values); the log now holds only the redacted address. Nothing to report via HackerOne
- T120: scenarios covered by the live Behat run (permissions, trigger contract, admin settings, rate limiting) passed; scenarios that need a real source server, the browser UI or background job timing still need the contributor's manual walk-through on a live instance
- T121: changes are left uncommitted in the working tree; the contributor should open the discussion ticket first, then split along the delivery slices above with `feat(files): …` commits carrying `Assisted-by: ClaudeCode:claude-opus-5-5`, signing off themselves with `git commit -s`
