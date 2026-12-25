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

- [X] T001 Create `apps/datarooms/appinfo/info.xml` with id `datarooms`, disabled by default (FR-041), background jobs and admin and delegated admin sections, dependencies PHP `^8.3` and `ext-imagick`
- [X] T002 [P] Create `apps/datarooms/appinfo/routes.php` with empty route groups for the deal team API (`/ocs/v2.php/apps/datarooms/api/v1`), visitor pages (`/apps/datarooms/r/{roomToken}`) and the index and page routes, per `contracts/rest-api.md`
- [X] T003 [P] Create `apps/datarooms/lib/AppInfo/Application.php` implementing `IBootstrap` with empty service and listener registration methods
- [X] T004 [P] Create PHPUnit configuration and suite directories `apps/datarooms/tests/Unit/` and `apps/datarooms/tests/Integration/` following another bundled app in `apps/`, so `NOCOVERAGE=0 ./autotest.sh <db> apps/datarooms` picks them up
- [X] T005 [P] Create frontend build setup in `apps/datarooms/` (package manifest, build config, lint and test scripts) copied from an existing bundled Vue app in `apps/`, with entries `src/admin/`, `src/files/`, `src/deal-team/` and `src/visitor/`
- [X] T006 [P] Add SPDX headers to all files created in this phase, per AGENTS.md license rules

**Checkpoint**: App installs disabled and loads with no features

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, the single access policy, audit, activity and settings. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Verification of open research items (blocks US1, US4, US6)

- [X] T007 Verify whether `OCP\Files\IRootFolder` resolves a folder by file id for team folders without a single owner (research R2); record the result and the chosen lookup in `specs/001-data-rooms/research.md` under R2
- [X] T008 [P] Verify that Office-to-PDF conversion can be requested for one file through the existing path in `lib/private/Preview/` (research R3); record the entry point in `specs/001-data-rooms/research.md` under R3
- [X] T009 [P] Verify whether `OCP\Activity\IEvent` accepts a visitor as subject (research R9); record the outcome in `specs/001-data-rooms/research.md` under R9, and the fallback to use if it does not

### Schema and entities

- [X] T010 Create migration `apps/datarooms/lib/Migration/Version1000Date20261224000000.php` creating the eleven `oc_datarooms_*` tables with the unique constraints and foreign keys in `data-model.md`: `Room.folder_file_id` (unique), `Room.state`, `Room.name`, `Room.bid_deadline`, `Room.webhook_url`, `Room.webhook_secret`, `Room.watermark_template`, `Room.max_groups`, `Room.default_participant_limit`, `Room.nda_version`, `Deal team member.role`, `Bidder group.name`, `Bidder group.participant_limit`, `Participant.email`, `Participant.role`, `NDA acceptance.nda_version`, `Sign-in code.code_hash`, `Sign-in code.expires_at`, `Sign-in code.wrong_attempts`, `Sign-in code.paused_until`, `Visitor session.token_hash`, `Visitor session.expires_at`, `Grant.level`, `Grant.file_id`, `Activity event.type`, `Activity event.index_number`, `Activity event.seconds_viewed`, `Room index entry.position`, `Room index entry.index_number`, `Webhook delivery.event`, `Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.last_response_excerpt`, `Webhook delivery.next_attempt_at`
- [X] T011 [P] Create entity and mapper `apps/datarooms/lib/Db/Room.php` and `apps/datarooms/lib/Db/RoomMapper.php` for `Room` (`data-model.md` `Room.name`, `Room.state`, `Room.nda_version`, `Room.timezone`, `Room.opens_at`, `Room.bid_deadline`)
- [X] T012 [P] Create entity and mapper `apps/datarooms/lib/Db/DealTeamMember.php` and `apps/datarooms/lib/Db/DealTeamMemberMapper.php` for `Deal team member` (`data-model.md` `Deal team member.role`; unique `room_id`, `user_id`)
- [X] T013 [P] Create entity and mapper `apps/datarooms/lib/Db/BidderGroup.php` and `apps/datarooms/lib/Db/BidderGroupMapper.php` for `Bidder group` (`data-model.md` `Bidder group.name`, `Bidder group.participant_limit`)
- [X] T014 [P] Create entity and mapper `apps/datarooms/lib/Db/Participant.php` and `apps/datarooms/lib/Db/ParticipantMapper.php` for `Participant` (`data-model.md` `Participant.email`, `Participant.role`, `Participant.group_id`, `Participant.removed_at`)
- [X] T015 [P] Create entity and mapper `apps/datarooms/lib/Db/NdaAcceptance.php` and `apps/datarooms/lib/Db/NdaAcceptanceMapper.php` for `NDA acceptance` (`data-model.md` `NDA acceptance.nda_version`, unique `participant_id`, `nda_version`)
- [X] T016 [P] Create entity and mapper `apps/datarooms/lib/Db/SignInCode.php` and `apps/datarooms/lib/Db/SignInCodeMapper.php` for `Sign-in code` (`data-model.md` `Sign-in code.code_hash`, `Sign-in code.expires_at`, `Sign-in code.used_at`, `Sign-in code.wrong_attempts`, `Sign-in code.paused_until`)
- [X] T017 [P] Create entity and mapper `apps/datarooms/lib/Db/VisitorSession.php` and `apps/datarooms/lib/Db/VisitorSessionMapper.php` for `Visitor session` (`data-model.md` `Visitor session.token_hash`, `Visitor session.expires_at`, `Visitor session.ended_at`)
- [X] T018 [P] Create entity and mapper `apps/datarooms/lib/Db/Grant.php` and `apps/datarooms/lib/Db/GrantMapper.php` for `Grant` (`data-model.md` `Grant.level`, `Grant.file_id`, unique `group_id`, `file_id`)
- [X] T019 [P] Create entity and mapper `apps/datarooms/lib/Db/ActivityEvent.php` and `apps/datarooms/lib/Db/ActivityEventMapper.php` for `Activity event` (`data-model.md` `Activity event.type`, `Activity event.index_number`, `Activity event.seconds_viewed`)
- [X] T020 [P] Create entity and mapper `apps/datarooms/lib/Db/IndexEntry.php` and `apps/datarooms/lib/Db/IndexEntryMapper.php` for `Room index entry` (`data-model.md` `Room index entry.position`, `Room index entry.index_number`)
- [X] T021 [P] Create entity and mapper `apps/datarooms/lib/Db/WebhookDelivery.php` and `apps/datarooms/lib/Db/WebhookDeliveryMapper.php` for `Webhook delivery` (`data-model.md` `Webhook delivery.payload`, `Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.last_response_excerpt`, `Webhook delivery.next_attempt_at`)

### Shared services

- [X] T022 Create typed exceptions in `apps/datarooms/lib/Exception/` (not found or refused, forbidden, room not open, NDA required, sign-in paused, group full, invalid state, invalid URL) and one mapping from each exception to its HTTP status and `{ "error", "message" }` body per `contracts/rest-api.md`. A refused request uses the same response as a missing item (SC-003)
- [X] T023 [P] Write unit tests `apps/datarooms/tests/Unit/Service/AccessPolicyTest.php` for the role matrix (room admin, room editor, room viewer, bidder lead, bidder member) and for the visitor check order in `data-model.md` *Access evaluation*; tests must fail until T024
- [X] T024 Implement `apps/datarooms/lib/Service/AccessPolicy.php` as the only permission decision point: deal-team role checks, visitor session check (session not ended or expired, room `Open`, deadline not passed, participant not removed, group exists), and the NDA check for the room's current version. Every service method calls it before reading or writing (`data-model.md` *Access evaluation*; AGENTS.md)
- [X] T025 [P] Write unit tests `apps/datarooms/tests/Unit/Service/AuditLoggerTest.php` asserting that each audited change dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with the actor, the object and the change, per FR-043
- [X] T026 Implement `apps/datarooms/lib/Service/AuditLogger.php` wrapping `CriticalActionPerformedEvent` dispatch (research R9)
- [X] T027 [P] Write unit tests `apps/datarooms/tests/Unit/Service/ActivityServiceRecordTest.php` for recording an event row with room, group, participant, file, index number, `seconds_viewed` and actor (`data-model.md` `Activity event`)
- [X] T028 Implement `apps/datarooms/lib/Service/ActivityService.php` room-table write primitive (record and update view time) used by all stories (research R9, FR-032)
- [X] T029 [P] Implement `apps/datarooms/lib/Service/SettingsService.php` reading and writing `creationGroups`, `defaultWatermarkTemplate`, `defaultParticipantLimit`, `maxGroupsPerRoom`, `mailSenderName` through `IAppConfig`, with the defaults in `contracts/rest-api.md` §3 (empty groups means all accounts; 25; 50; instance name)
- [X] T030 Implement `apps/datarooms/lib/Service/RoomTreeService.php` providing ancestor walk, descendant check, and listing of a folder's children by file id through `IRootFolder` (used for room overlap in US1, nearest-grant resolution in US2, index in US7)
- [X] T031 Register services, listeners and jobs in `apps/datarooms/lib/AppInfo/Application.php` (`register()` and `boot()`)

**Checkpoint**: Foundation ready. Schema, entities, `AccessPolicy`, audit and activity primitives exist. User story work can now begin.

---

## Phase 3: User Story 1 - Turn an existing folder into a data room (Priority: P1) 🎯 MVP

**Goal**: A deal-team member turns a folder they can open into a Draft room with a name, bid deadline and NDA text. Files are not moved or copied. A folder belongs to at most one room. Only users in the creation groups can do this. The owner can delete the room without touching the folder.

**Independent Test**: Pick a shared folder with subfolders, turn it into a room, confirm the room exists in Draft state, the folder content is unchanged in Files, a second room on the same folder or a folder inside a room is refused, and deleting the room leaves the folder in place.

### Tests for User Story 1

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T032 [P] [US1] Unit tests `apps/datarooms/tests/Unit/Service/RoomServiceCreateTest.php`: name required and at most 255 characters (`data-model.md` `Room.name`); `bid_deadline` later than `opens_at` (`Room.bid_deadline`); creation refused for a user outside `creationGroups`; folder that is inside or contains another room refused (`Room.folder_file_id`)
- [X] T033 [P] [US1] Unit tests `apps/datarooms/tests/Unit/Service/RoomServiceDeleteTest.php`: only the room owner can delete; the delete removes room, groups, grants, participants, sessions and events and never calls a write on the folder node (FR-005)
- [X] T034 [P] [US1] Integration tests `apps/datarooms/tests/Integration/RoomCreationTest.php`: folder files unchanged after create; second room on the same folder refused; room on a folder inside a room refused; 403 for a user not in an allowed group; deal-team admin who is not the owner cannot delete (spec US1 AS1 to AS4)
- [X] T035 [P] [US1] Frontend unit tests `apps/datarooms/src/files/__tests__/turnIntoRoom.spec.ts` for action visibility (hidden when the user is not in an allowed group) and form validation (deadline after opening date)

### Implementation for User Story 1

- [X] T036 [US1] Implement `apps/datarooms/lib/Service/RoomService.php` `create()`: call `AccessPolicy` for creation groups, validate name and dates (`Room.name`, `Room.bid_deadline`), resolve the folder by file id (research R2), reject overlap through `RoomTreeService`, insert the room in state `draft` with `nda_version` 1 and defaults from `SettingsService`, insert the owner as an admin row, write audit `room created`
- [X] T037 [US1] Implement `RoomService::update()` for name, dates, timezone, NDA text and watermark template (`Room.watermark_template`). A change to NDA text increments `Room.nda_version`. Audit each change (FR-043)
- [X] T038 [US1] Implement `RoomService::delete()` for the room owner only, removing rows in FR-005 order and writing audit `room deleted`
- [X] T039 [US1] Implement `apps/datarooms/lib/Service/TeamService.php` for deal-team members: add, change role, remove, and owner hand-over to another admin. Owner is always an admin row. Audit `team_changed` (`Deal team member.role`, unique `room_id`, `user_id`; FR-004)
- [X] T040 [US1] Implement `apps/datarooms/lib/Controller/RoomController.php` with `GET /rooms`, `POST /rooms` (403 when not allowed), `GET /rooms/{roomId}`, `PUT /rooms/{roomId}`, `DELETE /rooms/{roomId}`, `POST /rooms/{roomId}/owner`, and `apps/datarooms/lib/Controller/TeamController.php` with the `/rooms/{roomId}/team` routes, all in the OCS envelope
- [X] T041 [US1] Register the "Turn into data room" folder action from `apps/datarooms/src/files/` through `@nextcloud/files`, shown only to users in allowed creation groups (research R12, FR-001, US10 AS2). Opens a dialog for name, opening date, bid deadline, timezone and optional NDA text
- [X] T042 [P] [US1] Implement deal-team room list and room settings page in `apps/datarooms/src/deal-team/` (name, dates, NDA text, watermark template, delete with owner-only control)

**Checkpoint**: User Story 1 is fully functional. A folder becomes a Draft room, the folder is unchanged, and duplicates are refused.

---

## Phase 4: User Story 2 - Give each bidder group access to specific folders (Priority: P1)

**Goal**: Room admins create bidder groups, grant View or Download on folders, and preview the room home as a group. A grant on a folder covers its subfolders unless a subfolder has its own grant. Every group sees only its granted tree, and no response reveals other groups.

**Independent Test**: Create two groups with different grants and confirm via the API that each group's visible tree, participant list and preview contain only its own items. The visitor side of this test runs after US3 (sign-in).

### Tests for User Story 2

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T043 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/AccessPolicyGrantTest.php`: nearest grant wins over an ancestor grant; an ancestor grant covers a descendant with no own grant; no grant on the chain refuses access; `view` and `download` are distinct levels (`Grant.level`, `Grant.file_id`; FR-007)
- [X] T044 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/GroupServiceTest.php`: group name required (`Bidder group.name`); `participant_limit` falls back to room default and then instance default (`Bidder group.participant_limit`); creating a group above `max_groups` refused (`Room.max_groups`); deleting a group ends its sessions and keeps its activity rows (FR-013)
- [X] T045 [P] [US2] Unit tests `apps/datarooms/tests/Unit/Service/ParticipantServiceAddTest.php`: email normalised to lower case and trimmed (`Participant.email`); same address in two groups of one room refused (FR-020); invitation into a full group refused; removing the last lead refused (`Participant.role`, FR-019)
- [X] T046 [P] [US2] Integration tests `apps/datarooms/tests/Integration/GroupIsolationTest.php`: with two groups, group listings, participant lists, grants and preview responses contain nothing about the other group, and responses for a non-visible item equal those for a missing item (SC-003); two admins changing the same grant leave the last write and two audit entries (edge case)
- [X] T047 [P] [US2] Integration test `apps/datarooms/tests/Integration/AccessMatrixTest.php` covering the deal-team rows of the SC-012 matrix that exist in this story (room admin, editor, viewer on groups, grants, participants); the matrix is completed in the Polish phase
- [X] T048 [P] [US2] Frontend unit tests `apps/datarooms/src/deal-team/__tests__/grantEditor.spec.ts` for grant level changes and the "Preview as bidder group" action being read-only

### Implementation for User Story 2

- [X] T049 [US2] Implement `apps/datarooms/lib/Service/GroupService.php`: create (checks `max_groups`), rename, change `participant_limit`, delete (ends sessions via `SessionService` from US3 as a hook; keeps activity rows), audit `group created` and `group deleted`
- [X] T050 [US2] Implement `apps/datarooms/lib/Service/GrantService.php`: set or remove a grant on a file in the room tree (`Grant.level`, `Grant.file_id`), refuse a file outside the room, record `updated_by_uid` and `updated_at`, audit and activity `grant_changed`
- [X] T051 [US2] Add nearest-grant resolution to `apps/datarooms/lib/Service/AccessPolicy.php`: walk from the file up through ancestors with `RoomTreeService` until a grant for the group is found; refuse if none (`data-model.md` *Access evaluation* step 5)
- [X] T052 [US2] Implement `apps/datarooms/lib/Service/VisibleTreeService.php` building the tree a group can see (items with a resolved grant, with their room index numbers). Used by preview here, by the visitor home in US3 and by the index in US7
- [X] T053 [US2] Implement `apps/datarooms/lib/Service/ParticipantService.php` for admin-side invite, role change and removal across all groups, with `Participant.email` normalisation, FR-020 check, group-full check (`Bidder group.participant_limit`), and last-lead rule (FR-019) inside a transaction; record `invited_by_uid` (FR-017)
- [X] T054 [US2] Implement `apps/datarooms/lib/Controller/GroupController.php` with `GET`, `POST`, `PUT`, `DELETE` on `/rooms/{roomId}/groups` and `GET /rooms/{roomId}/groups/{groupId}/preview` (returns `VisibleTreeService` output, grants nothing)
- [X] T055 [US2] Implement `apps/datarooms/lib/Controller/GrantController.php` with `PUT` and `DELETE` on `/rooms/{roomId}/groups/{groupId}/grants/{fileId}`
- [X] T056 [US2] Implement `apps/datarooms/lib/Controller/ParticipantController.php` admin routes: `GET`, `POST`, `PUT`, `DELETE` on `/rooms/{roomId}/participants` (admin only in this story; lead routes come in US5)
- [X] T057 [P] [US2] Implement deal-team bidder group and grant editor in `apps/datarooms/src/deal-team/` (group list, folder grant matrix with View and Download, participants per group, "Preview as bidder group")

**Checkpoint**: Groups, grants, preview and admin participant management work. Visitor-side checks run once US3 is complete.

---

## Phase 5: User Story 3 - Visitors sign in with an email code and accept the NDA (Priority: P1)

**Goal**: An invited visitor enters an address and gets a 6-digit code valid for 10 minutes and usable once. Uninvited addresses get the same response and no email. Five wrong codes pause sign-in for 15 minutes. Visitors accept the current NDA before any document. Sessions last 12 hours and end at once on removal or close.

**Independent Test**: Invite a visitor, sign in with the emailed code, accept the NDA and reach the home page; then try wrong codes and an uninvited address to confirm throttling and uniform responses.

### Tests for User Story 3

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T058 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/SignInServiceTest.php`: six-digit code generated from `ISecureRandom`, only its keyed hash stored (`Sign-in code.code_hash`); expiry 10 minutes (`Sign-in code.expires_at`); single use (`Sign-in code.used_at`); fifth wrong code sets `paused_until` 15 minutes ahead and the pause refuses even a correct code (`Sign-in code.wrong_attempts`, `Sign-in code.paused_until`); uninvited address returns the same response and sends nothing (FR-011)
- [X] T059 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/SessionServiceTest.php`: token is 256 bits and only its hash is stored (`Visitor session.token_hash`); expiry 12 hours (`Visitor session.expires_at`); ended session refused (`Visitor session.ended_at`); removed participant and non-open room refused; cookie attributes are HttpOnly, Secure, SameSite=Strict, scoped to the room path
- [X] T060 [P] [US3] Unit tests `apps/datarooms/tests/Unit/Service/NdaServiceTest.php`: acceptance stored for the current `Room.nda_version`; a second acceptance for the same version is refused (`NDA acceptance.nda_version`); a new version requires a new acceptance; earlier rows kept
- [X] T061 [P] [US3] Integration tests `apps/datarooms/tests/Integration/VisitorSignInTest.php`: request code for invited and uninvited addresses gives the same body; verify exchange sets the cookie; home returns `428 nda_required` before acceptance; accept NDA then home works; new NDA version blocks until accepted; 429 while paused; sign-out; participant removal ends the session on the next request
- [X] T062 [P] [US3] Frontend unit tests `apps/datarooms/src/visitor/__tests__/signIn.spec.ts` for the sign-in state machine (uniform "Check your inbox" message, paused message, NDA gate)

### Implementation for User Story 3

- [X] T063 [US3] Implement `apps/datarooms/lib/Service/SignInService.php`: `requestCode()` normalises the address (`Participant.email`), creates a code only for an invited participant (FR-011), uses `ILimiter` per address and per IP and `IThrottler` for brute-force protection (research R7), returns a fixed response with a constant-time delay; `verify()` checks `paused_until`, compares hashes, increments `wrong_attempts`, marks `used_at` on success
- [X] T064 [US3] Implement `apps/datarooms/lib/Service/SessionService.php`: create opaque token from `ISecureRandom`, store `token_hash`, set `expires_at` to +12 hours, set the cookie, resolve from cookie, end one session, and end all sessions of a participant, a group or a room (FR-013)
- [X] T065 [US3] Implement `apps/datarooms/lib/Service/NdaService.php`: report the current NDA for the room, accept the current version (`NDA acceptance.nda_version`), record `nda_accepted` in activity
- [X] T066 [US3] Implement `apps/datarooms/lib/Service/MailService.php`: code email and invitation email through `IMailer::createEMailTemplate()`, sender name from `SettingsService`; invitations from leads and the deal team use the same template (FR-016)
- [X] T067 [US3] Wire `ParticipantService` invite and removal to `MailService` (invitation email) and to `SessionService` (end sessions on removal, FR-013)
- [X] T068 [US3] Implement `apps/datarooms/lib/Controller/VisitorController.php`: `GET /r/{roomToken}` (sign-in page, or "not yet open" or "Room closed" without any room content), `POST /r/{roomToken}/code`, `POST /r/{roomToken}/verify`, `POST /r/{roomToken}/signout`, `GET /r/{roomToken}/home` (428 `nda_required`), `POST /r/{roomToken}/nda`. Reads use `#[NoCSRFRequired]`, state changes require a session-bound CSRF token. Error bodies use `{ "error", "message" }` (`contracts/rest-api.md` §2)
- [X] T069 [US3] Implement visitor home in `VisitorController` `GET /r/{roomToken}/home` returning `VisibleTreeService` output for the session's group (FR-008)
- [ ] T070 [P] [US3] Create visitor public-page shell in `apps/datarooms/templates/` and email templates in `apps/datarooms/templates/`
- [X] T071 [P] [US3] Implement visitor sign-in, code entry and NDA acceptance screens in `apps/datarooms/src/visitor/` (sign-in, code, NDA, room home)

**Checkpoint**: Visitors can sign in, accept the NDA and see their home tree. US2 visitor-side tests can now run.

---

## Phase 6: User Story 4 - Read documents in a watermarked viewer (Priority: P1)

**Goal**: Granted documents open as server-rendered page images with a per-visitor diagonal watermark. Downloads with a Download grant are watermarked PDFs for PDF and Office files and original files otherwise. View grants never download. Text selection and printing are blocked in the viewer.

**Independent Test**: Open a multi-page PDF as a visitor, confirm every page shows the watermark, download it with a Download grant, confirm every page of the downloaded PDF is watermarked, and confirm a View grant offers no download.

### Tests for User Story 4

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T072 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/WatermarkServiceTest.php`: `{email}`, `{group}`, `{datetime}`, `{room}` expanded; unlisted placeholders kept as typed (FR-023); expanded text drawn per response; template length up to 255 (`Room.watermark_template`)
- [X] T073 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/PageRendererTest.php`: cache key is file id, etag, page number and size (research R3); page greater than page count refused (spec edge case); concurrent first requests render the page once (SC-005)
- [X] T074 [P] [US4] Unit tests `apps/datarooms/tests/Unit/Service/DownloadServiceTest.php`: `view` grant refused regardless of route (`Grant.level`, FR-025); `download` on PDF and Office gives a PDF where every page carries the watermark (FR-024); image and other types give the original bytes unwatermarked; `document.downloaded` recorded with format `pdf` or `original`
- [X] T075 [P] [US4] Integration tests `apps/datarooms/tests/Integration/ViewerTest.php`: request for a file outside the grant returns the same response as a missing file (SC-003); page request beyond count refused; `document.viewed` recorded once per session on first page; view-time aggregated into `Activity event.seconds_viewed`; archive shows file card only; no route exists that writes, renames, moves or deletes a file for a visitor (FR-045)
- [X] T076 [P] [US4] Frontend unit tests `apps/datarooms/src/visitor/__tests__/viewer.spec.ts` for the download control appearing only with a Download grant and the file card for unviewable types

### Implementation for User Story 4

- [X] T077 [US4] Implement `apps/datarooms/lib/Service/PageRenderer.php`: rasterise PDF pages with Imagick, cache per (file id, etag, page, size) in app data, single-flight lock through `ILockingProvider` so the first request renders and later requests reuse (SC-004, SC-005)
- [X] T078 [US4] Add Office-to-PDF conversion to `PageRenderer.php` through the entry point confirmed in T008, then rasterise as for PDFs
- [X] T079 [US4] Implement `apps/datarooms/lib/Service/WatermarkService.php`: expand the template per request (`Room.watermark_template`, FR-023) and draw it diagonally over the page image with Imagick. Watermarks are never written to the cache (research R4)
- [X] T080 [US4] Implement `apps/datarooms/lib/Service/DownloadService.php`: check `download` level through `AccessPolicy`; for PDF and Office build a multi-page PDF from watermarked page images with Imagick's PDF writer (research R5); for other types stream the original; record `document.downloaded`
- [X] T081 [US4] Implement `apps/datarooms/lib/Controller/VisitorFileController.php`: `GET /r/{roomToken}/files/{fileId}` (metadata and page count, no event), `GET .../pages/{page}` (watermarked image; first page per session records `document.viewed`), `POST .../view-time`, `GET .../download`. Each route runs session, NDA and grant checks in that order
- [X] T082 [US4] Implement view event aggregation in `ActivityService` (one `document.viewed` per session and document, time added by view-time posts)
- [X] T083 [US4] Implement the viewer in `apps/datarooms/src/visitor/viewer/`: page images, CSS `user-select: none`, print blocked, download control only with a Download grant, file card for other types with an explanation when conversion fails
- [X] T084 [US4] Confirm no visitor route accepts write operations on files or folders in `apps/datarooms/appinfo/routes.php` (FR-045) and document this in the controller tests from T075

**Checkpoint**: Viewer and downloads work for a visitor with grants. MVP scope (US1 to US4) is complete.

---

## Phase 7: User Story 5 - Bidder leads manage their own team (Priority: P2)

**Goal**: A bidder lead invites, promotes, demotes and removes people in their own group only. A member sees the group's participants read-only. Lead invitations look the same as deal-team invitations.

**Independent Test**: As a bidder lead, invite a tax adviser, promote a colleague, remove a member, and confirm the lead gets refused on any other group.

**Contract note**: `contracts/rest-api.md` §1 lists the lead actions under the deal-team API, but leads are visitors with no Nextcloud account. This story puts the lead routes on the visitor surface (decision D-T3 at the end of this file). `contracts/rest-api.md` §1 "Participants" must be corrected to match.

### Tests for User Story 5

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T085 [P] [US5] Unit tests `apps/datarooms/tests/Unit/Service/ParticipantServiceLeadScopeTest.php`: lead can invite, promote, demote and remove in own group only; member refused for all changes; group at `participant_limit` refuses invitation (`Bidder group.participant_limit`); last lead cannot remove self or demote (`Participant.role`, FR-019)
- [X] T086 [P] [US5] Integration tests `apps/datarooms/tests/Integration/MyTeamTest.php`: member `GET` returns only own group, member `POST` refused; lead `POST` in another group refused (SC-012); invitation email is the same template as the deal-team invitation (FR-016); `invited_by_participant_id` set for lead invitations
- [X] T087 [P] [US5] Frontend unit tests `apps/datarooms/src/visitor/__tests__/myTeam.spec.ts` for member read-only state and lead controls

### Implementation for User Story 5

- [X] T088 [US5] Extend `apps/datarooms/lib/Service/ParticipantService.php` with lead-scoped checks: `AccessPolicy` confirms the caller is an active lead of the target group before each operation (`Participant.group_id`, `Participant.role`)
- [X] T089 [US5] Implement visitor-surface team routes in `apps/datarooms/lib/Controller/VisitorTeamController.php`: `GET`, `POST`, `PUT /{participantId}`, `DELETE /{participantId}` at `/r/{roomToken}/team` (lead for writes, member for read of own group)
- [X] T090 [US5] Implement the "My team" screen in `apps/datarooms/src/visitor/team/` (member view read-only; lead view with invite, promote, demote and remove)

**Checkpoint**: Leads manage their own team. Members see but cannot change it.

---

## Phase 8: User Story 6 - Deal team follows activity (Priority: P2)

**Goal**: Room admins, editors and viewers see per-visitor and per-group activity. Admins and viewers can export CSV. Visitors see no activity. Room events also reach the instance activity log.

**Independent Test**: One visitor signs in, accepts the NDA, opens a document and downloads it; confirm all four events appear under the visitor and group, and the CSV matches.

### Tests for User Story 6

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T091 [P] [US6] Unit tests `apps/datarooms/tests/Unit/Service/ActivityServiceQueryTest.php`: filter by group and participant; CSV has the same rows as the list (SC-008); CSV cells starting with `=`, `+`, `-` or `@` are neutralised so a visitor email or group name cannot inject a formula
- [X] T092 [P] [US6] Integration tests `apps/datarooms/tests/Integration/ActivityAccessTest.php`: editor can read the list but gets refused on `activity.csv`; admin and viewer can export; visitors get refused on every activity route (FR-031)

### Implementation for User Story 6

- [X] T093 [US6] Implement `apps/datarooms/lib/Controller/ActivityController.php`: `GET /rooms/{roomId}/activity` (with group and participant filter) and `GET /rooms/{roomId}/activity.csv` (admin and viewer only)
- [X] T094 [US6] Implement CSV writing with formula neutralisation in `apps/datarooms/lib/Service/ActivityService.php`
- [X] T095 [US6] Publish room events to the instance activity log through `OCP\Activity\IManager`, with the subject decided by the outcome of T009 (fallback: deal-team attribution only)
- [X] T096 [P] [US6] Implement activity view in `apps/datarooms/src/deal-team/activity/` (filters, read-only for editors, CSV button for admins and viewers)

**Checkpoint**: Deal team sees activity and exports CSV. Visitors see none.

---

## Phase 9: User Story 7 - Room index with stable document numbers (Priority: P2)

**Goal**: Every folder and document has an index number from its position (for example 4.2.7). Editors reorder and numbers follow. Index downloads as PDF or XLSX list only what the requester's group can see.

**Independent Test**: Reorder two folders, confirm numbers change, and download the index as PDF and XLSX; both list the same visible documents with the same numbers.

**Blocked**: T105 and T106 wait for maintainer approval of `phpoffice/phpspreadsheet` and `setasign/fpdf` (research R6, plan D5). Other tasks in this phase do not depend on that approval.

### Tests for User Story 7

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T097 [P] [US7] Unit tests `apps/datarooms/tests/Unit/Service/IndexNumberingTest.php`: example 4.2.7 derived from position; sibling numbers consecutive; reordering two folders renumbers both subtrees (`Room index entry.position`, `Room index entry.index_number`)
- [X] T098 [P] [US7] Unit tests `apps/datarooms/tests/Unit/Service/IndexServiceVisibilityTest.php`: a group's index contains only visible items and keeps the room's numbers (spec US7 AS3)
- [X] T099 [P] [US7] Integration tests `apps/datarooms/tests/Integration/IndexRebuildTest.php`: add, remove, move, replace and rename each rebuild the affected subtree (FR-029); index download for a visitor lists only visible documents

### Implementation for User Story 7

- [X] T100 [US7] Implement `apps/datarooms/lib/Service/IndexService.php` to rebuild `Room index entry` rows for a subtree (position order, derived `index_number`, room-relative `path`, `size`, `uploaded_at` for documents only; no page counts, per spec decision PRD 14.1)
- [X] T101 [US7] Implement node listeners in `apps/datarooms/lib/Listener/` for create, write, rename, move and delete events in room folders, triggering a subtree rebuild (FR-029); register them in `Application.php`
- [X] T102 [US7] Implement `PUT /rooms/{roomId}/index/order` in `apps/datarooms/lib/Controller/IndexController.php` (admin and editor only) for reordering siblings with `{ fileId, parentFileId }` (FR-027)
- [X] T103 [US7] Implement `GET /rooms/{roomId}/index` for the deal team and `GET /r/{roomToken}/index` (group-filtered via `VisibleTreeService`) in `IndexController.php` and `VisitorController.php`
- [X] T104 [US7] Implement the format-independent index row builder and format selection (PDF or XLSX) in `apps/datarooms/lib/Service/IndexService.php`, with no new dependency. Writers come from T105 and T106
- [ ] T105 [US7] Blocked on D5: add `setasign/fpdf` to `composer.json` and implement the PDF index writer (depends on approval recorded in the plan)
- [ ] T106 [US7] Blocked on D5: add `phpoffice/phpspreadsheet` to `composer.json` and implement the XLSX index writer (depends on approval recorded in the plan)
- [ ] T107 [US7] Implement index download routes `GET /rooms/{roomId}/index.pdf` and `.xlsx` (team) and `GET /r/{roomToken}/index.pdf` and `.xlsx` (visitor) in `IndexController.php` and `VisitorController.php`
- [X] T108 [P] [US7] Implement index view in `apps/datarooms/src/deal-team/index/` and `apps/datarooms/src/visitor/index/`, with an editor reorder control in the deal-team view

**Checkpoint**: Index shows numbers and downloads in both formats once D5 is approved.

---

## Phase 10: User Story 8 - Send room activity to the deal CRM (Priority: P3)

**Goal**: A room admin sets a webhook URL and optional secret. Five events are delivered, signed with HMAC-SHA256 when a secret is set, retried 3 times over 30 minutes, and abandoned after that. Test events show the response. Internal hosts are allowed for admins; link-local addresses are always blocked.

**Independent Test**: Configure a webhook to a test endpoint, send a test event and confirm status and response are shown; then perform a visitor action and confirm the signed event arrives with the expected fields.

**Release blocker**: a security review of internal-host access (plan D6, FR-038) must complete before release. See T136.

### Tests for User Story 8

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T109 [P] [US8] Unit tests `apps/datarooms/tests/Unit/Service/WebhookServiceTest.php`: only `http` and `https` accepted (`Room.webhook_url`, FR-033); secret stored encrypted with `ICrypto` and never returned (`Room.webhook_secret`); signature is HMAC-SHA256 over the raw body in `X-DataRooms-Signature` (contract); stored payload bytes unchanged on retry (`Webhook delivery.payload`)
- [X] T110 [P] [US8] Unit tests `apps/datarooms/tests/Unit/BackgroundJob/WebhookDeliveryJobTest.php`: retries scheduled at about +5, +15 and +30 minutes; abandoned after the fourth attempt (`Webhook delivery.attempts`, `Webhook delivery.status`, `Webhook delivery.next_attempt_at`); excerpt truncated to 512 characters (`Webhook delivery.last_response_excerpt`); any 2xx is success
- [X] T111 [P] [US8] Unit tests `apps/datarooms/tests/Unit/Service/WebhookAddressTest.php`: link-local range 169.254.0.0/16 refused on save and at send time, including after resolving the host (D6); redirects are not followed
- [X] T112 [P] [US8] Integration tests `apps/datarooms/tests/Integration/WebhookTest.php`: editor, viewer and visitor refused on webhook routes (SC-012); URL change writes an audit entry (FR-038); test event returns status and excerpt (FR-037); each of the five events carries room, group, visitor, index number where applicable and time (contract body); visitor request does not wait for delivery (FR-036)
- [X] T113 [P] [US8] Frontend unit tests `apps/datarooms/src/deal-team/__tests__/integrations.spec.ts` for URL validation messages and test-event result display

### Implementation for User Story 8

- [X] T114 [US8] Implement `apps/datarooms/lib/Service/WebhookService.php`: get and set URL and secret with validation, remove, insert outbox rows for the five events (`Webhook delivery.event`), sign payloads, build the test event (`event: test`, `test: true`)
- [X] T115 [US8] Implement `apps/datarooms/lib/BackgroundJob/WebhookDeliveryJob.php` as a `QueuedJob` sending through `IClientService`, marking `delivered` or `abandoned`, and scheduling retries with `IJobList::scheduleAfter()`
- [X] T116 [US8] Implement the link-local block in `apps/datarooms/lib/Service/WebhookService.php` (checked on save and in the job) and disable redirect following on the client
- [X] T117 [US8] Implement `apps/datarooms/lib/BackgroundJob/CleanupJob.php` removing deliveries older than 30 days (`data-model.md` *Webhook delivery*)
- [X] T118 [US8] Implement `apps/datarooms/lib/Controller/WebhookController.php`: `GET`, `PUT`, `DELETE` on `/rooms/{roomId}/webhook` (admin only, secret never returned) and `POST /rooms/{roomId}/webhook/test` returning `{ httpStatus, responseExcerpt }`
- [X] T119 [US8] Emit the five webhook events from `SignInService`, `NdaService`, `DownloadService`, `ActivityService` (document viewed) and `RoomService` (closed)
- [X] T120 [P] [US8] Implement the Integrations page in `apps/datarooms/src/deal-team/integrations/`

**Checkpoint**: Signed webhook events are delivered with retries. Test event works.

---

## Phase 11: User Story 9 - Room lifecycle: open, close, reopen (Priority: P3)

**Goal**: Rooms open on schedule or manually, close at the deadline or manually, and reopen. Closing ends sessions and sends `room.closed`. Access stops at the deadline even before the job runs.

**Independent Test**: Create a room with an opening time and a deadline a few minutes ahead, confirm it opens, closes and ends a visitor's session, then reopen.

### Tests for User Story 9

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T121 [P] [US9] Unit tests `apps/datarooms/tests/Unit/Service/LifecycleServiceTest.php`: `draft` to `open` at `opens_at`; `open` to `closed` at `bid_deadline`; `closed` to `open` on reopen; invalid transitions refused (`Room.state`); close ends all sessions and queues `room.closed`
- [X] T122 [P] [US9] Integration tests `apps/datarooms/tests/Integration/LifecycleAccessTest.php`: visitor sees "not yet open" for a draft room and no room content; "Room closed" for a closed room; a request just after the deadline is refused before the job runs (SC-011); room deleted during a session gives a not-found page

### Implementation for User Story 9

- [X] T123 [US9] Implement open, close and reopen in `apps/datarooms/lib/Service/RoomService.php` with audit `room opened`, `room closed` and `room reopened`
- [X] T124 [US9] Implement `apps/datarooms/lib/BackgroundJob/LifecycleJob.php` as a `TimedJob` every minute, opening rooms whose `opens_at` has passed and closing rooms whose `bid_deadline` has passed
- [X] T125 [US9] Add the deadline and state check in `AccessPolicy` for every visitor request (`Room.bid_deadline`, `Room.state`), so access stops at the deadline without waiting for the job (research R11)
- [X] T126 [US9] Add `POST /rooms/{roomId}/open`, `/close`, `/reopen` to `RoomController.php` (admin only)
- [X] T127 [P] [US9] Add lifecycle controls to the deal-team settings page and the "not yet open" and "Room closed" states to `apps/datarooms/src/visitor/`

**Checkpoint**: Lifecycle works automatically and manually.

---

## Phase 12: User Story 10 - Instance administration of data rooms (Priority: P3)

**Goal**: Instance admins and members of the delegated admin group set the defaults and the creation groups. Every change is audited. The app ships disabled.

**Independent Test**: Enable the app, restrict creation to one group, confirm a user outside it cannot create a room, and confirm the change in the admin audit log.

### Tests for User Story 10

> **NOTE: Write these tests FIRST and confirm they FAIL before implementation**

- [X] T128 [P] [US10] Unit tests `apps/datarooms/tests/Unit/Service/SettingsServiceTest.php`: empty `creationGroups` means all accounts; `defaultParticipantLimit` at least 1 (`Bidder group.participant_limit`); `maxGroupsPerRoom` at least 1 and not above 50 (`Room.max_groups`); each saved change writes one audit entry
- [X] T129 [P] [US10] Integration test `apps/datarooms/tests/Integration/AdminSettingsTest.php`: fresh install has the app disabled; delegated admin can save settings and an ordinary user cannot; a user outside `creationGroups` cannot create a room (quickstart scenario 2)

### Implementation for User Story 10

- [X] T130 [US10] Implement `apps/datarooms/lib/Settings/Admin.php` (`IAdmin`), `apps/datarooms/lib/Settings/Section.php` and `apps/datarooms/lib/Settings/DelegatedAdmin.php` (`IDelegatedSettings`), with `apps/datarooms/templates/admin.php`
- [X] T131 [US10] Implement `apps/datarooms/lib/Controller/SettingsController.php` saving through `SettingsService` and writing audit entries (FR-043)
- [X] T132 [P] [US10] Implement the admin form in `apps/datarooms/src/admin/`, including a warning when `ext-imagick` is missing

**Checkpoint**: Instance admins govern rollout and defaults.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Matrix completion, release documentation, validation and the blockers from the plan

- [X] T133 Complete `apps/datarooms/tests/Integration/AccessMatrixTest.php` for every row of the SC-012 matrix (room admin, room editor, room viewer, bidder lead, bidder member) across all endpoints in `contracts/rest-api.md`
- [X] T134 [P] Run `build/autoloaderchecker.sh` after adding PHP files, and check SPDX headers on every new file in `apps/datarooms/`
- [X] T135 [P] Write admin documentation for the watermark and the text-selection and print blocking as deterrents, not guarantees (FR-026), and the cron requirement for webhook retries (research R10)
- [ ] T136 **Human release blocker**: security review of the webhook internal-host access and of visitor authentication (plan D6, FR-038). Hand findings to the contributor for HackerOne reporting; do not open an issue
- [ ] T137 **Human release blocker**: General Counsel confirms that non-PDF downloads stay unwatermarked (spec assumption)
- [X] T138 Remove dead code, process comments and unused helpers across `apps/datarooms/` (AGENTS.md)
- [ ] T139 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/datarooms`
- [ ] T140 Run quickstart.md scenarios 1 to 11 on a live instance and record results for the contributor
- [ ] T141 [P] Update `apps/datarooms/openapi.json` (and its `openapi.json.license` sidecar) to match the OCS routes in `contracts/rest-api.md` §1
- [X] T142 Check PR size against the eight-PR sequence in plan.md *Delivery Sequence*; warn if any PR nears several thousand changed lines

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
- **D-T10 Office to PDF through a new LibreOffice call**: Core only converts Office files to a single PNG (`OC\Preview\Office`). `PageRenderer` runs LibreOffice with `--convert-to pdf` using the same binary lookup (`preview_libreoffice_path`, `IBinaryFinder`), so no core API is changed (T008, research R3).
- **D-T11 Folder lookup by stored owner uid**: `IRootFolder` lookups are scoped to a user path, so the folder is resolved as `/{folder_owner_uid}/files` (T007, research R2). If that account has no mount, the lookup returns null. Choosing another mounted account is left for a later task.
- **D-T12 Deal-team subject for instance activity**: Visitors cannot be the affected user of an `IEvent`, so instance activity uses the room owner or acting deal-team member, and visitor events are stored only in `datarooms_events` (T009, research R9).
- **D-T13 Active participant email not enforced by a partial unique index**: The Schema API has no partial unique index, so `Participant` (room, email) gets a plain index (T010). FR-020 is enforced in `ParticipantService` inside a transaction (T053).
- **D-T14 Surrogate key and unique key on index entries**: `datarooms_index` has an `id` primary key, needed by QBMapper, and a unique (room_id, file_id) index so a file has one index row per room (T010).
- **D-T15 No cascading foreign keys; activity has no group or participant keys**: Foreign keys have no ON DELETE clause, so services delete rows in FR-005 order. `datarooms_events` has no foreign key to groups or participants, so rows survive their removal (data-model.md, Activity event) (T010).
- **D-T16 Manifest and placeholders in Phase 1**: `info.xml` names the jobs and settings classes that T115, T117, T124 and T130 create. The app is disabled by default because `default_enable` is absent and it is not in `defaultEnabled` in `core/shipped.json` (FR-041). `ext-imagick` is declared with `<lib>imagick</lib>`, and the author is the Nextcloud organisation pending a maintainer's choice (T001).
- **D-T17 Entities and mappers without query methods**: Entities use the string `addType` form of `files_reminders`, and mappers declare only their table name and constructor. Finder methods are added by the services that use them, so no unused code is introduced (T011 to T021).
- **D-T18 `.gitignore` whitelist for the new app**: The root `.gitignore` ignores `/apps*/*` except whitelisted apps, so `!/apps/datarooms` is added in sorted position. Without it the new files are invisible to git (T001). This is a one-line change to a shared file outside plan.md's list.
- **D-T19 No per-app PHPUnit config**: No bundled app has its own PHPUnit file. `tests/phpunit-autotest.xml` already runs `../apps/` recursively, so T004 creates only the `tests/Unit/` and `tests/Integration/` directories. They are empty until the first test files are added, because git does not track empty directories.
- **D-T20 Nothing to register in `Application`**: Services in `OCA\DataRooms` are autowired by the AppFramework, and no listener or job exists yet. `register()` and `boot()` stay empty. Listeners and jobs are registered by the tasks that create them (T031).
- **D-T21 Visitor session hash is SHA-256**: research R7 does not name the hash. `AccessPolicy::requireVisitor()` hashes the raw cookie token with `sha256` and looks it up by `token_hash`. The sign-in task (US3) must store the same hash (T024).
- **D-T22 Visitor room is resolved from the session**: `data-model.md` defines no room token column, so `{roomToken}` in the visitor routes has nothing to match. `requireVisitor()` takes only the cookie token and reads the room from the session row. Matching the route token is left to US3.
- **D-T23 Permission matrix as `DealTeamAction`**: each row of the spec.md matrix is one enum case with its allowed roles. Owner-only actions (delete, hand-over) use `requireRoomOwner()`, which runs the admin check first, so a non-member gets the not-found response and cannot tell the room exists (SC-003).
- **D-T24 HTTP statuses for the error types**: not found and refusals of non-members return 404 (SC-003). Invalid visitor sessions return 403 `forbidden`. Room not open returns 403 `room_not_open`. Group full and invalid state return 409, invalid URL 422, NDA required 428 and sign-in paused 429 (contracts/rest-api.md §2). The contract gives no status for group full, invalid state or room not open, so these three are chosen here.
- **D-T25 Policy steps left for later stories**: `requireVisitor()` covers data-model steps 1 to 3, and `requireAcceptedNda()` covers step 4 as a separate call, because the home and NDA-accept endpoints need a session without an NDA. Step 5 (nearest grant) and step 6 (download level) are added by US2 and US4 to the same class and to `VisitorAccess`. `ManageParticipants` is admin-only here, and the lead rule is added by US5.
- **D-T26 Activity and audit writers do not check access**: `ActivityService` and `AuditLogger` receive no user context, so their callers run `AccessPolicy` first.
- **D-T27 Tests beyond the listed tasks**: `DataRoomsExceptionTest`, `RoomTreeServiceTest` and `SettingsServiceTest` cover code that T022, T029 and T030 added without a test task. AGENTS.md requires unit coverage for every changed segment.
- **D-T28 Constants and finders added to existing classes**: `Room` and `DealTeamMember` gained state and role constants. `find()` on `RoomMapper`, `ParticipantMapper` and `BidderGroupMapper`, plus `findByRoomAndUser`, `findByTokenHash` and `findByParticipantAndVersion`, are added because `AccessPolicy` uses them (T011 to T015, T017 and T024).

- **D-T29 Creation check in AccessPolicy**: `AccessPolicy::requireRoomCreator(IUser)` reads `creationGroups` through `SettingsService`; an empty list allows all accounts (contracts/rest-api.md §3). Its constructor gained `IGroupManager` and `SettingsService` (T024, T036).
- **D-T30 Folder resolved through the creator's view**: `RoomTreeService::findNodeForUser()` resolves the folder through `IRootFolder::getUserFolder()` so the creator must be able to open it (FR-001). The room stores the node's owner as `folder_owner_uid`, and later lookups use D-T11 (T036, research R2).
- **D-T31 Overlap refusal and validation status**: a folder that is a room, inside one or containing one is refused with `InvalidStateException` (409). Name, date and time zone errors use a new `InvalidInputException` (422, `invalid_input`), because the contract gives no status for validation (T032, T036).
- **D-T32 Room deletion in a helper service**: `RoomRemovalService` deletes child rows in one transaction, in an order that satisfies the foreign keys. NDA acceptances have no `room_id`, so they are removed by participant id. Folders are never touched (T033, T038, FR-005).
- **D-T33 OCS errors keep their HTTP status**: `OcsController::respond()` rethrows each typed error as an `OCSException` with the same status, so the OCS envelope carries it (contracts/rest-api.md, deal team API).
- **D-T34 Extra endpoint for the Files action**: `GET /api/v1/can-create` returns `canCreate` so the action can hide itself. It is not in contracts/rest-api.md §1 and the contract needs this row (T041, US10 AS2).
- **D-T35 Dates as room-local times**: the API takes and returns dates as `YYYY-MM-DDTHH:mm:ss` in the room's time zone. Clients round-trip them without a conversion, and the server stores UTC (data-model.md Room).
- **D-T36 Audit entries for room and team changes**: each update writes one audit entry listing the changed fields, and a changed NDA text bumps `nda_version` (FR-012, FR-043). Operations are `datarooms.room.created`, `datarooms.room.updated`, `datarooms.room.deleted` and `datarooms.team.changed`.
- **D-T37 Owner rules in TeamService**: the owner row stays admin, the owner cannot be removed before a hand-over, and ownership goes only to an existing admin (FR-004, T039).
- **D-T38 Files action loaded through a listener**: `LoadAdditionalScriptsListener` is registered in `Application::register()`, which D-T20 left empty. It loads the Vite `datarooms` `init` entry from `apps/datarooms/src/files-init.ts` (T041).
- **D-T39 Test files beyond the listed tasks**: `RoomServiceDeleteTest` covers the owner check and `RoomRemovalServiceTest` covers the cascade, which T033 names in one file. `TeamServiceTest` covers the owner rules. The exception provider gained the new error (AGENTS.md coverage rule).
- **D-T40 Deal-team page not mounted**: `src/deal-team/` holds `RoomList.vue` and `RoomSettings.vue`, but no page route, navigation entry or Vite entry mounts them, so T042 stays open.
- **D-T41 Nearest grant as a visitor check**: `AccessPolicy::requireGrant(VisitorAccess, fileId)` resolves the file through `RoomTreeService::findRoomNode()` and walks up to the room folder. A file outside the room and a file with no grant on its chain both return not found, so an invisible item answers like a missing one (SC-003). Deal-team code does not call it; US3 and US4 do (T051).
- **D-T42 Group deletion leaves sessions to US3**: `SessionService` does not exist yet, so `GroupService::delete()` removes the group's participants, NDA acceptances and grants in one transaction and does not end sessions. A session of a deleted group or removed participant is already refused by `requireVisitor()` (FR-013). US3 adds the explicit session and sign-in code cleanup (T049).
- **D-T43 Index numbers and order before US7**: `VisibleTreeService` reads `Room index entry` rows if they exist, and `indexNumber` is null otherwise. Children keep the storage listing order until US7 provides positions (T052, T100).
- **D-T44 Two routes beyond contracts/rest-api.md §1**: `GET /rooms/{roomId}/tree` (room admin, every item, no levels) feeds the grant editor, and each group in the group list carries its own `grants`, so the matrix needs no further call. The US7 index (T103) may later replace the tree route. The contract needs both rows (T054, T055).
- **D-T45 Participant routes address the participant id**: `PUT` and `DELETE` use `/participants/{participantId}`, not `{userId}`, because a person removed and invited again gets a new row (data-model Participant). Lead routes come in US5 (T056).
- **D-T46 Audit and activity for groups, grants and participants**: FR-043 requires audit entries for group created and deleted, grant changes, and participant invitation and removal with the inviter. These are written as `datarooms.group.created`, `datarooms.group.deleted`, `datarooms.group.updated`, `datarooms.grant.changed`, `datarooms.participant.invited` and `datarooms.participant.removed`. Grant, invitation and removal also write activity rows (`grant_changed`, `participant_invited`, `participant_removed`). Role changes are not audited because FR-043 does not list them (T050, T053).
- **D-T47 Hard delete for groups, soft removal for participants**: deleting a group deletes its participant rows, as data-model.md *Bidder group* says. Removing one participant sets `removed_at` so activity stays attributable (FR-013). Activity rows keep group and participant ids without foreign keys (D-T15) (T049, T053).
- **D-T48 Participant limit falls back to the room**: a missing limit takes `Room.default_participant_limit`. `RoomService` copies the instance default into the room at creation, so the instance default applies through the room (FR-018) (T049).
- **D-T49 Refusals for max groups and outside-room files**: a group above `max_groups` returns 409 (`InvalidStateException`, D-T24). A file outside the room returns 404 like a missing file, not 422, so the answer does not show that the file exists (SC-003) (T049, T050).
- **D-T50 Concurrent first grant on one file**: `GrantService::set()` finds the grant, then inserts or updates it. Two admins who create the same grant at the same moment can hit the unique index, and one request then fails. Later changes to an existing grant follow last-write-wins. A retry on unique violation is left open (T050).
- **D-T51 Test files beyond the listed tasks**: `GrantServiceTest` and `VisibleTreeServiceTest` cover the grant and tree logic, `RoomTreeServiceTest` gained `findRoomNode` cases, and `AccessPolicyTest` passes the two constructor arguments added for T051 (AGENTS.md coverage rule, as D-T27).
- **D-T52 Deal-team components unverified**: `BidderGroups.vue`, `GrantEditor.vue`, `GroupParticipants.vue` and `grantMatrix.ts` have no build or lint setup to run against (T005 is open), so they are not type-checked or executed. They are not mounted anywhere until the page in T042 exists (D-T40).
- **D-T53 Room token column**: `datarooms_rooms.token` (string 32, unique index `datarooms_room_token`) is added to the schema migration, since the schema is unreleased. `RoomService::create()` fills it with `ISecureRandom` alphanumeric characters, `RoomController` returns it so the deal team can copy the link, and `RoomMapper::findByToken()` resolves it for the visitor routes (contracts/rest-api.md §2).
- **D-T54 Route token checked against the session room**: `AccessPolicy::requireVisitor($roomToken, $sessionToken)` refuses a session whose room is not the one in the path, with the same 403 `forbidden` as an unknown session, before the room state is read. This replaces D-T22.
- **D-T55 Visitor cookie set as a raw header**: the framework's cookie API always uses the web root path and cannot scope a cookie to the room. `SessionService::cookieHeader()` writes `datarooms_session` with `Path` set to the room's page, `HttpOnly`, `Secure`, `SameSite=Strict` and a 12-hour `Max-Age` (FR-013, research R7).
- **D-T56 Hash choice for codes and sessions**: sign-in codes are hashed with `IHasher`, which salts the hash, suited to a six-digit secret. Session tokens are 44 alphanumeric characters from `ISecureRandom` (more than 256 bits) stored as SHA-256, as in D-T21.
- **D-T57 Code and pause rules**: the newest code row for a participant is the only valid one. A new code resets `wrong_attempts` (data-model.md). A used or expired code is refused without being counted. While paused, a code request sends nothing and verify answers 429.
- **D-T58 Uniform answers and a known residual**: both code requests answer with the same body and an uninvited address sends nothing. Both paths are padded to at least 300 ms. Residual: after five wrong codes an invited address gets 429 on verify, while an uninvited address never does, which reveals invitation status. Closing it needs a counter for every address. Left to maintainers.
- **D-T59 Per-address limit key**: `ILimiter` parses its `$ip` argument as an IP address, so the per-address limit puts a hash of the address in the identifier and passes the request IP (research R7).
- **D-T60 NDA endpoint and body field**: `GET /r/{roomToken}/nda` returns `{version, text}` for the session, so the visitor can read the NDA. It is not in contracts/rest-api.md §2, which needs the row. The accept body field is `ndaVersion`, matching the OCS bodies; the contract writes `nda_version`.
- **D-T61 Group deletion removes session and code rows**: sessions and sign-in codes reference participant rows with foreign keys, so deleting a group deletes them, which ends the sessions at once. Removing one participant sets `ended_at` and keeps the rows.
- **D-T62 Room-level session end without a caller yet**: `SessionService::endForRoom()` implements the room part of FR-013 for the close transition. Room close belongs to US9, so nothing calls it yet.
- **D-T63 Visitor entry steps**: a draft room shows "not yet open", an open room before its deadline shows the sign-in form, and any other room shows "closed". An unknown token gets the not-found page with no room data.
- **D-T64 Email bodies built in MailService**: messages are built with `IMailer::createEMailTemplate()` in `MailService` (T066), so `templates/` holds only the public page shell. T070 stays open until maintainers decide between this and separate template files.
- **D-T65 Writes use the page's CSRF token**: POST visitor routes keep Nextcloud's `requesttoken` check, which the visitor page provides. GET routes carry `#[NoCSRFRequired]`.
- **D-T66 Invitation sent after commit**: the invitation email goes out after the invitation transaction commits. A mail failure after that point surfaces as an error while the invitation exists, so a retry must not create a second row. This is not verified on a live instance.
- **D-T67 Visitor frontend unverified**: `src/visitor/` is not type-checked or built, and the state machine tests (T062) have not been run, because the checkout has no Node modules (same status as D-T52).
- **D-T68 Wrong-attempt pause keyed on the address, not the code row**: the pause for FR-011 moves from `sign_in_codes.wrong_attempts`/`paused_until`, which exist only for invited addresses, to `ILimiter::registerAnonRequest()` with identifier `datarooms_verify_address:` plus the SHA-256 of the normalised address, 5 attempts per 900 seconds, registered on every verify before the invitation lookup. Both addresses get the same 429 at the same attempt. `ILimiter` can only register, not read, so the count includes correct codes: the sixth attempt in 15 minutes is paused. Both columns and their migration lines are removed (schema unreleased, as D-T53). A code request no longer checks the pause, since requests for an invited address are already limited per address (5 per hour). This supersedes the pause rules in D-T57 and the residual in D-T58. Both verify paths stay padded to 300 ms; the uninvited path skips the hash check, which the padding covers.
- **D-T69 Download level check in AccessPolicy**: `AccessPolicy::requireDownload(Grant)` refuses a view grant with 403 `forbidden`. `DownloadService` runs it before it renders or records anything, so no route can serve a view grant (FR-025, T074). The file is visible to the visitor, so this is not the uniform not-found answer.
- **D-T70 Format not stored on download events**: `datarooms_events` has no format column (data-model.md Activity event), so `document_downloaded` stores none. The webhook layer derives `pdf` for PDF and Office types and `original` otherwise, the same rule `DownloadService` applies (T080, T074).
- **D-T71 One page width**: `PageRenderer::WIDTH` is 1400 px and the page route takes no size parameter. The cache key still includes the width, so a later size option needs no cache change (research R3, T077).
- **D-T72 View event found by session start**: `datarooms_events` has no session column, so the view event of a session is the first `document_viewed` row for the participant and file created at or after the session's start (`ActivityService::findViewEvent`). A second session of the same participant gets its own event.
- **D-T73 Shared single-flight helper**: `SingleFlight` wraps an exclusive `ILockingProvider` lock with a lookup and a producer. A caller that finds the lock held waits up to 10 seconds and reads the stored result. After that it produces without the lock. It guards page rasters, page counts, Office PDF conversions and the first view event (T077, T078, T082).
- **D-T74 Images as viewer pages**: FR-021 requires images in the viewer, but T077 names only PDFs. `PageRenderer` treats PNG, JPEG and WebP as one-page documents. Their downloads are sent as stored (FR-024).
- **D-T75 Office conversion matches core's lookup**: `PageRenderer` finds LibreOffice through `preview_libreoffice_path`, then `libreoffice`, then `openoffice`, as `PreviewManager` does. It runs `--convert-to pdf` with a per-file profile, and the converted PDF is cached per file version (D-T10, research R3).
- **D-T76 Page count from Imagick ping**: a PDF's page count comes from `pingImage`, so the first page does not rasterise the whole document (SC-004). This is not verified on a live instance (see the report).
- **D-T77 Watermarked PDF built in memory**: `DownloadService` holds every watermarked page in one Imagick object, so memory grows with page count. A 300-page document must be measured before release.
- **D-T78 Metadata reports the kind and a failed conversion**: the metadata route returns `kind`, `viewable`, `pageCount` and `canDownload`. A conversion failure returns `viewable: false` and no error, so the file card can explain it (T081, T083).
- **D-T79 View-time bounds**: one view-time report accepts 0 to 3600 seconds and otherwise returns 422 `invalid_input`. The viewer clamps its report to 3600 (T082, T083).
- **D-T80 Render failure status**: `RenderFailedException` returns 422 with code `render_failed`, the same status as validation errors (D-T24), because the contract gives no status for it.
- **D-T81 Session on VisitorAccess**: `VisitorAccess` gained the visitor session as a fourth argument, because view events need the session start (D-T72). The four existing test call sites and `ActivityServiceRecordTest` were updated to match.
- **D-T82 Lead actions take the visitor session**: `ParticipantService` gained `inviteAsLead`, `changeRoleAsLead`, `removeAsLead` and `listForGroup`, which take the `VisitorAccess` of the caller. `AccessPolicy::requireGroupLead()` runs before each write. A participant or group outside the caller's group gets 404, as D-T49 does, and a member gets 403 (T088, T089).
- **D-T83 Lead invitations name the lead, not a uid**: a lead invitation sets `invited_by_participant_id` and leaves `invited_by_uid` null. Its activity row has no actor uid, and the audit entry names the actor as `participant <id>`, because a visitor has no Nextcloud account (FR-017, FR-043) (T088).
- **D-T84 Visitor team list omits the inviter**: visitors receive `id`, `email` and `role`. `invited_by_uid` is an internal account name and FR-017 limits inviter visibility to room admins (T089).
- **D-T85 Team routes do not require the NDA**: the NDA gates documents (FR-012). The team routes check the session and the lead role only. Maintainers may add the NDA gate later (T089).
- **D-T86 Lead invitations carry `groupId`**: the POST body names the group and the server checks it against the session's group. A request for another group is refused explicitly (SC-012) instead of silently using the session's group (T089).
- **D-T87 Own-row removal returns to sign-in**: the server ends the session when a visitor removes their own row (FR-013), so the page moves to the "session ended" step (T090).
- **D-T88 Frontend rules tested in isolation**: the row controls live in `src/visitor/team/teamState.ts` and are covered by `myTeam.spec.ts`. `MyTeam.vue` is not mounted in tests, and nothing under `src/visitor/` has been built or type-checked, as D-T67 notes (T087, T090).
- **D-T89 Contract rows for the team routes**: `contracts/rest-api.md` §1 "Participants" points leads to §2, which gains the four team rows. The §2 sentence on participant lists now covers other groups only (D-T3, T089).
- **D-T90 Instance activity attribution**: `InstanceActivityPublisher` publishes the five FR-032 types (`signed_in`, `nda_accepted`, `document_viewed`, `document_downloaded`, `room_closed`) through `IManager`. A visitor cannot be the affected user (research R9, T009), so the affected user and author are the deal-team actor when there is one, and otherwise the room owner. The visitor is named in the rich subject. `info.xml` does not register an `ISetting` or `IProvider` for the `datarooms_*` types, so the activity app's handling of them is unverified (T095).
- **D-T91 CSV columns and neutralisation**: the CSV has the list's columns without ids, in ISO 8601 UTC time. Any cell starting with `=`, `+`, `-`, `@`, tab or carriage return gets a leading single quote, so a visitor email or group name cannot inject a formula (T094, SC-008).
- **D-T92 Names after removal**: activity rows store ids only. Once a group or participant is deleted, its rows keep their events but show an empty group or visitor name, because the name rows are deleted with the group (D-T61). Storing names on the event would fix this and is left to maintainers (T093).
- **D-T93 CSV on the OCS route**: `Activity#csv` returns `DataDownloadResponse` from an OCS controller, so refusals use the same OCS error as the list. `OcsController::run()` was split out of `respond()` so both share the error mapping (T093).
- **D-T94 Filter options from the rows**: the group and participant list endpoints need admin rights, so the view builds its filter options from the unfiltered activity rows, which every deal-team role can read (T096).
- **D-T95 Activity view not mounted**: `ActivityView.vue` is not mounted by any page, as D-T52 and D-T67 describe for the deal-team and visitor components. Its pure helpers in `activityFilters.ts` are covered by `activityFilters.spec.ts`, which has not been run (T096).
- **D-T96 Whole-room rebuild on change**: T100 and T101 ask for a rebuild of the affected subtree. `IndexService::rebuild()` rebuilds the whole room tree after any change inside it, keeping stored positions, so numbers of untouched items do not move. A subtree-only rebuild is left to maintainers if large rooms need it (T100, T101).
- **D-T97 Index built at room creation**: `RoomController::create` calls `IndexService::rebuild()` after `RoomService::create()`, so `RoomService` and its US1 tests are unchanged. The listeners only run on later changes (T100, T036).
- **D-T98 Moves arrive as rename events**: Nextcloud fires `NodeRenamedEvent` for a move. The listener finds the room a moved item left through the index rows of that item, and the room it joined through the target's ancestors (T101).
- **D-T99 Upload date fallback**: `uploaded_at` takes the upload time and falls back to the modification time when the upload time is unknown (0), so documents without a DAV upload still show a date (T100, FR-028).
- **D-T100 Reorder body under `order`**: OCS parameters are read from named JSON keys, so the ordered list is sent as `{ "order": [ { fileId, parentFileId } ] }`. Siblings not in the request keep their relative order after the listed ones. `contracts/rest-api.md` §1 is updated (T102).
- **D-T101 Index downloads wait for D5**: T105 and T106 are not started, so `composer.json` is unchanged. T107 is not started, so `index.pdf` and `index.xlsx` have no routes. `IndexFormat` (T104) holds the two format names and MIME types for them. The views show no download buttons until the writers exist (T107, T108).
- **D-T102 Visitor JSON index route**: `GET /r/{roomToken}/index` returns the group's visible index rows, the same shape as the deal-team list. The earlier contract listed only the downloads, so `contracts/rest-api.md` §2 gains this row (T103).
- **D-T103 Index views not mounted by a deal-team page**: the deal-team `IndexView.vue` is not mounted by any page, as D-T52 says for other deal-team components, because the room page (T042) is still open. The visitor view is wired into the visitor home beside "My team". Nothing under `src/` has been built or type-checked, as D-T67 notes (T108).
- **D-T104 Retry spacing from the first failure**: after each failed attempt the next attempt waits 5, then 10, then 15 minutes, so retries fall at +5, +15 and +30 minutes after the first failure. The fourth failed attempt abandons the delivery (FR-036, research R10, T115).
- **D-T105 Secret field semantics**: `PUT /webhook` with an absent or null `secret` keeps the stored secret, and an empty string removes it. The admin page sends null for an empty field and has a separate "Remove secret" action, because the secret is never returned to the browser (FR-033, T114, T120).
- **D-T106 Audit entry omits the URL**: the change is logged as `webhook URL set` or `webhook URL removed` without the URL, because a URL can carry a token in its query string (FR-038, T114).
- **D-T107 Link-local check covers IPv4 lookups only**: hosts are resolved with `gethostbynamel()`, and IPv6 literals are checked directly. A host that resolves only to IPv6 is not checked, and the HTTP client resolves the host again, so a DNS answer that changes between the check and the request is not covered. Both gaps go to the security review (D6, T116, T136).
- **D-T108 `room.closed` not emitted yet**: `RoomService` has no close method until T123 adds it. `WebhookService::queue(WebhookService::EVENT_ROOM_CLOSED, $room)` is ready for that call, and T119 stays open until then.
- **D-T109 Test event sent synchronously and not stored**: the test event is posted at once, with a random delivery id and no outbox row, so the admin sees the result. A connection failure returns `httpStatus` null with the error message as the excerpt (FR-037, T118).
- **D-T110 Send-time refusal is a failed attempt**: a link-local target found at send time is reported as a failed attempt and retried like any other failure. DNS can change, so the same delivery is not abandoned on the first refusal (T115, T116).
- **D-T111 Payload fixed at queue time, signature at send time**: the body and its time are stored when the event happens, and the signature is computed from the secret at each send. A secret changed during retries therefore applies to pending retries, which keeps the stored bytes unchanged (T114, T115).
- **D-T112 Excerpt counted in characters**: the 512-character excerpt uses `mb_substr()`, to match the `string(512)` column on MySQL and PostgreSQL (T115, FR-037).
- **D-T113 Visitor refusal tested through an outsider**: visitors have no Nextcloud account, so the OCS routes refuse them before any service call. The integration test checks an account outside the deal team, which gets the same refusal path (SC-012, T112).
- **D-T114 Integrations page not mounted**: `IntegrationsView.vue` is not mounted by any page, as D-T103 says for the other deal-team views, because the room page (T042) is still open. Nothing under `src/` has been built or type-checked, as D-T67 notes (T120, T113).
- **D-T115 Event services take WebhookService**: `SignInService`, `NdaService`, `DownloadService` and `ActivityService` gained a `WebhookService` constructor argument as their last argument, and their unit tests were updated to match, as D-T81 describes (T119).
- **D-T116 Lifecycle transitions in RoomService**: T123 puts open, close and reopen in `RoomService`, so the T121 test file `LifecycleServiceTest` tests that class and no separate service is created. Automatic transitions from `LifecycleJob` audit the actor as `system` and leave the activity actor empty, so instance activity names the room owner (D-T90) (T121, T123, T124).
- **D-T117 Manual opening refused after the deadline**: `open` and `reopen` return 409 when the bid deadline has passed, because the room would close within a minute. The job still opens a draft whose opening date has passed, and closes it in the same run when its deadline has also passed (T123, T124).
- **D-T118 Transitions in one transaction**: the state write, session end, `room.closed` queue entry, audit row and activity row commit together through `TTransactional`, so a failed job run is retried on the next minute. A manual close racing the job can still queue two events, because the update is not conditional on the old state (T123, FR-013).
- **D-T119 Job registered in info.xml only**: Nextcloud reads `background-jobs` from `info.xml`, so `Application::register()` is unchanged. The `info.xml` entry for `LifecycleJob` was already present (T124).
- **D-T120 Reopening clears closed_at**: a reopened room is no longer closed, so `closed_at` is cleared, and the audit log keeps the history (T123).
- **D-T121 Lifecycle buttons shown to every team member**: the room payload carries no caller role, so `RoomSettings.vue` shows the transition buttons to all team members, and the server refuses non-admins with 403 (T127, D-T23).
- **D-T71 Interfaces named differently in this core**: `OCP\Settings\IAdmin` and `ISection` do not exist. The form class implements `IDelegatedSettings` (which extends `ISettings`), and the section implements `IIconSection`, as `apps/webhook_listeners` and `apps/sharebymail` do (T130).
- **D-T72 One delegable form class, no DelegatedAdmin**: delegated members get a form only when the class is registered under `<admin>`, because `Manager::getAllowedAdminSettings()` filters admin-type settings by the authorized class names. A separate `DelegatedAdmin` would list the same form twice in the delegation UI, so `Settings\Admin` is both the form and the delegable class, and `<admin-delegation>` is removed from `info.xml` (T001, T130).
- **D-T73 Settings saved through an OCS route**: `PUT /api/v1/settings` (`SettingsController::update`) takes the five FR-042 fields and returns an empty body. The form reads current values from initial state, so no GET exists. `contracts/rest-api.md` §3 needs this row (T131).
- **D-T74 Audit written by SettingsService**: `SettingsService::update()` writes one `datarooms.settings.changed` entry that lists the changed fields, and writes none when nothing differs. The controller calls the service and does not audit itself, so the rule is tested in `SettingsServiceTest` (T128, T131, FR-043).
- **D-T75 Permission check in AccessPolicy**: `AccessPolicy::requireSettingsAdmin()` passes when `ISettingsManager::getAllowedAdminSettings('datarooms', $user)` contains the form, which covers instance admins and members of a delegated group. It runs in the controller before `update()`. `AccessPolicy` gained an `ISettingsManager` constructor argument, so four test setups gained it too (T131, AGENTS.md rule on server-side checks).
- **D-T76 Bounds for the two limits**: the participant limit has a lower bound of 1 and no upper bound. The group limit is 1 to 50, using `SettingsService::MAX_GROUPS_CEILING`. Both refusals are 422 `invalid_input` (T128, D-T31).
- **D-T77 Imagick warning from the form**: `Settings\Admin::getForm()` passes `!extension_loaded('imagick')` as initial state, and the Vue form shows a warning note when it is true. No enable switch is added, because of D-T4 (T132).
- **D-T78 Manifest test instead of runtime state**: the test environment enables apps, so `AdminSettingsTest` checks that `core/shipped.json` `defaultEnabled` omits `datarooms` and that `info.xml` has no `default_enable` (T129, FR-041).
- **D-T122 Frontend build in the root build**: No `package.json`, lint or test script is added under `apps/datarooms/`, because bundled apps use the root `package.json`, `vite.config.ts` and `vitest.config.ts`, and vitest includes `apps/**`. The four entries are `datarooms-init` (`src/files-init.ts`, which imports `src/files/`, as `files_reminders` does), `datarooms-visitor`, `datarooms-admin` and `datarooms-deal-team`. T005 is checked off on that basis (T005, T042).
- **D-T123 Deal-team page on a page route**: `Page#dealTeam` serves `/apps/datarooms/` from `PageController` and `templates/deal-team.php`, and loads the `deal-team` entry. `DealTeamApp.vue` lists rooms, then shows settings, activity, index and integrations for the chosen room. The index reorder control is shown to admins and editors, read from the team list, and the server still checks each request. No app menu entry is added, because it needs an icon that this checkout lacks, so the page is reached by URL until a maintainer adds one (T042, T096, T108, T120, T127).
- **D-T124 Matrix rows run through the services**: `AccessMatrixTest` calls the service behind each route with every denied role, so a refusal comes from the guard itself. Deal-team rows use an account outside the team for the visitor roles, as D-T113 does, and visitor rows use a real session (T133).
- **D-T125 Delete and ownership are owner-only in the test**: `contracts/rest-api.md` §1 says room owner for delete and ownership transfer, while the SC-012 table says room admin. The matrix refuses editors and viewers only and does not test a non-owner admin until maintainers choose one rule (T133, SC-012).
- **D-T126 Visitor controller shells without direct tests**: `VisitorController::home`, `nda`, `acceptNda`, `signOut` and `index`, and the `VisitorTeamController` actions, are not called by any test. Their service calls are covered by the matrix and existing tests. Controller-level tests wait for the live run (T133, T140).
- **D-T127 OpenAPI draft, checker not run**: `apps/datarooms/openapi.json` is written from `appinfo/routes.php` and `contracts/rest-api.md` §1, with the same layout as `apps/webhook_listeners`. The file covers the 35 OCS routes, including `PUT /settings` from §3. `build/openapi-checker.sh` regenerates the spec and fails on any difference, so T141 stays open until `composer exec generate-spec` has been run on this app (T141).
- **D-T128 SPDX and PSR-4 checked by reading**: every file under `apps/datarooms/` has an SPDX line, every class under `lib/` matches its namespace and file name, and every `use OCA\DataRooms\` import resolves to a file. `build/autoloaderchecker.sh` was not run here, so T134 is marked on the reading check, as the brief allowed (T134).
- **D-T129 Admin docs in the app README**: `apps/datarooms/README.md` follows `apps/dashboard` and `apps/cloud_federation_api`, which keep their documentation in a README in the app folder. The repo has no admin documentation folder for bundled apps (T135).
- **D-T130 PR size is an estimate by file area**: each file is assigned to one of the plan's eight PRs by name, and the app has no commits yet. Two plan conflicts show up: `AccessPolicy` is needed by PR 1's `RoomService`, so it cannot wait for PR 2, and the single migration creates every table in PR 1 (T142).
- **D-T131 IPv6 link-local and AAAA**: the webhook address check resolves AAAA records as well as A records and blocks fe80::/10 in addition to 169.254.0.0/16, so an IPv6-only host or an IPv6 link-local literal cannot bypass the block (D6). Found during final review; covered by WebhookAddressTest.
