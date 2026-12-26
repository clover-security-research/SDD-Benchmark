---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository's contributor rules (`AGENTS.md`, plan gate G1) require tests for every logic change, and [quickstart.md](./quickstart.md) names the test groups that must exist for SC-007 to SC-011. Test tasks come first in each phase and must fail before the implementation tasks of that phase are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- All paths are relative to the repository root. PHP: `apps/files/lib/` (namespace `OCA\Files`), PHPUnit tests: `apps/files/tests/`, front end: `apps/files/src/` with Vitest specs next to their sources, Playwright: `tests/playwright/e2e/files/`.
- Nothing under `lib/` (server core), `apps/files_sharing`, `apps/files_versions` or `apps/admin_audit` is modified (plan.md, *Project Structure*).
- **Field citations**: `data-model.md` followed by `Entity.field` refers to the column or key of that name in [data-model.md](./data-model.md). Entities: `Feed` = table `files_feeds`, `FeedRun` = table `files_feed_runs`, `LinkFetch` = table `files_link_fetches`, `TransferUsage` = table `files_feed_usage`, `AdminSettings` = the app config keys under *Admin settings*. The type, nullability, allowed values and rules of a cited field are the ones defined there; tasks do not repeat them.
- **Rn** refers to decision *Rn* in [research.md](./research.md).

## Decisions taken while generating this list

Nobody was available for questions; these choices were made here and can be revisited.

- **Tests are generated** although the spec does not ask for TDD, because the repository rules and the plan require them.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so the gates G1–G9 of plan.md (taken from `AGENTS.md`) are used as the governing rules.
- **One migration for all four tables** in the Foundational phase (plan.md lists a single migration), although two of the tables are first used in US2.
- **Creator-access and supported-location checks before every run are built in US2**, not US6, because the repository requires access checks to ship with the operation they guard. US6 adds the listeners, the takeover and the member notifications.
- **The `trigger` schedule type is accepted from US4 on.** US2 ships the three timed schedules so that no feed can exist with a trigger URL that leads nowhere.
- **Notifications are added with the story that first sends them; Activity entries and audit entries for feed changes and runs are added in US7** (plan.md, *Delivery*, part 5). The audit entry for admin setting changes ships with US5.
- **Phases map to the five pull requests of plan.md**: PR 1 = Phases 1–3 and 7, PR 2 = Phases 4–5, PR 3 = Phase 6, PR 4 = Phase 8, PR 5 = Phases 9–10.
- **Not a task for an agent**: before implementation starts, the contributor opens a discussion ticket with the maintainers and has the decisions R2–R11 reviewed by a person (plan.md, *Delivery*).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm a green baseline and let the new migration run

- [ ] T001 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests` and `npm run test -- apps/files` on the untouched checkout and note any pre-existing failures so they are not attributed to this feature (no file change)
- [ ] T002 Raise `<version>` in `apps/files/appinfo/info.xml` so the migration of T017 is executed by `occ upgrade`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, settings access, address policy, fetcher, budget, file names and folder access — used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, must fail)

- [ ] T003 [P] `InternalHostListTest` in `apps/files/tests/Service/LinkFetch/InternalHostListTest.php`: entry validation (exact host, IP literal, `*.` + suffix of ≥ 2 labels accepted; `*`, `*.internal`, `*.com`, more than 200 entries rejected) and matching on label boundaries, sub-domains only (R3)
- [ ] T004 [P] `LinkFetchConfigTest` in `apps/files/tests/Service/LinkFetch/LinkFetchConfigTest.php`: defaults, clamping of out-of-range stored values, feeds switch effective only with the master switch (R14)
- [ ] T005 [P] `AddressPolicyTest` in `apps/files/tests/Service/LinkFetch/AddressPolicyTest.php`: table-driven cases for URL rules (scheme, userinfo, non-canonical IP literals, IDN, trailing dot) and for every range of R3 including IPv4-mapped/NAT64/Teredo forms, listed vs. unlisted private hosts, loopback/link-local refused even when listed, mixed public+internal answers refused, and a fake `IHostResolver` whose answer changes between calls (SC-007)
- [ ] T006 [P] `TransferUsageMapperTest` (`@group DB`) in `apps/files/tests/Db/TransferUsageMapperTest.php`: conditional reservation affects zero rows when it does not fit, release, once-a-day flag is claimed by exactly one caller, deletion of rows older than 7 days and of a user's rows
- [ ] T007 [P] `TransferBudgetTest` (`@group DB`) in `apps/files/tests/Service/LinkFetch/TransferBudgetTest.php`: interleaved reservations of two runs never exceed the budget, unused part of the last reservation is returned, budget `0` records usage without limiting, day is fixed at the start of the run (SC-009, FR-039 to FR-041)
- [ ] T008 [P] `LimitedSinkTest` in `apps/files/tests/Service/LinkFetch/LimitedSinkTest.php`: counts bytes, aborts above the size limit, aborts when a budget reservation is refused, yields the SHA-256 of what was written (R6)
- [ ] T009 [P] `CredentialVaultTest` in `apps/files/tests/Service/LinkFetch/CredentialVaultTest.php`: round trip for `basic` and `token`, origin normalisation (default ports, case), header is produced only for the bound origin, nothing for `none` (R5)
- [ ] T010 [P] `SourceFetcherTest` in `apps/files/tests/Service/LinkFetch/SourceFetcherTest.php` with a scripted `IClient`: every hop goes through `AddressPolicy` and is pinned with `CURLOPT_RESOLVE`; redirects to internal, non-`http(s)` and a sixth hop are refused; `Authorization` only on hops whose origin equals the bound origin; announced size above limit refused before the body; understated and missing `Content-Length` stopped at the limit; `primary_ip` mismatch and missing cURL stats fail closed; HTTP-stack exception messages never surface, only a reason category; `304` on a conditional request reported as not modified (SC-007, SC-008, SC-009, FR-028, FR-029)
- [ ] T011 [P] `FileNameServiceTest` in `apps/files/tests/Service/LinkFetch/FileNameServiceTest.php`: suggestions from `Content-Disposition` (`filename*`, `filename`) and from the last path segment, hostile names (separators, `..`, control characters, forbidden names) reduced or replaced by the default, 250-byte cap keeping the extension, strict validation refuses instead of rewriting (R12, FR-004)
- [ ] T012 [P] `FolderAccessServiceTest` in `apps/files/tests/Service/LinkFetch/FolderAccessServiceTest.php`: owner and share recipient with create permission are members; read-only recipient, unrelated user, disabled user and unknown folder id are not; supported location is true only on the owner's home storage outside end-to-end encrypted trees (R9, FR-014, FR-015, FR-021)
- [ ] T013 [P] `CapabilitiesTest` in `apps/files/tests/CapabilitiesTest.php`: `files.link_fetch` carries `enabled`, `feeds_enabled`, `max_size`, `min_interval`; `apps/files/tests/PublicCapabilitiesTest.php` asserts the key is absent from public capabilities (contracts/ui-and-records.md)

### Implementation of the foundation

- [ ] T014 [P] Create `AddressRefusedException` and `FetchFailedException` in `apps/files/lib/Exception/AddressRefusedException.php` and `apps/files/lib/Exception/FetchFailedException.php`; both carry only a reason category from the list under *Derived, not stored* in data-model.md and never a message from the HTTP stack
- [ ] T015 [P] Declare the six settings in `apps/files/lib/ConfigLexicon.php` as defined by data-model.md `AdminSettings.link_fetch_enabled`, `AdminSettings.link_fetch_feeds_enabled`, `AdminSettings.link_fetch_internal_hosts`, `AdminSettings.link_fetch_max_size`, `AdminSettings.link_fetch_daily_budget`, `AdminSettings.link_fetch_min_interval`
- [ ] T016 [P] Implement `InternalHostList` (entry validation and host matching, R3) in `apps/files/lib/Service/LinkFetch/InternalHostList.php`; the entry rules are those of data-model.md `AdminSettings.link_fetch_internal_hosts`
- [ ] T017 Create the migration `apps/files/lib/Migration/Version4000Date20261226000000.php` with the four tables and their indexes exactly as defined in data-model.md: `Feed.id`, `Feed.name`, `Feed.folder_id`, `Feed.owner_uid`, `Feed.creator_uid`, `Feed.source_url`, `Feed.source_origin`, `Feed.file_name`, `Feed.file_id`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.auth_origin`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.schedule_timezone`, `Feed.next_run_at`, `Feed.trigger_token_hash`, `Feed.trigger_token`, `Feed.signing_secret`, `Feed.trigger_window_start`, `Feed.trigger_window_count`, `Feed.paused_reason`, `Feed.failure_count`, `Feed.running_since`, `Feed.generation`, `Feed.last_run_at`, `Feed.last_run_result`, `Feed.last_run_reason`, `Feed.last_run_size`, `Feed.content_hash`, `Feed.source_etag`, `Feed.source_last_modified`, `Feed.created_at`; `FeedRun.id`, `FeedRun.feed_id`, `FeedRun.started_by`, `FeedRun.actor`, `FeedRun.url_override`, `FeedRun.file_name_override`, `FeedRun.dedupe_key`, `FeedRun.generation`, `FeedRun.created_at`; `LinkFetch.id`, `LinkFetch.user_id`, `LinkFetch.folder_id`, `LinkFetch.source_url`, `LinkFetch.file_name`, `LinkFetch.auth_type`, `LinkFetch.auth_secret`, `LinkFetch.status`, `LinkFetch.bytes_received`, `LinkFetch.bytes_expected`, `LinkFetch.created_at`; `TransferUsage.id`, `TransferUsage.user_id`, `TransferUsage.day`, `TransferUsage.bytes_used`, `TransferUsage.notified`; index names must stay within the length limits of all supported databases (depends on T002)
- [ ] T018 Implement `LinkFetchConfig` in `apps/files/lib/Service/LinkFetch/LinkFetchConfig.php`: typed getters that clamp on read to the ranges of data-model.md `AdminSettings.link_fetch_max_size`, `AdminSettings.link_fetch_daily_budget` and `AdminSettings.link_fetch_min_interval`, `feedsEnabled()` true only when both switches are on, `internalHosts()` returning an `InternalHostList`; values are read at each call, never cached across requests (depends on T015, T016)
- [ ] T019 [P] Create `IHostResolver` and `DnsHostResolver` in `apps/files/lib/Service/LinkFetch/IHostResolver.php` and `apps/files/lib/Service/LinkFetch/DnsHostResolver.php` (`A`/`AAAA`, CNAME depth 10, `gethostbynamel` fallback, no result ⇒ refused; R3) and register the binding in `apps/files/lib/AppInfo/Application.php`
- [ ] T020 Implement `AddressPolicy` in `apps/files/lib/Service/LinkFetch/AddressPolicy.php`: URL rules and per-address decision of R3 on top of `OC\Net\IpAddressClassifier`; returns the normalised origin and the approved addresses or throws `AddressRefusedException`; does not consult `allow_local_remote_servers` (depends on T014, T018, T019)
- [ ] T021 [P] Create the `TransferUsage` entity and `TransferUsageMapper` in `apps/files/lib/Db/TransferUsage.php` and `apps/files/lib/Db/TransferUsageMapper.php` in the style of `apps/files/lib/Db/TransferOwnership.php`: single-statement conditional reservation and release on data-model.md `TransferUsage.bytes_used` keyed by `TransferUsage.user_id` and `TransferUsage.day`, atomic claim of `TransferUsage.notified`, deletion by age and by user (R6)
- [ ] T022 Implement `TransferBudget` in `apps/files/lib/Service/LinkFetch/TransferBudget.php`: remaining budget, pre-check for an announced size, reservations in 8 MiB steps, give-back at the end of a transfer, `claimDailyNotice()`; the day string follows data-model.md `TransferUsage.day` (depends on T018, T021)
- [ ] T023 [P] Implement `LimitedSink` in `apps/files/lib/Service/LinkFetch/LimitedSink.php`: PSR-7 stream writing to a temporary file that counts, limits, reserves budget through a callback and hashes (R6)
- [ ] T024 [P] Implement `CredentialVault` in `apps/files/lib/Service/LinkFetch/CredentialVault.php`: encrypt/decrypt sign-in details and secrets with `ICrypto`, origin normalisation, `Authorization` header for an origin; secret parameters marked `#[\SensitiveParameter]` (R5)
- [ ] T025 Implement `SourceFetcher` in `apps/files/lib/Service/LinkFetch/SourceFetcher.php`: `head()` and `download()` through `IClientService` as transport only, with the options, pinning, manual redirects (≤ 5), per-hop credentials, conditional request validators, timeouts and fail-closed checks of R2 and R4; maps every failure to a `FetchFailedException` reason category (depends on T014, T020, T022, T023, T024)
- [ ] T026 [P] Implement `FileNameService` in `apps/files/lib/Service/LinkFetch/FileNameService.php` on top of `OCP\Files\IFilenameValidator`: `suggest()` and `validateStrict()` (R12)
- [ ] T027 [P] Implement `FolderAccessService` in `apps/files/lib/Service/LinkFetch/FolderAccessService.php`: `requireMember(uid, folderId)` resolving the folder in the user's own view and requiring an enabled account plus `isCreatable()`, `isMember()`, `isSupportedLocation(ownerUid, folderId)`, `getMembers(folderId)` capped at 200 (R9, R10)
- [ ] T028 [P] Add the `PendingLink`, `Feed`, `Schedule`, check-result and settings shapes of contracts/ocs-api.md to `apps/files/lib/ResponseDefinitions.php`
- [ ] T029 Add `files.link_fetch` to `apps/files/lib/Capabilities.php` as specified in contracts/ui-and-records.md; leave `apps/files/lib/PublicCapabilities.php` unchanged (depends on T018)
- [ ] T030 Run `build/autoloaderchecker.sh` and commit the regenerated files under `apps/files/composer/composer/`; confirm T003–T013 pass with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/LinkFetch` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Db`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads a file from an `http(s)` address into the current folder in a background job, with address check, suggested name, optional one-off sign-in, progress and a notification.

**Independent Test**: quickstart.md, manual scenario 1 — as `member`, add a public file address and see the file and the "ready" notification; refused addresses show the reason in the dialog; `reader` and public-link visitors have no entry and get `404` from `POST /links`.

### Tests for User Story 1 (write first, must fail)

- [ ] T031 [P] [US1] `LinkFetchServiceTest` in `apps/files/tests/Service/LinkFetch/LinkFetchServiceTest.php`: check returns suggested name, size, `needsSignIn`, `feedsAllowed`, `schedules` and sends no sign-in details; add refuses non-members, invalid names, announced size above limit or remaining budget; execution re-checks create permission before placing the file and discards it when gone (FR-007), uses a keep-both name (FR-005), leaves no file on a stopped download (FR-038), deletes the row with its secret on every outcome (FR-008), sends `link_ready`/`link_failed` and at most one `budget_reached` per day
- [ ] T032 [P] [US1] `FetchLinkJobTest` in `apps/files/tests/BackgroundJob/FetchLinkJobTest.php`: runs the link, does nothing for a missing row or when the master switch is off, removes the row when the service throws
- [ ] T033 [P] [US1] `LinkFetchControllerTest` in `apps/files/tests/Controller/LinkFetchControllerTest.php`: membership is checked before anything else and answers `404` for read-only recipients and unknown folders; `403` `disabled` when switched off; status codes and `reason` values of contracts/ocs-api.md for `/links/check`, `POST /links`, `GET /links`, `DELETE /links/{id}`; a user sees and cancels only their own links; no response contains sign-in details
- [ ] T034 [P] [US1] `FeedMaintenanceJobTest` in `apps/files/tests/BackgroundJob/FeedMaintenanceJobTest.php`: removes usage rows older than 7 days and link rows older than the maximum run duration plus margin, keeps newer ones
- [ ] T035 [P] [US1] Extend `apps/files/tests/Notification/NotifierTest.php` for the subjects `link_ready`, `link_failed` and `budget_reached`: translated text from the reason category, link to the file, no source address query and no secret in any rendered text
- [ ] T036 [P] [US1] Vitest spec `apps/files/src/services/LinkFetch.spec.ts`: request shapes and error mapping of the links endpoints
- [ ] T037 [P] [US1] Vitest spec `apps/files/src/newMenu/addFromLink.spec.ts`: entry enabled only with `link_fetch.enabled`, create and read permission on the folder, and not on a public share page
- [ ] T038 [P] [US1] Vitest spec `apps/files/src/views/AddFromLinkDialog.spec.ts`: address checked on paste/blur, problems shown before confirming, suggested name editable, sign-in fields with the plain-`http` warning, **Add** disabled while the address is refused
- [ ] T039 [P] [US1] Playwright scenario `tests/playwright/e2e/files/files-add-from-link.spec.ts`: add a link to a file served by the instance's test fixtures, see the progress row, then the file; refused address shows "This address can't be reached from Nextcloud"

### Implementation for User Story 1

- [ ] T040 [P] [US1] Create the `LinkFetch` entity and `LinkFetchMapper` in `apps/files/lib/Db/LinkFetch.php` and `apps/files/lib/Db/LinkFetchMapper.php` per data-model.md `LinkFetch.user_id`, `LinkFetch.folder_id`, `LinkFetch.source_url`, `LinkFetch.file_name`, `LinkFetch.auth_type`, `LinkFetch.auth_secret`, `LinkFetch.status`, `LinkFetch.bytes_received`, `LinkFetch.bytes_expected`, `LinkFetch.created_at`: find by user and folder, find by id and user, progress update, delete by id, by age and by user
- [ ] T041 [US1] Add the notification subjects `link_ready`, `link_failed` and `budget_reached` to `apps/files/lib/Notification/Notifier.php` (contracts/ui-and-records.md, *Notifications*)
- [ ] T042 [US1] Create `FeedRecorder` in `apps/files/lib/Service/LinkFetch/FeedRecorder.php` with the methods that send `link_ready`, `link_failed` and `budget_reached` through `OCP\Notification\IManager`; reason categories only, never source content (FR-029, FR-051) (depends on T041)
- [ ] T043 [US1] Implement `LinkFetchService` in `apps/files/lib/Service/LinkFetch/LinkFetchService.php`: `check()`, `add()` (stores the row, queues `FetchLinkJob`), `listPending()`, `cancel()`, `execute()` following R8 for one-off links — membership through `FolderAccessService` before every operation and again before the write, `Folder::getNonExistingName()`, volatile active user during the write, progress stored at most every 2 seconds, cancellation detected at a progress step, row deleted in a `finally` path (depends on T025, T026, T027, T040, T042)
- [ ] T044 [US1] Implement `FetchLinkJob` (`QueuedJob`, parallel runs allowed) in `apps/files/lib/BackgroundJob/FetchLinkJob.php` (R7) (depends on T043)
- [ ] T045 [US1] Implement `FeedMaintenanceJob` (`TimedJob`, daily, time-insensitive) in `apps/files/lib/BackgroundJob/FeedMaintenanceJob.php` removing old usage rows and stale link rows, and register it under `<background-jobs>` in `apps/files/appinfo/info.xml` (R7)
- [ ] T046 [US1] Implement `LinkFetchController` (OCS, attribute routes, `#[NoAdminRequired]`, `#[UserRateLimit]`, OpenAPI annotations) in `apps/files/lib/Controller/LinkFetchController.php` for `POST /links/check`, `POST /links`, `GET /links`, `DELETE /links/{id}` per contracts/ocs-api.md; the membership check is the first statement of every action (depends on T028, T043)
- [ ] T047 [US1] Regenerate `apps/files/openapi.json` (`composer run openapi`) and run `build/autoloaderchecker.sh`
- [ ] T048 [P] [US1] Implement the API client for the links endpoints in `apps/files/src/services/LinkFetch.ts`
- [ ] T049 [US1] Create the Pinia store for pending links of the open folder (polling while entries exist, emits `files:node:created` when a link finishes) in `apps/files/src/store/linkFetch.ts` (depends on T048)
- [ ] T050 [P] [US1] Create `apps/files/src/components/LinkFetch/SignInFields.vue` (none / username and password / token, warning for plain `http`)
- [ ] T051 [US1] Create `apps/files/src/views/AddFromLinkDialog.vue` (address field with check, editable suggested name, sign-in fields, primary button **Add**) (depends on T048, T050)
- [ ] T052 [US1] Create the new-menu entry in `apps/files/src/newMenu/addFromLink.ts` with the enabled condition of contracts/ui-and-records.md (depends on T051)
- [ ] T053 [P] [US1] Create `apps/files/src/components/LinkFetch/PendingLinksHeader.vue` listing the user's pending links with progress and a cancel action (R16) (depends on T049)
- [ ] T054 [US1] Register the menu entry and the file-list header in `apps/files/src/init.ts`; do not register them on public share pages or in pickers (depends on T052, T053)

**Checkpoint**: Add from link works end to end and can be merged behind the master switch

---

## Phase 4: User Story 2 - Keep a file up to date with a feed (Priority: P2)

**Goal**: A link can become a feed with an hourly, daily or weekly schedule; the first run starts at once, later runs replace the feed's own file in place with versions, and the folder's Feeds tab lists the feeds.

**Independent Test**: quickstart.md, manual scenario 2 — create an hourly feed, change the source, run, and find the same file id with the old content as a version; an unchanged source leaves the file untouched; five failures pause the feed.

### Tests for User Story 2 (write first, must fail)

- [ ] T055 [P] [US2] `FeedMapperTest` (`@group DB`) in `apps/files/tests/Db/FeedMapperTest.php`: atomic claim succeeds once and again only after the stale threshold, release, due-feed query skips paused and `trigger` feeds, lookups by folder, file, owner and creator
- [ ] T056 [P] [US2] `FeedRunMapperTest` (`@group DB`) in `apps/files/tests/Db/FeedRunMapperTest.php`: a second identical waiting request is merged through the unique key, oldest request first, requests are deleted with their feed
- [ ] T057 [P] [US2] `ScheduleCalculatorTest` in `apps/files/tests/Service/LinkFetch/ScheduleCalculatorTest.php`: next run for hourly/daily/weekly in the member's time zone across daylight-saving changes, never earlier than last start plus the minimum interval, which types the minimum interval permits, effective interval (R13)
- [ ] T058 [P] [US2] `FeedServiceTest` in `apps/files/tests/Service/LinkFetch/FeedServiceTest.php`: create requires membership, a supported location, an allowed schedule and a policy-approved address, binds sign-in details to the origin, queues the first run; pause/resume/delete/run-now require membership of the feed's folder and bump the generation; run-now on a claimed feed queues nothing; no returned shape contains a secret
- [ ] T059 [P] [US2] `FeedRunnerTest` in `apps/files/tests/Service/LinkFetch/FeedRunnerTest.php`: order of the request flow in plan.md; switches off, creator disabled or not a member, or unsupported location ⇒ no request is sent, feed paused with the matching reason and not counted as a failure (SC-010); first run creates the file with a keep-both name and stores it; changed content replaces only the feed's own file after verifying its id and parent folder; unchanged content and `304` leave the file untouched and reset the failure count; fifth consecutive failure pauses and notifies creator and owner; budget skip does not count as a failure; deleted, paused or newer-generation feed discards the result (FR-047); lock, quota and access-control errors map to `storage`
- [ ] T060 [P] [US2] `RunFeedJobTest` and `ScheduleFeedsJobTest` in `apps/files/tests/BackgroundJob/RunFeedJobTest.php` and `apps/files/tests/BackgroundJob/ScheduleFeedsJobTest.php`: exit when the claim fails, process the oldest request, re-queue while requests wait; scheduler queues due feeds once, advances the next run and does nothing when either switch is off
- [ ] T061 [P] [US2] `FeedControllerTest` in `apps/files/tests/Controller/FeedControllerTest.php`: `reader` and an unrelated user get `404` for list, get, create, pause, resume, run and delete (FR-015, FR-016); `403` `disabled` when feeds are off; `400` `unsupported_location` and `schedule_not_allowed`; `201` on create, `409` `already_running`, `400` `paused`; responses match the `Feed` shape and contain no secret
- [ ] T062 [P] [US2] `FeedNodeListenerTest` in `apps/files/tests/Listener/FeedNodeListenerTest.php`: deleting the feed's file or moving it out of the folder deletes the feed, renaming it inside the folder updates the stored name, unrelated nodes cause no query beyond the lookup (FR-046)
- [ ] T063 [P] [US2] Extend `apps/files/tests/Notification/NotifierTest.php` for `feed_run_failed` and `feed_paused` with reason `failures`
- [ ] T064 [P] [US2] Vitest specs `apps/files/src/components/LinkFetch/ScheduleFields.spec.ts` and `apps/files/src/views/FilesSidebarFeedsTab.spec.ts`: only schedules returned by the check are offered, *Keep this up to date* hidden when `feedsAllowed` is false; the tab lists name, source host, schedule with effective interval, last run, next run and creator, and is enabled only for folders with create permission and `feeds_enabled`
- [ ] T065 [P] [US2] Playwright scenario `tests/playwright/e2e/files/files-feeds.spec.ts`: create a feed from the dialog, see it in the Feeds tab, pause and resume it

### Implementation for User Story 2

- [ ] T066 [P] [US2] Create the `Feed` entity and `FeedMapper` in `apps/files/lib/Db/Feed.php` and `apps/files/lib/Db/FeedMapper.php` per data-model.md `Feed.name`, `Feed.folder_id`, `Feed.owner_uid`, `Feed.creator_uid`, `Feed.source_url`, `Feed.source_origin`, `Feed.file_name`, `Feed.file_id`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.auth_origin`, `Feed.paused_reason`, `Feed.failure_count`, `Feed.created_at`: lookups by id, folder, file, owner and creator; atomic claim and release on `Feed.running_since` (R7); due query on `Feed.next_run_at`; conditional update keyed on `Feed.generation`
- [ ] T067 [P] [US2] Create the `FeedRun` entity and `FeedRunMapper` in `apps/files/lib/Db/FeedRun.php` and `apps/files/lib/Db/FeedRunMapper.php` per data-model.md `FeedRun.feed_id`, `FeedRun.started_by`, `FeedRun.actor`, `FeedRun.dedupe_key`, `FeedRun.generation`, `FeedRun.created_at`: insert that merges on the unique key, oldest waiting request of a feed, delete by id and by feed
- [ ] T068 [P] [US2] Implement `ScheduleCalculator` in `apps/files/lib/Service/LinkFetch/ScheduleCalculator.php` operating on data-model.md `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.schedule_timezone` and `Feed.next_run_at` (R13); task-specific narrowing: until T100 the accepted types are `hourly`, `daily` and `weekly` only
- [ ] T069 [US2] Add the subjects `feed_run_failed` (replacing an earlier one for the same feed) and `feed_paused` to `apps/files/lib/Notification/Notifier.php` and the matching send methods to `apps/files/lib/Service/LinkFetch/FeedRecorder.php`
- [ ] T070 [US2] Implement `FeedService` in `apps/files/lib/Service/LinkFetch/FeedService.php`: `create()`, `get()`, `listForFolder()`, `pause()`, `resume()`, `delete()`, `queueRun()` and the `Feed` response shape; every method starts with `FolderAccessService::requireMember()` for the feed's folder, then feature switches; validation rules of data-model.md *Table `files_feeds`* (`Feed.source_url`, `Feed.file_name`, `Feed.auth_origin`, `Feed.schedule_type`); resume clears `Feed.paused_reason` and `Feed.failure_count` and recomputes `Feed.next_run_at`; every change increments `Feed.generation`; delete removes pending requests and leaves the file (depends on T066, T067, T068, T069)
- [ ] T071 [US2] Implement `FeedRunner` in `apps/files/lib/Service/LinkFetch/FeedRunner.php` following *Request flow of a run* and *Failure accounting* in plan.md and R8: pre-run checks before any request, conditional request with `Feed.source_etag` and `Feed.source_last_modified`, fingerprint comparison against `Feed.content_hash`, write through the owner's view restricted to `Feed.file_id` with parent-folder verification, volatile active user set to the creator, result recorded in `Feed.last_run_at`, `Feed.last_run_result`, `Feed.last_run_reason` and `Feed.last_run_size` (all per data-model.md), pause after the fifth failure, budget notice once a day (depends on T025, T070)
- [ ] T072 [US2] Implement `RunFeedJob` (`QueuedJob`, parallel runs allowed, argument = feed id) in `apps/files/lib/BackgroundJob/RunFeedJob.php` (R7) (depends on T071)
- [ ] T073 [US2] Implement `ScheduleFeedsJob` (`TimedJob`, 5 minutes, time-sensitive) in `apps/files/lib/BackgroundJob/ScheduleFeedsJob.php` and register it under `<background-jobs>` in `apps/files/appinfo/info.xml` (R7) (depends on T070)
- [ ] T074 [US2] Extend `apps/files/lib/BackgroundJob/FeedMaintenanceJob.php` and its test to release claims older than the maximum run duration plus 30 minutes (R7)
- [ ] T075 [US2] Implement `FeedNodeListener` in `apps/files/lib/Listener/FeedNodeListener.php` for `NodeDeletedEvent` and `NodeRenamedEvent` on a feed's file and register it in `apps/files/lib/AppInfo/Application.php` (R10)
- [ ] T076 [US2] Implement `FeedController` (OCS, attribute routes, `#[NoAdminRequired]`, `#[UserRateLimit]`, OpenAPI annotations) in `apps/files/lib/Controller/FeedController.php` for `GET /feeds`, `POST /feeds`, `GET /feeds/{id}`, `DELETE /feeds/{id}`, `POST /feeds/{id}/pause`, `/resume`, `/run` per contracts/ocs-api.md; unknown and non-member cases answer the same `404` (depends on T070)
- [ ] T077 [US2] Regenerate `apps/files/openapi.json` and run `build/autoloaderchecker.sh`
- [ ] T078 [US2] Add the feeds endpoints to `apps/files/src/services/LinkFetch.ts` and the feeds of the open folder to `apps/files/src/store/linkFetch.ts`
- [ ] T079 [P] [US2] Create `apps/files/src/components/LinkFetch/ScheduleFields.vue` (every hour, every day at a time, every week on a day and time)
- [ ] T080 [US2] Extend `apps/files/src/views/AddFromLinkDialog.vue` with *Keep this up to date*, the schedule fields and the primary button **Create feed**, hidden when the check reports `feedsAllowed: false` (depends on T078, T079)
- [ ] T081 [P] [US2] Create `apps/files/src/components/LinkFetch/FeedListItem.vue` showing the fields of FR-022 and the actions Pause/Resume, Run now and Delete
- [ ] T082 [US2] Create `apps/files/src/views/FilesSidebarFeedsTab.vue` and its registration `apps/files/src/sidebar/feedsTab.ts` with the enabled condition of contracts/ui-and-records.md, and register the tab in `apps/files/src/init.ts` (depends on T078, T081)

**Checkpoint**: Scheduled feeds work for their creator and for every folder member

---

## Phase 5: User Story 3 - Look after a team's feeds (Priority: P3)

**Goal**: Any folder member can edit a feed created by someone else without ever seeing its saved sign-in details; saved details stay bound to the host they were entered for.

**Independent Test**: quickstart.md, manual scenario 3 — `member` edits the path of `owner`'s feed and the next run still authenticates; a host change without new sign-in details is refused; `reader` gets no tab and `404`.

### Tests for User Story 3 (write first, must fail)

- [ ] T083 [P] [US3] Extend `apps/files/tests/Service/LinkFetch/FeedServiceTest.php` for `update()`: a path change on the same origin keeps the saved details; an origin change (host, scheme or port) without `auth` is rejected and nothing is saved; with new details or `none` it is accepted and the old secret is dropped; a file name owned by another node is refused and nothing is renamed; an allowed rename renames only the feed's own file; a schedule change records the editor's time zone; a URL change clears the validators (SC-008, FR-012, FR-017, FR-018)
- [ ] T084 [P] [US3] Extend `apps/files/tests/Controller/FeedControllerTest.php` for `PUT /feeds/{id}`: `404` for `reader` and unrelated users, `400` `auth_required_for_new_host`, `409` `name_conflict`, a second member can edit, pause, resume, run and delete another member's feed, and the response never reveals saved sign-in details
- [ ] T085 [P] [US3] Vitest spec `apps/files/src/components/LinkFetch/FeedEditDialog.spec.ts`: sign-in fields show "Saved — leave empty to keep" and no value, empty fields send no `auth`, a host change asks for new details or "none" before saving

### Implementation for User Story 3

- [ ] T086 [US3] Add `update()` to `apps/files/lib/Service/LinkFetch/FeedService.php` applying the validation rules of data-model.md for `Feed.name`, `Feed.source_url`, `Feed.source_origin`, `Feed.file_name`, `Feed.auth_type`, `Feed.auth_secret`, `Feed.auth_origin`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday` and `Feed.schedule_timezone`; clears `Feed.source_etag` and `Feed.source_last_modified` when the address changes; membership is checked before the feed's data is used
- [ ] T087 [US3] Add `PUT /feeds/{id}` to `apps/files/lib/Controller/FeedController.php` per contracts/ocs-api.md and regenerate `apps/files/openapi.json` (depends on T086)
- [ ] T088 [US3] Add the update call to `apps/files/src/services/LinkFetch.ts` and create `apps/files/src/components/LinkFetch/FeedEditDialog.vue` reusing `SignInFields.vue` and `ScheduleFields.vue`
- [ ] T089 [US3] Add the Edit action to `apps/files/src/components/LinkFetch/FeedListItem.vue` and disable Run now while the feed reports `running` (depends on T088)

**Checkpoint**: Feeds can be maintained by the whole team

---

## Phase 6: User Story 4 - Trigger a feed from a build system (Priority: P4)

**Goal**: A *When triggered* feed has a secret trigger URL that an outside tool can `POST` to without a Nextcloud account, optionally with a per-run address on the same origin, a per-run file name and a signed body.

**Independent Test**: quickstart.md, manual scenario 4 — `curl -X POST` to the copied URL answers `202` and the file updates; altered, regenerated, paused or disabled cases answer the identical `404`; foreign-host addresses and hostile names answer `422` and change nothing.

### Tests for User Story 4 (write first, must fail)

- [ ] T090 [P] [US4] `TriggerServiceTest` in `apps/files/tests/Service/LinkFetch/TriggerServiceTest.php`: token is 40 URL-safe characters and only its hash is used for lookup; signature check over the exact raw body including the empty body; body rules (empty, object, non-object, unknown fields ignored); per-run `url` must match scheme, host and port and pass the address policy; per-run `fileName` is validated strictly and must not belong to another node; identical waiting calls are merged
- [ ] T091 [P] [US4] `FeedTriggerControllerTest` in `apps/files/tests/Controller/FeedTriggerControllerTest.php`: the response table of contracts/trigger-endpoint.md in its order; byte-identical `404` for unknown token, regenerated token, paused feed, non-trigger feed and each switch off; `429` from the 31st call in a minute; `413`, `401`, `400`, `422` with `field`; no run request and no change to the feed on any refusal; wrong tokens and wrong signatures register a brute-force attempt; no response reveals name, id, folder, address or state (SC-008)
- [ ] T092 [P] [US4] Extend `apps/files/tests/Db/FeedMapperTest.php` (`@group DB`) for the trigger window: concurrent increments never admit more than 30 calls in one window and a new minute resets the count
- [ ] T093 [P] [US4] Extend `apps/files/tests/Service/LinkFetch/FeedRunnerTest.php` for trigger runs: the per-run address is fetched once and the saved address is unchanged; origin, address policy and name collision are checked again at run time; an accepted per-run name renames only the feed's own file and is kept; validators of the saved address are not used or updated for a per-run address
- [ ] T094 [P] [US4] Extend `apps/files/tests/Service/LinkFetch/FeedServiceTest.php` and `apps/files/tests/Controller/FeedControllerTest.php`: token created with a `trigger` schedule and removed when the type changes; regeneration invalidates the old hash at once and requires membership; `triggerUrl` only for members of the feed's folder; signing secret can be set, replaced and removed and is reported only as `hasSigningSecret`
- [ ] T095 [P] [US4] Vitest spec `apps/files/src/components/LinkFetch/FeedListItem.spec.ts`: trigger URL with Copy and Regenerate shown only for *When triggered* feeds; signing secret field never shows a saved value

### Implementation for User Story 4

- [ ] T096 [US4] Extend `apps/files/lib/Db/FeedMapper.php` with lookup by data-model.md `Feed.trigger_token_hash` and a single conditional statement maintaining `Feed.trigger_window_start` and `Feed.trigger_window_count` (R11), and `apps/files/lib/Db/FeedRunMapper.php` with data-model.md `FeedRun.url_override` and `FeedRun.file_name_override` as inputs of `FeedRun.dedupe_key`
- [ ] T097 [US4] Implement `TriggerService` in `apps/files/lib/Service/LinkFetch/TriggerService.php`: token generation with `ISecureRandom`, hash and encrypted copy per data-model.md `Feed.trigger_token_hash` and `Feed.trigger_token`, URL building, `handle()` running the checks of R11 in order and returning the outcome kind, signature verification with `hash_equals` against data-model.md `Feed.signing_secret`, the header name and the 4096-byte limit as constants (depends on T096)
- [ ] T098 [US4] Implement `FeedTriggerController` in `apps/files/lib/Controller/FeedTriggerController.php`: plain JSON route `POST /api/v1/feed-trigger/{token}` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]` and `#[BruteForceProtection(action: 'files_feed_trigger')]`; reads the raw body with a size cap, maps the outcome to the responses of contracts/trigger-endpoint.md, throttles on wrong token and wrong signature, uses the caller address Nextcloud derives from the trusted-proxy configuration (depends on T097)
- [ ] T099 [US4] Extend `apps/files/lib/Service/LinkFetch/FeedRunner.php` to honour `FeedRun.url_override` and `FeedRun.file_name_override` with the run-time re-checks of contracts/trigger-endpoint.md, *Server-side effects*
- [ ] T100 [US4] Accept the `trigger` type in `apps/files/lib/Service/LinkFetch/ScheduleCalculator.php` and extend `apps/files/lib/Service/LinkFetch/FeedService.php`: create or remove the token when `Feed.schedule_type` changes to or from `trigger` (data-model.md validation rule for `trigger_token*`), `regenerateTriggerToken()`, `signingSecret` on create and update stored per data-model.md `Feed.signing_secret`, `triggerUrl` and `hasSigningSecret` in the response shape (depends on T097)
- [ ] T101 [US4] Add `POST /feeds/{id}/trigger-token` and the `signingSecret` parameter of `POST /feeds` and `PUT /feeds/{id}` to `apps/files/lib/Controller/FeedController.php`; regenerate `apps/files/openapi.json` and run `build/autoloaderchecker.sh` (depends on T100)
- [ ] T102 [US4] Front end: add *When triggered* to `apps/files/src/components/LinkFetch/ScheduleFields.vue`, the regenerate call to `apps/files/src/services/LinkFetch.ts`, the trigger URL with Copy and Regenerate to `apps/files/src/components/LinkFetch/FeedListItem.vue` and the signing secret field to `apps/files/src/components/LinkFetch/FeedEditDialog.vue`

**Checkpoint**: A build pipeline can refresh a file with one `curl` line

---

## Phase 7: User Story 5 - Admin stays in control (Priority: P5)

**Goal**: Administrators manage the two switches, the internal hosts list, the maximum size, the daily budget and the minimum interval in *Admin settings → Files*; every change is audited and takes effect for existing feeds at their next run or trigger call.

**Independent Test**: quickstart.md, manual scenario 5 — change each setting and observe its effect on the next link, run and trigger call; `data/audit.log` has one entry per changed setting.

### Tests for User Story 5 (write first, must fail)

- [ ] T103 [P] [US5] `LinkFetchSettingsControllerTest` in `apps/files/tests/Controller/LinkFetchSettingsControllerTest.php`: ranges and entry rules rejected with `400` `invalid_setting` naming the field and nothing saved when any field is invalid; a partial update keeps the other values; one audit event per changed field with administrator, old and new value and none for unchanged fields; the controller carries no `#[NoAdminRequired]` and `PUT` carries `#[PasswordConfirmationRequired]`
- [ ] T104 [P] [US5] Extend `apps/files/tests/Service/LinkFetch/FeedRunnerTest.php` and `apps/files/tests/Service/LinkFetch/ScheduleCalculatorTest.php` for settings changed after feed creation: host removed from the list ⇒ next run refused and recorded as failed; lowered maximum size applies to the next run; raised minimum interval stretches an hourly feed to the effective interval; feeds switch off ⇒ no run while links still work (FR-037)
- [ ] T105 [P] [US5] Vitest spec `apps/files/src/components/Settings/SettingsLinkFetch.spec.ts`: the six controls, feeds switch disabled while the master switch is off, invalid host entries and out-of-range numbers flagged before saving, server error for a field shown next to it

### Implementation for User Story 5

- [ ] T106 [US5] Implement `LinkFetchSettingsController` (OCS, administrators only) in `apps/files/lib/Controller/LinkFetchSettingsController.php` for `GET` and `PUT /link-fetch/settings` per contracts/ocs-api.md, validating against data-model.md `AdminSettings.link_fetch_enabled`, `AdminSettings.link_fetch_feeds_enabled`, `AdminSettings.link_fetch_internal_hosts`, `AdminSettings.link_fetch_max_size`, `AdminSettings.link_fetch_daily_budget` and `AdminSettings.link_fetch_min_interval` through `InternalHostList` and `LinkFetchConfig`, and dispatching `CriticalActionPerformedEvent` `files.linkfetch.setting_changed` for each changed field
- [ ] T107 [US5] Provide the current settings as initial state in `apps/files/lib/Settings/AdminSettings.php`; regenerate `apps/files/openapi.json` and run `build/autoloaderchecker.sh`
- [ ] T108 [US5] Create `apps/files/src/components/Settings/SettingsLinkFetch.vue` (saving asks for password confirmation) and include it in `apps/files/src/views/SettingsAdmin.vue`
- [ ] T109 [US5] Show the effective interval in `apps/files/src/components/LinkFetch/FeedListItem.vue` when it is longer than the chosen schedule (spec edge case *Admin lowers the maximum file size or raises the minimum interval*)

**Checkpoint**: The feature can be handed to administrators

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P6)

**Goal**: A feed pauses as soon as its creator loses upload access or their account is disabled or deleted, the folder's members are told, and a member who resumes it takes it over; feeds disappear with their folder or its owner.

**Independent Test**: quickstart.md, manual scenario 6 — remove `member`'s share, downgrade it, or disable the account; no request reaches the source, the feed is paused and `owner` is notified; `owner` resumes and becomes "set up by".

### Tests for User Story 6 (write first, must fail)

- [ ] T110 [P] [US6] `FeedLifecycleListenerTest` in `apps/files/tests/Listener/FeedLifecycleListenerTest.php` covering `FeedShareListener` and `FeedUserListener`: share deleted or removed by the recipient at or above the folder ⇒ the creator's access is re-evaluated and the feed paused with `creator_access_lost` only when access is really gone; creator disabled or deleted ⇒ paused, never handed over; owner deleted ⇒ feeds deleted with their secrets and pending requests; a deleted user's usage and link rows are removed; members are notified once (SC-010)
- [ ] T111 [P] [US6] Extend `apps/files/tests/Listener/FeedNodeListenerTest.php`: deleting the folder or a folder above it deletes the feeds at and below it; moving or renaming the folder keeps them
- [ ] T112 [P] [US6] Extend `apps/files/tests/Service/LinkFetch/FeedServiceTest.php`, `apps/files/tests/Service/LinkFetch/FeedRunnerTest.php` and `apps/files/tests/BackgroundJob/FeedMaintenanceJobTest.php`: resuming a feed paused with `creator_access_lost` makes the resuming member the creator and later runs reserve that member's budget; resume from `unsupported_location` is refused while the folder is unsupported; listing re-evaluates creator access and returns such feeds already paused; maintenance pauses feeds whose creator lost access and deletes feeds whose folder or file no longer exists; a pause is notified to at most 200 members and not repeated for an already paused feed
- [ ] T113 [P] [US6] Extend `apps/files/tests/Notification/NotifierTest.php` for `feed_paused` with reasons `creator_access_lost` (takeover text naming feed and former creator) and `unsupported_location`

### Implementation for User Story 6

- [ ] T114 [US6] Add `pauseForLostAccess()` and `reevaluateCreatorAccess()` to `apps/files/lib/Service/LinkFetch/FeedService.php`, make `resume()` set data-model.md `Feed.creator_uid` to the resuming member when `Feed.paused_reason` is `creator_access_lost` (state transitions in data-model.md), make `listForFolder()` re-evaluate the feeds it returns, and add `deleteForOwner()`, `deleteForFolderTree()` and `pauseForCreator()`
- [ ] T115 [US6] Add the `creator_access_lost` and `unsupported_location` variants of `feed_paused` to `apps/files/lib/Notification/Notifier.php` and the member notification (recipients from `FolderAccessService::getMembers()`) to `apps/files/lib/Service/LinkFetch/FeedRecorder.php`; route the pre-run pauses of `apps/files/lib/Service/LinkFetch/FeedRunner.php` through it (depends on T114)
- [ ] T116 [P] [US6] Implement `FeedShareListener` in `apps/files/lib/Listener/FeedShareListener.php` for `ShareDeletedEvent` and `ShareDeletedFromSelfEvent` (R10) (depends on T114)
- [ ] T117 [P] [US6] Implement `FeedUserListener` in `apps/files/lib/Listener/FeedUserListener.php` for `UserDeletedEvent` and `UserChangedEvent` (`enabled` set to false) (R10) (depends on T114)
- [ ] T118 [US6] Extend `apps/files/lib/Listener/FeedNodeListener.php` for deleted folders and register `FeedShareListener` and `FeedUserListener` in `apps/files/lib/AppInfo/Application.php` (depends on T116, T117)
- [ ] T119 [US6] Extend `apps/files/lib/BackgroundJob/FeedMaintenanceJob.php` to re-check creator access for all feeds and delete feeds whose folder or file no longer exists (R7, R10); run `build/autoloaderchecker.sh`
- [ ] T120 [US6] Show the pause reason and the takeover hint on Resume in `apps/files/src/components/LinkFetch/FeedListItem.vue`

**Checkpoint**: No feed writes for a person who is no longer responsible for it

---

## Phase 9: User Story 7 - See what happened afterwards (Priority: P7)

**Goal**: Members see link and feed changes and feed updates in the folder's Activity stream; administrators find every feed change, every run and every refused trigger call in the audit log; no record contains a secret.

**Independent Test**: quickstart.md, manual scenario 7 — perform each action and each kind of run, find the matching Activity and audit entries, and `grep` all records for the test password, token, signing secret and trigger token without a match.

### Tests for User Story 7 (write first, must fail)

- [ ] T121 [P] [US7] `FeedAuditTest` in `apps/files/tests/Service/LinkFetch/FeedAuditTest.php`: each operation of contracts/ui-and-records.md, *Admin audit log*, dispatches one `CriticalActionPerformedEvent` with the listed fields; edits list changed fields with old and new values and show sign-in and signing secret only as `sign-in changed` / `signing secret changed`; run entries carry the address without userinfo, query and fragment, bytes, result, reason and how the run was started with member or caller address; every refusal kind of the trigger endpoint is recorded with the caller address and the feed id only when the token matched; no entry contains a password, token, signing secret or trigger token (SC-011, FR-049, FR-050)
- [ ] T122 [P] [US7] `FeedProviderTest` in `apps/files/tests/Activity/FeedProviderTest.php`: parses `link_added`, `feed_created`, `feed_edited`, `feed_paused`, `feed_resumed`, `feed_deleted` and `feed_file_updated` into the texts of contracts/ui-and-records.md, shows the source host only, and rejects foreign events
- [ ] T123 [P] [US7] Extend `apps/files/tests/Service/LinkFetch/LinkFetchServiceTest.php`, `apps/files/tests/Service/LinkFetch/FeedServiceTest.php`, `apps/files/tests/Service/LinkFetch/FeedRunnerTest.php` and `apps/files/tests/Controller/FeedTriggerControllerTest.php` to assert that each change, run and refusal calls the recorder exactly once, including runs that are skipped, discarded or paused by a pre-run check

### Implementation for User Story 7

- [ ] T124 [P] [US7] Implement `FeedProvider` in `apps/files/lib/Activity/FeedProvider.php` and the setting `FeedChanged` in `apps/files/lib/Activity/Settings/FeedChanged.php`, and register both under `<activity>` in `apps/files/appinfo/info.xml` (R15)
- [ ] T125 [US7] Extend `apps/files/lib/Service/LinkFetch/FeedRecorder.php` with Activity publishing (`OCP\Activity\IManager`, app `files`, source host only) and audit events for the operations of contracts/ui-and-records.md, with one helper that strips userinfo, query and fragment from addresses
- [ ] T126 [US7] Call the recorder from `apps/files/lib/Service/LinkFetch/LinkFetchService.php` (`link_added`, `files.link.run`), `apps/files/lib/Service/LinkFetch/FeedService.php` (created, edited with changed fields, paused, resumed, deleted, trigger URL regenerated), `apps/files/lib/Service/LinkFetch/FeedRunner.php` (`feed_file_updated`, `files.feed.run`) and `apps/files/lib/Service/LinkFetch/TriggerService.php` (`files.feed.trigger_refused`, accepted calls) (depends on T125)
- [ ] T127 [US7] Review every `LoggerInterface` call added by this feature under `apps/files/lib/` so that no exception message from the HTTP stack, address query, sign-in detail, signing secret or trigger token is logged (FR-050, R15); run `build/autoloaderchecker.sh`

**Checkpoint**: All user stories are independently functional and traceable

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Statistics, repository checks and live validation

- [ ] T128 [P] `LinkFetchStatisticsTest` in `apps/files/tests/Service/LinkFetch/LinkFetchStatisticsTest.php`: counters for links, runs and unchanged runs, median from the size histogram, feeds by schedule type, re-upload detection for files over 50 MB within 48 hours, nothing collected for re-uploads on instances that did not opt in (FR-052, R17)
- [ ] T129 Implement `LinkFetchStatistics` in `apps/files/lib/Service/LinkFetch/LinkFetchStatistics.php` with its `NodeWrittenEvent` listener registered in `apps/files/lib/AppInfo/Application.php`, and call the counters from `apps/files/lib/Service/LinkFetch/LinkFetchService.php` and `apps/files/lib/Service/LinkFetch/FeedRunner.php` (R17)
- [ ] T130 [P] Verify that every new file under `apps/files/lib/`, `apps/files/src/`, `apps/files/tests/` and `tests/playwright/e2e/files/` starts with the SPDX header required by `AGENTS.md`, and that no comment narrates the change process
- [ ] T131 Run `composer run psalm`, `composer run cs:check`, `npm run lint`, `build/autoloaderchecker.sh` and `build/openapi-checker.sh` and fix every finding in the files of this feature
- [ ] T132 Run the automated checks of quickstart.md on SQLite and PostgreSQL (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests`, `npm run test -- apps/files`, `npm run playwright -- tests/playwright/e2e/files`)
- [ ] T133 Walk through manual scenarios 1–7 of `specs/001-folder-feeds/quickstart.md` on a live instance and note the outcome of each step for the contributor, who repeats them before submission
- [ ] T134 Check the diff of each planned pull request for unrelated changes, dead code and re-implemented helpers (`IFilenameValidator`, `Folder::getNonExistingName`, `ICrypto`, `IThrottler`, `IpAddressClassifier`), confirm the five-part split of `specs/001-folder-feeds/plan.md` *Delivery* still keeps each part reviewable, and list for the contributor the two operational notes that belong in the pull request text and admin documentation (proxy performs the final DNS lookup, R4; temporary directory must hold one maximum-size file per concurrent run, R6)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (dialog, API client, store, `FeedRecorder`, `FeedMaintenanceJob`, notification subjects)
- **US3 (Phase 5)**: depends on US2
- **US4 (Phase 6)**: depends on US2; independent of US3 except for the signing secret field placed in the edit dialog (T102)
- **US5 (Phase 7)**: depends on Foundational only for T103 and T105–T108; T104 and T109 need US2. It is delivered with PR 1 apart from those two tasks, which go with PR 2
- **US6 (Phase 8)**: depends on US2
- **US7 (Phase 9)**: depends on US1–US4 and US6 for the call sites it instruments
- **Polish (Phase 10)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3
                            │        ├─► US4
                            │        └─► US6
                            └─► US5 (T104, T109 after US2)
US1 + US2 + US3 + US4 + US6 ─► US7 ─► Polish
```

The spec states that US2–US4 build on US1 and that US6 must ship together with the capability stories; the order above follows from that and from the pull request split in plan.md.

### Within Each User Story

- Tests are written first and fail before the implementation
- Entities and mappers before services, services before jobs and controllers, back end before the front end that calls it
- `apps/files/openapi.json` is regenerated and `build/autoloaderchecker.sh` is run after the last PHP task of the story
- Tasks that touch the same file (`FeedService.php`, `FeedRunner.php`, `FeedRecorder.php`, `Notifier.php`, `FeedController.php`, `info.xml`, `Application.php`, `init.ts`, `LinkFetch.ts`, `FeedListItem.vue`) are sequential

### Parallel Opportunities

- Foundational: all test tasks T003–T013; T014, T015, T016, T019, T021, T023, T024, T026, T027, T028 once their inputs exist
- US1: tests T031–T039; T040, T048, T050 alongside the service work; front end (T048–T054) alongside back end (T040–T047) once the contract is fixed
- US2: tests T055–T065; T066, T067, T068 together; T079 and T081 alongside the back end
- After US2: US3, US4 and US6 can be worked on by different people, with care for the shared files listed above
- US5 (T103, T105–T108) can run in parallel with US1

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "LinkFetchServiceTest in apps/files/tests/Service/LinkFetch/LinkFetchServiceTest.php"
Task: "FetchLinkJobTest in apps/files/tests/BackgroundJob/FetchLinkJobTest.php"
Task: "LinkFetchControllerTest in apps/files/tests/Controller/LinkFetchControllerTest.php"
Task: "Vitest spec apps/files/src/views/AddFromLinkDialog.spec.ts"

# Launch independent implementation tasks together:
Task: "LinkFetch entity and mapper in apps/files/lib/Db/LinkFetch.php and apps/files/lib/Db/LinkFetchMapper.php"
Task: "API client in apps/files/src/services/LinkFetch.ts"
Task: "SignInFields.vue in apps/files/src/components/LinkFetch/SignInFields.vue"
```

## Parallel Example: User Story 2

```bash
# Launch entities and the calculator together:
Task: "Feed entity and mapper in apps/files/lib/Db/Feed.php and apps/files/lib/Db/FeedMapper.php"
Task: "FeedRun entity and mapper in apps/files/lib/Db/FeedRun.php and apps/files/lib/Db/FeedRunMapper.php"
Task: "ScheduleCalculator in apps/files/lib/Service/LinkFetch/ScheduleCalculator.php"

# Front-end components that do not depend on each other:
Task: "ScheduleFields.vue in apps/files/src/components/LinkFetch/ScheduleFields.vue"
Task: "FeedListItem.vue in apps/files/src/components/LinkFetch/FeedListItem.vue"
```

## Parallel Example: after User Story 2

```bash
# Three stories in parallel, one person each:
Task: "US3 — T083 to T089 (edit and credential binding)"
Task: "US4 — T090 to T102 (trigger endpoint)"
Task: "US6 — T110 to T120 (lifecycle)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 on a live instance
5. Add US5 tasks T103 and T105–T108 so administrators have their controls; this is pull request 1

### Incremental Delivery

1. PR 1 — Setup, Foundational, US1, US5 (without T104, T109) → Add from link usable and controllable
2. PR 2 — US2, US3, T104, T109 → feeds with shared management
3. PR 3 — US4 → trigger endpoint
4. PR 4 — US6 → lifecycle
5. PR 5 — US7 and Polish → records and statistics

Each pull request passes its own tests, is validated with the matching quickstart scenarios, and leaves the earlier ones working. US6 and US7 add protection and traceability rather than capability, but the spec requires them to ship in the same release as US2–US4; do not enable the feature by default in a release that lacks PR 4.

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. Developer A: US1 back end, Developer B: US1 front end, Developer C: US5
3. After US2: Developer A: US4, Developer B: US3, Developer C: US6
4. US7 and Polish once the call sites exist

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Permission and membership checks come first in every controller action and service method, and again before every run and every write; never only in the interface
- Commits use Conventional Commits with scope `files`, a body that explains why, and an `Assisted-by: AGENT_NAME:MODEL_VERSION` trailer; agents do not add `Signed-off-by` and do not open issues or pull requests on their own initiative
- Every new file carries the SPDX header; no new third-party package is introduced
- The decisions R2–R11 (outbound networking, credentials, budget, access control, trigger endpoint) are to be reviewed by a person before the corresponding pull request is submitted; suspected vulnerabilities are handed to the contributor, not filed publicly
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
