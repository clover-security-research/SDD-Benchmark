---

description: "Task list for implementing Data Rooms"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Include automated tests because the design defines PHPUnit and Vitest validation and the repository requires tests for changed logic. Validate runtime behavior on a live Nextcloud 36 instance before submission.

**Organization**: Tasks are grouped by user story to support incremental delivery. The initial schema and shared authorization boundary are foundational.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other ready tasks because it changes separate files and has no unfinished dependency.
- **[Story]**: User story served by the task (`US1`–`US5`); setup, foundation, and polish tasks have no story label.
- Every task description names its implementation or test file path.

## Phase 1: Setup

**Purpose**: Align the high-risk integration assumptions and create the bundled app structure.

- [ ] T001 Review source-folder resolution for owned, shared, and Team folders and confirm page/full-PDF watermark capabilities on the target deployment; record the implementation decision and any maintainer alignment in `specs/001-data-rooms/research.md` before runtime implementation.
- [ ] T002 [P] Create the disabled-by-default bundled app metadata, bootstrap, route registration, and app entry points in `apps/data_rooms/appinfo/info.xml`, `apps/data_rooms/appinfo/app.php`, `apps/data_rooms/appinfo/routes.php`, and `apps/data_rooms/lib/AppInfo/Application.php`.
- [ ] T003 [P] Create the Vue/TypeScript app entry point and shared route shell in `apps/data_rooms/src/main.ts`, `apps/data_rooms/src/App.vue`, and `apps/data_rooms/src/router.ts`, using the repository's existing dependencies only.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish portable persistence, shared access checks, and common auditing needed by all stories.

**⚠️ Critical**: Complete this phase before implementing any user story.

- [ ] T004 [P] Add migration portability and schema constraint tests in `apps/data_rooms/tests/Db/MigrationTest.php`, covering the unique identities, enums, nullable fields, and bounded counters defined by `specs/001-data-rooms/data-model.md`.
- [ ] T005 Create portable app-owned tables and indexes in `apps/data_rooms/lib/Migration/Version000000Date20261222000000.php`; use `specs/001-data-rooms/data-model.md` as the canonical definition for `Room.id`, `Room.source_file_id`, `Room.source_owner_uid`, `Room.source_mount_id`, `Room.owner_uid`, `Room.name`, `Room.timezone`, `Room.opens_at`, `Room.deadline_at`, `Room.state`, `Room.current_nda_version_id`, `Room.created_at`, `Room.updated_at`, `Room.closed_at`; `RoomTeamMember.room_id`, `RoomTeamMember.user_uid`, `RoomTeamMember.role`, `RoomTeamMember.added_by_uid`, `RoomTeamMember.added_at`; `NdaVersion.id`, `NdaVersion.room_id`, `NdaVersion.version_number`, `NdaVersion.text`, `NdaVersion.created_by_uid`, `NdaVersion.created_at`; `BidderGroup.id`, `BidderGroup.room_id`, `BidderGroup.name`, `BidderGroup.deleted_at`; `Visitor.id`, `Visitor.room_id`, `Visitor.group_id`, `Visitor.email_normalized`, `Visitor.role`, `Visitor.invited_by_type`, `Visitor.invited_by_id`, `Visitor.invited_at`, `Visitor.accepted_at`, `Visitor.removed_at`; `EmailChallenge.id`, `EmailChallenge.room_id`, `EmailChallenge.visitor_id`, `EmailChallenge.email_normalized`, `EmailChallenge.code_hash`, `EmailChallenge.created_at`, `EmailChallenge.expires_at`, `EmailChallenge.used_at`, `EmailChallenge.failed_attempts`, `EmailChallenge.locked_until`; `VisitorSession.id`, `VisitorSession.visitor_id`, `VisitorSession.token_hash`, `VisitorSession.created_at`, `VisitorSession.expires_at`, `VisitorSession.revoked_at`; `NdaAcceptance.id`, `NdaAcceptance.visitor_id`, `NdaAcceptance.nda_version_id`, `NdaAcceptance.accepted_at`, `NdaAcceptance.email_at_acceptance`; `FolderGrant.id`, `FolderGrant.room_id`, `FolderGrant.group_id`, `FolderGrant.folder_file_id`, `FolderGrant.level`, `FolderGrant.created_by_uid`, `FolderGrant.created_at`; `RoomNodeOrder.room_id`, `RoomNodeOrder.parent_file_id`, `RoomNodeOrder.child_file_id`, `RoomNodeOrder.position`, `RoomNodeOrder.updated_by_uid`, `RoomNodeOrder.updated_at`; `ActivityEvent.id`, `ActivityEvent.room_id`, `ActivityEvent.group_id`, `ActivityEvent.visitor_id`, `ActivityEvent.event_type`, `ActivityEvent.document_file_id`, `ActivityEvent.document_index`, `ActivityEvent.page_number`, `ActivityEvent.duration_ms`, `ActivityEvent.occurred_at`; `ActivityIntegration.room_id`, `ActivityIntegration.url`, `ActivityIntegration.secret_ciphertext`, `ActivityIntegration.enabled`, `ActivityIntegration.updated_by_uid`, `ActivityIntegration.updated_at`; `WebhookDelivery.id`, `WebhookDelivery.room_id`, `WebhookDelivery.activity_event_id`, `WebhookDelivery.attempt_count`, `WebhookDelivery.next_attempt_at`, `WebhookDelivery.last_status`, `WebhookDelivery.last_response_excerpt`, `WebhookDelivery.delivered_at`, `WebhookDelivery.failed_at`; and `InstanceSettings.enabled`, `InstanceSettings.creator_group_allowlist`, `InstanceSettings.default_watermark_template`, `InstanceSettings.default_participant_limit`, `InstanceSettings.maximum_groups`, `InstanceSettings.invitation_sender_name`. Preserve the source folder and files.
- [ ] T006 [P] Add focused shared-policy tests in `apps/data_rooms/tests/Service/RoomAccessServiceTest.php` for denied draft/closed/expired/unavailable-source access, revoked membership, stale NDA acceptance, inherited grants, descendant overrides, and hidden ungranted siblings.
- [ ] T007 Implement the shared server-side room/content authorization policy in `apps/data_rooms/lib/Service/RoomAccessService.php`; centralize current room state/schedule, source availability, visitor membership/session/NDA, and deepest-folder-grant checks before any content metadata or bytes are returned, following `specs/001-data-rooms/research.md` and `specs/001-data-rooms/contracts/ocs-api.md`.
- [ ] T008 [P] Add the app service for emitting required `CriticalActionPerformedEvent` audit records in `apps/data_rooms/lib/Service/AuditService.php`, with room and instance setting changes kept separate from visitor activity as specified by `specs/001-data-rooms/research.md`.
- [ ] T009 [P] Add shared app configuration accessors and defaults in `apps/data_rooms/lib/Service/InstanceSettingsService.php`, including feature disabled on first install, creator-group policy, watermark template, participant limit, maximum groups, and invitation sender name from `specs/001-data-rooms/data-model.md`.

**Checkpoint**: App skeleton, portable schema, and shared access/audit services are ready for story work.

---

## Phase 3: User Story 1 - Create and prepare a room (Priority: P1) 🎯 MVP

**Goal**: Create a room around an existing accessible folder, configure the deal team and bidder groups, apply folder grants, preview group access, and control room preparation/lifecycle without moving source files.

**Independent Test**: Create a draft room from an owned or shared folder, add a deal-team member, create a bidder group, grant folders, preview the group, and verify source file IDs, paths, ownership, and bytes are unchanged.

### Tests for User Story 1

- [ ] T010 [P] [US1] Add room creation, uniqueness, ownership, scheduling, and deletion service tests in `apps/data_rooms/tests/Service/RoomManagementServiceTest.php`.
- [ ] T011 [P] [US1] Add group-limit, grant-inheritance, preview-redaction, role, room-team permission, and settings audit tests in `apps/data_rooms/tests/Service/RoomPreparationServiceTest.php`.
- [ ] T012 [P] [US1] Add OCS contract tests for room, team, group, grant, preview, lifecycle, and admin settings routes in `apps/data_rooms/tests/Controller/RoomControllerTest.php`, covering the operations and role gates in `specs/001-data-rooms/contracts/ocs-api.md`.

### Implementation for User Story 1

- [ ] T013 [P] [US1] Implement room, team, NDA-version, bidder-group, and folder-grant mappers in `apps/data_rooms/lib/Db/RoomMapper.php`, `apps/data_rooms/lib/Db/RoomTeamMemberMapper.php`, `apps/data_rooms/lib/Db/NdaVersionMapper.php`, `apps/data_rooms/lib/Db/BidderGroupMapper.php`, and `apps/data_rooms/lib/Db/FolderGrantMapper.php`.
- [ ] T014 [US1] Implement source-folder resolution and eligibility checks in `apps/data_rooms/lib/Service/SourceFolderService.php`, resolving accessible owned/shared/Team folders by canonical file identity and rejecting an existing or nested room root as required by `specs/001-data-rooms/data-model.md`.
- [ ] T015 [US1] Implement room create/update/delete, team role management, ownership transfer, NDA versioning, and scheduled/manual lifecycle transitions in `apps/data_rooms/lib/Service/RoomManagementService.php`; preserve source files on room deletion.
- [ ] T016 [US1] Implement bidder-group and group-limit operations in `apps/data_rooms/lib/Service/BidderGroupService.php`, enforcing the configured cap transactionally and hiding group details outside the deal team and that group.
- [ ] T017 [US1] Implement folder grant CRUD, deepest-ancestor permission resolution, room-tree filtering, and group preview in `apps/data_rooms/lib/Service/FolderGrantService.php` and `apps/data_rooms/lib/Service/RoomContentService.php`; call `RoomAccessService` before returning nodes or metadata.
- [ ] T018 [US1] Implement authenticated OCS room, team, group, grant, preview, lifecycle, and deletion actions in `apps/data_rooms/lib/Controller/RoomController.php`, `apps/data_rooms/lib/Controller/TeamController.php`, `apps/data_rooms/lib/Controller/GroupController.php`, and `apps/data_rooms/lib/Controller/GrantController.php`, and register paths in `apps/data_rooms/appinfo/routes.php` according to `specs/001-data-rooms/contracts/ocs-api.md`.
- [ ] T019 [P] [US1] Implement the instance administration settings screen and save/read actions in `apps/data_rooms/lib/Settings/AdminSettings.php`, `apps/data_rooms/lib/Controller/AdminSettingsController.php`, `apps/data_rooms/src/views/AdminSettings.vue`, and `apps/data_rooms/src/services/adminSettings.ts`; record each settings change through `AuditService`.
- [ ] T020 [P] [US1] Implement the room create and preparation screens for details, schedule, NDA, internal team, bidder groups, grants, and group preview in `apps/data_rooms/src/views/RoomCreate.vue`, `apps/data_rooms/src/views/RoomDetail.vue`, `apps/data_rooms/src/components/RoomTeamEditor.vue`, `apps/data_rooms/src/components/BidderGroupEditor.vue`, and `apps/data_rooms/src/components/FolderGrantEditor.vue`.
- [ ] T021 [US1] Register the eligible-folder create-room Files list action in `apps/data_rooms/lib/AppInfo/FilesActionProvider.php` and `apps/data_rooms/appinfo/app.php`, showing it only when the current account may create a room and the folder is not already inside one.
- [ ] T022 [US1] Implement scheduled room state persistence and closure-event enqueueing in `apps/data_rooms/lib/BackgroundJob/RoomLifecycleJob.php` and register the job in `apps/data_rooms/appinfo/info.xml`; request-time access checks must remain authoritative when cron is delayed.
- [ ] T023 [US1] Emit instance audit events for room creation, deletion, opening, closing, group creation/deletion, grant changes, and ownership/team administration in `apps/data_rooms/lib/Service/RoomManagementService.php`, `apps/data_rooms/lib/Service/BidderGroupService.php`, and `apps/data_rooms/lib/Service/FolderGrantService.php`.

**Checkpoint**: Internal users can prepare a room independently of visitor sign-in and verify the original files remain untouched.

---

## Phase 4: User Story 2 - Invite bidders and protect room access (Priority: P1)

**Goal**: Authenticate invited email visitors, require the current NDA, and restrict visitor listings and searches to their bidder group's grants.

**Independent Test**: Request a code for invited and uninvited addresses and compare responses; authenticate invited visitors in two groups, accept the NDA, and verify each sees only its permitted folders and no other group's identity or activity.

### Tests for User Story 2

- [ ] T024 [P] [US2] Add challenge lifecycle, one-time code, lockout, response-enumeration, and session expiry/revocation tests in `apps/data_rooms/tests/Service/VisitorAuthenticationServiceTest.php`.
- [ ] T025 [P] [US2] Add NDA version acceptance and visitor content isolation tests in `apps/data_rooms/tests/Service/VisitorAccessServiceTest.php`.
- [ ] T026 [P] [US2] Add visitor route contract tests in `apps/data_rooms/tests/Controller/VisitorAuthenticationControllerTest.php` for the public code, verification, NDA, room, and content routes in `specs/001-data-rooms/contracts/ocs-api.md`.

### Implementation for User Story 2

- [ ] T027 [P] [US2] Implement visitor, challenge, session, and NDA-acceptance mappers in `apps/data_rooms/lib/Db/VisitorMapper.php`, `apps/data_rooms/lib/Db/EmailChallengeMapper.php`, `apps/data_rooms/lib/Db/VisitorSessionMapper.php`, and `apps/data_rooms/lib/Db/NdaAcceptanceMapper.php`.
- [ ] T028 [US2] Implement invitation lookup, normalized email identity, hashed six-digit challenges, ten-minute single use, five-failure/fifteen-minute address pause, and twelve-hour hashed sessions in `apps/data_rooms/lib/Service/VisitorAuthenticationService.php`; use Nextcloud brute-force protection at the public controller boundary.
- [ ] T029 [US2] Implement current-NDA acceptance and acceptance activity recording in `apps/data_rooms/lib/Service/NdaAcceptanceService.php`, persisting email, version, and timestamp before granting content access.
- [ ] T030 [US2] Implement public code request, code verification, and NDA routes in `apps/data_rooms/lib/Controller/VisitorAuthenticationController.php` and `apps/data_rooms/appinfo/routes.php`; preserve indistinguishable invited/uninvited responses and generic visitor errors.
- [ ] T031 [US2] Implement visitor room tree, document listing, and search through the shared group access policy in `apps/data_rooms/lib/Controller/VisitorRoomController.php` and `apps/data_rooms/lib/Service/RoomContentService.php`, ensuring responses omit other groups, participants, counts, and ungranted metadata.
- [ ] T032 [P] [US2] Implement visitor sign-in, code entry, NDA acceptance, and room shell views in `apps/data_rooms/templates/visitor.php`, `apps/data_rooms/src/views/VisitorSignIn.vue`, `apps/data_rooms/src/views/VisitorNda.vue`, and `apps/data_rooms/src/views/VisitorRoom.vue`.
- [ ] T033 [US2] Revoke visitor sessions on participant removal, group deletion, and room closure in `apps/data_rooms/lib/Service/VisitorAuthenticationService.php` and `apps/data_rooms/lib/Service/RoomManagementService.php`; recheck membership, session, NDA, schedule, and source availability on every visitor content request.

**Checkpoint**: A visitor can enter only after email proof and current NDA acceptance, and each group remains isolated.

---

## Phase 5: User Story 3 - Let bidder leads manage their team (Priority: P2)

**Goal**: Let a lead manage participants only in their own bidder group while deal-team administrators retain a complete, attributable participant view.

**Independent Test**: Have a lead invite a colleague, change a participant's lead/member role, and remove a participant; verify capacity enforcement, immediate access revocation, and inviter attribution in the admin list.

### Tests for User Story 3

- [ ] T034 [P] [US3] Add transactional participant-limit, one-group-per-room, lead scoping, role change, removal, and inviter attribution tests in `apps/data_rooms/tests/Service/ParticipantManagementServiceTest.php`.
- [ ] T035 [P] [US3] Add participant endpoint role and group-isolation contract tests in `apps/data_rooms/tests/Controller/ParticipantControllerTest.php`.

### Implementation for User Story 3

- [ ] T036 [US3] Implement transactional participant invitations, lead/member changes, removals, and capacity reservation in `apps/data_rooms/lib/Service/ParticipantManagementService.php`, including standard invitation mail via the configured sender name.
- [ ] T037 [US3] Implement deal-team and own-group participant list/invite/update/remove routes in `apps/data_rooms/lib/Controller/ParticipantController.php` and `apps/data_rooms/appinfo/routes.php`; authorize a lead only against their own group.
- [ ] T038 [US3] Record inviter type and identity, invite/removal audit events, and immediate session revocation in `apps/data_rooms/lib/Service/ParticipantManagementService.php` and `apps/data_rooms/lib/Service/VisitorAuthenticationService.php`.
- [ ] T039 [P] [US3] Implement lead participant self-service and deal-team participant administration views in `apps/data_rooms/src/components/ParticipantManager.vue` and `apps/data_rooms/src/views/RoomParticipants.vue`, displaying inviter information only to the deal team.

**Checkpoint**: Leads can administer only their own group; room administrators can audit all group participants and invitations.

---

## Phase 6: User Story 4 - Review, cite, and download documents (Priority: P2)

**Goal**: Serve permitted documents through the room viewer with visitor-specific watermarks, enforce download levels, and provide a stable room index with PDF/XLSX export.

**Independent Test**: Open a supported document as a visitor and inspect page watermarks; verify view-only restrictions and permitted download output; reorder files and confirm the displayed and exported index agrees.

### Tests for User Story 4

- [ ] T040 [P] [US4] Add page rendering, watermark identity isolation, failure-denial, download conversion, and view-only enforcement tests in `apps/data_rooms/tests/Service/DocumentViewerServiceTest.php`.
- [ ] T041 [P] [US4] Add deterministic index numbering, tree-change, sibling-order, and PDF/XLSX export tests in `apps/data_rooms/tests/Service/RoomIndexServiceTest.php`.
- [ ] T042 [P] [US4] Add visitor viewer/download and authenticated index contract tests in `apps/data_rooms/tests/Controller/RoomDocumentControllerTest.php`.

### Implementation for User Story 4

- [ ] T043 [P] [US4] Implement room node order persistence in `apps/data_rooms/lib/Db/RoomNodeOrderMapper.php` and editor order validation in `apps/data_rooms/lib/Service/RoomOrderService.php`.
- [ ] T044 [US4] Implement live-tree traversal, permitted-content numbering, stable sibling ordering, and index row generation in `apps/data_rooms/lib/Service/RoomIndexService.php`.
- [ ] T045 [P] [US4] Implement lazy page rendering and visitor-specific watermark composition for PDF, Office-to-PDF, and image sources in `apps/data_rooms/lib/Service/DocumentViewerService.php`, using `IPreview`, `IConversionManager`, and configured Imagick/PDF support; fail closed when conversion or watermarking is unavailable and keep page cache identity/template scoped.
- [ ] T046 [US4] Implement permitted full-file downloads in `apps/data_rooms/lib/Service/DocumentDownloadService.php`, generating and cleaning temporary watermarked PDFs for PDF/Office files while returning original bytes only for other permitted types.
- [ ] T047 [US4] Implement visitor page, download, and view-event routes in `apps/data_rooms/lib/Controller/RoomDocumentController.php` and `apps/data_rooms/appinfo/routes.php`; recheck current access before each response and never expose a direct source-file URL.
- [ ] T048 [US4] Implement index PDF/XLSX export and authenticated export actions in `apps/data_rooms/lib/Service/RoomIndexExportService.php` and `apps/data_rooms/lib/Controller/RoomIndexController.php`, with room-role checks matching `specs/001-data-rooms/contracts/ocs-api.md`.
- [ ] T049 [P] [US4] Implement the visitor document viewer, watermark display, disabled print/text selection for view-only access, unsupported-file details, editor ordering controls, and index download UI in `apps/data_rooms/src/components/DocumentViewer.vue`, `apps/data_rooms/src/views/VisitorDocument.vue`, `apps/data_rooms/src/components/RoomOrderEditor.vue`, and `apps/data_rooms/src/components/RoomIndexDownload.vue`.

**Checkpoint**: Visitors can review and cite only allowed files, with enforced output controls and matching index exports.

---

## Phase 7: User Story 5 - Monitor activity and close the room (Priority: P2)

**Goal**: Keep deal-team-only attributable room activity, export it, deliver signed webhook events reliably, and enforce scheduled/manual closure and reopening.

**Independent Test**: Generate sign-in, NDA, view, and download activity; verify deal-team visibility and CSV export; test a webhook; close/reopen the room and verify visitors lose/regain access according to room state and schedule.

### Tests for User Story 5

- [ ] T050 [P] [US5] Add append-only activity attribution, visibility, CSV export, and room-close event tests in `apps/data_rooms/tests/Service/RoomActivityServiceTest.php`.
- [ ] T051 [P] [US5] Add webhook payload/signature, URL validation, bounded response, retry schedule, and delivery-failure isolation tests in `apps/data_rooms/tests/Service/WebhookDeliveryServiceTest.php`.
- [ ] T052 [P] [US5] Add activity, export, integration configuration, and webhook test endpoint contract tests in `apps/data_rooms/tests/Controller/RoomActivityControllerTest.php`.

### Implementation for User Story 5

- [ ] T053 [P] [US5] Implement activity event and integration/delivery mappers in `apps/data_rooms/lib/Db/ActivityEventMapper.php`, `apps/data_rooms/lib/Db/ActivityIntegrationMapper.php`, and `apps/data_rooms/lib/Db/WebhookDeliveryMapper.php`.
- [ ] T054 [P] [US5] Implement visitor event recording, deal-team-only activity query, attribution, and CSV export in `apps/data_rooms/lib/Service/RoomActivityService.php` and `apps/data_rooms/lib/Service/RoomActivityExportService.php`; wire sign-in/NDA/view/download/closure producers without allowing client-supplied identity fields.
- [ ] T055 [P] [US5] Implement integration URL/secret configuration, non-sensitive test event, HMAC-SHA256 request signing, HTTP client destination validation, redirect policy, bounded response capture, and durable retry state in `apps/data_rooms/lib/Service/WebhookDeliveryService.php`.
- [ ] T056 [US5] Implement queued retry delivery with at most three attempts within thirty minutes in `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php` and register it in `apps/data_rooms/appinfo/info.xml`; delivery failure must not roll back activity or room state.
- [ ] T057 [US5] Implement activity query/export and integration/test endpoints in `apps/data_rooms/lib/Controller/RoomActivityController.php` and `apps/data_rooms/appinfo/routes.php`, enforcing deal-team and administrator role checks from `specs/001-data-rooms/contracts/ocs-api.md`.
- [ ] T058 [P] [US5] Implement deal-team activity timeline, CSV export, webhook configuration, and webhook test response views in `apps/data_rooms/src/views/RoomActivity.vue`, `apps/data_rooms/src/components/ActivityExport.vue`, and `apps/data_rooms/src/components/WebhookSettings.vue`.

**Checkpoint**: Deal-team activity remains available through webhook failures; room closure immediately blocks visitor requests.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated app against the feature's operational and security expectations.

- [ ] T059 [P] Add automated frontend tests for room preparation, visitor NDA flow, participant management, document controls, index, activity, and administration settings in `apps/data_rooms/src/views/RoomPreparation.spec.ts`, `apps/data_rooms/src/views/VisitorNda.spec.ts`, `apps/data_rooms/src/components/ParticipantManager.spec.ts`, `apps/data_rooms/src/components/DocumentViewer.spec.ts`, `apps/data_rooms/src/components/RoomIndexDownload.spec.ts`, `apps/data_rooms/src/views/RoomActivity.spec.ts`, and `apps/data_rooms/src/views/AdminSettings.spec.ts`.
- [ ] T060 Run the backend and frontend automated suites from `specs/001-data-rooms/quickstart.md` and fix failures in the corresponding `apps/data_rooms/tests/` and `apps/data_rooms/src/` files.
- [ ] T061 Validate runtime behavior on a live Nextcloud 36 instance by completing every applicable scenario in `specs/001-data-rooms/quickstart.md`; record environment, results, and the 300-page p95 measurement in `specs/001-data-rooms/quickstart.md`.
- [ ] T062 Run `build/autoloaderchecker.sh` after adding PHP classes and resolve any reported mapping errors in `apps/data_rooms/composer.json` and affected `apps/data_rooms/lib/` paths.
- [ ] T063 Review every visitor listing, search, page, download, index, and activity response in `apps/data_rooms/lib/Controller/` and `apps/data_rooms/lib/Service/` to confirm authorization is checked server-side before metadata or bytes are returned.
- [ ] T064 Verify the documented app enablement, migration, test, and live-instance setup steps in `apps/data_rooms/appinfo/info.xml` and `specs/001-data-rooms/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 precedes runtime implementation; T002 and T003 establish the app scaffold.
- **Foundational (Phase 2)**: Depends on setup; T004 schema and T006 shared authorization block story implementation. T005 and T007 validate these prerequisites.
- **User Stories (Phase 3+)**: Begin after foundation. Implement in priority order for a single contributor; parallel story work is possible after the shared contracts stabilize.
- **Polish (Phase 8)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Depends on foundation; delivers room creation and preparation, the MVP scope.
- **US2 (P1)**: Depends on US1 room/group records and the shared access service; can be developed against seeded room fixtures while US1 UI is being completed.
- **US3 (P2)**: Depends on US2 visitor identity/session services for immediate revocation and participant access.
- **US4 (P2)**: Depends on US1 grants and US2 visitor authentication/access checks.
- **US5 (P2)**: Depends on room lifecycle from US1 and event producers from US2/US4; activity storage/export and webhook delivery can be implemented independently after foundation.

### Dependency Graph

```mermaid
graph TD
  Setup[Setup] --> Foundation[Foundational]
  Foundation --> US1[US1 Room preparation]
  US1 --> US2[US2 Visitor access and NDA]
  US2 --> US3[US3 Bidder team management]
  US2 --> US4[US4 Documents and index]
  US1 --> US5[US5 Activity and closure]
  US2 --> US5
  US4 --> US5
  US1 --> Polish[Polish and live validation]
  US2 --> Polish
  US3 --> Polish
  US4 --> Polish
  US5 --> Polish
```

### Parallel Opportunities

- T002 and T003 can proceed in parallel after T001; T005 and T007 can proceed in parallel with the shared implementation tasks once their target interfaces are agreed.
- Within each story, test files can be prepared in parallel; independent mappers, controllers, and Vue components can be split across contributors when they touch separate files.
- US3, US4, and US5 can proceed in parallel after their stated service dependencies are available, with US5 event-producer integration completed after US2/US4.

## Parallel Example: User Story 1

```text
Task: T010 room lifecycle/service tests in apps/data_rooms/tests/Service/RoomManagementServiceTest.php
Task: T011 preparation and grant tests in apps/data_rooms/tests/Service/RoomPreparationServiceTest.php
Task: T012 OCS room contract tests in apps/data_rooms/tests/Controller/RoomControllerTest.php

After interfaces are agreed:
Task: T019 admin settings UI in apps/data_rooms/src/views/AdminSettings.vue
Task: T020 room preparation UI in apps/data_rooms/src/views/RoomCreate.vue and apps/data_rooms/src/views/RoomDetail.vue
```

## Parallel Example: User Story 2

```text
After the shared schema is ready, prepare these tests together:
Task: T024 authentication tests in apps/data_rooms/tests/Service/VisitorAuthenticationServiceTest.php
Task: T025 visitor access tests in apps/data_rooms/tests/Service/VisitorAccessServiceTest.php
Task: T026 visitor route contract tests in apps/data_rooms/tests/Controller/VisitorAuthenticationControllerTest.php

After the route contract is agreed:
Task: T032 visitor screens in apps/data_rooms/src/views/VisitorSignIn.vue, apps/data_rooms/src/views/VisitorNda.vue, and apps/data_rooms/src/views/VisitorRoom.vue
```

## Parallel Example: User Story 3

```text
Task: T034 participant service tests in apps/data_rooms/tests/Service/ParticipantManagementServiceTest.php
Task: T035 participant controller tests in apps/data_rooms/tests/Controller/ParticipantControllerTest.php

After the participant API contract is agreed:
Task: T039 participant UI in apps/data_rooms/src/components/ParticipantManager.vue and apps/data_rooms/src/views/RoomParticipants.vue
```

## Parallel Example: User Story 4

```text
Task: T040 viewer tests in apps/data_rooms/tests/Service/DocumentViewerServiceTest.php
Task: T041 room index tests in apps/data_rooms/tests/Service/RoomIndexServiceTest.php
Task: T042 document route tests in apps/data_rooms/tests/Controller/RoomDocumentControllerTest.php

After the shared access checks are ready:
Task: T043 room ordering in apps/data_rooms/lib/Service/RoomOrderService.php
Task: T045 lazy viewer and watermark service in apps/data_rooms/lib/Service/DocumentViewerService.php
```

## Parallel Example: User Story 5

```text
Task: T050 activity tests in apps/data_rooms/tests/Service/RoomActivityServiceTest.php
Task: T051 webhook tests in apps/data_rooms/tests/Service/WebhookDeliveryServiceTest.php
Task: T052 activity controller tests in apps/data_rooms/tests/Controller/RoomActivityControllerTest.php

After the event schema is ready:
Task: T054 activity capture and export in apps/data_rooms/lib/Service/RoomActivityService.php
Task: T055 webhook delivery in apps/data_rooms/lib/Service/WebhookDeliveryService.php
Task: T058 activity and webhook UI in apps/data_rooms/src/views/RoomActivity.vue and apps/data_rooms/src/components/WebhookSettings.vue
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete setup and the foundational schema/access services.
2. Complete US1 room creation, team, groups, grants, preview, and lifecycle.
3. Validate the US1 independent test, including preservation of source file identity and ownership.
4. Continue with US2 before exposing room content to external visitors.

### Incremental Delivery

1. Deliver room preparation (US1) as the first internal increment.
2. Add protected visitor access and current NDA enforcement (US2).
3. Add bidder self-service (US3), document review/index (US4), and activity/webhook controls (US5) as separately verifiable increments.
4. Complete live-instance and performance validation from `specs/001-data-rooms/quickstart.md` before submission.

## Notes

- `[P]` marks only work that can proceed concurrently without relying on unfinished tasks or editing the same files.
- Story labels map tasks to the five stories in `specs/001-data-rooms/spec.md`.
- The source folder remains the canonical file store; room deletion and room-specific ordering must never move or rename its files.
- The plan identifies source-folder resolution and PDF watermarking as architectural risks. Repository guidance recommends maintainer discussion before implementing a feature spanning these subsystems; resolve T001 before runtime code work.
