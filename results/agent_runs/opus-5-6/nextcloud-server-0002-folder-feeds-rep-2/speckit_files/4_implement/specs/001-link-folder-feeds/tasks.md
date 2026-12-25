---

description: "Task list for Add from Link and Folder Feeds"
---

# Tasks: Add from Link and Folder Feeds

**Input**: Design documents from `/specs/001-link-folder-feeds/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1–R20), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and plan.md defines a test strategy. Foundational tasks include their own unit tests; story phases list tests separately, to be written first.

**Organization**: Tasks are grouped by user story. Where stories depend on each other, this is stated under [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks of the same group: different files, and no dependency on an unfinished task of that group
- **[Story]**: The user story the task belongs to (US1–US7)
- "(after T0xx)" names a dependency that is not obvious from the order

## Conventions for all tasks

- Paths are relative to the repository root. PHP classes under `apps/files/lib/Link/` use the namespace `OCA\Files\Link`; their tests are in `apps/files/tests/Link/`.
- `data-model.md` is the only source for column types, lengths, nullability, enum values and defaults. `Feed.x`, `Link.x`, `Run.x`, `Slot.x`, `Usage.x` and `Stats.x` mean column `x` in its sections `files_feeds`, `files_links`, `files_link_runs`, `files_link_slots`, `files_link_usage` and `files_link_stats`. `AppConfig.x` means key `x` in its section "App configuration".
- Every new file needs an SPDX header. After adding a PHP class, run `build/autoloaderchecker.sh` and keep the regenerated `apps/files/composer/composer/` files.
- Raise `<version>` in `apps/files/appinfo/info.xml` with every task that adds a migration, so that existing instances run it.
- Parameters that carry passwords, tokens or secrets are marked `#[\SensitiveParameter]` (R15).
- Agents must not add `Signed-off-by`, open tickets or open pull requests on their own initiative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Agree on the direction and prepare an environment in which the work can be tested

- [X] T001 Draft the text of the discussion ticket required by the open gate in `specs/001-link-folder-feeds/plan.md` (scope, pull request split, and D1–D11 from `specs/001-link-folder-feeds/spec.md`, highlighting D2, D3 and D5) and hand it to the contributor, who posts it. D1–D11 should be confirmed before T041 is merged
- [X] T002 Prepare a development instance as described under Prerequisites in `specs/001-link-folder-feeds/quickstart.md`: `3rdparty` submodule, PHP 8.3+, Node 24, SQLite and PostgreSQL, the `activity`, `notifications` and `groupfolders` apps, and a test source under a host name that resolves to a private address
- [X] T003 [P] Create a local HTTP test source in `apps/files/tests/Link/Fixtures/source-server.php` (redirects, false or missing `Content-Length`, chunked and gzip bodies, stalls, error statuses, `Content-Disposition`, and a log of received requests and headers), and a trait that starts and stops it in `apps/files/tests/Link/Fixtures/SourceServerTrait.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core changes, storage, limits and the safe source client that every story uses

**⚠️ CRITICAL**: No user story can begin until this phase is complete

### Core changes (`lib/private`)

- [X] T004 [P] Replace the secret in request URIs of the form `…/apps/files/api/v1/feeds/{id}/trigger/{secret}` before they are logged, in `lib/private/Log/LogDetails.php`. Cover URIs with and without `index.php`, with a web root, with a query, and with percent-encoded path characters in `tests/lib/Log/LogDetailsTest.php` (R14)
- [X] T005 [P] Leave the query out of the `http:request` event description in `lib/private/Http/Client/ClientService.php`. With diagnostics logging on, `getRequestTarget()` would otherwise write access keys from source addresses to the log (SC-011). Test in `tests/lib/Http/Client/ClientServiceTest.php`
- [X] T006 [P] Add the internal method `invalidateUser(string $uid): void` to `lib/private/User/Manager.php`, which drops the cached user object so that its enabled state is read again. Test in `tests/lib/User/ManagerTest.php` (R9)
- [X] T007 [P] Add the internal method `invalidateUserGroups(string $uid): void` to `lib/private/Group/Manager.php`, which drops the user's cached group list and the cached group objects that hold membership. Test in `tests/lib/Group/ManagerTest.php` (R9)

### Settings and storage

- [X] T008 [P] Register the six keys in `apps/files/lib/ConfigLexicon.php` and create the typed reader `apps/files/lib/Link/LinkSettings.php`. Use the types, defaults and ranges that data-model.md defines for `AppConfig.links_enabled`, `AppConfig.feeds_enabled`, `AppConfig.links_internal_hosts`, `AppConfig.links_max_size`, `AppConfig.links_daily_budget` and `AppConfig.feeds_min_interval`. Until T104 and T105, both switches default to `false`. Feeds count as enabled only if links are too; numbers outside the range are limited when read. Test in `apps/files/tests/Link/LinkSettingsTest.php`
- [X] T009 [P] Create the migration `apps/files/lib/Migration/Version4000Date20270104120000.php` for the tables `files_links`, `files_link_runs`, `files_link_slots` and `files_link_usage`, with the columns, keys and indexes defined in data-model.md
- [X] T010 Create the entities `apps/files/lib/Db/Link.php` and `apps/files/lib/Db/LinkRun.php` with `LinkMapper.php` and `LinkRunMapper.php` in the same folder, in the style of `apps/files/lib/Db/OpenLocalEditorMapper.php` (R20, after T009).
  - Link fields as defined in data-model.md: `Link.id`, `Link.user_id`, `Link.folder_id`, `Link.file_name`, `Link.url`, `Link.auth_type`, `Link.credentials`, `Link.state`, `Link.reason`, `Link.run_id`, `Link.file_id`, `Link.created_at`, `Link.finished_at`.
  - Run fields as defined in data-model.md: `Run.id`, `Run.kind`, `Run.feed_id`, `Run.user_id`, `Run.cause`, `Run.actor`, `Run.state`, `Run.result`, `Run.reason`, `Run.usage_day`, `Run.expected_size`, `Run.received`, `Run.reserved`, `Run.heartbeat_at`, `Run.started_at`, `Run.finished_at`.
  - `LinkMapper::finish()` sets the final state and clears `file_name`, `url`, `auth_type` and `credentials` in one statement. `LinkRunMapper` has conditional updates for the heartbeat, for `running → writing` and for closing a run, each reporting whether a row changed.
  - Test in `apps/files/tests/Link/LinkMapperTest.php` and `apps/files/tests/Link/LinkRunMapperTest.php`
- [X] T011 Create `apps/files/lib/Db/LinkUsageMapper.php` and `apps/files/lib/Link/TransferBudget.php` (after T008, T009) with fields as defined in data-model.md: `Usage.user_id`, `Usage.day`, `Usage.used`, `Usage.reserved`, `Usage.skip_notified`. Reserve with the single conditional `UPDATE` of R12; settle a run by moving actual bytes to `used` and releasing the rest; charge the day on which the run started; record but do not limit usage when the budget is 0; claim the daily skip notification with a conditional update. Test parallel reservations over several connections in `apps/files/tests/Link/TransferBudgetTest.php`, also on PostgreSQL
- [X] T012 Create `apps/files/lib/Db/LinkSlotMapper.php` and `apps/files/lib/Link/SlotManager.php` (after T009) with fields as defined in data-model.md: `Slot.user_id`, `Slot.slot`, `Slot.run_id`. Acquire by insert, treating a unique constraint violation as "taken"; release by run. Test in `apps/files/tests/Link/SlotManagerTest.php`, also on PostgreSQL

### Safe source client

- [X] T013 [P] Create `apps/files/lib/Link/Http/Origin.php` (scheme, host, effective port; host normalisation of R2: IDN to ASCII, lower case, no trailing dot; rejection of user info, percent-encoded hosts, non-canonical IPv4 forms and schemes other than `http`/`https`) and `apps/files/lib/Link/Http/UrlRedactor.php` (audit form as in `contracts/ui-and-events.md`, and source host only). Test in `apps/files/tests/Link/Http/OriginTest.php` and `UrlRedactorTest.php`
- [X] T014 [P] Create `apps/files/lib/Link/Http/HostResolver.php`, `AddressPolicy.php` and `AddressRefusedException.php` in the same folder. Implement the always-refused ranges and the internal/public classification of R3 with `IpAddressClassifier` and `HostnameClassifier`. If any resolved address is unacceptable, refuse the host. Every internal address is refused until T042 adds the list. All refusals, including failed resolution, raise the one exception with the FR-011 message. Test every range, IPv4 embedded in IPv6, and mixed answers in `apps/files/tests/Link/Http/AddressPolicyTest.php`
- [X] T015 Create `apps/files/lib/Link/Http/GuardedCurlHandler.php` as described in R2: resolve and check for every request, connect to a checked address through `CURLOPT_CONNECT_TO` with fresh, non-reused connections, try the next checked address if a connection fails, limit protocols to HTTP(S). Test in `apps/files/tests/Link/Http/GuardedCurlHandlerTest.php` that a name which changes its address between two requests is checked again, and that `allow_local_remote_servers` and `dns_pinning` do not change the result (after T014)
- [X] T016 [P] Create `apps/files/lib/Link/Http/MeteredSink.php`, a PSR-7 stream decorator that counts expanded bytes, updates a SHA-256, asks a reservation callback for budget in 8 MiB steps *before* accepting data when the size is unknown or was too low, enforces the maximum size, and calls a heartbeat callback every 30 seconds that can stop the transfer. Test in `apps/files/tests/Link/Http/MeteredSinkTest.php`. The callbacks keep it independent of `TransferBudget`, which `DownloadRunner` connects
- [X] T017 Create `apps/files/lib/Link/Http/SourceClient.php` and `apps/files/lib/Link/Http/DownloadException.php` (after T003, T013, T015, T016). The exception carries a reason from `Run.reason` as defined in data-model.md and never a previous exception (R15). Provide `download()` and the header-only `inspect()` for the dialog (`HEAD`, then an aborted `GET`).
  - Follow at most 5 redirects itself, each a fully checked request (R2).
  - Add `Authorization` per hop, only for the origin of the saved address (R4).
  - Apply the size, stall, connect and total time limits of R5, count the larger of wire and expanded bytes, and accept only status `200`.
  - Return the suggested name from `Content-Disposition`, else from the last path segment, made safe with `IFilenameValidator`.
  - Test against the fixture server in `apps/files/tests/Link/Http/SourceClientTest.php`: redirects, sign-in per hop, false and missing sizes, gzip expansion, stalls, `404`, and that no exception text or trace contains a secret
- [X] T018 Confirm on the instance from T002 that sources are reached through an outbound HTTP proxy with `CONNECT` to the checked IP address, and that a refused address never reaches the proxy. Record the outcome under R2 in `specs/001-link-folder-feeds/research.md`. If it fails, stop and report it; do not fall back to an unchecked connection

### Access

- [X] T019 Create `apps/files/lib/Link/FolderAccess.php` (after T006, T007) with `getMemberFolder(userId, folderId)` as the only membership decision (user enabled; folder with READ and CREATE), a variant that refreshes caches first as in R9, `isEncrypted()`, and `supportsFeeds()` based on the owner's node (R10). Test in `apps/files/tests/Link/FolderAccessTest.php`: owner, user share, group share, read-only share, file drop, expired share, disabled user, and changes made by another process after the caches were filled

**Checkpoint**: Safe downloads with limits work in tests; nothing is visible to users

---

## Phase 3: User Story 1 - Add a file from a link (Priority: P1) 🎯 MVP

**Goal**: *New → Add from link* downloads a file from a public address in the background, with progress and a notification

**Independent Test**: With feeds turned off and `links_enabled` set with `occ`, add a file from a public address. It arrives with the right name and content, a notification is sent, and the link row holds no address or sign-in details (quickstart scenario 1)

### Tests for User Story 1

> **NOTE: Write these tests FIRST and make sure they FAIL before the implementation**

- [X] T020 [P] [US1] Test new files in `apps/files/tests/Link/FileWriterTest.php`: next free name `name (2).ext`, full quota, blocked by a hook, no part file left after an error, and a write that is refused when access ended after the download
- [X] T021 [P] [US1] Test link runs in `apps/files/tests/Link/DownloadRunnerTest.php`: success, announced and actual size above the maximum, budget used up, feature turned off during the download, dead run that may not write, and in every case released slot, settled budget and no temporary file
- [X] T022 [P] [US1] Test `apps/files/tests/Link/LinkServiceTest.php`: validation, encrypted sign-in, and clearing of `url` and `credentials` for each end state
- [X] T023 [P] [US1] Test statuses, error codes and response bodies of the three link endpoints in `apps/files/tests/Controller/LinkControllerTest.php` against `specs/001-link-folder-feeds/contracts/ocs-api.md`
- [X] T024 [P] [US1] Write Vitest tests: menu conditions (permissions, public share, encrypted folder, capability) in `apps/files/src/newMenu/newFromLink.spec.ts`, and dialog rules (delayed check, name suggestion that does not replace the user's own input, errors) in `apps/files/src/components/Links/LinkDialog.spec.ts`

### Implementation for User Story 1

- [X] T025 [US1] Create `apps/files/lib/Link/FileWriter.php` for new files, following steps 1–5 of R7. It takes a callback that repeats the access check and confirms `running → writing` directly before the final move. Choose the free name under the lock, so that no existing file is replaced (FR-003)
- [X] T026 [P] [US1] Create `apps/files/lib/Link/LinkEvents.php` with the audit event `files.link.downloaded` and the notifications `link_done` and `link_failed`, and `apps/files/lib/Notification/LinkNotifier.php`, which renders them and throws `UnknownNotificationException` for other subjects. Register the notifier in `apps/files/lib/AppInfo/Application.php`. Texts and parameters as in `contracts/ui-and-events.md`; test in `apps/files/tests/Notification/LinkNotifierTest.php`
- [X] T027 [US1] Create `apps/files/lib/Link/DownloadRunner.php` with the eight steps from "A run from start to end" in plan.md, for links (after T025, T026). Set up the link user's filesystem and volatile active user and reset both in `finally` (R8). Check free temporary space first when the size is known (R6). A link that does not fit the budget ends as `failed` with reason `budget`
- [X] T028 [US1] Create `apps/files/lib/Link/LinkService.php` (check, add, list own links) and `apps/files/lib/BackgroundJob/RunLinkJob.php`, whose only argument is `linkId` (R11). Without a free slot the job ends and the link stays `queued`; releasing a slot adds the person's next waiting job (after T027)
- [X] T029 [US1] Create `apps/files/lib/BackgroundJob/DispatchFeedsJob.php` (every 60 s, time-sensitive), which adds jobs for links left in `queued` and closes runs without a heartbeat for 30 minutes, releasing slot and reservation and charging the bytes received. Create `apps/files/lib/BackgroundJob/CleanupLinksJob.php`, which removes ended links after one hour and runs and usage after 7 days. Register both in `apps/files/appinfo/info.xml`. Test in `apps/files/tests/BackgroundJob/DispatchFeedsJobTest.php` and `CleanupLinksJobTest.php` (after T028)
- [X] T030 [US1] Create `apps/files/lib/Listener/FeedUserListener.php`, which removes a user's one-off links and usage when the account is deleted (FR-049), and register it in `apps/files/lib/AppInfo/Application.php`. Test in `apps/files/tests/Listener/FeedUserListenerTest.php` (after T026, same registration file)
- [X] T031 [US1] Create `apps/files/lib/Controller/LinkController.php` with `POST /links/check`, `POST /links` and `GET /links` as in `contracts/ocs-api.md`, including the user rate limits (FR-013), and add the response types to `apps/files/lib/ResponseDefinitions.php`. Check folder membership before anything else (after T028)
- [X] T032 [P] [US1] Add `files.links` for logged-in users only to `apps/files/lib/Capabilities.php`, as in `contracts/ocs-api.md`. Test in `apps/files/tests/CapabilitiesTest.php`
- [X] T033 [P] [US1] Create the API client `apps/files/src/services/links.ts` with its types
- [X] T034 [US1] Create `apps/files/src/components/Links/LinkDialog.vue` and `SignInFields.vue` in the same folder: address, name, sign-in, check 500 ms after typing, **Add**, keyboard use and accessible names (after T033)
- [X] T035 [US1] Create the menu entry `apps/files/src/newMenu/newFromLink.ts`, which opens the dialog with `spawnDialog`, and register it in `apps/files/src/init.ts` when not on a public share (after T034)
- [X] T036 [US1] Create `apps/files/src/views/FilesHeaderLinks.vue` and register it with `registerFileListHeader` in `apps/files/src/init.ts`: one row per running link, polling every 3 seconds while there are any, failure reason, folder reload when a link finishes (R19; after T035). Test in `apps/files/src/views/FilesHeaderLinks.spec.ts`
- [X] T037 [US1] Create `build/integration/files_features/links-feeds.feature` and `build/integration/features/bootstrap/LinksFeedsContext.php`, and add the context to the `files` suite in `build/integration/behat.php`. Cover refusal of read-only members, non-members and guests, embedded user info, other schemes, and the internal-address message

**Checkpoint**: Story 1 works for public sources. It must not be released before story 2

---

## Phase 4: User Story 2 - Reach approved internal servers only (Priority: P1)

**Goal**: Administrators list internal hosts that links and feeds may reach; everything else internal stays unreachable

**Independent Test**: List one internal host, then try listed, unlisted, redirecting and re-pointed addresses. The access logs of the sources show that only the listed host was contacted (quickstart scenario 2)

### Tests for User Story 2

- [X] T038 [P] [US2] Test matching and rejected entries (FR-010, R3) in `apps/files/tests/Link/Http/InternalHostListTest.php`: `*.example.internal` against the domain itself, deeper hosts and similar endings; `*`, `*.internal`, IP addresses, ports, schemes and paths are rejected
- [X] T039 [P] [US2] Extend `apps/files/tests/Link/Http/AddressPolicyTest.php` and `SourceClientTest.php` in the same folder: listed host allowed; loopback, link-local and metadata addresses refused although listed; redirects from listed to unlisted and to listed hosts; host removed from the list between two runs; hosts-file fallback only for listed hosts
- [X] T040 [P] [US2] Test `PUT /links/settings` in `apps/files/tests/Controller/LinkSettingsControllerTest.php`: administrators only, rejected `entry` in the answer, nothing saved if one value is invalid

### Implementation for User Story 2

- [X] T041 [US2] Create `apps/files/lib/Link/Http/InternalHostList.php` for validating and matching entries, and use it in `apps/files/lib/Link/LinkSettings.php` so that invalid entries in `AppConfig.links_internal_hosts` (defined in data-model.md) are ignored when read
- [X] T042 [US2] Allow internal addresses for hosts that currently match the list in `apps/files/lib/Link/Http/AddressPolicy.php`, reading the list for every request and not once per run. Add the `gethostbynamel()` fallback for listed hosts in `apps/files/lib/Link/Http/HostResolver.php` (after T041)
- [X] T043 [US2] Create `apps/files/lib/Controller/LinkSettingsController.php` with `PUT /links/settings` for `internalHosts` (password confirmation, all-or-nothing) and add the audit event `files.links.settings_changed` to `apps/files/lib/Link/LinkEvents.php` (after T041)
- [X] T044 [US2] Create `apps/files/src/views/SettingsAdminLinks.vue` with the *Internal hosts* field and its warning text from `contracts/ui-and-events.md`, include it in `apps/files/src/views/SettingsAdmin.vue`, and provide its initial state in `apps/files/lib/Settings/AdminSettings.php`. Test in `apps/files/src/views/SettingsAdminLinks.spec.ts` (after T043)
- [X] T045 [US2] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php` with a listed test source: a complete link download, an unlisted host, and a redirect to an unlisted host. Bind the source to a non-loopback address of the machine, because loopback is always refused
- [X] T046 [US2] Create `tests/playwright/e2e/files/links-feeds.spec.ts` with a page object in `tests/playwright/support/sections/LinksFeedsPage.ts`: add a file from a listed source, change *Internal hosts* (in `admin-settings-links.spec.ts`, because the Playwright configuration runs tests of settings one at a time), and no menu entry on a public share

**Checkpoint**: With T097, T098 and T104, stories 1 and 2 can be released together

---

## Phase 5: User Story 3 - Keep a file up to date on a schedule (Priority: P1)

**Goal**: A feed fetches a file immediately and then on schedule, replaces only its own file, and keeps earlier content as versions

**Independent Test**: With `feeds_enabled` set by `occ`, create a feed on a changeable source. Run it with and without a change: file ID and share link stay, a version appears only after a change, and a broken transfer leaves the file untouched (quickstart scenario 3)

### Tests for User Story 3

- [X] T047 [P] [US3] Test `apps/files/tests/Link/ScheduleTest.php` with a fixed clock: each type, both daylight saving changes, missed times giving one run, minimum interval with the one-hour tolerance of R13, and a 24-hour minimum in spring
- [X] T048 [P] [US3] Extend `apps/files/tests/Link/FileWriterTest.php` for replacing: same file ID, a new version, mtime unchanged when content is unchanged, failure during a write on local and object storage, locked file, full owner quota, a creator without update permission on the share, and the creator as version author
- [X] T049 [P] [US3] Extend `apps/files/tests/Link/DownloadRunnerTest.php` for feeds: updated, unchanged, five failures, count reset, budget skip not counted, no overlapping runs, one waiting request with the latest values, feed edited, paused or deleted while queued or downloading, and creator without access before the start and before the write
- [X] T050 [P] [US3] Test `apps/files/tests/Link/FeedServiceTest.php`: create, list, unsupported folders, taken names, and an identical answer for a foreign and an unknown feed
- [X] T051 [P] [US3] Test `apps/files/tests/Listener/FeedNodeListenerTest.php`: file or folder deleted, restored from trash, renamed, moved out, folder moved to unsupported storage, and ownership transferred
- [X] T052 [P] [US3] Write Vitest tests for the dialog's feed mode in `apps/files/src/components/Links/LinkDialogFeed.spec.ts` and for feed entries in `apps/files/src/components/Links/FeedEntry.spec.ts`

### Implementation for User Story 3

- [X] T053 [US3] Create the migration `apps/files/lib/Migration/Version4000Date20270118120000.php` for `files_feeds`, and `apps/files/lib/Db/Feed.php` and `FeedMapper.php` in the same folder.
  - Fields as defined in data-model.md: `Feed.id`, `Feed.folder_id`, `Feed.file_id`, `Feed.owner_id`, `Feed.creator_id`, `Feed.name`, `Feed.file_name`, `Feed.url`, `Feed.auth_type`, `Feed.credentials`, `Feed.schedule_type`, `Feed.schedule_minute`, `Feed.schedule_weekday`, `Feed.timezone`, `Feed.next_run_at`, `Feed.last_scheduled_at`, `Feed.state`, `Feed.pause_reason`, `Feed.failure_count`, `Feed.content_hash`, `Feed.last_run_at`, `Feed.last_result`, `Feed.last_reason`, `Feed.last_size`, `Feed.trigger_secret`, `Feed.signing_secret`, `Feed.active_run_id`, `Feed.pending_at`, `Feed.pending_cause`, `Feed.pending_actor`, `Feed.pending_ip`, `Feed.pending_url`, `Feed.pending_name`, `Feed.created_at`, `Feed.updated_at`.
  - The mapper claims a feed with a conditional update on `active_run_id`, and replaces the pending request in one `UPDATE` (R11). Test in `apps/files/tests/Link/FeedMapperTest.php`, also on PostgreSQL
- [X] T054 [P] [US3] Create `apps/files/lib/Link/Schedule.php` with the next run, the effective interval and validation of the schedule object in `contracts/ocs-api.md` (R13)
- [X] T055 [P] [US3] Extend `apps/files/lib/Link/FileWriter.php` to replace the feed's file by `file_id` in the owner's view: hooks that create the version, exclusive lock, move, cache update (R7), and renaming the feed's own file in the same lock
- [X] T056 [P] [US3] Extend `apps/files/lib/Link/LinkEvents.php` and `apps/files/lib/Notification/LinkNotifier.php` with the audit events `files.feed.created`, `files.feed.run` and `files.feed.paused` (for automatic pauses), and the notifications `feed_failed`, `feed_paused_failures`, `feed_paused_moved` and `feed_skipped_budget` with the limits in `contracts/ui-and-events.md`
- [X] T057 [US3] Extend `apps/files/lib/Link/DownloadRunner.php` for feeds (after T053, T054, T055, T056).
  - Filesystem of the owner, volatile active user is the creator (R8); refresh `owner_id`; delete the feed if its folder is gone.
  - Refresh and check access at the start and directly before the write. If it is gone, pause with `creator_access` and discard the content.
  - Compare the hash before writing; apply the effects of each result from "Results and their effects" in data-model.md.
  - If the wanted name was taken, save the name actually used as `Feed.file_name`, so that later runs do not try to rename the file. A name from a trigger is never saved there.
  - Add a job if another request is waiting
- [X] T058 [US3] Create `apps/files/lib/Link/FeedService.php` with create, get, list and run now. Apply the rules under "Validation" for `files_feeds` in data-model.md to `Feed.url`, `Feed.name` and `Feed.file_name`; encrypt sign-in; request the first run immediately. Reject schedule type `trigger` until T076 (after T053, T054)
- [X] T059 [US3] Create `apps/files/lib/BackgroundJob/RunFeedJob.php` with only `feedId` as argument, and extend `apps/files/lib/BackgroundJob/DispatchFeedsJob.php` to mark due feeds as pending, add jobs for waiting feeds and release the claim of dead runs. Do nothing for feeds while the feature is off, but keep them (FR-051). Extend `apps/files/tests/BackgroundJob/DispatchFeedsJobTest.php` (after T057, T058)
- [X] T060 [US3] Create `apps/files/lib/Listener/FeedNodeListener.php` with the lifecycle of R16 and register it in `apps/files/lib/AppInfo/Application.php`. Renames made by a run itself must not be adopted as `Feed.file_name` (after T058, T056)
- [X] T061 [US3] Create `apps/files/lib/Controller/FeedController.php` with `GET /feeds`, `POST /feeds`, `GET /feeds/{id}` and `POST /feeds/{id}/run` as in `contracts/ocs-api.md`, and add the feed object to `apps/files/lib/ResponseDefinitions.php`. Test in `apps/files/tests/Controller/FeedControllerTest.php` that no response contains a password, token or signing secret (after T058)
- [X] T062 [US3] Create `apps/files/src/services/feeds.ts` and `apps/files/src/components/Links/ScheduleFields.vue`, and add **Keep this up to date** and **Create feed** to `apps/files/src/components/Links/LinkDialog.vue`. Disable it with an explanation if `feedsAvailable` is false; do not offer schedules shorter than the minimum; after creation open the Feeds tab
- [X] T063 [US3] Create `apps/files/src/sidebar/feedsTab.ts`, `apps/files/src/views/FeedsSidebarTab.vue` and `apps/files/src/components/Links/FeedEntry.vue`, and register the tab in `apps/files/src/init.ts` when not on a public share. Show the FR-036 fields, a slowed-down interval and **Run now**; refresh every 5 seconds while a run is pending or running (after T062)
- [X] T064 [US3] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php`: create, run with changed and unchanged content, share link shows the new content, deleted file removes the feed, and refusal on external storage

**Checkpoint**: Scheduled feeds work. `feeds_enabled` stays `false` by default, because feeds must not be released without story 6

---

## Phase 6: User Story 4 - Look after a team's feeds (Priority: P2)

**Goal**: Every folder member can edit, pause, resume and delete every feed without seeing or leaking sign-in details

**Independent Test**: One member creates a feed with sign-in. A second member edits its path, runs, pauses, resumes and deletes it (quickstart scenario 4)

### Tests for User Story 4

- [X] T065 [P] [US4] Extend `apps/files/tests/Link/FeedServiceTest.php`: sign-in kept for a changed path or query; `auth_required` for a changed scheme, host or port; "none" accepted; address checked on edit; `pending_url` cleared; run requested on resume if a time was missed; creator unchanged after edit, run and resume; file kept after deletion
- [X] T066 [P] [US4] Extend `apps/files/tests/Controller/FeedControllerTest.php`: for every feed endpoint, the answer to a non-member is identical to that for an unknown feed; `409` cases
- [X] T067 [P] [US4] Write Vitest tests for edit mode in `apps/files/src/components/Links/LinkDialogEdit.spec.ts`: "Saved — leave empty to keep", and the required choice once the origin differs

### Implementation for User Story 4

- [X] T068 [P] [US4] Add the audit events `files.feed.updated` (names of changed fields only), `files.feed.resumed`, `files.feed.deleted` and manual `files.feed.paused` to `apps/files/lib/Link/LinkEvents.php`, and remove a feed's notifications when it is resumed or deleted
- [X] T069 [US4] Add edit, pause, resume and delete to `apps/files/lib/Link/FeedService.php`, with the validation and state rules for `files_feeds` in data-model.md (FR-017, FR-034, FR-038). Pausing or deleting during a download stops it at the next heartbeat. A new `Feed.file_name` renames the file, using the next free name if it is taken (after T068)
- [X] T070 [US4] Add `PUT` and `DELETE /feeds/{id}` and `POST /feeds/{id}/pause` and `/resume` to `apps/files/lib/Controller/FeedController.php`, as in `contracts/ocs-api.md` (after T069)
- [X] T071 [US4] Add edit mode to `apps/files/src/components/Links/LinkDialog.vue` and `SignInFields.vue`, and Edit, Pause, Resume and Delete (with confirmation) and the pause reason to `apps/files/src/components/Links/FeedEntry.vue` (after T070)
- [X] T072 [US4] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php`: management by a second member, non-members and guests refused, and the source's request log showing no `Authorization` header after a change of origin

**Checkpoint**: Teams can look after feeds together

---

## Phase 7: User Story 5 - Start a run from a build system (Priority: P2)

**Goal**: One plain `curl` call starts a run, optionally with an artefact address and file name

**Independent Test**: Call the copied trigger URL with and without a body and check that the right artefact arrives; wrong secrets, foreign origins and wrong signatures start nothing (quickstart scenario 5)

### Tests for User Story 5

- [X] T073 [P] [US5] Test `apps/files/tests/Link/TriggerServiceTest.php`: order of checks from `contracts/trigger-endpoint.md`, origin, name, malformed and oversized bodies, signature including the empty body, reset, and that rejected calls do not use the feed's allowance
- [X] T074 [P] [US5] Test `apps/files/tests/Controller/FeedTriggerControllerTest.php`: every row of the response table, identical `404` answers, `multipart/form-data` refused, and `throttle()` only for unknown feed, wrong secret and wrong signature
- [X] T075 [P] [US5] Extend `apps/files/tests/Link/DownloadRunnerTest.php`: trigger address and name apply to one run only; the file is renamed and keeps its ID, also when content is unchanged; a taken name uses the next free one; the next run restores the saved name; `Feed.file_name` does not change

### Implementation for User Story 5

- [X] T076 [US5] Create `apps/files/lib/Link/TriggerService.php` (verify, limit per feed, accept; R14) and accept schedule type `trigger` in `apps/files/lib/Link/FeedService.php`. Create, reset and remove `Feed.trigger_secret`, and set, replace and remove `Feed.signing_secret`, as data-model.md defines for both fields. Add the audit event `files.feed.trigger_reset` to `apps/files/lib/Link/LinkEvents.php`
- [X] T077 [US5] Create `apps/files/lib/Controller/FeedTriggerController.php` with the attributes and raw body reading of R14, and its route in `apps/files/appinfo/routes.php` (after T076)
- [X] T078 [US5] Use `Feed.pending_url` and `Feed.pending_name` for one run in `apps/files/lib/Link/DownloadRunner.php`, and restore the saved name on the next run without a name (FR-043). The client IP is recorded in the audit log for triggered runs
- [X] T079 [US5] Add `POST /feeds/{id}/trigger-url`, `signingSecret` and `triggerUrl` to `apps/files/lib/Controller/FeedController.php`, as in `contracts/ocs-api.md` (after T076)
- [X] T080 [US5] Add *When triggered* and the signing secret to `apps/files/src/components/Links/ScheduleFields.vue`, and create `apps/files/src/components/Links/TriggerUrl.vue` for use in `FeedEntry.vue`: URL with copy button, `curl` example, **Reset URL** with confirmation, and the explanation from `contracts/ui-and-events.md`. Test in `apps/files/src/components/Links/TriggerUrl.spec.ts` (after T079)
- [X] T081 [US5] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php` with the calls of quickstart scenario 5, the 31st call within a minute, and a search of `nextcloud.log` and `audit.log` for the trigger secret

**Checkpoint**: Build systems can start runs

---

## Phase 8: User Story 6 - Stop feeds when their person goes (Priority: P2)

**Goal**: A feed pauses as soon as its creator loses access, members are told, and another member can take it over

**Independent Test**: Remove a creator's access in each supported way. Nothing more is written, members are notified, and resuming transfers the feed (quickstart scenario 6)

### Tests for User Story 6

- [X] T082 [P] [US6] Test `apps/files/tests/Listener/FeedAccessListenerTest.php` and `apps/files/tests/BackgroundJob/CheckFeedAccessJobTest.php`: share removed, reduced or expired; group left or deleted; access remaining through another share; account disabled and enabled again
- [X] T083 [P] [US6] Extend `apps/files/tests/Listener/FeedUserListenerTest.php`: feeds in the person's own folders are deleted, those in other folders pause and are not reassigned
- [X] T084 [P] [US6] Extend `apps/files/tests/Link/FeedServiceTest.php`: takeover after `creator_access`; takeover when a feed paused for another reason has a creator without access; budget of the new creator; sign-in kept
- [X] T085 [P] [US6] Test in `apps/files/tests/Link/AccessLossTest.php` that access removed over a separate connection during a download, after users, groups and mounts were cached, prevents the write (SC-009)

### Implementation for User Story 6

- [X] T086 [P] [US6] Add the notification `feed_paused_access` to all remaining members, with the exact text from `contracts/ui-and-events.md`, and the audit event `files.feed.taken_over` to `apps/files/lib/Link/LinkEvents.php` and `apps/files/lib/Notification/LinkNotifier.php`. Get users from `IShareManager::getAccessList()` and keep only those that `FolderAccess` confirms
- [X] T087 [US6] Create `apps/files/lib/BackgroundJob/CheckFeedAccessJob.php` (IDs only as arguments) and `apps/files/lib/Listener/FeedAccessListener.php` for the events and the legacy hook listed in R9, and register them in `apps/files/lib/AppInfo/Application.php`. Disabling an account pauses at once; the other events add the job (after T086)
- [X] T088 [US6] Extend `apps/files/lib/Listener/FeedUserListener.php` for feeds of deleted accounts, as in R16 (after T086)
- [X] T089 [US6] Add takeover to resume in `apps/files/lib/Link/FeedService.php` (FR-038), and check the creators' access when the feeds of a folder are listed (after T086)
- [X] T090 [US6] Show **Resume and take over** for `creator_access` in `apps/files/src/components/Links/FeedEntry.vue`, and extend `apps/files/src/components/Links/FeedEntry.spec.ts` (after T089)
- [X] T091 [US6] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php` with each way of losing access and the takeover
- [X] T092 [US6] Extend `tests/playwright/e2e/files/links-feeds.spec.ts`: create, edit, pause, resume and take over a feed

**Checkpoint**: With T105, feeds can be released

---

## Phase 9: User Story 7 - Control and audit use (Priority: P3)

**Goal**: Administrators change all limits and switches, and can see who set up what and what was fetched

**Independent Test**: Change each setting and confirm its effect, then find all actions in Activity and the audit log, without secrets (quickstart scenario 7)

### Tests for User Story 7

- [X] T093 [P] [US7] Extend `apps/files/tests/Controller/LinkSettingsControllerTest.php` and `apps/files/tests/Link/LinkSettingsTest.php` for all six settings: limits, all-or-nothing, audit event with old and new value
- [X] T094 [P] [US7] Test in `apps/files/tests/Link/FeatureSwitchTest.php` that no scheduled, queued, manual or triggered run starts while either switch is off, that endpoints answer `404`, and that feeds continue when it is turned on again
- [X] T095 [P] [US7] Test each subject, the filter setting and the creator as author in `apps/files/tests/Activity/LinkProviderTest.php`
- [X] T096 [P] [US7] Test totals, and that they contain no user, file or address, in `apps/files/tests/Link/LinkStatisticsTest.php`; test the 48-hour rule and the exclusion of feed writes in `apps/files/tests/Listener/LargeUploadListenerTest.php`

### Implementation for User Story 7

- [X] T097 [US7] Accept `linksEnabled`, `feedsEnabled`, `maxSize`, `dailyBudget` and `minInterval` in `apps/files/lib/Controller/LinkSettingsController.php`, with the ranges data-model.md defines for `AppConfig.links_max_size`, `AppConfig.links_daily_budget` and `AppConfig.feeds_min_interval`
- [X] T098 [US7] Add the other five settings to `apps/files/src/views/SettingsAdminLinks.vue` and `apps/files/lib/Settings/AdminSettings.php`, with the hints on temporary space and on background jobs that do not use cron. Extend `apps/files/src/views/SettingsAdminLinks.spec.ts` (after T097)
- [X] T099 [P] [US7] Create `apps/files/lib/Activity/LinkProvider.php` and `apps/files/lib/Activity/Settings/LinkActivity.php` with the subjects in `contracts/ui-and-events.md`, and register both in `apps/files/appinfo/info.xml`
- [X] T100 [US7] Publish the Activity events from `apps/files/lib/Link/LinkEvents.php` with `bulkPublish()` to everyone with access to the folder, including read-only members (R17). On a live instance with the `activity` app, confirm that a feed's change does not appear as an action of the folder owner, and record the outcome under R8 in `specs/001-link-folder-feeds/research.md` (after T099)
- [X] T101 [US7] Create the migration `apps/files/lib/Migration/Version4000Date20270201120000.php` and `apps/files/lib/Link/LinkStatistics.php`, with fields as defined in data-model.md: `Stats.day`, `Stats.metric`, `Stats.value`. Provide the FR-056 totals and remove rows after the period in data-model.md in `apps/files/lib/BackgroundJob/CleanupLinksJob.php`
- [X] T102 [US7] Create `apps/files/lib/Listener/LargeUploadListener.php` (R18), active only if `survey_client` is enabled, and register it in `apps/files/lib/AppInfo/Application.php` (after T101)
- [X] T103 [US7] Extend `build/integration/files_features/links-feeds.feature` and `LinksFeedsContext.php`: switches turned off and on, budget reached, and audit log entries for every action without password, token, signing secret or query values

**Checkpoint**: All stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Turn the features on by default and check the whole before release

- [X] T104 Set the default of `AppConfig.links_enabled` to the value in data-model.md, in `apps/files/lib/ConfigLexicon.php`, after quickstart scenarios 1 and 2 pass on a live instance. For a separate release of links, do this as soon as stories 1 and 2 and the settings tasks T097 and T098 are complete
- [X] T105 Set the default of `AppConfig.feeds_enabled` to the value in data-model.md, in `apps/files/lib/ConfigLexicon.php`, after quickstart scenarios 3, 4 and 6 pass on a live instance. For a separate release of feeds, do this as soon as stories 3, 4 and 6 are complete (after T104)
- [X] T106 Run `composer run openapi`, `composer run cs:check`, `composer run psalm`, `build/autoloaderchecker.sh`, `npm run lint` and `npm run test`; commit the regenerated `apps/files/openapi.json` and root `openapi.json`
- [X] T107 [P] Measure `apps/files/lib/BackgroundJob/DispatchFeedsJob.php` with 20,000 feeds on PostgreSQL and MySQL. Confirm that its queries use indexes, and that other people's due feeds start within 10 minutes while one person downloads a file of the maximum size (SC-003)
- [X] T108 [P] Review `apps/files/lib/Link/`, `apps/files/lib/Controller/FeedTriggerController.php` and `apps/files/lib/Controller/FeedController.php` against SC-007 to SC-011: every connection goes through `GuardedCurlHandler`, every endpoint checks membership first, and no secret reaches a log, exception or response. Give findings to the contributor, not to a public ticket
- [ ] T109 [P] Check the dialog, progress header, Feeds tab and settings section in `apps/files/src/` with keyboard only and a screen reader, in light and dark theme and on a narrow screen — *Open: only the pass with a real screen reader. Keyboard, focus, light and dark theme and a 360 px wide screen were checked in a browser*
- [X] T110 [P] Draft the text for the administration and user manuals, which are in a separate repository, and hand it to the contributor together with the documentation checklist entry of `.github/pull_request_template.md`: worker command, temporary space, proxies and `CONNECT`, trigger URLs in web server logs, LDAP cache delay, limits with AJAX and webcron, and the companion change in `survey_client`
- [X] T111 Run `apps/files/tests/Link` on SQLite, PostgreSQL and MySQL, `apps/files/tests` on SQLite, and `tests/lib/Log`, `tests/lib/User`, `tests/lib/Group` and `tests/lib/Http` on SQLite with `autotest.sh`
- [X] T112 Run all scenarios of `specs/001-link-folder-feeds/quickstart.md` on a live instance, including proxy, Team folders, end-to-end encryption and server-side encryption, and report failures with their output. The contributor repeats the main scenarios themselves, as `AGENTS.md` requires

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ──────────────► release of links
                              └─► US3 ─┬─► US4 ─► US6 ─► release of feeds
                                       └─► US5
         US7: settings after US2 · Activity after US3–US6 · telemetry after US3
         Polish: after all stories that are to be released
```

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | The list works in the source client alone; the acceptance test uses links |
| US3 | US1 | Extends `DownloadRunner`, `FileWriter`, `LinkEvents` and the dialog |
| US4 | US3 | Manages the feeds of story 3 |
| US5 | US3 | Starts the runs of story 3. T080 is easier after T071, because both change the feed entry |
| US6 | US3, and resume from US4 (T069) | Takeover is part of resuming. The checks before the start and before the write are already in T057 |
| US7 | US2 for settings; US3–US6 for the events shown in Activity | |

### Release gates

- `links_enabled` stays `false` until T104: stories 1 and 2 ship together, and T097 and T098 come with them, so that administrators can turn the feature off.
- `feeds_enabled` stays `false` until T105: feeds must not run without story 6.
- For testing before that: `php occ config:app:set files links_enabled --value=true --type=boolean`, and the same for `feeds_enabled`.

### Pull requests (as in plan.md)

| # | Tasks |
|---|---|
| 1 | T004–T007 |
| 2 | T003, T008, T013–T018, T038, T039, T041, T042 |
| 3 | T009–T012, T019, T020–T023, T025–T032, T037 |
| 4 | T024, T033–T036, T040, T043–T046, T093, T097, T098, T104 |
| 5 | T047–T051, T053–T061, T064, T065, T066, T068–T070, T072, T082–T089, T091 |
| 6 | T052, T062, T063, T067, T071, T090, T092, T105 |
| 7 | All of US5 |
| 8 | T094–T096, T099–T103, rest of Polish |

Pull request 5 is the largest. If it approaches several thousand lines, split it by story (3, 4, 6); `feeds_enabled` keeps the parts inactive.

### Within a story

Tests first and failing, then storage, services, jobs, API and UI. All Behat tasks share one feature file, as do the `Application.php` registrations, so these are never parallel.

### Parallel opportunities

- **Foundational**: T004–T007 (four core files), T008 with T009, and T013, T014 and T016. T011 and T012 can also run together once T008 and T009 are done.
- **After US1**: US2 and US3 can be done by different people, who both change `LinkEvents.php`.
- **After US3**: US4 and US5 on the server side; US6 follows T069.
- **US7**: T097 and T099 are independent of each other.

---

## Parallel Examples

```bash
# Foundational: core changes
Task: "T004 Redact the trigger secret in lib/private/Log/LogDetails.php"
Task: "T005 Leave the query out of the event in lib/private/Http/Client/ClientService.php"
Task: "T006 invalidateUser() in lib/private/User/Manager.php"
Task: "T007 invalidateUserGroups() in lib/private/Group/Manager.php"

# User Story 1: tests, then independent parts
Task: "T020 FileWriterTest"    Task: "T021 DownloadRunnerTest"
Task: "T022 LinkServiceTest"  Task: "T023 LinkControllerTest"   Task: "T024 Vitest"
Task: "T026 LinkEvents and LinkNotifier"   Task: "T032 Capabilities"   Task: "T033 links.ts"

# User Story 2: tests
Task: "T038 InternalHostListTest"  Task: "T039 AddressPolicyTest, SourceClientTest"  Task: "T040 LinkSettingsControllerTest"

# User Story 3: after the tests
Task: "T054 Schedule.php"   Task: "T055 FileWriter.php"   Task: "T056 LinkEvents.php"

# User Story 4: tests
Task: "T065 FeedServiceTest"  Task: "T066 FeedControllerTest"  Task: "T067 LinkDialogEdit.spec.ts"

# User Story 5: tests
Task: "T073 TriggerServiceTest"  Task: "T074 FeedTriggerControllerTest"  Task: "T075 DownloadRunnerTest"

# User Story 6: tests
Task: "T082 FeedAccessListenerTest"  Task: "T083 FeedUserListenerTest"  Task: "T085 AccessLossTest"

# User Story 7: independent parts
Task: "T097 LinkSettingsController.php"  Task: "T099 LinkProvider.php"
```

---

## Implementation Strategy

### MVP

1. Setup and Foundational, including the proxy check T018, which can still change the design.
2. Story 1, then **stop and validate** with quickstart scenario 1. This is the smallest version that can be demonstrated.
3. Story 2 and the settings tasks of story 7. This is the smallest version that can be **released**.

### Incremental delivery

1. Stories 1 and 2 → *Add from link* is released.
2. Stories 3, 4 and 6 → feeds are released.
3. Story 5 → build systems.
4. Rest of story 7 → Activity and telemetry.

If time runs short before feature freeze on 18 February 2027, story 5 and the telemetry tasks T101 and T102 can be postponed without affecting the others.

---

## Decisions Made While Generating Tasks

Nobody was available to answer questions, so these were decided here. They do not change the specification.

| Decision | Reason |
|---|---|
| Test tasks are included | Required by `AGENTS.md` and the plan's test strategy |
| Until story 2 is done, all internal addresses are refused | Story 1 can then be tested alone and is safe at every point |
| The settings screen starts with *Internal hosts* in story 2; the other settings belong to story 7 but are done before the first release | Follows the stories, while administrators can still turn the feature off from the first release |
| A one-off link that does not fit the budget ends as `failed` with reason `budget` | `skipped` is a result for feeds; `Link.state` has no such value, and the user must be told |
| If a feed's name was taken, the name actually used becomes its saved name | Otherwise each run would try to rename the file back |
| `DispatchFeedsJob` is created in story 1 | Waiting links and dead link runs need it as well |
| T005 adds a fourth core change that plan.md does not list | `ClientService` passes the full request target, including query values, to diagnostics logging |

## Notes

- Commit after each task or logical group, with Conventional Commits and the `Assisted-by` trailer.
- Stop at each checkpoint and test the story on its own.
- Tasks marked "extend" change a file from an earlier phase; check that its earlier tests still pass.
