---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The project rules in `AGENTS.md` (constitution gate G2 in plan.md) require tests for every logic change. The test plan is research.md R-22. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own. The phases follow the PR series in plan.md "Delivery Slices" (R-23). Each phase is one stacked PR that ships behind the `access_requests_enabled` master switch.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7 from spec.md)
- Every task names its exact file path(s)

## Conventions for every task

- New PHP files: `declare(strict_types=1);`, the SPDX AGPL-3.0-or-later header (`SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors`), namespace `OCA\Files_Sharing\…` (or the target app's namespace).
- After adding PHP classes, regenerate the app's composer autoloader (`apps/<app>/composer/composer/autoload_*.php`) and run `build/autoloaderchecker.sh`.
- Every user-visible string is translatable (`IL10N`/`t('files_sharing', …)`). Requester text (name, message) is always rendered as plain text: Vue text interpolation, never `v-html`; `IEMailTemplate` text parameters; `highlight` rich parameters (FR-033).
- Field citations use `data-model.md` entity names: `AccessRequest` = §1 Access Request (`share_access_requests`), `DeciderLink` = §2 Decider Link (`share_access_req_links`), `AccessRule` = §3 Auto-approve Rule (`share_access_rules`). Do not restate their constraints; implement them as data-model.md defines them.
- Commits: Conventional Commits with scope (`files_sharing`, `files`, `core`, `settings`, `admin_audit`) and an `Assisted-by:` trailer; the agent never adds `Signed-off-by` (AGENTS.md).
- Run PHP tests with `NOCOVERAGE=0 ./autotest.sh sqlite <path>`.

## Path Conventions

Monorepo web application (plan.md "Project Structure"):

- Backend: `apps/files_sharing/lib/AccessRequest/`, `apps/files_sharing/lib/Controller/`, other `apps/files_sharing/lib/…` subfolders
- Frontend: `apps/files_sharing/src/access-request/`, `apps/files_sharing/src/components/`, `apps/files_sharing/src/services/`
- PHP tests: `apps/files_sharing/tests/AccessRequest/`, `apps/files_sharing/tests/Controller/`
- Integration and e2e: `build/integration/sharing_features/`, `tests/playwright/e2e/files_sharing/`
- Thin integration points: `apps/files`, `core`, `apps/settings`, `apps/admin_audit`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the app so that new tables, classes and frontend entries can be added.

- [X] T001 Bump the `files_sharing` version in `apps/files_sharing/appinfo/info.xml` (`3.0.0-dev.1` → `3.0.0-dev.2`) so the new migration runs on upgrade
- [X] T002 [P] Create the directory skeleton `apps/files_sharing/lib/AccessRequest/{Db,BackgroundJob}/`, `apps/files_sharing/src/access-request/` and `apps/files_sharing/tests/AccessRequest/` (plan.md "Project Structure")
- [X] T003 [P] Add the page shell template `apps/files_sharing/templates/access-request.php`, which only renders the Vue mount point `#files-sharing-access-request` (all data comes from initial state, contracts/pages.md)
- [X] T004 [P] Add three `files_sharing` entries to `vite.config.ts` (`access-request`, `access-request-status`, `access-request-decide`). Create minimal entry files `apps/files_sharing/src/access-request/{main,status,decide}.ts` that mount an empty root component, so the build passes before the pages exist (research.md R-21)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, value types, settings, secrets, item location and decider checks. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [X] T005 [P] DB tests (`#[Group('DB')]`) for `AccessRequestMapper` in `apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php`: lookup by `AccessRequest.requester_token_hash`; pending lookup per (`AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.file_id`); compare-and-set claim `pending`→`processing` returns 1 for exactly one of two concurrent calls; conditional transitions out of `pending`; queries for expired, stale `processing` (> 10 min, `AccessRequest.claimed_at`) and purgeable rows (90 days after `AccessRequest.decided_at`)
- [X] T006 [P] DB tests for `DeciderLinkMapper` and `AccessRuleMapper` in `apps/files_sharing/tests/AccessRequest/Db/DeciderLinkMapperTest.php` and `apps/files_sharing/tests/AccessRequest/Db/AccessRuleMapperTest.php`: the unique constraints on `DeciderLink.token_hash`, (`DeciderLink.request_id`, `DeciderLink.decider_uid`) and (`AccessRule.folder_id`, `AccessRule.kind`, `AccessRule.value`); delete-by-request; rules looked up by a list of folder IDs
- [X] T007 [P] Unit tests for the `AccessLevel` mapping (FR-006, R-08) in `apps/files_sharing/tests/AccessRequest/AccessLevelTest.php`: permissions for file and folder at each level; `fromPermissions()` picks the highest fully contained level; ordering comparisons
- [X] T008 [P] Unit tests for `TokenService` in `apps/files_sharing/tests/AccessRequest/TokenServiceTest.php`: 32-character alphanumeric tokens, only SHA-256 hex stored, distinct requester and decider tokens (R-11)
- [X] T009 [P] Unit tests for `AccessRequestSettings` in `apps/files_sharing/tests/AccessRequest/AccessRequestSettingsTest.php`: defaults; `''` follows `shareapi_allow_mail`/sharebymail and `outgoing_server2server_share_enabled`; expiry clamped to 1–90; trusted-server list parsing (R-20)
- [X] T010 [P] Unit tests for `ItemLocator` in `apps/files_sharing/tests/AccessRequest/ItemLocatorTest.php`: owner found through the home mount; `out_of_scope` for group-folder and external-storage mount providers; `gone` when only trash mounts exist; `unknown` for IDs without mounts (R-04)
- [X] T011 [P] Unit tests for `DeciderResolver` in `apps/files_sharing/tests/AccessRequest/DeciderResolverTest.php`: candidates from user/group/team shares with Share permission on the item and its ancestors; disabled users excluded; candidates confirmed by their own node permissions; decision-time check refuses users who lost Share; ceiling (owner = all permissions; View+Share decider capped at View); inherited download restriction (R-07, FR-013, FR-016)

### Implementation for Foundational

- [X] T012 Create migration `apps/files_sharing/lib/Migration/Version36000Date20261212000000.php` with the three tables, their indexes and unique constraints exactly as data-model.md defines them: `AccessRequest.id`, `AccessRequest.file_id`, `AccessRequest.owner_uid`, `AccessRequest.item_state`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.requester_email`, `AccessRequest.has_avatar`, `AccessRequest.requested_level`, `AccessRequest.message`, `AccessRequest.status`, `AccessRequest.upgrade_share_id`, `AccessRequest.decided_by`, `AccessRequest.decision_source`, `AccessRequest.auto_rule_id`, `AccessRequest.decided_level`, `AccessRequest.decision_note`, `AccessRequest.share_id`, `AccessRequest.requester_token_hash`, `AccessRequest.created_at`, `AccessRequest.expires_at`, `AccessRequest.claimed_at`, `AccessRequest.decided_at`; `DeciderLink.id`, `DeciderLink.request_id`, `DeciderLink.decider_uid`, `DeciderLink.token_hash`, `DeciderLink.created_at`; `AccessRule.id`, `AccessRule.folder_id`, `AccessRule.creator_uid`, `AccessRule.kind`, `AccessRule.value`, `AccessRule.created_at`. Check that table and index names stay within Nextcloud's length limits
- [X] T013 [P] Create entity `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php` and `AccessRequestMapper.php` (`QBMapper`). The entity maps every `AccessRequest.*` field from data-model.md §1, with typed getters for the enum fields `AccessRequest.item_state`, `AccessRequest.requester_type`, `AccessRequest.requested_level`, `AccessRequest.status`, `AccessRequest.decision_source` and `AccessRequest.decided_level`. The mapper provides the queries tested in T005, including `claim(id, uid, now): bool` and `transition(id, from, to, fields): bool` as single conditional `UPDATE … WHERE id = ? AND status = ?` statements (R-10)
- [X] T014 [P] Create entity and mapper for decider links in `apps/files_sharing/lib/AccessRequest/Db/DeciderLink.php` and `DeciderLinkMapper.php` (`DeciderLink.request_id`, `DeciderLink.decider_uid`, `DeciderLink.token_hash`, `DeciderLink.created_at` per data-model.md §2): `findByTokenHash()`, `deleteByRequest()`, `findByRequestAndDecider()`
- [X] T015 [P] Create entity and mapper for rules in `apps/files_sharing/lib/AccessRequest/Db/AccessRule.php` and `AccessRuleMapper.php` (`AccessRule.folder_id`, `AccessRule.creator_uid`, `AccessRule.kind`, `AccessRule.value`, `AccessRule.created_at` per data-model.md §3): `findByFolderIds(int[])`, `findByFolder()`, `deleteByFolder()`
- [X] T016 [P] Create enum `apps/files_sharing/lib/AccessRequest/AccessLevel.php` (`view`, `edit`, `edit_share`; the value set of `AccessRequest.requested_level` and `AccessRequest.decided_level` in data-model.md) with `permissions(bool $isFolder): int`, `fromPermissions(int, bool): ?self`, `isAtLeast(self)` and `min(self, self)` (R-08)
- [X] T017 [P] Declare the six `access_requests_*` keys in `apps/files_sharing/lib/Config/ConfigLexicon.php` (types and defaults per data-model.md §6 and research.md R-20). Add typed accessor `apps/files_sharing/lib/AccessRequest/AccessRequestSettings.php`: `isEnabled()`, `isEmailAllowed()`, `isFederatedAllowed()`, `isAutoApproveEnabled()`, `getExpiryDays()`, `getTrustedServers()`
- [X] T018 [P] Create `apps/files_sharing/lib/AccessRequest/TokenService.php`: `generate(): string` via `ISecureRandom` and `hash(string): string` (SHA-256 hex), used for `AccessRequest.requester_token_hash` and `DeciderLink.token_hash` (R-11)
- [X] T019 [P] Create `apps/files_sharing/lib/AccessRequest/ItemLocator.php` returning a value object `ItemLocation` (`state` = `ok|unknown|out_of_scope|gone`, which feeds `AccessRequest.item_state`; owner UID; owner `Node`; `isFolder`; owner-relative path) from `IUserMountCache`, `IRootFolder` and the mount provider class (R-04)
- [X] T020 Create `apps/files_sharing/lib/AccessRequest/DeciderResolver.php` (depends on T016, T019): `getCandidates(ItemLocation): string[]`, `isDecider(string $uid, int $fileId): bool`, `getCeiling(string $uid, int $fileId): ?AccessLevel`, `getDeciderShareAttributes(string $uid, int $fileId)` for the download restriction. Out-of-office support is added in US7 (R-07)
- [X] T021 [P] Create public typed events `apps/files_sharing/lib/Event/AccessRequestEvent.php` and `apps/files_sharing/lib/Event/AccessRuleEvent.php` with the getters in contracts/events-notifications-audit.md "Typed events"
- [X] T022 [P] Add the OpenAPI types `FilesSharingAccessLevel`, `FilesSharingAccessRequestStatus`, `FilesSharingAccessRequestCard`, `FilesSharingAccessRequest` and `FilesSharingAccessRule` (contracts/ocs-api.md "Types") to `apps/files_sharing/lib/ResponseDefinitions.php`. Add a JSON serialiser `apps/files_sharing/lib/AccessRequest/AccessRequestFormatter.php` that produces these shapes, including `maxApprovableLevel` from the caller's ceiling
- [X] T023 Regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`, then run `build/autoloaderchecker.sh`

**Checkpoint**: T005–T011 pass; the migration runs on SQLite and PostgreSQL (`occ upgrade`, then `occ db:add-missing-indices` reports nothing).

---

## Phase 3: User Story 1 - Local user requests access from a dead-end link (Priority: P1) 🎯 MVP

**Goal**: A logged-in user without access who opens `/f/{fileid}` sees a request card instead of "not found". They can submit, replace and withdraw a request. Deciders are notified in-app and can approve or decline from the notification. Approval creates an ordinary user share owned by the item owner. Activity, the audit log, expiry and the master switch work.

**Independent Test**: With users `alice` and `mia`, alice shares nothing with mia. Mia opens `/f/{id}` and submits an Edit request; alice approves from the notification; mia can now open the item, and the share shows in alice's Sharing tab (quickstart.md scenarios 1–3, 6, 19, 20, 21, 22 and the rollback check).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T024 [P] [US1] Unit tests for `AccessRequestService` in `apps/files_sharing/tests/AccessRequest/AccessRequestServiceTest.php`: create stores a pending row; a second request replaces the first (`replaced`, notifications dismissed, FR-007); a `processing` row cannot be replaced (409); unknown ID stores `item_state = unknown` and notifies no one (R-05); out-of-scope storage → 403 "Ask the folder administrator" (FR-035); requester who already holds the level → 409; message over 1,000 characters refused (FR-002); withdraw (FR-025); `getCardState()` returns `none`/`pending`/`gone`/`out_of_scope`/`has_access`, with the owner name only when enumeration rules allow it (R-06); a request grants no access (FR-012); disabled feature → refused
- [X] T025 [P] [US1] Unit tests for `DecisionService` in `apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php`: approve at the requested and at a lower level; decline with note; the losing concurrent claim gets "Already answered by {name}" (FR-017); a non-decider is refused (FR-013); a level above the ceiling is refused (FR-016) and a level above the requested one too; a policy exception returns the row to `pending` with the hint (FR-019); requester already has access → `approved` with note code `already_has_access`; item gone → `expired` (410); every exit from `pending` deletes decider links, calls `markProcessed` and dispatches `AccessRequestEvent`
- [X] T026 [P] [US1] Unit tests for `ShareGrantService` (user shares) in `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php`: a `TYPE_USER` share on the owner's node with owner as sharer and initiator; permissions from `AccessLevel`; download-restriction attribute copied from the decider; volatile active user set to the owner and restored in `finally` (R-09)
- [X] T027 [P] [US1] Unit tests for both background jobs in `apps/files_sharing/tests/AccessRequest/BackgroundJob/ProcessAccessRequestJobTest.php` and `ExpireAccessRequestsJobTest.php`: fan-out sends one notification per decider and none for `unknown`/`out_of_scope` rows; expiry moves pending rows past `AccessRequest.expires_at` to `expired` and informs the requester; stale `processing` rows return to `pending`; rows whose item is gone expire; terminal rows are purged after 90 days (R-19)
- [X] T028 [P] [US1] Unit tests for the new notifier subjects in `apps/files_sharing/tests/Notification/NotifierAccessRequestTest.php`: `access_request_new` offers the actions `approve` (only within the ceiling), `approve_view` and `decline`; `access_request_approved`/`declined`/`expired`; markup in the requester name appears as plain text (FR-033)
- [X] T029 [P] [US1] Unit tests for the Activity provider in `apps/files_sharing/tests/Activity/Providers/AccessRequestsTest.php`, covering every subject in contracts/events-notifications-audit.md "Activity"
- [X] T030 [P] [US1] Unit tests for `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`: one log line per `AccessRequestEvent`/`AccessRuleEvent` action in the contract's format
- [X] T031 [P] [US1] Controller tests in `apps/files_sharing/tests/Controller/AccessRequestApiControllerTest.php` (requester and decider endpoints, status codes in contracts/ocs-api.md, 404 when disabled, a non-decider's 404 identical to an unknown request) and in `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php` (`GET /request/{fileid}`: card initial state; redirect to `files.view.showFile` when the user has access; redirect to the old target when disabled)
- [X] T032 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: an inaccessible `/f/{id}` redirects to `files_sharing.AccessRequestPage.show` when `files_sharing` is enabled for the user, and keeps the old behaviour otherwise (R-02)
- [X] T033 [P] [US1] Unit test for the `access_requests` capability in `apps/files_sharing/tests/CapabilitiesTest.php`
- [X] T034 [P] [US1] Behat scenarios for local requests in `build/integration/sharing_features/access_requests.feature` with step definitions in `build/integration/features/bootstrap/AccessRequestContext.php` (register the context in `build/integration/config/behat.yml`): create, replace, withdraw, approve creates a user share, decline, concurrent approve (one 200, one 409), unknown ID → 201, disabled → 404

### Implementation for User Story 1

- [X] T035 [US1] Implement `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: `create()` validates `AccessRequest.requested_level`, `AccessRequest.message` and `AccessRequest.requester_type` against data-model.md §1 "Validation rules". It records `AccessRequest.item_state` and `AccessRequest.owner_uid` from `ItemLocator`, sets `AccessRequest.expires_at` from `AccessRequestSettings::getExpiryDays()`, stores `AccessRequest.requester_token_hash`, closes the previous pending row as `replaced` in the same transaction, dispatches `AccessRequestEvent('created')` and enqueues `ProcessAccessRequestJob`. Also implement `withdraw()` and `getCardState()` (data-model.md §5, R-05, R-06). For local requesters, `AccessRequest.requester_name` is the user's display name and `AccessRequest.requester_email` is the user's email
- [X] T036 [US1] Implement `apps/files_sharing/lib/AccessRequest/ShareGrantService.php` for local requesters: run the "already has access" check, create the `TYPE_USER` share through `IShareManager` on the owner's behalf (R-09), catch policy exceptions into a `GrantRefusedException` carrying the translated hint (FR-019), and record the resulting `AccessRequest.share_id`
- [X] T037 [US1] Implement `apps/files_sharing/lib/AccessRequest/DecisionService.php` (depends on T020, T036): `approve(request, uid, level, source)` and `decline(request, uid, note, source)`. Run the decider check and ceiling before claiming (constitution gate G1), then CAS claim, grant, and finalise `AccessRequest.status`, `AccessRequest.decided_by`, `AccessRequest.decision_source`, `AccessRequest.decided_level`, `AccessRequest.decision_note`, `AccessRequest.share_id` and `AccessRequest.decided_at`; on `GrantRefusedException` return the row to `pending`. Add a shared `close(request, status)` helper that deletes decider links, calls `INotificationManager::markProcessed()`, publishes Activity, dispatches `AccessRequestEvent` and notifies the requester (R-10, R-15)
- [X] T038 [US1] Implement `apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessAccessRequestJob.php` (`QueuedJob`, argument `requestId`): skip rows that are not `ok`, resolve candidates through `DeciderResolver`, send one `access_request_new` notification per decider and publish `request_created` Activity. Email fan-out is added in US2, rules in US6 (R-05, R-07)
- [X] T039 [US1] Implement `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireAccessRequestsJob.php` (`TimedJob`, hourly, `TIME_INSENSITIVE`) as described in research.md R-19, using `DecisionService::close()` for expiry
- [X] T040 [US1] Extend `apps/files_sharing/lib/Notification/Notifier.php` with object type `access_request` and the subjects `access_request_new`, `access_request_approved`, `access_request_declined` and `access_request_expired` (contracts/events-notifications-audit.md). Notification actions POST to the OCS approve, approve-view and decline endpoints with `source=notification`; `approve` is omitted above the recipient's ceiling
- [X] T041 [P] [US1] Add the Activity setting `apps/files_sharing/lib/Activity/Settings/AccessRequests.php` (stream on, mail off) and provider `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` for the request subjects (`request_created`, `request_approved`, `request_declined`, `request_withdrawn`, `request_expired`) with object `files`/`{fileId}` (R-17)
- [X] T042 [US1] Register the Activity setting and provider and `ExpireAccessRequestsJob` in `apps/files_sharing/appinfo/info.xml`
- [X] T043 [P] [US1] Add `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` that logs `AccessRequestEvent` and `AccessRuleEvent` in the format from contracts/events-notifications-audit.md "Audit log", and register it in `apps/admin_audit/lib/AppInfo/Application.php`
- [X] T044 [P] [US1] Add `apps/files_sharing/lib/Listener/AccessRequestNodeDeletedListener.php`: on `NodeDeletedEvent`, expire pending requests for the deleted file ID. Register it in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T045 [US1] Implement `apps/files_sharing/lib/Controller/AccessRequestApiController.php` (`OCSController`, `#[ApiRoute]`, `#[NoAdminRequired]`) with the requester endpoints `GET /card/{fileId}`, `POST /` (`#[UserRateLimit(limit: 20, period: 3600)]`) and `DELETE /{id}`, and the decider endpoints `GET /file/{fileId}`, `POST /{id}/approve`, `POST /{id}/approve-view` and `POST /{id}/decline`, exactly as in contracts/ocs-api.md. Return 404 for everything when the feature is disabled. Rule endpoints and `upgradeShareId` handling are added in US6 and US3
- [X] T046 [US1] Implement `apps/files_sharing/lib/Controller/AccessRequestPageController.php` with `GET /request/{fileid}` (`#[FrontpageRoute]`, `#[NoAdminRequired]`, `#[NoCSRFRequired]`): provide initial state `accessRequestCard` and `accessLevels`, render `templates/access-request.php` with the `access-request` script, and handle the redirects in contracts/pages.md (has access, disabled, anonymous → public page)
- [X] T047 [US1] Change `apps/files/lib/Controller/ViewController.php::showFile()`: when `redirectToFile()` throws `NotFoundException` and `files_sharing` is enabled for the user, redirect (303) to `files_sharing.AccessRequestPage.show` (R-02)
- [X] T048 [P] [US1] Add `access_requests: { enabled, levels }` to `apps/files_sharing/lib/Capabilities.php`
- [X] T049 [P] [US1] Add the frontend API client `apps/files_sharing/src/services/AccessRequestService.ts` (`@nextcloud/axios` + `generateOcsUrl`) for card, create, withdraw, list, approve, approve-view and decline, with types in `apps/files_sharing/src/types/accessRequest.ts`
- [X] T050 [US1] Build the card UI in `apps/files_sharing/src/access-request/AccessRequestCard.vue` and wire it into `apps/files_sharing/src/access-request/main.ts`. States: level picker (View, Edit, Edit & share), message field with 1,000-character counter, "Request access", pending state with level and "Withdraw", "This item no longer exists", "Ask the folder administrator". Show the owner avatar and name only when present in the card data. No item metadata (FR-002, FR-003)
- [X] T051 [P] [US1] Vitest spec `apps/files_sharing/src/access-request/AccessRequestCard.spec.ts`: each card state renders; a name or message with markup is shown literally; withdraw calls the API
- [X] T052 [US1] Add a "Request access" link to `/apps/files_sharing/request/{fileid}` in `apps/files/src/views/ReferenceFileWidget.vue` where an inaccessible `/f/{id}` link currently shows "could not be found" (R-21, AGENTS.md embedded contexts)
- [X] T053 [US1] Regenerate `apps/files_sharing/openapi.json` (`composer run openapi`) and run `build/openapi-checker.sh`
- [X] T054 [P] [US1] Playwright e2e `tests/playwright/e2e/files_sharing/access-requests.spec.ts`: mia opens `/f/{id}`, requests Edit, alice approves from the notification, mia opens the file

**Checkpoint**: US1 works on its own. Validate quickstart.md scenarios 1–3, 6, 19–22 and the rollback check on a live instance.

---

## Phase 4: User Story 2 - Deciders answer requests in one click (Priority: P1)

**Goal**: Every decider also gets an email with Approve / Approve as View only / Decline links. The links open a confirmation page that works without login, is bound to one decider by a per-decider secret, and respects the ceiling. The Files sidebar gets a Requests section with a level picker. The first decision wins everywhere.

**Independent Test**: Create a pending request on an item with an owner and an extra user with View+Share. The extra user approves from their email link in a private window; the share exists, the owner's notification is dismissed, the owner's email link reports "Already answered by Lukas", and Approve (Edit) is absent or refused for the View+Share decider (quickstart.md scenarios 2, 4, 5).

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Unit tests for `AccessRequestMailer` (decider email) in `apps/files_sharing/tests/AccessRequest/AccessRequestMailerTest.php`: one email per decider with an email address, in the decider's language; the approve link is omitted above the ceiling; the requester name and message are passed as escaped text; no email when the decider has no address
- [X] T056 [P] [US2] Extend `apps/files_sharing/tests/AccessRequest/BackgroundJob/ProcessAccessRequestJobTest.php`: one `DeciderLink` per decider with a unique hashed token; raw tokens reach only the mailer
- [X] T057 [P] [US2] Controller tests for the email decision flow in `apps/files_sharing/tests/Controller/AccessRequestPublicControllerTest.php` and `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`: `GET /request/decide/{token}` never mutates (FR-022); the POST derives the decider only from the token (FR-021); a requester token or modified token → 404 with throttle; not pending / expired / decider lost Share → current-state page (FR-023); level above the ceiling → 403; already answered → 409 with the name
- [X] T058 [P] [US2] Behat scenarios in `build/integration/sharing_features/access_requests.feature`: decide via token, token separation (requester token rejected on the decide route), ceiling for a View+Share decider, a decider who lost Share is refused
- [X] T059 [P] [US2] Vitest specs `apps/files_sharing/src/components/SharingAccessRequests.spec.ts` and `apps/files_sharing/src/access-request/DecidePage.spec.ts`: the level picker defaults to the requested level and offers only levels ≤ min(requested, `maxApprovableLevel`) (US2-AS6); "Already answered by …" state

### Implementation for User Story 2

- [X] T060 [US2] Implement `apps/files_sharing/lib/AccessRequest/AccessRequestMailer.php` with the decider template "new request" (`IMailer::createEMailTemplate('files_sharing.AccessRequestNew')`, buttons to `…/request/decide/{token}?action=approve|approve_view|decline`, plus "Open in Files"), localised per recipient (R-16)
- [X] T061 [US2] Extend `apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessAccessRequestJob.php` to create a `DeciderLink` per decider (`DeciderLink.decider_uid`, `DeciderLink.token_hash` per data-model.md §2, through `TokenService`) and send the decider email
- [X] T062 [US2] Add `DecisionService::resolveDeciderLink(string $token)` to `apps/files_sharing/lib/AccessRequest/DecisionService.php`. It returns the request and decider only when every `DeciderLink` validity condition in data-model.md §2 holds, otherwise a state object (answered by / expired / gone / invalid). Decisions made with a link use `decision_source = email`
- [X] T063 [US2] Add `GET /request/decide/{token}` (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_sharing_access_request')]`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`: read-only confirmation page with initial state (request summary, item name, preselected action, allowed levels), or the current-state page; unknown tokens are throttled
- [X] T064 [US2] Create `apps/files_sharing/lib/Controller/AccessRequestPublicController.php` with `POST /request/decide/{token}` (`#[PublicPage]`, CSRF required, brute-force protected): body `action`, `level?`, `note?`; outcomes as in contracts/pages.md
- [X] T065 [US2] Build `apps/files_sharing/src/access-request/DecidePage.vue` and wire it into `apps/files_sharing/src/access-request/decide.ts`: summary as plain text, action choice, level picker capped by the ceiling, optional decline note, confirm button, result and current-state views
- [X] T066 [US2] Build `apps/files_sharing/src/components/SharingAccessRequests.vue`: pending requests for the item (from `GET /file/{fileId}`) with avatar, name, message, requested level, level picker, Approve, Decline with note (`source=sidebar`), and 409/422 messages shown inline
- [X] T067 [US2] Mount the Requests section in `apps/files_sharing/src/views/SharingTab.vue`, only for users whose permissions on the node include Share and only when the capability is enabled
- [X] T068 [US2] Regenerate `apps/files_sharing/composer/composer/autoload_*.php` and `apps/files_sharing/openapi.json`; run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`

**Checkpoint**: US1 and US2 work together. Validate quickstart.md scenarios 2, 4 and 5 on a live instance.

---

## Phase 5: User Story 3 - Request a higher level on an item already shared with me (Priority: P2)

**Goal**: A user with a share below Edit & share can choose "Request edit access" in the sidebar. Approval raises the existing share instead of creating a second one.

**Independent Test**: Give jonas a View share, request Edit, approve; the same share ID now has Edit and no new share exists (quickstart.md scenario 7).

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestServiceTest.php`: `upgradeShareId` must reference a share targeting the requester, and the requested level must be strictly higher than the current one (data-model.md `AccessRequest.upgrade_share_id`, `AccessRequest.requested_level`); requests at `edit_share` are refused
- [X] T070 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php`: the upgrade updates the permissions of the existing share; if the share is gone or retargeted, a new user share is created (US3-AS3)
- [X] T071 [P] [US3] Vitest spec `apps/files_sharing/src/components/RequestMoreAccess.spec.ts`: hidden at Edit & share (US3-AS2); offers only higher levels
- [X] T072 [P] [US3] Behat scenario in `build/integration/sharing_features/access_requests.feature`: View share → request Edit → approve → same share ID with Edit

### Implementation for User Story 3

- [X] T073 [US3] Support `upgradeShareId` in `AccessRequestService::create()` (`apps/files_sharing/lib/AccessRequest/AccessRequestService.php`) and `POST /` (`apps/files_sharing/lib/Controller/AccessRequestApiController.php`), storing `AccessRequest.upgrade_share_id` (data-model.md §1). Set `isUpgrade` in `AccessRequestFormatter`
- [X] T074 [US3] Add the upgrade path to `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`: `IShareManager::updateShare()` with the new permissions when the share still exists and targets the requester; otherwise fall back to a new share (R-09)
- [X] T075 [US3] Build `apps/files_sharing/src/components/RequestMoreAccess.vue` (level picker with higher levels, message, send, pending state with withdraw) and show it under the current user's own share entry in `apps/files_sharing/src/views/SharingTab.vue` when their level is below `edit_share`
- [X] T076 [US3] Regenerate `apps/files_sharing/openapi.json` and run `build/openapi-checker.sh`

**Checkpoint**: Validate quickstart.md scenario 7 on a live instance.

---

## Phase 6: User Story 4 - People without an account and users on other Nextcloud servers request access (Priority: P2)

**Goal**: The login page links to a public request form for internal file links. Visitors submit name, email or Federated Cloud ID, level and message. Approval creates an email share or a federated share. Federated avatars are looked up safely. The form is rate-limited and never reveals whether the item exists.

**Independent Test**: Log out, open `/f/{id}`, follow the login-page link, submit with an email address, approve as decider; an email share for that address exists and its link is emailed (quickstart.md scenarios 8–13).

### Tests for User Story 4 ⚠️

- [X] T077 [P] [US4] Extend `tests/Core/Controller/LoginControllerTest.php`: `loginAccessRequestUrl` is set only for a `redirect_url` whose path matches `files.view.showFile` with a numeric ID, the feature is enabled and a non-local requester type is allowed; it is never set for other targets (FR-005)
- [X] T078 [P] [US4] Controller tests in `apps/files_sharing/tests/Controller/AccessRequestPublicControllerTest.php` for `POST /request/{fileid}/public`: identical `200 {status:"sent"}` for existing and unknown IDs; field validation of `AccessRequest.requester_name`, `AccessRequest.requester_id` and `AccessRequest.message` (data-model.md §1 "Validation rules", including rejection of a local Cloud ID); 403 for a disabled requester type (US4-AS6); rate-limit attributes present. Tests in `AccessRequestPageControllerTest.php` for `GET /request/{fileid}/public`: no item lookup; logged-in users redirected
- [X] T079 [P] [US4] Unit tests for `RemoteProfileFetcher` in `apps/files_sharing/tests/AccessRequest/RemoteProfileFetcherTest.php`: default client policy keeps local-address protection; trusted hostname or range → local addresses allowed with redirects disabled and the IP pinned; non-image, oversize or default-avatar responses are not stored; failures never throw; display name comes from `resolveCloudId()` or the form (R-14)
- [X] T080 [P] [US4] Extend `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php`: `TYPE_EMAIL` share for `email` requesters and `TYPE_REMOTE` share for `federated` requesters; sharebymail or federation disabled → `GrantRefusedException`
- [X] T081 [P] [US4] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestMailerTest.php`: requester confirmation email for email and federated requesters in the instance default language; decision emails (approved, declined with note, expired) that do not name the item for non-approved outcomes
- [X] T082 [P] [US4] Behat scenarios in `build/integration/sharing_features/access_requests.feature` with the fake SMTP helper: public submit → confirmation mail; approve → email share; same response for an unknown ID; 21st submission → 429
- [X] T083 [P] [US4] Vitest specs `apps/files_sharing/src/access-request/PublicRequestForm.spec.ts` and `core/src/views/Login.spec.ts` (if no spec for `Login.vue` exists yet, create it next to the view): the form offers only allowed requester types; the neutral confirmation; the login link shows only with `loginAccessRequestUrl`

### Implementation for User Story 4

- [X] T084 [US4] Extend `AccessRequestService::create()` in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` for `email` and `federated` requesters: validate `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_name` and `AccessRequest.requester_email` per data-model.md §1 "Validation rules" (`IEmailValidator`, `ICloudIdManager`, allowed by `AccessRequestSettings`); store the normalised identifier; send the requester confirmation email
- [X] T085 [US4] Implement `apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php` (R-14) using `IClientService`, `OCP\Security\Ip\IFactory`, `IImage` and `IAppData` folder `access-request-avatars` (data-model.md §7). Set `AccessRequest.has_avatar` (data-model.md §1) only after a valid image is stored, and delete the avatar file together with the request row in `ExpireAccessRequestsJob` purge
- [X] T086 [US4] Add email and federated grants to `apps/files_sharing/lib/AccessRequest/ShareGrantService.php` (`TYPE_EMAIL` with recipient `AccessRequest.requester_id`, `TYPE_REMOTE` with the Cloud ID); sharebymail delivers the share link and password mail itself (R-09, FR-019)
- [X] T087 [US4] Add requester templates (confirmation with "See your request", approved, declined, expired) to `apps/files_sharing/lib/AccessRequest/AccessRequestMailer.php`, and send the decision and expiry emails to non-local requesters from `DecisionService::close()` in `apps/files_sharing/lib/AccessRequest/DecisionService.php` (FR-020)
- [X] T088 [US4] Add `GET /request/{fileid}/public` to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`: no item lookup; initial state has only `fileId`, `allowEmail` and `allowFederated`; logged-in users are redirected to `/request/{fileid}`
- [X] T089 [US4] Add `POST /request/{fileid}/public` to `apps/files_sharing/lib/Controller/AccessRequestPublicController.php` (`#[PublicPage]`, CSRF, `#[AnonRateLimit(limit: 20, period: 3600)]`, `#[UserRateLimit(limit: 20, period: 3600)]`): validate, call `RemoteProfileFetcher` for Cloud IDs, create the request and return the identical `{status:"sent"}` for any `fileid` (R-05, R-13)
- [X] T090 [US4] Build `apps/files_sharing/src/access-request/PublicRequestForm.vue` (name, email or Cloud ID, level, message, neutral confirmation "Your request was sent. We'll email you about it.") and select it in `apps/files_sharing/src/access-request/main.ts` when the page is in public mode
- [X] T091 [US4] Provide initial state `loginAccessRequestUrl` in `core/Controller/LoginController.php::showLoginForm()` (R-03: string comparison against `linkToRoute('files.view.showFile', …)`, `IAppManager::isEnabledForAnyone('files_sharing')` and the `files_sharing` app config through `IAppConfig`; no item lookup)
- [X] T092 [US4] Render "Don't have an account here? Request access" from `loginAccessRequestUrl` in `core/src/views/Login.vue`
- [X] T093 [US4] Add `GET /request/avatar/{requestId}` (logged-in decider check) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`, and show stored federated avatars in `apps/files_sharing/src/components/SharingAccessRequests.vue` and the notifier, with the default avatar otherwise
- [X] T094 [US4] Regenerate `apps/files_sharing/composer/composer/autoload_*.php` and `apps/files_sharing/openapi.json`; run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`; rebuild the core frontend bundle (`npm run build`)

**Checkpoint**: Validate quickstart.md scenarios 8–13 on a live instance, including the response and timing comparison for an unknown ID.

---

## Phase 7: User Story 5 - Requester follows and withdraws a request (Priority: P2)

**Goal**: Every requester gets a "See your request" link to a status page that works without login. It shows status, level and the request as deciders see it, and allows withdrawal while pending. It never allows deciding.

**Independent Test**: Submit a public request, open the status link from the confirmation email in a private window, withdraw; deciders' notifications are dismissed (quickstart.md scenario 14).

### Tests for User Story 5 ⚠️

- [X] T095 [P] [US5] Controller tests in `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php` and `AccessRequestPublicControllerTest.php`: `GET /request/status/{token}` shows status, level and "as deciders see it"; decider names only for local requesters (R-05 point 4); `canWithdraw` only while pending (US5-AS3); unknown or decider token → 404 with throttle (US5-AS4); `POST …/withdraw` → 200/409/404; `GET …/avatar` returns the stored or default avatar; purged rows → "This request is no longer available"
- [X] T096 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestMailerTest.php`: local requesters also get the confirmation email with the status link when they have an email address (FR-011)
- [X] T097 [P] [US5] Vitest spec `apps/files_sharing/src/access-request/StatusPage.spec.ts`: each status renders; withdraw only while pending; plain-text rendering of name and message
- [X] T098 [P] [US5] Behat scenario in `build/integration/sharing_features/access_requests.feature`: withdraw via the status token dismisses deciders' notifications; the status token cannot decide

### Implementation for User Story 5

- [X] T099 [US5] Add `AccessRequestService::findByRequesterToken()` and `withdrawByToken()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` (lookup by `AccessRequest.requester_token_hash`, data-model.md §1). Send the confirmation email with the status link to local requesters too
- [X] T100 [US5] Add `GET /request/status/{token}` and `GET /request/status/{token}/avatar` (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_sharing_access_request')]`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`, with decider names filtered as in R-05 point 4 and R-06
- [X] T101 [US5] Add `POST /request/status/{token}/withdraw` (`#[PublicPage]`, CSRF, brute-force protected) to `apps/files_sharing/lib/Controller/AccessRequestPublicController.php`
- [X] T102 [US5] Build `apps/files_sharing/src/access-request/StatusPage.vue` and wire it into `apps/files_sharing/src/access-request/status.ts`

**Checkpoint**: Validate quickstart.md scenario 14 on a live instance.

---

## Phase 8: User Story 6 - Auto-approve rules on folders (Priority: P3)

**Goal**: Deciders add group or domain rules on folders. A matching request is approved at View at once, attributed to the rule and its creator, and any remainder above View stays pending. Rules lapse when their creator loses decider rights or group membership.

**Independent Test**: Add a group rule on folder P; a group member requests access to a file in P; a View share exists immediately and Activity shows "approved automatically (rule by alice)" (quickstart.md scenarios 15–17).

### Tests for User Story 6 ⚠️

- [X] T103 [P] [US6] Unit tests for `RuleService` in `apps/files_sharing/tests/AccessRequest/RuleServiceTest.php`: add validates feature enabled, decider of a folder in scope, group membership (US6-AS2), domain syntax and IDN normalisation (data-model.md `AccessRule.kind`, `AccessRule.value`); duplicates → 409; evaluation walks ancestors; a rule lapses when its creator lost Share or the group (US6-AS4); domain matches are exact; disabled feature → no rule applies (US6-AS5); removal by any decider (FR-028)
- [X] T104 [P] [US6] Extend `apps/files_sharing/tests/AccessRequest/BackgroundJob/ProcessAccessRequestJobTest.php`: a rule match on a View request → `approved` with `decision_source = rule`; a match on Edit → View share, row stays `pending` with `AccessRequest.upgrade_share_id` and `AccessRequest.auto_rule_id` set (data-model.md §1); a domain match → email share whose link goes by email only
- [X] T105 [P] [US6] Extend `apps/files_sharing/tests/Controller/AccessRequestApiControllerTest.php` for the rule endpoints and `apps/files_sharing/tests/Activity/Providers/AccessRequestsTest.php` for `request_auto_approved`, `rule_added` and `rule_removed`
- [X] T106 [P] [US6] Vitest spec `apps/files_sharing/src/components/SharingAccessRules.spec.ts` and Behat scenarios in `build/integration/sharing_features/access_requests.feature` for group and domain rules

### Implementation for User Story 6

- [X] T107 [US6] Implement `apps/files_sharing/lib/AccessRequest/RuleService.php`: `list()`, `add()` and `remove()` for `AccessRule` rows (validation per data-model.md §3 "Validation", values `AccessRule.kind` and `AccessRule.value`; the domain is lower-cased and IDN-encoded with `idn_to_ascii`) dispatching `AccessRuleEvent` and Activity; `findApplicableRule(AccessRequest, ItemLocation)` per data-model.md §3 "Applicability at evaluation time" (R-18)
- [X] T108 [US6] Apply rules in `apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessAccessRequestJob.php` before notifying deciders: grant View through `ShareGrantService` attributed to the rule creator with `decision_source = rule`, recording `AccessRequest.auto_rule_id` (data-model.md §1). If more than View was requested, keep the row pending as an upgrade request and notify deciders. Domain-rule approvals send the "access granted" email to the requester only (FR-027)
- [X] T109 [US6] Add the rule endpoints `GET /rules/{folderId}`, `POST /rules/{folderId}` and `DELETE /rules/{folderId}/{ruleId}` (contracts/ocs-api.md; 403 when auto-approve is disabled) to `apps/files_sharing/lib/Controller/AccessRequestApiController.php`, and include `autoRule` in `AccessRequestFormatter`
- [X] T110 [P] [US6] Add the subjects `request_auto_approved`, `rule_added` and `rule_removed` to `apps/files_sharing/lib/Activity/Providers/AccessRequests.php`
- [X] T111 [P] [US6] Delete rules of a deleted folder in `apps/files_sharing/lib/Listener/AccessRequestNodeDeletedListener.php`, and purge rules whose folder no longer exists in `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireAccessRequestsJob.php`
- [X] T112 [US6] Build `apps/files_sharing/src/components/SharingAccessRules.vue` (list, add group from the decider's own groups or domain, remove) and show it under Requests → Rules for folders in `apps/files_sharing/src/views/SharingTab.vue` when auto-approve is enabled
- [X] T113 [US6] Regenerate `apps/files_sharing/composer/composer/autoload_*.php` and `apps/files_sharing/openapi.json`; run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`

**Checkpoint**: Validate quickstart.md scenarios 15–17 on a live instance.

---

## Phase 9: User Story 7 - Owner out of office (Priority: P3)

**Goal**: If the owner is out of office when a request is created, the last modifier of the item is notified too, but only if they are already a decider.

**Independent Test**: Set the owner out of office; last modification by a user with Share → notified; repeat with an editor without Share → not notified (quickstart.md scenario 18).

### Tests for User Story 7 ⚠️

- [X] T114 [P] [US7] Extend `apps/files_sharing/tests/AccessRequest/DeciderResolverTest.php`: owner out of office and last modifier with Share → added; without Share → not added; `files_versions` disabled or author unknown → nobody added; availability coordinator disabled → nobody added (FR-014)

### Implementation for User Story 7

- [X] T115 [US7] Add `getNotificationRecipients(ItemLocation)` to `apps/files_sharing/lib/AccessRequest/DeciderResolver.php`: candidates plus the last modifier (from `IVersionManager` author metadata) when `IAvailabilityCoordinator` reports the owner's out-of-office as in effect, but only after the decider check (R-07)
- [X] T116 [US7] Use `getNotificationRecipients()` for notifications, decider links and emails in `apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessAccessRequestJob.php`

**Checkpoint**: Validate quickstart.md scenario 18 on a live instance.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Admin settings UI, static checks and end-to-end validation for all stories.

- [X] T117 [P] Provide initial state for the six `access_requests_*` settings in `apps/settings/lib/Settings/Admin/Sharing.php`, and add a test in `apps/settings/tests/Settings/Admin/SharingTest.php`
- [X] T118 Add the "Access requests" block (master switch; requests from people without an account and from other servers, each with a "follow sharing setting" default; auto-approve rules; expiry 1–90 days; trusted remote servers list) to `apps/settings/src/sections/sharing/` (component in `components/`, wired into the existing sharing settings view and saved through its existing app-config service), with a Vitest spec next to the component (FR-031)
- [X] T119 [P] Extend `tests/playwright/e2e/files_sharing/access-requests.spec.ts` with the sidebar decision, upgrade, public form and rule journeys
- [X] T120 Run `composer run psalm` and fix new findings in the changed files; run `composer run cs:fix` on the changed PHP files
- [X] T121 Run `build/autoloaderchecker.sh`, `build/openapi-checker.sh` and `npm run lint` across the changed apps and fix all findings
- [X] T122 Run all automated checks in quickstart.md "Automated checks" on SQLite and PostgreSQL (`NOCOVERAGE=0 ./autotest.sh pgsql …`)
- [ ] T123 Validate all quickstart.md manual scenarios 1–22 and the disable/rollback check on a live instance, and write concrete test steps for the contributor in the PR descriptions (AGENTS.md)
- [X] T124 Security review against SC-006 by hand: no item metadata or thumbnail on public pages, no decision with a requester token or forged identity, no approval above the ceiling, no remote lookup of a non-allowed internal address. Report any finding to the contributor only, not in public issues (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP and provides `AccessRequestService`, `DecisionService`, `ShareGrantService`, the jobs, the notifier, Activity, audit and the API controller that later stories extend.
- **US2 (Phase 4)**: Depends on US1 (adds the email channel and sidebar on top of `DecisionService`).
- **US3 (Phase 5)**: Depends on US1. The "Request edit access" UI sits in `SharingTab.vue` next to the US2 section, so do US2 first when both are in flight.
- **US4 (Phase 6)**: Depends on US1 and US2, as the spec says ("depends on Stories 1–2"); it reuses `AccessRequestMailer` from US2.
- **US5 (Phase 7)**: Depends on US4 for the requester mail templates and the public controller.
- **US6 (Phase 8)**: Depends on US1. Domain rules need US4 (email requesters); group rules work with US1 alone.
- **US7 (Phase 9)**: Depends on US1 only (and on US2 if decider emails should also go to the last modifier).
- **Polish (Phase 10)**: Depends on the stories being shipped. T117–T118 can start any time after Foundational because they only read and write app config.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─> US2 ─┬─> US4 ─> US5
                            │        └─> US3
                            ├─> US6 (domain rules after US4)
                            └─> US7
```

### Within Each User Story

- Tests first, and they must fail before implementation.
- Entities and value types → services → jobs and listeners → controllers → frontend → autoloader/OpenAPI regeneration.
- Tasks that edit the same file are sequential, even across stories: `AccessRequestService.php`, `DecisionService.php`, `ShareGrantService.php`, `ProcessAccessRequestJob.php`, `AccessRequestApiController.php`, `AccessRequestPageController.php`, `AccessRequestPublicController.php`, `SharingTab.vue`, `access_requests.feature` and `appinfo/info.xml`.

### Parallel Opportunities

- Setup: T002, T003 and T004.
- Foundational tests T005–T011 together; then T013–T019, T021 and T022 together; T020 after T016 and T019.
- US1: tests T024–T034 together; T041, T043, T044, T048 and T049 in parallel with the service work.
- US2: tests T055–T059 together; the frontend tasks T065–T066 in parallel with the controller tasks T063–T064 once T062 is done.
- US4: tests T077–T083 together; core tasks T091–T092 in parallel with the `files_sharing` work; T085 in parallel with T086.
- US6 and US7 can be developed in parallel by different people after US1. Their only shared file, `ProcessAccessRequestJob.php`, needs a sequential merge.
- Polish: T117 and T119 in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for AccessRequestService in apps/files_sharing/tests/AccessRequest/AccessRequestServiceTest.php"
Task: "Unit tests for DecisionService in apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php"
Task: "Unit tests for ShareGrantService in apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php"
Task: "Notifier tests in apps/files_sharing/tests/Notification/NotifierAccessRequestTest.php"
Task: "Audit listener tests in apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php"
Task: "ViewController redirect tests in apps/files/tests/Controller/ViewControllerTest.php"

# Independent implementation files once the services exist:
Task: "Activity setting + provider in apps/files_sharing/lib/Activity/"
Task: "Audit listener in apps/admin_audit/lib/Listener/AccessRequestEventListener.php"
Task: "Node-deleted listener in apps/files_sharing/lib/Listener/AccessRequestNodeDeletedListener.php"
Task: "Capability in apps/files_sharing/lib/Capabilities.php"
Task: "Frontend API client in apps/files_sharing/src/services/AccessRequestService.ts"
```

## Parallel Example: User Story 4

```bash
Task: "LoginController tests in tests/Core/Controller/LoginControllerTest.php"
Task: "RemoteProfileFetcher tests in apps/files_sharing/tests/AccessRequest/RemoteProfileFetcherTest.php"
Task: "Public controller tests in apps/files_sharing/tests/Controller/AccessRequestPublicControllerTest.php"

Task: "Login link in core/Controller/LoginController.php + core/src/views/Login.vue"
Task: "RemoteProfileFetcher in apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Recommend that the contributor open a discussion ticket before starting (plan.md advisory G7). The agent does not open it.
2. Complete Phase 1 (Setup) and Phase 2 (Foundational).
3. Complete Phase 3 (US1): the dead end becomes a card, and decisions are made from the notification.
4. **STOP and VALIDATE**: run the US1 tests and quickstart.md scenarios 1–3, 6 and 19–22 on a live instance.
5. Open PR 1 (foundation + US1) behind the master switch.

### Incremental Delivery (stacked PRs, plan.md "Delivery Slices")

1. PR 1: Setup + Foundational + US1 → MVP.
2. PR 2: US2 (email decisions + sidebar Requests section).
3. PR 3: US3 (upgrade requests).
4. PR 4: US4 + US5 (visitors, federated requesters, login link, status page).
5. PR 5: US6 (auto-approve rules).
6. PR 6: US7 + Polish (out-of-office, admin settings UI, final checks).

The plan estimates 5–7k changed lines in total. Warn the contributor if any single PR grows towards several thousand lines, and split it further (AGENTS.md).

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together.
2. Then: developer A on US2 → US4 → US5; developer B on US3 and US7; developer C on US6 (group rules first, domain rules after US4) and the admin settings UI (T117–T118).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Open conflicts recorded in research.md R-05 (status page decider names for non-local requesters; neutral confirmation for domain auto-approval) and R-14 (federated display name not fetched remotely) are implemented as research.md decides. The spec owner still has to reflect them in spec.md FR-024, US6-AS3 and FR-029; `/speckit-analyze` should flag them.
- Commit after each task or logical group using Conventional Commits and the `Assisted-by:` trailer; the contributor signs off.
- Stop at any checkpoint and validate the story on its own.
