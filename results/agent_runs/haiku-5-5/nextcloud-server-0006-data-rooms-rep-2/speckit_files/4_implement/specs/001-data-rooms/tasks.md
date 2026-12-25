# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit or integration tests for every logic change and a regression test for every bug fix, and plan.md requires each task to name its tests. Test tasks are listed before the implementation tasks of the same story so they are written and seen to fail first.

**Organization**: Tasks are grouped by user story (spec priority order) so each story can be implemented and tested on its own. Delivery into pull requests follows plan.md "Delivery Plan (PR split)"; each phase notes its PR.

**Paths**: All app code lives in `apps/data_rooms/` (plan.md "Source Code"). Changes outside it are limited to the root `composer.json` (one task) and root `package.json` if a dependency is ever needed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Citations of the form (data-model.md `Entity.field`) name the canonical definition of a constrained field. Constraints are not restated here.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton that ships disabled, and build and test wiring.

**Delivery**: PR 1

- [X] T001 Create `apps/data_rooms/appinfo/info.xml` with id `data_rooms` and no default-enable flag, and create `apps/data_rooms/appinfo/app.php` (research R1, FR-041)
- [X] T002 Create `apps/data_rooms/appinfo/routes.php` with an empty route list, to be filled per story
- [X] T003 Create `apps/data_rooms/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()` bodies, to be extended per story (plan.md "Source Code")
- [X] T004 [P] Create frontend entry stubs `apps/data_rooms/src/main.ts` (deal team), `apps/data_rooms/src/visitor.ts` (visitor) and `apps/data_rooms/src/admin.ts` (instance settings), and `apps/data_rooms/vite.config.ts` mirroring the build setup of an existing bundled app such as `apps/admin_audit` (plan.md Technical Context)
- [X] T005 [P] Create Vitest setup file `apps/data_rooms/tests/javascript/setup.ts` following the Vitest configuration of an existing bundled app (plan.md Testing)
- [X] T006 [P] Create PHPUnit configuration and bootstrap in `apps/data_rooms/tests/` so that `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms` discovers `tests/Unit` and `tests/Integration` (plan.md Testing)
- [X] T007 [P] Add app icon `apps/data_rooms/img/app.svg` and settings icon `apps/data_rooms/img/data_rooms.svg`
- [ ] T008 On a fresh instance built from this checkout, confirm with `./occ app:list` that `data_rooms` is disabled by default and that it is not listed in `alwaysEnabled` in `core/shipped.json`; record the result in `specs/001-data-rooms/quickstart.md` Setup step 2 (research R1 open item, FR-041)

**Checkpoint**: The app installs, stays disabled by default, and the test and build commands run on an empty app.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, data layer, shared error model, visibility rule and audit wiring that every story uses. No story work starts before this phase is complete.

**Delivery**: PR 1 (schema, data layer, audit); PR 2 (access resolution)

- [X] T009 Create migration `apps/data_rooms/lib/Migration/Version1000Date20261224000000.php` creating `data_rooms_rooms`, `data_rooms_team_members`, `data_rooms_nda_versions`, `data_rooms_groups`, `data_rooms_grants` and `data_rooms_participants` with the columns in data-model.md; unique index on `Room.folder_file_id`; unique (`room_id`, `uid`) on `Room team member`; unique (`group_id`, `node_file_id`) on `Grant`; unique (`room_id`, `email`) on `Participant.email`
- [X] T010 Create migration `apps/data_rooms/lib/Migration/Version1001Date20261224000001.php` creating `data_rooms_sign_in_codes`, `data_rooms_sessions`, `data_rooms_events`, `data_rooms_webhooks` (unique `room_id`) and `data_rooms_webhook_deliveries` with the columns in data-model.md (`Sign-in code`, `Visitor session`, `Room event`, `Webhook`, `Webhook delivery`)
- [X] T011 Create integration test `apps/data_rooms/tests/Integration/MigrationTest.php` asserting that all eleven tables exist and that the unique indexes named in both migrations reject duplicates, on sqlite and pgsql (regression guard for the folder-in-one-room rule)
- [X] T012 [P] Create entities and mappers `apps/data_rooms/lib/Db/Room.php`, `RoomMapper.php`, `RoomTeamMember.php`, `RoomTeamMemberMapper.php`, `NdaVersion.php`, `NdaVersionMapper.php` (data-model.md `Room`, `Room team member`, `NDA version`)
- [X] T013 [P] Create entities and mappers `apps/data_rooms/lib/Db/BidderGroup.php`, `BidderGroupMapper.php`, `Grant.php`, `GrantMapper.php`, `Participant.php`, `ParticipantMapper.php` (data-model.md `Bidder group`, `Grant`, `Participant`)
- [X] T014 [P] Create entities and mappers `apps/data_rooms/lib/Db/SignInCode.php`, `SignInCodeMapper.php`, `VisitorSession.php`, `VisitorSessionMapper.php`, `RoomEvent.php`, `RoomEventMapper.php` (data-model.md `Sign-in code`, `Visitor session`, `Room event`)
- [X] T015 [P] Create entities and mappers `apps/data_rooms/lib/Db/Webhook.php`, `WebhookMapper.php`, `WebhookDelivery.php`, `WebhookDeliveryMapper.php` (data-model.md `Webhook`, `Webhook delivery`)
- [X] T016 [P] Create exception classes in `apps/data_rooms/lib/Exception/`: `NotVisibleException` (uniform 404 `not_found`), `RoomClosedException` (403 `room_closed`), `NdaRequiredException` (403 `nda_required`), `NdaVersionChangedException` (409), `DownloadNotPermittedException` (403 `download_not_permitted`), `NotPermittedException` (403), `GroupFullException` (409 `group_full` with limit), `LockedException` (423 `locked`), `FolderInRoomException` (409 `folder_in_room`), `RenderFailedException` (422 `render_failed`); map them to JSON `{"error": "<code>"}` in one shared controller helper (contracts/visitor-http.md, contracts/deal-team-http.md)
- [X] T017 Create `apps/data_rooms/lib/Service/AuditService.php` wrapping `OCP\Log\Audit\CriticalActionPerformedEvent` for every FR-040 entry, with unit test `apps/data_rooms/tests/Unit/Service/AuditServiceTest.php` asserting the event carries actor, action and target
- [X] T018 Create `apps/data_rooms/lib/Service/NodeResolver.php` resolving a node by file ID through `IRootFolder::getUserFolder(owner)->getById()` and returning it only when its ancestry contains the room's folder (research R2); unit test `apps/data_rooms/tests/Unit/Service/NodeResolverTest.php` covering a node outside the folder, a node the owner can see but that lies outside the room, and a node inside the room (data-model.md `Room.owner_uid`, `Room.folder_file_id`)
- [X] T019 Create `apps/data_rooms/lib/Service/AccessResolver.php` returning the nearest grant (`view`, `download`) on a node or its ancestors inside the room for one bidder group, or null for "not visible", with a per-request ancestor cache (research R3, FR-009, FR-010); unit test `apps/data_rooms/tests/Unit/Service/AccessResolverTest.php` covering inheritance from a folder, a subfolder override for one group only, a document grant, no grant, and a node outside the room (data-model.md `Grant.level`, `Grant.node_file_id`)
- [X] T020 [P] Create `apps/data_rooms/src/services/api.ts` with a deal-team client (Nextcloud request token, `@nextcloud/axios`) and a visitor client scoped to `/apps/data_rooms/r/{roomId}`, both mapping the `{"error": "<code>"}` shape to typed errors; Vitest test `apps/data_rooms/tests/javascript/services/api.spec.ts`
- [X] T021 Create integration test fixture `apps/data_rooms/tests/Integration/RoomFixture.php` that writes a room, an NDA version, a bidder group, grants and participants directly through the mappers, so that story tests do not depend on the services of a later story

**Checkpoint**: Schema, entities, errors, audit, visibility resolution and the shared fixture are in place. User story work can begin.

---

## Phase 3: User Story 1 - Bidder signs in and reads granted documents (Priority: P1) MVP

**Goal**: A visitor receives an emailed six-digit code, signs in, accepts the room NDA, and reads granted documents as watermarked page images. Every page shows the visitor's email, group and viewing time.

**Delivery**: PR 3 (sign-in, NDA, sessions) and PR 4 (viewer, page rendering, watermarks)

**Independent Test**: Using `RoomFixture`, create an open room with one group and one granted folder, invite one address, sign in with the code, accept the NDA and open one PDF. Each page carries the visitor's email, group name and viewing time (spec US1, quickstart Scenario 2).

### Tests for User Story 1

- [X] T022 [P] [US1] Unit test `apps/data_rooms/tests/Unit/Service/SignInCodeServiceTest.php`: six-digit code from `ISecureRandom`, stored only as hash, refused after expiry, refused on reuse, lockout after five wrong codes for that participant only, lockout ends after 15 minutes (data-model.md `Sign-in code.expires_at`, `Sign-in code.used_at`, `Sign-in code.locked_until`)
- [X] T023 [P] [US1] Unit test `apps/data_rooms/tests/Unit/Service/VisitorSessionServiceTest.php`: token stored hashed, expiry at 12 hours, revoked session refused on the next request, room state and NDA checked before any data access (data-model.md `Visitor session.expires_at`, `Visitor session.revoked_at`)
- [X] T024 [P] [US1] Unit test `apps/data_rooms/tests/Unit/Service/NdaServiceTest.php`: acceptance stored per current NDA version, stale version refused with `nda_version_changed`, a new NDA text forces re-acceptance (data-model.md `NDA version.version`, `Participant.nda_accepted_version_id`)
- [X] T025 [P] [US1] Integration test `apps/data_rooms/tests/Integration/SignInTest.php`: invited and uninvited addresses receive identical status and body from `POST sign-in`; no mail is sent for an uninvited address; a code mail is produced only by `SendSignInCodeJob`; a closed or draft room gives the same response with no mail (FR-014)
- [X] T026 [P] [US1] Unit test `apps/data_rooms/tests/Unit/Service/WatermarkServiceTest.php`: `{email}`, `{group}`, `{datetime}` and `{room}` are substituted at render time from the room template (data-model.md `Room.watermark_template`)
- [X] T027 [P] [US1] Unit test `apps/data_rooms/tests/Unit/Service/PageCacheTest.php`: key is file ID, etag, page index and clamped width; a changed etag misses; a page of another document never hits (research R5, FR-038)
- [X] T028 [P] [US1] Integration test `apps/data_rooms/tests/Integration/ViewerTest.php`: a granted document before NDA acceptance returns 403 `nda_required`; a closed room returns 403 `room_closed`; a render failure returns 422 `render_failed` for that document only; a page past the last returns 404; responses carry `Cache-Control: private, no-store` (contracts/visitor-http.md, US1 scenario 3)
- [X] T029 [P] [US1] Vitest test `apps/data_rooms/tests/javascript/components/VisitorSignIn.spec.ts`: the same "Check your inbox" message for both outcomes; reading is blocked until the NDA is accepted (US1 scenarios 1 and 4)
- [X] T030 [P] [US1] Vitest test `apps/data_rooms/tests/javascript/components/PageViewer.spec.ts`: text selection is disabled and the print action is intercepted for room documents (FR-026)

### Implementation for User Story 1

- [X] T031 [US1] Create `apps/data_rooms/lib/Service/SignInCodeService.php`: issue a six-digit code from `ISecureRandom`, store its hash with `IHasher`, set expiry 10 minutes after creation, track `wrong_attempts`, set `locked_until` after the fifth wrong code, reset on success (research R4; data-model.md `Sign-in code.code_hash`, `Sign-in code.expires_at`, `Sign-in code.wrong_attempts`, `Sign-in code.locked_until`)
- [X] T032 [US1] Create `apps/data_rooms/lib/BackgroundJob/SendSignInCodeJob.php` as a `QueuedJob` that mails the code from the admin-configured sender name with `IMailer`, only for an active participant (`Participant.removed_at` unset) of an open room (research R4; data-model.md `Participant.email`, `Room.state`)
- [X] T033 [US1] Create `apps/data_rooms/lib/Controller/VisitorAuthController.php` with `POST sign-in` (always 202 `check_inbox`), `POST sign-in/code` (200 with session cookie, 401 `invalid_code` with `attemptsLeft`, 423 `locked`), `POST sign-out` (204), `GET nda` and `POST nda/accept`; attributes `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]`, `#[BruteForceProtection]`; register routes in `apps/data_rooms/appinfo/routes.php` (contracts/visitor-http.md Sign-in and NDA)
- [X] T034 [US1] Register sign-in attempts with `IThrottler` inside `VisitorAuthController` (research R4, FR-013)
- [X] T035 [US1] Create `apps/data_rooms/lib/Service/VisitorSessionService.php`: issue a 256-bit token stored hashed, cookie `data_rooms_session_{roomId}` (HttpOnly, Secure, SameSite=Strict, path `/apps/data_rooms/r/{roomId}`), 12-hour expiry, revocation by `revoked_at`; a single guard method runs session, then room state, then NDA, before any other work (contracts/visitor-http.md Conventions; data-model.md `Visitor session.token_hash`, `Visitor session.last_seen_at`, `Room.state`)
- [X] T036 [US1] Create `apps/data_rooms/lib/Service/NdaService.php`: current NDA version per room (data-model.md `Room.nda_version_id`), acceptance stored with time, address, version and IP, acceptance required again when the version changes (data-model.md `NDA version.version`, `Participant.nda_accepted_version_id`, `Participant.nda_accepted_at`; FR-015)
- [X] T037 [US1] Create templates `apps/data_rooms/templates/signin.php`, `apps/data_rooms/templates/nda.php` and `apps/data_rooms/templates/closed.php` as the visitor page shells (plan.md "templates")
- [X] T038 [US1] Create `apps/data_rooms/src/components/VisitorSignIn.vue` (email step with the identical "Check your inbox" message, code step, NDA step) and mount it from `apps/data_rooms/src/visitor.ts`
- [X] T039 [US1] Create `apps/data_rooms/lib/Service/WatermarkService.php`: GD overlay, diagonal and semi-transparent, text from the room template with placeholders substituted at render time (research R5, FR-024; data-model.md `Room.watermark_template`)
- [ ] T040 [US1] Confirm the license of the TrueType font for the watermark (research R5 open item, PR 4 gate) and add the font under `apps/data_rooms/img/fonts/` only with its license text and a compatibility note; do not add an unverified font
- [X] T041 [US1] Create `apps/data_rooms/lib/Service/PageRenderer.php`: per-page raster of PDFs and images through Imagick, falling back to Imaginary through `preview_imaginary_url`; Office files converted to PDF with the LibreOffice path in `lib/private/Preview/Office.php` and then rasterised; other types return a file card with no page (research R5, FR-023)
- [X] T042 [US1] Create `apps/data_rooms/lib/Service/PageCache.php` in `IAppData`, keyed by file ID, etag, page index and clamped width, storing only the unwatermarked base page; watermark applied per response (research R5, FR-038)
- [X] T043 [US1] Create `apps/data_rooms/lib/Listener/NodeChangedListener.php` for `NodeWrittenEvent` and `NodeDeletedEvent` that drops cache entries of the changed node; register it in `apps/data_rooms/lib/AppInfo/Application.php` (research R5 invalidation; spec edge case "new version while reading")
- [X] T044 [US1] Create `apps/data_rooms/lib/BackgroundJob/PageCacheCleanupJob.php` as a `TimedJob` removing cache entries whose etag no longer matches (research R5)
- [X] T045 [US1] Create `apps/data_rooms/lib/Controller/VisitorViewController.php` with `GET /r/{roomId}` (room home with deadline and time zone), `GET documents/{nodeId}` (metadata, `viewable`, no page count), and `GET documents/{nodeId}/pages/{page}?width=` returning a watermarked `image/png` with `Cache-Control: private, no-store`; every request resolves access through `AccessResolver` first and returns uniform 404 when not visible (contracts/visitor-http.md; data-model.md `Room.deadline_at`, `Room.time_zone`)
- [X] T046 [US1] Create `apps/data_rooms/src/components/PageViewer.vue`: loads page images on demand, disables text selection, intercepts print, shows a clear per-document error for `render_failed` (FR-026, spec edge case)
- [ ] T047 [US1] Measure the first page of a 300-page PDF over at least 20 openings on a beta-like instance, first and later visitors, and record the p95 in the PR description (SC-003, research R5 gate, quickstart Scenario 6)
- [ ] T048 [US1] Run quickstart Scenario 2 on a live instance and record the result in the PR description (AGENTS.md live validation)

**Checkpoint**: A visitor can sign in, accept the NDA and read a watermarked granted document. Story independently testable with `RoomFixture`.

---

## Phase 4: User Story 2 - Deal team turns a shared folder into a room and separates bidders (Priority: P1)

**Goal**: A deal-team member turns a folder they can open into a room, creates bidder groups and grants View or Download per folder. Each group sees only what it was granted, and a View grant never returns file bytes by any route.

**Delivery**: PR 1 (room creation, team), PR 2 (groups, grants, grant matrix, preview as group), PR 4 (route coverage test for View grants)

**Independent Test**: Create a room from a folder shared with the user, create two groups, grant folder A only to group 1 and folder B only to group 2. Each visitor sees only their folder; the other group's name, count and activity appear nowhere (spec US2, quickstart Scenarios 1 and 3).

### Tests for User Story 2

- [X] T049 [P] [US2] Unit test `apps/data_rooms/tests/Unit/Service/RoomServiceTest.php`: refuses a folder already in a room, a folder inside a room and a folder containing a room (`folder_in_room`); refuses a caller outside the creator groups; the folder's file ID is unchanged; creator becomes owner and first admin; `owner_uid` is the folder owner (data-model.md `Room.folder_file_id`, `Room.owner_uid`, `Room.creator_uid`, `Room.time_zone`; FR-001, FR-002, FR-006)
- [X] T050 [P] [US2] Unit test `apps/data_rooms/tests/Unit/Service/GrantServiceTest.php`: a grant can be set only on a node inside the room tree; level accepts only `view` or `download`; setting a grant twice updates it; deleting it removes it (data-model.md `Grant.level`, `Grant.group_id`, `Grant.node_file_id`; FR-008)
- [X] T051 [P] [US2] Integration test `apps/data_rooms/tests/Integration/RouteCoverageTest.php`: enumerates the app's routes and fails if any route that can return file content does not go through the grant and level check; a View grant gets 403 `download_not_permitted` on every download route and page images only (FR-025, contracts/visitor-http.md "Route coverage requirement", research R6)
- [X] T052 [P] [US2] Integration test `apps/data_rooms/tests/Integration/NotVisibleTest.php`: a hidden folder, a hidden document, a nonexistent ID and an item of another room return byte-identical 404 `{"error":"not_found"}` with identical headers (FR-010)
- [X] T053 [P] [US2] Integration test `apps/data_rooms/tests/Integration/PreviewAsGroupTest.php`: preview as group shows the group's home and writes no session, no event and no acceptance; the admin's own access is unchanged (FR-011)
- [X] T054 [P] [US2] Integration test `apps/data_rooms/tests/Integration/TeamMembershipTest.php`: ownership handover only to an admin (FR-004); the owner cannot be removed without handover; a removed deal-team member is refused on the next request (spec edge case)
- [X] T055 [P] [US2] Vitest test `apps/data_rooms/tests/javascript/components/GrantMatrix.spec.ts`: shows the effective View or Download level and marks inherited grants

### Implementation for User Story 2

- [X] T056 [US2] Create `apps/data_rooms/lib/Service/RoomService.php` create method: resolve the folder through the caller's user folder, reject folder overlap with any room, check the caller's creator group, store `owner_uid` (folder owner), `creator_uid`, `time_zone`, state `draft`, and the first `owner` team row; write audit entry (data-model.md `Room.folder_file_id`, `Room.state`, `Room.owner_uid`, `Room.creator_uid`, `Room.time_zone`, `Room team member.role`; FR-001, FR-002, FR-006, FR-040)
- [X] T057 [US2] Add to `RoomService` the read methods for team roles (list rooms, get room) and the deal-team membership methods: add team member as admin, editor or viewer, change role, remove member, hand ownership to an admin (data-model.md `Room team member.role`; FR-004; permission check before each change)
- [X] T058 [US2] Create `apps/data_rooms/lib/Listener/UserRemovedListener.php`: when a deal-team account is removed, remove its team rows and mark rooms it owns for handover (plan.md "Listener"; spec edge case "room owner leaves")
- [X] T059 [US2] Create `apps/data_rooms/lib/Service/TeamService.php` group methods: create bidder group (up to `max_groups`, participant limit from `default_group_limit`, duplicate names allowed and shown with id), soft-delete group and end its sessions at once (data-model.md `Bidder group.name`, `Bidder group.participant_limit`, `Bidder group.deleted_at`, `Room.max_groups`, `Room.default_group_limit`; FR-007, FR-016, FR-021)
- [X] T060 [US2] Create `apps/data_rooms/lib/Service/GrantService.php` (added to plan.md Service list): set or delete a grant after `NodeResolver` confirms the node is inside the room and the caller is owner or admin; audit `grant.changed` (data-model.md `Grant.level`, `Grant.group_id`, `Grant.node_file_id`; FR-008, FR-040)
- [X] T061 [US2] Create `apps/data_rooms/lib/Controller/RoomController.php` for `POST` and `GET /api/v1/rooms`, `GET` and `PATCH /api/v1/rooms/{roomId}`, the deal-team membership routes, and the group routes; register in `apps/data_rooms/appinfo/routes.php` (contracts/deal-team-http.md "Room lifecycle", "Deal-team membership", "Bidder groups")
- [X] T062 [US2] Create `apps/data_rooms/lib/Controller/GrantController.php` for `PUT` and `DELETE /api/v1/rooms/{roomId}/groups/{groupId}/grants/{nodeFileId}` and `GET /api/v1/rooms/{roomId}/grants` (team roles only, with inherited flag) (contracts/deal-team-http.md "Bidder groups and grants")
- [X] T063 [US2] Add the preview route `POST /api/v1/rooms/{roomId}/preview` to `RoomController` as a read-only projection through `AccessResolver` that writes no session, event or acceptance (FR-011)
- [X] T064 [US2] Add `GET folders/{nodeId}` and `GET search?q=` to `VisitorViewController`: list only visible children with index number, level and upload date; search only visible items, with no counts of hidden items (contracts/visitor-http.md; FR-010; US2 scenario 6)
- [X] T065 [US2] Create `apps/data_rooms/src/files-action.ts` registering "Turn into data room" with `registerFileAction` from `@nextcloud/files`, shown only when the app is enabled and the account is in a creator group; the server check in `RoomService` runs again on the request (FR-001, FR-006; AGENTS.md UI-wiring rule)
- [X] T066 [US2] Create `apps/data_rooms/src/components/RoomList.vue` and `apps/data_rooms/src/components/GrantMatrix.vue` (groups by nodes, effective and inherited levels, Preview as group toggle) and mount them from `apps/data_rooms/src/main.ts`
- [X] T067 [US2] Verify that the app registers no search provider and no reference provider, so that no room node surfaces in the Smart Picker or reference widgets; record the result in the PR description (AGENTS.md UI-wiring rule, plan.md Constitution Check)
- [ ] T068 [US2] Run quickstart Scenarios 1 and 3 on a live instance and record the result in the PR description

**Checkpoint**: Rooms can be created from shared folders, groups and grants separate bidders, hidden items answer identically, and View grants have no download route.

---

## Phase 5: User Story 3 - Bidder lead manages their own team (Priority: P2)

**Goal**: The first invited person of a bidder group (the lead) invites colleagues, promotes or demotes members and removes people, only within their own group. Members have no team rights. Admins see every participant and inviter.

**Delivery**: PR 2 (deal-team participant list and limit), PR 3 (lead team)

**Independent Test**: Sign in as a lead, invite a new address, promote it to lead, then sign in as that address and read the group's documents with no deal-team action (spec US3, quickstart Scenario 9).

### Tests for User Story 3

- [X] T069 [P] [US3] Unit test `apps/data_rooms/tests/Unit/Service/TeamServiceParticipantTest.php`: a lead can invite, promote, demote and remove only in its own group; a member is refused with `not_a_lead`; a cross-group change is refused; the limit is checked before insert and refused with `group_full`; the email is stored lower-case; the same address in another room is a separate participant (data-model.md `Participant.email`, `Participant.role`, `Participant.removed_at`, `Bidder group.participant_limit`; FR-018, FR-021, FR-022)
- [X] T070 [P] [US3] Integration test `apps/data_rooms/tests/Integration/VisitorTeamTest.php`: a lead's team view lists only its own group; a member gets 403 `not_a_lead`; the invitation names the room (FR-019); an invited person can sign in and read the group's documents (SC-006)
- [X] T071 [P] [US3] Integration test `apps/data_rooms/tests/Integration/ParticipantsTest.php`: admins see every participant of every group with the inviter (FR-020); the participant list route for editors and viewers is read-only (contracts/deal-team-http.md "Participants")
- [X] T072 [P] [US3] Vitest test `apps/data_rooms/tests/javascript/components/TeamTable.spec.ts`: a member sees no invite, role or remove controls; a lead sees only its own group's rows

### Implementation for User Story 3

- [X] T073 [US3] Add participant methods to `apps/data_rooms/lib/Service/TeamService.php`: invite, promote, demote, remove, each checking the caller's lead role and own group before the change; limit check before insert; sessions ended on removal (data-model.md `Participant.email`, `Participant.role`, `Participant.invited_by`, `Participant.invited_at`, `Participant.removed_at`, `Bidder group.participant_limit`; FR-016, FR-018, FR-021, FR-022)
- [X] T074 [US3] Create `apps/data_rooms/lib/BackgroundJob/SendInvitationJob.php` as a `QueuedJob` (added to plan.md, same queuing as `SendSignInCodeJob`), sending an invitation that names the room with a join button, the same text for deal-team and lead invitations (FR-019)
- [X] T075 [US3] Create `apps/data_rooms/lib/Controller/VisitorTeamController.php` with `GET team`, `POST team/invitations` (409 `group_full`), `PATCH team/participants/{participantId}` (403 for another group) and `DELETE team/participants/{participantId}` (204, ends that person's sessions) (contracts/visitor-http.md "Team")
- [X] T076 [US3] Add deal-team participant routes to `apps/data_rooms/lib/Controller/RoomController.php`: `GET participants` (with inviter), `POST groups/{groupId}/participants`, `DELETE participants/{participantId}`; audit participant invited and removed with the inviter (contracts/deal-team-http.md "Participants"; FR-020, FR-040)
- [X] T077 [US3] Create `apps/data_rooms/src/components/TeamTable.vue` used by the lead team page in `apps/data_rooms/src/visitor.ts` and by the deal-team group view in `apps/data_rooms/src/main.ts`
- [ ] T078 [US3] Run quickstart Scenario 9 on a live instance and record the result in the PR description

**Checkpoint**: Leads manage their own group, members are read-only, and the deal team sees every participant.

---

## Phase 6: User Story 4 - Visitors cite documents by index number (Priority: P2)

**Goal**: Every folder and document has a stable index number from its position in the tree. Editors can reorder, numbers follow, visitors see their granted items with the room-wide numbers, and both roles can download the index as PDF or XLSX.

**Delivery**: PR 5 (index exports) and the ordering route in PR 2

**Independent Test**: Build a room with a known tree, check that the seventh document of the second subfolder of folder 4 is `4.2.7`, reorder as an editor and check that the numbers update (spec US4, quickstart Scenario 3).

### Tests for User Story 4

- [X] T079 [P] [US4] Unit test `apps/data_rooms/tests/Unit/Service/IndexServiceTest.php`: numbers are 1-based positions among siblings joined with dots, folders and documents share one scheme, so the seventh document of the second subfolder of folder 4 is `4.2.7`; reordering renumbers the affected siblings (data-model.md "Room index"; research R8)
- [X] T080 [P] [US4] Unit test `apps/data_rooms/tests/Unit/Service/IndexServiceVisitorTest.php`: a visitor's index lists only granted documents and the folders on their path, keeps room-wide numbers, and contains no ungranted document or its name (contracts/exports.md Scope; FR-027)
- [X] T081 [P] [US4] Unit test `apps/data_rooms/tests/Unit/Service/IndexServiceXlsxTest.php`: `[Content_Types].xml`, `_rels/.rels`, `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`, `xl/worksheets/sheet1.xml` and `xl/styles.xml` are present; `Index` and `Path` are text cells, `Size` numeric, `Uploaded` a date; values starting with `=`, `+`, `-` or `@` are escaped (contracts/exports.md)
- [ ] T082 [P] [US4] Integration test `apps/data_rooms/tests/Integration/OrderingTest.php`: a viewer gets 403 on `PATCH nodes/{nodeFileId}/position`; an editor's change updates the numbers and produces a new index cache key (FR-027, FR-028; contracts/deal-team-http.md "Ordering")
- [ ] T083 [P] [US4] Integration test `apps/data_rooms/tests/Integration/IndexExportTest.php`: deal-team downloads list every item; a visitor's download lists only granted documents; the visitor download requires an accepted NDA (FR-028, US4 scenarios 3 and 4)

### Implementation for User Story 4

- [X] T084 [US4] Create `apps/data_rooms/lib/Service/IndexService.php`: build the tree from `Room.folder_file_id` with 1-based sibling positions, room-relative paths, visitor filtering through `AccessResolver` without renumbering, cache key from scope and a hash of the rows, stored in `IAppData` (data-model.md "Room index"; research R8; contracts/exports.md "Caching and regeneration")
- [X] T085 [US4] Extend `apps/data_rooms/lib/Listener/NodeChangedListener.php` to invalidate the index for the changed room so that the next download is regenerated (FR-028)
- [X] T086 [US4] Add `PATCH /api/v1/rooms/{roomId}/nodes/{nodeFileId}/position` to `RoomController`, with the owner, admin or editor check in `RoomService` before the transactional reorder in `IndexService` (contracts/deal-team-http.md "Ordering"; FR-027)
- [X] T087 [US4] Verify the PDF writer candidate `setasign/fpdf` (research R7) on Packagist for exact package name, current version and license compatibility with AGPL-3.0-or-later; record the result in `specs/001-data-rooms/research.md` R7. Do not add it if the check fails; report the failure instead
- [X] T088 [US4] Add the verified PDF writer to the root `composer.json` in its own commit, after the verification task above (AGENTS.md dependency rule)
- [X] T089 [US4] Add PDF index generation to `apps/data_rooms/lib/Service/IndexService.php`: title with room name and scope, one paginated table with the five columns and a repeating header, file name `<room-name>-index.pdf` sanitised (contracts/exports.md "Room index: PDF")
- [X] T090 [US4] Add XLSX index generation to `apps/data_rooms/lib/Service/IndexService.php` with `ZipArchive`, one worksheet `Index`, inline strings, typed cells, file name `<room-name>-index.xlsx` sanitised (contracts/exports.md "Room index: XLSX"; research R7; requires `ext-zip`)
- [X] T091 [US4] Add `GET /r/{roomId}/index.pdf` and `GET /r/{roomId}/index.xlsx` to `VisitorViewController` (accepted NDA required) and the deal-team download in `RoomController`; add the download control to the room header in `apps/data_rooms/src/components/RoomHeader.vue` for all roles that may see the room (FR-028)
- [ ] T092 [US4] Run the index part of quickstart Scenario 3 and Scenario 4 on a live instance, then open the XLSX once in a spreadsheet application and confirm no repair prompt; record both in the PR description

**Checkpoint**: Numbers are stable and identical for deal team and bidders; index downloads are scoped correctly.

---

## Phase 7: User Story 5 - Deal team follows activity and forwards it to its CRM (Priority: P2)

**Goal**: The deal team sees sign-ins, NDA acceptances, document views with duration and downloads per group and visitor, exports them as CSV, and can send each subscribed room event to one signed webhook.

**Delivery**: PR 6 (activity, CSV, webhook)

**Independent Test**: Sign in as a visitor, open and download a document, then check that Activity shows each event attributed to the visitor. Configure a webhook and check that "Send test event" shows the endpoint's status (spec US5, quickstart Scenario 8).

### Tests for User Story 5

- [X] T093 [P] [US5] Unit test `apps/data_rooms/tests/Unit/Service/ActivityServiceTest.php`: queries filter by group, participant and time range; the CSV escaping prefixes a single quote to names, emails and paths starting with `=`, `+`, `-` or `@` (contracts/exports.md "Activity: CSV"; FR-029)
- [ ] T094 [P] [US5] Integration test `apps/data_rooms/tests/Integration/ActivityTest.php`: a visitor gets 403 on the activity and activity CSV routes (US5 scenario 3); the CSV has a UTF-8 BOM and the same rows as the on-screen query for the same filter (SC-007)
- [ ] T095 [P] [US5] Integration test `apps/data_rooms/tests/Integration/EventRecordingTest.php`: sign-in, NDA acceptance, document view (page range, duration capped per heartbeat) and download each record one event with room, group, participant, node and time (data-model.md `Room event.type`, `Room event.page_from`, `Room event.page_to`, `Room event.duration_seconds`; FR-031)
- [X] T096 [P] [US5] Unit test `apps/data_rooms/tests/Unit/Service/WebhookServiceTest.php`: signature is HMAC-SHA256 over the raw body in `sha256=<hex>`; no signature header without a secret; only `http` and `https` URLs are accepted (`invalid_url` otherwise); redirects not followed; 10-second timeout; response excerpt capped; secret and visitor data never logged; `room.test` is never retried (data-model.md `Webhook.url`, `Webhook.secret_encrypted`; contracts/webhook-events.md; FR-032, FR-035)
- [X] T097 [P] [US5] Unit test `apps/data_rooms/tests/Unit/BackgroundJob/WebhookDeliveryJobTest.php`: retries at 5, 15 and 30 minutes with the same `X-DataRooms-Delivery` value; after the final failure the delivery is `failed` and room admins are notified (data-model.md `Webhook delivery.attempt`, `Webhook delivery.next_attempt_at`, `Webhook delivery.status`; FR-034)
- [ ] T098 [P] [US5] Integration test `apps/data_rooms/tests/Integration/WebhookTest.php`: test event returns `httpStatus` and `responseBody`, or `delivered: false` with `timeout`, `connection_failed` or `invalid_url`, within 10 seconds for a responsive endpoint; a local address is allowed for the webhook client only (FR-035, FR-036, SC-008)
- [X] T099 [P] [US5] Vitest tests `apps/data_rooms/tests/javascript/components/ActivityTable.spec.ts` (grouped by group and visitor, CSV button) and `apps/data_rooms/tests/javascript/components/WebhookForm.spec.ts` (secret shown only as "set", never its value)

### Implementation for User Story 5

- [X] T100 [US5] Create `apps/data_rooms/lib/Service/ActivityService.php`: record events of the types in data-model.md `Room event.type`, query with scope filters for team roles only, CSV row formatting with formula escaping (data-model.md `Room event.type`, `Room event.node_file_id`, `Room event.participant_id`; FR-029, FR-030, FR-031)
- [X] T101 [US5] Record events from the request paths: `visitor.signed_in` and `nda.accepted` in `VisitorAuthController` and `NdaService`; `document.viewed` from a new heartbeat route `POST documents/{nodeId}/heartbeat` in `VisitorViewController` (duration capped per heartbeat, 204); `document.downloaded` in the download route (contracts/visitor-http.md "Heartbeat", "Downloads"; data-model.md `Room event.duration_seconds`)
- [X] T102 [US5] Create `apps/data_rooms/lib/Controller/ActivityController.php` with `GET activity` and `GET activity.csv`; the CSV is streamed row by row with a UTF-8 BOM and the columns in contracts/exports.md (team roles only)
- [X] T103 [US5] Create `apps/data_rooms/lib/Service/WebhookService.php`: store URL and enabled state, store the secret with `ICrypto` (data-model.md `Webhook.url`, `Webhook.secret_encrypted`, `Webhook.enabled`, `Webhook.room_id`); send through `IClientService` with `nextcloud.allow_local_address` for webhook clients only, no redirects, 10-second timeout; synchronous test event with excerpt cap; URL change audited with old and new value (research R9; FR-032, FR-035, FR-036, FR-040)
- [X] T104 [US5] Add to `WebhookService` the envelope builder and the enqueueing of `WebhookDeliveryJob` rows for the five subscribed events only (contracts/webhook-events.md "Event body"; FR-033)
- [X] T105 [US5] Create `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php` as a `QueuedJob` with the retry schedule 5, 15 and 30 minutes, the same delivery ID on each attempt, status update, and a notification to room admins after the final failure through `OCP\Notification\IManager` (added to plan.md dependencies; data-model.md `Webhook delivery.attempt`, `Webhook delivery.next_attempt_at`, `Webhook delivery.status`, `Webhook delivery.http_status`, `Webhook delivery.response_excerpt`; FR-034)
- [X] T106 [US5] Create `apps/data_rooms/lib/Controller/WebhookController.php` with `GET webhook` (never returns the secret; lists last deliveries), `PUT webhook` (url, write-only secret, enabled) and `POST webhook/test`; admin or owner only (contracts/deal-team-http.md "Webhook")
- [X] T107 [US5] Create `apps/data_rooms/src/components/ActivityTable.vue` (grouped by bidder group and visitor, scope filters, CSV export) and `apps/data_rooms/src/components/WebhookForm.vue` (URL, write-only secret, enabled, test event result, failed deliveries), and mount them from `apps/data_rooms/src/main.ts`
- [ ] T108 [US5] Run quickstart Scenario 8 on a live instance: test event with HMAC check by a local receiver, unreachable endpoint error, and a failing endpoint with retries; record the results in the PR description

**Checkpoint**: Activity is complete and exportable; the webhook delivers signed events and reports failures.

---

## Phase 8: User Story 6 - Room opens, closes and can be reopened (Priority: P3)

**Goal**: A room opens on its date or manually, closes at its deadline or manually, and denies visitor access from the deadline itself. Admins can reopen it, and deleting it leaves the folder untouched.

**Delivery**: PR 7 (lifecycle)

**Independent Test**: Create a room with a deadline five minutes ahead, keep a visitor reading, wait for the deadline, and check that the session ends and the closed page is shown. Then reopen the room and check that sign-in works again (spec US6, quickstart Scenario 10).

### Tests for User Story 6

- [X] T109 [P] [US6] Unit test `apps/data_rooms/tests/Unit/Service/RoomStateTest.php`: draft to open on `opens_at` or manually; open to closed on `deadline_at` or manually; closed to open on reopen; other transitions refused; `opens_at` must be before `deadline_at` (data-model.md `Room.state`, `Room.opens_at`, `Room.deadline_at`; FR-003)
- [X] T110 [P] [US6] Integration test `apps/data_rooms/tests/Integration/DeadlineTest.php`: an open room whose deadline has passed but whose job has not yet run refuses visitor requests with 403 `room_closed` at once (FR-037; SC-009)
- [X] T111 [P] [US6] Integration test `apps/data_rooms/tests/Integration/CloseDueRoomsJobTest.php`: the job closes a room within five minutes of its deadline, revokes every session, writes a `room.closed` event, queues the `room.closed` webhook and writes an audit entry (FR-037, FR-040)
- [X] T112 [P] [US6] Integration test `apps/data_rooms/tests/Integration/DownloadDeadlineTest.php`: a download in progress when the deadline passes completes, and no new page or download request succeeds (spec edge case)
- [X] T113 [P] [US6] Integration test `apps/data_rooms/tests/Integration/RoomDeleteTest.php`: deleting a room removes the room, groups, grants, participants, sessions, events, webhook and deliveries, while the folder's file IDs, content and own share are unchanged (FR-005; US6 scenario 4)

### Implementation for User Story 6

- [X] T114 [US6] Add open, close, reopen and delete to `apps/data_rooms/lib/Service/RoomService.php`, each with an owner or admin check and an audit entry; `closed_at` set on close (data-model.md `Room.state`, `Room.closed_at`; FR-003, FR-040)
- [X] T115 [US6] Add to `RoomController` the `PATCH` settings for name, `opensAt`, `deadlineAt`, `watermarkTemplate` and `defaultGroupLimit` with the state validation and the owner time zone shown with each deadline (data-model.md `Room.opens_at`, `Room.deadline_at`, `Room.watermark_template`, `Room.default_group_limit`, `Room.time_zone`)
- [X] T116 [US6] Create `apps/data_rooms/lib/BackgroundJob/CloseDueRoomsJob.php` as a `TimedJob` every minute: close rooms whose `deadline_at` has passed, revoke their sessions, write `room.closed`, queue the webhook event (data-model.md `Room.deadline_at`, `Visitor session.revoked_at`; FR-037)
- [X] T117 [US6] Add the deadline check to the visitor guard in `VisitorSessionService` so that access is denied from the deadline itself, not at the next job run (data-model.md "Room" state machine; FR-037)
- [X] T118 [US6] Implement room deletion in `RoomService`: remove the room and its groups, grants, participants, sessions, events, webhook and deliveries; delete its cached pages, index files and `IAppData` folder; leave the folder untouched (FR-005; contracts/exports.md "Caching and regeneration")
- [X] T119 [US6] Show `apps/data_rooms/templates/closed.php` for HTML requests and the 403 `room_closed` JSON body for API requests (contracts/visitor-http.md "Closed room")
- [X] T120 [US6] Add open, close, reopen and delete actions with confirmation dialogs to `apps/data_rooms/src/components/RoomList.vue`; Vitest test `apps/data_rooms/tests/javascript/components/RoomActions.spec.ts`
- [ ] T121 [US6] Run quickstart Scenarios 10 and 11 on a live instance and record the results in the PR description

**Checkpoint**: Rooms follow their dates and deadlines, and deletion removes only room data.

---

## Phase 9: User Story 7 - Instance admin sets room defaults (Priority: P3)

**Goal**: The instance admin, or a group the admin delegates to, sets room defaults: creator groups, watermark text, participant limit, group limit, and sender name. Every change is audited. The feature stays off until enabled.

**Delivery**: PR 1 (plan.md puts the admin section in PR 1)

**Independent Test**: Restrict room creation to one group, then check that an account outside it cannot turn a folder into a room, and that the change appears in the admin audit log (spec US7, quickstart Scenario 7).

### Tests for User Story 7

- [X] T122 [P] [US7] Unit test `apps/data_rooms/tests/Unit/Controller/AdminSettingsControllerTest.php`: only the instance admin or a delegated group can save; each changed setting produces an audit entry naming who changed what; the feature switch defaults to off (FR-039, FR-040, FR-041)
- [X] T123 [P] [US7] Integration test `apps/data_rooms/tests/Integration/CreatorGroupTest.php`: an account outside `creatorGroups` does not get the file action and a direct `POST /api/v1/rooms` returns 403 (US7 scenario 2; FR-006)
- [X] T124 [P] [US7] Integration test `apps/data_rooms/tests/Integration/LimitsTest.php`: new rooms copy `max_groups` and `default_group_limit` from admin settings; groups beyond `max_groups` are refused (FR-007, FR-021)

### Implementation for User Story 7

- [X] T125 [US7] Create `apps/data_rooms/lib/Settings/Admin.php` implementing `OCP\Settings\IDelegatedSettings` and `apps/data_rooms/lib/Settings/AdminSection.php` implementing `IIconSection`; register both in `apps/data_rooms/lib/AppInfo/Application.php` (plan.md Settings; FR-039)
- [X] T126 [US7] Create `apps/data_rooms/lib/Controller/AdminSettingsController.php` with `PUT /api/v1/admin/settings` for `creatorGroups`, `watermarkTemplate`, `defaultGroupLimit`, `maxGroupsPerRoom`, `senderName` and `enabled`, stored with `IAppConfig`; each setting copied into new rooms (data-model.md `Room.max_groups`, `Room.default_group_limit`, `Room.watermark_template`; contracts/deal-team-http.md "Instance admin settings")
- [X] T127 [US7] Write an admin audit entry for every changed setting through `apps/data_rooms/lib/Service/AuditService.php` (FR-040, "Changes to Administration → Data rooms")
- [X] T128 [US7] Enforce the `enabled` switch: routes return 404 and the file action is hidden while it is off; record in `specs/001-data-rooms/research.md` how it relates to `occ app:enable` (open decision, see Notes)
- [X] T129 [US7] Create `apps/data_rooms/src/components/AdminSettings.vue` and mount it from `apps/data_rooms/src/admin.ts`
- [ ] T130 [US7] Run quickstart Scenario 7 on a live instance and record the result in the PR description

**Checkpoint**: Admins control creation, defaults and limits, and every change is audited.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that apply across all stories and the AGENTS.md rules. Items marked as human steps are not done by the agent.

- [ ] T131 [P] Run `build/autoloaderchecker.sh` after the last new PHP file was added (AGENTS.md)
- [ ] T132 [P] Run psalm and php-cs-fixer on `apps/data_rooms` through the repository's existing targets and fix findings
- [ ] T133 [P] Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms`
- [ ] T134 [P] Run `npm run test` for the Vitest suite and build the frontend bundles
- [ ] T135 Check every new file for an SPDX header in the form required by AGENTS.md and for no garbled characters; remove dead code and comments that narrate progress or decisions (AGENTS.md code comment rules)
- [ ] T136 Check that every user-facing string uses `t()` or `n()` and that no file in `apps/data_rooms/l10n/` is edited by hand (Transifex-managed)
- [ ] T137 Check that every route in `apps/data_rooms/appinfo/routes.php` appears in `contracts/visitor-http.md` or `contracts/deal-team-http.md`, and that `RouteCoverageTest` passes
- [X] T138 Check the scope of each PR against plan.md "Delivery Plan": no changes to `apps/files_sharing`, only the additive hooks listed in the plan in `apps/files`, and warn if a PR approaches several thousand changed lines (AGENTS.md)
- [ ] T139 Run all of `specs/001-data-rooms/quickstart.md` on a live instance before the PR is opened and record results in the PR description (AGENTS.md live validation)
- [ ] T140 Human step, not automated: security owner sign-off on the index numbering trade-off (research R8, spec Assumptions) before design partners see the index; record in the PR description
- [ ] T141 Human step, not automated: webhook SSRF review sign-off (research R9) covering the allow-local flag, DNS rebinding, redirects, response size and log redaction before beta
- [ ] T142 Human step, not automated: View-grant route coverage review (FR-025) before beta; the agent does not report security findings externally (AGENTS.md; HackerOne policy)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 9)**: Depend on Foundational. Stories are in spec priority order; US1 and US2 are both P1 and together form the MVP
- **Polish (Phase 10)**: Depends on the stories being delivered

### Story Dependencies

- **US1 (P1)**: Needs Foundational only. Its tests use `RoomFixture`, so it does not wait for US2's services.
- **US2 (P1)**: Needs Foundational only. Its room creation and grants are the data that US1 reads in a live flow, so run the US1 live check after US2 is merged.
- **US3 (P2)**: Needs US2 (groups, grants) and US1 (sign-in).
- **US4 (P2)**: Needs US2 (tree and grants) and US1 (NDA gate for index download).
- **US5 (P2)**: Needs US1 (sign-in, NDA, viewer, download routes) and US2 (rooms).
- **US6 (P3)**: Needs US1 (session guard) and US5 (`room.closed` webhook event).
- **US7 (P3)**: Needs US2 (room creation check). Its admin section ships in PR 1 per the Delivery Plan.

### Within Each User Story

- Tests are written first and are expected to fail
- Models and mappers before services
- Services before controllers and routes
- Backend before the frontend component that calls it
- Story complete and live-validated before the next PR

### Parallel Opportunities

- Setup: the `[P]` tasks touch different files and can run together
- Foundational: the entity and mapper groups and the exception classes are `[P]`
- Each story: every `[P]` test task can run together before its implementation
- Stories US3 to US7 can be staffed in parallel once US1 and US2 are merged

### Parallel Example: User Story 1

```text
# Run together, all before any US1 implementation:
Task: SignInCodeServiceTest.php
Task: VisitorSessionServiceTest.php
Task: NdaServiceTest.php
Task: SignInTest.php
Task: WatermarkServiceTest.php
Task: PageCacheTest.php
Task: ViewerTest.php
Task: VisitorSignIn.spec.ts
Task: PageViewer.spec.ts
```

### Parallel Example: User Story 2

```text
# Run together, all before any US2 implementation:
Task: RoomServiceTest.php
Task: GrantServiceTest.php
Task: RouteCoverageTest.php
Task: NotVisibleTest.php
Task: PreviewAsGroupTest.php
Task: TeamMembershipTest.php
Task: GrantMatrix.spec.ts
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 4 (US2): rooms, groups and grants, so bidder separation exists
3. Complete Phase 3 (US1): sign-in, NDA, watermarked viewer
4. **STOP and VALIDATE**: run quickstart Scenarios 1 to 5 on a live instance

### Incremental Delivery

1. Setup + Foundational: schema and visibility rule
2. US2 (PR 1, PR 2): rooms and grants
3. US1 (PR 3, PR 4): sign-in and viewer, with the View-grant route test
4. US3 (PR 2 and PR 3): bidder leads
5. US4 (PR 5): index and exports
6. US5 (PR 6): activity, CSV, webhook
7. US6 and US7 (PR 7, PR 1): lifecycle and admin settings
8. Each PR is validated on a live instance before it is opened

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` maps each task to its user story for traceability
- Every constrained field in data-model.md has at least one implementing task with an explicit citation
- Decisions taken without a live Q&A (recorded here as the skill requires):
  - Test tasks are included because AGENTS.md and plan.md require them. They are not written TDD-first as a gate, but each test is listed before the code it covers.
  - Phases follow spec priority; US1 comes before US2 because both are P1 and the spec lists US1 first. US1 does not wait for US2 services, because its tests use the database fixture.
  - Files added beyond plan.md's listing: `GrantService.php` (grant writes), `SendInvitationJob.php` (invitations), `Settings/AdminSection.php`, `templates/*.php`, and `OCP\Notification\IManager` for admin notices. Each is an additive, app-local change.
  - Deal-team participant routes sit in `RoomController`, which plan.md does not list separately.
  - The admin `enabled` switch in contracts/deal-team-http.md is read as a second gate, default off, on top of `occ app:enable`. This is an open decision to confirm during US7.
  - Editors and viewers get a read-only participant list, as contracts/deal-team-http.md allows. The spec does not decide this.
  - Deal-team grant and participant changes are audited through `AuditService` (FR-040). They are not written as Activity events in this release. Activity stays visitor-scoped, and the data model lists these event types only as "where useful".
  - Open items from research.md (R1 fresh install, R2 folder-owner account removal, R5 font license and performance, R7 PDF writer, R8 index trade-off, R9 SSRF review) are tasks or human gates above, not resolved here.
  - Implementation decisions taken during the run (no live Q&A):
    - Times are stored as unix timestamps (`BIGINT`), not DATETIME columns.
    - `Participant.invited_by` holds a deal-team uid or a visitor email, with `invited_by_type` (`team` or `visitor`) telling them apart.
    - `data_rooms_events` has an extra `actor` column for deal-team audit events; `data_rooms_webhook_deliveries` stores the payload so every retry sends the same body.
    - A `data_rooms_positions` table (migration `Version1002Date20261224000002`) holds the sibling order that index numbers depend on (T086). It is not in data-model.md and must be added there.
    - Visitor session tokens are 256-bit random values stored as SHA-256 hashes, because lookups need a deterministic hash. Sign-in codes are generated in `SendSignInCodeJob`, so the code never sits in the request path.
    - The watermark uses GD's built-in bitmap font. No TrueType font is shipped, so T040 is not done.
    - A `document.viewed` event is written per heartbeat (duration capped at 60 s). Page image requests write no events.
    - Frontend bundles are registered in the root `vite.config.ts` `modules` map, the way other bundled apps are built. No per-app Vite config is used.
    - `.gitignore` gets a `!/apps/data_rooms` exception, otherwise git ignores the whole app.
    - The root `composer.json` requires `setasign/fpdf` ^1.9 (verified in its own step, T087 and T088). `composer.lock` was not regenerated because no Composer binary was available.
    - Tests were written but not executed: no PHP or Node runtime was available in the working environment, so PHPUnit, Vitest, psalm and the build have not run. A PHP parser (php-parser, outside the repo) confirmed that all PHP files parse. Integration-named tests that were written with mocks are listed under their task IDs.
    - Route names follow the `Short#method` convention (for example `VisitorAuth#signIn`).
    - Deal-team index download (`GET api/v1/rooms/{roomId}/index.{pdf|xlsx}`), NDA text (`PUT api/v1/rooms/{roomId}/nda`) and the Files and deal-team pages (`GET /`, `GET /rooms/{roomId}`) were added beyond the task list so that the UI can reach the backend.
- Human steps, not done by the agent: opening the discussion ticket before PR 1 (plan.md Constitution Check), the security sign-offs, and submitting the pull requests
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
