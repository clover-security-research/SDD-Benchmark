<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Data Rooms"
---

# Tasks for Data Rooms

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/rooms.md), and [quickstart](quickstart.md).

Paths in tasks are repository-relative. Proposed filenames identify implementation targets where the plan specifies directories. `[P]` identifies tasks that can run alongside the explicitly paired task after their shared prerequisites. Story labels follow the specification. The plan and repository require behavior tests for runtime logic. Write the listed tests before their corresponding implementation and run them after it.

## Phase 1 — Setup

- [ ] T001 Register the bundled Data Rooms app, bootstrap, routes, translated app name, and Vue build entry using existing app conventions in `apps/data_rooms/appinfo/info.xml`, `apps/data_rooms/appinfo/routes.php`, `apps/data_rooms/lib/AppInfo/Application.php`, and `apps/data_rooms/src/main.ts`. Keep installation separate from feature activation.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Specify portable persistence, disabled settings, and transactional conflict behavior in `apps/data_rooms/tests/Integration/FoundationTest.php`.
- [ ] T003 [P] Create authenticated and visitor page shells with Nextcloud asset and localization conventions in `apps/data_rooms/templates/room.php` and `apps/data_rooms/templates/visit.php`.
- [ ] T004 Establish portable DBAL migrations and transaction boundaries for room and group mutations, local events, and durable enqueue in `apps/data_rooms/lib/Migration/Version000001Date20261209000000.php` and `apps/data_rooms/lib/Service/RoomTransaction.php`. Add domain tables through subsequent migrations as each story introduces them.
- [ ] T005 Implement the runtime switch and settings readers in `apps/data_rooms/lib/Service/RoomSettings.php`. Apply the switch to room routes and delivery workers and expose creator eligibility to Files. Canonical fields in [data-model.md](data-model.md) are `Settings.Enabled flag`, `Settings.creator groups`, `Settings.defaults and limits`, `Settings.sender name`, and `Settings.approved CRM destinations`.
- [ ] T006 Establish injectable time, opaque public identifiers, and contract error handling for validated requests, request tokens, stale revisions, and unavailable resources in `apps/data_rooms/lib/Service/RoomClock.php` and `apps/data_rooms/lib/Controller/RoomResponses.php`.

## Phase 3 — US1 Set up and run a room (P1, MVP)

**Goal** — Convert an existing folder and manage a room through its lifecycle with a deal team.

**Independent test** — Start with a shared folder and three internal accounts. Create a Draft, assign roles and an NDA, exercise scheduled and manual transitions, transfer ownership, reopen, then delete and verify the original files remain. Use an enabled instance fixture.

- [ ] T007 [P] [US1] Cover authorized source types, alias and ancestor overlap, source authority and ownership changes, role boundaries, schedule edges, conflicts, and retirement in `apps/data_rooms/tests/Integration/RoomLifecycleTest.php`.
- [ ] T008 [P] [US1] Cover action eligibility in authenticated Files and public and embedded contexts in `apps/files/src/actions/turnIntoDataRoomAction.spec.ts`.
- [ ] T009 [US1] Persist room state and assignments with revision and uniqueness checks in `apps/data_rooms/lib/Db/RoomMapper.php` and `apps/data_rooms/lib/Db/AssignmentMapper.php`. Apply [data-model.md](data-model.md) to `Room.ID`, `Room.canonical root storage and file IDs`, `Room.source authority reference`, `Room.owner UID`, `Room.name`, `Room.state`, `Room.display time zone`, `Room.opening and deadline instants`, `Room.current NDA version`, `Room.watermark`, `Room.access generation`, `Room.revision`, `Deal-team assignment.Room ID`, `Deal-team assignment.UID`, and `Deal-team assignment.role`.
- [ ] T010 [US1] Resolve personal, incoming shared, and team sources through Files and sharing APIs, serialize overlap detection across mount aliases and nested boundaries, and revalidate source containment and publication authority in `apps/data_rooms/lib/Service/RoomSource.php`.
- [ ] T011 [US1] Implement Draft creation, authorized assignments and ownership transfer, NDA publication, conflict handling, retirement and idempotent cleanup in `apps/data_rooms/lib/Service/RoomService.php` and `apps/data_rooms/lib/Db/NdaMapper.php`. Apply [data-model.md](data-model.md) to `NDA and acceptance.Immutable room/version text` and `NDA and acceptance.creation time`. Keep source authorization independent of room ownership.
- [ ] T012 [US1] Evaluate schedules on access, reconcile state in a background job, record one close event per transition, and advance the access generation on close and reopen in `apps/data_rooms/lib/Service/RoomLifecycle.php` and `apps/data_rooms/lib/BackgroundJob/ReconcileRooms.php`. Apply the lifecycle rules for `Room.state` and `Room.access generation` in [data-model.md](data-model.md).
- [ ] T013 [US1] Expose creation, settings, deletion, lifecycle and assignments through the deal-team contract in `apps/data_rooms/lib/Controller/RoomController.php` and `apps/data_rooms/appinfo/routes.php`. Enforce roles before actions and check current underlying file permissions for internal reads.
- [ ] T014 [US1] Wire the folder action and room setup, roles, schedule and lifecycle screens in `apps/files/src/actions/turnIntoDataRoomAction.ts`, `apps/files/src/init.ts`, and `apps/data_rooms/src/views/RoomSettings.vue`. Gate the action in authenticated, public share, Smart Picker and reference contexts.

## Phase 4 — US2 Give each bidder access to the right documents (P1)

**Goal** — Let admins grant and preview group access and let invited bidders enter through email verification and the current NDA.

**Independent test** — Compare two groups using overlapping and exclusive branches, a View override and a grant below a hidden ancestor. Check preview and visitor projections, direct lookups, search, expired and replayed codes, and revocation. US3 adds the PDF and XLSX export cases to the same fixture.

- [ ] T015 [P] [US2] Cover preview and browse parity, direct metadata and search isolation, canonical folder boundaries, limits, and invitation attribution in `apps/data_rooms/tests/Integration/GroupVisibilityTest.php`.
- [ ] T016 [P] [US2] Cover join and authentication contracts, equivalent code responses, atomic single use, resend and throttle state, NDA revision, session expiry and immediate revocation in `apps/data_rooms/tests/Integration/VisitorAccessTest.php`.
- [ ] T017 [US2] Implement group, grant and participant persistence, admin mutations and serialized invitation rules in `apps/data_rooms/lib/Db/BidderMapper.php` and `apps/data_rooms/lib/Service/BidderGroups.php`. Apply [data-model.md](data-model.md) to `Bidder group.Room ID`, `Bidder group.group ID`, `Bidder group.name`, `Folder grant.Room ID`, `Folder grant.group ID`, `Folder grant.canonical folder identity`, `Folder grant.View or Download`, `Participant.Room and group IDs`, `Participant.canonical email`, `Participant.delivery email`, `Participant.role`, `Participant.inviter kind and ID`, and `Participant.status`.
- [ ] T018 [US2] Issue, revoke and rotate opaque invitation locators and send the localized standard Join room message in `apps/data_rooms/lib/Service/InvitationService.php` and `apps/data_rooms/lib/Db/InvitationMapper.php`. Apply [data-model.md](data-model.md) to `Invitation.Participant ID`, `Invitation.opaque join locator digest`, and `Invitation.issued and revoked times`.
- [ ] T019 [US2] Implement code request, verification and cookie issuance using the platform mailer and throttler in `apps/data_rooms/lib/Service/VisitorIdentity.php` and `apps/data_rooms/lib/Db/VisitorCredentialMapper.php`. Apply [data-model.md](data-model.md) to `Code challenge and attempt state.Participant ID and room generation`, `Code challenge and attempt state.keyed code digest`, `Code challenge and attempt state.expiry`, `Code challenge and attempt state.consumption time`, `Code challenge and attempt state.per-room normalized address counter and pause deadline`, `Visitor session.Token digest`, `Visitor session.participant and room IDs`, `Visitor session.credential generation`, `Visitor session.issued time`, and `Visitor session.absolute expiry`. Record successful sign-ins through the local event interface.
- [ ] T020 [US2] Gate every visitor operation on current room, participant and session state and require the current NDA for content and team operations in `apps/data_rooms/lib/Service/VisitorAccess.php` and `apps/data_rooms/lib/Db/NdaMapper.php`. Apply [data-model.md](data-model.md) to `NDA and acceptance.acceptance keyed by participant and NDA version with accepted time`. Persist acceptance and its attributable event together.
- [ ] T021 [US2] Implement the shared visibility projection in `apps/data_rooms/lib/Service/RoomVisibility.php` for admin preview, visitor browse, bounded search and direct node lookup. Apply the nearest grant, project detached visible branches at a virtual root, and use identical responses for absent and hidden resources.
- [ ] T022 [US2] Wire admin groups, grants, participants and preview plus visitor join, code, session, NDA and document listing endpoints in `apps/data_rooms/lib/Controller/BidderController.php`, `apps/data_rooms/lib/Controller/VisitorController.php`, and `apps/data_rooms/appinfo/routes.php`.
- [ ] T023 [US2] Implement the admin grant and preview UI and visitor join, NDA, deadline, closed page and document browsing screens in `apps/data_rooms/src/views/BidderGroups.vue` and `apps/data_rooms/src/views/VisitorRoom.vue`.

## Phase 5 — US3 Read, download, and cite documents (P1)

**Goal** — Deliver personalized content and a consistently numbered index.

**Independent test** — With separate View and Download visitors, open the same supported page, exercise supported and unsupported downloads, reorder entries and compare the internal and visitor PDF and XLSX indexes.

- [ ] T024 [P] [US3] Cover personalized pages, watermark retention, unsupported files, cache isolation, grant changes, source revisions, conversion failure and moved-out documents in `apps/data_rooms/tests/Integration/DocumentDeliveryTest.php`.
- [ ] T025 [P] [US3] Cover reorder conflicts, deterministic numbering, file changes, filtered paths and both export formats in `apps/data_rooms/tests/Integration/RoomIndexTest.php`.
- [ ] T026 [US3] Implement index persistence, sibling reordering and file lifecycle invalidation in `apps/data_rooms/lib/Db/IndexMapper.php`, `apps/data_rooms/lib/Service/RoomIndex.php`, and `apps/data_rooms/lib/Listener/FileChanged.php`. Apply [data-model.md](data-model.md) to `Index entry.Room ID`, `Index entry.stable node identity`, `Index entry.parent identity`, `Index entry.sibling position`, `Index entry.filename`, `Index entry.size`, `Index entry.source or first-observed creation date`, and `Index entry.content revision`. Assign numbers before audience filtering and reconcile against the source on access.
- [ ] T027 [US3] Implement isolated Office conversion, indexed rasterization, bounded private versioned intermediates and first-page warmup in `apps/data_rooms/lib/Service/PageRenderer.php` and `apps/data_rooms/lib/BackgroundJob/WarmFirstPages.php` per `specs/001-add-data-rooms/research.md`.
- [ ] T028 [US3] Compose request-scoped diagonal watermarks with the current visitor identity, implement stamped PDF downloads and permitted original-format downloads, and recheck authorization and source revision before output in `apps/data_rooms/lib/Service/DocumentDelivery.php`. Apply `Room.watermark` from [data-model.md](data-model.md) and the watermark contract.
- [ ] T029 [US3] Generate escaped Unicode PDF and XLSX with explicit text cells from authorized index entries in `apps/data_rooms/lib/Service/IndexExport.php`.
- [ ] T030 [US3] Expose visitor page, download and index routes and internal documents, index exports and reorder routes in `apps/data_rooms/lib/Controller/DocumentController.php`, `apps/data_rooms/lib/Controller/IndexController.php`, and `apps/data_rooms/appinfo/routes.php`. Use private no-store for personalized pages and exports and record authorized view/download events with event-time index.
- [ ] T031 [US3] Implement viewer pages, file cards, unavailable state, print and selection behavior, index header and exports, and admin/editor reorder in `apps/data_rooms/src/components/RoomViewer.vue` and `apps/data_rooms/src/components/RoomIndex.vue`. Record browser first-page timing from document open through display.

## Phase 6 — US4 Manage a bidder team (P2)

**Goal** — Let bidder leads manage their own roster with admin-visible inviter attribution.

**Independent test** — As a lead, invite, promote and remove an adviser. Verify immediate revocation, role and group boundaries, capacity during concurrent invitations, and final-lead continuity.

- [ ] T032 [P] [US4] Cover roster and mutation contracts, role boundaries, attribution, reinvitation and concurrent capacity and demotions in `apps/data_rooms/tests/Integration/BidderTeamTest.php`.
- [ ] T033 [P] [US4] Cover roster and lead-only actions in `apps/data_rooms/src/views/MyTeam.spec.ts`.
- [ ] T034 [US4] Reuse invitation and membership rules for own-group roster, invitation, promotion, demotion and removal in `apps/data_rooms/lib/Service/BidderTeams.php`. Apply `Participant.role`, `Participant.status`, and `Participant.inviter kind and ID` from [data-model.md](data-model.md) and revoke credentials on removal.
- [ ] T035 [US4] Add NDA- and session-gated team endpoints and the localized My team screen in `apps/data_rooms/lib/Controller/TeamController.php`, `apps/data_rooms/appinfo/routes.php`, and `apps/data_rooms/src/views/MyTeam.vue`.

## Phase 7 — US5 Audit activity and deliver it to a CRM (P2)

**Goal** — Give the deal team attributable Activity and reliable delivery to approved CRM destinations.

**Independent test** — Generate sign-in, NDA acceptance, active viewing, download and close events. Compare filtered Activity and CSV against the fixtures and verify test and live signed deliveries and retries at an approved receiver.

- [ ] T036 [P] [US5] Cover activity access, CSV, event-time numbering, dwell sequencing and retirement in `apps/data_rooms/tests/Integration/RoomActivityTest.php`.
- [ ] T037 [P] [US5] Cover webhook configuration, sample and live envelopes, signing, approved destinations, redirects, retry scheduling, retirement and diagnostics with a controlled receiver in `apps/data_rooms/tests/Integration/RoomWebhookTest.php`.
- [ ] T038 [US5] Persist event snapshots from lifecycle, sign-in, NDA and document operations and aggregate retry-safe active-visible dwell intervals in `apps/data_rooms/lib/Db/ActivityMapper.php` and `apps/data_rooms/lib/Service/RoomActivity.php`. Apply [data-model.md](data-model.md) to `Activity event and dwell.Event ID`, `Activity event and dwell.room/time`, `Activity event and dwell.kind`, `Activity event and dwell.participant and group attribution snapshots`, `Activity event and dwell.stable file ID`, `Activity event and dwell.index snapshot`, `Activity event and dwell.page`, `Activity event and dwell.viewing context`, and `Activity event and dwell.measured duration`.
- [ ] T039 [US5] Implement paginated Activity, CSV, current-access Activity integration, retirement cleanup and visitor view progress in `apps/data_rooms/lib/Controller/ActivityController.php`, `apps/data_rooms/lib/Listener/RoomActivityProvider.php`, `apps/data_rooms/appinfo/routes.php`, `apps/data_rooms/src/views/RoomActivity.vue`, and `apps/data_rooms/src/components/RoomViewer.vue`. Submit bounded intervals only during active visible viewing.
- [ ] T040 [US5] Implement subscription storage, room-admin configuration, event serialization and durable transactional enqueue in `apps/data_rooms/lib/Db/WebhookMapper.php` and `apps/data_rooms/lib/Service/WebhookSubscriptions.php`. Apply [data-model.md](data-model.md) to `Webhook subscription.Room ID`, `Webhook subscription.approved destination reference and URL`, `Webhook subscription.optional protected secret`, `Webhook subscription.revision`, `Webhook delivery.Event ID`, `Webhook delivery.subscription revision`, `Webhook delivery.immutable payload`, `Webhook delivery.attempt count`, `Webhook delivery.due time`, `Webhook delivery.lease`, `Webhook delivery.status and bounded diagnostic`.
- [ ] T041 [US5] Share destination validation and scoped HTTP transport between samples and the lease-based delivery worker, sign exact JSON bytes, enforce the retry schedule and cancel stale deliveries in `apps/data_rooms/lib/Service/WebhookTransport.php` and `apps/data_rooms/lib/BackgroundJob/DeliverWebhooks.php`. Deny redirects and revalidate approval before sending, including for approved private endpoints.
- [ ] T042 [US5] Expose webhook configuration and sample delivery diagnostics in `apps/data_rooms/lib/Controller/WebhookController.php`, `apps/data_rooms/appinfo/routes.php`, and `apps/data_rooms/src/views/RoomWebhook.vue`. Display bounded diagnostics as inert text and expose only secret presence on readback.

## Phase 8 — US6 Enable and govern the feature (P3)

**Goal** — Let instance administrators and authorized delegates govern Data Rooms and produce audit and aggregate metrics.

**Independent test** — Start disabled, configure creator groups and defaults, and compare instance admin, delegate and ordinary-user behavior. Verify independent audit attribution and aggregate metrics.

- [ ] T043 [P] [US6] Cover disabled and enabled behavior, creator groups, delegation, reduced limits and instance-admin destination approval in `apps/data_rooms/tests/Integration/RoomSettingsTest.php`.
- [ ] T044 [P] [US6] Cover audit scope and aggregate metrics without visitor identifiers in `apps/data_rooms/tests/Integration/RoomGovernanceTest.php`.
- [ ] T045 [US6] Implement delegated settings and the administration panel for activation, creator groups, defaults, limits and sender name, with instance-admin control of approved destinations, in `apps/data_rooms/lib/Settings/AdminSection.php`, `apps/data_rooms/lib/Settings/AdminSettings.php`, `apps/data_rooms/lib/Controller/SettingsController.php`, `apps/data_rooms/appinfo/routes.php`, and `apps/data_rooms/src/views/AdminSettings.vue`. Apply `Settings.Enabled flag`, `Settings.creator groups`, `Settings.defaults and limits`, `Settings.sender name`, and `Settings.approved CRM destinations` from [data-model.md](data-model.md).
- [ ] T046 [US6] Wire required configuration and room mutations to the independent instance audit integration and implement aggregate OpenMetrics for rooms, unique visitors, first-page median and p95, and webhook adoption in `apps/data_rooms/lib/Listener/RoomAudit.php` and `apps/data_rooms/lib/Service/RoomMetrics.php`.

## Phase 9 — Polish and cross-cutting validation

- [ ] T047 [P] Add live cross-app regression coverage for ordinary public links, invitation separation, supported Files contexts, and the default 50-by-25 scale fixture in `build/integration/features/data_rooms.feature` and `apps/data_rooms/tests/Integration/RoomScaleTest.php`.
- [ ] T048 [P] Check localized UI and emails, SPDX headers, build, and PHP autoloading using `apps/data_rooms/appinfo/info.xml`, `package.json`, and `build/autoloaderchecker.sh`.
- [ ] T049 Run the SQLite, PostgreSQL, Vue and live instance matrix in `specs/001-add-data-rooms/quickstart.md`, including every CRM event, revocation of previously issued requests, and cold and repeat 300-page benchmarks against SC-003. Record measurements and contributor validation steps with the change.
- [ ] T050 Run the unassisted coordinator and bidder-lead trials at beta and capture results against SC-001 and SC-005 using `specs/001-add-data-rooms/quickstart.md` and `specs/001-add-data-rooms/spec.md`.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US5 → US6 → Final validation
                             └──→ US4 ───────↗
```

US2 uses US1 rooms and lifecycle. US3 consumes the US2 visibility and session gates. US4 consumes US2 membership and invitations and can proceed alongside US3 until shared route registration and integration. US5 consumes the lifecycle, visitor and document events from US1–US3. US6 completes settings administration and governance on top of the existing switch, participant and delivery interfaces. Through US5, use seeded instance settings and an approved receiver fixture. Serialize changes to shared routes and any shared bootstrap registration.

### Parallel examples by story

| Story | Tasks that can run together |
|---|---|
| US1 | T007 lifecycle tests and T008 Files action tests |
| US2 | T015 visibility tests and T016 visitor identity tests |
| US3 | T024 delivery tests and T025 index tests |
| US4 | T032 team contract tests and T033 My team component tests |
| US5 | T036 Activity tests and T037 CRM delivery tests |
| US6 | T043 settings tests and T044 governance tests |

## Implementation strategy

1. **MVP** — Deliver Setup, Foundation and US1 as an internal Draft and lifecycle demo on an enabled development fixture. Validate source authority, role assignments, scheduling and deletion before adding external access.
2. **Bidder release increment** — Add US2 and US3 to deliver invited read-only access, personalized pages and consistent document citations. Verify grant isolation across UI, direct routes and exports.
3. **Operational increments** — Add US4 team administration, US5 Activity and CRM, and US6 instance administration. Validate each story using its own scenario before the cross-cutting release checks.
4. Discuss source authority, rendering infrastructure and CRM egress with maintainers before implementation, as identified in [plan.md](plan.md). Use those boundaries for focused reviews.
