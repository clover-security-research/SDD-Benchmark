---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and plan.md has a test plan. Test tasks come before the code they cover and must fail first.

**Organization**: Tasks are grouped by user story. Story 6 comes directly after Story 2 because the spec requires them to ship together; the other P2 stories follow in spec order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1–US7)

## Conventions for every task

- **References**: `R1`–`R15` are sections of research.md, `FR-…`/`SC-…` are in spec.md, "run step n" is the list under "How a run works" in plan.md.
- **Fields**: `data-model.md` `Entity.field` points to the row that defines type, nullability and allowed values. Entity names map to its sections: `Feed` → `files_feeds`, `Link` → `files_links`, `TransferRun` → `files_transfer_runs`, `TransferUsage` → `files_transfer_usage`, `TransferStat` → `files_transfer_stats`, `Setting` → "Feature settings".
- **PHP**: SPDX header, `declare(strict_types=1)`, `#[\Override]`. Tests that use the database need `#[\PHPUnit\Framework\Attributes\Group('DB')]`. ORM entities and repositories follow `apps/files/lib/Db/OpenLocalEditor.php` and `OpenLocalEditorMapper.php`.
- **Feature switches**: `links_enabled` and `feeds_enabled` default to off until T131. Tests and live checks must turn them on themselves.
- **Security**: No exception message, log entry, event or response may contain secrets, trigger URLs, response content or resolved addresses (FR-033, FR-049).

## Decisions made while generating tasks

No one was available to confirm these. They fill gaps between the design documents.

| Topic | Decision |
|-------|----------|
| `files.link.added` and `links_added` have no source among the plan's two events | A third internal event, `LinkAddedEvent` (T036) |
| Recovery of abandoned runs and usage clean-up are needed by links, but the plan ships their jobs with feeds | `ScheduleFeeds` and `MaintainFeeds` are created in Story 1 with those duties and extended in Story 2 |
| Audit log is Story 7, but plan.md delivers audit events from part 3 on | Each story records its own operations. Story 7 adds Activity and statistics and checks that the audit log is complete |
| Stories 2 and 6 need *Run now* and *Resume* before the Feeds tab exists | Their endpoints come with Story 2; the tab in Story 3 only uses them |
| Feature switched off (run step 2 and R15 differ) | A run that has not started stays `waiting`. A running feed run is `discarded` at the second check; a running link goes back to `waiting` |
| Behat runs its server on `localhost`, and loopback sources are always refused | Behat covers the HTTP contracts only. Successful transfers are covered by PHPUnit with a stubbed address policy, by Playwright and by the quickstart |

---

## Phase 1: Setup

**Purpose**: A working environment, since the design was made without one

- [ ] T001 Prepare the environment as in "Prerequisites" of `specs/001-folder-feeds/quickstart.md` (submodules, `composer install`, `npm ci`, Nextcloud with `admin_audit`, `activity` and `notifications`, the two source containers) and confirm that `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests` and `npx vitest run apps/files/src` pass before any change

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core cache change, safe fetching, run queue, budget and access check, used by every story

**⚠️ CRITICAL**: No user story can start until this phase is complete

### 2A. Core: fresh group and account data (pull request 1)

- [ ] T002 [P] Add tests to `tests/lib/Group/ManagerTest.php` and `tests/lib/User/ManagerTest.php`: after `clearCaches()`, a group membership, account status or deletion changed directly in the back end is seen, and the registered back ends are kept
- [ ] T003 Make `clearCaches()` public in `lib/private/Group/Manager.php` and add a public `clearCaches()` to `lib/private/User/Manager.php` that drops the cached users and keeps the back ends; no change to `OCP` (R6)

### 2B. Settings and safe fetching (pull request 2)

- [ ] T004 [P] Write data-driven tests in `apps/files/tests/Service/Feeds/InternalHostsTest.php`: accepted and refused entries, exact and suffix matching including `badexample.internal`, the bare suffix, upper case, IDNA names and IP addresses in every notation (FR-012)
- [ ] T005 [P] Write tests in `apps/files/tests/Service/Feeds/FeedSettingsTest.php`: defaults, range limits for values set with `occ`, invalid hosts ignored, `feeds_enabled` effective only with `links_enabled`, and a changed value seen after a reload in the same process
- [ ] T006 [P] Write tests in `apps/files/tests/Service/Feeds/Fetch/SourceUrlTest.php`: schemes, user info, same-source comparison with default and explicit ports, resolving relative redirects, `forAudit()`, and name suggestion from the path
- [ ] T007 [P] Write data-driven tests in `apps/files/tests/Service/Feeds/Fetch/AddressPolicyTest.php` and `HostResolverTest.php` in the same folder: every address class in R2 including IPv4 embedded in IPv6, metadata addresses, mixed answers, listed and unlisted hosts, private IP literals, and the same results with `allow_local_remote_servers` on and off (FR-007, FR-008, FR-010)
- [ ] T008 [P] Write tests in `apps/files/tests/Service/Feeds/Fetch/LimitedSinkTest.php`: limit on transferred and decoded size, a gzip body that expands beyond the limit, truncated gzip, unsupported encoding, SHA-256 of the decoded content, short return value when a limit or reservation refuses more bytes (FR-013, R3)
- [ ] T009 [P] Write tests in `apps/files/tests/Service/Feeds/Fetch/SourceFileNameTest.php`: order of name sources in R15, `filename*` before `filename`, path separators, control characters, forbidden names, fallback `download` (FR-003, FR-005)
- [ ] T010 [P] Write tests in `apps/files/tests/Service/Feeds/SourceCredentialsTest.php`: encryption round trip, details returned only for the source they were entered for (other scheme, host or port gives none), unreadable data gives `secrets_unreadable` (FR-033, FR-035)
- [ ] T011 [P] Add the six keys to `apps/files/lib/ConfigLexicon.php`: `data-model.md` `Setting.links_enabled`, `data-model.md` `Setting.feeds_enabled`, `data-model.md` `Setting.feeds_internal_hosts`, `data-model.md` `Setting.feeds_max_file_size`, `data-model.md` `Setting.feeds_daily_budget`, `data-model.md` `Setting.feeds_min_interval`. Temporary deviation until T131: both switches default to `false`
- [ ] T012 [P] Implement `apps/files/lib/Service/Feeds/InternalHosts.php`: parse, normalise and match entries as defined for `data-model.md` `Setting.feeds_internal_hosts`, reporting the invalid entry on refusal
- [ ] T013 Implement `apps/files/lib/Service/Feeds/FeedSettings.php` as the only reader of the six settings, with a reload that uses `IAppConfig::clearCache()` (depends on T011, T012)
- [ ] T014 [P] Implement `apps/files/lib/Service/Feeds/Fetch/SourceUrl.php` as an immutable value object (FR-002, R2, R9)
- [ ] T015 [P] Implement the enum `apps/files/lib/Service/Feeds/FailureReason.php` with translated texts for the reasons listed under "Results" in data-model.md (the values of `data-model.md` `Feed.last_reason`), and `apps/files/lib/Service/Feeds/Fetch/FetchException.php`, which carries only a reason and an optional HTTP status
- [ ] T016 [P] Implement `apps/files/lib/Service/Feeds/Fetch/HostResolver.php` and `AddressPolicy.php` in the same folder as in R2, reusing `OC\Net\IpAddressClassifier`
- [ ] T017 [P] Implement `apps/files/lib/Service/Feeds/Fetch/LimitedSink.php` as a PSR-7 stream writing to an `ITempManager` file (R3); it asks a callback before accepting bytes, so it knows nothing about budgets
- [ ] T018 [P] Implement `apps/files/lib/Service/Feeds/Fetch/SourceFileName.php` using `IFilenameValidator::sanitizeFilename()`
- [ ] T019 Implement `apps/files/lib/Service/Feeds/SourceCredentials.php`: create, encrypt and read the JSON value of `data-model.md` `Feed.auth_data` for the types of `data-model.md` `Feed.auth_type`, bound to its source (R9; depends on T014)
- [ ] T020 Write tests in `apps/files/tests/Service/Feeds/Fetch/SourceFetcherTest.php` with a fake Guzzle handler: exact `CURLOPT_CONNECT_TO` value, a new check with reloaded settings on every hop, settings changed between two hops, redirect limit and schemes, `Authorization` dropped at a different source, announced size too large, `204`, `206` and error statuses, one shared time budget, bytes of redirects and errors counted, and no URL or response text in exceptions (FR-009, FR-011, FR-013, FR-016, FR-023, SC-007, SC-008)
- [ ] T021 Implement `apps/files/lib/Service/Feeds/Fetch/SourceFetcher.php` as in R2 and R3, with one method that only checks an address (for saving) and one that fetches (depends on T013–T019)
- [ ] T022 Add `apps/files/tests/Service/Feeds/Fetch/SourceFetcherCurlTest.php`, which runs the fetcher with real curl against a local `php -S` process and an address policy stubbed to allow loopback: the connection goes to the pinned address, a short write stops the transfer, a body shorter than `Content-Length` fails, a stalled source ends by the low-speed limit (shortened for the test)
- [ ] T023 Regenerate the autoloader with `bash build/autoloaderchecker.sh`, run `composer run cs:check` and `composer run psalm`, commit `apps/files/composer/composer/`, and ask the contributor to arrange the separate security review of `apps/files/lib/Service/Feeds/Fetch/` planned for this part

### 2C. Runs, budget and access (start of pull request 3)

- [ ] T024 Create all five tables with their indexes in `apps/files/lib/Migration/Version4000Date20261224000000.php` as in data-model.md (nullable booleans, index names within 30 characters), and raise the version in `apps/files/appinfo/info.xml` so that it runs
- [ ] T025 [P] Create `apps/files/lib/Db/Feeds/TransferRun.php` and `TransferRunRepository.php` in the same folder, with conditional updates for claiming, heartbeat and moving to storing. Fields: `data-model.md` `TransferRun.id`, `data-model.md` `TransferRun.subject_type`, `data-model.md` `TransferRun.subject_id`, `data-model.md` `TransferRun.state`, `data-model.md` `TransferRun.storing`, `data-model.md` `TransferRun.claim`, `data-model.md` `TransferRun.cause`, `data-model.md` `TransferRun.actor_uid`, `data-model.md` `TransferRun.client_ip`, `data-model.md` `TransferRun.url`, `data-model.md` `TransferRun.file_name`, `data-model.md` `TransferRun.received`, `data-model.md` `TransferRun.expected`, `data-model.md` `TransferRun.queued_at`, `data-model.md` `TransferRun.started_at`, `data-model.md` `TransferRun.heartbeat_at` (depends on T024)
- [ ] T026 [P] Create `apps/files/lib/Db/Feeds/TransferUsage.php` and `TransferUsageRepository.php` in the same folder, with the conditional reservation statement of R4. Fields: `data-model.md` `TransferUsage.id`, `data-model.md` `TransferUsage.user_id`, `data-model.md` `TransferUsage.day`, `data-model.md` `TransferUsage.bytes`, `data-model.md` `TransferUsage.notified` (depends on T024)
- [ ] T027 [P] Write database tests in `apps/files/tests/Service/Feeds/RunQueueTest.php`: at most one waiting and one running run per subject, the newest request wins, a second claim fails, an abandoned run is recovered after the times in R5 and can no longer move to storing, a waiting run without a job is queued again (FR-027)
- [ ] T028 [P] Write database tests in `apps/files/tests/Service/Feeds/TransferBudgetTest.php`: reservation exactly at and above the limit, interleaved reservations of several runs, unknown sizes in 8 MiB steps, return of unused bytes, change of day during a run, unlimited budget, one notice per day (FR-014, FR-015, SC-009)
- [ ] T029 [P] Write database tests with real shares in `apps/files/tests/Service/Feeds/FolderAccessTest.php`: owner, user, group and parent-folder shares, view-only, several shares of the same folder, disabled account, expired share, and a group membership removed outside the process and seen by the fresh check (FR-001, FR-028, FR-031)
- [ ] T030 Implement `apps/files/lib/Service/Feeds/RunQueue.php`: queue, claim, heartbeat, finish, recover (R5; depends on T025)
- [ ] T031 Implement `apps/files/lib/Service/Feeds/TransferBudget.php` (R4; depends on T013, T026)
- [ ] T032 Implement `apps/files/lib/Service/Feeds/FolderAccess.php`: membership, the fresh check of R6 (using T003), "visible but read-only" as a separate answer for links, and candidate members from `IShareManager::getAccessList()` confirmed one by one
- [ ] T033 [P] Create `apps/files/lib/Service/Feeds/RunResult.php`, an enum of the results defined for `data-model.md` `Feed.last_result`, with whether each counts as a failure
- [ ] T034 [P] Create `apps/files/lib/Event/Feeds/TransferFinishedEvent.php` with subject, cause, person or client IP, reduced source URL, bytes, result and reason
- [ ] T035 [P] Create `apps/files/lib/Event/Feeds/FeedChangedEvent.php` with operation, feed, person and names of changed fields, never values
- [ ] T036 [P] Create `apps/files/lib/Event/Feeds/LinkAddedEvent.php` with link ID, folder ID, person and reduced source URL
- [ ] T037 Run `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Service/Feeds` in addition to SQLite, and regenerate `apps/files/composer/composer/` with `bash build/autoloaderchecker.sh`

**Checkpoint**: A URL can be fetched safely, and runs, budget and membership can be tested without any interface

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* fetches a file in the background into the current folder and tells the person the result

**Independent Test**: With `links_enabled` on and `feeds_enabled` off, add a link to a public file; the file and the notification arrive (quickstart scenario 1)

### Tests for User Story 1

- [ ] T038 [P] [US1] Write tests in `apps/files/tests/Service/Feeds/LinkServiceTest.php`: membership checked before validation, address refusal with the same message for refused and unknown hosts, credentials in the URL, invalid names, only the person's own links listed, link and secrets deleted together
- [ ] T039 [P] [US1] Write tests in `apps/files/tests/Controller/LinksControllerTest.php` for every status and error code of "Links" in `specs/001-folder-feeds/contracts/ocs-api.md`, including `403` when switched off, before any lookup, and `403 no_upload_permission`
- [ ] T040 [P] [US1] Write database tests with real files in `apps/files/tests/Service/Feeds/FeedFileWriterTest.php` for new files: numbering from `(2)`, two parallel creations with the same name, failed write leaves no file or part file, quota exceeded, storage without part files, group folder or external storage without an owner (FR-004, FR-017)
- [ ] T041 [P] [US1] Write tests in `apps/files/tests/Service/Feeds/TransferRunnerTest.php` for links: order of the run steps, permission lost before fetching and before storing, feature switched off before and during a run, budget refused, clean-up of temp file, reservation, link and secrets after success, failure and exception (FR-006, FR-013 – FR-017)
- [ ] T042 [P] [US1] Extend `apps/files/tests/Notification/NotifierTest.php` for `link_finished`, `link_failed` and `budget_reached`, and write `apps/files/tests/Listener/Feeds/AuditListenerTest.php` for `files.link.added` and `files.link.run`, asserting that the URL has no query part
- [ ] T043 [P] [US1] Write tests in `apps/files/src/services/feeds.spec.ts`, `apps/files/src/newMenu/addFromLink.spec.ts`, `apps/files/src/views/AddFromLinkDialog.spec.ts` and `apps/files/src/components/Feeds/PendingLinks.spec.ts`: entry hidden on public shares, without create permission and without the capability; name suggestion sent only if changed; server errors shown at their field; polling starts and stops with pending links

### Implementation for User Story 1

- [ ] T044 [P] [US1] Create `apps/files/lib/Db/Feeds/Link.php` and `LinkRepository.php` in the same folder. Fields: `data-model.md` `Link.id`, `data-model.md` `Link.user_id`, `data-model.md` `Link.folder_id`, `data-model.md` `Link.file_name`, `data-model.md` `Link.url`, `data-model.md` `Link.auth_type`, `data-model.md` `Link.auth_data`, `data-model.md` `Link.created_at`
- [ ] T045 [US1] Implement `apps/files/lib/Service/Feeds/LinkService.php`: add (membership, then validation, address check, store, queue, dispatch `LinkAddedEvent`), list own links with progress, delete in one transaction (depends on T044)
- [ ] T046 [US1] Implement creating files in `apps/files/lib/Service/Feeds/FeedFileWriter.php`: part file, free-space check, lock per folder with `Folder::getNonExistingName()`, hooks and active user as in R7; stored as the person who added the link
- [ ] T047 [US1] Implement `apps/files/lib/Service/Feeds/TransferRunner.php` for links, following run steps 1–7 and updating progress every few seconds (depends on T045, T046)
- [ ] T048 [P] [US1] Create the queued job `apps/files/lib/BackgroundJob/Feeds/RunTransfer.php` with the run ID as its only argument and parallel runs allowed
- [ ] T049 [US1] Create `apps/files/lib/BackgroundJob/Feeds/ScheduleFeeds.php` (every 5 minutes, time-sensitive; recovers abandoned runs and re-queues waiting runs without a job, only while the feature is on) and `apps/files/lib/BackgroundJob/Feeds/MaintainFeeds.php` (daily; deletes usage older than 7 days), register both in `apps/files/appinfo/info.xml`, and test them in `apps/files/tests/BackgroundJob/Feeds/ScheduleFeedsTest.php` and `MaintainFeedsTest.php`
- [ ] T050 [US1] Add `FilesLink` to `apps/files/lib/ResponseDefinitions.php` and implement `apps/files/lib/Controller/LinksController.php` with `#[ApiRoute]`, token scope and `#[UserRateLimit]` as in `specs/001-folder-feeds/contracts/ocs-api.md`
- [ ] T051 [P] [US1] Add `files.links` to `apps/files/lib/Capabilities.php` for logged-in users, with a test in `apps/files/tests/CapabilitiesTest.php`
- [ ] T052 [P] [US1] Add the subjects `link_finished`, `link_failed` and `budget_reached` to `apps/files/lib/Notification/Notifier.php` and send them from `apps/files/lib/Listener/Feeds/NotificationListener.php`, with texts from `specs/001-folder-feeds/contracts/events.md` (FR-048)
- [ ] T053 [P] [US1] Implement `apps/files/lib/Listener/Feeds/AuditListener.php`, turning `LinkAddedEvent` and link runs into `CriticalActionPerformedEvent`
- [ ] T054 [P] [US1] Implement `apps/files/lib/Listener/Feeds/AccountDeletionListener.php`: delete the pending links, their secrets and the usage rows of a deleted account (FR-042), with a test in `apps/files/tests/Listener/Feeds/AccountDeletionListenerTest.php`
- [ ] T055 [US1] Register the listeners of T052–T054 in `apps/files/lib/AppInfo/Application.php`
- [ ] T056 [P] [US1] Create the API client for links in `apps/files/src/services/feeds.ts`
- [ ] T057 [US1] Create `apps/files/src/components/Feeds/FeedForm.vue` (URL, sign-in, file name) and `apps/files/src/views/AddFromLinkDialog.vue` (depends on T056)
- [ ] T058 [P] [US1] Create `apps/files/src/components/Feeds/PendingLinks.vue`, a compact list with progress that polls `GET /links` only while something is pending and reloads the folder when a link finishes (depends on T056)
- [ ] T059 [US1] Create `apps/files/src/newMenu/addFromLink.ts` and register it and the pending links with `registerFileListHeader` in `apps/files/src/init.ts`, outside public shares only
- [ ] T060 [US1] Add `tests/playwright/e2e/files/feeds.spec.ts` with link scenarios: add a file, name taken, address refused, entry missing on a public share. Use a static file served by the Nextcloud container under its own host name as the source, and list that name as an internal host
- [ ] T061 [US1] Update the generated files `apps/files/composer/composer/`, `apps/files/openapi.json`, `openapi.json` and `dist/` with `build/autoloaderchecker.sh`, `build/openapi-checker.sh` and `npm run build`, then run scenario 1 of `specs/001-folder-feeds/quickstart.md`

**Checkpoint**: Add from link works on its own and can be released (MVP)

---

## Phase 4: User Story 2 - Keep a file current on a schedule (Priority: P1)

**Goal**: A feed updates one file in place, hourly, daily or weekly, keeps earlier content as versions and pauses after repeated failures

**Independent Test**: Create an hourly feed through the dialog, change the source between runs; content, versions and an existing share link are as expected (quickstart scenario 2). Results are read from `GET /feeds` until Story 3 adds the tab

### Tests for User Story 2

- [ ] T062 [P] [US2] Write tests in `apps/files/tests/Service/Feeds/FeedScheduleTest.php`: next time for each type, both clock changes, a run delayed by cron does not shift the plan, one run after downtime, raised minimum interval applied to existing feeds, "daily" stays valid with a 24-hour minimum (FR-019, FR-020)
- [ ] T063 [P] [US2] Write tests in `apps/files/tests/Service/Feeds/FolderSupportTest.php`: home storage, received share, group folder, external storage and federated share as owner and as recipient, end-to-end encrypted folder and parent (FR-021)
- [ ] T064 [P] [US2] Extend `apps/files/tests/Service/Feeds/FeedFileWriterTest.php` for replacing content: same file ID, exactly one new version, failed write leaves the content, owner's quota, `LockedException` gives `postponed`, file renamed by a user, unrelated file with the same name untouched (FR-022, FR-024, FR-029, SC-004)
- [ ] T065 [P] [US2] Extend `apps/files/tests/Service/Feeds/TransferRunnerTest.php` for feeds: `unchanged` writes nothing, error keeps the file, pause after the fifth failure, `skipped` and `postponed` do not count, paused or deleted during a run gives `discarded`, waiting run starts after the current one (FR-022, FR-023, FR-026 – FR-028)
- [ ] T066 [P] [US2] Write tests in `apps/files/tests/Service/Feeds/FeedServiceTest.php` and `apps/files/tests/Controller/FeedsControllerTest.php` for list, create, run, resume: every status in `specs/001-folder-feeds/contracts/ocs-api.md`, membership checked before validation, identical `404` bodies, no secret in any response
- [ ] T067 [P] [US2] Write database tests in `apps/files/tests/Listener/Feeds/NodeListenerTest.php`: file or folder trashed or deleted removes the feed and its secrets, a recipient leaving a share does not, folder moved keeps the feed, moved to an unsupported place pauses it, file moved out pauses it (FR-043)
- [ ] T068 [P] [US2] Extend `apps/files/src/views/AddFromLinkDialog.spec.ts`: *Keep this up to date* shown only with the capability and a `supported` folder, schedule fields per type, time zone shown

### Implementation for User Story 2

- [ ] T069 [US2] Create `apps/files/lib/Db/Feeds/Feed.php` and `FeedRepository.php` in the same folder, with saving conditional on the revision. Fields: `data-model.md` `Feed.id`, `data-model.md` `Feed.folder_id`, `data-model.md` `Feed.owner_uid`, `data-model.md` `Feed.storage_id`, `data-model.md` `Feed.file_id`, `data-model.md` `Feed.name`, `data-model.md` `Feed.file_name`, `data-model.md` `Feed.url`, `data-model.md` `Feed.auth_type`, `data-model.md` `Feed.auth_data`, `data-model.md` `Feed.schedule`, `data-model.md` `Feed.schedule_time`, `data-model.md` `Feed.schedule_day`, `data-model.md` `Feed.timezone`, `data-model.md` `Feed.next_run_at`, `data-model.md` `Feed.last_planned_at`, `data-model.md` `Feed.trigger_hash`, `data-model.md` `Feed.trigger_token`, `data-model.md` `Feed.signing_secret`, `data-model.md` `Feed.state`, `data-model.md` `Feed.pause_reason`, `data-model.md` `Feed.failures`, `data-model.md` `Feed.creator_uid`, `data-model.md` `Feed.creator_name`, `data-model.md` `Feed.revision`, `data-model.md` `Feed.source_revision`, `data-model.md` `Feed.last_run_at`, `data-model.md` `Feed.last_result`, `data-model.md` `Feed.last_reason`, `data-model.md` `Feed.last_size`, `data-model.md` `Feed.content_hash`, `data-model.md` `Feed.created_at`
- [ ] T070 [P] [US2] Implement `apps/files/lib/Service/Feeds/FeedSchedule.php` (R5): validate `data-model.md` `Feed.schedule`, `data-model.md` `Feed.schedule_time`, `data-model.md` `Feed.schedule_day` and `data-model.md` `Feed.timezone`, and calculate the next run. Narrowed until T107: `triggered` is refused
- [ ] T071 [P] [US2] Implement `apps/files/lib/Service/Feeds/FolderSupport.php` from the owner's side (R8)
- [ ] T072 [US2] Implement `apps/files/lib/Service/Feeds/FeedPauser.php`: pause with a reason of `data-model.md` `Feed.pause_reason` (here `failures`, `unsupported_location` and `file_moved`), remove the waiting run, and resume with failures reset and the next run planned (depends on T069, T070)
- [ ] T073 [US2] Implement `apps/files/lib/Service/Feeds/FeedService.php`: list, create with the first run queued, *Run now*, resume, and delete with secrets and runs in one transaction; membership first in every method (FR-018, FR-031, FR-032); dispatch `FeedChangedEvent` (depends on T069–T072)
- [ ] T074 [US2] Extend `apps/files/lib/Service/Feeds/FeedFileWriter.php` to replace content in place as in R7, stored as the folder owner, with the caller's access check repeated just before the swap and the owner's setup restored after it
- [ ] T075 [US2] Extend `apps/files/lib/Service/Feeds/TransferRunner.php` for feeds: both checks, comparison with `data-model.md` `Feed.content_hash`, fixing the file name at the first success (FR-025), last-run fields, failure count, pausing, starting the waiting run (depends on T073, T074)
- [ ] T076 [US2] Extend `apps/files/lib/BackgroundJob/Feeds/ScheduleFeeds.php` to queue due feeds and `apps/files/lib/BackgroundJob/Feeds/MaintainFeeds.php` to remove feeds whose folder is gone and refresh owner and storage, with their tests in `apps/files/tests/BackgroundJob/Feeds/`
- [ ] T077 [US2] Implement `apps/files/lib/Listener/Feeds/NodeListener.php` with the two-step look described under "Deleted files and folders" in plan.md, and register it in `apps/files/lib/AppInfo/Application.php`
- [ ] T078 [US2] Add `FilesFeed` to `apps/files/lib/ResponseDefinitions.php` and implement `GET /feeds`, `POST /feeds`, `POST /feeds/{id}/run` and `POST /feeds/{id}/resume` in `apps/files/lib/Controller/FeedsController.php`
- [ ] T079 [P] [US2] Add `files.feeds` to `apps/files/lib/Capabilities.php` and its test in `apps/files/tests/CapabilitiesTest.php`
- [ ] T080 [P] [US2] Add `feed_failed`, `feed_paused_failures`, `feed_paused_moved` and `feed_paused_location` to `apps/files/lib/Notification/Notifier.php` and `apps/files/lib/Listener/Feeds/NotificationListener.php`, remove a feed's notifications on resume and delete, and extend `apps/files/tests/Notification/NotifierTest.php`
- [ ] T081 [P] [US2] Extend `apps/files/lib/Listener/Feeds/AuditListener.php` with the `files.feed.*` operations of `specs/001-folder-feeds/contracts/events.md`, including pauses without a person and every run result, and its test in `apps/files/tests/Listener/Feeds/AuditListenerTest.php`
- [ ] T082 [US2] Add feeds to `apps/files/src/services/feeds.ts`, and *Keep this up to date* with the schedule to `apps/files/src/components/Feeds/FeedForm.vue` and `apps/files/src/views/AddFromLinkDialog.vue`

**Checkpoint**: Feeds run on a schedule. Do not enable or release them before Phase 5 is complete

---

## Phase 5: User Story 6 - Feeds stop when their person goes (Priority: P2, ships with Story 2)

**Goal**: A feed pauses when its creator loses access, the other members are told, and a member who resumes it takes it over

**Independent Test**: Remove the creator's access in each way of quickstart scenario 6; nothing more is stored until another member resumes the feed

### Tests for User Story 6

- [ ] T083 [P] [US6] Write database tests with real shares in `apps/files/tests/Service/Feeds/CreatorAccessTest.php`: each way of losing access (share removed, reduced or expired, group membership ended, group deleted, account disabled or deleted), both before a run and during one; regained access does not resume; takeover by another member; no takeover while the creator is still eligible; later runs use the new creator's budget (FR-028, FR-041, SC-010)
- [ ] T084 [P] [US6] Write tests in `apps/files/tests/Listener/Feeds/AccessListenerTest.php` (each event queues a check only for the feeds concerned) and extend `apps/files/tests/Listener/Feeds/AccountDeletionListenerTest.php` (feeds in the account's own folders are deleted, feeds in transferred folders survive, feeds in other people's folders pause with the name kept) (FR-042)

### Implementation for User Story 6

- [ ] T085 [US6] Extend `apps/files/lib/Service/Feeds/FeedPauser.php` with the reason `creator_gone` and takeover on resume, updating `data-model.md` `Feed.creator_uid`, `data-model.md` `Feed.creator_name` and `data-model.md` `Feed.revision`
- [ ] T086 [US6] Pause with `creator_gone` when an access check fails in `apps/files/lib/Service/Feeds/TransferRunner.php`, before anything is fetched or stored
- [ ] T087 [US6] Create `apps/files/lib/BackgroundJob/Feeds/CheckFeedAccess.php` and add the daily check of creators to `apps/files/lib/BackgroundJob/Feeds/MaintainFeeds.php`
- [ ] T088 [US6] Implement `apps/files/lib/Listener/Feeds/AccessListener.php` for the events listed in R6, and register it and the `post_update_permissions` hook in `apps/files/lib/AppInfo/Application.php`
- [ ] T089 [US6] Extend `apps/files/lib/Listener/Feeds/AccountDeletionListener.php` for feeds, using `BeforeUserDeletedEvent` and `UserDeletedEvent` as described in plan.md
- [ ] T090 [P] [US6] Add `feed_paused_creator` for the remaining members to `apps/files/lib/Notification/Notifier.php` and `apps/files/lib/Listener/Feeds/NotificationListener.php`, with the exact text of the contract, and extend `apps/files/tests/Notification/NotifierTest.php`
- [ ] T091 [US6] Add creating a feed and opening the dialog in an unsupported folder to `tests/playwright/e2e/files/feeds.spec.ts`, update `apps/files/composer/composer/`, `apps/files/openapi.json`, `openapi.json` and `dist/` as in T061, and run scenarios 2 and 6 of `specs/001-folder-feeds/quickstart.md`, including the group change during a slow download

**Checkpoint**: Stories 2 and 6 can be released together

---

## Phase 6: User Story 3 - Look after the team's feeds (Priority: P2)

**Goal**: Every folder member can see, edit, run, pause, resume and delete the folder's feeds in a sidebar tab

**Independent Test**: One member creates a feed with sign-in details; another edits, runs, pauses, resumes and deletes it (quickstart scenario 3)

### Tests for User Story 3

- [ ] T092 [P] [US3] Extend `apps/files/tests/Service/Feeds/FeedServiceTest.php`, `apps/files/tests/Service/Feeds/TransferRunnerTest.php` and `apps/files/tests/Controller/FeedsControllerTest.php`: details kept at the same source, `credentials_required` for another scheme, host or port, outdated `revision` gives `409`, `name_taken`, `file_locked`, every operation refused for non-members and after losing permission with the same `404`, and a source edited during a run discards the result and runs again (FR-024, FR-028, FR-031, FR-034)
- [ ] T093 [P] [US3] Write tests in `apps/files/src/views/FeedsSidebarTab.spec.ts`, `apps/files/src/components/Feeds/FeedItem.spec.ts` and `apps/files/src/sidebar/feedsTab.spec.ts`: all details of FR-030 shown, tab hidden for files, public shares and folders without create permission, saved sign-in shown only as existing, takeover hint, conflict asks to reload

### Implementation for User Story 3

- [ ] T094 [US3] Add edit and pause (`data-model.md` `Feed.pause_reason` `user`) to `apps/files/lib/Service/Feeds/FeedService.php` and `apps/files/lib/Service/Feeds/FeedPauser.php`, checking the changed fields against `data-model.md` `Feed.url`, `data-model.md` `Feed.file_name`, `data-model.md` `Feed.auth_type` and `data-model.md` `Feed.revision`, and raising `data-model.md` `Feed.source_revision` only for URL or sign-in changes
- [ ] T095 [US3] Add renaming the feed's file to `apps/files/lib/Service/Feeds/FeedFileWriter.php`, refusing taken names and reporting locks (R15), with tests in `apps/files/tests/Service/Feeds/FeedFileWriterTest.php`
- [ ] T096 [US3] Discard outdated results and queue the feed again with the same cause and values in `apps/files/lib/Service/Feeds/TransferRunner.php` when `data-model.md` `Feed.source_revision` changed during the run
- [ ] T097 [US3] Add `PUT /feeds/{id}`, `DELETE /feeds/{id}` and `POST /feeds/{id}/pause` to `apps/files/lib/Controller/FeedsController.php` (depends on T094, T095)
- [ ] T098 [US3] Add editing to `apps/files/src/services/feeds.ts` and `apps/files/src/components/Feeds/FeedForm.vue`, sending only changed fields and asking for sign-in details again when the source changes
- [ ] T099 [US3] Create `apps/files/src/components/Feeds/FeedItem.vue` and `apps/files/src/views/FeedsSidebarTab.vue`, with a confirmation before deleting that says the file is kept (depends on T098)
- [ ] T100 [US3] Create `apps/files/src/sidebar/feedsTab.ts`, loaded on demand like `apps/files_versions/src/sidebar_tab.ts`, and register it in `apps/files/src/init.ts`; check that it also works in the sidebar opened outside the Files app
- [ ] T101 [US3] Add shared management with two accounts to `tests/playwright/e2e/files/feeds.spec.ts`, update `apps/files/openapi.json`, `openapi.json` and `dist/` as in T061, and run scenario 3 of `specs/001-folder-feeds/quickstart.md`

**Checkpoint**: The team can manage feeds without the person who set them up

---

## Phase 7: User Story 4 - Update a feed from a build pipeline (Priority: P2)

**Goal**: One plain `curl` command starts a run, optionally with its own URL and file name

**Independent Test**: Call the trigger URL with and without a body and check which content arrives (quickstart scenario 4)

### Tests for User Story 4

- [ ] T102 [US4] Add `build/integration/files_features/feeds.feature` and `build/integration/features/bootstrap/FeedsContext.php`, and register the context for the `files` suite in `build/integration/behat.php`: every status in `specs/001-folder-feeds/contracts/trigger-api.md` in its order, plain `curl -d`, multipart, malformed JSON with and without a JSON content type, identical `404` bodies, `429` after 30 accepted calls while another feed still accepts (turn rate limiting on for that scenario, as `RateLimitingContext.php` does). Save the feeds with a literal public IP address, so that no name lookup or transfer is needed
- [ ] T103 [P] [US4] Write tests in `apps/files/tests/Service/Feeds/TriggerTokensTest.php`: format, lookup by hash, replaced token stops working at once, signature vectors for a body and an empty body, unreadable secret (FR-036, FR-038)
- [ ] T104 [P] [US4] Write tests in `apps/files/tests/Controller/FeedTriggerControllerTest.php`: order of checks, body rules (unknown field, wrong type, over 16 KiB, empty input with a length), rejected calls do not use the allowance, only unknown tokens and wrong signatures are throttled (FR-037 – FR-040, R10)
- [ ] T105 [P] [US4] Extend `apps/files/tests/Service/Feeds/TransferRunnerTest.php` and `apps/files/tests/Service/Feeds/FeedServiceTest.php`: a trigger's URL and name apply to one run, the saved values stay, no sign-in details to another source, unlisted internal address refused, rename only when content changed, taken name is numbered, changing the schedule away from `triggered` deletes token and secret (FR-025, FR-035)

### Implementation for User Story 4

- [ ] T106 [US4] Implement `apps/files/lib/Service/Feeds/TriggerTokens.php` (R9, R10): create, encrypt, look up and replace tokens, and verify signatures in constant time, for `data-model.md` `Feed.trigger_hash`, `data-model.md` `Feed.trigger_token` and `data-model.md` `Feed.signing_secret`
- [ ] T107 [US4] Allow `triggered` in `apps/files/lib/Service/Feeds/FeedSchedule.php`, and add token creation, replacement of the trigger URL, and setting, keeping and removing `data-model.md` `Feed.signing_secret` to `apps/files/lib/Service/Feeds/FeedService.php` (depends on T106; editing needs T094)
- [ ] T108 [US4] Implement `apps/files/lib/Controller/FeedTriggerController.php` as in R10, storing the caller in `data-model.md` `TransferRun.client_ip` and the values given in `data-model.md` `TransferRun.url` and `data-model.md` `TransferRun.file_name`, without emitting an event or log entry (depends on T107)
- [ ] T109 [US4] Use the URL and name of the run in `apps/files/lib/Service/Feeds/TransferRunner.php`, and rename with numbering in `apps/files/lib/Service/Feeds/FeedFileWriter.php` when new content is stored
- [ ] T110 [US4] Run T102. If malformed JSON declared as `application/json` gives `500`, fix it in the smallest way in `lib/OC.php` (`handleRequest()`) so that the controller answers `400`, with a regression test, and propose it as a separate pull request (R10)
- [ ] T111 [US4] Add `POST /feeds/{id}/trigger-url` and `triggerUrl`/`hasSigningSecret` to `apps/files/lib/Controller/FeedsController.php`, and `files.feed.trigger_url_replaced` and the client IP of triggered runs to `apps/files/lib/Listener/Feeds/AuditListener.php`, with cases in `apps/files/tests/Controller/FeedsControllerTest.php` and `apps/files/tests/Listener/Feeds/AuditListenerTest.php`
- [ ] T112 [US4] Add *When triggered* and the signing secret to `apps/files/src/components/Feeds/FeedForm.vue`, and the trigger URL with copy and replace buttons to `apps/files/src/components/Feeds/FeedItem.vue`, with tests in `apps/files/src/components/Feeds/FeedItem.spec.ts` (depends on T099)
- [ ] T113 [US4] Update `apps/files/composer/composer/`, `apps/files/openapi.json`, `openapi.json` and `dist/` as in T061, run scenario 4 of `specs/001-folder-feeds/quickstart.md`, and ask the contributor to arrange the separate security review of `apps/files/lib/Controller/FeedTriggerController.php`

**Checkpoint**: A pipeline can update a feed with one command

---

## Phase 8: User Story 5 - Admins control what feeds can reach and consume (Priority: P2)

**Goal**: Admins change the six settings in a form, and every change takes effect on existing links and feeds

**Independent Test**: Change each setting and check its effect on new and existing links and feeds (quickstart scenario 5)

### Tests for User Story 5

- [ ] T114 [P] [US5] Write tests in `apps/files/tests/Controller/FeedSettingsControllerTest.php`: admins only, password confirmation, range limits, `400` with `field` and `entry`, nothing saved if one value is invalid, old and new value in the audit event (FR-044, FR-047)
- [ ] T115 [P] [US5] Write database tests in `apps/files/tests/Service/Feeds/SettingsEffectTest.php`: host removed from the list fails the next run without a request, redirect to an unlisted internal host not followed, either switch off refuses requests and starts no scheduled, waiting or triggered run, runs continue after switching on, raised minimum interval applies to existing feeds (FR-009, FR-020, FR-045)
- [ ] T116 [P] [US5] Write tests in `apps/files/src/views/SettingsFeeds.spec.ts`: initial values, units, `0` as unlimited, invalid host entry shown at its line, feeds switch disabled while the master switch is off

### Implementation for User Story 5

- [ ] T117 [US5] Implement `apps/files/lib/Controller/FeedSettingsController.php` with `PUT /feeds-settings`, validating against `data-model.md` `Setting.links_enabled`, `data-model.md` `Setting.feeds_enabled`, `data-model.md` `Setting.feeds_internal_hosts`, `data-model.md` `Setting.feeds_max_file_size`, `data-model.md` `Setting.feeds_daily_budget` and `data-model.md` `Setting.feeds_min_interval` through `apps/files/lib/Service/Feeds/FeedSettings.php`, and dispatching `files.feed_settings.changed` for each changed value
- [ ] T118 [P] [US5] Create `apps/files/lib/Settings/AdminSection.php` (section `files`), `apps/files/lib/Settings/FeedsAdminSettings.php` and `apps/files/templates/settings-feeds.php`, and register section and form in `apps/files/appinfo/info.xml`; the existing form stays under *Basic settings* (R13)
- [ ] T119 [US5] Create `apps/files/src/views/SettingsFeeds.vue` and `apps/files/src/main-settings-feeds.ts`, and add the entry `settings-feeds` to `vite.config.ts` (depends on T117, T118)
- [ ] T120 [US5] Add the admin form and hiding of both features when switched off to `tests/playwright/e2e/files/feeds.spec.ts`, update `apps/files/composer/composer/`, `apps/files/openapi.json`, `openapi.json` and `dist/` as in T061, and run scenario 5 of `specs/001-folder-feeds/quickstart.md`, including `allow_local_remote_servers`, a proxy and 20 parallel runs

**Checkpoint**: Admins no longer need `occ` to control the feature

---

## Phase 9: User Story 7 - See afterwards what happened (Priority: P3)

**Goal**: Members follow feeds in Activity; admins can reconstruct every change and run from the audit log

**Independent Test**: Perform every operation and each kind of run, then compare Activity and the audit log with what was done (quickstart scenario 7)

### Tests for User Story 7

- [ ] T121 [P] [US7] Write tests in `apps/files/tests/Activity/Feeds/ProviderTest.php` and `apps/files/tests/Listener/Feeds/ActivityListenerTest.php`: text of every subject in `specs/001-folder-feeds/contracts/events.md`, recipients including view-only people, deleted accounts, unchanged and failed runs publish nothing, no URL anywhere (FR-046)
- [ ] T122 [P] [US7] Write database tests in `apps/files/tests/Service/Feeds/FeedStatisticsTest.php` and `apps/files/tests/Listener/Feeds/StatisticsListenerTest.php`: nothing written without opt-in, parallel increments, median from buckets, share of unchanged runs, re-upload rule at 50 MB and 48 hours, writes by feeds not counted (FR-050, R12)
- [ ] T123 [P] [US7] Write a test in `apps/files/tests/Service/Feeds/RecordsTest.php` that performs every operation and every run result with known secrets, then checks that each one has its audit event and that no secret or trigger URL appears in any audit event, activity, notification, log entry or response (FR-047, FR-049, SC-011)

### Implementation for User Story 7

- [ ] T124 [P] [US7] Create `apps/files/lib/Activity/Feeds/Provider.php` and `apps/files/lib/Activity/Feeds/Setting.php`, and register them in `apps/files/appinfo/info.xml`
- [ ] T125 [US7] Implement `apps/files/lib/Listener/Feeds/ActivityListener.php` with `IManager::bulkPublish()` and recipients from `apps/files/lib/Service/Feeds/FolderAccess.php`
- [ ] T126 [P] [US7] Create `apps/files/lib/Db/Feeds/TransferStat.php` and `TransferStatRepository.php` in the same folder. Fields: `data-model.md` `TransferStat.id`, `data-model.md` `TransferStat.day`, `data-model.md` `TransferStat.metric`, `data-model.md` `TransferStat.value`
- [ ] T127 [US7] Implement `apps/files/lib/Service/Feeds/FeedStatistics.php` with the opt-in check and `getReport()`, and delete old rows in `apps/files/lib/BackgroundJob/Feeds/MaintainFeeds.php` (depends on T126)
- [ ] T128 [US7] Implement `apps/files/lib/Listener/Feeds/StatisticsListener.php` for added links, finished runs and large uploads (depends on T127)
- [ ] T129 [US7] Register the listeners of T125 and T128 in `apps/files/lib/AppInfo/Application.php`, and correct any gap in `apps/files/lib/Listener/Feeds/AuditListener.php` found by T123
- [ ] T130 [US7] Update `apps/files/composer/composer/` with `build/autoloaderchecker.sh`, and run scenario 7 of `specs/001-folder-feeds/quickstart.md`

**Checkpoint**: All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T131 Set the defaults in `apps/files/lib/ConfigLexicon.php` to those of `data-model.md` `Setting.links_enabled` and `data-model.md` `Setting.feeds_enabled`, and update `apps/files/tests/Service/Feeds/FeedSettingsTest.php`. Only after T001–T130 and both security reviews are done
- [ ] T132 Run every command under "Automated tests" in `specs/001-folder-feeds/quickstart.md`, on SQLite and PostgreSQL, and fix what fails
- [ ] T133 Run all scenarios of `specs/001-folder-feeds/quickstart.md` on a live instance with the default settings. Also check with about 20 parallel runs that memory use does not depend on file size, and that 95% of due feeds start within 10 minutes under system cron (SC-003)
- [ ] T134 [P] Check Add from link in a group folder and an external storage, and feeds with `files_accesscontrol` rules, on a live instance, as listed in the risks of `specs/001-folder-feeds/plan.md`
- [ ] T135 [P] Tell the contributor what has to happen in other repositories: admin documentation (proxy limits, background workers, temporary space, web cron; see the risks in `specs/001-folder-feeds/plan.md`) and the `survey_client` pull request with confirmation of how opt-in is detected (R12)
- [ ] T136 Review everything under `apps/files/lib/` and `apps/files/src/` that belongs to the feature for dead code, repeated logic, comments that describe the process, and missing SPDX headers

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 + US6 ─┬─▶ US3 ─┬─▶ US4 (interface, editing) ─┐
                                           └─▶ US4 (server) ─────────────────────┼─▶ US5 ─▶ US7 ─▶ Polish
                                                                                 ┘
```

- **Foundational**: 2A and 2B are independent of each other. 2C needs both.
- **US1**: needs only Foundational.
- **US2**: needs US1, because it extends its runner, file writer, jobs, listeners and dialog.
- **US6**: needs US2, and must be released with it.
- **US3**: needs US2. Its tests of takeover in the interface need US6.
- **US4**: T102–T106 need US2 only. Changing the signing secret (T107) needs T094, and the interface (T112) needs T099.
- **US5**: the controller and form (T114, T116–T119) need only Foundational. The effect tests (T115) need US2 and US4.
- **US7**: needs the events of the stories whose operations it shows. T123 needs all of them.

### Within each story

- Tests first, and they must fail. Then entities, services, jobs and controllers, interface, and last the task that regenerates files and runs the quickstart scenario.
- Several tasks extend the same files (`TransferRunner.php`, `FeedFileWriter.php`, `Notifier.php`, `AuditListener.php`, `Application.php`, `info.xml`). [P] holds only within a phase; do not work on two phases that touch these files at the same time without coordinating.

### Pull requests

As in the delivery table of plan.md. Every pull request follows `AGENTS.md`: one concern, `Assisted-by` trailer, no `Signed-off-by` from an agent, AI disclosure.

| # | Pull request | Tasks |
|---|--------------|-------|
| 1 | Core caches | T002–T003 |
| 2 | Safe fetching | T004–T023 |
| 3 | Add from link | T024–T061; if too large to review, split after T037 |
| 4 | Feeds on a schedule | T062–T091; if too large to review, split after T082, keeping `feeds_enabled` off |
| 5 | Feeds tab | T092–T101 |
| 6 | Trigger URL | T102–T113 |
| 7 | Admin form, Activity, statistics, on by default | T114–T136; if too large to review, split after T120 and T130 |

`AGENTS.md` recommends a ticket before complex work. The contributor should open it before T002; an agent must not do so on its own. The same applies to confirming the spec's assumptions before T024.

---

## Parallel Examples

```text
Foundational 2B:  T004–T010 (tests), then T011, T012, T014–T018
Foundational 2C:  after T024: T025, T026 and T027–T029; T033–T036 at any time
US1:              T038–T043; then T044, T048, T051–T054 and T056 alongside the services
US2:              T062–T068; then T070, T071 and T079; T080 and T081 after T073
US6:              T083, T084; T090 alongside T086–T089
US3:              T092, T093; the server (T094–T097) and the interface (T098–T100) by two people against the contract
US4:              T103–T105; T102 should be started first because of the open question in T110
US5:              T114–T116; T118 alongside T117
US7:              T121–T123; T124 and T126
```

---

## Implementation Strategy

### MVP first

1. Phases 1 and 2, with the security review of the fetching part.
2. Phase 3 (Story 1), then **stop and validate** with quickstart scenario 1. This is useful on its own, with feeds switched off.

### Incremental delivery

1. Stories 2 and 6 together: feeds that keep files current and stop safely.
2. Story 3, then Story 4: shared management and pipelines. The server part of Story 4 can be done in parallel by a second person.
3. Story 5 and Story 7: control and records.
4. Polish: switch the defaults to on, after everything else is validated.

Dates from the spec: beta from 14 January 2027, feature freeze on 18 February 2027.

---

## Notes

- A task is done when its tests pass, not when its code is written.
- Commit after each task or group of related tasks, using Conventional Commits with the scope `files` (`core` for T002–T003).
- Translations are created by Transifex; only add source strings.
