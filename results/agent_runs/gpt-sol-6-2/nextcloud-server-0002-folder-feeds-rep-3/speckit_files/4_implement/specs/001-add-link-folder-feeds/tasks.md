<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Add from Link and Folder Feeds"
---

# Tasks — Add from Link and Folder Feeds

Inputs are [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [interfaces.md](contracts/interfaces.md), and [quickstart.md](quickstart.md). Paths are relative to the repository root. New implementation files are proposed at the paths listed. Tests precede the behavior they cover, as required by the plan and repository guidelines.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable Nextcloud 36 validation instance, controlled HTTP(S) fixture, account and mount matrix, cron and SQLite/PostgreSQL test environments using `specs/001-add-link-folder-feeds/quickstart.md`. Record transport/proxy and staged publication compatibility findings there before relying on either integration.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Add settings, upgrade-default and eligibility tests in `apps/files/tests/Service/LinkTransferPolicyTest.php` for role, share, mount and switch combinations.
- [ ] T003 [P] Add transport, ledger, queue and publication regression coverage in `apps/files/tests/Service/LinkTransferTest.php` for per-hop policy including proxy behavior, credential scope, lying sizes, concurrent charges, UTC rollover, stale claims, interrupted writes and retry recovery.
- [ ] T004 Implement validated defaults and limits from the administration contract in `apps/files/lib/ConfigLexicon.php` and expose effective authenticated feature flags in `apps/files/lib/Capabilities.php`.
- [ ] T005 Implement shared current-folder authorization and stable identity in `apps/files/lib/Service/LinkTransferPolicy.php`. Apply the `data-model.md` definitions for `Folder membership.Folder identity`, `Folder membership.acting UID`, `Folder membership.current mount` and `Folder membership.permissions`. Resolve Upload in the acting account's view and apply home-storage provenance for feeds. Check ordinary file permissions and use the folder owner's storage quota at publication.
- [X] T006 Create portable feed, trigger, import, run and usage persistence via `apps/files/lib/Migration/Version36000Date20261208000000.php` and `apps/files/lib/Db/LinkTransferMapper.php`. Implement the field definitions in `data-model.md` for `Feed.ID`, `Feed.folder storage identity`, `Feed.file ID`, `Feed.creator UID`, `Feed.display name`, `Feed.source URL`, `Feed.canonical origin`, `Feed.credential mode`, `Feed.ciphertext`, `Feed.saved filename`, `Feed.managed file ID`, `Feed.schedule`, `Feed.local slot`, `Feed.next UTC due time`, `Feed.pause reason`, `Feed.failure streak`, `Feed.last result/time/size`, and `Feed.configuration revision`. Preserve historical creator references and enforce unique managed-file associations and recurring slots.
- [ ] T007 Implement durable opaque-ID jobs, conditional claim/fence, bounded retry and terminal cleanup in `apps/files/lib/Db/LinkTransferMapper.php` and `apps/files/lib/BackgroundJob/LinkTransferJob.php`. Follow `data-model.md` for `Run.ID`, `Run.feed reference`, `Run.import reference`, `Run.origin`, `Run.initiator UID`, `Run.trigger IP`, `Run.charge UID`, `Run.generation`, `Run.scheduled slot`, `Run.run overrides`, `Run.state`, `Run.lease/fence`, `Run.attempts`, `Run.bytes`, `Run.outcome` and `Run.timestamps`. Guard fetch and publication with current permission, switches and definition state. Reconcile persisted publication evidence before a retry.
- [ ] T008 Implement guarded probe and download transport in `apps/files/lib/Service/LinkSourceClient.php` and `lib/private/Http/Client/Client.php` using the research decisions for DNS pinning, redirect cap, proxy enforcement, canonical origins, HTTPS-only credential attachment, bounded metadata retrieval and secret-safe errors. Preserve the instance-wide local remote server setting.
- [ ] T009 Implement atomic preflight, stream reservations, settlement and seven-day reconciliation in `apps/files/lib/Service/LinkTransferBudget.php` and `apps/files/lib/Db/LinkTransferMapper.php`. Apply `data-model.md` definitions for `Transfer usage.UID`, `Transfer usage.UTC day`, `Transfer usage.consumed bytes`, `Transfer usage.reserved bytes` and `Transfer usage.reservation ownership by run`. Count received bytes on partial and unchanged transfers and enforce both limits under concurrent workers.
- [ ] T010 Wire guarded streaming, private temporary staging, deadlines, ordinary quota checks and publication locking into `apps/files/lib/Service/LinkTransferService.php` and `apps/files/lib/BackgroundJob/LinkTransferJob.php`. Prove interrupted publication leaves the last successful content intact on supported storage before exposing either feature.

## Phase 3 — User Story 1 (P1) — Import a file from a link

**Goal** — Download a link in the background into the current writable folder.

**Independent test** — Import a controlled document with a duplicate filename. Confirm progress, notification and both files. Repeat with a refused destination, invalid filename, or interrupted transfer and confirm the reason and absence of incomplete files.

- [ ] T011 [P] [US1] Test probe, enqueue, owner-only status and errors from `contracts/interfaces.md` in `apps/files/tests/Controller/LinkImportControllerTest.php`, including name fallback, no partial publication and keep-both collisions.
- [ ] T012 [P] [US1] Cover dialog, page reload, completion and context eligibility in `tests/playwright/e2e/files/link-import.spec.ts` with writable, read-only, public and eligible authenticated mount scenarios.
- [ ] T013 [US1] Implement probe naming, explicit name validation, staged keep-both publication and expiring progress in `apps/files/lib/Service/LinkImportService.php` and `apps/files/lib/Db/LinkTransferMapper.php`. Apply `data-model.md` definitions for `Import.ID`, `Import.requester UID`, `Import.destination folder identity`, `Import.source`, `Import.encrypted credentials`, `Import.filename preference`, `Import.progress` and `Import.terminal status`, including encryption and terminal cleanup.
- [ ] T014 [US1] Wire the authenticated probe, import and status contracts in `apps/files/lib/Controller/LinkImportController.php` and `apps/files/appinfo/routes.php`. Return safe localized reasons and queue acknowledgement with requester-only status.
- [ ] T015 [US1] Add the New action and import dialog in `apps/files/src/init.ts` and `apps/files/src/components/AddFromLinkDialog.vue`. Reconcile progress placeholders on reload and refresh the listing on success via `apps/files/src/services/LinkImportService.ts`. Apply the same eligibility at authenticated, public and embedded entry points.
- [ ] T016 [US1] Publish deduplicated requester notifications and folder Activity on successful imports through `apps/files/lib/Notification/LinkTransferNotifier.php`, `apps/files/lib/Activity/Provider.php` and `apps/files/lib/AppInfo/Application.php`. Include failure or budget feedback for the requester.

## Phase 4 — User Story 2 (P1) — Keep one shared file current

**Goal** — Create a recurring feed that updates one ordinary file.

**Independent test** — Create a scheduled feed, share and favourite its file, and run changed and unchanged fixtures. Verify identity, existing share, favourite, prior version and next-run display.

- [ ] T017 [P] [US2] Test list/create contracts, current Upload, eligible storage, safe metadata and accepted schedules in `apps/files/tests/Controller/FolderFeedControllerTest.php`.
- [ ] T018 [P] [US2] Test due slots and clock transitions, initial enqueue, one publisher per feed, file identity, versions, local edits, collisions and interrupted rename/write recovery in `apps/files/tests/Service/FolderFeedTest.php`.
- [ ] T019 [US2] Create and list folder feeds with immediate durable first runs, encrypted sign-in selection, validated saved filenames and safe summaries in `apps/files/lib/Service/FolderFeedService.php`, `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Implement the list/create contract and its Activity event.
- [ ] T020 [US2] Implement instance-local hourly, daily and weekly due slots, DST handling, cadence policy and idempotent five-minute dispatch in `apps/files/lib/Service/FolderFeedSchedule.php`, `apps/files/lib/BackgroundJob/FolderFeedDispatcher.php` and `apps/files/appinfo/info.xml`.
- [ ] T021 [US2] Implement identity-preserving initial publication, changed-byte updates, identical-byte no-op and authorized rename in `apps/files/lib/Service/FolderFeedPublisher.php`. Apply `Managed file.storage identity` and `Managed file.file ID` in `data-model.md`. Compare actual content under lock or use an etag-bound digest, preserve normal Versions hooks and saved filename semantics, and record attributed file updates in `apps/files/lib/Activity/Provider.php`.
- [ ] T022 [US2] Register the eligible folder tab and render feed creation, schedule, creator, pause and run summaries in `apps/files/src/init.ts`, `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/FolderFeedService.ts`. Verify public, embedded, Team folder and external mount visibility against the contract.

## Phase 5 — User Story 3 (P2) — Maintain and take over a team feed

**Goal** — Let eligible colleagues maintain feeds and explicitly take responsibility after creator access loss.

**Independent test** — Use two upload-capable users. Edit a same-origin authenticated source, revoke or delete the creator account, then resume as the colleague. Verify charge reassignment and the separate five-failure pause path.

- [ ] T023 [P] [US3] Test PATCH, DELETE, pause, resume and run-now contracts, revision conflicts and keep/replace/clear credentials in `apps/files/tests/Controller/FolderFeedManagementTest.php`.
- [ ] T024 [P] [US3] Test creator access loss, account disable/delete, takeover, failure resets, budget skips, folder moves, descendant deletion and queued work invalidation in `apps/files/tests/Service/FolderFeedLifecycleTest.php`.
- [ ] T025 [US3] Implement revision-checked edits, same-origin credential retention and explicit credential reselection on origin changes, definition-only delete, pause, resume and run-now in `apps/files/lib/Service/FolderFeedService.php`, `apps/files/lib/Controller/FolderFeedController.php` and `apps/files/appinfo/routes.php`. Attribute actions in `apps/files/lib/Activity/Provider.php`.
- [ ] T026 [US3] Implement node and account lifecycle listeners and dispatch/claim/publication reconciliation in `apps/files/lib/Listener/FolderFeedLifecycleListener.php`, `apps/files/lib/Service/FolderFeedLifecycle.php` and `apps/files/lib/AppInfo/Application.php`. Handle access-loss takeover, missing nodes and failure-streak transitions, including distinct budget-skip outcomes. Notify eligible members, creators and owners as specified via `apps/files/lib/Notification/LinkTransferNotifier.php`.
- [ ] T027 [US3] Add edit, credential selection, pause, takeover/resume, run-now and delete actions in `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/FolderFeedService.ts`, including revision conflict feedback and explicit takeover wording.

## Phase 6 — User Story 4 (P2) — Refresh a file when a build finishes

**Goal** — Accept asynchronous external POST triggers with optional authenticated one-run overrides.

**Independent test** — Send an empty-body POST, then a correctly signed override and another default run. Verify immediate 202, unchanged saved defaults, and rejection with no queued work for invalid signatures, revoked tokens and exhausted rate windows.

- [ ] T028 [P] [US4] Cover external POST and trigger rotation contracts in `apps/files/tests/Controller/FolderFeedTriggerControllerTest.php`, including raw-body signatures, request size and shape, rate limit shared across callers, immediate durable acknowledgement and redaction.
- [ ] T029 [P] [US4] Test trigger copy, signing configuration and rotation feedback in `apps/files/src/components/FolderFeedTriggerSettings.spec.ts`.
- [ ] T030 [US4] Implement token lifecycle, constant-time HMAC checking, shared rolling rate limiting and durable enqueue in `apps/files/lib/Service/FolderFeedTriggerService.php` and `apps/files/lib/Db/LinkTransferMapper.php`. Implement the `data-model.md` definitions for `Trigger.Feed ID`, `Trigger.token lookup digest`, `Trigger.encrypted copyable token`, `Trigger.signing mode`, `Trigger.encrypted secret` and `Trigger.rotation generation`. Apply one-run overrides through the existing policy and publisher and clear sensitive override data at terminal completion.
- [ ] T031 [US4] Register the sessionless POST contract and authenticated signing and rotation actions in `apps/files/appinfo/routes.php`, `apps/files/lib/Controller/FolderFeedTriggerController.php` and `apps/files/lib/Controller/FolderFeedController.php`. Enforce size and JSON shape and omit token-bearing paths from application logging.
- [ ] T032 [US4] Add copy, signing and rotation controls in `apps/files/src/components/FolderFeedTriggerSettings.vue`, `apps/files/src/components/FolderFeedsTab.vue` and `apps/files/src/services/FolderFeedService.ts`. Document deployment access-log token redaction in `specs/001-add-link-folder-feeds/quickstart.md`.

## Phase 7 — User Story 5 (P2) — Control and review outbound transfers

**Goal** — Manage outbound policy and transfer limits, review attributable events and supply opt-in aggregate reporting.

**Independent test** — Set approved hosts and a small budget. Compare allowed and denied fixtures and simultaneous transfers. Verify the charged user's notice and inspect settings, edit and trigger audit records for attribution and redaction.

- [ ] T033 [P] [US5] Cover administration contract permissions, defaults, unit conversions and setting effects in `apps/files/tests/Settings/LinkTransferSettingsTest.php`, including stale work and cadence changes.
- [ ] T034 [P] [US5] Cover audit attribution and redaction in `apps/admin_audit/tests/Listener/CriticalActionPerformedEventListenerTest.php` and opt-in aggregates and expiry in `apps/files/tests/Service/LinkTransferReportingTest.php`.
- [ ] T035 [US5] Expose admin switches, exact/suffix rules and MiB/GiB limits in `apps/files/lib/Settings/AdminSettings.php`, `apps/files/src/views/SettingsAdmin.vue` and `apps/files/src/main-settings-admin.ts`. Persist validated config, enforce current values for pending work and pause feeds with an incompatible recurring interval.
- [ ] T036 [US5] Emit typed audit events for settings, feed changes and every terminal run through `apps/files/lib/Service/LinkTransferAudit.php` and `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`. Include actors, affected fields, redacted source, bytes and run origin, including manual runner or trigger IP as applicable.
- [ ] T037 [US5] Implement aggregate-only opt-in survey reporting in `apps/files/lib/Service/LinkTransferReporting.php` and wire recording in `apps/files/lib/AppInfo/Application.php`. Use the `data-model.md` definitions for `Reporting aggregates.daily imports`, `Reporting aggregates.run counts`, `Reporting aggregates.schedule counts`, `Reporting aggregates.size distribution`, `Reporting aggregates.unchanged count` and `Reporting aggregates.large-file repeat counters`. Use expiring local keyed correlation and verify the adapter against the shipped survey client.

## Phase 8 — Polish and cross-cutting validation

- [ ] T038 Run PHP, frontend and browser checks using `specs/001-add-link-folder-feeds/quickstart.md`, including SQLite and PostgreSQL and `build/autoloaderchecker.sh` for new PHP files. Address feature regressions before live acceptance.
- [ ] T039 Execute the live fresh/upgrade and two-user acceptance matrix in `specs/001-add-link-folder-feeds/quickstart.md`. Record permission, proxy, concurrency, migration and version-preservation outcomes, the SC-001–004 acceptance observations and the method for measuring SC-005 during rollout.

## Dependencies and execution order

Setup → Foundation → US1 and US2 → US3 → US4 → US5 → live acceptance. US1 and US2 share the foundation, and their route, app registration and UI entry-point edits must be serialized. US3 requires a working feed definition and run path from US2. US4 uses US2 publication and US3 lifecycle and management. US5 settings tests and UI can start from the foundation and admin contract. End-to-end audit verification requires import, feed management and trigger producers.

Within each story, write the listed tests against the contract first, then implement services, endpoints and UI. For tasks that touch shared mappers, routes or UI entry points, coordinate the file edits in checklist order. Validate each story using its independent test before integrating the next increment.

### Parallel execution examples

| Story | Tasks that can start together |
| --- | --- |
| US1 | T011 API behavior tests and T012 browser workflow tests |
| US2 | T017 list/create tests and T018 scheduling and publication tests |
| US3 | T023 management contract tests and T024 lifecycle tests |
| US4 | T028 external trigger contract tests and T029 signing and rotation UI tests |
| US5 | T033 admin policy tests and T034 audit and reporting tests |

## Implementation strategy

Deliver the foundation and US1 first as the MVP. Validate one-off imports on a controlled live fixture before demonstrating them. Add US2 for scheduled refresh, US3 for maintenance and takeover, US4 for external triggers, and US5 for the full administrative and reporting surface. Use the quickstart matrix after integration to verify feature switches, supported views and release scope.
