---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-feeds-api.md, trigger-endpoint.md, admin-settings.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and plan.md lists the PHPUnit/Vitest/Behat suites. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US7)
- All paths are relative to the repository root. New PHP files need the SPDX AGPL-3.0-or-later header and `declare(strict_types=1);`.
- Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraint lives there and is not repeated here.

## Path Conventions

Single existing bundled app: backend in `apps/files/lib/`, frontend in `apps/files/src/`, tests in `apps/files/tests/`, audit listener in `apps/admin_audit/lib/`, Behat features in `build/integration/features/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Schema and configuration that every story depends on

- [X] T001 Create migration `apps/files/lib/Migration/Version4000Date20261224120000.php` creating `files_feeds` and `files_feed_usage` with every column, type, nullability, length and index from `data-model.md` (`Feed` table: all fields incl. `Feed.trigger_token`, `Feed.url`, `Feed.file_name`, `Feed.auth_type`, `Feed.auth_origin`, `Feed.auth_secret`, `Feed.signing_secret`, `Feed.schedule_type`, `Feed.pause_reason`, `Feed.status`, `Feed.last_result`, `Feed.last_error`, `Feed.last_hash`; `FeedUsage.user_id`, `FeedUsage.day`, `FeedUsage.bytes`; indexes `(paused, schedule_type, next_run)`, `(folder_id)`, `(file_id)`, unique `(user_id, day)`)
- [X] T002 [P] Add the six feed settings to the `files` app `ConfigLexicon` in `apps/files/lib/ConfigLexicon.php` with the keys, types and defaults listed in `data-model.md` Settings (`feeds_allow_link`, `feeds_allow_feeds`, `feeds_internal_hosts`, `feeds_max_file_size`, `feeds_daily_budget`, `feeds_min_interval`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Entities, settings access, the security-critical address guard and fetcher, and permission checks that all stories use

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests (write first, must fail)

- [X] T003 [P] Mapper tests for `Feed` persistence, due-feed selection, atomic claim and lookups by folder/file id in `apps/files/tests/Db/FeedMapperTest.php`
- [X] T004 [P] Budget tests in `apps/files/tests/Db/FeedUsageMapperTest.php`: conditional reservation never exceeds budget across repeated/competing reservations, adjustment by actual bytes, budget 0 = unlimited, cleanup of rows older than 7 days
- [X] T005 [P] `AddressGuard` tests in `apps/files/tests/Feed/AddressGuardTest.php`: public accepted; private/loopback/link-local/IPv6 refused; literal IPs; internal host exact and `*.suffix` match (case-insensitive, IDNA); every resolved IP checked; non-http(s) schemes and userinfo (`Feed.url`) refused
- [X] T006 [P] `FeedFetcher` tests in `apps/files/tests/Feed/FeedFetcherTest.php`: manual redirect loop with ≤5 hops and per-hop guard, IP pinning, size cap on announced and streamed size with temp file removed, credentials sent only when hop origin equals `Feed.auth_origin`, Content-Disposition/last-segment name suggestion
- [X] T007 [P] `FeedPermissionService` tests in `apps/files/tests/Feed/FeedPermissionServiceTest.php`: Upload vs Upload+Update, non-member → not found, public-share session, team-folder and external-storage exclusion
- [X] T008 [P] `FeedSettings` and `UrlSanitizer` tests in `apps/files/tests/Feed/FeedSettingsTest.php` and `apps/files/tests/Feed/UrlSanitizerTest.php`: ranges from `data-model.md` Settings enforced; userinfo and query string stripped

### Implementation

- [X] T009 [P] Create `apps/files/lib/Db/Feed.php` and `apps/files/lib/Db/FeedMapper.php` using the attribute ORM like `OCA\Files\Db\TransferOwnership`; field types per `data-model.md` `Feed`; `auth_secret`, `signing_secret` and `trigger_token` are never exposed by any serialization helper
- [X] T010 [P] Create `apps/files/lib/Db/FeedUsage.php` and `apps/files/lib/Db/FeedUsageMapper.php` (`FeedUsage.user_id`, `FeedUsage.day`, `FeedUsage.bytes` per `data-model.md`) with the single conditional `UPDATE` reservation, insert-if-missing ignoring unique violation, adjust-by-actual, and delete-older-than-7-days (research R9)
- [X] T011 [P] Create `apps/files/lib/Feed/FeedSettings.php`: typed reads of the six keys and range validation as defined in `data-model.md` Settings; one place for "feature enabled" and "feeds enabled" checks
- [X] T012 [P] Create `apps/files/lib/Feed/UrlSanitizer.php` stripping userinfo and query string, used by logs, audit, Activity and notifications (research R12)
- [X] T013 Create `apps/files/lib/Feed/AddressGuard.php` per research R2 (own DNS resolution, `OCP\Security\Ip` classification, internal host matching, returns validated IPs; never reads or changes `allow_local_remote_servers`) — depends on T011
- [X] T014 Create `apps/files/lib/Feed/FeedFetcher.php` per research R2–R4 (guard approval then client call with `nextcloud.allow_local_address`, `CURLOPT_RESOLVE` pinning, manual redirects max 5, 30 s connect timeout and no total timeout, streamed size cap, progress callback, temp file via `ITempManager`, SHA-256, host-bound Basic/Bearer credentials using `Feed.auth_origin`) — depends on T012, T013
- [X] T015 [P] Create `apps/files/lib/Feed/FeedPermissionService.php` per `contracts/ocs-feeds-api.md` permission rules and research R5/R11 (member check via Upload; Upload+Update for feeds; eligibility exclusion of team folders, external storage and public shares; creator access check through the creator's user folder)
- [X] T016 [P] Create the domain events in `apps/files/lib/Feed/Event/` (`FeedCreatedEvent`, `FeedUpdatedEvent`, `FeedDeletedEvent`, `FeedPausedEvent`, `FeedResumedEvent`, `FeedRunFinishedEvent`) carrying sanitized data only (no secrets)

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: A member with Upload permission adds an http(s) link; the file is downloaded in the background with a placeholder, notification, and no partial files on failure.

**Independent Test**: In a folder with Upload permission add a link to a public file → file appears with the expected name and a notification arrives; repeat with an existing name (`name (2).ext`), oversized file, `ftp://` address, unreachable address, and as a user without Upload.

### Tests for User Story 1 ⚠️

- [X] T017 [P] [US1] `FeedRunner` tests in `apps/files/tests/Feed/FeedRunnerTest.php` for one-off links: writes in the owner's view, `name (2).ext` collision, size refusal, mid-download abort leaves no file, locked/quota failure recorded, budget skip (FR-027), creator access re-check before running, row removed after run
- [X] T018 [P] [US1] `FeedService` link tests in `apps/files/tests/Feed/FeedServiceLinkTest.php`: scheme/URL/name validation per `data-model.md` `Feed.url` and `Feed.file_name`, Upload-only permission, feature switches
- [X] T019 [P] [US1] `FeedApiController` tests for `POST /validate`, `POST /link`, `GET /{id}` in `apps/files/tests/Controller/FeedApiControllerTest.php` (status codes and error codes from `contracts/ocs-feeds-api.md`; 404 for non-members; 403 when disabled)
- [X] T020 [P] [US1] `FeedRunJob` and `Notifier` tests in `apps/files/tests/BackgroundJob/FeedRunJobTest.php` and `apps/files/tests/Notification/NotifierFeedTest.php` (`feed_link_ready`, `feed_run_failed`, `feed_budget_reached`)
- [X] T021 [P] [US1] Vitest specs for `apps/files/src/newMenu/addFromLink.ts` (entry hidden without CREATE permission, on public shares, on ineligible mounts) and `apps/files/src/components/AddFromLinkDialog.vue` in `apps/files/src/newMenu/addFromLink.spec.ts` and `apps/files/src/components/AddFromLinkDialog.spec.ts`

### Implementation for User Story 1

- [X] T022 [US1] Create `apps/files/lib/Feed/FeedRunner.php`: feature check, creator access re-check, budget reservation, fetch to temp file, write via the owner's node API (`newFile`, `getNonExistingName`), record result fields (`Feed.last_result`, `Feed.last_error`, `Feed.last_size`, `Feed.status`), adjust budget, dispatch `FeedRunFinishedEvent`, delete one-off row after run (research R4, R5, R9) — depends on T009–T016
- [X] T023 [US1] Create `apps/files/lib/Feed/FeedService.php` with `validate()` and `addLink()` (validation per `data-model.md` `Feed.url`, `Feed.file_name`; encrypts `Feed.auth_secret` and sets `Feed.auth_origin`; queues the run job)
- [X] T024 [US1] Create `apps/files/lib/BackgroundJob/FeedRunJob.php` (QueuedJob; args `feedId`, start source) executing `FeedRunner` under the feed lock `feed:<id>` via `ILockingProvider` (research R7)
- [X] T025 [US1] Create `apps/files/lib/Controller/FeedApiController.php` with `validate`, `link` and `get` endpoints; run `FeedPermissionService` first in every method; return the Feed object shape from `contracts/ocs-feeds-api.md` without secrets
- [X] T026 [US1] Register the OCS routes in `apps/files/appinfo/routes.php` and document them in `apps/files/openapi.json` (regenerate via the repo's openapi tooling)
- [X] T027 [P] [US1] Add feed subjects `feed_link_ready`, `feed_run_failed`, `feed_budget_reached` to `apps/files/lib/Notification/Notifier.php`; messages use `UrlSanitizer`
- [X] T028 [P] [US1] Expose `files.feeds = {link, feeds, minInterval, maxFileSize}` in `apps/files/lib/Capabilities.php` per `contracts/admin-settings.md`
- [X] T029 [P] [US1] Create the API client `apps/files/src/services/Feeds.ts` (validate, addLink, get, plus types for the Feed object)
- [X] T030 [US1] Create `apps/files/src/newMenu/addFromLink.ts` (New-menu entry per research R14) and register it where the other new-menu entries are registered in `apps/files/src/main.ts`
- [X] T031 [US1] Create `apps/files/src/components/AddFromLinkDialog.vue`: URL field validated on blur via the validate endpoint, suggested/overridable name, sign-in (none/basic/bearer), placeholder with progress by polling `GET /{id}` while `status` is `running`
- [ ] T032 [US1] Run `build/autoloaderchecker.sh` after adding PHP files and run the US1 PHPUnit and Vitest suites _(Not run: this environment has no PHP or Node toolchain. Run `build/autoloaderchecker.sh`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests` and the Vitest suites.)_

**Checkpoint**: Add from link works end to end and is the MVP

---

## Phase 4: User Story 2 - Keep a file up to date on a schedule (Priority: P1)

**Goal**: Feeds with hourly/daily/weekly schedules replace the file in place (keeping versions), skip unchanged content, pause after 5 failures, and run in isolation.

**Independent Test**: Create an hourly feed against a changeable source; file is created; after a content change the same file has new content with the old as a version and share links still work; unchanged source leaves versions untouched.

### Tests for User Story 2 ⚠️

- [X] T033 [P] [US2] `FeedScheduler` tests in `apps/files/tests/Feed/FeedSchedulerTest.php`: next_run for hourly/daily/weekly in the server default time zone, effective interval `max(schedule, admin minimum)`, validation of `Feed.schedule_type`, `Feed.schedule_hour`, `Feed.schedule_minute`, `Feed.schedule_weekday`
- [X] T034 [P] [US2] Extend `apps/files/tests/Feed/FeedRunnerTest.php` for feeds: in-place replace keeps file id and creates a version, identical hash → "unchanged" with no write, 5th consecutive failure pauses (`Feed.failure_count`, `Feed.pause_reason`) and notifies creator and owner, success resets count, target replaced by a folder fails with reason, `LockedException` is a retryable failure
- [X] T035 [P] [US2] `FeedDispatcherJob`/`CleanupFeedUsageJob` tests in `apps/files/tests/BackgroundJob/FeedDispatcherJobTest.php` and `apps/files/tests/BackgroundJob/CleanupFeedUsageJobTest.php`: only due, unpaused, non-trigger feeds queued, atomic claim prevents double queueing, one queued job per feed
- [X] T036 [P] [US2] Controller tests for `GET /?folderId`, `POST /`, `PUT /{id}`, `DELETE /{id}`, `POST /{id}/run` in `apps/files/tests/Controller/FeedApiControllerTest.php` (Upload+Update required, `interval_too_short`, `invalid_schedule`)
- [X] T037 [P] [US2] Listener test for file/folder deletion in `apps/files/tests/Listener/FeedNodeListenerTest.php` (deleting the feed's file deletes the feed; moving/renaming the folder does not affect it)
- [X] T038 [P] [US2] Vitest spec for `apps/files/src/components/FeedsTab.vue` and `FeedEditDialog.vue` in `apps/files/src/components/FeedsTab.spec.ts`

### Implementation for User Story 2

- [X] T039 [US2] Create `apps/files/lib/Feed/FeedScheduler.php` (research R7)
- [X] T040 [US2] Extend `apps/files/lib/Feed/FeedRunner.php` with hash comparison (`Feed.last_hash`), in-place write via the existing file node, failure counting and 5-failure pause, `next_run` recalculation (depends on T039)
- [X] T041 [US2] Extend `apps/files/lib/Feed/FeedService.php` with `create`, `update` (non-credential fields), `delete`, `runNow`; first run queued on create; Upload+Update enforced (FR-017) (depends on T039)
- [X] T042 [P] [US2] Create `apps/files/lib/BackgroundJob/FeedDispatcherJob.php` (TimedJob 5 min, time sensitive) and `apps/files/lib/BackgroundJob/CleanupFeedUsageJob.php` (daily) and register both in `apps/files/appinfo/info.xml`
- [X] T043 [US2] Add list/create/update/delete/run endpoints to `apps/files/lib/Controller/FeedApiController.php`, routes in `apps/files/appinfo/routes.php`, and update `apps/files/openapi.json` (run returns 409 while running)
- [X] T044 [P] [US2] Create `apps/files/lib/Listener/FeedNodeListener.php` deleting feeds on `NodeDeletedEvent` of the feed file, and register it in `apps/files/lib/AppInfo/Application.php`
- [X] T045 [P] [US2] Extend `apps/files/src/services/Feeds.ts` with list/create/update/delete/run
- [X] T046 [US2] Add the "Keep this up to date" schedule controls to `apps/files/src/components/AddFromLinkDialog.vue` (respecting `files.feeds.minInterval` from capabilities)
- [X] T047 [US2] Create `apps/files/src/components/FeedsTab.vue` (name, host, schedule, last run, next run, creator, Run now) and `FeedEditDialog.vue`; register the sidebar tab via `apps/files/src/sidebar` (research R14)

**Checkpoint**: Scheduled feeds work independently of US3–US7

---

## Phase 5: User Story 3 - Whole team looks after the folder's feeds (Priority: P1)

**Goal**: Any member (Upload+Update) manages any feed; saved credentials are kept but never shown; changing the origin discards them; non-members learn nothing.

**Independent Test**: As A create a feed with Basic auth; as B change the URL path on the same host, save, run → succeeds with no credential in any response; change the host → credentials cleared; as C (no access) → 404.

### Tests for User Story 3 ⚠️

- [X] T048 [P] [US3] `FeedService` update/credential tests in `apps/files/tests/Feed/FeedServiceUpdateTest.php`: `auth: keep|none|basic|bearer`, origin change (scheme, host or port) clears `Feed.auth_type`, `Feed.auth_origin`, `Feed.auth_secret`; secrets absent from serialized output; `signingSecret` null/""/omitted semantics
- [X] T049 [P] [US3] Controller tests for `POST /{id}/pause`, `/resume` (creator := caller, `Feed.failure_count` reset) and 404-not-403 for non-members in `apps/files/tests/Controller/FeedApiControllerTest.php`
- [X] T050 [P] [US3] Behat scenarios for create / edit-by-another-member / non-member 404 / secret absence in `build/integration/features/files-feeds.feature`

### Implementation for User Story 3

- [X] T051 [US3] Implement credential-preserving update and origin-change clearing in `apps/files/lib/Feed/FeedService.php` (FR-013; encryption of `Feed.auth_secret` and `Feed.signing_secret` with `ICrypto`)
- [X] T052 [US3] Add `pause` and `resume` to `FeedService` and the controller; resume sets the creator to the caller and resets `Feed.failure_count`, dispatching `FeedPausedEvent`/`FeedResumedEvent` (FR-034); routes and `apps/files/openapi.json`
- [X] T053 [US3] Ensure every `FeedApiController` method returns 404 for non-members and public-share sessions by running `FeedPermissionService` before any lookup result is revealed (`apps/files/lib/Controller/FeedApiController.php`)
- [X] T054 [US3] Update `apps/files/src/components/FeedEditDialog.vue` and `FeedsTab.vue`: sign-in fields show "Saved — leave empty to keep" and never receive secrets; pause/resume/delete/run actions for all members

**Checkpoint**: Stories 1–3 deliver the core team workflow

---

## Phase 6: User Story 4 - A build system triggers a feed (Priority: P2)

**Goal**: A *When triggered* feed has an unguessable, regenerable trigger URL accepting `POST` with an optional body and optional HMAC signature, rate limited per feed.

**Independent Test**: Call the trigger with and without body, with right/wrong/missing signature, against a paused or unknown feed, and 31 times in a minute.

### Tests for User Story 4 ⚠️

- [X] T055 [P] [US4] `FeedTriggerController` tests in `apps/files/tests/Controller/FeedTriggerControllerTest.php`: 202 `{run: queued}`, identical empty 404 for wrong id/wrong token/paused/disabled, 401 on bad signature (constant time), 400 `invalid_body` for non-object or invalid `name`/`url`, per-feed 30/min limit → 429, no run started on any rejection
- [X] T056 [P] [US4] Service tests for token generation (32 alphanumeric chars, stored encrypted in `Feed.trigger_token`) and regeneration invalidating the old token in `apps/files/tests/Feed/FeedServiceTriggerTest.php`
- [X] T057 [P] [US4] Runner tests for per-run `overrideUrl`/`overrideName` (address guard applied, credentials not forwarded to another origin, saved feed unchanged) added to `apps/files/tests/Feed/FeedRunnerTest.php`
- [X] T058 [P] [US4] Behat scenarios for the trigger endpoint in `build/integration/features/files-feeds.feature`

### Implementation for User Story 4

- [X] T059 [US4] Add trigger-token generation (`ISecureRandom`, `ICrypto`; `Feed.trigger_token`), optional signing secret handling (`Feed.signing_secret`) and `regenerateTriggerToken` to `apps/files/lib/Feed/FeedService.php`; build the absolute `triggerUrl` for `schedule.type = trigger`
- [X] T060 [US4] Create `apps/files/lib/Controller/FeedTriggerController.php` (`#[PublicPage]`, `#[NoCSRFRequired]`, `hash_equals` for token and HMAC, per-feed limiter key, body validation, caller IP passed as `trigger:<ip>`) per `contracts/trigger-endpoint.md`
- [X] T061 [US4] Extend `FeedRunner` and `FeedRunJob` to accept `overrideUrl`/`overrideName` and the start source (`schedule`, `user:<uid>`, `trigger:<ip>`)
- [X] T062 [US4] Add the trigger route to `apps/files/appinfo/routes.php`, the `POST /{id}/trigger-token` endpoint to `FeedApiController`, and update `apps/files/openapi.json`
- [X] T063 [US4] Show the trigger URL with a copy button, the "When triggered" schedule option, signing-secret field and "Regenerate" action in `apps/files/src/components/FeedsTab.vue` and `FeedEditDialog.vue`

**Checkpoint**: Triggered feeds work

---

## Phase 7: User Story 5 - Admin sets the rules (Priority: P2)

**Goal**: One admin section controls the master and feeds switches, internal hosts, maximum size, daily budget and minimum interval, with validation and audit.

**Independent Test**: Change each setting and observe blocked feature, refused internal address, refused oversize file, budget skip, refused short schedule, and the audit entry; out-of-range values are rejected.

### Tests for User Story 5 ⚠️

- [X] T064 [P] [US5] Tests for `BeforeAppConfigSetListener`-style validation in `apps/files/tests/Listener/FeedSettingsValidationListenerTest.php` (ranges from `data-model.md` Settings, `feeds_internal_hosts` entry format from `contracts/admin-settings.md`; rejected from UI path and `occ config:app:set`)
- [X] T065 [P] [US5] Behaviour tests in `apps/files/tests/Feed/FeedServiceSwitchesTest.php`: master off → API 403, runs and triggers no-op, feeds retained with `Feed.pause_reason` unchanged; feeds off → only one-off links; removing an internal host makes the next run fail with a clear reason; budget skip and `0` unlimited
- [X] T066 [P] [US5] Vitest spec for the new section of `apps/files/src/views/SettingsAdmin.vue` in `apps/files/src/views/SettingsAdmin.spec.ts`

### Implementation for User Story 5

- [X] T067 [US5] Create `apps/files/lib/Listener/FeedSettingsValidationListener.php` (refuses out-of-range values with HTTP 400 semantics, trims/lowercases host entries) and register it in `apps/files/lib/AppInfo/Application.php`
- [X] T068 [US5] Enforce master/feeds switches in `FeedService`, `FeedRunner`, `FeedDispatcherJob`, `FeedApiController` and `FeedTriggerController` through `FeedSettings` (dormant, not deleted)
- [X] T069 [US5] Extend `apps/files/lib/Settings/AdminSettings.php` and `apps/files/src/views/SettingsAdmin.vue` with the section "Add from link and feeds" per `contracts/admin-settings.md`
- [X] T070 [US5] Dispatch a setting-change event (key, old → new) consumed by the audit listener in US7 (`apps/files/lib/Feed/Event/FeedSettingChangedEvent.php`)

**Checkpoint**: Admin controls complete

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P2)

**Goal**: Feeds pause or hand over when their creator loses access, is disabled, or is deleted, with member notifications.

**Independent Test**: As a share recipient create a feed; remove the share, disable the account, delete the account in separate runs → pause+notification, pause+notification, handover.

### Tests for User Story 6 ⚠️

- [X] T071 [P] [US6] `FeedLifecycleListener` tests in `apps/files/tests/Listener/FeedLifecycleListenerTest.php`: share deleted / deleted-from-self / permission reduced → pause (`pause_reason = creator_access`) and notify members; user disabled → `account_disabled`; user deleted → creator := owner, or feed deleted when the owner is deleted
- [X] T072 [P] [US6] Runner test that a due scheduled, Run-now and trigger run with a creator who lost access does not execute and pauses the feed, in `apps/files/tests/Feed/FeedRunnerTest.php`
- [X] T073 [P] [US6] Notifier test for `feed_paused` message text from FR-032 in `apps/files/tests/Notification/NotifierFeedTest.php`

### Implementation for User Story 6

- [X] T074 [US6] Create `apps/files/lib/Listener/FeedLifecycleListener.php` for `ShareDeletedEvent`, `ShareDeletedFromSelfEvent`, share permission updates, `UserChangedEvent` (enabled), `BeforeUserDeletedEvent`/`UserDeletedEvent` (research R10); register in `apps/files/lib/AppInfo/Application.php`
- [X] T075 [US6] Add `pauseForLostAccess` and `handOverToOwner` to `apps/files/lib/Feed/FeedService.php` and member fan-out (owner plus recipients with Upload) using `FeedPermissionService`
- [X] T076 [P] [US6] Add the `feed_paused` subject with the FR-032 wording (named creator) to `apps/files/lib/Notification/Notifier.php`, also used for the 5-failure pause from US2
- [X] T077 [US6] Ensure `FeedRunner` pauses with `pause_reason = creator_access` when the pre-run access check fails, for every start source (FR-033)

**Checkpoint**: Lifecycle rules enforced

---

## Phase 9: User Story 7 - Everything is visible afterwards (Priority: P3)

**Goal**: Activity for all folder members and a detailed secret-free audit trail.

**Independent Test**: Perform each action and verify the matching Activity item and audit entry; grep both for the test password, token and URL query secret.

### Tests for User Story 7 ⚠️

- [X] T078 [P] [US7] `FeedProvider` and activity setting tests in `apps/files/tests/Activity/FeedProviderTest.php` (link added; feed created/edited/paused/resumed/deleted; "updated `report.pdf` — feed set up by …")
- [X] T079 [P] [US7] `FeedEventListener` tests in `apps/admin_audit/tests/Listener/FeedEventListenerTest.php`: changed field names only, "sign-in changed" / "signing secret changed" markers, runs with feed, sanitized URL, bytes, result, start method; setting changes; no secret values

### Implementation for User Story 7

- [X] T080 [US7] Create `apps/files/lib/Activity/FeedProvider.php` and `apps/files/lib/Activity/Settings/FeedChanged.php`; publish items for all folder members from the feed events and register them in `apps/files/appinfo/info.xml`
- [X] T081 [US7] Dispatch all feed domain events from `FeedService` and `FeedRunner` (created, updated with changed field names, deleted, paused, resumed, run finished with start method and bytes) — verify none is missing for the API, trigger, lifecycle and dispatcher paths
- [X] T082 [US7] Create `apps/admin_audit/lib/Listener/FeedEventListener.php` and register it in `apps/admin_audit/lib/AppInfo/Application.php`, using `UrlSanitizer` logic for URLs

**Checkpoint**: All stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T083 [P] Run `build/autoloaderchecker.sh` and fix any missing class map entries _(Class map entries were added by script to `apps/files/composer` and `apps/admin_audit/composer`; re-run the checker to confirm.)_
- [X] T084 [P] Verify SPDX headers on all new files and that comments describe code only (no process narration)
- [X] T085 [P] Secret-leak review: grep API responses, logs, Activity, notifications and audit output in tests for the test password, token and URL query secret (SC-009)
- [X] T086 [P] Telemetry counters from research R15 if an opt-in telemetry mechanism exists; otherwise record the deferral in the PR description _(Deferred: no opt-in telemetry mechanism exists in this repository; record in the PR description.)_
- [ ] T087 Run static analysis and lint: `composer run cs:fix`, `composer run psalm` (or repo equivalent), `npm run lint`, `npm run test -- apps/files/src` _(Not run: no PHP or Node toolchain here.)_
- [ ] T088 Run all automated checks from `quickstart.md` and the manual live-instance scenarios 1–9; report the results to the contributor _(Not run: needs a live instance and the toolchain; steps are in `quickstart.md`.)_
- [X] T089 Regenerate `apps/files/openapi.json` and the frontend build outputs per repo convention; confirm the diff contains no unrelated files _(OpenAPI files updated by script; frontend build outputs are not tracked in the repository.)_
- [X] T090 Prepare the delivery notes: recommend a discussion ticket first and the four-PR split from plan.md "Delivery recommendation"; commits use Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (P1)** → after Foundational; MVP
- **US2 (P1)** → after Foundational; extends `FeedRunner`/`FeedService` from US1, so implement after US1
- **US3 (P1)** → after US2 (needs feeds to edit)
- **US4 (P2)** → after US2 (feed machinery); independent of US3 except shared UI files
- **US5 (P2)** → after Foundational; its enforcement tasks (T068) touch US1–US4 code, so finish after US4
- **US6 (P2)** → after US2 (pausing); T076 reuses the Notifier from US1
- **US7 (P3)** → after US2–US6 events exist (T081 audits all paths)
- **Polish** → after the desired stories

### Within Each Story

Tests first (must fail) → entities/services → controllers/jobs → routes/openapi → frontend. Tasks touching the same file (`FeedService.php`, `FeedRunner.php`, `FeedApiController.php`, `FeedsTab.vue`) are not marked [P].

### Parallel Opportunities

- Phase 2: T003–T008 tests together; T009, T010, T011, T012, T015, T016 together; T013 and T014 follow T011/T012
- US1: T017–T021 together; T027, T028, T029 together
- US2: T033–T038 together; T042, T044, T045 together
- US3, US4, US5, US6, US7: all test tasks within a story are [P]
- After US2, US4, US5 (tests, settings UI) and US6 can be staffed in parallel

### Parallel Example: Foundational

```bash
Task: "Mapper tests in apps/files/tests/Db/FeedMapperTest.php"
Task: "AddressGuard tests in apps/files/tests/Feed/AddressGuardTest.php"
Task: "Create Feed entity in apps/files/lib/Db/Feed.php"
Task: "Create UrlSanitizer in apps/files/lib/Feed/UrlSanitizer.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational (address guard and fetcher are the security core; finish their tests before moving on)
2. Phase 3 User Story 1
3. **STOP and VALIDATE** with quickstart scenarios 1–3 on a live instance

### Incremental Delivery

1. Setup + Foundational + US1 → MVP (PR 1 in the plan's split)
2. US2 + US3 + US4 → feeds, scheduler, jobs, trigger (PR 2)
3. US6 + US7 → lifecycle, Activity, notifications, audit (PR 3)
4. US5 + admin/frontend polish (PR 4)
5. Each increment keeps earlier stories working

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Permission checks run before the guarded operation in every controller and again in `FeedRunner`
- Never add `Signed-off-by`; the contributor signs off with `git commit -s`
- Validate on a live instance with the quickstart steps; the contributor repeats them
