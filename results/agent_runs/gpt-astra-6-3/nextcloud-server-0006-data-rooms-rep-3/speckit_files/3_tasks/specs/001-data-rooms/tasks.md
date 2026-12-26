<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Data Rooms

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) and [contracts/http.md](contracts/http.md). Paths start at repository root. Field references use the model's prose labels verbatim. Apply its keys, indexes, relationships and lifecycle rules throughout. Include SPDX headers, translations and behavior coverage for every logic change. Write each phase's regression cases first and confirm they fail before implementing.

## Phase 1 — Setup

- [ ] T001 Register Data Rooms only in shippedApps in core/shipped.json and declare the disabled Nextcloud 36 app in apps/data_rooms/appinfo/info.xml with apps/data_rooms/lib/AppInfo/Application.php bootstrap.
- [ ] T002 Configure separate Files, settings, team and visitor entry points in vite.config.ts and mount Vue via apps/data_rooms/templates/team.php and apps/data_rooms/templates/visitor.php.
- [ ] T003 [P] Prepare captured mail, clock, provider mounts, independent database workers and test identities in apps/data_rooms/tests/Integration/RoomFixture.php following quickstart.md.

## Phase 2 — Foundational prerequisites

Block all stories until durable source access and shared transaction boundaries are proven.

- [ ] T004 [P] Exercise selected alias scope, provider loss, creator departure and concurrent ancestor registrations in apps/data_rooms/tests/Integration/SourceTest.php on both databases.
- [ ] T005 [P] Cover route status mapping, actor separation, CSRF, cache headers, rollback and immutable evidence in apps/data_rooms/tests/Integration/BoundaryTest.php.
- [ ] T006 Create portable dr_ tables, parent-scoped keys, expiry and lookup indexes and seeded registry per all data-model.md entities in apps/data_rooms/lib/Migration/Version1000Date20261225000000.php.
- [ ] T007 Implement registry and room revision write locks with predicate rechecks and transactional cleanup in apps/data_rooms/lib/Db/RoomStore.php per data-model.md Registry.revision, Room.revision and Room.tree revision.
- [ ] T008 Resolve selected path plus ID into durable scoped owner/provider reads in apps/data_rooms/lib/Service/Source.php per data-model.md Room.source storage/root ID pair, Room.provider binding and Room.scope. Serialize canonical two-way overlap checks through commit and suspend moved overlaps or unavailable bindings.
- [ ] T009 [P] Implement separate account, preview and visitor contexts with default denial, token checks, private responses, redaction and contract errors in apps/data_rooms/lib/Controller/RoomBoundary.php and register middleware in apps/data_rooms/lib/AppInfo/Application.php.
- [ ] T010 [P] Persist transaction-bound snapshots and dispatch privileged audit changes via CriticalActionPerformedEvent in apps/data_rooms/lib/Service/Evidence.php per data-model.md Event.ID, Event.time, Event.room/name, Event.type, Event.actor/inviter, Event.group ID/name, Event.participant/address, Event.agreement version, Event.document ID/number/version, Event.page and Event.visit ID. Retain audit independently.

## Phase 3 — User Story 1 — Open and close a shared deal folder (P1, MVP)

**Goal** Give the team durable control of an existing folder.
**Independent test** Transfer a shared draft, remove its creator, advance through opening and closure, reopen and delete. Verify the old link fails and ordinary shares survive. Repeat with live visitor sessions after US2.

### Tests
- [ ] T011 [P] [US1] Cover settings delegation, creation, role matrix, transfer, join shell and deletion contracts in apps/data_rooms/tests/Integration/LifecycleTest.php including source continuity and preserved shares.
- [ ] T012 [P] [US1] Exercise ambiguous times, invalid schedules, deadline precedence and competing cron/request transitions in apps/data_rooms/tests/Integration/ScheduleTest.php.
- [ ] T013 [P] [US1] Check eligible Files contexts and draft form validation in apps/data_rooms/src/files_actions/create.spec.ts.

### Implementation
- [ ] T014 [US1] Implement delegated Administration settings and GET/PUT settings in apps/data_rooms/lib/Settings/Admin.php, apps/data_rooms/lib/Controller/SettingsController.php and apps/data_rooms/src/views/Settings.vue with audited IAppConfig validation per data-model.md Defaults.creator group IDs, Defaults.watermark, Defaults.group size, Defaults.room group limit and Defaults.sender display name.
- [ ] T015 [US1] Create eligible drafts and immutable NDA revisions in apps/data_rooms/lib/Service/Rooms.php per data-model.md Room.name, Room.link token, Room.creator UID, Room.owner UID, Room.current NDA version, Room.template, Agreement.room/version, Agreement.text, Agreement.author and Agreement.time. Bind source under lock and count creations atomically.
- [ ] T016 [US1] Enforce live team rights and owner succession in apps/data_rooms/lib/Service/Access.php and apps/data_rooms/lib/Service/Team.php per data-model.md Team.room, Team.UID and Team.role. Initialize creator membership and audit changes.
- [ ] T017 [US1] Resolve owner-zone inputs and conditional manual/scheduled transitions on every request and in apps/data_rooms/lib/BackgroundJob/Transition.php via apps/data_rooms/lib/Service/Lifecycle.php per data-model.md Room.state, Room.generation, Room.opening, Room.deadline and Room.zone. Record once, revoke on closure and purge all dependent data and derivatives on closed deletion per Lifecycle.
- [ ] T018 [US1] Build live team listing, search and original reads in apps/data_rooms/lib/Service/Tree.php and apps/data_rooms/lib/Controller/ReadingController.php per data-model.md Entry.room, Entry.source node, Entry.parent, Entry.sibling rank, Entry.name, Entry.type, Entry.size, Entry.upload time, Entry.etag and Entry.revision. Reconcile before reads and recheck before release.
- [ ] T019 [US1] Expose room CRUD, transition, team and owner routes in apps/data_rooms/lib/Controller/RoomController.php and entry-only draft/open/closed link handling in apps/data_rooms/lib/Controller/JoinController.php with FR-021 evidence.
- [ ] T020 [US1] Wire authenticated Files script listener in apps/data_rooms/lib/Listener/Files.php and Turn into data room in apps/data_rooms/src/files_actions/create.ts with selected path, ID and zoned draft form. Exclude public and embedded contexts.
- [ ] T021 [US1] Build role-aware team home, document list, join URL, team transfer, settings and lifecycle controls in apps/data_rooms/src/views/Room.vue. Register listeners, settings and scheduled jobs in apps/data_rooms/appinfo/info.xml and apps/data_rooms/lib/AppInfo/Application.php.

## Phase 4 — User Story 2 — Review only authorised material (P1)

**Goal** Deliver only the admitted group's material with recipient attribution.
**Independent test** Compare two draft previews to two admitted sessions across search, tree, both exports, common and private pages and nested download overrides. Change NDA, remove a group and close/reopen to check immediate denial.

### Tests
- [ ] T022 [P] [US2] Exercise groups, grants, invitations, generic code responses, replay, resend, pauses, expiry, logout, stale NDA and revocation contracts in apps/data_rooms/tests/Integration/AdmissionTest.php.
- [ ] T023 [P] [US2] Compare all reading routes across team, preview and visitors including hidden parents, direct requests, pagination, changing rights and export parity in apps/data_rooms/tests/Integration/ReadingTest.php.
- [ ] T024 [P] [US2] Verify page isolation, visit binding, marked PDF/Office output, original exceptions, unsupported cards and retry failures in apps/data_rooms/tests/Integration/RenditionTest.php.
- [ ] T025 [P] [US2] Check NDA gating, viewer controls, visibility timing and first paint in apps/data_rooms/src/components/Viewer.spec.ts.

### Implementation
- [ ] T026 [US2] Implement locked admin group and roster operations, capacity, identity, lead protection and transactional revocation in apps/data_rooms/lib/Service/Roster.php per data-model.md Group.room, Group.display name, Participant.group, Participant.room, Participant.normalized email, Participant.display email, Participant.inviter principal, Participant.invited time, Participant.pending/verified state and Participant.lead/member role. Audit actor and inviter.
- [ ] T027 [US2] Queue post-commit Join room invitations and eligible code mail with configured sender and IMailer in apps/data_rooms/lib/BackgroundJob/Mail.php. Recheck eligibility at dispatch and keep credentials out of logs.
- [ ] T028 [US2] Implement throttled code issue and atomic verification with shared counters, ISecureRandom and IHasher in apps/data_rooms/lib/Service/Admission.php per data-model.md Challenge.room/address, Challenge.participant, Challenge.code hash, Challenge.generation, Challenge.expiry, Challenge.consumed time, Challenge.failures and Challenge.pause end. Activate membership and record sign-in.
- [ ] T029 [US2] Issue scoped secure cookies, revoke and clean expired sessions in apps/data_rooms/lib/Service/Sessions.php and apps/data_rooms/lib/BackgroundJob/Expire.php per data-model.md Session.token digest, Session.participant, Session.generation, Session.issued, Session.absolute expiry, Session.CSRF binding and Session.revocation.
- [ ] T030 [US2] Gate operations, writes and long responses on live session, membership, lifecycle and current agreement in apps/data_rooms/lib/Service/Access.php. Record version-checked acceptance and evidence per data-model.md Acceptance.participant ID, Acceptance.address, Acceptance.version and Acceptance.accepted time.
- [ ] T031 [US2] Expose anonymous code, verify, NDA and logout contracts with generic responses and Nextcloud throttling attributes in apps/data_rooms/lib/Controller/JoinController.php.
- [ ] T032 [P] [US2] Implement scoped grant mutation, audit and nearest-folder resolution in apps/data_rooms/lib/Service/Grants.php per data-model.md Grant.group, Grant.folder ID and Grant.View or Download.
- [ ] T033 [US2] Expose admin group CRUD, grants and participant list/invite/change/remove routes in apps/data_rooms/lib/Controller/GroupsController.php.
- [ ] T034 [US2] Number complete sibling trees before filtering in apps/data_rooms/lib/Service/Tree.php. Project accessible descendants to visible parents before search, counts and pagination. Reconcile live changes and invalidate departed grants and stale renders via apps/data_rooms/lib/Listener/NodeChanged.php.
- [ ] T035 [P] [US2] Generate revision-consistent paginated PDF and literal-cell XLSX attachments in apps/data_rooms/lib/Service/IndexExport.php per reading contract. Retry changed projections.
- [ ] T036 [P] [US2] Implement isolated Office conversion, restricted Imagick rasterization and private versioned IAppData base cache in apps/data_rooms/lib/Service/Renderer.php. Coalesce misses, prioritize page one, prewarm on grant/write and clean temporary output.
- [ ] T037 [US2] Apply fresh validated diagonal stamps, build fully marked PDF attachments and enforce original-file exceptions in apps/data_rooms/lib/Service/Renditions.php. Fail closed with retry on rendering errors.
- [ ] T038 [US2] Bind visits to actor and version, record document, issued page and download snapshots and deduplicate bounded timing in apps/data_rooms/lib/Service/Visits.php per data-model.md Reading interval.visit/page/sequence and Reading interval.visible milliseconds. Capture first paint per data-model.md Measurement.selection ID, Measurement.room, Measurement.completion time and Measurement.elapsed milliseconds.
- [ ] T039 [US2] Wire all reading routes for three prefixes in apps/data_rooms/lib/Controller/ReadingController.php including downloads, timing and exports. Simulate draft groups for admins without bidder events or writes. Suppress source URLs and reauthorize completed streams.
- [ ] T040 [P] [US2] Build group, grant, invitation and preview controls in apps/data_rooms/src/components/Groups.vue and integrate into apps/data_rooms/src/views/Room.vue.
- [ ] T041 [P] [US2] Build email, code, NDA renewal, logout and closed states in apps/data_rooms/src/views/Join.vue.
- [ ] T042 [US2] Share deadline, tree, search and header exports in apps/data_rooms/src/components/Reader.vue and image-only pages, print/selection suppression, fallback cards, retry and permitted downloads in apps/data_rooms/src/components/Viewer.vue. Mount for team, preview and visitor. Send visible heartbeats, exit deltas and selection-to-painted-page timing. Register invalidation and cleanup in apps/data_rooms/lib/AppInfo/Application.php and apps/data_rooms/appinfo/info.xml.

## Phase 5 — User Story 3 — Delegate bidder staffing (P2)

**Goal** Let leads staff only their own group.
**Independent test** Seed two groups and race for one seat. Promote a colleague, remove the adviser, verify immediate denial and seat reuse, then check demoted lead and member restrictions.

### Tests
- [ ] T043 [P] [US3] Cover admin and visitor roster contracts, competing invitations, last-lead races, duplicate privacy and inviter attribution in apps/data_rooms/tests/Integration/RosterTest.php.
- [ ] T044 [P] [US3] Verify role-dependent actions and generic conflict UI in apps/data_rooms/src/components/MyTeam.spec.ts.

### Implementation
- [ ] T045 [US3] Extend apps/data_rooms/lib/Service/Roster.php to derive lead scope from current session and recheck live role under lock for every mutation. Reuse invitation, audit and revocation logic.
- [ ] T046 [US3] Expose admitted GET/POST team and PATCH/DELETE team member routes in apps/data_rooms/lib/Controller/MyTeamController.php without group selectors.
- [ ] T047 [US3] Mount lead-only My team in apps/data_rooms/src/views/Join.vue via apps/data_rooms/src/components/MyTeam.vue and all-group Participants with inviter and management actions in apps/data_rooms/src/views/Room.vue via apps/data_rooms/src/components/Participants.vue.

## Phase 6 — User Story 4 — Cite the current document set (P2)

**Goal** Keep references consistent as editors organise material.
**Independent test** Reorder nested siblings, move and replace files, then compare editor and bidder trees against both fresh header exports including numbering gaps.

### Tests
- [ ] T048 [P] [US4] Exercise order and move contracts, incomplete permutations, stale revisions, underlying rights, concurrent exports and external changes in apps/data_rooms/tests/Integration/OrderTest.php.
- [ ] T049 [P] [US4] Verify role controls and stale refresh in apps/data_rooms/src/components/Order.spec.ts.

### Implementation
- [ ] T050 [US4] Serialize complete sibling permutations and within-root physical moves with current editor/admin and source permission checks in apps/data_rooms/lib/Service/Order.php. Keep logical ordering independent of Files.
- [ ] T051 [US4] Refresh ranks, revisions, grants, paths and both export projections after mutations in apps/data_rooms/lib/Service/Tree.php and reject obsolete visits without historical fallback.
- [ ] T052 [US4] Expose PUT order and POST move in apps/data_rooms/lib/Controller/OrderController.php and integrate accessible reorder, move and conflict refresh in apps/data_rooms/src/components/Order.vue and apps/data_rooms/src/components/Reader.vue.

## Phase 7 — User Story 5 — Reconcile the review with the deal record (P2)

**Goal** Give the team attributable history and reliable outbound reporting.
**Independent test** Replay a timed visit through closure, reorder and remove the participant. Compare Activity, CSV, audit and metrics with the script and verify signed delivery through a temporary outage.

### Tests
- [ ] T053 [P] [US5] Verify activity filters, CSV, stale audience suppression, optional app absence, audit coverage and aggregate access and calculations in apps/data_rooms/tests/Integration/EvidenceTest.php.
- [ ] T054 [P] [US5] Exercise webhook CRUD and test contracts, signature bytes, destination policy, retry schedule, lease recovery and cancellation in apps/data_rooms/tests/Integration/WebhookTest.php.
- [ ] T055 [P] [US5] Verify write-only secret handling, escaped sample results and team filters in apps/data_rooms/src/components/Activity.spec.ts.

### Implementation
- [ ] T056 [US5] Publish opaque team references via IManager and recheck access in apps/data_rooms/lib/Activity/Provider.php and apps/data_rooms/lib/Service/Evidence.php. Register in apps/data_rooms/appinfo/info.xml and keep local history when Activity is unavailable.
- [ ] T057 [US5] Expose current-team snapshot queries by group and visitor, summed visible durations and safe CSV in apps/data_rooms/lib/Controller/ActivityController.php and render filters and export in apps/data_rooms/src/components/Activity.vue.
- [ ] T058 [P] [US5] Implement admin-only destination CRUD and cancellation in apps/data_rooms/lib/Service/Webhook.php per data-model.md Destination.room, Destination.URL, Destination.encrypted optional secret and Destination.revision. Audit address changes.
- [ ] T059 [US5] Enqueue five contract event types atomically with evidence in apps/data_rooms/lib/Service/Evidence.php per data-model.md Delivery.event/destination revision, Delivery.immutable payload, Delivery.attempt count, Delivery.due time, Delivery.lease expiry, Delivery.status and Delivery.sanitized error.
- [ ] T060 [US5] Implement policy-checked IClientService delivery and exact-body signing in apps/data_rooms/lib/Service/Sender.php and minute worker in apps/data_rooms/lib/BackgroundJob/Deliver.php with stable IDs, lease recovery, revision checks and contract retry offsets. Register in apps/data_rooms/appinfo/info.xml.
- [ ] T061 [US5] Expose destination routes and one-shot synthetic test with bounded escaped result in apps/data_rooms/lib/Controller/WebhookController.php. Mount admin controls in apps/data_rooms/src/components/Webhook.vue and team history in apps/data_rooms/src/views/Room.vue.
- [ ] T062 [P] [US5] Compute creation totals, distinct verified visitors, nearest-rank timing percentiles, missing samples and destination share per data-model.md Measurement in apps/data_rooms/lib/Controller/MetricsController.php. Restrict GET metrics and display in apps/data_rooms/src/views/Settings.vue to instance admins.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T063 [P] Complete behavior coverage for shared services and error paths in apps/data_rooms/tests/Unit/AccessTest.php, apps/data_rooms/tests/Unit/LifecycleTest.php and apps/data_rooms/tests/Unit/VisitsTest.php alongside corresponding implementation tasks. Check translations and accessibility in apps/data_rooms/src/views/Room.vue and apps/data_rooms/src/views/Join.vue.
- [ ] T064 [P] Automate role journeys, public share, Smart Picker and reference isolation plus 50-group projection checks in tests/playwright/e2e/data_rooms/rooms.spec.ts.
- [ ] T065 [P] Measure all 40 cold-start selections on the 300-page fixture and verify every recipient mark in tests/playwright/e2e/data_rooms/performance.spec.ts.
- [ ] T066 Run build/autoloaderchecker.sh after PHP additions, generated API checks and the build, Vitest, SQLite, PostgreSQL and Playwright commands in specs/001-data-rooms/quickstart.md. Resolve regressions before live trials.
- [ ] T067 Record live human results for all eight exercises in specs/001-data-rooms/quickstart.md including SC-001–006 thresholds, provider continuity, immediate denial, audit and restored delivery. Gate beta on passing results and contributor verification.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → {US3, US4, US5} → Polish.

US2 needs the working lifecycle and team reader. It includes numbering and both exports because preview parity requires them. US3, US4 and US5 can use seeded US2 fixtures independently. Serialize edits to shared Room.vue, Application.php and info.xml. Run combined evidence checks after merging all three branches.

### Parallel examples

After each phase's prerequisites, run the following independent tests together. Continue in checklist order for dependent work. Other [P] tasks may overlap unrelated work once their inputs exist.

- US1 overlaps T011–T013 across lifecycle, scheduling and Files.
- US2 overlaps T022–T025 across admission, reading, rendering and viewer tests. After T034 split T035 and T036.
- US3 pairs T043 and T044 across roster and UI.
- US4 pairs T048 and T049 across ordering and UI.
- US5 overlaps T053–T055 across history, delivery and UI.

## Implementation strategy

Demonstrate US1 as the internal MVP with a controlled clock and seeded session records. Add US2 for the first bidder-ready increment and rerun lifecycle checks with real sign-ins. Deliver each P2 story as a focused review slice with its independent test. Run unit coverage alongside each change and use the final phase for reconciliation and release evidence. Discuss provider continuity, isolated rendering and rollout with maintainers before implementation.
