---
description: "Implementation tasks for Data Rooms"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Data Rooms

Use [the specification](spec.md), [implementation plan](plan.md), [design decisions](research.md), [logical records](data-model.md), [route contracts](contracts/room.md) and [acceptance guide](quickstart.md). Paths are repository-relative. Complete the behavioral tests for each increment first and observe their failure before implementing the corresponding logic. Include unit coverage for each changed policy, service and error path alongside the listed contract, component and database tests.

## Phase 1 — Setup

- [ ] T001 Register the opt-in Nextcloud 36 app in `apps/data_rooms/appinfo/info.xml`, `apps/data_rooms/lib/AppInfo/Application.php` and the shipped list in `core/shipped.json`. Verify disabled-by-default installation and explicit enablement.
- [ ] T002 Prepare the app's management, Files and visitor frontend entry points under `apps/data_rooms/src/main.ts`, `apps/data_rooms/src/files.ts` and `apps/data_rooms/src/visitor.ts` using the repository build configuration in `vite.config.ts`.

## Phase 2 — Foundation

- [ ] T003 [P] Exercise source authorization on owned, received and team mounts, restricted shares, aliases, moves and loss of authority in `apps/data_rooms/tests/Unit/Service/SourcePolicyTest.php`.
- [ ] T004 [P] Cover portable schema uniqueness, transactional rollback and competing topology changes using independent database connections in `apps/data_rooms/tests/Integration/RoomStorageTest.php`.
- [ ] T005 Implement the model tables, keys, foreign relationships, reporting indexes and topology mutex in `apps/data_rooms/lib/Migration/Version1000Date20261225000000.php`. Apply all record constraints in [data-model.md](data-model.md) using portable short identifiers and explicit room scoping.
- [ ] T006 Resolve canonical storage ancestry and current external-sharing authority through the owner's mount in `apps/data_rooms/lib/Service/SourcePolicy.php`. Intersect internal access with the caller's Files rights and deny ambiguous roots.
- [ ] T007 Provide consistent lock ordering, bounded conflict retries and atomic room-scoped writes in `apps/data_rooms/lib/Db/RoomStore.php`. Expose transaction-bound event and outbox insertion for subsequent mutations.
- [ ] T008 Implement typed settings and defaults in `apps/data_rooms/lib/Service/RoomSettings.php` with behavioral coverage in `apps/data_rooms/tests/Unit/Service/RoomSettingsTest.php`. Apply [data-model.md](data-model.md) fields `Instance settings.creator groups`, `Instance settings.watermark`, `Instance settings.participant limit`, `Instance settings.group limit`, `Instance settings.sender display name`. Keep instance destination approvals separate.

## Phase 3 — US1 Open a deal folder as a room (P1, MVP)

**Independent test.** Time draft creation on each eligible mount, edit a source file and observe it in the internal room. Transfer to an eligible admin, remove the former owner and delete the room while preserving its source and ordinary shares.

- [ ] T009 [P] [US1] Cover Files creation, HTTP statuses, internal role matrix, transfer, lifecycle, invalid dates and destructive cleanup contracts in `apps/data_rooms/tests/Integration/RoomControllerTest.php`.
- [ ] T010 [P] [US1] Exercise overlapping concurrent creates, nested mounts, scheduled opening, expiry between cron runs and idempotent closure under concurrent deadline edits in `apps/data_rooms/tests/Integration/LifecycleTest.php`.
- [ ] T011 [US1] Create and transfer rooms transactionally in `apps/data_rooms/lib/Service/RoomManager.php`, enforcing creator eligibility, topology locks and owner/admin invariants. Implement [data-model.md](data-model.md) fields `Room.ID`, `Room.unique visitor-link token digest`, `Room.source storage/node identity and owner mount locator`, `Room.owner UID`, `Room.name` and `Deal-team membership.room`, `Deal-team membership.UID`, `Deal-team membership.role`.
- [ ] T012 [US1] Implement manual and scheduled transitions in `apps/data_rooms/lib/Service/Lifecycle.php` and reconciliation in `apps/data_rooms/lib/BackgroundJob/ReconcileRooms.php`. Check effective state on requests, validate opening prerequisites, cancel pending opens on close, invalidate sessions and record closure exactly once. Apply [data-model.md](data-model.md) fields `Room.state`, `Room.opens-at`, `Room.deadline`, `Room.input zone`, `Room.session generation`, `Room.NDA version`, `Room.watermark template`.
- [ ] T013 [US1] Handle NDA revisions, deal-team assignments and deletion in `apps/data_rooms/lib/Service/RoomManager.php`. Apply [data-model.md](data-model.md) fields `NDA and acceptance.room`, `NDA and acceptance.version`, `NDA and acceptance.text or private document reference`. Cancel jobs/sends, revoke the link, purge local records and enqueue idempotent derived-file cleanup. Emit lifecycle audit records independently of room retention.
- [ ] T014 [US1] Expose create, home, team, ownership, settings and lifecycle routes in `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/lib/Controller/RoomController.php`. Enforce roles and request tokens before operations. Serve internal live browsing/download within current source rights and restrict document organization to admin/editor.
- [ ] T015 [US1] Wire the eligible Files action in `apps/data_rooms/src/files.ts` and the internal draft wizard, team, document actions and lifecycle controls in `apps/data_rooms/src/views/Room.vue`. Support NDA text/file, zone-labelled deadline, watermark validation and transfer. Cover role-dependent controls in `apps/data_rooms/tests/frontend/Room.spec.ts`.

## Phase 4 — US2 Admit each bidder to its own documents (P1)

**Independent test.** Compare two draft previews and two admitted sessions with shared, disjoint and nested grants. Compare home, search and saved URLs before and after revocation. Verify the NDA gate on revision. Repeat the comparison for page and export routes when US3 adds them.

- [ ] T016 [P] [US2] Cover group/grant and preview contracts, nested overrides, hidden ancestors, indistinguishable missing nodes, live source changes and cross-context isolation in `apps/data_rooms/tests/Integration/ProjectionTest.php`.
- [ ] T017 [P] [US2] Cover invitation mail, codes, simultaneous verification, lockout across reissue, expiry, cookie scope, closure and versioned NDA races in `apps/data_rooms/tests/Integration/AdmissionTest.php`.
- [ ] T018 [US2] Implement locked group CRUD and nearest-folder grant edits with audit events in `apps/data_rooms/lib/Service/GroupManager.php`. Enforce configured ceiling and cascade revocation. Apply [data-model.md](data-model.md) fields `Group and grant.Group ID`, `Group and grant.room`, `Group and grant.display name`, `Group and grant.group`, `Group and grant.folder identity`, `Group and grant.grant`.
- [ ] T019 [US2] Implement shared transactional invite and mail dispatch in `apps/data_rooms/lib/Service/InvitationService.php` and `apps/data_rooms/lib/BackgroundJob/SendRoomMail.php`. Enforce capacity, first lead and uniqueness, record actor, recheck membership before sending room-name/Join room invitations and use configured sender for codes. Apply [data-model.md](data-model.md) fields `Participant.ID`, `Participant.room`, `Participant.group`, `Participant.original and normalized email`, `Participant.role`, `Participant.inviter kind and ID`, `Participant.invited-at`.
- [ ] T020 [US2] Implement code issuance, throttled atomic verification and session/NDA checks in `apps/data_rooms/lib/Service/Admission.php`. Apply FR-008–009 timings and [data-model.md](data-model.md) fields `Challenge and session.Room/address key`, `Challenge and session.keyed code verifier`, `Challenge and session.expiry`, `Challenge and session.consumed flag`, `Challenge and session.failed attempts`, `Challenge and session.blocked-until`, `Challenge and session.Session token digest`, `Challenge and session.participant ID`, `Challenge and session.generation`, `Challenge and session.issue and expiry times` and `NDA and acceptance.participant`, `NDA and acceptance.version`, `NDA and acceptance.room`, `NDA and acceptance.email snapshot`, `NDA and acceptance.server time`.
- [ ] T021 [US2] Build one current-access projection for room nodes, breadcrumbs, counts, pagination, search and selected-group preview in `apps/data_rooms/lib/Service/RoomProjection.php`. Reparent visible children, recheck ancestry, roles, session, NDA and nearest grant on reads, and suppress visitor activity in admin preview.
- [ ] T022 [US2] Register group, grants, admin participants, preview, public shell, codes, verify, NDA, home, nodes and search contracts in `apps/data_rooms/appinfo/routes.php`, `apps/data_rooms/lib/Controller/GroupController.php` and `apps/data_rooms/lib/Controller/VisitorController.php`. Use uniform inbox responses, room-scoped secure cookies, CSRF protection and private no-store responses. Expose only gated room links or generic join links across public, client, preview and embedded contexts.
- [ ] T023 [US2] Connect admin groups, permissions, invitations and preview in `apps/data_rooms/src/views/Groups.vue`, and closed, code, NDA and scoped visitor home/search states with deadline and zone in `apps/data_rooms/src/views/Visitor.vue`. Test both group projections and interrupted sessions in `apps/data_rooms/tests/frontend/Visitor.spec.ts`.

## Phase 5 — US3 Read and cite deal documents (P1)

**Independent test.** Display page two for two admitted readers and repeat at a later time. Check watermark identity and time, download format, and citation consistency across both index formats after reorder.

- [ ] T024 [P] [US3] Cover page/download contracts for each format and grant, revision changes, revocation during preparation, HEAD/range/conditional requests and conversion failure in `apps/data_rooms/tests/Integration/DeliveryTest.php`.
- [ ] T025 [P] [US3] Cover reorder conflicts, moves, insertion/deletion, hidden siblings, internal rights and PDF/XLSX row parity in `apps/data_rooms/tests/Integration/IndexTest.php`.
- [ ] T026 [US3] Maintain canonical sibling order and atomically publish numbered revisions in `apps/data_rooms/lib/Service/RoomIndex.php`. Apply [data-model.md](data-model.md) fields `Room.index revision` and `Index entry.Room`, `Index entry.node identity`, `Index entry.parent identity`, `Index entry.sibling position`, `Index entry.source revision`, `Index entry.size`, `Index entry.uploaded-at`. Reconcile on reads and expose revision-checked admin/editor reorder.
- [ ] T027 [US3] Implement isolated Office conversion, PDF page rasterization, image normalization, resource limits, renderer capability checks and revision-keyed neutral page caching in `apps/data_rooms/lib/Service/PageRenderer.php`. Coalesce conversions and prioritize page one.
- [ ] T028 [US3] Register file/scan change listeners in `apps/data_rooms/lib/AppInfo/Application.php` and `apps/data_rooms/lib/Listener/SourceChanged.php` to invalidate renders, reconcile topology and index membership and enqueue first-page prewarming in `apps/data_rooms/lib/BackgroundJob/PrewarmPage.php`.
- [ ] T029 [US3] Personalize each page diagonally at request time and assemble ordered stamped PDF/Office downloads in `apps/data_rooms/lib/Service/DocumentDelivery.php`. Gate original delivery for other types, return file cards on unsupported/unavailable views and reauthorize revision and access before streaming.
- [ ] T030 [US3] Build PDF and literal-cell XLSX exports from the same projected index rows in `apps/data_rooms/lib/Service/IndexExport.php`. Preserve number gaps, authorized paths, sizes and upload dates for all roles.
- [ ] T031 [US3] Register page/download, index and order contracts in `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/lib/Controller/DocumentController.php`. Apply shared access policy before headers/bytes and record authorized disclosures.
- [ ] T032 [US3] Wire viewer, file card, role-aware downloads, reorder controls and internal/visitor header exports in `apps/data_rooms/src/components/DocumentViewer.vue`, `apps/data_rooms/src/views/Room.vue` and `apps/data_rooms/src/views/Visitor.vue`. Suppress printed pages and text selection and cover controls in `apps/data_rooms/tests/frontend/DocumentViewer.spec.ts`.

## Phase 6 — US4 Manage a bidder's advisers (P2)

**Independent test.** A lead invites, promotes, demotes and removes an adviser. Check admin-visible inviter attribution, last-lead protection, cross-group denial and next-request revocation.

- [ ] T033 [P] [US4] Cover my-team and admin roster contracts, member denial, immediate revocation and simultaneous final-slot invitations in `apps/data_rooms/tests/Integration/RosterTest.php`.
- [ ] T034 [P] [US4] Cover lead/member controls and admin inviter display in `apps/data_rooms/tests/frontend/Roster.spec.ts`.
- [ ] T035 [US4] Implement roster list, promotion, demotion and removal in `apps/data_rooms/lib/Service/Roster.php`. Reuse InvitationService, lock the group for every mutation, preserve the last lead and atomically revoke access and record attribution on removal.
- [ ] T036 [US4] Wire lead and admin endpoints in `apps/data_rooms/lib/Controller/RosterController.php` and `apps/data_rooms/appinfo/routes.php`. Bind lead operations to the authenticated participant's group and use generic conflicts.
- [ ] T037 [US4] Connect My team and internal Participants tab to `apps/data_rooms/src/components/Roster.vue`, `apps/data_rooms/src/views/Groups.vue` and `apps/data_rooms/src/views/Visitor.vue`, including pending invites and role-specific actions.

## Phase 7 — US5 Follow diligence through close (P2)

**Independent test.** Follow a timed visit through download and deadline. Compare room activity, internal Activity, CSV and all five CRM events. Reopen and verify fresh authentication.

- [ ] T038 [P] [US5] Cover reading/activity/CSV contracts, heartbeat replay, disclosure snapshots, closure deduplication and recipient scope after role changes in `apps/data_rooms/tests/Integration/ActivityTest.php`.
- [ ] T039 [P] [US5] Cover webhook configuration, test and delivery contracts, exact signed bytes, retry timing, leases, destination edits, disallowed destinations and bounded responses in `apps/data_rooms/tests/Integration/WebhookTest.php`.
- [ ] T040 [P] [US5] Cover delegated settings boundaries, audit attribution, enforced defaults/limits and aggregate metrics against known fixtures in `apps/data_rooms/tests/Integration/SettingsTest.php`.
- [ ] T041 [US5] Capture sign-in, NDA, document open, page display, bounded foreground time, download and closure in `apps/data_rooms/lib/Service/RoomActivity.php`. Connect admission, delivery and lifecycle producers transactionally. Apply [data-model.md](data-model.md) fields `Room event.Stable ID`, `Room event.type`, `Room event.time`, `Room event.room`, `Room event.actor`, `Room event.group and email snapshots`, `Room event.node identity`, `Room event.citation at disclosure`, `Room event.page`, `Room event.duration`, `Room event.reading-session ID`. Deduplicate reading sequence numbers against elapsed server time.
- [ ] T042 [US5] Implement reading, filtered activity and formula-safe CSV routes in `apps/data_rooms/lib/Controller/ActivityController.php` and `apps/data_rooms/appinfo/routes.php`. Add visibility-aware heartbeats in `apps/data_rooms/src/components/DocumentViewer.vue` and visitor/group filters and export in `apps/data_rooms/src/views/Activity.vue`.
- [ ] T043 [US5] Publish and render eligible internal Activity through `apps/data_rooms/lib/Activity/Provider.php` and `apps/data_rooms/appinfo/info.xml`, checking recipient scope again at display. Connect FR-018 lifecycle, group, grant, invitation/removal, URL and settings mutations to redacted administration audit events in `apps/data_rooms/lib/Service/AdminAudit.php`.
- [ ] T044 [US5] Implement one masked, versioned destination per room and one transport policy for configuration, test and every delivery in `apps/data_rooms/lib/Service/WebhookDestination.php`. Enforce the contract's exact approved endpoint/address checks, connection pinning, TLS verification, redirect/credential rejection and resource limits.
- [ ] T045 [US5] Implement durable signed JSON delivery of the five contracted events in `apps/data_rooms/lib/BackgroundJob/DeliverRoomEvent.php`. Apply [data-model.md](data-model.md) fields `Outbox and destination.Room-scoped endpoint`, `Outbox and destination.revision`, `Outbox and destination.encrypted optional secret`, `Outbox and destination.event ID`, `Outbox and destination.channel`, `Outbox and destination.intended recipient/configuration revision`, `Outbox and destination.payload`, `Outbox and destination.next attempt`, `Outbox and destination.attempt count`, `Outbox and destination.lease`. Preserve exact bytes/ID on retries at 5/15/30 minutes, recover expired leases and cancel stale work.
- [ ] T046 [US5] Expose admin webhook configuration and synthetic test in `apps/data_rooms/lib/Controller/WebhookController.php` and `apps/data_rooms/appinfo/routes.php`. Wire controls, masked secret replacement/clear and inert bounded status/body display in `apps/data_rooms/src/views/Webhook.vue`.
- [ ] T047 [US5] Register delegated Data rooms administration in `apps/data_rooms/lib/Settings/Admin.php` and `apps/data_rooms/appinfo/info.xml` and implement settings routes and controls in `apps/data_rooms/lib/Controller/SettingsController.php`, `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/src/views/Settings.vue`. Limit delegates to enumerated settings and reserve internal destination approval and enablement for instance admins.
- [ ] T048 [US5] Record cumulative creations, unique admitted visitors per room, first-displayed-page timing and fraction of extant rooms with endpoints in `apps/data_rooms/lib/Service/RoomMetrics.php` and `apps/data_rooms/src/components/DocumentViewer.vue`. Report median/p95 with aggregate histograms and exclude identifying labels.

## Phase 8 — Polish and acceptance

- [ ] T049 Verify localized, keyboard-accessible controls across `apps/data_rooms/src/views/Room.vue` and `apps/data_rooms/src/views/Visitor.vue`, including NDA, role changes, errors and status announcements. Run frontend tests and the production build.
- [ ] T050 Run `build/autoloaderchecker.sh` for new PHP files and the app suite on SQLite and PostgreSQL via `autotest.sh` as described in `specs/001-data-rooms/quickstart.md`. Check behavior coverage, SPDX headers and concurrency outcomes.
- [ ] T051 Run all eight live scenarios in `specs/001-data-rooms/quickstart.md` on disposable HTTPS instances, including ordinary shares, public and embedded surfaces, mail, audit and CRM. Record SC-001–006 results including partner concurrency, cold/repeat samples, median and p95 to first displayed personalized page. Require the 300-page workload p95 below two seconds and draft creation below two minutes per supported mount. Have the human contributor repeat live validation before submission.

## Dependencies and execution order

Setup → Foundation → US1 → US2. US3 and US4 both depend on US2. US5 requires US1–US3 for its scripted disclosure and closure trail. Its complete audit checks also exercise US4 roster mutations. Finish with Phase 8. Sequence edits to shared routes and Vue entry points even when separate services can proceed concurrently.

## Parallel examples

After setup, T003 and T004 exercise independent foundation contracts. Within each story the following test tasks use separate files and can start together once that story's prerequisites are ready.

| Story | Tasks | Independent work |
| --- | --- | --- |
| US1 | T009 + T010 | Room HTTP behavior and lifecycle races |
| US2 | T016 + T017 | Grant projection and visitor admission |
| US3 | T024 + T025 | Personalized delivery and canonical indexes |
| US4 | T033 + T034 | Roster API and role-specific controls |
| US5 | T038 + T039 + T040 | Activity, webhook delivery and administration |

## Implementation strategy

Demo US1 first as an internal folder-to-room workflow. Validate creation, transfer and deletion before enabling bidder admission. Add US2 and US3 for the first bidder-facing review from invitation to personalized download. Validate the two-group disclosure boundary before adding self-service rosters and CRM reporting. Run each story's independent test at its checkpoint and repeat the full quickstart for beta acceptance.
