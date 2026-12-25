# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, webhook.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires unit or integration tests for every logic change and a regression test for every bug fix, and research.md R-18 lists the test scope. Each story therefore carries its own test tasks, written before the implementation tasks they cover.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1 to P3) so each story can be built, tested and delivered on its own. The PR split follows the delivery slices in plan.md. Slices 4 and 5 both serve User Story 4 and are merged into one phase here.

**Citations**: A task that implements a constrained field cites it as `(data-model.md, Entity.field)`. Entity names follow the headings in data-model.md. Task-specific rules are stated only where they add to the canonical definition.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US9). Setup, Foundational and Polish tasks have no story label.
- All app code lives under `apps/data_rooms/`, namespace `OCA\DataRooms`.
- Every new PHP file carries the SPDX header from AGENTS.md. Every phase that adds PHP classes ends with `build/autoloaderchecker.sh`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app skeleton, following the layout of `apps/webhook_listeners`.

- [ ] T001 Create `apps/data_rooms/appinfo/info.xml` with id `data_rooms`, min-version and max-version 36, and default disabled (FR-042); add `apps/data_rooms/composer.json` with PSR-4 autoloading for `OCA\DataRooms\`
- [ ] T002 [P] Create `apps/data_rooms/package.json` and `apps/data_rooms/vite.config.ts` using `@nextcloud/vite-config`, as other bundled apps do
- [ ] T003 [P] Create `apps/data_rooms/phpunit.xml` with Unit and Integration suites and the directories `apps/data_rooms/tests/Unit/`, `tests/Integration/` and `tests/Js/` for `NOCOVERAGE=0 ./autotest.sh <db> apps/data_rooms`
- [ ] T004 [P] Create front-end entry point stubs `apps/data_rooms/src/files/index.ts`, `src/deal-team/index.ts`, `src/visitor/index.ts` and `src/admin/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared services and framework wiring that every story uses. No user story starts before this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 Create `apps/data_rooms/lib/AppInfo/Application.php` implementing `IBootstrap`, with the registration points for listeners, the Files action and settings
- [ ] T006 [P] Create `apps/data_rooms/appinfo/routes.php` with three empty route groups (deal team `/api/v1/rooms`, lead `/api/v1/rooms/{roomId}/team`, visitor `/r/{roomToken}`) and the admin route `/api/v1/admin/settings`; routes are filled in by each story
- [ ] T007 [P] Create `apps/data_rooms/lib/Exception/DataRoomsException.php` and its subclasses for the error codes in contracts/http-api.md (`invalid_input` 400, `forbidden` 403, `not_found` 404, `conflict` 409, `room_closed` 410, `invalid_code` 400, `rate_limited` 429), rendered as `{"error": {"code", "message"}}`
- [ ] T008 [P] Create `apps/data_rooms/lib/Service/TokenService.php`: random high-entropy tokens from `ISecureRandom`, stored only as hashes (used for the room entry token and session tokens, `Room.token_hash` and `Visitor Session.token_hash` in data-model.md); plaintext is returned once to the caller
- [ ] T009 [P] Create `apps/data_rooms/lib/Service/SettingsService.php` reading instance settings from `IAppConfig` with defaults: `creatorGroups` (all accounts), `watermarkTemplate`, `defaultParticipantLimit` 25, `maxGroupsPerRoom` 50, `senderName` (FR-043)
- [ ] T010 [P] Create `apps/data_rooms/lib/Service/AuditService.php` emitting `OCP\Log\Audit\CriticalActionPerformedEvent` for each FR-036 action, with optional old and new values for setting changes
- [ ] T011 [P] Write `apps/data_rooms/tests/Unit/Service/TokenServiceTest.php` (stored value differs from the returned token, hash verifies, two tokens differ) and `apps/data_rooms/tests/Unit/Service/SettingsServiceTest.php` (defaults 25 and 50 when unset, saved values returned)
- [ ] T012 Run `build/autoloaderchecker.sh` for the Foundational PHP classes and fix any reported problem

**Checkpoint**: The app loads while disabled, the route file and shared services exist, and their tests pass. User stories can start.

---

## Phase 3: User Story 1 - Turn a shared deal folder into a data room (Priority: P1) 🎯 MVP

**Goal**: A deal-team member turns any folder they can open into a draft room, without copying files, and manages deal-team roles.

**Independent Test**: Share a folder with a deal-team member who did not create it, turn it into a room, and confirm the room lists the same files and that no file was copied or moved (spec US1, SC-001).

### Tests for User Story 1

- [ ] T013 [P] [US1] Write `apps/data_rooms/tests/Unit/Service/RoomServiceTest.php`: creation refused for a folder inside an existing room, for a folder containing one, and for the room root itself (409, FR-002); `Room.name` empty or longer than 255 characters refused
- [ ] T014 [P] [US1] Write `apps/data_rooms/tests/Unit/Service/RoomPermissionsTest.php`: a viewer cannot add members, change grants or change documents; an editor cannot manage members; a user with no role gets not_found
- [ ] T015 [P] [US1] Write `apps/data_rooms/tests/Integration/Controller/RoomControllerTest.php`: creating a room leaves file IDs and parents unchanged; a viewer's POST to members returns 403; a nested folder returns 409

### Implementation for User Story 1

- [ ] T016 [P] [US1] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000000.php` for `data_rooms_rooms` and `data_rooms_members` with all fields of data-model.md: `Room.folder_file_id` (bigint, indexed, unique), `Room.token_hash` (unique), `Room.state`, `Room.watermark_template` (string 500, nullable), `Room.nda_version`, and the other Room fields; `Room Member` unique on (room_id, uid) and `Room Member.role`
- [ ] T017 [P] [US1] Create entities and mappers `apps/data_rooms/lib/Db/Room.php`, `RoomMapper.php`, `RoomMember.php` and `RoomMemberMapper.php`; state constants Draft 0, Open 1, Closed 2 (`Room.state`); role constants admin 0, editor 1, viewer 2 (`Room Member.role`)
- [ ] T018 [US1] Implement `RoomService::create` in `apps/data_rooms/lib/Service/RoomService.php`: validate `Room.name` (non-empty, at most 255 characters); check with `IRootFolder` that the creator can open the folder and that it is a folder (FR-001); run the nesting check before any write; store the token through TokenService as `Room.token_hash`; set `Room.state` to Draft, `Room.time_zone` from the owner's time zone, `Room.nda_version` to 1 and `Room.owner_uid`; audit the creation
- [ ] T019 [US1] Add the nesting check to `apps/data_rooms/lib/Service/RoomService.php`: refuse a folder that is inside or contains an existing room root (`Room.folder_file_id`), comparing ancestor file IDs and path prefixes of other rooms (FR-002)
- [ ] T020 [US1] Implement `apps/data_rooms/lib/Service/RoomPermissions.php`: derive the caller's role (owner, admin, editor, viewer, none) from `Room.owner_uid` and `Room Member.role`; expose checks for managing members, editing content and viewing; controllers call these before each operation
- [ ] T021 [US1] Implement `RoomService::update` in `apps/data_rooms/lib/Service/RoomService.php`: change `Room.name`, `Room.opens_at` and `Room.bid_deadline` (interpreted in `Room.time_zone`), and `Room.nda_text`; a change of NDA text increments `Room.nda_version`; each change is audited
- [ ] T022 [US1] Implement member management in `apps/data_rooms/lib/Service/RoomService.php`: add or remove an internal account with `Room Member.role` admin, editor or viewer; `Room Member` unique on (room_id, uid); record `added_by`; audit (FR-004, FR-036)
- [ ] T023 [US1] Implement ownership hand-over in `apps/data_rooms/lib/Service/RoomService.php`: set `Room.owner_uid` to another member with role admin (FR-004), audited
- [ ] T024 [US1] Create `apps/data_rooms/lib/Controller/RoomController.php` with POST `/api/v1/rooms`, GET `/api/v1/rooms` (rooms where the caller has a role), GET and PATCH `/api/v1/rooms/{roomId}`, GET, POST and DELETE `/api/v1/rooms/{roomId}/members`, and POST `/api/v1/rooms/{roomId}/owner`; each action calls RoomPermissions before the operation and returns not_found for non-members
- [ ] T025 [US1] Register the US1 routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T026 [P] [US1] Create the Files action "Turn into data room" in `apps/data_rooms/lib/Files/` and the dialog in `apps/data_rooms/src/files/` collecting name, bid deadline and NDA text; the action is shown for folders the user can open, including shared folders (FR-001)
- [ ] T027 [P] [US1] Create deal-team Vue views `apps/data_rooms/src/deal-team/RoomList.vue` and `RoomDetail.vue` showing name, state and the caller's role, and a member panel where viewers get read-only views
- [ ] T028 [US1] Run `build/autoloaderchecker.sh` for the US1 PHP classes and fix any reported problem

**Checkpoint**: US1 works alone. A folder can become a draft room without copying files, and roles are enforced on the server.

---

## Phase 4: User Story 2 - Create bidder groups and grant folders per group (Priority: P1)

**Goal**: The deal team creates bidder groups and sets View or Download grants per folder. Each group sees only what it was granted, enforced on the server.

**Independent Test**: Create three groups, grant different folders to each, and confirm a member of one group sees exactly the folders granted to that group, in the tree, search and direct access (spec US2, SC-002).

### Tests for User Story 2

- [ ] T029 [P] [US2] Write `apps/data_rooms/tests/Unit/Service/AccessResolverTest.php`: the nearest grant wins (a View grant under a Download folder gives view only, FR-009); a grant on an ancestor applies to descendants; no grant on any ancestor inside the room gives no access; groups are isolated; a node outside the room root gives no access
- [ ] T030 [P] [US2] Write `apps/data_rooms/tests/Unit/Service/GroupServiceTest.php`: creation refused above `maxGroupsPerRoom` (50); `Bidder Group.name` empty refused; `Bidder Group.participant_limit` null falls back to the default 25
- [ ] T031 [P] [US2] Write `apps/data_rooms/tests/Integration/Controller/GroupControllerTest.php`: a group member's tree and search exclude ungranted folders; a direct request to an ungranted file returns 404; the preview endpoint is not reachable without deal-team rights; a grant change is audited with old and new level

### Implementation for User Story 2

- [ ] T032 [P] [US2] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000100.php` for `data_rooms_groups` (`Bidder Group.name` string 255, `Bidder Group.participant_limit` nullable, `Bidder Group.deleted_at`) and `data_rooms_grants` (`Folder Grant.level`; unique on (group_id, file_id))
- [ ] T033 [P] [US2] Create entities and mappers `apps/data_rooms/lib/Db/BidderGroup.php`, `BidderGroupMapper.php`, `FolderGrant.php` and `FolderGrantMapper.php`; level constants View 1 and Download 2 (`Folder Grant.level`)
- [ ] T034 [US2] Create `apps/data_rooms/lib/Service/GroupService.php`: create a group (name from `Bidder Group.name`, limit from `Bidder Group.participant_limit` or the instance default), refuse above 50 groups per room, soft-delete through `Bidder Group.deleted_at`; audit create and delete (FR-036)
- [ ] T035 [US2] Create `apps/data_rooms/lib/Service/AccessResolver.php`: for (room, group, file ID), walk from the node up to the room root (`Room.folder_file_id`) through `IRootFolder`, and apply the nearest `Folder Grant.level`; no grant inside the room means no access; the result is cached per request only (FR-009, FR-010, research R-04)
- [ ] T036 [US2] Create `apps/data_rooms/lib/Service/VisibleTreeService.php`: build the tree a group can see, using AccessResolver on folder children from `IRootFolder`; this service is shared by the preview here and the visitor tree in US3
- [ ] T037 [US2] Implement the grant write in `apps/data_rooms/lib/Service/GroupService.php`: set `Folder Grant.level` to none, view or download for one (group, file); the file must be inside the room; `Folder Grant` unique on (group_id, file_id); audit old and new level (FR-036)
- [ ] T038 [US2] Create `apps/data_rooms/lib/Controller/GroupController.php` with GET, POST and DELETE `/api/v1/rooms/{roomId}/groups`, PUT `/api/v1/rooms/{roomId}/grants`, and GET `/api/v1/rooms/{roomId}/groups/{groupId}/preview` (VisibleTreeService output, deal team only, FR-012); each action calls AccessResolver or RoomPermissions before the operation
- [ ] T039 [US2] Register the US2 routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T040 [P] [US2] Create `apps/data_rooms/src/deal-team/GroupList.vue` and `GrantEditor.vue`: create groups, set none, view or download per folder, and "Preview as bidder group" showing the group's tree with a notice that visitors never see the preview (FR-012)
- [ ] T041 [US2] Live validation on a Nextcloud 36 instance: with the owner account disabled, confirm that `IRootFolder::getByIdInPath` still resolves room files; if it does not, implement the fallback in research R-03a (`IUserMountCache` and the storage) and record the result in the PR
- [ ] T042 [US2] Run `build/autoloaderchecker.sh` for the US2 PHP classes and fix any reported problem

**Checkpoint**: US2 works alone. Grants are enforced in the tree, search and direct access, and the preview is for the deal team only.

---

## Phase 5: User Story 3 - Visitor signs in with an email code and accepts the NDA (Priority: P1)

**Goal**: An invited bidder signs in with a 6-digit emailed code, accepts the room's current NDA, and then sees the room home with the folders granted to their group. Uninvited addresses get the same response and no mail.

**Independent Test**: Invite one address, complete sign-in with the emailed code and NDA acceptance, and confirm the room home opens. Repeat with an uninvited address and confirm nothing is sent (spec US3, SC-005, SC-006).

**Decision recorded here**: A new code request does not invalidate earlier unused codes; each stays valid until its own expiry, as data-model.md specifies for this slice.

### Tests for User Story 3

- [ ] T043 [P] [US3] Write `apps/data_rooms/tests/Unit/Service/VisitorAuthServiceTest.php`: a code is accepted within its 600 seconds; it is rejected after expiry, after a single use, and after 5 wrong codes; the pause lasts 900 seconds after the fifth wrong code; a success resets the counter; the code is stored hashed (`Visitor Sign-in Code.code_hash`)
- [ ] T044 [P] [US3] Extend `apps/data_rooms/tests/Unit/Service/VisitorAuthServiceTest.php` with sessions: a session lasts 43200 seconds (`Visitor Session.expires_at`); a revoked session is refused; a visitor who has not accepted the current `Room.nda_version` is refused viewing
- [ ] T045 [P] [US3] Write `apps/data_rooms/tests/Unit/Service/VisitorServiceTest.php`: `Visitor.email` is lower-cased and trimmed; `Visitor` unique on (room_id, email) refuses a second group with a neutral message that names no group (FR-013); the `Bidder Group.participant_limit` counts non-removed visitors (FR-022)
- [ ] T046 [P] [US3] Write `apps/data_rooms/tests/Integration/Controller/VisitorControllerTest.php`: an invited and an uninvited address get identical responses and only the invited one triggers mail (FR-016); a wrong code returns `invalid_code`, including during a pause; a closed room refuses sign-in with `room_closed`

### Implementation for User Story 3

- [ ] T047 [US3] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000200.php` for `data_rooms_visitors` (`Visitor.email` string 320; `Visitor.role`; `Visitor.invited_by`; `Visitor.invited_by_visitor_id`; `Visitor.removed_at`; unique on (room_id, email)), `data_rooms_nda_acceptances` (`NDA Acceptance.nda_version`, `NDA Acceptance.accepted_at`, `NDA Acceptance.ip`), `data_rooms_codes` (`Visitor Sign-in Code.email`, `Visitor Sign-in Code.code_hash`, `Visitor Sign-in Code.expires_at`, `Visitor Sign-in Code.used_at`, `Visitor Sign-in Code.wrong_attempts`, `Visitor Sign-in Code.created_at`), `data_rooms_sessions` (`Visitor Session.token_hash` unique, `Visitor Session.expires_at`, `Visitor Session.revoked_at`) and `data_rooms_events` (`Activity Event` fields and both indexes). Implementation choice, recorded in the PR: the pause is stored as `paused_until` (bigint nullable) and a failure counter `failed_attempts` (int) on `data_rooms_visitors`, because a pause spans codes and only invited addresses have a row
- [ ] T048 [P] [US3] Create entities and mappers `apps/data_rooms/lib/Db/Visitor.php`, `VisitorMapper.php` (role constants member 0 and lead 1 for `Visitor.role`), `NdaAcceptance.php`, `SignInCode.php`, `Session.php`, `ActivityEvent.php` and their mappers
- [ ] T049 [US3] Create `apps/data_rooms/lib/Service/VisitorAuthService.php`: `requestCode` creates a `Visitor Sign-in Code` only for invited, non-removed visitors (six digits from `ISecureRandom`, hashed with `IHasher`, `expires_at` 600 seconds after creation); `ILimiter::registerAnonRequest` keyed by IP and address; the response does not depend on whether the address is invited (FR-016)
- [ ] T050 [US3] Add `verify` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: refuse used, expired, wrong or paused codes with one `invalid_code` response; `IThrottler::registerAttempt` on every verify; on the fifth wrong code set `Visitor.paused_until` 900 seconds ahead; on success mark `Visitor Sign-in Code.used_at`, reset counters and create a `Visitor Session` (`expires_at` 43200 seconds ahead, token from TokenService, FR-014, FR-015, FR-018)
- [ ] T051 [US3] Add `resolveSession` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: return the visitor only when `Room.state` is Open, `Visitor.removed_at` is null, `Bidder Group.deleted_at` is null, the session is not revoked or expired, and for viewing the latest `NDA Acceptance.nda_version` equals `Room.nda_version`; every visitor route calls it before any content
- [ ] T052 [US3] Add `acceptNda` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: write `NDA Acceptance` with the current `Room.nda_version`, `accepted_at` and `ip`, and record the `nda.accepted` activity event (FR-017)
- [ ] T053 [US3] Create `apps/data_rooms/lib/Service/MailService.php`: plain-text sign-in code mail through `IMailer` with the code, room name and expiry time, sent from the `senderName` setting; the invitation mail with the room link is the same one for deal-team and lead invites (FR-021)
- [ ] T054 [US3] Create `apps/data_rooms/lib/Service/VisitorService.php`: invite a visitor (normalise `Visitor.email`, enforce unique (room_id, email), enforce `Bidder Group.participant_limit`, set `Visitor.invited_by`, and `Visitor.invited_by_visitor_id` when a lead invites); remove a visitor by setting `Visitor.removed_at` and revoking their sessions in the same transaction (FR-018); audit invite and remove with the inviter (FR-036)
- [ ] T055 [US3] Extend `apps/data_rooms/lib/Service/GroupService.php` so that deleting a bidder group revokes all its visitors' sessions at once (spec edge case, `Bidder Group.deleted_at`)
- [ ] T056 [US3] Create `apps/data_rooms/lib/Service/ActivityService.php` with `record` writing `Activity Event` rows (room, group, visitor, `Activity Event.type`) for `visitor.signed_in` and `nda.accepted` (FR-035); the webhook fan-out is added in US8
- [ ] T057 [US3] Create `apps/data_rooms/lib/Controller/VisitorController.php` as `#[PublicPage]` with `#[NoCSRFRequired]` on code and verify only: POST `/r/{roomToken}/code`, POST `/r/{roomToken}/verify` (sets the session cookie), POST `/r/{roomToken}/nda` and POST `/r/{roomToken}/signout`; the room is resolved from `Room.token_hash`; `ILimiter` and `IThrottler` are applied as in T049 and T050
- [ ] T058 [US3] Create `apps/data_rooms/lib/Controller/RoomViewController.php` as `#[PublicPage]`: GET `/r/{roomToken}` shows sign-in or the "Room closed" page, GET `/r/{roomToken}/tree` returns the VisibleTreeService output for the visitor's group after resolveSession; responses use `Cache-Control: private, no-store`
- [ ] T059 [US3] Add the deal-team visitor routes to `apps/data_rooms/lib/Controller/GroupController.php`: GET, POST and DELETE `/api/v1/rooms/{roomId}/visitors` (list includes the inviter, FR-024); each action checks RoomPermissions before the operation
- [ ] T060 [US3] Register the US3 visitor and deal-team visitor routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T061 [P] [US3] Create the public page shell `apps/data_rooms/templates/visitor.php` (no Nextcloud chrome) that loads the visitor bundle
- [ ] T062 [P] [US3] Create `apps/data_rooms/src/visitor/SignIn.vue` and `Nda.vue`: email entry that always shows "Check your inbox", code entry, NDA acceptance and sign-out
- [ ] T063 [P] [US3] Create `apps/data_rooms/src/deal-team/Visitors.vue`: invite an address to a group, list participants with their inviter, and remove a participant
- [ ] T064 [US3] Run `build/autoloaderchecker.sh` for the US3 PHP classes and fix any reported problem
- [ ] T065 [US3] Live validation on a Nextcloud 36 instance with real mail delivery: the invited and uninvited flows (quickstart.md), confirming that the responses look the same and that the sign-in and NDA events are recorded

**Checkpoint**: US3 works alone. Only invited addresses receive codes, sign-in and NDA gate the room home, and visitors see only their group's tree.

---

## Phase 6: User Story 4 - Read and download documents in a watermarked viewer (Priority: P1)

**Goal**: A visitor opens a document page by page in a watermarked viewer with text selection and print disabled. A visitor with a Download grant can download a watermarked PDF.

**Independent Test**: Open a 300-page PDF as a visitor, confirm the first page appears quickly and carries the visitor's watermark, and download it with and without a Download grant (spec US4, SC-003, SC-004).

### Tests for User Story 4

- [ ] T066 [P] [US4] Write `apps/data_rooms/tests/Unit/Service/WatermarkServiceTest.php`: the placeholders `{email}`, `{group}`, `{datetime}` and `{room}` are replaced (FR-026); `Room.watermark_template` is capped at 500 characters; the instance `watermarkTemplate` is used when the room value is null
- [ ] T067 [P] [US4] Write `apps/data_rooms/tests/Unit/Service/PageRenderServiceTest.php`: the cache key includes file ID, ETag, page and width; a new ETag never returns an old rendering; a page outside the document is refused
- [ ] T068 [P] [US4] Write `apps/data_rooms/tests/Integration/Controller/PageControllerTest.php`: a request without a grant returns 404; a closed room refuses pages; a rendered page differs from the unwatermarked render; the `document.viewed` event records the page and `Activity Event.duration_seconds`
- [ ] T069 [P] [US4] Write `apps/data_rooms/tests/Integration/Controller/DownloadControllerTest.php`: a View grant is refused for download (FR-029); a Download grant on a PDF returns a PDF with the same page count and the watermark on every page (FR-027); a non-PDF returns the original bytes; a closed room refuses the download; `document.downloaded` is recorded only for a successful download

### Implementation for User Story 4

- [ ] T070 [US4] Add `setasign/fpdi` 2.6.x and `setasign/fpdf` 1.9.x to `apps/data_rooms/composer.json` after confirming their versions and MIT licence on Packagist (research R-06); the contributor confirms the licence review
- [ ] T071 [US4] Spike: confirm a page-capable renderer on a default install (Imagick through `IMagickSupport`, or ImaginaryPDF) and measure the first page of a 300-page PDF against SC-003; record the result in the PR (research R-05a); T072 depends on it
- [ ] T072 [US4] Create `apps/data_rooms/lib/Service/PageRenderService.php`: render one requested page, cache it in `IAppData` keyed by file ID, ETag, page and width (research R-05); a new ETag produces a new cache entry
- [ ] T073 [US4] Create `apps/data_rooms/lib/Service/WatermarkService.php`: draw the diagonal watermark with GD on page images (FR-026), and provide the FPDI overlay used for watermarked PDF downloads; the template comes from `Room.watermark_template` or the instance default
- [ ] T074 [US4] Create `apps/data_rooms/lib/Controller/PageController.php`: GET `/r/{roomToken}/items/{fileId}/pages/{page}` runs resolveSession, then AccessResolver (no grant gives 404), checks the room is open, renders and watermarks the page, and updates the open `document.viewed` event for the same session and document with the page and duration (`Activity Event.page`, `duration_seconds`, `file_id`)
- [ ] T075 [US4] Add the item card and search to `apps/data_rooms/lib/Controller/RoomViewController.php`: GET `/r/{roomToken}/items/{fileId}` returns metadata for a visible item (404 otherwise) and the file card for types the viewer does not render (FR-025); GET `/r/{roomToken}/search?q=` searches only visible items (FR-010)
- [ ] T076 [US4] Handle Office documents in `apps/data_rooms/lib/Controller/RoomViewController.php`: when no conversion provider is available on the instance, show the file card instead of failing (research R-05b, spec Assumptions)
- [ ] T077 [US4] Create `apps/data_rooms/lib/Controller/DownloadController.php`: GET `/r/{roomToken}/items/{fileId}/download` refuses without a `Folder Grant.level` of Download (FR-029) and refuses a closed room; PDF and Office files return a watermarked PDF through WatermarkService (FR-027); other files return the original bytes; `document.downloaded` is recorded only on success (FR-035)
- [ ] T078 [P] [US4] Create `apps/data_rooms/src/visitor/Viewer.vue` and `FileCard.vue`: page images, text selection disabled (FR-028), print disabled through print CSS and a `beforeprint` guard, and a download button only when the group has a Download grant (FR-029)
- [ ] T079 [P] [US4] Register the US4 routes (page, item, search, download) in `apps/data_rooms/appinfo/routes.php`
- [ ] T080 [US4] Run `build/autoloaderchecker.sh` for the US4 PHP classes and fix any reported problem
- [ ] T081 [US4] Live validation on a Nextcloud 36 instance: the first page of a 300-page PDF (time against SC-003), the watermark on each page, the download with and without a Download grant, and the file card for an archive

**Checkpoint**: US4 works alone. Pages are watermarked and cached per file version, and downloads follow the grant.

---

## Phase 7: User Story 5 - Bidder lead manages their own team (Priority: P2)

**Goal**: A bidder lead manages their own group's people from "My team", and no other group.

**Independent Test**: As a lead of one group, invite a new person, promote them to lead, then demote them, and confirm the lead cannot reach another group's participants (spec US5, SC-009).

### Tests for User Story 5

- [ ] T082 [P] [US5] Extend `apps/data_rooms/tests/Unit/Service/RoomPermissionsTest.php`: a lead of group A is refused on group B (FR-020); a member of group A cannot invite
- [ ] T083 [P] [US5] Extend `apps/data_rooms/tests/Unit/Service/VisitorServiceTest.php`: demoting the last lead is refused in the same transaction (FR-023, `Visitor.role`); an address in another group gets a neutral refusal; an invite above `Bidder Group.participant_limit` is refused
- [ ] T084 [P] [US5] Write `apps/data_rooms/tests/Integration/Controller/TeamControllerTest.php`: a lead invites to their own group and the invitee gets the same mail as a deal-team invite; a lead's PATCH or DELETE on a visitor in another group is refused; a non-lead gets 403; the deal team sees the promoted role

### Implementation for User Story 5

- [ ] T085 [US5] Extend `apps/data_rooms/lib/Service/RoomPermissions.php` with lead checks: the caller is a `Visitor` with `Visitor.role` lead in the same `Bidder Group` as the target; every lead action checks this before the operation
- [ ] T086 [US5] Add promote and demote to `apps/data_rooms/lib/Service/VisitorService.php`: change `Visitor.role` between member and lead; refuse to demote the last lead of a group inside one transaction (FR-023); audit the change
- [ ] T087 [US5] Add lead invitations to `apps/data_rooms/lib/Service/VisitorService.php`: set `Visitor.invited_by_visitor_id`, reuse the invitation mail (FR-021), and return the neutral refusal for an address in another group, without naming the group
- [ ] T088 [US5] Create `apps/data_rooms/lib/Controller/TeamController.php` as a visitor-session route: GET `/team`, POST `/team/invitations`, PATCH `/team/members/{visitorId}` and DELETE `/team/members/{visitorId}`; each action refuses a non-lead and a target outside the caller's group
- [ ] T089 [P] [US5] Register the lead routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T090 [P] [US5] Create `apps/data_rooms/src/lead/MyTeam.vue`, shown on the visitor room home to leads only, calling the `/team` routes
- [ ] T091 [US5] Run `build/autoloaderchecker.sh` for the US5 PHP classes and fix any reported problem

**Checkpoint**: US5 works alone. Leads act on their own group only, and the deal team sees the same people and roles.

---

## Phase 8: User Story 6 - Numbered room index that visitors can cite (Priority: P2)

**Goal**: Every folder and document gets an index number from its position. Editors reorder items and the numbers follow. Each group downloads an index that lists only what that group can see, as PDF or XLSX.

**Independent Test**: Reorder two subfolders and confirm the numbers of their documents change; download the index as each format and compare it with the visible tree for one group (spec US6, FR-030 to FR-032).

### Tests for User Story 6

- [ ] T092 [P] [US6] Write `apps/data_rooms/tests/Unit/Service/ItemIndexServiceTest.php`: sibling positions are 1-based (`Room Item.position`); moving 4.2 before 4.1 gives it number 4.1 and its documents follow; the number of a document is its position path (4.2.7)
- [ ] T093 [P] [US6] Write `apps/data_rooms/tests/Unit/Service/IndexExportServiceTest.php`: a group's index lists only items AccessResolver allows (folder 6 absent without a grant); each row has number, path, size and upload date
- [ ] T094 [P] [US6] Write `apps/data_rooms/tests/Integration/Controller/IndexControllerTest.php`: reorder needs editor, admin or owner (a viewer gets 403); a visitor's index contains only visible items; the download reflects the most recent change

### Implementation for User Story 6

- [ ] T095 [P] [US6] Add `phpoffice/phpspreadsheet` 5.x to `apps/data_rooms/composer.json` after confirming the version and MIT licence on Packagist (PHP ^8.2)
- [ ] T096 [US6] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000300.php` for `data_rooms_items`: `Room Item.file_id`, `parent_item_id`, `position`, `is_folder`, `updated_at`; unique on (room_id, file_id); index on (room_id, parent_item_id, position)
- [ ] T097 [P] [US6] Create entity and mapper `apps/data_rooms/lib/Db/RoomItem.php` and `RoomItemMapper.php`
- [ ] T098 [US6] Create `apps/data_rooms/lib/Service/ItemIndexService.php`: create items from the folder tree, appending new files at the end of their parent sorted by name; reorder siblings in one transaction (`Room Item.position`, 1-based); compute index numbers as the position path (`Room Item.parent_item_id`)
- [ ] T099 [US6] Create `apps/data_rooms/lib/Listener/NodeEventListener.php`, registered in `Application.php`: node created, renamed, moved and deleted under `Room.folder_file_id` update `Room Item` rows and queue an index regeneration; a deleted file disappears for every group (spec edge case)
- [ ] T100 [US6] Create `apps/data_rooms/lib/BackgroundJobs/IndexRegenerationJob.php` (queued through `IJobList`): regenerate the index after a change without blocking reads, which keep using the stored rows (spec edge case, 5,000 documents)
- [ ] T101 [US6] Create `apps/data_rooms/lib/Service/IndexExportService.php`: per-group PDF (FPDF from T070) and XLSX (PhpSpreadsheet from T095) built from visible items; size and upload date are read from the file node at render time
- [ ] T102 [US6] Create `apps/data_rooms/lib/Controller/IndexController.php`: PUT `/api/v1/rooms/{roomId}/items/order` (editor, admin or owner; body `parentItemId`, `itemIds[]`); visitor GET `/r/{roomToken}/index.{pdf,xlsx}`; deal-team GET `/api/v1/rooms/{roomId}/index.pdf` and `index.xlsx` (FR-032; contracts/http-api.md lists only the PDF for the deal team, so the XLSX route is added here)
- [ ] T103 [P] [US6] Register the US6 routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T104 [P] [US6] Add index download buttons to the room header for visitors (`apps/data_rooms/src/visitor/`) and the deal team (`apps/data_rooms/src/deal-team/RoomHeader.vue`), and reorder controls in `apps/data_rooms/src/deal-team/ItemOrder.vue`
- [ ] T105 [US6] Run `build/autoloaderchecker.sh` for the US6 PHP classes and fix any reported problem
- [ ] T106 [US6] Live validation on a Nextcloud 36 instance: reorder two subfolders and check the numbers, then download the index in both formats for one group and compare it with the visible tree

**Checkpoint**: US6 works alone. Numbers follow order, and each group's index matches what the group can see.

---

## Phase 9: User Story 7 - Deal team follows visitor activity (Priority: P2)

**Goal**: Deal-team members see per-group and per-visitor activity and export it as CSV. Visitors see none of it.

**Independent Test**: Have a visitor sign in, accept the NDA, view two documents and download one; confirm each event appears with the right visitor, group and time, and that the CSV contains the same rows (spec US7, SC-007).

### Tests for User Story 7

- [ ] T107 [P] [US7] Write `apps/data_rooms/tests/Unit/Service/ActivityServiceTest.php` for the CSV: columns `room, group, visitor_email, index, event, time`; one row per event; the index number comes from the `Room Item` of `Activity Event.file_id`
- [ ] T108 [P] [US7] Write `apps/data_rooms/tests/Integration/Controller/ActivityControllerTest.php`: the deal team can filter by group, visitor, type and date with paging; a visitor's request is refused (FR-034); CSV rows equal the list rows (SC-007)

### Implementation for User Story 7

- [ ] T109 [US7] Extend `apps/data_rooms/lib/Service/ActivityService.php` with the paged, filtered list and the streamed CSV export; the `duration_seconds` value comes from `Activity Event.duration_seconds`; the group name is the group at the time of the event
- [ ] T110 [US7] Create `apps/data_rooms/lib/Controller/ActivityController.php`: GET `/api/v1/rooms/{roomId}/activity` and GET `/api/v1/rooms/{roomId}/activity.csv`; deal team only, RoomPermissions checked before the query
- [ ] T111 [P] [US7] Register the activity routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T112 [P] [US7] Create `apps/data_rooms/src/deal-team/Activity.vue`: per-group and per-visitor table with filters, time spent and "Export CSV"
- [ ] T113 [US7] Run `build/autoloaderchecker.sh` for the US7 PHP classes and fix any reported problem
- [ ] T114 [US7] Live validation: a visitor signs in, accepts the NDA, views two documents and downloads one; confirm the activity view and the CSV show the same four or more events within a minute (SC-007)

**Checkpoint**: US7 works alone. The deal team sees every visitor event and can export it.

---

## Phase 10: User Story 8 - Send room activity to the deal CRM (Priority: P2)

**Goal**: A room admin points a room at a CRM endpoint with an optional secret. The room sends the five events, signed, with queued retries and a test event that shows the endpoint's response.

**Independent Test**: Point a room at a test receiver, send a test event, confirm the status and response appear, then sign in as a visitor and confirm the sign-in event is received with a valid signature (spec US8, SC-008).

### Tests for User Story 8

- [ ] T115 [P] [US8] Write `apps/data_rooms/tests/Unit/Service/WebhookServiceTest.php`: the signature equals the hex HMAC-SHA256 of `timestamp + "." + rawBody` (contracts/webhook.md); no signature header without a secret; the secret never appears in the API output or in `Webhook.last_response_excerpt`; the excerpt is capped at 1024 characters; a 3xx response is recorded as failed (no redirect followed); `Webhook.url` that is not http or https is refused (400 `invalid_input`)
- [ ] T116 [P] [US8] Write `apps/data_rooms/tests/Unit/Service/WebhookEgressPolicyTest.php`: refuses 127.0.0.0/8, ::1, 169.254.0.0/16 (cloud metadata), fe80::/10, 0.0.0.0/8, ::, the host of `overwrite.cli.url` and the trusted domains; allows 10/8, 172.16/12, 192.168/16 and fc00::/7; the host is resolved once and the connection uses the checked address
- [ ] T117 [P] [US8] Write `apps/data_rooms/tests/Unit/BackgroundJobs/WebhookDeliveryJobTest.php`: attempts run at 0, 5, 10 and 15 minutes (`Webhook Delivery.attempts` 0 to 4); after attempt 4 fails the status is failed with `last_error` (FR-039); a 2xx marks it delivered; a retry sends the same payload bytes and `event_id` with a new timestamp
- [ ] T118 [P] [US8] Write `apps/data_rooms/tests/Integration/Controller/WebhookControllerTest.php`: the test event returns the status and body; a timeout after 10 seconds returns `{status: null, error: "timeout"}`; the URL and secret are write-only and `hasSecret` is reported

### Implementation for User Story 8

- [ ] T119 [US8] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000400.php` for `data_rooms_webhooks` (`Webhook.url` string 2048, `Webhook.room_id` unique, `Webhook.secret_encrypted`, `Webhook.last_status`, `Webhook.last_response_excerpt` string 1024, `Webhook.updated_at`) and `data_rooms_deliveries` (`Webhook Delivery.event_id` string 36, `Webhook Delivery.type`, `Webhook Delivery.payload`, `Webhook Delivery.attempts`, `Webhook Delivery.status`, `Webhook Delivery.next_attempt_at`, `Webhook Delivery.last_http_status`, `Webhook Delivery.last_error` string 500, `Webhook Delivery.created_at`)
- [ ] T120 [P] [US8] Create entities and mappers `apps/data_rooms/lib/Db/Webhook.php`, `WebhookMapper.php`, `WebhookDelivery.php` and `WebhookDeliveryMapper.php`
- [ ] T121 [US8] Create `apps/data_rooms/lib/Service/WebhookEgressPolicy.php` with the rules in contracts/webhook.md (research R-13a): refuse loopback, link-local (including metadata), unspecified and the instance's own hosts (`overwrite.cli.url`, trusted domains); allow private ranges; resolve once and return the address to connect to
- [ ] T122 [US8] Create `apps/data_rooms/lib/Service/WebhookService.php`: validate `Webhook.url` (http or https, FR-041); encrypt the secret with `ICrypto` into `Webhook.secret_encrypted`; sign with the headers in contracts/webhook.md; send with `IClientService` to the pinned address with the original Host header and redirects off; truncate the response to `Webhook.last_response_excerpt`; send the test event synchronously with a 10-second timeout; build the envelope in contracts/webhook.md
- [ ] T123 [US8] Create `apps/data_rooms/lib/BackgroundJobs/WebhookDeliveryJob.php` queued through `IJobList`: attempts at 0, 5, 10 and 15 minutes; stores `Webhook Delivery.payload` so retries send the same bytes; records `last_http_status` and `last_error`; a final failure is visible to admins (FR-039)
- [ ] T124 [US8] Wire the five events in `apps/data_rooms/lib/Service/ActivityService.php`: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` (`Activity Event.type`) are also queued as `Webhook Delivery` rows when the room has a `Webhook` (FR-038); `room.closed` is emitted by the close action in US9
- [ ] T125 [US8] Create `apps/data_rooms/lib/Controller/WebhookController.php`: GET and PUT `/api/v1/rooms/{roomId}/webhook` (`hasSecret` flag, secret write-only, audit of URL change, FR-036), POST `/webhook/test`, GET `/webhook/deliveries`; admin or owner only
- [ ] T126 [P] [US8] Register the webhook routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T127 [P] [US8] Create `apps/data_rooms/src/deal-team/Webhook.vue`: URL field, write-only secret, a test button showing status and response, and the deliveries list with final failures
- [ ] T128 [US8] Run `build/autoloaderchecker.sh` for the US8 PHP classes and fix any reported problem
- [ ] T129 [US8] Live validation with a test receiver on a Nextcloud 36 instance: the test event returns within 15 seconds (SC-008), the signature verifies with the receiver's method, and a sign-in event arrives (quickstart.md)

**Checkpoint**: US8 works alone. Events reach the CRM with a valid signature, and failures are visible.

---

## Phase 11: User Story 9 - Room lifecycle, administration and audit (Priority: P3)

**Goal**: Rooms open and close on schedule or by hand, closed rooms can be reopened, deleting a room keeps the folder, and the instance admin manages defaults with an audit trail.

**Independent Test**: Set a deadline a few minutes ahead, confirm the room closes on time and visitors see the closed page, reopen it, and check the audit log for each change (spec US9, SC-001 timing).

### Tests for User Story 9

- [ ] T130 [P] [US9] Extend `apps/data_rooms/tests/Unit/Service/RoomServiceTest.php`: the state transitions in data-model.md (Draft to Open, Open to Closed, Closed to Open; reopen only from Closed); close revokes all sessions and emits `room.closed`; delete does not call any node delete or move on the folder and removes the room's groups, grants, sessions, webhook and items
- [ ] T131 [P] [US9] Write `apps/data_rooms/tests/Unit/BackgroundJobs/ExpireRoomJobTest.php`: a room opens at `Room.opens_at`; it closes at `Room.bid_deadline` in `Room.time_zone`; a closed room is not closed again
- [ ] T132 [P] [US9] Write `apps/data_rooms/tests/Integration/Controller/SettingsControllerTest.php`: a settings change is audited with old and new values (FR-036); a user outside the delegated "Data rooms" section gets 403; `creatorGroups` restricts POST `/api/v1/rooms`

### Implementation for User Story 9

- [ ] T133 [US9] Extend `apps/data_rooms/lib/Service/RoomService.php` with lifecycle: open, close (`Room.state` Closed, `Room.closed_at`, revoke all sessions in the same transaction, emit `room.closed`), reopen (`Room.reopened_at`) and delete (folder kept; remove room, groups, grants, sessions, webhook and items, FR-005); every action is audited (FR-036)
- [ ] T134 [US9] Create `apps/data_rooms/lib/BackgroundJobs/ExpireRoomJob.php` as a TimedJob that runs every five minutes: opens rooms whose `Room.opens_at` has passed and closes rooms at `Room.bid_deadline` in `Room.time_zone` (FR-003, FR-007)
- [ ] T135 [US9] Add open, close, reopen and delete routes to `apps/data_rooms/lib/Controller/RoomController.php` (POST `/open`, `/close`, `/reopen`, DELETE `/api/v1/rooms/{roomId}`); enforce `creatorGroups` in POST `/api/v1/rooms` through SettingsService before the create
- [ ] T136 [US9] Create `apps/data_rooms/lib/Settings/Admin.php` (`IDelegatedSettings`, `#[AuthorizedAdminSetting]` for the "Data rooms" section) and `apps/data_rooms/lib/Settings/AdminSection.php`; settings: `creatorGroups`, `watermarkTemplate`, `defaultParticipantLimit` (25), `maxGroupsPerRoom` (50) and `senderName` (FR-043)
- [ ] T137 [US9] Create `apps/data_rooms/lib/Controller/SettingsController.php` for GET `/settings/admin/data_rooms` and PUT `/api/v1/admin/settings`; each changed value is audited with old and new values (FR-036); the controller is not in plan.md's list and is added here because FR-043 needs it
- [ ] T138 [US9] Accept `Room.watermark_template` (at most 500 characters, placeholders `{email}`, `{group}`, `{datetime}`, `{room}`) in PATCH `/api/v1/rooms/{roomId}` in `apps/data_rooms/lib/Controller/RoomController.php` (FR-026)
- [ ] T139 [P] [US9] Create `apps/data_rooms/src/admin/AdminSettings.vue` with a form for the five settings
- [ ] T140 [P] [US9] Add open, close, reopen and delete controls with confirmations to `apps/data_rooms/src/deal-team/RoomDetail.vue`
- [ ] T141 [P] [US9] Create the "Room closed" page `apps/data_rooms/templates/closed.php` and `apps/data_rooms/src/visitor/Closed.vue`, showing `Room.bid_deadline` with its `Room.time_zone` label (spec Assumptions)
- [ ] T142 [P] [US9] Register the admin settings route and the lifecycle routes in `apps/data_rooms/appinfo/routes.php`
- [ ] T143 [US9] Run `build/autoloaderchecker.sh` for the US9 PHP classes and fix any reported problem
- [ ] T144 [US9] Live validation: set a deadline a few minutes ahead and confirm the room closes and visitors see the closed page; reopen the room; confirm the audit log shows each change

**Checkpoint**: US9 works alone. Lifecycle, administration and audit match FR-003, FR-005, FR-007, FR-036 and FR-043.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Behaviour that spans stories, housekeeping, and the checks needed before the PR.

- [ ] T145 [P] Create `apps/data_rooms/lib/BackgroundJobs/CleanupJob.php`: delete expired `Visitor Sign-in Code` and `Visitor Session` rows, and stale page renderings in `IAppData`
- [ ] T146 [P] Create `apps/data_rooms/lib/Listener/UserEventListener.php`: a disabled or removed room owner leaves the room working (FR-006); a deleted Nextcloud group ends the sessions of the matching bidder group
- [ ] T147 Run `build/psalm-checker.sh` and the security Psalm config (`build/psalm-baseline-security.xml`) on `apps/data_rooms` and fix findings without adding baseline entries
- [ ] T148 [P] Run the Unit and Integration suites with `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms`
- [ ] T149 [P] Run the Vitest suite in `apps/data_rooms/tests/Js/` for the sign-in, viewer and grant editor components
- [ ] T150 [P] Wrap user-facing strings for translation and generate `apps/data_rooms/l10n/en.json`
- [ ] T151 Run `build/autoloaderchecker.sh` for the whole app
- [ ] T152 Walk through `specs/001-data-rooms/quickstart.md` on a Nextcloud 36 instance and record results in the PR; the contributor repeats the steps (AGENTS.md)
- [ ] T153 Prepare the security review inputs (webhook egress rules, redirect handling, secret storage and the code and session model) for the contributor; any finding goes to HackerOne, not to a public issue (AGENTS.md, spec Assumptions)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational; creates the room that every later story uses
- **US2 (Phase 4)**: depends on US1 (rooms, roles) and on the grants model
- **US3 (Phase 5)**: depends on US2 (groups, visitors' groups, VisibleTreeService)
- **US4 (Phase 6)**: depends on US3 (sessions and NDA gate) and on the renderer spike T071
- **US5 (Phase 7)**: depends on US3 (visitors and sessions)
- **US6 (Phase 8)**: depends on US2 (AccessResolver) and US1 (roles); T070 and T095 add the PDF and XLSX libraries
- **US7 (Phase 9)**: depends on the events written in US3 and US4
- **US8 (Phase 10)**: depends on US7 (ActivityService fan-out) and US3
- **US9 (Phase 11)**: depends on US1, and T133 uses the webhook fan-out from US8 for `room.closed`
- **Polish (Phase 12)**: depends on all stories

### User story dependencies

- The stories are sequential in practice because each builds on the previous data and access layers. The spec priorities (P1, P2, P3) are kept as the delivery order.
- Within a phase, tests come first, then entities and migrations, then services, then controllers, then routes and UI.

### Within each story

- Tests are written first and must fail before their implementation exists.
- Migration and entities before services, services before controllers, controllers before routes.

### Parallel opportunities

- Setup: T002, T003 and T004 run in parallel.
- Foundational: T006 to T011 run in parallel after T005.
- Within each story, the test tasks run in parallel, and the entity, Vue and route tasks marked [P] run in parallel with each other.
- Phases overlap only where files do not overlap, for example a Vue view of one story while a service of another is reviewed.

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1). Stop and validate: a shared folder becomes a draft room, without copies.

### Incremental delivery (matches plan.md PRs)

1. Setup and Foundational, then US1 (plan slice 1, under 1,500 changed lines).
2. US2 (slice 2, under 1,200 lines).
3. US3 (slice 3, under 1,800 lines).
4. US4 (slices 4 and 5 together, or as separate PRs, under 3,000 lines in total).
5. US6 (slice 6), US7 (slice 7), US8 (slice 8), US5 (lead features, small) and US9 (slice 9).

Each PR is reviewed and merged on its own. A PR approaching several thousand changed lines must be split before it is opened (AGENTS.md).

### Contributor actions (not automated by the agent)

- Open the discussion ticket on the Nextcloud server repository before PR 1 (plan.md Constitution Check; AGENTS.md).
- Confirm the FPDI, FPDF and PhpSpreadsheet licence reviews (research R-06).
- Run the live validation steps and the security review, and report any finding through HackerOne.

---

## Decisions Recorded During Task Generation

1. **Tests included.** The spec does not request TDD, but AGENTS.md requires tests for every logic change, and research R-18 lists the test scope. Test tasks are therefore included in each story.
2. **Slices 4 and 5 merged into US4.** Both serve US4 (viewer and downloads). The PR split still follows the plan slices.
3. **Activity recording starts in US3.** Sign-in and NDA events are recorded there, so the events exist before the view in US7. US4 adds document and page events, and US8 adds the webhook fan-out.
4. **Pause storage.** The pause is stored on `data_rooms_visitors` (`paused_until`, `failed_attempts`), as data-model.md allows. Only invited addresses have rows, so uninvited addresses cannot leak through the pause.
5. **Earlier codes stay valid until expiry.** A new code request does not invalidate earlier unused codes (data-model.md default; spec edge case).
6. **Deal-team XLSX index added.** FR-032 says anyone in the room can download PDF or XLSX. contracts/http-api.md lists only the PDF for the deal team, so the XLSX route is added (T102). The contract should be updated to match.
7. **Shared services in Foundational.** TokenService, SettingsService and AuditService are used by several stories, so they are built once in Phase 2.
8. **VisibleTreeService shared.** It is built in US2 and used by the preview (US2) and the visitor tree (US3), so the grant rule is applied in one place.
9. **Settings controller added.** FR-043 needs a route for the admin settings, which plan.md does not list (T137).
10. **Deal-team index and webhook deliveries.** Both are covered by the contract routes; no change needed.
11. **Webhook retry window.** The contract spaces attempts at 0, 5, 10 and 15 minutes, all inside the 30-minute window in FR-039. This follows research R-13 and was not changed.
