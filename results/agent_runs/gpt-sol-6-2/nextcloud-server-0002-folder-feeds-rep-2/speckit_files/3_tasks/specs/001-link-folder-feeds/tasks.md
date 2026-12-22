---
description: "Implementation tasks for Add from Link and Folder Feeds"
---

<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks for Add from Link and Folder Feeds

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/folder-feeds.md) and [quickstart](quickstart.md).

Paths are repository-relative unless they refer to a linked design artifact. Proposed new filenames identify the implementation and test locations. The `[P]` marker identifies tasks that can overlap at the dependency points below. Behavior tests are included under the repository's contribution requirements.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable Nextcloud 36 test environment, source/proxy fixtures and accounts from `specs/001-link-folder-feeds/quickstart.md`. Check existing PHP and JS runners in `autotest.sh` and `package.json`, and record maintainer direction on the transport and publication design before implementation.

## Phase 2 — Foundation

- [ ] T002 Add behavior tests for policy defaults, folder authorization, origin-bound credentials, verified transport, staging and concurrent allowance settlement in `apps/files/tests/Service/LinkTransferFoundationTest.php` and `apps/files/tests/Integration/LinkTransferFoundationTest.php`. Cover proxy enforcement, metadata and redirected requests, midnight, failed and unchanged runs, and interrupted workers.
- [ ] T003 [P] Implement typed Files configuration, normalized validation and publication synchronization in `apps/files/lib/Service/LinkTransferPolicy.php`. Apply [data-model.md](data-model.md) definitions for `Instance policy.Files app config`, `Instance policy.master and feeds switches`, `Instance policy.normalized host rules`, `Instance policy.byte ceilings`, `Instance policy.minimum recurrence interval` and `Instance policy.revision`.
- [ ] T004 [P] Resolve canonical destinations and check current account, Upload permission, feature switches and mount eligibility before guarded operations in `apps/files/lib/Service/LinkTransferEligibility.php`. Support writable Team/external mounts for imports and restrict feeds to eligible regular folders.
- [ ] T005 [P] Implement protected source credentials, canonical origin matching and write-only serialization in `apps/files/lib/Service/LinkSourceCredentials.php`.
- [ ] T006 [P] Add portable attempt and allowance schema, indexes and typed persistence in `apps/files/lib/Migration/Version36000Date20261208000000.php`, `apps/files/lib/Db/TransferAttempt.php`, `apps/files/lib/Db/TransferAttemptMapper.php` and `apps/files/lib/Db/DailyAllowanceMapper.php`. Apply [data-model.md](data-model.md) definitions for `Transfer attempt.ID`, `Transfer attempt.feed ID`, `Transfer attempt.initiator kind`, `Transfer attempt.actor UID`, `Transfer attempt.trigger client IP`, `Transfer attempt.charged UID`, `Transfer attempt.import destination`, `Transfer attempt.feed revision`, `Transfer attempt.encrypted source/auth snapshot or override`, `Transfer attempt.filename or override`, `Transfer attempt.due slot`, `Transfer attempt.state`, `Transfer attempt.claim and expiry`, `Transfer attempt.received bytes`, `Transfer attempt.timestamps`, `Transfer attempt.safe result code`, `Daily allowance.charged UID/local date`, `Daily allowance.consumed and outstanding reserved bytes` and `Daily allowance.per-attempt reservations`. Enforce dispatch indexing and scheduled-slot deduplication.
- [ ] T007 Implement atomic block reservation, idempotent settlement, conservative recovery and seven-day cleanup in `apps/files/lib/Service/DailyTransferAllowance.php` and `apps/files/lib/BackgroundJob/LinkTransferCleanupJob.php`. Apply the local-date and 64-bit accounting rules in [data-model.md](data-model.md) for `Daily allowance.charged UID/local date`, `Daily allowance.consumed and outstanding reserved bytes` and `Daily allowance.per-attempt reservations`.
- [ ] T008 Implement scoped HTTP(S) probes and downloads in `apps/files/lib/Service/LinkTransferHttpClient.php`. Apply current policy and credential scope on each connection, including redirects and retries. Preserve verified destination, authority and TLS across supported proxy paths and fail closed when enforcement is unavailable.
- [ ] T009 Implement metadata filename fallback, Files name validation, admission estimates, bounded private staging, rolling digest, size and truncation checks, and settlement of all consumed bytes in `apps/files/lib/Service/LinkTransferDownload.php`.
- [ ] T010 Implement durable acceptance, expiring claims, terminal cleanup of confidential payloads, queue repair and stale-attempt reconciliation in `apps/files/lib/Service/TransferAttemptService.php`, `apps/files/lib/BackgroundJob/LinkTransferJob.php`, `apps/files/lib/BackgroundJob/LinkTransferDispatchJob.php` and `apps/files/appinfo/info.xml`. Pass only attempt IDs to workers and preserve final publication authority and recovery by attempt ID.

## Phase 3 — US1 (P1) Import a linked file

**Goal** — Let eligible members bring a remote file into the current folder in the background.

**Independent test** — Import a link over an occupied name, verify the pending row resolves to a matching keep-both copy and the requester is notified. Repeat with a denied source, exhausted allowance and read-only or public access.

### Tests

- [ ] T011 [P] [US1] Test link-check, acceptance and requester-only status contracts, response sanitization and pre-operation authorization in `apps/files/tests/Controller/LinkImportControllerTest.php`.
- [ ] T012 [P] [US1] Test keep-both naming, mount and quota handling, failures without partial files and requester notifications in `apps/files/tests/Integration/LinkImportTest.php`.
- [ ] T013 [P] [US1] Test action eligibility, dialog naming and auth inputs, pending status and errors in `apps/files/src/newMenu/newFromLink.spec.ts` and `apps/files/src/components/LinkImportDialog.spec.ts`.

### Implementation

- [ ] T014 [US1] Publish staged imports under current folder eligibility, Files locks and quota, with ordinary keep-both naming and recoverable commit in `apps/files/lib/Service/LinkImportService.php` and `apps/files/lib/Service/LinkFilePublication.php`.
- [ ] T015 [US1] Expose check, queue and status OCS routes in `apps/files/lib/Controller/LinkImportController.php` and `apps/files/appinfo/routes.php` per `specs/001-link-folder-feeds/contracts/folder-feeds.md`.
- [ ] T016 [US1] Deliver import completion/failure and charged-user allowance notices with sanitized payloads in `apps/files/lib/Service/LinkTransferNotifications.php` and `apps/files/lib/Notification/Notifier.php`.
- [ ] T017 [US1] Register New → Add from link, implement the dialog and status-driven pending row in `apps/files/src/main.ts`, `apps/files/src/newMenu/newFromLink.ts` and `apps/files/src/components/LinkImportDialog.vue`. Check authenticated and embedded folder contexts and public-share exclusion.

## Phase 4 — US2 (P1) Keep a shared report current

**Goal** — Refresh one managed file on schedule while preserving its identity, shares and versions.

**Independent test** — Create a scheduled feed, check immediate queuing and subsequent slots, then refresh changed and identical bytes. Check file ID, share and versions before and after a folder move, and verify managed-file deletion removes the feed.

### Tests

- [ ] T018 [P] [US2] Test list/create contracts, initial queueing, recurring schedule validation, minimum interval and mount rejection in `apps/files/tests/Controller/FolderFeedCreateControllerTest.php`.
- [ ] T019 [P] [US2] Test time zones, DST and missed-slot coalescing, identity and version preservation, quota, rollback, move/delete handling and two-worker publication in `apps/files/tests/Integration/FolderFeedRefreshTest.php`. Cover local, primary object and encrypted storage before enabling their publication paths.
- [ ] T020 [P] [US2] Test Feeds tab eligibility, creation and summary rendering in `apps/files/src/sidebar/folderFeedsTab.spec.ts`.

### Implementation

- [ ] T021 [US2] Persist feeds with destination/due indexes, unique managed identity and trigger digest, and encrypted confidential fields in `apps/files/lib/Migration/Version36000Date20261208000001.php`, `apps/files/lib/Db/FolderFeed.php` and `apps/files/lib/Db/FolderFeedMapper.php`. Apply [data-model.md](data-model.md) definitions for `Folder feed.ID`, `Folder feed.canonical destination storage and folder file ID`, `Folder feed.owner UID`, `Folder feed.creator UID`, `Folder feed.display name`, `Folder feed.configured filename`, `Folder feed.confidential source URL`, `Folder feed.source origin`, `Folder feed.auth mode and encrypted credentials`, `Folder feed.schedule kind/local day/time`, `Folder feed.next due time`, `Folder feed.pause reason`, `Folder feed.consecutive failures`, `Folder feed.revision`, `Folder feed.managed file ID`, `Folder feed.committed digest`, `Folder feed.latest run summary`, `Folder feed.trigger token digest and encrypted original` and `Folder feed.encrypted signing key`.
- [ ] T022 [P] [US2] Resolve hourly elapsed time and daily/weekly wall-clock slots, coalesce missed slots, and dispatch due feeds in bounded batches in `apps/files/lib/Service/FolderFeedSchedule.php`, `apps/files/lib/BackgroundJob/FolderFeedDispatchJob.php` and `apps/files/appinfo/info.xml`.
- [ ] T023 [P] [US2] Implement staged feed publication preserving file ID, owner quota, current shares and applicable versions, with name locking, verified unchanged detection and recoverable rename/content/cache/version commit in `apps/files/lib/Service/FolderFeedPublication.php`. Implement [data-model.md](data-model.md) `Managed file.stable file ID with storage context` and `Managed file.unique feed ownership`.
- [ ] T024 [US2] Implement list/create, atomic initial acceptance, shared worker routing, creator charging and last-run summaries in `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/BackgroundJob/LinkTransferJob.php`. Fence publication against current claim, revision, policy and eligibility.
- [ ] T025 [US2] Register node listeners and implement same-storage identity tracking, cross-storage rebinding from the Files move mapping, mount revalidation and deletion invalidation in `apps/files/lib/Listener/FolderFeedNodeListener.php` and `apps/files/lib/AppInfo/Application.php`.
- [ ] T026 [US2] Expose folder feed list/create OCS routes and safe summaries in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`.
- [ ] T027 [US2] Register the Feeds tab and wire creation and run summaries in `apps/files/src/sidebar/folderFeedsTab.ts`, `apps/files/src/main-sidebar.ts` and `apps/files/src/components/FolderFeeds.vue`. Verify authenticated and embedded folder contexts and public-share exclusion.

## Phase 5 — US3 (P2) Maintain a teammate’s feed

**Goal** — Let eligible members maintain feeds and take over paused feeds.

**Independent test** — Edit a teammate’s source path without replacing same-origin credentials, remove their eligibility and resume as another eligible member. Confirm the new charge target and reproduce the five-failure pause.

### Tests

- [ ] T028 [P] [US3] Test edit/delete/run/pause/resume contracts, revision conflicts, origin changes and write-only credentials in `apps/files/tests/Controller/FolderFeedManagementControllerTest.php`.
- [ ] T029 [P] [US3] Test takeover, skip/reset rules, notifications, deletion leaving the file and queued/in-flight fencing after pause, revocation or disablement in `apps/files/tests/Integration/FolderFeedLifecycleTest.php`.
- [ ] T030 [P] [US3] Test management controls, takeover and configured flags in `apps/files/src/components/FolderFeedControls.spec.ts`.

### Implementation

- [ ] T031 [US3] Implement edit, delete, Run now, pause, resume and takeover with current authorization, origin-aware secret updates and revision invalidation in `apps/files/lib/Service/FolderFeedService.php`. Serialize invalidation and publication.
- [ ] T032 [US3] Reconcile creator eligibility on user/mount events and through bounded periodic checks, classify outcomes, pause at the fifth failure and route notices to contract recipients in `apps/files/lib/Listener/FolderFeedEligibilityListener.php`, `apps/files/lib/BackgroundJob/FolderFeedDispatchJob.php`, `apps/files/lib/Service/FolderFeedService.php`, `apps/files/lib/Service/LinkTransferNotifications.php` and `apps/files/lib/AppInfo/Application.php`.
- [ ] T033 [US3] Expose authenticated management operations in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Wire actions and safe conflict/error states in `apps/files/src/components/FolderFeedControls.vue` and `apps/files/src/components/FolderFeeds.vue`.

## Phase 6 — US4 (P2) Refresh after an external build

**Goal** — Accept sessionless queued refreshes using capability URLs and optional signing.

**Independent test** — POST an empty body and valid overrides, check name restoration and stable identity, then test signed, unsigned, paused and rate-limited requests.

### Tests

- [ ] T034 [P] [US4] Test trigger POST and member URL copy contracts, bounded raw-body signature verification, status codes, rate headers, override validation and log redaction in `apps/files/tests/Controller/FolderFeedTriggerControllerTest.php` and `tests/lib/Log/LogDetailsTest.php`.
- [ ] T035 [P] [US4] Test concurrent per-feed throttling, origin-bound overrides, one-attempt rename and configured-name restoration on unchanged bytes in `apps/files/tests/Integration/FolderFeedTriggerTest.php`.
- [ ] T036 [P] [US4] Test triggered schedule selection, URL copy and write-only signing configuration in `apps/files/src/components/FolderFeedTriggerSettings.spec.ts`.

### Implementation

- [ ] T037 [P] [US4] Implement atomic rolling-window admission with indexed pruning/counting in `apps/files/lib/Db/TriggerAdmissionMapper.php` and `apps/files/lib/Migration/Version36000Date20261208000002.php`, applying [data-model.md](data-model.md) definitions for `Trigger admission.feed ID` and `Trigger admission.admitted request time`.
- [ ] T038 [P] [US4] Redact capability paths at the core request log boundary in `lib/private/Log/LogDetails.php` and document required proxy/web access-log redaction and HTTPS in `specs/001-link-folder-feeds/quickstart.md`.
- [ ] T039 [US4] Integrate triggered creation and capability storage, signing-key update/clear, eligibility, admission, HMAC verification and durable override acceptance in `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/Service/FolderFeedTriggerService.php`. Revalidate overrides at execution and preserve identity across overrides and configured-name restoration in `apps/files/lib/Service/FolderFeedPublication.php`.
- [ ] T040 [US4] Register the public POST and authenticated copy route, enforce bounded input and return safe no-store responses in `apps/files/lib/Controller/FolderFeedTriggerController.php`, `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Wire signing and copy controls in `apps/files/src/components/FolderFeedTriggerSettings.vue` and `apps/files/src/components/FolderFeeds.vue`.

## Phase 7 — US5 (P2) Control and review transfers

**Goal** — Let Files admins manage policy and verify transfer behavior through sanitized operational records and opt-in aggregates.

**Independent test** — Allow an internal fixture and then withdraw approval. Run concurrent transfers close to the daily limit, and review policy changes and run outcomes with auditing enabled and disabled.

### Tests

- [ ] T041 [P] [US5] Test admin policy GET/PUT permissions, defaults, all-or-nothing validation and live effect on pending work in `apps/files/tests/Controller/LinkTransferPolicyControllerTest.php`. Check settings interactions in `apps/files/src/components/Settings/LinkTransferPolicy.spec.ts`.
- [ ] T042 [P] [US5] Test Activity and conditional audit contracts, event coverage and secret exclusion in `apps/files/tests/Activity/FolderFeedActivityTest.php` and `apps/admin_audit/tests/FolderFeedAuditTest.php`.
- [ ] T043 [P] [US5] Test opted-out behavior, aggregates, expiry and comparable repeat-upload denominators in `apps/files/tests/Service/LinkTransferUsageTest.php`.

### Implementation

- [ ] T044 [US5] Expose the admin-only policy contract and Files administration UI in `apps/files/lib/Controller/LinkTransferPolicyController.php`, `apps/files/appinfo/routes.php`, `apps/files/lib/Settings/AdminSettings.php` and `apps/files/src/components/Settings/LinkTransferPolicy.vue`. Apply updates through the shared policy boundary.
- [ ] T045 [US5] Emit sanitized lifecycle and outcome events for Activity and optional auditing, attribute file updates to feed and creator, and include contract-defined actor, changed fields and run metadata in `apps/files/lib/Activity/FolderFeedActivity.php`, `apps/files/lib/Event/FolderFeedAuditEvent.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Connect producers in `apps/files/lib/Service/LinkImportService.php`, `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/Service/LinkTransferPolicy.php`.
- [ ] T046 [US5] Implement opt-in aggregate collection and provider, measurement fixtures, qualifying upload and repeat counting, expiry and median bucket documentation in `apps/files/lib/Service/LinkTransferUsage.php`, `apps/files/lib/Listener/LinkTransferUsageListener.php`, `apps/files/lib/Db/LinkTransferUsageMapper.php`, `apps/files/lib/Migration/Version36000Date20261208000003.php`, `apps/files/lib/AppInfo/Application.php` and `apps/files/tests/Fixtures/link-transfer-usage.json`. Apply [data-model.md](data-model.md) definitions for `Usage aggregates.local opt-in counters by day, schedule kind and run size bucket` and `Usage aggregates.expiring keyed repeat-upload observations`. Document the aggregate provider contract in `specs/001-link-folder-feeds/contracts/folder-feeds.md`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T047 Run PHPUnit with coverage on SQLite and PostgreSQL via `autotest.sh`, the Files Vitest suite and Vite build via `package.json`, and `build/autoloaderchecker.sh`. Verify new files have SPDX headers and exercise both fresh install and upgrade defaults.
- [ ] T048 Run the live acceptance matrix in `specs/001-link-folder-feeds/quickstart.md`, including concurrent workers, storage rollback/versioning, real proxy enforcement and the separately shipped usage-survey consumer. Record SC-001 through SC-004 results and establish comparable opted-in pre/post rollout windows for SC-005, with post-rollout results recorded once data is available.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → US5 → final validation. US2 builds on the shared import transfer/publication path. US3 requires persisted feeds and fenced execution. US4 requires lifecycle eligibility and managed publication. US5 integrates reporting across all producers and exposes policy already used by the foundation.
- After T002, T003–T006 can overlap using the design contracts for policy inputs and persistence. T007 needs T006. T008 needs T003 and T005. T009 needs T007 and T008. T010 needs shared persistence, eligibility and transfer services.
- Write each story’s behavior tests before implementing that story. After T021, T022 and T023 can proceed together before T024. After the US4 tests, T037 and T038 can proceed together before trigger routing is enabled.
- Admin policy tests can start once the foundation is complete. Sequence the admin route changes with other edits to the shared routes file. Finish end-to-end audit and usage integration after the preceding stories supply their events.

## Parallel examples

| Story | Work that can overlap |
|---|---|
| US1 | T011 OCS tests, T012 import integration tests and T013 UI tests |
| US2 | T018 OCS tests, T019 refresh integration tests and T020 sidebar tests |
| US3 | T028 management contract tests, T029 lifecycle tests and T030 controls tests |
| US4 | T034 HTTP and log tests, T035 trigger integration tests and T036 signing UI tests |
| US5 | T041 admin tests, T042 Activity/audit tests and T043 usage tests |

## Implementation strategy

Deliver US1 with the foundation as the first independently testable MVP. Validate the writable-folder import, collision handling, status and limits on a live instance. Add US2 to cover both P1 stories, then validate each P2 increment with the independent tests above. Use the final acceptance matrix before release and retain comparable baseline data for rollout measurement.
