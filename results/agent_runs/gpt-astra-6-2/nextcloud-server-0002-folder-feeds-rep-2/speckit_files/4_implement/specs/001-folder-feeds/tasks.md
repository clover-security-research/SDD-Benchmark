---
description: "Implementation tasks for Add from Link and Folder Feeds"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Add from Link and Folder Feeds

Use the [plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [live validation guide](quickstart.md). Paths below start at the repository root. Proposed new files may follow the surrounding component's naming conventions. Write failing behavioral cases before implementing each change. Cover new logic in its owning PHP or TypeScript suite.

## Phase 1 — Setup

- [X] T001 Prepare the disposable SQLite/PostgreSQL, cron and Files test environments in specs/001-folder-feeds/quickstart.md. Confirm the storage and HTTP interface decisions in specs/001-folder-feeds/research.md with maintainers before changing shared code.
- [X] T002 Build a deterministic source fixture in build/integration/features/bootstrap/folder-feed-source.php for HEAD, attachment names, authentication, redirects, slow, interrupted and unknown-length responses. Provide barriers for two-worker tests and a controllable clock in apps/files/tests/Integration/FolderFeedTestCase.php.

## Phase 2 — Foundation

- [X] T003 [P] Cover current folder rights, multiple mount paths, wrapped mounts, owner versus requester and switch defaults in apps/files/tests/Service/FolderFeedAccessTest.php. Implement accountable-user node resolution and effective CREATE checks in apps/files/lib/Service/FolderFeedAccess.php, including recurring mount exclusions and target update/rename checks.
- [X] T004 [P] Define typed install/upgrade defaults and complete settings validation in apps/files/lib/ConfigLexicon.php and apps/files/lib/Service/FolderFeedSettings.php, with boundary tests in apps/files/tests/Service/FolderFeedSettingsTest.php. Apply data-model.md fields Settings.Master enabled, Settings.feeds enabled, Settings.internal patterns, Settings.maximum size, Settings.daily budget, Settings.minimum interval and Settings.metrics consent.
- [X] T005 [P] Test and implement the scoped destination policy in tests/lib/Http/Client/FolderFeedPolicyTest.php, lib/private/Http/Client/Client.php and lib/private/Http/Client/DnsPinMiddleware.php. Follow contracts/interfaces.md for schemes, userinfo, label-boundary allowlisting, all resolved addresses, redirects, per-hop pinning, TLS and proxy routing. Refuse unverifiable routes, strip cross-origin credentials, separate connection from body timeouts and preserve ordinary client behavior.
- [X] T006 Create indexed portable tables using apps/files/lib/Migration/Version36000Date20261225000000.php and DBAL mappers in apps/files/lib/Db/FolderFeedMapper.php. Implement keys, nullability, uniqueness and bigint counters for all records in data-model.md, including one bound feed per target and one run per scheduled occurrence. Verify constraints and upgrades on both databases in apps/files/tests/Integration/FolderFeedSchemaTest.php.
- [X] T007 Implement durable queue transitions and fenced claims in apps/files/lib/Service/FolderFeedRunQueue.php and ID-only dispatch/recovery in apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php. Follow data-model.md fields Run.ID, Run.nullable feed ID, Run.folder ID, Run.accountable UID, Run.initiator type and UID/client address, Run.protected one-off source/auth or one-run overrides, Run.captured revision, Run.due occurrence, Run.state, Run.claim token/expiry, Run.progress bytes, Run.result reason, Run.start/end, Run.published node ID and actual name and Run.publish intent. Test ordered per-feed claims, unrelated concurrent workers, lease renewal, retryable handoff and secret disposal in apps/files/tests/Integration/FolderFeedQueueTest.php.
- [X] T008 Implement atomic read credit in apps/files/lib/Service/FolderFeedBudget.php per data-model.md fields Daily usage and reservation.Composite usage key UID/instance-local date, Daily usage and reservation.bytes consumed and reserved and Daily usage and reservation.Outstanding credit keyed by run/day with amount and fencing token. Test competing jobs, midnight, dead leases and short reads in apps/files/tests/Integration/FolderFeedBudgetTest.php.
- [X] T009 Implement private staged streaming in apps/files/lib/Service/FolderFeedTransfer.php. Recheck switches, authority and policy before fetch, estimate from announced size then last size then zero, reject oversized headers and acquire bounded credit before body reads. Charge actual bytes on every outcome, verify EOF at the cap, persist progress and clean staging. Cover interruption, no prebuffering and budget skips in apps/files/tests/Service/FolderFeedTransferTest.php.
- [X] T010 Implement transactional side-effect delivery and retries in apps/files/lib/Service/FolderFeedEvents.php and apps/files/lib/BackgroundJob/DeliverFolderFeedEvents.php using data-model.md fields Event delivery.Unique run/lifecycle revision and event type, Event delivery.intended recipient, Event delivery.sanitized payload and Event delivery.delivery state. Test recovery and duplicate dispatch in apps/files/tests/Integration/FolderFeedEventsTest.php.

## Phase 3 — US1 Bring a drawing into Files (P1, MVP)

**Independent test.** Add a drawing into a writable shared folder with a namesake, leave the view and open the numbered copy from its notification. Repeat with an unavailable source and check the failure reason and absence of partial files.

- [X] T011 [P] [US1] Cover preview, submit and requester-scoped status routes per contracts/interfaces.md in apps/files/tests/Controller/LinkImportControllerTest.php, including auth, CSRF, folder scoping and denied reads.
- [X] T012 [P] [US1] Test stale preview suppression, missing filenames, optional sign-in, placeholder progress and entry-point eligibility in apps/files/src/components/LinkImportDialog.spec.ts and tests/playwright/e2e/folder-feed-import.spec.ts across main, embedded, read-only and public contexts.
- [X] T013 [US1] Implement bounded HEAD preview, safe attachment/final-path fallback and Files basename validation in apps/files/lib/Service/LinkImportPreview.php. Handle HEAD refusal, manual names and protected origin-bound anonymous/basic/bearer inputs using platform crypto.
- [X] T014 [US1] Implement authenticated OCS preview, queued one-off and status responses in apps/files/lib/Controller/LinkImportController.php. Resolve eligibility first, protect source and credentials, scope status to requester and folder and queue a standalone run.
- [X] T015 [US1] Publish completed one-offs through a shared staged-write primitive in lib/private/Files/StagedFilePublisher.php derived from apps/dav/lib/Connector/Sabre/File.php. Fence final policy, limits, switch and rights checks with settings/mutation locks, reserve the free numbered name under parent lock and honor native owner quota and hooks. Test collision races, failures and DAV compatibility in tests/lib/Files/StagedFilePublisherTest.php.
- [X] T016 [US1] Deliver committed link-add Activity and success/failure notifications in apps/files/lib/Activity/Provider.php and apps/files/lib/Notification/Notifier.php using actual file ID/name or a localized reason.
- [X] T017 [US1] Wire the shared client, localized dialog and folder-scoped progress placeholder in apps/files/src/services/folderFeeds.ts, apps/files/src/components/LinkImportDialog.vue, apps/files/src/init.ts and apps/files/src/reference-files.ts. Bind selection and completion in Files, Smart Picker and reference widgets where uploads are available. Exclude public shares including File Drop.

## Phase 4 — US2 Always open the current report (P1)

**Independent test.** Bookmark and share the initial daily report. Compare ID, mtime and Versions across an identical refresh, a changed refresh and a folder move. Only the changed refresh adds a version.

- [X] T018 [P] [US2] Test create/list contracts, eligible mounts, first-run atomicity and calendar scheduling in apps/files/tests/Controller/FolderFeedControllerTest.php and apps/files/tests/Service/FolderFeedScheduleTest.php.
- [X] T019 [P] [US2] Exercise changed, unchanged, rename-only, locked, quota-limited and deleted targets, unavailable Versions, interrupted publication and concurrent refreshes in apps/files/tests/Integration/FolderFeedPublicationTest.php. Assert stable ID, shares, favourites, references and version count.
- [X] T020 [US2] Implement feed creation, direct-folder listing and initial queued run in apps/files/lib/Service/FolderFeedManager.php and apps/files/lib/Controller/FolderFeedController.php. Implement data-model.md fields Feed.ID, Feed.folder node ID, Feed.nullable target node ID, Feed.creator UID, Feed.default name, Feed.protected source URL, Feed.auth mode, Feed.encrypted credential and origin, Feed.schedule kind/time/weekday/zone, Feed.next due instant, Feed.pause reason, Feed.failure streak, Feed.revision, Feed.last completed run/time/result/size and Feed.target etag and digest. Issue triggered feeds a secure capability at creation per data-model.md fields Feed.trigger lookup digest, Feed.recoverable capability and Feed.optional signing secret. Return only authorized no-store summaries per contract.
- [X] T021 [US2] Calculate due instants in apps/files/lib/Service/FolderFeedSchedule.php and register dispatch in apps/files/lib/BackgroundJob/ScheduleFolderFeeds.php and apps/files/appinfo/info.xml. Enforce nominal minimum, DST rules, at most one catch-up and atomic advance plus occurrence insertion. Triggered schedules have only the immediate creation run until explicitly invoked.
- [X] T022 [US2] Extend lib/private/Files/StagedFilePublisher.php and apps/files/lib/Service/FolderFeedPublication.php to bind once, compare under lock with etag-aware digest reuse, rename safely and update changed bytes under the existing ID through native Versions hooks. Fence revision, rights, policy, settings and deletion. Persist and reconcile intents before retrying interrupted rename/version/write operations. Require atomic backend support or verified rollback and functioning Versions for replacement.
- [X] T023 [US2] Add recurring creation and schedule controls to apps/files/src/components/LinkImportDialog.vue and a direct-folder summary tab in apps/files/src/sidebar/FolderFeeds.vue. Wire both main and embedded entry points and test mount eligibility, saved zone, next due and all summary fields in apps/files/src/sidebar/FolderFeeds.spec.ts.

## Phase 5 — US3 Maintain a colleague’s feed (P1)

**Independent test.** A second uploader repairs a same-origin path and runs it with saved sign-in. Exercise each creator-loss case and explicit takeover. Verify that only the new creator is charged after takeover and denied users cannot inspect or manage the feed.

- [X] T024 [P] [US3] Cover scoped PATCH, pause/resume/run and DELETE, revision conflicts, secret handling and read-only/public denial in apps/files/tests/Controller/FolderFeedManagementTest.php.
- [X] T025 [P] [US3] Test lost access, disablement, deletion, moved folders, target removal, failure streaks, takeover and missed events in apps/files/tests/Integration/FolderFeedLifecycleTest.php, including changes between fetch and publish.
- [X] T026 [US3] Implement management actions and saved-auth preview in apps/files/lib/Controller/FolderFeedController.php, apps/files/lib/Controller/LinkImportController.php and apps/files/lib/Service/FolderFeedManager.php. Validate revision and current rights, retain blank same-origin secrets, replace complete credentials or clear explicitly, preserve masked source on omission, invalidate stale runs and keep the file after management deletion.
- [X] T027 [US3] Register user, permission and node listeners plus periodic reconciliation in apps/files/lib/AppInfo/Application.php, apps/files/lib/Listener/FolderFeedLifecycleListener.php and apps/files/lib/BackgroundJob/ReconcileFolderFeeds.php. Follow node identity on moves, retire deleted targets/folders and pause on creator loss even if previously paused. Require confirmed eligible takeover for lifecycle resume and preserve creator on ordinary resume.
- [X] T028 [US3] Update terminal handling in apps/files/lib/Service/FolderFeedManager.php and apps/files/lib/Notification/Notifier.php. Notify creator on failure, creator and owner on fifth consecutive failure and eligible members with reason/action on creator loss. Reset streak on success/unchanged and exclude budget skips, disabled and superseded work. Emit actor-attributed lifecycle Activity and feed/creator/file update Activity in apps/files/lib/Activity/Provider.php.
- [X] T029 [US3] Implement localized edit, run, pause, resume, takeover and delete actions in apps/files/src/sidebar/FolderFeeds.vue with shared authenticated handlers, masked inputs and saved-sign-in status. Test member edits, actor display, takeover confirmation and stale revisions in apps/files/src/sidebar/FolderFeeds.spec.ts.

## Phase 6 — US5 Control transfers and account for changes (P1)

**Independent test.** Allow one internal host, deny another and run two downloads for one person against a small budget. Verify the ceiling, reasons, intact prior edition and redacted audit entries for both settings changes and transfers.

- [X] T030 [P] [US5] Test admin-only GET/PATCH, atomic validation, switches during queued work and publication, stricter schedules and upgrade defaults in apps/files/tests/Controller/FolderFeedSettingsControllerTest.php.
- [X] T031 [P] [US5] Cover actor attribution, redaction, consent transitions, exact metric aggregates and ordinary repeat-upload cohort in apps/files/tests/Integration/FolderFeedObservabilityTest.php.
- [X] T032 [US5] Implement the admin settings contract in apps/files/lib/Controller/FolderFeedSettingsController.php and localized controls in apps/files/src/views/SettingsAdmin.vue with tests in apps/files/src/views/SettingsAdmin.spec.ts. Serialize validated updates with publication, suspend schedules below the new minimum until edited and keep eligible one-offs available with feeds disabled.
- [X] T033 [US5] Emit admin audit events via apps/files/lib/Service/FolderFeedEvents.php for settings, lifecycle changed fields and each run or identifiable rejection. Include sanitized source, bytes, outcome and named user, schedule or trusted client address. Suppress secrets, capability paths, query values and unsafe exceptions across logging surfaces.
- [X] T034 [US5] Implement and register opt-in aggregates in apps/files/lib/OpenMetrics/FolderFeedMetrics.php and apps/files/appinfo/info.xml following data-model.md fields Metrics.Consent-gated daily counts, Metrics.run sizes for daily median, Metrics.successful/unchanged totals and Metrics.recent opaque folder/name fingerprints and upload times. Observe ordinary successful uploads in apps/files/lib/Listener/FolderFeedMetricsListener.php for the SC-005 numerator and denominator. Bound retention, clear state on opt-out and export only aggregates.
- [X] T035 [US5] Register daily cleanup in apps/files/appinfo/info.xml and apps/files/lib/BackgroundJob/CleanupFolderFeedTransfers.php for abandoned staging, expired claims, reservations and usage older than seven days. Verify reconciliation before cleanup and preservation of active work in apps/files/tests/Integration/FolderFeedCleanupTest.php.

## Phase 7 — US4 Publish a completed build (P2)

**Independent test.** Submit an override from an accountless client and then an empty request. Verify both runs address the same file and the second restores the default name. Check exact-body signing and the shared rolling-minute limit from two clients.

- [X] T036 [P] [US4] Cover public POST admission and every response in contracts/interfaces.md in apps/files/tests/Controller/FolderFeedTriggerControllerTest.php, including empty signed bodies, invalid JSON, unavailable feeds and zero queued work on rejection.
- [X] T037 [P] [US4] Test simultaneous admission across addresses, one-run overrides, origin isolation, safe rename conflicts and restored defaults in apps/files/tests/Integration/FolderFeedTriggerTest.php.
- [X] T038 [US4] Implement apps/files/lib/Controller/FolderFeedTriggerController.php and apps/files/lib/Service/FolderFeedTriggerAdmission.php. Validate capability, active triggered mode, creator authority, exact-body HMAC with constant-time comparison and optional URL/name. Under the feed lock insert admission and encrypted overrides with the queued run per data-model.md fields Trigger admission.Feed ID, Trigger admission.acceptance time and Trigger admission.run ID. Expire obsolete admissions, enforce 30 accepted per rolling minute across callers, return Retry-After on 429 and acknowledge only after commit.
- [X] T039 [US4] Wire signing setup/edit and authorized copy of the trigger URL in apps/files/src/components/LinkImportDialog.vue and apps/files/src/sidebar/FolderFeeds.vue. Test write-only signing controls, triggered-only copy and embedded behavior in apps/files/src/sidebar/FolderFeeds.spec.ts.

## Phase 8 — Polish and cross-cutting validation

- [X] T040 [P] Regenerate apps/files/openapi.json from controller and response definitions in apps/files/lib/ResponseDefinitions.php and compare generated routes, status codes and exposed fields with specs/001-folder-feeds/contracts/interfaces.md.
- [X] T041 [P] Run build/autoloaderchecker.sh, the build, SQLite and PostgreSQL PHP suites including core HTTP/storage, Vitest, integration and Playwright suites per specs/001-folder-feeds/quickstart.md. Verify SPDX headers, localized strings and tests for changed behavior.
- [ ] T042 Validate the full specs/001-folder-feeds/quickstart.md matrix on a live 36 instance and upgraded 35 instance, including two-worker contention, proxy routing, independent feeds, switch races and version recovery. Record versions and observations for human revalidation before submission. Use the four-partner beta exercise for SC-001 and the first full GA quarter for SC-005.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3. US5 uses the common transfer protections and feed events and can finish after US3. US4 uses US2 publication and US3 management. Complete all five stories before final validation. US5 precedes US4 in the checklist because it has launch priority P1. Verify trigger audit attribution again after US4.

Within each phase, complete numbered tasks in order except for the independent pairs or groups below. Each pair writes separate files and can begin after its phase prerequisites. Complete the tests before implementing their behavior.

| Phase | Parallel example |
| --- | --- |
| Foundation | T003, T004 and T005 cover authority, configuration and transport separately |
| US1 | T011 controller contract and T012 Files interaction |
| US2 | T018 creation/scheduling and T019 publication |
| US3 | T024 management contract and T025 worker lifecycle |
| US5 | T030 settings contract and T031 observability |
| US4 | T036 request contract and T037 admission/publication integration |
| Polish | T040 API generation and T041 automated verification, then T042 live validation |

## Implementation strategy

The first demonstrable increment is US1 with the shared permission, destination, byte-budget and safe-publication protections in place. Validate its notification and collision behavior before introducing persistent feeds. Add stable scheduled refreshes, shared maintenance, administrator controls and build triggers in turn. Run each story’s independent test at its checkpoint and repeat earlier acceptance cases after changes to shared services. The full release includes all five stories.
