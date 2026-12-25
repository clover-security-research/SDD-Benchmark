---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but the repository's binding rules (`AGENTS.md`, plan.md gate G4, research.md § R16) require tests for every logic change and name the suites. Test tasks are listed first in each phase; write them so that they fail without the implementation they cover.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Back end: `apps/files_feeds/lib/` (namespace `OCA\FilesFeeds`), tests in `apps/files_feeds/tests/` mirroring `lib/`
- Front end: `apps/files_feeds/src/` (Vue 3 + TypeScript, built by the root `vite.config.ts`), Vitest specs next to their sources
- End-to-end: `tests/playwright/e2e/files_feeds/`
- All paths are relative to the repository root. Design references: `plan.md` (design notes 1–13), `research.md` (R1–R17), `data-model.md`, `contracts/`, `quickstart.md`, all in `specs/001-folder-feeds/`
- Field constraints are defined only in `data-model.md`; tasks cite them as `data-model.md` → `Entity.field` and do not repeat them

## Decisions made while generating these tasks

Nobody was available for clarification; these were decided here and should be confirmed by the contributor.

- **Tests are included** (see above).
- **One migration, in the Foundational phase.** `data-model.md` specifies one migration for all three tables, and `files_feeds_runs` is needed by US1. The feeds table is therefore created before US2 although plan.md's delivery table mentions "tables" under PR 2.
- **File events and the cleanup job are in US2, not US6.** plan.md's delivery table puts them in PR 4 (lifecycle), but US2 acceptance scenario 7 and quickstart scenario 2.6 cannot pass without them.
- **Usage statistics (FR-045) are in the final phase.** They belong to no user story; plan.md delivers them with PR 5.
- **`apps/files_feeds/lib/Activity/Publisher.php` is added.** plan.md design note 12 refers to "the activity publisher" but its structure list names only Provider, Setting and Filter.
- **Re-upload counters are app config values**, declared in `ConfigLexicon`; `data-model.md` defines no table for them.
- **T001 is a contributor action.** The repository rules forbid an agent to open issues on its own initiative.

---

## Decisions made during implementation

Nobody was available for clarification; these were decided during `/speckit-implement` and should be confirmed by the contributor.

- **Three tasks stay open because only the contributor can do them.** T001 (ticket with maintainers), T153 (manual security review) and T154 (preparing and opening the pull requests; this step was told not to commit). Everything else is marked done.
- **Checklist gate**: `checklists/requirements.md` was complete (16/16), so implementation proceeded. `.specify/extensions.yml` does not exist; no hooks were run.
- **Rejected trigger calls are audited by a background job** (`lib/BackgroundJob/AuditTriggerRejectionJob.php`, not in plan.md). Live testing showed that an audit entry written during the trigger request carries the request address, and with it the trigger token (FR-043). Identical rejections of one caller within a minute share one entry; the entry has the minute of the call. `contracts/ui-and-events.md` was updated accordingly.
- **Classes added beyond plan.md's structure list**: `Net/DnsResolver` and `Net/BodyReceiver` (testable seams of `AddressGuard` and `Fetcher`), `Service/NotificationService`, `Service/CredentialVault`, `Exception/ReasonException` (common base), `tests/Db/RunMapperTest.php`; front end `services/form.ts`, `services/logger.ts` and the Playwright helper `tests/playwright/support/utils/files_feeds.ts`.
- **Migration** is `Version1000Date20261225000000`.
- **`files_feeds:stats`** extends Symfony's `Command` directly, because `OC\Core\Command\Base` is not public API for apps.
- **Activity "link added"** is published when the download is queued; the notification follows when it finished.
- **File names**: a name for a one-off link is reduced to a plain allowed name; a feed's name and a trigger call's `filename` must already be plain, otherwise `invalid_name` / `400`. An empty or over-long display name is refused with reason `invalid_display_name`.
- **`FileWriter` tears the file system down before writing as another person.** File events are only sent for the files of the first person set up in a process; without this a write as a share recipient after the owner's files were set up created no version and no activity.
- **OpenAPI**: the signature header is documented and read as `x-feed-signature` (header names are case-insensitive); the unused `FeedInput` response definition was removed; `openapi-full.json` and `openapi-administration.json` are generated beside `openapi.json` because the settings routes are admin-only.
- **`dist/`** was rebuilt completely with `npm run build`; shared chunks were re-hashed, so the change is not confined to `files_feeds-*` files.
- **Checks that ran** (T043, T063, T093, T104, T117, T126, T136, T145, T151): the app autoloader was regenerated with Composer 2.11 as `build/autoloaderchecker.sh` does for one app, OpenAPI with `generate-spec` and `merge-specs`, `php-cs-fixer`, Psalm on `apps/files_feeds/lib`, PHPUnit for `apps/files_feeds/tests` on SQLite and PostgreSQL (907 tests), ESLint, stylelint, Vitest (70 tests) and `npm run build`. The wrapper scripts themselves were not run because they regenerate every app.
- **Not run: Playwright.** The three specs are written, but no browser and no container-based test server were available. The contributor must run them.
- **Live validation** (quickstart scenarios 1–8) was done through the HTTP API, WebDAV and `occ` on a SQLite instance with a local fixture server, with jobs executed by `occ background-job:execute` and two workers for the overlap case. Not validated live: everything that needs a browser, the `notifications` and `activity` apps (not part of this repository; covered by unit tests only), group removal, share expiry and `occ user:disable` (unit tests only). The contributor's own live test remains required.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Alignment gate, app skeleton and registration of the new bundled app

- [ ] T001 Contributor gate: open (or confirm) a ticket that agrees the approach with maintainers before code is written, covering `specs/001-folder-feeds/research.md` R2, R17 and open points O1–O5; the agent only drafts the text if the contributor asks for it
- [X] T002 [P] Create `apps/files_feeds/appinfo/info.xml` (id `files_feeds`, namespace `FilesFeeds`, type `filesystem`, Nextcloud 36, AGPL) modelled on `apps/files_reminders/appinfo/info.xml`
- [X] T003 [P] Add `apps/files_feeds/img/app.svg` and `apps/files_feeds/img/app-dark.svg` with `.license` sidecar files so that `REUSE.toml` needs no change
- [X] T004 Create `apps/files_feeds/lib/AppInfo/Application.php` (`IBootstrap`, `APP_ID` constant, empty `register()`/`boot()`)
- [X] T005 Register the app in `core/shipped.json` (`shippedApps`, `defaultEnabled`), `.gitignore` (`!/apps/files_feeds`), `psalm.xml` (project directory) and `.github/CODEOWNERS` (`/apps/files_feeds/appinfo/info.xml`)
- [X] T006 Add module `files_feeds` with entry `init` to `vite.config.ts` and create the entry file `apps/files_feeds/src/init.ts`
- [X] T007 Run `build/autoloaderchecker.sh` to generate `apps/files_feeds/composer/` and confirm `php occ app:enable files_feeds` succeeds

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema and the single-purpose services every path must go through (plan.md Summary table): address rules, fetching, folder membership, settings, budget, file names, writing, redaction

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T008 [P] `SiteTest` in `apps/files_feeds/tests/Net/SiteTest.php`: scheme/host/port identity, default ports, case, trailing dot, IDN, `https`→`http` differs (research.md R3)
- [X] T009 [P] `InternalHostListTest` in `apps/files_feeds/tests/Net/InternalHostListTest.php`: exact names, `*.suffix` matches one or more labels but not the bare suffix, IP literals never match (research.md R14, FR-032)
- [X] T010 [P] `AddressGuardTest` in `apps/files_feeds/tests/Net/AddressGuardTest.php`: scheme and user-info refusal, never/private/public classes incl. IPv4-mapped/NAT64/Teredo and decimal/octal literals, mixed results fail, "never" beats list and global setting, list read at call time, no result → unreachable (research.md R2, plan.md design notes 1 and 3)
- [X] T011 [P] `UrlRedactorTest` in `apps/files_feeds/tests/Net/UrlRedactorTest.php`: user info removed, every query value replaced, fragment dropped (research.md R13)
- [X] T012 [P] `FetcherTest` in `apps/files_feeds/tests/Net/FetcherTest.php` with Guzzle's mock handler: per-hop `AddressGuard` call, max 5 redirects, loop, `Authorization` only on the credential site, no cookies, identity encoding, announced size refusal, counted-bytes limit, budget lease/stop, stall and 24 h deadline, connected-address mismatch, only `200` stored, temp file removed on every failure (research.md R2–R4, plan.md design notes 2, 4, 7)
- [X] T013 [P] `SettingsServiceTest` in `apps/files_feeds/tests/Service/SettingsServiceTest.php`: defaults, bounds, `assertLinksEnabled()`/`assertFeedsEnabled()` (master switch off disables both), values read at call time (research.md R14)
- [X] T014 [P] `FolderAccessTest` in `apps/files_feeds/tests/Service/FolderAccessTest.php`: owner, share with create, read-only, no access, disabled user, file instead of folder, folder in trash, several nodes for one id (research.md R6)
- [X] T015 [P] `FileNameServiceTest` in `apps/files_feeds/tests/Service/FileNameServiceTest.php`: last-segment reduction for `/` and `\`, `../`, forbidden names via `IFilenameValidator`, suggestion from announced name else last path segment (research.md R5, FR-003)
- [X] T016 [P] `BudgetServiceTest` (`#[Group('DB')]`) in `apps/files_feeds/tests/Service/BudgetServiceTest.php`: atomic reserve refused past the budget, concurrent leases never exceed it together, release returns the remainder, budget `0` skips reservation, day rollover (research.md R4, SC-008)
- [X] T017 [P] `FileWriterTest` in `apps/files_feeds/tests/Service/FileWriterTest.php`: new file via `getNonExistingName()` never overwrites, write happens through the acting user's folder node, session user and filesystem restored in `finally` also on failure, storage exceptions mapped to reason codes `no_permission`/`quota`/`locked` (research.md R5, plan.md design note 13)
- [X] T018 [P] `CapabilitiesTest` in `apps/files_feeds/tests/CapabilitiesTest.php`: exposes the two switches, maximum size and minimum interval, never the hosts list or budget (contracts/ocs-api.md § Capabilities)

### Implementation of the foundation

- [X] T019 Create the migration `apps/files_feeds/lib/Migration/Version1000Date<timestamp>.php` with table `files_feeds` and its indexes, each column exactly as defined in `data-model.md` → `Feed.id`, `Feed.folder_id`, `Feed.file_id`, `Feed.file_name`, `Feed.display_name`, `Feed.url`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.timezone`, `Feed.auth_type`, `Feed.auth_data`, `Feed.signing_secret`, `Feed.trigger_token_hash`, `Feed.trigger_token`, `Feed.trigger_window_start`, `Feed.trigger_window_count`, `Feed.creator_uid`, `Feed.last_editor_uid`, `Feed.paused`, `Feed.pause_reason`, `Feed.failure_count`, `Feed.content_hash`, `Feed.last_run_at`, `Feed.last_run_outcome`, `Feed.last_run_reason`, `Feed.last_run_size`, `Feed.last_scheduled_at`, `Feed.next_run_at`, `Feed.running_run_id`, `Feed.running_since`, `Feed.created_at`, `Feed.updated_at`; no "internal"/"verified" column (plan.md design note 1)
- [X] T020 Add table `files_feeds_runs` and its indexes to `apps/files_feeds/lib/Migration/Version1000Date<timestamp>.php`, each column exactly as defined in `data-model.md` → `Run.id`, `Run.feed_id`, `Run.folder_id`, `Run.kind`, `Run.status`, `Run.charged_uid`, `Run.started_by`, `Run.url`, `Run.auth_data`, `Run.file_name`, `Run.bytes_total`, `Run.bytes_received`, `Run.outcome`, `Run.reason`, `Run.result_file_id`, `Run.created_at`, `Run.started_at`, `Run.finished_at`
- [X] T021 Add table `files_feeds_usage` and its unique index to `apps/files_feeds/lib/Migration/Version1000Date<timestamp>.php`, each column exactly as defined in `data-model.md` → `Daily transfer usage.id`, `Daily transfer usage.user_id`, `Daily transfer usage.day`, `Daily transfer usage.bytes`, `Daily transfer usage.notified`
- [X] T022 [P] Create the exception classes in `apps/files_feeds/lib/Exception/` (`UnreachableAddressException` with an internal reason for the server log only, `LimitExceededException`, `FetchFailedException`, `NotFoundException`, `ValidationException`), each carrying a reason code from `data-model.md` § Run "Reason codes" and never a source or Guzzle message (plan.md design note 12)
- [X] T023 [P] Create `apps/files_feeds/lib/ConfigLexicon.php` declaring the six keys with types and defaults from `specs/001-folder-feeds/research.md` § R14 and register it in `apps/files_feeds/lib/AppInfo/Application.php`
- [X] T024 Implement `apps/files_feeds/lib/Service/SettingsService.php`: typed getters reading `IAppConfig` at each call, bounds from research.md § R14, `assertLinksEnabled()` and `assertFeedsEnabled()` throwing `NotFoundException` (depends on T022, T023)
- [X] T025 [P] Implement `apps/files_feeds/lib/Net/Site.php` with `Site::fromUrl()` and `equals()` (research.md R3)
- [X] T026 [P] Implement `apps/files_feeds/lib/Net/InternalHostList.php` (exact and `*.suffix` matching on host names only)
- [X] T027 [P] Create `apps/files_feeds/lib/Net/PinnedTarget.php` (host, port, validated address set)
- [X] T028 Implement `apps/files_feeds/lib/Net/AddressGuard.php` `check(string $url): PinnedTarget` exactly as research.md § R2 step 1, reusing `OC\Net\IpAddressClassifier` and `OCP\Security\Ip\IRange`, reading the hosts list through `SettingsService` on every call (depends on T022, T024–T027)
- [X] T029 [P] Implement `apps/files_feeds/lib/Net/UrlRedactor.php` with `forDisplay()` and a host-only helper (research.md R13)
- [X] T030 [P] Create `apps/files_feeds/lib/Net/FetchRequest.php` and `apps/files_feeds/lib/Net/FetchResult.php` (method, URL, credentials with their `Site` marked `#[\SensitiveParameter]`, limits, charged user, progress callback; temp file, SHA-256, bytes, announced size and file name)
- [X] T031 [P] Create `apps/files_feeds/lib/Db/Usage.php` and `apps/files_feeds/lib/Db/UsageMapper.php` for `data-model.md` → `Daily transfer usage.user_id`, `Daily transfer usage.day`, `Daily transfer usage.bytes`, `Daily transfer usage.notified`, with the atomic conditional increment and the decrement used by the budget
- [X] T032 Implement `apps/files_feeds/lib/Service/BudgetService.php` `reserve()`/`release()`/`remaining()` as the only writer of `data-model.md` → `Daily transfer usage.bytes` (research.md R4, plan.md design note 8; depends on T024, T031)
- [X] T033 Implement `apps/files_feeds/lib/Net/Fetcher.php`: own hop loop with `allow_redirects => false`, `CURLOPT_RESOLVE` pinning, `nextcloud.allow_local_address` only after `AddressGuard` passed for that hop, proxy bypass for listed hosts, connected-address comparison, credential scoping by `Site`, identity encoding, chunked read into an `ITempManager` file with SHA-256, size/budget/stall/24 h limits, `HEAD` mode without credentials, temp file removed in `finally` (research.md R2–R4, plan.md design notes 2, 4, 7; depends on T028, T030, T032)
- [X] T034 [P] Implement `apps/files_feeds/lib/Service/FolderAccess.php` `memberFolder(IUser $user, int $folderId): ?Folder` (research.md R6), never caching beyond the call
- [X] T035 [P] Implement `apps/files_feeds/lib/Service/FileNameService.php` (plain-name reduction, `IFilenameValidator` validation, suggestion with `sanitizeFilename()`) enforcing `data-model.md` → `Feed.file_name` and `Run.file_name`
- [X] T036 [P] Create `apps/files_feeds/lib/Db/Run.php` and `apps/files_feeds/lib/Db/RunMapper.php` with the enum constants for `data-model.md` → `Run.kind`, `Run.status`, `Run.outcome`, `Run.reason`, and finders by id, by (`charged_uid`, `folder_id`) and queued-by-feed in id order
- [X] T037 Implement creation of a new file in `apps/files_feeds/lib/Service/FileWriter.php`: act as the given user (`setVolatileActiveUser`, filesystem setup), resolve the folder by id in that user's folder, `getNonExistingName()` + `newFile()` from the temp file, restore user and tear down in `finally` (research.md R5, plan.md design notes 6 and 13; depends on T022)
- [X] T038 [P] Implement `apps/files_feeds/lib/Service/AuditService.php` dispatching `CriticalActionPerformedEvent`; address parameters are accepted only as `UrlRedactor` output (contracts/ui-and-events.md § Audit log, plan.md design note 12)
- [X] T039 [P] Create `apps/files_feeds/lib/ResponseDefinitions.php` with Psalm types for `Feed`, `FeedInput`, `LinkDownload`, the check result and the settings object (contracts/ocs-api.md § Objects)
- [X] T040 Implement `apps/files_feeds/lib/Capabilities.php` and register it in `apps/files_feeds/lib/AppInfo/Application.php` (depends on T024)
- [X] T041 Implement `apps/files_feeds/lib/Listener/LoadAdditionalScriptsListener.php` (loads the `init` script for `LoadAdditionalScriptsEvent`) and register it in `apps/files_feeds/lib/AppInfo/Application.php`
- [X] T042 [P] Create the front-end base: `apps/files_feeds/src/types.ts` (API objects), `apps/files_feeds/src/services/api.ts` (axios client for the OCS base URL) and `apps/files_feeds/src/services/reasons.ts` (reason code → translated text for every code in `data-model.md` § Run "Reason codes")
- [X] T043 Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds/tests`; fix findings in `apps/files_feeds/`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads an address into the current folder in the background, with name suggestion, limits, progress and notifications

**Independent Test**: quickstart.md scenario 1 — add a public link in a folder with upload permission; the file appears with the right name and content and a notification arrives; refused addresses, size limit, read-only and public-link cases behave as listed

### Tests for User Story 1

- [X] T044 [P] [US1] `CheckControllerTest` in `apps/files_feeds/tests/Controller/CheckControllerTest.php`: switch and membership `404` before anything else, `unreachable`, `credentials_in_url`, `HEAD` sent without credentials, name fallback when `HEAD` fails (contracts/ocs-api.md § Address check)
- [X] T045 [P] [US1] `LinkControllerTest` in `apps/files_feeds/tests/Controller/LinkControllerTest.php`: identical empty `404` for no access, read-only, missing folder, folder in trash and switch off; `202` object shape without address or credentials; `GET` lists only the caller's own downloads (contracts/ocs-api.md § One-off links)
- [X] T046 [P] [US1] `LinkServiceTest` in `apps/files_feeds/tests/Service/LinkServiceTest.php`: validation order and reasons (`unreachable`, `credentials_in_url`, `invalid_name`, `too_large` with limit, `budget`), address and credentials stored encrypted, job queued, audit entry with redacted address
- [X] T047 [P] [US1] `RunServiceTest` (link path) in `apps/files_feeds/tests/Service/RunServiceTest.php`: membership re-checked when the file is stored, failure reasons mapped, nothing stored on failure, `url`/`auth_data` cleared on finish, no retry, outcomes `created`/`failed`/`skipped_budget`
- [X] T048 [P] [US1] `DownloadLinkJobTest` in `apps/files_feeds/tests/BackgroundJob/DownloadLinkJobTest.php`: switch off → run dropped, missing run ignored, delegates once to `RunService`
- [X] T049 [P] [US1] `NotifierTest` in `apps/files_feeds/tests/Notification/NotifierTest.php`: `link_ready`, `link_failed`, `budget_reached` texts with host only and translated reason, unknown subjects rejected (contracts/ui-and-events.md § Notifications)
- [X] T050 [P] [US1] Vitest specs `apps/files_feeds/src/newMenu/addFromLink.spec.ts` (entry enabled only with create permission, signed-in, capability on; never on public shares) and `apps/files_feeds/src/components/AddFromLinkDialog.spec.ts` (debounced check, refusal texts, editable suggested name, `http` sign-in warning)
- [X] T051 [P] [US1] Playwright spec `tests/playwright/e2e/files_feeds/add-from-link.spec.ts` against a local fixture server: happy path, name conflict → `name (2).ext`, refused addresses, read-only share and public link have no entry

### Implementation for User Story 1

- [X] T052 [US1] Implement `apps/files_feeds/lib/Service/LinkService.php` `queue()` and `listOwn()`: `AddressGuard`, `FileNameService`, `HEAD` through `Fetcher` for announced size vs. maximum and budget, insert a `link` run setting `data-model.md` → `Run.kind`, `Run.charged_uid`, `Run.started_by`, `Run.url` and `Run.auth_data` (both `ICrypto`-encrypted), `Run.file_name`, `Run.bytes_total`; add `DownloadLinkJob`; audit `files_feeds.link.added`
- [X] T053 [US1] Implement the one-off path in `apps/files_feeds/lib/Service/RunService.php`: switch assertion, `FolderAccess` for the adding user, `Fetcher` with progress writes to `data-model.md` → `Run.bytes_received`, `FileWriter` create, finish the run (`Run.status`, `Run.outcome`, `Run.reason`, `Run.result_file_id`, clear `Run.url` and `Run.auth_data`), audit `files_feeds.run.finished`, notify (depends on T052)
- [X] T054 [US1] Implement `apps/files_feeds/lib/BackgroundJob/DownloadLinkJob.php` (`QueuedJob`, argument run id, parallel runs allowed) (depends on T053)
- [X] T055 [P] [US1] Implement `apps/files_feeds/lib/Notification/Notifier.php` with subjects `link_ready`, `link_failed`, `budget_reached` and register it in `apps/files_feeds/lib/AppInfo/Application.php`; send `budget_reached` once per day using `data-model.md` → `Daily transfer usage.notified` in `apps/files_feeds/lib/Service/BudgetService.php`
- [X] T056 [P] [US1] Implement `apps/files_feeds/lib/Controller/CheckController.php` `POST /check` with `#[NoAdminRequired]`, `#[UserRateLimit]` 10 per minute, switch assertion then `FolderAccess` first (contracts/ocs-api.md § Address check; `feedsSupported` is `false` until US2)
- [X] T057 [US1] Implement `apps/files_feeds/lib/Controller/LinkController.php` `POST` and `GET /folders/{folderId}/links` with `#[ApiRoute]`, per-user rate limit on `POST`, switch assertion then `FolderAccess` before reading the body, uniform empty `404` (contracts/ocs-api.md rules 1, 2, 5, 6; depends on T052)
- [X] T058 [P] [US1] Implement `apps/files_feeds/lib/SetupChecks/BackgroundJobMode.php` (warn on AJAX/Webcron) and register it in `apps/files_feeds/lib/AppInfo/Application.php` (research.md R8)
- [X] T059 [P] [US1] Create `apps/files_feeds/src/components/SignInFields.vue` (none / user name and password / token, `http` warning)
- [X] T060 [US1] Create `apps/files_feeds/src/components/AddFromLinkDialog.vue` (debounced `POST /check`, refusal and sign-in-hint texts, editable suggested name, access-token hint, **Add**) per contracts/ui-and-events.md § Dialog behaviour (depends on T059)
- [X] T061 [US1] Create `apps/files_feeds/src/newMenu/addFromLink.ts` (`addNewFileMenuEntry()`, `enabled()` = create permission, `!isPublicShare()`, capability `addFromLink`) and register it in `apps/files_feeds/src/init.ts` (depends on T060)
- [X] T062 [P] [US1] Create `apps/files_feeds/src/components/DownloadProgress.vue` and `apps/files_feeds/src/headers/downloadsHeader.ts` (file list header polling `GET …/links` while a download is active, emitting `files:node:created` on completion) and register the header in `apps/files_feeds/src/init.ts`
- [X] T063 [US1] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh` (generates `apps/files_feeds/openapi.json` with its `.license` file), `npm run build`, the PHPUnit, Vitest and Playwright suites, then validate quickstart.md scenario 1 on a live instance

**Checkpoint**: User Story 1 is fully functional and testable independently

---

## Phase 4: User Story 2 - Keep a file up to date with a scheduled feed (Priority: P2)

**Goal**: A feed created from the dialog runs at once and then on its schedule, replaces its file in place with versions, pauses after five failures, and follows its file and folder

**Independent Test**: quickstart.md scenario 2 — hourly feed: first run creates the file, a changed source replaces it in place (same file id, old content as version), an unchanged source leaves it untouched; unsupported locations are refused by the server

### Tests for User Story 2

- [X] T064 [P] [US2] `FeedMapperTest` (`#[Group('DB')]`) in `apps/files_feeds/tests/Db/FeedMapperTest.php`: atomic claim/release of `running_run_id`, stale-claim clearing, due selection, find by folder and by file
- [X] T065 [P] [US2] `ScheduleServiceTest` in `apps/files_feeds/tests/Service/ScheduleServiceTest.php`: hourly/daily/weekly next run in the stored time zone incl. DST, never before last scheduled + admin minimum interval read at computation, `NULL` while paused
- [X] T066 [P] [US2] `FolderSupportTest` in `apps/files_feeds/tests/Service/FolderSupportTest.php`: home storage and shared-from-home allowed; Team folder, external storage, federated share, end-to-end encrypted folder or parent, unknown storage class refused (research.md R7)
- [X] T067 [P] [US2] `RunGateTest` in `apps/files_feeds/tests/Service/RunGateTest.php`: check order from research.md § R9, dropped vs. pausing outcomes, no network call before the gate passes
- [X] T068 [P] [US2] `FeedServiceTest` (create/list/get) in `apps/files_feeds/tests/Service/FeedServiceTest.php`: every rule in `data-model.md` § Feed "Validation", credentials encrypted, first run queued, serialisation never contains secrets
- [X] T069 [P] [US2] Extend `apps/files_feeds/tests/Service/RunServiceTest.php` for feed runs: snapshot of the feed at start, first run creates with a non-conflicting name and stores the id, changed hash replaces by id, equal hash touches nothing, error answers leave the file, file no longer in the folder fails, failure counter and pause at five, budget skip not counted
- [X] T070 [P] [US2] Extend `apps/files_feeds/tests/Service/FileWriterTest.php`: replace in place keeps the file id, target resolved by id only and must be inside the feed's folder, a same-named foreign file is never written, missing update permission → `no_permission`
- [X] T071 [P] [US2] `SchedulerJobTest` and `RunFeedJobTest` in `apps/files_feeds/tests/BackgroundJob/`: due feeds queued once, `next_run_at` advanced, nothing while a switch is off, workers re-added, runs of one feed sequential in id order, failed claim reschedules, different feeds independent
- [X] T072 [P] [US2] `NodeDeletedListenerTest`, `NodeRenamedListenerTest` in `apps/files_feeds/tests/Listener/` and `CleanupJobTest` in `apps/files_feeds/tests/BackgroundJob/CleanupJobTest.php`: delete/move-out deletes the feed, rename inside the folder updates the name, folder rename keeps the feed, retention of runs (30 days) and usage (7 days), feeds of vanished folders removed
- [X] T073 [P] [US2] `FeedControllerTest` (list/create/show) in `apps/files_feeds/tests/Controller/FeedControllerTest.php`: switches then membership first, identical `404` for non-members and for a feed of another folder, `403 unsupported_location` only for members, response shape per contracts/ocs-api.md § `Feed`
- [X] T074 [P] [US2] Vitest specs `apps/files_feeds/src/components/ScheduleInput.spec.ts` (hourly absent when the minimum interval is above one hour) and `apps/files_feeds/src/views/FeedsSidebarTab.spec.ts` (all listed columns rendered, tab disabled without create permission and on public shares)
- [X] T075 [P] [US2] Playwright spec `tests/playwright/e2e/files_feeds/feeds-tab.spec.ts`: create a feed from the dialog, first run, changed source keeps file id and adds a version, unchanged run, feed listed in the tab

### Implementation for User Story 2

- [X] T076 [P] [US2] Create `apps/files_feeds/lib/Db/Feed.php` and `apps/files_feeds/lib/Db/FeedMapper.php` with constants for the enums in `data-model.md` → `Feed.schedule_type`, `Feed.auth_type`, `Feed.pause_reason`, `Feed.last_run_outcome`; finders by folder, by file and due (`Feed.paused`, `Feed.next_run_at`); atomic claim/release on `Feed.running_run_id` and `Feed.running_since`
- [X] T077 [P] [US2] Implement `apps/files_feeds/lib/Service/ScheduleService.php` computing `data-model.md` → `Feed.next_run_at` from `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.timezone` and `Feed.last_scheduled_at` with the admin minimum interval (research.md R8)
- [X] T078 [P] [US2] Implement `apps/files_feeds/lib/Service/FolderSupport.php` `supportsFeeds(Folder): bool` as an allow-rule (research.md R7)
- [X] T079 [US2] Implement `apps/files_feeds/lib/Service/RunGate.php` with the check order of research.md § R9 (switches, paused, folder present, creator enabled, creator member via `FolderAccess`, `FolderSupport`), returning proceed / drop / pause with a `data-model.md` → `Feed.pause_reason` value (depends on T076, T078)
- [X] T080 [US2] Implement `create()`, `listForFolder()`, `get()` and the `Feed` serialisation in `apps/files_feeds/lib/Service/FeedService.php`: validation per `data-model.md` § Feed "Validation" for `Feed.display_name`, `Feed.url`, `Feed.file_name`, `Feed.schedule_type`, `Feed.schedule_time`, `Feed.schedule_weekday`, `Feed.timezone`, `Feed.auth_type`; `Feed.auth_data` `ICrypto`-encrypted and reported only as `hasCredentials`; set `Feed.folder_id`, `Feed.creator_uid`, `Feed.last_editor_uid`, `Feed.created_at`, `Feed.updated_at`; queue the `first` run and worker; audit `files_feeds.feed.created` (depends on T076–T078)
- [X] T081 [US2] Add replace-in-place to `apps/files_feeds/lib/Service/FileWriter.php`: resolve `data-model.md` → `Feed.file_id` in the creator's folder, require its parent to be `Feed.folder_id`, `putContent()` from the temp stream (research.md R5, plan.md design note 6)
- [X] T082 [US2] Implement the feed path in `apps/files_feeds/lib/Service/RunService.php`: snapshot, `RunGate` immediately before the first request, fetch with the feed's credentials and site, compare with `data-model.md` → `Feed.content_hash`, create or replace, update `Feed.file_id`, `Feed.file_name`, `Feed.last_run_at`, `Feed.last_run_outcome`, `Feed.last_run_reason`, `Feed.last_run_size`, `Feed.failure_count`; pause with `failures` at five; audit `files_feeds.run.finished` (depends on T079–T081)
- [X] T083 [US2] Implement `apps/files_feeds/lib/BackgroundJob/RunFeedJob.php` (`QueuedJob`, argument feed id, parallel allowed): claim, process queued runs oldest first, release, reschedule in one minute when the claim fails (research.md R8, plan.md design note 9; depends on T082)
- [X] T084 [US2] Implement `apps/files_feeds/lib/BackgroundJob/SchedulerJob.php` (`TimedJob`, 5 minutes, time-sensitive) per research.md § R8 and register it in `apps/files_feeds/appinfo/info.xml` (depends on T077, T083)
- [X] T085 [US2] Add subjects `run_failed` and `feed_paused` (`failures`, to creator and folder owner) to `apps/files_feeds/lib/Notification/Notifier.php` and send them from `apps/files_feeds/lib/Service/RunService.php`
- [X] T086 [P] [US2] Implement `apps/files_feeds/lib/Listener/NodeDeletedListener.php` (`BeforeNodeDeletedEvent`) and `apps/files_feeds/lib/Listener/NodeRenamedListener.php` (`NodeRenamedEvent`) per research.md § R9, auditing `files_feeds.feed.deleted` with cause, and register both in `apps/files_feeds/lib/AppInfo/Application.php`
- [X] T087 [P] [US2] Implement `apps/files_feeds/lib/BackgroundJob/CleanupJob.php` (daily) per research.md § R9 and register it in `apps/files_feeds/appinfo/info.xml`
- [X] T088 [US2] Implement `GET`/`POST /folders/{folderId}/feeds` and `GET /folders/{folderId}/feeds/{feedId}` in `apps/files_feeds/lib/Controller/FeedController.php`: both switch assertions, `FolderAccess`, feed-belongs-to-folder, then validation; list returns `feedsSupported` and `canUpdateFiles` (contracts/ocs-api.md rules 1–6; depends on T080)
- [X] T089 [US2] Return real `feedsSupported` and `canUpdateFiles` from `apps/files_feeds/lib/Controller/CheckController.php` using `FolderSupport` and the caller's update permission
- [X] T090 [P] [US2] Create `apps/files_feeds/src/components/ScheduleInput.vue` (*Every hour*, *Every day at*, *Every week on*; hourly hidden when capability `minFeedInterval` is above one hour; browser time zone)
- [X] T091 [US2] Extend `apps/files_feeds/src/components/AddFromLinkDialog.vue` with **Keep this up to date** (only when `feedsSupported` and capability `feeds`), display name, schedule, `canUpdateFiles` note and the **Create feed** button (depends on T090)
- [X] T092 [US2] Create `apps/files_feeds/src/sidebar/feedsTab.ts` (`registerSidebarTab()`, folders with create permission, not on public shares, both capabilities on), `apps/files_feeds/src/views/FeedsSidebarTab.vue` and `apps/files_feeds/src/components/FeedListItem.vue` showing every item of FR-021 except the trigger URL, and register the tab in `apps/files_feeds/src/init.ts`
- [X] T093 [US2] Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `npm run build` and all suites, then validate quickstart.md scenario 2 on a live instance

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - A team looks after its folder's feeds (Priority: P3)

**Goal**: Every folder member can run, pause, resume, edit and delete every feed; saved sign-in details stay write-only and bound to their site

**Independent Test**: quickstart.md scenario 3 — B edits the path of A's feed without entering sign-in details and runs it successfully; B never receives the saved details; a change of site demands new details or *None*; non-members get the same `404` as for nothing

### Tests for User Story 3

- [X] T094 [P] [US3] Extend `apps/files_feeds/tests/Service/FeedServiceTest.php`: same-site edit keeps credentials, other host/port/scheme without credentials → `credentials_required` and nothing saved, `authType: none` clears them, editor recorded, rename conflict → `name_conflict` with the other file untouched, pause/resume state per `data-model.md` § Feed "State", resume refused in an unsupported folder, run-now charged to the caller, `paused` and `already_queued` refusals, delete removes queued runs and keeps the file
- [X] T095 [P] [US3] Extend `apps/files_feeds/tests/Controller/FeedControllerTest.php` for `PUT`, `DELETE`, `run`, `pause`, `resume`: every route answers the identical empty `404` to a read-only recipient, a stranger and for a feed of another folder, before any validation error can be produced; no response contains credential values
- [X] T096 [P] [US3] Vitest spec `apps/files_feeds/src/components/FeedEditDialog.spec.ts`: "Saved — leave empty to keep" placeholders, sign-in section mandatory after a change of site, omitted fields are not sent

### Implementation for User Story 3

- [X] T097 [US3] Implement `update()` in `apps/files_feeds/lib/Service/FeedService.php`: validation as for create, credential rule with `Site` (research.md R3) on `data-model.md` → `Feed.url`, `Feed.auth_type`, `Feed.auth_data`; set `Feed.last_editor_uid` and `Feed.updated_at`; recompute `Feed.next_run_at`; audit `files_feeds.feed.updated` with changed field names and "sign-in changed" only
- [X] T098 [US3] Add a rename of the feed's own file to `apps/files_feeds/lib/Service/FileWriter.php` (`Node::move()` inside the folder only after checking the target name is free) and use it from `FeedService::update()` in `apps/files_feeds/lib/Service/FeedService.php` when `data-model.md` → `Feed.file_name` changes (plan.md design note 6)
- [X] T099 [US3] Implement `delete()`, `pause()` (reason `manual`), `resume()` and `runNow()` in `apps/files_feeds/lib/Service/FeedService.php`: transitions per `data-model.md` § Feed "State" on `Feed.paused`, `Feed.pause_reason`, `Feed.failure_count`, `Feed.next_run_at`; `runNow()` queues a `manual` run with `Run.charged_uid` and `Run.started_by` = the caller, respecting the queue rules of `data-model.md` § Run "Rules"; audit `files_feeds.feed.deleted|paused|resumed`
- [X] T100 [US3] Handle `manual` runs in `apps/files_feeds/lib/Service/RunService.php`: `FolderAccess` for the pressing member in addition to the gate, budget charged to that member, `run_failed` notification also to them
- [X] T101 [US3] Add `PUT`, `DELETE`, `POST …/run`, `POST …/pause` and `POST …/resume` to `apps/files_feeds/lib/Controller/FeedController.php` with the status codes of contracts/ocs-api.md § Feeds and the same check order as T088 (depends on T097–T099)
- [X] T102 [P] [US3] Create `apps/files_feeds/src/components/FeedEditDialog.vue` reusing `SignInFields.vue` and `ScheduleInput.vue` (contracts/ui-and-events.md § Feeds tab, edit form)
- [X] T103 [US3] Add **Run now**, **Pause**/**Resume**, **Edit** and **Delete** (with confirmation) to `apps/files_feeds/src/components/FeedListItem.vue` and the matching calls to `apps/files_feeds/src/services/api.ts` (depends on T102)
- [X] T104 [US3] Run `build/openapi-checker.sh`, `npm run build` and all suites, then validate quickstart.md scenario 3 on a live instance (inspect the fixture's log for `Authorization` headers)

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - A build system triggers a feed (Priority: P4)

**Goal**: *When triggered* feeds have an unguessable trigger URL that queues a run without a Nextcloud account, optionally with a per-run address and file name and a signature

**Independent Test**: quickstart.md scenario 4 — `curl -X POST <url>` queues a run; a per-run address on the same site is fetched; wrong token, wrong signature, other-site address and bad names are rejected; all "not found" answers are identical

### Tests for User Story 4

- [X] T105 [P] [US4] `TriggerControllerTest` in `apps/files_feeds/tests/Controller/TriggerControllerTest.php`: status, headers and body identical for unknown token, paused feed, non-trigger feed and each switch off; brute-force attempt registered on every `404`; `202`, `403`, `400`, `413`, `429` bodies per contracts/trigger-endpoint.md § Responses
- [X] T106 [P] [US4] `TriggerServiceTest` in `apps/files_feeds/tests/Service/TriggerServiceTest.php`: check order of contracts/trigger-endpoint.md § Guarantees, lookup by hash, 30 per minute per feed counted atomically, 16 KiB limit, HMAC of the raw body incl. empty body with `hash_equals`, unknown keys, other-site or unreachable `url`, non-plain `filename`, identical queued call not duplicated, 20 queued runs cap, audit entries without the token
- [X] T107 [P] [US4] Extend `apps/files_feeds/tests/Service/FeedServiceTest.php` (token exists exactly for trigger feeds, hash and encrypted copy replaced together on regenerate, `triggerUrl` only for trigger feeds, signing secret write-only with `""` removing it) and `apps/files_feeds/tests/Service/RunServiceTest.php` (per-run address fetched once with the saved address unchanged, credentials only on the saved site, per-run name renames the feed's file or fails with `name_conflict` leaving the other file untouched)
- [X] T108 [P] [US4] Extend Vitest specs `apps/files_feeds/src/components/ScheduleInput.spec.ts` (*When triggered* with signing secret field) and `apps/files_feeds/src/views/FeedsSidebarTab.spec.ts` (trigger URL with copy button, regenerate with confirmation)

### Implementation for User Story 4

- [X] T109 [US4] Add trigger token handling to `apps/files_feeds/lib/Service/FeedService.php`: 48 alphanumeric characters from `ISecureRandom`, stored as `data-model.md` → `Feed.trigger_token_hash` and `Feed.trigger_token` (`ICrypto`), created/removed with `Feed.schedule_type` `trigger`, `regenerateToken()` replacing both in one update with audit `files_feeds.feed.token_regenerated`, `triggerUrl` in the serialisation, and `Feed.signing_secret` (`ICrypto`, reported only as `hasSigningSecret`)
- [X] T110 [US4] Add `findByTriggerTokenHash()` and the atomic per-feed rate counter on `data-model.md` → `Feed.trigger_window_start` and `Feed.trigger_window_count` to `apps/files_feeds/lib/Db/FeedMapper.php`
- [X] T111 [US4] Implement `apps/files_feeds/lib/Service/TriggerService.php`: one code path for every "not found" case, then rate, size, signature, body, same-`Site` and `AddressGuard` for `url`, `FileNameService` for `filename`; queue a `trigger` run with `data-model.md` → `Run.started_by` (caller address), `Run.url` (encrypted) and `Run.file_name`, honouring the queue rules of `data-model.md` § Run "Rules"; audit `files_feeds.trigger.rejected` (research.md R10, plan.md design note 11; depends on T109, T110)
- [X] T112 [US4] Implement `apps/files_feeds/lib/Controller/TriggerController.php` `POST /apps/files_feeds/trigger/{token}` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_feeds_trigger')]`, `#[AnonRateLimit]`, the token parameter marked `#[\SensitiveParameter]`, and add `apps/files_feeds/appinfo/routes.php` only if the route cannot be expressed with an attribute (depends on T111)
- [X] T113 [US4] Handle `trigger` runs in `apps/files_feeds/lib/Service/RunService.php`: decrypt the per-run address, re-check same site and `AddressGuard` at run time, rename through `FileWriter` when a per-run name is set, charge the creator, clear `data-model.md` → `Run.started_by` after the audit entry is written
- [X] T114 [US4] Add `POST /folders/{folderId}/feeds/{feedId}/trigger-token` to `apps/files_feeds/lib/Controller/FeedController.php` (`400 not_a_trigger_feed`, same check order as T088)
- [X] T115 [P] [US4] Add *When triggered* and the optional signing secret to `apps/files_feeds/src/components/ScheduleInput.vue`, `apps/files_feeds/src/components/AddFromLinkDialog.vue` and `apps/files_feeds/src/components/FeedEditDialog.vue`
- [X] T116 [US4] Show the trigger URL with a copy button and **Regenerate trigger URL** (with confirmation) in `apps/files_feeds/src/components/FeedListItem.vue`
- [X] T117 [US4] Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `npm run build` and all suites, then validate quickstart.md scenario 4 on a live instance (compare complete `404` responses byte for byte)

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Admins stay in control, including internal systems (Priority: P5)

**Goal**: An admin page for the two switches, the internal hosts list, maximum file size, daily budget and minimum interval, each change audited and enforced on the server everywhere

**Independent Test**: quickstart.md scenario 5 — an internal address is refused with an empty list and accepted once its host name is listed while other internal addresses stay refused; a small budget stops a download; switching off answers `404` everywhere and keeps the feeds

### Tests for User Story 5

- [X] T118 [P] [US5] Extend `apps/files_feeds/tests/Service/SettingsServiceTest.php` for `update()`: bounds per research.md § R14, hosts entries normalised and IP literals, schemes, ports, paths and bare `*` refused, one audit entry per changed key with old and new value, unchanged keys not audited
- [X] T119 [P] [US5] `SettingsControllerTest` in `apps/files_feeds/tests/Controller/SettingsControllerTest.php`: admin only, password confirmation on `PUT`, `400 invalid_value` with `data.field`, full object returned (contracts/ocs-api.md § Admin settings)
- [X] T120 [P] [US5] Switch and list enforcement cases: in `apps/files_feeds/tests/BackgroundJob/SchedulerJobTest.php` (raised minimum interval delays a due hourly feed; nothing queued while off), `apps/files_feeds/tests/Service/RunGateTest.php` (queued run dropped while off, feed kept) and `apps/files_feeds/tests/Net/FetcherTest.php` (host removed from the list between runs, redirect from a listed host to an unlisted private host)
- [X] T121 [P] [US5] Vitest spec `apps/files_feeds/src/views/AdminSettings.spec.ts` (units and bounds, hosts list editing, internal-host warning text) and Playwright spec `tests/playwright/e2e/files_feeds/admin-settings.spec.ts` (switch off removes the New-menu entry and the tab; settings persist)

### Implementation for User Story 5

- [X] T122 [US5] Implement `update(array $changes)` in `apps/files_feeds/lib/Service/SettingsService.php` with the validation of research.md § R14 and audit `files_feeds.settings.updated` per changed key
- [X] T123 [US5] Implement `apps/files_feeds/lib/Controller/SettingsController.php` `GET`/`PUT /settings` (admin only, `#[PasswordConfirmationRequired]` on write) (depends on T122)
- [X] T124 [P] [US5] Implement `apps/files_feeds/lib/Settings/AdminSettings.php` (section `server`) with `apps/files_feeds/templates/settings-admin.php`, and register it in `apps/files_feeds/appinfo/info.xml`
- [X] T125 [US5] Add entry `settings-admin` for module `files_feeds` to `vite.config.ts`, create `apps/files_feeds/src/main-settings-admin.ts` and `apps/files_feeds/src/views/AdminSettings.vue` with the note on what listing an internal host means and the temporary-directory note (spec.md Assumptions, research.md R4) (depends on T123)
- [X] T126 [US5] Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `npm run build` and all suites, then validate quickstart.md scenario 5 on a live instance (including a listed name pointing at `127.0.0.1` and two simultaneous downloads against the budget)

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P6)

**Goal**: A feed pauses and tells the folder's members when its creator loses access or their account; any member can resume it and thereby takes it over

**Independent Test**: quickstart.md scenario 6 — remove B's share: B's feed is paused at once, does not run and members are notified; A resumes and is shown as the person who set it up

### Tests for User Story 6

- [X] T127 [P] [US6] `MemberResolverTest` in `apps/files_feeds/tests/Service/MemberResolverTest.php` (owner plus recipients that pass `FolderAccess`; read-only recipients and link shares excluded) and `CreatorAccessVerifierTest` in `apps/files_feeds/tests/Service/CreatorAccessVerifierTest.php` (only that user's feeds re-checked, pause with `creator_access`, members notified once, creator never changed, already paused feeds untouched)
- [X] T128 [P] [US6] Listener tests in `apps/files_feeds/tests/Listener/` for `ShareChangedListener` (share deleted, permission-update hook), `GroupMembershipListener`, `UserChangedListener` (only feature `enabled`) and `UserDeletedListener`: each calls the verifier for the affected user(s) and nothing else
- [X] T129 [P] [US6] Extend `apps/files_feeds/tests/Service/RunServiceTest.php` (gate result `creator_access`/`unsupported_location` → nothing fetched, feed paused, members notified, failure counter unchanged) and `apps/files_feeds/tests/Service/FeedServiceTest.php` (resume from `creator_access` makes the caller the creator; from other reasons it does not; paused feeds refuse schedule, run-now and trigger)

### Implementation for User Story 6

- [X] T130 [P] [US6] Implement `apps/files_feeds/lib/Service/MemberResolver.php`: current folder members and file-access recipients from `IShareManager::getAccessList()` plus the owner, members filtered through `FolderAccess` (research.md R13)
- [X] T131 [US6] Implement `apps/files_feeds/lib/Service/CreatorAccessVerifier.php` `verifyFeedsOf(string $uid)`: re-run the member and account check for feeds with that `data-model.md` → `Feed.creator_uid`, pause with `Feed.pause_reason` `creator_access`, clear `Feed.next_run_at`, notify members, audit `files_feeds.feed.paused` with cause; never reassign (FR-040; depends on T130)
- [X] T132 [US6] Add `feed_paused` texts for `creator_access` and `unsupported_location` to `apps/files_feeds/lib/Notification/Notifier.php` (contracts/ui-and-events.md § Notifications) and send them to `MemberResolver` members from `apps/files_feeds/lib/Service/RunService.php` when `RunGate` pauses a feed
- [X] T133 [P] [US6] Implement `apps/files_feeds/lib/Listener/ShareChangedListener.php` (`ShareDeletedEvent` and the `OCP\Share::post_update_permissions` hook), `apps/files_feeds/lib/Listener/GroupMembershipListener.php` (`UserRemovedEvent`), `apps/files_feeds/lib/Listener/UserChangedListener.php` and `apps/files_feeds/lib/Listener/UserDeletedListener.php`, all delegating to `CreatorAccessVerifier`, and register them in `apps/files_feeds/lib/AppInfo/Application.php` (research.md R9; depends on T131)
- [X] T134 [US6] Implement takeover in `FeedService::resume()` in `apps/files_feeds/lib/Service/FeedService.php`: set `data-model.md` → `Feed.creator_uid` to the resuming member only when `Feed.pause_reason` is `creator_access`; audit `files_feeds.feed.resumed` with the new creator
- [X] T135 [US6] Show the pause reason and the **Resume and take over** label in `apps/files_feeds/src/components/FeedListItem.vue`, with a Vitest case in `apps/files_feeds/src/views/FeedsSidebarTab.spec.ts`
- [X] T136 [US6] Run `build/autoloaderchecker.sh`, `npm run build` and all suites, then validate quickstart.md scenario 6 on a live instance (direct share removal, group removal, share expiry, `occ user:disable`)

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - Everything is visible afterwards (Priority: P7)

**Goal**: Folder members see links and feed changes in Activity; the audit log holds every feed change, run, rejected trigger call and settings change; no secret appears anywhere

**Independent Test**: quickstart.md scenario 7 — create, edit, run, pause, resume, delete and trigger a feed; each step is in the folder's Activity and in `data/audit.log`; a `grep` for the query value, password, signing secret and trigger token finds nothing

### Tests for User Story 7

- [X] T137 [P] [US7] `ProviderTest` and `PublisherTest` in `apps/files_feeds/tests/Activity/`: every subject of contracts/ui-and-events.md § Activity parsed with rich parameters, management events only to folder members, `file_updated` to everyone with access, automatic pauses without actor, foreign events rejected
- [X] T138 [P] [US7] `AuditCoverageTest` in `apps/files_feeds/tests/Service/AuditCoverageTest.php`: each operation of contracts/ui-and-events.md § Audit log is emitted with the listed parameters by the service action that causes it (create, update, delete incl. causes, pause incl. causes, resume, regenerate, run finished per start kind, trigger rejected per cause, link added, settings updated)
- [X] T139 [P] [US7] `SecretLeakTest` in `apps/files_feeds/tests/Service/SecretLeakTest.php`: with marker values for password, token, signing secret, trigger token and a query value, no audit parameter, activity parameter, notification parameter, API response or user-facing exception contains a marker (FR-043)

### Implementation for User Story 7

- [X] T140 [P] [US7] Implement `apps/files_feeds/lib/Activity/Provider.php`, `apps/files_feeds/lib/Activity/Setting.php` and `apps/files_feeds/lib/Activity/Filter.php` (type `files_feeds`, one setting, one filter) and register them in `apps/files_feeds/appinfo/info.xml`
- [X] T141 [P] [US7] Implement `apps/files_feeds/lib/Activity/Publisher.php`: publishes through `OCP\Activity\IManager` to `MemberResolver` recipients and accepts addresses only as `UrlRedactor` output (research.md R13, plan.md design note 12)
- [X] T142 [US7] Publish `link_added` from `apps/files_feeds/lib/Service/LinkService.php` and `file_updated` (feed name and creator) from `apps/files_feeds/lib/Service/RunService.php` (depends on T141)
- [X] T143 [US7] Publish `feed_created`, `feed_updated`, `feed_deleted`, `feed_paused`, `feed_resumed` from `apps/files_feeds/lib/Service/FeedService.php`, and the automatic pause/delete variants from `apps/files_feeds/lib/Service/CreatorAccessVerifier.php`, `apps/files_feeds/lib/Service/RunService.php` and `apps/files_feeds/lib/Listener/NodeDeletedListener.php` (depends on T141)
- [X] T144 [US7] Close every gap found by T138 and T139 in `apps/files_feeds/lib/Service/AuditService.php` and its callers so that all operations and parameters of contracts/ui-and-events.md § Audit log are present and redacted
- [X] T145 [US7] Run `build/autoloaderchecker.sh` and all suites, then validate quickstart.md scenario 7 on a live instance with `activity`, `notifications` and `admin_audit` enabled

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Usage statistics (FR-045), concurrency and limit validation, repository gates, delivery

- [X] T146 [P] `StatisticsServiceTest` in `apps/files_feeds/tests/Service/StatisticsServiceTest.php` (links added, feeds by schedule type, runs per day, median run size, share of unchanged runs, re-upload rate) and `LargeUploadListenerTest` in `apps/files_feeds/tests/Listener/LargeUploadListenerTest.php` (counts only above 50 MB, only when usage statistics are opted in, re-upload within 48 h)
- [X] T147 [P] Implement `apps/files_feeds/lib/Service/StatisticsService.php` and `apps/files_feeds/lib/Listener/LargeUploadListener.php` with the two daily counters declared in `apps/files_feeds/lib/ConfigLexicon.php`, and register the listener in `apps/files_feeds/lib/AppInfo/Application.php` (research.md R15)
- [X] T148 Implement `apps/files_feeds/lib/Command/Stats.php` (`occ files_feeds:stats --output=json`) and register it in `apps/files_feeds/appinfo/info.xml` (depends on T147)
- [X] T149 [P] Regenerate and commit generated artefacts: `apps/files_feeds/composer/` via `build/autoloaderchecker.sh`, `apps/files_feeds/openapi.json` and the aggregate `openapi.json` via `build/openapi-checker.sh`, `dist/` via `npm run build`; a second run must leave `git status` clean
- [X] T150 [P] Verify every new file under `apps/files_feeds/` and `tests/playwright/e2e/files_feeds/` carries the SPDX header (or a `.license` sidecar), and remove dead code, process comments and unrelated changes (`AGENTS.md`)
- [X] T151 Run the full gate from quickstart.md § "Build and automated checks" (`cs:check`, `psalm`, PHPUnit on sqlite and pgsql for `apps/files_feeds/tests`, `npm run lint`, Vitest, Playwright) and fix findings
- [X] T152 Validate quickstart.md scenario 8 (stall, forced `gzip`, slow download beside other feeds, overlapping run-now/trigger/schedule) and re-run scenarios 1–7 end to end on a live instance with several `php cron.php` workers
- [ ] T153 Contributor gate: manual review of `apps/files_feeds/lib/Net/AddressGuard.php`, `apps/files_feeds/lib/Net/Fetcher.php`, `apps/files_feeds/lib/Service/FolderAccess.php` and `apps/files_feeds/lib/Controller/TriggerController.php` against plan.md design notes 1–13 and quickstart.md scenarios 3–6 (plan.md gate G8)
- [ ] T154 Prepare the five pull requests of plan.md § Delivery from the phase boundaries (see Implementation Strategy), each with AI-assistance disclosure, live test steps from `specs/001-folder-feeds/quickstart.md`, Conventional Commits with scope `files_feeds`, an `Assisted-by` trailer and no agent-added `Signed-off-by`; the contributor opens them

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 is a gate for starting implementation, not for the skeleton tasks
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational; see below for dependencies between stories
- **Polish (Phase 10)**: T146–T148 need Phases 3 and 4; the remaining tasks need all desired stories

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1) ─────────────────────────────┐
                      ├─► US5 (P5)  admin page                  │
                      └─► US2 (P2) ─┬─► US3 (P3) ─┐             ├─► US7 (P7) ─► Polish
                                    ├─► US4 (P4)  ├─► US6 (P6) ─┘
                                    └─────────────┘
```

- **US1 (P1)**: Foundational only. MVP
- **US2 (P2)**: Foundational. Reuses `AddFromLinkDialog.vue`, `RunService.php`, `Notifier.php` and `CheckController.php` created in US1 (same files, so US1 goes first); no behaviour of US1 is required
- **US3 (P3)**: US2 (feeds exist)
- **US4 (P4)**: US2; T115 edits `FeedEditDialog.vue` from US3 and T113 reuses the rename from T098, so US3 goes first
- **US5 (P5)**: Foundational only for the admin page (the settings are already enforced by Phase 2 services with their defaults); T120 needs US2. It may be pulled forward directly after US1, as plan.md's PR 1 does
- **US6 (P6)**: US2 and `FeedService::resume()` from US3
- **US7 (P7)**: All stories whose actions it publishes; `MemberResolver` from US6

### Within Each User Story

- Test tasks first; they must fail before the implementation they cover exists
- Entities and mappers → services → jobs and listeners → controllers → front end
- The last task of each phase regenerates autoloader/OpenAPI/`dist/`, runs the suites and validates the story on a live instance

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: all tests T008–T018; then T022, T023, T025–T027, T029–T031, T034–T036, T038, T039, T042
- Per story: all test tasks marked [P]; implementation tasks marked [P] touch files nobody else in the phase is editing
- Tasks on `FeedService.php`, `RunService.php`, `FeedController.php`, `Notifier.php`, `FeedListItem.vue`, `Application.php` and `info.xml` are never [P] against each other
- After Phase 2, US1 and the admin page of US5 can be built by different people; after US2, US3 back end and US4 back end (T109–T112) can proceed side by side if merges on `FeedService.php` are coordinated

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "CheckControllerTest in apps/files_feeds/tests/Controller/CheckControllerTest.php"
Task: "LinkControllerTest in apps/files_feeds/tests/Controller/LinkControllerTest.php"
Task: "LinkServiceTest in apps/files_feeds/tests/Service/LinkServiceTest.php"
Task: "RunServiceTest (link path) in apps/files_feeds/tests/Service/RunServiceTest.php"
Task: "DownloadLinkJobTest in apps/files_feeds/tests/BackgroundJob/DownloadLinkJobTest.php"
Task: "NotifierTest in apps/files_feeds/tests/Notification/NotifierTest.php"

# Launch independent implementation files together:
Task: "Notifier in apps/files_feeds/lib/Notification/Notifier.php"
Task: "CheckController in apps/files_feeds/lib/Controller/CheckController.php"
Task: "BackgroundJobMode in apps/files_feeds/lib/SetupChecks/BackgroundJobMode.php"
Task: "SignInFields.vue in apps/files_feeds/src/components/SignInFields.vue"
Task: "DownloadProgress.vue and downloadsHeader.ts in apps/files_feeds/src/"
```

## Parallel Example: User Story 2

```bash
# Launch the independent building blocks together:
Task: "Feed and FeedMapper in apps/files_feeds/lib/Db/"
Task: "ScheduleService in apps/files_feeds/lib/Service/ScheduleService.php"
Task: "FolderSupport in apps/files_feeds/lib/Service/FolderSupport.php"
Task: "ScheduleInput.vue in apps/files_feeds/src/components/ScheduleInput.vue"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 agreed before code is written)
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 on a live instance
5. Pull US5 (Phase 7 without T120) forward to complete plan.md's PR 1

### Incremental Delivery (maps to plan.md § Delivery)

| PR | Phases | Tasks |
|---|---|---|
| 1 | Setup, Foundational, US1, US5 | T001–T063, T118–T126 (T120 with PR 2) |
| 2 | US2, US3 | T064–T104 |
| 3 | US4 | T105–T117 |
| 4 | US6 | T127–T136 |
| 5 | US7, Polish | T137–T154 |

Each PR leaves the instance in a working state and is validated with its quickstart scenarios. Every PR here is still large; if PR 1 or PR 2 approaches several thousand changed lines, split at the phase boundary (Foundational / US1 / US5, US2 / US3) and tell the contributor before opening it.

### Parallel Team Strategy

1. Team completes Setup + Foundational together (the `Net/` services and the `Service/` gates are independent files)
2. Then: Developer A — US1; Developer B — US5 admin page; afterwards A — US2, B — front end of US2
3. After US2: A — US3, B — US4 back end; then US6, US7

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- plan.md "Design notes that tasks must preserve" (1–13) are binding for every task that touches the named class; the cited note numbers are the acceptance criteria a reviewer will check
- Access checks come first in every controller method and before every run; a restriction hidden in the UI is always also enforced on the server
- After adding any PHP class run `build/autoloaderchecker.sh`; every new file needs the SPDX header (AGPL-3.0-or-later)
- No new Composer or npm dependencies (plan.md Technical Context)
- Commit after each task or logical group: Conventional Commits, scope `files_feeds`, `Assisted-by` trailer, no agent-added `Signed-off-by`
- Stop at any checkpoint to validate the story independently; the contributor tests on a live instance in addition to any agent-run validation
