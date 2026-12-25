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

- [X] T001 Create `apps/data_rooms/appinfo/info.xml` with id `data_rooms`, min-version and max-version 36, and default disabled (FR-042); add `apps/data_rooms/composer.json` with PSR-4 autoloading for `OCA\DataRooms\`
- [X] T002 [P] Create `apps/data_rooms/package.json` and `apps/data_rooms/vite.config.ts` using `@nextcloud/vite-config`, as other bundled apps do
- [X] T003 [P] Create `apps/data_rooms/phpunit.xml` with Unit and Integration suites and the directories `apps/data_rooms/tests/Unit/`, `tests/Integration/` and `tests/Js/` for `NOCOVERAGE=0 ./autotest.sh <db> apps/data_rooms`
- [X] T004 [P] Create front-end entry point stubs `apps/data_rooms/src/files/index.ts`, `src/deal-team/index.ts`, `src/visitor/index.ts` and `src/admin/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared services and framework wiring that every story uses. No user story starts before this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create `apps/data_rooms/lib/AppInfo/Application.php` implementing `IBootstrap`, with the registration points for listeners, the Files action and settings
- [X] T006 [P] Create `apps/data_rooms/appinfo/routes.php` with three empty route groups (deal team `/api/v1/rooms`, lead `/api/v1/rooms/{roomId}/team`, visitor `/r/{roomToken}`) and the admin route `/api/v1/admin/settings`; routes are filled in by each story
- [X] T007 [P] Create `apps/data_rooms/lib/Exception/DataRoomsException.php` and its subclasses for the error codes in contracts/http-api.md (`invalid_input` 400, `forbidden` 403, `not_found` 404, `conflict` 409, `room_closed` 410, `invalid_code` 400, `rate_limited` 429), rendered as `{"error": {"code", "message"}}`
- [X] T008 [P] Create `apps/data_rooms/lib/Service/TokenService.php`: random high-entropy tokens from `ISecureRandom`, stored only as hashes (used for the room entry token and session tokens, `Room.token_hash` and `Visitor Session.token_hash` in data-model.md); plaintext is returned once to the caller
- [X] T009 [P] Create `apps/data_rooms/lib/Service/SettingsService.php` reading instance settings from `IAppConfig` with defaults: `creatorGroups` (all accounts), `watermarkTemplate`, `defaultParticipantLimit` 25, `maxGroupsPerRoom` 50, `senderName` (FR-043)
- [X] T010 [P] Create `apps/data_rooms/lib/Service/AuditService.php` emitting `OCP\Log\Audit\CriticalActionPerformedEvent` for each FR-036 action, with optional old and new values for setting changes
- [X] T011 [P] Write `apps/data_rooms/tests/Unit/Service/TokenServiceTest.php` (stored value differs from the returned token, hash verifies, two tokens differ) and `apps/data_rooms/tests/Unit/Service/SettingsServiceTest.php` (defaults 25 and 50 when unset, saved values returned)
- [X] T012 Run `build/autoloaderchecker.sh` for the Foundational PHP classes and fix any reported problem

**Checkpoint**: The app loads while disabled, the route file and shared services exist, and their tests pass. User stories can start.

---

## Phase 3: User Story 1 - Turn a shared deal folder into a data room (Priority: P1) 🎯 MVP

**Goal**: A deal-team member turns any folder they can open into a draft room, without copying files, and manages deal-team roles.

**Independent Test**: Share a folder with a deal-team member who did not create it, turn it into a room, and confirm the room lists the same files and that no file was copied or moved (spec US1, SC-001).

### Tests for User Story 1

- [X] T013 [P] [US1] Write `apps/data_rooms/tests/Unit/Service/RoomServiceTest.php`: creation refused for a folder inside an existing room, for a folder containing one, and for the room root itself (409, FR-002); `Room.name` empty or longer than 255 characters refused
- [X] T014 [P] [US1] Write `apps/data_rooms/tests/Unit/Service/RoomPermissionsTest.php`: a viewer cannot add members, change grants or change documents; an editor cannot manage members; a user with no role gets not_found
- [ ] T015 [P] [US1] Write `apps/data_rooms/tests/Integration/Controller/RoomControllerTest.php`: creating a room leaves file IDs and parents unchanged; a viewer's POST to members returns 403; a nested folder returns 409

### Implementation for User Story 1

- [X] T016 [P] [US1] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000000.php` for `data_rooms_rooms` and `data_rooms_members` with all fields of data-model.md: `Room.folder_file_id` (bigint, indexed, unique), `Room.token_hash` (unique), `Room.state`, `Room.watermark_template` (string 500, nullable), `Room.nda_version`, and the other Room fields; `Room Member` unique on (room_id, uid) and `Room Member.role`
- [X] T017 [P] [US1] Create entities and mappers `apps/data_rooms/lib/Db/Room.php`, `RoomMapper.php`, `RoomMember.php` and `RoomMemberMapper.php`; state constants Draft 0, Open 1, Closed 2 (`Room.state`); role constants admin 0, editor 1, viewer 2 (`Room Member.role`)
- [X] T018 [US1] Implement `RoomService::create` in `apps/data_rooms/lib/Service/RoomService.php`: validate `Room.name` (non-empty, at most 255 characters); check with `IRootFolder` that the creator can open the folder and that it is a folder (FR-001); run the nesting check before any write; store the token through TokenService as `Room.token_hash`; set `Room.state` to Draft, `Room.time_zone` from the owner's time zone, `Room.nda_version` to 1 and `Room.owner_uid`; audit the creation
- [X] T019 [US1] Add the nesting check to `apps/data_rooms/lib/Service/RoomService.php`: refuse a folder that is inside or contains an existing room root (`Room.folder_file_id`), comparing ancestor file IDs and path prefixes of other rooms (FR-002)
- [X] T020 [US1] Implement `apps/data_rooms/lib/Service/RoomPermissions.php`: derive the caller's role (owner, admin, editor, viewer, none) from `Room.owner_uid` and `Room Member.role`; expose checks for managing members, editing content and viewing; controllers call these before each operation
- [X] T021 [US1] Implement `RoomService::update` in `apps/data_rooms/lib/Service/RoomService.php`: change `Room.name`, `Room.opens_at` and `Room.bid_deadline` (interpreted in `Room.time_zone`), and `Room.nda_text`; a change of NDA text increments `Room.nda_version`; each change is audited
- [X] T022 [US1] Implement member management in `apps/data_rooms/lib/Service/RoomService.php`: add or remove an internal account with `Room Member.role` admin, editor or viewer; `Room Member` unique on (room_id, uid); record `added_by`; audit (FR-004, FR-036)
- [X] T023 [US1] Implement ownership hand-over in `apps/data_rooms/lib/Service/RoomService.php`: set `Room.owner_uid` to another member with role admin (FR-004), audited
- [X] T024 [US1] Create `apps/data_rooms/lib/Controller/RoomController.php` with POST `/api/v1/rooms`, GET `/api/v1/rooms` (rooms where the caller has a role), GET and PATCH `/api/v1/rooms/{roomId}`, GET, POST and DELETE `/api/v1/rooms/{roomId}/members`, and POST `/api/v1/rooms/{roomId}/owner`; each action calls RoomPermissions before the operation and returns not_found for non-members
- [X] T025 [US1] Register the US1 routes in `apps/data_rooms/appinfo/routes.php`
- [X] T026 [P] [US1] Create the Files action "Turn into data room" in `apps/data_rooms/lib/Files/` and the dialog in `apps/data_rooms/src/files/` collecting name, bid deadline and NDA text; the action is shown for folders the user can open, including shared folders (FR-001)
- [X] T027 [P] [US1] Create deal-team Vue views `apps/data_rooms/src/deal-team/RoomList.vue` and `RoomDetail.vue` showing name, state and the caller's role, and a member panel where viewers get read-only views
- [X] T028 [US1] Run `build/autoloaderchecker.sh` for the US1 PHP classes and fix any reported problem

**Checkpoint**: US1 works alone. A folder can become a draft room without copying files, and roles are enforced on the server.

---

## Phase 4: User Story 2 - Create bidder groups and grant folders per group (Priority: P1)

**Goal**: The deal team creates bidder groups and sets View or Download grants per folder. Each group sees only what it was granted, enforced on the server.

**Independent Test**: Create three groups, grant different folders to each, and confirm a member of one group sees exactly the folders granted to that group, in the tree, search and direct access (spec US2, SC-002).

### Tests for User Story 2

- [X] T029 [P] [US2] Write `apps/data_rooms/tests/Unit/Service/AccessResolverTest.php`: the nearest grant wins (a View grant under a Download folder gives view only, FR-009); a grant on an ancestor applies to descendants; no grant on any ancestor inside the room gives no access; groups are isolated; a node outside the room root gives no access
- [X] T030 [P] [US2] Write `apps/data_rooms/tests/Unit/Service/GroupServiceTest.php`: creation refused above `maxGroupsPerRoom` (50); `Bidder Group.name` empty refused; `Bidder Group.participant_limit` null falls back to the default 25
- [ ] T031 [P] [US2] Write `apps/data_rooms/tests/Integration/Controller/GroupControllerTest.php`: a group member's tree and search exclude ungranted folders; a direct request to an ungranted file returns 404; the preview endpoint is not reachable without deal-team rights; a grant change is audited with old and new level

### Implementation for User Story 2

- [X] T032 [P] [US2] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000100.php` for `data_rooms_groups` (`Bidder Group.name` string 255, `Bidder Group.participant_limit` nullable, `Bidder Group.deleted_at`) and `data_rooms_grants` (`Folder Grant.level`; unique on (group_id, file_id))
- [X] T033 [P] [US2] Create entities and mappers `apps/data_rooms/lib/Db/BidderGroup.php`, `BidderGroupMapper.php`, `FolderGrant.php` and `FolderGrantMapper.php`; level constants View 1 and Download 2 (`Folder Grant.level`)
- [X] T034 [US2] Create `apps/data_rooms/lib/Service/GroupService.php`: create a group (name from `Bidder Group.name`, limit from `Bidder Group.participant_limit` or the instance default), refuse above 50 groups per room, soft-delete through `Bidder Group.deleted_at`; audit create and delete (FR-036)
- [X] T035 [US2] Create `apps/data_rooms/lib/Service/AccessResolver.php`: for (room, group, file ID), walk from the node up to the room root (`Room.folder_file_id`) through `IRootFolder`, and apply the nearest `Folder Grant.level`; no grant inside the room means no access; the result is cached per request only (FR-009, FR-010, research R-04)
- [X] T036 [US2] Create `apps/data_rooms/lib/Service/VisibleTreeService.php`: build the tree a group can see, using AccessResolver on folder children from `IRootFolder`; this service is shared by the preview here and the visitor tree in US3
- [X] T037 [US2] Implement the grant write in `apps/data_rooms/lib/Service/GroupService.php`: set `Folder Grant.level` to none, view or download for one (group, file); the file must be inside the room; `Folder Grant` unique on (group_id, file_id); audit old and new level (FR-036)
- [X] T038 [US2] Create `apps/data_rooms/lib/Controller/GroupController.php` with GET, POST and DELETE `/api/v1/rooms/{roomId}/groups`, PUT `/api/v1/rooms/{roomId}/grants`, and GET `/api/v1/rooms/{roomId}/groups/{groupId}/preview` (VisibleTreeService output, deal team only, FR-012); each action calls AccessResolver or RoomPermissions before the operation
- [X] T039 [US2] Register the US2 routes in `apps/data_rooms/appinfo/routes.php`
- [X] T040 [P] [US2] Create `apps/data_rooms/src/deal-team/GroupList.vue` and `GrantEditor.vue`: create groups, set none, view or download per folder, and "Preview as bidder group" showing the group's tree with a notice that visitors never see the preview (FR-012)
- [ ] T041 [US2] Live validation on a Nextcloud 36 instance: with the owner account disabled, confirm that `IRootFolder::getByIdInPath` still resolves room files; if it does not, implement the fallback in research R-03a (`IUserMountCache` and the storage) and record the result in the PR
- [X] T042 [US2] Run `build/autoloaderchecker.sh` for the US2 PHP classes and fix any reported problem

**Checkpoint**: US2 works alone. Grants are enforced in the tree, search and direct access, and the preview is for the deal team only.

---

## Phase 5: User Story 3 - Visitor signs in with an email code and accepts the NDA (Priority: P1)

**Goal**: An invited bidder signs in with a 6-digit emailed code, accepts the room's current NDA, and then sees the room home with the folders granted to their group. Uninvited addresses get the same response and no mail.

**Independent Test**: Invite one address, complete sign-in with the emailed code and NDA acceptance, and confirm the room home opens. Repeat with an uninvited address and confirm nothing is sent (spec US3, SC-005, SC-006).

**Decision recorded here**: A new code request does not invalidate earlier unused codes; each stays valid until its own expiry, as data-model.md specifies for this slice.

### Tests for User Story 3

- [X] T043 [P] [US3] Write `apps/data_rooms/tests/Unit/Service/VisitorAuthServiceTest.php`: a code is accepted within its 600 seconds; it is rejected after expiry, after a single use, and after 5 wrong codes; the pause lasts 900 seconds after the fifth wrong code; a success resets the counter; the code is stored hashed (`Visitor Sign-in Code.code_hash`)
- [X] T044 [P] [US3] Extend `apps/data_rooms/tests/Unit/Service/VisitorAuthServiceTest.php` with sessions: a session lasts 43200 seconds (`Visitor Session.expires_at`); a revoked session is refused; a visitor who has not accepted the current `Room.nda_version` is refused viewing
- [X] T045 [P] [US3] Write `apps/data_rooms/tests/Unit/Service/VisitorServiceTest.php`: `Visitor.email` is lower-cased and trimmed; `Visitor` unique on (room_id, email) refuses a second group with a neutral message that names no group (FR-013); the `Bidder Group.participant_limit` counts non-removed visitors (FR-022)
- [ ] T046 [P] [US3] Write `apps/data_rooms/tests/Integration/Controller/VisitorControllerTest.php`: an invited and an uninvited address get identical responses and only the invited one triggers mail (FR-016); a wrong code returns `invalid_code`, including during a pause; a closed room refuses sign-in with `room_closed`

### Implementation for User Story 3

- [X] T047 [US3] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000200.php` for `data_rooms_visitors` (`Visitor.email` string 320; `Visitor.role`; `Visitor.invited_by`; `Visitor.invited_by_visitor_id`; `Visitor.removed_at`; unique on (room_id, email)), `data_rooms_nda_acceptances` (`NDA Acceptance.nda_version`, `NDA Acceptance.accepted_at`, `NDA Acceptance.ip`), `data_rooms_codes` (`Visitor Sign-in Code.email`, `Visitor Sign-in Code.code_hash`, `Visitor Sign-in Code.expires_at`, `Visitor Sign-in Code.used_at`, `Visitor Sign-in Code.wrong_attempts`, `Visitor Sign-in Code.created_at`), `data_rooms_sessions` (`Visitor Session.token_hash` unique, `Visitor Session.expires_at`, `Visitor Session.revoked_at`) and `data_rooms_events` (`Activity Event` fields and both indexes). Implementation choice, recorded in the PR: the pause is stored as `paused_until` (bigint nullable) and a failure counter `failed_attempts` (int) on `data_rooms_visitors`, because a pause spans codes and only invited addresses have a row
- [X] T048 [P] [US3] Create entities and mappers `apps/data_rooms/lib/Db/Visitor.php`, `VisitorMapper.php` (role constants member 0 and lead 1 for `Visitor.role`), `NdaAcceptance.php`, `SignInCode.php`, `Session.php`, `ActivityEvent.php` and their mappers
- [X] T049 [US3] Create `apps/data_rooms/lib/Service/VisitorAuthService.php`: `requestCode` creates a `Visitor Sign-in Code` only for invited, non-removed visitors (six digits from `ISecureRandom`, hashed with `IHasher`, `expires_at` 600 seconds after creation); `ILimiter::registerAnonRequest` keyed by IP and address; the response does not depend on whether the address is invited (FR-016)
- [X] T050 [US3] Add `verify` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: refuse used, expired, wrong or paused codes with one `invalid_code` response; `IThrottler::registerAttempt` on every verify; on the fifth wrong code set `Visitor.paused_until` 900 seconds ahead; on success mark `Visitor Sign-in Code.used_at`, reset counters and create a `Visitor Session` (`expires_at` 43200 seconds ahead, token from TokenService, FR-014, FR-015, FR-018)
- [X] T051 [US3] Add `resolveSession` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: return the visitor only when `Room.state` is Open, `Visitor.removed_at` is null, `Bidder Group.deleted_at` is null, the session is not revoked or expired, and for viewing the latest `NDA Acceptance.nda_version` equals `Room.nda_version`; every visitor route calls it before any content
- [X] T052 [US3] Add `acceptNda` to `apps/data_rooms/lib/Service/VisitorAuthService.php`: write `NDA Acceptance` with the current `Room.nda_version`, `accepted_at` and `ip`, and record the `nda.accepted` activity event (FR-017)
- [X] T053 [US3] Create `apps/data_rooms/lib/Service/MailService.php`: plain-text sign-in code mail through `IMailer` with the code, room name and expiry time, sent from the `senderName` setting; the invitation mail with the room link is the same one for deal-team and lead invites (FR-021)
- [X] T054 [US3] Create `apps/data_rooms/lib/Service/VisitorService.php`: invite a visitor (normalise `Visitor.email`, enforce unique (room_id, email), enforce `Bidder Group.participant_limit`, set `Visitor.invited_by`, and `Visitor.invited_by_visitor_id` when a lead invites); remove a visitor by setting `Visitor.removed_at` and revoking their sessions in the same transaction (FR-018); audit invite and remove with the inviter (FR-036)
- [X] T055 [US3] Extend `apps/data_rooms/lib/Service/GroupService.php` so that deleting a bidder group revokes all its visitors' sessions at once (spec edge case, `Bidder Group.deleted_at`)
- [X] T056 [US3] Create `apps/data_rooms/lib/Service/ActivityService.php` with `record` writing `Activity Event` rows (room, group, visitor, `Activity Event.type`) for `visitor.signed_in` and `nda.accepted` (FR-035); the webhook fan-out is added in US8
- [X] T057 [US3] Create `apps/data_rooms/lib/Controller/VisitorController.php` as `#[PublicPage]` with `#[NoCSRFRequired]` on code and verify only: POST `/r/{roomToken}/code`, POST `/r/{roomToken}/verify` (sets the session cookie), POST `/r/{roomToken}/nda` and POST `/r/{roomToken}/signout`; the room is resolved from `Room.token_hash`; `ILimiter` and `IThrottler` are applied as in T049 and T050
- [X] T058 [US3] Create `apps/data_rooms/lib/Controller/RoomViewController.php` as `#[PublicPage]`: GET `/r/{roomToken}` shows sign-in or the "Room closed" page, GET `/r/{roomToken}/tree` returns the VisibleTreeService output for the visitor's group after resolveSession; responses use `Cache-Control: private, no-store`
- [X] T059 [US3] Add the deal-team visitor routes to `apps/data_rooms/lib/Controller/GroupController.php`: GET, POST and DELETE `/api/v1/rooms/{roomId}/visitors` (list includes the inviter, FR-024); each action checks RoomPermissions before the operation
- [X] T060 [US3] Register the US3 visitor and deal-team visitor routes in `apps/data_rooms/appinfo/routes.php`
- [X] T061 [P] [US3] Create the public page shell `apps/data_rooms/templates/visitor.php` (no Nextcloud chrome) that loads the visitor bundle
- [X] T062 [P] [US3] Create `apps/data_rooms/src/visitor/SignIn.vue` and `Nda.vue`: email entry that always shows "Check your inbox", code entry, NDA acceptance and sign-out
- [X] T063 [P] [US3] Create `apps/data_rooms/src/deal-team/Visitors.vue`: invite an address to a group, list participants with their inviter, and remove a participant
- [X] T064 [US3] Run `build/autoloaderchecker.sh` for the US3 PHP classes and fix any reported problem
- [ ] T065 [US3] Live validation on a Nextcloud 36 instance with real mail delivery: the invited and uninvited flows (quickstart.md), confirming that the responses look the same and that the sign-in and NDA events are recorded

**Checkpoint**: US3 works alone. Only invited addresses receive codes, sign-in and NDA gate the room home, and visitors see only their group's tree.

---

## Phase 6: User Story 4 - Read and download documents in a watermarked viewer (Priority: P1)

**Goal**: A visitor opens a document page by page in a watermarked viewer with text selection and print disabled. A visitor with a Download grant can download a watermarked PDF.

**Independent Test**: Open a 300-page PDF as a visitor, confirm the first page appears quickly and carries the visitor's watermark, and download it with and without a Download grant (spec US4, SC-003, SC-004).

### Tests for User Story 4

- [X] T066 [P] [US4] Write `apps/data_rooms/tests/Unit/Service/WatermarkServiceTest.php`: the placeholders `{email}`, `{group}`, `{datetime}` and `{room}` are replaced (FR-026); `Room.watermark_template` is capped at 500 characters; the instance `watermarkTemplate` is used when the room value is null
- [X] T067 [P] [US4] Write `apps/data_rooms/tests/Unit/Service/PageRenderServiceTest.php`: the cache key includes file ID, ETag, page and width; a new ETag never returns an old rendering; a page outside the document is refused
- [ ] T068 [P] [US4] Write `apps/data_rooms/tests/Integration/Controller/PageControllerTest.php`: a request without a grant returns 404; a closed room refuses pages; a rendered page differs from the unwatermarked render; the `document.viewed` event records the page and `Activity Event.duration_seconds`
- [ ] T069 [P] [US4] Write `apps/data_rooms/tests/Integration/Controller/DownloadControllerTest.php`: a View grant is refused for download (FR-029); a Download grant on a PDF returns a PDF with the same page count and the watermark on every page (FR-027); a non-PDF returns the original bytes; a closed room refuses the download; `document.downloaded` is recorded only for a successful download

### Implementation for User Story 4

- [X] T070 [US4] Add `setasign/fpdi` 2.6.x and `setasign/fpdf` 1.9.x to `apps/data_rooms/composer.json` after confirming their versions and MIT licence on Packagist (research R-06); the contributor confirms the licence review
- [ ] T071 [US4] Spike: confirm a page-capable renderer on a default install (Imagick through `IMagickSupport`, or ImaginaryPDF) and measure the first page of a 300-page PDF against SC-003; record the result in the PR (research R-05a); T072 depends on it
- [X] T072 [US4] Create `apps/data_rooms/lib/Service/PageRenderService.php`: render one requested page, cache it in `IAppData` keyed by file ID, ETag, page and width (research R-05); a new ETag produces a new cache entry
- [X] T073 [US4] Create `apps/data_rooms/lib/Service/WatermarkService.php`: draw the diagonal watermark with GD on page images (FR-026), and provide the FPDI overlay used for watermarked PDF downloads; the template comes from `Room.watermark_template` or the instance default
- [X] T074 [US4] Create `apps/data_rooms/lib/Controller/PageController.php`: GET `/r/{roomToken}/items/{fileId}/pages/{page}` runs resolveSession, then AccessResolver (no grant gives 404), checks the room is open, renders and watermarks the page, and updates the open `document.viewed` event for the same session and document with the page and duration (`Activity Event.page`, `duration_seconds`, `file_id`)
- [X] T075 [US4] Add the item card and search to `apps/data_rooms/lib/Controller/RoomViewController.php`: GET `/r/{roomToken}/items/{fileId}` returns metadata for a visible item (404 otherwise) and the file card for types the viewer does not render (FR-025); GET `/r/{roomToken}/search?q=` searches only visible items (FR-010)
- [X] T076 [US4] Handle Office documents in `apps/data_rooms/lib/Controller/RoomViewController.php`: when no conversion provider is available on the instance, show the file card instead of failing (research R-05b, spec Assumptions)
- [X] T077 [US4] Create `apps/data_rooms/lib/Controller/DownloadController.php`: GET `/r/{roomToken}/items/{fileId}/download` refuses without a `Folder Grant.level` of Download (FR-029) and refuses a closed room; PDF and Office files return a watermarked PDF through WatermarkService (FR-027); other files return the original bytes; `document.downloaded` is recorded only on success (FR-035)
- [X] T078 [P] [US4] Create `apps/data_rooms/src/visitor/Viewer.vue` and `FileCard.vue`: page images, text selection disabled (FR-028), print disabled through print CSS and a `beforeprint` guard, and a download button only when the group has a Download grant (FR-029)
- [X] T079 [P] [US4] Register the US4 routes (page, item, search, download) in `apps/data_rooms/appinfo/routes.php`
- [X] T080 [US4] Run `build/autoloaderchecker.sh` for the US4 PHP classes and fix any reported problem
- [ ] T081 [US4] Live validation on a Nextcloud 36 instance: the first page of a 300-page PDF (time against SC-003), the watermark on each page, the download with and without a Download grant, and the file card for an archive

**Checkpoint**: US4 works alone. Pages are watermarked and cached per file version, and downloads follow the grant.

---

## Phase 7: User Story 5 - Bidder lead manages their own team (Priority: P2)

**Goal**: A bidder lead manages their own group's people from "My team", and no other group.

**Independent Test**: As a lead of one group, invite a new person, promote them to lead, then demote them, and confirm the lead cannot reach another group's participants (spec US5, SC-009).

### Tests for User Story 5

- [X] T082 [P] [US5] Extend `apps/data_rooms/tests/Unit/Service/RoomPermissionsTest.php`: a lead of group A is refused on group B (FR-020); a member of group A cannot invite
- [X] T083 [P] [US5] Extend `apps/data_rooms/tests/Unit/Service/VisitorServiceTest.php`: demoting the last lead is refused in the same transaction (FR-023, `Visitor.role`); an address in another group gets a neutral refusal; an invite above `Bidder Group.participant_limit` is refused
- [ ] T084 [P] [US5] Write `apps/data_rooms/tests/Integration/Controller/TeamControllerTest.php`: a lead invites to their own group and the invitee gets the same mail as a deal-team invite; a lead's PATCH or DELETE on a visitor in another group is refused; a non-lead gets 403; the deal team sees the promoted role

### Implementation for User Story 5

- [X] T085 [US5] Extend `apps/data_rooms/lib/Service/RoomPermissions.php` with lead checks: the caller is a `Visitor` with `Visitor.role` lead in the same `Bidder Group` as the target; every lead action checks this before the operation
- [X] T086 [US5] Add promote and demote to `apps/data_rooms/lib/Service/VisitorService.php`: change `Visitor.role` between member and lead; refuse to demote the last lead of a group inside one transaction (FR-023); audit the change
- [X] T087 [US5] Add lead invitations to `apps/data_rooms/lib/Service/VisitorService.php`: set `Visitor.invited_by_visitor_id`, reuse the invitation mail (FR-021), and return the neutral refusal for an address in another group, without naming the group
- [X] T088 [US5] Create `apps/data_rooms/lib/Controller/TeamController.php` as a visitor-session route: GET `/team`, POST `/team/invitations`, PATCH `/team/members/{visitorId}` and DELETE `/team/members/{visitorId}`; each action refuses a non-lead and a target outside the caller's group
- [X] T089 [P] [US5] Register the lead routes in `apps/data_rooms/appinfo/routes.php`
- [X] T090 [P] [US5] Create `apps/data_rooms/src/lead/MyTeam.vue`, shown on the visitor room home to leads only, calling the `/team` routes
- [X] T091 [US5] Run `build/autoloaderchecker.sh` for the US5 PHP classes and fix any reported problem

**Checkpoint**: US5 works alone. Leads act on their own group only, and the deal team sees the same people and roles.

---

## Phase 8: User Story 6 - Numbered room index that visitors can cite (Priority: P2)

**Goal**: Every folder and document gets an index number from its position. Editors reorder items and the numbers follow. Each group downloads an index that lists only what that group can see, as PDF or XLSX.

**Independent Test**: Reorder two subfolders and confirm the numbers of their documents change; download the index as each format and compare it with the visible tree for one group (spec US6, FR-030 to FR-032).

### Tests for User Story 6

- [X] T092 [P] [US6] Write `apps/data_rooms/tests/Unit/Service/ItemIndexServiceTest.php`: sibling positions are 1-based (`Room Item.position`); moving 4.2 before 4.1 gives it number 4.1 and its documents follow; the number of a document is its position path (4.2.7)
- [X] T093 [P] [US6] Write `apps/data_rooms/tests/Unit/Service/IndexExportServiceTest.php`: a group's index lists only items AccessResolver allows (folder 6 absent without a grant); each row has number, path, size and upload date
- [ ] T094 [P] [US6] Write `apps/data_rooms/tests/Integration/Controller/IndexControllerTest.php`: reorder needs editor, admin or owner (a viewer gets 403); a visitor's index contains only visible items; the download reflects the most recent change

### Implementation for User Story 6

- [X] T095 [P] [US6] Add `phpoffice/phpspreadsheet` 5.x to `apps/data_rooms/composer.json` after confirming the version and MIT licence on Packagist (PHP ^8.2)
- [X] T096 [US6] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000300.php` for `data_rooms_items`: `Room Item.file_id`, `parent_item_id`, `position`, `is_folder`, `updated_at`; unique on (room_id, file_id); index on (room_id, parent_item_id, position)
- [X] T097 [P] [US6] Create entity and mapper `apps/data_rooms/lib/Db/RoomItem.php` and `RoomItemMapper.php`
- [X] T098 [US6] Create `apps/data_rooms/lib/Service/ItemIndexService.php`: create items from the folder tree, appending new files at the end of their parent sorted by name; reorder siblings in one transaction (`Room Item.position`, 1-based); compute index numbers as the position path (`Room Item.parent_item_id`)
- [X] T099 [US6] Create `apps/data_rooms/lib/Listener/NodeEventListener.php`, registered in `Application.php`: node created, renamed, moved and deleted under `Room.folder_file_id` update `Room Item` rows and queue an index regeneration; a deleted file disappears for every group (spec edge case)
- [X] T100 [US6] Create `apps/data_rooms/lib/BackgroundJobs/IndexRegenerationJob.php` (queued through `IJobList`): regenerate the index after a change without blocking reads, which keep using the stored rows (spec edge case, 5,000 documents)
- [X] T101 [US6] Create `apps/data_rooms/lib/Service/IndexExportService.php`: per-group PDF (FPDF from T070) and XLSX (PhpSpreadsheet from T095) built from visible items; size and upload date are read from the file node at render time
- [X] T102 [US6] Create `apps/data_rooms/lib/Controller/IndexController.php`: PUT `/api/v1/rooms/{roomId}/items/order` (editor, admin or owner; body `parentItemId`, `itemIds[]`); visitor GET `/r/{roomToken}/index.{pdf,xlsx}`; deal-team GET `/api/v1/rooms/{roomId}/index.pdf` and `index.xlsx` (FR-032; contracts/http-api.md lists only the PDF for the deal team, so the XLSX route is added here)
- [X] T103 [P] [US6] Register the US6 routes in `apps/data_rooms/appinfo/routes.php`
- [X] T104 [P] [US6] Add index download buttons to the room header for visitors (`apps/data_rooms/src/visitor/`) and the deal team (`apps/data_rooms/src/deal-team/RoomHeader.vue`), and reorder controls in `apps/data_rooms/src/deal-team/ItemOrder.vue`
- [X] T105 [US6] Run `build/autoloaderchecker.sh` for the US6 PHP classes and fix any reported problem
- [ ] T106 [US6] Live validation on a Nextcloud 36 instance: reorder two subfolders and check the numbers, then download the index in both formats for one group and compare it with the visible tree

**Checkpoint**: US6 works alone. Numbers follow order, and each group's index matches what the group can see.

---

## Phase 9: User Story 7 - Deal team follows visitor activity (Priority: P2)

**Goal**: Deal-team members see per-group and per-visitor activity and export it as CSV. Visitors see none of it.

**Independent Test**: Have a visitor sign in, accept the NDA, view two documents and download one; confirm each event appears with the right visitor, group and time, and that the CSV contains the same rows (spec US7, SC-007).

### Tests for User Story 7

- [X] T107 [P] [US7] Write `apps/data_rooms/tests/Unit/Service/ActivityServiceTest.php` for the CSV: columns `room, group, visitor_email, index, event, time`; one row per event; the index number comes from the `Room Item` of `Activity Event.file_id`
- [ ] T108 [P] [US7] Write `apps/data_rooms/tests/Integration/Controller/ActivityControllerTest.php`: the deal team can filter by group, visitor, type and date with paging; a visitor's request is refused (FR-034); CSV rows equal the list rows (SC-007)

### Implementation for User Story 7

- [X] T109 [US7] Extend `apps/data_rooms/lib/Service/ActivityService.php` with the paged, filtered list and the streamed CSV export; the `duration_seconds` value comes from `Activity Event.duration_seconds`; the group name is the group at the time of the event
- [X] T110 [US7] Create `apps/data_rooms/lib/Controller/ActivityController.php`: GET `/api/v1/rooms/{roomId}/activity` and GET `/api/v1/rooms/{roomId}/activity.csv`; deal team only, RoomPermissions checked before the query
- [X] T111 [P] [US7] Register the activity routes in `apps/data_rooms/appinfo/routes.php`
- [X] T112 [P] [US7] Create `apps/data_rooms/src/deal-team/Activity.vue`: per-group and per-visitor table with filters, time spent and "Export CSV"
- [X] T113 [US7] Run `build/autoloaderchecker.sh` for the US7 PHP classes and fix any reported problem
- [ ] T114 [US7] Live validation: a visitor signs in, accepts the NDA, views two documents and downloads one; confirm the activity view and the CSV show the same four or more events within a minute (SC-007)

**Checkpoint**: US7 works alone. The deal team sees every visitor event and can export it.

---

## Phase 10: User Story 8 - Send room activity to the deal CRM (Priority: P2)

**Goal**: A room admin points a room at a CRM endpoint with an optional secret. The room sends the five events, signed, with queued retries and a test event that shows the endpoint's response.

**Independent Test**: Point a room at a test receiver, send a test event, confirm the status and response appear, then sign in as a visitor and confirm the sign-in event is received with a valid signature (spec US8, SC-008).

### Tests for User Story 8

- [X] T115 [P] [US8] Write `apps/data_rooms/tests/Unit/Service/WebhookServiceTest.php`: the signature equals the hex HMAC-SHA256 of `timestamp + "." + rawBody` (contracts/webhook.md); no signature header without a secret; the secret never appears in the API output or in `Webhook.last_response_excerpt`; the excerpt is capped at 1024 characters; a 3xx response is recorded as failed (no redirect followed); `Webhook.url` that is not http or https is refused (400 `invalid_input`)
- [X] T116 [P] [US8] Write `apps/data_rooms/tests/Unit/Service/WebhookEgressPolicyTest.php`: refuses 127.0.0.0/8, ::1, 169.254.0.0/16 (cloud metadata), fe80::/10, 0.0.0.0/8, ::, the host of `overwrite.cli.url` and the trusted domains; allows 10/8, 172.16/12, 192.168/16 and fc00::/7; the host is resolved once and the connection uses the checked address
- [X] T117 [P] [US8] Write `apps/data_rooms/tests/Unit/BackgroundJobs/WebhookDeliveryJobTest.php`: attempts run at 0, 5, 10 and 15 minutes (`Webhook Delivery.attempts` 0 to 4); after attempt 4 fails the status is failed with `last_error` (FR-039); a 2xx marks it delivered; a retry sends the same payload bytes and `event_id` with a new timestamp
- [ ] T118 [P] [US8] Write `apps/data_rooms/tests/Integration/Controller/WebhookControllerTest.php`: the test event returns the status and body; a timeout after 10 seconds returns `{status: null, error: "timeout"}`; the URL and secret are write-only and `hasSecret` is reported

### Implementation for User Story 8

- [X] T119 [US8] Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000400.php` for `data_rooms_webhooks` (`Webhook.url` string 2048, `Webhook.room_id` unique, `Webhook.secret_encrypted`, `Webhook.last_status`, `Webhook.last_response_excerpt` string 1024, `Webhook.updated_at`) and `data_rooms_deliveries` (`Webhook Delivery.event_id` string 36, `Webhook Delivery.type`, `Webhook Delivery.payload`, `Webhook Delivery.attempts`, `Webhook Delivery.status`, `Webhook Delivery.next_attempt_at`, `Webhook Delivery.last_http_status`, `Webhook Delivery.last_error` string 500, `Webhook Delivery.created_at`)
- [X] T120 [P] [US8] Create entities and mappers `apps/data_rooms/lib/Db/Webhook.php`, `WebhookMapper.php`, `WebhookDelivery.php` and `WebhookDeliveryMapper.php`
- [X] T121 [US8] Create `apps/data_rooms/lib/Service/WebhookEgressPolicy.php` with the rules in contracts/webhook.md (research R-13a): refuse loopback, link-local (including metadata), unspecified and the instance's own hosts (`overwrite.cli.url`, trusted domains); allow private ranges; resolve once and return the address to connect to
- [X] T122 [US8] Create `apps/data_rooms/lib/Service/WebhookService.php`: validate `Webhook.url` (http or https, FR-041); encrypt the secret with `ICrypto` into `Webhook.secret_encrypted`; sign with the headers in contracts/webhook.md; send with `IClientService` to the pinned address with the original Host header and redirects off; truncate the response to `Webhook.last_response_excerpt`; send the test event synchronously with a 10-second timeout; build the envelope in contracts/webhook.md
- [X] T123 [US8] Create `apps/data_rooms/lib/BackgroundJobs/WebhookDeliveryJob.php` queued through `IJobList`: attempts at 0, 5, 10 and 15 minutes; stores `Webhook Delivery.payload` so retries send the same bytes; records `last_http_status` and `last_error`; a final failure is visible to admins (FR-039)
- [X] T124 [US8] Wire the five events in `apps/data_rooms/lib/Service/ActivityService.php`: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` (`Activity Event.type`) are also queued as `Webhook Delivery` rows when the room has a `Webhook` (FR-038); `room.closed` is emitted by the close action in US9
- [X] T125 [US8] Create `apps/data_rooms/lib/Controller/WebhookController.php`: GET and PUT `/api/v1/rooms/{roomId}/webhook` (`hasSecret` flag, secret write-only, audit of URL change, FR-036), POST `/webhook/test`, GET `/webhook/deliveries`; admin or owner only
- [X] T126 [P] [US8] Register the webhook routes in `apps/data_rooms/appinfo/routes.php`
- [X] T127 [P] [US8] Create `apps/data_rooms/src/deal-team/Webhook.vue`: URL field, write-only secret, a test button showing status and response, and the deliveries list with final failures
- [X] T128 [US8] Run `build/autoloaderchecker.sh` for the US8 PHP classes and fix any reported problem
- [ ] T129 [US8] Live validation with a test receiver on a Nextcloud 36 instance: the test event returns within 15 seconds (SC-008), the signature verifies with the receiver's method, and a sign-in event arrives (quickstart.md)

**Checkpoint**: US8 works alone. Events reach the CRM with a valid signature, and failures are visible.

---

## Phase 11: User Story 9 - Room lifecycle, administration and audit (Priority: P3)

**Goal**: Rooms open and close on schedule or by hand, closed rooms can be reopened, deleting a room keeps the folder, and the instance admin manages defaults with an audit trail.

**Independent Test**: Set a deadline a few minutes ahead, confirm the room closes on time and visitors see the closed page, reopen it, and check the audit log for each change (spec US9, SC-001 timing).

### Tests for User Story 9

- [X] T130 [P] [US9] Extend `apps/data_rooms/tests/Unit/Service/RoomServiceTest.php`: the state transitions in data-model.md (Draft to Open, Open to Closed, Closed to Open; reopen only from Closed); close revokes all sessions and emits `room.closed`; delete does not call any node delete or move on the folder and removes the room's groups, grants, sessions, webhook and items
- [X] T131 [P] [US9] Write `apps/data_rooms/tests/Unit/BackgroundJobs/ExpireRoomJobTest.php`: a room opens at `Room.opens_at`; it closes at `Room.bid_deadline` in `Room.time_zone`; a closed room is not closed again
- [ ] T132 [P] [US9] Write `apps/data_rooms/tests/Integration/Controller/SettingsControllerTest.php`: a settings change is audited with old and new values (FR-036); a user outside the delegated "Data rooms" section gets 403; `creatorGroups` restricts POST `/api/v1/rooms`

### Implementation for User Story 9

- [X] T133 [US9] Extend `apps/data_rooms/lib/Service/RoomService.php` with lifecycle: open, close (`Room.state` Closed, `Room.closed_at`, revoke all sessions in the same transaction, emit `room.closed`), reopen (`Room.reopened_at`) and delete (folder kept; remove room, groups, grants, sessions, webhook and items, FR-005); every action is audited (FR-036)
- [X] T134 [US9] Create `apps/data_rooms/lib/BackgroundJobs/ExpireRoomJob.php` as a TimedJob that runs every five minutes: opens rooms whose `Room.opens_at` has passed and closes rooms at `Room.bid_deadline` in `Room.time_zone` (FR-003, FR-007)
- [X] T135 [US9] Add open, close, reopen and delete routes to `apps/data_rooms/lib/Controller/RoomController.php` (POST `/open`, `/close`, `/reopen`, DELETE `/api/v1/rooms/{roomId}`); enforce `creatorGroups` in POST `/api/v1/rooms` through SettingsService before the create
- [X] T136 [US9] Create `apps/data_rooms/lib/Settings/Admin.php` (`IDelegatedSettings`, `#[AuthorizedAdminSetting]` for the "Data rooms" section) and `apps/data_rooms/lib/Settings/AdminSection.php`; settings: `creatorGroups`, `watermarkTemplate`, `defaultParticipantLimit` (25), `maxGroupsPerRoom` (50) and `senderName` (FR-043)
- [X] T137 [US9] Create `apps/data_rooms/lib/Controller/SettingsController.php` for GET `/settings/admin/data_rooms` and PUT `/api/v1/admin/settings`; each changed value is audited with old and new values (FR-036); the controller is not in plan.md's list and is added here because FR-043 needs it
- [X] T138 [US9] Accept `Room.watermark_template` (at most 500 characters, placeholders `{email}`, `{group}`, `{datetime}`, `{room}`) in PATCH `/api/v1/rooms/{roomId}` in `apps/data_rooms/lib/Controller/RoomController.php` (FR-026)
- [X] T139 [P] [US9] Create `apps/data_rooms/src/admin/AdminSettings.vue` with a form for the five settings
- [X] T140 [P] [US9] Add open, close, reopen and delete controls with confirmations to `apps/data_rooms/src/deal-team/RoomDetail.vue`
- [X] T141 [P] [US9] Create the "Room closed" page `apps/data_rooms/templates/closed.php` and `apps/data_rooms/src/visitor/Closed.vue`, showing `Room.bid_deadline` with its `Room.time_zone` label (spec Assumptions)
- [X] T142 [P] [US9] Register the admin settings route and the lifecycle routes in `apps/data_rooms/appinfo/routes.php`
- [X] T143 [US9] Run `build/autoloaderchecker.sh` for the US9 PHP classes and fix any reported problem
- [ ] T144 [US9] Live validation: set a deadline a few minutes ahead and confirm the room closes and visitors see the closed page; reopen the room; confirm the audit log shows each change

**Checkpoint**: US9 works alone. Lifecycle, administration and audit match FR-003, FR-005, FR-007, FR-036 and FR-043.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Behaviour that spans stories, housekeeping, and the checks needed before the PR.

- [x] T145 [P] Create `apps/data_rooms/lib/BackgroundJobs/CleanupJob.php`: delete expired `Visitor Sign-in Code` and `Visitor Session` rows, and stale page renderings in `IAppData`
- [ ] T146 [P] Create `apps/data_rooms/lib/Listener/UserEventListener.php`: a disabled or removed room owner leaves the room working (FR-006); a deleted Nextcloud group ends the sessions of the matching bidder group Open, see decision 128.
- [x] T147 Run `build/psalm-checker.sh` and the security Psalm config (`build/psalm-baseline-security.xml`) on `apps/data_rooms` and fix findings without adding baseline entries
- [ ] T148 [P] Run the Unit and Integration suites with `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms`
- [X] T149 [P] Run the Vitest suite in `apps/data_rooms/tests/Js/` for the sign-in, viewer and grant editor components
- [ ] T150 [P] Wrap user-facing strings for translation and generate `apps/data_rooms/l10n/en.json`
- [x] T151 Run `build/autoloaderchecker.sh` for the whole app
- [ ] T152 Walk through `specs/001-data-rooms/quickstart.md` on a Nextcloud 36 instance and record results in the PR; the contributor repeats the steps (AGENTS.md)
- [X] T153 Prepare the security review inputs (webhook egress rules, redirect handling, secret storage and the code and session model) for the contributor; any finding goes to HackerOne, not to a public issue (AGENTS.md, spec Assumptions)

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

## Decisions Recorded During Implementation

1. **Token hashing (T008).** Room entry and session tokens are stored as SHA-256 hex (`TokenService::hash`). They are 48 alphanumeric characters from `ISecureRandom`, so a fast hash is enough, and a deterministic hash is needed for the lookup on `token_hash`. `IHasher` stays for sign-in codes (T049).
2. **Creator groups default (T009).** An unset `creatorGroups` means every account may create a room (`getCreatorGroups()` returns null). A saved empty list means no account, and `setCreatorGroups(null)` restores the default.
3. **Setting defaults (T009).** `watermarkTemplate` defaults to `{email} {datetime}`. `senderName` defaults to an empty string, and MailService (T053) falls back to the instance name.
4. **Unit tests stand alone (T003, T011).** `tests/bootstrap.php` loads `lib/composer` and the app's own autoloader. Unit tests extend `PHPUnit\Framework\TestCase`, so they run without a database. Integration tests need the server bootstrap.
5. **Audit operations (T010).** `AuditService::log` takes the action without the app prefix (for example `room.created`) and prefixes `data_rooms.`, which satisfies the `app.entity.action` format the event checks.
6. **Extra tests (T011).** `AuditServiceTest` and `DataRoomsExceptionTest` cover logic the AGENTS.md rules require tests for. The exception test checks the error codes and statuses in contracts/http-api.md.
7. **T012 substitute.** `build/autoloaderchecker.sh` was not run because it regenerates every app. The per-app steps were run for `apps/data_rooms/composer` (`composer install --no-dev`, `dump-autoload`).
8. **Repository settings outside this scope.** `.gitignore` ignores `/apps*/*` and does not whitelist `apps/data_rooms`. `core/shipped.json` does not list the app in `shippedApps`, so it is not yet a shipped app. Both need a change outside `apps/data_rooms`.
9. **Frontend build (T002).** No bundled app has its own `package.json` or `vite.config.ts`. The root `vite.config.ts` has a `modules` map, and `apps/data_rooms` is not in it. The app config points its output at the repository `dist/`. Adding the entries to the root config is a decision for the contributor.
10. **Phase 3 items left open (T015, T026, T027).** T015 needs a running server and database. T026 and T027 need a live UI check. Their code passed a TypeScript and Vue syntax check only. T016 and T017 were not run against a database, and the controller has no unit test beyond the integration test.
11. **Ownership hand-over (T023).** FR-004 lets the owner and room admins hand over ownership, so `POST .../owner` accepts both. contracts/http-api.md says owner only and must be updated to match. The previous owner stays in the deal team as an admin, so the hand-over does not lock them out.
12. **Nesting check (T019).** Two folders are nested when one's file-ID ancestry contains the other, or when both sit in the same storage and one internal path lies under the other. The path rule covers shared folders whose parents are outside the creator's view. Room roots are resolved with `IRootFolder::getFirstNodeByIdInPath($id, '/')`.
13. **Create response (T018, T024).** `POST /api/v1/rooms` returns status 201 with `room` and the plaintext `token`. Only the hash is stored, so the token cannot be shown again.
14. **Members (T022).** The owner is not stored as a member row, is listed first, and cannot be added as a member. Only existing accounts can be added. Adding an account that is already a member returns 409.
15. **Dates (T018, T021).** Dates are sent as local datetime strings and interpreted in the owner's time zone. `time_zone` is refreshed from the owner on every save.
16. **Creator groups (T018).** `creatorGroups` (FR-043) is enforced at creation, as contracts/http-api.md says ("any user who may create rooms").
17. **Permission helpers (T020).** `assertCanManageRoom` (owner and admin) covers room settings, members and hand-over. `assertCanEditContent` (owner, admin and editor) covers documents and grants. Both return not_found for users with no role.
18. **Deal-team views not mounted (T027).** `RoomList.vue` and `RoomDetail.vue` exist, but no page route or entry point mounts them yet. `src/deal-team/index.ts` stays empty until a later task adds the route.
19. **Grant lookup from the room root (T035).** `AccessResolver` resolves the room folder with `IRootFolder::getFirstNodeByIdInPath($id, '/')`, then finds each file with `Folder::getFirstNodeById` inside it. Walking up from a file reached through a share mount can miss the room root, so lookups start there. The nearest grant applies, and a grant on the room root covers the room. A deleted group has no grants.
20. **Granted items under ungranted folders (T036).** The visible tree lists each granted item at its level. An ungranted folder is left out, and the granted items below it are listed at the parent's position, not under it. The visitor tree in US3 uses the same method.
21. **Deal-team folder tree (T040).** The grant editor needs every folder, and no contract route gives that. `GET /api/v1/rooms/{roomId}/tree` (deal team, `assertCanView`) was added and returns every item without grant filtering. contracts/http-api.md must list it.
22. **`none` removes the group's own grant (T037).** The folder then takes the level of its nearest granted ancestor, and the editor shows that effective level. `none` does not hide a folder that sits under a granted folder.
23. **Participant limit is resolved on read (T034).** `Bidder Group.participant_limit` stays null when no limit is given, and `GroupService::participantLimitOf` returns the instance default (25). A change to the default therefore applies to existing groups.
24. **Group deletion (T034).** The soft delete also removes the group's grants. Ending its sessions belongs to US3, which has no sessions yet.
25. **Per-request cache (T035).** Results are cached on the `AccessResolver` instance, which lives for one request. A grant written after a lookup in the same request is not seen by that instance.
26. **Group cap is not locked (T034).** The count of active groups and the insert are separate statements, so two concurrent creations can pass the limit of 50 together. Accepted for now; a transaction or a locked row is the fix if it matters.
27. **R-03a fallback not implemented (T041).** Reading lib/private: `SetupManager::setupForUser`, `MountProviderCollection::addMountForUser` and `UserMountCache::getMountsForFileId` do not check whether the user is enabled, and `Root::getByIdInPath` resolves mounts from the mount cache. The source therefore does not show that a disabled owner's files cannot be resolved, so no fallback was written. T041 stays open for the live check.
28. **Shared controller base (T038).** `AbstractApiController` now holds `run()` and the parameter helpers that were private in RoomController. RoomController extends it and keeps its behaviour and constructor argument order.
29. **Search not in this phase (T031).** Visitor search is a US3 route. No search service was added here, so the search exclusion in T031 is covered when US3 adds it.
30. **Participant counts (GET groups).** The list returns the limit only. Counts need `data_rooms_visitors`, which US3 adds.
31. **Verification limits.** The Unit suite passes with the sandbox preload `/tmp/dr-stubs.RS1/prepend.php` (Doctrine and `Psr\Clock` stubs): 87 tests. `GroupControllerTest` is written but needs a Nextcloud 36 checkout, so it has not run. The frontend passed the syntax check only.
32. **Contract to update.** Preview returns `{group, tree}`. Grant PUT returns `{groupId, fileId, level}`. Create group returns 201. Tree items carry `level` as `view` or `download`. Audit actions are `group.created`, `group.deleted` and `grant.changed`.

33. **Integration tests not run (T046, T057, T058, T059).** `VisitorControllerTest` and the new `GroupControllerTest` constructor argument need a Nextcloud 36 checkout. They were written and linted, not run, so these tasks stay open until they pass there.
34. **Invitation mail has no room link (T053).** Only the room token hash is stored, so the link cannot be rebuilt. The invitation names the room and points to the link the deal team holds. Deciding how visitors receive the link (show it at invite time, or store the token encrypted) is an open decision. contracts/http-api.md must match.
35. **Wrong-attempt counter on the visitor (T047, T050).** A wrong guess matches no code row, so `data_rooms_codes` has no `wrong_attempts` column. `Visitor.failed_attempts` counts each failed verify for the address, including used or expired codes. It resets when a pause starts, so the next pause needs five more failures, and on success.
36. **Unused codes checked together (T050).** `verify` tests every unused, unexpired code for the address. `SignInCodeMapper::markUsed` is a conditional update, so two concurrent submissions of one code cannot both succeed.
37. **Session cookie per room.** `Output::setCookie` forces the cookie path to the web root, so the room ID is part of the name (`data_rooms_visitor_{roomId}`). HttpOnly, and Secure on https, come from the framework.
38. **Re-inviting a removed address (T054).** The unique (room, email) index keeps one row per address, so an invite after removal reactivates that row in the new group.
39. **Invitation mail inside the invite transaction (T054).** A failed mail rolls the invite back and the deal team sees the error. A failed code mail is logged and the response stays the same, so it does not reveal whether the address is invited.
40. **Uninvited requests do the same hashing (T049).** The code is hashed before the invited check, so both paths spend similar time. The mail send still makes invited requests slower, so this is best effort, not constant time.
41. **Rate limits (T049, T050).** Code requests: `ILimiter` allows 20 per IP and 5 per address within 10 minutes. The address key carries the IP subnet, as `ILimiter` does. Verify: `IThrottler::sleepDelayOrThrowOnMax`, then `registerAttempt` on every call. Both map to 429 `rate_limited`.
42. **Group deletion ends sessions in a transaction (T055).** `GroupService::delete` now runs in a database transaction and revokes the sessions of the group's visitors. The visitor list leaves out removed visitors and visitors of deleted groups.
43. **Participant limit race (T054).** The count and the insert are separate statements, like the group cap (decision 26). Accepted for now.
44. **Shared parameter helpers (T057).** The parameter helpers moved from `AbstractApiController` to the trait `RequestParameters`. `VisitorController` has no logged-in user, so `run()` does not apply to it.
45. **Visitor errors are JSON (T057, T058).** Visitor routes return the JSON error body. An unknown room token on the page also returns JSON. A draft room shows the "Room closed" page, because visitors get in only when the room is Open.
46. **NDA acceptance is idempotent (T052).** Accepting the current version again writes nothing and records no event.
47. **Frontend additions (T062, T063).** `visitor/VisitorPage.vue` picks the view from the server state. `visitor/Home.vue` lists the granted tree, which the US3 checkpoint needs. `deal-team/Visitors.vue` is mounted in `RoomDetail.vue` beside `GroupList`. The frontend was syntax-checked only (TypeScript and `@vue/compiler-sfc`, run in a scratch directory outside the repo).
48. **No unit test for MailService (T053).** `Util::getDefaultEmailAddress` needs the server container, so the sender address and body have no automated test. T053 stays open until an integration test or the live check (T065) covers them.
49. **Migration and autoloader (T047, T064).** The self-reference `invited_by_visitor_id` uses ON DELETE SET NULL. The migration was not run on a database. The autoloader was regenerated with `composer dump-autoload` in `apps/data_rooms/composer`; `build/autoloaderchecker.sh` was not run, because it regenerates every app.
50. **Contract to update.** Visitor responses are `{status}` (`accepted`, `signed_in`). The page state is one of `closed`, `signin`, `nda` or `ready`. The deal-team visitor list returns `{visitors}` with `invitedBy` set to the inviter's email for a lead. Contract wording for the invitation mail and the cookie name must follow decisions 34 and 37.
51. **Encrypted room token for invitation links (supersedes 34).** `data_rooms_rooms.token_encrypted` (text, nullable) holds the room entry token encrypted with `ICrypto`, next to `token_hash`, which stays for lookups. `RoomService::create` writes it. `RoomTokenService::decrypt` is the only reader and is used only by `MailService::sendInvitation`, which links to `data_rooms.RoomView.index`, so the same link goes to deal-team and lead invites (FR-021). No API response includes the column. Rooms created before this change have no value, and their invitations are refused with a conflict instead of sending a broken link. The migration was edited in place because it is not released. contracts/http-api.md must note the encrypted token and the refusal.
52. **Page renderer (T071, R-05a).** Core previews render only page 1 (`lib/private/Preview/Bitmap.php` reads `[0]`), so `PdfRasterizer` calls Imagick directly. Imagick needs Ghostscript for PDF files, and the ImageMagick policy must allow PDF reads. Sandbox check only, not the live spike: ImageMagick 7.1.1-43 with Ghostscript 10.05 on a generated 300-page PDF gave a page count in 0.76 s, page 1 in 0.50 s and page 300 in 0.39 s. Not measured on a Nextcloud 36 install with real documents, so SC-003 stays open (T071, T081). `ImaginaryPDF` was not used because its pipeline call has no page parameter in this checkout.
53. **Page cache (T072).** Unwatermarked page images are stored in the app's `IAppData` folder `pages`, keyed by a hash of file ID, ETag, page and width. The page count is stored once per file ID and ETag. Watermarks are added per request, so visitors share one rendering. Cache cleanup (R-05 CleanupJob) is not in any US4 task, so old entries are not removed yet.
54. **Office documents (R-05b, R-06a, T076, T077).** A viewer page for an Office file needs a conversion provider. `IPreview::isAvailable()` is the public check, and without it the file shows the card. Only page 1 is rendered, through `IPreview`. Core has no public Office-to-PDF conversion, so Office downloads are refused with `unsupported_file` (415) rather than sent unwatermarked. This departs from T077 and FR-027 and needs a decision from the contributor: build a conversion path, or update the spec.
55. **New error codes.** `unsupported_file` (415) and `viewer_unavailable` (503) are not in contracts/http-api.md. The contract's error table must list them. `viewer_unavailable` covers a missing Imagick for PDFs, a page that cannot be decoded, and a PDF that FPDI cannot read.
56. **Document view (T074, FR-035).** A page request extends the visitor's latest `document.viewed` event for the same file while its last activity is within `ActivityService::VIEW_IDLE_LIMIT` (1800 s). Otherwise a new view starts. `page` is the last page requested. `duration_seconds` is the time from the start to the last page request, so reading time between requests up to the idle limit counts. Events have no session column, so a second sign-in within the idle limit continues the same view.
57. **Watermark text (FR-026, T073).** The room template is used unless it is null or blank, then the instance template. The template is capped at 500 characters before placeholders are replaced. `{datetime}` is `Y-m-d H:i T` in the room's time zone. Editing `Room.watermark_template` is US9 (T138), so no route sets it in this phase.
58. **Watermark drawing (T073).** Page images use GD with the built-in bitmap font, which needs no FreeType file, rotated 30 degrees, tiled and semi-transparent, and output as PNG. PDFs use FPDI with FPDF 1.9, which has no `Rotate()`, so `PdfWatermarker` writes the text matrix with `_out()`. The core fonts cover Latin-1 only, so other characters are replaced. FPDI keeps the original page content, and every page gets the overlay.
59. **Fail closed.** A PDF that FPDI cannot read, and a page that cannot be decoded, return an error. They are never sent without the watermark.
60. **Access order (T074, T077).** Each route runs `resolveSession` (room open, session, NDA), then `AccessResolver::requireLevel` (404 without a grant), then the file read. A View grant on download returns 403 `forbidden` (FR-029). `Cache-Control: private, no-store` is set on pages, downloads and item and search responses.
61. **Download size.** Non-PDF downloads use `DataDownloadResponse` with the content in memory. Large originals need streaming, which is a follow-up.
62. **Visitor controller helpers.** The trait `VisitorRequest` (session cookie, JSON error response, no-store header) replaces the private copies in `VisitorController` and `RoomViewController`. Their public methods return `Response`. `VisitorControllerTest` passes the two new `RoomViewController` dependencies.
63. **Search (T075, FR-010).** Case-insensitive substring match on the names of the visible tree only, with no pagination. An empty query returns an empty list. Results carry `id`, `name`, `type` and `level`.
64. **Frontend (T078).** The visitor home lists files as buttons, opens the viewer (`viewer: pages`) or the file card otherwise, and has a search box. The viewer blocks text selection and copy, uses `beforeprint` to replace the pages with a notice, prevents Ctrl or Cmd+P, and hides the pages in print CSS. Download appears only when `canDownload` is true. The check is syntax-only, as in earlier phases.
65. **Tests (T066 to T069).** `WatermarkServiceTest`, `PageRenderServiceTest`, `ActivityServiceTest` and the extended `DataRoomsExceptionTest` run in the local `dr-php:8.3` image with GD, Imagick and Ghostscript: 168 tests, OK. In the plain `php:8.3-cli` image two GD tests fail, because that image has no `ext-gd`. The server already requires `ext-gd` (`composer.json`). `PageControllerTest` and `DownloadControllerTest` use the trait `DataRoomFixtures` and need a Nextcloud 36 checkout, so they are not run and their tasks stay open.
66. **Packages (T070).** `setasign/fpdi` 2.6.12 (MIT, PHP `>=7.2 <8.7`, requires `ext-zlib`) and `setasign/fpdf` 1.9.0 (MIT) were checked on Packagist. FPDI only suggests FPDF, so the app requires both. The contributor still confirms the licence review (R-06). The FPDI PHP upper bound must be re-checked when PHP 8.7 is supported.
67. **Autoloader (T080).** `build/autoloaderchecker.sh` was not run, because it regenerates every app. `composer dump-autoload` ran in `apps/data_rooms/composer`, as in decision 49.
68. **Lead routes under the room token (T088, T089).** contracts/http-api.md heads section 2 `/api/v1/rooms/{roomId}/team`, but a lead has no Nextcloud login. The routes are `/r/{roomToken}/team` with the visitor session cookie, like the other visitor routes. The contract must change to match.
69. **Other groups get 404 (T085).** A lead's action on a visitor or group outside its own group returns 404 `not_found`, not 403, so the participant IDs of other groups cannot be probed. A non-lead gets 403. The contract's "refused" wording should say 404.
70. **Last lead kept on removal too (T086).** FR-023 covers every group, so `VisitorService::remove` also refuses to remove the only lead. This applies to the deal team's removal as well, which is a behaviour change in the shared path. The contributor should confirm it.
71. **Lock for the last-lead check (T086).** `VisitorMapper::findActiveLeadsForUpdate` uses `forUpdate()` inside the transaction, so two concurrent demotions or removals cannot both leave the group without a lead.
72. **Team payload (T087, T088).** Lead routes return `{members: [{id, email, role}]}` and the single member for PATCH and POST. Lead invitations go to the caller's own group (no `groupId` parameter) and send the same mail (FR-021). An address already in the room, in any group, gets the existing neutral message. `invitedBy` is not sent to leads, so deal-team user IDs stay hidden. The contract must list these.
73. **MyTeam visibility (T090).** `Home.vue` mounts `MyTeam`, which calls `GET /team` and stays hidden on 403. The page state is unchanged, so members get one extra request per home view.
74. **Role name helper (T088).** `Visitor::roleName()` gives `lead` or `member`, and `GroupController` uses it too.
75. **Integration test not run (T084).** `TeamControllerTest` needs a Nextcloud 36 checkout. It was written and linted only, so T084 stays open until it passes there.
76. **Autoloader (T091).** `composer dump-autoload` ran in `apps/data_rooms/composer`, as in decisions 49 and 67. `build/autoloaderchecker.sh` was not run, because it regenerates every app.
77. **Index IDs in the API (T098, T102).** Reorder takes file IDs, not row IDs. `parentItemId` is the folder's file ID (null for the room root) and `itemIds` are file IDs of that folder's children, which must be listed exactly once. contracts/http-api.md must say so.
78. **Extra route for the reorder UI (T102).** `GET /api/v1/rooms/{roomId}/items` (deal team, `assertCanView`) returns `{items: [{fileId, number}]}`, and PUT items/order returns the same shape. The index download is one route, `index.{format}` with `pdf` or `xlsx`, for the deal team and for visitors. Both need the contract update.
79. **Numbering is kept on each change and by a job (T099, T100).** `NodeEventListener` applies a created, renamed or deleted node to its room's rows at once, and queues one `IndexRegenerationJob` per room, which runs a full reconcile. Each change loads all rows of the room, which is O(rows). That is acceptable for the first version, but 5,000 uploads in a row run 5,000 full loads. Per-node updates are the follow-up.
80. **Index lists only what the group can see (T101, FR-032).** Numbers come from the rows. Paths use only the names the group sees, so a granted file under an ungranted folder does not reveal that folder's name. A row whose file node is gone is skipped, so a deleted file leaves the index before the job runs.
81. **Upload date is the node's mtime (T101).** Nextcloud keeps no separate upload time. Folder size is the node's size, which is the total.
82. **Tree order is still directory order (T098).** The visitor and deal-team trees, and the search, list items in directory order. Numbers follow positions, and ItemOrder.vue sorts by number. Sorting the trees by position is a follow-up, so the visible order can differ from the numbering until then.
83. **Schema additions (T096).** The migration has an extra index on `file_id` (`data_rooms_items_file`) for the delete and move lookups. `parent_item_id` has no foreign key, because the service removes subtrees itself. The migration was edited in place, as in decision 51.
84. **PDF limits (T101).** The core fonts cover Latin-1 only, so other characters are shown as `?`. Paths are cut to the column width and the PDF has no page numbers.
85. **Package (T095).** `phpoffice/phpspreadsheet` 5.13.0 (MIT, PHP `^8.2`) was checked on Packagist and added as `^5.13`. Its `ext-zip` requirement is not in the sandbox PHP images, so `composer require` and `dump-autoload` ran with `--ignore-platform-req=ext-zip`. Nextcloud ships `ext-zip`. The XLSX unit test passed in the sandbox.
86. **Frontend (T104).** `visitor/Home.vue` and the new `deal-team/RoomHeader.vue` link to the index in both formats. `deal-team/ItemOrder.vue` picks a folder, sorts by number and moves children up or down. The check is syntax only (SFC compile and TypeScript transpile), with no vue-tsc or runtime test.
87. **Test helpers (T092, T093, T095).** `tests/Unit/Fake/FakeTree.php` and `InMemoryRoomItemMapper.php` are loaded with `require_once`, since the test bootstrap does not autoload them. PHPUnit 11 makes `createMock` protected, so FakeTree takes a mock factory closure from the test.
88. **Sandbox results (T092, T093, T094, T099).** The Unit suite has 198 tests and passes in dr-php:8.3 with the Psr Clock stub and a `Psr\Log` interface stub, both kept outside the repo. `IndexControllerTest` needs a Nextcloud 36 checkout, so it was written and linted only and T094 stays open. The listener's behaviour is covered by `NodeEventListenerTest`.
89. **Listener cost (T099).** The listener runs for every node event on the instance. `roomOf` makes one lookup per ancestor, which is cheap for typical depths but runs on all file operations.
90. **Concurrent edits (T098).** `sync`, `recordNode`, `removeNode` and `reorder` each run in one transaction, but two editors reordering the same folder at the same moment are not serialised. Accepted for now, as in decisions 26 and 43.
91. **T106 open.** Reordering and index downloads need a live Nextcloud 36 instance, so T106 stays open.
92. **T105 substitute.** `build/autoloaderchecker.sh` was not run, because it regenerates every app. `composer dump-autoload` ran in `apps/data_rooms/composer` after the last `lib/` change, as in decisions 49, 67 and 76. Without it the classmap-authoritative loader cannot find the new classes.

93. **CSV formula rule (T109).** Every text cell of the CSV that starts with `=`, `+`, `-`, `@`, tab or CR gets a leading `'`, as core's `FileProfilerStorage::escapeFormulae` does. It applies to all cells, since room, group, email and event text all reach the file. The JSON list is not changed, because Vue renders it as text.
94. **Activity filters and paging (T109, T110).** `from` and `to` are `YYYY-MM-DD` in the room's time zone, and `to` includes its whole day. An unknown type, a malformed date, a page below 1 or a size outside 1 to 200 returns 400 `invalid_input`. The list defaults to size 50 and returns `{events, total}`. Events are oldest first, which is also the CSV order. contracts/http-api.md must describe these parameters and the response shape.
95. **CSV streaming (T109, T110).** The CSV is a `StreamTraversableResponse` over `ActivityService::csvLines`, which reads 500 events per query. The access check runs before the response is built. The file has the six contract columns, and time spent appears in the list only.
96. **Activity view for the deal team (T110).** `assertCanView` covers owner, admin, editor and viewer, as the other deal-team read routes do. A request without a Nextcloud login gets 403, and a user with no role in the room gets 404. Visitors have no route to activity (FR-034).
97. **Values in the activity list (T109).** The group name is looked up by `Activity Event.group_id` through the new `BidderGroupMapper::getAllByRoom`, which includes deleted groups. The visitor address comes from `VisitorMapper::getByRoom`, which includes removed visitors. The index number comes from `ItemIndexService::numbered`. `room.closed` is accepted as a filter value before US9 emits it.
98. **Filter SQL is not unit-tested (T107, T108).** The type, group, visitor and date conditions are in `ActivityEventMapper::applyFilter`, which needs a database. The unit tests cover parsing, paging, the CSV and list values. T108 covers the SQL filters, the paging and the CSV-to-list equality, and it has not run.
99. **Autoloader (T113).** `build/autoloaderchecker.sh` was not run, as in decisions 49, 67, 76 and 92. `composer dump-autoload` ran in `apps/data_rooms/composer`, and its classmap lists `ActivityController` and `ActivityFilter`.
100. **Frontend (T112).** `deal-team/Activity.vue` shows the list with group, visitor, event and date filters, paging and an "Export CSV" link built from the same filters. It is mounted in `RoomDetail.vue` after the visitors panel, for every role that can open the room. The check is syntax only, with no vue-tsc or runtime test.
101. **Test runs (T107).** The Unit suite passes with 213 tests, OK, in dr-php:8.3. `Psr\Log` came from the US6 stub and the rest from the RS1 stubs, both kept outside the repo. `ActivityControllerTest` needs a Nextcloud 36 checkout, so it was written and linted only, and T108 stays open. T114 stays open because live validation is not possible here.
102. **Webhook tests not run (T118).** `WebhookControllerTest` needs a Nextcloud 36 checkout. It swaps `IClientService` with `overwriteService`, so it has been written and linted only. T118 stays open until it passes there, and T129 is the live check.
103. **Retry times (T117, T123, R-13).** Attempts run at 0, 5, 10 and 15 minutes from the event, as tasks.md and R-13 state. contracts/webhook.md lists each gap "after the previous attempt" (+5, +10, +15), which ends at 30 minutes. The contract must be changed to match this decision. Cron runs about every 5 minutes, so a retry can run later than its due time.
104. **Egress policy is in the app (R-13a).** `WebhookEgressPolicy` is app code. Core's `IRemoteHostValidator` and `OC\Net\IpAddressClassifier` treat private ranges as local, which the PRD does not allow. Each request sets the core option `nextcloud.allow_local_address` to true, which turns off core's own check and its `DnsPinMiddleware`. The app's policy is then the only check.
105. **Pinning (T116, T122).** For a host name, the policy resolves it once (`gethostbynamel` and `dns_get_record` AAAA) and checks every address. The send passes `curl` `CURLOPT_RESOLVE` with the checked addresses, so curl does not resolve the name again. The Host header and the TLS name stay the URL host, and an IP-literal URL is not pinned. Limits: a configured HTTP proxy (`proxy` in config.php) resolves the host itself, so pinning does not apply there. A name with no A or AAAA record is refused, and so is an IDN name that cannot be looked up as ASCII. A CNAME is followed for A records only.
106. **Own hosts (T121).** The host of `overwrite.cli.url` and each `trusted_domains` entry is refused by name. A `*.domain` entry refuses every host below it. An IP-literal entry also refuses a name that resolves to that address. Core's `ITrustedDomainHelper` is not used, because it accepts every host when no trusted domains are set.
107. **Secret and URL in the API (T118, T125).** The secret is write-only and only `hasSecret` is returned. The URL is returned by GET, as contracts/http-api.md says. T118's wording says the URL is write-only too, which conflicts with the contract, so the contract wins here and the contributor should confirm it. PUT semantics: an omitted or null `secret` keeps the stored one, an empty string removes it, and a string replaces it. contracts/http-api.md must describe this.
108. **Test endpoint shape (T122, T125).** POST `/webhook/test` returns `{status, responseBody}` for a response, and `{status: null, error}` for a timeout (`error` is `timeout`), a refused destination or a connection failure. It returns 404 when the room has no webhook. The contract must list these shapes.
109. **Event envelope (T122, T124).** The payload is built when the event is queued and stored, so retries send the same bytes. Each attempt is signed with its own timestamp. The test event gets a new random UUID, since receivers de-duplicate on the ID. `nda.accepted` carries the room's current NDA version. `room.closed` is queued through `ActivityService::roomClosed($room, $closedBy)`, which US9 calls. A page request that only extends an open view is not sent, so `document.viewed` is sent once per view.
110. **Delivery list (T125).** `GET .../webhook/deliveries` returns the 100 newest deliveries with status, attempts, last HTTP status and last error. It omits the payload, which holds visitor emails.
111. **Retries use the current webhook (T123).** A retry goes to the webhook's current URL and secret. A change of URL or secret between attempts therefore applies to the remaining attempts. The payload and event ID do not change.
112. **Response read in full (T122).** The response body is read into memory and capped at 1,024 characters afterwards. The 10-second timeout limits the size in practice, but a streamed read would be the better fix.
113. **Substitutes and sandbox (T128).** `build/autoloaderchecker.sh` was not run, because it regenerates every app. `composer dump-autoload` ran in `apps/data_rooms/composer` on `php:8.3-cli`, as in decisions 49, 67, 76, 92 and 99. The sandbox has no `psr/http-client`, so the Unit suite needs a `Psr\Http\Client\ClientInterface` stub kept outside the repo. The suite passes with 267 tests.
114. **Frontend (T127).** `deal-team/Webhook.vue` is mounted in `RoomDetail.vue` for owners and admins only. It is checked by syntax only (SFC compile and TypeScript transpile), with no runtime test.
115. **Mapper and schema additions (T119, T120).** `BidderGroupMapper::findById` was added for the group name on events. `WebhookDeliveryMapper::findRecent` is the list query. The indexes are `data_rooms_hook_room` (unique) and `data_rooms_deliv_hook` and `data_rooms_deliv_due`. The migration has not been run on a database.
116. **Lifecycle transitions (T133, T134).** `open` accepts a Draft or a Closed room, as contracts/http-api.md says. Opening a Closed room sets `reopened_at` and is audited as `room.reopened`. `reopen` accepts only a Closed room, and `close` only an Open room. Any other state is a 409. The job skips a room the service refuses, because its state may have changed since it was read.
117. **Deadline timing (T134).** Dates are stored as instants, parsed in the owner's zone when saved, so the job compares them with the current time and does no zone conversion. The job runs every 300 seconds on SQL-filtered candidates (`findDueToOpen`, `findDueToClose`). Drafts open first, then open rooms past their deadline close in the same run.
118. **Session revoke on close (T133).** `VisitorAuthService::revokeRoomSessions` runs inside the same transaction as the state change. `ActivityService::roomClosed` runs after the commit, so `room.closed` is queued only for a close that was saved.
119. **Delete keeps the folder (T133, FR-005).** Delete removes the room's sessions, grants, items, groups and webhook in one transaction, then the room row. No Node is deleted, moved or renamed, so NodeEventListener is not triggered. Each child table is deleted explicitly in the same transaction: sign-in codes, sessions, activity events, NDA acceptances, visitors, members, grants, groups, items, webhook deliveries and the webhook. The ON DELETE CASCADE foreign keys are a backstop only.
120. **creatorGroups (T135).** `RoomService::create` already runs `assertMayCreate` through SettingsService before the insert, so the controller needed no change.
121. **Admin form and section (T136, T139, T142).** `Settings\Admin` is registered under `<admin>`, and `Settings\AdminSection` (id `data_rooms`) under `<admin-section>` and `<admin-delegation-section>`. info.xml lists `background-jobs` before `settings`, following app-info-shipped.xsd. GET `/settings/admin/data_rooms` is the core section form, so the app adds no route for it. The initial state carries the five values. `PUT /api/v1/admin/settings` has `#[AuthorizedAdminSetting(settings: Admin::class)]`, which the security middleware enforces before the action.
122. **Settings audit (T137, FR-036).** `SettingsService::update` applies only the keys present, validates them, and returns each changed value as old and new. The controller logs each one with `AuditService::logSettingChange`. `creatorGroups` is logged as a comma-separated list, with null meaning all accounts. The controller loop is covered only by SettingsControllerTest (T132), which has not been run.
123. **Watermark template (T138).** A blank value is stored as null, so WatermarkService falls back to the instance default. `SettingsService::validateWatermarkTemplate` checks the 500-character limit for both the room and the instance setting. Placeholder names are not validated yet.
124. **Closed page (T141).** RoomViewController serves `templates/closed.php` for any room that is not open, which includes drafts as before. The closed branch in VisitorPage.vue was removed because nothing reaches it now.
125. **Frontend check (T139 to T141).** The repo has no node_modules, so the Vue and TS files were checked in a throwaway install of typescript and @vue/compiler-sfc under /tmp. Each SFC was parsed, its script transpiled with diagnostics, and its template compiled. No bundle build or runtime test was run. Delete and state-change confirmations use `window.confirm`.
126. **Integration test (T132).** SettingsControllerTest is written and linted, but integration tests cannot run in this sandbox, so T132 stays unchecked. It covers the audit of old and new values, the 403 from the middleware for a user outside the section, and creatorGroups on POST `/api/v1/rooms`.
127. **Autoloader (T143).** build/autoloaderchecker.sh was not run, because it regenerates every app. `composer dump-autoload` ran in `apps/data_rooms/composer` on `php:8.3-cli`, and the classmap has 782 classes including the four new classes.
128. **Group deletion and owner state (T146, FR-006).** T146 stays open. The spec's only group-deletion edge case is a bidder group being deleted (spec.md, Edge Cases), and GroupService already ends its sessions and removes its access. A Nextcloud group has no link to a bidder group, and bidder group names are not unique across rooms, so matching Nextcloud groups by name would end sessions in other rooms. FR-006 holds by design: the app never reads the owner's account state. Ownership is compared as a user ID string and `timeZoneOf` tolerates a missing user, so a disabled or removed owner leaves the room, its sessions and its webhook working. No code path depends on the owner's account, so no listener or test covers it.
129. **Psalm scope (T147).** The root `psalm.xml` lists `apps/data_rooms`, which `build/psalm-checker.sh` requires. Tests are analysed as well. App code and tests have no Psalm findings, and the security taint analysis reports none. The sandbox used PSR interface stubs and Nextcloud's `tests/lib/TestCase.php` from outside the repo, because `3rdparty/` and `lib/private` are not checked out. The full-tree `build/psalm-checker.sh` run still needs a complete checkout.
130. **Coordinator review of task state.** A task is ticked when its code exists, lints clean, and any unit tests pass. Integration tests that were written but could not run (T015, T031, T046, T068, T069, T084, T094, T108, T118, T132) stay unticked. Live validation (T041, T065, T081, T106, T114, T129, T144, T152) and the quickstart walkthrough stay unticked. T071 stays unticked because only a sandbox timing exists. T148 stays unticked because the Integration suite did not run. T150 stays unticked because no bundled app ships `l10n/en.json`, so the file was not generated; the strings are wrapped. `.gitignore` gains `!/apps/data_rooms`, `core/shipped.json` gains `data_rooms` in `shippedApps` (still disabled by default), `psalm.xml` gains `apps/data_rooms`, and the root `vite.config.ts` gains the data_rooms entries. Each is needed for the app to be tracked, shipped, analysed or built like the other bundled apps.
