---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository's `AGENTS.md` makes tests mandatory for every logic change (regression tests for fixes, security behaviour SC-006 covered at unit and integration level). Decision taken without a stakeholder: every story phase starts with its tests, which must fail before the implementation tasks of that phase are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every task

## Path Conventions

- Core: `lib/public/…`, `lib/private/…`, tests in `tests/lib/…`
- Files app backend: `apps/files/lib/…`, tests in `apps/files/tests/…` (mirrors `lib/`)
- Files app frontend: `apps/files/src/…`, Vitest specs next to each unit (`*.spec.ts`)
- Integration: `build/integration/files_features/feeds.feature`

## Conventions for every task

- New PHP files: SPDX header `AGPL-3.0-or-later`, `declare(strict_types=1);`, then run `build/autoloaderchecker.sh` (T135 runs it for the whole feature, but run it after each new file batch).
- Run PHP tests with `NOCOVERAGE=0 ./autotest.sh sqlite <path>` (mappers also with `pgsql`).
- Data-model citations use `data-model.md` + `Entity.field`, where **Feed** = §1 table `files_feeds`, **TransferUsage** = §2 table `files_feeds_usage`, **RunRequest** / **RunResult** = §3, **Settings** = §4 app config keys. The cited definition is canonical; tasks only state constraints they add or narrow.
- Commits: Conventional Commits, scope `core` or `files`, `Assisted-by:` trailer; no `Signed-off-by` (the contributor signs).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the Files app and the PR split before any code is written

- [X] T001 Draft the text of a tracking issue for the contributor to open (multi-subsystem feature + core API addition, 5-PR split from plan.md "Recommended PR split", list of spec deviations from spec.md "Assumptions") in specs/001-add-from-link-feeds/checklists/tracking-issue-draft.md — do not post it
- [X] T002 Bump the Files app version (e.g. `4.0.0-dev.1`) so the new migration runs, in apps/files/appinfo/info.xml
- [X] T003 [P] Confirm the PSR-4 mapping `OCA\Files\` → `lib/` in apps/files/composer/composer.json covers the new `OCA\Files\Service\Feed` namespace (no change expected) and note the result in the T001 draft

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core address policy, schema, entities, settings and shared services used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T004 [P] Write classification tests for the new `classify()` (public / private / forbidden) covering `0.0.0.0`, `[::]`, `127.0.0.1`, `::1`, `169.254.169.254`, `fe80::1`, `10.0.0.1`, `100.64.0.1`, `fd00::1`, `::ffff:127.0.0.1`, `64:ff9b::7f00:1`, Teredo, multicast, broadcast, documentation ranges, decimal/octal IPv4 literals in tests/lib/Net/IpAddressClassifierTest.php (contract: contracts/http-client-address-policy.md §Tests)
- [X] T005 [P] Write policy tests: exact and `*.domain` pattern matching (case-insensitive, IDN), lookalikes `evilhalvorsen-site.internal` and `halvorsen-site.internal.attacker.example` refused when private, mixed public/private answers refused unless listed, any forbidden answer refused even if listed, no answers refused, pinning via `CURLOPT_RESOLVE`, option takes precedence over `allow_local_remote_servers=true` and `nextcloud.allow_local_address`, requests without the option unchanged, in tests/lib/Http/Client/DnsPinMiddlewareTest.php
- [X] T006 [P] Write client tests: `nextcloud.local_address_policy` forwarded to the middleware, IP-literal URLs checked, Guzzle-followed redirect hops rejected under the policy, in tests/lib/Http/Client/ClientTest.php
- [X] T007 [P] Write mapper tests (sqlite + pgsql): insert/find by id, find by folder, find by creator, find by owner, find by file id, find by trigger token hash, due-feed query `(paused, schedule_type, next_run_at)`, compare-and-set `run_state` transitions `idle→queued→running→idle` with only one winner, `run_pending` coalescing, in apps/files/tests/Db/FeedMapperTest.php
- [X] T008 [P] Write mapper tests for `insertIgnoreConflict` row creation, conditional reservation `bytes_used + bytes_reserved + r <= budget`, settle, and deletion of rows older than 7 days in apps/files/tests/Db/FeedUsageMapperTest.php
- [X] T009 [P] Write tests for URL normalisation: `http`/`https` only, host required, userinfo refused (`credentials_in_url`), > 2048 chars refused, IDN → ASCII, lowercase scheme/host, IPv6 literal handling, origin `scheme://host:effectivePort` with 80/443 defaults, same-origin comparison, in apps/files/tests/Service/Feed/LinkUrlNormalizerTest.php
- [X] T010 [P] Write tests for the interactive/pre-run address check (forbidden always refused, private only for listed patterns, error code `address_not_allowed`, network result `public|internal`) in apps/files/tests/Service/Feed/AddressValidatorTest.php
- [X] T011 [P] Write tests for redaction (userinfo removed, every query value → `***`, fragment dropped) in apps/files/tests/Service/Feed/UrlRedactorTest.php
- [X] T012 [P] Write tests for target eligibility and permission: create permission required, read-only → not found, external mount / group folder / federated share / non-home source storage → `target_not_supported`, incoming user share resolves to owner's home and is eligible, in apps/files/tests/Service/Feed/FeedAccessServiceTest.php
- [X] T013 [P] Write tests for typed settings access (defaults, clamping, master/feeds switch combination) in apps/files/tests/Service/Feed/FeedSettingsTest.php

### Implementation for Foundational

- [X] T014 [P] Add `public const OPTION_LOCAL_ADDRESS_POLICY = 'local_address_policy';` with `@since 36.0.0` docblock describing the pattern grammar in lib/public/Http/Client/IClient.php
- [X] T015 [P] Add `classify(string $ip): string` returning `public|private|forbidden` (reuse `mlocati/ip-lib` range types, include mapped/NAT64/Teredo/RFC 8215 encodings) next to the existing `isLocalAddress()` in lib/private/Net/IpAddressClassifier.php
- [X] T016 Make DNS pinning policy-aware: when the policy option is present always resolve and classify every address, reject with `OCP\Http\Client\LocalServerException` per contracts/http-client-address-policy.md §Semantics 3–4, match host patterns (`*.domain` = strict subdomains only), pin accepted IPs with `CURLOPT_RESOLVE`, in lib/private/Http/Client/DnsPinMiddleware.php (depends on T015)
- [X] T017 Honour the option in request preparation: give it precedence over `allow_local_remote_servers` and `nextcloud.allow_local_address`, check IP-literal hosts, apply the same policy to redirect hops Guzzle follows; leave behaviour unchanged when the option is absent (FR-033), in lib/private/Http/Client/Client.php (depends on T014, T016)
- [X] T018 Create migration adding table `files_feeds` with every column, type, nullability and default of data-model.md Feed (Feed.id, Feed.kind, Feed.name, Feed.folder_id, Feed.owner_uid, Feed.creator_uid, Feed.creator_display_name, Feed.url, Feed.url_origin, Feed.network, Feed.file_name, Feed.file_id, Feed.auth_type, Feed.credentials, Feed.credentials_origin, Feed.signing_secret, Feed.trigger_token, Feed.trigger_token_hash, Feed.schedule_type, Feed.schedule_time, Feed.schedule_weekday, Feed.next_run_at, Feed.paused, Feed.pause_reason, Feed.failure_count, Feed.run_state, Feed.run_started_at, Feed.run_pending, Feed.pending_origin, Feed.last_run_at, Feed.last_run_status, Feed.last_run_error, Feed.last_run_http_status, Feed.last_run_bytes, Feed.last_content_hash, Feed.created_at, Feed.updated_at) and its indexes incl. unique `trigger_token_hash`, plus table `files_feeds_usage` with data-model.md TransferUsage.id, TransferUsage.user_id, TransferUsage.day, TransferUsage.bytes_used, TransferUsage.bytes_reserved and unique `(user_id, day)`, in apps/files/lib/Migration/Version4000Date20261212000000.php (depends on T002)
- [X] T019 [P] Create entity `OCA\Files\Db\Feed` with typed getters/setters for all data-model.md Feed columns (same field list as T018), constants for the enums of data-model.md Feed.kind, Feed.auth_type, Feed.schedule_type, Feed.pause_reason, Feed.run_state, and a `jsonSerialize()` that never includes Feed.credentials, Feed.signing_secret, Feed.trigger_token, Feed.trigger_token_hash, Feed.pending_origin, Feed.last_content_hash (data-model.md §1.4), in apps/files/lib/Db/Feed.php
- [X] T020 [P] Create entity `OCA\Files\Db\FeedUsage` for data-model.md TransferUsage.user_id, TransferUsage.day, TransferUsage.bytes_used, TransferUsage.bytes_reserved in apps/files/lib/Db/FeedUsage.php
- [X] T021 Implement `FeedMapper` (QBMapper) with the queries tested in T007, including CAS methods `tryTransitionRunState(id, from, to)` and `markPending(id, originJson)` using conditional `UPDATE … WHERE id = ? AND run_state = ?` per data-model.md §1.3 for data-model.md Feed.run_state, Feed.run_pending, Feed.pending_origin, Feed.run_started_at, in apps/files/lib/Db/FeedMapper.php (depends on T018, T019)
- [X] T022 Implement `FeedUsageMapper` with `reserve()`, `settle()`, `deleteOlderThan()` per data-model.md §2 Rules for data-model.md TransferUsage.bytes_reserved and TransferUsage.bytes_used, and TransferUsage.day keyed in the instance default time zone, in apps/files/lib/Db/FeedUsageMapper.php (depends on T018, T020)
- [X] T023 [P] Add lexicon entries with types and defaults for data-model.md Settings.feeds_link_enabled, Settings.feeds_enabled, Settings.feeds_internal_hosts, Settings.feeds_max_file_size, Settings.feeds_daily_budget, Settings.feeds_min_interval, Settings.feeds_stats_* in apps/files/lib/ConfigLexicon.php
- [X] T024 Implement typed access `isLinkEnabled()`, `isFeedsEnabled()` (false when master off), `getInternalHosts()`, `getMaxFileSize()`, `getDailyBudget()`, `getMinInterval()` with clamping to the ranges of data-model.md Settings.feeds_max_file_size and Settings.feeds_min_interval, in apps/files/lib/Service/Feed/FeedSettings.php (depends on T023)
- [X] T025 [P] Implement `LinkUrlNormalizer` (`normalize(string): NormalizedUrl` with `url`, `host`, `origin`; `sameOrigin()`) enforcing data-model.md Feed.url and producing data-model.md Feed.url_origin (research R4), in apps/files/lib/Service/Feed/LinkUrlNormalizer.php
- [X] T026 [P] Create value objects `RunRequest` (data-model.md RunRequest.feedId, RunRequest.origin, RunRequest.actorUid, RunRequest.clientIp, RunRequest.overrideUrl, RunRequest.overrideName, RunRequest.signatureValid; `toJson()`/`fromJson()` for data-model.md Feed.pending_origin) in apps/files/lib/Service/Feed/RunRequest.php
- [X] T027 [P] Create value object `RunResult` with the enums of data-model.md RunResult.status and RunResult.error plus RunResult.httpStatus, RunResult.bytes, RunResult.effectiveUrl, RunResult.fileId, and `countsAsFailure()` per data-model.md §3 in apps/files/lib/Service/Feed/RunResult.php
- [X] T028 [P] Implement `UrlRedactor::redact()` per contracts/activity-notifications-audit.md "Redaction" in apps/files/lib/Service/Feed/UrlRedactor.php
- [X] T029 Implement `AddressValidator::check(NormalizedUrl): AddressCheck` resolving the host and using `IpAddressClassifier::classify()` + the same pattern matcher as T016 (extract the matcher into a reusable core helper rather than duplicating it), returning allowed/`address_not_allowed` and data-model.md Feed.network, in apps/files/lib/Service/Feed/AddressValidator.php (depends on T015, T016, T024, T025)
- [X] T030 Implement `FeedAccessService` with `getFolderForUser(uid, folderId)` (404 semantics when missing or no `PERMISSION_CREATE`), `assertEligibleTarget(Folder)` (`target_not_supported` per research R10), `canUpdateFile(uid, File)`, used *before* every action, in apps/files/lib/Service/Feed/FeedAccessService.php
- [X] T031 [P] Add feed-specific exception classes (`FeedValidationException` carrying an error code + translated message, `FeedNotFoundException`, `FeedTargetNotSupportedException`) in apps/files/lib/Exception/
- [X] T032 [P] Add OpenAPI response types `FilesFeed`, `FilesFeedLastRun`, `FilesFeedSchedule`, `FilesLinkStatus`, `FilesLinkCheck`, `FilesFeedsSettings` matching contracts/ocs-api.md in apps/files/lib/ResponseDefinitions.php

**Checkpoint**: Core policy merged-ready (PR 1), schema and shared services exist — stories can start

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* checks the address in the dialog, downloads in the background into the folder with a safe, non-colliding name, enforces the maximum file size, and notifies the user.

**Independent Test**: With *Allow feeds* off, add a public file URL into a folder: the file appears with the expected name/content and a "file ready" notification arrives; an unreachable/disallowed/`ftp:` address is refused in the dialog; a read-only member and a public share visitor get no menu entry and a refused API call.

### Tests for User Story 1 ⚠️

- [X] T033 [P] [US1] Write tests for name derivation: `filename*` (RFC 5987) → `filename` → last URL path segment (URL-decoded) → `download`; path parts, control characters, reserved names reduced via `IFilenameValidator`, in apps/files/tests/Service/Feed/FileNameResolverTest.php
- [X] T034 [P] [US1] Write fetcher tests with mocked `IClient`/`IResponse`: policy option passed on every call, `Content-Length` > limit refused before reading, unknown/lying size aborted once received bytes exceed the limit, temp file removed on abort, SHA-256 computed incrementally, 4xx/5xx → `http_status` failure, connect timeout → `timeout`, ≤ 5 manual redirects then `too_many_redirects`, relative `Location` resolution, non-http(s) redirect refused, sign-in header only when hop origin equals data-model.md Feed.credentials_origin, in apps/files/tests/Service/Feed/RemoteFetcherTest.php
- [X] T035 [P] [US1] Write job tests: success writes `name` or `name (2).ext` via `getNonExistingName()` through the creator's view, failure leaves no file, row (and credentials) deleted in both cases (FR-007), final status cached for 10 min, notification `link_ready`/`link_failed` sent, in apps/files/tests/BackgroundJob/LinkDownloadTest.php
- [X] T036 [P] [US1] Write controller tests: `/links/check` results for allowed/`address_not_allowed`/`scheme_not_allowed`/`credentials_in_url`/`invalid_url`/`unreachable`; `POST /links` 202 and queues job; read-only folder → 404; feature off → 403; `GET /links/{id}` visible only to its creator, in apps/files/tests/Controller/LinkApiControllerTest.php
- [X] T037 [P] [US1] Extend notifier tests for `link_ready` (open-file action) and `link_failed` (reason mapped from data-model.md RunResult.error, never response bodies) in apps/files/tests/Notification/NotifierTest.php
- [X] T038 [P] [US1] Write Vitest specs: entry hidden without `Permission.CREATE`, on public shares and when `linkEnabled` is false; dialog debounces the check call, shows "This address can't be reached from Nextcloud" and disables *Add*, pre-fills suggested name, in apps/files/src/newMenu/addFromLink.spec.ts and apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts
- [X] T039 [P] [US1] Write Behat scenarios for `/links/check`, `POST /links` (public and refused addresses, read-only user 404) in build/integration/files_features/feeds.feature (create file; later stories append scenarios)

### Implementation for User Story 1

- [X] T040 [P] [US1] Implement `FileNameResolver::suggest(responseHeaders, url)` and `sanitize(name)` per research R5 producing a valid data-model.md Feed.file_name, in apps/files/lib/Service/Feed/FileNameResolver.php
- [X] T041 [US1] Implement `RemoteFetcher::fetch(url, credentials?, credentialsOrigin?, byteLimit, internalHosts): FetchResult` (stream to `ITempManager` file in 1 MiB chunks, `allow_redirects=false`, `connect_timeout=30`, `timeout=0`, `IClient::OPTION_LOCAL_ADDRESS_POLICY` on each hop, map errors to data-model.md RunResult.error) and `probe(url)` (HEAD, fallback `Range: bytes=0-0` GET) per research R2/R3, in apps/files/lib/Service/Feed/RemoteFetcher.php (depends on T017, T029, T040)
- [X] T042 [US1] Implement `LinkService` (`check()`, `create()` storing a data-model.md Feed.kind=`link` row with data-model.md Feed.auth_type, Feed.credentials encrypted via `ICrypto`, Feed.credentials_origin; validates data-model.md Feed.url via T025/T029 and data-model.md Feed.file_name via T040; queues `LinkDownload`) in apps/files/lib/Service/Feed/LinkService.php (depends on T021, T030, T041)
- [X] T043 [US1] Implement `LinkDownload` QueuedJob: set up creator (`ISetupManager::setupForUser`, `IUserSession::setVolatileActiveUser`, reset in `finally`), re-check folder access, fetch with `FeedSettings::getMaxFileSize()` as limit, write via `newFile(getNonExistingName(...))`, delete row in `finally`, cache final status in `ICacheFactory` key `files_feeds_link_<id>` for 10 min, notify (data-model.md §1.5), in apps/files/lib/BackgroundJob/LinkDownload.php (depends on T042)
- [X] T044 [US1] Implement `LinkApiController` (`POST /links/check`, `POST /links`, `GET /links/{id}`) with `#[ApiRoute]`, `#[NoAdminRequired]`, `#[TokenScope(FILES_WRITE)]` on mutations, `#[UserRateLimit(limit: 30, period: 60)]` on check/create, access check via `FeedAccessService` first, per contracts/ocs-api.md, in apps/files/lib/Controller/LinkApiController.php (depends on T042)
- [X] T045 [US1] Add `link_ready` and `link_failed` subjects and reason-code → translated text mapping to apps/files/lib/Notification/Notifier.php, and a `FeedNotifier` sender service in apps/files/lib/Service/Feed/FeedNotifier.php
- [X] T046 [P] [US1] Expose `files.feeds` capability (`linkEnabled`, `feedsEnabled`, `minInterval`, `maxFileSize`, logged-in users only) in apps/files/lib/Capabilities.php, with a new test in apps/files/tests/CapabilitiesTest.php
- [X] T047 [P] [US1] Provide initial state `files/feeds` with the same values from the Files main page listener in apps/files/lib/Controller/ViewController.php
- [X] T048 [P] [US1] Implement API client `checkLink()`, `addLink()`, `getLinkStatus()` with `generateOcsUrl` in apps/files/src/services/Feeds.ts
- [X] T049 [US1] Implement `AddFromLinkDialog.vue` (URL field with debounced check, name field pre-filled, *Add* disabled while invalid) and `SignInFields.vue` (none / username & password / token) in apps/files/src/components/AddFromLink/
- [X] T050 [US1] Implement the New-menu entry (enabled when `context.permissions & Permission.CREATE`, `linkEnabled`, `!isPublicShare()`), registered next to the other entries, in apps/files/src/newMenu/addFromLink.ts and apps/files/src/init.ts
- [X] T051 [US1] Implement pending-download store polling `GET /links/{id}` every 3 s, placeholder row with progress, and `files:node:created` emit on success, in apps/files/src/store/linkDownloads.ts (with spec apps/files/src/store/linkDownloads.spec.ts)

**Checkpoint**: US1 works alone (PR 2 core of add-from-link)

---

## Phase 4: User Story 2 - Keep a file up to date on a schedule (Priority: P1)

**Goal**: *Keep this up to date* creates a feed whose first run starts immediately; scheduled runs replace the same file in place (old content → version), skip unchanged content, pause after 5 failures; the Feeds sidebar tab lists the folder's feeds.

**Independent Test**: Create an hourly feed against a test source, change the source, force the next run: same file ID, share link still valid, previous content in Versions; run again unchanged: no modification, status "unchanged".

### Tests for User Story 2 ⚠️

- [X] T052 [P] [US2] Write schedule tests: hourly/daily/weekly next run in creator time zone (user `core/timezone`) else instance default, DST transitions, `trigger` → `NULL`, schedules shorter than `feeds_min_interval` refused (`interval_too_short`), in apps/files/tests/Service/Feed/FeedScheduleCalculatorTest.php
- [X] T053 [P] [US2] Write service tests for create/list/get: validation of data-model.md Feed.name, Feed.url, Feed.file_name, Feed.schedule_type, Feed.schedule_time, Feed.schedule_weekday, Feed.auth_type; ineligible target → `target_not_supported`; first run queued with origin `create`; API representation hides secrets (FR-056), in apps/files/tests/Service/Feed/FeedServiceTest.php
- [X] T054 [P] [US2] Write runner tests: CAS guard (second concurrent run coalesces), first write uses `getNonExistingName()` and stores data-model.md Feed.file_id, changed content replaces in place (same file ID) via `putContent`, identical SHA-256 → `unchanged` and file untouched, failure leaves file untouched and increments data-model.md Feed.failure_count, 5th consecutive failure pauses with `failures`, success resets the count, `LockedException` retried 3× then `file_in_use`, quota/access-control/permission errors mapped, update permission required to replace (FR-043), feed file moved out of folder → new file written, pending run re-queued once, in apps/files/tests/Service/Feed/FeedRunnerTest.php
- [X] T055 [P] [US2] Write scheduler/job tests: only due, unpaused, non-trigger feeds with features on are enqueued, batch size 100, `next_run_at` advanced; `FeedRun` delegates to runner, in apps/files/tests/BackgroundJob/FeedSchedulerTest.php and apps/files/tests/BackgroundJob/FeedRunTest.php
- [X] T056 [P] [US2] Write node listener tests: feed file deleted → feed deleted; folder deleted → feeds deleted; feed file renamed within folder → unchanged; moved out of folder → data-model.md Feed.file_id cleared; folder moved → unchanged, in apps/files/tests/Listener/FeedNodeListenerTest.php
- [X] T057 [P] [US2] Write housekeeping tests: runs `running` longer than 6 h reset to `idle`, feeds with missing folder deleted, in apps/files/tests/BackgroundJob/FeedHousekeepingTest.php
- [X] T058 [P] [US2] Write controller tests for `GET/POST /folders/{folderId}/feeds` and `GET /feeds/{id}` (201, 400 codes, 403 `target_not_supported`, 404 for non-members, `eligible` flag, `limits`) in apps/files/tests/Controller/FeedApiControllerTest.php
- [X] T059 [P] [US2] Extend notifier tests for `feed_run_failed` (dedup per feed) and `feed_paused_failures` (creator + owner) in apps/files/tests/Notification/NotifierTest.php
- [X] T060 [P] [US2] Write Vitest specs for `ScheduleFields.vue` (options below `minInterval` hidden, "Keep this up to date" hidden when `eligible=false`) and `FeedsTab.vue`/`FeedListItem.vue` (host, schedule, last run time/result/size, next run, creator) in apps/files/src/components/AddFromLink/ScheduleFields.spec.ts and apps/files/src/components/Feeds/FeedsTab.spec.ts
- [X] T061 [P] [US2] Append Behat scenarios: create daily feed, list, 403 in group folder/external mount (skipped when apps absent), `interval_too_short`, in build/integration/files_features/feeds.feature

### Implementation for User Story 2

- [X] T062 [P] [US2] Implement `FeedScheduleCalculator::nextRunAt(Feed, now)` and `intervalOf(scheduleType)` for data-model.md Feed.schedule_type, Feed.schedule_time, Feed.schedule_weekday, Feed.next_run_at, in apps/files/lib/Service/Feed/FeedScheduleCalculator.php
- [X] T063 [US2] Implement `FeedService::create()`, `listForFolder()`, `get()`, `serialize()` (contracts/ocs-api.md "Feed object"; data-model.md §1.4) storing data-model.md Feed.kind=`feed`, Feed.owner_uid, Feed.creator_uid, Feed.creator_display_name, Feed.network, Feed.created_at, Feed.updated_at, encrypting Feed.credentials with `ICrypto` and binding Feed.credentials_origin, and queuing the first `FeedRun` (origin `create`), in apps/files/lib/Service/Feed/FeedService.php (depends on T021, T029, T030, T062)
- [X] T064 [US2] Implement `FeedRunner::run(RunRequest)`: CAS `queued|idle → running`, set up creator view, re-run address check, fetch via `RemoteFetcher`, compare with data-model.md Feed.last_content_hash, write in place / create, record data-model.md Feed.last_run_at, Feed.last_run_status, Feed.last_run_error, Feed.last_run_http_status, Feed.last_run_bytes, Feed.failure_count, Feed.paused, Feed.pause_reason, release `running`, re-queue once if data-model.md Feed.run_pending, in apps/files/lib/Service/Feed/FeedRunner.php (depends on T041, T063)
- [X] T065 [US2] Implement `FeedRun` QueuedJob (argument = `RunRequest` JSON) in apps/files/lib/BackgroundJob/FeedRun.php (depends on T064)
- [X] T066 [US2] Implement `FeedScheduler` TimedJob (5 min, time-sensitive, batches of 100, respects feature switches) in apps/files/lib/BackgroundJob/FeedScheduler.php and register it in apps/files/appinfo/info.xml (depends on T065)
- [X] T067 [US2] Implement `FeedHousekeeping` daily TimedJob (stale-run recovery after 6 h via data-model.md Feed.run_started_at, orphan folder cleanup) in apps/files/lib/BackgroundJob/FeedHousekeeping.php and register it in apps/files/appinfo/info.xml
- [X] T068 [US2] Implement `FeedNodeListener` (`NodeDeletedEvent`, `NodeRenamedEvent`) and register it in apps/files/lib/Listener/FeedNodeListener.php and apps/files/lib/AppInfo/Application.php
- [X] T069 [US2] Implement `FeedApiController` actions `index` (`GET /folders/{folderId}/feeds`), `create` (`POST /folders/{folderId}/feeds`), `show` (`GET /feeds/{id}`) with access check first, in apps/files/lib/Controller/FeedApiController.php (depends on T063)
- [X] T070 [US2] Add `feed_run_failed` and `feed_paused_failures` notification subjects to apps/files/lib/Notification/Notifier.php and senders to apps/files/lib/Service/Feed/FeedNotifier.php
- [X] T071 [P] [US2] Add `listFeeds()`, `createFeed()`, `getFeed()` to apps/files/src/services/Feeds.ts
- [X] T072 [US2] Implement `ScheduleFields.vue` and the *Keep this up to date* section of the dialog (display name, schedule, *Create feed*) in apps/files/src/components/AddFromLink/ScheduleFields.vue and apps/files/src/components/AddFromLink/AddFromLinkDialog.vue
- [X] T073 [US2] Implement read-only `FeedsTab.vue` and `FeedListItem.vue` in apps/files/src/components/Feeds/
- [X] T074 [US2] Register the *Feeds* sidebar tab (folders with create permission only) via a new entry apps/files/src/feeds-sidebar.ts and add `'feeds-sidebar'` to the `files` entries in vite.config.ts

**Checkpoint**: US1 + US2 deliver the full MVP

---

## Phase 5: User Story 3 - Look after the team's feeds (Priority: P2)

**Goal**: Any folder member can edit, pause, resume, delete and *Run now* any feed; saved sign-in is never shown and stays bound to its site.

**Independent Test**: As a second member, edit (path only), run, pause, resume and delete a feed created by another member; each takes effect; sign-in kept on same-site edit and discarded on cross-site edit; read-only member gets 404 everywhere.

### Tests for User Story 3 ⚠️

- [X] T075 [P] [US3] Write credential-retention tests for every branch of data-model.md §1.2 (Feed.auth_type, Feed.credentials, Feed.credentials_origin; `credentialsDiscarded` flag), partial update of other fields, `fileName` change renames only the feed's file and 409 `name_conflict`, signing secret omitted/""/replace (data-model.md Feed.signing_secret), pause/resume/delete, resume sets creator to caller (FR-042), in apps/files/tests/Service/Feed/FeedServiceTest.php
- [X] T076 [P] [US3] Extend controller tests for `PUT /feeds/{id}`, `DELETE /feeds/{id}`, `/pause`, `/resume`, `/run` (202, coalesced, 409 `paused`) and 404 for read-only callers on each, in apps/files/tests/Controller/FeedApiControllerTest.php
- [X] T077 [P] [US3] Write Vitest specs: sign-in fields show "Saved — leave empty to keep", cross-site URL edit warns that sign-in must be re-entered, actions call the right endpoints, in apps/files/src/components/Feeds/FeedEditForm.spec.ts
- [X] T078 [P] [US3] Append Behat scenarios: second member edits/runs/pauses/resumes/deletes; responses never contain credentials; viewer gets 404, in build/integration/files_features/feeds.feature

### Implementation for User Story 3

- [X] T079 [US3] Implement `FeedService::update()` (credential retention per data-model.md §1.2, address re-check on URL change, file rename with conflict check per FR-014), `delete()`, `pause()`, `resume()` (sets data-model.md Feed.creator_uid to caller, resets Feed.failure_count, recomputes Feed.next_run_at), `runNow()` (queue or set data-model.md Feed.run_pending) in apps/files/lib/Service/Feed/FeedService.php
- [X] T080 [US3] Add `update`, `destroy`, `pause`, `resume`, `run` actions with access check first in apps/files/lib/Controller/FeedApiController.php
- [X] T081 [P] [US3] Add `updateFeed()`, `deleteFeed()`, `pauseFeed()`, `resumeFeed()`, `runFeed()` to apps/files/src/services/Feeds.ts
- [X] T082 [US3] Implement `FeedEditForm.vue` (reuses `SignInFields.vue` and `ScheduleFields.vue`) and action buttons (Edit, Run now, Pause/Resume, Delete) in `FeedListItem.vue`, in apps/files/src/components/Feeds/

**Checkpoint**: Shared ownership works

---

## Phase 6: User Story 4 - Start a run from a build system (Priority: P2)

**Goal**: *When triggered* feeds expose an unguessable trigger URL; `POST` queues a run (202), optionally with a same-site `url` / plain `name`; signing secret enforces HMAC; 30 calls/min per feed.

**Independent Test**: Call the trigger with no body, same-site `url`, other-site `url` (202/202/400); with a secret: correct/missing/wrong signature (202/401/401); unknown/paused/non-trigger/regenerated token → identical 404; 31st call in a minute → 429.

### Tests for User Story 4 ⚠️

- [X] T083 [P] [US4] Write trigger controller tests following contracts/trigger-endpoint.md "Processing order" 1–6, identical 404 bodies, brute-force attempt registered on 404, body > 16 KiB or non-JSON → 400, signature via `hash_equals`, client IP passed into `RunRequest`, in apps/files/tests/Controller/FeedTriggerControllerTest.php
- [X] T084 [P] [US4] Write rate limiter tests (31st call within 60 s → exceeded, independent per feed, independent of client IP) in apps/files/tests/Service/Feed/FeedTriggerRateLimiterTest.php
- [X] T085 [P] [US4] Extend runner tests for overrides: data-model.md RunRequest.overrideUrl same-origin uses saved credentials; signed cross-origin passes address check and gets no credentials; data-model.md RunRequest.overrideName renames the feed's file, never overwrites another node (`name_conflict`), invalid → `invalid_name`; saved data-model.md Feed.url unchanged, in apps/files/tests/Service/Feed/FeedRunnerTest.php
- [X] T086 [P] [US4] Extend service tests: token generated for `trigger` schedule (32 alphanumeric chars, `ISecureRandom`), stored encrypted in data-model.md Feed.trigger_token with SHA-256 in Feed.trigger_token_hash, regenerate invalidates old hash, `triggerUrl` only for members, signing secret length per data-model.md Feed.signing_secret, in apps/files/tests/Service/Feed/FeedServiceTest.php
- [X] T087 [P] [US4] Append Behat scenarios for the full trigger matrix in quickstart.md scenario 13 in build/integration/files_features/feeds.feature

### Implementation for User Story 4

- [X] T088 [P] [US4] Implement `FeedTriggerRateLimiter` wrapping `ILimiter::registerAnonRequest('files_feed_trigger_' . $feedId, 30, 60, '::')` (research R8) in apps/files/lib/Service/Feed/FeedTriggerRateLimiter.php
- [X] T089 [US4] Add token generation/regeneration, lookup by hash, signing-secret set/replace/remove (encrypted) and `triggerUrl` serialization to apps/files/lib/Service/Feed/FeedService.php
- [X] T090 [US4] Implement override handling (origin comparison via `LinkUrlNormalizer::sameOrigin`, credentials only for data-model.md Feed.credentials_origin, strict name validation with `IFilenameValidator::validateFilename()`, no hidden names) in apps/files/lib/Service/Feed/FeedRunner.php
- [X] T091 [US4] Implement `FeedTriggerController` (`POST /feeds/trigger/{token}`, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`, `#[OpenAPI(scope: OpenAPI::SCOPE_DEFAULT)]`, raw body from `php://input`) in apps/files/lib/Controller/FeedTriggerController.php (depends on T088, T089, T090)
- [X] T092 [US4] Add `POST /feeds/{id}/trigger-token` action with access check first in apps/files/lib/Controller/FeedApiController.php
- [X] T093 [P] [US4] Add `regenerateTriggerToken()` to apps/files/src/services/Feeds.ts
- [X] T094 [US4] Implement `FeedTriggerUrl.vue` (copy button, regenerate with confirm, `curl` example) and the *When triggered* schedule option + *Advanced → Signing secret* field in apps/files/src/components/Feeds/FeedTriggerUrl.vue and apps/files/src/components/AddFromLink/ScheduleFields.vue (with spec apps/files/src/components/Feeds/FeedTriggerUrl.spec.ts)

**Checkpoint**: CI/CD triggering works (PR 4)

---

## Phase 7: User Story 5 - Reach approved internal systems safely (Priority: P2)

**Goal**: Admin-listed internal hosts are reachable for links and feeds; everything else non-public stays unreachable through any path (direct, redirect, DNS change, trigger override), independent of `allow_local_remote_servers`.

**Independent Test**: With `*.test.internal` listed (via `occ config:app:set files feeds_internal_hosts`), a matching private host works; a non-matching private host, lookalike names, a public URL redirecting to `127.0.0.1` or to a non-listed private host, and a listed host redirecting to a non-listed one are all refused.

### Tests for User Story 5 ⚠️

- [X] T095 [P] [US5] Write pattern validation/normalisation tests for data-model.md Settings.feeds_internal_hosts (lowercase, IDN → ASCII, `host` or `*.domain`, reject bare `*`, IP literal with wildcard, > 100 entries, error `invalid_host_pattern` + value) in apps/files/tests/Service/Feed/FeedSettingsTest.php
- [X] T096 [P] [US5] Write regression tests for redirect paths: public → loopback, public → non-listed private, listed → non-listed private, listed → link-local (`169.254.169.254`) all fail with `address_not_allowed` and write nothing; credentials not sent on cross-site hop, in apps/files/tests/Service/Feed/RemoteFetcherTest.php
- [X] T097 [P] [US5] Write runner test: host removed from the list after creation → next run fails `address_not_allowed` (check repeated each run, data-model.md Feed.network never trusted), in apps/files/tests/Service/Feed/FeedRunnerTest.php
- [X] T098 [P] [US5] Write tests that other outbound callers keep their behaviour when feeds' internal hosts are configured (FR-033) and that loopback stays refused with `allow_local_remote_servers=true`, in tests/lib/Http/Client/ClientTest.php
- [X] T099 [P] [US5] Append Behat scenarios using a local test HTTP server listed as internal host, plus lookalike and redirect cases, in build/integration/files_features/feeds.feature

### Implementation for User Story 5

- [X] T100 [US5] Implement `FeedSettings::normalizeInternalHosts(array): array` with the rules of data-model.md Settings.feeds_internal_hosts, applied by `getInternalHosts()`, in apps/files/lib/Service/Feed/FeedSettings.php
- [X] T101 [US5] Reject invalid `feeds_internal_hosts` values written through `occ`/app config by extending apps/files/lib/Listener/BeforeAppConfigSetListener.php to call `normalizeInternalHosts()` (with test in apps/files/tests/Listener/BeforeAppConfigSetListenerTest.php)
- [X] T102 [US5] Return data-model.md Feed.network from `/links/check` and show a "internal network" hint in the dialog and Feeds tab, in apps/files/lib/Controller/LinkApiController.php and apps/files/src/components/Feeds/FeedListItem.vue

**Checkpoint**: SC-006 address cases covered (completes PR 2 security scope)

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P2)

**Goal**: Feeds run only while their creator is enabled and has create permission; losing access pauses the feed and notifies members; resuming transfers ownership.

**Independent Test**: Remove the creator's share, revoke upload, remove them from the folder's group, disable and delete the account: after each, no run writes, feed paused, members notified; resume as another member → they are creator.

### Tests for User Story 6 ⚠️

- [X] T103 [P] [US6] Extend runner tests: creator disabled / no create permission / data-model.md Feed.creator_uid `NULL` → no fetch, no write, paused with `access_lost` / `creator_disabled` / `creator_deleted`, not counted as failure; creator deleted mid-run → paused afterwards, in apps/files/tests/Service/Feed/FeedRunnerTest.php
- [X] T104 [P] [US6] Write share listener tests (`ShareDeletedEvent`, `post_update_permissions` hook) queuing `FeedAccessRecheck` for affected folder subtree, in apps/files/tests/Listener/FeedShareListenerTest.php
- [X] T105 [P] [US6] Write user listener tests: disabled → pause all creator's feeds; `BeforeUserDeletedEvent` → delete feeds in folders the user owns (data-model.md Feed.owner_uid), pause others with `creator_deleted`, set data-model.md Feed.creator_uid `NULL`, keep Feed.creator_display_name and origin-bound credentials, in apps/files/tests/Listener/FeedUserListenerTest.php
- [X] T106 [P] [US6] Write recheck job tests (pauses only feeds whose creator lost create permission, notifies members once) in apps/files/tests/BackgroundJob/FeedAccessRecheckTest.php
- [X] T107 [P] [US6] Extend notifier tests for `feed_paused_access` exact wording (FR-041) to all folder members in apps/files/tests/Notification/NotifierTest.php

### Implementation for User Story 6

- [X] T108 [US6] Add creator checks (account enabled, `FeedAccessService` create permission + eligible target) before any network access in `FeedRunner::run()`, pausing via `FeedService::pauseForAccess()` (sets data-model.md Feed.paused, Feed.pause_reason), in apps/files/lib/Service/Feed/FeedRunner.php and apps/files/lib/Service/Feed/FeedService.php
- [X] T109 [P] [US6] Implement `FeedAccessRecheck` QueuedJob in apps/files/lib/BackgroundJob/FeedAccessRecheck.php
- [X] T110 [P] [US6] Implement `FeedShareListener` (`ShareDeletedEvent` + legacy `post_update_permissions` hook) in apps/files/lib/Listener/FeedShareListener.php
- [X] T111 [P] [US6] Implement `FeedUserListener` (`UserChangedEvent` feature `enabled`, `BeforeUserDeletedEvent`) in apps/files/lib/Listener/FeedUserListener.php
- [X] T112 [US6] Register both listeners and the hook in apps/files/lib/AppInfo/Application.php
- [X] T113 [US6] Add `feed_paused_access` subject to apps/files/lib/Notification/Notifier.php and member-wide sender (recipients from `IShareManager::getAccessList($folder, true)`) to apps/files/lib/Service/Feed/FeedNotifier.php
- [X] T114 [US6] Show pause reason and "Resume to take over" hint for paused feeds in apps/files/src/components/Feeds/FeedListItem.vue

**Checkpoint**: G6 lifecycle guaranteed

---

## Phase 9: User Story 7 - Admin control and audit (Priority: P3)

**Goal**: Admin settings section (switches, internal hosts, size, budget, interval), daily transfer budget enforcement, Activity for members, admin audit log entries, anonymous statistics.

**Independent Test**: Change each setting and verify it applies to the next add/run and is audit-logged; perform each feed action and verify Activity and audit entries; parallel runs never exceed the budget by more than one max file size.

### Tests for User Story 7 ⚠️

- [X] T115 [P] [US7] Write budget tests: reserve with known/unknown size, skip with `budget_reached` when it doesn't fit, abort when received exceeds reservation, settle on success/failure/abort, two parallel reservations bounded (SC-008), `0` = unlimited but recorded, for data-model.md TransferUsage.bytes_reserved, TransferUsage.bytes_used, TransferUsage.day, in apps/files/tests/Service/Feed/TransferBudgetTest.php
- [X] T116 [P] [US7] Write settings controller tests: admin-only, password confirmation on `PUT`, `out_of_range` + field for data-model.md Settings.feeds_max_file_size, Settings.feeds_daily_budget, Settings.feeds_min_interval, `invalid_host_pattern`, audit event per changed key, in apps/files/tests/Controller/FeedSettingsControllerTest.php
- [X] T117 [P] [US7] Write feature-switch tests: master off → links refused, triggers 404, scheduler selects nothing, runner exits without changing data-model.md Feed.paused; feeds off → one-off links still work, in apps/files/tests/Service/Feed/FeedRunnerTest.php and apps/files/tests/BackgroundJob/FeedSchedulerTest.php
- [X] T118 [P] [US7] Write activity provider tests rendering each subject of contracts/activity-notifications-audit.md §Activity, recipients = folder access list, in apps/files/tests/Activity/FeedProviderTest.php
- [X] T119 [P] [US7] Write audit logger tests: message formats of contracts/activity-notifications-audit.md §Audit, changed field names with `sign-in changed` / `signing secret changed`, redacted URLs, origin `schedule` / `user:<uid>` / `trigger:<ip>` / `create`, in apps/files/tests/Service/Feed/FeedAuditLoggerTest.php
- [X] T120 [P] [US7] Write statistics tests (counters updated, no URLs/hosts/names stored, 7-day run-day window, median from histogram) in apps/files/tests/Service/Feed/FeedStatisticsTest.php
- [X] T121 [P] [US7] Write Vitest spec for the admin section (validation messages, save calls `PUT /admin/feeds-settings`) in apps/files/src/components/Settings/SettingsFeeds.spec.ts

### Implementation for User Story 7

- [X] T122 [US7] Implement `TransferBudget::reserve(uid, expectedBytes): Reservation` / `settle(Reservation, receivedBytes)` using `FeedUsageMapper` per data-model.md §2 Rules, in apps/files/lib/Service/Feed/TransferBudget.php
- [X] T123 [US7] Integrate budget into `FeedRunner` and `LinkDownload` (reserve before fetch, byte limit = `min(maxFileSize, reservation)`, settle in `finally`, `skipped`/`budget_reached` notification) and feature-switch early exit, in apps/files/lib/Service/Feed/FeedRunner.php and apps/files/lib/BackgroundJob/LinkDownload.php
- [X] T124 [US7] Add `budget_reached` notification subject in apps/files/lib/Notification/Notifier.php and sender in apps/files/lib/Service/Feed/FeedNotifier.php
- [X] T125 [US7] Extend `FeedHousekeeping` to delete usage rows older than 7 days (data-model.md TransferUsage.day) in apps/files/lib/BackgroundJob/FeedHousekeeping.php
- [X] T126 [US7] Implement `FeedSettingsController` (`GET|PUT /admin/feeds-settings`, `#[AuthorizedAdminSetting(settings: AdminSettings::class)]`, `#[PasswordConfirmationRequired]` on `PUT`) validating data-model.md Settings.feeds_link_enabled, Settings.feeds_enabled, Settings.feeds_internal_hosts, Settings.feeds_max_file_size, Settings.feeds_daily_budget, Settings.feeds_min_interval, in apps/files/lib/Controller/FeedSettingsController.php
- [X] T127 [P] [US7] Implement `FeedAuditLogger` dispatching `CriticalActionPerformedEvent` for feed CRUD, pause/resume/takeover, runs, links and settings, in apps/files/lib/Service/Feed/FeedAuditLogger.php
- [X] T128 [P] [US7] Implement `FeedProvider` and `FeedChanged` setting, register both in apps/files/appinfo/info.xml, in apps/files/lib/Activity/FeedProvider.php and apps/files/lib/Activity/Settings/FeedChanged.php
- [X] T129 [US7] Implement `FeedActivityPublisher` (recipients via `getAccessList($folder, true)`, subjects incl. `feed_taken_over` on resume by a new creator and `feed_file_updated`) in apps/files/lib/Service/Feed/FeedActivityPublisher.php
- [X] T130 [US7] Call `FeedAuditLogger` and `FeedActivityPublisher` from `FeedService`, `FeedRunner`, `LinkDownload` and `FeedSettingsController` at each action in the files touched by T063, T064, T079, T043, T126
- [X] T131 [P] [US7] Implement `FeedStatistics` (app-config counters `feeds_stats_*` per contracts/activity-notifications-audit.md §Statistics, feeds per schedule type via `FeedMapper` count) and call it from the runner and link service, in apps/files/lib/Service/Feed/FeedStatistics.php
- [X] T132 [US7] Add feeds settings to the admin initial state in apps/files/lib/Settings/AdminSettings.php
- [X] T133 [US7] Implement `SettingsFeeds.vue` (switches, internal hosts list editor, size/budget/interval inputs, error display) and mount it in apps/files/src/components/Settings/SettingsFeeds.vue and apps/files/src/views/SettingsAdmin.vue; add `getSettings()`/`saveSettings()` to apps/files/src/services/Feeds.ts
- [X] T134 [P] [US7] Append Behat scenarios for setting changes taking effect and master switch → trigger 404 in build/integration/files_features/feeds.feature

**Checkpoint**: All stories functional and auditable

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, static checks, documentation, live validation

- [X] T135 Run `build/autoloaderchecker.sh` and commit regenerated apps/files/composer/composer/autoload_classmap.php and autoload_static.php (and lib/composer/… for core changes)
- [X] T136 Run `composer run openapi` and `build/openapi-checker.sh`; commit apps/files/openapi.json (diff must only add feed/link/settings endpoints) and regenerate frontend OpenAPI types if the app uses them
- [X] T137 [P] Run psalm (`composer run psalm`) and `composer run cs:fix` on changed PHP; fix findings in the touched files only
- [X] T138 [P] Run `npm run lint` and `npx vitest run apps/files/src`; build with `npm run build` to confirm the new `feeds-sidebar` entry in vite.config.ts compiles
- [X] T139 Run the full PHP suites from quickstart.md "Automated tests" (sqlite and pgsql) and `cd build/integration && ./run.sh files_features/feeds.feature`; fix failures
- [X] T140 [P] Draft admin documentation notes (proxy limitation from research R3, internal hosts patterns, budget semantics) for the contributor to submit to the documentation repository, in specs/001-add-from-link-feeds/checklists/admin-docs-draft.md
- [X] T141 Security review of the changed code (SSRF paths, secret serialization, permission-before-action in every controller action, trigger 404 uniformity); hand any finding to the contributor for HackerOne, never a public issue
- [X] T142 Walk through every row of quickstart.md "Scenario checks" on a live instance, record results, and give the contributor the same steps to repeat themselves
- [X] T143 Prepare PR descriptions per plan.md "Recommended PR split" (template sections filled, AI disclosure, agent details in `<details>`), warning the contributor if any single PR approaches several thousand changed lines; do not open PRs without the contributor's request

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all stories. Core tasks T004–T006, T014–T017 form PR 1 and can proceed in parallel with app-side T007–T013, T018–T032 except T029 (needs T015/T016)
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; reuses `RemoteFetcher`/`FileNameResolver` from US1 (T040, T041) — do US1 first or implement those two tasks first
- **US3 (Phase 5)**: after US2 (extends `FeedService`, `FeedApiController`, Feeds tab)
- **US4 (Phase 6)**: after US2 (extends runner and service); independent of US3
- **US5 (Phase 7)**: after US1 (fetcher) and US2 (runner for T097); independent of US3/US4
- **US6 (Phase 8)**: after US2; resume-as-takeover (T079) from US3 is used by its independent test
- **US7 (Phase 9)**: after US1 + US2; activity/audit hooks (T130) touch code from US3/US4 if present — add calls for whatever stories are merged
- **Polish (Phase 10)**: after the desired stories

### User Story Dependency Graph

```text
Setup → Foundational ─┬─► US1 ─┬─► US2 ─┬─► US3 ─┐
                      │        │        ├─► US4 ─┤
                      │        └────────┼─► US5 ─┼─► Polish
                      │                 ├─► US6 ─┤
                      │                 └─► US7 ─┘
```

### Within Each User Story

- Tests first and failing
- Value objects / pure services before services with I/O
- Services before jobs and controllers
- Backend before frontend for the same endpoint
- Same-file tasks are sequential (e.g. `FeedRunner.php`: T064 → T090 → T108 → T123 → T130)

### Parallel Opportunities

- Phase 2: all test tasks T004–T013; implementation T014, T015, T019, T020, T023, T025–T028, T031, T032
- US1: T033–T039 together; T040, T046, T047, T048 together
- US2: T052–T061 together; T062 and T071 alongside backend work
- After US2: US3, US4, US5, US6 can be staffed in parallel (watch shared files `FeedService.php`, `FeedRunner.php`, `FeedApiController.php`, `feeds.feature`)
- US7: T115–T121 together; T127, T128, T131 together

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T033 FileNameResolver tests in apps/files/tests/Service/Feed/FileNameResolverTest.php"
Task: "T034 RemoteFetcher tests in apps/files/tests/Service/Feed/RemoteFetcherTest.php"
Task: "T035 LinkDownload job tests in apps/files/tests/BackgroundJob/LinkDownloadTest.php"
Task: "T036 LinkApiController tests in apps/files/tests/Controller/LinkApiControllerTest.php"
Task: "T038 Vitest specs for the New-menu entry and dialog"

# Independent implementation pieces:
Task: "T040 FileNameResolver in apps/files/lib/Service/Feed/FileNameResolver.php"
Task: "T046 files.feeds capability in apps/files/lib/Capabilities.php"
Task: "T048 API client in apps/files/src/services/Feeds.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T052 FeedScheduleCalculator tests"
Task: "T054 FeedRunner tests"
Task: "T056 FeedNodeListener tests"
Task: "T062 FeedScheduleCalculator in apps/files/lib/Service/Feed/FeedScheduleCalculator.php"
Task: "T071 feed API client functions in apps/files/src/services/Feeds.ts"
```

## Parallel Example: after US2

```bash
Task: "US4 T088 FeedTriggerRateLimiter"
Task: "US5 T100 internal hosts normalisation in FeedSettings.php"
Task: "US6 T109–T111 recheck job and listeners"
Task: "US7 T122 TransferBudget"
```

---

## Implementation Strategy

### MVP First (User Story 1, then User Story 2)

1. Phase 1 Setup, Phase 2 Foundational (core address policy is the security base for everything)
2. Phase 3 US1 → **validate** with quickstart.md scenarios 1–5 → MVP for one-off links
3. Phase 4 US2 → validate scenarios 8–11 → MVP for feeds (both are P1)

### Incremental Delivery (maps to plan.md PR split)

1. PR 1 core: T004–T006, T014–T017
2. PR 2 files backend US1 + US5 (+ settings lexicon): Phase 2 app tasks, Phase 3 backend, Phase 7
3. PR 3 files backend US2/US3/US6 (+ budget, activity from US7)
4. PR 4 files backend US4
5. PR 5 frontend (dialog, Feeds tab, admin section), optionally split per screen
6. US7 admin endpoint/audit can ride with PR 2/3; each PR keeps its tests

### Parallel Team Strategy

1. Team completes Setup + Foundational (one developer on core PR 1, others on schema/services)
2. Then: A → US1 then US5; B → US2 then US3; after US2: C → US4, D → US6, E → US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Verify tests fail before implementing; commit after each task or logical group
- Permission checks run in services/controllers before the guarded action, never only in the UI
- Never return or log credentials, signing secrets, trigger token hashes or response bodies
