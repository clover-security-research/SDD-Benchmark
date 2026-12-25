---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (feeds-api.md, trigger-endpoint.md, admin-settings.md), quickstart.md

**Tests**: Included. The plan (research.md R14) and AGENTS.md require tests for every logic change. PHPUnit tests live under `apps/files/tests/`, Vitest `.spec.ts` next to the frontend sources, Behat under `build/integration/features/`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- All paths are relative to the repository root. PHP classes are in namespace `OCA\Files`.
- Every new PHP file needs the SPDX AGPL-3.0-or-later header and `declare(strict_types=1)`.
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Single bundled app: backend in `apps/files/lib/`, frontend in `apps/files/src/`, tests in `apps/files/tests/`, integration in `build/integration/features/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton and registration points

- [X] T001 Create the directory skeleton `apps/files/lib/Service/Feeds/`, `apps/files/tests/Service/Feeds/` and `apps/files/src/sidebar/providers/` (only if missing) so later tasks have their locations
- [X] T002 Add the feed capability placeholders (`add_from_link`, `feeds`, `feeds_min_interval`, `feeds_max_file_size`) to `apps/files/lib/Capabilities.php` reading the admin settings from T006, and extend `apps/files/tests/CapabilitiesTest.php` accordingly (see contracts/admin-settings.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, admin settings, address guard, access checks, schedule logic. All user stories depend on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create migration `apps/files/lib/Migration/Version36000Date20261224000000.php` creating tables `files_feeds`, `files_feed_runs` and `files_feed_usage` with all columns, primary keys and indexes from `data-model.md` (`Feed`, `FeedRun`, `FeedUsage`)
- [X] T004 [P] Create ORM entity `apps/files/lib/Db/Feed.php` and repository `apps/files/lib/Db/FeedMapper.php` for `data-model.md` `Feed` (fields incl. `Feed.schedule_type`, `Feed.credential_type`, `Feed.pause_reason`, `Feed.last_status`, `Feed.trigger_token`; secrets `Feed.credential_secret` and `Feed.signing_secret` are never serialised); mapper methods: find by id, by token, by folder, due feeds (`next_run <= now`, not paused, indexed), by creator, by creator+folder, atomic run claim (`running_since` with 6 h stale rule), release claim
- [X] T005 [P] Create `apps/files/lib/Db/FeedRun.php` + `FeedRunMapper.php` (`data-model.md` `FeedRun.start_method`, `FeedRun.status`, `FeedRun.bytes`; purge of rows older than 30 days) and `apps/files/lib/Db/FeedUsage.php` + `FeedUsageMapper.php` (`data-model.md` `FeedUsage.day`, `FeedUsage.bytes`; atomic `bytes = bytes + :n` upsert, purge older than 7 days)
- [X] T006 [P] Add admin keys to `apps/files/lib/ConfigLexicon.php` for `data-model.md` `Admin settings.add_from_link_enabled`, `.feeds_enabled`, `.feeds_internal_hosts`, `.feeds_max_file_size`, `.feeds_daily_budget`, `.feeds_min_interval` with the defaults and ranges defined there
- [X] T007 Extend (or create) the app-config validation listener `apps/files/lib/Listener/BeforeAppConfigSetListener.php` and register it in `apps/files/lib/AppInfo/Application.php` to reject out-of-range values per `data-model.md` `Admin settings.*` and the host-list rules in contracts/admin-settings.md (trim, lowercase, IDN-normalise, `*.suffix` only, no scheme/port/path)
- [X] T008 [P] Implement `apps/files/lib/Service/Feeds/FeedSchedule.php` (value object + next-run calculation for `data-model.md` `Feed.schedule_type`, `Feed.schedule_minute`, `Feed.schedule_hour`, `Feed.schedule_weekday`; minimum-interval check against `Admin settings.feeds_min_interval`; creator timezone)
- [X] T009 [P] Implement `apps/files/lib/Service/Feeds/OutboundAddressGuard.php`: scheme `http|https` only, no userinfo, host/port parsing, internal-hosts matching (exact and `*.suffix`, case-insensitive, IDN-normalised, `*.x` does not match `x`), resolution with IP pinning (`CURLOPT_RESOLVE`), per-request `nextcloud.allow_local_address` only for the matching host, `network_class` result (`data-model.md` `Feed.network_class`), validation of `data-model.md` `Feed.url`
- [X] T010 [P] Implement `apps/files/lib/Service/Feeds/FeedAccessService.php`: `canManage(IUser, folderId)` using the user's own folder view with `PERMISSION_CREATE`, owner lookup, rejection of Team folder / external storage mounts (`unsupported_mount`), feature-flag checks (`add_from_link_enabled`, `feeds_enabled`); no session dependency
- [X] T011 [P] Implement `apps/files/lib/Service/Feeds/FeedCredentials.php`: `ICrypto` encrypt/decrypt of JSON secret for `data-model.md` `Feed.credential_secret` and `Feed.signing_secret`, host binding via `Feed.credential_host` (compared without port, IDN-normalised), `Authorization` header builder for `Feed.credential_type` `basic|token`, "usable for host" check
- [X] T012 [P] Implement `apps/files/lib/Service/Feeds/TransferBudget.php`: `reserve()` (used + expected size ≤ `Admin settings.feeds_daily_budget`, expected = announced, else last size, else 0; 0 = unlimited) and `commit()` of actual bytes, UTC day key per `data-model.md` `FeedUsage.day`, 7-day purge entry point
- [X] T013 [P] Implement `apps/files/lib/Service/Feeds/FeedAuditLogger.php` (dispatches `OCP\Log\Audit\CriticalActionPerformedEvent`; never includes secrets; credential change logged as "sign-in changed"; exceptions caught and logged) and `apps/files/lib/Service/Feeds/FeedNotifier.php` skeleton with the four subjects `feed_link_ready`, `feed_run_failed`, `feed_paused`, `feed_budget_reached` (host-only URLs, no secrets)
- [X] T014 Extend `apps/files/lib/Notification/Notifier.php` to prepare the four feed subjects from T013 (translated messages including the pause text from spec US6) and add cases to `apps/files/tests/Notification/NotifierTest.php`

### Tests for the foundation

- [X] T015 [P] `apps/files/tests/Service/Feeds/OutboundAddressGuardTest.php`: private/loopback/link-local/metadata IPv4 and IPv6, `*.` matching, allowance limited to the matching host and to a single hop, DNS answer changing between check and connect, userinfo, non-http schemes
- [X] T016 [P] `apps/files/tests/Service/Feeds/FeedScheduleTest.php`: hourly/daily/weekly next run, `trigger`/`once` yield null, minimum interval refusal at the bounds of `Admin settings.feeds_min_interval`
- [X] T017 [P] `apps/files/tests/Service/Feeds/FeedAccessServiceTest.php`: owner, Upload-share member, read-only share, non-member, public-share context, Team folder / external mount rejection, feature switches off
- [X] T018 [P] `apps/files/tests/Service/Feeds/FeedCredentialsTest.php` and `TransferBudgetTest.php`: encryption round trip, never serialised, host binding (port/IDN variants), budget skip/commit/unlimited/UTC rollover/purge
- [X] T019 [P] `apps/files/tests/Db/FeedMapperTest.php` (claim atomicity and stale reclaim, due query, token uniqueness) and `FeedRunMapperTest.php` / `FeedUsageMapperTest.php` (upsert, purge) extending `Test\TestCase`; `apps/files/tests/Listener/BeforeAppConfigSetListenerTest.php` for admin value validation

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: A folder member adds a file from an `http(s)` URL; it is downloaded in the background with progress and notification.

**Independent Test**: With feeds disabled, add a link to a public file; it lands in the folder with the expected name and the user is notified (quickstart §1).

### Tests for User Story 1

- [X] T020 [P] [US1] `apps/files/tests/Service/Feeds/FeedFetcherTest.php`: streamed sink, announced size over max refused before transfer, actual size over max aborts and deletes partial file, empty body and non-2xx fail, manual redirect loop (max 5, guard applied per hop), credentials dropped on host change/redirect, SHA-256 of content
- [X] T021 [P] [US1] `apps/files/tests/Service/Feeds/FeedWriterTest.php`: new file, `name (2).ext` on collision without touching existing file, filename sanitisation of `data-model.md` `Feed.file_name`, collision with a folder fails, quota/read-only/lock failures reported
- [X] T022 [P] [US1] `apps/files/tests/Service/Feeds/FeedRunnerTest.php` (one-off path): success deletes the one-off feed and sends `feed_link_ready`, failure sends `feed_run_failed` and deletes it, budget exceeded skips with notification, creator without Upload permission → no fetch/write, master switch off → `skipped:disabled`
- [X] T023 [P] [US1] `apps/files/tests/Controller/FeedControllerTest.php` (check + create-once): member allowed; non-member, read-only member, public-share, Team folder rejected; `422 address_not_reachable`; `413 too_large`; `429 budget_exceeded`; secrets never returned
- [X] T024 [P] [US1] Vitest `apps/files/src/newMenu/addFromLink.spec.ts` (`enabled()`: needs CREATE permission, authenticated, capability on, not public share, not Team folder/external) and `apps/files/src/components/AddFromLinkDialog.spec.ts` (debounced check, refusal message, name suggestion)

### Implementation for User Story 1

- [X] T025 [US1] Implement `apps/files/lib/Service/Feeds/FeedFetcher.php`: guard-driven request loop via `IClientService` (`allow_redirects => false`, max 5 hops, 30 s connect timeout, no overall timeout, proxy honoured, user agent `Nextcloud-Server-Crawler/<version>`), `on_headers` size/budget pre-check, curl progress abort over `Admin settings.feeds_max_file_size`, temp file via `ITempManager`, content hash, credential attachment through T011
- [X] T026 [US1] Implement `apps/files/lib/Service/Feeds/FeedWriter.php`: resolve the folder owner's user folder via `IRootFolder` (no session), re-check creator permission via T010, write new file with `Folder::getNonExistingName()` for one-off links, stream content, honour locking/quota/trash
- [X] T027 [US1] Implement `apps/files/lib/Service/Feeds/FeedRunner.php` (claim → access/flag/budget checks → fetch → write → record run/status → notify/audit → release claim; one-off feeds deleted afterwards; failure counter per spec FR-017 handled in US2) and `apps/files/lib/BackgroundJob/FeedRunJob.php` (`QueuedJob` + `IParallelAwareJob`, `setAllowParallelRuns(true)`, args `feedId`, `startedBy`)
- [X] T028 [US1] Implement the create/check part of `apps/files/lib/Service/Feeds/FeedService.php` (validation of `data-model.md` `Feed.url`, `Feed.file_name`, `Feed.credential_type`; suggested name from `Content-Disposition` else last path segment, sanitised; one-off creation queues `FeedRunJob`) and `apps/files/lib/Controller/FeedController.php` endpoints `POST /feeds/check`, `POST /feeds` (schedule `once`), `GET /feeds/{id}`, `GET /feeds/usage` with member check first, per contracts/feeds-api.md
- [X] T029 [US1] Register routes `feeds/check`, `feeds`, `feeds/{id}`, `feeds/usage` in `apps/files/appinfo/routes.php` and regenerate `apps/files/openapi.json` (+ `openapi-full.json` if present) via the repo's OpenAPI tooling
- [X] T030 [P] [US1] Frontend: API client `apps/files/src/services/feeds.ts` (check, create, get, usage), `apps/files/src/newMenu/addFromLink.ts` registered next to `newFolder.ts` in `apps/files/src/init.ts`, and `apps/files/src/components/AddFromLinkDialog.vue` (URL, optional sign-in username/password or token, name override, immediate address refusal text "This address can't be reached from Nextcloud", progress placeholder from polling `GET /feeds/{id}`)
- [X] T031 [US1] Wire notifications: ensure `FeedNotifier` (T013) is called for link success/failure from `FeedRunner`, and run `build/autoloaderchecker.sh` after the new PHP files

**Checkpoint**: Add from link works end to end and is testable independently (MVP)

---

## Phase 4: User Story 2 - Keep a file up to date with a scheduled feed (Priority: P1)

**Goal**: Scheduled feeds update one file in place when content changes, keep versions, pause after 5 failures, and do not block each other.

**Independent Test**: Hourly feed against a changing source: first run creates, changed run creates a version with the same file id, unchanged run touches nothing (quickstart §3 steps 1–2, 4).

### Tests for User Story 2

- [X] T032 [P] [US2] Extend `FeedRunnerTest.php`: unchanged hash → no write and status `unchanged`; changed → in-place update, `target_file_id` kept, version created; 5 consecutive failures pause (`pause_reason` per `data-model.md` `Feed.pause_reason`) and notify creator and owner; success resets `consecutive_failures`; concurrent claim loser exits; `pending_run` coalescing
- [X] T033 [P] [US2] Extend `FeedWriterTest.php`: update via `putContent` keeps file id and creates a version through `OCA\Files_Versions`, locked file fails the run, target-name collision with file not created by the feed fails first run
- [X] T034 [P] [US2] `apps/files/tests/BackgroundJob/FeedSchedulerTest.php` and `FeedRunJobTest.php`: due feeds enqueued once, paused/trigger/once skipped, `next_run` advanced at claim, one slow job does not stop enqueuing others, disabled master switch skips
- [X] T035 [P] [US2] `apps/files/tests/Service/Feeds/FeedServiceTest.php` and extend `FeedControllerTest.php`: schedule below minimum → `400 interval_too_short`, new feed queues first run immediately (`FeedRun.start_method` `create`), list returns rows with last run/next run/creator

### Implementation for User Story 2

- [X] T036 [US2] Extend `FeedService.php` with create (schedule types `hourly|daily|weekly`, `data-model.md` `Feed.schedule_*` validation, minimum interval, immediate first run) and `FeedController::index` (`GET /feeds?folderId=`) and the list representation per contracts/feeds-api.md (host, lastRun, nextRun, creator, `signed`)
- [X] T037 [US2] Extend `FeedRunner.php`/`FeedWriter.php`: hash comparison against `data-model.md` `Feed.last_hash`, in-place update through the node, `target_file_id` binding, status values per `Feed.last_status`, failure counting and pause after 5, `pending_run` follow-up, next-run computation via T008
- [X] T038 [US2] Implement `apps/files/lib/BackgroundJob/FeedScheduler.php` (`TimedJob`, 300 s, `TIME_SENSITIVE`): enqueue due feeds, purge usage (7 days) and runs (30 days); register the job in `apps/files/appinfo/info.xml`
- [X] T039 [P] [US2] Frontend: `apps/files/src/components/FeedEditor.vue` (schedule picker hourly/daily/weekly, name, file name, "Keep this up to date" toggle in `AddFromLinkDialog.vue`) and the folder sidebar tab `apps/files/src/sidebar/providers/feedsTab.ts` + `FeedsTab.vue` listing name, source host, schedule, last run (time, result, size), next run, creator; tab only for folders and not for public shares / unsupported mounts
- [X] T040 [P] [US2] Vitest `apps/files/src/components/FeedEditor.spec.ts` and `apps/files/src/sidebar/providers/feedsTab.spec.ts` (tab visibility, minimum interval from capabilities, list rendering)

**Checkpoint**: Scheduled feeds work independently

---

## Phase 5: User Story 3 - Whole team can look after feeds (Priority: P1)

**Goal**: Every folder member can edit, pause, resume, delete and run every feed; saved credentials are kept, bound to their host and never shown.

**Independent Test**: As a second member, change a feed's URL without re-entering saved credentials and run it (quickstart §3 step 3).

### Tests for User Story 3

- [X] T041 [P] [US3] Extend `FeedControllerTest.php`: member B can `PUT`/pause/resume/run/delete A's feed; non-member gets `403` with no data (including trigger URL); omitted `credentials` keeps secret; `type: none` removes; host change marks credentials unusable until re-entered or `confirmCredentialsForHost: true`; `409` run on disabled feeds; responses expose only `credentialType`/`hasCredentials`
- [X] T042 [P] [US3] Extend `FeedFetcherTest.php`/`FeedRunnerTest.php`: saved credentials never sent after URL host change, via redirect to another host, or via trigger-supplied `url` (SC-005); resume sets resumer as creator and requires Upload permission

### Implementation for User Story 3

- [X] T043 [US3] Implement update/pause/resume/delete/run-now in `FeedService.php` and `FeedController.php` (`PUT /feeds/{id}`, `POST /feeds/{id}/pause|resume|run`, `DELETE /feeds/{id}`) with `FeedAccessService` check before any change; credential host-binding rules per research R3 for `data-model.md` `Feed.credential_host` and `Feed.credential_type`; resume resets `consecutive_failures` and sets creator; Run now queues `FeedRunJob` with `start_method` `run_now` (`FeedRun.started_by` = uid)
- [X] T044 [US3] Add the new routes to `apps/files/appinfo/routes.php`, regenerate `apps/files/openapi.json`, and extend the frontend: edit/pause/resume/delete/Run now actions and "Saved — leave empty to keep" credential fields in `apps/files/src/components/FeedEditor.vue` and `FeedsTab.vue`, API calls in `apps/files/src/services/feeds.ts`

**Checkpoint**: Team management works independently

---

## Phase 6: User Story 4 - Trigger a feed from a build system (Priority: P2)

**Goal**: A public signed or unsigned `POST` queues a run of a *When triggered* feed.

**Independent Test**: POST to a trigger URL → `202` and a run; wrong signature → `401`, no run (quickstart §4).

### Tests for User Story 4

- [X] T045 [P] [US4] `apps/files/tests/Controller/FeedTriggerControllerTest.php`: `202 {"run":"queued"}`, `401` on missing/wrong signature over the raw body (constant-time), `404` for unknown/paused/disabled (indistinguishable), `429` after 30 calls/min per feed, `400` on invalid JSON / bad `name` (`/`, `\`, NUL, control, `.`, `..`, empty, >255) / `url` with userinfo or non-http, 16 KiB body cap, order of checks per contracts/trigger-endpoint.md
- [X] T046 [P] [US4] Extend `FeedRunnerTest.php`/`FeedFetcherTest.php`: `url` override passes full guard on every hop and keeps the stored URL, credentials sent only if override host equals credential host, `name` override creates/uses a separate file and leaves `target_file_id` binding untouched
- [X] T047 [P] [US4] Behat `build/integration/features/feeds.feature` (+ any needed step definitions in `build/integration/features/bootstrap/`): OCS feed CRUD as owner/member/non-member and trigger `202/401/404/400` against a local test HTTP server

### Implementation for User Story 4

- [X] T048 [US4] Implement `apps/files/lib/Controller/FeedTriggerController.php` (`#[PublicPage]`, `#[NoCSRFRequired]`; route `POST /feeds/trigger/{token}` in `apps/files/appinfo/routes.php`) following the processing order of contracts/trigger-endpoint.md, `ILimiter::registerAnonRequest('files-feed-trigger-' . $feedId, 30, 60, '')`, HMAC-SHA256 with `hash_equals`, queue `FeedRunJob` with per-run `url`/`name` overrides and client IP as `FeedRun.started_by`
- [X] T049 [US4] Support `trigger` schedule in `FeedService.php`: generate `data-model.md` `Feed.trigger_token` (32 random bytes base64url via `ISecureRandom`), optional signing secret (`Feed.signing_secret`: empty string clears on `PUT`, omitted keeps), return `triggerUrl` and `signed` only to members; apply `url`/`name` overrides in `FeedRunner.php`
- [X] T050 [P] [US4] Frontend: "When triggered" option in `FeedEditor.vue` with copyable trigger URL, signing secret field, and warning that unsigned triggers are open to anyone who knows the URL; Vitest case in `FeedEditor.spec.ts`

**Checkpoint**: Triggers work independently

---

## Phase 7: User Story 5 - Admin controls and internal systems (Priority: P2)

**Goal**: Admin switches, internal hosts, size limit, budget and minimum interval are configurable, enforced at run time and audited.

**Independent Test**: Add `*.site.internal`; a matching host resolving to a private address works, another private address does not (quickstart §2).

### Tests for User Story 5

- [X] T051 [P] [US5] Extend `OutboundAddressGuardTest.php`/`FeedFetcherTest.php`: redirect from an allowed internal host to a non-listed private address fails the run, empty list refuses private addresses, lowered limits and removed hosts apply on the next run
- [X] T052 [P] [US5] Extend `FeedRunnerTest.php`/`FeedControllerTest.php`/`FeedTriggerControllerTest.php`: master switch off hides capabilities, API `404 feature_disabled`, queued runs exit `skipped:disabled` (not counted as failure), trigger `404`; `feeds_enabled=false` keeps one-off links working
- [X] T053 [P] [US5] Vitest for the admin section `apps/files/src/views/SettingsAdmin.spec.ts` (renders and saves the six settings, shows validation messages)

### Implementation for User Story 5

- [X] T054 [US5] Add the "Add from link and feeds" section to `apps/files/src/views/SettingsAdmin.vue` for the keys in `data-model.md` `Admin settings.*` (switches, internal hosts list, max size, daily budget, minimum interval; help text about cron/parallel workers per plan Constraints)
- [X] T055 [US5] Ensure audit of every admin setting change: verify `admin_audit`'s app-config path covers the new keys, otherwise dispatch the event from `BeforeAppConfigSetListener.php` with old/new non-secret values; add a test case to `BeforeAppConfigSetListenerTest.php`
- [X] T056 [US5] Make `FeedRunner.php`, `FeedService.php`, `FeedController.php` and `FeedTriggerController.php` read limits and flags at run/request time (never cached) and apply `Admin settings.feeds_max_file_size`, `.feeds_daily_budget`, `.feeds_min_interval` and `.feeds_internal_hosts` per contracts/admin-settings.md

**Checkpoint**: Admin controls work independently

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P2)

**Goal**: Feeds pause or transfer when their creator loses access, is disabled or deleted; file deletion removes the feed.

**Independent Test**: Remove the creator's share; the feed pauses and members are notified (quickstart §5).

### Tests for User Story 6

- [X] T057 [P] [US6] `apps/files/tests/Listener/FeedShareListenerTest.php`, `FeedUserListenerTest.php`, `FeedNodeDeletedListenerTest.php`: share removed/permission lost → pause `creator_lost_access` and members notified with the spec message; user disabled → all feeds paused; user deleted → feeds in others' folders move to folder owner and keep running, feeds in own folders deleted; target file deleted → feed deleted; folder move/rename → no action
- [X] T058 [P] [US6] Extend `FeedSchedulerTest.php`: membership sweep pauses feeds whose creator lost Upload permission without any event (SC-007), cached per creator/folder pair within one sweep

### Implementation for User Story 6

- [X] T059 [P] [US6] Implement listeners `apps/files/lib/Listener/FeedShareListener.php`, `FeedUserListener.php`, `FeedNodeDeletedListener.php` and register them in `apps/files/lib/AppInfo/Application.php` (share deleted / deleted-from-self, user changed `enabled`, before/after user deleted, node deleted)
- [X] T060 [US6] Extend `FeedService.php` with `pauseForLostAccess`, `transferToOwner` and `deleteByTargetFile`, and `FeedNotifier.php` with the all-members notification (recipients via `OCP\Share\IManager`, message from spec US6)
- [X] T061 [US6] Add the membership sweep to `FeedScheduler.php` (every 5 minutes, distinct creator/folder pairs) and the pre-run creator access check in `FeedRunner.php` (no fetch/write, pause via T060)

**Checkpoint**: Lifecycle handling works independently

---

## Phase 9: User Story 7 - Visibility in Activity and audit (Priority: P3)

**Goal**: Members see feed changes and updates in the folder Activity stream; admins see lifecycle and every run in the audit log.

**Independent Test**: Perform each action and verify one Activity and one audit entry with the correct actor and no secrets (quickstart §5 step 4).

### Tests for User Story 7

- [X] T062 [P] [US7] `apps/files/tests/Activity/FeedProviderTest.php` (parse subjects, message "<Feed> updated {file} — feed set up by {user}") and `apps/files/tests/Service/Feeds/FeedAuditLoggerTest.php` (run entry has feed id, URL without credentials, bytes, result, start method `schedule` / `run_now:<uid>` / `trigger:<ip>`; credential edit logged as "sign-in changed"; secrets absent)
- [X] T063 [P] [US7] Extend `FeedServiceTest.php`/`FeedRunnerTest.php`: exactly one Activity event per link added, feed created/edited/paused/resumed/deleted and file updated; Activity/audit failures are caught and do not fail a run

### Implementation for User Story 7

- [X] T064 [US7] Implement `apps/files/lib/Activity/FeedProvider.php` plus its setting and filter registration (follow existing providers in `apps/files/lib/Activity/`), register in `apps/files/appinfo/info.xml`
- [X] T065 [US7] Emit Activity events via `OCP\Activity\IManager` (folder id as object) and audit events through `FeedAuditLogger` from `FeedService.php`, `FeedRunner.php` and the lifecycle code of US6; wrap both in try/catch with logging

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T066 [P] Implement `apps/files/lib/Service/Feeds/FeedStatistics.php` and `apps/files/lib/Command/Feeds/Stats.php` (`occ files:feeds:stats`, JSON: links added, feeds by schedule type, runs per day, median run size, unchanged share) per research R12 (FR-035), register in `apps/files/appinfo/info.xml`, with `apps/files/tests/Service/Feeds/FeedStatisticsTest.php`
- [X] T067 [P] Security pass: grep tests and code for credential, signing secret and userinfo leakage in logs, Activity, notifications and error messages (SC-005, SC-009); add any missing assertions to existing tests
- [ ] T068 Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `composer run cs:fix`, `composer run psalm`, `npm run lint` and fix findings; confirm SPDX headers on every new file
- [ ] T069 Run the PHPUnit suites (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/Feeds`, `…/Controller`, `…/BackgroundJob`, `…/Listener`, `…/Db`) and Vitest (`npm run test -- apps/files`)
- [ ] T070 Validate on a live instance following `quickstart.md` §1–§6 and record the result for the contributor, who must repeat it themselves
- [X] T071 Prepare contributor hand-off notes (not committed code): recommend a design ticket first and the PR split from plan.md (guard + Add from link, feeds core + scheduler, trigger, lifecycle + Activity/audit, admin settings + UI polish), and flag guard, credential binding and trigger signature for human security review

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; T002 needs T006 for the settings it reads
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (Phase 3)**: after Phase 2. Creates the shared pipeline (`FeedFetcher`, `FeedWriter`, `FeedRunner`, `FeedController`, `FeedService`) that later stories extend
- **US2 (Phase 4)**: after US1 (extends runner, writer, service, controller)
- **US3 (Phase 5)**: after US2 (needs list/editor UI and feed rows to edit); service/controller work can overlap with US2's frontend
- **US4 (Phase 6)**: after US2 (needs the run pipeline and `FeedService`); independent of US3
- **US5 (Phase 7)**: backend enforcement already exists from Phase 2/3; can start after US1, admin UI is independent of US2–US4
- **US6 (Phase 8)**: after US2 (needs scheduler and pause logic)
- **US7 (Phase 9)**: after US2; events from US3/US4/US6 are added as those exist (T065 touches their code)
- **Polish (Phase 10)**: after all desired stories

### Within Each Story

- Tests are written first and must fail before implementation
- Db/models → services → controllers/jobs → routes/OpenAPI → frontend

### Parallel Opportunities

- Phase 2: T004, T005, T006, T008–T013 touch different files; test tasks T015–T019 run in parallel once their targets exist
- Each story: all test tasks marked [P] together; frontend tasks (T030, T039, T040, T050) in parallel with backend work once the API contract is fixed
- After US2: US3, US4, US5 and US6 can proceed in parallel by different developers (shared files `FeedService.php`, `FeedRunner.php`, `routes.php` need coordinated merges)

---

## Parallel Example: User Story 1

```bash
Task: "FeedFetcherTest in apps/files/tests/Service/Feeds/FeedFetcherTest.php"
Task: "FeedWriterTest in apps/files/tests/Service/Feeds/FeedWriterTest.php"
Task: "FeedRunnerTest (one-off) in apps/files/tests/Service/Feeds/FeedRunnerTest.php"
Task: "FeedControllerTest (check + create-once) in apps/files/tests/Controller/FeedControllerTest.php"
Task: "Frontend client/menu/dialog in apps/files/src (T030) alongside backend T025–T028"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 User Story 1
3. **STOP and VALIDATE**: quickstart §1 (and §2 for the guard)
4. This matches PR 1 of the proposed split (guard + Add from link)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → add from link (MVP)
3. US2 + US3 → feeds core and team management (PR 2)
4. US4 → trigger endpoint (PR 3)
5. US6 + US7 → lifecycle, Activity, audit (PR 4)
6. US5 admin UI + polish (PR 5); backend limits ship earlier with the foundation
7. Each step is independently testable and must not break previous stories

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Do not add `Signed-off-by`; commits carry the required `Assisted-by` trailer and follow Conventional Commits (AGENTS.md)
- Keep code comments minimal and descriptive of the code only
- Never log, store in Activity, notify or return credentials, signing secrets or userinfo
