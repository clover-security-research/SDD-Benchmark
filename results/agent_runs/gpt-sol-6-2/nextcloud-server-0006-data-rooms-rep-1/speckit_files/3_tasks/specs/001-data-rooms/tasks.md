<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks for Data Rooms

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [room interfaces](contracts/room-interfaces.md), [Activity and webhook interfaces](contracts/activity-webhook.md), and [quickstart](quickstart.md).

Paths are repository-relative. Proposed app filenames make the design actionable. Field citations use the data model's record and field names. Write story tests first and verify they fail before implementing the covered behavior. Apply repository logic coverage requirements and the validation procedures in quickstart.md.

## Phase 1 — Setup

- [ ] T001 Register the disabled-by-default app and bootstrap in `core/shipped.json`, `apps/data_rooms/appinfo/info.xml`, and `apps/data_rooms/lib/AppInfo/Application.php`.
- [ ] T002 [P] Wire the Files, authenticated room management, and public visitor entry points in `vite.config.ts` and `apps/data_rooms/src/{files-init,room,visitor}.ts`, following Files Reminders for script loading.
- [ ] T003 [P] Establish PHPUnit and Vitest harnesses in `apps/data_rooms/tests/bootstrap.php` and `apps/data_rooms/src/test/setup.ts` using repository conventions.

## Phase 2 — Foundational prerequisites

- [ ] T004 [P] Cover settings delegation, defaults, canonical identity through aliases, and live source authority in `apps/data_rooms/tests/Unit/{InstanceSettings,SourceAuthority}Test.php`.
- [ ] T005 Implement FR-001 settings, delegated Administration UI and full-admin approval authorization boundary in `apps/data_rooms/lib/Settings/Administration.php`, `apps/data_rooms/lib/Controller/SettingsController.php`, and `apps/data_rooms/src/Settings.vue`. Apply data-model.md fields `Instance settings.Eligible groups`, `Instance settings.default watermark`, `Instance settings.group and participant defaults`, and `Instance settings.sender name`.
- [ ] T006 Implement authorized owned/shared/team resolution, stable backing identity beneath mount wrappers, ancestry and live external-sharing policy checks in `apps/data_rooms/lib/Service/SourceAuthority.php`. Reject providers that cannot establish authority or canonical identity. Apply data-model.md fields `Room.canonical source root` and `Room.authority principal and mount context`.

## Phase 3 — US1 Open a room from Files (P1)

**Goal** Create and administer a scheduled room backed by existing Files.  
**Independent test** Create from owned, shared and team folders, exercise visitor entry readiness using a seeded visitor policy fixture, check deadline enforcement with cron delayed, then transfer ownership and delete while preserving Files and ordinary public links.

- [ ] T007 [P] [US1] Test Files creation and room management contracts, alias overlap and concurrent root mutation, role/ownership transitions, deletion and generation-safe lifecycle with controlled clocks in `apps/data_rooms/tests/Integration/RoomManagementTest.php`.
- [ ] T008 [P] [US1] Test the folder action, draft form and schedule/ownership controls in `apps/data_rooms/src/RoomManagement.test.ts`.
- [ ] T009 [US1] Implement portable room, membership and NDA version persistence in `apps/data_rooms/lib/Migration/Version3600Date20261209000000.php` and `apps/data_rooms/lib/Db/{Room,RoomMapper,DealTeamMembership,DealTeamMembershipMapper,NdaVersion,NdaVersionMapper}.php`. Apply data-model.md fields `Room.ID`, `Room.public route key`, `Room.canonical source root`, `Room.authority principal and mount context`, `Room.owner UID`, `Room.name`, `Room.timezone`, `Room.opening/deadline`, `Room.lifecycle`, `Room.open generation`, `Room.current NDA version`, `Room.watermark template`, `Room.group limit`, `Deal-team membership.Room`, `Deal-team membership.account UID`, `Deal-team membership.admin/editor/viewer role`, `NDA version and acceptance.Room/version`, `NDA version and acceptance.immutable terms`, and `NDA version and acceptance.published instant`.
- [ ] T010 [US1] Implement eligible draft creation, serialized overlap checks on creation/rebind, live overlap suspension after moves, atomic ownership transfer and role checks in `apps/data_rooms/lib/Service/RoomManagement.php`. Preserve source permissions on internal file operations and source contents on deletion. Provide transactional lifecycle and deletion integration points for later phases.
- [ ] T011 [US1] Implement request-time scheduled readiness/deadline checks and generation-checked manual and scheduled transitions in `apps/data_rooms/lib/Service/RoomLifecycle.php` and `apps/data_rooms/lib/BackgroundJob/RoomScheduleJob.php`. Require valid NDA and authority before opening, advance generation when reopening and complete overdue bookkeeping within the quickstart cron window.
- [ ] T012 [US1] Expose Files eligibility, draft creation, management, role, NDA publication, lifecycle, transfer, rebind and deletion interfaces in `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/lib/Controller/RoomController.php` with Nextcloud authentication and request-token enforcement.
- [ ] T013 [US1] Register the authenticated Files action and deliver draft and management flows in `apps/data_rooms/lib/AppInfo/Application.php`, `apps/data_rooms/src/files-init.ts`, `apps/data_rooms/src/RoomManagement.vue`, and `apps/data_rooms/templates/room.php`.

## Phase 4 — US2 Give each bidder access to the right documents (P1)

**Goal** Manage groups and grants and admit invited visitors to the matching projection.  
**Independent test** Use two groups, an inherited grant with a child override, and an independently granted nested folder. Compare preview with visitor tree and search, exercise code and NDA transitions, and verify direct metadata access follows the same scope. US3 exercises that scope on rendered content and exports.

- [ ] T014 [P] [US2] Test group/grant, preview, tree, search and direct metadata contracts, scope/error semantics, source changes and revocation through request entry points in `apps/data_rooms/tests/Integration/RoomScopeTest.php`.
- [ ] T015 [P] [US2] Test code, session, NDA and home contracts, non-enumeration, timed limits, one-time consumption, reopening, revocation and stale acceptance in `apps/data_rooms/tests/Integration/VisitorAccessTest.php`.
- [ ] T016 [US2] Implement portable bidder, auth and acceptance records in `apps/data_rooms/lib/Migration/Version3600Date20261209000001.php` and the corresponding entities and mappers under `apps/data_rooms/lib/Db/`. Apply data-model.md fields `Bidder group.Room`, `Bidder group.ID`, `Bidder group.name`, `Bidder group.participant limit`, `Folder grant.Group`, `Folder grant.canonical folder identity`, `Folder grant.View/Download`, `Participant.Room`, `Participant.group`, `Participant.canonical email`, `Participant.delivery email`, `Participant.lead/member`, `Participant.invited timestamp and inviter actor`, `Challenge and verification limits.Room and normalized address key`, `Challenge and verification limits.digest of current code`, `Challenge and verification limits.expiry`, `Challenge and verification limits.consumption`, `Challenge and verification limits.attempts`, `Challenge and verification limits.pause timestamp`, `Visitor session.Token digest`, `Visitor session.room`, `Visitor session.participant`, `Visitor session.open generation`, `Visitor session.issued time`, `Visitor session.expiry`, `Visitor session.revocation`, `NDA version and acceptance.participant/version`, `NDA version and acceptance.email`, and `NDA version and acceptance.accepted instant`, and `Challenge and verification limits.attempts and pause timestamp`, and `NDA version and acceptance.email and accepted instant`.
- [ ] T017 [US2] Implement admin-managed groups, folder grants, invitations, participant list and role/removal operations with capacity locking, first/last lead invariants and inviter attribution in `apps/data_rooms/lib/Service/{BidderGroups,Participants,InvitationMailer}.php`.
- [ ] T018 [US2] Implement room-scoped challenge verification, brute-force protection, transactional session issuance, current NDA acceptance, and credential invalidation on closure, group/participant removal and room deletion in `apps/data_rooms/lib/Service/{VisitorAuthentication,VisitorPolicy,NdaAcceptance}.php` and `apps/data_rooms/lib/Service/RoomLifecycle.php`.
- [ ] T019 [US2] Implement shared live grant resolution, navigation-only ancestors, opaque entry resolution, and pre-pagination projection in `apps/data_rooms/lib/Service/RoomScope.php`. Reuse that projection for group preview without visitor sessions or visitor events.
- [ ] T020 [US2] Expose group, grant, preview, join, verify, NDA, home, tree, search and document metadata routes in `apps/data_rooms/appinfo/routes.php` and `apps/data_rooms/lib/Controller/{Group,Join,Visitor}Controller.php`. Apply secure room-scoped cookies, session-bound mutation tokens, contract errors and private response caching rules.
- [ ] T021 [US2] Deliver the group management and preview experience and standalone visitor flow in `apps/data_rooms/src/{GroupManagement,VisitorHome,JoinRoom}.vue` and `apps/data_rooms/templates/visitor.php`. Cover scope parity, generic acknowledgment and NDA/closure state prompts in `apps/data_rooms/src/VisitorFlow.test.ts`.

## Phase 5 — US3 Read, download and cite documents (P1)

**Goal** Deliver recipient-attributed pages and downloads and stable, audience-filtered document citations.  
**Independent test** Compare the same page across two visitors, inspect an Office download and compare PDF/XLSX indexes across audiences before and after reordering.

- [ ] T022 [P] [US3] Test viewer, page and download contracts, recipient isolation, formatting, failure fallback, revision and policy rechecks in `apps/data_rooms/tests/Integration/RoomDocumentsTest.php`.
- [ ] T023 [P] [US3] Test canonical numbering, concurrent reorder revisions, source moves, path-only rows, audience filtering and PDF/XLSX fidelity in `apps/data_rooms/tests/Integration/RoomIndexTest.php`.
- [ ] T024 [US3] Implement portable ordering persistence and live reconciliation in `apps/data_rooms/lib/Migration/Version3600Date20261209000002.php`, `apps/data_rooms/lib/Db/{IndexEntry,IndexEntryMapper}.php` and `apps/data_rooms/lib/Service/RoomIndex.php`. Apply data-model.md fields `Index entry.Room`, `Index entry.node identity`, `Index entry.parent`, `Index entry.sibling position`, `Index entry.revision`, and `Index entry.derived canonical number`. Use Files metadata and derive numbering before audience projection, and `Index entry.revision and derived canonical number`.
- [ ] T025 [P] [US3] Implement on-demand PDF, Office and image rendering with capability checks, isolated conversion, bounded processing and private intermediate storage in `apps/data_rooms/lib/Service/{PageRenderer,RenderCache}.php` and cleanup in `apps/data_rooms/lib/BackgroundJob/RenderCleanupJob.php`.
- [ ] T026 [US3] Implement server-baked attribution, configurable templates, personalized PDF generation and permitted original streaming in `apps/data_rooms/lib/Service/{Watermark,RoomDownload}.php`. Recheck current policy and source revision before release, and return the contract's file-card state on unsupported or failed conversion.
- [ ] T027 [US3] Implement paginated PDF and typed-cell XLSX exports from the canonical index projection in `apps/data_rooms/lib/Service/IndexExport.php`.
- [ ] T028 [US3] Wire protected document pages and downloads, watermark configuration, internal reorder and both index audiences in `apps/data_rooms/lib/Controller/{Document,Index,Room}Controller.php` and `apps/data_rooms/appinfo/routes.php`. Guard reorder with role, file permissions and sibling revision. Apply policy and source revision checks before releasing exports.
- [ ] T029 [US3] Add viewer, file card, index header controls and editor reorder interface in `apps/data_rooms/src/{RoomViewer,RoomIndex}.vue`, including viewer text-selection and print restrictions. Test capability, permitted actions and stale-reorder feedback in `apps/data_rooms/src/RoomDocuments.test.ts`.

## Phase 6 — US4 Manage a bidder team (P2)

**Goal** Let leads administer their own group's members with the shared invitation workflow.  
**Independent test** Invite, promote, demote and remove in a seeded group, then verify inviter attribution, immediate revocation, concurrent limit handling, last-lead protection and cross-group denial.

- [ ] T030 [P] [US4] Test My team contracts and authorization, capacity races, promotion/demotion and revocation in `apps/data_rooms/tests/Integration/BidderTeamTest.php`.
- [ ] T031 [P] [US4] Test My team controls, conflict feedback and lead/member visibility in `apps/data_rooms/src/MyTeam.test.ts`.
- [ ] T032 [US4] Expose session-derived My team listing and mutations in `apps/data_rooms/lib/Controller/TeamController.php` and `apps/data_rooms/appinfo/routes.php`, reusing admin participant invariants and invitation mail in `apps/data_rooms/lib/Service/Participants.php`. Keep inviter attribution available to room admins.
- [ ] T033 [US4] Integrate My team in `apps/data_rooms/src/{MyTeam,VisitorHome}.vue`, including lead-only access and role/capacity error handling.

## Phase 7 — US5 Follow activity in Nextcloud and the deal CRM (P2)

**Goal** Deliver authorized activity review, administrative audit and asynchronous CRM delivery.  
**Independent test** Generate visitor events and closure, compare filtered Activity and CSV, verify role revocation and audit attribution, then inspect test/live delivery and retries at an approved receiver.

- [ ] T034 [P] [US5] Test Activity, CSV and presence contracts, snapshot attribution, authorized bridge resolution, audit and aggregate metrics in `apps/data_rooms/tests/Integration/RoomActivityTest.php`.
- [ ] T035 [P] [US5] Test approval/configuration and webhook contracts, signing, leasing, retry bounds, cancellation and response handling in `apps/data_rooms/tests/Integration/RoomWebhookTest.php`.
- [ ] T036 [US5] Implement portable event, destination, config and delivery persistence in `apps/data_rooms/lib/Migration/Version3600Date20261209000003.php` and corresponding entities and mappers in `apps/data_rooms/lib/Db/`. Apply data-model.md fields `Activity event.Event ID`, `Activity event.type`, `Activity event.occurred time`, `Activity event.room`, `Activity event.actor`, `Activity event.group and document snapshots`, `Activity event.page number`, `Activity event.optional active duration`, `Approved destination and room webhook.Instance-approved destination ID`, `Approved destination and room webhook.canonical HTTP(S) URL`, `Approved destination and room webhook.approval state/version`, `Approved destination and room webhook.one config per room`, `Approved destination and room webhook.selected destination`, `Approved destination and room webhook.encrypted secret`, `Approved destination and room webhook.config generation`, `Delivery.Event ID`, `Delivery.webhook generation`, `Delivery.delivery state`, `Delivery.attempt count`, `Delivery.next attempt`, `Delivery.lease expiry`, and `Delivery.result metadata`, and `Activity event.page number and optional active duration`.
- [ ] T037 [US5] Record sign-in, NDA, successful view/download and generation-checked closure with the transactional outbox in `apps/data_rooms/lib/Service/{RoomEvents,VisitorAuthentication,NdaAcceptance,RoomLifecycle}.php` and `apps/data_rooms/lib/Controller/DocumentController.php`. Add bounded, deduplicated, session-bound presence and remove room history/outbox on deletion.
- [ ] T038 [US5] Implement membership-gated filtered Activity, stable pagination, CSV formula-safe export and opaque Nextcloud Activity entries with current membership resolution in `apps/data_rooms/lib/Controller/ActivityController.php`, `apps/data_rooms/lib/Activity/Provider.php` and `apps/data_rooms/lib/Service/ActivityExport.php`.
- [ ] T039 [US5] Implement destination approval, per-room configuration and test delivery in `apps/data_rooms/lib/Controller/{Settings,Webhook}Controller.php` and `apps/data_rooms/lib/Service/WebhookConfiguration.php`. Enforce admin boundaries and secret retain/clear semantics.
- [ ] T040 [US5] Implement shared test/live HTTP transport and durable retry processing in `apps/data_rooms/lib/Service/WebhookTransport.php` and `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php`. Use current approval and outbound policy per attempt, disable redirects, sign exact bytes and preserve body and ID across retries. Apply the contract's result, excerpt and cancellation rules.
- [ ] T041 [US5] Integrate FR-022 mutation auditing and authorized aggregate reporting in `apps/data_rooms/lib/Service/{RoomAudit,RoomMetrics}.php` and `apps/data_rooms/lib/AppInfo/Application.php`, including first-page latency and no visitor addresses in metrics.
- [ ] T042 [US5] Wire Activity, presence, webhook and destination routes in `apps/data_rooms/appinfo/routes.php` and their UI in `apps/data_rooms/src/{RoomActivity,RoomWebhook,RoomViewer,Settings}.vue`. Test current-role actions, active-time reporting and rendering response excerpts as plain text in `apps/data_rooms/src/ActivityWebhook.test.ts`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T043 Run SQLite and PostgreSQL app tests, frontend tests and the PHP autoloader checker using `specs/001-data-rooms/quickstart.md`, `autotest.sh` and `build/autoloaderchecker.sh`.
- [ ] T044 Run the live Nextcloud 36 HTTPS scenarios and measure SC-001 through SC-007 using `specs/001-data-rooms/quickstart.md`, including separate cold and repeat first-page p95, default capacity, and approved on-premises CRM delivery. Record observed results and any environment gaps in `specs/001-data-rooms/quickstart.md`.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US5 → validation. US4 depends on US2 and joins US5 before final validation. Serialize edits to shared routes and UI files. Test tasks in separate files can start against the contracts ahead of their implementation. Implement persistence before dependent services, services before routes, and routes before interactive validation.

| Story | Parallel example |
|---|---|
| US1 | T007 management contract tests and T008 UI tests |
| US2 | T014 scope tests and T015 identity tests |
| US3 | T022 document tests and T023 index tests. After tests, T024 index persistence and T025 renderer can proceed together. |
| US4 | T030 team contract tests and T031 UI tests |
| US5 | T034 Activity/presence tests and T035 webhook tests |

## Implementation strategy

Use US1 as the first internal demo. Seed visitor state for lifecycle checks, then complete US2 for real bidder sign-in and US3 for the first end-to-end bidder release. Add US4 team delegation and US5 activity and CRM integration as increments, then run cross-story validation. The other P1 stories are part of the bidder MVP because an internal draft alone cannot serve documents to bidders. Keep delivery within FR-023 and the beta and freeze dates in plan.md.
