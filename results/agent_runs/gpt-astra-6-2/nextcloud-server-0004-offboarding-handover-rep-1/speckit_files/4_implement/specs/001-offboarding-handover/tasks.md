---
description: "Implementation tasks for Offboarding and Handover in Nextcloud 36"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Offboarding and Handover

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [live acceptance guide](quickstart.md).

Paths start at the repository root. Proposed app files belong to the new bundled app. Each phase starts after its prerequisites. Write the specified regression cases before implementing the corresponding behavior. Include unit coverage for changed logic in each affected component. Field citations use the logical record names and field descriptions in the data-model table, which does not prescribe SQL column names.


## Phase 1 — Setup

Prepare the default-enabled bundled app and its build entry points.

- [X] T001 Declare the Nextcloud 36 app in `apps/offboarding/appinfo/info.xml`, register it for fresh installs and upgrades in `core/shipped.json`, and bootstrap services in `apps/offboarding/lib/AppInfo/Application.php`.
- [X] T002 Wire the Vue/TypeScript entries and test fixtures into the root build using `apps/offboarding/src/main.ts`, `apps/offboarding/tests/bootstrap.php` and the conventions of `apps/settings/src/sections/account-management/main.ts`.

## Phase 2 — Foundational prerequisites

Establish transactional identity, deadline handling and action-specific authority before exposing any route.

- [X] T003 [P] Exercise concurrent open-slot reservation, rollback, revision conflicts and durable effect uniqueness on SQLite and PostgreSQL in `apps/offboarding/tests/Integration/PlanPersistenceTest.php`.
- [X] T004 [P] Cover admin, delegated user admin, group admin with lead toggle, connector principal, participants and unrelated users for each action in `apps/offboarding/tests/Unit/AuthorityTest.php`.
- [X] T005 Create portable tables/indexes in `apps/offboarding/lib/Migration/Version1000Date20261224000000.php` and transactional reservation/update in `apps/offboarding/lib/Db/PlanMapper.php`. Keep failed slots and release on cancellation/completion. Follow [data-model.md](data-model.md) for `Plan.Opaque ID`, `Plan.leaver`, `Plan.successor`, `Plan.creator`, `Plan.accountable admin`, `Plan.manual/connector source`, `Plan.optional connector`, `Plan.latest originating delivery`, `Plan.creation time`, `Plan.last working day`, `Plan.zone`, `Plan.cutoff`, `Plan.message`, `Plan.state`, `Plan.current step`, `Plan.revision`, `Plan.preview generation`, `Plan.first preview open`, `Plan.reminder receipt`, `Plan.destination node`, `Plan.worker fence/lease`. Follow [data-model.md](data-model.md) for `Open slot.leaver key`, `Open slot.plan ID`.
- [X] T006 Implement action checks in `apps/offboarding/lib/Service/Authority.php` against the existing account-disable scope in `apps/provisioning_api/lib/Controller/UsersController.php`. Resolve the initiating identity for background actions and check before every read, change or grant.
- [X] T007 Implement transactional effect enqueue, due index, claim, reconciliation and independent delivery receipts in `apps/offboarding/lib/Db/OutboxMapper.php` and `apps/offboarding/lib/BackgroundJob/DispatchEffects.php`. Hold ambiguous external submissions for reconciliation. Follow [data-model.md](data-model.md) for `Outbox.logical effect key`, `Outbox.plan revision/delivery`, `Outbox.payload projection`, `Outbox.destination`, `Outbox.due instant`, `Outbox.lease`, `Outbox.retries`, `Outbox.last attempt/status/diagnostic`, `Outbox.expiry`.

## Phase 3 — US1 · Schedule a departure (P1, MVP)

**Independent test.** A scoped lead schedules with Me, reschedules, replaces the successor and cancels. Verify both participant views, mail, notifications and Activity. An out-of-scope lead cannot read or change the plan.

- [X] T008 [P] [US1] Cover create-as-update, simultaneous edits, deadline races, DST, early immediate cutoff and successor eligibility in `apps/offboarding/tests/Unit/PlanServiceTest.php`.
- [X] T009 [P] [US1] Cover OCS scopes, responses, revision conflicts and undisclosed resources in `apps/offboarding/tests/Integration/PlanApiTest.php`; exercise Accounts and My offboarding in `tests/playwright/offboarding-schedule.spec.ts`.
- [X] T010 [US1] Implement save, edit, cancel, history and scoped list in `apps/offboarding/lib/Service/PlanService.php`. Resolve instance-zone deadlines per research, claim today/past immediately, reject changes at deadline, revoke former generations atomically and enqueue transitions in the same transaction.
- [X] T011 [US1] Expose plan, cancellation and successor routes from `apps/offboarding/appinfo/routes.php` and `apps/offboarding/lib/Controller/PlanController.php` with contract authentication, CSRF, revisions and error codes.
- [X] T012 [US1] Implement delegation, default cutoff, team-lead toggle and absence template settings per FR-010 in `apps/offboarding/lib/Settings/Admin.php` and `apps/offboarding/src/AdminSettings.vue`.
- [X] T013 [US1] Add Accounts schedule/edit/cancel and eligible Me-first picker in `apps/settings/src/sections/account-management/main.ts` and participant schedule, message and transfer summary in `apps/offboarding/src/MyOffboarding.vue`; localise all strings.
- [X] T014 [US1] Dispatch participant mail, notices, naming/change Activity, admin audit and typed creation/update/cancellation events via `apps/offboarding/lib/Service/LifecyclePublisher.php` and `lib/public/Offboarding/Events/PlanEvent.php`; attach plan, participant and stable effect identities. Register trusted plan listing via `apps/offboarding/lib/Command/ListPlans.php`.

## Phase 4 — US2 · Prepare the handover privately (P1)

**Independent test.** With a future plan, compare the leaver’s ZIP to the union of marked trees. Read current work and its history as successor and selected colleague. After marking, replacement or cancellation, verify revocation on every access path.

- [X] T015 [P] [US2] Cover moves, nested marks, note visibility, export and reminder timing in `apps/offboarding/tests/Unit/PreparationTest.php`.
- [X] T016 [P] [US2] Exercise Files/DAV filtering, public links, search, thumbnails, history, ID lookups, forbidden writes and stale grants in `build/integration/features/offboarding-preview.feature`, and sidebar/actions in `apps/offboarding/src/Preparation.spec.ts`.
- [X] T017 [US2] Persist owned-folder annotations and canonical selection roots in `apps/offboarding/lib/Service/AnnotationService.php`; resolve stable moves, retain explicit child marks and compute distinct totals. Follow [data-model.md](data-model.md) for `Annotation.plan`, `Annotation.source storage`, `Annotation.folder ID`, `Annotation.explicit personal flag`, `Annotation.optional note`.
- [X] T018 [US2] Record trash/version provenance and resolve historical entries predating installation in `apps/offboarding/lib/Service/HistoryProvenance.php`, integrating with `apps/files_trashbin/lib/Trash/TrashManager.php` and `apps/files_versions/lib/Versions/VersionManager.php`. Hide uncertain ancestry. Follow [data-model.md](data-model.md) for `History provenance.historical node/trash identity`, `History provenance.original owned node`, `History provenance.ancestor IDs`.
- [X] T019 [US2] Register the live successor root in `apps/offboarding/lib/Mount/HandoverMountProvider.php`; apply one filtered storage/cache policy in `apps/offboarding/lib/Storage/HandoverStorage.php` to listings, direct reads, search, thumbnails, DAV and read-only trash/versions. Check deadline, generation, ownership and personal ancestry on every path. Record first authorised successor open once.
- [X] T020 [US2] Implement policy-limited read grants for selected preview items in `apps/offboarding/lib/Service/PreviewGrantService.php`. Resolve descendants dynamically for colleagues and public views, deny recursive resharing, persist revocations across unmarking, and invalidate on replacement/cancellation. Follow [data-model.md](data-model.md) for `Preview grant.Plan`, `Preview grant.generation`, `Preview grant.share/provider identity`, `Preview grant.selected source node`, `Preview grant.recipient`, `Preview grant.restrictions`, `Preview grant.revocation`, `Preview grant.converted destination`.
- [X] T021 [US2] Implement folder PUT and leaver-only streaming ZIP routes in `apps/offboarding/lib/Controller/PreparationController.php` and `apps/offboarding/appinfo/routes.php`; recheck validity during streaming. Schedule once-per-current-revision export notices at three days or immediately during short windows via `apps/offboarding/lib/BackgroundJob/ExportReminder.php`.
- [X] T022 [US2] Register mark/unmark and note actions and sidebar in `apps/offboarding/src/main.ts`, integrate eligible Files, public and embedded consumers with `apps/files/src/main-sidebar.ts`, and expose controls and ZIP from `apps/offboarding/src/MyOffboarding.vue`. Limit other viewers to personal totals.

## Phase 5 — US3 · Continue work after cutoff (P1)

**Independent test.** Seed a due plan with a known inventory, device and destination collision. Interrupt and resume each step. Compare login, files, recipients, roles, absence replies and the delivered report to the inventory.

- [X] T023 [P] [US3] Cover concurrent claims, stale fences, immediate cutoff, failed-step retries and crash recovery around every external item effect in `apps/offboarding/tests/Integration/CutoffRecoveryTest.php`.
- [X] T024 [P] [US3] Cover all eight step outcomes, provider restrictions, role exclusions, totals, privacy and recipient deduplication in `apps/offboarding/tests/Integration/CutoffInventoryTest.php`; test retry, report and owner-acceptance route contracts in `apps/offboarding/tests/Integration/CutoffApiTest.php`.
- [X] T025 [US3] Implement indexed due claims and separate batch execution in `apps/offboarding/lib/BackgroundJob/ClaimDuePlans.php` and `apps/offboarding/lib/Service/CutoffRunner.php`. Use fenced leases, source locks, pre-effect identities/policies/group/history snapshots, ordered checkpoints and eligibility rechecks. End preview at deadline, reconcile before replay, stop at first failure and emit cutoff/step audit plus typed cutoff-start. Follow [data-model.md](data-model.md) for `Step, item and attempt.plan`, `Step, item and attempt.step`, `Step, item and attempt.source/provider identity`, `Step, item and attempt.source fingerprint`, `Step, item and attempt.reserved destination identity`, `Step, item and attempt.restriction snapshot`, `Step, item and attempt.outcome`, `Step, item and attempt.measured bytes/count`, `Step, item and attempt.step ordinal`, `Step, item and attempt.attempt number`, `Step, item and attempt.timestamps`, `Step, item and attempt.actor`, `Step, item and attempt.retry reason`, `Step, item and attempt.redacted error`.
- [X] T026 [US3] Implement step 1 in `lib/private/Authentication/OffboardingRevocation.php` and `apps/offboarding/lib/Service/CutoffRunner.php`: disable the leaver, invalidate sessions, app passwords and remembered logins, preserving only the registered-device wipe handshake.
- [X] T027 [US3] Implement step 2 in `apps/offboarding/lib/Service/PersonalPurge.php`. Reconcile provenance, lock and permanently purge selected trees, trash and versions, with pre-deletion aggregate counts and recoverable errors for uncertain identity.
- [X] T028 [US3] Extract strict paged move primitives in `apps/files/lib/Service/OwnershipTransferService.php`; use them for step 3 in `apps/offboarding/lib/Service/MoveWork.php`. Preflight quota/encryption, reserve the dated destination and collision suffix once, checkpoint each destination mapping. Regression-test existing CLI/personal transfer behavior.
- [X] T029 [US3] Implement step 4 in `apps/offboarding/lib/Service/ContinueShares.php` with files_sharing, sharebymail and federatedfilesharing provider adapters. Rebind all five eligible outgoing share types in place with original tokens and restrictions, converting only surviving preview grants to mapped destinations.
- [X] T030 [US3] Implement step 5 and the original-sharer acceptance route in `apps/offboarding/lib/Service/IncomingShares.php`, `apps/offboarding/lib/Controller/ReshareController.php` and `apps/offboarding/appinfo/routes.php`. Use pre-role common groups, notify other owners once, recheck policy and deduplicate acceptance.
- [X] T031 [US3] Implement step 6 in `apps/offboarding/lib/Service/RoleHandover.php`; add permitted groups and subadmin assignments, preserve existing memberships and record admin/restricted assignments for review.
- [X] T032 [US3] Implement step 7 in `apps/dav/lib/Service/AbsenceService.php` and `apps/offboarding/lib/Service/MailboxVacation.php`, including persistence and consumers of open-ended absences. Set replacement at cutoff, skip end scheduling, provision and read back the configured mailbox rule by deterministic key. Fail the step if confirmation fails.
- [X] T033 [US3] Implement step 8 in `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/composer.json`. Review and verify the planned PDF dependency, escape content, bundle Unicode fonts and disable remote resources. Render FR-006 counts, outcomes, plan changes and retries from the same redacted projection for PDF, email and in-app delivery. Verify durable submission receipts for each internal creator/successor copy before completion. Follow [data-model.md](data-model.md) for `Report and history.plan change and step records`, `Report and history.report revision`, `Report and history.immutable final totals`, `Report and history.excluded privileged assignments`, `Report and history.appdata PDF key`, `Report and history.per-recipient delivery receipts`.
- [X] T034 [US3] Wire protected PDF and admin retry endpoints in `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/appinfo/routes.php`, and trusted retry in `apps/offboarding/lib/Command/Retry.php`. Resume the failed ordinal, reject invalid transitions with contract errors/nonzero CLI status. On completion release the slot, publish typed completion and successor Activity.

## Phase 6 — US4 · Drive departures from HR (P2)

**Independent test.** Send an unsigned Setup sample, a verified creation, ten replays, an ambiguous match, an update and a cancellation. Compare masked delivery history, ordered callbacks and authenticated polling, including after a callback failure.

- [X] T035 [P] [US4] Test the HR HTTP contract including signatures, mapping, connector isolation, state transitions, replay races and status codes in `apps/offboarding/tests/Integration/HrApiTest.php`.
- [X] T036 [P] [US4] Test approved destinations, address pinning, refusal of redirects, retry order/expiry and bounded diagnostics in `apps/offboarding/tests/Unit/CallbackDeliveryTest.php`; cover connector settings interactions in `apps/offboarding/src/ConnectorSettings.spec.ts`.
- [X] T037 [US4] Implement admin connector lifecycle, test mapping and masked delivery list routes in `apps/offboarding/lib/Controller/ConnectorController.php` and `apps/offboarding/appinfo/routes.php`. Persist protected one-time secrets, pause/resume prior state, rotate without changing state, tombstone deletion and suppress pending callbacks. Audit each operation and transition. Follow [data-model.md](data-model.md) for `Connector.ID`, `Connector.responsible admin`, `Connector.display name`, `Connector.product preset`, `Connector.mapping`, `Connector.state`, `Connector.prior state when paused`, `Connector.secret reference/version`, `Connector.approved endpoints`, `Connector.default callback`.
- [X] T038 [US4] Implement plain JSON ingress and route-bound polling in `apps/offboarding/lib/Controller/HrController.php` and `apps/offboarding/appinfo/routes.php`. Verify raw-body or canonical GET-path signature, timestamp and connector state before processing per contracts/interfaces.md; accept unsigned samples only in Setup and activate on the first verified event even if unmatched.
- [X] T039 [US4] Implement atomic mapped-event reservation, exact effective primary-email matching across both preference keys, connector-bound plan changes and ordered status snapshots in `apps/offboarding/lib/Service/HrDeliveryService.php`. Delegate to the manual service as responsible admin. Preserve deduplication past log trimming; distinguish conflicting replay, unmatched and accepted responses. Follow [data-model.md](data-model.md) for `Delivery.Opaque ID`, `Delivery.connector`, `Delivery.event ID`, `Delivery.body digest`, `Delivery.redacted bounded payload`, `Delivery.event type`, `Delivery.outcome`, `Delivery.optional plan`, `Delivery.callback selection`, `Delivery.current status`, `Delivery.safe diagnostics`.
- [X] T040 [US4] Implement exact HTTPS destination approvals, explicit internal address approval, DNS validation/pinning and redirect refusal in `apps/offboarding/lib/Service/CallbackTransport.php`. Validate overrides before mutation; use approved default only for absent override.
- [X] T041 [US4] Implement ordered per-delivery callbacks on each status change in `apps/offboarding/lib/BackgroundJob/DeliverCallbacks.php`. Apply contracted retry schedule, 2xx success rule and 24-hour expiry; redact and byte-limit diagnostic text for polling and logs.
- [X] T042 [US4] Expose presets, mappings, event URL, test action, lifecycle badges and newest 500 masked results in `apps/offboarding/src/ConnectorSettings.vue`, From HR plus connector name in Accounts via `apps/settings/src/sections/account-management/main.ts`, and secret-free connector listing in `apps/offboarding/lib/Command/ListConnectors.php`.

## Phase 7 — Polish and cross-cutting validation

Validate the integrated feature on a disposable instance before submission.

- [X] T043 Implement and test opt-in monthly volume, HR fraction, median creation-to-cutoff days, per-step failure rates and successor-preview fraction among handover plans in `apps/offboarding/lib/Service/Telemetry.php` and `apps/offboarding/tests/Unit/TelemetryTest.php`. Check aggregate-only output and zero export with consent off.
- [X] T044 Run frontend builds, Vitest, Playwright, Behat, affected provider/core suites and SQLite/PostgreSQL app suites per `specs/001-offboarding-handover/quickstart.md`. Run `build/autoloaderchecker.sh` for new PHP classes and verify default enablement on install and upgrade.
- [ ] T045 Execute SC-001 through SC-006 from `specs/001-offboarding-handover/quickstart.md` with a human contributor: include unaided walkthroughs, all four Files channels, real mailbox and device, five-minute cron timing, privacy checks and failure/retry reconciliation.

**Validation record (2026-12-24).** The live Behat scenarios exercised DAV reads, denied writes, public-link reads and revocation, concurrent signed HR submissions and authenticated status polling. Playwright exercised scheduling and cancellation on a disposable server with isolated account fixtures. A separate browser run verified the participant message in My offboarding. The SQLite and PostgreSQL integration fixtures exercised cutoff recovery with a JMAP test response and separate report delivery receipts. The production frontend build, Vitest and autoloader checks passed.

**T045 remains open.** The unaided walkthrough, desktop and mobile client checks, scheduled cron timing, managed-device wipe handshake and delivery of an actual mailbox reply need a contributor and live acceptance resources. The setup and observations are in [quickstart.md](quickstart.md).

## Dependencies and execution order

Setup → foundation → US1. US2 builds on the open plan. US3 consumes US2 annotations, provenance and grants. US4 ingestion can use US1 independently with a seeded connector plan; full status feedback also requires US3 transitions. Integrate all stories before final acceptance. Within US3 implement and exercise the numbered steps in order.

## Parallel examples

| Story | Independent work after prerequisites |
|---|---|
| US1 | T008 service/race tests and T009 API/browser tests |
| US2 | T015 annotation/export tests and T016 DAV/UI tests |
| US3 | T023 crash/recovery tests and T024 inventory/API tests |
| US4 | T035 ingress tests and T036 callback/settings tests |

## Implementation strategy

Demonstrate scheduling and scope enforcement after US1 using a future plan. This is the scheduling MVP. Add private preparation, then validate cutoff and recovery before operating real departures. Add HR ingestion and feedback to the same lifecycle last. Use the live acceptance guide at each checkpoint.
