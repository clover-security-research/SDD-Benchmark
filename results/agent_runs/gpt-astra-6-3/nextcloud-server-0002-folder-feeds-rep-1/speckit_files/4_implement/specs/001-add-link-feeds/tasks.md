---
description: "Implementation tasks for Add from Link and Folder Feeds"
---
<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Add from Link and Folder Feeds

**Input** [Plan](plan.md), [stories](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/files.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within a ready group. Story numbers follow spec.md. Model citations use the record and column descriptions in the model table, with grouped fields expanded below. Write the acceptance and branch tests first as required by the scenarios, quickstart and repository guidelines. Run each group before and after implementation. Include SPDX headers and localize all UI strings.

## Phase 1: Setup

- [X] T001 Confirm the Files version and migration sequence in apps/files/appinfo/info.xml and the route conventions in apps/files/lib/Controller/ConversionApiController.php. Check the disposable Nextcloud 36 environment against specs/001-add-link-feeds/quickstart.md.
- [X] T002 [P] Prepare controlled HTTP fixtures for headers, redirects, authentication, mutable bytes and interrupted streams in tests/playwright/support/linkSource.ts.
- [X] T003 [P] Prepare shared multi-grant, reader, public, Team and external folder fixtures in apps/files/tests/Service/LinkFolderFixture.php.

## Phase 2: Foundational prerequisites

- [ ] T004 [P] Test migrations, uniqueness, competing claims, midnight reservations and replay after crashes in apps/files/tests/Db/TransferMapperTest.php.
- [X] T005 [P] Test current grants, wrapped mounts, operation rights, switches and configuration boundaries in apps/files/tests/Service/TransferPolicyTest.php.
- [ ] T006 [P] Test connection policy, proxy enforcement, redirects, credential scope, announced and streamed limits and cleanup in apps/files/tests/Service/LinkRetrievalTest.php.
- [ ] T007 [P] Test rollback, quota, locks, stale workers, event replay and terminal cleanup in apps/files/tests/Service/TransferWorkerTest.php.
- [X] T008 Add portable tables, keys and indexes for all persistent records per data-model.md in apps/files/lib/Migration/Version4000Date20261224212021.php and advance apps/files/appinfo/info.xml for upgrade discovery. Verify the migration prefix against T001.
- [X] T009 [P] Declare typed defaults in apps/files/lib/ConfigLexicon.php and validate effective policy in apps/files/lib/Service/TransferSettings.php per contracts/files.md and data-model.md (Settings.switches, Settings.host rules, Settings.limits, Settings.reporting consent, Settings.revision).
- [X] T010 [P] Resolve signed-in Upload through all mounts and verify node rights and feed eligibility in apps/files/lib/Service/LinkAccess.php per data-model.md (Membership.User ID, Membership.folder node ID, Membership.owner, Membership.effective permissions across current mounts, Membership.storage type, Membership.account state).
- [X] T011 [P] Implement typed enqueue, exclusive FIFO claims, lease fencing and terminal transitions in apps/files/lib/Db/RunMapper.php per data-model.md (Run.ID, Run.feed or import reference, Run.sequence, Run.revision, Run.origin, Run.actor or client address, Run.responsible UID, Run.encrypted overrides, Run.enqueue, Run.start, Run.end, Run.state, Run.bytes, Run.estimate, Run.result code, Run.file ID, Run.worker lease, Run.publication journal).
- [X] T012 [P] Implement atomic estimate, extension, local rollover and idempotent settlement in apps/files/lib/Db/UsageMapper.php per data-model.md (Usage.UID, Usage.local date, Usage.consumed bytes, Usage.reserved bytes, Usage.per-run reservation, Usage.settled offset).
- [X] T013 [P] Persist sanitized events with each transition and retry delivery independently in apps/files/lib/Db/TransferEventMapper.php and apps/files/lib/BackgroundJob/DeliverTransferEvents.php per data-model.md (Events.run/change summaries, Events.stable IDs, Events.delivery status per consumer).
- [X] T014 Implement preview and download transport in apps/files/lib/Service/LinkRetrieval.php following research.md including per-hop DNS binding, proxy checks, origin-bound authorization, redirect ceiling and bounded hashed staging with T012 accounting.
- [ ] T015 Implement name validation, suggestion fallback, locked suffix allocation and journaled hook-aware finalization in apps/files/lib/Service/LinkPublisher.php following research.md. Verify identity, etag, quota and rights before writes and roll back failed publication.
- [X] T016 Wire ID-only dispatch, current policy and permission checks before fetch and commit, progress, recovery before retry, terminal cleanup and daily usage expiry in apps/files/lib/BackgroundJob/TransferWorker.php and apps/files/lib/BackgroundJob/TransferMaintenance.php. Register maintenance and event jobs in apps/files/appinfo/info.xml independently of switches.

**Checkpoint** Verify T004–T007 on isolated databases before story work.

## Phase 3: User Story 1 - Save a remote file directly (P1, MVP)

**Goal** Submit a durable import from Files. **Independent test** Import the drawing twice, leave during the second transfer and check numbered copies, notifications and absence of partials after interruption.

### Tests
- [X] T017 [P] [US1] Cover preview, submission and requester-only status responses and all denial paths from contracts/files.md in apps/files/tests/Controller/LinkImportControllerTest.php.
- [X] T018 [P] [US1] Test name precedence, protected payload disposal and notification outcomes in apps/files/tests/Service/LinkImportTest.php.
- [ ] T019 [P] [US1] Test stale previews, name edits, auth and progress errors in apps/files/src/components/LinkImport.spec.ts and the independent walkthrough across menu contexts in tests/playwright/e2e/files/linkImport.spec.ts.

### Implementation
- [X] T020 [US1] Create the requester-bound record and run atomically and erase protected payloads on termination in apps/files/lib/Db/ImportMapper.php per data-model.md (Import.ID, Import.requester UID, Import.folder ID, Import.resolved basename, Import.encrypted URL, Import.optional auth, Import.run ID).
- [X] T021 [US1] Connect preview, submission, worker execution and progress lookup to shared services in apps/files/lib/Service/LinkImport.php and apps/files/lib/BackgroundJob/TransferWorker.php. Emit import and outcome events.
- [X] T022 [US1] Expose folder-scoped OCS preview, imports and status with contract errors in apps/files/lib/Controller/LinkImportController.php.
- [X] T023 [P] [US1] Deliver requester success, safe failure and allowance notices in apps/files/lib/Notification/TransferNotifier.php and register in apps/files/lib/AppInfo/Application.php.
- [X] T024 [P] [US1] Build the typed client and debounced dialog with auth, editable suggestion and refusal feedback in apps/files/src/services/linkImports.ts and apps/files/src/components/LinkImport.vue.
- [X] T025 [US1] Register the authorized action in apps/files/src/init.ts and apps/files/src/newMenu/addFromLink.ts. Render transient progress, stop polling on navigation and refresh on success via apps/files/src/store/linkImports.ts and apps/files/src/views/FilesList.vue. Check public and embedded consumers.

## Phase 4: User Story 2 - Keep one shared report current (P1)

**Goal** Schedule stable deliveries. **Independent test** Create a daily feed and alternate identical and changed reports 20 times. Check first run, tab, references, mtime and versions.

### Tests
- [X] T026 [P] [US2] Test create/list contracts, sort, redaction, unsupported mounts and immediate enqueue in apps/files/tests/Controller/FeedControllerTest.php.
- [ ] T027 [P] [US2] Cover DST, raised minimum, missed slots, FIFO recovery, digest comparison, failure streaks and deletion races in apps/files/tests/Service/FeedDeliveryTest.php.
- [X] T028 [P] [US2] Test schedule controls and summary fields in apps/files/src/sidebar/Feeds.spec.ts and stable delivery in tests/playwright/e2e/files/feedDelivery.spec.ts.

### Implementation
- [X] T029 [US2] Persist encrypted feeds and bind first delivery under lock in apps/files/lib/Db/FeedMapper.php per data-model.md (Feed.ID, Feed.folder ID, Feed.target ID, Feed.fixed basename, Feed.creator UID, Feed.account-loss flag, Feed.encrypted source, Feed.credentials, Feed.auth type, Feed.bound origin, Feed.schedule kind, Feed.local time, Feed.weekday, Feed.next due, Feed.revision, Feed.pause reason, Feed.streak, Feed.last success digest, Feed.last success bytes, Feed.last attempt summary).
- [X] T030 [US2] Compute instance-zone slots and enforce minimums per research.md in apps/files/lib/Service/FeedSchedule.php. Register bounded minute scans with coalescing and slot deduplication in apps/files/lib/BackgroundJob/CheckFeeds.php and apps/files/appinfo/info.xml.
- [X] T031 [US2] Implement creator-charged delivery in apps/files/lib/Service/FeedDelivery.php and apps/files/lib/BackgroundJob/TransferWorker.php. Skip identical writes, update changed nodes in place, fence revisions and commit digest, streak, pause and outcome events atomically.
- [X] T032 [US2] Follow moves and remove feeds on confirmed target deletion in apps/files/lib/Listener/FeedTargetListener.php. Register in apps/files/lib/AppInfo/Application.php and route failure and automatic pause alerts through apps/files/lib/Notification/TransferNotifier.php.
- [X] T033 [US2] Implement authorized atomic creation with immediate run and sorted safe summaries in apps/files/lib/Service/FeedService.php and apps/files/lib/Controller/FeedController.php.
- [X] T034 [US2] Add eligible recurrence controls to apps/files/src/components/LinkImport.vue and lazy folder summaries to apps/files/src/sidebar/Feeds.vue via apps/files/src/main-sidebar.ts and apps/files/src/services/feeds.ts. Reserve triggered mode for US4.

## Phase 5: User Story 3 - Maintain a colleague's feed (P1)

**Goal** Enable shared maintenance and explicit takeover. **Independent test** Edit and run as a second uploader with blank credentials. Deny reader/public access, revoke grants successively and verify explicit takeover changes billing only after final loss.

### Tests
- [X] T035 [P] [US3] Test PATCH, actions and DELETE including stale revisions, wrong folders and permissions in apps/files/tests/Controller/FeedControllerTest.php.
- [ ] T036 [P] [US3] Test credential edits, rename rollback, queued cancellation, account loss, UID reuse and takeover notices in apps/files/tests/Service/FeedManagementTest.php.
- [ ] T037 [P] [US3] Cover saved-secret controls and takeover prompts in apps/files/src/sidebar/Feeds.spec.ts and multi-user operation in tests/playwright/e2e/files/feedManagement.spec.ts.

### Implementation
- [X] T038 [US3] Implement revision-checked edits, origin changes, explicit rename, pause, resume, immediate manual run and file-retaining deletion in apps/files/lib/Service/FeedService.php. Invalidate stale work and emit actor and changed-field events.
- [X] T039 [US3] Reconcile effective grants on share, group and account events, periodic scans and execution gates in apps/files/lib/Listener/FeedAccessListener.php and apps/files/lib/Service/FeedAccess.php. Register in apps/files/lib/AppInfo/Application.php. Prioritize account loss, notify members via apps/files/lib/Notification/TransferNotifier.php and transfer responsibility only on explicit takeover.
- [X] T040 [US3] Expose authorized edit, action and delete routes in apps/files/lib/Controller/FeedController.php with safe summaries and conflict handling.
- [X] T041 [US3] Wire management, saved credential retention/replacement/removal, immediate address checks and explicit takeover through apps/files/src/services/feeds.ts and apps/files/src/sidebar/Feeds.vue.

## Phase 6: User Story 5 - Control and review transfers (P1)

**Goal** Administer limits and account for transfers. **Independent test** Allow one supplier, block its unapproved redirect, race two imports against one allowance and disable feeds mid-run. Verify notices, audit and continued one-off access.

### Tests
- [X] T042 [P] [US5] Test admin-only GET/PUT, defaults on install and upgrade, invalid rules and disabled-state access in apps/files/tests/Controller/TransferSettingsControllerTest.php.
- [ ] T043 [P] [US5] Test visibility, redaction, consumer retries, consent withdrawal and aggregate accuracy in apps/files/tests/Service/TransferReportingTest.php.
- [ ] T044 [P] [US5] Test admin controls in apps/files/src/views/SettingsAdmin.spec.ts and the independent policy walkthrough in tests/playwright/e2e/files/transferPolicy.spec.ts.

### Implementation
- [X] T045 [P] [US5] Implement administrator settings replacement, revision invalidation and sanitized change events in apps/files/lib/Controller/TransferSettingsController.php and apps/files/lib/Service/TransferSettings.php.
- [X] T046 [P] [US5] Render both switches, hostname rules, limits, reporting consent and validation feedback in apps/files/src/views/SettingsAdmin.vue via apps/files/src/main-settings-admin.ts.
- [X] T047 [P] [US5] Implement current-visibility folder Activity and CriticalActionPerformedEvent audit adapters for every contract event in apps/files/lib/Activity/TransferProvider.php and apps/files/lib/Service/TransferAudit.php.
- [X] T048 [P] [US5] Compute FR-23 aggregates and clear on opt-out in apps/files/lib/Service/TransferMetrics.php and apps/files/lib/Listener/LargeUploadListener.php per data-model.md (Metrics.daily counts, Metrics.size distribution, Metrics.upload fingerprints, Metrics.timestamps). Apply research.md repeat criteria to completed user uploads and exclude automated refreshes.
- [X] T049 [US5] Register consumers, normal upload listener and consent-gated local reporting provider in apps/files/lib/AppInfo/Application.php and connect retry dispatch in apps/files/lib/BackgroundJob/DeliverTransferEvents.php.

## Phase 7: User Story 4 - Publish after a build (P2)

**Goal** Queue account-free deliveries. **Independent test** Submit empty and overridden requests, then sign exact bodies. Verify rejection without valid signing, shared rolling limit and name reversion on the next changed delivery.

### Tests
- [X] T050 [P] [US4] Cover all public POST responses, raw bytes, invalid override fields, unavailable feeds and concurrent callers in apps/files/tests/Controller/FeedTriggerControllerTest.php.
- [X] T051 [P] [US4] Test capability rotation, override expiry, origin isolation, unchanged names and audit sanitization in apps/files/tests/Service/FeedTriggerTest.php.
- [X] T052 [P] [US4] Test triggered-only copy and Advanced signing controls in apps/files/src/sidebar/Feeds.spec.ts and build submissions in tests/playwright/e2e/files/feedTrigger.spec.ts.

### Implementation
- [X] T053 [P] [US4] Generate, protect, look up and rotate capabilities and support signing secret updates in apps/files/lib/Db/FeedMapper.php per data-model.md (Feed.encrypted random trigger token, Feed.unique lookup digest, Feed.encrypted optional signing key).
- [X] T054 [P] [US4] Serialize rolling admission and expire old entries in apps/files/lib/Db/TriggerCallMapper.php per data-model.md (Trigger calls.Feed ID, Trigger calls.admission timestamp).
- [X] T055 [US4] Check active mode, shared rate, exact-body HMAC and validated overrides in contract order in apps/files/lib/Service/FeedTrigger.php. Queue encrypted single-run inputs and record trusted client address.
- [X] T056 [US4] Apply override source and temporary name through apps/files/lib/Service/FeedDelivery.php with same-node reversion, conflict rollback and terminal cleanup. Extend apps/files/lib/Service/FeedService.php for immediate triggered creation and triggered-only copy URLs.
- [X] T057 [US4] Isolate public POST and minimal responses in apps/files/lib/Controller/FeedTriggerController.php. Redact capability paths in application diagnostics and document web server access-log redaction checks in specs/001-add-link-feeds/quickstart.md.
- [X] T058 [US4] Enable When triggered, copy URL and Advanced signing retention/removal in apps/files/src/components/LinkImport.vue and apps/files/src/sidebar/Feeds.vue via apps/files/src/services/feeds.ts.

## Phase 8: Polish and cross-cutting concerns

- [ ] T059 Regenerate apps/files/openapi.json and Files autoload maps, run build/autoloaderchecker.sh after new PHP files and check localization, SPDX and API drift.
- [ ] T060 [P] Run isolated SQLite and PostgreSQL suites, parallel worker races, crash recovery and bounded-memory large transfers per specs/001-add-link-feeds/quickstart.md. Close branch coverage gaps in apps/files/tests/Service/TransferWorkerTest.php.
- [ ] T061 [P] Run Vitest, Files Playwright and the live multi-user walkthrough in specs/001-add-link-feeds/quickstart.md. Verify SC-01–05 including both pilots, schedule timing, refusal fixtures, logs and all UI contexts.
- [X] T062 Record acceptance evidence and contributor repeat steps in specs/001-add-link-feeds/quickstart.md. Verify SC-06 with fixture aggregates and schedule the actual first-full-quarter review separately.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US5 → US4 → polish.

US2 reuses US1 submission and UI. US3 needs US2 targets. US5 settings can start after foundation, with full audit verification after US3. US4 consumes management and audit interfaces. Run story tests first, then persistence, services, routes and UI. Complete each independent test before advancing. Refresh autoload maps as PHP files land.

## Parallel examples by story

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T017–T019 together, then T023 alongside T024 after T022 |
| US2 | T026–T028 together |
| US3 | T035–T037 together |
| US5 | T042–T044 together, then T045–T048 together against the contract |
| US4 | T050–T052 together, then T053 alongside T054 |

## Implementation strategy

Start with a maintainer discussion of proxy and storage guarantees. Demonstrate the MVP through T025 on a disposable instance using default policy. Add recurring delivery, shared maintenance and administration incrementally before enabling builds. Keep each review focused and require live contributor verification before submission. The MVP is an internal checkpoint pending full accountability and release checks.
