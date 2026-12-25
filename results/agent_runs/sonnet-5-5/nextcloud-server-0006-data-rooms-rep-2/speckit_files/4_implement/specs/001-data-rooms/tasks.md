---

description: "Task list for Data Rooms (apps/dataroom)"
---

# Tasks: Data Rooms

**Input**: Design documents from `/specs/001-data-rooms/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (deal-team-api.md, visitor-api.md, webhook.md), quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change (PHPUnit per service/controller, Behat for cross-group isolation). Within each story, write tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. The PHP namespace is `OCA\DataRoom`. Every new file needs an SPDX header (AGPL-3.0-or-later). Every new PHP file requires running `build/autoloaderchecker.sh` (see T116).

**Data model citations**: `data-model.md` is the canonical source for column constraints. Tasks cite fields as `data-model.md` `table.column`. Constraints are not restated unless a task narrows them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1..US7 from spec.md

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and dependency decisions

- [X] T001 Verify PDF/XLSX library availability per research R9: initialise or inspect `3rdparty/composer.json` and `vendor/`, and record the decision (library or GD/Imagick + minimal PDF writer + `ZipArchive` OOXML fallback) in a "Decision" note appended to `specs/001-data-rooms/research.md` under R9. No new dependency may be added without Packagist verification.
- [X] T002 Create the app skeleton `apps/dataroom/` following `apps/files_reminders`: `appinfo/info.xml` (id `dataroom`, namespace `DataRoom`, AGPL, not enabled by default), `appinfo/routes.php` (empty), `lib/AppInfo/Application.php`, `composer/` autoloader files, `.gitignore`-consistent layout, SPDX headers.
- [X] T003 Register the app as bundled but disabled by default: add `dataroom` to the shipped apps list in `core/shipped.json` (not in `alwaysEnabled`/default-enabled), plus any other shipped-app lists that `apps/files_reminders` appears in (grep the repo for `files_reminders` in `build/`, `.github/`, `.gitattributes`, `psalm*.xml`, `.reuse/`).
- [X] T004 [P] Configure PHPUnit bootstrap and `apps/dataroom/tests/bootstrap.php`, `apps/dataroom/tests/phpunit.xml` following another bundled app so `NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests` discovers `apps/dataroom/tests/lib/`.
- [X] T005 [P] Set up the frontend toolchain for `apps/dataroom/src/` (entry points `deal-team` and `visitor`) following `apps/files_reminders` build config and the repo's root Vite/webpack setup; add Vitest config.
- [X] T006 [P] Create the Behat suite skeleton `build/integration/dataroom_features/` with `dataroom.feature` stub, a `DataRoomContext` PHP context in `build/integration/features/bootstrap/DataRoomContext.php`, and register it in `build/integration/config/behat.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, permissions, grant/file-access core, app config. No story can start before this completes.

**⚠️ CRITICAL**: All stories depend on this phase.

- [X] T007 Write the migration `apps/dataroom/lib/Migration/Version1000Date20261224000000.php` creating all tables in data-model.md (`dataroom_rooms`, `dataroom_team_members`, `dataroom_groups`, `dataroom_grants`, `dataroom_participants`, `dataroom_codes`, `dataroom_lockouts`, `dataroom_sessions`, `dataroom_nda`, `dataroom_events`, `dataroom_index_entries`, `dataroom_webhook_deliveries`), with the unique constraints and indexes from data-model.md: `dataroom_rooms.folder_file_id`, `dataroom_team_members` (room_id, uid), `dataroom_groups` (room_id, lower(name)) (Oracle-safe: enforce case-insensitivity via a normalised name column if a functional index is not portable), `dataroom_grants` (group_id, folder_file_id), `dataroom_participants` (room_id, email). Must work on MySQL, PostgreSQL, SQLite, Oracle.
- [X] T008 [P] Create entities and QBMappers in `apps/dataroom/lib/Db/` for Room, DealTeamMember, BidderGroup, Grant, Participant, Session (`Room.php`, `RoomMapper.php`, …). Types follow data-model.md `dataroom_rooms.state`, `dataroom_team_members.role`, `dataroom_grants.level`, `dataroom_participants.role`, `dataroom_participants.invited_by_type` as PHP backed enums in `apps/dataroom/lib/Enum/`.
- [X] T009 [P] Create entities and QBMappers in `apps/dataroom/lib/Db/` for SignInCode, Lockout, NdaAcceptance, ActivityEvent, IndexEntry, WebhookDelivery. Enum for `dataroom_events.type` in `apps/dataroom/lib/Enum/EventType.php`.
- [X] T010 [P] Mapper tests in `apps/dataroom/tests/lib/Db/` covering unique-constraint behaviour for `dataroom_rooms.folder_file_id`, `dataroom_participants` (room_id, email), `dataroom_grants` (group_id, folder_file_id) and cascade-style deletion helpers.
- [X] T011 Implement `apps/dataroom/lib/Service/PermissionService.php` mapping role → capability (admin: settings/groups/grants/webhook/lifecycle; editor: documents/index; viewer: activity read; per research R12) using `dataroom_team_members.role`; unknown/non-team callers raise a not-found exception (contract: 404 not 403). Include the "at least one admin always" invariant check for `dataroom_team_members.role`.
- [X] T012 [P] Unit tests for `PermissionService` in `apps/dataroom/tests/lib/Service/PermissionServiceTest.php` (each role × capability, non-member → not-found, last-admin removal refused).
- [X] T013 Implement `apps/dataroom/lib/Service/EmailNormalizer.php` (trim + lowercase + `IEmailValidator`; plus-addressing kept) used for every lookup/insert of `dataroom_participants.email`, `dataroom_codes.email`, `dataroom_lockouts.email` and `dataroom_nda.email`.
- [X] T014 [P] Unit tests in `apps/dataroom/tests/lib/Service/EmailNormalizerTest.php` (case, whitespace, plus-addressing, invalid addresses).
- [X] T015 Implement `apps/dataroom/lib/Service/GrantResolver.php`: effective grant for a node = nearest ancestor grant within the room subtree for the group (`dataroom_grants.folder_file_id`, `dataroom_grants.level`); no grant → none. Also provides the opaque item-id codec (HMAC of file id with `dataroom_rooms.item_secret`, research R4) and its reverse lookup that returns "not found" for any id that does not decode to a granted node.
- [X] T016 [P] Unit tests in `apps/dataroom/tests/lib/Service/GrantResolverTest.php`: inheritance, subfolder override, no grant, folder moved outside the room subtree, forged/other-room opaque ids, identical not-found for ungranted vs non-existent.
- [X] T017 Implement `apps/dataroom/lib/Service/RoomFileAccess.php` (research R1): resolves nodes via `IRootFolder::getUserFolder($room->owner_uid)` in system context, verifies the node is inside the room folder subtree and granted for the session group (via `GrantResolver`) before any read; exposes list/stat/read-stream operations only (read-only, FR-016).
- [X] T018 [P] Unit tests in `apps/dataroom/tests/lib/Service/RoomFileAccessTest.php`: path traversal via ids, node outside subtree, ungranted node, deleted node, no write API surface.
- [X] T019 [P] Implement `apps/dataroom/lib/Service/SettingsService.php` reading/writing instance defaults through `IAppConfig`: creator groups, default watermark template, default participants per group (25), maximum groups (50), code-email sender name, `webhook_allowed_hosts` (empty default). Tests in `apps/dataroom/tests/lib/Service/SettingsServiceTest.php`.
- [X] T020 [P] Implement `apps/dataroom/lib/Service/AuditService.php` dispatching typed audit events via `IEventDispatcher` (event classes in `apps/dataroom/lib/Event/`), covering FR-035 actions. The listener in `apps/admin_audit` is built in T088.
- [X] T021 Implement a shared not-found response helper/exception mapping in `apps/dataroom/lib/Controller/` (`NotFoundTrait` or middleware in `apps/dataroom/lib/Middleware/`) so unauthorised-for-room, unknown and ungranted items return the byte-identical 404 body/headers.
- [X] T022 Register services, mappers, middleware and event listeners skeleton in `apps/dataroom/lib/AppInfo/Application.php`.

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Open a room from an existing folder and set up bidder groups (Priority: P1) 🎯 MVP

**Goal**: Deal team turns a folder into a Draft room, manages team, groups, grants and previews as a group.

**Independent Test**: Turn a shared folder into a room, create two groups with different grants, preview each and see only granted folders.

### Tests for User Story 1

- [X] T023 [P] [US1] `apps/dataroom/tests/lib/Service/RoomServiceTest.php`: creation requires read + `PERMISSION_SHARE` and creator-group membership; refuses a folder already a room, inside a room, or containing a room; no file copied; creator becomes owner and first admin; delete keeps files and removes all room data.
- [X] T024 [P] [US1] `apps/dataroom/tests/lib/Service/GroupServiceTest.php`: 50-group limit (configurable), unique names case-insensitive, grants replace semantics, grants only on folders inside the room subtree.
- [X] T025 [P] [US1] `apps/dataroom/tests/lib/Controller/RoomControllerTest.php` and `GroupControllerTest.php`: permission check runs before any read/write, non-team callers get 404, 409 on conflicts.

### Implementation for User Story 1

- [X] T026 [US1] Implement `apps/dataroom/lib/Service/RoomService.php`: create (writes `dataroom_rooms.folder_file_id`, `dataroom_rooms.owner_uid`, `dataroom_rooms.uuid`, generates `dataroom_rooms.item_secret` stored encrypted via `ICrypto`; initial `dataroom_rooms.state` = draft; checks subtree overlap for FR-002; creator rights check before the row is written), update (NDA text change bumps `dataroom_rooms.nda_version`; deadline/`opens_at` validation: deadline not earlier than opening date; `dataroom_rooms.timezone` stored), delete (FR-006, cascades per data-model.md relationships in one transaction).
- [X] T027 [US1] Implement team management in `apps/dataroom/lib/Service/RoomTeamService.php`: add/change/remove `dataroom_team_members` (role admin/editor/viewer), ownership transfer to another admin, ≥1 admin invariant.
- [X] T028 [US1] Implement `apps/dataroom/lib/Service/GroupService.php`: create/rename/delete `dataroom_groups` (limit from `SettingsService`), replace grants for a group (`dataroom_grants`), delete cascades participants, grants and sessions.
- [X] T029 [US1] Implement `apps/dataroom/lib/Controller/RoomController.php` (`POST/GET/PUT/DELETE /rooms…`, `POST /rooms/{uuid}/owner`) with `PermissionService` as the first call in each method; add routes to `apps/dataroom/appinfo/routes.php` and OCS attributes.
- [X] T030 [P] [US1] Implement `apps/dataroom/lib/Controller/DealTeamController.php` (`/rooms/{uuid}/team`) and `GroupController.php` (`/rooms/{uuid}/groups[/{id}]`) and `GrantController.php` (`PUT …/groups/{id}/grants`).
- [X] T031 [US1] Implement preview-as-group in `apps/dataroom/lib/Controller/PreviewController.php` (`GET /rooms/{uuid}/preview/{groupId}/…`): builds a synthetic group context and delegates to the same tree/listing services as the visitor API (shared service created in T045), writes no events.
- [X] T032 [P] [US1] Owner continuity listeners in `apps/dataroom/lib/Listener/`: user deleted/disabled and node moved/deleted/unshared events reassign `dataroom_rooms.owner_uid` to a room admin with folder access, or set the room Closed and notify admins; delete orphan `dataroom_grants` rows (research R1/R4). Tests in `apps/dataroom/tests/lib/Listener/`.
- [X] T033 [US1] Files integration: register the *Turn into data room* file action and the room sidebar/app navigation entry in `apps/dataroom/src/deal-team/` (hidden when the user is outside creator groups), with API client in `apps/dataroom/src/deal-team/api.ts`.
- [X] T034 [P] [US1] Room admin Vue pages in `apps/dataroom/src/deal-team/`: settings (name, deadline + zone, NDA text, watermark), Team tab, Groups & grants editor, *Preview as group* action.
- [X] T035 [P] [US1] Vitest component tests in `apps/dataroom/src/deal-team/__tests__/` for the creation dialog (refusal message) and grants editor.

**Checkpoint**: US1 fully functional and testable independently via the deal-team API.

---

## Phase 4: User Story 2 - Visitor signs in with an email code and accepts the NDA (Priority: P1)

**Goal**: Invited external person signs in with code, accepts NDA, receives a session.

**Independent Test**: Invite an address, sign in, accept NDA; an uninvited address yields identical responses and no mail.

### Tests for User Story 2

- [X] T036 [P] [US2] `apps/dataroom/tests/lib/Service/VisitorAuthServiceTest.php`: code validity 10 min and single use (`dataroom_codes.expires_at`, `dataroom_codes.used_at`), 5 wrong attempts lock for 15 min (`dataroom_lockouts.failures`, `dataroom_lockouts.locked_until`), invited vs uninvited produce identical result objects, no mail queued for uninvited, code never stored in plaintext.
- [X] T037 [P] [US2] `apps/dataroom/tests/lib/Service/SessionServiceTest.php`: 12 h expiry, revocation on participant removal, group deletion, room close/delete, session only valid for its own room, per-request live re-check, token only stored hashed.
- [X] T038 [P] [US2] `apps/dataroom/tests/lib/Controller/VisitorAuthControllerTest.php`: identical status/body/headers for invited and uninvited `POST /code`, Draft room refuses sign-in, Closed room shows the closed page, NDA required before any content route, new NDA version requires re-acceptance.
- [X] T039 [P] [US2] Behat scenarios for sign-in and NDA in `build/integration/dataroom_features/visitor_auth.feature`.

### Implementation for User Story 2

- [X] T040 [US2] Implement `apps/dataroom/lib/Service/VisitorAuthService.php`: code generation via `ISecureRandom` digits, store `dataroom_codes.code_hash` (hash, never plaintext), `dataroom_codes.expires_at`, `dataroom_codes.attempts`; lockout rows in `dataroom_lockouts`; email via `EmailNormalizer`; uninvited path performs equivalent DB and dummy hash work (research R3); per-IP throttling via `IThrottler`.
- [X] T041 [P] [US2] `apps/dataroom/lib/BackgroundJob/SendCodeEmailJob.php` (QueuedJob) and `apps/dataroom/lib/Mail/CodeEmail.php` using `IMailer` and the sender name from `SettingsService`; mail never sent inline.
- [X] T042 [US2] Implement `apps/dataroom/lib/Service/SessionService.php`: create session with `dataroom_sessions.token_hash` (SHA-256 of 32 random bytes), `dataroom_sessions.expires_at` (12 h), `dataroom_sessions.csrf_hash`; `resolve()` loads session → room state → participant (not removed) → group live per request; revoke methods for participant, group, room.
- [X] T043 [US2] Implement NDA handling in `apps/dataroom/lib/Service/NdaService.php`: record `dataroom_nda` rows (`nda_version`, `accepted_at`, `email`), "accepted current version?" check.
- [X] T044 [US2] Implement `apps/dataroom/lib/Controller/VisitorAuthController.php` (`GET /`, `POST /code`, `POST /verify`, `POST /nda`, `POST /signout`) with `#[PublicPage]`, `#[AnonRateLimit]`, `#[BruteForceProtection]`; HttpOnly, Secure, SameSite=Strict cookie scoped to the app path; per-session CSRF header for state-changing routes; routes under `/apps/dataroom/r/{roomUuid}` in `apps/dataroom/appinfo/routes.php`.
- [X] T045 [US2] Implement the shared visitor context middleware in `apps/dataroom/lib/Middleware/VisitorSessionMiddleware.php` (order: session → room state → participant/group → NDA → action) exposing a `VisitorContext` DTO (`apps/dataroom/lib/Service/VisitorContext.php`) also used by preview-as-group (T031); failing any step yields the shared 404 (T021).
- [X] T046 [P] [US2] Visitor Vue app in `apps/dataroom/src/visitor/` (sign-in, code entry, NDA, closed/draft pages) with public page shell `apps/dataroom/templates/visitor.php`; same "Check your inbox" message for all addresses.
- [X] T047 [P] [US2] Participant invitation by deal team: `apps/dataroom/lib/Service/ParticipantService.php` (invite/remove with `dataroom_participants.invited_by_type`/`dataroom_participants.invited_by`, one group per room via `dataroom_participants` (room_id, email), participant limit per group, removal sets `dataroom_participants.removed_at` and deletes sessions in one transaction), `apps/dataroom/lib/Mail/InviteEmail.php` with *Join room* action (FR-020), and `apps/dataroom/lib/Controller/ParticipantController.php`; tests in `apps/dataroom/tests/lib/Service/ParticipantServiceTest.php`.
- [X] T048 [P] [US2] Cleanup job `apps/dataroom/lib/BackgroundJob/PurgeExpiredData.php` removing expired `dataroom_codes`, `dataroom_lockouts` and `dataroom_sessions` rows; test in `apps/dataroom/tests/lib/BackgroundJob/`.

**Checkpoint**: US1 + US2 work; visitors can reach the room home (empty content).

---

## Phase 5: User Story 3 - Visitor reads documents in a watermarked viewer (Priority: P1)

**Goal**: Granted folder browsing, per-visitor watermarked page rendering, watermarked downloads, non-disclosure.

**Independent Test**: Two visitors in different groups open the same PDF with distinct watermarks; a View-only visitor cannot obtain a copy by any route.

### Tests for User Story 3

- [X] T049 [P] [US3] `apps/dataroom/tests/lib/Service/WatermarkServiceTest.php`: template placeholders `{email}`, `{group}`, `{datetime}`, `{room}` escaped; output pixels differ per visitor; unwatermarked bytes never returned.
- [X] T050 [P] [US3] `apps/dataroom/tests/lib/Service/RenderServiceTest.php`: cache key includes fileId + etag/mtime + page + size (new version never serves stale pages); cache holds only unwatermarked images and watermark applied after retrieval; unsupported type → file card; unrenderable/password-protected → graceful error.
- [X] T051 [P] [US3] `apps/dataroom/tests/lib/Controller/VisitorViewerControllerTest.php`: ungranted/unknown/other-room ids all return the identical 404 for tree, search, pages, download; View grant → download 404; Download grant → watermarked PDF; `Cache-Control: private, no-store`.
- [X] T052 [P] [US3] Behat cross-group isolation scenarios in `build/integration/dataroom_features/isolation.feature` (≥10 groups; no list/search/count/error/ordering leakage; two visitors' watermarks).

### Implementation for User Story 3

- [X] T053 [US3] Implement `apps/dataroom/lib/Service/WatermarkService.php` (GD/Imagick diagonal tiled text drawn into pixels from the room template, falling back to `SettingsService` default).
- [X] T054 [US3] Implement `apps/dataroom/lib/Service/RenderService.php`: `OCP\IPreview` page images into `IAppData` folder keyed per research R5, queued pre-warm for large documents via `apps/dataroom/lib/BackgroundJob/PrewarmRenderJob.php`; cache path never routable.
- [X] T055 [US3] Implement `apps/dataroom/lib/Service/DownloadService.php`: Download grant on PDF/Office yields a watermarked PDF built per T001's decision (streamed, never stored); other types stream the original; records the download event before streaming starts (uses `ActivityService` from T071 through an interface defined here in `apps/dataroom/lib/Service/EventRecorder.php`).
- [X] T056 [US3] Implement `apps/dataroom/lib/Controller/VisitorRoomController.php` (`GET /tree`, `GET /search`) returning only granted items with opaque item ids and no group data.
- [X] T057 [US3] Implement `apps/dataroom/lib/Controller/VisitorViewerController.php` (`GET /items/{itemId}/pages/{n}.jpg`, `GET …/download`, `POST …/heartbeat`) with the handler order from visitor-api.md and per-session CSRF for POST.
- [X] T058 [P] [US3] Viewer UI in `apps/dataroom/src/visitor/`: folder browser, page-image viewer with text selection and printing disabled (CSS `user-select: none`, `@media print` hidden, no direct image URL exposure), file card for unsupported types, heartbeat posts.
- [X] T059 [P] [US3] Vitest tests for the viewer (print/selection disabled, download button only when the Download grant is flagged) in `apps/dataroom/src/visitor/__tests__/`.

**Checkpoint**: P1 stories complete; MVP deliverable.

---

## Phase 6: User Story 4 - Bidder lead manages their own team (Priority: P2)

**Goal**: Leads manage their own group only.

**Independent Test**: Lead invites, promotes, removes within own group; any other-group attempt is refused as not found.

### Tests for User Story 4

- [X] T060 [P] [US4] `apps/dataroom/tests/lib/Service/TeamServiceTest.php`: group derived from session only, other-group participant ids → not-found, per-group limit, last-lead demote/remove refused, roles limited to lead/member (`dataroom_participants.role`), members refused.
- [X] T061 [P] [US4] `apps/dataroom/tests/lib/Controller/VisitorTeamControllerTest.php`: a client-supplied `groupId` is never read; responses never include other groups' data.
- [X] T062 [P] [US4] Behat scenario `build/integration/dataroom_features/team.feature` (lead vs other group, last lead).

### Implementation for User Story 4

- [X] T063 [US4] Implement `apps/dataroom/lib/Service/TeamService.php` on top of `ParticipantService` (T047), scoped by `VisitorContext` group; same `InviteEmail` as the deal team (FR-020).
- [X] T064 [US4] Implement `apps/dataroom/lib/Controller/VisitorTeamController.php` (`GET/POST/PUT/DELETE /team[/{participantId}]`) with lead-role check first; participant ids are per-room opaque (reuse the HMAC codec from `GrantResolver`) and checked against the session's group.
- [X] T065 [P] [US4] Extend `ParticipantController` (T047) so the deal-team view lists all participants with inviter and supports `?groupId` selection.
- [X] T066 [P] [US4] *My team* screen in `apps/dataroom/src/visitor/` shown only to leads; Participants tab in `apps/dataroom/src/deal-team/`.

**Checkpoint**: US4 independently testable.

---

## Phase 7: User Story 5 - Deal team follows activity and receives it in their CRM (Priority: P2)

**Goal**: Activity log with CSV, outbound signed webhook with SSRF protection.

**Independent Test**: Perform sign-in, view and download as a visitor; see events in Activity/CSV and delivered to a test endpoint with a valid signature.

### Tests for User Story 5

- [X] T067 [P] [US5] `apps/dataroom/tests/lib/Service/ActivityServiceTest.php`: events attributable to one participant, deal-team-only query, CSV neutralises cells starting with `= + - @ \t \r`.
- [X] T068 [P] [US5] `apps/dataroom/tests/lib/Service/UrlGuardTest.php`: only http/https; loopback, private, link-local, metadata ranges refused; allow-list (`webhook_allowed_hosts`) permits listed hosts/CIDRs; DNS resolving to private IP refused; redirect hops re-validated.
- [X] T069 [P] [US5] `apps/dataroom/tests/lib/Service/WebhookServiceTest.php` and `apps/dataroom/tests/lib/BackgroundJob/WebhookDeliveryJobTest.php`: HMAC-SHA256 header, payload shape per `contracts/webhook.md`, 3 retries at about 1/10/30 min, timeout, 1 KB body cap, test-event excerpt ≤ ~200 chars, secret never returned.

### Implementation for User Story 5

- [X] T070 [US5] Implement `apps/dataroom/lib/Service/UrlGuard.php` (research R8) using `SettingsService` allow-list and the core `IClientService` protections.
- [X] T071 [US5] Implement `apps/dataroom/lib/Service/ActivityService.php` implementing `EventRecorder` (T055): writes `dataroom_events` rows (`type`, `file_id`, `index_number`, `pages`, `seconds`), hooks sign-in (T044), NDA (T043), views/heartbeats (T057), downloads (T055) and room close; query with `groupId`/`participantId`/cursor filters; CSV writer with formula neutralisation (prefix `'`).
- [X] T072 [US5] Implement `apps/dataroom/lib/Controller/ActivityController.php` (`GET /rooms/{uuid}/activity`, `…/activity.csv`; admin/editor/viewer).
- [X] T073 [US5] Implement `apps/dataroom/lib/Service/WebhookService.php`: store `dataroom_rooms.webhook_url` and `dataroom_rooms.webhook_secret` (encrypted via `ICrypto`, write-only), enqueue `dataroom_webhook_deliveries` rows for the five events plus `test`, sign with `X-DataRoom-Signature`, validate through `UrlGuard` on save/test/delivery.
- [X] T074 [US5] Implement `apps/dataroom/lib/BackgroundJob/WebhookDeliveryJob.php` (retry schedule ~1/10/30 min, `dataroom_webhook_deliveries.attempt`, `dataroom_webhook_deliveries.next_attempt_at`, `dataroom_webhook_deliveries.status`, `dataroom_webhook_deliveries.http_status`; redirects max 3, timeout 10 s, body read capped at 1 KB) and register it.
- [X] T075 [US5] Implement `apps/dataroom/lib/Controller/WebhookController.php` (`PUT /rooms/{uuid}/webhook`, `POST …/webhook/test`) admin-only, returns status plus truncated excerpt, never the secret.
- [X] T076 [P] [US5] Activity and Integrations tabs in `apps/dataroom/src/deal-team/` (filters, CSV download, https-recommended hint, test-event result).

**Checkpoint**: US5 independently testable.

---

## Phase 8: User Story 6 - Room index with stable numbers (Priority: P2)

**Goal**: Hierarchical numbers, editor reorder, filtered PDF/XLSX index.

**Independent Test**: Reorder items and see numbers follow; visitor index lists only granted documents with no numbering gaps.

### Tests for User Story 6

- [X] T077 [P] [US6] `apps/dataroom/tests/lib/Service/IndexServiceTest.php`: numbers derived from `dataroom_index_entries.position` chain, new files appended last, reorder permutes numbers, visitor numbering computed within the filtered tree (no gaps), cache invalidated by `dataroom_rooms.index_version` bump, deal team sees all.
- [X] T078 [P] [US6] `apps/dataroom/tests/lib/Controller/IndexControllerTest.php`: editor+ for reorder, viewer refused; visitor index route returns only granted items (no names/paths/sizes of ungranted).

### Implementation for User Story 6

- [X] T079 [US6] Implement `apps/dataroom/lib/Service/IndexService.php` (research R10): ordering in `dataroom_index_entries` (`parent_file_id`, `position`), derived numbering, reorder, version bump, per-(room, index_version, scope) cache in `IAppData`.
- [X] T080 [US6] Implement index PDF and XLSX writers in `apps/dataroom/lib/Service/IndexExport/PdfIndexWriter.php` and `XlsxIndexWriter.php` per T001's decision (number, path, size, upload date; XLSX cells escaped against formula injection).
- [X] T081 [US6] Implement `apps/dataroom/lib/Controller/IndexController.php` (`PUT /rooms/{uuid}/index/order`, `GET /rooms/{uuid}/index.{pdf,xlsx}`) and add `GET /index.{pdf,xlsx}` to `VisitorRoomController.php`; feed `index_number` to `DownloadService`, `ActivityService` and the webhook payload (`document.index`).
- [X] T082 [P] [US6] Listener `apps/dataroom/lib/Listener/IndexNodeListener.php` for node created/moved/deleted/versioned to maintain entries and bump `dataroom_rooms.index_version`; test in `apps/dataroom/tests/lib/Listener/`.
- [X] T083 [P] [US6] Drag-and-drop reorder UI in `apps/dataroom/src/deal-team/` and number display in `apps/dataroom/src/visitor/`.

**Checkpoint**: US6 independently testable.

---

## Phase 9: User Story 7 - Room lifecycle and administration (Priority: P3)

**Goal**: State transitions, automatic open/close, admin settings, audit entries.

**Independent Test**: Set a deadline a few minutes ahead; room closes within 5 minutes and visitor access ends.

### Tests for User Story 7

- [X] T084 [P] [US7] `apps/dataroom/tests/lib/BackgroundJob/CloseExpiredRoomsTest.php` and `OpenScheduledRoomsTest.php`: closes past-deadline rooms, opens at `dataroom_rooms.opens_at`, revokes sessions, records `room.closed` event, idempotent.
- [X] T085 [P] [US7] `apps/dataroom/tests/lib/Service/RoomStateTest.php`: allowed transitions per data-model.md State transitions (Draft→Open, Open→Closed, Closed→Open, Draft↛Closed), reopen keeps participants, deadline earlier than opening date rejected.
- [X] T086 [P] [US7] `apps/dataroom/tests/lib/Settings/AdminSettingsTest.php` and `apps/dataroom/tests/lib/Service/AuditServiceTest.php`: creator-group enforcement and audit events for every FR-035 action.

### Implementation for User Story 7

- [X] T087 [US7] Implement state transitions in `RoomService` (T026) / `apps/dataroom/lib/Service/RoomStateService.php` and `POST /rooms/{uuid}/state` in `RoomController` (T029); closing revokes sessions and queues `room.closed` webhook/event.
- [X] T088 [US7] Add the audit listener in `apps/admin_audit/lib/Actions/DataRoom.php`, register it in `apps/admin_audit/lib/AppInfo/Application.php`, and call `AuditService` (T020) from room, group, grant, participant (with inviter), webhook URL and settings code paths; test in `apps/admin_audit/tests/`. *Implemented without a new `admin_audit` class: `AuditService` emits core's `CriticalActionPerformedEvent`, which `admin_audit` already logs (see research.md, implementation notes). Covered by `AuditServiceTest`.*
- [X] T089 [P] [US7] `apps/dataroom/lib/BackgroundJob/CloseExpiredRooms.php` and `OpenScheduledRooms.php` (TimedJob, 60 s interval, `setTimeSensitivity(TIME_SENSITIVE)`); register in `info.xml`/`Application.php`.
- [X] T090 [P] [US7] Admin settings in `apps/dataroom/lib/Settings/AdminSettings.php` and `AdminSection.php` implementing `IDelegatedSettings`, with Vue form in `apps/dataroom/src/admin/` (creator groups, default watermark, participants per group, max groups, sender name, webhook allow-list).
- [X] T091 [P] [US7] Lifecycle controls (open/close/reopen, deadline with explicit time zone) in `apps/dataroom/src/deal-team/`.
- [X] T092 [P] [US7] Optional diagnostic command `apps/dataroom/lib/Command/CloseExpired.php` (`occ dataroom:close-expired`) delegating to the job logic; register in `info.xml`.

**Checkpoint**: All user stories functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T093 [P] Generate `apps/dataroom/openapi.json` from controller annotations using the repo's OpenAPI tooling; ensure controllers carry the attributes needed. *The file was produced by a script that reads the `ApiRoute` attributes of the controllers, because the repo's OpenAPI tooling needs PHP and Composer. Regenerate it with the repo tooling to pick up response schemas.*
- [X] T094 [P] Add the frontend build output handling and `apps/dataroom/l10n` entries (translatable strings via `t()`/`$l->t()`), no hand-edited translations. *Strings use `t()`/`$l->t()`; the Transifex entry was added to `.tx/config`; `l10n/` is filled by the translation pipeline.*
- [X] T095 [P] Add SPDX headers and `.reuse` entries to all new files (including Vue/TS and JSON).
- [X] T096 Security review pass over every controller: permission check precedes the guarded action, identical 404s, no raw file ids/group ids/owner uid in visitor responses, cache path unreachable, cookie flags.
- [X] T097 Timing review for `POST /code` (invited vs uninvited) with a test measuring variance in `apps/dataroom/tests/lib/Controller/VisitorAuthTimingTest.php`.
- [ ] T098 [P] Performance check for SC-004 (first page of a 300-page document < 2 s p95; second viewer not slower) and document the result in `specs/001-data-rooms/quickstart.md` notes. **Open**: needs a live instance with a ~300-page PDF; the measurement method is in `quickstart.md` under *Validation notes*.
- [ ] T099 Run `build/autoloaderchecker.sh` after adding PHP files, plus `composer run cs:check` and `composer run psalm` for `apps/dataroom`; fix findings. **Partly done**: all PHP files pass `php -l` (8.3) and the app's classmap in `apps/dataroom/composer/` was generated to match `lib/`. `build/autoloaderchecker.sh`, `composer run cs:check` and `composer run psalm` need Composer and the server's dev dependencies, which are not available here; run them before the first PR.
- [ ] T100 Run the full PHPUnit suite `NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests`, the Behat suite and Vitest; validate every step of `specs/001-data-rooms/quickstart.md` on a live instance and note how the contributor can repeat it. **Open**: PHPUnit, Behat and Vitest suites were written but not run (no Nextcloud runtime or `node_modules` in this environment), and the quickstart was not validated on a live instance. Steps for the contributor are in `quickstart.md`.
- [X] T101 Prepare the delivery split from research R12 (seven suggested PRs) and recommend opening a discussion ticket before the first PR, as required by AGENTS.md for large, multi-subsystem changes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**.
- T001 (library decision) must finish before T055 and T080.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. T031 (preview) depends on the shared context service from T045 (US2); implement T031 after T045 or stub it until then.
- **US2 (P1)**: after Phase 2; uses `RoomService` states from US1 (T026) to test Draft/Open/Closed behaviour.
- **US3 (P1)**: needs US2 (sessions/NDA, T042–T045) and US1 (rooms, grants).
- **US4 (P2)**: needs US2 (`ParticipantService`, T047) and US3 visitor context.
- **US5 (P2)**: needs events from US2/US3; `EventRecorder` interface (T055) is defined in US3, implemented in T071.
- **US6 (P2)**: needs US1 and US3; touches `DownloadService`/`ActivityService`.
- **US7 (P3)**: needs US1; closing hooks into US2 sessions and US5 webhook.

### Within Each Story

- Tests first (fail), then services, then controllers, then UI.

### Parallel Opportunities

- Setup: T004, T005, T006. Foundational: T008–T010, T012, T014, T016, T018–T020.
- Each story's test tasks are [P]; UI tasks can run in parallel with backend tasks once the API contract is fixed.
- After Phase 2 and US2's T045, US3 and US4 backend work can proceed in parallel with US5 and US6.

## Parallel Example: User Story 3

```text
Task: "WatermarkService tests in apps/dataroom/tests/lib/Service/WatermarkServiceTest.php"
Task: "RenderService tests in apps/dataroom/tests/lib/Service/RenderServiceTest.php"
Task: "Viewer controller tests in apps/dataroom/tests/lib/Controller/VisitorViewerControllerTest.php"
Task: "Behat isolation scenarios in build/integration/dataroom_features/isolation.feature"
```

## Implementation Strategy

### MVP First (P1 stories)

1. Phase 1 and 2.
2. US1 → US2 → US3 (all P1; the room is only valuable once a visitor can read a watermarked document).
3. **Stop and validate** with quickstart steps 2–4 and the Behat isolation suite.

### Incremental Delivery

Add US4, US5, US6, US7 in order, validating each independently. Ship as the PR split from T101 (schema/rooms/grants; visitor auth; viewer; teams; index; activity/webhook; lifecycle/settings).

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Commits use Conventional Commits with an `Assisted-by` trailer; never add `Signed-off-by`.
- Every runtime-behaviour change must be validated on a live Nextcloud instance by the contributor too.
