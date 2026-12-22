---

description: "Task list for implementing Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (ocs-api.md, trigger-endpoint.md, admin-settings.md, ui.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (`AGENTS.md` → *Tests*: "Every logic change must come with tests that would fail if that logic broke", "Pull requests without tests for new or modified logic will not be accepted") and plan gate G4 / research R16 make tests mandatory. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered as its own increment. Phases also map onto the five PRs of the plan's *Delivery slicing* (see *Implementation Strategy*).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names the exact file(s) it touches

## Path Conventions

- Backend: `apps/files/lib/…` (namespace `OCA\Files\…`, feature services in `OCA\Files\Feed\…`)
- Backend tests: `apps/files/tests/…` mirroring `lib/` (PHPUnit; DB tests carry `#[Group('DB')]` / `@group DB` like `apps/files/tests/Db/TransferOwnershipMapperTest.php`)
- Frontend: `apps/files/src/…` (TypeScript + Vue 3), Vitest specs as `*.spec.ts` next to the source
- Integration: `build/integration/files_features/feeds.feature` with context `build/integration/features/bootstrap/FeedsContext.php`
- Data-model citations use the form `data-model.md` `Entity.field`, where *Entity* is the heading name in data-model.md: `Feed` (table `files_feeds`), `Run request` (table `files_feed_runs`), `Daily usage` (table `files_feed_usage`). Constraints are not repeated here; the cited definition is canonical.

## Conventions that apply to every task

- Every new file starts with the SPDX header (`SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors`, `SPDX-License-Identifier: AGPL-3.0-or-later`); PHP files use `declare(strict_types=1);`.
- After adding PHP classes, run `build/autoloaderchecker.sh` (AGENTS.md) and commit the regenerated `apps/files/composer/composer/autoload_*.php`.
- Permission checks run on the server **before** the guarded operation (AGENTS.md, plan gate G2).
- Secrets (sign-in details, signing secret, trigger token) never appear in API responses, logs, Activity, notifications or audit parameters.
- Commits: Conventional Commits with scope `files`, an `Assisted-by:` trailer, no `Signed-off-by` (left to the contributor).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Contributor alignment and the skeleton every later phase builds on

- [X] T001 Draft the discussion-ticket text recommended in plan.md (*Constitution Check → Recommendation*: placement in `apps/files`, the custom address policy bypassing `DnsPinMiddleware`/`RemoteHostValidator`, the legacy `post_update_permissions` hook) and hand it to the contributor to post; do not post it yourself. Record the resulting ticket link at the top of specs/001-folder-feeds/plan.md under *Recommendation to the contributor*
- [X] T002 [P] Create the exception classes in apps/files/lib/Feed/Exception/: `AddressRefusedException.php` (reason codes `scheme` | `credentials_in_url` | `unreachable_address` | `invalid_url` | `dns` from contracts/ocs-api.md `POST /links/check`), `FeedValidationException.php` (carries `field` and localised message for the 400 `{message, field}` body), `FeedAccessDeniedException.php` (flag distinguishing 403 "visible but no rights" from 404 "not visible"), `FeatureDisabledException.php`, and `FetchFailedException.php` (carries one of the run result codes in data-model.md *Run result codes*)
- [X] T003 [P] Add the psalm response types `FilesFeed`, `FilesFeedSchedule`, `FilesFeedLastRun`, `FilesFeedCreator`, `FilesFeedLink`, `FilesFeedLinkCheck` and `FilesFeedSettings` to apps/files/lib/ResponseDefinitions.php exactly as shaped in contracts/ocs-api.md *Shared types* and contracts/admin-settings.md (no secret fields)
- [X] T004 [P] Create the typed OCS client skeleton apps/files/src/services/Feeds.ts with TypeScript types mirroring contracts/ocs-api.md (`FilesFeed`, `FilesFeedAuthInput`, `FilesFeedScheduleInput`, link check/progress responses) and an empty export surface that later stories fill in

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, settings, access rules and safe fetching that every user story depends on (plan PR 1 "Foundation" minus admin UI, and PR 2 "Safe fetching")

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T005 Create migration apps/files/lib/Migration/Version36000Date20261212000000.php (`SimpleMigrationStep`) creating tables `files_feeds`, `files_feed_runs` and `files_feed_usage` with column types, nullability and defaults exactly as defined in data-model.md for `Feed.id`, `Feed.kind`, `Feed.display_name`, `Feed.folder_id`, `Feed.folder_owner_uid`, `Feed.creator_uid`, `Feed.url`, `Feed.network_class`, `Feed.file_name`, `Feed.file_id`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.signing_secret`, `Feed.trigger_token`, `Feed.trigger_token_hash`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.next_run_at`, `Feed.paused`, `Feed.paused_reason`, `Feed.failure_count`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_size`, `Feed.last_fingerprint`, `Feed.progress_bytes`, `Feed.progress_total`, `Feed.run_token`, `Feed.run_started_at`, `Feed.created_at`, `Feed.updated_at` (indexes `files_feeds_folder`, `files_feeds_creator`, `files_feeds_file`, `files_feeds_due`, `files_feeds_owner`), for `Run request.id`, `Run request.feed_id`, `Run request.started_by`, `Run request.actor_uid`, `Run request.client_ip`, `Run request.override_url`, `Run request.override_name`, `Run request.requested_at` (index `files_feed_runs_feed`) and for `Daily usage.id`, `Daily usage.user_id`, `Daily usage.day`, `Daily usage.bytes` (unique `files_feed_usage_uday`)
- [X] T006 Bump `<version>` in apps/files/appinfo/info.xml so the new migration is executed on upgrade
- [X] T007 [P] Create entity apps/files/lib/Db/Feed.php (extends `OCP\AppFramework\Db\Entity`) with typed getters/setters for all columns of data-model.md `Feed`, class constants for `Feed.kind`, `Feed.network_class`, `Feed.auth_type`, `Feed.schedule_type`, `Feed.paused_reason` and the *Run result codes* used by `Feed.last_result`; add no JSON serialisation of `Feed.auth_secret`, `Feed.signing_secret`, `Feed.trigger_token` or `Feed.trigger_token_hash`
- [X] T008 [P] Create entity apps/files/lib/Db/FeedRunRequest.php with typed fields and constants for data-model.md `Run request.feed_id`, `Run request.started_by`, `Run request.actor_uid`, `Run request.client_ip`, `Run request.override_url`, `Run request.override_name`, `Run request.requested_at`
- [X] T009 Create mapper apps/files/lib/Db/FeedMapper.php (`QBMapper`): `find(int $id)`, `findFeedsByFolder(int $folderId)` (only data-model.md `Feed.kind` = feed), `findByCreator(string $uid)`, `findByFileId(int $fileId)`, `findDue(int $now, int $limit)` (not `Feed.paused`, `Feed.next_run_at` ≤ now, kind feed), `findByFolderOwner(string $uid)`, `claim(int $id, string $token, int $now, int $staleBefore)` / `release(int $id, string $token)` implementing the atomic `UPDATE … WHERE run_token IS NULL OR run_started_at < :stale` from research R6 on data-model.md `Feed.run_token` and `Feed.run_started_at`, and `deleteFinishedOneOffsBefore(int $ts)` (depends on T007)
- [X] T010 [P] Create mapper apps/files/lib/Db/FeedRunRequestMapper.php: `insert`, `findPendingForFeed(int $feedId)` ordered by data-model.md `Run request.requested_at`, `hasPendingWithoutOverrides(int $feedId, string $startedBy)` (coalescing on `Run request.override_url`/`Run request.override_name` IS NULL plus same `Run request.started_by`), `countPending(int $feedId)`, `deleteByFeed(int $feedId)` (depends on T008)
- [X] T011 [P] Create mapper apps/files/lib/Db/FeedUsageMapper.php with `getUsage(string $uid, int $day)`, `reserve(string $uid, int $day, int $bytes, int $budget): bool` (insert-if-missing then atomic `UPDATE … SET bytes = bytes + :n WHERE … AND bytes + :n <= :budget`, retry on unique-constraint violation, unlimited when budget is 0), `deleteOlderThan(int $day)` and `deleteForUser(string $uid)` on data-model.md `Daily usage.user_id`, `Daily usage.day`, `Daily usage.bytes` (research R7)
- [X] T012 [P] Mapper tests apps/files/tests/Db/FeedMapperTest.php (DB group): claim is exclusive for two tokens, stale claim (> 6 h) can be taken over, release by wrong token is a no-op, `findDue` skips paused/triggered/oneoff rows, `findFeedsByFolder` excludes one-offs
- [X] T013 [P] Mapper tests apps/files/tests/Db/FeedRunRequestMapperTest.php (DB group): ordering, coalescing lookup, pending count
- [X] T014 [P] Mapper tests apps/files/tests/Db/FeedUsageMapperTest.php (DB group, run on sqlite **and** pgsql): reservation refuses when it would exceed the budget, two reservations racing on a fresh row both resolve via retry, budget 0 always succeeds and still records bytes, `deleteOlderThan` keeps the last 7 days

### Settings and capabilities

- [X] T015 Add the six keys `feeds_allow_links`, `feeds_allow_feeds`, `feeds_internal_hosts`, `feeds_max_file_size`, `feeds_daily_budget`, `feeds_min_interval` with types, defaults and lazy flags from contracts/admin-settings.md and research R14 to apps/files/lib/ConfigLexicon.php
- [X] T016 Create apps/files/lib/Feed/FeedSettings.php: typed accessor over `IAppConfig` for the six keys, `linksEnabled()`, `feedsEnabled()` (both switches true), `internalHosts(): InternalHostList`, `maxFileSize()`, `dailyBudget()`, `minInterval()`, plus `validate(array $partial): void` that throws `FeedValidationException` with the field name for out-of-range values (ranges from contracts/admin-settings.md) — used by both the admin endpoint and `BeforeAppConfigSetListener` (depends on T015 and T018; T018 has no dependencies, so do it first)
- [X] T017 [P] Extend apps/files/lib/Capabilities.php with `files.feeds: { links_enabled, feeds_enabled, min_interval, max_file_size }` read from `FeedSettings`; do **not** touch apps/files/lib/PublicCapabilities.php (contracts/admin-settings.md *Capabilities*); extend the existing capabilities test in apps/files/tests/ accordingly

### Safe fetching (SSRF protection, FR-006–FR-012, FR-043)

- [X] T018 [P] Create apps/files/lib/Feed/InternalHostList.php: parse/normalise entries (lowercase, IDN→ASCII, trailing dot stripped, IPv6 brackets stripped), accept exact host names, `*.`-suffix wildcards (subdomains only, not apex) and IP literals, reject invalid entries and lists over 500 entries, `matches(string $host): bool` (research R2 *Internal hosts list matching*)
- [X] T019 [P] Unit tests apps/files/tests/Feed/InternalHostListTest.php: exact match, wildcard matches subdomain but not apex, case/IDN folding, IPv6 literal, invalid entries refused, 501 entries refused
- [X] T020 Create apps/files/lib/Feed/AddressPolicy.php: `check(string $url): AddressCheckResult` enforcing scheme `http`/`https`, no userinfo, URL ≤ 2048 chars (data-model.md `Feed.url`), host normalisation, resolution of all A/AAAA records (behind a small injectable resolver interface so tests can stub DNS), classification via `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier`, always refusing unspecified/multicast addresses, returning the data-model.md `Feed.network_class` (`public` | `internal`) and the list of IPs to pin, or throwing `AddressRefusedException`; plus `sameOrigin(string $a, string $b): bool` (scheme/host/port with default ports) reused by edit and trigger; must not read `allow_local_remote_servers` (FR-043) (depends on T002, T016, T018)
- [X] T021 [P] Unit tests apps/files/tests/Feed/AddressPolicyTest.php: public host → public; private/loopback/link-local unlisted → refused; listed private → internal; mixed public+private records → treated as non-public; `0.0.0.0`, `::`, multicast always refused even if listed; `ftp://`, `file://`, userinfo, over-long URL refused; `allow_local_remote_servers=true` does not change any result; `sameOrigin` with explicit vs default ports
- [X] T022 [P] Create apps/files/lib/Feed/FeedUrlRedactor.php producing `scheme://host[:port]/path` (userinfo, query, fragment dropped) per contracts/admin-settings.md *Redaction*; with tests in apps/files/tests/Feed/FeedUrlRedactorTest.php
- [X] T023 Create apps/files/lib/Feed/FeedHttpFetcher.php on `IClientService` per research R2/R3: options `nextcloud.allow_local_address = true`, `allow_redirects = false`, `stream = true`, `connect_timeout = 30`, `timeout = 0`, `read_timeout = 300`, `Accept-Encoding: identity`, `decode_content = false`, default crawler user agent; per hop run `AddressPolicy::check`, pin IPs with `CURLOPT_RESOLVE`, verify `on_stats` primary IP is pinned (skip only for proxied requests); manual redirects up to 5 (`failed_redirects` beyond); attach `Authorization` (Basic/Bearer from decrypted data-model.md `Feed.auth_secret`) only when the hop is same-origin with the saved URL; `head(...)` for name/size suggestion; `download(...)` streaming 1 MiB chunks into an `ITempManager` file with incremental SHA-256, refusing on `Content-Length` > max size or > remaining budget, aborting mid-stream on either limit via a per-chunk callback (used by `BudgetService::reserve`), progress callback for data-model.md `Feed.progress_bytes`/`Feed.progress_total`, non-2xx → `failed_http_status` without keeping the body, temp file always removed in `finally` unless handed to the caller; returns a result object (temp path, bytes, fingerprint, headers) (depends on T020, T011)
- [X] T024 [P] Unit tests apps/files/tests/Feed/FeedHttpFetcherTest.php with a mocked `IClientService`/resolver: 6th redirect fails; redirect to unlisted private address refused before any request; credentials dropped on cross-origin redirect and kept on same-origin; primary-IP mismatch fails the run; announced size over limit refused before body read; unannounced oversize aborted and temp file removed; 4xx/5xx body never returned; budget callback refusal aborts with `budget_reached`; fingerprint equals `hash('sha256', content)`
- [X] T025 [P] Create apps/files/lib/Feed/FeedFileNameResolver.php per research R5: priority user input → `Content-Disposition` (`filename*` RFC 5987, then `filename`) → last URL path segment (percent-decoded) → `download`; reject `/`, `\`, `..`, NUL/control characters; cap at 250 bytes keeping the extension; validate with `IFilenameValidator::validateFilename()`; **reject** for user/trigger input, **sanitise** (`sanitizeFilename()` then validate again) for header/URL names; result satisfies data-model.md `Feed.file_name`
- [X] T026 [P] Unit tests apps/files/tests/Feed/FeedFileNameResolverTest.php: RFC 5987 header wins, URL fallback with percent-encoding, `download` fallback, traversal/separators rejected for user and trigger names, sanitised for header names, Windows-compatible mode honoured, 300-byte name truncated with extension kept
- [X] T027 Create apps/files/lib/Feed/BudgetService.php: `today(): int` (`Ymd` in the instance default time zone, data-model.md `Daily usage.day`), `remaining(string $uid): ?int` (null = unlimited), `wouldExceed(string $uid, int $expected): bool`, `reserveChunk(string $uid, int $bytes): bool` delegating to `FeedUsageMapper::reserve` with `feeds_daily_budget` (research R7) (depends on T011, T016)
- [X] T028 [P] Tests apps/files/tests/Feed/BudgetServiceTest.php (DB group): skip decision uses used + expected, unlimited budget, day boundary in a non-UTC default time zone, overshoot never exceeds one chunk with interleaved reservations of two runs (SC-008)

### Access rules (FR-001–FR-004, research R11)

- [X] T029 Create apps/files/lib/Feed/FeedAccessChecker.php: `getFolderForLink(IUser $user, int $folderId): Folder` (needs `PERMISSION_CREATE`) and `getFolderForFeeds(IUser $user, int $folderId): Folder` (needs `PERMISSION_CREATE | PERMISSION_UPDATE`), both resolving through `IRootFolder::getUserFolder($uid)->getFirstNodeById()`; user must exist and be enabled; mount must be the user's home or a `shared` mount whose share type is `IShare::TYPE_USER`/`TYPE_GROUP` (federated, link, room, circle, deck refused); feeds additionally refused on `group` (Team folder) and `external`/`external-session` mounts; `isMember(string $uid, int $folderId): bool` for run-time checks; throws `FeedAccessDeniedException` (404 when not visible, 403 when visible without rights) (depends on T002)
- [X] T030 [P] Unit tests apps/files/tests/Feed/FeedAccessCheckerTest.php covering every row of the permission matrix in contracts/ocs-api.md (owner, user/group share with CREATE+UPDATE, CREATE only, read-only, federated, Team folder, external storage, disabled user, node not a folder, node not visible → 404)

**Checkpoint**: Storage, settings, address policy, fetcher, file names, budget and access checks exist with passing tests; no user-facing surface yet (plan PRs 1–2).

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads an HTTP(S) URL into the current folder in the background with progress, a numbered name on collision, and a success/failure notification.

**Independent Test**: With *Allow feeds* off, add a public file URL into a folder: the file appears with the right name and content and a "file ready" notification arrives; unreachable, oversized and non-HTTP(S) links are refused with a clear message (quickstart scenarios 1–4, 19).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T031 [P] [US1] Controller tests apps/files/tests/Controller/LinkApiControllerTest.php: `links/check` returns `url_ok=false` with reason for `ftp://`, userinfo and unlisted private address; suggested name from header vs URL; `too_large` when announced size exceeds max; `feeds_allowed=false` when feeds off; `POST /links` returns 202 with link id; 403 for read-only/federated, 404 for invisible folder; 403 `feature_disabled` when links off; `GET /links/{id}` 404 for another user
- [X] T032 [P] [US1] Unit tests apps/files/tests/Feed/FeedRunQueueTest.php: enqueue inserts a run request and adds one `RunFeedJob` per feed (`IJobList::has` prevents duplicates); identical override-less request is coalesced; more than 10 pending rows coalesce into the newest
- [X] T033 [P] [US1] Unit tests apps/files/tests/Feed/FeedRunServiceTest.php (one-off cases): success creates the file via the adder's view with `getNonExistingName` (`report (2).pdf`), sets data-model.md `Feed.file_id`/`Feed.last_result` and sends `feed_link_ready`; failure sends `feed_link_failed` with reason and leaves no file; quota/locked/permission exceptions map to `failed_quota`/`failed_locked`/`failed_permission`; budget skip sends `feed_budget_reached` once per day; links switched off → run dropped as `feature_disabled` without any HTTP request
- [X] T034 [P] [US1] Unit tests apps/files/tests/BackgroundJob/RunFeedJobTest.php: job claims the feed, drains pending requests oldest-first, releases, re-checks for late rows; second job without claim exits without running
- [X] T035 [P] [US1] Tests apps/files/tests/BackgroundJob/FeedCleanupJobTest.php: deletes data-model.md `Daily usage` rows older than 7 days (FR-034), one-offs finished more than 1 h ago (data-model.md *One-off lifecycle*) and their run requests, and clears stale data-model.md `Feed.run_token` claims
- [X] T036 [P] [US1] Extend apps/files/tests/Notification/NotifierTest.php for subjects `feed_link_ready` (links to file), `feed_link_failed` (reason rendered, no URL credentials) and `feed_budget_reached`
- [X] T037 [P] [US1] Vitest spec apps/files/src/newMenu/newFromLink.spec.ts: entry disabled without current user, on public share pages, without `Permission.CREATE`, or when capability `files.feeds.links_enabled` is false
- [X] T038 [P] [US1] Vitest spec apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts: debounced (400 ms) check call, verdict message shown, suggested name prefilled and editable, invalid name blocks submit, sign-in radio reveals the right fields, "Keep this up to date" hidden when `feeds_allowed` is false
- [X] T039 [P] [US1] Vitest spec apps/files/src/services/Feeds.spec.ts for the link functions (`checkLink`, `addLink`, `getLinkProgress`) request/response mapping

### Implementation for User Story 1

- [X] T040 [US1] Create apps/files/lib/Feed/FeedRunQueue.php: `enqueue(Feed $feed, string $startedBy, ?string $actorUid, ?string $clientIp, ?string $overrideUrl, ?string $overrideName)` writing data-model.md `Run request.started_by`, `Run request.actor_uid`, `Run request.client_ip`, `Run request.override_url`, `Run request.override_name`, `Run request.requested_at` with the coalescing and 10-row cap from data-model.md *Coalescing* / research R6, then `IJobList::add(RunFeedJob::class, ['feedId' => …])` unless `has()` (depends on T009, T010)
- [X] T041 [US1] Create apps/files/lib/Feed/FeedRunService.php with `runPending(Feed $feed)` and the one-off path: check feature switches first (drop with `feature_disabled`), resolve the folder through `FeedAccessChecker` for the charged user (link rights), set `IUserSession::setVolatileActiveUser()` for the run and reset it in `finally`, budget pre-check (`wouldExceed` with announced size), call `FeedHttpFetcher::download` with `BudgetService::reserveChunk` as chunk callback and a progress callback that updates data-model.md `Feed.progress_bytes`/`Feed.progress_total` at most every 1 MiB / 1 s, write with `Folder::getNonExistingName()` + `newFile()`, map exceptions to *Run result codes*, set `Feed.last_run_at`, `Feed.last_result`, `Feed.last_size`, `Feed.last_fingerprint`, `Feed.file_id`, delete the run request row, send `feed_link_ready`/`feed_link_failed`/`feed_budget_reached` notifications (depends on T023, T025, T027, T029, T040)
- [X] T042 [US1] Create apps/files/lib/BackgroundJob/RunFeedJob.php (`QueuedJob`, argument `feedId`, `setAllowParallelRuns(true)`): claim via `FeedMapper::claim` with a random data-model.md `Feed.run_token`, loop `FeedRunService::runPending` oldest-first, release in `finally`, re-check for pending rows and re-enqueue the job if any; exit silently when the claim fails or the feed no longer exists (depends on T041)
- [X] T043 [US1] Create apps/files/lib/BackgroundJob/FeedCleanupJob.php (`TimedJob`, daily): `FeedUsageMapper::deleteOlderThan(today − 7)`, delete one-offs whose data-model.md `Feed.last_run_at` is older than 1 h with their run requests, release claims older than 6 h (depends on T009, T011)
- [X] T044 [US1] Register `FeedCleanupJob` in `<background-jobs>` of apps/files/appinfo/info.xml
- [X] T045 [US1] Create apps/files/lib/Controller/LinkApiController.php (`OCSController`, `#[NoAdminRequired]`, `#[ApiRoute]`, OpenAPI annotations, no `#[PublicPage]`): `POST /api/v1/links/check` (`#[UserRateLimit(limit: 120, period: 60)]`; full `AddressPolicy` check, `FeedFileNameResolver` suggestion from `FeedHttpFetcher::head`, `announced_size`, `too_large`, and `feeds_allowed`/`allowed_schedules` computed server-side), `POST /api/v1/links` (`#[UserRateLimit(limit: 30, period: 60)]`; `keep_up_to_date=false` path: validate URL/name/auth per data-model.md `Feed.url`, `Feed.file_name`, `Feed.auth_type`, `Feed.auth_secret`, encrypt credentials with `ICrypto`, insert a row with data-model.md `Feed.kind` = oneoff and `Feed.schedule_type` = once, `Feed.display_name` = file name, enqueue with `started_by=create`, return 202 `{link}`), `GET /api/v1/links/{id}` (adder only, else 404). Run access and switch checks before any outbound request; map exceptions to the status codes in contracts/ocs-api.md (depends on T029, T040, T041)
- [X] T046 [US1] Extend apps/files/lib/Notification/Notifier.php with subjects `feed_link_ready`, `feed_link_failed` and `feed_budget_reached` (texts from contracts/admin-settings.md *Notifications*; reasons mapped from *Run result codes* to localised text; never include secrets or query strings)
- [X] T047 [US1] Wire DI where autowiring is not enough (e.g. the DNS resolver interface used by `AddressPolicy`) in apps/files/lib/AppInfo/Application.php
- [X] T048 [US1] Implement `checkLink`, `addLink` and `getLinkProgress` in apps/files/src/services/Feeds.ts using `@nextcloud/axios` and `generateOcsUrl('apps/files/api/v1/…')`
- [X] T049 [US1] Create apps/files/src/components/AddFromLink/AddFromLinkDialog.vue (`NcDialog`): URL field with 400 ms debounced check and inline verdict, editable file name validated with `@nextcloud/files` `validateFilename`, sign-in radio (None / Username & password / Token), primary button "Add", errors via `@nextcloud/dialogs`; leave a slot/section for the feed fields added in US2 (contracts/ui.md)
- [X] T050 [US1] Create apps/files/src/newMenu/newFromLink.ts (`enabled(context)` per contracts/ui.md, handler opens the dialog) and register it with `addNewFileMenuEntry` in apps/files/src/init.ts
- [X] T051 [US1] Implement the placeholder with progress after **Add** in apps/files/src/components/AddFromLink/AddFromLinkDialog.vue (or a helper apps/files/src/utils/linkPlaceholder.ts): insert a loading `File` node into the files store, poll `GET /links/{id}` every 2 s, replace it with the real node fetched via WebDAV on `done`, remove it and `showError(reason)` on `failed`; add a Vitest spec apps/files/src/utils/linkPlaceholder.spec.ts
- [X] T052 [US1] Add Behat scenarios for add-from-link (success into a folder, numbered name on collision, `ftp://` and unlisted loopback refused, read-only share 403, public-share visitor 401) in build/integration/files_features/feeds.feature with steps in build/integration/features/bootstrap/FeedsContext.php (local HTTP server on an internal-hosts-listed host), and register the context for the files suite in build/integration/behat.php or the suite configuration it uses

**Checkpoint**: User Story 1 works end-to-end on its own (plan PR 3); validate quickstart scenarios 1–4 and 19.

---

## Phase 4: User Story 2 - Keep a file up to date on a schedule (Priority: P1)

**Goal**: *Keep this up to date* creates a folder feed that runs immediately and then hourly/daily/weekly, replacing the file in place only when its content changed, and pauses after 5 consecutive failures.

**Independent Test**: Create a daily feed against a test source, change the source, let the schedule run: same file ID and share link, new content, previous content as a version; an unchanged run creates no version (quickstart scenarios 5, 6, 18).

### Tests for User Story 2 ⚠️

- [X] T053 [P] [US2] Unit tests apps/files/tests/Feed/FeedScheduleCalculatorTest.php: hourly uses creation minute offset, daily/weekly next slot in the instance time zone across DST changes, missed slots after downtime yield one next run, period vs minimum interval (`isAllowed`), raised minimum delays an existing feed
- [X] T054 [P] [US2] Unit tests apps/files/tests/Feed/FeedServiceTest.php (create): validation errors per field (`display_name`, `schedule`, `auth`, `file_name`, `url`) returned with the field name; schedule below `feeds_min_interval` refused; feeds off → `FeatureDisabledException`; Team folder/external storage refused; credentials stored encrypted; first run enqueued with `started_by=create`
- [X] T055 [P] [US2] Extend apps/files/tests/Feed/FeedRunServiceTest.php with feed cases: unchanged fingerprint → node untouched and no version; changed content → `putContent` on the same file ID; renamed `file_name` → `move()` before write; no file yet but a non-feed file with that name exists → `getNonExistingName`; 5th consecutive failure → paused with reason `failures` and `feed_paused` sent to creator and folder owner; `feed_run_failed` only on the first failure after a success; `budget_reached` and `feature_disabled` do not increment the failure count; locked file not overwritten
- [X] T056 [P] [US2] Tests apps/files/tests/BackgroundJob/FeedSchedulerJobTest.php: enqueues due, unpaused feeds with `started_by=schedule`; skips everything when feeds are off; skips feeds whose last run is newer than the minimum interval; recomputes `next_run_at`
- [X] T057 [P] [US2] Extend apps/files/tests/Controller/LinkApiControllerTest.php: `POST /links` with `keep_up_to_date=true` returns 201 `{feed}` without secrets; 403 when feeds are off, the user has CREATE only, or the folder is a Team folder/external storage; 400 for an hourly schedule when the minimum is 1 day; `allowed_schedules` in `links/check` reflects the minimum
- [X] T058 [P] [US2] Extend apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts: ticking "Keep this up to date" reveals feed name and schedule, only `allowed_schedules` are offered, button label becomes "Create feed"

### Implementation for User Story 2

- [X] T059 [P] [US2] Create apps/files/lib/Feed/FeedScheduleCalculator.php: `nextRunAt(Feed $feed, DateTimeImmutable $now): ?int` for data-model.md `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday` writing `Feed.next_run_at` (null for triggered/once/paused), using the `default_timezone` system config with UTC fallback; `periodSeconds(string $type): ?int` and `isAllowed(string $type, int $minInterval): bool` (research R8)
- [X] T060 [US2] Create apps/files/lib/Feed/FeedService.php with `create(IUser $actor, int $folderId, array $input): Feed`: feature switches and `FeedAccessChecker::getFolderForFeeds` first; validate data-model.md `Feed.display_name`, `Feed.url` (via `AddressPolicy`, storing `Feed.network_class`), `Feed.file_name` (via `FeedFileNameResolver`, fixed at creation per FR-020), `Feed.auth_type` + `Feed.auth_secret` (encrypted with `ICrypto`), `Feed.schedule_type`/`Feed.schedule_time`/`Feed.schedule_weekday` against the minimum interval; set `Feed.kind` = feed, `Feed.creator_uid`, `Feed.folder_owner_uid`, `Feed.failure_count` = 0, `Feed.created_at`/`Feed.updated_at`, `Feed.next_run_at`; enqueue the first run (FR-018); plus `toApiArray(Feed $feed): array` producing the `FilesFeed` shape without any secret (depends on T059)
- [X] T061 [US2] Extend apps/files/lib/Feed/FeedRunService.php with the feed path per research R4: refresh data-model.md `Feed.folder_owner_uid` from `$folder->getOwner()`; budget pre-check with announced size else `Feed.last_size`; compare SHA-256 with `Feed.last_fingerprint` and skip writing when unchanged (`unchanged`); otherwise `move()` to the current `Feed.file_name` if needed, then `putContent()` on `Feed.file_id` (`updated`) or `newFile()` (`created`, storing `Feed.file_id`); maintain `Feed.failure_count` and pause with `Feed.paused`/`Feed.paused_reason` = failures at 5; recompute `Feed.next_run_at`; send `feed_run_failed`/`feed_paused` notifications (depends on T041, T059)
- [X] T062 [US2] Create apps/files/lib/BackgroundJob/FeedSchedulerJob.php (`TimedJob`, 5 min, time-sensitive): return early unless `FeedSettings::feedsEnabled()`; `FeedMapper::findDue()` in batches; skip feeds violating a raised minimum (`last_run_at + min > now`); enqueue with `started_by=schedule`; advance `Feed.next_run_at` (depends on T040, T059)
- [X] T063 [US2] Register `FeedSchedulerJob` in `<background-jobs>` of apps/files/appinfo/info.xml
- [X] T064 [US2] Extend `POST /api/v1/links` in apps/files/lib/Controller/LinkApiController.php for `keep_up_to_date=true`: delegate to `FeedService::create`, return 201 `{feed}`; refuse with 403 when feeds are off or the folder/rights do not allow feeds (depends on T060)
- [X] T065 [US2] Extend apps/files/lib/Notification/Notifier.php with `feed_run_failed` and `feed_paused` (reason `failures`, "…after 5 failed runs") per contracts/admin-settings.md and extend apps/files/tests/Notification/NotifierTest.php
- [X] T066 [US2] Extend apps/files/src/components/AddFromLink/AddFromLinkDialog.vue with "Keep this up to date" (shown only when `feeds_allowed`), feed name, schedule picker limited to `allowed_schedules` (*Every hour*, *Every day at…*, *Every week on…*), and the "Create feed" button calling `addLink` with `keep_up_to_date`; extend `addLink` typing in apps/files/src/services/Feeds.ts
- [X] T067 [US2] Add Behat scenarios for creating a scheduled feed (201, first run writes the file, changed source → same file id with a version, unchanged source → no new version, hourly refused when the minimum is 1 day, Team folder/external refusal) to build/integration/files_features/feeds.feature

**Checkpoint**: User Stories 1 and 2 both work independently; validate quickstart scenarios 5, 6 and 18.

---

## Phase 5: User Story 3 - Look after the team's feeds (Priority: P2)

**Goal**: Every folder member sees the folder's feeds in a **Feeds** sidebar tab and can edit, pause, resume, delete and *Run now* them, without ever seeing saved secrets.

**Independent Test**: User A creates a feed with sign-in details in a folder shared with B (edit rights); as B list, edit, pause, resume, run and delete it and confirm B never sees the secrets; a read-only user is refused (quickstart scenarios 7, 8).

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] Controller tests apps/files/tests/Controller/FeedApiControllerTest.php: list returns only `kind=feed` rows of the folder; responses never contain username, password, token, signing secret or token hash; read-only and CREATE-only members get 403, invisible folder/feed 404; `PUT` keeps credentials on same-origin URL change, clears them with `credentials_cleared: true` on origin change, replaces them with new input; `POST /run` 202 and 409 when paused; pause/resume/delete return the documented bodies; every endpoint returns 403 `feature_disabled` when feeds are off
- [X] T069 [P] [US3] Extend apps/files/tests/Feed/FeedServiceTest.php (edit/pause/resume/delete/runNow): credential-retention table from data-model.md *Credential retention on edit*; `signing_secret` omitted/""/value; changing the URL re-runs the address check; schedule edit validated against the minimum interval; resume resets failure count and recomputes next run; delete keeps the file and removes pending run requests
- [X] T070 [P] [US3] Vitest specs apps/files/src/components/FeedsTab/FeedsTab.spec.ts and apps/files/src/components/FeedsTab/FeedForm.spec.ts: list rendering (name, host, schedule, last run, next run, creator, badges, paused reason), empty state text, host change shows the sign-in removal warning, delete confirmation text "The file is kept"
- [X] T071 [P] [US3] Vitest spec apps/files/src/sidebar/feedsTab.spec.ts: tab enabled only for folders with CREATE|UPDATE and capability `feeds_enabled`

### Implementation for User Story 3

- [X] T072 [US3] Extend apps/files/lib/Feed/FeedService.php with `update(IUser $actor, Feed $feed, array $input): array{feed: Feed, credentials_cleared: bool}` (partial update of data-model.md `Feed.display_name`, `Feed.url` + `Feed.network_class`, `Feed.file_name`, schedule fields, `Feed.auth_type`/`Feed.auth_secret` following data-model.md *Credential retention on edit* via `AddressPolicy::sameOrigin`, `Feed.signing_secret` with omitted/""/value semantics and the length rule of `Feed.signing_secret`), `pause()` (data-model.md `Feed.paused_reason` = user, `Feed.next_run_at` = null), `resume()` (reset `Feed.failure_count`, recompute `Feed.next_run_at`), `delete()` (feed row and run requests only, file kept, FR-026) and `runNow()` (409 when paused, enqueue with `started_by=manual` and `actor_uid`); each method checks switches and `getFolderForFeeds` for the actor first
- [X] T073 [US3] Create apps/files/lib/Controller/FeedApiController.php (`OCSController`, `#[NoAdminRequired]`, `#[ApiRoute]`, OpenAPI annotations, `#[UserRateLimit(limit: 30, period: 60)]` on mutating endpoints): `GET /api/v1/folders/{folderId}/feeds`, `GET /api/v1/feeds/{id}`, `PUT /api/v1/feeds/{id}`, `DELETE /api/v1/feeds/{id}`, `POST /api/v1/feeds/{id}/run`, `POST /api/v1/feeds/{id}/pause`, `POST /api/v1/feeds/{id}/resume`; access is checked against the feed's `folder_id` before loading anything else; responses built with `FeedService::toApiArray` including `running` (claim held) and `creator` display name (depends on T072)
- [X] T074 [US3] Implement `listFeeds`, `getFeed`, `updateFeed`, `deleteFeed`, `runFeed`, `pauseFeed`, `resumeFeed` in apps/files/src/services/Feeds.ts and extend apps/files/src/services/Feeds.spec.ts
- [X] T075 [P] [US3] Create apps/files/src/components/FeedsTab/FeedListItem.vue (name, source host, schedule text, last run relative time/result/size, next run, creator, "Sign-in set" badge, paused state with reason, action menu)
- [X] T076 [P] [US3] Create apps/files/src/components/FeedsTab/FeedForm.vue (inline edit of name, URL, file name, schedule limited by capability `min_interval`, sign-in with "leave empty to keep", warning "Saved sign-in details will be removed unless you enter new ones" when the host changes)
- [X] T077 [US3] Create apps/files/src/components/FeedsTab/FeedsTab.vue (load list for the folder, empty state "No feeds in this folder. Use New → Add from link to create one.", Edit / Run now / Pause / Resume / Delete with confirmation "The file is kept", refresh after actions) (depends on T074, T075, T076)
- [X] T078 [US3] Create apps/files/src/sidebar/feedsTab.ts registering the tab with `registerSidebarTab` (pattern of apps/files_versions/src/sidebar_tab.ts; `enabled` per contracts/ui.md) and import it from apps/files/src/init.ts (or the sidebar entry point the existing tabs use)
- [X] T079 [US3] Add Behat scenarios for the member permission matrix (owner, edit share, CREATE-only share, read-only share) on list/edit/run/pause/resume/delete and for "secrets never returned" to build/integration/files_features/feeds.feature

**Checkpoint**: Feeds can be managed collaboratively; validate quickstart scenarios 7 and 8.

---

## Phase 6: User Story 4 - Trigger a run from a build system (Priority: P2)

**Goal**: *When triggered* feeds expose an unguessable trigger URL that queues a run (optionally with a per-run `url` and `name`), protected by uniform 404s, rate limits and an optional HMAC signature.

**Independent Test**: Create a triggered feed, call its trigger URL with and without a body from outside any session, and confirm the run is queued and the file updated; wrong token, paused feed, other-host URL, missing signature and the 31st call per minute are refused (quickstart scenarios 9, 10).

### Tests for User Story 4 ⚠️

- [X] T080 [P] [US4] Controller tests apps/files/tests/Controller/FeedTriggerControllerTest.php following the check order table in contracts/trigger-endpoint.md: identical 404 body for unknown feed, wrong token, non-triggered, paused, one-off and switched-off feature (and `throttle()` called); 429 from the per-feed limiter only after a valid token; 401 for missing/invalid signature with nothing queued; 400 for body > 8 KiB, malformed JSON, non-object, unknown key, wrong types; 400 "Invalid url" for other origin/userinfo/refused address with no outbound request; 400 "Invalid name"; 202 `{"run":"queued"}` storing `client_ip` and overrides
- [X] T081 [P] [US4] Extend apps/files/tests/Feed/FeedServiceTest.php: creating a triggered feed generates a 32-char token (encrypted plus SHA-256 hash), `regenerateTriggerToken()` invalidates the old hash, triggered feeds have no `next_run_at` and are exempt from the minimum interval, signing secret only accepted for triggered feeds
- [X] T082 [P] [US4] Extend apps/files/tests/Feed/FeedRunServiceTest.php: override URL is re-checked at run time and used for that run only; override name writes/updates a file with that name for that run only while `file_id`/`file_name` stay unchanged
- [X] T083 [P] [US4] Extend apps/files/src/components/FeedsTab/FeedsTab.spec.ts: trigger URL with Copy button and Regenerate shown only for triggered feeds; "Signed triggers" badge

### Implementation for User Story 4

- [X] T084 [US4] Extend apps/files/lib/Feed/FeedService.php: on creating or switching to `triggered`, generate a 32-char alphanumeric token with `ISecureRandom`, store data-model.md `Feed.trigger_token` (encrypted) and `Feed.trigger_token_hash` (`hash('sha256', token)`); add `regenerateTriggerToken(IUser $actor, Feed $feed)` (triggered feeds only); accept `signing_secret` (data-model.md `Feed.signing_secret`, encrypted) only for triggered feeds; `toApiArray` adds `trigger_url` (`IURLGenerator::linkToRouteAbsolute` for the trigger route) and `has_signing_secret`; clear token fields when switching away from triggered
- [X] T085 [US4] Create apps/files/lib/Controller/FeedTriggerController.php (plain `Controller`, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`, `#[FrontpageRoute(verb: 'POST', url: '/feeds/{feedId}/trigger/{token}')]`) implementing the check order of contracts/trigger-endpoint.md: switches + feed lookup + `hash_equals` on data-model.md `Feed.trigger_token_hash` → uniform 404 with `throttle()`; then `ILimiter::registerAnonRequest('files_feed_trigger_' . $feedId, 30, 60, '')` → 429; raw body from `php://input` (max 8 KiB) and `hash_equals` on `sha256=<hex HMAC>` with the decrypted `Feed.signing_secret` → 401; strict JSON body parsing → 400; `url` via `AddressPolicy::sameOrigin` + `check` (no request sent) and `name` via `FeedFileNameResolver` (reject mode) → 400; `FeedRunQueue::enqueue` with `started_by=trigger`, `client_ip` from `IRequest::getRemoteAddress()` and data-model.md `Run request.override_url`/`Run request.override_name` → 202 (depends on T040, T084)
- [X] T086 [US4] Extend apps/files/lib/Feed/FeedRunService.php to honour data-model.md `Run request.override_url` (re-run `sameOrigin` and the address policy at run time) and `Run request.override_name` (write under that name in the feed folder for this run only, update in place if it exists, leave `Feed.file_id`/`Feed.file_name` untouched) per research R4
- [X] T087 [US4] Add `POST /api/v1/feeds/{id}/trigger-token` to apps/files/lib/Controller/FeedApiController.php (feed rights, triggered feeds only, returns `{feed}` with the new `trigger_url`)
- [X] T088 [US4] Frontend: add *When triggered* and the optional signing secret field (triggered only) to apps/files/src/components/AddFromLink/AddFromLinkDialog.vue and apps/files/src/components/FeedsTab/FeedForm.vue; show trigger URL with Copy button and Regenerate, and the "Signed triggers" badge, in apps/files/src/components/FeedsTab/FeedListItem.vue; add `regenerateTriggerToken` to apps/files/src/services/Feeds.ts
- [X] T089 [US4] Add Behat scenarios for the trigger endpoint (202 without body, 202 with same-host `url`, 400 other host, 404 bad token and paused with identical body, 401 without signature and 202 with a valid one, 429 on the 31st call within a minute) to build/integration/files_features/feeds.feature with request/signature steps in build/integration/features/bootstrap/FeedsContext.php

**Checkpoint**: Triggered feeds work from a single `curl` line; validate quickstart scenarios 9 and 10.

---

## Phase 7: User Story 5 - Feeds stop when their person goes (Priority: P2)

**Goal**: A feed never runs for a creator who can no longer add files to the folder or whose account is disabled/deleted; it pauses, members are told, and a member who resumes it takes it over. Deleting the feed's file deletes the feed.

**Independent Test**: User A creates a feed in C's folder shared with A; remove A's share (and separately disable A, delete A, remove A from the sharing group): the feed pauses, members are notified, nothing is written as A, and resuming as B makes B the creator (quickstart scenarios 11–13, 17).

### Tests for User Story 5 ⚠️

- [X] T090 [P] [US5] Unit tests apps/files/tests/Feed/FeedLifecycleServiceTest.php: `recheckCreator` pauses only failing feeds with `creator_lost_access`; `pauseAllForDeletedUser` uses `creator_deleted` and deletes the user's one-offs; member resolution = owner + access list filtered by feed rights, excludes the lost creator, capped at 200 with a warning; `feed_paused` sent to members with the US5 message text
- [X] T091 [P] [US5] Listener tests apps/files/tests/Listener/FeedUserListenerTest.php, apps/files/tests/Listener/FeedShareListenerTest.php, apps/files/tests/Listener/FeedGroupListenerTest.php and apps/files/tests/Listener/FeedNodeListenerTest.php: disabled user → recheck; `BeforeUserDeletedEvent` → pause all + delete usage rows on `UserDeletedEvent`; user share deleted / permission hook → recheck recipient; group share deleted → recheck creators of feeds owned by the share owner; `UserRemovedEvent` → recheck that user; node deletion of a feed's `file_id` → feed deleted; folder rename leaves the feed untouched
- [X] T092 [P] [US5] Extend apps/files/tests/Feed/FeedRunServiceTest.php: pre-run creator check failing (disabled, no longer member) → no HTTP request, no write, feed paused `creator_lost_access`, run result `creator_lost_access`; folder not resolvable → paused `folder_missing`
- [X] T093 [P] [US5] Extend apps/files/tests/Controller/FeedApiControllerTest.php and apps/files/tests/Feed/FeedServiceTest.php: resume of a feed paused with `creator_lost_access`/`creator_deleted` sets the caller as creator; resume with reason `user`/`failures` keeps the creator

### Implementation for User Story 5

- [X] T094 [US5] Create apps/files/lib/Feed/FeedLifecycleService.php: `recheckCreator(string $uid)` over `FeedMapper::findByCreator` using `FeedAccessChecker::isMember`, `recheckCreatorsOfOwner(string $ownerUid)`, `pauseAllForDeletedUser(string $uid)`, `pause(Feed $feed, string $reason)` writing data-model.md `Feed.paused`/`Feed.paused_reason`/`Feed.next_run_at`, `getMembers(Feed $feed): string[]` (research R12), and member notification `feed_paused` (depends on T029, T009)
- [X] T095 [US5] Add the pre-run creator check to apps/files/lib/Feed/FeedRunService.php: before any outbound request verify data-model.md `Feed.creator_uid` is enabled and `isMember` with feed rights; otherwise pause via `FeedLifecycleService` and record `creator_lost_access`; unresolvable folder → `folder_missing` (FR-035) (depends on T094)
- [X] T096 [P] [US5] Create apps/files/lib/Listener/FeedUserListener.php for `UserChangedEvent` (feature `enabled` → false → `recheckCreator`), `BeforeUserDeletedEvent` (`pauseAllForDeletedUser`) and `UserDeletedEvent` (`FeedUsageMapper::deleteForUser`, data-model.md `Daily usage.user_id`)
- [X] T097 [P] [US5] Create apps/files/lib/Listener/FeedShareListener.php for `ShareDeletedEvent` and `ShareDeletedFromSelfEvent` (user share → recheck recipient; group share → `recheckCreatorsOfOwner`), plus a static/legacy-hook adapter method for `OCP\Share::post_update_permissions`
- [X] T098 [P] [US5] Create apps/files/lib/Listener/FeedGroupListener.php for `OCP\Group\Events\UserRemovedEvent` → `recheckCreator`
- [X] T099 [P] [US5] Create apps/files/lib/Listener/FeedNodeListener.php for `NodeDeletedEvent` → delete feeds (and their run requests) whose data-model.md `Feed.file_id` equals the deleted node's ID (FR-026)
- [X] T100 [US5] Register the four listeners in `register()` and connect the `post_update_permissions` legacy hook via `OCP\Util::connectHook` in `boot()` of apps/files/lib/AppInfo/Application.php
- [X] T101 [US5] Implement takeover in `FeedService::resume()` in apps/files/lib/Feed/FeedService.php: when data-model.md `Feed.paused_reason` is `creator_lost_access` or `creator_deleted`, set `Feed.creator_uid` to the resuming member (FR-037)
- [X] T102 [US5] Extend apps/files/lib/Notification/Notifier.php with `feed_paused` reasons `creator_lost_access`, `creator_deleted`, `folder_missing` ("The feed '{feed}' was paused because {creator} no longer has access. Resume it to take it over.") and extend apps/files/tests/Notification/NotifierTest.php
- [X] T103 [US5] Show "You will become the owner of this feed" before resuming a feed paused for `creator_*` in apps/files/src/components/FeedsTab/FeedListItem.vue and cover it in apps/files/src/components/FeedsTab/FeedsTab.spec.ts
- [X] T104 [US5] Add Behat scenarios (unshare creator → paused; group removal → paused at the latest at next run; disable creator → paused; resume as owner → creator changes; delete feed file → feed gone; rename folder → feed still runs) to build/integration/files_features/feeds.feature

**Checkpoint**: No feed writes for a person who lost access (SC-007); validate quickstart scenarios 11–13 and 17.

---

## Phase 8: User Story 6 - Admin control and internal hosts (Priority: P2)

**Goal**: Admins switch the features off, maintain the internal hosts list and set size, budget and minimum interval in *Admin settings → Files*; switches are honoured everywhere and changes are audited.

**Independent Test**: Change each setting and confirm its effect: switched-off features disappear and are refused server-side (scheduled, manual and triggered runs included); a listed internal host becomes reachable while unlisted private addresses stay refused; size and budget limits stop downloads (quickstart scenarios 6, 14, 15).

### Tests for User Story 6 ⚠️

- [X] T105 [P] [US6] Controller tests apps/files/tests/Controller/FeedSettingsControllerTest.php: `GET` returns all six values; `PUT` with a valid subset stores it and dispatches one `CriticalActionPerformedEvent` (`files.feeds.settings_changed`) per changed key; any invalid value (max size outside 1 MiB–50 GiB, negative budget, min interval outside 3600–604800, invalid host entry, > 500 hosts) → 400 `{message, field}` and nothing stored
- [X] T106 [P] [US6] Extend apps/files/tests/Listener/BeforeAppConfigSetListenerTest.php: out-of-range `feeds_*` values set via app config are rejected, valid ones pass
- [X] T107 [P] [US6] Cross-surface switch tests in apps/files/tests/Feed/FeatureSwitchTest.php: with links off, link endpoints and feed endpoints refuse, `FeedSchedulerJob` enqueues nothing, queued run requests are dropped with `feature_disabled` without HTTP requests, trigger answers 404; with only feeds off, one-off links work and feeds neither run nor can be created
- [X] T108 [P] [US6] Vitest spec apps/files/src/components/Settings/SettingsFeeds.spec.ts: feeds switch disabled while links are off, per-line host validation errors, unit conversion MB/GB, min-interval select options, save calls `PUT /feeds/settings`

### Implementation for User Story 6

- [X] T109 [US6] Extend apps/files/lib/Listener/BeforeAppConfigSetListener.php to validate `feeds_*` keys through `FeedSettings::validate()` and throw on invalid values
- [X] T110 [US6] Create apps/files/lib/Controller/FeedSettingsController.php (`OCSController`, `#[AuthorizedAdminSetting(settings: AdminSettings::class)]`, `#[PasswordConfirmationRequired]` on `PUT`): `GET`/`PUT /api/v1/feeds/settings` per contracts/admin-settings.md, all-or-nothing validation, audit event per changed key with the admin's uid
- [X] T111 [US6] Provide initial state `filesFeedsSettings` from apps/files/lib/Settings/AdminSettings.php
- [X] T112 [US6] Create apps/files/src/components/Settings/SettingsFeeds.vue (heading "Add from link and feeds", two `NcCheckboxRadioSwitch`, internal hosts textarea with per-line validation and the proxy limitation help text from research R2, max size with MB/GB unit, budget in GB with 0 = unlimited, min interval select 1 hour / 1 day / 1 week, save with password confirmation) and mount it in apps/files/src/views/SettingsAdmin.vue
- [X] T113 [US6] Audit every server entry point for the switch checks and add any missing ones so FR-005 holds: apps/files/lib/Controller/LinkApiController.php, apps/files/lib/Controller/FeedApiController.php, apps/files/lib/Controller/FeedTriggerController.php, apps/files/lib/BackgroundJob/FeedSchedulerJob.php, apps/files/lib/Feed/FeedRunService.php (switch checks must run before any lookup that could leak existence)
- [X] T114 [US6] Add Behat scenarios (links off → OCS 403 and trigger 404; feeds off → one-off works, feed creation 403; listed internal host reachable, unlisted loopback refused; `occ config:app:set` out of range refused) to build/integration/files_features/feeds.feature

**Checkpoint**: Feature is safe to ship enabled by default; validate quickstart scenarios 6, 14 and 15.

---

## Phase 9: User Story 7 - See what happened (Priority: P3)

**Goal**: Folder members see link/feed actions and feed file updates in Activity; admins find feed changes and every run (with how it was started) in the audit log; secrets never appear.

**Independent Test**: Perform each feed action and run type and confirm the matching Activity entries for members and audit entries, with sign-in details never appearing (quickstart scenario 16).

### Tests for User Story 7 ⚠️

- [X] T115 [P] [US7] Unit tests apps/files/tests/Activity/FeedProviderTest.php: each subject (`link_added`, `feed_created`, `feed_updated` incl. "sign-in changed", `feed_paused`, `feed_resumed`, `feed_deleted`, `feed_file_updated` naming feed and creator) renders with rich parameters and never includes secrets or query strings
- [X] T116 [P] [US7] Unit tests apps/files/tests/Feed/FeedAuditTest.php: create/update/delete/pause/resume and runs dispatch `CriticalActionPerformedEvent` with the operations and parameters of contracts/admin-settings.md *Audit operations*; URLs redacted; `started_by` rendered as `schedule`, `manual:<uid>`, `create:<uid>`, `trigger:<ip>`; system pauses use `system` with reason (implemented in apps/files/tests/Feed/FeedEventPublisherTest.php, since `FeedEventPublisher` is the only class that dispatches these audit events)
- [X] T117 [P] [US7] Extend apps/files/tests/Feed/FeedServiceTest.php and apps/files/tests/Feed/FeedRunServiceTest.php: activity events published to actor and members with `setObject('files', $folderId, $path)`; `feed_file_updated` only for `updated`/`created` results

### Implementation for User Story 7

- [X] T118 [P] [US7] Create apps/files/lib/Activity/Settings/FeedChanged.php (Activity setting, type `file_feeds`)
- [X] T119 [P] [US7] Create apps/files/lib/Activity/FeedProvider.php rendering the seven subjects of contracts/admin-settings.md *Activity*
- [X] T120 [US7] Register the activity setting and provider in apps/files/appinfo/info.xml (`<activity>` section)
- [X] T121 [US7] Create apps/files/lib/Feed/FeedEventPublisher.php that publishes Activity events (actor + `FeedLifecycleService::getMembers`) and dispatches audit `CriticalActionPerformedEvent`s with `FeedUrlRedactor`; never passes secrets; reports changed field names with `auth` → "sign-in changed" and `signing_secret` → "signing secret changed"
- [X] T122 [US7] Call `FeedEventPublisher` from apps/files/lib/Feed/FeedService.php (created, updated, paused, resumed, deleted), apps/files/lib/Controller/LinkApiController.php (`link_added` / `files.link.added`), apps/files/lib/Feed/FeedLifecycleService.php (system pauses) and apps/files/lib/Feed/FeedRunService.php (`files.feed.run` with data-model.md `Run request.started_by`, `Run request.actor_uid`, `Run request.client_ip`; `feed_file_updated` activity on written content)

**Checkpoint**: All user stories are independently functional and observable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Static checks, generated artefacts, end-to-end validation and contributor hand-off

- [X] T123 Regenerate apps/files/openapi.json (`build/openapi-checker.sh`) for `LinkApiController`, `FeedApiController` and `FeedSettingsController` and fix annotation gaps until the checker passes
- [X] T124 [P] Run `build/autoloaderchecker.sh` and commit the regenerated apps/files/composer/composer/autoload_classmap.php and autoload_static.php
- [X] T125 [P] Run `composer run psalm` and `composer run cs:fix` for apps/files/lib/ and apps/files/tests/; fix all new findings (in particular `OC\Net\*` private-class usage and `ResponseDefinitions` types)
- [X] T126 [P] Run ESLint and Vitest for apps/files/src/newMenu, apps/files/src/components/AddFromLink, apps/files/src/components/FeedsTab, apps/files/src/components/Settings, apps/files/src/sidebar and apps/files/src/services; fix findings
- [X] T127 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Db apps/files/tests/Feed` and the Behat suite for build/integration/files_features/feeds.feature; fix failures
- [X] T128 Security self-review of apps/files/lib/Feed/AddressPolicy.php, apps/files/lib/Feed/FeedHttpFetcher.php, apps/files/lib/Feed/FeedAccessChecker.php and apps/files/lib/Controller/FeedTriggerController.php against SC-006/SC-007 and the edge cases in spec.md (redirect hops, DNS rebinding, credential origin, uniform 404, constant-time comparisons); hand findings to the contributor (no public issue; AGENTS.md *Security*)
- [X] T129 Walk through specs/001-folder-feeds/quickstart.md scenarios 1–19 on a live dev instance and record results; give the contributor the steps for the mandatory manual re-run of scenarios 1, 5, 7, 9, 11 and 15
- [X] T130 Check the diff of each delivery slice against plan.md *Delivery slicing* (≤ ~1.5k changed lines per PR) and warn the contributor before any PR approaches several thousand lines (AGENTS.md); prepare PR descriptions with the AI-use disclosure and the repository template filled in

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 can run alongside everything else but should be resolved before PR 1 is opened.
- **Foundational (Phase 2)**: Depends on Setup (T002, T003). BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. Builds the run pipeline (`FeedRunQueue`, `RunFeedJob`, `FeedRunService`) that US2, US4 and US5 extend.
- **US2 (Phase 4)**: Depends on Foundational and on US1's run pipeline (T040–T042) and `POST /links` (T045).
- **US3 (Phase 5)**: Depends on US2 (`FeedService`, feeds exist).
- **US4 (Phase 6)**: Depends on US2 (`FeedService::create`) and US1's queue; the trigger-token API endpoint (T087) and Feeds-tab UI parts (T088) depend on US3 (T073, T075–T077).
- **US5 (Phase 7)**: Depends on US2 (feeds and run service); resume takeover (T101) and the UI hint (T103) depend on US3 (T072, T075).
- **US6 (Phase 8)**: Settings storage is foundational; the admin endpoint/UI (T109–T112) can start right after Phase 2. T107/T113/T114 need US1–US4 surfaces to exist.
- **US7 (Phase 9)**: Depends on the actions it records (US1–US5).
- **Polish (Phase 10)**: Depends on all stories that are going to ship.

### User Story Dependencies

```text
Phase 2 ──► US1 ──► US2 ──► US3 ──► US4 (token endpoint/UI)
                     │       └────► US5 (takeover/UI)
                     ├────────────► US4 (trigger controller, run overrides)
                     └────────────► US5 (lifecycle, listeners)
Phase 2 ──► US6 (settings endpoint/UI)   ──► US6 cross-surface checks after US1–US4
US1..US5 ──► US7
```

### Within Each User Story

- Tests first; confirm they fail
- Entities/mappers (Phase 2) before services, services before controllers/jobs, controllers before frontend services, frontend services before components
- Registration (info.xml, Application.php, init.ts) after the class it registers
- Story complete and checkpoint validated before the next priority

### Parallel Opportunities

- Phase 1: T002, T003, T004
- Phase 2: T007/T008 entities; T010/T011 mappers; all mapper tests T012–T014; T017, T018/T019, T025/T026 in parallel with T020; T021, T024, T028, T030 test files
- US1: all test tasks T031–T039 together; backend (T040–T047) and frontend (T048–T051) tracks in parallel once the OCS contract is fixed
- US2: T053–T058 together; T059 alongside T060 preparation
- US3: T068–T071 together; T075 and T076 in parallel
- US4: T080–T083 together
- US5: T090–T093 together; the four listeners T096–T099 in parallel
- US6: T105–T108 together; T109–T112 can start right after Phase 2, in parallel with US1
- US7: T115–T117 together; T118 and T119 in parallel
- Polish: T124–T126 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Controller tests in apps/files/tests/Controller/LinkApiControllerTest.php"
Task: "Unit tests in apps/files/tests/Feed/FeedRunQueueTest.php"
Task: "Unit tests (one-off cases) in apps/files/tests/Feed/FeedRunServiceTest.php"
Task: "Job tests in apps/files/tests/BackgroundJob/RunFeedJobTest.php"
Task: "Vitest spec in apps/files/src/newMenu/newFromLink.spec.ts"
Task: "Vitest spec in apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts"

# Then run the backend and frontend tracks side by side:
Task: "FeedRunQueue in apps/files/lib/Feed/FeedRunQueue.php"         # then T041, T042, T045
Task: "Link client functions in apps/files/src/services/Feeds.ts"   # then T049, T050, T051
```

## Parallel Example: User Story 5

```bash
Task: "FeedUserListener in apps/files/lib/Listener/FeedUserListener.php"
Task: "FeedShareListener in apps/files/lib/Listener/FeedShareListener.php"
Task: "FeedGroupListener in apps/files/lib/Listener/FeedGroupListener.php"
Task: "FeedNodeListener in apps/files/lib/Listener/FeedNodeListener.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1 – Add from link)
3. **STOP and VALIDATE**: quickstart scenarios 1–4 and 19 with *Allow feeds* off
4. Demo; US1 alone already removes the download-then-upload round trip (G1)

### Incremental Delivery (maps to plan.md *Delivery slicing*)

| PR | Content | Tasks |
|---|---|---|
| PR 1 – Foundation | migration, entities/mappers, config keys, `FeedSettings`, capabilities, admin endpoint/UI, settings audit | T002–T017, T105, T106, T108–T112 |
| PR 2 – Safe fetching | address policy, host list, fetcher, file names, budget, redactor, access checker | T018–T030 |
| PR 3 – Add from link | US1 | T031–T052 |
| PR 4 – Feeds | US2, US3, US5 | T053–T079, T090–T104 |
| PR 5 – Trigger and visibility | US4, US7, cross-surface switch checks | T080–T089, T107, T113–T122 |

Polish tasks T123–T127 run inside every PR for the files it touches; T128–T130 run before the final PR. Each PR must stay at or below ~1.5k changed lines including tests; if one grows beyond that, split it further before opening it.

### Parallel Team Strategy

1. Team completes Setup + Foundational together (PR 1 and PR 2 can be built by two people in parallel)
2. Then: Developer A US1 → US2; Developer B US6 admin UI, then US3 once US2's `FeedService` exists
3. After US2: Developer A US4, Developer B US5, Developer C US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Decisions taken without a clarification round (nobody was available):
  - Tests are included because AGENTS.md makes them mandatory, even though spec.md does not explicitly request TDD.
  - Safe-fetching services are placed in Foundational rather than US1 because US1, US2, US4 and US6 all depend on them, matching plan PR 2.
  - Audit and Activity integration are kept in US7 (P3) rather than spread over earlier stories, so US1–US6 stay deliverable without them; the settings audit event is part of US6 (US6 AS5).
  - Activity/audit dispatch is grouped in a new helper `FeedEventPublisher` (not listed in plan.md) to avoid duplicating the member/redaction logic across services; `FeatureSwitchTest` and `FeedAuditTest` are additional test files beyond R16 for cross-cutting behaviour.
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
- Avoid vague tasks, same-file conflicts within a [P] group, and cross-story dependencies that break independence
