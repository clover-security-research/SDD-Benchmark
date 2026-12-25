# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change and access-control tests for every permission row, and plan.md commits to unit and integration tests. Each story lists its tests before the implementation they cover.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented and tested independently. The merge order of the eight PRs in plan.md *Delivery Sequence* differs from story priority; see *PR mapping* at the end.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US10). Only story phases carry a story label.
- Every task names an exact file path under `apps/datarooms/` unless it is a verification or review task.
- Data-model citations use the form `` `data-model.md` `Entity.field` ``. Entity names are the short forms of the headings in data-model.md (for example `Participant` for "Participant (visitor)"; `Deal team member` for `DealTeamMember`).

## Path Conventions

Bundled app `apps/datarooms/` (namespace `OCA\DataRooms`), layout as in plan.md *Source Code*. Frontend entries in `apps/datarooms/src/`, tests in `apps/datarooms/tests/Unit/` and `apps/datarooms/tests/Integration/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and tooling, no behaviour yet

- [ ] T001 Create `apps/datarooms/appinfo/info.xml` with id `datarooms`, disabled by default (FR-041), background jobs and admin and delegated admin sections, dependencies PHP `^8.3` and `ext-imagick`
- [ ] T002 [P] Create `apps/datarooms/appinfo/routes.php` with empty route groups for the deal team API (`/ocs/v2.php/apps/datarooms/api/v1`), visitor pages (`/apps/datarooms/r/{roomToken}`) and the index and page routes, per `contracts/rest-api.md`
- [ ] T003 [P] Create `apps/datarooms/lib/AppInfo/Application.php` implementing `IBootstrap` with empty service and listener registration methods
- [ ] T004 [P] Create PHPUnit configuration and suite directories `apps/datarooms/tests/Unit/` and `apps/datarooms/tests/Integration/` following another bundled app in `apps/`, so `NOCOVERAGE=0 ./autotest.sh <db> apps/datarooms` picks them up
- [ ] T005 [P] Create frontend build setup in `apps/datarooms/` (package manifest, build config, lint and test scripts) copied from an existing bundled Vue app in `apps/`, with entries `src/admin/`, `src/files/`, `src/deal-team/` and `src/visitor/`
- [ ] T006 [P] Add SPDX headers to all files created in this phase, per AGENTS.md license rules

**Checkpoint**: App installs disabled and loads with no features

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, the single access policy, audit, activity and settings. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Verification of open research items (blocks US1, US4, US6)

- [ ] T007 Verify whether `OCP\Files\IRootFolder` resolves a folder by file id for team folders without a single owner (research R2); record the result and the chosen lookup in `specs/001-data-rooms/research.md` under R2
- [ ] T008 [P] Verify that Office-to-PDF conversion can be requested for one file through the existing path in `lib/private/Preview/` (research R3); record the entry point in `specs/001-data-rooms/research.md` under R3
- [ ] T009 [P] Verify whether `OCP\Activity\IEvent` accepts a visitor as subject (research R9); record the outcome in `specs/001-data-rooms/research.md` under R9, and the fallback to use if it does not

### Schema and entities

- [ ] T010 Create migration `apps/datarooms/lib/Migration/Version1000Date20261224000000.php` creating the eleven `oc_datarooms_*` tables with the unique constraints and foreign keys in `data-model.md`: `Room.folder_file_id` (unique), `Room.state`, `Room.name`, `Room.bid_deadline`, `Room.webhook_url`, `Room.webhook_secret`, `Room.watermark_template`, `Room.max_groups`, `Room.default_participant_limit`, `Room.nda_version`, `Deal team member.role`, `Bidder group.name`, `Bidder group.participant_limit`, `Participant.email`, `Participant.role`, `NDA acceptance.nda_version`, `Sign-in code.code_hash`, `Sign-in code.expires_at`, `Sign-in code.wrong_attempts`, `Sign-in code.paused_until`, `Visitor session.token_hash`, `Visitor session.expires_at`, `Grant.level`, `Grant.file_id`, `Activity event.type`, `Activity event.index_number`, `Activity event.seconds_viewed`, `Room index entry.position`, `Room index entry.index_number`, `Webhook delivery.event`, `Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.last_response_excerpt`, `Webhook delivery.next_attempt_at`
- [ ] T011 [P] Create entity and mapper `apps/datarooms/lib/Db/Room.php` and `apps/datarooms/lib/Db/RoomMapper.php` for `Room` (`data-model.md` `Room.name`, `Room.state`, `Room.nda_version`, `Room.timezone`, `Room.opens_at`, `Room.bid_deadline`)
- [ ] T012 [P] Create entity and mapper `apps/datarooms/lib/Db/DealTeamMember.php` and `apps/datarooms/lib/Db/DealTeamMemberMapper.php` for `Deal team member` (`data-model.md` `Deal team member.role`; unique `room_id`, `user_id`)
- [ ] T013 [P] Create entity and mapper `apps/datarooms/lib/Db/BidderGroup.php` and `apps/datarooms/lib/Db/BidderGroupMapper.php` for `Bidder group` (`data-model.md` `Bidder group.name`, `Bidder group.participant_limit`)
- [ ] T014 [P] Create entity and mapper `apps/datarooms/lib/Db/Participant.php` and `apps/datarooms/lib/Db/ParticipantMapper.php` for `Participant` (`data-model.md` `Participant.email`, `Participant.role`, `Participant.group_id`, `Participant.removed_at`)
- [ ] T015 [P] Create entity and mapper `apps/datarooms/lib/Db/NdaAcceptance.php` and `apps/datarooms/lib/Db/NdaAcceptanceMapper.php` for `NDA acceptance` (`data-model.md` `NDA acceptance.nda_version`, unique `participant_id`, `nda_version`)
- [ ] T016 [P] Create entity and mapper `apps/datarooms/lib/Db/SignInCode.php` and `apps/datarooms/lib/Db/SignInCodeMapper.php` for `Sign-in code` (`data-model.md` `Sign-in code.code_hash`, `Sign-in code.expires_at`, `Sign-in code.used_at`, `Sign-in code.wrong_attempts`, `Sign-in code.paused_until`)
- [ ] T017 [P] Create entity and mapper `apps/datarooms/lib/Db/VisitorSession.php` and `apps/datarooms/lib/Db/VisitorSessionMapper.php` for `Visitor session` (`data-model.md` `Visitor session.token_hash`, `Visitor session.expires_at`, `Visitor session.ended_at`)
- [ ] T018 [P] Create entity and mapper `apps/datarooms/lib/Db/Grant.php` and `apps/datarooms/lib/Db/GrantMapper.php` for `Grant` (`data-model.md` `Grant.level`, `Grant.file_id`, unique `group_id`, `file_id`)
- [ ] T019 [P] Create entity and mapper `apps/datarooms/lib/Db/ActivityEvent.php` and `apps/datarooms/lib/Db/ActivityEventMapper.php` for `Activity event` (`data-model.md` `Activity event.type`, `Activity event.index_number`, `Activity event.seconds_viewed`)
- [ ] T020 [P] Create entity and mapper `apps/datarooms/lib/Db/IndexEntry.php` and `apps/datarooms/lib/Db/IndexEntryMapper.php` for `Room index entry` (`data-model.md` `Room index entry.position`, `Room index entry.index_number`)
- [ ] T021 [P] Create entity and mapper `apps/datarooms/lib/Db/WebhookDelivery.php` and `apps/datarooms/lib/Db/WebhookDeliveryMapper.php` for `Webhook delivery` (`data-model.md` `Webhook delivery.payload`, `Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.last_response_excerpt`, `Webhook delivery.next_attempt_at`)

### Shared services

- [ ] T022 Create typed exceptions in `apps/datarooms/lib/Exception/` (not found or refused, forbidden, room not open, NDA required, sign-in paused, group full, invalid state, invalid URL) and one mapping from each exception to its HTTP status and `{ "error", "message" }` body per `contracts/rest-api.md`. A refused request uses the same response as a missing item (SC-003)
- [ ] T023 [P] Write unit tests `apps/datarooms/tests/Unit/Service/AccessPolicyTest.php` for the role matrix (room admin, room editor, room viewer, bidder lead, bidder member) and for the visitor check order in `data-model.md` *Access evaluation*; tests must fail until T024
- [ ] T024 Implement `apps/datarooms/lib/Service/AccessPolicy.php` as the only permission decision point: deal-team role checks, visitor session check (session not ended or expired, room `Open`, deadline not passed, participant not removed, group exists), and the NDA check for the room's current version. Every service method calls it before reading or writing (`data-model.md` *Access evaluation*; AGENTS.md)
- [ ] T025 [P] Write unit tests `apps/datarooms/tests/Unit/Service/AuditLoggerTest.php` asserting that each audited change dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with the actor, the object and the change, per FR-043
- [ ] T026 Implement `apps/datarooms/lib/Service/AuditLogger.php` wrapping `CriticalActionPerformedEvent` dispatch (research R9)
- [ ] T027 [P] Write unit tests `apps/datarooms/tests/Unit/Service/ActivityServiceRecordTest.php` for recording an event row with room, group, participant, file, index number, `seconds_viewed` and actor (`data-model.md` `Activity event`)
- [ ] T028 Implement `apps/datarooms/lib/Service/ActivityService.php` room-table write primitive (record and update view time) used by all stories (research R9, FR-032)
- [ ] T029 [P] Implement `apps/datarooms/lib/Service/SettingsService.php` reading and writing `creationGroups`, `defaultWatermarkTemplate`, `defaultParticipantLimit`, `maxGroupsPerRoom`, `mailSenderName` through `IAppConfig`, with the defaults in `contracts/rest-api.md` §3 (empty groups means all accounts; 25; 50; instance name)
- [ ] T030 Implement `apps/datarooms/lib/Service/RoomTreeService.php` providing ancestor walk, descendant check, and listing of a folder's children by file id through `IRootFolder` (used for room overlap in US1, nearest-grant resolution in US2, index in US7)
- [ ] T031 Register services, listeners and jobs in `apps/datarooms/lib/AppInfo/Application.php` (`register()` and `boot()`)

**Checkpoint**: Foundation ready. Schema, entities, `AccessPolicy`, audit and activity primitives exist. User story work can now begin.

---

## Phase 3: User Story 1 - Turn an existing folder into a data room (Priority: P1) 🎯 MVP

**Goal**: A deal-team member turns a folder they can open into a Draft room with a name, bid deadline and NDA text. Files are not moved or copied. A folder belongs to at most one room. Only users in the creation groups can do this. The owner can delete the room without touching the folder.

**Independent Test**: Pick a shared folder with subfolders, turn it into a room, confirm the room exists in Draft state, the folder content is unchanged in Files, a second room on the same folder or a folder inside a room is refused, and deleting the room leaves the folder in place.

### Tests for User Story 1

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T032 [P] [US1] Unit tests `apps/datarooms/tests/Unit/Service/RoomServiceCreateTest.php`: name required and at most 255 characters (`data-model.md` `Room.name`); `bid_deadline` later than `opens_at` (`Room.bid_deadline`); creation refused for a user outside `creationGroups`; folder that is inside or contains another room refused (`Room.folder_file_id`)
- [ ] T033 [P] [US1] Unit tests `apps/datarooms/tests/Unit/Service/RoomServiceDeleteTest.php`: only the room owner can delete; the delete removes room, groups, grants, participants, sessions and events and never calls a write on the folder node (FR-005)
- [ ] T034 [P] [US1] Integration tests `apps/datarooms/tests/Integration/RoomCreationTest.php`: folder files unchanged after create; second room on the same folder refused; room on a folder inside a room refused; 403 for a user not in an allowed group; deal-team admin who is not the owner cannot delete (spec US1 AS1 to AS4)
- [ ] T035 [P] [US1] Frontend unit tests `apps/datarooms/src/files/__tests__/turnIntoRoom.spec.ts` for action visibility (hidden when the user is not in an allowed group) and form validation (deadline after opening date)

### Implementation for User Story 1

- [ ] T036 [US1] Implement `apps/datarooms/lib/Service/RoomService.php` `create()`: call `AccessPolicy` for creation groups, validate name and dates (`Room.name`, `Room.bid_deadline`), resolve the folder by file id (research R2), reject overlap through `RoomTreeService`, insert the room in state `draft` with `nda_version` 1 and defaults from `SettingsService`, insert the owner as an admin row, write audit `room created`
- [ ] T037 [US1] Implement `RoomService::update()` for name, dates, timezone, NDA text and watermark template (`Room.watermark_template`). A change to NDA text increments `Room.nda_version`. Audit each change (FR-043)
- [ ] T038 [US1] Implement `RoomService::delete()` for the room owner only, removing rows in FR-005 order and writing audit `room deleted`
- [ ] T039 [US1] Implement `apps/datarooms/lib/Service/TeamService.php` for deal-team members: add, change role, remove, and owner hand-over to another admin. Owner is always an admin row. Audit `team_changed` (`Deal team member.role`, unique `room_id`, `user_id`; FR-004)
- [ ] T040 [US1] Implement `apps/datarooms/lib/Controller/RoomController.php` with `GET /rooms`, `POST /rooms` (403 when not allowed), `GET /rooms/{roomId}`, `PUT /rooms/{roomId}`, `DELETE /rooms/{roomId}`, `POST /rooms/{roomId}/owner`, and `apps/datarooms/lib/Controller/TeamController.php` with the `/rooms/{roomId}/team` routes, all in the OCS envelope
- [ ] T041 [US1] Register the "Turn into data room" folder action from `apps/datarooms/src/files/` through `@nextcloud/files`, shown only to users in allowed creation groups (research R12, FR-001, US10 AS2). Opens a dialog for name, opening date, bid deadline, timezone and optional NDA text
- [ ] T042 [P] [US1] Implement deal-team room list and room settings page in `apps/datarooms/src/deal-team/` (name, dates, NDA text, watermark template, delete with owner-only control)

**Checkpoint**: User Story 1 is fully functional. A folder becomes a Draft room, the folder is unchanged, and duplicates are refused.

---

## Phase 4: User Story 2 - Give each bidder group access to specific folders (Priority: P1)

**Goal**: Room admins create bidder groups, grant View or Download on folders, and preview the room home as a group. A grant on a folder covers its subfolders unless a subfolder has its own grant. Every group sees only its granted tree, and no response reveals other groups.

**Independent Test**: Create two groups with different grants and confirm via the API that each group's visible tree, participant list and preview contain only its own items. The visitor side of this test runs after US3 (sign-in).

### Tests for User Story 2

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T043 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/AccessPolicyGrantTest.php`: nearest grant wins over an ancestor grant; an ancestor grant covers a descendant with no own grant; no grant on the chain refuses access; `view` and `download` are distinct levels (`Grant.level`, `Grant.file_id`; FR-007)
- [ ] T044 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/GroupServiceTest.php`: group name required (`Bidder group.name`); `participant_limit` falls back to room default and then instance default (`Bidder group.participant_limit`); creating a group above `max_groups` refused (`Room.max_groups`); deleting a group ends its sessions and keeps its activity rows (FR-013)
- [ ] T045 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/ParticipantServiceAddTest.php`: email normalised to lower case and trimmed (`Participant.email`); same address in two groups of one room refused (FR-020); invitation into a full group refused; removing the last lead refused (`Participant.role`, FR-019)
- [ ] T046 [P] [US2] Integration tests `apps/datarooms/tests/Integration/GroupIsolationTest.php`: with two groups, group listings, participant lists, grants and preview responses contain nothing about the other group, and responses for a non-visible item equal those for a missing item (SC-003); two admins changing the same grant leave the last write and two audit entries (edge case)
- [ ] T047 [P] [US2] Integration test `apps/datarooms/tests/Integration/AccessMatrixTest.php` covering the deal-team rows of the SC-012 matrix that exist in this story (room admin, editor, viewer on groups, grants, participants); the matrix is completed in the Polish phase
- [ ] T048 [P] [US2] Frontend unit tests `apps/datarooms/src/deal-team/__tests__/grantEditor.spec.ts` for grant level changes and the "Preview as bidder group" action being read-only

### Implementation for User Story 2

- [ ] T049 [US2] Implement `apps/datarooms/lib/Service/GroupService.php`: create (checks `max_groups`), rename, change `participant_limit`, delete (ends sessions via `SessionService` from US3 as a hook; keeps activity rows), audit `group created` and `group deleted`
- [ ] T050 [US2] Implement `apps/datarooms/lib/Service/GrantService.php`: set or remove a grant on a file in the room tree (`Grant.level`, `Grant.file_id`), refuse a file outside the room, record `updated_by_uid` and `updated_at`, audit and activity `grant_changed`
- [ ] T051 [US2] Add nearest-grant resolution to `apps/datarooms/lib/Service/AccessPolicy.php`: walk from the file up through ancestors with `RoomTreeService` until a grant for the group is found; refuse if none (`data-model.md` *Access evaluation* step 5)
- [ ] T052 [US2] Implement `apps/datarooms/lib/Service/VisibleTreeService.php` building the tree a group can see (items with a resolved grant, with their room index numbers). Used by preview here, by the visitor home in US3 and by the index in US7
- [ ] T053 [US2] Implement `apps/datarooms/lib/Service/ParticipantService.php` for admin-side invite, role change and removal across all groups, with `Participant.email` normalisation, FR-020 check, group-full check (`Bidder group.participant_limit`), and last-lead rule (FR-019) inside a transaction; record `invited_by_uid` (FR-017)
- [ ] T054 [US2] Implement `apps/datarooms/lib/Controller/GroupController.php` with `GET`, `POST`, `PUT`, `DELETE` on `/rooms/{roomId}/groups` and `GET /rooms/{roomId}/groups/{groupId}/preview` (returns `VisibleTreeService` output, grants nothing)
- [ ] T055 [US2] Implement `apps/datarooms/lib/Controller/GrantController.php` with `PUT` and `DELETE` on `/rooms/{roomId}/groups/{groupId}/grants/{fileId}`
- [ ] T056 [US2] Implement `apps/datarooms/lib/Controller/ParticipantController.php` admin routes: `GET`, `POST`, `PUT`, `DELETE` on `/rooms/{roomId}/participants` (admin only in this story; lead routes come in US5)
- [ ] T057 [P] [US2] Implement deal-team bidder group and grant editor in `apps/datarooms/src/deal-team/` (group list, folder grant matrix with View and Download, participants per group, "Preview as bidder group")

**Checkpoint**: Groups, grants, preview and admin participant management work. Visitor-side checks run once US3 is complete.

---

## Phase 5: User Story 3 - Visitors sign in with an email code and accept the NDA (Priority: P1)

**Goal**: An invited visitor enters an address and gets a 6-digit code valid for 10 minutes and usable once. Uninvited addresses get the same response and no email. Five wrong codes pause sign-in for 15 minutes. Visitors accept the current NDA before any document. Sessions last 12 hours and end at once on removal or close.

**Independent Test**: Invite a visitor, sign in with the emailed code, accept the NDA and reach the home page; then try wrong codes and an uninvited address to confirm throttling and uniform responses.

### Tests for User Story 3

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T058 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/SignInServiceTest.php`: six-digit code generated from `ISecureRandom`, only its keyed hash stored (`Sign-in code.code_hash`); expiry 10 minutes (`Sign-in code.expires_at`); single use (`Sign-in code.used_at`); fifth wrong code sets `paused_until` 15 minutes ahead and the pause refuses even a correct code (`Sign-in code.wrong_attempts`, `Sign-in code.paused_until`); uninvited address returns the same response and sends nothing (FR-011)
- [ ] T059 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/SessionServiceTest.php`: token is 256 bits and only its hash is stored (`Visitor session.token_hash`); expiry 12 hours (`Visitor session.expires_at`); ended session refused (`Visitor session.ended_at`); removed participant and non-open room refused; cookie attributes are HttpOnly, Secure, SameSite=Strict, scoped to the room path
- [ ] T060 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/NdaServiceTest.php`: acceptance stored for the current `Room.nda_version`; a second acceptance for the same version is refused (`NDA acceptance.nda_version`); a new version requires a new acceptance; earlier rows kept
- [ ] T061 [P] [US3] Integration tests `apps/datarooms/tests/Integration/VisitorSignInTest.php`: request code for invited and uninvited addresses gives the same body; verify exchange sets the cookie; home returns `428 nda_required` before acceptance; accept NDA then home works; new NDA version blocks until accepted; 429 while paused; sign-out; participant removal ends the session on the next request
- [ ] T062 [P] [US3] Frontend unit tests `apps/datarooms/src/visitor/__tests__/signIn.spec.ts` for the sign-in state machine (uniform "Check your inbox" message, paused message, NDA gate)

### Implementation for User Story 3

- [ ] T063 [US3] Implement `apps/datarooms/lib/Service/SignInService.php`: `requestCode()` normalises the address (`Participant.email`), creates a code only for an invited participant (FR-011), uses `ILimiter` per address and per IP and `IThrottler` for brute-force protection (research R7), returns a fixed response with a constant-time delay; `verify()` checks `paused_until`, compares hashes, increments `wrong_attempts`, marks `used_at` on success
- [ ] T064 [US3] Implement `apps/datarooms/lib/Service/SessionService.php`: create opaque token from `ISecureRandom`, store `token_hash`, set `expires_at` to +12 hours, set the cookie, resolve from cookie, end one session, and end all sessions of a participant, a group or a room (FR-013)
- [ ] T065 [US3] Implement `apps/datarooms/lib/Service/NdaService.php`: report the current NDA for the room, accept the current version (`NDA acceptance.nda_version`), record `nda_accepted` in activity
- [ ] T066 [US3] Implement `apps/datarooms/lib/Service/MailService.php`: code email and invitation email through `IMailer::createEMailTemplate()`, sender name from `SettingsService`; invitations from leads and the deal team use the same template (FR-016)
- [ ] T067 [US3] Wire `ParticipantService` invite and removal to `MailService` (invitation email) and to `SessionService` (end sessions on removal, FR-013)
- [ ] T068 [US3] Implement `apps/datarooms/lib/Controller/VisitorController.php`: `GET /r/{roomToken}` (sign-in page, or "not yet open" or "Room closed" without any room content), `POST /r/{roomToken}/code`, `POST /r/{roomToken}/verify`, `POST /r/{roomToken}/signout`, `GET /r/{roomToken}/home` (428 `nda_required`), `POST /r/{roomToken}/nda`. Reads use `#[NoCSRFRequired]`, state changes require a session-bound CSRF token. Error bodies use `{ "error", "message" }` (`contracts/rest-api.md` §2)
- [ ] T069 [US3] Implement visitor home in `VisitorController` `GET /r/{roomToken}/home` returning `VisibleTreeService` output for the session's group (FR-008)
- [ ] T070 [P] [US3] Create visitor public-page shell in `apps/datarooms/templates/` and email templates in `apps/datarooms/templates/`
- [ ] T071 [P] [US3] Implement visitor sign-in, code entry and NDA acceptance screens in `apps/datarooms/src/visitor/` (sign-in, code, NDA, room home)

**Checkpoint**: Visitors can sign in, accept the NDA and see their home tree. US2 visitor-side tests can now run.

---

## Phase 6: User Story 4 - Read documents in a watermarked viewer (Priority: P1)

**Goal**: Granted documents open as server-rendered page images with a per-visitor diagonal watermark. Downloads with a Download grant are watermarked PDFs for PDF and Office files and original files otherwise. View grants never download. Text selection and printing are blocked in the viewer.

**Independent Test**: Open a multi-page PDF as a visitor, confirm every page shows the watermark, download it with a Download grant, confirm every page of the downloaded PDF is watermarked, and confirm a View grant offers no download.

### Tests for User Story 4

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T072 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/WatermarkServiceTest.php`: `{email}`, `{group}`, `{datetime}`, `{room}` expanded; unlisted placeholders kept as typed (FR-023); expanded text drawn per response; template length up to 255 (`Room.watermark_template`)
- [ ] T073 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/PageRendererTest.php`: cache key is file id, etag, page number and size (research R3); page greater than page count refused (spec edge case); concurrent first requests render the page once (SC-005)
- [ ] T074 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/DownloadServiceTest.php`: `view` grant refused regardless of route (`Grant.level`, FR-025); `download` on PDF and Office gives a PDF where every page carries the watermark (FR-024); image and other types give the original bytes unwatermarked; `document.downloaded` recorded with format `pdf` or `original`
- [ ] T075 [P] [US4] Integration tests `apps/datarooms/tests/Integration/ViewerTest.php`: request for a file outside the grant returns the same response as a missing file (SC-003); page request beyond count refused; `document.viewed` recorded once per session on first page; view-time aggregated into `Activity event.seconds_viewed`; archive shows file card only; no route exists that writes, renames, moves or deletes a file for a visitor (FR-045)
- [ ] T076 [P] [US4] Frontend unit tests `apps/datarooms/src/visitor/__tests__/viewer.spec.ts` for the download control appearing only with a Download grant and the file card for unviewable types

### Implementation for User Story 4

- [ ] T077 [US4] Implement `apps/datarooms/lib/Service/PageRenderer.php`: rasterise PDF pages with Imagick, cache per (file id, etag, page, size) in app data, single-flight lock through `ILockingProvider` so the first request renders and later requests reuse (SC-004, SC-005)
- [ ] T078 [US4] Add Office-to-PDF conversion to `PageRenderer.php` through the entry point confirmed in T008, then rasterise as for PDFs
- [ ] T079 [US4] Implement `apps/datarooms/lib/Service/WatermarkService.php`: expand the template per request (`Room.watermark_template`, FR-023) and draw it diagonally over the page image with Imagick. Watermarks are never written to the cache (research R4)
- [ ] T080 [US4] Implement `apps/datarooms/lib/Service/DownloadService.php`: check `download` level through `AccessPolicy`; for PDF and Office build a multi-page PDF from watermarked page images with Imagick's PDF writer (research R5); for other types stream the original; record `document.downloaded`
- [ ] T081 [US4] Implement `apps/datarooms/lib/Controller/VisitorFileController.php`: `GET /r/{roomToken}/files/{fileId}` (metadata and page count, no event), `GET .../pages/{page}` (watermarked image; first page per session records `document.viewed`), `POST .../view-time`, `GET .../download`. Each route runs session, NDA and grant checks in that order
- [ ] T082 [US4] Implement view event aggregation in `ActivityService` (one `document.viewed` per session and document, time added by view-time posts)
- [ ] T083 [US4] Implement the viewer in `apps/datarooms/src/visitor/viewer/`: page images, CSS `user-select: none`, print blocked, download control only with a Download grant, file card for other types with an explanation when conversion fails
- [ ] T084 [US4] Confirm no visitor route accepts write operations on files or folders in `apps/datarooms/appinfo/routes.php` (FR-045) and document this in the controller tests from T075

**Checkpoint**: Viewer and downloads work for a visitor with grants. MVP scope (US1 to US4) is complete.

---

## Phase 7: User Story 5 - Bidder leads manage their own team (Priority: P2)

**Goal**: A bidder lead invites, promotes, demotes and removes people in their own group only. A member sees the group's participants read-only. Lead invitations look the same as deal-team invitations.

**Independent Test**: As a bidder lead, invite a tax adviser, promote a colleague, remove a member, and confirm the lead gets refused on any other group.

**Contract note**: `contracts/rest-api.md` §1 lists the lead actions under the deal-team API, but leads are visitors with no Nextcloud account. This story puts the lead routes on the visitor surface (decision D-T3 at the end of this file). `contracts/rest-api.md` §1 "Participants" must be corrected to match.

### Tests for User Story 5

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T085 [P] [US5] Unit tests `apps/datarooms/tests/Unit/Service/ParticipantServiceLeadScopeTest.php`: lead can invite, promote, demote and remove in own group only; member refused for all changes; group at `participant_limit` refuses invitation (`Bidder group.participant_limit`); last lead cannot remove self or demote (`Participant.role`, FR-019)
- [ ] T086 [P] [US5] Integration tests `apps/datarooms/tests/Integration/MyTeamTest.php`: member `GET` returns only own group, member `POST` refused; lead `POST` in another group refused (SC-012); invitation email is the same template as the deal-team invitation (FR-016); `invited_by_participant_id` set for lead invitations
- [ ] T087 [P] [US5] Frontend unit tests `apps/datarooms/src/visitor/__tests__/myTeam.spec.ts` for member read-only state and lead controls

### Implementation for User Story 5

- [ ] T088 [US5] Extend `apps/datarooms/lib/Service/ParticipantService.php` with lead-scoped checks: `AccessPolicy` confirms the caller is an active lead of the target group before each operation (`Participant.group_id`, `Participant.role`)
- [ ] T089 [US5] Implement visitor-surface team routes in `apps/datarooms/lib/Controller/VisitorTeamController.php`: `GET`, `POST`, `PUT /{participantId}`, `DELETE /{participantId}` at `/r/{roomToken}/team` (lead for writes, member for read of own group)
- [ ] T090 [US5] Implement the "My team" screen in `apps/datarooms/src/visitor/team/` (member view read-only; lead view with invite, promote, demote and remove)

**Checkpoint**: Leads manage their own team. Members see but cannot change it.

---

## Phase 8: User Story 6 - Deal team follows activity (Priority: P2)

**Goal**: Room admins, editors and viewers see per-visitor and per-group activity. Admins and viewers can export CSV. Visitors see no activity. Room events also reach the instance activity log.

**Independent Test**: One visitor signs in, accepts the NDA, opens a document and downloads it; confirm all four events appear under the visitor and group, and the CSV matches.

### Tests for User Story 6

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T091 [P] [US6] Unit tests `apps/datarooms/tests/Unit/Service/ActivityServiceQueryTest.php`: filter by group and participant; CSV has the same rows as the list (SC-008); CSV cells starting with `=`, `+`, `-` or `@` are neutralised so a visitor email or group name cannot inject a formula
- [ ] T092 [P] [US6] Integration tests `apps/datarooms/tests/Integration/ActivityAccessTest.php`: editor can read the list but gets refused on `activity.csv`; admin and viewer can export; visitors get refused on every activity route (FR-031)

### Implementation for User Story 6

- [ ] T093 [US6] Implement `apps/datarooms/lib/Controller/ActivityController.php`: `GET /rooms/{roomId}/activity` (with group and participant filter) and `GET /rooms/{roomId}/activity.csv` (admin and viewer only)
- [ ] T094 [US6] Implement CSV writing with formula neutralisation in `apps/datarooms/lib/Service/ActivityService.php`
- [ ] T095 [US6] Publish room events to the instance activity log through `OCP\Activity\IManager`, with the subject decided by the outcome of T009 (fallback: deal-team attribution only)
- [ ] T096 [P] [US6] Implement activity view in `apps/datarooms/src/deal-team/activity/` (filters, read-only for editors, CSV button for admins and viewers)

**Checkpoint**: Deal team sees activity and exports CSV. Visitors see none.

---

## Phase 9: User Story 7 - Room index with stable document numbers (Priority: P2)

**Goal**: Every folder and document has an index number from its position (for example 4.2.7). Editors reorder and numbers follow. Index downloads as PDF or XLSX list only what the requester's group can see.

**Independent Test**: Reorder two folders, confirm numbers change, and download the index as PDF and XLSX; both list the same visible documents with the same numbers.

**Blocked**: T105 and T106 wait for maintainer approval of `phpoffice/phpspreadsheet` and `setasign/fpdf` (research R6, plan D5). Other tasks in this phase do not depend on that approval.

### Tests for User Story 7

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T097 [P] [US7] Unit tests `apps/datarooms/tests/Unit/Service/IndexNumberingTest.php`: example 4.2.7 derived from position; sibling numbers consecutive; reordering two folders renumbers both subtrees (`Room index entry.position`, `Room index entry.index_number`)
- [ ] T098 [P] [US7] Unit tests `apps/datarooms/tests/Unit/Service/IndexServiceVisibilityTest.php`: a group's index contains only visible items and keeps the room's numbers (spec US7 AS3)
- [ ] T099 [P] [US7] Integration tests `apps/datarooms/tests/Integration/IndexRebuildTest.php`: add, remove, move, replace and rename each rebuild the affected subtree (FR-029); index download for a visitor lists only visible documents

### Implementation for User Story 7

- [ ] T100 [US7] Implement `apps/datarooms/lib/Service/IndexService.php` to rebuild `Room index entry` rows for a subtree (position order, derived `index_number`, room-relative `path`, `size`, `uploaded_at` for documents only; no page counts, per spec decision PRD 14.1)
- [ ] T101 [US7] Implement node listeners in `apps/datarooms/lib/Listener/` for create, write, rename, move and delete events in room folders, triggering a subtree rebuild (FR-029); register them in `Application.php`
- [ ] T102 [US7] Implement `PUT /rooms/{roomId}/index/order` in `apps/datarooms/lib/Controller/IndexController.php` (admin and editor only) for reordering siblings with `{ fileId, parentFileId }` (FR-027)
- [ ] T103 [US7] Implement `GET /rooms/{roomId}/index` for the deal team and `GET /r/{roomToken}/index` (group-filtered via `VisibleTreeService`) in `IndexController.php` and `VisitorController.php`
- [ ] T104 [US7] Implement the format-independent index row builder and format selection (PDF or XLSX) in `apps/datarooms/lib/Service/IndexService.php`, with no new dependency. Writers come from T105 and T106
- [ ] T105 [US7] Blocked on D5: add `setasign/fpdf` to `composer.json` and implement the PDF index writer (depends on approval recorded in the plan)
- [ ] T106 [US7] Blocked on D5: add `phpoffice/phpspreadsheet` to `composer.json` and implement the XLSX index writer (depends on approval recorded in the plan)
- [ ] T107 [US7] Implement index download routes `GET /rooms/{roomId}/index.pdf` and `.xlsx` (team) and `GET /r/{roomToken}/index.pdf` and `.xlsx` (visitor) in `IndexController.php` and `VisitorController.php`
- [ ] T108 [P] [US7] Implement index view in `apps/datarooms/src/deal-team/index/` and `apps/datarooms/src/visitor/index/`, with an editor reorder control in the deal-team view

**Checkpoint**: Index shows numbers and downloads in both formats once D5 is approved.

---

## Phase 10: User Story 8 - Send room activity to the deal CRM (Priority: P3)

**Goal**: A room admin sets a webhook URL and optional secret. Five events are delivered, signed with HMAC-SHA256 when a secret is set, retried 3 times over 30 minutes, and abandoned after that. Test events show the response. Internal hosts are allowed for admins; link-local addresses are always blocked.

**Independent Test**: Configure a webhook to a test endpoint, send a test event and confirm status and response are shown; then perform a visitor action and confirm the signed event arrives with the expected fields.

**Release blocker**: a security review of internal-host access (plan D6, FR-038) must complete before release. See T136.

### Tests for User Story 8

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T109 [P] [US8] Unit tests `apps/datarooms/tests/Unit/Service/WebhookServiceTest.php`: only `http` and `https` accepted (`Room.webhook_url`, FR-033); secret stored encrypted with `ICrypto` and never returned (`Room.webhook_secret`); signature is HMAC-SHA256 over the raw body in `X-DataRooms-Signature` (contract); stored payload bytes unchanged on retry (`Webhook delivery.payload`)
- [ ] T110 [P] [US8] Unit tests `apps/datarooms/tests/Unit/BackgroundJob/WebhookDeliveryJobTest.php`: retries scheduled at about +5, +15 and +30 minutes; abandoned after the fourth attempt (`Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.next_attempt_at`); excerpt truncated to 512 characters (`Webhook delivery.last_response_excerpt`); any 2xx is success
- [ ] T111 [P] [US8] Unit tests `apps/datarooms/tests/Unit/Service/WebhookAddressTest.php`: link-local range 169.254.0.0/16 refused on save and at send time, including after resolving the host (D6); redirects are not followed
- [ ] T112 [P] [US8] Integration tests `apps/datarooms/tests/Integration/WebhookTest.php`: editor, viewer and visitor refused on webhook routes (SC-012); URL change writes an audit entry (FR-038); test event returns status and excerpt (FR-037); each of the five events carries room, group, visitor, index number where applicable and time (contract body); visitor request does not wait for delivery (FR-036)
- [ ] T113 [P] [US8] Frontend unit tests `apps/datarooms/src/deal-team/__tests__/integrations.spec.ts` for URL validation messages and test-event result display

### Implementation for User Story 8

- [ ] T114 [US8] Implement `apps/datarooms/lib/Service/WebhookService.php`: get and set URL and secret with validation, remove, insert outbox rows for the five events (`Webhook delivery.event`), sign payloads, build the test event (`event: test`, `test: true`)
- [ ] T115 [US8] Implement `apps/datarooms/lib/BackgroundJob/WebhookDeliveryJob.php` as a `QueuedJob` sending through `IClientService`, marking `delivered` or `abandoned`, and scheduling retries with `IJobList::scheduleAfter()`
- [ ] T116 [US8] Implement the link-local block in `apps/datarooms/lib/Service/WebhookService.php` (checked on save and in the job) and disable redirect following on the client
- [ ] T117 [US8] Implement `apps/datarooms/lib/BackgroundJob/CleanupJob.php` removing deliveries older than 30 days (`data-model.md` *Webhook delivery*)
- [ ] T118 [US8] Implement `apps/datarooms/lib/Controller/WebhookController.php`: `GET`, `PUT`, `DELETE` on `/rooms/{roomId}/webhook` (admin only, secret never returned) and `POST /rooms/{roomId}/webhook/test` returning `{ httpStatus, responseExcerpt }`
- [ ] T119 [US8] Emit the five webhook events from `SignInService`, `NdaService`, `DownloadService`, `ActivityService` (document viewed) and `RoomService` (closed)
- [ ] T120 [P] [US8] Implement the Integrations page in `apps/datarooms/src/deal-team/integrations/`

**Checkpoint**: Signed webhook events are delivered with retries. Test event works.

---

## Phase 11: User Story 9 - Room lifecycle: open, close, reopen (Priority: P3)

**Goal**: Rooms open on schedule or manually, close at the deadline or manually, and reopen. Closing ends sessions and sends `room.closed`. Access stops at the deadline even before the job runs.

**Independent Test**: Create a room with an opening time and a deadline a few minutes ahead, confirm it opens, closes and ends a visitor's session, then reopen.

### Tests for User Story 9

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T121 [P] [US9] Unit tests `apps/datarooms/tests/Unit/Service/LifecycleServiceTest.php`: `draft` to `open` at `opens_at`; `open` to `closed` at `bid_deadline`; `closed` to `open` on reopen; invalid transitions refused (`Room.state`); close ends all sessions and queues `room.closed`
- [ ] T122 [P] [US9] Integration tests `apps/datarooms/tests/Integration/LifecycleAccessTest.php`: visitor sees "not yet open" for a draft room and no room content; "Room closed" for a closed room; a request just after the deadline is refused before the job runs (SC-011); room deleted during a session gives a not-found page

### Implementation for User Story 9

- [ ] T123 [US9] Implement open, close and reopen in `apps/datarooms/lib/Service/RoomService.php` with audit `room opened`, `room closed` and `room reopened`
- [ ] T124 [US9] Implement `apps/datarooms/lib/BackgroundJob/LifecycleJob.php` as a `TimedJob` every minute, opening rooms whose `opens_at` has passed and closing rooms whose `bid_deadline` has passed
- [ ] T125 [US9] Add the deadline and state check in `AccessPolicy` for every visitor request (`Room.bid_deadline`, `Room.state`), so access stops at the deadline without waiting for the job (research R11)
- [ ] T126 [US9] Add `POST /rooms/{roomId}/open`, `/close`, `/reopen` to `RoomController.php` (admin only)
- [ ] T127 [P] [US9] Add lifecycle controls to the deal-team settings page and the "not yet open" and "Room closed" states to `apps/datarooms/src/visitor/`

**Checkpoint**: Lifecycle works automatically and manually.

---

## Phase 12: User Story 10 - Instance administration of data rooms (Priority: P3)

**Goal**: Instance admins and members of the delegated admin group set the defaults and the creation groups. Every change is audited. The app ships disabled.

**Independent Test**: Enable the app, restrict creation to one group, confirm a user outside it cannot create a room, and confirm the change in the admin audit log.

### Tests for User Story 10

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [ ] T128 [P] [US10] Unit tests `apps/datarooms/tests/Unit/Service/SettingsServiceTest.php`: empty `creationGroups` means all accounts; `defaultParticipantLimit` at least 1 (`Bidder group.participant_limit`); `maxGroupsPerRoom` at least 1 and not above 50 (`Room.max_groups`); each saved change writes one audit entry
- [ ] T129 [P] [US10] Integration test `apps/datarooms/tests/Integration/AdminSettingsTest.php`: fresh install has the app disabled; delegated admin can save settings and an ordinary user cannot; a user outside `creationGroups` cannot create a room (quickstart scenario 2)

### Implementation for User Story 10

- [ ] T130 [US10] Implement `apps/datarooms/lib/Settings/Admin.php` (`IAdmin`), `apps/datarooms/lib/Settings/Section.php` and `apps/datarooms/lib/Settings/DelegatedAdmin.php` (`IDelegatedSettings`), with `apps/datarooms/templates/admin.php`
- [ ] T131 [US10] Implement `apps/datarooms/lib/Controller/SettingsController.php` saving through `SettingsService` and writing audit entries (FR-043)
- [ ] T132 [P] [US10] Implement the admin form in `apps/datarooms/src/admin/`, including a warning when `ext-imagick` is missing

**Checkpoint**: Instance admins govern rollout and defaults.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Matrix completion, release documentation, validation and the blockers from the plan

- [ ] T133 Complete `apps/datarooms/tests/Integration/AccessMatrixTest.php` for every row of the SC-012 matrix (room admin, room editor, room viewer, bidder lead, bidder member) across all endpoints in `contracts/rest-api.md`
- [ ] T134 [P] Run `build/autoloaderchecker.sh` after adding PHP files, and check SPDX headers on every new file in `apps/datarooms/`
- [ ] T135 [P] Write admin documentation for the watermark and the text-selection and print blocking as deterrents, not guarantees (FR-026), and the cron requirement for webhook retries (research R10)
- [ ] T136 **Human release blocker**: security review of the webhook internal-host access and of visitor authentication (plan D6, FR-038). Hand findings to the contributor for HackerOne reporting; do not open an issue
- [ ] T137 **Human release blocker**: General Counsel confirms that non-PDF downloads stay unwatermarked (spec assumption)
- [ ] T138 Remove dead code, process comments and unused helpers across `apps/datarooms/` (AGENTS.md)
- [ ] T139 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms`
- [ ] T140 Run quickstart.md scenarios 1 to 11 on a live instance and record results for the contributor
- [ ] T141 [P] Update `apps/datarooms/openapi.json` (and its `openapi.json.license` sidecar) to match the OCS routes in `contracts/rest-api.md` §1
- [ ] T142 Check PR size against the eight-PR sequence in plan.md *Delivery Sequence*; warn if any PR nears several thousand changed lines

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phase 3+)**: Depend on Foundational. US2's visitor-side checks and US5 need US3
- **Polish (Final Phase)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency
- **US2 (P1)**: After US1 (needs rooms). Visitor-side tests need US3
- **US3 (P1)**: After US2 (groups and participants exist)
- **US4 (P1)**: After US3 (needs sessions and NDA)
- **US5 (P2)**: After US3 (sign-in) and US2 (participants)
- **US6 (P2)**: After US3 and US4 (events exist)
- **US7 (P2)**: After US2 (grants, tree). T104 to T106 wait for D5
- **US8 (P3)**: After US6 (activity), and needs event sources from US3, US4 and US9
- **US9 (P3)**: After US3 (sessions)
- **US10 (P3)**: After Foundational. Creation-group check in US1 reads `SettingsService` directly

### Within Each User Story

- Tests written first and failing
- Entities and services before controllers
- Controllers before frontend
- Frontend tests alongside the frontend task they cover

### Parallel Opportunities

- Phase 1: T002 to T006 in parallel
- Phase 2: T011 to T021 in parallel (one file pair per entity); T023, T025, T027, T029 in parallel with their dependents
- Each story: its test tasks in parallel, then frontend tasks in parallel with backend services
- US7: T097 to T099 in parallel; T104 to T106 once D5 is approved

---

## Parallel Example: User Story 4

```bash
# Launch all US4 tests together (write first, expect failure):
Task: "Unit tests WatermarkServiceTest.php"          # T072
Task: "Unit tests PageRendererTest.php"              # T073
Task: "Unit tests DownloadServiceTest.php"           # T074
Task: "Integration tests ViewerTest.php"             # T075
Task: "Frontend tests viewer.spec.ts"                # T076
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 4)

1. Phase 1 and Phase 2
2. Phase 3 (US1): Draft rooms from folders
3. Phase 4 (US2): Groups, grants, preview
4. Phase 5 (US3): Sign-in and NDA; run US2 visitor-side checks
5. Phase 6 (US4): Viewer and downloads
6. **STOP and VALIDATE**: quickstart scenarios 1, 3, 4, 5 on a live instance

### Incremental Delivery

1. Foundation, then US1 and US2 (admin-only value)
2. US3 and US4 (visitor value; MVP complete)
3. US5, US6, US7 (team, activity, index; index download waits for D5)
4. US8, US9, US10 (CRM, lifecycle, admin)

---

## PR mapping (plan.md *Delivery Sequence*)

| PR | Stories and tasks |
|----|-------------------|
| 1 | Setup (T001 to T006), Foundational, US1, US10 (T130 to T132) |
| 2 | US2 |
| 3 | US3, US9 |
| 4 | US4 (view part: T077 to T079, T081 to T084) |
| 5 | US4 (download part: T080), US7 (after T104 to T106 approval) |
| 6 | US5 |
| 7 | US6 |
| 8 | US8, with T136 blocking release |

Story priority order and PR order differ for US7 (PR 5), US9 (PR 3) and US10 (PR 1). Follow the PR order for merges.

---

## Notes

- [P] tasks: different files, no dependency on an incomplete task
- [Story] label maps a task to its user story
- Each story is independently testable as described in its phase
- Verify tests fail before implementing
- Commit after each task or logical group, with `Assisted-by` trailers per AGENTS.md
- Blocked tasks are marked **Blocked** or name their approval: T105, T106 (D5); T136, T137 (release blockers)

---

## Decisions taken without interactive clarification

These were chosen during task generation. A maintainer can overturn them.

- **D-T1 Tests included**: AGENTS.md requires tests for all logic changes and plan.md commits to unit and integration tests, so test tasks are not optional here even though the template marks them optional.
- **D-T2 Phase order by priority, PR order by plan**: Phases follow spec.md priority (P1, P2, P3). Merge order follows the plan's eight PRs (see PR mapping).
- **D-T3 Lead routes on the visitor surface**: Bidder leads are visitors without accounts, so lead routes are `/r/{roomToken}/team` (T089), not deal-team OCS routes. `contracts/rest-api.md` §1 "Participants" rows for leads need correcting.
- **D-T4 `enabled` setting not added**: `contracts/rest-api.md` §3 lists an `enabled` key, but FR-041 is met by the app's own enable state. A second switch would create two sources of truth, so no key is added (T001, T130).
- **D-T5 Helper files added beyond plan.md**: `RoomTreeService.php`, `VisibleTreeService.php`, `NdaService.php`, `TeamService.php`, `MailService.php`, `GrantService.php`, `GroupService.php`, `AuditLogger.php`, `SettingsService.php`, `VisitorTeamController.php`, `VisitorFileController.php`, `IndexController.php`, `CleanupJob.php`. Each serves one concern listed in plan.md.
- **D-T6 `nda_version` starts at 1**: Set when the room is created and incremented on each NDA text change. data-model.md does not fix the starting value.
- **D-T7 Index writers blocked on D5**: T104 to T106 do not start until maintainers approve the two composer packages. Other index work continues.
- **D-T8 Research items first**: T007 to T009 verify open research items before the code that depends on them. Their results are recorded in research.md.
- **D-T9 Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so there are no constitutional gates. AGENTS.md is the governing rule set.
