---

description: "Task list for Data Rooms"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/webhook-events.md, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change, plan.md mandates an access-control matrix test (SC-002) and a watermark-isolation test (SC-003). Tests are written first within each story and must fail before implementation.

**Organization**: Tasks are grouped by user story. Milestones in plan.md map to stories: M1=US1, M2=US2, M3=US3, M4=US4, M5=US5. Each milestone should be an independently reviewable PR (AGENTS.md: one concern per PR; a design ticket should precede implementation).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US5, mapping to spec.md user stories
- All paths are relative to the repository root. `DM` = `specs/001-data-rooms/data-model.md`, cited as `data-model.md` + `Entity.field`.

## Conventions for every task

- Every new file carries the SPDX AGPL-3.0-or-later header (AGENTS.md).
- Comments describe code only, never process. Commit messages follow Conventional Commits with `Assisted-by` trailer; no `Signed-off-by`.
- Every controller method runs `RoomAccessGuard` (visitor) or the deal-team role check before any lookup or operation; unknown or unauthorised objects return the identical 404 (FR-012).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and verification of unverified assumptions

- [X] T001 Spike per research D2/D15: write a throwaway integration test in `apps/datarooms/tests/Integration/NodeResolutionSpikeTest.php` that resolves nodes by file id through `IRootFolder` for an own folder, a received share and a team folder without a user session; record the outcome (which mount types are supported) as a short note in `specs/001-data-rooms/research.md` under D2/D15
- [X] T002 Verify dependency candidates per research D8 against Packagist (existence, AGPL-compatible licence, maintenance) for (a) assembling an image-based PDF and (b) writing XLSX; record the chosen packages or the decision to write minimal writers in `specs/001-data-rooms/research.md` D8. Do not add any package before this is recorded
- [X] T003 Create app skeleton mirroring `apps/files_reminders`: `apps/datarooms/appinfo/info.xml` (id `datarooms`, namespace `DataRooms`, NC 36, settings section/class entries), empty `apps/datarooms/appinfo/routes.php`, `apps/datarooms/lib/AppInfo/Application.php`, `apps/datarooms/img/app.svg`, `apps/datarooms/l10n/.gitkeep`
- [X] T004 Register `datarooms` in `shippedApps` only (not `defaultEnabled`) in `core/shipped.json`
- [X] T005 [P] Add app `composer/` autoload files (`apps/datarooms/composer/composer.json`, `autoload.php`, `composer/autoload_*.php`) and run `build/autoloaderchecker.sh`
- [X] T006 [P] Set up front-end tooling for the app: `apps/datarooms/src/main.ts`, `apps/datarooms/src/visitor.ts` entry points and registration in the repo's Vite/webpack config, following another bundled app
- [X] T007 [P] Create test scaffolding: `apps/datarooms/tests/bootstrap.php`, `apps/datarooms/tests/Unit/`, `apps/datarooms/tests/Integration/`, and wire `apps/datarooms/tests` into `phpunit.xml`/autotest if other apps are listed there

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, security core, shared services. No user story can start before this completes.

**⚠️ CRITICAL**: Blocks all stories

- [X] T008 Write the single migration `apps/datarooms/lib/Migration/Version1000Date20261224000000.php` creating all `dr_*` tables from data-model.md with the constraints cited there: `data-model.md` `dr_rooms.file_id` (unique), `dr_rooms.name`, `dr_rooms.state`, `dr_rooms.deadline_tz`, `dr_rooms.public_token`, `dr_team.role`, `dr_groups.name`, `dr_grants.level`, `dr_participants.email_hash`, `dr_participants.role`, `dr_participants.status`, `dr_events.type`, `dr_webhooks.room_id`, `dr_webhook_deliveries.status`, `dr_index` (unique room_id,file_id), `dr_sessions.expires_at`; add indexes needed for per-request lookups (session token_hash, participant by room+email_hash, grants by group)
- [X] T009 [P] Create entities and `QBMapper`s for rooms, team, groups, grants in `apps/datarooms/lib/Db/` (`Room`, `RoomMapper`, `TeamMember`, `TeamMemberMapper`, `Group`, `GroupMapper`, `Grant`, `GrantMapper`); field types and enums per `data-model.md` `dr_rooms.state`, `dr_team.role`, `dr_grants.level`
- [X] T010 [P] Create entities and mappers for participants, codes, attempts, sessions, NDA acceptances in `apps/datarooms/lib/Db/` (`Participant`, `ParticipantMapper`, `Code`, `CodeMapper`, `Attempt`, `AttemptMapper`, `Session`, `SessionMapper`, `NdaAcceptance`, `NdaAcceptanceMapper`); `Participant` fields per `data-model.md` `dr_participants.role` and `dr_participants.status`; `Session` per `data-model.md` `dr_sessions.is_preview` (never true for visitors)
- [X] T011 [P] Create entities and mappers for events, webhooks, deliveries, index in `apps/datarooms/lib/Db/` (`Event`, `EventMapper`, `Webhook`, `WebhookMapper`, `WebhookDelivery`, `WebhookDeliveryMapper`, `IndexEntry`, `IndexEntryMapper`); `Event.type` per `data-model.md` `dr_events.type`; `Webhook.secret_encrypted` per `data-model.md` `dr_webhooks.secret_encrypted`
- [X] T012 [P] Implement `RoomRole` (admin/editor/viewer plus lead/member visitor roles and the FR-035 permission matrix as methods) in `apps/datarooms/lib/Security/RoomRole.php`
- [X] T013 [P] Unit tests for `RoomRole` matrix (every role x every capability from FR-035) in `apps/datarooms/tests/Unit/Security/RoomRoleTest.php`
- [X] T014 [P] Unit tests for `GrantResolver` (nearest-ancestor wins, lower child level wins, no grant means none, node outside room root means none, memoisation) in `apps/datarooms/tests/Unit/Security/GrantResolverTest.php`
- [X] T015 Implement `NodeResolver` (resolve by file id via `IRootFolder`, verify path under room root, no user context, per research D2) in `apps/datarooms/lib/Service/NodeResolver.php`
- [X] T016 Implement `GrantResolver` (walks parent ids up to room root, per-request memoisation, per research D3) in `apps/datarooms/lib/Security/GrantResolver.php` (depends on T014, T015)
- [X] T017 [P] Implement `AuditService` wrapping `CriticalActionPerformedEvent` (never receives secrets or codes) in `apps/datarooms/lib/Service/AuditService.php` with unit test `apps/datarooms/tests/Unit/Service/AuditServiceTest.php`
- [X] T018 [P] Implement app config accessor for D13 keys (`enabled_for`, `default_watermark`, `max_participants`, `max_groups`, `mail_sender_name`, `allow_internal_webhooks`) in `apps/datarooms/lib/Service/SettingsService.php` with unit test in `apps/datarooms/tests/Unit/Service/SettingsServiceTest.php`
- [X] T019 [P] Implement `EventRecorder` in `apps/datarooms/lib/Service/ActivityService.php` (writes `dr_events`; refuses to write for preview context) per `data-model.md` `dr_events.type`; unit test in `apps/datarooms/tests/Unit/Service/ActivityServiceTest.php`
- [X] T020 Wire DI, app registration, and event listener registration points in `apps/datarooms/lib/AppInfo/Application.php`
- [X] T021 [P] Implement shared invitation/code mail templates (one invitation template for deal team and leads, FR-018; code mail contains only code and expiry) in `apps/datarooms/lib/Mail/InvitationMail.php` and `apps/datarooms/lib/Mail/CodeMail.php` with unit tests in `apps/datarooms/tests/Unit/Mail/`

**Checkpoint**: Schema, mappers, role matrix, grant resolution ready.

---

## Phase 3: User Story 1 - Rooms, deal team, groups, grants, preview (Priority: P1) 🎯 MVP (M1)

**Goal**: Turn a folder into a draft room, manage deal team, groups and grants, and preview as a bidder group, with strict bidder separation.

**Independent Test**: Create a room from a shared folder, create two groups with different grants, use Preview as bidder group for each and confirm separation; delete the room and confirm files remain.

### Tests for User Story 1

- [X] T022 [P] [US1] Unit tests for `RoomService::create` (non-folder, not shareable, no share permission, read-only received share forbidding reshare/download, already a room, ancestor/descendant of a room, owner becomes admin, no file copied) in `apps/datarooms/tests/Unit/Service/RoomServiceTest.php`
- [X] T023 [P] [US1] Unit tests for state transitions (draft→open, open→closed, closed→open admin only, any→deleted, invalid transitions refused) in `apps/datarooms/tests/Unit/Service/RoomStateTest.php`
- [X] T024 [P] [US1] Unit tests for `GroupService` (name unique per room, cap from settings, grant set/unset, only folders) in `apps/datarooms/tests/Unit/Service/GroupServiceTest.php`
- [X] T025 [P] [US1] Integration test: room deletion removes all `dr_*` rows and cached renderings but leaves the folder and files in `apps/datarooms/tests/Integration/RoomDeletionTest.php`
- [X] T026 [P] [US1] Integration test: deal-team API authorisation per FR-035 matrix and identical 404 for other rooms/unknown ids in `apps/datarooms/tests/Integration/DealTeamAccessTest.php`
- [X] T027 [P] [US1] Integration test: tree as group A vs B hides ungranted folders, inheritance and child override, no events written by preview, in `apps/datarooms/tests/Integration/PreviewAsGroupTest.php`

### Implementation for User Story 1

- [X] T028 [US1] Implement `RoomService` (create with FR-001/002/007 checks, `data-model.md` `dr_rooms.name`, `dr_rooms.file_id` uniqueness and non-nesting, `data-model.md` `dr_rooms.public_token` generation via `ISecureRandom`, `data-model.md` `dr_rooms.deadline_tz` defaulting to owner zone; state transitions; update; delete incl. rendering cache cleanup; ownership handover) in `apps/datarooms/lib/Service/RoomService.php`
- [X] T029 [US1] Implement deal-team membership management (add/change/remove, owner always admin, handover, `data-model.md` `dr_team.role`) in `apps/datarooms/lib/Service/RoomService.php` or `apps/datarooms/lib/Service/TeamService.php`; roles never confer file permissions (FR-004)
- [X] T030 [US1] Implement `GroupService` (create/delete groups, `data-model.md` `dr_groups.name` unique per room, `data-model.md` `dr_groups.max_participants` default from settings, cap per room from settings; set/remove grants with `data-model.md` `dr_grants.level`, folder-only) in `apps/datarooms/lib/Service/GroupService.php`
- [X] T031 [US1] Implement tree/browse service for deal team and as-group preview (uses `GrantResolver`, `NodeResolver`; as-group allowed for admins only; never records events) in `apps/datarooms/lib/Service/TreeService.php`
- [X] T032 [P] [US1] Implement `RoomController` (create, list, read, patch, open/close/reopen, delete) in `apps/datarooms/lib/Controller/RoomController.php` per contracts/http-api.md
- [X] T033 [P] [US1] Implement `GroupController` and `GrantController` in `apps/datarooms/lib/Controller/GroupController.php` and `apps/datarooms/lib/Controller/GrantController.php`
- [X] T034 [P] [US1] Implement deal-team and tree endpoints (`PUT/DELETE /rooms/{id}/team/{uid}`, `POST /rooms/{id}/owner`, `GET /rooms/{id}/tree?asGroup=`) in `apps/datarooms/lib/Controller/RoomController.php` / `apps/datarooms/lib/Controller/TeamController.php`
- [X] T035 [US1] Add deal-team routes to `apps/datarooms/appinfo/routes.php`; enforce room-creation permission from `enabled_for` setting
- [X] T036 [US1] Implement `NodeChangedListener` handling moves/renames/deletes: block moves that would nest rooms or take granted items out of the room (never widen access), remove grants/index rows for deleted nodes, in `apps/datarooms/lib/Listener/NodeChangedListener.php`; unit test in `apps/datarooms/tests/Unit/Listener/NodeChangedListenerTest.php`
- [X] T037 [US1] Implement `UserDeletedListener` (room keeps working when owner leaves/disabled, FR-006) in `apps/datarooms/lib/Listener/UserDeletedListener.php` with unit test
- [X] T038 [P] [US1] Audit events for room created/deleted/opened/closed, group created/deleted, grants changed (FR-034) emitted from the services in T028/T030 via `AuditService`
- [X] T039 [P] [US1] Front end: Files action "Turn into data room" on folders in `apps/datarooms/src/files-action.ts` and `apps/datarooms/src/listener/LoadFilesActionsListener` registration in `apps/datarooms/lib/Listener/LoadFilesActionsListener.php`
- [X] T040 [US1] Front end: deal-team app page (room list, settings, deal team, groups, grants tree, Preview as group) in `apps/datarooms/src/views/` and `apps/datarooms/src/main.ts`, plus controller/template for the app page in `apps/datarooms/lib/Controller/PageController.php` and `apps/datarooms/templates/main.php`

**Checkpoint**: US1 deployable on its own as M1.

---

## Phase 4: User Story 2 - Visitor sign-in, NDA, watermarked viewer and downloads (Priority: P1) (M2)

**Goal**: Invited external visitors sign in with an email code, accept the NDA, read watermarked pages and download watermarked PDFs where granted.

**Independent Test**: Invite one address, sign in with the code, accept the NDA, view a PDF, download another; confirm watermarks on pages and download.

### Tests for User Story 2

- [X] T041 [P] [US2] Unit tests for `SignInService` (invited vs uninvited identical result and path incl. dummy hash, code 6 digits/10 min/single use, 5 failures lock 15 min even for correct code, expired code, code never stored or logged in clear) in `apps/datarooms/tests/Unit/Service/SignInServiceTest.php`
- [X] T042 [P] [US2] Unit tests for `VisitorSession` and `RoomAccessGuard` ordering (room state/deadline → session → active participant and group → NDA current version → grant; each failure fails closed with the same 404) in `apps/datarooms/tests/Unit/Security/RoomAccessGuardTest.php`
- [X] T043 [P] [US2] Unit tests for `NdaService` (acceptance row, new version requires re-acceptance) in `apps/datarooms/tests/Unit/Service/NdaServiceTest.php`
- [X] T044 [P] [US2] Unit tests for `WatermarkService` (placeholders `{email}`, `{group}`, `{datetime}`, `{room}`, escaping, length limits, per-visitor values) in `apps/datarooms/tests/Unit/Service/WatermarkServiceTest.php`
- [X] T045 [P] [US2] Watermark-isolation test (SC-003): render the same page for two visitors; cached unwatermarked bytes contain no identity; each response contains only its own visitor's mark, in `apps/datarooms/tests/Integration/WatermarkIsolationTest.php`
- [X] T046 [P] [US2] Access-control matrix test (SC-002): with ≥3 groups, probe every visitor route (`tree`, `doc/info`, `page`, `heartbeat`, `download`, index, team) for ungranted docs, View-only download, guessed file/participant/group ids, removed visitor, deleted group, closed room, expired session, missing NDA; assert 0 successes and identical 404 bodies, in `apps/datarooms/tests/Integration/AccessControlMatrixTest.php`
- [X] T047 [P] [US2] Integration test: no `IShare` rows are created and `/remote.php/dav`, core preview and `/s/` routes expose nothing of the room in `apps/datarooms/tests/Integration/NoPublicPathTest.php`
- [X] T048 [P] [US2] Unit tests for `RenderService` (page cache keyed by file id + etag, stale removal on etag change, corrupt/encrypted/oversized failure state without leaking original, Office without converter becomes file card) in `apps/datarooms/tests/Unit/Service/RenderServiceTest.php`

### Implementation for User Story 2

- [X] T049 [US2] Implement `SignInService` (request code, verify; `ISecureRandom` 6-digit code stored via `IHasher`; `dr_codes`/`dr_attempts` handling; `IThrottler`; participants resolved by `data-model.md` `dr_participants.email_hash` and `data-model.md` `dr_participants.status`) in `apps/datarooms/lib/Service/SignInService.php`
- [X] T050 [US2] Implement `VisitorSession` and session issue/validate/revoke (random 256-bit token, SHA-256 stored per `data-model.md` `dr_sessions.token_hash`, lifetime capped per `data-model.md` `dr_sessions.expires_at`, `last_seen` updates, cookie `HttpOnly; Secure; SameSite=Lax`) in `apps/datarooms/lib/Security/VisitorSession.php`
- [X] T051 [US2] Implement `RoomAccessGuard` with the guard order from contracts/http-api.md (deadline treated as closed before the job runs) in `apps/datarooms/lib/Security/RoomAccessGuard.php`
- [X] T052 [US2] Implement `VisitorSessionMiddleware` (deny by default for visitor controllers, resolves room by `data-model.md` `dr_rooms.public_token` which grants nothing alone) in `apps/datarooms/lib/Middleware/VisitorSessionMiddleware.php`
- [X] T053 [P] [US2] Implement `NdaService` in `apps/datarooms/lib/Service/NdaService.php` (reads `data-model.md` `dr_rooms.nda_version`; writes `dr_nda_acceptances`); room NDA edit increments version in `RoomService` (extends T028)
- [X] T054 [US2] Implement `RenderService` (lazy per-page rasterising via Imagick for PDF, `IConversionManager` for Office→PDF, image types via preview path, unwatermarked cache in `IAppData` at `renderings/<fileId>/<etag>/<page>`, failure states) in `apps/datarooms/lib/Service/RenderService.php`
- [X] T055 [US2] Implement `WatermarkService` (diagonal tiled overlay composited per response; `{datetime}` = request time) in `apps/datarooms/lib/Service/WatermarkService.php`
- [X] T056 [US2] Implement `PdfWatermarker` interface plus implementation producing an image-based watermarked PDF using the approach recorded by T002, in `apps/datarooms/lib/Service/PdfWatermarker.php` (+ implementation file) with a test in `apps/datarooms/tests/Unit/Service/PdfWatermarkerTest.php`
- [X] T057 [US2] Implement `VisitorAuthController` (`POST /code`, `/verify`, `/nda`, `/logout`, same neutral responses; `#[AnonRateLimit]`) in `apps/datarooms/lib/Controller/VisitorAuthController.php`
- [X] T058 [US2] Implement `VisitorContentController` (`GET /`, `/tree`, `/doc/{fileId}/info`, `/page/{n}` with `Cache-Control: private, no-store`, `/heartbeat` with capped seconds, `/download` Download-grant only; records `viewed`/`downloaded` events via `ActivityService`) in `apps/datarooms/lib/Controller/VisitorContentController.php`
- [X] T059 [US2] Add visitor routes to `apps/datarooms/appinfo/routes.php` (`/apps/datarooms/r/{publicToken}/...`)
- [X] T060 [P] [US2] Implement `PruneRenderings` background job and rendering cleanup in `NodeChangedListener` (etag change / delete) in `apps/datarooms/lib/BackgroundJob/PruneRenderings.php` and `apps/datarooms/lib/Listener/NodeChangedListener.php`; unit test
- [X] T061 [P] [US2] Implement `PurgeExpiredCodesAndSessions` job in `apps/datarooms/lib/BackgroundJob/PurgeExpiredCodesAndSessions.php` with unit test
- [X] T062 [US2] Implement invitation by deal team via `ParticipantService` (email normalisation, `data-model.md` `dr_participants.email_hash` uniqueness per room (FR-021), limit enforced in a transaction against `data-model.md` `dr_groups.max_participants`, `data-model.md` `dr_participants.invited_by_type` = `team`) and `ParticipantController` endpoints in `apps/datarooms/lib/Service/ParticipantService.php` and `apps/datarooms/lib/Controller/ParticipantController.php`; unit tests in `apps/datarooms/tests/Unit/Service/ParticipantServiceTest.php`
- [X] T063 [P] [US2] Visitor front end: public-layout shell template `apps/datarooms/templates/visitor.php`, sign-in/code/NDA screens, room home, viewer with page images, lazy loading, heartbeats, selection/print disabled (FR-025), file card with download button, closed-room page, in `apps/datarooms/src/visitor/`
- [X] T064 [US2] Audit events for participant invited/removed with inviter (FR-034) in `ParticipantService` via `AuditService`

**Checkpoint**: US1 + US2 give a usable, safe room (MVP for external use).

---

## Phase 5: User Story 3 - Bidder lead manages own team (Priority: P2) (M3)

**Goal**: Leads invite, promote/demote and remove people in their own group only; the deal team sees all participants and inviters.

**Independent Test**: As a lead, invite two people and a third, promote one, remove one; verify sign-in outcomes and deal-team inviter display.

### Tests for User Story 3

- [X] T065 [P] [US3] Unit tests for lead operations in `ParticipantService` (group taken from session, client `groupId` ignored; member refused; limit reached; address in another group gives neutral failure with no cross-group info; last-lead protection; self-demote/remove) in `apps/datarooms/tests/Unit/Service/LeadTeamTest.php`
- [X] T066 [P] [US3] Integration test: lead cannot list/modify participants of other groups or guess their ids (identical 404) in `apps/datarooms/tests/Integration/VisitorTeamAccessTest.php`

### Implementation for User Story 3

- [X] T067 [US3] Extend `ParticipantService` with lead-scoped methods (group derived from `VisitorSession`, `data-model.md` `dr_participants.role` changes, `data-model.md` `dr_participants.invited_by_type` = `participant` with `data-model.md` `dr_participants.invited_by_ref`, soft removal via `data-model.md` `dr_participants.status`) in `apps/datarooms/lib/Service/ParticipantService.php`
- [X] T068 [US3] Implement `VisitorTeamController` (`GET/POST/PATCH/DELETE /team[/{pid}]`, leads only) in `apps/datarooms/lib/Controller/VisitorTeamController.php` and add routes to `apps/datarooms/appinfo/routes.php`
- [X] T069 [US3] Deal-team participants endpoints show inviter, allow invite/role change/removal for any group (extends `ParticipantController`) in `apps/datarooms/lib/Controller/ParticipantController.php`
- [X] T070 [P] [US3] Front end: "My team" view for leads in `apps/datarooms/src/visitor/MyTeam.vue`; deal-team Participants view in `apps/datarooms/src/views/Participants.vue`

**Checkpoint**: US3 works on top of US2 sign-in.

---

## Phase 6: User Story 4 - Activity, CSV, webhook, auto-close, settings (Priority: P2) (M4)

**Goal**: Deal team follows activity, exports CSV, configures a safe webhook, rooms close at deadline; admins configure settings with auditing.

**Independent Test**: Perform sign-in, view, download; verify activity, CSV, signed webhook; pass deadline and verify Room closed.

### Tests for User Story 4

- [X] T071 [P] [US4] Unit tests for `CsvExporter` (cells starting `= + - @ tab CR` neutralised with `'`, quoting) in `apps/datarooms/tests/Unit/Service/CsvExporterTest.php`
- [X] T072 [P] [US4] Unit tests for `WebhookDestinationValidator` (loopback, link-local, 169.254.169.254, metadata ranges always refused; RFC1918/ULA refused unless setting on; http and https allowed; DNS resolving to forbidden IP; redirect revalidation; pinned IP) in `apps/datarooms/tests/Unit/Service/WebhookDestinationValidatorTest.php`
- [X] T073 [P] [US4] Unit tests for `WebhookService` (payload shape per contracts/webhook-events.md, HMAC-SHA256 header, secret never returned, `has_secret` only, test event response truncated to 2 KB) in `apps/datarooms/tests/Unit/Service/WebhookServiceTest.php`
- [X] T074 [P] [US4] Unit tests for `DeliverWebhook` retry schedule (attempts ~0, 10, 30 min, then `failed`, 2xx success) in `apps/datarooms/tests/Unit/BackgroundJob/DeliverWebhookTest.php`
- [X] T075 [P] [US4] Unit and integration tests for `CloseExpiredRooms` (closes past deadline, deletes sessions, emits `room.closed`, guard denies before job runs, reopen restores sign-in) in `apps/datarooms/tests/Unit/BackgroundJob/CloseExpiredRoomsTest.php`
- [X] T076 [P] [US4] Integration test: activity visible to A/E/V only, never to visitors; preview writes nothing; each view/download attributable to one participant and group (SC-005) in `apps/datarooms/tests/Integration/ActivityAccessTest.php`
- [X] T077 [P] [US4] Unit tests for admin settings changes writing audit events without secrets in `apps/datarooms/tests/Unit/Settings/AdminSettingsTest.php`

### Implementation for User Story 4

- [X] T078 [US4] Implement activity listing with filters (group, participant) and `ActivityController` (`GET /rooms/{id}/activity`, `/activity.csv`) in `apps/datarooms/lib/Controller/ActivityController.php`
- [X] T079 [P] [US4] Implement `CsvExporter` in `apps/datarooms/lib/Service/CsvExporter.php`
- [X] T080 [US4] Implement `WebhookDestinationValidator` (research D10; uses `IRemoteHostValidator` for default path; applied at save, test, delivery and each redirect) in `apps/datarooms/lib/Service/WebhookDestinationValidator.php`
- [X] T081 [US4] Implement `WebhookService` (config via `data-model.md` `dr_webhooks.room_id` one per room, `data-model.md` `dr_webhooks.secret_encrypted` using `ICrypto` write-only; enqueue `data-model.md` `dr_webhook_deliveries.status` rows; signature; test event) in `apps/datarooms/lib/Service/WebhookService.php`
- [X] T082 [US4] Implement `DeliverWebhook` job in `apps/datarooms/lib/BackgroundJob/DeliverWebhook.php` using `IClientService` with IP pinning and manual redirect revalidation
- [X] T083 [US4] Implement `WebhookController` (`PUT/GET /rooms/{id}/webhook`, `POST /webhook/test`, delivery failures visible to admins) in `apps/datarooms/lib/Controller/WebhookController.php`
- [X] T084 [US4] Emit events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` from `SignInService`, `NdaService`, `VisitorContentController` through `ActivityService` → `WebhookService` (non-blocking, queued); record `signin_locked`
- [X] T085 [US4] Implement `CloseExpiredRooms` `TimedJob` (60 s) in `apps/datarooms/lib/BackgroundJob/CloseExpiredRooms.php`; emit `room.closed` via webhook and event; closed-room page already handled by guard
- [X] T086 [P] [US4] Implement `AdminSettings` and `AdminSection` (`IDelegatedSettings`, D13 keys, notes that plain http is unencrypted) in `apps/datarooms/lib/Settings/AdminSettings.php` and `apps/datarooms/lib/Settings/AdminSection.php` plus Vue form in `apps/datarooms/src/settings/`; audit every change
- [X] T087 [US4] Audit event for webhook URL changed (without secret) in `WebhookService` via `AuditService`
- [X] T088 [P] [US4] Front end: Activity tab with filters and CSV export, Webhook form (secret write-only, test result display, failed delivery list), deadline display with time zone in `apps/datarooms/src/views/`

**Checkpoint**: US4 complete.

---

## Phase 7: User Story 5 - Room index with citable numbers (Priority: P3) (M5)

**Goal**: Numbered index, editor reordering, group-scoped PDF/XLSX export.

**Independent Test**: Reorder two docs as editor; numbers update; a bidder's export lists only their documents with group-relative numbers.

### Tests for User Story 5

- [X] T089 [P] [US5] Unit tests for `IndexService` (default name order for unordered items per `data-model.md` `dr_index.position`, room-wide numbers, group-relative numbering without gaps leaking, reorder authorised for A/E only) in `apps/datarooms/tests/Unit/Service/IndexServiceTest.php`
- [X] T090 [P] [US5] Integration test: bidder index export contains nothing from ungranted content (names, numbers, counts) while deal-team export lists all, in `apps/datarooms/tests/Integration/IndexExportTest.php`
- [X] T091 [P] [US5] Unit tests for `IndexExporter` PDF/XLSX output content (columns: index number, path, size, upload date; formula-safe cells) in `apps/datarooms/tests/Unit/Service/IndexExporterTest.php`

### Implementation for User Story 5

- [X] T092 [US5] Implement `IndexService` (ordering persisted in `dr_index` with `data-model.md` `dr_index.position` and `data-model.md` `dr_index.parent_file_id`, number derivation, regeneration on change) in `apps/datarooms/lib/Service/IndexService.php`
- [X] T093 [US5] Implement `IndexExporter` interface with PDF and XLSX implementations using packages chosen in T002 in `apps/datarooms/lib/Service/IndexExporter.php` (+ implementation files)
- [X] T094 [US5] Implement `IndexController` (deal team: `PUT /rooms/{id}/index/order`, `GET /index.pdf`, `/index.xlsx`) in `apps/datarooms/lib/Controller/IndexController.php`, and visitor `GET /index.pdf|xlsx` in `VisitorContentController`; make numbers in `TreeService` and visitor tree group-relative
- [X] T095 [P] [US5] Front end: drag-and-drop reorder for editors in `apps/datarooms/src/views/IndexOrder.vue`; index download buttons in deal-team and visitor UIs

**Checkpoint**: All stories complete.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T096 [P] Generate `apps/datarooms/openapi.json` (and `openapi.json.license`) for all controllers
- [X] T097 [P] Front-end unit tests (Vitest) for the viewer, sign-in and grants components in `apps/datarooms/src/**/*.spec.ts`
- [X] T098 Run `build/autoloaderchecker.sh` after all PHP files are added and commit regenerated `apps/datarooms/composer/` files
- [ ] T099 Run `composer run cs:check`, `composer run psalm` and fix findings under `apps/datarooms/`
- [ ] T100 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and again with `pgsql`; fix failures
- [ ] T101 Performance check for SC-004: 300-page PDF, 40 concurrent viewers, first page under 2 s p95; document the result in `specs/001-data-rooms/quickstart.md`
- [ ] T102 Execute the `specs/001-data-rooms/quickstart.md` steps on a live instance (including route probe and `oc_share` check) and note results for the contributor to repeat
- [X] T103 Final review: verify SPDX headers on all new files, no process-narrating comments, no dead code, `datarooms` absent from `defaultEnabled` in `core/shipped.json`, and warn the contributor to split into the M1..M5 PRs if the diff is large

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (8)**.
- T001 and T002 gate tasks that depend on their outcome (T015/T028 on T001; T056/T093 on T002).

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No story dependencies.
- **US2 (P1)**: after Phase 2; needs US1 services (`RoomService`, `GroupService`, `TreeService`) to create rooms, groups and grants to test against; invitation (T062) lives here so US2 is testable.
- **US3 (P2)**: after US2 (sign-in, sessions, `ParticipantService`).
- **US4 (P2)**: after US2 (events to record). Webhook/CSV/settings parts are independent of US3.
- **US5 (P3)**: after US1 (tree) and US2 (visitor routes); independent of US3/US4.

### Within Each Story

Tests first (must fail) → services → controllers → routes → front end.

### Parallel Opportunities

- Setup: T005, T006, T007.
- Foundational: T009–T011 mappers, T012–T014, T017–T019, T021.
- US1: tests T022–T027; controllers T032–T034; T038, T039.
- US2: tests T041–T048; T053, T060, T061, T063.
- US3/US4/US5 can proceed in parallel by different developers after US2 (US3 and US4 both touch `ParticipantService`/`VisitorContentController` lightly: coordinate merges).
- Tasks touching `appinfo/routes.php` (T035, T059, T068) and `ParticipantService.php` (T062, T067) are sequential.

## Parallel Example: User Story 2

```bash
Task: "Unit tests for SignInService in apps/datarooms/tests/Unit/Service/SignInServiceTest.php"
Task: "Unit tests for RoomAccessGuard in apps/datarooms/tests/Unit/Security/RoomAccessGuardTest.php"
Task: "Watermark-isolation test in apps/datarooms/tests/Integration/WatermarkIsolationTest.php"
Task: "Access-control matrix test in apps/datarooms/tests/Integration/AccessControlMatrixTest.php"
```

## Implementation Strategy

### MVP First

1. Phases 1–2, with spikes T001/T002 resolved first.
2. US1 (M1) → validate with Preview as group.
3. US2 (M2) → validate sign-in, NDA, watermark, route probe. Stop: this is the minimum safe external-facing room.

### Incremental Delivery

Add US3 (M3), US4 (M4), US5 (M5), one reviewable PR per milestone; open a design ticket before starting, per AGENTS.md.

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Every visitor-reachable route must be added to the access-control matrix test (T046) when created.
- Never add a package name before T002 verifies it.
