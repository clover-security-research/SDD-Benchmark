---
description: "Task list for the Data Rooms feature"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/openapi.yaml`, `quickstart.md`

**Tests**: Include PHP and frontend behavior tests because the feature's validation plan explicitly calls for them. Live-instance validation is also required by the plan and quickstart.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently after the shared foundation is complete.

## Phase 1: Setup

**Purpose**: Establish the bundled app structure and its server and client entry points.

- [ ] T001 Create the bundled app metadata, application bootstrap, and OCS/public route registration in `apps/data_rooms/appinfo/info.xml`, `apps/data_rooms/lib/AppInfo/Application.php`, and `apps/data_rooms/appinfo/routes.php` following the app structure in `plan.md`.
- [ ] T002 [P] Create the Vue app entry point and management/visitor route shells in `apps/data_rooms/src/main.ts` and `apps/data_rooms/src/router.ts`, using the existing Nextcloud Vue app conventions and no new package dependencies.

---

## Phase 2: Foundational

**Purpose**: Build persistence, configuration, authorization, and shared audit infrastructure required by every story.

**⚠️ CRITICAL**: Complete this phase before implementing user stories.

- [ ] T003 Create versioned migrations and indexes for room, deal-team, bidder-group, participant, grant, order, challenge, address-limit, session, NDA, activity, webhook, and delivery records in `apps/data_rooms/lib/Migration/Version*.php`; implement the field constraints from `specs/001-data-rooms/data-model.md`, including `Room.id`, `Room.name`, `Room.source_file_id`, `Room.source_storage_id`, `Room.owner_uid`, `Room.state`, `Room.schedule_override`, `Room.opens_at`, `Room.closes_at`, `Room.owner_timezone`, `Room.nda_content`, `Room.nda_version`, `Room.watermark_template`, `Room.created_at`, `Room.updated_at`, `Room.deleted_at`, `DealTeamMember.room_id`, `DealTeamMember.user_uid`, `DealTeamMember.role`, `DealTeamMember.added_by_uid`, `DealTeamMember.created_at`, `BidderGroup.id`, `BidderGroup.room_id`, `BidderGroup.name`, `BidderGroup.participant_limit`, `BidderGroup.created_at`, `Visitor.id`, `Visitor.group_id`, `Visitor.email_normalized`, `Visitor.role`, `Visitor.invited_by_uid`, `Visitor.invited_by_participant_id`, `Visitor.status`, `Visitor.invited_at`, `Visitor.created_at`, `Visitor.updated_at`, `FolderGrant.id`, `FolderGrant.group_id`, `FolderGrant.folder_file_id`, `FolderGrant.permission`, `FolderGrant.changed_by_uid`, `FolderGrant.updated_at`, `RoomOrderEntry.room_id`, `RoomOrderEntry.node_file_id`, `RoomOrderEntry.parent_file_id`, `RoomOrderEntry.position`, `RoomOrderEntry.updated_by_uid`, `VisitorCodeChallenge.id`, `VisitorCodeChallenge.room_id`, `VisitorCodeChallenge.email_normalized`, `VisitorCodeChallenge.code_hash`, `VisitorCodeChallenge.expires_at`, `VisitorCodeChallenge.consumed_at`, `VisitorCodeChallenge.created_at`, `VisitorAddressLimit.room_id`, `VisitorAddressLimit.email_normalized`, `VisitorAddressLimit.failure_count`, `VisitorAddressLimit.locked_until`, `VisitorAddressLimit.updated_at`, `VisitorSession.id`, `VisitorSession.participant_id`, `VisitorSession.token_hash`, `VisitorSession.created_at`, `VisitorSession.expires_at`, `VisitorSession.revoked_at`, `NDAAcceptance.id`, `NDAAcceptance.participant_id`, `NDAAcceptance.nda_version`, `NDAAcceptance.accepted_at`, `NDAAcceptance.visitor_address`, `RoomActivityEvent.id`, `RoomActivityEvent.room_id`, `RoomActivityEvent.participant_id`, `RoomActivityEvent.group_id`, `RoomActivityEvent.event_type`, `RoomActivityEvent.node_file_id`, `RoomActivityEvent.page_number`, `RoomActivityEvent.occurred_at`, `RoomActivityEvent.duration_ms`, `ActivityWebhook`, and `WebhookDelivery`; also implement `InstanceSettings.feature_enabled`, `InstanceSettings.permitted_account_groups`, `InstanceSettings.default_watermark`, `InstanceSettings.participant_limit`, `InstanceSettings.maximum_group_count`, and `InstanceSettings.code_sender_name`, all defined in `specs/001-data-rooms/data-model.md`.
- [ ] T004 Create database entities and query-builder mappers for the migrated records in `apps/data_rooms/lib/Db/`; preserve unique keys, foreign-key relationships, lookup indexes, and atomic state changes described in `specs/001-data-rooms/data-model.md`.
- [ ] T005 Implement feature-disabled-by-default instance settings and delegated Data Rooms administration in `apps/data_rooms/lib/Settings/Admin.php`, `apps/data_rooms/lib/Controller/SettingsController.php`, and `apps/data_rooms/src/views/Settings.vue`; apply the canonical rules for `InstanceSettings.feature_enabled`, `InstanceSettings.permitted_account_groups`, `InstanceSettings.default_watermark`, `InstanceSettings.participant_limit`, `InstanceSettings.maximum_group_count`, and `InstanceSettings.code_sender_name` in `specs/001-data-rooms/data-model.md`.
- [ ] T006 Implement source-node resolution and the shared `AccessPolicy` service in `apps/data_rooms/lib/Service/SourceFolderService.php` and `apps/data_rooms/lib/Service/AccessPolicy.php`; authorize using current Nextcloud nodes and closest-folder grants before every content read, and return non-disclosing not-found results for hidden nodes.
- [ ] T007 Implement shared deal-team role checks, visitor request context, session revocation helpers, and critical-action audit dispatch in `apps/data_rooms/lib/Service/RoomAuthorization.php`, `apps/data_rooms/lib/Service/VisitorContext.php`, and `apps/data_rooms/lib/Service/AuditService.php` for use by all controllers and jobs.
- [ ] T008 Before implementation, open a maintainer discussion ticket and obtain agreement on the supported renderer/export provider, webhook destination and redirect policy, and activity retention after deletion; record the agreed decisions in `specs/001-data-rooms/research.md` so implementation does not select an unverified dependency or silently narrow the requirements.

**Checkpoint**: Migrations, shared authorization, app settings, and integration decision gates are ready for story implementation.

---

## Phase 3: User Story 1 - Open and configure a room (Priority: P1) 🎯 MVP

**Goal**: Let an eligible deal-team user create a room from an existing folder, configure its team, bidder groups and grants, and manage room state without changing source files.

**Independent Test**: Create a room from an accessible source folder, configure two bidder groups with different folder grants, preview each group, and verify source files remain unchanged and role permissions are enforced.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add PHP service and controller behavior tests for eligible room creation, duplicate/nested source rejection, role enforcement, grant inheritance and override, group cap, source preservation, deletion revocation, and audit actions in `apps/data_rooms/tests/Service/RoomServiceTest.php`, `apps/data_rooms/tests/Service/AccessPolicyTest.php`, and `apps/data_rooms/tests/Controller/RoomsControllerTest.php`.

### Implementation for User Story 1

- [ ] T010 [US1] Implement room creation, listing, detail/update/delete, deal-team role assignment, ownership transfer, and room setting validation in `apps/data_rooms/lib/Service/RoomService.php` and `apps/data_rooms/lib/Controller/RoomsController.php`; resolve accessible folders by stable node IDs and preserve their content.
- [ ] T011 [US1] Implement bidder-group creation/deletion, participant-cap initialization, folder-grant CRUD, bidder-group access preview, and audit dispatch in `apps/data_rooms/lib/Service/BidderGroupService.php`, `apps/data_rooms/lib/Service/FolderGrantService.php`, and `apps/data_rooms/lib/Controller/GroupsController.php`.
- [ ] T012 [US1] Implement effective Draft/Open/Closed state, owner-time-zone schedule conversion, manual open/close/reopen rules, request-time deadline enforcement, and scheduled transition jobs in `apps/data_rooms/lib/Service/RoomStateService.php`, `apps/data_rooms/lib/BackgroundJob/RoomTransitionJob.php`, and `apps/data_rooms/appinfo/info.xml` job registration.
- [ ] T013 [US1] Implement the deal-team room configuration UI for room details, role assignments, groups, grants, and group preview in `apps/data_rooms/src/views/Rooms.vue`, `apps/data_rooms/src/views/RoomSettings.vue`, and `apps/data_rooms/src/components/GroupAccessPreview.vue`; expose only controls allowed to the current internal role.
- [ ] T014 [US1] Complete the independent room-configuration journey and role/access checks in `apps/data_rooms/tests/Integration/RoomConfigurationTest.php`, including the setup described in the User Story 1 independent test.

**Checkpoint**: A deal-team user can configure a room and bidder access while original files remain in place.

---

## Phase 4: User Story 2 - Join a room and read granted documents (Priority: P1)

**Goal**: Let invited visitors authenticate by email code, accept the current NDA, and access only their bidder group's authorized content with attributable viewing and downloads.

**Independent Test**: Sign in visitors from two groups, accept the current NDA, and verify group-specific tree/search access, personalized viewer watermark, download rules, and session revocation.

### Tests for User Story 2

- [ ] T015 [P] [US2] Add PHP tests for invited/uninvited code acknowledgements, code expiry and single use, five-failure address lockout, NDA version enforcement, session lifetime/revocation, and group-filtered content in `apps/data_rooms/tests/Service/VisitorAuthenticationTest.php` and `apps/data_rooms/tests/Controller/PublicRoomControllerTest.php`.
- [ ] T016 [P] [US2] Add renderer/delivery behavior tests for allowed and denied formats, per-page watermark identity, View versus Download grants, and non-disclosing denied file requests in `apps/data_rooms/tests/Service/DocumentDeliveryTest.php`.

### Implementation for User Story 2

- [ ] T017 [US2] Implement normalized invited-address lookup, hashed one-time code challenges, email delivery, address lockout, brute-force protection, opaque visitor sessions, and per-request room/membership revalidation in `apps/data_rooms/lib/Service/VisitorAuthenticationService.php` and `apps/data_rooms/lib/Controller/PublicAuthenticationController.php`.
- [ ] T018 [US2] Implement current NDA presentation and acceptance recording plus authorized room tree, search, and content responses in `apps/data_rooms/lib/Service/NdaService.php`, `apps/data_rooms/lib/Service/RoomContentService.php`, and `apps/data_rooms/lib/Controller/PublicRoomController.php`; prune hidden folders before constructing every response.
- [ ] T019 [US2] After the provider decision in T008, implement the server-side renderer adapter, supported PDF/Office/image viewing, visitor-specific per-page watermarking, View-only download/print/selection restrictions, and Download-grant PDF/original-format delivery in `apps/data_rooms/lib/Service/DocumentRendererInterface.php`, `apps/data_rooms/lib/Service/DocumentDeliveryService.php`, and `apps/data_rooms/lib/Controller/PublicDocumentController.php`.
- [ ] T020 [US2] Implement visitor sign-in, code verification, NDA, room home, filtered folder tree, viewer, and download UI in `apps/data_rooms/src/views/VisitorSignIn.vue`, `apps/data_rooms/src/views/VisitorNda.vue`, `apps/data_rooms/src/views/VisitorRoom.vue`, and `apps/data_rooms/src/components/DocumentViewer.vue`; prevent visitor access to internal activity and participant surfaces.
- [ ] T021 [US2] Complete the independent two-bidder visitor journey in `apps/data_rooms/tests/Integration/VisitorAccessTest.php`, covering NDA renewal, direct hidden-file requests, personalized downloads, and revocation after membership/group removal or room closure.

**Checkpoint**: Invited visitors can read only granted content and their sessions stop when authorization changes.

---

## Phase 5: User Story 3 - Manage a bidder's own team (Priority: P2)

**Goal**: Let bidder leads invite and manage participants only within their own group while deal-team administrators can review membership and inviter history.

**Independent Test**: As a bidder lead, invite a participant, change their role, and remove them; confirm capacity enforcement and deal-team visibility of inviter history.

### Tests for User Story 3

- [ ] T022 [P] [US3] Add tests for participant capacity, own-group-only lead authority, invitation attribution, role changes, removal/session revocation, and administrator participant visibility in `apps/data_rooms/tests/Service/ParticipantManagementTest.php` and `apps/data_rooms/tests/Controller/ParticipantsControllerTest.php`.

### Implementation for User Story 3

- [ ] T023 [US3] Implement participant invitation, capacity checks, lead/member changes, removal and session revocation, common invitation email format, and inviter recording in `apps/data_rooms/lib/Service/ParticipantService.php` and `apps/data_rooms/lib/Controller/ParticipantsController.php`; enforce lead scope server-side.
- [ ] T024 [US3] Implement bidder lead self-service and deal-team participant/inviter views in `apps/data_rooms/src/views/Participants.vue` and `apps/data_rooms/src/components/ParticipantForm.vue`, showing only the participants visible to the current role.

**Checkpoint**: Bidder leads manage only their own group, and administrators can identify who invited each participant.

---

## Phase 6: User Story 4 - Track room activity and close a room (Priority: P2)

**Goal**: Give the deal team an auditable visitor activity view/export and reliable webhook delivery, with immediate room closure and controlled reopening.

**Independent Test**: Generate visitor events, review/export them as the deal team, verify a configured webhook receives supported events, then close and reopen the room and confirm visitor access changes accordingly.

### Tests for User Story 4

- [ ] T025 [P] [US4] Add tests for visitor event capture, authorized activity filtering and CSV export, webhook event schema/signature, test response sanitization, retry limits, and close/reopen access behavior in `apps/data_rooms/tests/Service/RoomActivityTest.php`, `apps/data_rooms/tests/Service/WebhookDeliveryTest.php`, and `apps/data_rooms/tests/Controller/ActivityControllerTest.php`.

### Implementation for User Story 4

- [ ] T026 [US4] Implement room-scoped sign-in, NDA, document/page view, download, and closure event recording; authorized filtering and CSV export in `apps/data_rooms/lib/Service/RoomActivityService.php` and `apps/data_rooms/lib/Controller/ActivityController.php`.
- [ ] T027 [US4] Implement one-per-room webhook configuration, optional encrypted signing secret, sanitized test request result, queued delivery, persisted status, and bounded retries in `apps/data_rooms/lib/Service/ActivityWebhookService.php`, `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php`, and `apps/data_rooms/lib/Controller/WebhookController.php`; apply the destination and redirect policy agreed in T008.
- [ ] T028 [US4] Wire lifecycle and participant actions to activity/webhook events and critical-action audit records in `apps/data_rooms/lib/Listener/RoomEventListener.php`, `apps/data_rooms/lib/Service/AuditService.php`, and the relevant room, group, grant, participant, settings, and webhook controllers.
- [ ] T029 [US4] Implement deal-team activity filtering, CSV export, webhook configuration/test status, and close/reopen controls in `apps/data_rooms/src/views/Activity.vue`, `apps/data_rooms/src/views/WebhookSettings.vue`, and `apps/data_rooms/src/components/RoomStateControls.vue`.
- [ ] T030 [US4] Complete the independent activity, webhook retry, and closure journey in `apps/data_rooms/tests/Integration/RoomActivityAndLifecycleTest.php`, including visitor denial from activity routes and access revocation on closure.

**Checkpoint**: Deal teams can inspect visitor activity, inspect webhook outcomes, and end or restore room access.

---

## Phase 7: User Story 5 - Cite and export the room index (Priority: P3)

**Goal**: Let editors order room content and provide each internal user or bidder with an index and export containing only content they can access.

**Independent Test**: Reorder nested files, confirm hierarchical numbers and metadata update, and download PDF/XLSX indexes internally and as visitors with no hidden entries or numbering gaps.

### Tests for User Story 5

- [ ] T031 [P] [US5] Add tests for ordering, hierarchical numbering after visibility pruning, metadata, role restrictions, and identical authorized content across on-screen and PDF/XLSX output in `apps/data_rooms/tests/Service/RoomIndexServiceTest.php` and `apps/data_rooms/tests/Controller/RoomIndexControllerTest.php`.

### Implementation for User Story 5

- [ ] T032 [US5] Implement editor-controlled folder/document ordering and the shared authorized index builder in `apps/data_rooms/lib/Service/RoomOrderService.php` and `apps/data_rooms/lib/Service/RoomIndexService.php`; assign numbers only after pruning nodes denied by `AccessPolicy`.
- [ ] T033 [US5] After the provider/export decision in T008, implement PDF and XLSX index exports from the shared authorized index data in `apps/data_rooms/lib/Service/RoomIndexExportService.php` and `apps/data_rooms/lib/Controller/RoomIndexController.php`.
- [ ] T034 [US5] Implement internal and visitor index display, editor reorder controls, and PDF/XLSX export actions in `apps/data_rooms/src/views/RoomIndex.vue` and `apps/data_rooms/src/components/RoomOrderEditor.vue` using the same authorized index response.
- [ ] T035 [US5] Complete the independent ordering and index export journey in `apps/data_rooms/tests/Integration/RoomIndexTest.php` for both an internal user and visitors in groups with different grants.

**Checkpoint**: Room index display and exports reflect current ordering and the requesting user's authorized view.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate integration across all stories and meet repository runtime requirements.

- [ ] T036 [P] Validate OCS envelopes, public route response schemas, role scopes, and documented request/response behavior against `specs/001-data-rooms/contracts/openapi.yaml` in `apps/data_rooms/tests/Integration/ApiContractTest.php`.
- [ ] T037 Run the PHP autoloader checker for the new app after adding PHP files using `build/autoloaderchecker.sh` from the repository root.
- [ ] T038 Validate the complete feature against the live-instance scenarios in `specs/001-data-rooms/quickstart.md`, including two bidder groups, all content surfaces, mail, audit history, scheduled transitions, rendering/export provider, and webhook retries; record any implementation gaps in the app's test or issue workflow.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 establish app and frontend entry points.
- **Foundational (Phase 2)**: Depends on setup; T003-T007 block all stories. T008 is an external maintainer decision gate required before renderer/export and outbound HTTP implementation.
- **User Stories (Phases 3-7)**: Depend on shared persistence and authorization. The P1 stories (US1 and US2) can proceed in parallel after the foundation, subject to T008 for US2 delivery. US3 and US4 can proceed after the foundation; US4 consumes events emitted by US1-US3 and needs those integrations before its end-to-end checkpoint. US5 can proceed after the foundation and T008, and uses the shared access policy.
- **Polish (Phase 8)**: Depends on all stories selected for delivery; live-instance validation requires a configured Nextcloud Server 36 environment and the agreed renderer/export provider.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. It establishes rooms, groups, grants, roles, and room lifecycle.
- **US2 (P1)**: Starts after Phase 2. It uses US1 room/group/grant configuration; implementation can proceed against those service contracts, but integrated validation requires US1 and the T008 renderer decision.
- **US3 (P2)**: Starts after Phase 2 and integrates participant management with groups created in US1 and visitor authentication in US2.
- **US4 (P2)**: Starts after Phase 2; event capture can be built independently, while integrated activity/webhook validation depends on event producers in US1-US3.
- **US5 (P3)**: Starts after Phase 2; uses the access policy from foundation and ordering permissions from US1. PDF/XLSX output depends on T008.

### Within Each User Story

- Write the story's behavior tests before implementing its services and controllers.
- Implement server-side authorization before UI controls or file delivery.
- Complete service/controller behavior before the corresponding UI and integration journey.
- Keep visitor content filtering shared across tree, search, index, viewer, and download paths.

### Parallel Opportunities

- T002 can proceed alongside T001 once app conventions are known; T003 and T005 can be split by files after app registration exists.
- T009 through T016 and T022, T025, and T031 are story-focused tests and can be prepared in parallel against the documented contracts.
- After the foundation, US1 and US2 have parallel service/UI work where they do not edit the same files; US3 can proceed alongside those stories after participant service boundaries are agreed.
- Within US4, activity querying/UI and webhook delivery can proceed in parallel after event schema and persistence are established.
- Within US5, ordering/index construction and frontend display can proceed in parallel after service response shape is agreed; PDF/XLSX export waits for T008.

## Parallel Example: User Story 1

```text
Task: T009 Add room, grant, and role behavior tests in apps/data_rooms/tests/Service/ and apps/data_rooms/tests/Controller/.
Task: T013 Implement the room configuration views in apps/data_rooms/src/views/ and apps/data_rooms/src/components/ against the documented room and grant contract.
```

## Parallel Example: User Story 2

```text
Task: T015 Add visitor authentication and content authorization tests in apps/data_rooms/tests/Service/ and apps/data_rooms/tests/Controller/.
Task: T020 Implement visitor sign-in and room surfaces in apps/data_rooms/src/views/ and apps/data_rooms/src/components/ against the public API contract.
```

## Parallel Example: User Story 3

```text
Task: T022 Add participant authority, capacity, and inviter-attribution tests in apps/data_rooms/tests/.
Task: T024 Implement role-specific participant views in apps/data_rooms/src/views/ and apps/data_rooms/src/components/ against the participant API contract.
```

## Parallel Example: User Story 4

```text
Task: T026 Implement activity capture, filtering, and CSV export in the activity service/controller files.
Task: T027 Implement webhook configuration and queued delivery in the webhook service/job/controller files.
```

## Parallel Example: User Story 5

```text
Task: T032 Implement authorized order and index construction in apps/data_rooms/lib/Service/.
Task: T034 Implement index display and reorder controls in apps/data_rooms/src/views/ and apps/data_rooms/src/components/ against the index contract.
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases, including agreement on the external renderer/export and webhook decisions needed for later delivery work.
2. Complete US1 and its independent configuration journey.
3. Validate room creation, role boundaries, group grants, preview, and source-folder preservation on a live instance.
4. Deliver US2 next to provide the secure visitor access that makes the configured room useful.

### Incremental Delivery

1. Deliver US1 room configuration as the initial internal MVP.
2. Add US2 visitor access and document delivery; validate each bidder group independently.
3. Add US3 bidder-led team management and US4 activity/closure capabilities.
4. Add US5 index ordering and exports after provider decisions are confirmed.

### Parallel Team Strategy

1. Complete shared app setup, schema, and authorization together.
2. Split US1 room management and US2 visitor authentication/content work across separate owners after the shared service contracts are agreed.
3. Assign US3 participant management and US4 activity/webhook work independently, then integrate their event and participant boundaries.
4. Complete US5 using the shared access and content-ordering services.

## Notes

- [P] marks tasks that can be done independently in different files after prerequisites are met.
- Story labels map directly to the prioritized scenarios in `specs/001-data-rooms/spec.md`.
- Keep all visitor access checks server-side and before file reads, and preserve the source folder and files.
- Do not implement conversion/export or webhook egress policy until the decisions in T008 are resolved.
- Every new PHP file must retain the repository SPDX header and be covered by the app behavior tests; run the autoloader checker before handoff.
