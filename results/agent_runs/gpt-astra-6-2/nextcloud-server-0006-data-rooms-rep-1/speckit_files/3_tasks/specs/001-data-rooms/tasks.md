---
description: "Implementation tasks for Data Rooms"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Data Rooms

Use [the specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [routes](contracts/interfaces.md) and [acceptance guide](quickstart.md). Paths beginning with `lib/`, `src/`, `appinfo/` or `tests/unit/` below are relative to `apps/data_rooms/`. Other paths are repository-relative. Within each slice write failing behavioral tests first, cover new PHP logic and role-dependent Vue controls, translate UI strings and include SPDX headers. Discuss the delivery boundaries with maintainers before implementation.

## Phase 1 — Setup

Register the optional bundled app and its assets.

- [ ] T001 Register data_rooms for Nextcloud 36 in shippedApps only and bootstrap AppFramework in `appinfo/info.xml`, `lib/AppInfo/Application.php`, `core/shipped.json`.
- [ ] T002 Register the Vue 3/TypeScript entry point using the Files build convention in `vite.config.ts`, `src/main.ts`.

## Phase 2 — Foundation

Establish portable storage, request authority and visitor identity. The shared identity work lets US1 verify real bidder homes before the document viewer ships.

- [ ] T003 [P] Cover mount aliases, overlapping roots under concurrent creation, moved nodes, loss of source permissions and unsupported sharing providers in `tests/unit/Service/AuthorityTest.php`.
- [ ] T004 [P] Cover invited/unknown acknowledgements, code expiry, races on consumption, persistent lockout, session expiry, closure epochs and stale or repeated consent in `tests/unit/Service/AdmissionTest.php`.
- [ ] T005 Create portable tables and scoped indexes for the entities in data-model.md using short names, UTC instants, composite uniqueness and same-room references in `lib/Migration/Version1000Date20261224000000.php`.
- [ ] T006 Resolve canonical storage ancestry through the acting mount and recheck owner disclosure policy or internal effective Files rights on every requested node in `lib/Service/SourceAuthority.php`.
- [ ] T007 Implement atomic challenge replacement, verification, failure tracking and room-bound cookie issuance using research.md timings and cookie flags in `lib/Service/AdmissionService.php`. Implement [data-model.md](data-model.md) fields `Challenge and session.participant`, `Challenge and session.verifier`, `Challenge and session.expiry`, `Challenge and session.consumed status`, `Challenge and session.failure count`, `Challenge and session.lock-until`, `Challenge and session.token digest`, `Challenge and session.participation`, `Challenge and session.issue`, `Challenge and session.room epoch`.
- [ ] T008 Publish immutable revisions and atomically record current-version acceptance plus its durable event in `lib/Service/ConsentService.php`. Implement [data-model.md](data-model.md) fields `NDA revision.room`, `NDA revision.version`, `NDA revision.text`, `NDA revision.publisher`, `NDA revision.published time`.
- [ ] T009 Distinguish join, consent, content and management gates. Check current lifecycle, membership, source rights, grants and consent before metadata or bytes, enforce mutation CSRF and contract errors in `lib/Service/RoomGuard.php`. Implement [data-model.md](data-model.md) fields `Acceptance.participant`, `Acceptance.email snapshot`, `Acceptance.NDA revision`, `Acceptance.time`.

## Phase 3 — US1 Open a deal folder to selected bidders (P1)

**Independent test.** Create rooms on owned, shared and team folders, preview two differing grants, then open and compare each invited visitor’s home and search. Check a saved link at closure and after reopening.

- [ ] T010 [P] [US1] Exercise settings, lifecycle, transfer, groups, grants, roster creation, join/verify/consent and projected routes against contracts/interfaces.md including denial and conflict responses in `tests/unit/Controller/RoomContractTest.php`.
- [ ] T011 [P] [US1] Compare Draft preview with both visitor homes, deep paths, search and embeds, check public links and native clients preserve existing rights, and exercise close/reopen/delete in `tests/playwright/e2e/data-rooms-disclosure.spec.ts`.
- [ ] T012 [US1] Implement delegated Administration settings and GET/PUT validation including mandatory watermark tokens, defaults and lowered limits in `lib/Settings/Admin.php`, `lib/Controller/SettingsController.php`, `src/Settings.vue`. Implement [data-model.md](data-model.md) fields `Instance settings.Creator group IDs`, `Instance settings.default template`, `Instance settings.group/participant caps`, `Instance settings.sender display name`.
- [ ] T013 [US1] Serialize root checks and Draft creation, apply scheduled/manual transitions on requests and jobs with one closure event, retire before retryable app-only purge in `lib/Service/RoomService.php`, `lib/BackgroundJob/ReconcileRooms.php`. Implement [data-model.md](data-model.md) fields `Room.ID`, `Room.canonical storage and source node identity`, `Room.source sharing context`, `Room.owner UID`, `Room.name`, `Room.state`, `Room.schedule zone`, `Room.open/deadline instants`, `Room.NDA revision`, `Room.watermark template`, `Room.session epoch`, `Room.index revision`.
- [ ] T014 [US1] Manage roles and atomic eligible ownership transfer under lock while preserving scheduled instants and source rights in `lib/Service/DealTeamService.php`. Implement [data-model.md](data-model.md) fields `Internal member.room`, `Internal member.UID`, `Internal member.role`.
- [ ] T015 [US1] Serialize group creation against instance cap and revoke grants and memberships atomically on deletion in `lib/Service/GroupService.php`. Implement [data-model.md](data-model.md) fields `Bidder group.Room`, `Bidder group.group ID`, `Bidder group.name`.
- [ ] T016 [US1] Apply nearest explicit grant before pagination, counts, snippets and actions. Project deep entries using visible path components, resolving opaque IDs only within the room in `lib/Service/ProjectionService.php`. Implement [data-model.md](data-model.md) fields `Grant.group`, `Grant.folder node`, `Grant.level`.
- [ ] T017 [US1] Reserve places under a group lock, persist inviter attribution, designate the first lead and send room-named Join room mail after commit in `lib/Service/InvitationService.php`, `lib/BackgroundJob/SendInvitation.php`. Implement [data-model.md](data-model.md) fields `Participation.room`, `Participation.normalized email`, `Participation.original delivery address`, `Participation.group`, `Participation.lead/member`, `Participation.pending/active`, `Participation.inviter kind and ID`, `Participation.invitation time`.
- [ ] T018 [US1] Expose the contracted settings, room, roster invitation, grant, preview and visitor browsing operations. Wire throttled code requests to queued IMailer delivery and use shared verification and consent gates in `appinfo/routes.php`, `lib/Controller/RoomController.php`, `lib/Controller/VisitorController.php`.
- [ ] T019 [US1] Wire eligible Files creation, deal team, schedule with zone, NDA editing, groups, grants, invitations and preview. Implement join, verification, consent, projected visitor home/search, deadline and closed state in `src/filesAction.ts`, `src/RoomAdmin.vue`, `src/VisitorHome.vue`, `src/JoinRoom.vue`.
- [ ] T020 [US1] Register guarded room links across Files, Smart Picker, references and embeds. Keep unauthenticated unfurls empty and room cookies scoped away from native Files, DAV and public shares in `lib/AppInfo/Application.php`, `src/main.ts`.

## Phase 4 — US2 Sign in and read attributable documents (P1)

**Independent test.** Admit two invited addresses to one PDF. Compare stamped pixels, every downloaded page and consent history. Replace the NDA mid-session and verify both viewers require fresh acceptance.

- [ ] T021 [P] [US2] Cover page and download contracts, type-specific output, private caching, conversion failure, changed grants and consent before release in `tests/unit/Controller/DocumentControllerTest.php`.
- [ ] T022 [P] [US2] Exercise real invitation through consent, two identities, PDF/Office/image and unsupported files, all-page attribution, print suppression and first painted page timing in `tests/playwright/e2e/data-rooms-reader.spec.ts`.
- [ ] T023 [US2] Render bounded isolated Office-to-PDF, PDF pages and raster images into private app data. Deduplicate work, prepare page one on ingestion/change, atomically publish and invalidate obsolete output in `lib/Service/PageRenderer.php`, `lib/BackgroundJob/PreparePages.php`. Implement [data-model.md](data-model.md) fields `Derivative.Source identity`, `Derivative.content revision`, `Derivative.format`, `Derivative.page`, `Derivative.rendering profile`, `Derivative.state`, `Derivative.private app-data locator`.
- [ ] T024 [US2] Burn diagonal per-reader template into each delivered page, construct marked PDF/Office downloads, authorize original downloads for other types, and recheck policy before sending private/no-store responses in `lib/Service/DocumentDelivery.php`, `lib/Controller/DocumentController.php`, `appinfo/routes.php`.
- [ ] T025 [US2] Wire guarded page navigation and grant-specific downloads, unsupported cards, unavailable previews, disabled selection/printing and consent renewal. Capture first decoded page paint per opening in `src/DocumentViewer.vue`, `src/VisitorHome.vue`.

## Phase 5 — US3 Bring advisers into one bidder team (P2)

**Independent test.** In two groups, verify a lead can invite, promote, demote and remove within their group. Check the final lead, final place and immediate session revocation.

- [ ] T026 [P] [US3] Test team and admin participant contracts, member and cross-group denial, concurrent final-slot invites and final-lead invariants in `tests/unit/Controller/TeamControllerTest.php`.
- [ ] T027 [P] [US3] Exercise My team through delegation and removal, inspect admin inviter attribution and verify the removed visitor’s next access fails in `tests/playwright/e2e/data-rooms-team.spec.ts`.
- [ ] T028 [US3] Reuse the admin invitation flow, scope My team to session group, lock promote/demote/remove with invitations, enforce last-lead rule and revoke access atomically in `lib/Service/InvitationService.php`, `lib/Controller/TeamController.php`, `appinfo/routes.php`.
- [ ] T029 [US3] Expose lead-only management, read-only group roster and admin Participants controls with preserved inviter identity in `src/MyTeam.vue`, `src/RoomAdmin.vue`.

## Phase 6 — US4 Cite a document by number (P2)

**Independent test.** Export PDF and XLSX as editor and both bidders before and after a move and reorder. Compare shared numbers, omitted hidden path components and current metadata.

- [ ] T030 [P] [US4] Test reorder and both index formats against one revision, role restrictions, stale writes, moved-out files, common numbers and safe text cells in `tests/unit/Controller/IndexControllerTest.php`.
- [ ] T031 [P] [US4] Exercise content-event reconciliation, stable tie breaking and concurrent revision changes during projection in `tests/unit/Service/IndexServiceTest.php`.
- [ ] T032 [US4] Build global dotted numbers, preserve upload times, reconcile Files create/rename/move/delete events and invalidate descendants. Apply expected-revision reorder transactionally in `lib/Service/IndexService.php`, `lib/AppInfo/Application.php`. Implement [data-model.md](data-model.md) fields `Index item.Room`, `Index item.source node`, `Index item.parent`, `Index item.sibling rank`, `Index item.source revision`, `Index item.size`, `Index item.upload instant`.
- [ ] T033 [US4] Stream one authorized revision as escaped paginated PDF or XMLWriter/ZipArchive XLSX with explicit text cells, number, visible path, size and upload date. Clean temporary output in `lib/Service/IndexExport.php`, `lib/Controller/IndexController.php`, `appinfo/routes.php`.
- [ ] T034 [US4] Show global numbers and both header exports for each audience. Enable organization and reorder only for authorized editors/admins using their effective Files rights in `src/RoomAdmin.vue`, `src/VisitorHome.vue`, `lib/Service/ProjectionService.php`.

## Phase 7 — US5 Follow diligence in the room and CRM (P2)

**Independent test.** Sign in, accept, read two pages, download and close. Compare filtered CSV, report and Activity audience with five signed receiver events, a sample response and a retry.

- [ ] T035 [P] [US5] Exercise report/CSV, reading interval, instance metrics and configuration/sample contracts including audience, text handling and privacy in `tests/unit/Controller/ReportingTest.php`.
- [ ] T036 [P] [US5] Exercise all five payloads, signature over exact bytes, approved destinations, bounded responses, retry clock, lease recovery and destination changes in `tests/unit/Service/DeliveryTest.php`.
- [ ] T037 [US5] Record authoritative events and outbox intent in operation transactions. Wire sign-in, acceptance, document/page views, downloads and closure at their services; validate bounded, deduplicated reading heartbeats in `lib/Service/ActivityRecorder.php`, `lib/Controller/ReadingController.php`. Implement [data-model.md](data-model.md) fields `Activity.event ID`, `Activity.room ID`, `Activity.event kind`, `Activity.UTC time`, `Activity.actor`, `Activity.inviter/group/email snapshots`, `Activity.document ID and number at event time`, `Activity.page`, `Activity.reading interval/duration`, `Activity.correlation ID`.
- [ ] T038 [US5] Publish after commit to eligible internal Activity recipients, recheck source access on display and emit FR-017 audit operations at settings, room, group, grant, participant and webhook mutations in `lib/Activity/Provider.php`, `lib/Service/AuditService.php`, `lib/AppInfo/Application.php`.
- [ ] T039 [US5] Validate URL and resolved destination at connection time for sample and real sends including approved on-premises targets. Disable redirects, bound time/bytes, protect secrets and sign exact JSON; lease retries at 5/15/30 minutes in `lib/Service/WebhookService.php`, `lib/BackgroundJob/DeliverWebhook.php`. Implement [data-model.md](data-model.md) fields `Webhook and delivery.destination`, `Webhook and delivery.config revision`, `Webhook and delivery.protected optional secret`, `Webhook and delivery.event`, `Webhook and delivery.destination revision`, `Webhook and delivery.attempts`, `Webhook and delivery.next due`, `Webhook and delivery.claim lease`, `Webhook and delivery.result`.
- [ ] T040 [US5] Expose authorized paginated activity and matching CSV, webhook management/test and admin-only aggregate metrics. Preserve creation totals after deletion, report failed openings separately in `lib/Controller/ReportingController.php`, `appinfo/routes.php`. Implement [data-model.md](data-model.md) fields `Metrics.creations`, `Metrics.participation per room`, `Metrics.configured integrations`, `Metrics.first-visible-page latency`, `Metrics.document-open correlation ID`.
- [ ] T041 [US5] Wire report filters/export, integration configuration and plain-text sample results, visible-page intervals and correlated first-paint submissions, and instance-only metrics in `src/ActivityReport.vue`, `src/RoomAdmin.vue`, `src/DocumentViewer.vue`, `src/Settings.vue`.

## Phase 8 — Polish and cross-cutting validation

Complete the release checks across all five journeys.

- [ ] T042 Run the autoloader checker for PHP additions, asset build, SQLite/PostgreSQL suites, Vue and browser tests. Review permission checks and complete behavioral coverage for each slice using the commands in `build/autoloaderchecker.sh`, `specs/001-data-rooms/quickstart.md`.
- [ ] T043 Validate on live Nextcloud 36 with the contributor and four partners. Record server, identities by role, outcomes and timing for SC-001–006, including the first open and unprepared revision of a 300-page file with 40 readers; compare p95 with the two-second gate in `specs/001-data-rooms/quickstart.md`.

## Dependencies and parallel execution

Setup → foundation → US1. After US1, US2 and US3 can exercise their own fixtures. US4 uses the US2 conversion pipeline for PDF exports. US5 integrates US1 lifecycle and admission, US2 reading and US4 citations. Complete all five before the live release checks. Sequence edits to shared routes, bootstrap and Vue shells across branches.

| Story | Parallel work after prerequisites |
| --- | --- |
| US1 | Write the room contract suite and disclosure browser journey independently. |
| US2 | Write the delivery controller suite alongside the reader journey. |
| US3 | Write the roster contract suite alongside the delegation journey. |
| US4 | Test revision reconciliation alongside export and reorder contracts. |
| US5 | Test reporting contracts alongside the delivery worker. |

## Implementation strategy

Validate US1 first as the disclosure MVP with real invitation, consent and projected browsing. Add US2 before a bidder pilot requiring personally marked documents. Validate team management, exports and CRM reporting at their respective checkpoints, then run the complete partner exercise. Use the plan’s delivery boundaries for focused reviews.
