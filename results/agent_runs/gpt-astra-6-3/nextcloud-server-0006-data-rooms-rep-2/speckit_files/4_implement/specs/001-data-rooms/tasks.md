<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks: Data Rooms

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [HTTP](contracts/http.md), [events](contracts/events.md) and [validation](quickstart.md).

## Format and paths

Paths start at repository root. [P] marks independent work within a ready batch. Use the model table's record names as citation prefixes, including combined records. Field names follow its prose. Apply the cited row's relationships and transition rules together. Cover changed logic with behavioral unit tests alongside implementation. Use the integration scenarios below as acceptance gates.

## Phase 1: Setup

- [X] T001 [P] Register data_rooms as optional and disabled with Nextcloud 36 metadata in `apps/data_rooms/appinfo/info.xml` and standard instance-admin enablement in `core/shipped.json`
- [X] T002 [P] Define separate localized Vue entry points for Files, dashboard, public shell and settings in `vite.config.ts`
- [X] T003 Bootstrap constructor-injected app services and listener registration without exposing routes before policy is ready in `apps/data_rooms/lib/AppInfo/Application.php`
- [ ] T004 Prepare isolated account, alias, shared and team mounts, controllable time, captured mail and independent database connections in `apps/data_rooms/tests/Integration/RoomFixture.php`

## Phase 2: Foundational prerequisites

Block every story until scoped persistence, policy and evidence are available.

- [ ] T005 [P] Specify cross-room denial, rollback of evidence, stale updates and restricted source capabilities on both databases in `apps/data_rooms/tests/Integration/ScopeTest.php`
- [X] T006 [P] Read IAppConfig, enforce creator eligibility and validate snapshots per [data-model.md](data-model.md) `Defaults.Creator group IDs`, `Defaults.watermark template`, `Defaults.seat cap`, `Defaults.group cap`, `Defaults.sender display name` in `apps/data_rooms/lib/Service/Defaults.php`
- [X] T007 Seed the registry lock and create portable indexed dr_ lifecycle and evidence tables for [data-model.md](data-model.md) `Room.ID`, `Room.unique link digest`, `Room.unique source storage/file pair`, `Room.mount binding`, `Room.owner UID`, `Room.name`, `Room.watermark`, `Room.group cap`, `Room.state`, `Room.openAt`, `Room.deadline`, `Room.zone`, `Room.NDA revision`, `Room.access epoch`, `Room.index revision`, `Room.row version` and [data-model.md](data-model.md) `Deal role.room`, `Deal role.UID`, `Deal role.role` and [data-model.md](data-model.md) `NDA.room`, `NDA.revision`, `NDA.text`, `NDA.author`, `NDA.publishedAt` in `apps/data_rooms/lib/Migration/Version1000Date20261225000100.php`
- [X] T008 Scope opaque IDs and child queries to room, serialize versioned writes in model lock order and retry conflicts in `apps/data_rooms/lib/Db/RoomRepository.php`
- [X] T009 Resolve selected IRootFolder mount and underlying shared cache ancestry, recheck binding and Files rights on reads and moves, suspend missing, ambiguous or overlapping roots in `apps/data_rooms/lib/Service/SourceResolver.php`
- [X] T010 Separate account and visitor authority, deny by default and intersect live role capabilities with source restrictions before each action in `apps/data_rooms/lib/Service/Policy.php`
- [X] T011 Persist and index [data-model.md](data-model.md) `Event and audit.ID`, `Event and audit.room ID`, `Event and audit.UTC time`, `Event and audit.type`, `Event and audit.actor kind/ID`, `Event and audit.subject`, `Event and audit.inviter`, `Event and audit.group`, `Event and audit.email`, `Event and audit.document ID`, `Event and audit.citation`, `Event and audit.page`, `Event and audit.visit ID`, `Event and audit.duration` transactionally using the foundation migration, emit CriticalActionPerformedEvent per contracts/events.md and retain audit independently in `apps/data_rooms/lib/Service/Evidence.php`
- [X] T012 Establish attribute routes with request tokens, no-store responses, scoped error mapping and account-only room listing per contracts/http.md in `apps/data_rooms/lib/Controller/RoomController.php`

## Phase 3: User Story 1 - Open a deal folder for review (P1, MVP)

**Goal** Let a creator hand a working Draft to counsel and control its review window.

**Independent test** Time creation on each mount type (SC-001), transfer and remove the creator, advance a fake clock through opening and closure with seeded credentials, reopen and delete while checking independent shares.

### Tests

- [ ] T013 [P] [US1] Exercise competing alias and nested creates, role denials, transfer failures, DST ambiguity, missed schedules, epoch invalidation and deletion in `apps/data_rooms/tests/Integration/LifecycleTest.php`
- [ ] T014 [P] [US1] Check action eligibility, Draft inputs, handoff controls and closed state in `apps/data_rooms/src/components/RoomSetup.spec.ts`

### Implementation

- [X] T015 [US1] Create Draft in place under registry lock with bidirectional ancestry checks, defaults, link and owner admin, edit settings and publish immutable NDA revisions with audit in `apps/data_rooms/lib/Service/RoomService.php`
- [X] T016 [US1] Manage deal roles, guard owner removal and atomically transfer to independently readable admin binding preserving deadline instant in `apps/data_rooms/lib/Service/RoleService.php`
- [X] T017 [US1] Validate opening prerequisites, owner-zone inputs and schedule, transition once on requests and via `apps/data_rooms/lib/BackgroundJob/TransitionRooms.php` including missed deadlines, manual closure, fresh reopen and attributed evidence in `apps/data_rooms/lib/Service/Lifecycle.php`
- [X] T018 [US1] Revoke link and epoch and cascade room-owned state transactionally, preserve retained evidence, source and shares, provide cleanup hooks for later tables in `apps/data_rooms/lib/Service/Deletion.php`
- [X] T019 [US1] Wire create, patch, delete, role and lifecycle routes to policy and services, expose authorized Draft source listing and closed status in `apps/data_rooms/lib/Controller/RoomController.php`
- [X] T020 [US1] Register authenticated folder action through `apps/data_rooms/src/files.ts` with eligibility and mount context, exclude public shares, picker and widgets in `apps/data_rooms/lib/Listener/LoadFiles.php`
- [X] T021 [US1] Build Turn into data room form and link result with validation and localized conflict handling in `apps/data_rooms/src/components/RoomSetup.vue`
- [X] T022 [US1] Connect `apps/data_rooms/src/dashboard.ts` and `apps/data_rooms/templates/dashboard.php` to account listing, Draft contents, role assignment, transfer, settings, scheduling, closure, reopen and deletion in `apps/data_rooms/src/views/Dashboard.vue`

## Phase 4: User Story 2 - Review only the permitted documents (P1)

**Goal** Give each invited reader a private, attributable view of the same source.

**Independent test** Compare Draft previews and verified visits for three groups against a grant matrix across every route and export. Check shared numbers, every stamp, active closure and first-page latency (SC-002–004).

### Tests

- [ ] T023 [P] [US2] Cover uniform responses and mail, code races, throttles across reissues, expiry boundaries, revised NDA, returning sessions, removal and reopening in `apps/data_rooms/tests/Integration/EntryTest.php`
- [ ] T024 [P] [US2] Compare grants across direct, embedded, preview, search and both index formats after reorder, missed moves, replacement and grant loss in `apps/data_rooms/tests/Integration/ProjectionTest.php`
- [ ] T025 [P] [US2] Check page identity and version, range authorization, original bytes where permitted, conversion failure and revocation during rendering in `apps/data_rooms/tests/Integration/DeliveryTest.php`
- [ ] T026 [P] [US2] Exercise entry gates, hidden controls, focus revalidation, deadline clearing, card and print behavior in `apps/data_rooms/src/components/Reader.spec.ts`

### Implementation

- [X] T027 [US2] Add scoped disclosure tables, indexes and cleanup bindings for the records in this phase in `apps/data_rooms/lib/Migration/Version1000Date20261225000200.php`
- [X] T028 [US2] Implement capped group CRUD, grant overrides, deletion revocation and audit per [data-model.md](data-model.md) `Group and grant.Group ID`, `Group and grant.room`, `Group and grant.normalized name`, `Group and grant.seat cap`, `Group and grant.group`, `Group and grant.folder ID`, `Group and grant.grant` in `apps/data_rooms/lib/Service/GroupService.php`
- [X] T029 [US2] Serialize admin invitations, enforce capacity and lead rules, audit and revoke credentials on removal per [data-model.md](data-model.md) `Participant.ID`, `Participant.room`, `Participant.group`, `Participant.email`, `Participant.normalized email`, `Participant.inviter kind/ID`, `Participant.attribution snapshot`, `Participant.invitedAt`, `Participant.pending/verified`, `Participant.lead/member` in `apps/data_rooms/lib/Service/ParticipantService.php`
- [X] T030 [US2] Send one localized IMailer invitation with room name and Join room for either inviter after successful commit in `apps/data_rooms/lib/Service/InvitationMailer.php`
- [X] T031 [US2] Implement atomic issue, replacement, verification and pause handling per [data-model.md](data-model.md) `Challenge and throttle.Participant`, `Challenge and throttle.room epoch`, `Challenge and throttle.keyed digest`, `Challenge and throttle.expiry`, `Challenge and throttle.consumedAt`, `Challenge and throttle.room/address counter`, `Challenge and throttle.failures`, `Challenge and throttle.pause` with eligibility recheck and configured sender in `apps/data_rooms/lib/BackgroundJob/SendCode.php` in `apps/data_rooms/lib/Service/ChallengeService.php`
- [X] T032 [US2] Bind verification and acceptance evidence to [data-model.md](data-model.md) `Session and acceptance.Random token digest`, `Session and acceptance.participant`, `Session and acceptance.room`, `Session and acceptance.epoch`, `Session and acceptance.verifiedAt`, `Session and acceptance.absolute expiry`, `Session and acceptance.NDA revision`, `Session and acceptance.email`, `Session and acceptance.acceptedAt` and enforce current state, membership and NDA in `apps/data_rooms/lib/Service/Policy.php` in `apps/data_rooms/lib/Service/VisitorSession.php`
- [X] T033 [US2] Reconcile live nodes before reads, preserve sibling order, recursively renumber, invalidate moved-out grants and publish consistent revisions per [data-model.md](data-model.md) `Entry.room`, `Entry.source node`, `Entry.parent ID`, `Entry.sibling rank`, `Entry.type`, `Entry.name`, `Entry.size`, `Entry.upload instant`, `Entry.etag`, `Entry.citation`, `Entry.revision` in `apps/data_rooms/lib/Service/IndexService.php`
- [X] T034 [US2] Register Files change handling for root revalidation, subtree reconciliation, derivative invalidation and preconversion in `apps/data_rooms/lib/Listener/SourceChanged.php`
- [X] T035 [US2] Resolve nearest grants, promote visible roots, remove hidden segments before filtering or counting and share citations across deal, group preview and visitor views in `apps/data_rooms/lib/Service/Projection.php`
- [ ] T036 [US2] Implement isolated network-disabled LibreOffice and restricted Imagick worker in `apps/data_rooms/bin/render.php` with bounded resources, private IAppData cache, coalescing, first-page priority and cleanup per [data-model.md](data-model.md) `Derivative.Room`, `Derivative.source ID`, `Derivative.etag`, `Derivative.converter revision`, `Derivative.page`, `Derivative.state`, `Derivative.private object key` in `apps/data_rooms/lib/Service/Renderer.php`
- [X] T037 [US2] Bind views to version and principal, stamp each visitor page diagonally, assemble personalized PDFs, handle cards and authorized originals, fail closed on conversion errors and recheck rights before bytes and read evidence in `apps/data_rooms/lib/Service/Documents.php`
- [X] T038 [US2] Render permitted document rows including View with citation, safe path, size and upload date via typed ODS to PDF and inline-string XLSX, revalidate revision before release in `apps/data_rooms/lib/Service/IndexExport.php`
- [X] T039 [US2] Expose admin group, grant, invitation, removal and activity-free preview routes with scoped conflicts in `apps/data_rooms/lib/Controller/GroupController.php`
- [X] T040 [US2] Implement account and separate `apps/data_rooms/lib/Controller/VisitorContentController.php` home, search, index, views, pages and download routes including ranges, guard account rename, move and reorder with revision and write checks in `apps/data_rooms/lib/Controller/ContentController.php`
- [X] T041 [US2] Serve neutral `apps/data_rooms/templates/public.php` for links and references, throttle codes and verify, return uniform inbox acknowledgement, secure cookie, NDA and live status per HTTP contract in `apps/data_rooms/lib/Controller/EntryController.php`
- [X] T042 [US2] Connect dashboard group, grant, invite, removal, watermark and preview controls with stale-safe editor/admin organization actions in `apps/data_rooms/src/components/Access.vue`
- [X] T043 [US2] Wire `apps/data_rooms/src/public.ts` to inbox, verification and NDA gates, poll status, revalidate on focus and clear content at expiry, revocation or Room closed in `apps/data_rooms/src/views/Visit.vue`
- [X] T044 [US2] Share permitted tree, deadline zone, search, numbered index and header exports between dashboard and visits, display page images or cards with selection and print suppressed, authorized downloads and unavailable state in `apps/data_rooms/src/components/Reader.vue`

## Phase 5: User Story 3 - Bring advisers into the bidder team (P2)

**Goal** Delegate membership management without exposing other bidders.

**Independent test** With two leads in separate groups, complete SC-005, race the final seat and verify demotion preserves reading while removal ends all access.

### Tests

- [X] T045 [P] [US3] Race both inviter paths for pending seats and normalized addresses, check concealed conflicts, last lead, re-invitation and immediate role loss in `apps/data_rooms/tests/Integration/TeamTest.php`
- [X] T046 [P] [US3] Check lead-only controls, admin inviter attribution and refreshed membership after changes in `apps/data_rooms/src/components/Team.spec.ts`

### Implementation

- [X] T047 [US3] Extend shared mutations to promotion and demotion, derive lead scope from live session, guard populated groups and preserve inviter history in `apps/data_rooms/lib/Service/ParticipantService.php`
- [X] T048 [US3] Complete account Participants and group routes and visitor My team CRUD in `apps/data_rooms/lib/Controller/VisitorTeamController.php` with generic unavailable-address acknowledgement in `apps/data_rooms/lib/Controller/TeamController.php`
- [X] T049 [US3] Integrate shared list, invitation, role and removal controls into Participants and My team with account-only inviter details in `apps/data_rooms/src/components/Team.vue`

## Phase 6: User Story 4 - Follow deal activity (P2)

**Goal** Reconcile local disclosure history with external delivery.

**Independent test** Trace two pages, tab changes and download through filtered Activity, CSV and feed after reorder. Recover five event types after outage and check terminal failures (SC-004, SC-006).

### Tests

- [ ] T050 [P] [US4] Compare historical attribution, bounded duplicate timing, feed removal, CSV safety, visitor denial and aggregate metrics against known visits in `apps/data_rooms/tests/Integration/ActivityTest.php`
- [ ] T051 [P] [US4] Verify sample and real payloads, egress restrictions, signature bytes, concurrent leases, retry schedule, endpoint changes and retained local evidence in `apps/data_rooms/tests/Integration/WebhookTest.php`
- [X] T052 [P] [US4] Check filters, export parity, escaped sample responses and write-only secret behavior in `apps/data_rooms/src/components/Activity.spec.ts`

### Implementation

- [X] T053 [US4] Add queue indexes and deletion cleanup per [data-model.md](data-model.md) `Endpoint and delivery.room URL`, `Endpoint and delivery.encrypted optional secret`, `Endpoint and delivery.configuration revision`, `Endpoint and delivery.event`, `Endpoint and delivery.revision`, `Endpoint and delivery.attempt count`, `Endpoint and delivery.nextDue`, `Endpoint and delivery.lease expiry`, `Endpoint and delivery.outcome/status` in `apps/data_rooms/lib/Migration/Version1000Date20261225000300.php`
- [X] T054 [US4] Instrument `apps/data_rooms/src/components/Reader.vue` for active visible page heartbeats, sequence changes and selection-to-first-stamped-decode timing including failures in `apps/data_rooms/src/services/visibility.ts`
- [X] T055 [US4] Authorize view-bound time submissions on both prefixes, deduplicate and bound by elapsed time, separate preview-free latency samples in `apps/data_rooms/lib/Controller/TimingController.php`
- [X] T056 [US4] Publish committed activity through OCP Activity to current deal accounts and recheck membership on display in `apps/data_rooms/lib/Activity/Provider.php`
- [X] T057 [US4] Serve stable cursor and formula-safe quoted CSV from one deal-only group, visitor and time query using contracts/events.md columns in `apps/data_rooms/lib/Controller/ActivityController.php`
- [X] T058 [US4] Validate save and connection-time destination approval including private proxy, enforce TLS and no redirects via IClientService, encrypt secrets and sign stable UTF-8 payloads per contracts/events.md in `apps/data_rooms/lib/Service/Webhook.php`
- [X] T059 [US4] Implement admin set, delete and synthetic test with redacted audit, stale job cancellation and bounded sanitized response in `apps/data_rooms/lib/Controller/WebhookController.php`
- [X] T060 [US4] Enqueue immutable delivery intent atomically for the five contracted events only, retain page and duration data locally in `apps/data_rooms/lib/Service/Evidence.php`
- [X] T061 [US4] Register minute worker, lease due rows, check configuration, retry transport and non-2xx at contracted offsets and record terminal outcome in `apps/data_rooms/lib/BackgroundJob/Deliver.php`
- [X] T062 [US4] Expose instance-admin local reporting window counts, distinct verified visitors by room, webhook fraction, median, nearest-rank p95, samples and failures in `apps/data_rooms/lib/Controller/MetricsController.php`
- [X] T063 [US4] Wire dashboard filters, CSV, admin endpoint controls and escaped sample result to contracted routes in `apps/data_rooms/src/components/Activity.vue`

## Phase 7: User Story 5 - Govern room creation (P3)

**Goal** Delegate configuration separately from app enablement.

**Independent test** Compare disabled and enabled instances, delegate changes and eligible versus excluded creators. Verify existing snapshots and audit actor.

### Tests

- [ ] T064 [P] [US5] Check enablement boundaries, delegated authorization, direct creation denial, invalid defaults, snapshot behavior and audit in `apps/data_rooms/tests/Integration/SettingsTest.php`
- [X] T065 [P] [US5] Check creator selection, validation errors and saved defaults in `apps/data_rooms/src/components/Settings.spec.ts`

### Implementation

- [X] T066 [US5] Register delegatable Administration → Data rooms section and `apps/data_rooms/templates/settings.php` through `apps/data_rooms/appinfo/info.xml` in `apps/data_rooms/lib/Settings/Admin.php`
- [X] T067 [US5] Authorize GET and PATCH with AuthorizedAdminSetting, persist validated defaults and audit delegate identity in `apps/data_rooms/lib/Controller/SettingsController.php`
- [X] T068 [US5] Mount `apps/data_rooms/src/settings.ts` for creator groups, watermark tokens, both caps and sender name, refresh Files eligibility after changes in `apps/data_rooms/src/components/Settings.vue`

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T069 Run after new PHP files, verify registration, SPDX, translations and dependency registry and license checks against specs/001-data-rooms/research.md in `build/autoloaderchecker.sh`
- [ ] T070 Run isolated build, Vitest and PHPUnit on SQLite and PostgreSQL including concurrent connections, verify worker fonts, isolation and limits in `specs/001-data-rooms/quickstart.md`
- [ ] T071 Execute live steps 1–7 with contributor verification, record SC-001–006 evidence including cold and repeat 100 opens by 40 visitors on 300 pages, p95 below two seconds and zero failures in `specs/001-data-rooms/quickstart.md`

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3
                       │     └──→ US4
                       └────────→ US5
US3 + US4 + US5 → Polish
```

US5 can use US1 and seeded group fixtures. US4 uses US2 evidence without requiring lead management. Merge shared dashboard and registration edits serially. Run marked batches after the preceding phase prerequisites, then implement in listed order and pass the independent test before integrating dependents.

## Parallel examples by user story

- US1 pairs T013 lifecycle integration with T014 form behavior.
- US2 splits T023–T026 across entry, projection, delivery and reader tests.
- US3 pairs T045 membership races with T046 team controls.
- US4 runs T050–T052 for reporting, delivery and UI independently.
- US5 pairs T064 delegated access with T065 settings behavior.

## Implementation Strategy

Demonstrate US1 internally first. Keep visitor routes unavailable until US2 policy, audit and disclosure checks pass. Benchmark the renderer during US2. Add team management and reporting independently, then validate governance and the combined release. All priorities remain in scope. Discuss the subsystem boundaries with maintainers before implementation and split reviews along the plan's four boundaries.
