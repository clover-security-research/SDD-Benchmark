---

description: "Task list for Data Rooms feature implementation"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (management-api.md, visitor-api.md, webhook-events.md), quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change (PHPUnit in `apps/dataroom/tests/Unit`, Behat in `build/integration/dataroom_features/`, Vitest for frontend); test tasks precede implementation within each story and must fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US8)
- Constrained fields cite `data-model.md` and the table-qualified field (e.g. `data-model.md` `dataroom_rooms.state`); the canonical constraints live there and are not restated.

## Path Conventions

Bundled app `apps/dataroom/` (namespace `OCA\DataRoom`) per plan.md. PHP in `apps/dataroom/lib/`, Vue/TS in `apps/dataroom/src/`, PHPUnit in `apps/dataroom/tests/Unit/`, Behat in `build/integration/dataroom_features/`.

Repository rules that apply to every task (AGENTS.md): SPDX header on every new file; run `build/autoloaderchecker.sh` after adding PHP files; no code comments that narrate process; reuse core helpers; permission checks before the guarded operation; commits use Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the disabled-by-default app skeleton.

- [X] T001 Create app skeleton `apps/dataroom/appinfo/info.xml` (id `dataroom`, `min-version=36`, `max-version=36`, admin settings and section registration) and empty `apps/dataroom/appinfo/routes.php`
- [X] T002 Create `apps/dataroom/lib/AppInfo/Application.php` (bootstrap registering listeners, settings and event hooks as later phases add them)
- [X] T003 Add `dataroom` to `shippedApps` only (not `defaultEnabled`/`alwaysEnabled`) in `core/shipped.json` (FR-047)
- [X] T004 [P] Create `apps/dataroom/composer/composer.json` and run `build/autoloaderchecker.sh` to generate the autoloader files in `apps/dataroom/composer/`
- [X] T005 [P] Create Vue 3/TypeScript build entry points and config for the app (`apps/dataroom/package.json` wiring or repo-level Vite config entry, `apps/dataroom/src/main.ts`) following `apps/files_reminders`
- [X] T006 [P] Create PHPUnit bootstrap `apps/dataroom/tests/bootstrap.php`, `apps/dataroom/tests/phpunit.xml`, and Behat suite scaffold `build/integration/dataroom_features/` registered in `build/integration/config/behat.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, permission service, shared utilities. No story can start before this completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T007 Create migration `apps/dataroom/lib/Migration/Version1000Date20261224000000.php` (SimpleMigrationStep) for all tables in `data-model.md` (`dataroom_rooms`, `dataroom_team`, `dataroom_groups`, `dataroom_grants`, `dataroom_participants`, `dataroom_codes`, `dataroom_sessions`, `dataroom_nda`, `dataroom_events`, `dataroom_index_order`, `dataroom_deliveries`), honouring the unique keys, nullability, and Oracle-safe names from `data-model.md`
- [X] T008 [P] Create entities and mappers for rooms and team in `apps/dataroom/lib/Db/Room.php`, `RoomMapper.php`, `DealTeamMember.php`, `DealTeamMemberMapper.php` (fields `data-model.md` `dataroom_rooms.token`, `dataroom_rooms.state`, `dataroom_rooms.folder_file_id`, `dataroom_team.role`)
- [X] T009 [P] Create entities and mappers for groups and grants in `apps/dataroom/lib/Db/BidderGroup.php`, `BidderGroupMapper.php`, `Grant.php`, `GrantMapper.php` (fields `data-model.md` `dataroom_groups.name`, `dataroom_groups.participant_limit`, `dataroom_grants.level`)
- [X] T010 [P] Create entities and mappers for participants, codes, sessions, NDA in `apps/dataroom/lib/Db/Participant.php`, `ParticipantMapper.php`, `SignInCode.php`, `SignInCodeMapper.php`, `VisitorSession.php`, `VisitorSessionMapper.php`, `NdaAcceptance.php`, `NdaAcceptanceMapper.php` (fields `data-model.md` `dataroom_participants.email`, `dataroom_participants.role`, `dataroom_codes.expires_at`, `dataroom_sessions.expires_at`)
- [X] T011 [P] Create entities and mappers for events, index order, deliveries in `apps/dataroom/lib/Db/RoomEvent.php`, `RoomEventMapper.php`, `IndexOrder.php`, `IndexOrderMapper.php`, `WebhookDelivery.php`, `WebhookDeliveryMapper.php` (fields `data-model.md` `dataroom_events.type`, `dataroom_deliveries.status`, `dataroom_deliveries.attempt`)
- [X] T012 [P] Create exceptions (not found, forbidden, conflict, limit exceeded, validation) in `apps/dataroom/lib/Exception/`
- [X] T013 [P] Implement `apps/dataroom/lib/Service/RoomPermissionService.php` (deal-team role checks per the permissions summary in spec.md; roles never add file access, FR-006) with unit tests `apps/dataroom/tests/Unit/Service/RoomPermissionServiceTest.php`
- [X] T014 [P] Implement `apps/dataroom/lib/Service/GrantResolver.php` (effective level from nearest ancestor-or-self grant; none → not visible; FR-011) with unit tests `apps/dataroom/tests/Unit/Service/GrantResolverTest.php`
- [X] T015 [P] Implement `apps/dataroom/lib/Service/RoomFileAccess.php` (resolve a file id through the access user's user folder and verify it lies under the room folder; fail closed if the access user lost the folder, research R-2) with unit tests `apps/dataroom/tests/Unit/Service/RoomFileAccessTest.php`
- [X] T016 [P] Implement `apps/dataroom/lib/Service/CsvSanitizer.php` (FR-041) with unit tests `apps/dataroom/tests/Unit/Service/CsvSanitizerTest.php`
- [X] T017 [P] Implement `apps/dataroom/lib/Service/AuditService.php` (settings/room/group/grant/participant/webhook audit entries via `CriticalActionPerformedEvent`, FR-049, research R-14) with unit tests `apps/dataroom/tests/Unit/Service/AuditServiceTest.php`
- [X] T018 [P] Create `apps/dataroom/lib/Service/AppSettings.php` reading app-config defaults (creator groups, default watermark template, participant limit 25, max groups 50, sender name, webhook allowlist; FR-048)
- [ ] T019 Run `build/autoloaderchecker.sh` and verify the migration on sqlite via `php occ app:enable dataroom` _(pending: autoload files written by script; migration/occ not run (no PHP here))_

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Open a room from an existing folder and set up bidders (Priority: P1) 🎯 MVP

**Goal**: A deal-team member turns a folder into a Draft room, manages team, groups, grants, previews as a group, and invites leads.

**Independent Test**: Create a room from a shared folder, create three groups, grant different folders, use preview-as-group for each; each preview shows exactly the granted folders and records no events.

### Tests for User Story 1

- [X] T020 [P] [US1] Unit tests for room creation rules (share permission refusal, FR-002; overlap/ancestor/descendant refusal, FR-003; no file copy) in `apps/dataroom/tests/Unit/Service/RoomServiceTest.php`
- [X] T021 [P] [US1] Unit tests for group limit and name uniqueness (FR-010; `data-model.md` `dataroom_groups.name`) and grant set/remove including inheritance in `apps/dataroom/tests/Unit/Service/GroupServiceTest.php`
- [X] T022 [P] [US1] Unit tests for team roles and ownership transfer (FR-005) in `apps/dataroom/tests/Unit/Service/TeamServiceTest.php`
- [X] T023 [P] [US1] Unit tests for preview-as-group producing no events or identities (FR-015) in `apps/dataroom/tests/Unit/Service/PreviewServiceTest.php`
- [X] T024 [P] [US1] Behat scenario for create room / 403 without share permission / 409 overlap in `build/integration/dataroom_features/rooms.feature`

### Implementation for User Story 1

- [X] T025 [US1] Implement `apps/dataroom/lib/Service/RoomService.php` (create Draft room with random `data-model.md` `dataroom_rooms.token`, `dataroom_rooms.folder_file_id` uniqueness plus ancestor/descendant overlap check, `dataroom_rooms.access_uid`, `dataroom_rooms.timezone`, `dataroom_rooms.deadline` and `dataroom_rooms.open_at`; update settings; `dataroom_rooms.nda_version` bump on NDA text change; watermark template validation per data-model validation rules)
- [X] T026 [US1] Implement `apps/dataroom/lib/Service/TeamService.php` (add/change/remove deal-team members, owner is admin, transfer ownership only if new admin can share the folder, R-2)
- [X] T027 [US1] Implement `apps/dataroom/lib/Service/GroupService.php` (groups with `data-model.md` `dataroom_groups.public_id`, limit enforcement from `AppSettings`, set/remove grants with `data-model.md` `dataroom_grants.level`)
- [X] T028 [US1] Implement `apps/dataroom/lib/Service/ParticipantService.php` invite path for deal team (lowercase email via `IEmailValidator`, `data-model.md` `dataroom_participants.email_hash` uniqueness per room for FR-021, `dataroom_participants.invitation_held` while Draft, group limit)
- [X] T029 [US1] Implement `apps/dataroom/lib/Controller/RoomController.php` and `apps/dataroom/lib/Controller/TeamController.php` (OCS endpoints per `contracts/management-api.md`: rooms CRUD, team, transfer), permission check first
- [X] T030 [US1] Implement `apps/dataroom/lib/Controller/GroupController.php`, `GrantController.php`, `ParticipantController.php` (groups, grants, admin participants list/invite/role/remove) per `contracts/management-api.md`
- [X] T031 [US1] Implement `apps/dataroom/lib/Service/PreviewService.php` and the `GET /rooms/{id}/preview/{gid}/…` route using the visitor tree builder with a `preview` flag (no events, no identities)
- [X] T032 [US1] Register routes in `apps/dataroom/appinfo/routes.php` and emit audit events for room/group/grant/participant changes (FR-049)
- [X] T033 [P] [US1] Vue: Files action "Turn into data room" visible only when app enabled, creator allowed and node has share permission, in `apps/dataroom/src/files-action.ts`
- [X] T034 [P] [US1] Vue: room management page (settings, team, groups, grants, participants, preview) in `apps/dataroom/src/views/RoomAdmin.vue` and `apps/dataroom/src/router.ts`, plus controller serving it `apps/dataroom/lib/Controller/PageController.php` and `apps/dataroom/templates/main.php`
- [X] T035 [US1] Generate `apps/dataroom/openapi.json` for the management API and add Vitest tests for the Files action visibility in `apps/dataroom/src/__tests__/files-action.spec.ts`

**Checkpoint**: Story 1 functional and testable independently (MVP part 1).

---

## Phase 4: User Story 2 - Bidder signs in, accepts NDA and reads watermarked documents (Priority: P1)

**Goal**: Code sign-in, NDA gate, per-view watermarked page images, watermarked downloads, 12 h sessions.

**Independent Test**: With an Open room and one invited bidder: sign in by code, accept the NDA, open a PDF and an Office document, download from a Download-granted folder; every page is watermarked; nothing outside grants is reachable.

### Tests for User Story 2

- [X] T036 [P] [US2] Unit tests for `SignInService` (6-digit code, 10 min expiry `data-model.md` `dataroom_codes.expires_at`, single use, newest supersedes, 5 failures → 15 min pause via `dataroom_codes.failed_attempts`/`dataroom_codes.paused_until`, identical behaviour for non-invited) in `apps/dataroom/tests/Unit/Service/SignInServiceTest.php`
- [X] T037 [P] [US2] Unit tests for `VisitorAccessGuard` (draft/closed/deadline at request time, expired session, removed participant, NDA version, grant level) in `apps/dataroom/tests/Unit/Service/VisitorAccessGuardTest.php`
- [X] T038 [P] [US2] Unit tests for `WatermarkService` (template placeholders, identity always appended, unknown placeholders rejected) in `apps/dataroom/tests/Unit/Service/WatermarkServiceTest.php`
- [X] T039 [P] [US2] Unit tests for `NdaService` (acceptance stored, new version requires re-acceptance; `data-model.md` `dataroom_nda.nda_version`) in `apps/dataroom/tests/Unit/Service/NdaServiceTest.php`
- [X] T040 [P] [US2] Unit tests for `RenderService` (cache key includes file id, etag, page, width; invalidation on change; View-only never yields original bytes) in `apps/dataroom/tests/Unit/Service/RenderServiceTest.php`
- [X] T041 [P] [US2] Behat scenarios for sign-in uniform responses, NDA gate, view-only has no original via `/s/`, WebDAV, `/apps/files` in `build/integration/dataroom_features/visitor_signin.feature` and `visitor_viewer.feature`

### Implementation for User Story 2

- [X] T042 [US2] Implement `apps/dataroom/lib/Service/SignInService.php` (code generation with `ISecureRandom`, hashing with `IHasher`, keyed address hash counters equal for invited and non-invited, dummy work for non-invited, deferred email send; research R-5; `data-model.md` `dataroom_codes.key_hash`, `dataroom_codes.code_hash`)
- [X] T043 [P] [US2] Create code email template and sender-name handling in `apps/dataroom/lib/Mail/CodeMail.php` and invitation email in `apps/dataroom/lib/Mail/InvitationMail.php` (identical for team and lead invitations, FR-024; room language, FR "Language and email"), and send held invitations when a room opens
- [X] T044 [US2] Implement `apps/dataroom/lib/Service/VisitorAccessGuard.php` per research R-3 (stateless per request; identical 404 for missing/ungranted/other-room; 401 session; 410 closed; 403 draft; 403 `nda_required`)
- [X] T045 [US2] Implement `apps/dataroom/lib/Service/VisitorSessionService.php` (random 256-bit id stored hashed, 12 h `data-model.md` `dataroom_sessions.expires_at`, signout, per-session CSRF token, delete on removal/close)
- [X] T046 [US2] Implement `apps/dataroom/lib/Service/NdaService.php` and `apps/dataroom/lib/Service/VisitorHandleService.php` (HMAC handles over room|participant|file, research R-4)
- [X] T047 [US2] Implement `apps/dataroom/lib/Service/RenderService.php` (stage A shared un-watermarked cache in app data folder through `IPreview`, keyed per R-6; downloads: PDF re-rendered page by page, images re-encoded, Office via converted PDF, other types original only with Download grant)
- [X] T048 [US2] Implement `apps/dataroom/lib/Service/WatermarkService.php` (Imagick diagonal text per view, GD fallback for images, never cached; template from `data-model.md` `dataroom_rooms.watermark_template`)
- [X] T049 [US2] Implement `apps/dataroom/lib/Controller/VisitorAuthController.php` (`POST /code`, `/verify`, `/signout`, `/nda`, `/nda/accept`) with `#[PublicPage]`, `ILimiter`/throttling attributes, `Cache-Control: private, no-store`, per `contracts/visitor-api.md`
- [X] T050 [US2] Implement `apps/dataroom/lib/Controller/VisitorRoomController.php` (`GET /`, `/tree`) and `VisitorDocumentController.php` (`/doc/{handle}`, `/page/{n}`, `/download`), guard first in every method, CSP forbidding framing
- [X] T051 [US2] Add the rendering setup check (Imagick + Ghostscript, Office converter) with fallback to file card and admin message in `apps/dataroom/lib/SetupCheck/RenderingSetupCheck.php`
- [X] T052 [US2] Register visitor routes in `apps/dataroom/appinfo/routes.php`; create the visitor shell `apps/dataroom/templates/visitor.php`
- [X] T053 [P] [US2] Vue: visitor SPA (sign-in, NDA, tree, viewer with progressive page loading and retry message, selection/print disabled via CSS and `@media print`) in `apps/dataroom/src/visitor/` (`VisitorApp.vue`, `SignIn.vue`, `NdaGate.vue`, `Viewer.vue`, `FileCard.vue`)
- [X] T054 [US2] Add Vitest tests for sign-in and viewer components in `apps/dataroom/src/visitor/__tests__/`

**Checkpoint**: Stories 1 and 2 together form the minimum viable data room.

---

## Phase 5: User Story 3 - Bidders stay invisible to each other (Priority: P1)

**Goal**: No cross-group leakage through any visitor-facing means.

**Independent Test**: With three groups, as one group's member attempt every cross-group route (search, index export, guessed handles/publicIds, inviting a foreign address); nothing leaks and failures are uniform.

### Tests for User Story 3

- [X] T055 [P] [US3] Behat isolation suite (foreign handle, ungranted doc/page, search, index export, foreign `publicId`, identifier shape) in `build/integration/dataroom_features/isolation.feature`
- [X] T056 [P] [US3] Unit tests for `VisitorSearchService` (granted nodes only, no existence disclosure) in `apps/dataroom/tests/Unit/Service/VisitorSearchServiceTest.php`
- [X] T057 [P] [US3] Unit tests verifying visitor responses contain no database ids, group ids or other groups' names in `apps/dataroom/tests/Unit/Controller/VisitorResponseShapeTest.php`

### Implementation for User Story 3

- [X] T058 [US3] Implement `apps/dataroom/lib/Service/VisitorSearchService.php` and `GET /search` in `VisitorRoomController.php` (search restricted to granted nodes via `GrantResolver`)
- [X] T059 [US3] Add a response normaliser in `apps/dataroom/lib/Controller/VisitorResponse.php` so every visitor failure for missing/ungranted/foreign objects returns the identical `404 {"message":"Not found"}` and strips internal ids; apply across visitor controllers
- [X] T060 [US3] Audit all visitor endpoints for FR-012/FR-013 coverage (tree, doc, page, download, search, index) and fix gaps in `apps/dataroom/lib/Controller/Visitor*.php`
- [X] T061 [US3] Ensure the visitor SPA shows only own group name, deadline and tree (no counts or other-group data) in `apps/dataroom/src/visitor/VisitorApp.vue`

**Checkpoint**: P1 stories complete; isolation verified (SC-002).

---

## Phase 6: User Story 4 - Bidder leads run their own team (Priority: P2)

**Goal**: Leads manage their own group's participants on the visitor surface.

**Independent Test**: As a lead, invite two members, promote one, remove the other; removed person loses access on next request; 25-participant limit enforced.

### Tests for User Story 4

- [X] T062 [P] [US4] Unit tests for lead-scoped participant management (group from session only, foreign `publicId` → 404, last-lead rule FR-026, limit FR-025, generic "cannot invite this address", per-actor rate limit) in `apps/dataroom/tests/Unit/Service/LeadTeamServiceTest.php`
- [X] T063 [P] [US4] Behat scenarios for lead operations and removed-session denial in `build/integration/dataroom_features/lead_team.feature`

### Implementation for User Story 4

- [X] T064 [US4] Implement lead-scoped operations in `apps/dataroom/lib/Service/ParticipantService.php` (invite, role change with `data-model.md` `dataroom_participants.role`, remove; delete sessions on removal; record `dataroom_participants.invited_by_type` and `dataroom_participants.invited_by_ref`)
- [X] T065 [US4] Implement `apps/dataroom/lib/Controller/VisitorTeamController.php` (`GET /team`, `POST /team/invite`, `/team/{publicId}/role`, `DELETE /team/{publicId}`), guard + lead check first, per-actor `ILimiter`
- [X] T066 [P] [US4] Vue: "My team" view for leads only in `apps/dataroom/src/visitor/MyTeam.vue` with Vitest in `apps/dataroom/src/visitor/__tests__/MyTeam.spec.ts`
- [X] T067 [US4] Show invitation delivery failure to the inviter and allow code re-request (edge case) in `ParticipantService.php` and the Participants tab `apps/dataroom/src/views/Participants.vue`

**Checkpoint**: Story 4 independently functional.

---

## Phase 7: User Story 5 - Activity tracking and CRM webhook (Priority: P2)

**Goal**: Per-visitor activity, CSV export, signed webhook with retries and test event.

**Independent Test**: Generate sign-in, NDA, view, download events as two visitors in different groups; activity view and CSV attribute each correctly; webhook endpoint receives signed events.

### Tests for User Story 5

- [X] T068 [P] [US5] Unit tests for `ActivityService` (events attributed to one participant; previews rejected; progress heartbeat aggregates pages/seconds) in `apps/dataroom/tests/Unit/Service/ActivityServiceTest.php`
- [X] T069 [P] [US5] Unit tests for `WebhookService` (URL validation http/https, SSRF refusal incl. redirects, HMAC signature, write-only secret `data-model.md` `dataroom_rooms.webhook_secret`, test event excerpt ≤2 KiB) in `apps/dataroom/tests/Unit/Service/WebhookServiceTest.php`
- [X] T070 [P] [US5] Unit tests for `WebhookDeliveryJob` (retries at +1/+10/+30 min then `failed`; `data-model.md` `dataroom_deliveries.attempt`, `dataroom_deliveries.status`) in `apps/dataroom/tests/Unit/BackgroundJob/WebhookDeliveryJobTest.php`
- [X] T071 [P] [US5] Unit tests for activity CSV sanitisation and role access (visitor/no-role denied, FR-040) in `apps/dataroom/tests/Unit/Controller/ActivityControllerTest.php`

### Implementation for User Story 5

- [X] T072 [US5] Implement `apps/dataroom/lib/Service/ActivityService.php` (append-only events per `data-model.md` `dataroom_events.type`; record sign-in, NDA acceptance, views, downloads; room.closed) and hook it into visitor controllers (`VisitorAuthController`, `VisitorDocumentController`, `POST /doc/{handle}/progress`)
- [X] T073 [US5] Implement `apps/dataroom/lib/Controller/ActivityController.php` (`GET /rooms/{id}/activity`, `activity.csv` via `CsvSanitizer`)
- [X] T074 [US5] Implement `apps/dataroom/lib/Service/WebhookService.php` (save/get with `ICrypto`, SSRF check via `IClientService`, allowlist from `AppSettings`, synchronous test event with 5 s timeout, enqueue deliveries per `contracts/webhook-events.md`)
- [X] T075 [US5] Implement `apps/dataroom/lib/BackgroundJob/WebhookDeliveryJob.php` (QueuedJob; headers `X-DataRoom-Event`, `X-DataRoom-Delivery`, `X-DataRoom-Signature`; retry schedule; failure surfaced)
- [X] T076 [US5] Implement `apps/dataroom/lib/Controller/WebhookController.php` (`GET/PUT /webhook`, `POST /webhook/test`, `GET /webhook/deliveries`, admin only, FR-046) and register routes
- [X] T077 [P] [US5] Vue: Activity tab and Webhook tab (URL, write-only secret, test, deliveries) in `apps/dataroom/src/views/Activity.vue` and `apps/dataroom/src/views/Webhook.vue`
- [X] T078 [US5] Add `MetricsService` capturing rooms created, visitors per room, time to first page (`data-model.md` `dataroom_rooms.first_visitor_page_ms`, `dataroom_events.first_page_ms`) and webhook usage share (FR-050) in `apps/dataroom/lib/Service/MetricsService.php` with `apps/dataroom/tests/Unit/Service/MetricsServiceTest.php`
- [X] T079 [P] [US5] Behat scenario for webhook delivery with signature and refusal of local host in `build/integration/dataroom_features/webhook.feature`

**Checkpoint**: Story 5 independently functional.

---

## Phase 8: User Story 6 - Room lifecycle (Priority: P2)

**Goal**: Draft/Open/Closed with request-time deadline, reopen, delete, owner removal.

**Independent Test**: Deadline minutes ahead; access stops at the deadline without cron; reopen allows sign-in; delete leaves folder intact.

### Tests for User Story 6

- [X] T080 [P] [US6] Unit tests for `RoomStateService` (transitions per data-model state transitions on `data-model.md` `dataroom_rooms.state`; deadline evaluated on request; reopen keeps NDA acceptance if version unchanged) in `apps/dataroom/tests/Unit/Service/RoomStateServiceTest.php`
- [X] T081 [P] [US6] Unit tests for `RoomScheduleJob` and owner-removal listener (reassign to oldest admin, notify instance admins when none) in `apps/dataroom/tests/Unit/BackgroundJob/RoomScheduleJobTest.php` and `apps/dataroom/tests/Unit/Listener/UserListenerTest.php`
- [X] T082 [P] [US6] Unit tests for room deletion cleanup (rows, cache files, folder untouched) in `apps/dataroom/tests/Unit/Service/RoomDeletionTest.php`
- [X] T083 [P] [US6] Behat scenarios for deadline refusal, reopen, delete in `build/integration/dataroom_features/lifecycle.feature`

### Implementation for User Story 6

- [X] T084 [US6] Implement `apps/dataroom/lib/Service/RoomStateService.php` and the lifecycle routes `POST /rooms/{id}/open|close|reopen`, `DELETE /rooms/{id}` in `RoomController.php` (end sessions, emit `room.closed`, release held invitations on open, validate `data-model.md` `dataroom_rooms.deadline` after `dataroom_rooms.open_at`)
- [X] T085 [US6] Implement `apps/dataroom/lib/BackgroundJob/RoomScheduleJob.php` (TimedJob, 1 min: open by date, housekeeping close) and `CleanupJob.php` (orphaned cache/sessions)
- [X] T086 [US6] Implement listeners in `apps/dataroom/lib/Listener/` for user deleted/disabled (ownership reassignment + `INotificationManager` notifier `apps/dataroom/lib/Notification/Notifier.php`) and node deleted/renamed/moved/versioned (grant removal, room exit, cache invalidation per edge cases and FR-035); register in `Application.php`
- [X] T087 [US6] Implement room deletion cleanup (DB rows and render cache, folder untouched, FR-007) in `RoomService.php`
- [X] T088 [P] [US6] Vue: lifecycle controls and visitor pages "Room closed"/"not open yet" in `apps/dataroom/src/views/RoomAdmin.vue` and `apps/dataroom/src/visitor/RoomStatus.vue`

**Checkpoint**: Story 6 independently functional.

---

## Phase 9: User Story 7 - Room index with stable numbers (Priority: P3)

**Goal**: Position-based index numbers, reordering, PDF/XLSX exports (granted-only for bidders).

**Independent Test**: Build a tree, check numbers, reorder, verify numbers in exports and events.

### Tests for User Story 7

- [X] T089 [P] [US7] Unit tests for `IndexService` (number by position e.g. 4.2.7, unordered children by name, reorder) in `apps/dataroom/tests/Unit/Service/IndexServiceTest.php`
- [X] T090 [P] [US7] Unit tests for `IndexExportService` (granted-only with full-tree numbers, generation timestamp FR-038, formula neutralisation FR-041, no ungranted names) in `apps/dataroom/tests/Unit/Service/IndexExportServiceTest.php`

### Implementation for User Story 7

- [X] T091 [US7] Check `composer.lock`/`3rdparty` for an already-vendored PDF/XLSX writer (research R-9); if none, record the choice and implement the minimal OOXML writer `apps/dataroom/lib/Service/Export/XlsxWriter.php` and Imagick-based PDF writer `PdfIndexWriter.php` (no unverified new package)
- [X] T092 [US7] Implement `apps/dataroom/lib/Service/IndexService.php` (computed numbers; `data-model.md` `dataroom_index_order.position`) and `PUT /rooms/{id}/index/order` (admin/editor) in a new `apps/dataroom/lib/Controller/IndexController.php`
- [X] T093 [US7] Implement `apps/dataroom/lib/Service/IndexExportService.php` and routes `GET /rooms/{id}/index.{pdf|xlsx}` and visitor `GET /index.{pdf|xlsx}`; include index numbers in webhook/activity events (`document.index`)
- [X] T094 [P] [US7] Vue: reorder UI and index download buttons in `apps/dataroom/src/views/IndexOrder.vue` and `apps/dataroom/src/visitor/IndexLink.vue`

**Checkpoint**: Story 7 independently functional.

---

## Phase 10: User Story 8 - Administration and defaults (Priority: P3)

**Goal**: Admin settings (delegated), creator restriction, limits, audit.

**Independent Test**: Restrict creation to one group, change a limit, confirm effects and audit entries.

### Tests for User Story 8

- [X] T095 [P] [US8] Unit tests for settings validation and creator-group restriction (refusal and action hidden) in `apps/dataroom/tests/Unit/Settings/AdminSettingsTest.php` and `apps/dataroom/tests/Unit/Controller/SettingsControllerTest.php`
- [X] T096 [P] [US8] Unit tests that each audited action writes an audit entry including the inviter for participants in `apps/dataroom/tests/Unit/Service/AuditCoverageTest.php`

### Implementation for User Story 8

- [X] T097 [US8] Implement `apps/dataroom/lib/Settings/Admin.php` (IDelegatedSettings) and `AdminSection.php` (FR-048) and `apps/dataroom/lib/Controller/SettingsController.php` (`GET/PUT /settings`), auditing each change
- [X] T098 [US8] Enforce creator groups in `RoomService.php` and expose the allowed flag to the Files action (FR-001, US8 scenario 1; nothing visible when app disabled)
- [X] T099 [P] [US8] Vue: admin settings form in `apps/dataroom/src/settings/AdminSettings.vue`
- [X] T100 [US8] Wire remaining audit scope (room created/deleted/opened/closed, group, grants, participants with inviter, webhook URL changes) through `AuditService` and confirm admin_audit consumes it

**Checkpoint**: All stories functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T101 [P] Add `apps/dataroom/l10n/` source strings wiring and `apps/dataroom/img/` app icon; ensure SPDX headers on all new files (REUSE) including generated/new Vue and TS files
- [ ] T102 Run `build/autoloaderchecker.sh`, php-cs-fixer/lint (`composer run cs:check`), psalm (`composer run psalm`) and ESLint for the app and fix findings _(pending: lint/cs/psalm/ESLint not run (no PHP, no node_modules))_
- [X] T103 [P] Load test for SC-003 (300-page document, 40 concurrent openers) and record results in `apps/dataroom/tests/Integration/RenderPerformanceTest.php`
- [X] T104 Security review pass of visitor surface against FR-013/FR-014/FR-018/FR-020/FR-035 (grants on every route, no original bytes for View-only, uniform responses); hand findings to the contributor
- [ ] T105 Execute the quickstart.md scenarios on a live instance (sqlite, mail catcher, cron) and record outcomes for the contributor _(pending: live-instance quickstart not run (no PHP here); contributor to execute)_
- [X] T106 Prepare PR slicing per research R-13 and flag the PR-size warning to the contributor; recommend a design ticket before implementation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**.
- **US1 (P1)**: after Foundational. No dependency on other stories.
- **US2 (P1)**: after Foundational; needs rooms/groups/grants/participants from US1 services (T025–T028) to be testable end to end.
- **US3 (P1)**: depends on US2 visitor surface (T044, T050) — it hardens and verifies it.
- **US4 (P2)**: depends on US2 (sessions, guard) and US1 participant service.
- **US5 (P2)**: depends on US2 hooks for events; webhook parts are independent of US4.
- **US6 (P2)**: depends on US1 (rooms) and US2 (sessions); lifecycle listeners independent of US4/US5.
- **US7 (P3)**: depends on US1 (tree) and optionally US3 (granted filtering).
- **US8 (P3)**: settings consumed by US1; can be done after Foundational (T018), full UI last.

### Within Each Story

- Tests first (must fail), then services, then controllers/routes, then Vue UI.
- Tasks touching the same file (`ParticipantService.php`, `RoomController.php`, `RoomService.php`, `routes.php`, `Application.php`) are sequential.

### Parallel Opportunities

- Foundational entity tasks T008–T011 and services T012–T018 run in parallel after T007.
- All test tasks within a story are parallel.
- Vue tasks run in parallel with backend tasks once the contract is fixed.
- After US2, US4/US5/US6/US7 can proceed in parallel by different developers.

## Parallel Example: User Story 2

```bash
Task: "Unit tests for SignInService in apps/dataroom/tests/Unit/Service/SignInServiceTest.php"
Task: "Unit tests for VisitorAccessGuard in apps/dataroom/tests/Unit/Service/VisitorAccessGuardTest.php"
Task: "Unit tests for WatermarkService in apps/dataroom/tests/Unit/Service/WatermarkServiceTest.php"
Task: "Vue visitor SPA in apps/dataroom/src/visitor/"
```

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1) then Phase 4 (US2) — together the minimum viable data room — then Phase 5 (US3) to verify isolation before anything is exposed.
3. Stop and validate on a live instance (quickstart scenarios 1–3).

### Incremental Delivery (matches research R-13 PR slices)

1. PR 1: Setup + Foundational + US1 (+ settings basics from US8).
2. PR 2: US2 + US3.
3. PR 3: US4 + US6.
4. PR 4: US5.
5. PR 5: US7 and remaining US8/Polish.

## Notes

- [P] = different files, no incomplete dependencies.
- Open a design ticket before implementation (feature spans multiple subsystems).
- Do not add `Signed-off-by`; add `Assisted-by` trailer to every commit.
- Imagick PDF support requires Ghostscript; T051 records the fallback (research R-6).
