<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Tasks: Add from Link and Folder Feeds

Use [plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/files.md) and [validation guide](quickstart.md). Paths start at repository root. Field references preserve the model's grouped labels. [P] marks independent work within a ready group. Write failing behavioral tests first and cover every changed branch. Use SPDX headers and run `bash build/autoloaderchecker.sh` whenever adding PHP files.

## Phase 1: Setup

- [X] T001 Verify PHP, frontend dependencies, cron and two disposable installations against specs/001-folder-feeds/quickstart.md and apps/files/appinfo/info.xml.
- [X] T002 Prepare configurable HTTP responses, redirect records, delays and interrupted streams in apps/files/tests/Fixtures/LinkSource.php for the acceptance scenarios.

## Phase 2: Foundational prerequisites

Block all stories until these controls pass.

- [X] T003 [P] Cover custom grants, wrapped mounts, public denial and account changes in apps/files/tests/Service/LinkAccessTest.php.
- [X] T004 [P] Exercise policy boundaries, DNS changes, mixed answers, proxy enforcement, hop limits and credential isolation in apps/files/tests/Service/LinkTransportTest.php.
- [X] T005 [P] Exercise concurrent reservations, midnight, abandoned grants and expiry in apps/files/tests/Db/TransferUsageTest.php.
- [X] T006 [P] Test FIFO claims, stale leases, duplicate completion and crash recovery in apps/files/tests/Db/TransferRunTest.php.
- [X] T007 Implement portable tables, unique keys, indexes and retention relationships for all records except derived membership and app config in apps/files/lib/Migration/Version4000Date20261225000000.php and bump apps/files/appinfo/info.xml for upgrades.
- [X] T008 [P] Register contract defaults in apps/files/lib/ConfigLexicon.php and validate complete replacements and independent gates in apps/files/lib/Service/LinkPolicy.php using data-model.md `Policy.Master and feeds flags`, `Policy.internal patterns`, `Policy.file cap`, `Policy.daily cap`, `Policy.minimum interval`, `Policy.revision`.
- [X] T009 [P] Resolve current effective CREATE through user mounts, account and operation rights, distinguishing home, Team and external storage in apps/files/lib/Service/LinkAccess.php using data-model.md `Folder membership.Folder node ID`, `Folder membership.resolved mount`, `Folder membership.owner`, `Folder membership.user and current permissions`.
- [X] T010 [P] Implement transactional byte grants, settlement, reconciliation and local-day splitting in apps/files/lib/Db/TransferUsage.php using data-model.md `Usage.UID`, `Usage.local date`, `Usage.consumed and reserved bytes`, `Usage.per-run outstanding grants`.
- [X] T011 [P] Implement durable queue, ordered claims, revision fencing, terminal transitions, recovery receipts and transactional delivery events in apps/files/lib/Db/TransferRun.php using data-model.md `Run.ID`, `Run.feed or import ID`, `Run.sequence`, `Run.revision`, `Run.responsible UID`, `Run.cause`, `Run.actor or trigger IP`, `Run.encrypted overrides`, `Run.due/queued/start/end times`, `Run.lease and fencing generation`, `Run.bytes`, `Run.result`, `Run.safe reason`, `Run.publication receipt`.
- [X] T012 Implement ICrypto protection, origin-bound auth actions and pre-log URL, exception and event sanitization in apps/files/lib/Service/LinkSecrets.php per contracts/files.md.
- [X] T013 Build bounded HEAD and GET using IClientService in apps/files/lib/Service/LinkTransport.php per research.md. Validate all destinations, bind approved addresses, preserve TLS and proxy rules, refuse unverifiable routing, rebuild redirects without foreign auth and disable cookies, decompression and automatic redirects. Verify handler guarantees in lib/private/Http/Client/Client.php.
- [X] T014 Register daily usage cleanup, lease recovery, orphan stage cleanup and stranded job redispatch via IJobList in apps/files/lib/BackgroundJob/TransferMaintenance.php and apps/files/appinfo/info.xml.

## Phase 3: User Story 1 – Import a file directly into Files (P1, MVP)

Import a shared drawing and leave Files. Verify progress, distinct complete copies, requester notices and denial for readers and public visitors.

### Tests

- [X] T015 [P] [US1] Cover preview, submit and requester polling responses, CSRF, folder scoping and expiry in apps/files/tests/Controller/LinkImportControllerTest.php.
- [X] T016 [P] [US1] Cover absent, inconsistent and excessive lengths, quota, locks, parallel naming, cleanup and notifications in apps/files/tests/Service/LinkImportTest.php.
- [X] T017 [P] [US1] Test menu visibility, paste errors, explicit naming and placeholder removal in apps/files/src/components/LinkDialog.spec.ts.

### Implementation

- [X] T018 [US1] Persist transient request data and enqueue one run atomically in apps/files/lib/Db/LinkImport.php using data-model.md `Import.ID`, `Import.requester`, `Import.folder ID`, `Import.encrypted source and optional auth`, `Import.chosen name`, `Import.progress`, `Import.creation time`.
- [X] T019 [US1] Implement response and URL suggestion precedence, explicit validation and locked Files suffix allocation including pending reservations in apps/files/lib/Service/LinkName.php.
- [X] T020 [US1] Implement estimate checks before GET, header checks, grant-before-read streaming to bounded private staging, digest, framing validation, progress and actual byte settlement on every outcome in apps/files/lib/Service/LinkDownload.php.
- [X] T021 [US1] Implement exclusive atomic creation across eligible mounts in apps/files/lib/Service/LinkPublisher.php following apps/dav/lib/Connector/Sabre/File.php hooks. Recheck actor, policy, access rules and owner quota under lock and fail safely without atomic support.
- [X] T022 [US1] Execute ID-only jobs in apps/files/lib/BackgroundJob/TransferWorker.php with preflight reauthorization, receipt reconciliation before retry, terminal cleanup and stable outcome dispatch.
- [X] T023 [US1] Register idempotent requester success and actionable failure notices including final name in apps/files/lib/Notification/LinkNotifier.php and apps/files/lib/AppInfo/Application.php.
- [X] T024 [US1] Wire authenticated preview, import and status routes in apps/files/appinfo/routes.php and apps/files/lib/Controller/LinkImportController.php with contract errors and capability responses.
- [X] T025 [US1] Implement generated URLs, opaque IDs and status polling in apps/files/src/services/link.ts and localized paste, auth and filename controls in apps/files/src/components/LinkDialog.vue.
- [X] T026 [US1] Register capability-aware New action in apps/files/src/init.ts and apps/files/src/newMenu/addFromLink.ts across authenticated, embedded and public contexts. Refresh listing and clear progress on completion or expiry.

## Phase 4: User Story 2 – Keep one shared report current (P1)

Schedule a report, share it and alternate identical and changed downloads. Verify stable references and versions only on change.

### Tests

- [X] T027 [P] [US2] Check create, list and detail contracts, initial queue atomicity and unsupported mounts in apps/files/tests/Controller/FeedControllerTest.php.
- [X] T028 [P] [US2] Cover missed slots, DST, minimum intervals and concurrent dispatch in apps/files/tests/BackgroundJob/FeedDispatcherTest.php.
- [X] T029 [P] [US2] Exercise interrupted promotion, moves, deletion, replacements, unchanged metadata and share continuity in apps/files/tests/Service/FeedPublicationTest.php.
- [X] T030 [P] [US2] Check schedule choices and direct-folder summaries in apps/files/src/sidebar/FeedsTab.spec.ts.

### Implementation

- [X] T031 [US2] Implement locked name reservation, encrypted configuration, initial enqueue and direct folder queries in apps/files/lib/Db/Feed.php using data-model.md `Feed.ID`, `Feed.folder ID`, `Feed.nullable unique target node ID`, `Feed.creator UID`, `Feed.display name`, `Feed.configured basename`, `Feed.encrypted source URL`, `Feed.normalized origin`, `Feed.auth kind and encrypted payload`, `Feed.schedule kind/day/time`, `Feed.next due`, `Feed.last local slot`, `Feed.pause cause`, `Feed.streak`, `Feed.revision`, `Feed.sequence`, `Feed.last success digest/size`, `Feed.last run summary`.
- [X] T032 [US2] Calculate future local slots per research.md in apps/files/lib/Service/FeedSchedule.php and register indexed batched time-sensitive dispatch with atomic advance and deduplication in apps/files/lib/BackgroundJob/FeedDispatcher.php and apps/files/appinfo/info.xml.
- [X] T033 [US2] Extend apps/files/lib/BackgroundJob/TransferWorker.php for creator billing, last-size estimates, current gates and once-only summary and streak transitions. Compare SHA-256 and length before any write.
- [X] T034 [US2] Implement guarded rename and replacement with rollback in lib/private/Files/LinkCommit.php and apps/files/lib/Service/LinkPublisher.php. Check parent, ID, ETag, revision and lease under lock, preserve versions and hooks, reconcile ambiguous receipts without replay.
- [X] T035 [US2] Track moves by ID, retire deleted targets and removed subtrees and cancel pending work in apps/files/lib/Listener/FeedNodeListener.php registered in apps/files/lib/AppInfo/Application.php.
- [X] T036 [US2] Expose authorized create and direct list/detail summaries with protected source projection in apps/files/lib/Controller/FeedController.php and apps/files/appinfo/routes.php.
- [X] T037 [US2] Add supported schedule controls and immediate creation in apps/files/src/components/LinkDialog.vue and register apps/files/src/sidebar/FeedsTab.vue via apps/files/src/init.ts with all contract summary fields, instance time, capability checks and refresh. Keep triggered selection hidden until US4.

## Phase 5: User Story 3 – Maintain a colleague’s feed (P1)

Repair a protected path as another uploader. Remove the last grant during a run and verify explicit takeover changes future charges.

### Tests

- [X] T038 [P] [US3] Cover PATCH, action and DELETE contracts, stale revisions, secret retention and foreign origin changes in apps/files/tests/Controller/FeedManagementTest.php.
- [X] T039 [P] [US3] Exercise multiple grants, account loss, in-flight cancellation, takeover, failure streaks and notice recipients in apps/files/tests/Listener/FeedEligibilityTest.php.
- [X] T040 [P] [US3] Verify blank secret behavior, rename, paused actions and takeover in apps/files/src/components/LinkDialog.spec.ts.

### Implementation

- [X] T041 [US3] Implement revision-checked partial edits, protected query retention, locked rename, manual pause, resume, run-now without schedule drift and configuration-only deletion in apps/files/lib/Service/FeedManagement.php.
- [X] T042 [US3] Register immediate share, group, mount and account change handlers in apps/files/lib/Listener/FeedEligibility.php and apps/files/lib/AppInfo/Application.php. Fill missing post-change events at mutation sites per research.md and reconcile in apps/files/lib/BackgroundJob/TransferMaintenance.php. Invalidate obsolete work and transfer creator only on explicit eligibility resume.
- [X] T043 [US3] Apply five-failure pause and success, skip and cancellation rules in apps/files/lib/BackgroundJob/TransferWorker.php and deliver creator, owner and current-member takeover notices in apps/files/lib/Notification/LinkNotifier.php.
- [X] T044 [US3] Wire member mutations and authorized saved-auth preview in apps/files/lib/Controller/FeedController.php, apps/files/lib/Controller/LinkImportController.php and apps/files/appinfo/routes.php.
- [X] T045 [US3] Add localized keep, replace and remove controls with origin prompts in apps/files/src/components/LinkDialog.vue and all member actions with conflict refresh in apps/files/src/sidebar/FeedsTab.vue.

## Phase 6: User Story 5 – Govern transfers (P1)

Allow one private host and exhaust a small budget. Compare refused requests, notices, member Activity and redacted audit records.

### Tests

- [X] T046 [P] [US5] Test admin-only GET/PUT, invalid atomic updates and pending work gates in apps/files/tests/Controller/LinkPolicyControllerTest.php.
- [X] T047 [P] [US5] Test read-time visibility, redaction, retries and disabled consumers in apps/files/tests/Activity/LinkActivityTest.php and apps/admin_audit/tests/Listener/LinkAuditTest.php.
- [X] T048 [P] [US5] Check opt-out, median, repeat denominator, key rotation and expiry in apps/files/tests/Service/LinkMetricsTest.php.
- [X] T049 [P] [US5] Verify defaults, unit conversion and invalid settings in apps/files/src/views/SettingsAdmin.spec.ts.

### Implementation

- [X] T050 [US5] Wire admin policy endpoints in apps/files/appinfo/routes.php and apps/files/lib/Controller/LinkPolicyController.php. Apply changes to pending work and recompute independent schedule suspensions without clearing pauses in apps/files/lib/Service/LinkPolicy.php.
- [X] T051 [US5] Add localized switches, host patterns, caps and interval controls in apps/files/src/views/SettingsAdmin.vue and show suspension reasons in apps/files/src/sidebar/FeedsTab.vue.
- [X] T052 [US5] Emit sanitized typed policy, import, management and run events in apps/files/lib/Service/LinkEvents.php from each mutation and terminal transaction. Retry delivery by stable ID independently of optional apps.
- [X] T053 [P] [US5] Register member-filtered Activity with actor, creator, cause and affected identities in apps/files/lib/Activity/LinkProvider.php and apps/files/lib/AppInfo/Application.php.
- [X] T054 [P] [US5] Register field changes and complete initiator and outcome audit projections per contract in apps/admin_audit/lib/Listener/LinkAudit.php and apps/admin_audit/lib/AppInfo/Application.php.
- [X] T055 [US5] Implement consent-gated aggregate provider and separate ordinary upload observation excluding publications in apps/files/lib/Service/LinkMetrics.php and apps/files/lib/Listener/UploadMetrics.php using data-model.md `Metrics.Local day`, `Metrics.counts by mode/result`, `Metrics.size frequencies`, `Metrics.repeat and eligible upload counts`. Register in apps/files/lib/AppInfo/Application.php and apply research.md rotation and expiry.

## Phase 7: User Story 4 – Refresh after a build (P2)

Submit an override then an empty request with and without signing. Verify defaults, rejected signatures and the shared rolling limit.

### Tests

- [X] T056 [P] [US4] Cover every public response, exact signed bytes, duplicate keys, rotation and multi-client concurrency in apps/files/tests/Controller/FeedTriggerControllerTest.php.
- [X] T057 [P] [US4] Verify temporary names, unchanged no-rename, default restoration, creator billing and client audit in apps/files/tests/Service/TriggeredRunTest.php.
- [X] T058 [P] [US4] Check copy, rotation and signing controls in apps/files/src/sidebar/FeedsTab.spec.ts.

### Implementation

- [X] T059 [US4] Serialize recognized calls before parsing and prune the rolling window in apps/files/lib/Db/TriggerCalls.php using data-model.md `Trigger calls.Feed ID and timestamp`, `Trigger calls.unique request ID`.
- [X] T060 [US4] Implement contract token generation, encrypted recovery, digest lookup, rotation, mode exit and signing actions in apps/files/lib/Service/FeedManagement.php and expose no-store member summaries in apps/files/lib/Controller/FeedController.php.
- [X] T061 [US4] Wire only public POST trigger exemption in apps/files/appinfo/routes.php and apps/files/lib/Controller/FeedTriggerController.php. Redact request paths, ignore session authority, enforce availability and rate, verify raw HMAC before strict decoding, validate overrides and return contract statuses including Retry-After.
- [X] T062 [US4] Queue encrypted single-run overrides with client address and apply origin isolation and changed-only naming in apps/files/lib/BackgroundJob/TransferWorker.php and apps/files/lib/Service/LinkPublisher.php. Restore defaults on next changed publication and erase overrides at completion.
- [X] T063 [US4] Enable triggered creation and signing in apps/files/src/components/LinkDialog.vue and URL copy and rotation in apps/files/src/sidebar/FeedsTab.vue.

## Phase 8: Polish & cross-cutting concerns

- [ ] T064 Add backend integration coverage in tests/lib/Files/LinkCommitTest.php for local, object, Team and external delivery, rollback, concurrent edits, cache identity and ordinary DAV behavior.
- [X] T065 Run specs/001-folder-feeds/quickstart.md automated commands plus changed core and audit suites. Verify fresh and upgraded defaults, portable migrations, bounded memory at maximum size and independent worker concurrency.
- [ ] T066 Document proxy log redaction in specs/001-folder-feeds/quickstart.md and perform its live scenarios with human verification before submission. Check 100 refreshes and zero unauthorized writes, excess transfers or secret disclosures.
- [X] T067 Track beta usability and seven-day latency separately from the 90-day opt-in repeat rate against SC-001, SC-003, SC-004 and SC-006 in specs/001-folder-feeds/spec.md using specs/001-folder-feeds/quickstart.md. Record pending windows separately from observed results.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US5 → US4 → final validation. This is the integration order. US5 policy UI can start after foundation, event integration needs the producers. US4 uses US2 publication and US3 management and completes US5 trigger audit coverage. Keep unfinished routes inaccessible. Run each phase's independent scenario before integration.

## Parallel examples

- US1 can start T015 and T016 together.
- US2 can start T027 and T028 together.
- US3 can start T038 and T039 together.
- US5 can start T046 and T047 together.
- US4 can start T056 and T057 together.

## Implementation strategy

Deliver US1 with all foundational controls as the MVP. Add scheduled continuity, collaborative management and governance in separate tested increments before enabling public triggers. Split reviews along these boundaries. Confirm the cross-subsystem design with maintainers before implementation.
