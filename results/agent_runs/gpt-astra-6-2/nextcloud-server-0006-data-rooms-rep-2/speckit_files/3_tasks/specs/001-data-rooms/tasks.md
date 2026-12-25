---
description: "Implementation tasks for Data Rooms on Nextcloud 36"
---

<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Data Rooms

Use [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/rooms.md) and [acceptance runs](quickstart.md). Paths are repository-relative. Within each phase write the listed behavior tests first and confirm they fail for the expected reason. Extend PHPUnit and Vitest coverage alongside each logic change. Apply SPDX headers and run `build/autoloaderchecker.sh` for new PHP files. A [P] pair may start together once its phase prerequisites pass.

## Phase 1: Setup

Prepare the bundled app and its client build.

- [ ] T001 [P] Register the disabled-by-default app in `apps/data_rooms/appinfo/info.xml` and `core/shipped.json`, with bootstrap in `apps/data_rooms/lib/AppInfo/Application.php`.
- [ ] T002 [P] Register Files, room, visitor and settings entry points in `vite.config.ts` with corresponding modules under `apps/data_rooms/src/`, following files_reminders.

## Phase 2: Foundational prerequisites

Establish shared policy and transaction primitives before exposing routes. The story implementing each route also registers it in `apps/data_rooms/appinfo/routes.php`.

- [ ] T003 [P] Cover external-sharing eligibility for owned, received and team mounts and loss of authority in `tests/lib/Share20/RoomEligibilityTest.php`.
- [ ] T004 [P] Cover default, lowered and invalid caps, creator eligibility and template validation in `apps/data_rooms/tests/Unit/Service/SettingsServiceTest.php`.
- [ ] T005 Expose the existing authoritative external-sharing decision via `lib/public/Share/IManager.php` and `lib/private/Share20/Manager.php` for creation and live binding checks.
- [ ] T006 Create portable app migrations starting at `apps/data_rooms/lib/Migration/Version1000Date20261225000000.php` for the logical tables, uniqueness and singleton reservation lock in data-model.md. Exercise install and conflicting writes on SQLite and PostgreSQL in `apps/data_rooms/tests/Integration/SchemaTest.php`.
- [ ] T007 Implement validated app configuration and separate instance-admin receiver approval authority in `apps/data_rooms/lib/Service/SettingsService.php`. Implement `Instance settings and measurements.Creator group IDs or all`, `Instance settings and measurements.default template`, `Instance settings and measurements.caps`, `Instance settings and measurements.mail sender name`, `Instance settings and measurements.destination approvals` as defined in [data-model.md](data-model.md).
- [ ] T008 Provide structured CriticalActionPerformedEvent emission and transaction-safe domain event recording in `apps/data_rooms/lib/Service/RoomEvents.php`. Preserve audit history, exclude secrets and codes, and expose transaction hooks for the US5 outbox.

## Phase 3: US1 — Open the existing deal folder (P1, MVP)

**Goal and independent test.** Convert each supported folder in Files within two minutes. Transfer to Sophie, remove Marc and verify source IDs, seeded groups and grants survive. Exercise close, deadline and reopen with a seeded visitor context.

- [ ] T009 [P] [US1] Cover create, conflict, team roles, transfer, lifecycle, delete and delegated settings HTTP contracts in `apps/data_rooms/tests/Integration/RoomContractTest.php`, including expired deadlines with cron paused and preservation of independent shares.
- [ ] T010 [P] [US1] Cover simultaneous nested/aliased root reservations and moves, rollback and binding loss in `apps/data_rooms/tests/Integration/RoomReservationTest.php` on PostgreSQL.
- [ ] T011 [US1] Reserve physical roots under the namespace lock in `apps/data_rooms/lib/Service/SourceBindingService.php`. Check ancestry across mounts, serialize room-aware moves, suspend conflicts on external moves and recheck live rights. Create the dedicated private binding. Implement `Source binding.Room`, `Source binding.canonical storage/root node IDs`, `Source binding.current sharing authority UID and mount reference`, `Source binding.read-only permissions` as defined in [data-model.md](data-model.md).
- [ ] T012 [US1] Create Draft and immutable NDA revisions transactionally in `apps/data_rooms/lib/Service/RoomService.php`. Copy instance defaults and snapshot creation for reporting. Implement `Room.Public ID`, `Room.name`, `Room.owner UID`, `Room.state`, `Room.scheduled open`, `Room.deadline and zone`, `Room.admission epoch`, `Room.current NDA version`, `Room.watermark template`, `Room.index revision` as defined in [data-model.md](data-model.md).
- [ ] T013 [US1] Publish revisions and advance the current pointer atomically in `apps/data_rooms/lib/Service/NdaService.php`. Implement `NDA revision.Room`, `NDA revision.monotonic version`, `NDA revision.immutable NDA content`, `NDA revision.author UID`, `NDA revision.published time` as defined in [data-model.md](data-model.md).
- [ ] T014 [US1] Implement role management, owner protection and atomic transfer including successor source-authority verification and rebinding in `apps/data_rooms/lib/Service/DealTeamService.php`. Implement `Deal-team role.Room`, `Deal-team role.internal UID`, `Deal-team role.admin/editor/viewer` as defined in [data-model.md](data-model.md).
- [ ] T015 [US1] Implement manual/scheduled open, close, deadline and reopen in `apps/data_rooms/lib/Service/LifecycleService.php` and `apps/data_rooms/lib/BackgroundJob/TransitionRoom.php`. Evaluate effective state on reads, cancel stale schedules and emit closure once. Revoke before cascading deletion and retry private cleanup without touching source nodes.
- [ ] T016 [US1] Expose guarded room, lifecycle, team and transfer contracts in `apps/data_rooms/lib/Controller/RoomController.php`; audit lifecycle mutations and retain the entered deadline instant and zone.
- [ ] T017 [US1] Expose audited GET/PUT settings via `apps/data_rooms/lib/Controller/SettingsController.php` and delegated Data rooms section in `apps/data_rooms/lib/Settings/Admin.php` with translated controls in `apps/data_rooms/src/Settings.vue`. Restrict destination approvals to instance admins.
- [ ] T018 [US1] Wire authenticated eligible Files action, accessible creation wizard and team/lifecycle workspace in `apps/data_rooms/src/files.ts` and `apps/data_rooms/src/Room.vue`. Cover eligibility in authenticated, public and embedded contexts and keyboard/error states in `apps/data_rooms/src/Room.spec.ts`.

## Phase 4: US2 — Admit a bidder to its own documents (P1)

**Goal and independent test.** Seed common and private folders for two groups. Compare Draft preview to admitted home and search, enforce the NDA, then revoke access during a session. Verify index rows and permitted actions here; exercise binary exports and page delivery in US3.

- [ ] T019 [P] [US2] Cover group, grant, participant, preview, browsing and direct-ID contracts in `apps/data_rooms/tests/Integration/BidderAccessTest.php`, including hidden ancestors, nested overrides, cross-room IDs and scope before pagination.
- [ ] T020 [P] [US2] Cover join/code/verify, NDA and logout responses, session expiry, stale acceptance, closure and resend/consume races in `apps/data_rooms/tests/Integration/AdmissionTest.php` with a controlled clock and mailbox.
- [ ] T021 [US2] Manage limited groups and nearest live grants transactionally, including deletion, admission invalidation and audit, in `apps/data_rooms/lib/Service/GroupService.php`. Implement `Bidder group and grant.Group ID`, `Bidder group and grant.room`, `Bidder group and grant.name`, `Bidder group and grant.group`, `Bidder group and grant.room folder ID`, `Bidder group and grant.View or Download` as defined in [data-model.md](data-model.md).
- [ ] T022 [US2] Implement shared invite/list/role/removal operations under group and room locks in `apps/data_rooms/lib/Service/ParticipantService.php`. Preserve inviter attribution, first and last lead, cross-group uniqueness and capacity including pending invitations; mail the room name and Join room action. Implement `Participant.ID`, `Participant.room`, `Participant.group`, `Participant.normalized email key and display address`, `Participant.lead/member`, `Participant.pending/joined`, `Participant.inviter type and ID`, `Participant.invited time` as defined in [data-model.md](data-model.md).
- [ ] T023 [US2] Implement generic code requests, requester throttling, resend rotation, protected verifiers and atomic verification with independent pause counters in `apps/data_rooms/lib/Service/ChallengeService.php`. Implement `Admission challenge and attempt counter.Room/address key`, `Admission challenge and attempt counter.verifier`, `Admission challenge and attempt counter.issue/expiry/consumed time`, `Admission challenge and attempt counter.epoch`, `Admission challenge and attempt counter.failed count`, `Admission challenge and attempt counter.paused-until` as defined in [data-model.md](data-model.md).
- [ ] T024 [US2] Issue and revoke room-scoped sessions and record exact-version consent in `apps/data_rooms/lib/Service/AdmissionService.php`. Recheck membership, lifecycle, epoch, expiry and NDA before access. Implement `Visitor session and NDA acceptance.Hashed random session handle`, `Visitor session and NDA acceptance.participant`, `Visitor session and NDA acceptance.room`, `Visitor session and NDA acceptance.epoch`, `Visitor session and NDA acceptance.issue and absolute expiry`, `Visitor session and NDA acceptance.email snapshot`, `Visitor session and NDA acceptance.NDA version`, `Visitor session and NDA acceptance.server time` as defined in [data-model.md](data-model.md).
- [ ] T025 [US2] Build deterministic room-wide index snapshots and visible projections in `apps/data_rooms/lib/Service/IndexService.php`. Attach visible descendants to their nearest visible ancestor; filter before matching, counting or paging. Implement `Index entry.Room`, `Index entry.canonical node ID`, `Index entry.opaque entry ID`, `Index entry.parent entry`, `Index entry.stable sibling order`, `Index entry.current source revision`, `Index entry.name`, `Index entry.MIME`, `Index entry.size`, `Index entry.upload time` as defined in [data-model.md](data-model.md).
- [ ] T026 [US2] Implement shared per-node policy in `apps/data_rooms/lib/Service/RoomAccess.php` for team, visitor and explicit admin preview contexts. Intersect live source rights and grant inheritance; authorize before lookup/delivery, including HEAD, ranges and conditional reads. Use uniform inaccessible responses.
- [ ] T027 [US2] Expose group, grant and admin participant routes in `apps/data_rooms/lib/Controller/GroupController.php`, and join/NDA/logout routes in `apps/data_rooms/lib/Controller/AdmissionController.php` with bound request tokens, secure scoped cookies and generic inbox responses.
- [ ] T028 [US2] Serve authorized home, tree, search, index projection and preview through `apps/data_rooms/lib/Controller/ContentController.php`. Implement group preparation, grants, preview, admission and visitor home in `apps/data_rooms/src/Bidders.vue` and `apps/data_rooms/src/Visitor.vue`; show deadline, closed and changed-NDA states and clear stale content. Test transitions in `apps/data_rooms/src/Visitor.spec.ts`.

## Phase 5: US3 — Read and cite a document (P1)

**Goal and independent test.** Alternate View and Download visitors on a multipage PDF and Office file. Inspect each marked page, check image and unsupported-file behavior, then compare canonical citations and visible paths in both export formats after a move or reorder.

- [ ] T029 [P] [US3] Cover viewer/page/download and preview representations for each file type, grant, replacement and rendering failure in `apps/data_rooms/tests/Integration/RepresentationTest.php`. Assert per-recipient marks, no-store and no clean fallback.
- [ ] T030 [P] [US3] Cover content, order and export contracts in `apps/data_rooms/tests/Integration/IndexExportTest.php` with stale revisions, hidden paths, copies, source edits and both PDF/XLSX outputs.
- [ ] T031 [US3] Handle node create/copy/write/move/rename/delete in `apps/data_rooms/lib/Listener/IndexListener.php`; reconcile external changes, preserve upload time and update ordered siblings/revision atomically in `apps/data_rooms/lib/Service/IndexService.php`. Gate organization and revision-checked reorder by team role and Files rights.
- [ ] T032 [US3] Implement bounded offline Office/PDF/image conversion in `apps/data_rooms/lib/Service/PageRenderer.php` and `apps/data_rooms/lib/BackgroundJob/PreparePage.php`. Deduplicate private neutral appdata by room/node/revision/options/page, prewarm page one in Draft, prioritize on demand and clean private scratch on failure.
- [ ] T033 [US3] In `apps/data_rooms/lib/Service/DocumentService.php` burn validated diagonal template attribution into every served page and every page of PDF/Office downloads after cache lookup. Apply the contract representation table, reauthorize and verify revision immediately before release.
- [ ] T034 [US3] Stream PDF and XMLWriter/ZipArchive XLSX from one consistent visible snapshot in `apps/data_rooms/lib/Service/IndexExporter.php`. Include canonical number, visible path, size and upload date, string labels and repeated PDF headings; discard stale exports.
- [ ] T035 [US3] Complete binary, viewer, internal content, preview and reorder routes in `apps/data_rooms/lib/Controller/ContentController.php`. Add accessible image-only reader, print suppression, cards, errors, permitted actions, team ordering and header exports in `apps/data_rooms/src/Viewer.vue`, `apps/data_rooms/src/Room.vue` and `apps/data_rooms/src/Visitor.vue`. Cover controls in `apps/data_rooms/src/Viewer.spec.ts`.

## Phase 6: US4 — Manage advisers without seller intervention (P2)

**Goal and independent test.** A lead invites an adviser, promotes another lead and removes the adviser in one session. Check immediate revocation, admin-visible inviter and isolation from an unrelated group.

- [ ] T036 [P] [US4] Cover My team contract for lead, member, foreign IDs, last lead and concurrent invitations for one remaining place in `apps/data_rooms/tests/Integration/MyTeamTest.php`.
- [ ] T037 [P] [US4] Cover lead controls, admin inviter display and capacity errors in `apps/data_rooms/src/MyTeam.spec.ts`.
- [ ] T038 [US4] Expose My team list/invite/promote/demote/remove in `apps/data_rooms/lib/Controller/MyTeamController.php`, deriving group from the admitted lead session before delegating to the shared membership service.
- [ ] T039 [US4] Wire lead-only My team and admin inviter display in `apps/data_rooms/src/MyTeam.vue`, `apps/data_rooms/src/Visitor.vue` and `apps/data_rooms/src/Bidders.vue`; reuse the standard invite, code and NDA journey.

## Phase 7: US5 — Follow diligence in the room and CRM (P2)

**Goal and independent test.** Sign in, accept, read two pages, download and close. Verify attributed durations in filtered Activity and CSV, team feed visibility, five receiver events, test response and recovery after a transient failure.

- [ ] T040 [P] [US5] Cover visits, activity, CSV, feed membership and reports contracts in `apps/data_rooms/tests/Integration/ActivityTest.php`, including duplicate acknowledgements, preview exclusion and empty denominators.
- [ ] T041 [P] [US5] Cover webhook configuration, test, exact-byte signatures, destination approvals, lease recovery, retirement and retry schedule in `apps/data_rooms/tests/Integration/DeliveryTest.php` with controlled transport and clock.
- [ ] T042 [US5] Record sign-in, consent, document/page view, download and closure at their successful operation boundaries via `apps/data_rooms/lib/Service/RoomEvents.php`. Bind visits and timing updates to authorized server-issued IDs, deduplicate and bound elapsed time. Implement `Activity and page visit.Immutable event ID`, `Activity and page visit.type`, `Activity and page visit.room`, `Activity and page visit.time`, `Activity and page visit.identity/group and citation snapshots`, `Activity and page visit.session`, `Activity and page visit.document revision`, `Activity and page visit.page`, `Activity and page visit.start`, `Activity and page visit.last acknowledged elapsed time` as defined in [data-model.md](data-model.md).
- [ ] T043 [US5] Track foreground intervals, periodic and final flush and monotonic selection-to-first-marked-paint outcomes in `apps/data_rooms/src/Viewer.vue`. Implement guarded visits endpoints in `apps/data_rooms/lib/Controller/VisitController.php`; retain last confirmed duration on abrupt exit.
- [ ] T044 [US5] Expose filtered paginated team activity and formula-safe quoted CSV in `apps/data_rooms/lib/Controller/ActivityController.php`; publish team-only Nextcloud Activity and recheck membership at display in `apps/data_rooms/lib/Activity/Provider.php`. Wire accessible activity filters/export into `apps/data_rooms/src/Room.vue`.
- [ ] T045 [US5] Manage approved receiver configuration and bounded test requests in `apps/data_rooms/lib/Controller/WebhookController.php` and `apps/data_rooms/lib/Service/ReceiverService.php`. Audit URL changes, keep secrets write-only, validate scheme, port and resolved connection per request, disable redirects and bound timeout/body. Display escaped status/body or transport errors in `apps/data_rooms/src/Webhook.vue` from admin room settings. Implement `Receiver and delivery.receiver per room`, `Receiver and delivery.canonical URL`, `Receiver and delivery.encrypted optional secret`, `Receiver and delivery.configuration version` as defined in [data-model.md](data-model.md).
- [ ] T046 [US5] Commit outbox rows with events in `apps/data_rooms/lib/Service/RoomEvents.php`; lease and deliver the five contract payloads in `apps/data_rooms/lib/BackgroundJob/DeliverEvent.php`. Sign exact bytes using HMAC-SHA256 when configured, retire obsolete configurations and apply contract status/retry times asynchronously. Implement `Receiver and delivery.event ID`, `Receiver and delivery.serialized payload`, `Receiver and delivery.receiver version`, `Receiver and delivery.attempt count`, `Receiver and delivery.next time`, `Receiver and delivery.lease`, `Receiver and delivery.outcome` as defined in [data-model.md](data-model.md).
- [ ] T047 [US5] Expose instance-admin local aggregates in `apps/data_rooms/lib/Controller/ReportController.php` using `apps/data_rooms/lib/Service/Measurements.php`: durable creation count, distinct admitted visitors, median/p95 plus failures and configured/current room ratio. Record each real open once. Implement `Instance settings and measurements.duration`, `Instance settings and measurements.room`, `Instance settings and measurements.open correlation ID`, `Instance settings and measurements.outcome` as defined in [data-model.md](data-model.md).

## Phase 8: Polish and cross-cutting validation

Validate the integrated feature before partner acceptance.

- [ ] T048 [P] Automate the cross-context and two-bidder acceptance journeys from `specs/001-data-rooms/quickstart.md` in `tests/playwright/e2e/data-rooms/room.spec.ts`, including direct Files/DAV/preview authority and cleanup.
- [ ] T049 [P] Implement the 40-visitor, 300-page cold and prewarmed performance run in `tests/playwright/e2e/data-rooms/first-page.spec.ts`; report median, nearest-rank p95 and failures, requiring all opens and p95 below two seconds.
- [ ] T050 Run build, autoloader, SQLite/PostgreSQL PHPUnit, Vitest and Playwright commands in `specs/001-data-rooms/quickstart.md`; execute live acceptance, audit and load checks, record measured results and arrange human retest and four-partner seller/CRM validation before release.

## Dependencies and parallel examples

Setup → foundation → US1 → US2. US3 and US4 can proceed after US2. US5 integrates US1 lifecycle, US2 admission, US3 reader and US4 staffing audit. Finish with the live validation phase. Serialize edits to shared controllers and Vue shells when integrating branches.

| Story | Work that can run in parallel |
|---|---|
| US1 | Room API behavior and database reservation races |
| US2 | Bidder visibility contracts and admission-clock tests |
| US3 | Representation tests and index/export tests |
| US4 | My team API tests and component tests |
| US5 | Activity/reporting tests and receiver protocol tests |

## Implementation strategy

Discuss the cross-subsystem design with maintainers before implementation. Deliver phases 1–3 as the seller-side MVP and validate handover and lifecycle with fixtures. Add bidder admission, then marked reading and exports for the first complete bidder review. Deliver self-service staffing and CRM evidence as separate review slices. Re-run each story checkpoint against earlier slices before the four-partner beta on 4 February 2027 and feature freeze on 18 February 2027.
