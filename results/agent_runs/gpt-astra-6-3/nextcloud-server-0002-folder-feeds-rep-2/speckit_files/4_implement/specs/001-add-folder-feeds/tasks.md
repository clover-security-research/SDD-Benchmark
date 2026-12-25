<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Add from Link and Folder Feeds

Use [plan](plan.md), [specification](spec.md), [research](research.md), [records](data-model.md), [contracts](contracts/files.md) and [validation guide](quickstart.md). Paths start at repository root. Migration names assume Files 4.0.1. Align the version prefix with the actual app bump before coding. Field citations retain the prose labels under Records, including grouped fields.

## Format and path conventions

Sequential IDs indicate delivery order. [P] marks independent work within a batch after its prerequisites. Story numbers follow the spec, with all P1 work ahead of P2. Include SPDX headers and matching unit coverage for every logic change.

## Phase 1: Setup

- [X] T001 [P] Review the publication sequence in `apps/dav/lib/Connector/Sabre/File.php` and version hooks in `apps/files_versions/lib/AppInfo/Application.php` against research.md. Identify safe storage support and prepare the plan's maintainer discussion on publication and reporting before coding.
- [X] T002 [P] Prepare the disposable instance, separate databases, accounts, HTTP fixtures and cron workers from `specs/001-add-folder-feeds/quickstart.md`. Confirm baseline build and test commands.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Cover alias grants, public denial, backing mounts and folder/object mismatches in `apps/files/tests/Service/FolderAccessTest.php`.
- [X] T004 [P] Cover policy defaults, exact and wildcard hosts, mixed address results, proxy enforcement, redirects, login isolation and header-only probes in `apps/files/tests/Service/LinkClientTest.php`.
- [X] T005 [P] Exercise concurrent reservations, inaccurate lengths, midnight, interruption and abandoned work on both databases in `apps/files/tests/Integration/TransferUsageTest.php`.
- [X] T006 [P] Create a versioned migration at `apps/files/lib/Migration/Version4001Date20261225120000.php` and bump `apps/files/appinfo/info.xml` for portable tables, keys, indexes and publication journal per data-model.md `Feed.ID`, `Feed.folder node ID`, `Feed.nullable unique target node ID`, `Feed.creator UID and display snapshot`, `Feed.label`, `Feed.saved filename`, `Feed.encrypted source and login`, `Feed.auth method`, `Feed.origin`, `Feed.schedule kind/day/time`, `Feed.next due`, `Feed.state/reason`, `Feed.generation`, `Feed.failure streak`, `Feed.last successful SHA-256 and size`, `Feed.last run ID`, `Feed.optional trigger digest (unique)`, `Feed.encrypted capability and signing key` `Import.ID`, `Import.requester UID`, `Import.folder ID`, `Import.encrypted source/login`, `Import.validated name and progress` `Run.ID`, `Run.exactly one feed or import reference`, `Run.sequence`, `Run.generation`, `Run.initiating kind and UID or client IP`, `Run.responsible UID`, `Run.encrypted effective request`, `Run.timestamps`, `Run.lease`, `Run.bytes`, `Run.result`, `Run.safe reason and actual filename`, `Run.scheduled occurrence key` `Usage.unique (UID,local date)`, `Usage.consumed and reserved bytes`.
- [X] T007 [P] Implement live mounted-tree eligibility, folder scoping, owner lookup and separate recurring capabilities in `apps/files/lib/Service/FolderAccess.php` following research.md.
- [X] T008 [P] Define install and upgrade defaults in `apps/files/lib/ConfigLexicon.php` and validate the complete admin contract including normalized host patterns in `apps/files/lib/Service/LinkPolicy.php`.
- [X] T009 [P] Implement encrypted source snapshots, explicit authentication modes, safe origin projection and sanitized errors in `apps/files/lib/Service/LinkSecrets.php` per data-model.md `Feed.encrypted source and login`, `Feed.auth method`, `Feed.origin` `Run.encrypted effective request`.
- [X] T010 Implement conditional reservations, preflight, per-read settlement, rollover and recovery in `apps/files/lib/Db/TransferUsage.php` per data-model.md `Usage.unique (UID,local date)`, `Usage.consumed and reserved bytes`.
- [X] T011 Implement research.md transport in `apps/files/lib/Service/LinkClient.php` for probes and downloads including pinned routing, proxy checks, HEAD fallback, timeouts, relative hops, per-origin authentication and FR-16 denial text.
- [X] T012 Stream bounded reads through usage accounting into private hashed staging with live policy checks and unconditional cleanup in `apps/files/lib/Service/TransferStream.php`.
- [X] T013 Cover duplicate dispatch, stale leases, crash recovery, ordered claims and independent workers in `apps/files/tests/Integration/TransferQueueTest.php`.
- [X] T014 Implement durable enqueue, ordered renewable claims, generation fencing, journal reconciliation and terminal secret removal in `apps/files/lib/Db/TransferQueue.php` per data-model.md `Run.ID`, `Run.exactly one feed or import reference`, `Run.sequence`, `Run.generation`, `Run.initiating kind and UID or client IP`, `Run.responsible UID`, `Run.encrypted effective request`, `Run.timestamps`, `Run.lease`, `Run.bytes`, `Run.result`, `Run.safe reason and actual filename`, `Run.scheduled occurrence key`.
- [X] T015 Wire ID-only workers, missed dispatch recovery and daily usage pruning in `apps/files/lib/BackgroundJob/TransferJob.php`, `apps/files/lib/BackgroundJob/TransferScan.php`, `apps/files/lib/BackgroundJob/UsageCleanup.php` and `apps/files/appinfo/info.xml`. Recheck eligibility and switches before fetching and publishing. Keep network I/O outside transactions.
- [X] T016 Define authenticated member guards, safe status mapping, no-store responses and shared capability types in `apps/files/lib/Controller/FolderTransferController.php` and `apps/files/lib/ResponseDefinitions.php` per contracts/files.md.
- [X] T017 Persist sanitized lifecycle and attempt events with mutations and retry post-commit delivery by event ID in `apps/files/lib/Service/TransferEvents.php` and a versioned migration at `apps/files/lib/Migration/Version4001Date20261225120001.php`. Test redaction and deduplication in `apps/files/tests/Service/TransferEventsTest.php`.

**Checkpoint** Verify access, transport, accounting and queue tests before enabling any story.

## Phase 3: User Story 1 - Import a file directly (P1, MVP)

**Goal** Save a remote file without staying on the page.
**Independent test** Import a drawing twice, navigate away and compare both copies. Invalid login leaves only a failure notice.

### Tests

- [X] T018 [P] [US1] Cover link-check, imports POST/GET, requester isolation, capabilities and contract errors in `apps/files/tests/Controller/FolderTransferControllerTest.php`.
- [X] T019 [P] [US1] Cover suggestion precedence, stale responses, manual names, login modes and progress cleanup in `apps/files/src/components/LinkImportDialog.spec.ts`.
- [X] T020 [P] [US1] Exercise conflicting names, revoked access, quota, staging failure and terminal cleanup in `apps/files/tests/Integration/LinkImportTest.php`.

### Implementation

- [X] T021 [US1] Implement HTTP(S) and single-name validation, attachment and decoded path suggestions in `apps/files/lib/Service/LinkInput.php`.
- [X] T022 [US1] Persist one-off work atomically, scope progress and erase terminal settings in `apps/files/lib/Db/LinkImportMapper.php` per data-model.md `Import.ID`, `Import.requester UID`, `Import.folder ID`, `Import.encrypted source/login`, `Import.validated name and progress`.
- [X] T023 [US1] Add locked first-free publication with quota, permission checks and rollback in `apps/files/lib/Service/TransferPublisher.php`. Connect imports to `apps/files/lib/BackgroundJob/TransferJob.php` and emit completion evidence.
- [X] T024 [US1] Register requester success and safe failure notifications in `apps/files/lib/Notification/TransferNotifier.php` and `apps/files/lib/AppInfo/Application.php`.
- [X] T025 [US1] Expose attributed link-check, import submission, pending list and GET feeds capabilities routes in `apps/files/lib/Controller/FolderTransferController.php` per contracts/files.md.
- [X] T026 [US1] Build localized keyboard-accessible input, debounced checks, typed-name retention and authentication controls in `apps/files/src/components/LinkImportDialog.vue` and `apps/files/src/services/linkImports.ts`.
- [X] T027 [US1] Register New → Add from link via `apps/files/src/newMenu/addFromLink.ts` and `apps/files/src/init.ts` across signed-in upload surfaces including Smart Picker and references. Hide on public pages. Poll, announce, restore and remove transient rows via `apps/files/src/store/linkImports.ts` and `apps/files/src/views/FilesList.vue`.

## Phase 4: User Story 2 - Keep a shared report current (P1)

**Goal** Schedule updates to one recoverable file.
**Independent test** Share the immediate daily output. Verify identical bytes leave timestamps and versions stable and changed bytes preserve references and restore the prior edition.

### Tests

- [X] T028 [P] [US2] Test create, direct list and cursor history contracts, schedule validation and excluded mounts in `apps/files/tests/Controller/FeedControllerTest.php`.
- [X] T029 [P] [US2] Test DST, collapsed ticks, duplicate scans and parallel feeds in `apps/files/tests/Service/FeedScheduleTest.php`.
- [ ] T030 [P] [US2] Verify stable IDs, shares, favourites, versions, rollback, folder moves and deletion during staging in `apps/files/tests/Integration/FeedPublicationTest.php`.

### Implementation

- [X] T031 [US2] Implement local hourly, daily and weekly boundaries, minimum interval suppression and recovery in `apps/files/lib/Service/FeedSchedule.php`.
- [X] T032 [US2] Create feed and first run atomically, resolve direct rows and paginate outcomes in `apps/files/lib/Db/FeedMapper.php` per data-model.md `Feed.ID`, `Feed.folder node ID`, `Feed.nullable unique target node ID`, `Feed.creator UID and display snapshot`, `Feed.label`, `Feed.saved filename`, `Feed.encrypted source and login`, `Feed.auth method`, `Feed.origin`, `Feed.schedule kind/day/time`, `Feed.next due`, `Feed.state/reason`, `Feed.generation`, `Feed.failure streak`, `Feed.last successful SHA-256 and size`, `Feed.last run ID`, `Feed.optional trigger digest (unique)`, `Feed.encrypted capability and signing key` `Run.ID`, `Run.exactly one feed or import reference`, `Run.sequence`, `Run.generation`, `Run.initiating kind and UID or client IP`, `Run.responsible UID`, `Run.encrypted effective request`, `Run.timestamps`, `Run.lease`, `Run.bytes`, `Run.result`, `Run.safe reason and actual filename`, `Run.scheduled occurrence key`.
- [X] T033 [US2] Extend `apps/files/lib/BackgroundJob/TransferScan.php` with indexed five-minute batches and unique due occurrences independent of immediate runs.
- [X] T034 [US2] Extend `apps/files/lib/Service/TransferPublisher.php` and `apps/files/lib/BackgroundJob/TransferJob.php` with locked target identity, saved first allocation, digest comparison, version-safe in-place replacement, name restoration and journal recovery. Fail closed on unsafe storage or later collisions.
- [X] T035 [US2] Register target deletion cancellation and moved-out protection by node ID in `apps/files/lib/Listener/FeedNodeListener.php` and `apps/files/lib/AppInfo/Application.php`. Retain folder history on moves.
- [X] T036 [US2] Implement create and history attributes in `apps/files/lib/Controller/FeedController.php` and populate GET feeds in `apps/files/lib/Controller/FolderTransferController.php` with safe contract fields.
- [X] T037 [US2] Add eligible Keep this up to date controls to `apps/files/src/components/LinkImportDialog.vue` and register localized folder-only rows, next times and history in `apps/files/src/sidebar/FeedsTab.vue`, `apps/files/src/main-sidebar.ts` and `apps/files/src/init.ts` across authenticated contexts.

## Phase 5: User Story 3 - Maintain a colleague's feed (P1)

**Goal** Separate management from transfer responsibility.
**Independent test** Edit and run as another uploader, check original billing, remove grants one by one and confirm explicit takeover. Verify reader denial and fifth-failure pause.

### Tests

- [X] T038 [P] [US3] Test PATCH, pause, resume, manual enqueue and delete contracts including stale edits and secret retention in `apps/files/tests/Controller/FeedControllerTest.php`.
- [ ] T039 [P] [US3] Exercise group grants, account loss, queued cancellations, restored access, takeover, skip and failure transitions in `apps/files/tests/Service/FeedLifecycleTest.php`.

### Implementation

- [X] T040 [US3] Implement serialized changes, origin-sensitive credential retention, pause fencing, ordinary resume, takeover, immediate ordered runs and file-preserving deletion in `apps/files/lib/Service/FeedLifecycle.php` per data-model.md Transitions.
- [X] T041 [US3] Register account and sharing listeners in `apps/files/lib/Listener/FeedAccessListener.php` and `apps/files/lib/AppInfo/Application.php`. Reconcile all feeds every five minutes in `apps/files/lib/BackgroundJob/TransferScan.php`, including paused and unscheduled feeds.
- [X] T042 [US3] Apply outcome streaks and eligibility transitions in `apps/files/lib/BackgroundJob/TransferJob.php`. Deliver deduplicated failure, owner, skip and remaining-member takeover notices via `apps/files/lib/Notification/TransferNotifier.php` per FR-11–12.
- [X] T043 [US3] Bind guarded management routes and lifecycle events in `apps/files/lib/Controller/FeedController.php` preserving actor and responsible UID separately.
- [X] T044 [US3] Add edit, saved-login hint, pause, confirmed takeover, resume, run and delete controls with refreshed state in `apps/files/src/sidebar/FeedsTab.vue` and `apps/files/src/components/LinkImportDialog.vue`.

## Phase 6: User Story 5 - Control access and costs (P1)

**Goal** Enforce administrator policy and account for transfers.
**Independent test** Allow one internal domain, deny another, race downloads against a small budget and disable pending work. Verify notices, retained configurations and attributed audit entries.

### Tests

- [X] T045 [P] [US5] Test admin GET/PUT authorization, atomic validation, switch precedence and pending cancellation in `apps/files/tests/Controller/LinkSettingsControllerTest.php`.
- [X] T046 [P] [US5] Test member visibility, actor attribution, skip evidence and secret exclusion in `apps/files/tests/Integration/TransferEvidenceTest.php`.
- [X] T047 [P] [US5] Verify consent, metric denominators, median, repeat window and purge in `apps/files/tests/Service/TransferReportingTest.php`.

### Implementation

- [X] T048 [US5] Expose admin-only settings attributes in `apps/files/lib/Controller/LinkSettingsController.php`. Apply atomic updates through `apps/files/lib/Service/LinkPolicy.php`, cancel disabled work, recalculate suppressed schedules and emit changed fields.
- [X] T049 [US5] Supply effective initial state in `apps/files/lib/Settings/AdminSettings.php` and implement localized switches, decimal limits, interval and host validation in `apps/files/src/views/SettingsAdmin.vue`.
- [X] T050 [US5] Publish FR-19 folder events with current membership filtering in `apps/files/lib/Activity/TransferProvider.php` and dispatch FR-20 CriticalActionPerformedEvent with sanitized origin, initiator, bytes, results and sign-in change marker in `apps/files/lib/Service/TransferEvents.php`. Register integrations in `apps/files/lib/AppInfo/Application.php`.
- [X] T051 [US5] Add consent-scoped storage via a versioned migration at `apps/files/lib/Migration/Version4001Date20261225120002.php` and ordinary upload tracking in `apps/files/lib/Listener/UploadReportingListener.php` per data-model.md `Reporting.daily link count`, `Reporting.active inventory by schedule`, `Reporting.runs`, `Reporting.exact median from completed transfer sizes`, `Reporting.unchanged fraction of completed feed downloads`, `Reporting.keyed folder/name digest and last time`.
- [X] T052 [US5] Implement daily aggregation, sample expiry, opt-out clearing and totals-only reporting to an opted-in provider in `apps/files/lib/Service/TransferReporting.php` and `apps/files/lib/BackgroundJob/ReportingJob.php`. Register job and listener in `apps/files/appinfo/info.xml` and `apps/files/lib/AppInfo/Application.php`. Send nothing without a provider.

## Phase 7: User Story 4 - Publish on build completion (P2)

**Goal** Queue one update from a build without a session.
**Independent test** Compare unsigned and signed empty and override calls, then run normally. Verify defaults return and rejected or throttled requests enqueue nothing.

### Tests

- [X] T053 [P] [US4] Cover all external POST statuses, exact bytes, duplicate keys, cross-client throttling and durable acceptance in `apps/files/tests/Controller/FeedTriggerControllerTest.php`.
- [X] T054 [P] [US4] Test override isolation, origin login removal, collision races, deletion and restored names in `apps/files/tests/Integration/TriggeredFeedTest.php`.

### Implementation

- [X] T055 [US4] Add triggered creation and edit with no due time, random capability generation, confidential lookup, signing retention and clearing in `apps/files/lib/Service/FeedLifecycle.php` and `apps/files/lib/Db/FeedMapper.php` per research.md and data-model.md `Feed.optional trigger digest (unique)`, `Feed.encrypted capability and signing key`.
- [X] T056 [US4] Implement atomic sliding call accounting in `apps/files/lib/Db/TriggerWindow.php` with a versioned migration at `apps/files/lib/Migration/Version4001Date20261225120003.php`. Count resolved calls before validation and expire old entries.
- [X] T057 [US4] Implement the sole sessionless POST in `apps/files/lib/Controller/FeedTriggerController.php` per contracts/files.md. Enforce availability, raw-body signature before parsing, strict overrides, destination and collision checks, trusted IP audit and durable ordered enqueue.
- [X] T058 [US4] Apply run-only snapshots and recheck name conflicts in `apps/files/lib/BackgroundJob/TransferJob.php` and `apps/files/lib/Service/TransferPublisher.php`. Suppress sensitive paths and bodies in diagnostics.
- [X] T059 [US4] Expose When triggered, Advanced signing controls and member-only copy action in `apps/files/src/components/LinkImportDialog.vue` and `apps/files/src/sidebar/FeedsTab.vue`. Extend `apps/files/lib/Controller/FeedController.php` and `apps/files/lib/Controller/FolderTransferController.php` for safe triggered fields.

## Phase 8: Polish and cross-cutting concerns

- [X] T060 [P] Cover keyboard flows, embedded entry points, public exclusion and lifecycle actions in `cypress/e2e/files/folderFeeds.cy.ts` and `apps/files/src/sidebar/FeedsTab.spec.ts`.
- [X] T061 [P] Regenerate affected API schemas from `apps/files/lib/ResponseDefinitions.php` and controller attributes. Compare `apps/files/openapi.json` with contracts/files.md and verify secret-free examples.
- [ ] T062 Run `build/autoloaderchecker.sh` after new PHP files, check SPDX and translations, run the build, Vitest, Cypress and both database suites per `specs/001-add-folder-feeds/quickstart.md`. Resolve regressions.
- [ ] T063 Execute live scenarios 1–6 in `specs/001-add-folder-feeds/quickstart.md` including proxy log redaction, bounded memory, timing, usability and zero-violation gates. Record contributor verification and schedule SC-05 comparison for the first full quarter after release.
## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US5 → US4 → final validation.

US2 reuses import staging and publication. US3 requires persisted feeds. US5 settings and reporting can start against the foundation, with lifecycle evidence verified after US3. US4 needs US3 management and US5 policy enforcement. This order keeps the trigger route closed until its controls are available.

Within each phase write the listed tests first, then implement in ID order and rerun the independent scenario before moving on. Serialize changes to shared workers, controllers and Vue components.

## Parallel examples by story

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T018 route tests, T019 dialog tests and T020 import integration tests |
| US2 | T028 contract tests, T029 calendar tests and T030 publication tests |
| US3 | T038 management contracts alongside T039 responsibility transitions |
| US5 | T045 admin contracts, T046 evidence checks and T047 reporting fixtures |
| US4 | T053 endpoint tests alongside T054 worker integration tests |

## Implementation strategy

Demonstrate US1 after T027 on a disposable instance. Keep the MVP internal until administrator controls and evidence are verified. Review the transfer foundation and imports first, then recurring lifecycle and triggers, with reporting and integrations in focused changes. Include tests with each change. Repeat the applicable quickstart scenarios at every increment and obtain human live validation before submission.
