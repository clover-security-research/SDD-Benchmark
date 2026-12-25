---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-add-from-link-feeds/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (feeds-api.md, trigger-endpoint.md, admin-settings.md), quickstart.md

**Tests**: Included. The plan's constitution check and the repository's `AGENTS.md` require behaviour-focused tests for every logic change. Test tasks precede implementation within each story and should fail first.

**Organization**: Tasks are grouped by user story (spec.md) so each story is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US7); none for Setup, Foundational and Polish
- "data-model.md `Entity.field`" is the canonical constraint citation; constraints are not repeated here.

## Path Conventions

Single bundled app: PHP in `apps/files/lib/`, PHP tests in `apps/files/tests/`, Vue/TS in `apps/files/src/` with `*.spec.ts` next to sources, audit integration in `apps/admin_audit/`. Every new PHP file needs an SPDX AGPL-3.0-or-later header and `declare(strict_types=1)`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton and registration points

- [X] T001 Create directories `apps/files/lib/Service/Feeds/`, `apps/files/lib/Db/`, `apps/files/lib/Event/`, `apps/files/tests/Service/Feeds/` and `apps/files/tests/Db/` (add files in later tasks; no empty placeholder files committed)
- [X] T002 [P] Add the failure-category enum `FeedFailureReason` (unreachable, refused, timed_out, too_large, auth_rejected, over_budget, no_space, locked, invalid_content, address_not_allowed; research R14) in `apps/files/lib/Service/Feeds/FeedFailureReason.php`
- [X] T003 [P] Add the start-cause value type `FeedStartCause` (schedule, run_now(user), trigger(ip), oneoff; data-model.md "Non-persistent types") in `apps/files/lib/Service/Feeds/FeedStartCause.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, settings, safe fetching, permissions, events. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests (write first)

- [X] T004 [P] Unit test `FeedUrlSanitizer` (strips userinfo and query; leaves host/path) in `apps/files/tests/Service/Feeds/FeedUrlSanitizerTest.php`
- [X] T005 [P] Unit test internal-host matching and classification in `apps/files/tests/Service/Feeds/FeedAddressValidatorTest.php`: exact match, `*.suffix` label-boundary match, no bare-domain match, no look-alike (`evilexample.internal`), IDN/case/trailing-dot normalisation, loopback/link-local/metadata always refused even when listed, private refused unless listed, all refusals yield the same generic reason, DNS answers with mixed public/private IPs refused (FR-028, R2, R3)
- [X] T006 [P] Unit test `FeedFetcher` in `apps/files/tests/Service/Feeds/FeedFetcherTest.php` with a mocked `IClientService`: IP pinning, manual redirects capped at 5, per-hop re-validation, public feed never redirected into internal host, credentials sent only when request origin equals `Feed.credential_origin` and dropped on cross-origin redirect, announced size over max refused before transfer, streamed bytes over max abort, SHA-256 computed while streaming, status/timeouts mapped to `FeedFailureReason`, no raw error text surfaced (FR-006, FR-029, FR-039, SC-005–SC-007)
- [X] T007 [P] Unit test `FeedScheduleCalculator` in `apps/files/tests/Service/Feeds/FeedScheduleCalculatorTest.php`: hourly/daily/weekly in the instance default timezone, `next_run = max(computed, last_run + min_interval)`, missed slots collapse into one, triggered feeds have no `next_run` (R15, FR-010)
- [X] T008 [P] Unit test `FeedBudgetService` in `apps/files/tests/Service/Feeds/FeedBudgetServiceTest.php`: UTC day key, check of today + expected against the budget, 0 = unlimited, incremental byte accounting counts concurrent runs, 7-day cleanup (FR-031, R9)
- [X] T009 [P] Unit test `FeedPermissionService` in `apps/files/tests/Service/Feeds/FeedPermissionServiceTest.php`: requires create permission on current shares, refuses public-link/guest context, team folders, external storage, encrypted folders, and non-visible folders (R10, FR-001, FR-013, FR-019)
- [X] T010 [P] DB-backed mapper tests in `apps/files/tests/Db/FeedMapperTest.php` and `apps/files/tests/Db/FeedUsageMapperTest.php`: lookup by trigger token, by folder, due feeds (`next_run`, `paused`), atomic claim via `running_since` (second claim fails, stale claim recovered), unique `file_id`, atomic usage increment (R5, R9)

### Implementation

- [X] T011 Create migration `apps/files/lib/Migration/Version36000Date20261224000000_AddFeeds.php` creating `files_feeds` and `files_feed_usage` with the columns, types, nullability, defaults and indexes of data-model.md (all `Feed.*` columns, `FeedUsage.user_id`, `FeedUsage.day`, `FeedUsage.bytes`, indexes `(folder_id)`, `(creator_id)`, `(next_run, paused)`, unique `trigger_token`, unique `file_id`, primary key `(user_id, day)`)
- [X] T012 [P] Create entity `apps/files/lib/Db/Feed.php` with typed fields for data-model.md `Feed.kind`, `Feed.folder_id`, `Feed.folder_owner`, `Feed.creator_id`, `Feed.display_name`, `Feed.url`, `Feed.origin`, `Feed.classification`, `Feed.file_name`, `Feed.file_id`, `Feed.auth_type`, `Feed.auth_data`, `Feed.credential_origin`, `Feed.signing_secret`, `Feed.trigger_token`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.paused`, `Feed.pause_reason`, `Feed.consecutive_failures`, `Feed.next_run`, `Feed.running_since`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_hash`, `Feed.last_size`, `Feed.created_at`, `Feed.updated_at` (style of `TransferOwnership`)
- [X] T013 [P] Create entity `apps/files/lib/Db/FeedUsage.php` for data-model.md `FeedUsage.user_id`, `FeedUsage.day`, `FeedUsage.bytes`
- [X] T014 Create `apps/files/lib/Db/FeedMapper.php` (find by id/token/folder/file, due feeds, paused-by-creator queries, atomic `claim`/`release` of `running_since`, delete by folder/file) (depends on T011, T012)
- [X] T015 Create `apps/files/lib/Db/FeedUsageMapper.php` (atomic `bytes = bytes + :n` upsert, get for user/day, delete rows older than 7 days) (depends on T011, T013)
- [X] T016 Add the six `feeds_*` keys to `apps/files/lib/ConfigLexicon.php` with types, defaults and lazy flag per data-model.md "App config" and contracts/admin-settings.md (`feeds_add_from_link_enabled`, `feeds_enabled`, `feeds_internal_hosts`, `feeds_max_file_size`, `feeds_daily_budget`, `feeds_min_interval`)
- [X] T017 [P] Implement `FeedUrlSanitizer` in `apps/files/lib/Service/Feeds/FeedUrlSanitizer.php` (FR-038, R13)
- [X] T018 [P] Implement `FeedCredentialStore` (`ICrypto` encrypt/decrypt of `Feed.auth_data` and `Feed.signing_secret`; origin computation for `Feed.origin` / `Feed.credential_origin`; credentials only released for matching origin) in `apps/files/lib/Service/Feeds/FeedCredentialStore.php` (FR-014, FR-038, R4)
- [X] T019 Implement `FeedAddressValidator` in `apps/files/lib/Service/Feeds/FeedAddressValidator.php`: http/https only, no userinfo, resolve A/AAAA, classify with existing `IpAddressClassifier`/`HostnameClassifier`, internal-hosts matching from `feeds_internal_hosts`, produce `Feed.classification` and the validated IP to pin; single generic failure reason (FR-002, FR-028, R2, R3) (depends on T005, T016)
- [X] T020 Implement `FeedFetcher` in `apps/files/lib/Service/Feeds/FeedFetcher.php` per R2/R4/R6: `IClientService` with `nextcloud.allow_local_address=true`, `allow_redirects=false`, manual redirect loop (max 5) re-validating each hop, cURL `resolve` pinning, credential scoping, size cap from `feeds_max_file_size`, streaming to a temp file with SHA-256 and byte counting, announced file name extraction, categorised failures (depends on T006, T017–T019)
- [X] T021 [P] Implement `FeedScheduleCalculator` in `apps/files/lib/Service/Feeds/FeedScheduleCalculator.php` (depends on T007)
- [X] T022 [P] Implement `FeedBudgetService` in `apps/files/lib/Service/Feeds/FeedBudgetService.php` (check, reserve, add, cleanup; reads `feeds_daily_budget`) (depends on T008, T015, T016)
- [X] T023 [P] Implement `FeedPermissionService` in `apps/files/lib/Service/Feeds/FeedPermissionService.php` (`canManage(userId, folderId)`, supported-folder check, creator-access re-verification helper) (depends on T009)
- [X] T024 [P] Create events `FeedCreatedEvent`, `FeedUpdatedEvent` (changed field names only), `FeedDeletedEvent`, `FeedPausedEvent`, `FeedResumedEvent`, `FeedRunEvent` (feed, sanitised URL, bytes, result, `FeedStartCause`) in `apps/files/lib/Event/`
- [X] T025 Create `apps/files/lib/Service/Feeds/FeedService.php` for permission-checked create/read/update/delete/pause/resume with input validation (name sanitised via `IFilenameValidator` plus separator/control/dot-prefix stripping for `Feed.file_name`; schedule fields consistent with `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`; interval ≥ `feeds_min_interval`; random `Feed.trigger_token` for triggered feeds), dispatching the events; permission check always runs before the guarded operation (FR-012, FR-013, FR-034, R11) (depends on T014, T018–T024)
- [ ] T026 Verify unit tests T004–T010 pass and run `build/autoloaderchecker.sh` for the new PHP files — Not executed: PHP is not installed in this environment; autoload classmaps for the new classes were updated by hand. Run `build/autoloaderchecker.sh` and the unit tests.

**Checkpoint**: Foundation ready - user story work can begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads a file into a folder in the background with notification of the result.

**Independent Test**: With Upload permission, add a reachable URL; see placeholder with progress, then a notification; repeat with a refused address, an oversized file and an existing name (`name (2).ext`); public share page does not offer the entry.

### Tests for User Story 1

- [X] T027 [P] [US1] Unit test `FeedRunner` one-off path in `apps/files/tests/Service/Feeds/FeedRunnerOneOffTest.php`: writes the file into the owner's folder, numbered name on collision without touching the existing file, oversized/misreported size writes nothing, credentials only used for the run and not retained, one-off record deleted after the run, failure categories mapped (locked, no space, invalid content), budget charged to the adding user (FR-005–FR-008, FR-031)
- [X] T028 [P] [US1] Unit test `FeedRun` job in `apps/files/tests/BackgroundJob/FeedRunTest.php`: claims atomically and skips when already running (FR-016), re-validates address at run time
- [X] T029 [P] [US1] Controller test for `POST /validate` and `POST /links` in `apps/files/tests/Controller/FeedsControllerLinksTest.php`: 200 with suggested name (announced name, else last path segment), generic 400 for invalid/refused address and embedded credentials, 403/404 without Upload permission, refusal for public-link/guest sessions, 400 `unsupported_folder` for team/external/encrypted folders, 202 `{id}` on success, refused when `feeds_add_from_link_enabled` is off (contracts/feeds-api.md)
- [X] T030 [P] [US1] Vitest spec for the dialog and menu entry in `apps/files/src/views/AddFromLinkDialog.spec.ts` and `apps/files/src/newMenu/addFromLink.spec.ts`: entry hidden without create permission, on public shares and when the capability is off; debounced validation shows one generic message; name suggestion editable

### Implementation for User Story 1

- [X] T031 [US1] Implement `FeedRunner` in `apps/files/lib/Service/Feeds/FeedRunner.php`: claim, budget check, fetch via `FeedFetcher`, hash compare, write through the folder owner's `IRootFolder` node API (unique name via `getNonExistingName`, quota/lock exceptions mapped to `FeedFailureReason`), one-off record cleanup, dispatch `FeedRunEvent` (FR-005, FR-020, R6) (depends on T020, T022, T025, T027)
- [X] T032 [US1] Implement `apps/files/lib/BackgroundJob/FeedRun.php` (`QueuedJob`; job argument holds feed id, optional per-run overrides and, for one-off links, encrypted credentials) (depends on T028, T031)
- [X] T033 [US1] Implement `apps/files/lib/Controller/FeedsController.php` with `validate` and `links` OCS actions, permission check first, attributes per OCS rules; register in `apps/files/appinfo/routes.php` (depends on T029, T025)
- [X] T034 [US1] Extend `apps/files/lib/Notification/Notifier.php` with `feed_link_done` and `feed_failed` subjects (sanitised URLs, categorised reasons only) and prepare notifications from `FeedRunner` (FR-037, FR-039)
- [X] T035 [US1] Expose the `files.feeds` capability `{addFromLink, feeds}` booleans via `apps/files/lib/Capabilities.php` (contracts/feeds-api.md)
- [X] T036 [P] [US1] Add API client `apps/files/src/services/Feeds.ts` (validate, addLink, job state polling)
- [X] T037 [US1] Add `apps/files/src/newMenu/addFromLink.ts` and `apps/files/src/views/AddFromLinkDialog.vue` (URL, name, "Sign in to this site", placeholder node with progress in the file list); register the new-menu entry where `apps/files/src/newMenu` entries are registered (R17) (depends on T036)
- [X] T038 [US1] Ensure all user-visible strings in `apps/files/src/newMenu/addFromLink.ts` and `apps/files/src/views/AddFromLinkDialog.vue` use `t('files', ...)`; l10n files are not edited (Transifex-managed)

**Checkpoint**: Story 1 works independently (MVP)

---

## Phase 4: User Story 2 - Keep a file in a folder up to date (Priority: P1)

**Goal**: Feeds refresh one file in place on an hourly/daily/weekly schedule, keeping versions.

**Independent Test**: Hourly feed on a changing URL: first run immediate, scheduled run replaces content in the same file with the old content as a version; unchanged source creates no version.

### Tests for User Story 2

- [X] T039 [P] [US2] Unit test `FeedRunner` feed path in `apps/files/tests/Service/Feeds/FeedRunnerFeedTest.php`: changed content updated in place keeping file id, unchanged hash leaves file untouched, first run uses numbered name and never overwrites unrelated file, never writes to a node whose id differs from `Feed.file_id`, manually edited file still replaced, failure counter increments and pauses at 5, success resets counter, `next_run` recomputed from now (FR-011, FR-012, FR-015)
- [X] T040 [P] [US2] Unit test `FeedScheduler` in `apps/files/tests/BackgroundJob/FeedSchedulerTest.php`: enqueues only due, non-paused, non-running feeds once; skips when `feeds_enabled` or `feeds_add_from_link_enabled` is off; collapses missed slots (FR-010, FR-016, FR-032)
- [X] T041 [P] [US2] Listener test `apps/files/tests/Listener/FeedNodeDeletedListenerTest.php`: file deletion deletes its feed, folder deletion deletes the folder's feeds, folder move/rename keeps feeds (FR-018)
- [X] T042 [P] [US2] Controller test for create/list/get in `apps/files/tests/Controller/FeedsControllerCrudTest.php`: 201 `Feed` JSON per contracts/feeds-api.md (no credentials, `versioningAvailable`, creator, last/next run), first run queued, refusal for team/external/encrypted folders
- [X] T043 [P] [US2] Vitest spec `apps/files/src/views/FeedsTab.spec.ts`: lists name, host, schedule, last run, next run, creator; shows no-versioning notice

### Implementation for User Story 2

- [X] T044 [US2] Extend `FeedRunner` with the feed path (in-place `putContent`, `file_id` ownership checks, failure counting/pausing, `Feed.next_run` recompute, versioning availability) in `apps/files/lib/Service/Feeds/FeedRunner.php` (depends on T031, T039)
- [X] T045 [US2] Implement `apps/files/lib/BackgroundJob/FeedScheduler.php` (`TimedJob`, 300 s, time-sensitive) and register it in the app's migration/repair or `info.xml` background-jobs list as other files jobs are (depends on T040)
- [X] T046 [P] [US2] Implement `apps/files/lib/Listener/FeedNodeDeletedListener.php` and register in `apps/files/lib/AppInfo/Application.php` (depends on T041)
- [X] T047 [US2] Add create, list and get actions with `Feed` JSON serialisation to `apps/files/lib/Controller/FeedsController.php` and routes in `apps/files/appinfo/routes.php` (depends on T042)
- [X] T048 [US2] Add "Keep this up to date" and schedule selector (hourly, daily at time, weekly on day/time, *When triggered*; states default timezone; hidden for unsupported folders) to `apps/files/src/views/AddFromLinkDialog.vue`
- [X] T049 [US2] Add the Feeds sidebar tab `apps/files/src/sidebar/tabs/FeedsTab.vue` registered with the existing sidebar tab API, plus list item component `apps/files/src/sidebar/tabs/FeedListItem.vue` (depends on T043, T036)
- [X] T050 [US2] Extend `apps/files/src/services/Feeds.ts` with create/list/get

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - The whole team looks after the folder's feeds (Priority: P2)

**Goal**: Any member with Upload permission can edit, pause, resume, delete and run any feed without seeing saved credentials.

**Independent Test**: As a second member edit a feed's URL path (credentials kept), change the host (credentials discarded), press Run now, resume a paused feed and become creator; a non-member gets refusals.

### Tests for User Story 3

- [X] T051 [P] [US3] Unit test credential retention in `apps/files/tests/Service/Feeds/FeedServiceEditTest.php`: same origin keeps details, changed scheme/host/port discards unless new details are given, `auth: {type:"none"}` removes, new details replace, secrets never returned (FR-014, SC-006)
- [X] T052 [P] [US3] Controller test for `PUT`, `DELETE`, `run`, `pause`, `resume` in `apps/files/tests/Controller/FeedsControllerManageTest.php`: non-member gets 403/404 with no trigger URL leak, run 202 / 409 for paused or already queued, resume resets failures and sets resumer as creator only with Upload permission, `Run now` refused while paused (FR-013, FR-017, FR-034)
- [X] T053 [P] [US3] Vitest spec `apps/files/src/sidebar/tabs/FeedEditForm.spec.ts`: shows "Saved — leave empty to keep", never displays secrets, sends `auth` only when changed

### Implementation for User Story 3

- [X] T054 [US3] Implement edit rules in `FeedService::update` (origin comparison via `FeedCredentialStore`, per-field change list for `FeedUpdatedEvent`) in `apps/files/lib/Service/Feeds/FeedService.php` (depends on T051)
- [X] T055 [US3] Add `PUT /{id}`, `DELETE /{id}`, `POST /{id}/run`, `POST /{id}/pause`, `POST /{id}/resume` to `apps/files/lib/Controller/FeedsController.php` and routes (depends on T052, T054)
- [X] T056 [US3] Add edit form, Run now, pause/resume and delete controls to `apps/files/src/sidebar/tabs/FeedsTab.vue` and new `apps/files/src/sidebar/tabs/FeedEditForm.vue` (depends on T053)
- [X] T057 [US3] Extend `apps/files/src/services/Feeds.ts` with update/delete/run/pause/resume

**Checkpoint**: Team management works

---

## Phase 6: User Story 4 - A build system tells Nextcloud "it's ready" (Priority: P2)

**Goal**: A public trigger URL refreshes a *When triggered* feed, optionally signed and with a per-run `url`/`name`.

**Independent Test**: `curl -X POST` the trigger URL with/without body, with correct/wrong/missing signature, paused, and 31 calls in a minute.

### Tests for User Story 4

- [X] T058 [P] [US4] Controller test `apps/files/tests/Controller/FeedTriggerControllerTest.php` per contracts/trigger-endpoint.md: 202 without body, `url`/`name` apply to that run only, 401 on missing/wrong signature (constant time), identical 404 for unknown token, paused feed and feature switches off, 429 after 30 calls/min per feed, 400 for malformed JSON/oversized body (>8 KB)/non-http url/invalid name/url failing address rules/unsigned url on a different origin, evaluation order rate limit → lookup → signature → validation → queue, repeat call while queued still 202 with no second run (FR-022–FR-027)
- [X] T059 [P] [US4] Unit test that saved credentials are used only for the saved origin when a trigger supplies a same-site `url` in `apps/files/tests/Service/Feeds/FeedRunnerTriggerTest.php` (FR-025, SC-006)

### Implementation for User Story 4

- [X] T060 [US4] Implement `apps/files/lib/Controller/FeedTriggerController.php` (`#[PublicPage]`, `#[NoCSRFRequired]`, `ILimiter` key `files_feed_trigger_<feedId>`, HMAC-SHA256 `X-Nextcloud-Signature`, record caller IP in `FeedStartCause`) and register `POST /index.php/apps/files/api/v1/feeds/trigger/{token}` in `apps/files/appinfo/routes.php` (depends on T058, T059)
- [X] T061 [US4] Pass per-run `url`/`name` overrides through `FeedRun` job arguments and apply them in `FeedRunner` without persisting (FR-026)
- [X] T062 [US4] Show trigger URL with copy button for *When triggered* feeds, and the *Advanced* signing-secret field (write-only, "set" indicator), in `apps/files/src/sidebar/tabs/FeedsTab.vue` and `apps/files/src/views/AddFromLinkDialog.vue`; include `triggerUrl` and `hasSigningSecret` in `Feed` JSON

**Checkpoint**: Triggering works

---

## Phase 7: User Story 5 - Admins control reach, size and budget (Priority: P2)

**Goal**: Admins set switches, internal hosts, max size, daily budget and min interval with validation and audit.

**Independent Test**: Default private host refused; adding it to internal hosts accepts it; lowering the budget skips runs with a notification; out-of-range values rejected.

### Tests for User Story 5

- [X] T063 [P] [US5] Unit test `FeedSettingsService` in `apps/files/tests/Service/Feeds/FeedSettingsServiceTest.php`: ranges for `feeds_max_file_size`, `feeds_daily_budget`, `feeds_min_interval`, hostname validation of `feeds_internal_hosts` entries, out-of-range rejected, change events emitted (FR-030, contracts/admin-settings.md)
- [X] T064 [P] [US5] Controller test `apps/files/tests/Controller/FeedSettingsControllerTest.php`: admin only (403 otherwise), 400 on invalid values, capability exposes only the two booleans
- [X] T065 [P] [US5] Unit test `FeedRunner` policy cases in `apps/files/tests/Service/Feeds/FeedRunnerPolicyTest.php`: run fails without contacting host when the host no longer qualifies, over-budget run skipped and creator notified, switches off stops runs but keeps data, min interval raised delays next run (FR-029, FR-031, FR-032, US5 scenarios 3, 6, 8, 9)
- [X] T066 [P] [US5] Vitest spec `apps/files/src/views/SettingsAdmin.spec.ts`: renders the six controls, shows validation errors

### Implementation for User Story 5

- [X] T067 [US5] Implement `apps/files/lib/Service/Feeds/FeedSettingsService.php` (validated writes to app config, `FeedSettingsChangedEvent` in `apps/files/lib/Event/`) (depends on T063)
- [X] T068 [US5] Implement `apps/files/lib/Controller/FeedSettingsController.php` with `PUT /ocs/v2.php/apps/files/api/v1/feeds/settings` and route registration (depends on T064, T067)
- [X] T069 [US5] Add `feed_budget` subject to `apps/files/lib/Notification/Notifier.php` and wire skipped-run notification in `FeedRunner` (FR-037)
- [X] T070 [P] [US5] Implement `apps/files/lib/BackgroundJob/FeedUsageCleanup.php` (daily `TimedJob`, uses `FeedUsageMapper`) and register as in T045
- [X] T071 [US5] Add admin UI `apps/files/src/views/SettingsAdmin.vue` section for the six settings and provide initial state from the existing Files admin settings class in `apps/files/lib/Settings/` (depends on T066, T068)

**Checkpoint**: Admin controls complete

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P3)

**Goal**: Feeds pause when the creator loses access or is disabled/deleted; members are notified and can take over.

**Independent Test**: Remove creator's share or disable account → feed paused and members notified; another member resumes and becomes creator.

### Tests for User Story 6

- [X] T072 [P] [US6] Listener tests in `apps/files/tests/Listener/FeedLifecycleListenerTest.php`: share deleted / permission lowered, user disabled, user deleted each pause the creator's feeds with reason `creator_lost` and notify members (FR-033)
- [X] T073 [P] [US6] Unit test run-start access check and scheduler sweep in `apps/files/tests/Service/Feeds/FeedRunnerCreatorAccessTest.php`: run does not start and feed pauses when creator lost access; sweep pauses feeds missed by events (SC-008)

### Implementation for User Story 6

- [X] T074 [US6] Implement listeners `apps/files/lib/Listener/FeedShareListener.php` and `FeedUserListener.php` (share removed/updated, `UserDeletedEvent`, `UserChangedEvent` enabled=false) and register in `apps/files/lib/AppInfo/Application.php` (depends on T072)
- [X] T075 [US6] Add creator-access verification at run start in `FeedRunner` and the 5-minute access sweep in `FeedScheduler` (depends on T073, T023)
- [X] T076 [US6] Add `feed_paused` subject with the exact message from FR-033 to `apps/files/lib/Notification/Notifier.php`, sent to the folder's members and (for failures) the creator and folder owner (FR-015)

**Checkpoint**: Lifecycle handling works

---

## Phase 9: User Story 7 - Everything is visible afterwards (Priority: P3)

**Goal**: Folder Activity for members and `admin_audit` entries for admins, without credentials or query strings.

**Independent Test**: Create, edit, pause, resume, run and delete a feed; check Activity and audit log.

### Tests for User Story 7

- [X] T077 [P] [US7] Activity provider test `apps/files/tests/Activity/FeedProviderTest.php`: subjects for link added, feed created/edited/paused/resumed/deleted, file updated by feed (names creator); no URL query or credentials
- [X] T078 [P] [US7] Audit listener test `apps/admin_audit/tests/Listener/FeedEventListenerTest.php`: logs create/edit (changed fields only, credential/secret changes as "sign-in changed"), delete, pause, resume, settings changes, and run entries with feed, sanitised source, bytes, result and cause (schedule / run now by user / trigger with IP) (FR-036, SC-009)

### Implementation for User Story 7

- [X] T079 [P] [US7] Implement `apps/files/lib/Activity/FeedProvider.php` and `FeedSetting.php`; register in `apps/files/lib/AppInfo/Application.php` and publish activities from `FeedService`/`FeedRunner` (FR-035) (depends on T077)
- [X] T080 [P] [US7] Implement `apps/admin_audit/lib/Actions/Feeds.php` and `apps/admin_audit/lib/Listener/FeedEventListener.php`, register in `apps/admin_audit/lib/AppInfo/Application.php` (depends on T078)
- [X] T081 [US7] Ensure every log line, activity parameter, notification and API field that includes a URL uses `FeedUrlSanitizer`; query strings appear only in the member-only feed settings (`urlDisplay` excludes userinfo) (FR-038)

**Checkpoint**: All stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T082 [P] Telemetry counters for FR-040 if an opt-in telemetry mechanism exists in `lib/public/Telemetry`; otherwise document the deferral in the PR description (R16) — Deferred: no opt-in telemetry mechanism exists in `lib/public` (no `Telemetry` namespace), so no counters were added; mention in the PR description.
- [X] T083 [P] Behat/integration scenario for the trigger endpoint under `build/integration/` where practical (contracts/trigger-endpoint.md)
- [ ] T084 [P] OCS API docs/OpenAPI: regenerate or update `apps/files/openapi.json` for the new controllers if the repo generates it (`composer run openapi`) — Not done: `apps/files/openapi.json` needs `composer run openapi`, which needs PHP; controllers carry the OCS docblocks the extractor reads.
- [ ] T085 Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm` for touched PHP, and `npm run lint` / `npm run test -- apps/files/src` for touched frontend — Not executed: no PHP/node_modules in this environment. Run the listed lint, psalm and test commands.
- [ ] T086 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/Feeds`, `.../Controller`, `.../BackgroundJob`, `.../Db`, `.../Listener`, `.../Activity`, and `apps/admin_audit/tests` — Not executed: no PHP in this environment. Run the listed autotest commands.
- [ ] T087 Validate every scenario in `specs/001-add-from-link-feeds/quickstart.md` on a live instance and record the outcome for the contributor's own verification — Not executed: needs a live Nextcloud instance. Follow quickstart.md manually.
- [X] T088 Security review pass: permission checks precede every guarded operation, secrets never in responses/logs, no raw network errors surfaced (SC-005, SC-006, SC-009) — Reviewed by reading: permission checks run first in `FeedService`/`FeedsController`, guests refused on `validate` too, URLs sanitised in events/notifications/audit, credentials only in encrypted columns and never in `toArray()`, fetcher surfaces categories only.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (P1)** after Phase 2. **US2 (P1)** after Phase 2; extends `FeedRunner` and the dialog/tab from US1 (T044 depends on T031, T048 on T037, T049 on T036).
- **US3** depends on US2 (feeds exist, shared `FeedsController`, `FeedsTab.vue`).
- **US4** depends on US2 (triggered feeds, `FeedRun`).
- **US5** can start after Phase 2; T069/T071 touch files shared with US1/US2 and should follow them.
- **US6** depends on US2 (feeds, scheduler); **US7** depends on events from Phase 2 and the services of US1–US3.
- **Polish** after desired stories.

### Within Each Story

Tests first (fail), then services, then controllers/jobs, then UI. Tasks touching the same file (`FeedRunner.php`, `FeedsController.php`, `FeedsTab.vue`, `Notifier.php`, `routes.php`, `Application.php`) are not marked [P] and must run sequentially.

### Parallel Opportunities

- Phase 2 tests T004–T010 together; entities T012/T013, T017/T018, T021–T024 together.
- After Phase 2: US1 and US5 backend work can proceed in parallel by different people.
- Within stories: all `[P]` test tasks together.

## Parallel Example: Foundational tests

```text
Task: "Unit test FeedUrlSanitizer in apps/files/tests/Service/Feeds/FeedUrlSanitizerTest.php"
Task: "Unit test FeedAddressValidator in apps/files/tests/Service/Feeds/FeedAddressValidatorTest.php"
Task: "Unit test FeedFetcher in apps/files/tests/Service/Feeds/FeedFetcherTest.php"
Task: "Unit test FeedBudgetService in apps/files/tests/Service/Feeds/FeedBudgetServiceTest.php"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2, then Phase 3 (US1). Stop and validate quickstart scenario 1.

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (headline feature) → US3 + US4 → US5 → US6 + US7 → Polish.
2. Per plan.md's flag, the feature is large: open a discussion ticket first and split delivery into PRs (US1 → US2 → US3/US4 → US5–US7); warn if a PR approaches several thousand changed lines.

## Notes

- Commits: Conventional Commits with an `Assisted-by` trailer; no `Signed-off-by` (contributor adds it with `git commit -s`).
- Code comments describe code only, never the process.
- Avoid same-file conflicts between [P] tasks and cross-story couplings beyond those listed above.
