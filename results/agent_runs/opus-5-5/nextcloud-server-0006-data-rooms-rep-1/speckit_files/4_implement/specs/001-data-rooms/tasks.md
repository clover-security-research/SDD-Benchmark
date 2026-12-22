---

description: "Task list for implementing Data Rooms (apps/data_rooms)"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires every logic change to come with behaviour tests that would fail if the logic broke, and plan.md (Testing, R14) specifies PHPUnit, Behat, and Vitest suites. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names exact file paths

## Path Conventions

- App root: `apps/data_rooms/` (namespace `OCA\DataRooms`). Backend: `apps/data_rooms/lib/`. Frontend: `apps/data_rooms/src/`. PHPUnit: `apps/data_rooms/tests/`. Vitest: `apps/data_rooms/src/__tests__/`
- Behat suite: `build/integration/data_rooms_features/`, with its context in `build/integration/features/bootstrap/DataRoomsContext.php`, registered in `build/integration/behat.php`. plan.md names `build/integration/config/behat.yml`, but that file does not exist. This repository registers suites in `behat.php`, like `files_reminders`.
- Every new file MUST carry the SPDX header `SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors` / `SPDX-License-Identifier: AGPL-3.0-or-later`. After adding PHP files, run `build/autoloaderchecker.sh` (AGENTS.md).
- Commits follow Conventional Commits with scope `data_rooms` and an `Assisted-by:` trailer. Agents do not add `Signed-off-by`.

## Decisions taken during task generation

Nobody was available to answer questions, so these decisions were taken here:

1. **Shared foundations**: the single migration, all entities and mappers, `RoomAccessService`, `VisitorSessionMiddleware`, `ActivityService::record()` and `IndexService` numbering are in Phase 2. They are used by several stories, and the data model defines all tables in one migration.
2. **Deal-team participant management** (invite/change/remove in any group, the Participants tab) is implemented in US2. Both the US2 and US3 independent tests need invited visitors. US5 adds the lead-scoped *My team* on top.
3. **Manual open/close/reopen and NDA publishing** are in US1 (room settings, FR-004). Automatic open/close by date is in US7.
4. **US2 ↔ US3**: both are P1. US2's end-to-end isolation suite needs US3's sign-in. The plan ships them together (PR 2), so the US2 Behat task depends on US3 sign-in. US2's unit tests stand alone.

## Decisions taken during implementation

Nobody was available to answer questions, so these decisions were taken during `/speckit-implement`:

1. **Routes**: all routes, including the OCS routes, are declared in `appinfo/routes.php` (keys `routes` and `ocs`). Route attributes are not used. The deal-team binary endpoints (`files/{fileId}/pages/{n}`, `files/{fileId}/download`, `index.{format}`, `activity.csv`) are OCS routes marked `#[NoCSRFRequired]`, so they work as direct links. There is no separate frontpage variant.
2. **Extra endpoint**: `GET /api/v1/rooms/{roomId}/files/{fileId}` returns page count and renderability for the deal-team viewer.
3. **Primary keys**: `QBMapper` requires an `id` column, so every table has an autoincrement `id`. The natural keys from data-model.md are unique indexes instead. `dr_sessions` stores the session `token` in its own column. `room_id` is denormalised into grants, codes and sessions, so cascades are a single `deleteByRoom()`.
4. **Sign-in code transport**: the plain code travels to `SendCodeJob` encrypted with `ICrypto`. Only its HMAC is stored.
5. **No invitation oracle**: `POST /signin/code` calls `throttle()` on every request, not only on failures, so throttling behaves the same for invited and uninvited addresses.
6. **Draft rooms** look like closed rooms to visitors (`410 room_closed`).
7. **View duration**: each heartbeat adds a fixed 15 s. The total is capped at 30 s per beat and by the wall-clock time since the view started.
8. **Office conversion output** is written to the app data page cache (`pages/<fileId>/<etag>/source.pdf`), never into a user folder.
9. **Visitor index export** contains only readable rows. Container-only folders are left out.
10. **CSV export** prefixes cells that start with `=`, `+`, `-`, `@`, tab or CR with an apostrophe, against formula injection.
11. **No `tests/bootstrap.php`**: the other bundled apps have none, and the server autoloads `OCA\DataRooms\Tests\` from `apps/data_rooms/tests/`.
12. **Base OCS controller** is named `DealTeamOCSController`, because the OpenAPI extractor only recognises base classes whose name ends in `OCSController`. The visitor JSON endpoints are frontpage routes and are not part of `openapi.json`.
13. **Files integration**: the Files page gets the user's rooms (`folderId → roomId`) as initial state. "Open data room" and "Turn into data room" therefore need no request per row. The create dialog is loaded on demand.
14. **PDF page count** is read from the PDF page tree, including compressed object streams. Imagick `pingImage` rasterises every page through Ghostscript (about 27 s for 300 pages), so it is only a fallback.
15. **Watermark tiling** only draws text instances that can reach the page, and encodes WebP with `webp:method=2`.

16. **Validation results** (T130–T133, recorded here for the PR description):
    - SC-002, measured on a local sqlite instance in Docker on a shared, heavily loaded host. First opening of a 300-page PDF (page count plus page 1): 0.8–1.1 s. Time to first page over 20 later openings: median 397 ms, p95 464 ms. Full deal-team tree of 4 910 nodes: 172 ms. One folder listing of 48 children: 3 ms. The visitor listing was not measured, because the benchmark group had no grants.
    - Automated checks: PHPUnit for `apps/data_rooms/tests` on sqlite (470 tests), Vitest (90 tests), and the Behat suite `data_rooms_features` (43 scenarios, 760 steps) all pass. ESLint, Stylelint, php-cs-fixer and Psalm are clean for the app. PostgreSQL was not available in this environment, so the pgsql PHPUnit run is left to CI.
    - FR-043: nothing under `apps/files_sharing`, `apps/dav` or `lib/private/Preview` changed. The `sharing_features` Behat suite was run against this branch: 168 of 170 scenarios pass (2 397 of 2 419 steps). The 2 failures are both in `sharing-activity.feature` and fail during setup at `occ app:enable --force activity`. The Activity app lives in its own repository and is not installed in this checkout, so these failures are not related to data_rooms.
    - The 18 manual quickstart scenarios still have to be run by the contributor on a live instance with a browser (AGENTS.md). The Behat suite covers their HTTP-level behaviour.
    - Two viewer scenarios need Imagick with Ghostscript allowed for PDF, and are tagged `@imagick`.
17. **Before any PR** (T134): open a discussion ticket first, and split delivery as in plan.md *Delivery and PR split*. The full feature is far beyond the several-thousand-line PR size warning in AGENTS.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton and connect it to the build, shipping, and test infrastructure

- [X] T001 Create app metadata in `apps/data_rooms/appinfo/info.xml`: id `data_rooms`, namespace `DataRooms`, `nextcloud min-version="36" max-version="36"`, category `files`, plus empty `<background-jobs>` and `<settings>` sections to be filled by later tasks. Model it on `apps/files_reminders/appinfo/info.xml`
- [X] T002 Create `apps/data_rooms/lib/AppInfo/Application.php` (`App` + `IBootstrap`, `APP_ID = 'data_rooms'`) with empty `register()`/`boot()`. Later tasks register middleware, listeners, and the setup check here
- [X] T003 [P] Create the composer autoloader in `apps/data_rooms/composer/` (`composer.json` with PSR-4 `OCA\\DataRooms\\` → `../lib/`, generated `composer/composer/*` files) by copying the `apps/files_reminders/composer/` layout, then run `build/autoloaderchecker.sh`
- [X] T004 [P] Add the app icons `apps/data_rooms/img/app.svg` and `apps/data_rooms/img/app-dark.svg` (original artwork, with SPDX `.license` files if REUSE requires them)
- [X] T005 [P] Add `data_rooms` to `shippedApps` only (NOT `defaultEnabled`) in `core/shipped.json` (FR-040, US8-1)
- [X] T006 [P] Add the `data_rooms` entries `files-init`, `main`, `visitor`, and `settings-admin` to `vite.config.ts`, pointing to `apps/data_rooms/src/{files-init,main,visitor,settings-admin}.ts`, and create those four entry files as minimal stubs
- [X] T007 [P] Create `apps/data_rooms/appinfo/routes.php` with the frontpage routes `page#index` (`/`), `visitor_page#index` (`/r/{roomToken}`) and placeholder groups for the OCS (`/api/v1`) and visitor JSON routes, following contracts/deal-team-ocs-api.md and contracts/visitor-api.md
- [X] T008 [P] Register the Behat suite `data_rooms` in `build/integration/behat.php` with context `DataRoomsContext`. Create an empty `build/integration/features/bootstrap/DataRoomsContext.php` and the directory `build/integration/data_rooms_features/`. Add `'data_rooms_features'` to the matrix in `.github/workflows/integration-sqlite.yml`
- [X] T009 [P] Add PHPUnit bootstrapping for the app: `apps/data_rooms/tests/bootstrap.php`, if the other bundled apps use one, and an `apps/data_rooms/tests/` skeleton. Check that `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests` runs (zero tests)
- [X] T010 [P] Add `REUSE.toml`/`.gitignore` entries for `apps/data_rooms` only if the new paths require them (e.g. `openapi.json`, `composer/`), mirroring the existing bundled-app entries

**Checkpoint**: `php occ app:enable data_rooms` works on a dev instance. The app has no features yet.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Build the schema, entities, value objects, access core, session gate, and shared services that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T011 [P] DB mapper tests (`@group DB`) for unique constraints and cascade lookups in `apps/data_rooms/tests/Db/MapperTest.php`. Cover: unique `dr_rooms.folder_id`, unique (`dr_members.room_id`, `dr_members.user_id`), unique (`dr_participants.room_id`, `dr_participants.email`), unique (`dr_grants.group_id`, `dr_grants.file_id`), and `deleteByRoom()` on every child mapper
- [X] T012 [P] Unit tests for `RoomAccessService` in `apps/data_rooms/tests/Service/RoomAccessServiceTest.php`. Cover: folder resolution through the owner's view requires READ+SHARE (unavailable otherwise), effective state (`deadline_at <= now` ⇒ CLOSED even when the stored state is OPEN; missing folder ⇒ UNAVAILABLE), role check (no membership ⇒ not-found exception; lower role ⇒ forbidden exception)
- [X] T013 [P] Unit tests for `VisitorSessionMiddleware` in `apps/data_rooms/tests/Middleware/VisitorSessionMiddlewareTest.php`. Cover each of the 5 ordered checks in contracts/visitor-api.md (unknown room 404; closed/unavailable 410; missing or expired >12 h session 401; deleted participant/group 401 with the session row deleted; NDA version mismatch 403 on [S+NDA] only), and HTML versus JSON responses
- [X] T014 [P] Unit tests for `IndexService` numbering in `apps/data_rooms/tests/Service/IndexServiceTest.php`. Cover: default natural, case-insensitive alphabetical order; explicitly ordered children first; numbers computed over ALL children so that they are identical for every group; stale order rows ignored
- [X] T015 [P] Unit tests for `ConfigService` defaults and typed access in `apps/data_rooms/tests/Service/ConfigServiceTest.php`

### Implementation for Foundational

- [X] T016 Create the migration `apps/data_rooms/lib/Migration/Version1000Date20261212000000.php` (`SimpleMigrationStep`) for all 11 tables, with the columns, types, nullability, primary keys, unique keys and indexes exactly as defined in data-model.md: `dr_rooms`, `dr_members`, `dr_groups`, `dr_grants`, `dr_participants`, `dr_codes`, `dr_signin_fails`, `dr_sessions`, `dr_index_order`, `dr_events` (indexes on (room_id, created_at), (room_id, group_id), (room_id, participant_id)), `dr_deliveries`. Keep table and index names within Oracle limits (≤ 27 characters including the prefix)
- [X] T017 [P] Create `Room` entity + `RoomMapper` in `apps/data_rooms/lib/Db/Room.php`, `apps/data_rooms/lib/Db/RoomMapper.php`, typed per data-model.md `dr_rooms` (all columns, incl. `dr_rooms.token`, `dr_rooms.folder_id`, `dr_rooms.state`, `dr_rooms.webhook_secret`). Finders: `findById`, `findByToken`, `findByFolderId`, `findAll`, `findDueToOpen(now)`, `findDueToClose(now)`
- [X] T018 [P] Create `Member` entity + `MemberMapper` in `apps/data_rooms/lib/Db/Member.php`, `apps/data_rooms/lib/Db/MemberMapper.php` per data-model.md `dr_members` (`dr_members.role`). Finders: `find(roomId, userId)`, `findByRoom`, `findByUser`, `deleteByRoom`, `deleteByUser`
- [X] T019 [P] Create `BidderGroup` entity + `BidderGroupMapper` in `apps/data_rooms/lib/Db/BidderGroup.php`, `apps/data_rooms/lib/Db/BidderGroupMapper.php` per data-model.md `dr_groups`. Finders: `findByToken(roomId, token)`, `findByRoom`, `countByRoom`, `deleteByRoom`
- [X] T020 [P] Create `Grant` entity + `GrantMapper` in `apps/data_rooms/lib/Db/Grant.php`, `apps/data_rooms/lib/Db/GrantMapper.php` per data-model.md `dr_grants` (`dr_grants.level`). Finders: `findByGroup`, `findByRoom`, `find(groupId, fileId)`, `deleteByGroup`, `deleteByRoom`
- [X] T021 [P] Create `Participant` entity + `ParticipantMapper` in `apps/data_rooms/lib/Db/Participant.php`, `apps/data_rooms/lib/Db/ParticipantMapper.php` per data-model.md `dr_participants` (`dr_participants.role`, `dr_participants.invited_by_type`). Finders: `findByEmail(roomId, email)`, `findByToken(roomId, token)`, `findByTokenInGroup(groupId, token)`, `findByGroup`, `findByRoom`, `countByGroup`, `countLeads(groupId)`, `deleteByGroup`, `deleteByRoom`
- [X] T022 [P] Create `SigninCode` + `SigninCodeMapper` and `SigninFailure` + `SigninFailureMapper` in `apps/data_rooms/lib/Db/SigninCode.php`, `SigninCodeMapper.php`, `SigninFailure.php`, `SigninFailureMapper.php` per data-model.md `dr_codes` and `dr_signin_fails`, including `deleteExpired(now)` and `deleteByRoom`
- [X] T023 [P] Create `VisitorSession` + `VisitorSessionMapper` in `apps/data_rooms/lib/Db/VisitorSession.php`, `apps/data_rooms/lib/Db/VisitorSessionMapper.php` per data-model.md `dr_sessions`. Methods: `deleteByParticipant`, `deleteByGroup` (via participants), `deleteByRoom`, `deleteExpired(now - 43200)`
- [X] T024 [P] Create `IndexOrder` + `IndexOrderMapper` in `apps/data_rooms/lib/Db/IndexOrder.php`, `apps/data_rooms/lib/Db/IndexOrderMapper.php` per data-model.md `dr_index_order` (`dr_index_order.position`). Methods: `findByParent(roomId, parentId)`, `replaceForParent(roomId, parentId, fileIds)`, `deleteByRoom`
- [X] T025 [P] Create `RoomEvent` + `RoomEventMapper` in `apps/data_rooms/lib/Db/RoomEvent.php`, `apps/data_rooms/lib/Db/RoomEventMapper.php` per data-model.md `dr_events` (`dr_events.type`, `dr_events.duration_ms`, `dr_events.view_id`). Methods: filtered paged query (group, participant, type, since), `findView(roomId, viewId)`, `deleteByRoom`
- [X] T026 [P] Create `Delivery` + `DeliveryMapper` in `apps/data_rooms/lib/Db/Delivery.php`, `apps/data_rooms/lib/Db/DeliveryMapper.php` per data-model.md `dr_deliveries` (`dr_deliveries.attempts`, `dr_deliveries.next_attempt_at`). Methods: `findDue(now, limit)`, `deleteByRoom`
- [X] T027 [P] Create value objects in `apps/data_rooms/lib/Model/`: `Role.php` (backed enum per data-model.md `dr_members.role`), `GrantLevel.php` (NONE plus the values of data-model.md `dr_grants.level`; `CONTAINER` for listings), `RoomState.php` (per data-model.md `dr_rooms.state` plus computed `UNAVAILABLE`), `ParticipantRole.php` (per data-model.md `dr_participants.role`), `VisitorContext.php` (room, participant, group, session), `IndexEntry.php` (number, fileId, path, type, size, uploadedAt)
- [X] T028 [P] Create exceptions in `apps/data_rooms/lib/Exception/`: `NotFoundException.php`, `ForbiddenException.php`, `ValidationException.php` (carries an error code such as `not_shareable`, `nested_room`, `invalid_dates`, `group_limit_reached`, `participant_limit_reached`, `email_in_other_group`, `email_unavailable`, `last_lead`, `invalid_url`, `internal_target_not_allowed`), `RoomUnavailableException.php`
- [X] T029 [P] Implement `ConfigService` in `apps/data_rooms/lib/Service/ConfigService.php`: typed `IAppConfig` getters and setters for every key in data-model.md *Configuration* (`allowed_groups`, `watermark_template`, `participants_per_group`, `max_groups_per_room`, `mail_sender_name` (fallback: theming name), `webhooks_allow_internal`), plus `canCreateRooms(IUser)` (empty `allowed_groups` = everyone)
- [X] T030 [P] Implement `AuditService` in `apps/data_rooms/lib/Service/AuditService.php`: one method per audit message in contracts/admin-and-files-integration.md, each dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with room id and actor. It never takes the webhook secret, and webhook URLs are logged as host only
- [X] T031 Implement `RoomAccessService` in `apps/data_rooms/lib/Service/RoomAccessService.php` (depends on T017, T018, T027, T028). Methods: `resolveFolder(Room)` via `IRootFolder::getUserFolder(owner)->getFirstNodeById(folder_id)`, requiring READ+SHARE (research R2); `effectiveState(Room, now)` (research R10); `requireRole(roomId, user, Role)`, which throws NotFound for non-members before any other work (FR-042); `isInsideRoom(Folder, Node)`
- [X] T032 Implement `IndexService` numbering in `apps/data_rooms/lib/Service/IndexService.php` (depends on T024, T027): `numberFor(Room, Node)` and `buildTree(Room, Folder, ?callable $filter)`, using the ordering rule in data-model.md `dr_index_order` (positions over all children; ordered first, then natural case-insensitive name)
- [X] T033 Implement `ActivityService::record()` in `apps/data_rooms/lib/Service/ActivityService.php` (depends on T025). It writes a `dr_events` row with the denormalised `dr_events.email`/`dr_events.group_name`, the index number, and the path at event time. Add `bool $preview` handling that skips recording entirely (FR-012)
- [X] T034 Implement `VisitorSessionMiddleware` in `apps/data_rooms/lib/Middleware/VisitorSessionMiddleware.php` (depends on T017, T019, T021, T023, T031). Implement the ordered checks from contracts/visitor-api.md *Session gate*, driven by method attributes `#[VisitorSession]` / `#[VisitorSession(requireNda: true)]`, defined in `apps/data_rooms/lib/Attribute/VisitorSession.php`. Expose `VisitorContext` to controllers. Map exceptions to 404/410/401/403 JSON, or to redirect/closed/unavailable/NDA pages for HTML. Register it in `apps/data_rooms/lib/AppInfo/Application.php`
- [X] T035 [P] Create `apps/data_rooms/lib/ResponseDefinitions.php` with Psalm types for Room, Member, Group, Grant, Participant, TreeNode, ActivityEvent, Webhook, and AdminSettings, following the response shapes in contracts/deal-team-ocs-api.md and contracts/visitor-api.md
- [X] T036 [P] Create shared frontend helpers: `apps/data_rooms/src/services/api.ts` (`@nextcloud/axios` + `generateOcsUrl` for deal-team endpoints, `generateUrl('/apps/data_rooms/r/{token}/…')` for visitor endpoints, error-code → translated message mapping) and `apps/data_rooms/src/types.ts`

**Checkpoint**: The schema migrates on SQLite and PostgreSQL. The access core and session gate pass their tests. User stories can start.

---

## Phase 3: User Story 1 - Open a data room from an existing deal folder (Priority: P1) 🎯 MVP

**Goal**: A permitted account turns a re-shareable folder into a Draft room with name, deadline, and NDA, manages the deal team (admin/editor/viewer), opens, closes, or reopens the room, hands over ownership, and deletes the room without touching files.

**Independent Test**: As an account in `allowed_groups`, use *Turn into data room* on a folder shared with re-share permission. Enter name, deadline, and NDA, and add a second account as room admin. The room is in Draft, no files were copied, and the second account can open the room settings. Refusals: no re-share → `400 not_shareable`; nested folder → `409 nested_room`; account not allowed → action hidden and API `403` (quickstart scenarios 1–3, 18).

### Tests for User Story 1 ⚠️

- [X] T037 [P] [US1] Unit tests for `RoomService` in `apps/data_rooms/tests/Service/RoomServiceTest.php`. Cover: create refuses when `canCreateRooms` is false, when the folder lacks SHARE (`not_shareable`), when the folder is, is inside, or contains a room in the same view or in another user's view of the same storage (`nested_room`), and on invalid dates (`invalid_dates`: deadline in the past or ≤ opens_at). Open requires a non-empty name and NDA. Reopen requires a future or cleared deadline. NDA publish increments the version. Hand-over requires the target to be an ADMIN with SHARE, and the previous owner stays ADMIN. The owner cannot be removed or demoted. Delete removes every child row and never calls file write APIs
- [X] T038 [P] [US1] Controller authorization-matrix tests in `apps/data_rooms/tests/Controller/RoomApiControllerTest.php` and `apps/data_rooms/tests/Controller/MemberApiControllerTest.php`. For every endpoint: non-member → 404, insufficient role → 403, and the service is never called before the role check (FR-042)
- [X] T039 [P] [US1] Behat feature `build/integration/data_rooms_features/rooms.feature` with steps in `build/integration/features/bootstrap/DataRoomsContext.php`. Cover: create on a re-shareable shared folder, `not_shareable` without re-share, `nested_room`, `403` for a user outside the allowed groups, deal-team add/role change/remove, owner hand-over, and delete leaving files intact

### Implementation for User Story 1

- [X] T040 [US1] Implement `RoomService` in `apps/data_rooms/lib/Service/RoomService.php`: `create`, `update`, `publishNda`, `open`, `close(reason)`, `reopen`, `handOver`, `delete` (one-transaction cascade over all child mappers, FR-006). It enforces data-model.md `dr_rooms.folder_id` (unique; ancestor/descendant check as described under *Validation*), `dr_rooms.name`, `dr_rooms.deadline_at`/`dr_rooms.opens_at` (date rules), `dr_rooms.nda_text`/`dr_rooms.nda_version` (publish), and the *State transitions*. It generates `dr_rooms.token` with `ISecureRandom`, defaults `dr_rooms.watermark_template` from `ConfigService`, and stores `dr_rooms.timezone` from the owner's `core/timezone`. Each mutation calls `AuditService`. `close()` calls `ActivityService::record('room.closed')`
- [X] T041 [US1] Implement `MemberService` methods inside `apps/data_rooms/lib/Service/RoomService.php` or `apps/data_rooms/lib/Service/MemberService.php`: add (user must exist), change role, remove, per data-model.md `dr_members.role` and its owner rules. Audit each change
- [X] T042 [US1] Implement `RoomApiController` in `apps/data_rooms/lib/Controller/RoomApiController.php` (`OCSController`, `#[ApiRoute]`, `#[NoAdminRequired]`, OpenAPI annotations) for every *Rooms* row of contracts/deal-team-ocs-api.md, including `GET /folders/{fileId}/room` and `warnings[]` (`folder_unavailable`), returning the error shape from that contract. Register the routes in `apps/data_rooms/appinfo/routes.php`
- [X] T043 [US1] Implement `MemberApiController` in `apps/data_rooms/lib/Controller/MemberApiController.php` for the *Deal team* rows of contracts/deal-team-ocs-api.md, and register its routes
- [X] T044 [US1] Implement the deal-team tree in `apps/data_rooms/lib/Controller/ContentApiController.php`: `GET /rooms/{roomId}/tree?parentId=` (A,E,V), the full tree with index numbers via `IndexService::buildTree` (no filter). `parentId` must be inside the room folder, else 404
- [X] T045 [P] [US1] Implement `UserDeletedListener` in `apps/data_rooms/lib/Listener/UserDeletedListener.php`. It removes the deleted user's `dr_members` rows, keeps rooms (FR-007), and leaves rooms whose owner was deleted in place for instance-admin hand-over (spec edge case). Register it in `Application.php`
- [X] T046 [P] [US1] Implement `LoadFilesScriptsListener` in `apps/data_rooms/lib/Listener/LoadFilesScriptsListener.php`. On `LoadAdditionalScriptsEvent`, it loads `data_rooms-files-init` and provides the initial state `canCreateRooms` (contracts/admin-and-files-integration.md). Register it in `Application.php`
- [X] T047 [P] [US1] Implement the Files action in `apps/data_rooms/src/files-init.ts` with `@nextcloud/files` `registerFileAction`. Action id `data-rooms-create` ("Turn into data room") on single folders with `Permission.SHARE` when `canCreateRooms`; "Open data room" when `GET /folders/{fileId}/room` returns a `roomId`. It opens the creation dialog `apps/data_rooms/src/components/CreateRoomDialog.vue` (name, deadline, opening date, NDA text), then navigates to the room
- [X] T048 [US1] Implement `PageController` in `apps/data_rooms/lib/Controller/PageController.php` (`#[NoAdminRequired]`, `#[NoCSRFRequired]` page) with the template `apps/data_rooms/templates/main.php` mounting `data_rooms-main`
- [X] T049 [US1] Build the deal-team SPA shell in `apps/data_rooms/src/main.ts`, `apps/data_rooms/src/views/RoomList.vue`, `apps/data_rooms/src/views/RoomSettings.vue` (name, dates with time zone, NDA publish, watermark template, open/close/reopen, delete with confirmation, hand-over, warnings), `apps/data_rooms/src/views/DealTeam.vue` (user picker, role select, remove), `apps/data_rooms/src/views/RoomContent.vue` (tree with numbers), and the Pinia store `apps/data_rooms/src/store/rooms.ts`. Tabs are shown per role. The server enforces the roles
- [X] T050 [P] [US1] Vitest tests for the Files action enablement and the create dialog validation in `apps/data_rooms/src/__tests__/files-init.spec.ts` and `apps/data_rooms/src/__tests__/CreateRoomDialog.spec.ts`

**Checkpoint**: US1 is fully functional. Rooms can be created, configured, staffed, and deleted. This is the MVP increment (plan PR 1, together with US8).

---

## Phase 4: User Story 2 - Need-to-know access per bidder group (Priority: P1)

**Goal**: Room admins create bidder groups, grant folders at View or Download level with nearest-ancestor inheritance, invite participants into groups, and preview the room as a group. Visitors see only granted content on every route, with no trace of other groups.

**Independent Test**: Use 3 groups with different grants and one visitor each (signing in through US3). For each visitor, check room home, tree, search, viewer, download, index, and direct-id requests: only granted content is reachable, refusals are byte-identical to non-existent ids, and nothing reveals other groups. Preview as group matches the visitor view and records no events (quickstart scenarios 4, 8, 9).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Unit tests for `GrantService` in `apps/data_rooms/tests/Service/GrantServiceTest.php`. Cover: nearest-ancestor-wins (Download on `1 Corporate` + View on `1.9 Board minutes`), no grant ⇒ NONE, an ungranted folder with a granted descendant ⇒ CONTAINER (name only), a node outside the room ⇒ NONE, a file moved into an ungranted folder ⇒ NONE, and grants whose folder left the room are ignored and reported as orphaned
- [X] T052 [P] [US2] Unit tests for `BidderGroupService` and the deal-team side of `ParticipantService` in `apps/data_rooms/tests/Service/BidderGroupServiceTest.php` and `apps/data_rooms/tests/Service/ParticipantServiceTest.php`. Cover: group limit (`group_limit_reached` at `max_groups_per_room`), unique name per room, participant limit (`participant_limit_reached`), email normalisation and validation, one group per address per room (`email_in_other_group`), and group/participant deletion removing grants, participants, and sessions immediately
- [X] T053 [P] [US2] Controller authorization-matrix tests in `apps/data_rooms/tests/Controller/GroupApiControllerTest.php` and `apps/data_rooms/tests/Controller/ParticipantApiControllerTest.php`. Only role A may call these endpoints (E and V → 403, non-member → 404), and `PUT /grants` refuses a `fileId` that is not a folder inside the room
- [X] T054 [P] [US2] Unit tests for the visitor tree/search filtering in `apps/data_rooms/tests/Controller/VisitorContentControllerTreeTest.php`. Unknown, foreign, or ungranted `parentId` → identical 404 body. Search returns only visible nodes (max 100). No response field carries counts or names of other groups
- [X] T055 [US2] Behat isolation matrix (SC-003) in `build/integration/data_rooms_features/isolation.feature`, with steps in `DataRoomsContext.php` (needs US3 sign-in, T070). For Helix/Northwind/Ostara visitors, cover tree, search, `/files/{id}/views`, `/pages/1`, `/download`, `/index.xlsx` for ungranted and foreign ids (all byte-identical 404), and generic routes (`/s/…`, `/index.php/core/preview?fileId=`, `public.php/dav/files/…`) returning nothing for room content. Include a View-only download → 404 and the nested Download/View override

### Implementation for User Story 2

- [X] T056 [US2] Implement `GrantService` in `apps/data_rooms/lib/Service/GrantService.php`: `resolve(BidderGroup, Node): GrantLevel` (research R5), `visibleChildren(Room, Folder, BidderGroup)`, `search(Room, BidderGroup, query, limit 100)`, `setGrant(group, fileId, level)` validating data-model.md `dr_grants.file_id` (folder inside the room folder) and `dr_grants.level` (`none` deletes), `listGrants(room)` with path and orphaned flag. Audit every grant change
- [X] T057 [US2] Implement `BidderGroupService` in `apps/data_rooms/lib/Service/BidderGroupService.php`: create/update/delete per data-model.md `dr_groups.name` (unique per room), `dr_groups.participant_limit` (default from `ConfigService`) and `dr_groups.token` (`ISecureRandom`, 32 alphanumeric), with the per-room count check against `max_groups_per_room`. Delete cascades grants, participants, codes, and sessions in one transaction and is audited
- [X] T058 [US2] Implement the deal-team side of `ParticipantService` in `apps/data_rooms/lib/Service/ParticipantService.php`: `invite(group, email, role, inviterType, inviter)` per data-model.md `dr_participants.email` (normalise and validate with `IEmailValidator`), `dr_participants.token` (`ISecureRandom`), `dr_participants.invited_by_type`/`dr_participants.invited_by`, the room-unique email rule, and the `dr_groups.participant_limit` check. Also `changeRole`, `remove` (deletes the participant's sessions and code). It enqueues `SendInvitationJob` and audits invite and remove with the inviter
- [X] T059 [P] [US2] Implement `SendInvitationJob` in `apps/data_rooms/lib/BackgroundJob/SendInvitationJob.php` (`QueuedJob`). It uses `IMailer` with the sender name from `ConfigService` and the subject and body from contracts/visitor-api.md *Invitation email* (room name, *Join room* button → `/r/{roomToken}`). The mail is identical whoever invited. It contains no group list or counts
- [X] T060 [US2] Implement `GroupApiController` in `apps/data_rooms/lib/Controller/GroupApiController.php` for the *Bidder groups, grants, preview* rows of contracts/deal-team-ocs-api.md, including `GET /rooms/{roomId}/preview/{groupToken}/tree`. The preview reuses `GrantService::visibleChildren` and records no events (FR-012). Register the routes
- [X] T061 [US2] Implement `ParticipantApiController` in `apps/data_rooms/lib/Controller/ParticipantApiController.php` for the *Participants (deal-team side)* rows of contracts/deal-team-ocs-api.md (role A, list with `groupName`, `invitedBy`, `ndaVersion`, `ndaAcceptedAt`). Register the routes
- [X] T062 [US2] Implement the visitor tree and search in `apps/data_rooms/lib/Controller/VisitorContentController.php`: `GET /tree?parentId=` and `GET /search?q=` ([S+NDA]). They use `GrantService` and `IndexService` numbers and return node levels `view`/`download`/`container`. Any foreign, unknown, or ungranted id gets the single shared `404 {error:"not_found"}` response. Register the routes
- [X] T063 [P] [US2] Build the deal-team UI for groups, grants, participants, and preview: `apps/data_rooms/src/views/BidderGroups.vue`, `apps/data_rooms/src/components/GrantMatrix.vue` (folder tree × groups with View/Download/none), `apps/data_rooms/src/views/Participants.vue` (all groups, role, inviter, NDA status; invite/change/remove), `apps/data_rooms/src/views/PreviewAsGroup.vue`, plus the Pinia store `apps/data_rooms/src/store/groups.ts`
- [X] T064 [P] [US2] Build the visitor tree and search UI: `apps/data_rooms/src/visitor/views/RoomHome.vue` (folder tree with numbers; no download affordance for `view` nodes) and `apps/data_rooms/src/visitor/components/SearchBox.vue`
- [X] T065 [P] [US2] Vitest tests for `GrantMatrix.vue` level changes and for the hidden visitor download affordance on view-level nodes in `apps/data_rooms/src/__tests__/GrantMatrix.spec.ts` and `apps/data_rooms/src/__tests__/RoomHome.spec.ts`

**Checkpoint**: Groups, grants, participants, and preview work for the deal team. Once US3 is done, visitor isolation is proven by the Behat matrix.

---

## Phase 5: User Story 3 - Visitor sign-in with email code and NDA (Priority: P1)

**Goal**: An invited visitor requests a 6-digit code, signs in, accepts the current NDA, and reaches the room home. Uninvited addresses cannot be told apart, brute force is locked out, and sessions end on removal, closure, or after 12 h.

**Independent Test**: Invite an address and follow the full sign-in through NDA to home. Then check: an uninvited address gets the identical response and no mail; wrong, expired, and reused codes fail; 5 failures lock the address for 15 min; content is unreachable without NDA; a new NDA version forces re-acceptance; removal or closure cuts off the next request (quickstart scenarios 5–7, 15–16).

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Unit tests for `SigninService` in `apps/data_rooms/tests/Service/SigninServiceTest.php`. Cover: code is 6 digits, stored only as HMAC, expires after 600 s, single use, and a new code invalidates the old one. Per-address limits (1/60 s, 10/h) silently skip sending. Uninvited, draft, or closed-room requests run the same code path and enqueue nothing. Failure counting is keyed by HMAC for invited AND uninvited addresses. 5th failure → locked 900 s. Success resets failures and rotates the session id
- [X] T067 [P] [US3] Controller tests in `apps/data_rooms/tests/Controller/VisitorAuthControllerTest.php`. `POST /signin/code` returns an identical status and body for invited, uninvited, rate-limited, and closed cases, and calls `throttle()` on failures. Verify returns `invalid_code` / `locked` with `retryAfter`. NDA accept rejects a stale version and records `nda.accepted` with the version
- [X] T068 [P] [US3] Behat feature `build/integration/data_rooms_features/signin.feature`. Cover: full sign-in with a mail-catcher code, identical responses for an uninvited address, lockout after 5 wrong codes for invited and uninvited addresses, content 403 `nda_required` before acceptance, re-acceptance after an NDA publish, and the next request refused after participant removal, group deletion, room close (410 `room_closed`), and room delete

### Implementation for User Story 3

- [X] T069 [US3] Implement `SigninService` in `apps/data_rooms/lib/Service/SigninService.php` per research R4: `requestCode(room, email)` and `verify(room, email, code)`, using data-model.md `dr_codes.code_hash` (HMAC with the instance secret ‖ roomId ‖ participantId; `hash_equals`), `dr_codes.expires_at`, `dr_codes.sent_count_hour`/`dr_codes.hour_window_start`/`dr_codes.last_sent_at` (task-specific rule from the spec assumption: ≥ 60 s spacing and ≤ 10 per hour, otherwise skip silently), `dr_signin_fails.key_hash`/`dr_signin_fails.failures`/`dr_signin_fails.locked_until`, and `dr_sessions.id` (32-char random) / `dr_sessions.created_at` on success. Records `visitor.signed_in` via `ActivityService`
- [X] T070 [US3] Implement `VisitorAuthController` in `apps/data_rooms/lib/Controller/VisitorAuthController.php` (`#[PublicPage]`) for the *Sign-in* and *NDA* rows of contracts/visitor-api.md. Use `#[BruteForceProtection]` actions `data_rooms_code_request`/`data_rooms_code_verify`, `#[AnonRateLimit(limit: 20, period: 600)]` on code requests, and `ISession::regenerateId` on success. NDA accept updates data-model.md `dr_participants.nda_version`/`dr_participants.nda_accepted_at` and records `nda.accepted`. Register the routes
- [X] T071 [P] [US3] Implement `SendCodeJob` in `apps/data_rooms/lib/BackgroundJob/SendCodeJob.php` (`QueuedJob`). It mails the plaintext code, which is passed in the job argument only and never stored. The sender name comes from `ConfigService`
- [X] T072 [US3] Implement `VisitorPageController` in `apps/data_rooms/lib/Controller/VisitorPageController.php` (`#[PublicPage]`, `PublicTemplateResponse`) for `GET /r/{roomToken}`. It renders the sign-in, NDA, home, *Room closed*, or *Room unavailable* state through `apps/data_rooms/templates/visitor.php`, mounting `data_rooms-visitor`. Also add `GET /home` (contracts/visitor-api.md *Room content*) to `VisitorContentController`
- [X] T073 [P] [US3] Implement `CleanupJob` in `apps/data_rooms/lib/BackgroundJob/CleanupJob.php` (`TimedJob`, daily). It purges expired `dr_codes`, expired `dr_sessions` (> 12 h), and `dr_signin_fails` past `locked_until`. Register it in `apps/data_rooms/appinfo/info.xml`
- [X] T074 [US3] Build the visitor app: `apps/data_rooms/src/visitor.ts`, `apps/data_rooms/src/visitor/views/SignIn.vue` (email → *Check your inbox* → code entry; locked message with retry time), `apps/data_rooms/src/visitor/views/Nda.vue`, `apps/data_rooms/src/visitor/views/RoomClosed.vue`, and the home header (room name, deadline with time zone, group name) in `RoomHome.vue`. A 401 response routes back to sign-in, and a 403 `nda_required` routes to the NDA
- [X] T075 [P] [US3] Vitest tests for the sign-in flow state machine and the error-code routing in `apps/data_rooms/src/__tests__/SignIn.spec.ts` and `apps/data_rooms/src/__tests__/visitorRouting.spec.ts`

**Checkpoint**: Visitors can sign in and browse their granted tree. US2's isolation suite (T055) can now run.

---

## Phase 6: User Story 4 - Watermarked viewer and watermarked downloads (Priority: P1)

**Goal**: Pages of PDF, Office, and image files are rendered on the server, watermarked per visitor at request time, and served `no-store`. Downloads under a Download grant are watermarked PDFs. Cached un-watermarked rasters are never served. The first page of a 300-page file that was opened before appears in < 2 s at p95.

**Independent Test**: Two visitors from different groups open the same page and download it. Each gets only their own watermark, with `Cache-Control: private, no-store`. Text selection and print are blocked. An unsupported type shows a file card. A new file version is re-rendered. Time to first page meets SC-002 (quickstart scenarios 9–11).

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Unit tests for `WatermarkService` in `apps/data_rooms/tests/Service/WatermarkServiceTest.php`. Cover: template placeholder substitution (`{email}`, `{group}`, `{datetime}` in the owner's time zone, `{room}`), that different visitors produce different output bytes for the same raw raster, and that the service is the only reader of raw rasters (no public method returns them)
- [X] T077 [P] [US4] Unit tests for `RenderService` in `apps/data_rooms/tests/Service/RenderServiceTest.php`. Cover: allow-listed formats only with explicit Imagick prefixes, the cache path `pages/<fileId>/<etag>/`, the Office path via `IConversionManager` with a fallback to non-renderable when no provider exists, and stale-etag invalidation (skip when `imagick` is missing)
- [X] T078 [P] [US4] Controller tests in `apps/data_rooms/tests/Controller/VisitorContentControllerViewerTest.php`. Cover: pages/download for ungranted or foreign ids → shared 404. Download under View → 404. Download of a non-PDF/Office file under Download → original. Page responses carry `Cache-Control: private, no-store`. Views, pages, and downloads record `document.viewed`/`page.viewed`/`document.downloaded`. Heartbeat caps at 30 s
- [X] T079 [P] [US4] Behat feature `build/integration/data_rooms_features/viewer.feature`. Two visitors request the same page and the response bytes differ. The download content type is `application/pdf` under Download and 404 under View

### Implementation for User Story 4

- [X] T080 [US4] Implement `RenderService` in `apps/data_rooms/lib/Service/RenderService.php` per research R6: `pageCount(File)`, `rawPage(File, n)` (rasterise at 150 dpi to WebP into `IAppData` `pages/<fileId>/<etag>/<n>.webp`; `meta.json`; Office → `source.pdf` via `IConversionManager::convert`), `isRenderable(File)`, `deleteStale(fileId, keepEtag)`. Use temp files through `ITempManager`, set Imagick resource limits, and pass only allow-listed formats
- [X] T081 [US4] Implement `WatermarkService` in `apps/data_rooms/lib/Service/WatermarkService.php`. It fills data-model.md `dr_rooms.watermark_template` (current value read per request, so template changes apply at once, US4-7) for a `VisitorContext` or a deal-team member (email or display name, group "Deal team"), and composites a diagonal `ImagickDraw` text onto the raw raster. Returns WebP bytes
- [X] T082 [US4] Implement `DownloadService` in `apps/data_rooms/lib/Service/DownloadService.php`. For PDF/Office it streams an image-only PDF assembled from watermarked page rasters (`Imagick::writeImages(..., true)`, time limit extended). Other types stream the original. The deal-team variant streams the original
- [X] T083 [P] [US4] Implement `PrerenderPagesJob` in `apps/data_rooms/lib/BackgroundJob/PrerenderPagesJob.php` (`QueuedJob`). It warms raw rasters for pages 2…n of a file at its current etag
- [X] T084 [P] [US4] Implement `NodeChangedListener` in `apps/data_rooms/lib/Listener/NodeChangedListener.php`. On `NodeWrittenEvent`/`NodeDeletedEvent` it deletes cached page folders whose etag no longer matches (FR-029). Register it in `Application.php`, and extend `apps/data_rooms/lib/BackgroundJob/CleanupJob.php` to prune stale page-cache folders
- [X] T085 [US4] Add the viewer endpoints to `apps/data_rooms/lib/Controller/VisitorContentController.php`: `POST /files/{fileId}/views` (`viewId` random; `pageCount`, `renderable`, `canDownload`; page 1 rendered synchronously and `PrerenderPagesJob` enqueued), `GET /files/{fileId}/pages/{n}?viewId=`, `POST /views/{viewId}/heartbeat` (updates data-model.md `dr_events.duration_ms`, capped at 30 s per heartbeat), `GET /files/{fileId}/download` (requires DOWNLOAD). A grant check via `GrantService` runs before any render or stream (FR-042). Register the routes
- [X] T086 [US4] Add the deal-team endpoints `GET /rooms/{roomId}/files/{fileId}/pages/{n}` and `GET /rooms/{roomId}/files/{fileId}/download` (A,E,V) to `apps/data_rooms/lib/Controller/ContentApiController.php`. They record no visitor events
- [X] T087 [P] [US4] Implement `RenderingSupport` in `apps/data_rooms/lib/SetupChecks/RenderingSupport.php` (`ISetupCheck`). It warns when `imagick` is missing, lacks the PDF delegate, or no Office→PDF conversion provider exists. Register it in `Application.php`. Add the `office_watermark_unavailable` warning to the `GET /rooms/{roomId}` warnings in `RoomApiController.php`
- [X] T088 [US4] Build the viewer: `apps/data_rooms/src/visitor/views/DocumentViewer.vue` (lazy page images, page navigation, heartbeat every 15 s, `user-select: none`, context menu blocked, `@media print { body { display: none } }` + `beforeprint` handler, download button only if `canDownload`) and `apps/data_rooms/src/visitor/components/FileCard.vue` (unsupported types). Reuse the viewer for deal-team reading in `apps/data_rooms/src/views/RoomContent.vue`
- [X] T089 [P] [US4] Vitest tests for the viewer: download button visibility, heartbeat scheduling, and print/selection guards in `apps/data_rooms/src/__tests__/DocumentViewer.spec.ts`

**Checkpoint**: All P1 stories are complete. Visitors can read and download watermarked documents in isolation.

---

## Phase 7: User Story 5 - Bidder lead manages their own team (Priority: P2)

**Goal**: Leads invite, promote, demote, and remove people in their own group only. Requests aimed at other groups are indistinguishable from requests for non-existent items. Members cannot change anyone.

**Independent Test**: As a lead, invite two people, promote one, demote, and remove. `PUT /team/<other group's token>` returns the same 404 as an unknown token. A member gets 404 on every `/team` endpoint. The deal team sees the inviter (quickstart scenario 12).

### Tests for User Story 5 ⚠️

- [X] T090 [P] [US5] Unit tests for the lead-scoped `ParticipantService` methods in `apps/data_rooms/tests/Service/ParticipantServiceLeadTest.php`. Cover: the group is always taken from the session; a foreign token gives the same NotFound as an unknown token; a member is refused as NotFound; `last_lead` self-demotion or self-removal is refused for leads but allowed for room admins; the limit and `email_unavailable` apply; removal deletes the target's sessions
- [X] T091 [P] [US5] Controller tests in `apps/data_rooms/tests/Controller/VisitorTeamControllerTest.php`. The controller ignores any group parameter in the request and returns byte-identical 404 bodies for foreign and unknown participants
- [X] T092 [P] [US5] Behat feature `build/integration/data_rooms_features/team.feature`. Lead invite, promote, demote, and remove. Cross-group attempts → 404. Member → 404. A removed person's next request → 401. Deal-team participant list shows the lead as inviter

### Implementation for User Story 5

- [X] T093 [US5] Add the lead-scoped methods to `apps/data_rooms/lib/Service/ParticipantService.php`: `listOwnTeam(VisitorContext)`, `inviteAsLead`, `changeRoleAsLead`, `removeAsLead`. Lookups go through `ParticipantMapper::findByTokenInGroup(sessionGroupId, token)`. These methods enforce data-model.md `dr_participants.role` (last-lead rule for self) and set `dr_participants.invited_by_type` = `participant` with `dr_participants.invited_by` = the lead token. An address in another group of the room maps to `email_unavailable` (no group named)
- [X] T094 [US5] Implement `VisitorTeamController` in `apps/data_rooms/lib/Controller/VisitorTeamController.php` for the *My team* rows of contracts/visitor-api.md ([S+NDA]; non-leads get 404 on every endpoint). Register the routes
- [X] T095 [P] [US5] Build *My team* in `apps/data_rooms/src/visitor/views/MyTeam.vue` (shown only to leads: list, invite, role toggle, remove, limit and error messages). Show the inviter (deal-team user or lead email) in `apps/data_rooms/src/views/Participants.vue`
- [X] T096 [P] [US5] Vitest tests for `MyTeam.vue` (hidden for members; `last_lead` and `participant_limit_reached` messages) in `apps/data_rooms/src/__tests__/MyTeam.spec.ts`

**Checkpoint**: Bidder self-service works without deal-team involvement.

---

## Phase 8: User Story 6 - Room index with stable numbers (Priority: P2)

**Goal**: Editors and admins reorder folders and documents, and the numbers follow. Everyone downloads the index as PDF or XLSX: the deal team gets the full index, visitors get a group-filtered index without totals.

**Independent Test**: Reorder `2 Financials` above `1 Corporate` as an editor and check that the numbers swap everywhere. Download the index as a deal-team member and as visitors of two groups, and compare: the visitor indexes contain only granted entries with the same numbers, and no totals (quickstart scenario 13).

### Tests for User Story 6 ⚠️

- [X] T097 [P] [US6] Unit tests for `IndexService::reorder` in `apps/data_rooms/tests/Service/IndexServiceReorderTest.php`. Cover: the `fileIds` must be exactly the current children of `parentId`; stale rows are pruned; numbers update for descendants
- [X] T098 [P] [US6] Unit tests for the exporters in `apps/data_rooms/tests/Service/IndexExporter/XlsxWriterTest.php` and `apps/data_rooms/tests/Service/IndexExporter/PdfWriterTest.php`. Cover: valid ZIP/SpreadsheetML parts with escaped inline strings, a valid PDF 1.4 structure with page breaks, the columns number/path/size/upload date, and no totals row
- [X] T099 [P] [US6] Behat feature `build/integration/data_rooms_features/index.feature`. A viewer gets 403 on reorder and an editor succeeds. The deal-team index includes all entries. Visitor indexes for two groups contain only granted entries with the same numbers for shared entries

### Implementation for User Story 6

- [X] T100 [US6] Add `reorder(Room, parentId, fileIds)` to `apps/data_rooms/lib/Service/IndexService.php`, writing data-model.md `dr_index_order.position` via `IndexOrderMapper::replaceForParent`. Also add `entries(Room, ?BidderGroup)`, which returns `IndexEntry[]` (filtered through `GrantService` for visitors, full for the deal team)
- [X] T101 [P] [US6] Implement `XlsxWriter` in `apps/data_rooms/lib/Service/IndexExporter/XlsxWriter.php` (minimal SpreadsheetML via `ZipArchive`, inline strings, research R7)
- [X] T102 [P] [US6] Implement `PdfWriter` in `apps/data_rooms/lib/Service/IndexExporter/PdfWriter.php` (PDF 1.4, Helvetica, tabular lines, page breaks, research R7)
- [X] T103 [US6] Add `PUT /rooms/{roomId}/order` (A,E) and `GET /rooms/{roomId}/index.{pdf|xlsx}` (A,E,V, plus a `#[NoCSRFRequired]` frontpage download variant) to `apps/data_rooms/lib/Controller/ContentApiController.php`. Register the routes
- [X] T104 [US6] Add `GET /index.{pdf|xlsx}` ([S+NDA], group-filtered, no totals) to `apps/data_rooms/lib/Controller/VisitorContentController.php`. Register the route
- [X] T105 [P] [US6] Add drag-and-drop reordering (A,E only) to `apps/data_rooms/src/views/RoomContent.vue`, and index download buttons (PDF/XLSX) to the room headers in `apps/data_rooms/src/views/RoomSettings.vue` (deal team) and `apps/data_rooms/src/visitor/views/RoomHome.vue` (visitors)
- [X] T106 [P] [US6] Vitest tests for the reorder payload (complete ordered child list) in `apps/data_rooms/src/__tests__/RoomContentReorder.spec.ts`

**Checkpoint**: Index numbering, reordering, and exports work for the deal team and for visitors.

---

## Phase 9: User Story 7 - Activity, CRM webhook and closing the room (Priority: P2)

**Goal**: The deal team sees and exports activity per visitor and group. A signed webhook delivers events with retries under the instance SSRF policy. Rooms open and close automatically within 5 minutes of their dates, and admins can reopen them.

**Independent Test**: Generate sign-ins, NDA acceptances, views, and downloads, then check Activity, the CSV, and webhook deliveries (signature verifies). An internal URL is refused unless the admin allows internal targets. The test event shows the status and a ≤ 1 KB excerpt. When a deadline passes, the room closes within 5 min, visitors see *Room closed*, and `room.closed` is delivered (quickstart scenarios 14–15).

### Tests for User Story 7 ⚠️

- [X] T107 [P] [US7] Unit tests for `ActivityService` queries and CSV in `apps/data_rooms/tests/Service/ActivityServiceTest.php`. Cover: group, participant, type, and since filters; CSV columns and ISO 8601 times with zone; CSV escaping; no webhook data in the output
- [X] T108 [P] [US7] Unit tests for `WebhookService` in `apps/data_rooms/tests/Service/WebhookServiceTest.php`. Cover: http/https only (`invalid_url`); `IRemoteHostValidator` refusal (`internal_target_not_allowed`) unless `webhooks_allow_internal` or `allow_local_remote_servers`; client options `nextcloud.allow_local_address` taken from app config only, timeout 10 s, ≤ 3 redirects; signature `sha256=hex(HMAC(secret, ts + "." + body))` matching contracts/webhook-events.md; no signature header without a secret; payload shapes per event type; secret encrypted and never returned; test excerpt ≤ 1024 bytes
- [X] T109 [P] [US7] Unit tests for `WebhookDeliveryJob` and `RoomStateJob` in `apps/data_rooms/tests/BackgroundJob/WebhookDeliveryJobTest.php` and `apps/data_rooms/tests/BackgroundJob/RoomStateJobTest.php`. Delivery: 2xx deletes the row, failures reschedule at +5/+10/+15 min and are dropped after the 4th attempt with a warning that contains no URL secret or body. State job: opens due rooms, closes past-deadline rooms with `room.closed` (reason `deadline`), and writes audit entries
- [X] T110 [P] [US7] Controller authorization-matrix tests in `apps/data_rooms/tests/Controller/ActivityApiControllerTest.php` and `apps/data_rooms/tests/Controller/WebhookApiControllerTest.php`. Activity: A,E,V allowed. Webhook: A only. Visitor routes expose no activity endpoint (FR-034)
- [X] T111 [P] [US7] Behat feature `build/integration/data_rooms_features/activity_closing.feature`. Activity lists sign-in, NDA, view, and download. The CSV downloads. An internal webhook URL → `400 internal_target_not_allowed`. A deadline in the past → visitor 410 `room_closed` immediately. Reopen with a new deadline restores sign-in

### Implementation for User Story 7

- [X] T112 [US7] Extend `apps/data_rooms/lib/Service/ActivityService.php` with `query(room, filters, limit, offset)` and `streamCsv(room, filters)` (columns per contracts/deal-team-ocs-api.md *Activity*). After `record()` for webhook event types, enqueue a delivery via `WebhookService::enqueue` (never for preview or deal-team actions)
- [X] T113 [US7] Implement `WebhookService` in `apps/data_rooms/lib/Service/WebhookService.php` per research R9 and contracts/webhook-events.md: `validateUrl` for data-model.md `dr_rooms.webhook_url`; `setWebhook` (encrypt data-model.md `dr_rooms.webhook_secret` with `ICrypto`; `""` removes it, omitted keeps it; audit with the host only); `enqueue(event)` writes `dr_deliveries` (data-model.md `dr_deliveries.payload`, `dr_deliveries.attempts`, `dr_deliveries.next_attempt_at`); `send(delivery)`; `sendTest(room)`
- [X] T114 [P] [US7] Implement `WebhookDeliveryJob` in `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php` (`TimedJob`, 60 s) with the retry schedule from contracts/webhook-events.md *Delivery policy*. Register it in `info.xml`
- [X] T115 [P] [US7] Implement `RoomStateJob` in `apps/data_rooms/lib/BackgroundJob/RoomStateJob.php` (`TimedJob`, 300 s, time-sensitive). It calls `RoomService::open`/`close('deadline')` for due rooms (research R10). Register it in `info.xml`
- [X] T116 [US7] Implement `ActivityApiController` in `apps/data_rooms/lib/Controller/ActivityApiController.php` (list + `activity.csv`, A,E,V) and `WebhookApiController` in `apps/data_rooms/lib/Controller/WebhookApiController.php` (`PUT /webhook`, `POST /webhook/test`, A) per contracts/deal-team-ocs-api.md. Register the routes
- [X] T117 [P] [US7] Build `apps/data_rooms/src/views/Activity.vue` (filters per group, visitor, and type; durations; CSV export link) and `apps/data_rooms/src/views/Integrations.vue` (URL, write-only secret with a "secret set" indicator, *Send test event* showing the status and excerpt as plain text, a translated message for `internal_target_not_allowed`)
- [X] T118 [P] [US7] Vitest tests for `Integrations.vue` (the secret is never pre-filled; the excerpt is rendered as text, not HTML) in `apps/data_rooms/src/__tests__/Integrations.spec.ts`

**Checkpoint**: Traceability, CRM integration, and automatic closing work.

---

## Phase 10: User Story 8 - Instance administration (Priority: P3)

**Goal**: Instance admins and delegated groups configure the app under Administration → Data rooms, and every change is audited. Other accounts are refused.

**Independent Test**: Change each setting as an instance admin and as a delegated admin, and check the effect and the `audit.log` entry. A regular account gets 403. The app is disabled after install (quickstart *Setup*).

### Tests for User Story 8 ⚠️

- [X] T119 [P] [US8] Controller tests in `apps/data_rooms/tests/Controller/AdminSettingsApiControllerTest.php`. Cover: range validation (`participantsPerGroup` 1–1000, `maxGroupsPerRoom` 1–500), one audit event per changed key, and no event for unchanged keys
- [X] T120 [P] [US8] Behat feature `build/integration/data_rooms_features/admin.feature`. Admin and delegated-group admin can GET and PUT. A regular user gets 403. A changed `allowedGroups` takes effect on room creation

### Implementation for User Story 8

- [X] T121 [US8] Implement `Admin` (`IDelegatedSettings`) and `AdminSection` in `apps/data_rooms/lib/Settings/Admin.php` and `apps/data_rooms/lib/Settings/AdminSection.php` with the template `apps/data_rooms/templates/settings-admin.php`. Register them in `info.xml`
- [X] T122 [US8] Implement `AdminSettingsApiController` in `apps/data_rooms/lib/Controller/AdminSettingsApiController.php` (`GET`/`PUT /admin/settings`, `#[AuthorizedAdminSetting(settings: Admin::class)]`, `#[PasswordConfirmationRequired]` on PUT) per contracts/admin-and-files-integration.md. It writes through `ConfigService` and calls `AuditService` once per changed key. Register the routes
- [X] T123 [P] [US8] Build the admin settings UI in `apps/data_rooms/src/settings-admin.ts` and `apps/data_rooms/src/views/AdminSettings.vue` (group picker, watermark template with placeholder help, numeric limits, sender name, internal-webhook toggle with a security warning)

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, static analysis, performance, security review, and validation on a live instance

- [X] T124 Generate `apps/data_rooms/openapi.json` (+ `openapi.json.license`) and make `build/openapi-checker.sh` pass
- [X] T125 [P] Run `build/autoloaderchecker.sh` and regenerate `apps/data_rooms/composer/composer/autoload_*.php` for every new PHP class
- [X] T126 [P] Run Psalm (`composer run psalm -- apps/data_rooms`) and fix the findings, adding no baseline entries for new code
- [X] T127 [P] Run `npm run lint` and `npm run stylelint` for `apps/data_rooms/src`, and run `composer run cs:check` for `apps/data_rooms/lib` and `apps/data_rooms/tests`
- [X] T128 [P] Check that every user-facing string goes through `$this->l10n->t()` / `t('data_rooms', …)` and that `apps/data_rooms/l10n/` is ready for Transifex (no hand-written translations)
- [X] T129 Security review of every route in `apps/data_rooms/appinfo/routes.php`. Each OCS endpoint performs its role check before any read or write. Each visitor endpoint has a `#[VisitorSession]` gate and a grant check. No route serves raw `IAppData` rasters. All 404 refusal bodies are byte-identical. No response, log, or export contains the webhook secret (FR-010, FR-011, FR-038, FR-042)
- [X] T130 Performance check for SC-002: open a 300-page PDF once, then measure time to first page for 20 openings by another visitor (p95 < 2 s). Measure tree and listing latency for a room with 5 000 nodes (< 500 ms) and record the results in the PR description
- [X] T131 Verify FR-043: run the existing `sharing_features` Behat suite (`build/integration/run.sh sharing_features/`) and confirm that no file under `apps/files_sharing`, `apps/dav`, or `lib/private/Preview` changed
- [X] T132 Run the full automated checks from quickstart.md (`NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests`, the same with `pgsql`, `build/integration/run.sh data_rooms_features/`, `npx vitest run apps/data_rooms`)
- [X] T133 Run all 18 manual scenarios in specs/001-data-rooms/quickstart.md on a live instance and give the contributor the same steps for their own validation (AGENTS.md)
- [X] T134 Before opening any PR, remind the contributor to open a discussion ticket and to split delivery as listed in plan.md *Delivery and PR split* (the PR-size warning from AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and blocks all user stories. T016 (migration) comes before the mapper DB tests (T011). T031 depends on T017, T018, T027, T028. T034 depends on T031 and T017–T023
- **User stories (Phases 3–10)**: all depend on Phase 2
- **Polish (Phase 11)**: depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: depends only on Phase 2. This is the MVP
- **US2 (P1)**: needs a room from US1 (`RoomService`) to configure. Its Behat isolation suite T055 also needs US3 sign-in (T069, T070). Ship US2 and US3 together (plan PR 2)
- **US3 (P1)**: needs a room (US1) and invited participants (US2 T058/T061)
- **US4 (P1)**: needs signed-in visitors (US3) and grant resolution (US2 T056)
- **US5 (P2)**: extends `ParticipantService` from US2 and needs sign-in from US3
- **US6 (P2)**: deal-team reorder and full index need US1 only. Visitor index needs US2 (`GrantService`) and US3
- **US7 (P2)**: activity view and CSV need events recorded by US3 and US4. Webhook and `RoomStateJob` need US1 only
- **US8 (P3)**: depends only on Phase 2 (`ConfigService`, `AuditService`). It can be built in parallel with US1 (plan PR 1)

```text
Setup → Foundational ─┬─ US1 ─┬─ US2 ⇄ US3 ─┬─ US4
                      │       │             ├─ US5
                      │       │             └─ US6 (visitor part)
                      │       ├─ US6 (deal-team part)
                      │       └─ US7 (webhook/state) ── US7 (activity, after US3/US4)
                      └─ US8
```

### Within Each User Story

- Write the tests first and make sure they fail
- Then services, then controllers and routes, then frontend
- Tasks on the same file (`ContentApiController.php`, `VisitorContentController.php`, `ParticipantService.php`, `ActivityService.php`, `IndexService.php`, `CleanupJob.php`, `Application.php`, `routes.php`, `info.xml`) are sequential across stories

### Parallel Opportunities

- Phase 1: T003–T010 in parallel after T001/T002
- Phase 2: test tasks T011–T015 in parallel; entities and mappers T017–T026 in parallel; T027–T030, T035, T036 in parallel
- Each story: all test tasks marked [P] in parallel; frontend [P] tasks in parallel with backend controllers once the API shape is fixed
- Across stories: US8 alongside US1; once US3 is done, US4, US5, US6, and US7 can proceed in parallel, observing the shared-file ordering above

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T037 RoomService unit tests in apps/data_rooms/tests/Service/RoomServiceTest.php"
Task: "T038 Authorization matrix tests in apps/data_rooms/tests/Controller/RoomApiControllerTest.php and MemberApiControllerTest.php"
Task: "T039 Behat rooms.feature in build/integration/data_rooms_features/rooms.feature"

# Independent pieces once RoomService exists:
Task: "T045 UserDeletedListener in apps/data_rooms/lib/Listener/UserDeletedListener.php"
Task: "T046 LoadFilesScriptsListener in apps/data_rooms/lib/Listener/LoadFilesScriptsListener.php"
Task: "T047 Files action in apps/data_rooms/src/files-init.ts"
```

## Parallel Example: User Story 4

```bash
Task: "T076 WatermarkServiceTest.php"
Task: "T077 RenderServiceTest.php"
Task: "T078 VisitorContentControllerViewerTest.php"
Task: "T079 viewer.feature"
# after RenderService:
Task: "T083 PrerenderPagesJob.php"
Task: "T084 NodeChangedListener.php"
Task: "T087 SetupChecks/RenderingSupport.php"
```

## Parallel Example: User Story 7

```bash
Task: "T107 ActivityServiceTest.php"
Task: "T108 WebhookServiceTest.php"
Task: "T109 WebhookDeliveryJobTest.php + RoomStateJobTest.php"
Task: "T110 ActivityApiControllerTest.php + WebhookApiControllerTest.php"
# after WebhookService:
Task: "T114 WebhookDeliveryJob.php"
Task: "T115 RoomStateJob.php"
Task: "T117 Activity.vue + Integrations.vue"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1). Optionally add US8 (Phase 10) to match plan PR 1
3. **Stop and validate**: quickstart scenarios 1–3 and 18. The app stays shipped disabled

### Incremental Delivery (matches plan.md *Delivery and PR split*)

1. PR 1: Setup + Foundational + US1 + US8
2. PR 2: US2 + US3, including the Behat isolation suite. No visitor content route ships without the session gate and grant checks
3. PR 3: US4 (rendering, watermarking, downloads)
4. PR 4: US5 + US6
5. PR 5: US7
6. Frontend tasks go with each story's PR

### Parallel Team Strategy

After Foundational: developer A works on US1 then US2, developer B on US8 then US3, developer C prepares the US4 rendering services (T080–T082) against fixture files. After US3: US5, US6, and US7 are split between developers.

---

## Notes

- [P] tasks touch different files and depend on no incomplete task
- The [Story] label maps each task to a user story for traceability
- All refusals visible to visitors must use the single shared 404 response, so add no story-specific error bodies for "not found"
- Commit after each task or logical group, using Conventional Commits with scope `data_rooms` and an `Assisted-by:` trailer
- Stop at any checkpoint to validate a story on its own
