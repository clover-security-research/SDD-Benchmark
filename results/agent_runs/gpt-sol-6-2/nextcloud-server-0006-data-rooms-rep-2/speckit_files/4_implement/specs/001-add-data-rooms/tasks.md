<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Nextcloud Data Rooms"
---

# Tasks for Data Rooms

**Inputs** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative. New filenames below are implementation targets. Field citations use the entity and field labels from the data model table. Each story starts with behavior and interface tests. Run PHP coverage on SQLite and PostgreSQL, component coverage with Vitest and browser journeys with Playwright.

## Phase 1 · Setup

- [X] T001 Scaffold the disabled-by-default bundled app and bootstrap in `apps/data_rooms/appinfo/info.xml` and `apps/data_rooms/lib/AppInfo/Application.php`, and register it in `core/shipped.json`.
- [ ] T002 Register the authenticated Files, deal-team, guest and settings entry points in `vite.config.ts` and `apps/data_rooms/src/main.ts`.
- [X] T003 [P] Implement rendering readiness checks for Imagick PDF support, fonts, provider MIME coverage, XMLWriter and ZipArchive in `apps/data_rooms/lib/Service/DeploymentCheck.php` with coverage in `apps/data_rooms/tests/Unit/DeploymentCheckTest.php`.

## Phase 2 · Foundation

- [X] T004 Define the app-prefixed portable schema, scoped relationships, uniqueness, locking and job claim indexes in `apps/data_rooms/lib/Migration/Version010000Date20261209000000.php`; exercise upgrade and constraints in `apps/data_rooms/tests/Integration/SchemaTest.php`. Apply the rules in [data-model.md](data-model.md).
- [X] T005 [P] Add settings defaults, enablement and delegated authorization in `apps/data_rooms/lib/Service/InstanceSettings.php`, `apps/data_rooms/lib/Controller/SettingsController.php`, `apps/data_rooms/lib/Settings/Admin.php` and `apps/data_rooms/src/settings/AdminSettings.vue`; test defaults and policy in `apps/data_rooms/tests/Unit/InstanceSettingsTest.php`.
- [ ] T006 [P] Implement transaction-aware local event recording and the administrative audit adapter in `apps/data_rooms/lib/Service/EventRecorder.php`, `apps/data_rooms/lib/Db/EventMapper.php` and `apps/data_rooms/lib/Service/AdminAudit.php`; test atomic persistence and audit timing in `apps/data_rooms/tests/Integration/EventRecorderTest.php`. Apply [data-model.md](data-model.md) fields `Activity and viewing duration.Event ID`, `Activity and viewing duration.room`, `Activity and viewing duration.timestamp`, `Activity and viewing duration.type`, `Activity and viewing duration.actor`, `Activity and viewing duration.group and email snapshots`, and `Activity and viewing duration.document number at event time`.
- [ ] T007 Register the internal, settings, join and guest route families and shared response handling in `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/lib/Controller/RoomResponse.php`. Apply the authorization, localization and response conventions in [contracts/interfaces.md](contracts/interfaces.md); cover them in `apps/data_rooms/tests/Integration/RoutePolicyTest.php`.

## Phase 3 · US1 Open a room from an existing folder (P1)

**Goal** · Create and administer a room backed by its existing source.  
**Independent test** · Create rooms from owned, received-share and team folders, reject alias and nested conflicts, transfer ownership, close and reopen using a controlled clock, and delete while preserving source files. Exercise the deadline with a seeded session here and through sign-in in US3.

- [ ] T008 [P] [US1] Test room CRUD, roles, ownership, lifecycle, link controls and deadline enforcement contracts in `apps/data_rooms/tests/Integration/RoomControllerTest.php`.
- [ ] T009 [P] [US1] Cover Files action eligibility, room creation and deletion across the three source mounts in `tests/playwright/data-rooms-lifecycle.spec.ts` and action visibility in `apps/data_rooms/src/files/createRoomAction.test.ts`.
- [ ] T010 [US1] Resolve canonical aliases, serialize topology checks and validate live acting-account permissions and eligible admin source bindings in `apps/data_rooms/lib/Service/SourceResolver.php` and `apps/data_rooms/lib/Db/RoomMapper.php`. Suspend guest access on unverifiable roots or external overlap. Apply [data-model.md](data-model.md) fields `Room.ID`, `Room.canonical storage and root file ID`, `Deal team assignment and binding.Room`, `Deal team assignment and binding.user UID`, `Deal team assignment and binding.admin/editor/viewer role`, and `Deal team assignment and binding.Bindings`.
- [ ] T011 [US1] Implement draft creation, role assignments, atomic transfer and room deletion with audit and source preservation in `apps/data_rooms/lib/Service/RoomService.php` and `apps/data_rooms/lib/Db/DealTeamMapper.php`. Apply [data-model.md](data-model.md) fields `Room.name` and `Room.owner UID` and the deal-team assignment and binding fields cited in T010.
- [ ] T012 [US1] Publish immutable NDA versions and scope their private blobs in `apps/data_rooms/lib/Service/NdaService.php` and `apps/data_rooms/lib/Db/NdaMapper.php`. Apply [data-model.md](data-model.md) fields `Room.current NDA ID`, `NDA and acceptance.Immutable NDA version` and `NDA and acceptance.private blob reference`.
- [ ] T013 [US1] Implement effective lifecycle, reconciliation, single closure event per opening, link rotation and generation-based invalidation in `apps/data_rooms/lib/Service/LifecycleService.php` and `apps/data_rooms/lib/BackgroundJobs/ReconcileRooms.php`. Apply [data-model.md](data-model.md) fields `Room.state`, `Room.scheduled open`, `Room.deadline`, `Room.display zone`, `Room.opening generation` and `Room.join-token digest`.
- [ ] T014 [US1] Wire authorized room, lifecycle, team, ownership, NDA upload and join-link operations in `apps/data_rooms/lib/Controller/RoomController.php` and `apps/data_rooms/appinfo/routes.php`.
- [ ] T015 [US1] Wire **Turn into data room**, the creation form and internal management screens in `apps/data_rooms/src/files/createRoomAction.ts`, `apps/data_rooms/src/rooms/CreateRoomDialog.vue` and `apps/data_rooms/src/rooms/RoomSettings.vue`. Check default Files, public shares, Smart Picker and reference widgets.

## Phase 4 · US2 Give each bidder a private view (P1)

**Goal** · Define bidder visibility and share the same projection between preview and guest content.  
**Independent test** · With admitted session fixtures, compare two bidder projections, traversal-only parents, search, direct lookup and a Download parent with a View child. Repeat the export and binary checks when US4 is wired.

- [ ] T016 [P] [US2] Test group and grant CRUD, preview, guest navigation and search contracts with overlapping and exclusive grants, live revocation and default cap fixtures in `apps/data_rooms/tests/Integration/GrantIsolationTest.php`.
- [ ] T017 [P] [US2] Cover preview and grant editor states in `apps/data_rooms/src/rooms/BidderGrants.test.ts`.
- [ ] T018 [US2] Implement auditable scoped group and grant management with serialized cap checks and group deletion cleanup in `apps/data_rooms/lib/Service/BidderGroupService.php` and `apps/data_rooms/lib/Db/GrantMapper.php`. Apply [data-model.md](data-model.md) fields `Bidder group.ID`, `Bidder group.room`, `Bidder group.name`, `Grant.Group`, `Grant.canonical folder ID` and `Grant.View or Download`.
- [ ] T019 [US2] Implement shared grant resolution and visibility projection for traversal, lookups, counts and filtering before pagination in `apps/data_rooms/lib/Service/GrantPolicy.php` and `apps/data_rooms/lib/Service/RoomProjection.php`.
- [ ] T020 [US2] Implement group and grant administration and side-effect-free preview in `apps/data_rooms/lib/Controller/BidderController.php` and `apps/data_rooms/src/rooms/BidderGrants.vue`; register these routes in `apps/data_rooms/appinfo/routes.php`.
- [ ] T021 [US2] Build home, folder and search handlers and views in `apps/data_rooms/lib/Controller/GuestBrowseController.php` and `apps/data_rooms/src/guest/RoomHome.vue`. Exercise with authorized fixtures and wire real guest admission and route registration in T027.

## Phase 5 · US3 Sign in and accept the NDA (P1)

**Goal** · Authenticate invited visitors and require acceptance of the current NDA.  
**Independent test** · Compare invited and unknown email confirmations and mail, exercise code redemption, lockout and session expiry, and replace the NDA during a session to verify access gating and both acceptance events.

- [ ] T022 [P] [US3] Test admin invitations, join, code, session and NDA route contracts including concurrent redemption, unknown addresses, deadlines, replacement and revocation in `apps/data_rooms/tests/Integration/GuestAdmissionTest.php`.
- [ ] T023 [P] [US3] Cover invitation through renewed NDA acceptance in `tests/playwright/data-rooms-admission.spec.ts` and localized form states in `apps/data_rooms/src/guest/SignIn.test.ts`.
- [ ] T024 [US3] Implement shared participant mutations and admin invitation, listing and removal flows using OCP mail, the standard invitation and actor attribution in `apps/data_rooms/lib/Service/ParticipantService.php`, `apps/data_rooms/lib/Db/ParticipantMapper.php`, `apps/data_rooms/lib/Controller/ParticipantController.php` and `apps/data_rooms/src/rooms/Participants.vue`. Apply [data-model.md](data-model.md) fields `Participant.ID`, `Participant.group and room`, `Participant.address and canonical address`, `Participant.lead/member`, `Participant.inviter type and ID`, and `Participant.invited/verified state`.
- [ ] T025 [US3] Implement uniform code request and verification handling, OCP brute-force protection, bounded unknown-address buckets and transactional challenge redemption in `apps/data_rooms/lib/Service/CodeService.php` and `apps/data_rooms/lib/Db/CodeMapper.php`. Apply [data-model.md](data-model.md) fields `Code challenge and throttling.Room/address key`, `Code challenge and throttling.generation`, `Code challenge and throttling.keyed code digest`, `Code challenge and throttling.issued/expiry/redeemed timestamps`, `Code challenge and throttling.failure count and lock expiry`.
- [ ] T026 [US3] Issue, validate and revoke scoped cookie sessions; centralize live room, source, participant, group, NDA, grant and role checks in `apps/data_rooms/lib/Service/GuestPolicy.php` and `apps/data_rooms/lib/Db/SessionMapper.php`. Persist current-version acceptance and the corresponding event atomically in `apps/data_rooms/lib/Service/NdaService.php`. Apply [data-model.md](data-model.md) fields `Visitor session.Token digest`, `Visitor session.participant`, `Visitor session.room and opening generation`, `Visitor session.issued/expiry/revocation timestamps`, `Visitor session.CSRF binding`, `NDA and acceptance.participant`, `NDA and acceptance.version`, `NDA and acceptance.address snapshot` and `NDA and acceptance.accepted time`.
- [ ] T027 [US3] Connect join, code, session, NDA and protected browse routes in `apps/data_rooms/appinfo/routes.php`, `apps/data_rooms/lib/Controller/GuestAdmissionController.php` and `apps/data_rooms/lib/Controller/GuestBrowseController.php`. Record successful sign-ins and enforce private non-cacheable responses.
- [ ] T028 [US3] Build sign-in, inbox confirmation, closed-room and NDA renewal states in `apps/data_rooms/src/guest/SignIn.vue` and `apps/data_rooms/src/guest/NdaGate.vue`.

## Phase 6 · US4 Read, download and cite documents (P1)

**Goal** · Deliver watermarked viewing and downloads with shared reference numbers.  
**Independent test** · Open the same file as two visitors, inspect page and download attribution, compare both index formats after reorder and revision, and verify revoked access and visible conversion errors.

- [ ] T029 [P] [US4] Test document metadata, pages, downloads, order and both exports for access, stale revision, failure and watermark contracts in `apps/data_rooms/tests/Integration/DocumentControllerTest.php`.
- [ ] T030 [P] [US4] Test file cards, viewer controls and failure states in `apps/data_rooms/src/guest/DocumentViewer.test.ts`; cover revision and reorder journeys in `tests/playwright/data-rooms-documents.spec.ts`.
- [ ] T031 [US4] Persist ordered siblings and index snapshots, refresh on node events with reconciliation, and validate reorder revisions and acting-account write permissions in `apps/data_rooms/lib/Service/IndexService.php`, `apps/data_rooms/lib/Db/IndexMapper.php` and `apps/data_rooms/lib/Listener/SourceNodeListener.php`. Apply [data-model.md](data-model.md) fields `Index entry and snapshot.Room revision`, `Index entry and snapshot.canonical node`, `Index entry and snapshot.parent`, `Index entry and snapshot.sibling position`, `Index entry and snapshot.reference number`, `Index entry and snapshot.path`, `Index entry and snapshot.size`, `Index entry and snapshot.upload timestamp` and `Index entry and snapshot.source revision`.
- [ ] T032 [US4] Prepare private neutral artifacts on ingest and revision, with first-page on-demand fallback, using IConversionManager and Imagick in `apps/data_rooms/lib/Service/PageRenderer.php` and `apps/data_rooms/lib/BackgroundJobs/PrepareDocument.php`. Bind caches to canonical identity, revision and renderer settings; discard superseded output.
- [ ] T033 [US4] Compose per-response diagonal watermarks, validate room and default templates, and stream individualized PDF output in `apps/data_rooms/lib/Service/WatermarkService.php` and `apps/data_rooms/lib/Service/PagedPdfWriter.php`. Apply [data-model.md](data-model.md) field `Room.watermark template`.
- [ ] T034 [US4] Stream the PDF and XMLWriter/ZipArchive XLSX indexes from full or grant-filtered snapshots in `apps/data_rooms/lib/Service/IndexExporter.php`, preserving shared reference numbers and excluding hidden metadata.
- [ ] T035 [US4] Wire internal listing, reorder and export and guest metadata, pages, download and index in `apps/data_rooms/lib/Controller/DocumentController.php` and `apps/data_rooms/appinfo/routes.php`. Recheck authorization and revision before serving generated bytes, record authorized downloads and use ordinary Files downloads for the deal team.
- [ ] T036 [US4] Build the paged viewer, file cards, deadline and index actions, editor reorder and watermark settings in `apps/data_rooms/src/guest/DocumentViewer.vue`, `apps/data_rooms/src/guest/RoomHome.vue`, `apps/data_rooms/src/rooms/DocumentOrder.vue` and `apps/data_rooms/src/rooms/RoomSettings.vue`.

## Phase 7 · US5 Manage my bidder team (P2)

**Goal** · Let leads administer their own roster with shared participant rules.  
**Independent test** · Run invites, promotion, demotion and removal as a lead, compare inviter records and standard mail, verify member and cross-group denial, and run concurrent last-slot and last-lead changes.

- [ ] T037 [P] [US5] Test guest team route contracts, attribution, revocation, caps and concurrent mutations in `apps/data_rooms/tests/Integration/BidderTeamTest.php`.
- [ ] T038 [P] [US5] Cover roster visibility and lead actions in `apps/data_rooms/src/guest/MyTeam.test.ts` and `tests/playwright/data-rooms-team.spec.ts`.
- [ ] T039 [US5] Gate roster and mutations by admitted session and live group lead status, reuse T024 mutations and protect group scope in `apps/data_rooms/lib/Controller/GuestTeamController.php` and `apps/data_rooms/appinfo/routes.php`.
- [ ] T040 [US5] Implement **My team** and the member's group and own-role display in `apps/data_rooms/src/guest/MyTeam.vue` and `apps/data_rooms/src/guest/RoomHome.vue`.

## Phase 8 · US6 Review and deliver activity (P2)

**Goal** · Expose attributed activity and deliver supported events to an approved CRM.  
**Independent test** · Compare Activity, CSV and the activity feed across all event types, verify duration and HMAC with a test receiver, and confirm retries, approval revocation and local continuity during endpoint failure.

- [ ] T041 [P] [US6] Test activity, duration, reporting and role contracts in `apps/data_rooms/tests/Integration/RoomActivityTest.php`.
- [ ] T042 [P] [US6] Test settings and webhook contracts, exact-body HMAC, retry cutoff, approval revalidation and diagnostic bounds in `apps/data_rooms/tests/Integration/RoomWebhookTest.php`.
- [ ] T043 [P] [US6] Cover Activity and webhook administration interactions in `tests/playwright/data-rooms-activity.spec.ts` and `apps/data_rooms/src/rooms/Activity.test.ts`.
- [ ] T044 [US6] Record authorized views and idempotent bounded heartbeat duration in `apps/data_rooms/lib/Service/ViewingService.php` and `apps/data_rooms/lib/Controller/ViewingController.php`; send visibility-aware updates from `apps/data_rooms/src/guest/DocumentViewer.vue`. Apply [data-model.md](data-model.md) fields `Activity and viewing duration.view ID`, `Activity and viewing duration.page` and `Activity and viewing duration.duration`.
- [ ] T045 [US6] Implement paged Activity, matching filtered CSV and asynchronous OCP Activity publication for deal-team roles in `apps/data_rooms/lib/Controller/ActivityController.php`, `apps/data_rooms/lib/BackgroundJobs/PublishActivity.php` and `apps/data_rooms/src/rooms/Activity.vue`.
- [ ] T046 [US6] Implement delegated destination approvals and admin-only room configuration and testing in `apps/data_rooms/lib/Controller/DestinationController.php`, `apps/data_rooms/lib/Controller/WebhookController.php`, `apps/data_rooms/lib/Service/WebhookConfig.php`, `apps/data_rooms/src/settings/AdminSettings.vue` and `apps/data_rooms/src/rooms/WebhookSettings.vue`. Apply [data-model.md](data-model.md) fields `Approved destination and webhook.Instance approval ID`, `Approved destination and webhook.normalized URL and address scope`, `Approved destination and webhook.approver`, `Approved destination and webhook.Per-room approval reference`, `Approved destination and webhook.encrypted secret` and `Approved destination and webhook.configuration version`.
- [ ] T047 [US6] Implement the shared bounded, approval-enforcing signed transport and leased delivery with retry cutoff in `apps/data_rooms/lib/Service/WebhookTransport.php`, `apps/data_rooms/lib/Db/OutboxMapper.php` and `apps/data_rooms/lib/BackgroundJobs/DeliverWebhook.php`. Register Activity, view and webhook routes in `apps/data_rooms/appinfo/routes.php`. Apply [data-model.md](data-model.md) fields `Outbox and delivery.Event ID`, `Outbox and delivery.sink`, `Outbox and delivery.configuration version`, `Outbox and delivery.state`, `Outbox and delivery.attempt count`, `Outbox and delivery.next attempt`, `Outbox and delivery.lease` and `Outbox and delivery.diagnostic class`.
- [ ] T048 [US6] Collect room-level aggregates and first-page browser-display timings in `apps/data_rooms/lib/Service/RoomReporting.php`, `apps/data_rooms/lib/Controller/ViewingController.php` and `apps/data_rooms/src/guest/DocumentViewer.vue`. Apply [data-model.md](data-model.md) fields `Reporting.Room creation`, `Reporting.participant counts`, `Reporting.first-page latency samples or histogram` and `Reporting.configured-webhook count`.

## Phase 9 · Polish and cross-cutting validation

- [ ] T049 [P] Verify event attribution and all administrative audit cases across stories in `apps/data_rooms/tests/Integration/AdminAuditTest.php`, including instance settings changes and successful mutation boundaries.
- [ ] T050 [P] Run SQLite, PostgreSQL and Vitest suites and `build/autoloaderchecker.sh` using `specs/001-add-data-rooms/quickstart.md`.
- [ ] T051 Run live Playwright and manual validation using `specs/001-add-data-rooms/quickstart.md`. Record isolation at default limits, event and CRM completeness, cold and warm first-page latency and test conditions, and design-partner results for draft creation and bidder lead tasks.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → US6 → final validation`  
`US3 → US5 → final validation`

US2 uses fixture admission until US3 connects real sessions. US4 adds the binary and export endpoints used for final US2 isolation verification. US6 consumes events already produced in US1, US3 and US4. US5 and US6 can proceed independently after their prerequisites if edits to the shared route registry are coordinated.

### Parallel examples

- **US1** · T008 room contracts and T009 Files journey.
- **US2** · T016 isolation contracts and T017 grant editor tests.
- **US3** · T022 admission contracts and T023 browser and form tests.
- **US4** · T029 document contracts and T030 viewer and browser tests.
- **US5** · T037 bidder team contracts and T038 roster UI tests.
- **US6** · T041 activity contracts, T042 webhook contracts and T043 UI journeys.

Within each story, write the tests first, then complete persistence and services before HTTP and UI wiring. Run each story's independent test at its checkpoint.

## Implementation strategy

1. Complete Setup, Foundation and US1 for an internal MVP demo of folder-backed room management.
2. Complete US2 through US4 for the first visitor-ready increment. Rerun deadline and isolation scenarios through the browser and the binary and export routes.
3. Add bidder self-service and Activity/CRM delivery, then complete the cross-cutting checks.

The plan recommends discussing the cross-subsystem design with maintainers before implementation and delivering focused changes. The project constitution contains template placeholders. Repository contribution and test requirements apply.
