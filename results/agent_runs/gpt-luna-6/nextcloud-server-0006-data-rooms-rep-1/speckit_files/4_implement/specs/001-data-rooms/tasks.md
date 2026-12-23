---
description: "Task list for the Data Rooms feature"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md

**Tests**: Included because the implementation plan and quickstart specify PHPUnit and Vitest behavior coverage.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app structure and wire its server and client entry points.

- [x] T001 Create the Data Rooms app manifest, navigation metadata, and disabled-by-default app registration in `apps/data_rooms/appinfo/info.xml`
- [x] T002 Register deal-team and visitor route namespaces from the API contract in `apps/data_rooms/appinfo/routes.php`
- [x] T003 Add the Vue 3 app entry point and Vite build integration in `apps/data_rooms/src/main.ts` and `apps/data_rooms/vite.config.ts`
- [x] T004 Add the authenticated app bootstrap template and mount target in `apps/data_rooms/templates/main.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistent storage, Files adapters, authorization primitives, and shared service registration before story work.

- [x] T005 Create the initial app migration for room, membership, grant, visitor, NDA, index, activity, destination, and outbox tables in `apps/data_rooms/lib/Migration/Version0001Date20261222000000.php`
- [x] T006 Implement query-builder mappers for app-owned records and transaction boundaries in `apps/data_rooms/lib/Db/`
- [x] T007 Register shared Files, configuration, mail, audit, crypto, and HTTP client services in `apps/data_rooms/lib/AppInfo/Application.php`
- [x] T008 Implement a Files node adapter that resolves source nodes in the recorded account/mount context in `apps/data_rooms/lib/Service/RoomSourceService.php`
- [x] T009 Implement shared deal-team role and room-membership authorization helpers in `apps/data_rooms/lib/Service/RoomPermissionService.php`
- [x] T010 Implement a common audit event publisher for room lifecycle and administrative actions in `apps/data_rooms/lib/Service/RoomAuditService.php`
- [x] T011 Register scheduled room-transition, cleanup, index-reconciliation, and delivery jobs in `apps/data_rooms/appinfo/info.xml`
- [x] T012 Add shared service and migration tests for app registration, transaction rollback, and mapper persistence in `apps/data_rooms/tests/Migration/Version0001Date20261222000000Test.php` and `apps/data_rooms/tests/Db/`

**Checkpoint**: The app loads, persists records, resolves Files nodes, and has reusable server-side authorization and audit primitives.

---

## Phase 3: User Story 1 - Create and configure a room (Priority: P1)

**Goal**: Create a room from an existing folder, configure its team and bidder groups, grant folder access, preview each group's effective contents, and manage room state.

**Independent Test**: Create a room from an owned folder and a shared folder, assign different grants to two groups, preview both, and verify the source remains in place, the folder cannot be reused, and schedule/manual state changes take effect.

### Tests for User Story 1

- [x] T013 [P] [US1] Add room creation, source uniqueness/nesting, ownership, deletion, and schedule service tests in `apps/data_rooms/tests/Service/RoomServiceTest.php`
- [x] T014 [P] [US1] Add inherited, overridden, removed, and absent grant access tests in `apps/data_rooms/tests/Service/FolderGrantServiceTest.php`
- [x] T015 [P] [US1] Add room, group, team, grant, preview, and state API contract tests in `apps/data_rooms/tests/Controller/RoomControllerTest.php`
- [x] T016 [P] [US1] Add room creation, group setup, grant editing, and preview component tests in `apps/data_rooms/src/components/__tests__/RoomSetup.spec.ts`

### Implementation for User Story 1

- [x] T017 [P] [US1] Implement room and deal-team record mapping in `apps/data_rooms/lib/Db/RoomMapper.php` and `apps/data_rooms/lib/Db/DealTeamMemberMapper.php`; enforce `Room.id`, `Room.public_id`, `Room.name`, `Room.source_user_id`, `Room.source_file_id`, `Room.owner_user_id`, `Room.state`, `Room.time_zone`, `Room.opens_at_utc`, `Room.deadline_at_utc`, `Room.current_nda_version_id`, `Room.watermark_template`, `Room.created_at`, `Room.updated_at`, and `Deal team membership.id`, `Deal team membership.room_id`, `Deal team membership.user_id`, `Deal team membership.role`, `Deal team membership.created_at`, `Deal team membership.created_by_user_id` rules from `data-model.md`
- [x] T018 [US1] Implement room creation, source-folder validation, non-nesting checks, ownership transfer, manual state changes, deletion, and scheduled transition behavior in `apps/data_rooms/lib/Service/RoomService.php`; enforce `Room.source_file_id`, `Room.owner_user_id`, `Room.state`, `Room.time_zone`, `Room.opens_at_utc`, and `Room.deadline_at_utc` rules from `data-model.md`
- [x] T019 [US1] Implement deal-team membership and owner-role management in `apps/data_rooms/lib/Service/DealTeamService.php`; enforce `Deal team membership.id`, `Deal team membership.room_id`, `Deal team membership.user_id`, `Deal team membership.role`, `Deal team membership.created_at`, `Deal team membership.created_by_user_id`, unique `(room_id, user_id)`, ownership, and prior-owner membership rules from `data-model.md`
- [x] T020 [US1] Implement bidder-group creation, normalized name uniqueness, maximum group count, and group removal cleanup in `apps/data_rooms/lib/Service/BidderGroupService.php`; enforce `Bidder group.id`, `Bidder group.room_id`, `Bidder group.name`, `Bidder group.created_at`, `Bidder group.created_by_user_id`, `Bidder group.deleted_at`, and configured maximum rules from `data-model.md`
- [x] T021 [US1] Implement most-specific-ancestor grant resolution and grant mutation in `apps/data_rooms/lib/Service/FolderGrantService.php`; enforce `Folder grant.id`, `Folder grant.room_id`, `Folder grant.group_id`, `Folder grant.folder_file_id`, `Folder grant.permission`, `Folder grant.created_at`, `Folder grant.created_by_user_id`, `Folder grant.updated_at`, uniqueness, inheritance, and denial rules from `data-model.md`
- [x] T022 [US1] Implement deal-team room, group, team, grant, preview, and state endpoints from `contracts/http-api.md` in `apps/data_rooms/lib/Controller/RoomController.php`
- [x] T023 [US1] Implement server-filtered group tree, search, and preview responses in `apps/data_rooms/lib/Service/RoomPreviewService.php`; omit denied items and ungranted ancestor names
- [x] T024 [US1] Implement scheduled open/deadline transitions and due-time checks in `apps/data_rooms/lib/BackgroundJob/TransitionRoomsJob.php`; use each room's configured timezone and UTC instants from `data-model.md`
- [x] T025 [P] [US1] Implement the room dashboard, creation flow with Files folder picker, deal-team editor, group/grant editor, and group preview in `apps/data_rooms/src/views/RoomsView.vue` and `apps/data_rooms/src/components/RoomCreateForm.vue`
- [x] T026 [US1] Connect room setup components to the deal-team API and display validation/state errors in `apps/data_rooms/src/services/rooms.ts`

**Checkpoint**: Deal-team users can create and configure a room without copying files, preview each bidder group's effective view, and control room state.

---

## Phase 4: User Story 2 - Join a room and review granted documents (Priority: P1)

**Goal**: Authenticate invited visitors by one-time email code, require current NDA acceptance, and deliver only grant-authorized watermarked document views and downloads.

**Independent Test**: Sign in as visitors in two groups, accept the NDA, browse/search/open granted and denied entries, and verify session revocation and visitor-specific watermarks on pages and eligible downloads.

### Tests for User Story 2

- [x] T027 [P] [US2] Add code expiry, one-time use, generic confirmation, lockout, session, and NDA-version behavior tests in `apps/data_rooms/tests/Service/VisitorAuthenticationServiceTest.php`
- [x] T028 [P] [US2] Add access-denial tests for tree, search, direct entry/page/download requests, closed rooms, removed visitors, and unaccepted NDA in `apps/data_rooms/tests/Service/RoomAccessServiceTest.php`
- [x] T029 [P] [US2] Add page watermark, unsupported file card, and watermarked download tests in `apps/data_rooms/tests/Service/RoomDocumentRendererTest.php`
- [x] T030 [P] [US2] Add visitor sign-in, NDA, tree, document, and download page component tests in `apps/data_rooms/src/views/__tests__/VisitorRoomView.spec.ts`

### Implementation for User Story 2

- [x] T031 [US2] Implement keyed code hashing, ten-minute expiry, single-use consumption, per-address five-failure/fifteen-minute lockout, and indistinguishable code-request responses in `apps/data_rooms/lib/Service/VisitorCodeService.php`; enforce `Code record.id`, `Code record.room_id`, `Code record.normalized_email`, `Code record.code_hash`, `Code record.expires_at`, `Code record.consumed_at`, `Code record.created_at`, `Attempt state.room_id`, `Attempt state.normalized_email`, `Attempt state.failed_attempt_count`, `Attempt state.window_started_at`, `Attempt state.locked_until`, and `Attempt state.updated_at` rules from `data-model.md`
- [x] T032 [US2] Implement invitation email delivery and Nextcloud brute-force protection for public code endpoints in `apps/data_rooms/lib/Service/VisitorMailService.php` and `apps/data_rooms/lib/Controller/VisitorController.php`
- [x] T033 [US2] Implement opaque hashed visitor sessions, secure cookie handling, 12-hour expiry, and revocation on room/group/member state changes in `apps/data_rooms/lib/Service/VisitorSessionService.php`; enforce `Visitor session.id`, `Visitor session.visitor_id`, `Visitor session.room_id`, `Visitor session.session_token_hash`, `Visitor session.created_at`, `Visitor session.expires_at`, `Visitor session.revoked_at`, and `Visitor session.last_seen_at` rules from `data-model.md`
- [x] T034 [US2] Implement immutable NDA version creation and acceptance recording with visitor address snapshot and stale-version rejection in `apps/data_rooms/lib/Service/NdaService.php`; enforce `NDA version.id`, `NDA version.room_id`, `NDA version.version_number`, `NDA version.body`, `NDA version.created_by_user_id`, `NDA version.created_at`, `Acceptance.id`, `Acceptance.room_id`, `Acceptance.visitor_id`, `Acceptance.nda_version_id`, `Acceptance.accepted_at`, and `Acceptance.visitor_email_snapshot`, plus unique `(visitor_id, nda_version_id)`, from `data-model.md`
- [x] T035 [US2] Implement the central visitor authorization check for room state, membership, session, current NDA, source availability, and effective grant before node reads or cache lookup in `apps/data_rooms/lib/Service/RoomAccessService.php`
- [x] T036 [US2] Implement visitor sign-in, session, NDA acceptance, me, tree, search, and logout endpoints from `contracts/http-api.md` in `apps/data_rooms/lib/Controller/VisitorController.php`
- [x] T037 [US2] Implement authorized room document resolution, file cards, and visitor-specific page rendering with diagonal watermark in `apps/data_rooms/lib/Service/RoomDocumentRenderer.php`; enforce `Room.watermark_template` and render-cache identity rules from `data-model.md`
- [x] T038 [US2] Implement grant-checked downloads, PDF/Office watermarked PDF conversion, and original-format downloads for other supported types in `apps/data_rooms/lib/Service/RoomDownloadService.php`
- [x] T039 [US2] Implement visitor routes, sign-in/code forms, NDA acceptance, authorized document tree, room viewer, and print/text-selection restrictions in `apps/data_rooms/src/views/VisitorRoomView.vue`
- [x] T040 [US2] Implement authorized page loading, viewer heartbeat requests, and download actions in `apps/data_rooms/src/services/visitorRoom.ts`

**Checkpoint**: Invited visitors can access only their group's currently granted content after sign-in and NDA acceptance, with server-applied watermarks and immediate authorization revocation.

---

## Phase 5: User Story 3 - Manage a bidder's team (Priority: P2)

**Goal**: Let bidder leads invite, promote, demote, and remove participants in their own group while the deal team can inspect all participants and inviter details.

**Independent Test**: As a bidder lead, invite a colleague, change lead/member roles, remove a participant, hit the configured limit, and verify the deal-team participant list and group isolation.

### Tests for User Story 3

- [x] T041 [P] [US3] Add participant invite, group privacy, role change, reassignment, removal, session revocation, and transactional limit tests in `apps/data_rooms/tests/Service/ParticipantServiceTest.php`
- [x] T042 [P] [US3] Add participant API role-boundary and inviter-detail tests in `apps/data_rooms/tests/Controller/ParticipantControllerTest.php`
- [x] T043 [P] [US3] Add bidder lead participant-management component tests in `apps/data_rooms/src/components/__tests__/ParticipantList.spec.ts`

### Implementation for User Story 3

- [x] T044 [US3] Implement transactional participant invitations, normalized-email uniqueness, group reassignment, role changes, removals, and session invalidation in `apps/data_rooms/lib/Service/ParticipantService.php`; enforce `Visitor participant.id`, `Visitor participant.room_id`, `Visitor participant.group_id`, `Visitor participant.email`, `Visitor participant.normalized_email`, `Visitor participant.role`, `Visitor participant.invited_by_type`, `Visitor participant.invited_by_user_id`, `Visitor participant.invited_by_visitor_id`, `Visitor participant.invited_at`, `Visitor participant.removed_at`, one-group-per-email, and configured participant-limit rules from `data-model.md`
- [x] T045 [US3] Implement lead-scoped group operations and deal-team participant listing with inviter details in `apps/data_rooms/lib/Controller/ParticipantController.php`
- [x] T046 [US3] Implement participant invitation messages through the shared visitor sign-in flow in `apps/data_rooms/lib/Service/ParticipantInvitationService.php`
- [x] T047 [US3] Implement bidder-group participant list, invite form, role controls, removal confirmation, and participant-limit feedback in `apps/data_rooms/src/components/ParticipantList.vue`
- [x] T048 [US3] Connect participant management UI to the deal-team and visitor participant endpoints in `apps/data_rooms/src/services/participants.ts`

**Checkpoint**: Bidder leads can manage only their own group, removed or reassigned participants lose existing access, and the deal team can audit inviter details across groups.

---

## Phase 6: User Story 4 - Cite and monitor room activity (Priority: P2)

**Goal**: Maintain ordered citations and filtered exports, record attributable visitor activity, and deliver configured room events to a secured CRM destination.

**Independent Test**: Reorder indexed contents, download PDF/XLSX indexes, perform visitor actions, filter/export activity as deal team, and send a test event to the configured destination.

### Tests for User Story 4

- [x] T049 [P] [US4] Add index reconciliation, depth-first numbering, reorder, upload-date, and grant-filtering tests in `apps/data_rooms/tests/Service/RoomIndexServiceTest.php`
- [x] T050 [P] [US4] Add activity attribution, role visibility, CSV filters, and page-time cap tests in `apps/data_rooms/tests/Service/RoomActivityServiceTest.php`
- [x] T051 [P] [US4] Add destination validation, DNS pinning, HMAC signature, response bounds, retry, and test-event tests in `apps/data_rooms/tests/Service/ActivityDeliveryServiceTest.php`
- [x] T052 [P] [US4] Add index reorder and activity dashboard component tests in `apps/data_rooms/src/views/__tests__/RoomIndexView.spec.ts` and `apps/data_rooms/src/views/__tests__/RoomActivityView.spec.ts`

### Implementation for User Story 4

- [x] T053 [US4] Implement room tree reconciliation, sibling ordering, deterministic depth-first citations, and index refresh on content/name/etag changes in `apps/data_rooms/lib/Service/RoomIndexService.php`; enforce `Room index entry.id`, `Room index entry.room_id`, `Room index entry.node_file_id`, `Room index entry.parent_file_id`, `Room index entry.node_type`, `Room index entry.sibling_position`, `Room index entry.name_snapshot`, `Room index entry.size_snapshot`, `Room index entry.uploaded_at_snapshot`, `Room index entry.etag_snapshot`, `Room index entry.index_generation`, and `Room index entry.updated_at` rules from `data-model.md`
- [x] T054 [US4] Implement deal-team index retrieval and validated reorder operations in `apps/data_rooms/lib/Controller/RoomIndexController.php`; reject nodes outside the source tree
- [x] T055 [US4] Implement visitor grant-filtered index rows and PDF/XLSX index export generation in `apps/data_rooms/lib/Service/RoomIndexExportService.php`
- [x] T056 [US4] Implement append-only activity persistence, visitor/group/document attribution, deal-team filters, and CSV export in `apps/data_rooms/lib/Service/RoomActivityService.php`; enforce `Activity event.id`, `Activity event.room_id`, `Activity event.event_type`, `Activity event.visitor_id`, `Activity event.group_id`, `Activity event.node_file_id`, `Activity event.index_number`, `Activity event.occurred_at_utc`, `Activity event.duration_ms`, and bounded `Activity event.metadata` rules from `data-model.md`
- [x] T057 [US4] Implement page-time heartbeats that require a visible/focused client interval, accept valid View grants, and cap each server interval at 30 seconds in `apps/data_rooms/lib/Controller/RoomActivityController.php`
- [x] T058 [US4] Implement activity query and CSV export endpoints with deal-team checks and no visitor route exposure in `apps/data_rooms/lib/Controller/RoomActivityController.php`
- [x] T059 [US4] Implement destination storage, secret encryption, private-network validation, DNS pinning, redirect rejection, bounded requests, and HMAC-SHA256 delivery signing in `apps/data_rooms/lib/Service/ActivityDestinationService.php`; enforce `Activity destination.room_id`, `Activity destination.url`, `Activity destination.encrypted_secret`, `Activity destination.updated_by_user_id`, `Activity destination.updated_at`, `Delivery outbox.id`, `Delivery outbox.room_id`, `Delivery outbox.activity_event_id`, `Delivery outbox.payload_snapshot`, `Delivery outbox.state`, `Delivery outbox.attempt_count`, `Delivery outbox.next_attempt_at`, `Delivery outbox.last_http_status`, `Delivery outbox.last_response_excerpt`, `Delivery outbox.last_error`, `Delivery outbox.created_at`, and `Delivery outbox.delivered_at` rules from `data-model.md`
- [x] T060 [US4] Implement queued outbox retry handling and destination test-event status/response reporting in `apps/data_rooms/lib/BackgroundJob/DeliverActivityEventsJob.php` and `apps/data_rooms/lib/Controller/ActivityDestinationController.php`
- [x] T061 [P] [US4] Implement index ordering, PDF/XLSX export actions, activity filters/export, and destination configuration/test controls in `apps/data_rooms/src/views/RoomIndexView.vue` and `apps/data_rooms/src/views/RoomActivityView.vue`
- [x] T062 [US4] Connect index, activity, and destination views to the deal-team API in `apps/data_rooms/src/services/roomReporting.ts`

**Checkpoint**: Deal-team users can cite current room contents and review/export activity; visitor index data is grant-filtered and configured event delivery is bounded and authenticated.

---

## Phase 7: User Story 5 - Set instance defaults (Priority: P3)

**Goal**: Let instance and delegated administrators enable Data Rooms, configure eligibility and defaults, and record settings changes in administrative audit history.

**Independent Test**: Confirm the feature starts disabled, enable it and set creation eligibility and limits, verify eligible/ineligible room creation and invitation behavior, and inspect the administrative audit history.

### Tests for User Story 5

- [x] T063 [P] [US5] Add disabled-default, eligibility, setting persistence, limit, delegated-admin, and audit event tests in `apps/data_rooms/tests/Service/RoomSettingsServiceTest.php`
- [x] T064 [P] [US5] Add administrator settings page behavior tests in `apps/data_rooms/src/components/__tests__/RoomAdminSettings.spec.ts`

### Implementation for User Story 5

- [x] T065 [US5] Implement instance settings persistence and defaults for feature enablement, eligible groups, watermark, participant limit, group maximum, and sender name in `apps/data_rooms/lib/Service/RoomSettingsService.php`; enforce `Instance settings.feature enabled`, `Instance settings.room-creation eligibility`, `Instance settings.default watermark template`, `Instance settings.default participant limit`, `Instance settings.maximum bidder groups`, and `Instance settings.visitor code sender name` definitions and current-limit behavior from `data-model.md`
- [x] T066 [US5] Implement admin and delegated-admin settings endpoints and publish audit events for every settings update in `apps/data_rooms/lib/Settings/Admin/RoomSettings.php` and `apps/data_rooms/lib/Controller/RoomSettingsController.php`
- [x] T067 [US5] Enforce the feature-enabled flag and creation eligibility in room creation and all room entry points in `apps/data_rooms/lib/Service/RoomAvailabilityService.php`
- [x] T068 [US5] Implement the administrator settings form for enablement, eligibility groups, defaults, limits, and sender name in `apps/data_rooms/src/views/RoomAdminSettings.vue`
- [x] T069 [US5] Connect administrator settings controls to settings endpoints and validation messages in `apps/data_rooms/src/services/roomSettings.ts`

**Checkpoint**: Authorized administrators can enable the feature and change supported defaults, with eligibility and limits enforced server-side and updates audited.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete security and cross-story validation on the planned Nextcloud environment.

- [x] T070 [P] Update the Data Rooms live-instance validation steps and prerequisites in `specs/001-data-rooms/quickstart.md` to match the implemented routes, configuration, conversion tools, exports, and webhook behavior
- [ ] T071 Run `./build/autoloaderchecker.sh` after all PHP files have been added and resolve any reported autoloading errors
- [ ] T072 Run PHP app tests and the app Vue/Vitest suite using the commands in `specs/001-data-rooms/quickstart.md`, then validate the complete visitor and deal-team scenarios on a live Nextcloud Server 36 instance
- [x] T073 Verify every visitor list, search, index, export, direct document/page/download, and cached-render path applies current room state, membership, NDA, and grant checks before returning content in `apps/data_rooms/lib/Service/RoomAccessService.php`
- [x] T074 Verify deletion removes all room-owned records and visitor access while preserving the source Files node in `apps/data_rooms/lib/Service/RoomService.php`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish the app entry points first.
- **Foundational (Phase 2)**: Depends on Setup and blocks all story implementation.
- **User Stories (Phases 3-7)**: Depend on the shared app, persistence, Files adapter, permission helpers, and audit service.
- **Polish (Phase 8)**: Depends on the stories selected for delivery; T071-T074 require all implemented PHP and runtime behavior to be present.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides rooms, deal-team roles, bidder groups, grants, preview, and room state.
- **US2 (P1)**: Starts after Phase 2 and consumes US1 rooms, groups, and grants. Visitor document access depends on US1's grant resolver and room source context.
- **US3 (P2)**: Depends on US1 groups and US2 visitor identity/session revocation. Participant APIs can be developed after the shared models exist, but complete behavior requires both.
- **US4 (P2)**: Depends on US1 room tree/grants and US2 visitor identity. The index/export and activity destination work can proceed in parallel once those service contracts stabilize.
- **US5 (P3)**: Depends on the shared settings/audit registration from Phase 2; its feature gate must be enabled before end-to-end room creation can be exercised.

### Within Each User Story

- Write and run the story tests before implementation; test and implementation tasks on separate files can proceed in parallel.
- Complete persistence/service behavior before controller wiring; complete server APIs before UI integration.
- All direct visitor content operations must use the same server-side authorization service before file resolution or cache reads.

### Parallel Opportunities

- Phase 1 tasks T001-T004 target separate app entry files and can proceed in parallel.
- Foundation T008-T010 can proceed in parallel after the app container skeleton exists; mapper/migration tasks precede dependent service work.
- US1 tests T013-T016 can proceed in parallel; service tasks T018-T021 touch separate services after T017 persistence is ready; T025 UI structure can proceed alongside server implementation.
- US2 tests T027-T030 can proceed in parallel; code, session, and NDA services T031-T034 are separate work areas; viewer and download services can proceed after T035 authorization is defined.
- US3 tests T041-T043 can proceed in parallel; UI component work can proceed alongside participant service/controller work after API shapes are agreed.
- US4 tests T049-T052 can proceed in parallel; index, activity, and delivery services use separate files and can proceed in parallel after shared persistence; reporting UI can proceed alongside those services.
- US5 tests T063-T064 can proceed in parallel; settings service, controller, and UI work can proceed in parallel after the settings contract is agreed.
- The user stories are not all independent in delivery: US2 needs US1 grants, US3 needs US2 visitor identity, and US4 needs US1 room contents plus US2 visitor identity.

## Parallel Example: User Story 1

```bash
# Run the independent story tests together:
Task: "Room creation, ownership, deletion, and schedule tests in apps/data_rooms/tests/Service/RoomServiceTest.php"
Task: "Grant inheritance and override tests in apps/data_rooms/tests/Service/FolderGrantServiceTest.php"
Task: "Room API contract tests in apps/data_rooms/tests/Controller/RoomControllerTest.php"

# After room persistence is ready, implement independent domain services:
Task: "Implement deal-team membership in apps/data_rooms/lib/Service/DealTeamService.php"
Task: "Implement bidder-group operations in apps/data_rooms/lib/Service/BidderGroupService.php"
Task: "Implement folder grant resolution in apps/data_rooms/lib/Service/FolderGrantService.php"
```

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete US1 for room creation, bidder groups, grants, preview, and scheduling.
3. Include the minimum US5 enablement and eligibility settings before validating the MVP, because the feature ships disabled.
4. Validate room behavior independently, including source-folder preservation and the server-side access boundary.

### Incremental Delivery

1. Deliver the configured room foundation (US1 plus the minimum US5 enablement needed to turn it on).
2. Add visitor sign-in, NDA, watermarked viewing, and downloads (US2).
3. Add bidder-led participant management (US3).
4. Add stable index, activity exports, and CRM delivery (US4).
5. Complete the remaining administrator defaults and audit behavior (US5).

### Maintainer Alignment Prerequisite

Before implementation begins, open the maintainer discussion recommended by `plan.md` to align on visitor identity/session boundaries, document-rendering prerequisites, and private-network CRM delivery policy.

## Notes

- Every task has a sequential ID and an exact implementation or test path; `[P]` marks work that can proceed independently without conflicting file edits.
- Story labels identify the user story served; setup, foundational, and polish tasks intentionally have no story label.
- Data-model field constraints are cited in implementing tasks as `data-model.md` plus the exact entity and field name.
- Tasks include behavior tests because `plan.md` and `quickstart.md` specify PHPUnit/Vitest coverage and live-instance validation.
