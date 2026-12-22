<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks: Add from Link and Folder Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Tests** — Write each story's behavioral tests before its implementation. The quickstart calls for PHPUnit, database-backed concurrency checks, Vitest, and live validation.

**Format** — Repository-relative paths identify implementation targets. `[P]` marks work that can run concurrently after its prerequisites. Story IDs follow the specification. US5 precedes US4 because US5 has P1 priority, and shared policy enforcement is foundational to both imports and feeds.

## Phase 1 — Setup

- [X] T001 Prepare controlled HTTP fixtures in `apps/files/tests/Fixtures/LinkTransferRouter.php` and document their use in `specs/001-add-link-folder-feeds/quickstart.md`, including fixed and changing bodies, protected sources, redirects, unknown and inaccurate lengths, interrupted responses, and request/byte counts.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Test shared transfer safeguards and accounting in `apps/files/tests/Service/LinkTransferServiceTest.php` and `apps/files/tests/Integration/TransferAllowanceTest.php`, including policy changes, effective redirect destinations, cross-origin credential stripping, proxy routing, announced and actual limits, concurrent reservation, interrupted-worker fencing, midnight rollover, and unlimited-mode accounting.
- [X] T003 [P] Test durable claim, recovery and reporting idempotency in `apps/files/tests/Integration/LinkRunRepositoryTest.php`, including ordered same-feed execution, concurrent different feeds, duplicate due slots, and recovery after dispatch or publication interruption.
- [X] T004 [P] Test policy defaults, generic configuration validation, and destination pattern matching in `apps/files/tests/Service/LinkTransferPolicyTest.php`.
- [X] T005 [P] Define typed feature policy and scoped folder eligibility in `apps/files/lib/Service/LinkTransferPolicy.php` and `apps/files/lib/Service/LinkFolderAccess.php`. Implement `Policy.Master and feeds switches`, `Policy.internal hostname list`, `Policy.max file bytes`, `Policy.daily budget bytes` and `Policy.minimum schedule interval` from [data-model.md](data-model.md), including defaults on fresh and upgraded instances. Resolve canonical folder and owner through current member scope and exclude unsupported feed mounts.
- [X] T006 [P] Add the versioned Files migration in `apps/files/lib/Migration/Version3600Date20261208000000.php`. Implement schema types, optionality, indexes and uniqueness from [data-model.md](data-model.md) for `Feed.ID`, `Feed.canonical owner UID and folder file ID`, `Feed.creator UID`, `Feed.display name`, `Feed.configured filename`, `Feed.source URL and normalized origin`, `Feed.encrypted credentials`, `Feed.schedule kind`, `Feed.weekday/time/time zone`, `Feed.next due instant`, `Feed.state`, `Feed.failure streak`, `Feed.revision`, `Feed.nullable tracked file ID`, and `Feed.last terminal run summary`. Implement [data-model.md](data-model.md) schema rules for `Trigger Authorization.Feed ID`, `Trigger Authorization.unique token digest`, `Trigger Authorization.encrypted token for authorized copying`, `Trigger Authorization.encrypted signing secret`, `Trigger Authorization.generation`, `Trigger admission.Feed ID` and `Trigger admission.timestamp per admitted call`.
- [X] T007 Extend the migration in `apps/files/lib/Migration/Version3600Date20261208000000.php` with [data-model.md](data-model.md) schema rules for `Run.ID`, `Run.optional feed ID`, `Run.canonical target identity`, `Run.initiator kind and actor or trusted request IP`, `Run.charged UID`, `Run.feed revision`, `Run.encrypted effective URL/credentials when persisted`, `Run.effective filename`, `Run.due occurrence`, `Run.requested/start/end times`, `Run.state`, `Run.bytes`, and `Run.outcome and recovery metadata`. Add the accounting schema and indexes for `Allowance.Charged UID`, `Allowance.instance-local day`, `Allowance.settled bytes and reserved bytes`, `Transfer reservation.Run ID`, `Transfer reservation.allowance day`, `Transfer reservation.granted bytes`, `Transfer reservation.settled progress` and `Transfer reservation.worker ownership` from [data-model.md](data-model.md).
- [X] T008 [P] Implement the run repository and queue dispatch in `apps/files/lib/Db/LinkRunRepository.php`, `apps/files/lib/BackgroundJob/LinkRunJob.php` and `apps/files/lib/BackgroundJob/LinkRunRecoveryJob.php`. Use opaque job IDs, ordered per-feed claims, fenced recovery, durable publication intent and terminal reporting state. Encrypt persisted run secrets, scrub on completion, and reconcile lost dispatches and abandoned artifacts.
- [X] T009 [P] Implement atomic byte grants, settlement and reclamation in `apps/files/lib/Db/TransferAllowanceRepository.php` and `apps/files/lib/Service/TransferAllowanceService.php`, including seven-day retention, current limit and day reevaluation, and conservative interrupted-read reconciliation under a fenced claim.
- [X] T010 Implement metadata-only inspection and bounded, staged streaming with hashing in `apps/files/lib/Service/LinkTransferService.php` and `apps/files/lib/Service/LinkDestinationPolicy.php`. Reuse HTTP client and address classification patterns in `lib/private/Http/Client/` and `lib/private/Net/IpAddressClassifier.php`. Enforce current destination policy through connection establishment on every hop, respect enforceable proxy routing, cap redirects, scope credentials to origin, and reserve and charge actual body bytes.
- [X] T011 Register shared jobs, worker services and authenticated capability wiring in `apps/files/appinfo/info.xml` and `apps/files/lib/AppInfo/Application.php`. Wire execution checks before network and publication operations and remove staging data after terminal or abandoned work.

## Phase 3 — User Story 1: Import a file from a link (P1)

**Goal** — Import a remote file into a writable Files folder and continue working while it downloads.

**Independent test** — Submit a URL into a folder containing a same-name file. Verify the pending row, separate completed copy and notification. Exercise a rejected URL, invalid filename or failed sign-in and verify cleanup.

- [X] T012 [P] [US1] Test inspection, submission and requester-only status routes from `specs/001-add-link-folder-feeds/contracts/interfaces.md` in `apps/files/tests/Controller/LinkImportControllerTest.php`, covering safe names, private status and denied member and public-link access.
- [X] T013 [P] [US1] Test collision, quota/access/locking failure, enqueue-to-write revocation, cleanup and completion notification in `apps/files/tests/Integration/LinkImportTest.php`.
- [X] T014 [P] [US1] Test context visibility, filename override and pending-row replacement or removal in `apps/files/src/newMenu/addFromLink.spec.ts`.
- [X] T015 [US1] Implement inspection, import submission and status with OCS contracts in `apps/files/lib/Controller/LinkImportController.php`, `apps/files/lib/Service/LinkImportService.php` and `apps/files/appinfo/routes.php`. Enforce current Upload access before inspection or enqueue, validate sign-in modes and names, and return actionable errors.
- [X] T016 [US1] Implement worker publication and terminal notifications in `apps/files/lib/Service/LinkImportPublisher.php`, `apps/files/lib/BackgroundJob/LinkRunJob.php` and `apps/files/lib/Notification/LinkTransferNotifier.php`. Recheck member permissions and current policy, use standard keep-both naming and storage checks, and notify on success, failure and budget exhaustion.
- [X] T017 [US1] Wire New → Add from link, dialog inspection and pending state in `apps/files/src/newMenu/addFromLink.ts`, `apps/files/src/components/LinkImportDialog.vue` and `apps/files/src/services/linkImports.ts`. Refresh via normal list integration on success and remove failed placeholders. Gate controls in authenticated Files and verify exclusion from public, picker and reference contexts.

## Phase 4 — User Story 2: Keep a shared file current (P1)

**Goal** — Schedule a report refresh that preserves the file's identity and version history.

**Independent test** — Create a scheduled feed and run changed, identical and changed source content against the initial file. Verify the original share link and favourite, two previous versions, owner quota and next run.

- [X] T018 [P] [US2] Test feed create/list contracts and owner-backed folder eligibility in `apps/files/tests/Controller/FolderFeedControllerTest.php`, including initial queueing and safe summary fields.
- [X] T019 [P] [US2] Test hourly, daily and weekly scheduling, timezone defaults, DST gaps/repeats, coalescing, minimum interval and deduplicated enqueue in `apps/files/tests/Service/FolderFeedScheduleTest.php`.
- [X] T020 [P] [US2] Test stable identity, external edits, unchanged content, versions, collision, storage denial and interrupted publication in `apps/files/tests/Integration/FolderFeedPublicationTest.php`.
- [X] T021 [P] [US2] Test feed creation and list summaries in `apps/files/src/sidebar/providers/folderFeeds.spec.ts`.
- [X] T022 [US2] Implement canonical folder identity, feed creation and revision-aware feed persistence in `apps/files/lib/Db/FolderFeedRepository.php` and `apps/files/lib/Service/FolderFeedService.php`. Store encrypted sign-in and normalized origin, charge runs to the creator, and commit the initial run with feed creation.
- [X] T023 [US2] Implement schedule calculation and atomic due dispatch in `apps/files/lib/Service/FolderFeedSchedule.php` and `apps/files/lib/BackgroundJob/FolderFeedScheduleJob.php`, registering the timed job in `apps/files/appinfo/info.xml`.
- [X] T024 [US2] Implement stable-ID publication in `apps/files/lib/Service/FolderFeedPublisher.php` and route feed runs in `apps/files/lib/BackgroundJob/LinkRunJob.php`. Reconcile content digests against current file revisions, preserve quota, locking, access and version events, and recover update/rename failures on local and primary object storage. Follow `Feed.nullable tracked file ID` and tracked digest rules in [data-model.md](data-model.md).
- [X] T025 [US2] Expose create and list including the last run and next scheduled slot in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Return sanitized private summaries with sign-in presence only.
- [X] T026 [US2] Add Keep this up to date and the Feeds tab in `apps/files/src/components/LinkImportDialog.vue`, `apps/files/src/sidebar/providers/folderFeeds.ts`, `apps/files/src/sidebar/setup.ts`, `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/folderFeeds.ts`.

## Phase 5 — User Story 3: Maintain a colleague’s feed (P1)

**Goal** — Let eligible collaborators manage feeds and explicitly assume responsibility after creator access loss.

**Independent test** — Edit and run an authenticated feed as a collaborator with saved sign-in retained. Revoke the creator’s Upload access, verify pause and notices, resume as the collaborator and verify a second pause after five failures. Confirm read-only and public access is denied.

- [X] T027 [P] [US3] Extend management contract coverage in `apps/files/tests/Controller/FolderFeedControllerTest.php` for peer actions, stale revisions, current Upload checks, deletion and keep/replace/clear sign-in with origin changes.
- [X] T028 [P] [US3] Test creator access loss, disablement and deletion, takeover, node deletion and moves, execution races and failure streak transitions in `apps/files/tests/Integration/FolderFeedLifecycleTest.php`.
- [X] T029 [P] [US3] Test management controls, redacted editing and action results in `apps/files/src/components/FolderFeedsTab.spec.ts`.
- [X] T030 [US3] Implement edit, pause, resume, delete and manual enqueue in `apps/files/lib/Service/FolderFeedService.php`, `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Serialize mutations with publication, reject stale work, preserve tracked identity on an authorized filename change and keep the file on explicit feed deletion.
- [X] T031 [US3] Implement user and node lifecycle listeners plus periodic reconciliation in `apps/files/lib/Listener/FolderFeedLifecycleListener.php`, `apps/files/lib/BackgroundJob/LinkRunRecoveryJob.php` and `apps/files/lib/AppInfo/Application.php`. Preserve feeds across folder moves/share aliases, remove feeds on tracked or containing-node deletion, and recheck eligibility before fetching and publishing, including the manual actor's permission.
- [X] T032 [US3] Apply run summaries, pause transitions, takeover and localized recipient notices in `apps/files/lib/Service/FolderFeedService.php` and `apps/files/lib/Notification/LinkTransferNotifier.php`. Reset streak on success including unchanged outcomes, preserve it on skips, notify the charged user on budget exhaustion, and notify the creator and owner after five failures.
- [X] T033 [US3] Add feed-edit, pause/resume, delete and Run now controls in `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/folderFeeds.ts`, including sign-in choices, conflicts, safe source replacement and action availability.

## Phase 6 — User Story 5: Control and review transfers (P1)

**Goal** — Let administrators configure limits and review outcomes with sensitive values redacted.

**Independent test** — Configure a permitted internal host and low limits. Test redirects and concurrent unknown-length transfers, then inspect terminal audit records for origin, outcome, bytes and redaction.

- [X] T034 [P] [US5] Test settings validation, switches, defaults and schedule blocking in `apps/files/tests/Settings/LinkTransferSettingsTest.php`.
- [X] T035 [P] [US5] Test Activity, audit fields/redaction and exactly-once terminal reporting in `apps/files/tests/Integration/LinkTransferReportingTest.php`.
- [X] T036 [P] [US5] Test opt-in state, aggregate calculations, 48-hour large-upload matching and expiry in `apps/files/tests/Service/LinkTransferMetricsTest.php`.
- [X] T037 [P] [US5] Wire typed configuration into Files administration in `apps/files/lib/Settings/AdminSettings.php`, `apps/files/lib/Service/SettingsService.php` and `apps/files/src/components/LinkTransferSettings.vue`. Preserve effective settings on rejection and show schedules blocked by a raised minimum.
- [X] T038 [US5] Emit localized folder Activity and sanitized critical audit events in `apps/files/lib/Activity/LinkTransferActivity.php` and `apps/files/lib/Service/LinkTransferReporting.php`. Connect policy changes, feed lifecycle and terminal runs, recording edited fields, run identity, initiator kind, manual actor or trusted trigger IP, bytes and outcome. Deduplicate terminal events and omit sensitive URL parts and secrets.
- [X] T039 [US5] Implement default-off aggregate metrics and admin export in `apps/files/lib/Service/LinkTransferMetrics.php`, `apps/files/lib/Listener/LinkTransferMetricsListener.php` and `apps/files/lib/Settings/AdminSettings.php`. Count the specified import, schedule, daily run, median-size and unchanged metrics. Match ordinary uploads over 50 MB by expiring keyed folder/name digest, export aggregates and clear state on opt-out.

## Phase 7 — User Story 4: Refresh a report from a build (P2)

**Goal** — Let an authorized HTTPS build request a refresh with optional per-run overrides.

**Independent test** — Submit default and same-origin override requests against a trigger-only feed. Verify queued responses, signature rejection, capability rotation, rate limiting, and return to the configured name while preserving file identity.

- [X] T040 [P] [US4] Test external trigger and management rotation contracts in `apps/files/tests/Controller/FolderFeedTriggerControllerTest.php`, including raw-body signatures, empty bodies, invalid input, HTTPS, rotation, redaction and each documented status code.
- [X] T041 [P] [US4] Test database-backed rolling admission, per-run override isolation, name restoration on identical content and stale work rejection in `apps/files/tests/Integration/FolderFeedTriggerTest.php`.
- [X] T042 [P] [US4] Test trigger-only creation, copy and rotation UI in `apps/files/src/components/FolderFeedTriggerControls.spec.ts`.
- [X] T043 [US4] Implement trigger capability generation, encrypted copy/signing data, atomic rotation and schedule-mode cleanup in `apps/files/lib/Db/FolderFeedTriggerRepository.php`, `apps/files/lib/Service/FolderFeedTriggerService.php` and `apps/files/lib/Service/FolderFeedService.php`. Enforce trigger authorization and rolling admission rules in [data-model.md](data-model.md).
- [X] T044 [US4] Implement the external POST route and management rotation in `apps/files/lib/Controller/FolderFeedTriggerController.php`, `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Verify capability and configured signature before admission, validate bounded JSON and current eligibility, and return contract responses. Route overrides through current same-origin and address policy, preserve configured defaults, and wire trusted caller IP into audit.
- [X] T045 [US4] Complete trigger filename handling in `apps/files/lib/Service/FolderFeedPublisher.php` and trigger-only creation, copy and rotation in `apps/files/src/components/FolderFeedTriggerControls.vue`, `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/folderFeeds.ts`. Restore the configured name on a later successful default run even when bytes are identical.

## Phase 8 — Polish and cross-cutting validation

- [X] T046 Run the SQLite, PostgreSQL and Vitest checks in `specs/001-add-link-folder-feeds/quickstart.md` and run `build/autoloaderchecker.sh` after the PHP additions. Resolve scoped failures.
- [X] T047 Run the live scenarios in `specs/001-add-link-folder-feeds/quickstart.md`, including local and primary object storage, proxy routing, public upload links, picker/reference contexts, concurrent workers, audit sink and telemetry opt-out. Verify ingress redaction for the trigger route and record contributor-reproducible results there.
- [X] T048 Record the design-partner import timing protocol, post-GA aggregate measurement protocol, and beta and 36.0.0 targets in `specs/001-add-link-folder-feeds/quickstart.md`.

## Dependencies and execution order

- Setup → foundation → US1 → US2 → US3 → US5 → US4 → final validation is the sequential delivery order.
- US1 and US2 depend on the foundation. US2's backend can start alongside US1 once the foundation is ready. Integrate the shared dialog and worker edits sequentially.
- US3 builds on US2 feed persistence and publication. US5 settings and metrics work can start after the foundation. Integrate reporting with US1–US3 before closing US5.
- US4 needs US2 publication and US3 revision/lifecycle controls. Its trigger audit integration uses US5 reporting.
- Within each story, write behavioral tests first. Complete models and services before routing and UI integration. Serialize changes to shared files.

## Parallel execution examples

| Story | Independent work |
| --- | --- |
| US1 | T012 contract tests, T013 worker tests and T014 frontend tests |
| US2 | T018 contract tests, T019 scheduler tests, T020 publication tests and T021 frontend tests |
| US3 | T027 contract tests, T028 lifecycle tests and T029 frontend tests |
| US5 | T034 settings tests, T035 reporting tests and T036 metrics tests |
| US4 | T040 trigger tests, T041 database tests and T042 frontend tests |

## Implementation strategy

1. Deliver US1 as the MVP after shared policy, accounting and durable dispatch. Verify the authenticated import journey and applicable live failure cases before demonstrating it.
2. Add scheduled feeds and then collaborator management. Validate file identity and lifecycle outcomes before exposing an external trigger.
3. Complete admin settings, reporting and metrics, then add the trigger workflow and run full live validation before submission.
