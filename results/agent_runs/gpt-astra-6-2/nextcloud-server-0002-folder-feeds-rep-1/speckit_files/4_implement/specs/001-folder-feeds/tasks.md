---
description: "Implementation tasks for Add from Link and Folder Feeds"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Add from Link and Folder Feeds

Use [the specification](spec.md) for story IDs and acceptance criteria, [the plan](plan.md) and [research](research.md) for implementation decisions, and [the contract](contracts/folder-feeds.md) for API, UI and event behavior. Paths are relative to the repository root. Use existing dependencies. Write the specified behavior tests first, verify they fail, and extend them alongside any additional logic. Tasks marked `[P]` can run together within the groups listed below.

## Phase 1: Setup
- [X] T001 Prepare the controlled HTTP fixture in `build/integration/features/bootstrap/FolderFeedContext.php` and register it in the Files Behat suite configuration. Support versioned bytes, metadata, Basic/bearer auth, redirects, streaming, interrupted responses and destination/byte observations for the quickstart scenarios.

## Phase 2: Foundational prerequisites
- [X] T002 [P] Cover fresh/upgrade defaults, boundary values, normalized hosts, switch combinations and atomic rejection of invalid updates in `apps/files/tests/Service/FolderFeedSettingsTest.php`.
- [X] T003 [P] Cover multi-path actor and creator resolution, public/read-only denial, target update/rename permission and underlying Team/external mount restrictions in `apps/files/tests/Service/FolderFeedAccessTest.php`.
- [X] T004 [P] Exercise actual connected-address enforcement, TLS, host label boundaries, redirects, proxy resolution and isolation from instance-wide local exceptions in `tests/lib/Http/Client/FolderFeedDestinationTest.php`; assert denied fixture hosts receive zero requests.
- [X] T005 [P] Cover concurrent reservations, midnight, unknown or understated lengths, interrupted claims and cleanup in `apps/files/tests/Service/TransferBudgetTest.php`.
- [X] T006 Implement portable feed and run tables, uniqueness, indexes and lease/publication state in `apps/files/lib/Migration/Version40000Date20261224000000.php`; register the upgrade through `apps/files/appinfo/info.xml` using the applicable Files version. Implement the definitions in [data-model.md](data-model.md) for `Feed.ID`, `Feed.folder node ID`, `Feed.responsible creator UID`, `Feed.configured name`, `Feed.protected source URL`, `Feed.normalized credential origin`, `Feed.auth type and encrypted secret`, `Feed.schedule kind`, `Feed.local time/day/zone`, `Feed.next due`, `Feed.trigger digest and encrypted capability`, `Feed.encrypted optional signing secret`, `Feed.state and pause reason`, `Feed.revision`, `Feed.failure streak`, `Feed.last run ID`, `Feed.nullable target node ID`, `Feed.last verified digest/etag`.
- [X] T007 Complete `apps/files/lib/Migration/Version40000Date20261224000000.php` with usage, reservation and trigger-admission storage; implement transactional queue intent, conditional claims, renewal, fencing and publication recovery records in `apps/files/lib/Db/FolderFeedRunMapper.php`. Cover duplicate dispatch and lease expiry in `apps/files/tests/Db/FolderFeedRunMapperTest.php`. Implement the definitions in [data-model.md](data-model.md) for `Run.ID`, `Run.optional feed ID`, `Run.folder ID`, `Run.requester or responsible UID`, `Run.initiation method`, `Run.actor UID or trusted request IP`, `Run.occurrence instant`, `Run.revision`, `Run.protected transient overrides`, `Run.state`, `Run.bytes`, `Run.timestamps`, `Run.result`, `Run.lease owner/expiry`, `Run.publication intent`.
- [X] T008 Implement validated settings snapshots and contract defaults for new and upgraded installations in `apps/files/lib/Service/FolderFeedSettings.php`. Implement the definitions in [data-model.md](data-model.md) for `Settings.Master/feeds booleans`, `Settings.normalized internal host patterns`, `Settings.max file bytes`, `Settings.daily bytes/person`, `Settings.minimum interval seconds`.
- [X] T009 Resolve folder and target nodes within each relevant signed-in user view in `apps/files/lib/Service/FolderFeedAccess.php`; expose current capabilities, check switches and effective permissions before effects, distinguish one-off and recurrence eligibility, scope all child IDs and use the folder owner for storage quota.
- [X] T010 Implement an opt-in per-request destination policy in `lib/private/Http/Client/Client.php` and `lib/private/Http/Client/DnsPinMiddleware.php`; apply it to previews and transfers in `apps/files/lib/Service/FolderFeedSource.php`. Validate HTTP(S), refuse embedded credentials, pin permitted addresses, enforce proxy and redirect contract, strip cross-origin credentials and localize policy denial.
- [X] T011 Implement atomic preflight and reserve-before-read accounting in `apps/files/lib/Service/TransferBudget.php`; enforce both ceilings using current settings, charge actual bytes to the responsible user across concurrent runs, settle unused reservations and recover abandoned claims. Register daily cleanup in `apps/files/lib/BackgroundJob/CleanTransferUsage.php` and `apps/files/appinfo/info.xml`. Implement the definitions in [data-model.md](data-model.md) for `Usage.Responsible UID`, `Usage.instance-local calendar date`, `Usage.charged bytes and outstanding reservations`.

## Phase 3: US1 — Bring a remote file into a folder (P1, MVP)

**Independent test.** Import a PDF twice, leave Files during retrieval and open both completed copies. Repeat with a failing source and verify the failure notice and intact folder.
- [X] T012 [P] [US1] Test preview, create and requester-scoped progress against all three import route contracts, including invalid names, cross-folder requests and authentication, in `apps/files/tests/Controller/LinkImportControllerTest.php`.
- [X] T013 [P] [US1] Test worker retries, ambiguous EOF, collision races, quota, locks, permission/policy changes and interruption before/after publication in `apps/files/tests/Service/LinkImportTest.php`; assert complete ordinary files and one terminal outcome.
- [X] T014 [P] [US1] Test dialog naming, navigation, capability gating and terminal placeholder reconciliation in `apps/files/src/components/LinkImportDialog.spec.ts`.
- [X] T015 [US1] Implement bounded private staging and exclusive first-free publication in `apps/files/lib/Service/LinkImport.php`, sharing safe part-file finalization with `apps/dav/lib/Connector/Sabre/File.php`. Enforce transport framing, budget, quota and final access checks under locks; reconcile durable intent after interruption, clean temporary bytes and reject unsupported atomic publication.
- [X] T016 [US1] Dispatch stored run IDs and reconcile unclaimed/expired work every five minutes in `apps/files/lib/BackgroundJob/DispatchFolderFeedRuns.php` and `apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php`; register jobs in `apps/files/appinfo/info.xml`. Persist progress, scrub transient secrets and emit outcomes once after commit.
- [X] T017 [US1] Implement preview, enqueue and progress in `apps/files/lib/Controller/LinkImportController.php` and `apps/files/appinfo/routes.php`. Apply the contract status codes, CSRF and access checks, origin-bound encrypted transient sign-in, Content-Disposition then path fallback, manual override and Files name validation.
- [X] T018 [US1] Wire the shared dialog and requester-only progress into `apps/files/src/components/LinkImportDialog.vue`, `apps/files/src/init.ts` and applicable signed-in folder integrations via `apps/files/src/sidebar/providers/standalone.ts` and `apps/files/src/reference-files.ts`. Restore active progress on return, reconcile real file entries and suppress public controls.
- [X] T019 [US1] Publish localized requester completion/failure notifications and actor-attributed link-added Activity via `apps/files/lib/Notification/FolderFeedNotifier.php`, `apps/files/lib/Activity/FolderFeedProvider.php` and `apps/files/lib/AppInfo/Application.php`; cover recipient selection and visibility in `apps/files/tests/Activity/FolderFeedProviderTest.php`.

## Phase 4: US2 — Keep one shared report current (P1)

**Independent test.** Create a daily feed, bookmark and share its first file, change the source and refresh twice. Verify next due, stable ID, one previous version and untouched mtime on the unchanged run.
- [X] T020 [P] [US2] Test feed creation/list and Run now contracts, first-run atomicity, DST gaps/repeats, schedule floor and catch-up deduplication in `apps/files/tests/Controller/FolderFeedControllerTest.php` and `apps/files/tests/Service/FolderFeedScheduleTest.php`.
- [X] T021 [P] [US2] Cover stable identity, etag-aware equality, occupied names, rename rollback, leases, crash recovery, same-feed serialization and independent feed concurrency in `apps/files/tests/Service/FolderFeedPublisherTest.php`.
- [X] T022 [P] [US2] Test schedule selection, summary fields, empty states and integration capabilities in `apps/files/src/components/FolderFeedsTab.spec.ts`.
- [X] T023 [US2] Implement zoned hourly/daily/weekly and trigger-only schedules in `apps/files/lib/Service/FolderFeedSchedule.php`; extend `apps/files/lib/BackgroundJob/DispatchFolderFeedRuns.php` for indexed due scans, atomic occurrence advancement and at most one catch-up under the current floor.
- [X] T024 [US2] Extend publication with feed-specific fencing and stable target binding in `apps/files/lib/Service/FolderFeedPublisher.php` and `apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php`. Compare current bytes under lock, avoid equal writes, preserve Versions, shares and Office references; support reversible rename plus update, initial keep-both and per-run names.
- [X] T025 [US2] Implement folder-scoped create/list/run routes in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Save feed and first queue intent atomically for all schedules. Persist result summaries and emit creation, file update and member-visible run Activity in `apps/files/lib/Activity/FolderFeedProvider.php`.
- [X] T026 [US2] Add Keep this up to date and schedule/zone inputs in `apps/files/src/components/LinkImportDialog.vue`; register `apps/files/src/components/FolderFeedsTab.vue` through `apps/files/src/main-sidebar.ts` and the standalone provider. Render all contract summary fields and Run now for eligible members in the selected folder.

## Phase 5: US5 — Control transfers and trace a change (P1)

**Independent test.** Allow one private fixture, deny another, set a small creator allowance and run a colleague’s feed. Verify actual bytes, budget-skip notice, unaffected caller allowance and sanitized audit outcome.
- [X] T027 [P] [US5] Test admin-only atomic settings writes, displayed defaults/ranges and effective changes in `apps/files/tests/Controller/FolderFeedSettingsControllerTest.php` and `apps/files/src/components/FolderFeedSettings.spec.ts`.
- [X] T028 [P] [US5] Test committed audit payloads and opt-in aggregates with known runs and ordinary uploads in `apps/files/tests/Listener/FolderFeedAuditTest.php` and `apps/files/tests/Service/FolderFeedMetricsTest.php`; check redaction, duplicates, median, repeat-window expiry and telemetry off.
- [X] T029 [US5] Expose validated settings through `apps/files/lib/Controller/FolderFeedSettingsController.php` and `apps/files/appinfo/routes.php`; render the localized Files admin controls via `apps/files/src/main-settings-admin.ts` and `apps/files/src/components/FolderFeedSettings.vue`, using consistent binary units.
- [X] T030 [US5] Handle committed settings/feed changes and every terminal run in `apps/files/lib/Listener/FolderFeedAudit.php`; register with admin audit and log contract fields including sign-in changes, safely redacted source and trusted initiator. Deliver creator failure/budget-skip notices through `apps/files/lib/Notification/FolderFeedNotifier.php`.
- [X] T031 [US5] Implement opt-in local aggregates and expiring keyed repeat detection in `apps/files/lib/Service/FolderFeedMetrics.php`, with publication and ordinary-upload listeners in `apps/files/lib/AppInfo/Application.php`; expose only aggregate measurements using a consistent rollout denominator. Implement the definitions in [data-model.md](data-model.md) for `Telemetry.Opt-in counters by day and schedule`, `Telemetry.run-size distributions for median`, `Telemetry.comparable upload totals and repeats`.

## Phase 6: US3 — Maintain a colleague’s feed (P2)

**Independent test.** Edit a Basic-auth path as another uploader, run with the saved password, revoke creator access and explicitly resume. Verify takeover, future billing, and creator/owner notices on the fifth consecutive failure.
- [X] T032 [P] [US3] Cover edit/pause/resume/delete contracts, revision conflicts, same-origin retain/replace/clear, origin changes and secret-free summaries in `apps/files/tests/Controller/FolderFeedManagementTest.php`.
- [X] T033 [P] [US3] Test creator disable/deletion, share changes, idle reconciliation, takeover billing, failure thresholds, queued fences and folder/target lifecycle in `apps/files/tests/Service/FolderFeedLifecycleTest.php`.
- [X] T034 [P] [US3] Cover protected edit fields, member actions and takeover explanation in `apps/files/src/components/FolderFeedEditor.spec.ts`.
- [X] T035 [US3] Implement Basic/bearer/anonymous credential editing and origin binding via existing crypto in `apps/files/lib/Service/FolderFeedCredentials.php`; implement revision-checked management routes in `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Validate source and rename collisions; deleting a feed retains its file.
- [X] T036 [US3] Apply lifecycle transitions and revision fences in `apps/files/lib/Service/FolderFeedLifecycle.php`; wire node/share/user listeners in `apps/files/lib/AppInfo/Application.php` plus periodic reconciliation in `apps/files/lib/BackgroundJob/DispatchFolderFeedRuns.php`. Follow folder IDs, cancel deleted targets/folders, pause on creator loss, transfer responsibility only on eligible resume, and apply failure/reset/skip rules.
- [X] T037 [US3] Emit each management change and pause reason to Activity and audit after commit, with member access-loss/takeover and creator/owner threshold notifications in `apps/files/lib/Activity/FolderFeedProvider.php` and `apps/files/lib/Notification/FolderFeedNotifier.php`; recheck recipient visibility.
- [X] T038 [US3] Wire edit, pause, resume and delete through `apps/files/src/components/FolderFeedEditor.vue` and `apps/files/src/components/FolderFeedsTab.vue` across sidebar providers. Show saved-field hint, explicit removal, conflicts and takeover consequences without prefilling sensitive values.

## Phase 7: US4 — Publish the latest build report (P2)

**Independent test.** Copy a trigger URL, submit a one-run override followed by an empty body and verify the same target returns to its saved name. Check signed and refused requests against the contract.
- [X] T039 [P] [US4] Cover raw-body signing, exact responses, empty/invalid JSON, ephemeral overrides and denied admissions in `apps/files/tests/Controller/FolderFeedTriggerControllerTest.php`; cover simultaneous callers and window expiry in `apps/files/tests/Db/TriggerAdmissionTest.php`.
- [X] T040 [P] [US4] Test trigger-only copy visibility and signing-secret retention/removal in `apps/files/src/components/FolderFeedTrigger.spec.ts`.
- [X] T041 [US4] Implement unguessable encrypted capabilities with indexed lookup digest, optional protected signing secret and authenticated no-store copy action in `apps/files/lib/Service/FolderFeedTrigger.php` and `apps/files/lib/Controller/FolderFeedController.php`. Wire signing configuration and copy into `apps/files/src/components/FolderFeedTrigger.vue` and the shared feed editor/tab.
- [X] T042 [US4] Implement the sessionless POST in `apps/files/lib/Controller/FolderFeedTriggerController.php` and `apps/files/appinfo/routes.php`. Use shared rolling admission, constant-time raw-body HMAC verification before parsing, strict overrides, creator/policy checks and atomic enqueue with trusted client IP. Enforce the full response matrix and prevent capability disclosure in application diagnostics. Implement the definitions in [data-model.md](data-model.md) for `Trigger admission.Feed ID`, `Trigger admission.received instant`, `Trigger admission.admission ID`.

## Phase 8: Polish and cross-cutting validation
- [X] T043 [P] Regenerate and review `apps/files/openapi.json` against `specs/001-folder-feeds/contracts/folder-feeds.md`; verify all route statuses, sensitive responses and integration consumers.
- [X] T044 [P] Automate end-to-end scenarios in `build/integration/files_features/folder-feeds.feature` using the controlled fixture, including policy changes, quotas, proxy behavior, Versions, identity after moves, concurrent transfers, ordinary trash and restart recovery.
- [X] T045 Run the PHP, Vitest, integration and build checks listed in `specs/001-folder-feeds/quickstart.md`, including affected core HTTP/DAV suites and `build/autoloaderchecker.sh`. Verify new PHP classes load, localized strings resolve and existing DAV behavior still passes.
- [ ] T046 Execute `specs/001-folder-feeds/quickstart.md` on fresh and upgraded disposable instances with a human contributor before submission. Check Files, public and embedded contexts, redact private trigger routes from server/proxy access logs and traces, and verify with disposable secrets. Record partner beta evidence against SC-001–004 and the comparable pre/post SC-005 measurement for release 36; confirm Appendix A fixtures when supplied.

## Dependencies and execution order
Setup → foundation → US1 → US2. US5 uses the shared worker and feed run events from US2. US3 extends US2 management and the US5 audit/notification handlers. US4 extends the management UI and origin-bound credential handling from US3. Polish follows all five stories. Within a phase, complete the behavior tests before wiring the implementation. Finish each story by running its independent test.

## Parallel examples

| Story | Tasks that can start together after prerequisites |
|---|---|
| US1 | T012–T014 cover import endpoints, worker behavior and dialog state in separate suites. |
| US2 | T020–T022 cover scheduling, stable publication and sidebar rendering. |
| US5 | T027–T028 cover admin settings and observability. |
| US3 | T032–T034 cover management, lifecycle and editor behavior. |
| US4 | T039–T040 cover trigger admission and copy/signing UI. |

## Implementation strategy

Deliver US1 with the shared access, destination and accounting safeguards as the first demonstrable increment. Add stable scheduled publication and administrator controls for the P1 partner workflows, then team maintenance and pipeline triggers. Use the five independent tests as acceptance checkpoints. The January 14 beta uses the supplied scenarios pending Appendix A. The February 18 freeze requires live validation; the under-4% repeat-upload target requires subsequent rollout observations.
