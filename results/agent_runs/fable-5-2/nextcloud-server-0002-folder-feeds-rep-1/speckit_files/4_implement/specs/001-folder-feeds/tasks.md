---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-folder-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but the repository rules in `AGENTS.md` (the plan's gates) require tests for every logic change and validation on a live instance. Backend and frontend unit tests are therefore part of the task that adds the logic; end-to-end and live validation are separate tasks at the end of each story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `apps/files/lib/…` (namespace `OCA\Files\…`), tests in `apps/files/tests/…` mirroring the class path
- Core: `lib/private/…`, tests in `tests/lib/…`
- Frontend: `apps/files/src/…`, Vitest specs next to the file they cover (`*.spec.ts`)
- End-to-end: `tests/playwright/e2e/files/…`
- Design documents: `specs/001-folder-feeds/…` — cited below as `research.md R<n>`, `contracts/…`, `quickstart.md`, and `data-model.md` followed by `Entity.field` (entities: `Feed`, `Run`, `One-off link`, `Daily transfer usage`, `Feature settings`)

## Rules for every task

These come from `AGENTS.md` and the plan's gates and are not repeated in the tasks.

- Every new file starts with the SPDX header (`AGPL-3.0-or-later`, current year, "Nextcloud GmbH and Nextcloud contributors").
- A task that adds logic is done only when its tests exist, would fail without the logic, and pass: `NOCOVERAGE=0 ./autotest.sh sqlite <test path>` for PHP, `npm run test -- <path>` for TypeScript/Vue.
- Access checks run on the server before the operation they guard. The folder of a feed is always read from the stored feed, never from the request.
- No secret (sign-in value, signing secret, trigger URL secret) and no query part of an address may reach a response, log, exception message, Activity, notification or audit entry. Addresses reach those places only through `SourceAddress::forDisplay()`; failure reasons only as `FailureCategory` values.
- Reuse the helpers named in plan.md (Constitution Check, "Reuse existing helpers"); do not re-implement them.
- Commits follow Conventional Commits with scope `files` (or `core` for T003) and the `Assisted-by` trailer; the agent never adds `Signed-off-by`.
- **Before starting**: plan.md asks for a discussion ticket and delivery in the seven pull-request slices of research.md R16. The contributor opens the ticket; the agent does not. The slices map to phases as shown under *Implementation Strategy*.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working baseline and a live instance to validate against

- [X] T001 Prepare the development instance described under *Prerequisites* in specs/001-folder-feeds/quickstart.md (cron mode, the listed apps, accounts `admin`/`jakob`/`priya`/`guest1`, folder `Project` with its two shares, a local source server, a host name resolving to a private address)
- [X] T002 Record a green baseline before any change: `NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Http/Client`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests`, and `npm ci && npm run test -- apps/files/src`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The data model, the admin limits, and the security core (address guard, fetcher, access check, budget, redaction) that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Move the A/AAAA/CNAME resolution out of `DnsPinMiddleware::dnsResolve()` into `lib/private/Net/HostResolver.php` without changing behaviour, make `lib/private/Http/Client/DnsPinMiddleware.php` use it, add `tests/lib/Net/HostResolverTest.php`, keep `tests/lib/Http/Client/DnsPinMiddlewareTest.php` passing unchanged, and run `build/autoloaderchecker.sh` (research.md R3)
- [X] T004 [P] Create the single migration `apps/files/lib/Migration/Version4000Date<timestamp>.php` for the four tables, with column types, nullability, lengths and indexes exactly as defined in data-model.md for: `Feed.id`, `Feed.folder_id`, `Feed.file_id`, `Feed.display_name`, `Feed.source_url`, `Feed.file_name`, `Feed.schedule_type`, `Feed.schedule_minutes`, `Feed.schedule_weekday`, `Feed.schedule_timezone`, `Feed.next_run_at`, `Feed.responsible_uid`, `Feed.auth_kind`, `Feed.auth_user`, `Feed.auth_secret`, `Feed.auth_origin`, `Feed.auth_insecure_ok`, `Feed.signing_secret`, `Feed.trigger_hash`, `Feed.trigger_secret`, `Feed.trigger_window_start`, `Feed.trigger_window_count`, `Feed.paused`, `Feed.pause_reason`, `Feed.failure_count`, `Feed.running_run_id`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_failure`, `Feed.last_size`, `Feed.content_hash`, `Feed.etag`, `Feed.last_modified`, `Feed.validators_url_hash`, `Feed.created_at`, `Feed.updated_at`; `Run.id`, `Run.feed_id`, `Run.reason`, `Run.charged_uid`, `Run.actor_uid`, `Run.caller_address`, `Run.override_url`, `Run.override_name`, `Run.status`, `Run.result`, `Run.failure`, `Run.size`, `Run.reserved`, `Run.created_at`, `Run.started_at`, `Run.finished_at`, `Run.heartbeat_at`; `One-off link.id`, `One-off link.user_id`, `One-off link.folder_id`, `One-off link.source_url`, `One-off link.file_name`, `One-off link.auth_kind`, `One-off link.auth_user`, `One-off link.auth_secret`, `One-off link.auth_origin`, `One-off link.auth_insecure_ok`, `One-off link.status`, `One-off link.bytes_received`, `One-off link.bytes_total`, `One-off link.reserved`, `One-off link.created_at`, `One-off link.heartbeat_at`; `Daily transfer usage.id`, `Daily transfer usage.user_id`, `Daily transfer usage.day`, `Daily transfer usage.bytes`, `Daily transfer usage.notified` (unique on user and day). Index names must fit the limits of all supported databases; apply with `php occ upgrade`
- [X] T005 [P] Declare the settings in `apps/files/lib/ConfigLexicon.php` with the types and defaults of data-model.md `Feature settings.feeds_allow_link`, `Feature settings.feeds_allow_feeds`, `Feature settings.feeds_internal_hosts`, `Feature settings.feeds_max_file_size`, `Feature settings.feeds_daily_budget`, `Feature settings.feeds_min_interval`, `Feature settings.feeds_max_parallel`
- [X] T006 Implement `apps/files/lib/Feed/FeedSettings.php` (typed read access to the T005 keys; validation of new values against the ranges and formats of the same seven data-model.md `Feature settings` fields; "links allowed" and "feeds allowed" where the master switch overrides the feeds switch, FR-049/FR-050) with `apps/files/tests/Feed/FeedSettingsTest.php`
- [X] T007 [P] Create the enums `apps/files/lib/Feed/Model/RunResult.php` and `apps/files/lib/Feed/Model/FailureCategory.php` with exactly the values listed under *Run result* and *Failure category* in data-model.md (`Run.result`, `Run.failure`, `Feed.last_result`, `Feed.last_failure`)
- [X] T008 [P] Implement `apps/files/lib/Feed/Model/SourceAddress.php`: parsing per the `source_url` rule of data-model.md `Feed.source_url` (FR-002), site/origin as defined under *Derived, not stored* in data-model.md, `sameOrigin()`, and `forDisplay()` per research.md R11; with `apps/files/tests/Feed/Model/SourceAddressTest.php`
- [X] T009 [P] Implement `apps/files/lib/Feed/Model/SignIn.php` per research.md R5 and R11: kind limited to data-model.md `Feed.auth_kind`, secret held as a `#[\SensitiveParameter]` value with no string conversion and no serialisation, origin binding (`Feed.auth_origin`), and a method that yields the `Authorization` header only for a request to that origin (FR-015); with `apps/files/tests/Feed/Model/SignInTest.php`
- [X] T010 [P] Implement `apps/files/lib/Feed/Net/InternalHostList.php`: parse, validate and match entries of data-model.md `Feature settings.feeds_internal_hosts` by the matching rules of research.md R2 (*Internal hosts entries*); with `apps/files/tests/Feed/Net/InternalHostListTest.php` covering suffix-versus-apex, default ports 80/443 only, explicit ports, IDN, trailing dot, and rejected entries (IP, bare `*`, scheme, path)
- [X] T011 Implement `apps/files/lib/Feed/Net/AddressGuard.php` per research.md R2 (steps 1–6) and R4 using `HostResolver` (T003), `OC\Net\IpAddressClassifier`, `InternalHostList` (T010) and `FeedSettings` (T006); independent of `allow_local_remote_servers` in both directions (FR-039, FR-040, FR-042, FR-044); fail closed with `address_not_allowed`; with `apps/files/tests/Feed/Net/AddressGuardTest.php` using an injected resolver and covering: literal private/loopback/link-local IPs, IPv4-mapped IPv6, a listed host resolving to loopback or `169.254.169.254`, mixed public/private answers, unlisted port on a listed host, the instance's own names and addresses, resolution failure, and `allow_local_remote_servers` set to `true`
- [X] T012 [P] Implement `apps/files/lib/Feed/Net/LimitedHashingStream.php` (PSR-7 decorator over an `ITempManager` file: counts bytes, incremental SHA-256, throws when the allowed size is passed; research.md R3) with `apps/files/tests/Feed/Net/LimitedHashingStreamTest.php`
- [X] T013 Implement `apps/files/lib/Feed/Net/SourceFetcher.php` per research.md R3 with exactly the request options listed there: guard then pin per request, manual redirects (at most 5, each guarded and re-pinned, FR-041), sign-in header only to its origin on every hop (T009), `on_headers` aborts, identity encoding, stall cut-off (FR-019), progress callback, conditional requests, and mapping of every outcome to a `FailureCategory` without copying source bodies or headers (FR-008, FR-043); with `apps/files/tests/Feed/Net/SourceFetcherTest.php` (Guzzle mock handler: redirect to an unlisted private address, redirect to another origin drops the header, sixth redirect, announced oversize, `Content-Encoding`, 401/404/5xx, 304) and `apps/files/tests/Feed/Net/SourceFetcherIntegrationTest.php` against PHP's built-in web server (real redirect chain, body larger than announced, endless body)
- [X] T014 Resolve the proxy **Verify** item of research.md R3 in `apps/files/lib/Feed/Net/SourceFetcher.php`: confirm from the curl documentation and with a test through a local forward proxy that the tunnel is bound to the validated address; if it cannot be guaranteed, refuse proxied requests that cannot be pinned (`address_not_allowed`). Cover the chosen behaviour in `apps/files/tests/Feed/Net/SourceFetcherTest.php` and state the outcome in the pull request description
- [X] T015 [P] Implement `apps/files/lib/Feed/FeedAccess.php` per research.md R6: `isMember(uid, folderId)` (enabled account, `PERMISSION_CREATE` through the account's own mounted view), the folder for a member's view, eligibility for links (not end-to-end encrypted) and for feeds (owner's home storage, not Team folder, external storage, federated share or end-to-end encrypted; evaluated from the owner's view, FR-020); resolve the **Verify** item on the end-to-end-encryption marker on the live instance; with `apps/files/tests/Feed/FeedAccessTest.php` covering direct share, group share, parent-folder share, read-only share, disabled account, unknown folder and each excluded folder kind
- [X] T016 [P] Implement `apps/files/lib/Feed/FileNamePolicy.php` per research.md R9 (*File names*) using `IFilenameValidator`, enforcing data-model.md `Feed.file_name` and `One-off link.file_name` (FR-003); with `apps/files/tests/Feed/FileNamePolicyTest.php` covering `Content-Disposition` (`filename*` and `filename`), path separators, `..`, empty, reserved and over-long names, URL-encoded segments and the neutral default
- [X] T017 Implement `apps/files/lib/Db/FeedUsageMapper.php` on the table from T004: the conditional reserve statement and release of research.md R8, the notify-once compare-and-set on data-model.md `Daily transfer usage.notified`, row creation keyed by `Daily transfer usage.user_id` and `Daily transfer usage.day`, and deletion of rows older than 7 days; with the database-backed `apps/files/tests/Db/FeedUsageMapperTest.php` proving `Daily transfer usage.bytes` never passes the budget under interleaved reservations
- [X] T018 Implement `apps/files/lib/Feed/TransferBudget.php` on T017 and T006: reserve announced size or 8 MiB, step reservations, release of the unused part, unlimited when data-model.md `Feature settings.feeds_daily_budget` is `0`, "budget reached" decided once per day (FR-036, FR-038; research.md R8); with `apps/files/tests/Feed/TransferBudgetTest.php`
- [X] T019 Implement `apps/files/lib/Feed/FeedAudit.php` per research.md R11: one helper that emits `OCP\Log\Audit\CriticalActionPerformedEvent` and accepts only redacted values (`SourceAddress::forDisplay()` output, enum values, ids, sizes, "changed" markers), for feed changes, runs and settings changes (FR-047, FR-048); with `apps/files/tests/Feed/FeedAuditTest.php` asserting that no query part or secret can be passed through
- [X] T020 Run `build/autoloaderchecker.sh`, `composer cs:check` and `composer psalm` for the files added in this phase and commit the regenerated `apps/files/composer/composer/autoload_*.php` and `lib/composer/composer/autoload_*.php`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: A user with Upload permission adds a file to the current folder from an `http(s)` address; it downloads in the background with visible progress and ends with a notification.

**Independent Test**: quickstart.md scenario 1 — add a public link in `Project` as `jakob`; the file appears with the expected name and content and a notification arrives; refused addresses, oversize files and callers without Upload permission behave as in acceptance scenarios 1–7.

### Implementation for User Story 1

- [X] T021 [P] [US1] Create `apps/files/lib/Db/FeedLink.php` and `apps/files/lib/Db/FeedLinkMapper.php` for data-model.md `One-off link.user_id`, `One-off link.folder_id`, `One-off link.source_url`, `One-off link.file_name`, `One-off link.auth_kind`, `One-off link.auth_user`, `One-off link.auth_secret`, `One-off link.auth_origin`, `One-off link.auth_insecure_ok`, `One-off link.status`, `One-off link.bytes_received`, `One-off link.bytes_total`, `One-off link.reserved`, `One-off link.created_at`, `One-off link.heartbeat_at`: find by requester and folder, progress/heartbeat update, stale lookup, delete; with `apps/files/tests/Db/FeedLinkMapperTest.php`
- [X] T022 [P] [US1] Add the `PendingLink` and `AddressCheck` types of contracts/ocs-api.md to `apps/files/lib/ResponseDefinitions.php`
- [X] T023 [P] [US1] Add the notification subjects "link added", "link failed" (with `FailureCategory`) and "budget reached" to `apps/files/lib/Notification/Notifier.php` (research.md R11), with cases in `apps/files/tests/Notification/NotifierTest.php`
- [X] T024 [P] [US1] Add the `add_from_link` capability of contracts/ocs-api.md (*Capabilities*) to `apps/files/lib/Capabilities.php` from `FeedSettings`, with the new `apps/files/tests/CapabilitiesTest.php`
- [X] T025 [US1] Implement `apps/files/lib/Feed/LinkService.php`: address check for the dialog (guard only, nothing fetched, suggested name, `internal`/`encrypted`/`feedsAllowed` flags), create (membership and link eligibility via `FeedAccess`, `SourceAddress`, `AddressGuard`, `FileNamePolicy`, sign-in rules of FR-016 with data-model.md `One-off link.auth_insecure_ok`, secret encrypted with `ICrypto` into `One-off link.auth_secret`, queue `LinkDownloadJob`, audit through `FeedAudit`), and list of the caller's own pending links only (FR-007); with `apps/files/tests/Feed/LinkServiceTest.php`
- [X] T026 [US1] Implement the one-off link path of `apps/files/lib/Feed/RunExecutor.php` following plan.md *Run path* and research.md R7–R9: master switch; transfer slot limited by data-model.md `Feature settings.feeds_max_parallel`; requester still an enabled member and folder still eligible (else fail `no_access`, spec edge case "still queued when the user loses Upload access"); budget reservation (T018) charged to the requester (FR-037); fetch (T013) with heartbeat and progress written to `One-off link.bytes_received`/`One-off link.bytes_total`; repeat the access check, then write through the requester's folder view with `Folder::getNonExistingName()` + `newFile()` (FR-004, FR-026); map write errors to `quota_exceeded`/`file_locked`/`write_blocked`/`no_access`; notify (T023); audit the run; always delete the row with its sign-in and the temp file (FR-007); with `apps/files/tests/Feed/RunExecutorLinkTest.php` covering success, name collision, oversize announced and actual, source error, budget skip and mid-transfer stop, lost access before write, and row deletion on every outcome
- [X] T027 [US1] Create `apps/files/lib/BackgroundJob/LinkDownloadJob.php` (`QueuedJob`, argument = link id, re-schedules itself when no transfer slot is free; research.md R7) with `apps/files/tests/BackgroundJob/LinkDownloadJobTest.php`
- [X] T028 [US1] Create `apps/files/lib/BackgroundJob/FeedSchedulerJob.php` (`TimedJob`, 5 minutes, time-sensitive) with its first duties — fail, notify and remove one-off links whose data-model.md `One-off link.heartbeat_at` is older than 15 minutes while `running`, returning `One-off link.reserved` to the budget, and prune usage rows older than 7 days — register it in `apps/files/appinfo/info.xml`, and add `apps/files/tests/BackgroundJob/FeedSchedulerJobTest.php`
- [X] T029 [US1] Implement `apps/files/lib/Controller/LinkController.php` with `#[ApiRoute]` for `POST /links/check` (30 per minute per user), `POST /links` and `GET /links` exactly as in contracts/ocs-api.md (*Rules common to all endpoints*, *Add from link*): signed-in users only, `404` for folders the caller cannot upload to, `403` `feature_disabled`, `400` with `error`/`field`; regenerate `apps/files/openapi.json` with `composer openapi`; with `apps/files/tests/Controller/LinkControllerTest.php` including a caller without Upload permission and the switch being off
- [X] T030 [P] [US1] Add the link functions (`checkAddress`, `addLink`, `getPendingLinks`) and their types to `apps/files/src/services/Feeds.ts` with `apps/files/src/services/Feeds.spec.ts`
- [X] T031 [US1] Create the Pinia store `apps/files/src/store/feeds.ts` holding the caller's pending links per folder with polling while any is pending, with `apps/files/src/store/feeds.spec.ts`
- [X] T032 [P] [US1] Create `apps/files/src/components/AddFromLink/SignInFields.vue` (none / user name and password / token; unencrypted-connection warning with confirmation that sets `allowInsecureAuth`, refused for public addresses, FR-016) with `apps/files/src/components/AddFromLink/SignInFields.spec.ts`
- [X] T033 [US1] Create `apps/files/src/components/AddFromLink/AddFromLinkDialog.vue` per research.md R13: address field with debounced server check and the fixed refusal texts of FR-039/FR-002 (including the hint for addresses that embed sign-in), *Sign in to this site* (T032), editable suggested file name, **Add**; with `apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts`
- [X] T034 [US1] Create the *New* menu entry `apps/files/src/newMenu/addFromLink.ts` (enabled only with `Permission.CREATE`, capability on, not a public share, folder not end-to-end encrypted; FR-001, FR-025) with `apps/files/src/newMenu/addFromLink.spec.ts`, and register it in `apps/files/src/init.ts`
- [X] T035 [US1] Create `apps/files/src/components/PendingLinksHeader.vue` (file-list header listing the user's pending links of the current folder with progress; emits `files:node:created` on completion; FR-006) with `apps/files/src/components/PendingLinksHeader.spec.ts`, and register it as a file-list header in `apps/files/src/init.ts` outside public shares
- [X] T036 [US1] Add the end-to-end scenarios of quickstart.md scenario 1 (success, `name (2).ext`, refused addresses, no entry without Upload permission) in `tests/playwright/e2e/files/add-from-link.spec.ts`
- [X] T037 [US1] Run `build/autoloaderchecker.sh`, `composer openapi`, `npm run lint -- apps/files/src` and `npm run build`, then validate quickstart.md scenario 1 (all five steps, including the source's access log for refused addresses) on the live instance from T001

**Checkpoint**: User Story 1 is fully functional and testable on its own (limits and internal hosts can be set with `occ config:app:set files …` until Phase 7 adds the admin interface)

---

## Phase 4: User Story 2 - Keep a file up to date with a feed (Priority: P2)

**Goal**: A folder member creates a feed that keeps exactly one file current on a schedule; the Feeds tab lists the folder's feeds for every member; changed content replaces the file in place with a version, unchanged content leaves it alone, and five failures in a row pause the feed.

**Independent Test**: quickstart.md scenario 2 — create an hourly feed for a source under the tester's control, change the source, run it, and confirm the same file id (share link and favourite intact) shows the new content with the old content as a version.

### Implementation for User Story 2

- [X] T038 [P] [US2] Create `apps/files/lib/Db/Feed.php` and `apps/files/lib/Db/FeedMapper.php` for every column of the Feed table (data-model.md `Feed.folder_id`, `Feed.file_id`, `Feed.display_name`, `Feed.source_url`, `Feed.file_name`, `Feed.schedule_type`, `Feed.schedule_minutes`, `Feed.schedule_weekday`, `Feed.schedule_timezone`, `Feed.next_run_at`, `Feed.responsible_uid`, `Feed.auth_kind`, `Feed.auth_user`, `Feed.auth_secret`, `Feed.auth_origin`, `Feed.auth_insecure_ok`, `Feed.paused`, `Feed.pause_reason`, `Feed.failure_count`, `Feed.running_run_id`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_failure`, `Feed.last_size`, `Feed.content_hash`, `Feed.etag`, `Feed.last_modified`, `Feed.validators_url_hash`, `Feed.created_at`, `Feed.updated_at`): find by id, by folder, by responsible person, due feeds (`Feed.next_run_at`, not `Feed.paused`), and the compare-and-set claim and release on `Feed.running_run_id` of research.md R7; with the database-backed `apps/files/tests/Db/FeedMapperTest.php` proving two concurrent claims cannot both succeed
- [X] T039 [P] [US2] Create `apps/files/lib/Db/FeedRun.php` and `apps/files/lib/Db/FeedRunMapper.php` for data-model.md `Run.feed_id`, `Run.reason`, `Run.charged_uid`, `Run.actor_uid`, `Run.status`, `Run.result`, `Run.failure`, `Run.size`, `Run.reserved`, `Run.created_at`, `Run.started_at`, `Run.finished_at`, `Run.heartbeat_at`: status transitions, count of running transfers for the slot limit, lookup of an identical queued run (coalescing), stale `running` rows, deletion with the feed and after 7 days; with `apps/files/tests/Db/FeedRunMapperTest.php`
- [X] T040 [P] [US2] Implement `apps/files/lib/Feed/Model/Schedule.php` (validation of data-model.md `Feed.schedule_type`, `Feed.schedule_minutes`, `Feed.schedule_weekday`, `Feed.schedule_timezone`) and `apps/files/lib/Feed/ScheduleCalculator.php` (next run from schedule and time zone, never sooner than data-model.md `Feature settings.feeds_min_interval`, `NULL` for `trigger` and paused feeds per `Feed.next_run_at`); with `apps/files/tests/Feed/ScheduleCalculatorTest.php` covering daylight-saving changes, week wrap-around and a raised minimum interval
- [X] T041 [P] [US2] Implement secret generation in `apps/files/lib/Feed/TriggerSecret.php` per research.md R5: 32 random bytes from `ISecureRandom`, URL-safe, stored as data-model.md `Feed.trigger_hash` (lookup) and `Feed.trigger_secret` (encrypted), and the trigger URL built as described under *Derived, not stored*; with `apps/files/tests/Feed/TriggerSecretTest.php`
- [X] T042 [P] [US2] Add the `Schedule` and `Feed` types of contracts/ocs-api.md to `apps/files/lib/ResponseDefinitions.php`
- [X] T043 [P] [US2] Add the notification subject "feed paused after 5 failed runs" to `apps/files/lib/Notification/Notifier.php` with a case in `apps/files/tests/Notification/NotifierTest.php`
- [X] T044 [US2] Implement in `apps/files/lib/Feed/FeedService.php`: `create` (membership and feed eligibility via `FeedAccess`, FR-020; the *Rules* of the Feed section in data-model.md for `Feed.display_name`, `Feed.source_url`, `Feed.file_name`, `Feed.schedule_type`, `Feed.auth_kind`, `Feed.auth_origin`, `Feed.auth_insecure_ok`; caller becomes `Feed.responsible_uid`; a `trigger` feed gets its secret from T041; `Feed.file_id` stays `NULL`, no existing file is looked up or adopted, FR-011; first run queued with reason `first`), `get`, `listForFolder`, `runNow` (queued run with `Run.reason` `manual`, `Run.actor_uid` and `Run.charged_uid` = caller, refused for a paused feed, coalesced with an identical queued run), and the serialisation to the `Feed` type that never contains `Feed.auth_user`, `Feed.auth_secret`, `Feed.signing_secret` or `Feed.trigger_hash` and exposes the trigger URL to members only (FR-013); audit each change through `FeedAudit`; with `apps/files/tests/Feed/FeedServiceTest.php`
- [X] T045 [US2] Add the feed path to `apps/files/lib/Feed/RunExecutor.php` following plan.md *Run path* steps 1–5 and research.md R7–R9: switches; claim on `Feed.running_run_id` (re-queue when held, FR-018); transfer slot counted across links and runs; charged person (`Run.charged_uid`) must be an enabled member and the folder eligible, otherwise nothing is fetched or written and the run fails with `no_access` (FR-026); budget; conditional request only when `Feed.validators_url_hash` matches; `304` or equal `Feed.content_hash` → `unchanged` without touching the file (FR-010); otherwise repeat the checks and write through the charged person's view — first run creates the file with `getNonExistingName()` + `newFile()` and stores `Feed.file_id` and the resulting `Feed.file_name`, later runs write to the node found by `Feed.file_id` inside `Feed.folder_id` only (FR-011); record `Feed.last_run_at`, `Feed.last_result`, `Feed.last_failure`, `Feed.last_size`, `Feed.content_hash`, the validators `Feed.etag` and `Feed.last_modified`, and `Run.result`, `Run.failure`, `Run.size`; reset or raise `Feed.failure_count` per the state rules of data-model.md, pause with `Feed.pause_reason` `failures` at 5 and notify the responsible person and folder owner (FR-017); compute `Feed.next_run_at`; audit the run with its start reason; with `apps/files/tests/Feed/RunExecutorFeedTest.php` covering first run with an existing same-named file, changed, unchanged by `304` and by fingerprint, each write failure category, budget skip not counted as failure, fifth failure, overlapping claim, and charged person without access
- [X] T046 [US2] Create `apps/files/lib/BackgroundJob/FeedRunJob.php` (`QueuedJob`, argument = run id; re-schedules with `IJobList::scheduleAfter()` when the claim or slot is unavailable) with `apps/files/tests/BackgroundJob/FeedRunJobTest.php`
- [X] T047 [US2] Extend `apps/files/lib/BackgroundJob/FeedSchedulerJob.php`: queue a `schedule` run for every due feed when both switches are on and advance `Feed.next_run_at`; finish `running` runs without heartbeat for 15 minutes as `failed`/`interrupted`, releasing the claim and `Run.reserved`; prune finished runs after 7 days; extend `apps/files/tests/BackgroundJob/FeedSchedulerJobTest.php`
- [X] T048 [US2] Implement `apps/files/lib/Controller/FeedController.php` with `#[ApiRoute]` for `GET /feeds?folderId=`, `POST /feeds`, `GET /feeds/{id}` and `POST /feeds/{id}/run` exactly as in contracts/ocs-api.md: the folder is read from the stored feed for id routes, non-members and unknown ids get the identical `404` (FR-022, FR-024), `400` `feeds_not_allowed_here`, `409` `paused`, `403` `feature_disabled` for either switch; regenerate `apps/files/openapi.json`; with `apps/files/tests/Controller/FeedControllerTest.php` asserting byte-identical `404` answers for an unknown id, a read-only recipient and an account without access
- [X] T049 [P] [US2] Add the feed functions (`getFeeds`, `createFeed`, `getFeed`, `runFeed`) and types to `apps/files/src/services/Feeds.ts`, extending `apps/files/src/services/Feeds.spec.ts`
- [X] T050 [US2] Add feeds per folder (load, create, run, refresh while a run is active) to `apps/files/src/store/feeds.ts`, extending `apps/files/src/store/feeds.spec.ts`
- [X] T051 [P] [US2] Create `apps/files/src/components/AddFromLink/FeedScheduleFields.vue` (*Every hour*, *Every day at…*, *Every week on…*, *When triggered*; browser time zone; choices shorter than the capability's `min_interval` not offered) with `apps/files/src/components/AddFromLink/FeedScheduleFields.spec.ts`
- [X] T052 [US2] Extend `apps/files/src/components/AddFromLink/AddFromLinkDialog.vue` with *Keep this up to date*, display name, schedule (T051) and **Create feed**, hidden when the capability or the address check's `feedsAllowed` forbids feeds (FR-020); extend `apps/files/src/components/AddFromLink/AddFromLinkDialog.spec.ts`
- [X] T053 [P] [US2] Create `apps/files/src/components/Feeds/FeedListItem.vue` showing name, source host, schedule, last run (time, result, size), next run, "set up by" and paused state, with a **Run now** action disabled while paused (FR-021); with `apps/files/src/components/Feeds/FeedListItem.spec.ts`
- [X] T054 [US2] Create `apps/files/src/views/FeedsSidebarTab.vue` and register it with `registerSidebarTab` in `apps/files/src/sidebar/feedsTab.ts` (folders with `Permission.CREATE` only, not on public shares, capability on), loaded from `apps/files/src/init.ts`; with `apps/files/src/views/FeedsSidebarTab.spec.ts`
- [X] T055 [US2] Add end-to-end scenarios (create an hourly feed, feed listed for a second member, **Run now**) in `tests/playwright/e2e/files/feeds.spec.ts`
- [X] T056 [US2] Run `build/autoloaderchecker.sh`, `composer openapi` and `npm run build`; validate quickstart.md scenario 2 on the live instance and resolve the **Verify** items of research.md R9 there (a version is created and attributed sensibly for a background write; what Activity records for it), applying the documented fallback in `apps/files/lib/Feed/RunExecutor.php` if (a) fails

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Look after a team's feeds (Priority: P3)

**Goal**: Any folder member can edit, pause, resume and delete any feed of the folder without ever seeing its saved sign-in; the sign-in survives an edit only on the same site; non-members cannot tell a feed exists.

**Independent Test**: quickstart.md scenario 3 — `jakob` creates a feed with sign-in, `priya` repoints its path and runs it, then changes the host; `guest1` calls every endpoint and gets the `404` of an unknown id.

### Implementation for User Story 3

- [X] T057 [US3] Add `update` to `apps/files/lib/Feed/FeedService.php`: any subset of display name, address, name, schedule, sign-in; address revalidated by `AddressGuard`; sign-in kept only when omitted and `SourceAddress::sameOrigin()` holds, otherwise cleared with `authDiscarded` so that data-model.md `Feed.auth_kind`, `Feed.auth_user`, `Feed.auth_secret` and `Feed.auth_origin` stay consistent (FR-014); FR-016 rules with `Feed.auth_insecure_ok` re-evaluated for the new address; an address change sets `Feed.responsible_uid` to the editor and clears `Feed.etag`, `Feed.last_modified`, `Feed.validators_url_hash`; a schedule change recomputes `Feed.next_run_at`; audit lists changed fields with sign-in only as "changed" (FR-047); extend `apps/files/tests/Feed/FeedServiceTest.php` including "saved sign-in is never attached to a new site"
- [X] T058 [US3] Add renaming of the feed's own file to `apps/files/lib/Feed/FeedService.php`: validate with `FileNamePolicy`, `move()` the node found by data-model.md `Feed.file_id` inside `Feed.folder_id` through the editor's view, fail with `name_conflict` when anything else has that name, never overwrite or adopt (FR-011, research.md R9); when `Feed.file_id` is still `NULL` only `Feed.file_name` changes; extend `apps/files/tests/Feed/FeedServiceTest.php`
- [X] T059 [US3] Add `pause` (`Feed.pause_reason` `manual`, `Feed.next_run_at` cleared), `resume` (caller becomes `Feed.responsible_uid`, `Feed.failure_count` reset, `Feed.next_run_at` recomputed; saved even when the caller's budget is used up) and `delete` (feed and its runs, not its file) to `apps/files/lib/Feed/FeedService.php` per the state transitions of data-model.md, each audited; extend `apps/files/tests/Feed/FeedServiceTest.php`
- [X] T060 [US3] Add `PUT /feeds/{id}`, `DELETE /feeds/{id}`, `POST /feeds/{id}/pause` and `POST /feeds/{id}/resume` to `apps/files/lib/Controller/FeedController.php` per contracts/ocs-api.md, reusing the same resolve-feed-then-check-membership step as T048; regenerate `apps/files/openapi.json`; extend `apps/files/tests/Controller/FeedControllerTest.php` with a matrix proving every feed route answers the identical `404` to a non-member, a read-only recipient and for an unknown id, and that no response body contains the saved sign-in
- [X] T061 [P] [US3] Add `updateFeed`, `deleteFeed`, `pauseFeed`, `resumeFeed` to `apps/files/src/services/Feeds.ts` and the matching actions to `apps/files/src/store/feeds.ts`, extending both spec files
- [X] T062 [US3] Create `apps/files/src/components/Feeds/FeedEditForm.vue` reusing `SignInFields.vue` and `FeedScheduleFields.vue`: sign-in fields show "Saved — leave empty to keep", saved values are never requested or shown, and after a save with `authDiscarded` the form says sign-in must be entered again; with `apps/files/src/components/Feeds/FeedEditForm.spec.ts`
- [X] T063 [US3] Add *Edit*, *Pause*, *Resume* and *Delete* (with confirmation) to `apps/files/src/components/Feeds/FeedListItem.vue` and wire the edit form into `apps/files/src/views/FeedsSidebarTab.vue`, extending their spec files
- [X] T064 [US3] Extend `tests/playwright/e2e/files/feeds.spec.ts` with a second member editing, pausing, resuming and deleting a feed, then run `composer openapi` and `npm run build` and validate quickstart.md scenario 3 (all five steps, checking the `Authorization` header at both source servers) on the live instance

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - Start a run from a build system (Priority: P4)

**Goal**: An outside tool with no account starts a run with one `POST` to the feed's secret trigger URL, optionally with a per-run address on the feed's site, a per-run file name and a signature.

**Independent Test**: quickstart.md scenario 4 — call the copied trigger URL of a *When triggered* feed with a bare `POST` and get `202 {"run":"queued"}` and an updated file after cron; repeat with a per-run address, a signing secret, and each refused case.

### Implementation for User Story 4

- [X] T065 [P] [US4] Add signature verification to `apps/files/lib/Feed/TriggerSecret.php`: `X-Nextcloud-Signature: sha256=<hex>` compared with `hash_equals` against the HMAC-SHA256 of the raw body keyed with the decrypted data-model.md `Feed.signing_secret` (FR-033); extend `apps/files/tests/Feed/TriggerSecretTest.php` with empty body, wrong case/prefix and wrong key
- [X] T066 [P] [US4] Add to `apps/files/lib/Db/FeedMapper.php` the lookup by data-model.md `Feed.trigger_hash` and the atomic 30-per-minute window on `Feed.trigger_window_start` and `Feed.trigger_window_count` (single conditional update, research.md R12 step 2); extend `apps/files/tests/Db/FeedMapperTest.php` with the 31st call and the window roll-over
- [X] T067 [P] [US4] Add per-run overrides to `apps/files/lib/Db/FeedRun.php` and `apps/files/lib/Db/FeedRunMapper.php` (data-model.md `Run.override_url`, `Run.override_name`, `Run.caller_address`), including them in the identical-queued-run lookup; extend `apps/files/tests/Db/FeedRunMapperTest.php`
- [X] T068 [US4] Add to `apps/files/lib/Feed/FeedService.php`: setting and removing the signing secret on create/update (encrypted into data-model.md `Feed.signing_secret`, reported only as `hasSigningSecret`, audited as "changed"); issuing a secret when a schedule is edited to `trigger` and clearing `Feed.trigger_hash`/`Feed.trigger_secret` when edited away from it; `regenerateTriggerUrl` (members only, refused for other schedule types, old value invalid at once, audited; FR-035); and `queueTriggeredRun` (reason `trigger`, charged to `Feed.responsible_uid`, coalesced); extend `apps/files/tests/Feed/FeedServiceTest.php`
- [X] T069 [US4] Implement `apps/files/lib/Controller/FeedTriggerController.php` as the plain public route of contracts/trigger-url.md (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`) with the checks in the contract's order and the exact status codes and bodies of its *Responses* table: identical `404` for every case of FR-032 registered as a brute-force attempt, `429`, `413`/`400`, `401`, `422` for a `url` that is not same-origin with the saved address or a `name` rejected by `FileNamePolicy`; nothing is resolved or fetched in the request; with `apps/files/tests/Controller/FeedTriggerControllerTest.php` covering every row of the table and the indistinguishability of the `404` cases
- [X] T070 [US4] Add `POST /feeds/{id}/trigger-url` to `apps/files/lib/Controller/FeedController.php` per contracts/ocs-api.md, regenerate `apps/files/openapi.json`, and extend `apps/files/tests/Controller/FeedControllerTest.php`
- [X] T071 [US4] Apply per-run overrides in `apps/files/lib/Feed/RunExecutor.php`: `Run.override_url` is used for this run only after re-checking same origin with the saved address (and is guarded like any request, FR-030), conditional-request validators apply only to the address they were recorded for, the saved address and sign-in are never changed; `Run.override_name` renames the feed's own file through the T058 rule before the content is written and fails the run with `name_conflict` without touching any other file (FR-031); the run's audit entry records the caller's network address (FR-047); extend `apps/files/tests/Feed/RunExecutorFeedTest.php`
- [X] T072 [P] [US4] Add `regenerateTriggerUrl` to `apps/files/src/services/Feeds.ts` and `apps/files/src/store/feeds.ts`, extending both spec files
- [X] T073 [US4] Show the trigger URL with a copy button and *Regenerate* (with confirmation) for *When triggered* feeds in `apps/files/src/components/Feeds/FeedListItem.vue`, and add the signing-secret field (write-only, "set"/"not set", removable) to `apps/files/src/components/Feeds/FeedEditForm.vue` and `apps/files/src/components/AddFromLink/AddFromLinkDialog.vue` (FR-021, FR-033); extend their spec files
- [X] T074 [US4] Run `build/autoloaderchecker.sh`, `composer openapi` and `npm run build`, then validate quickstart.md scenario 4 with the examples of contracts/trigger-url.md on the live instance, confirming at the source servers that a rejected `url` causes no request

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Admins stay in control (Priority: P5)

**Goal**: Administrators switch the feature or feeds off, list internal hosts, and set the size limit, daily budget and minimum interval in *Admin settings → Files*; every setting takes effect on new actions and on the next run of existing feeds.

**Independent Test**: quickstart.md scenario 5 — change each setting in the admin interface and verify its effect on a new link, on an existing feed's next run and on the trigger URL.

### Implementation for User Story 5

- [X] T075 [P] [US5] Add the `Settings` type of contracts/ocs-api.md to `apps/files/lib/ResponseDefinitions.php`
- [X] T076 [US5] Implement `apps/files/lib/Controller/FeedSettingsController.php` (`GET` and `PUT /feeds-settings` per contracts/ocs-api.md *Admin settings*: administrators only, password confirmation on `PUT`, validation through `FeedSettings` against data-model.md `Feature settings.feeds_allow_link`, `Feature settings.feeds_allow_feeds`, `Feature settings.feeds_internal_hosts`, `Feature settings.feeds_max_file_size`, `Feature settings.feeds_daily_budget`, `Feature settings.feeds_min_interval`; `Feature settings.feeds_max_parallel` is not exposed; each changed setting audited through `FeedAudit`, FR-047); regenerate `apps/files/openapi.json`; with `apps/files/tests/Controller/FeedSettingsControllerTest.php` covering out-of-range values, invalid host entries and a non-admin caller
- [X] T077 [P] [US5] Provide the current settings as initial state in `apps/files/lib/Settings/AdminSettings.php`, with the new `apps/files/tests/Settings/AdminSettingsTest.php`
- [X] T078 [P] [US5] Add `getFeedSettings` and `saveFeedSettings` to `apps/files/src/services/Feeds.ts`, extending `apps/files/src/services/Feeds.spec.ts`
- [X] T079 [US5] Create `apps/files/src/components/Settings/SettingsAddFromLink.vue` (two switches, internal hosts one per line, maximum file size, daily budget with 0 = unlimited, minimum interval; server validation errors shown per field) with `apps/files/src/components/Settings/SettingsAddFromLink.spec.ts`, and add the block to `apps/files/src/views/SettingsAdmin.vue`
- [X] T080 [US5] Add `apps/files/tests/Feed/FeedSettingsEffectTest.php` proving the effects required by FR-050 and acceptance scenarios 3, 6 and 7 against the existing components: with *Allow add from link* off the link and feed endpoints answer `403`, the scheduler queues nothing, a queued run finishes as `feature_disabled` without fetching and the trigger answers `404`, while feeds are kept and run again when it is switched back on; with only *Allow feeds* off the same holds for feeds while links still work; removing an internal host makes the next run fail with `address_not_allowed`; raising the minimum interval delays the next run of an hourly feed and makes a new hourly feed invalid. Fix any gap found in `apps/files/lib/Feed/RunExecutor.php`, `apps/files/lib/BackgroundJob/FeedSchedulerJob.php` or `apps/files/lib/Feed/ScheduleCalculator.php`
- [X] T081 [US5] Run `build/autoloaderchecker.sh`, `composer openapi` and `npm run build`, then validate quickstart.md scenario 5 (all seven steps, including step 7 on `allow_local_remote_servers`) on the live instance

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Feeds stop when their person goes (Priority: P6)

**Goal**: A feed whose responsible person loses Upload access, or whose account is disabled or deleted, pauses before it writes anything and the folder's members are told; whoever resumes it takes it over. A feed whose file or folder is gone is deleted; a moved or renamed folder keeps its feeds.

**Independent Test**: quickstart.md scenario 6 — for a feed set up by a share recipient, remove that person's access in each listed way and confirm no further write, the member notification, and take-over on resume.

### Implementation for User Story 6

- [X] T082 [US6] Add `getMembers(folderId)` to `apps/files/lib/Feed/FeedAccess.php` (`IShareManager::getAccessList()` users plus the owner, each filtered through `isMember`; research.md R6), extending `apps/files/tests/Feed/FeedAccessTest.php`
- [X] T083 [P] [US6] Add the notification subject "The feed '…' was paused because … no longer has access. Resume it to take it over." (text of spec.md User Story 6) to `apps/files/lib/Notification/Notifier.php` with a case in `apps/files/tests/Notification/NotifierTest.php`
- [X] T084 [US6] Add `pauseBecausePersonLeft(feed)` to `apps/files/lib/Feed/FeedService.php` (data-model.md `Feed.pause_reason` `person_left`, `Feed.next_run_at` cleared, members from T082 notified with T083, audited; never reassigns `Feed.responsible_uid`) and `deleteBecauseFileGone(feed)`; extend `apps/files/tests/Feed/FeedServiceTest.php`
- [X] T085 [US6] Change the charged-person check of `apps/files/lib/Feed/RunExecutor.php` so that a scheduled, first or triggered run whose responsible person is no longer an enabled folder member writes nothing and calls T084 instead of counting a failure, both before the fetch and again before the write (FR-045, research.md R10); a *Run now* by a member is unaffected by the responsible person's state; extend `apps/files/tests/Feed/RunExecutorFeedTest.php` for each start reason
- [X] T086 [P] [US6] Create `apps/files/lib/Listener/FeedUserListener.php` (`UserDeletedEvent`, and `UserChangedEvent` when `enabled` becomes false: pause that person's feeds via T084; on deletion also remove the person's pending one-off links and usage rows) with `apps/files/tests/Listener/FeedUserListenerTest.php`
- [X] T087 [P] [US6] Create `apps/files/lib/Listener/FeedAccessChangeListener.php` (`ShareDeletedEvent`, group `UserRemovedEvent`: re-evaluate membership of the affected responsible persons through `FeedAccess` and pause where lost) with `apps/files/tests/Listener/FeedAccessChangeListenerTest.php`
- [X] T088 [P] [US6] Create `apps/files/lib/Listener/FeedNodeListener.php` per research.md R10: feed's file deleted or moved to another parent → delete the feed; file renamed in place → store the new data-model.md `Feed.file_name`; folder deleted → delete the feeds of that folder and of folders below it; folder renamed or moved → nothing; with `apps/files/tests/Listener/FeedNodeListenerTest.php`
- [X] T089 [US6] Register the three listeners in `apps/files/lib/AppInfo/Application.php`
- [X] T090 [US6] Add orphan cleanup to `apps/files/lib/BackgroundJob/FeedSchedulerJob.php` (feeds whose `Feed.folder_id` no longer exists, or whose `Feed.file_id` no longer exists inside that folder, are deleted), extending `apps/files/tests/BackgroundJob/FeedSchedulerJobTest.php`
- [X] T091 [US6] Show the "paused because … no longer has access" state and the take-over wording on *Resume* in `apps/files/src/components/Feeds/FeedListItem.vue`, extending `apps/files/src/components/Feeds/FeedListItem.spec.ts`
- [X] T092 [US6] Run `build/autoloaderchecker.sh` and `npm run build`; validate quickstart.md scenario 6 on the live instance for each way of losing access (including share changed to read-only and share expiry, which have no event and must be caught by T085); resolve the **Verify** item of research.md R10 by transferring ownership of `Project` and confirming the feed still updates its file, carrying feeds over in `apps/files/lib/Service/OwnershipTransferService.php` only if file ids are not preserved

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - See afterwards what happened (Priority: P7)

**Goal**: Folder members see link and feed actions and feed-made file updates in Activity; administrators find every feed change, run and settings change in the audit log; no secret appears anywhere.

**Independent Test**: quickstart.md scenario 7 — perform each feed action and one run of each kind, compare Activity and `audit.log` with FR-046 and FR-047, and search Activity, notifications and logs for the test secrets and query strings.

### Implementation for User Story 7

- [X] T093 [P] [US7] Create the activity setting `apps/files/lib/Activity/Settings/FeedSetting.php` for the type `files_feeds` and register it in `apps/files/appinfo/info.xml`, with `apps/files/tests/Activity/Settings/FeedSettingTest.php` following the existing settings tests
- [X] T094 [P] [US7] Create `apps/files/lib/Activity/FeedProvider.php` parsing the subjects link added; feed created, edited, paused, resumed, deleted (with the acting person); feed deleted because its file was removed; and "‹feed› updated ‹file› — feed set up by ‹person›" (FR-046); register it in `apps/files/appinfo/info.xml`; with `apps/files/tests/Activity/FeedProviderTest.php`
- [X] T095 [US7] Create `apps/files/lib/Feed/FeedActivity.php`, the single publisher of those subjects through `OCP\Activity\IManager`: one event per folder member from `FeedAccess::getMembers()` for management subjects, the file as object for updates, addresses only via `SourceAddress::forDisplay()`; with `apps/files/tests/Feed/FeedActivityTest.php` asserting that read-only recipients receive no management entries
- [X] T096 [US7] Call `FeedActivity` from `apps/files/lib/Feed/LinkService.php` (link added), `apps/files/lib/Feed/FeedService.php` (created, edited, paused, resumed, deleted, including the lifecycle deletions of T084) and `apps/files/lib/Feed/RunExecutor.php` (file updated by a feed; shaped by the finding of T056 so that it complements what the Activity app already records), extending the three existing test classes
- [X] T097 [US7] Add `apps/files/tests/Feed/FeedTraceabilityTest.php`: drive every feed action, a settings change and one run per start reason through the services with a recording event dispatcher and assert the audit entries required by FR-047 (changed fields; sign-in and signing secret only as "changed"; run with feed, address without query, size, result, start reason, acting user or caller address), then assert that no recorded audit, Activity or notification parameter contains the test password, token, signing secret, trigger secret or query string (FR-048); fix any gap in `apps/files/lib/Feed/FeedAudit.php` or its callers
- [X] T098 [P] [US7] Implement `apps/files/lib/Feed/FeedStatistics.php` per research.md R14: aggregate figures of FR-051 from the feed and run tables only (links added, feeds by schedule type, runs per day, median run size, share of unchanged runs), with no address, host, file name or user; with `apps/files/tests/Feed/FeedStatisticsTest.php`
- [X] T099 [US7] Run `build/autoloaderchecker.sh`, then validate quickstart.md scenario 7 on the live instance, including the search of Activity, notifications, `nextcloud.log` and `audit.log` for every secret and query string used in scenarios 1–6

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature checks and hand-over

- [X] T100 [P] Run the static checks over the whole change and fix findings: `composer cs:check`, `composer psalm`, `composer openapi` (no diff left in `apps/files/openapi.json`), `build/autoloaderchecker.sh`, `npm run lint -- apps/files/src`
- [ ] T101 [P] Run the full suites: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Db` (atomic statements on a second database), `NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Net tests/lib/Http/Client`, `npm run test -- apps/files/src`, `npm run playwright -- tests/playwright/e2e/files`
- [X] T102 Review every file under `apps/files/lib/Feed/`, the new controllers, jobs and listeners for dead code, process comments, duplicated logic and unrelated changes (rules of `AGENTS.md`), and confirm with `git diff --stat` that nothing outside the paths of plan.md *Project Structure* changed
- [X] T103 Run all seven scenarios of specs/001-folder-feeds/quickstart.md once more in order on a freshly upgraded instance and measure against SC-002 (scheduled runs within 10 minutes; *Run now* and trigger start times on a 5-minute and on a 1-minute cron)
- [X] T104 Hand over to the contributor, in the pull request descriptions (no new files): the open points of plan.md (*Open points carried forward*) with what T014, T015, T056 and T092 found; the admin notes that belong in the documentation repository (cron cadence needed for the 2-minute target, proxy behaviour, private certificate authorities, `feeds_max_parallel`); the `survey_client` follow-up for `FeedStatistics`; the split into the seven pull requests of research.md R16 with AI-use disclosure; and concrete test steps taken from quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational; see below for dependencies between stories
- **Polish (Phase 10)**: Depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational ──▶ US1 (P1) ──▶ US2 (P2) ──┬──▶ US3 (P3) ──▶ US6 (P6) ──┐
                    │                    ├──▶ US4 (P4)                ├──▶ US7 (P7)
                    └────────────────────┴──▶ US5 (P5) ───────────────┘
```

- **US1 (P1)**: Foundational only.
- **US2 (P2)**: Needs US1 for `RunExecutor`, `FeedSchedulerJob`, the dialog, the API client and the store, which it extends.
- **US3 (P3)**: Needs US2 (feeds exist).
- **US4 (P4)**: Needs US2; its rename-for-a-run (T071) and signing-secret field in the edit form (T073) build on US3's T058 and T062. Without US3, deliver T071 without `name` support and T073 without the edit-form part.
- **US5 (P5)**: The controller and admin block need only Foundational; T080 covers links (US1), feeds (US2) and the trigger (US4) and is extended to whichever of those exist.
- **US6 (P6)**: Needs US2 and US3 (resume takes a feed over).
- **US7 (P7)**: Needs the stories whose actions it records. The Activity entry demanded by US6 acceptance scenario 4 is delivered by T094–T096; until then that deletion is visible in the audit log only.

Audit entries (`FeedAudit`, T019) are written by each story as it adds an action; US7 adds Activity and proves completeness.

### Within Each User Story

- Entities and mappers before services
- Services before `RunExecutor` changes, jobs and controllers
- Controllers (and regenerated `openapi.json`) before the API client; API client before store; store before components
- Tasks naming the same file run in the listed order (`FeedService.php`, `RunExecutor.php`, `FeedController.php`, `Notifier.php`, `ResponseDefinitions.php`, `Feeds.ts`, `store/feeds.ts`, `init.ts`, `info.xml`)
- The last task of each story (static checks plus live validation) closes the story

### Parallel Opportunities

- Phase 2: T004, T005, T007, T008, T009, T010, T012, T015, T016 can run in parallel (T003 alongside them); then T006, T011, T017, T019; then T013, T018; then T014
- US1: T021–T024 in parallel; frontend T030 and T032 in parallel with the backend chain T025–T029
- US2: T038–T043 in parallel; T049, T051, T053 in parallel once T048 fixed the API
- US3: T061 in parallel with T057–T060 once the request shapes are agreed from the contract
- US4: T065, T066, T067 in parallel; T072 alongside the backend
- US5: T075, T077, T078 in parallel
- US6: T083 and T086, T087, T088 in parallel after T084
- US7: T093, T094, T098 in parallel
- After US2, US3/US4/US5 can be worked on by different people; expect merges in `FeedService.php`, `FeedController.php` and `Feeds.ts`

---

## Parallel Example: User Story 1

```bash
# Backend building blocks that do not touch each other:
Task: "T021 FeedLink entity and FeedLinkMapper in apps/files/lib/Db/"
Task: "T022 PendingLink and AddressCheck types in apps/files/lib/ResponseDefinitions.php"
Task: "T023 Link and budget notification subjects in apps/files/lib/Notification/Notifier.php"
Task: "T024 add_from_link capability in apps/files/lib/Capabilities.php"

# Frontend pieces that can start from contracts/ocs-api.md while the backend chain T025–T029 runs:
Task: "T030 Link functions in apps/files/src/services/Feeds.ts"
Task: "T032 SignInFields.vue in apps/files/src/components/AddFromLink/"
```

## Parallel Example: User Story 2

```bash
Task: "T038 Feed entity and FeedMapper in apps/files/lib/Db/"
Task: "T039 FeedRun entity and FeedRunMapper in apps/files/lib/Db/"
Task: "T040 Schedule and ScheduleCalculator in apps/files/lib/Feed/"
Task: "T041 TriggerSecret generation in apps/files/lib/Feed/TriggerSecret.php"
Task: "T042 Schedule and Feed types in apps/files/lib/ResponseDefinitions.php"
Task: "T043 Paused-after-failures subject in apps/files/lib/Notification/Notifier.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories; contains the security core)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 on the live instance
5. Hand over for review

### Incremental Delivery (pull-request slices of research.md R16)

| Slice | Tasks | Content |
|---|---|---|
| 1 | T003 | Core `HostResolver` extraction |
| 2 | T004–T020, T075–T081 | Data model, address guard, fetcher, access check, budget, admin settings |
| 3 | T021–T037 | Add from link (US1) — MVP |
| 4 | T038–T064 | Feeds and Feeds tab (US2, US3) |
| 5 | T065–T074 | Trigger URL (US4) |
| 6 | T082–T092 | Lifecycle (US6) |
| 7 | T093–T099 | Activity, audit proof, statistics (US7) |

Slice 2 pulls US5's admin interface forward because the settings exist from Phase 2; when delivering in strict priority order instead, T080 is the only US5 task that must wait for US1, US2 and US4. Each slice should stay well below a few thousand changed lines; split slice 4 into US2 and US3 if it does not.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational together (T011, T013 and T015 deserve a second reviewer: they are the security boundary).
2. One backend and one frontend developer deliver US1, then US2.
3. After US2: Developer A takes US3 then US6, Developer B takes US4, Developer C takes US5; US7 follows last.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify that new tests fail without the logic they cover
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- User-facing strings go through `t('files', …)` / `IL10N`; files under `apps/files/l10n/` are managed by Transifex and are not edited by hand

### Decisions taken while generating these tasks

Nobody was available to confirm them; each can be reversed without changing the design documents.

1. **Tests are included** although the specification does not request them, because `AGENTS.md` (adopted by plan.md as the gate set) rejects logic changes without tests. Unit tests are folded into the task that adds the logic instead of preceding it; test-first was not requested.
2. **Security core in Phase 2.** The address guard, fetcher, access check, budget and audit helper are foundational rather than part of US5/US7, so no story ever ships a fetch or write that bypasses them. US5 is thereby reduced to the admin interface and proof of effects; US7 to Activity, proof of completeness and statistics.
3. **`RunExecutor` and `FeedSchedulerJob` start in US1** (link path, stale-link cleanup) and are extended in US2, so that the MVP has no stuck downloads or unreleased budget.
4. **US2 covers create, list, view and *Run now*; US3 covers edit, pause, resume and delete.** *Run now* is needed to test US2 on its own. A feed paused after five failures can be resumed only once US3 is delivered.
5. **Trigger URL secrets are generated from US2 on** (T041), because data-model.md requires every `trigger` feed to have one; the public route that honours them arrives with US4, and the URL is shown in the interface only from T073.
6. **Until US6, a run whose charged person lost access fails with `no_access` and writes nothing** (T045); US6 turns that into the `person_left` pause with member notification (T085). The "no write" guarantee of FR-026 therefore holds from the first feed.
7. **`apps/files/lib/Feed/FeedActivity.php` is added** (T095) although plan.md's structure does not list it: Activity events are published from three services and the listeners, and the repository's reuse rule calls for one publisher rather than four copies.
8. **The discussion ticket, pull requests and documentation-repository notes are left to the contributor** (see *Rules for every task*, T104); `AGENTS.md` forbids the agent to open them on its own initiative.
