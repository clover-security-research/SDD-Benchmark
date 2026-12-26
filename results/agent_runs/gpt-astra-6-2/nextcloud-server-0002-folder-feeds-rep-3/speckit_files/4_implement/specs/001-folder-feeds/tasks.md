---
description: "Implementation tasks for Add from Link and Folder Feeds"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Add from Link and Folder Feeds

Use [the specification](spec.md), [implementation plan](plan.md), [data model](data-model.md), [design decisions](research.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). Paths are relative to the repository root. Proposed filenames identify new implementation units. Model citations use the record and field labels from the data model. Write behavior tests first and verify they fail for the expected reason. Include SPDX headers on new files and translate user-facing strings.

## Phase 1 · Setup

Prepare the repository test environments and confirm the release migration target.

- [X] T001 Check the Files app version in `apps/files/appinfo/info.xml` and the last migration before selecting the next sortable migration version. Use `specs/001-folder-feeds/plan.md` for maintainer discussion of HTTP policy and Files publication before implementation.
- [X] T002 Prepare PHP, sqlite, PostgreSQL, Node and browser test environments using `specs/001-folder-feeds/quickstart.md`. Establish baseline results for the affected suites.

## Phase 2 · Foundation

Complete before exposing any route or Files control. These services enforce the first-import policy and supply primitives for recurring runs.

- [X] T003 [P] Cover fresh/upgrade defaults, validation, effective Upload, disabled accounts, shared mount eligibility and folder-scoped lookups in `apps/files/tests/Service/FolderTransferAccessTest.php` and `apps/files/tests/Service/FolderFeedPolicyTest.php`.
- [X] T004 [P] Cover HTTP policy and budget behavior in `tests/lib/Http/Client/FolderTransferPolicyTest.php` and `apps/files/tests/Db/TransferUsageTest.php`, including proxy resolution, redirects, competing workers, midnight, changed limits and interrupted streams.
- [X] T005 Add portable tables, unique keys and indexes from the record model in `apps/files/lib/Migration/Version40001Date20261225000000.php` (align prefix with T001), advance `apps/files/appinfo/info.xml` and cover schema upgrades in `apps/files/tests/Db/FolderFeedSchemaTest.php`.
- [X] T006 Implement typed effective settings and atomic validation per admin contract in `apps/files/lib/ConfigLexicon.php` and `apps/files/lib/Service/FolderFeedPolicy.php`. Implement `Files admin policy.Master switch`, `Files admin policy.feeds switch`, `Files admin policy.approved host patterns`, `Files admin policy.max file bytes`, `Files admin policy.daily byte allowance`, `Files admin policy.minimum interval` as defined in [data-model.md](data-model.md).
- [X] T007 Resolve current account, folder identity, backing mount, quota owner and effective node rights before each guarded operation in `apps/files/lib/Service/FolderTransferAccess.php`. Implement `Folder member.Existing user`, `Folder member.effective share/group membership`, `Folder member.folder node ID`, `Folder member.owner/storage`, `Folder member.effective permissions` as defined in [data-model.md](data-model.md).
- [X] T008 Implement request-scoped address enforcement in `lib/public/Http/Client/IClient.php`, `lib/private/Http/Client/Client.php` and `apps/files/lib/Service/TransferSource.php`. Apply research.md to every preview, connection and redirect, including DNS binding, proxy enforcement, TLS, timeouts, crawler identity, credential origin and GET-only sources. Preserve default client behavior.
- [X] T009 Implement transactional chunk credit, estimation, settlement, midnight rollover and abandoned-credit reconciliation in `apps/files/lib/Db/TransferUsage.php`. Meter identity-encoded bytes even on failure or unchanged runs. Register daily retention cleanup in `apps/files/lib/BackgroundJob/CleanTransferUsage.php` and `apps/files/appinfo/info.xml`. Implement `Daily transfer usage.Responsible UID`, `Daily transfer usage.instance calendar day`, `Daily transfer usage.charged bytes`, `Daily transfer usage.outstanding reserved bytes` as defined in [data-model.md](data-model.md).
- [X] T010 Implement durable enqueue, claim, fencing, transitions, retryable publication intent, ordered per-feed claims and idempotent event delivery in `apps/files/lib/Db/TransferRunMapper.php`. Test competing claims and crash recovery in `apps/files/tests/Db/TransferRunMapperTest.php`. Implement `Transfer run.ID`, `Transfer run.nullable feed ID`, `Transfer run.folder ID`, `Transfer run.requester/creator UID at acceptance`, `Transfer run.initiation kind`, `Transfer run.actor UID or trusted request client IP`, `Transfer run.scheduled occurrence`, `Transfer run.configuration revision`, `Transfer run.encrypted override URL/name or one-off input and credentials`, `Transfer run.state/reason`, `Transfer run.timestamps`, `Transfer run.estimate`, `Transfer run.actual bytes`, `Transfer run.reservation day and amount`, `Transfer run.output ID`, `Transfer run.lease owner/expiry/fencing token`, `Transfer run.staging reference and publication intent` as defined in [data-model.md](data-model.md).
- [X] T011 Implement structured CriticalActionPerformedEvent delivery and sanitize source, capability, query, fragment, headers and credentials before event or error construction in `apps/files/lib/Service/TransferAudit.php`. Test redaction and terminal retry IDs in `apps/files/tests/Service/TransferAuditTest.php`.

## Phase 3 · US1 · Import a drawing (P1, MVP)

**Independent test.** Import a PDF into a writable shared folder with a name collision, leave Files, then open the notification. Compare bytes, numbered sibling and placeholder removal. Repeat with an unapproved host and a public uploader.

- [X] T012 [P] [US1] Cover preview, enqueue and requester-only pending imports against the OCS contract in `apps/files/tests/Controller/LinkImportControllerTest.php`, including direct public and read-only denials.
- [X] T013 [P] [US1] Cover partial streams, owner quota, folder moves/deletion, conflicting creates, stale policy and retry after publish in `apps/files/tests/Service/LinkImportTest.php`. Assert no partial output or duplicate completion.
- [X] T014 [P] [US1] Cover preview/name precedence, credential modes, permission/context changes and pending state in `apps/files/src/components/AddFromLink.spec.ts`.
- [X] T015 [US1] Implement valid single-name suggestion, Basic/bearer/no-auth input, encrypted transient secrets and bounded preview in `apps/files/lib/Service/LinkImport.php`. Support explicit names when metadata is unavailable.
- [X] T016 [US1] Stream into private disk staging through policy and credit checks in `apps/files/lib/BackgroundJob/TransferRunJob.php`. Queue only run ID. Recheck rights, switches, limits and owner quota under Files locks, publish first free numbered sibling through Files, reconcile interruptions and remove staging.
- [X] T017 [US1] Expose preview, POST imports and GET imports with typed progress and contract errors in `apps/files/lib/Controller/LinkImportController.php`. Use authenticated OCS routes and durable acceptance.
- [X] T018 [US1] Deliver success with the actual node link or actionable failure via `apps/files/lib/Notification/Notifier.php`; emit actor-attributed link activity in `apps/files/lib/Activity/Provider.php`, audit every result and clear terminal one-off data after durable delivery.
- [X] T019 [US1] Register the localized New action via `apps/files/src/init.ts` and `apps/files/src/newMenu/addFromLink.ts`, implement preview-gated dialog in `apps/files/src/components/AddFromLink.vue` and restore/remove run-keyed progress in `apps/files/src/views/FilesList.vue`. Recompute eligibility in signed-in, public, file-drop and embedded contexts, including after folder changes.

## Phase 4 · US2 · Keep one shared report current (P1)

**Independent test.** Create a daily feed, share and favourite its first file, then fetch identical and revised bytes. Check schedule, timestamps, versions, file ID and Office reference across both refreshes.

- [X] T020 [P] [US2] Test list/create OCS shape, redaction, mount eligibility, all schedules, atomic first run and folder isolation in `apps/files/tests/Controller/FolderFeedControllerTest.php`.
- [X] T021 [P] [US2] Test DST, duplicate due slots, downtime and interval increases in `apps/files/tests/BackgroundJob/DispatchFolderFeedsTest.php`. Test unchanged/revised output, FIFO, independent workers, external edits, collisions and interrupted publication in `apps/files/tests/Service/FeedPublicationTest.php`.
- [X] T022 [P] [US2] Test schedule entry and folder-specific sidebar display, context changes and eligibility in `apps/files/src/components/FolderFeeds.spec.ts`.
- [X] T023 [US2] Persist feed configuration, secrets through platform encryption, unique output binding, revision and latest outcome in `apps/files/lib/Db/FolderFeedMapper.php`. Implement `Folder feed.ID`, `Folder feed.target folder ID`, `Folder feed.nullable output file ID`, `Folder feed.creator UID`, `Folder feed.saved effective output name`, `Folder feed.encrypted source URL`, `Folder feed.normalized origin`, `Folder feed.auth mode`, `Folder feed.encrypted credential`, `Folder feed.encrypted optional signing secret`, `Folder feed.lookup digest and encrypted copy of trigger capability`, `Folder feed.schedule kind/day/time/zone`, `Folder feed.next due instant`, `Folder feed.state/reason`, `Folder feed.consecutive failures`, `Folder feed.revision`, `Folder feed.last run ID/time/result/bytes`, `Folder feed.last successful size`, `Folder feed.published digest and ETag` as defined in [data-model.md](data-model.md).
- [X] T024 [US2] Create first run with feed in one transaction and dispatch due occurrences in `apps/files/lib/BackgroundJob/DispatchFolderFeeds.php`; register timed job in `apps/files/appinfo/info.xml`. Follow saved-zone gap/fold, downtime and minimum interval rules.
- [X] T025 [US2] Extend the worker with `apps/files/lib/Service/FeedPublication.php` for offline creator resolution, per-feed FIFO fencing and locked digest/ETag comparison. Adopt first allocated name, preserve identical nodes untouched, update changed bytes through normal Versions on the same ID, and reconcile content/rename intent on retry.
- [X] T026 [US2] Implement folder-scoped list/create in `apps/files/lib/Controller/FolderFeedController.php`. Return sanitized feed records, enforce backing-mount rules, attribute creation/activity and changed publications to feed/creator, and audit run outcomes through `apps/files/lib/Service/TransferAudit.php`.
- [X] T027 [US2] Wire Keep this up to date in `apps/files/src/components/AddFromLink.vue` and register the current-folder Feeds tab via `apps/files/src/main-sidebar.ts` and `apps/files/src/components/FolderFeeds.vue`. Render all contract record details and suspension state; clear stale data on context changes, including embedded views.

## Phase 5 · US5 · Control and account for transfers (P1)

**Independent test.** Allow one internal host, run competing imports against a small budget, then disable queued work. Check source access logs, charged bytes, notifications, audit fields and consent-gated aggregates.

- [X] T028 [P] [US5] Test admin-only GET/PATCH and period metrics contract, invalid batch rollback and consent transitions in `apps/files/tests/Controller/FolderFeedAdminControllerTest.php`.
- [X] T029 [P] [US5] Test opted-in counts, period-end active feeds, median, repeats, empty samples and opt-out purge in `apps/files/tests/Service/TransferMetricsTest.php`; cover admin controls in `apps/files/src/views/SettingsAdmin.spec.ts`.
- [X] T030 [US5] Expose admin GET/PATCH in `apps/files/lib/Controller/FolderFeedAdminController.php`. Apply settings atomically, invalidate stale work, audit field names and actor, and preserve one-offs under feed-only disablement.
- [X] T031 [US5] Implement default-off period aggregates, ordinary-upload listener and consent purge in `apps/files/lib/Service/TransferMetrics.php` and `apps/files/lib/Listener/MeasureUpload.php`. Register listener in `apps/files/lib/AppInfo/Application.php`. Exclude feed writes, count each qualifying repeat once and implement contract denominators. Implement `Measurement state.Opt-in counters by day, schedule and run result`, `Measurement state.histogram/order statistics for run sizes`, `Measurement state.expiring opaque folder/name key with last ordinary large-upload time` as defined in [data-model.md](data-model.md).
- [X] T032 [US5] Expose consent-gated aggregate metrics by inclusive/exclusive dates in `apps/files/lib/Controller/FolderFeedAdminController.php`. Add localized switches, host patterns, size, budget, schedule limits, consent and period report to `apps/files/src/views/SettingsAdmin.vue` using decimal units and server validation.

## Phase 6 · US3 · Maintain a colleague’s feed (P2)

**Independent test.** With the creator offline, edit the path on the same site and run with saved credentials. Revoke creator Upload while work is queued, verify no write, resume explicitly and verify future charges switch to the resuming member.

- [X] T033 [P] [US3] Extend `apps/files/tests/Controller/FolderFeedControllerTest.php` for edit, stale revision, run, pause, resume, delete and same/cross-origin credential handling, including masked URL rejection and unchanged omissions.
- [X] T034 [P] [US3] Cover access loss, account deletion, group membership changes, queued cancellation, failure thresholds, explicit takeover and output deletion in `apps/files/tests/Listener/FeedLifecycleTest.php`.
- [X] T035 [P] [US3] Cover saved/replace/clear inputs, takeover prompt and member actions in `apps/files/src/components/FeedEditor.spec.ts`.
- [X] T036 [US3] Implement PATCH/run/pause/resume/delete in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/lib/Service/FeedManagement.php`. Validate merged revision, apply safe in-place rename, invalidate stale work and retain file on control deletion. Preserve same-origin saved secrets, handle explicit replacement/clear, and transfer creator only on access-loss resume.
- [X] T037 [US3] Implement event and periodic reconciliation in `apps/files/lib/Listener/FeedLifecycle.php` and `apps/files/lib/BackgroundJob/ReconcileFeeds.php`, register in `apps/files/lib/AppInfo/Application.php` and `apps/files/appinfo/info.xml`. Include trigger-only feeds, invalid claims/credit, surviving folders and output/folder deletion; enforce the same transitions before fetch and publish.
- [X] T038 [US3] Apply failure streak/reset and skip rules idempotently in `apps/files/lib/Service/FeedManagement.php`. Localize failure, threshold and takeover notices in `apps/files/lib/Notification/Notifier.php`; emit actor-attributed lifecycle activity and sanitized changed-field audit, including “sign-in changed”, from `apps/files/lib/Activity/Provider.php` and `apps/files/lib/Service/TransferAudit.php`.
- [X] T039 [US3] Wire editor, explicit clear, saved indicator, takeover explanation and all member actions into `apps/files/src/components/FeedEditor.vue` and `apps/files/src/components/FolderFeeds.vue`. Refresh from server after actions or revision conflicts.

## Phase 7 · US4 · Publish a build report (P2)

**Independent test.** Copy a trigger URL, POST changed content with overrides, then POST saved defaults. Verify node identity and saved configuration. Check invalid signatures and the shared rolling limit using two callers.

- [X] T040 [P] [US4] Test raw-body HMAC, empty POST, all contract responses, durable admission, overrides, collisions and stale eligibility in `apps/files/tests/Controller/FeedTriggerControllerTest.php`; assert rejected calls enqueue nothing.
- [X] T041 [P] [US4] Test overlapping callers at rolling-window boundaries in `apps/files/tests/Db/TriggerAdmissionTest.php`; cover capability copy and secret editing in `apps/files/src/components/FeedTrigger.spec.ts`.
- [X] T042 [US4] Implement transactional rolling-window admission and cleanup in `apps/files/lib/Db/TriggerAdmission.php`. Implement `Trigger admission.Feed ID`, `Trigger admission.request instant`, `Trigger admission.unique request slot` as defined in [data-model.md](data-model.md).
- [X] T043 [US4] Issue, resolve, invalidate and selectively expose trigger capabilities in `apps/files/lib/Service/FeedManagement.php`. Implement anonymous POST only in `apps/files/lib/Controller/FeedTriggerController.php`; verify optional exact-body HMAC with standard primitives before parsing, validate override URL/name, apply shared limit and queue atomically. Return contract JSON/errors with Retry-After and audit trusted client IP.
- [X] T044 [US4] Apply run-local overrides in `apps/files/lib/Service/FeedPublication.php` and `apps/files/lib/Service/TransferSource.php`; check each destination and origin, rename only changed publications under lock, restore effective defaults on subsequent changed runs and abort safely on conflict.
- [X] T045 [US4] Wire signing keep/replace/clear, configured indicator and authorized router-generated copy URL into `apps/files/src/components/FeedTrigger.vue`, `apps/files/src/components/FeedEditor.vue` and `apps/files/src/components/AddFromLink.vue`. Scrub capability paths in application diagnostics and document required ingress redaction in `specs/001-folder-feeds/quickstart.md`.

## Phase 8 · Polish and cross-cutting validation

Verify the complete release path and record reproducible results.

- [X] T046 Add end-to-end coverage of import, refresh, takeover and admin/trigger interactions in `tests/playwright/e2e/files/folder-feeds.spec.ts`, including public, embedded, folder-switch and permission-change scenarios.
- [X] T047 Regenerate Files API schemas in `apps/files/openapi.json` and autoload maps, run `build/autoloaderchecker.sh`, build frontend, and execute PHP suites on sqlite/pgsql, Vitest and Playwright per `specs/001-folder-feeds/quickstart.md`. Include concurrent budget and crash-recovery cases.
- [X] T048 Validate fresh and upgraded live instances with Files/DAV and contributor acceptance steps in `specs/001-folder-feeds/quickstart.md`, including storage quota, Versions, trash, Office, audit, limits and credential redaction. Record beta partner outcomes and compare equivalent opt-in periods for SC-001 and SC-005 when rollout data is available.

## Dependencies and execution order

Setup → foundation → US1 → US2. US5 uses US1/US2 events for its complete reporting test. US3 and US4 extend the feed model and UI. Complete US3 before integrating US4 management and editor changes. Final verification follows all five stories. US5 precedes the P2 stories because the specification gives administrator controls P1 priority. Effective policy and accounting already apply in the foundation.

## Parallel execution examples

After each story’s prerequisites, its marked test tasks can proceed together in separate files. For US1, split controller, worker and dialog tests. For US2, split creation API, scheduling/publication and sidebar tests. For US5, split admin API and measurement/UI tests. For US3, split management API, lifecycle and editor tests. For US4, split trigger contract and concurrent admission/UI tests. Serialize edits to shared controllers, components and registration files.

## Implementation strategy

Demonstrate the one-off import MVP after phases 1–3 on a disposable instance with effective limits and authenticated access. Add scheduled publication and the administrator controls for the complete P1 increment. Validate each P2 workflow against its independent test before running the full live acceptance suite.
