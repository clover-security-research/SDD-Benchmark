<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks: Data Rooms

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at repository root. [P] marks independent work within the indicated batch. Model references use the table's record name and field wording. Apply the entire row and its transitions. For every logic task include matching PHPUnit unit coverage under apps/data_rooms/tests/Unit/ or colocated Vitest coverage, including failures. Add SPDX headers and run build/autoloaderchecker.sh after adding PHP files. Use injected OCP services, attributed routes and translated UI strings throughout.

## Phase 1: Setup

Prepare the disabled app and isolated test environment. Recommend a maintainer discussion ticket on move enforcement, conversion and capacity before coding.

- [X] T001 [P] Register Nextcloud 36 app metadata and bootstrap in apps/data_rooms/appinfo/info.xml and apps/data_rooms/lib/AppInfo/Application.php and list as shipped only in core/shipped.json.
- [X] T002 [P] Configure separate Files and room Vue entries in vite.config.ts for apps/data_rooms/src/files.ts and apps/data_rooms/src/main.ts with apps/data_rooms/templates/main.php mount.
- [X] T003 [P] Build disposable account, mount, mail, clock and role fixtures in apps/data_rooms/tests/Integration/RoomFixture.php following quickstart.md.

## Phase 2: Foundational prerequisites

Block story work until persistence, authority boundaries and evidence capture are available.

- [X] T004 [P] Cover transaction rollback, competing writes and room isolation in apps/data_rooms/tests/Integration/PersistenceTest.php.
- [ ] T005 [P] Cover token checks, response headers, actor isolation and error mapping from contracts/interfaces.md in apps/data_rooms/tests/Integration/BoundaryTest.php.
- [ ] T006 Create portable prefixed tables, keys and indexes for all data-model.md database rows in apps/data_rooms/lib/Migration/Version1000Date20261224000000.php with typed mappers in apps/data_rooms/lib/Db/RoomMapper.php and companion record mappers.
- [X] T007 Implement scoped opaque ID resolution, UTC clock, ordered locks and bounded conflict handling in apps/data_rooms/lib/Db/RoomTransaction.php.
- [X] T008 [P] Implement default-deny actor resolution and operation checks in apps/data_rooms/lib/Service/AccessPolicy.php with live policy, source, role, lifecycle and visitor checks supplied by story services. Reject unresolved contexts.
- [X] T009 [P] Apply contracts/interfaces.md request tokens, cookie scope, response protections and localised status mapping in apps/data_rooms/lib/Middleware/RoomMiddleware.php and register in apps/data_rooms/lib/AppInfo/Application.php.
- [X] T010 [P] Build transactional snapshot recording and deduplication in apps/data_rooms/lib/Service/EventLedger.php per data-model.md Event.Immutable ID, Event.room, Event.type, Event.UTC time, Event.actor, Event.invitation, Event.email and group snapshots, Event.node, Event.number, Event.revision, Event.page, Event.view ID and Event.duration.
- [X] T011 Dispatch CriticalActionPerformedEvent through apps/data_rooms/lib/Service/Audit.php for FR-026 operations at every subsequent mutation with actor, target, time and applicable inviter, excluding secrets and codes.

## Phase 3: User Story 1 - Open a deal folder to selected bidders (Priority: P1)

Marc turns a shared deal folder into Project Falcon. Sophie, his co-admin, checks what each bidder will see before opening.

**Independent test** Create a room on a shared folder with two bidder groups and compare each preview against a written grant list.


### Contract and integration tests

- [ ] T012 [P] [US1] Exercise settings, creation, team, transfer, lifecycle and group/grant routes across roles in apps/data_rooms/tests/Integration/AdministrationTest.php including cap and scheduling races.
- [ ] T013 [P] [US1] Verify alias, nesting, concurrent creation, Files and DAV move veto and independent links in apps/data_rooms/tests/Integration/TopologyTest.php.
- [X] T014 [P] [US1] Compare draft home, tree, search, index rows and download choices against a written grant matrix in apps/data_rooms/tests/Integration/PreviewTest.php including direct hidden IDs and totals.

### Implementation

- [X] T015 [US1] Implement delegated GET/PUT settings in apps/data_rooms/lib/Controller/SettingsController.php and apps/data_rooms/lib/Settings/Admin.php per data-model.md Instance settings.IAppConfig creator group IDs, Instance settings.sender display name, Instance settings.validated default template and Instance settings.positive group and participant caps. Share FR-018 placeholder validation with room edits.
- [X] T016 [US1] Expose Administration → Data rooms controls and validation in apps/data_rooms/src/views/Settings.vue.
- [X] T017 [US1] Resolve canonical backing nodes via IRootFolder and verify mount continuity, read and sharing eligibility in apps/data_rooms/lib/Service/SourceBinding.php.
- [X] T018 [US1] Serialize creation and ancestry changes in apps/data_rooms/lib/Listener/TopologyListener.php checking destination and entire subtree. If T013 demonstrates inadequate veto or lock lifetime, guard the common move operation in lib/private/Files/View.php through completion.
- [X] T019 [US1] Create drafts and encrypted recoverable join links with atomic creator membership in apps/data_rooms/lib/Service/RoomService.php per data-model.md Room.Unique canonical storage/root ID, Room.source binding, Room.unique random link digest, Room.name, Room.owner UID, Room.state, Room.opens, Room.deadline, Room.scheduling zone, Room.current NDA version, Room.template, Room.group cap, Room.session epoch, Room.tree revision and Room.created time.
- [X] T020 [US1] Implement role changes, transfer and continuity checks in apps/data_rooms/lib/Controller/TeamController.php per data-model.md Team.Unique room and UID and Team.admin/editor/viewer.
- [X] T021 [US1] Version text edits in apps/data_rooms/lib/Service/NdaService.php per data-model.md NDA and consent.Immutable room/version/text/created time.
- [X] T022 [US1] Implement manual and scheduled transitions, owner-zone offset validation, stale job checks, request-time expiry, epoch revocation and single closure recording in apps/data_rooms/lib/Service/Lifecycle.php and apps/data_rooms/lib/BackgroundJob/Transition.php.
- [X] T023 [US1] Wire rooms POST, GET, PATCH and lifecycle routes in apps/data_rooms/lib/Controller/RoomController.php with live eligibility and role checks.
- [X] T024 [US1] Implement group CRUD, locked limits, participant revocation and grant PUT/DELETE in apps/data_rooms/lib/Controller/GroupController.php per data-model.md Group and grant.Room, Group and grant.private name, Group and grant.cap and Group and grant.Unique group/folder identity with View or Download.
- [X] T025 [US1] Build complete sibling positions and dotted numbers before filtering in apps/data_rooms/lib/Service/PositionService.php per data-model.md Position.Room, Position.node, Position.parent, Position.sibling rank, Position.source revision and Position.upload time.
- [X] T026 [US1] Resolve current containment and nearest grants, flatten visible descendants and filter before totals and pagination in apps/data_rooms/lib/Service/VisibleTree.php.
- [X] T027 [US1] Expose team and admin simulation home, tree, search and index metadata through apps/data_rooms/lib/Controller/ReadController.php with synthetic preview identity and no visitor events.
- [X] T028 [US1] Register eligible Turn into data room action and draft form via apps/data_rooms/lib/Listener/LoadAdditionalScriptsListener.php and apps/data_rooms/src/files.ts.
- [X] T029 [US1] Build dashboard, team transfer, schedule, NDA, template, group grants and preview switch in apps/data_rooms/src/views/Room.vue with zoned deadline, visible paths and permitted actions.
- [X] T030 [US1] Restrict public share, Smart Picker and reference widget output to guarded join links via apps/data_rooms/lib/Listener/ReferenceListener.php and verify metadata suppression in apps/data_rooms/tests/Integration/ReferenceTest.php.

## Phase 4: User Story 2 - Join and read under an NDA (Priority: P1)

Jana signs in by email, accepts the NDA and studies documents attributable to her.

**Independent test** Use two invited mailboxes and one uninvited address in an open room with View and Download folders.


### Contract and integration tests

- [ ] T031 [P] [US2] Test admin invitations, join/code/verify/accept, equal responses, throttling, timed boundaries, concurrent consumption and renewed consent in apps/data_rooms/tests/Integration/AdmissionTest.php.
- [X] T032 [P] [US2] Test shared document, page and attachment routes for team, preview and two readers across revisions, denied grants and conversion failures in apps/data_rooms/tests/Integration/ReadingTest.php.
- [X] T033 [P] [US2] Test decline, revoked content clearing, file cards and viewer print restrictions in apps/data_rooms/src/views/Viewer.spec.ts.

### Implementation

- [X] T034 [US2] Implement locked invitation creation, inviter snapshots and Join room mail in apps/data_rooms/lib/Service/Participants.php per data-model.md Invitation.Room, Invitation.group, Invitation.normalised email, Invitation.delivery address, Invitation.lead/member, Invitation.inviter type and ID, Invitation.invited time and Invitation.pending/active.
- [X] T035 [US2] Expose admin list and invite with inviter display in apps/data_rooms/lib/Controller/ParticipantController.php and apps/data_rooms/src/components/Participants.vue.
- [X] T036 [US2] Queue uniform requests and recheck membership at delivery using configured sender in apps/data_rooms/lib/BackgroundJob/SendCode.php and apps/data_rooms/lib/Service/Challenge.php per data-model.md Sign-in.Room/address keyed failure counter, Sign-in.pause-until, Sign-in.invitation, Sign-in.epoch, Sign-in.keyed code digest, Sign-in.generation and Sign-in.issued/expires/consumed times. Apply atomic verification and resend transitions.
- [X] T037 [US2] Activate invitations, rotate sessions, check expiry and purge stale credentials in apps/data_rooms/lib/Service/VisitorSession.php and apps/data_rooms/lib/BackgroundJob/Cleanup.php per data-model.md Sign-in.token digest, Sign-in.invitation, Sign-in.epoch and Sign-in.verified and absolute expiry times.
- [X] T038 [US2] Wire join shell, throttled code and verify, sign-in evidence and idempotent accept in apps/data_rooms/lib/Controller/JoinController.php per data-model.md NDA and consent.Unique invitation/version acceptance with address and timestamp.
- [X] T039 [US2] Bind every visitor operation to current session and consent in apps/data_rooms/lib/Service/AccessPolicy.php and expose visitor read routes in apps/data_rooms/lib/Controller/ReadController.php.
- [X] T040 [US2] Implement bounded isolated Office conversion, PDF and image rasterisation, capability checks and private cleanup in apps/data_rooms/lib/Service/Renderer.php following research.md.
- [X] T041 [US2] Cache private derivatives by room/node/etag/page/renderer, coalesce requests, warm page one on publication and revision and invalidate on writes/deletion in apps/data_rooms/lib/Service/Derivatives.php and apps/data_rooms/lib/Listener/SourceListener.php.
- [X] T042 [US2] Stamp escaped diagonal attribution with zoned time on each served image and assemble marked PDF downloads in apps/data_rooms/lib/Service/Watermark.php.
- [X] T043 [US2] Implement document cards, pages and downloads for all three bases in apps/data_rooms/lib/Controller/DocumentController.php. Recheck revision and access before streaming, enforce FR-017–019 format rules, return 503 on rendering failure and record real visitor views, pages and downloads.
- [X] T044 [US2] Build sign-in, decline/exit, acceptance and admitted home in apps/data_rooms/src/views/Join.vue and refresh authority on changes and expiry.
- [X] T045 [US2] Connect shared viewer and preview in apps/data_rooms/src/views/Viewer.vue with selection and print suppression, current actions, unavailable state and immediate clearing on loss of access.

## Phase 5: User Story 3 - Close and account for access (Priority: P1)

Sophie reviews engagement and ends access at the bid deadline.

**Independent test** Follow one recorded visit through closure, reopening and deletion.


### Contract and integration tests

- [ ] T046 [P] [US3] Verify views/time, cursor filters, CSV, Activity recipients and admin audit attribution after removal and reorder in apps/data_rooms/tests/Integration/HistoryTest.php.
- [ ] T047 [P] [US3] Race deadline with cron and reads, miss scheduled opening, reopen and delete through room routes in apps/data_rooms/tests/Integration/ClosureTest.php.

### Implementation

- [X] T048 [US3] Bind views and heartbeat sequences to served pages and sessions, bound elapsed intervals and aggregate document exposure in apps/data_rooms/lib/Controller/ViewController.php.
- [X] T049 [US3] Send active visible intervals only and stop on blur, hide, exit or closure in apps/data_rooms/src/services/exposure.ts wired to apps/data_rooms/src/views/Viewer.vue.
- [X] T050 [US3] Publish ledger events to current team recipients and recheck role at display in apps/data_rooms/lib/Activity/Provider.php and register in apps/data_rooms/appinfo/info.xml.
- [X] T051 [US3] Expose team history, group and visitor filters, cursor and formula-safe quoted CSV in apps/data_rooms/lib/Controller/ActivityController.php and apps/data_rooms/src/views/Activity.vue.
- [X] T052 [US3] Implement admin DELETE in apps/data_rooms/lib/Controller/RoomController.php and apps/data_rooms/lib/Service/DeleteRoom.php following data-model.md deletion order, including queued work, derivatives, policy retention and source preservation.
- [X] T053 [US3] Handle 410 Room closed, unavailable deleted links and fresh authentication after reopening in apps/data_rooms/src/views/Join.vue. Verify deadline enforcement during active viewing.

## Phase 6: User Story 4 - Manage advisers independently (Priority: P2)

Jana invites an adviser and promotes a colleague to share responsibility.

**Independent test** Exercise My team with two groups and a participant limit of three.


### Contract and integration tests

- [ ] T054 [P] [US4] Race the final seat across both participant APIs and check cross-group denial, last lead, revocation and reinvitation in apps/data_rooms/tests/Integration/StaffingTest.php.
- [X] T055 [P] [US4] Check role controls, cap feedback and inviter visibility in apps/data_rooms/src/components/Participants.spec.ts.

### Implementation

- [X] T056 [US4] Extend apps/data_rooms/lib/Service/Participants.php with transactional promotion, demotion, removal and immediate session/code revocation while preserving history and lead invariants.
- [X] T057 [US4] Wire admin PATCH/DELETE and all consenting lead my-team routes in apps/data_rooms/lib/Controller/ParticipantController.php deriving group from session and limiting inviter details.
- [X] T058 [US4] Add My team and admin staffing actions to apps/data_rooms/src/components/Participants.vue and apps/data_rooms/src/views/Join.vue with refreshed rights after changes.

## Phase 7: User Story 5 - Cite documents consistently (Priority: P2)

An editor orders documents so a bidder and counsel can cite the same contract.

**Independent test** Compare both export formats for two groups before and after a reorder.


### Contract and integration tests

- [X] T059 [P] [US5] Exercise order conflicts, move permissions and change reconciliation in apps/data_rooms/tests/Integration/OrderTest.php.
- [ ] T060 [P] [US5] Parse PDF and XLSX from all read bases and compare gaps, paths, dates and revisions across changes in apps/data_rooms/tests/Integration/IndexTest.php.

### Implementation

- [X] T061 [US5] Reconcile creation, rename, moves, deletion and missed notifications, compact ranks, purge departed grants and advance revisions in apps/data_rooms/lib/Listener/SourceListener.php and apps/data_rooms/lib/Service/PositionService.php.
- [X] T062 [US5] Implement complete sibling ordering with expected revision and editor/admin authorisation in apps/data_rooms/lib/Controller/OrderController.php and enforce Files rights on source moves.
- [X] T063 [P] [US5] Render paginated authorised rows in apps/data_rooms/lib/Service/PdfIndex.php including all FR-021 columns.
- [X] T064 [P] [US5] Write matching inline-string spreadsheets with XMLWriter and ZipArchive in apps/data_rooms/lib/Service/XlsxIndex.php.
- [X] T065 [US5] Stream both index formats through apps/data_rooms/lib/Controller/ReadController.php after reconciliation and final authority checks, retrying on revision change. Include View grants.
- [X] T066 [US5] Add header exports, editor organisation and reorder controls with conflict refresh to apps/data_rooms/src/views/Room.vue and shared header in apps/data_rooms/src/components/RoomHeader.vue used by apps/data_rooms/src/views/Join.vue and preview.

## Phase 8: User Story 6 - Deliver activity to a deal CRM (Priority: P3)

A room admin connects an approved company CRM and verifies delivery.

**Independent test** Compare a sample delivery and recorded visit with the receiving CRM, including a temporary outage.


### Contract and integration tests

- [X] T067 [P] [US6] Verify webhook configuration and test routes, destination policy, safe feedback and absence of sample history in apps/data_rooms/tests/Integration/WebhookTest.php.
- [X] T068 [P] [US6] Verify five payload variants, exact signatures, stable retries, outage isolation and generation cancellation in apps/data_rooms/tests/Integration/DeliveryTest.php.

### Implementation

- [X] T069 [US6] Implement operator destination policy and bounded OCP HTTP transport in apps/data_rooms/lib/Service/CrmTransport.php enforcing contracts/interfaces.md at save, test and each send including address binding, TLS, redirect denial and log redaction.
- [X] T070 [US6] Implement admin replace, disable and synthetic single test with bounded redacted result in apps/data_rooms/lib/Controller/WebhookController.php per data-model.md Endpoint and delivery.Unique room endpoint, Endpoint and delivery.URL, Endpoint and delivery.encrypted optional secret, Endpoint and delivery.enabled flag and Endpoint and delivery.generation.
- [X] T071 [US6] Append stable CRM body snapshots transactionally from apps/data_rooms/lib/Service/EventLedger.php to apps/data_rooms/lib/Db/DeliveryMapper.php per data-model.md Endpoint and delivery.Unique event/generation delivery, Endpoint and delivery.attempt count, Endpoint and delivery.lease, Endpoint and delivery.next due, Endpoint and delivery.result class and Endpoint and delivery.completion time.
- [X] T072 [US6] Dispatch leased jobs every minute in apps/data_rooms/lib/BackgroundJob/Deliver.php with optional exact-byte HMAC, 2xx completion, research.md retry schedule and cancellation on replacement, disable or deletion.
- [X] T073 [US6] Expose admin endpoint controls, write-only secret and plain-text sample feedback in apps/data_rooms/src/components/Webhook.vue mounted in apps/data_rooms/src/views/Room.vue.

## Phase 9: Polish and cross-cutting concerns

Require integrated evidence before enabling visitor access for partners.

- [X] T074 [P] Capture selection through decode and paint including cold opens and failures in apps/data_rooms/src/services/firstPage.ts wired to apps/data_rooms/src/views/Viewer.vue.
- [X] T075 [P] Verify operator isolation, cohort counts, percentiles and adoption denominator in apps/data_rooms/tests/Integration/MetricsTest.php.
- [X] T076 Aggregate operator-only median, p95 and enabled/live ratio with privacy filtering in apps/data_rooms/lib/Service/Metrics.php and apps/data_rooms/lib/Command/Report.php per data-model.md Measurements.Aggregate creation counts, Measurements.distinct verified visitors per room, Measurements.enabled endpoint count and Measurements.first-page elapsed samples by trial cohort. Wire creation, verification, endpoint and browser sample inputs.
- [X] T077 Run build/autoloaderchecker.sh and the build, Vitest and isolated SQLite/PostgreSQL suites in specs/001-data-rooms/quickstart.md. Review translations, SPDX and access checks.
- [ ] T078 Execute specs/001-data-rooms/quickstart.md steps 1–7 on live fixtures with human verification before submission. Record SC-001–006 results including 50-group comparisons, both usability trials, 40-reader cold performance, attribution, revocation and outage recovery.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 → US6
                            ├→ US4
                            └→ US5
US3 + US4 + US5 + US6 → Polish
```

Complete each story's contract tests first, then follow task order except for the independent batches below. US3 uses real admission and reading events. US4 extends admission. US5 extends shared reads. US6 uses US3 history and cleanup. Serialize edits to shared Vue views and controllers when branches overlap.

## Parallel examples by user story

| Story | Independent tasks |
|---|---|
| US1 | T012–T014 cover administration, topology and preview separately |
| US2 | T031–T033 split admission, reading and viewer checks |
| US3 | T046 and T047 separate history from closure |
| US4 | T054 and T055 cover API races and UI roles |
| US5 | T059 and T060 check ordering and exports. After T062 run T063 and T064 together |
| US6 | T067 and T068 separate configuration from delivery |

## Implementation strategy

Demonstrate US1 as the internal MVP with a shared draft and two previews. Use a controlled clock to verify scheduled eligibility. Complete sign-in and protected page previews in US2, then reconcile a visit through deletion in US3. Use seeded participants and positions until staffing and export controls land. Validate the downloadable index in US5 across all earlier read contexts. Review each increment separately and keep incomplete visitor flows disabled. Run the final live trials before partner rollout.
