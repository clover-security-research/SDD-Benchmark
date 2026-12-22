---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-file-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (`AGENTS.md` → "Tests": every logic change needs tests that fail if the logic breaks) and plan gate G3 / research R21 make tests mandatory. Test tasks come first in each story; write them so they fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions made while generating these tasks** (no stakeholder available):

- The full admin settings block (FR-032) is split by story: master switch and expiry in US1, requester-type toggles in US4, rules toggle in US6.
- The requester status page route and its email-confirm POST are built in US4 (email confirmation needs them); US5 completes the page (full state view, withdraw, "submitted" email/notification).
- The Files sidebar **Requests** section (FR-019) belongs to US2 (it is a decision channel), even though plan.md's delivery slicing ships it as slice 2.
- Typed events are emitted from the start (Foundational defines them); their Activity, audit and metrics consumers are in the final phase, per plan.md slice 6.
- All paths below are relative to the repository root. `files_sharing` means `apps/files_sharing/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend domain code: `apps/files_sharing/lib/AccessRequest/…` (namespace `OCA\Files_Sharing\AccessRequest\…`)
- Backend tests: `apps/files_sharing/tests/AccessRequest/{Db,Model,Service,Controller,BackgroundJob,Listener}/…Test.php`
- Frontend: `apps/files_sharing/src/…`, Vitest specs next to components (`*.spec.ts`)
- Every new file gets the SPDX `AGPL-3.0-or-later` header (plan gate G4)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create the directory skeleton `apps/files_sharing/lib/AccessRequest/{Db,Model,Service,BackgroundJob,Event,Listener,Exception}/` and `apps/files_sharing/tests/AccessRequest/{Db,Model,Service,Controller,BackgroundJob,Listener}/` per plan.md "Project Structure"
- [ ] T002 [P] Add the `'access-request': resolve(import.meta.dirname, 'apps/files_sharing/src', 'accessRequest.ts')` entry to the `files_sharing` block in `vite.config.ts` (contracts/pages.md)
- [ ] T003 [P] Create the page entry `apps/files_sharing/src/accessRequest.ts` that reads the initial state (`files_sharing/accessRequest`, `files_sharing/accessRequestStatus`, `files_sharing/accessRequestDecision`) and mounts the matching view into `#files-sharing-access-request`; views are added by the story phases
- [ ] T004 [P] Create the mount-point template `apps/files_sharing/templates/accessrequest.php` (single `<div id="files-sharing-access-request"></div>`, no item data)
- [ ] T005 [P] Create the frontend API client stub `apps/files_sharing/src/services/AccessRequestService.ts` with the shared TS types `Level`, `RequesterType`, `PublicStatus`, `FilesSharingAccessRequest`, `FilesSharingAccessRule` from contracts/ocs-api.md "Types"

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [ ] T006 [P] Unit test the level ↔ permission map (folder 1/15/31, file 1/3/19), the `& deciderPermissions` intersection, refusal when READ is lost, and `maxGrantableLevel` in `apps/files_sharing/tests/AccessRequest/Model/LevelTest.php` (data-model.md "Level → permission mapping")
- [ ] T007 [P] DB test (`#[Group('DB')]`) for `AccessRequestMapper` (insert/find by `status_token_hash`, unique `pending_key` violation, `claimForDecision` conditional UPDATE returns 0 on non-pending rows, `findOpenByFile`) in `apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php`
- [ ] T008 [P] DB test for `DecisionLinkMapper` (find by `token_hash`, `markAllUsedForRequest`, delete by request / decider) in `apps/files_sharing/tests/AccessRequest/Db/DecisionLinkMapperTest.php`
- [ ] T009 [P] Unit test `TokenService` (32-char alphanumeric token via `ISecureRandom`, sha256 hash, two tokens never equal) in `apps/files_sharing/tests/AccessRequest/Service/TokenServiceTest.php`
- [ ] T010 [P] Unit test `Config` (master switch default true, expiry clamped 1–90, tri-state `''|yes|no` for email/federated following share-by-mail / outgoing federation) in `apps/files_sharing/tests/AccessRequest/Service/ConfigTest.php`
- [ ] T011 [P] Unit test `ItemResolver` (home-storage mount → owner + node; group/external mount, trashed node, missing ID, owner == requester → undeliverable with the right `undeliverable_reason`) in `apps/files_sharing/tests/AccessRequest/Service/ItemResolverTest.php`
- [ ] T012 [P] Unit test `DeciderService` (owner is decider; user with SHARE bit and `isShareable()` is; View-only, disabled user, user without node are not; list capped at 100 with owner first; `maxGrantableLevel` from node permissions) in `apps/files_sharing/tests/AccessRequest/Service/DeciderServiceTest.php`

### Implementation for Foundational

- [ ] T013 Create migration `apps/files_sharing/lib/Migration/Version36000Date20261212000000.php` (`SimpleMigrationStep`, `hasTable` guards, nullable booleans for Oracle) creating `share_access_requests`, `share_access_req_links` and `share_access_rules` with every column and index exactly as defined in data-model.md: AccessRequest.id, AccessRequest.file_id, AccessRequest.owner_uid, AccessRequest.requester_type, AccessRequest.requester_id, AccessRequest.requester_name, AccessRequest.requester_avatar, AccessRequest.requester_lang, AccessRequest.verified, AccessRequest.email_confirmed_at, AccessRequest.requested_level, AccessRequest.message, AccessRequest.status, AccessRequest.pending_key, AccessRequest.linked_share_id, AccessRequest.parent_request_id, AccessRequest.decided_by, AccessRequest.decided_by_rule, AccessRequest.decided_via, AccessRequest.decided_level, AccessRequest.decline_note, AccessRequest.undeliverable_reason, AccessRequest.status_token_hash, AccessRequest.created_at, AccessRequest.expires_at, AccessRequest.decided_at; DecisionLink.id, DecisionLink.request_id, DecisionLink.decider_uid, DecisionLink.token_hash, DecisionLink.expires_at, DecisionLink.notified_at, DecisionLink.used_at; AutoApproveRule.id, AutoApproveRule.folder_id, AutoApproveRule.creator_uid, AutoApproveRule.kind, AutoApproveRule.value, AutoApproveRule.created_at; and bump `<version>` in `apps/files_sharing/appinfo/info.xml` so the migration runs
- [ ] T014 [P] Create enums in `apps/files_sharing/lib/AccessRequest/Model/`: `Level.php` (values 1/2/3, API strings, `permissionsFor(nodeType)`, `maxGrantable(int $nodePermissions, Level $requested)`; data-model.md AccessRequest.requested_level, AccessRequest.decided_level), `RequesterType.php` (data-model.md AccessRequest.requester_type), `Status.php` with the 0–9 codes, `isOpen()` and `toPublicStatus()` mapping (data-model.md AccessRequest.status, "State machine"), `DecidedVia.php` (data-model.md AccessRequest.decided_via), `UndeliverableReason.php` (data-model.md AccessRequest.undeliverable_reason)
- [ ] T015 [P] Create entity `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php` (AppFramework `Entity` with typed getters/setters for all columns of data-model.md AccessRequest; `verified` as nullable bool per data-model.md AccessRequest.verified)
- [ ] T016 Create `apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php` (`QBMapper`): `findByStatusTokenHash` (data-model.md AccessRequest.status_token_hash), `findOpenByPendingKey` (data-model.md AccessRequest.pending_key), `findOpenByFile(fileId)` using `sar_file_status_idx`, `findOwnOpen(type, id, fileId)`, `countOpenByRequester` (data-model.md "Validation rules": max 50), `claimForDecision(id, deciderUid, now)` conditional UPDATE `status=deciding WHERE status=pending` returning affected rows (research R9), `findExpired(now)` using data-model.md AccessRequest.expires_at (depends on T015)
- [ ] T017 [P] Create entity `apps/files_sharing/lib/AccessRequest/Db/DecisionLink.php` for data-model.md DecisionLink (all columns)
- [ ] T018 Create `apps/files_sharing/lib/AccessRequest/Db/DecisionLinkMapper.php`: `findByTokenHash` (data-model.md DecisionLink.token_hash), `findByRequest`, `markAllUsedForRequest` setting data-model.md DecisionLink.used_at, `deleteByRequest`, `deleteByDecider` (data-model.md DecisionLink.decider_uid) (depends on T017)
- [ ] T019 [P] Create `apps/files_sharing/lib/AccessRequest/Service/TokenService.php` (`generate()` = `ISecureRandom::generate(32, CHAR_ALPHANUMERIC)`, `hash()` = sha256; research R7)
- [ ] T020 [P] Add the five typed keys to `apps/files_sharing/lib/Config/ConfigLexicon.php` per data-model.md "Configuration" (`access_requests_enabled`, `access_requests_allow_email`, `access_requests_allow_federated`, `access_requests_allow_rules`, `access_requests_expiry_days`; the metric counters are added in T133)
- [ ] T021 Create `apps/files_sharing/lib/AccessRequest/Service/Config.php` exposing `isEnabled()`, `allowEmail()`, `allowFederated()`, `allowRules()`, `expiryDays()` with the tri-state resolution of research R15 (depends on T020)
- [ ] T022 [P] Create exceptions in `apps/files_sharing/lib/AccessRequest/Exception/`: `NotADeciderException.php`, `LevelNotAllowedException.php`, `AlreadyDecidedException.php` (carries public status + decider display name), `ShareGoneException.php`, `ItemGoneException.php`, `RequesterGoneException.php`, `PolicyException.php` (localized message), `AlreadyBeingDecidedException.php`, `InvalidInputException.php` (field list) — one per error code in contracts/ocs-api.md and contracts/pages.md
- [ ] T023 [P] Create `apps/files_sharing/lib/AccessRequest/Service/ItemResolver.php` (`IUserMountCache::getMountsForFileId`, home-storage provider check, reject group/external mounts, `getUserFolder(owner)->getFirstNodeById`, reject trashbin paths; returns owner uid + node or an `UndeliverableReason`; research R4)
- [ ] T024 Create `apps/files_sharing/lib/AccessRequest/Service/DeciderService.php`: `listDeciders(Node, ownerUid)` via `IShareManager::getAccessList` filtered per research R5 and capped at 100 (warning log above cap), `assertDecider(IUser|string, AccessRequest): Node` (throws `NotADeciderException`), `isDecider(uid, fileId)`, `maxGrantableLevel(Node $deciderNode, Level $requested)` (data-model.md "Level → permission mapping") (depends on T014, T022, T023)
- [ ] T025 [P] Create events in `apps/files_sharing/lib/AccessRequest/Event/`: `AccessRequestCreatedEvent.php`, `AccessRequestDecidedEvent.php` (entity, `?IShare`, `?string $deciderUid`, `?AutoApproveRule $rule`), `AccessRequestWithdrawnEvent.php`, `AccessRequestExpiredEvent.php` (reason `timeout|item_gone|requester_gone`), `AccessRequestRuleAddedEvent.php`, `AccessRequestRuleRemovedEvent.php` per contracts/notifications-events.md "PHP events"
- [ ] T026 [P] Add the `access_requests` block (`enabled`, `email`, `federated`, `rules`) to `apps/files_sharing/lib/Capabilities.php` from `Config` and extend `apps/files_sharing/tests/CapabilitiesTest.php` (contracts/ocs-api.md "Capabilities")
- [ ] T027 [P] Add Psalm types `FilesSharingAccessRequest` and `FilesSharingAccessRule` to `apps/files_sharing/lib/ResponseDefinitions.php` matching contracts/ocs-api.md "Types"
- [ ] T028 Create `apps/files_sharing/lib/Controller/AccessRequestApiController.php` (`OCSController`, constructor injection, a private guard returning `503 {"error":"disabled"}` when `Config::isEnabled()` is false, mapping of the domain exceptions from T022 to the status codes in contracts/ocs-api.md); endpoints are added by the story phases (depends on T021, T022)
- [ ] T029 Create `apps/files_sharing/lib/Controller/AccessRequestPageController.php` (renders `templates/accessrequest.php` as `TemplateResponse` / `PublicTemplateResponse` with `IInitialState`; a helper that loads the `files_sharing/access-request` script); routes are added by the story phases (depends on T004, T021)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Local user asks for access from a dead link (Priority: P1) 🎯 MVP

**Goal**: A logged-in user opening `/f/{fileid}` for an item they cannot see gets a uniform request form, can submit (with replace semantics), sees the pending state and can withdraw.

**Independent Test**: Log in as a user without access, open `/f/{fileid}` of another user's file, submit a request, and confirm a pending request exists (`GET …/access-requests/mine?fileId=`) and the page shows "Request sent" with **Withdraw**; repeat with a missing and a trashed ID and diff the page bodies (quickstart.md Scenario 1).

### Tests for User Story 1 ⚠️

- [ ] T030 [P] [US1] Unit test `RequestService::submitLocal` (validation of level and message length, `already_has_access` short-circuit when the user can open the item at ≥ the requested level, replace of an open request inside one transaction, `AlreadyBeingDecidedException` when the old row is `deciding`, 50-open cap, status `received`, token hash stored) and `withdraw` (only own open requests; links marked used; notifications dismissed) in `apps/files_sharing/tests/AccessRequest/Service/RequestServiceTest.php`
- [ ] T031 [P] [US1] Unit test `RequestProcessor::process` (no-op unless status `received`; unresolvable → `undeliverable` with no notifications; resolvable → `pending` with `owner_uid` set and `AccessRequestCreatedEvent` dispatched) in `apps/files_sharing/tests/AccessRequest/Service/RequestProcessorTest.php`
- [ ] T032 [P] [US1] Unit test `DeferredProcessor` (registers the shutdown callback and enqueues `ProcessRequestJob` as fallback; job is a no-op once processed) in `apps/files_sharing/tests/AccessRequest/Service/DeferredProcessorTest.php`
- [ ] T033 [P] [US1] Controller test for `POST /access-requests`, `GET /access-requests/mine`, `DELETE /access-requests/{id}` and the 503 master-switch guard, asserting identical 201 bodies for existing, missing, trashed and out-of-scope IDs, in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php`
- [ ] T034 [P] [US1] Controller uniformity test for `GET /access-request/{fileid}`: byte-identical responses (after stripping CSRF token and nonce) for existing, missing, trashed, out-of-scope and other-owner IDs; master switch off → 303 to `files.view.indexViewFileid` in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php`
- [ ] T035 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: `NotFoundException` with `files_sharing` enabled → 303 to `files_sharing.AccessRequestPage.requestPage`; accessible item and own-trash item unchanged; `files_sharing` disabled → old behaviour
- [ ] T036 [P] [US1] Vitest spec for the request form (three levels, 1 000-char counter, pending state with Withdraw, `already_has_access` navigates to `redirect`, no item data rendered) in `apps/files_sharing/src/views/AccessRequest/RequestPage.spec.ts`

### Implementation for User Story 1

- [ ] T037 [US1] Create `apps/files_sharing/lib/AccessRequest/Service/RequestService.php` with `submitLocal(IUser, int $fileId, Level, ?string $message)`, `findOwn(IUser, int $fileId)`, `withdraw(IUser|AccessRequest)`: validate data-model.md AccessRequest.requested_level and AccessRequest.message (≤ 1 000 after trim, stored raw); set AccessRequest.requester_id (uid), AccessRequest.requester_name (display name, truncated to the 64-char column), AccessRequest.verified = true, AccessRequest.status = received, AccessRequest.pending_key, AccessRequest.status_token_hash, AccessRequest.created_at, AccessRequest.expires_at (from `Config::expiryDays()`), AccessRequest.requester_lang; implement the replace semantics and 50-open cap from data-model.md "Validation rules" / "Replace semantics"; the only file lookup is the `already_has_access` check of research R3; on withdraw clear `pending_key`, call `DecisionLinkMapper::markAllUsedForRequest`, dismiss notifications via `INotificationManager::markProcessed` and dispatch `AccessRequestWithdrawnEvent` after commit
- [ ] T038 [US1] Create `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php` with `process(int $requestId)`: load, skip unless `received`, resolve via `ItemResolver`, set data-model.md AccessRequest.owner_uid and AccessRequest.undeliverable_reason, transition to `pending` or `undeliverable`, dispatch `AccessRequestCreatedEvent` after commit; leave clearly separated hook points for notification (US2), federated lookup (US4) and rules (US6)
- [ ] T039 [P] [US1] Create `apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessRequestJob.php` (`QueuedJob`, argument `requestId`, calls `RequestProcessor::process`)
- [ ] T040 [US1] Create `apps/files_sharing/lib/AccessRequest/Service/DeferredProcessor.php` (`schedule(int $requestId)`: enqueue `ProcessRequestJob`, then `register_shutdown_function` → `fastcgi_finish_request()` if available → `RequestProcessor::process`; research R3) (depends on T038, T039)
- [ ] T041 [US1] Add requester endpoints to `apps/files_sharing/lib/Controller/AccessRequestApiController.php`: `POST /access-requests` (`#[NoAdminRequired] #[UserRateLimit(limit: 20, period: 3600)]`, body `fileId|level|message`; calls `RequestService::submitLocal` then `DeferredProcessor::schedule`), `GET /access-requests/mine?fileId=`, `DELETE /access-requests/{id}` with the responses in contracts/ocs-api.md "Requester endpoints" (depends on T037, T040)
- [ ] T042 [US1] Add `GET /access-request/{fileid}` (`#[NoAdminRequired] #[NoCSRFRequired] #[FrontpageRoute]`, requirement `\d+`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`: never resolve the file ID; initial state `files_sharing/accessRequest` = `{ fileId, mode: 'user', levels }`; master switch off → 303 to `files.view.indexViewFileid` (contracts/pages.md)
- [ ] T043 [US1] Change `apps/files/lib/Controller/ViewController.php::showFile()` so that on `NotFoundException` (and not in own trash) with `files_sharing` enabled for the user it returns a 303 to `files_sharing.AccessRequestPage.requestPage` (research R2)
- [ ] T044 [P] [US1] Implement `submitRequest`, `getMyRequest`, `withdrawRequest` in `apps/files_sharing/src/services/AccessRequestService.ts` using `@nextcloud/axios` + `generateOcsUrl`
- [ ] T045 [US1] Create `apps/files_sharing/src/views/AccessRequest/RequestPage.vue` (`@nextcloud/vue` 9 components; generic "You don't have access to this item", level picker, message with counter, **Request access**, pending state "Request sent. We'll let you know." with **Withdraw**; message rendered as text) and wire it in `apps/files_sharing/src/accessRequest.ts` for `mode: 'user'` (depends on T044)
- [ ] T046 [US1] Expose `access_requests_enabled` and `access_requests_expiry_days` (effective values) via initial state in `apps/settings/lib/Settings/Admin/Sharing.php` and extend `apps/settings/tests/Settings/Admin/SharingTest.php`
- [ ] T047 [US1] Add the **Access requests** block with the master toggle and the 1–90 "Requests expire after N days" input to `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue` (writes through the provisioning-API app-config endpoint; data-model.md "Configuration" `access_requests_expiry_days` clamp) and extend `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts`
- [ ] T048 [US1] Run `build/autoloaderchecker.sh` (regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` / `autoload_static.php`)

**Checkpoint**: User Story 1 is fully functional; requests are stored and resolved but not yet delivered to anyone.

---

## Phase 4: User Story 2 - Decider answers a request (Priority: P1)

**Goal**: Deciders get one notification and one email per request and can approve (capped), approve as View only or decline from the notification, the sidebar **Requests** section, or an email confirmation page; the first decision wins atomically and creates an ordinary user share owned by the item owner.

**Independent Test**: Create a request (US1), approve it as the owner from the notification and from the email in a private window; confirm the requester gets a user share with the approved permissions in the owner's Sharing tab; race two decisions and confirm one wins (quickstart.md Scenario 2).

### Tests for User Story 2 ⚠️

- [ ] T049 [P] [US2] Unit test `DecisionService::decide` (assertDecider runs before the claim; level > requested or > decider permissions → `LevelNotAllowedException`; claim returns 0 → `AlreadyDecidedException` with decider name; `IShareManager` failure → rollback to `pending` + `PolicyException`; approve creates `TYPE_USER` share with `sharedBy = shareOwner = owner` and intersected permissions; requester disabled/deleted → `RequesterGoneException` and closed; item gone → `ItemGoneException` and closed; after commit: links marked used, notifications dismissed, `AccessRequestDecidedEvent` dispatched) in `apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php`
- [ ] T050 [P] [US2] DB concurrency test (`#[Group('DB')]`, run on pgsql) with two connections deciding the same request: exactly one succeeds in `apps/files_sharing/tests/AccessRequest/Service/DecisionConcurrencyTest.php`
- [ ] T051 [P] [US2] Unit test `DecisionLinkService` (issue one link per decider, idempotent via `notified_at`; resolve rejects unknown, used, expired, non-pending and no-longer-decider links; token never equals a status token) in `apps/files_sharing/tests/AccessRequest/Service/DecisionLinkServiceTest.php`
- [ ] T052 [P] [US2] Unit test the decider notification step of `RequestProcessor` (each decider notified once; out-of-office adds last modifier / replacement only if `isDecider`) in `apps/files_sharing/tests/AccessRequest/Service/RequestProcessorNotifyTest.php`
- [ ] T053 [P] [US2] Extend `apps/files_sharing/tests/Notification/NotifierTest.php` (create if missing) for `access_request_new` (three actions, effective "Approve (Edit)" label, message as plain parameter) and `access_request_decided`; `prepare()` throws `UnknownNotificationException` when the request is not pending or the recipient is no longer a decider
- [ ] T054 [P] [US2] Unit test the decider email built by `Mailer` (escaped message, no autolinks, three buttons to `/access-request/decide/{token}?action=…`, no status token in the mail, skipped when the user has no email) in `apps/files_sharing/tests/AccessRequest/Service/MailerTest.php`
- [ ] T055 [P] [US2] Controller tests for `GET /access-requests?fileId=` (403 for non-deciders) and `POST /access-requests/{id}/decision` (200/400/403/409/410/422 mapping) in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerDecisionTest.php`
- [ ] T056 [P] [US2] Controller tests for the decision page: GET changes no state and shows the summary + "You are acting as {name}"; invalid/used/expired/decided links show the current state without a form; unknown token → 404 + `throttle()`; POST requires CSRF and takes the decider from the link row only, in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestDecisionPageTest.php`
- [ ] T057 [P] [US2] Unit test `ExpireRequestsJob` (pending past `expires_at` → expired + requester notified + links used; unconfirmed older than 24 h deleted; pending with unresolvable item → expired; finished rows older than 180 days purged) in `apps/files_sharing/tests/AccessRequest/BackgroundJob/ExpireRequestsJobTest.php`
- [ ] T058 [P] [US2] Unit tests for `NodeDeletedListener` and `UserDeletedListener` (requests for a deleted file → expired; requester deleted or disabled → expired; decider deleted → links deleted) in `apps/files_sharing/tests/AccessRequest/Listener/NodeDeletedListenerTest.php` and `apps/files_sharing/tests/AccessRequest/Listener/UserDeletedListenerTest.php`
- [ ] T059 [P] [US2] Vitest specs for `SharingRequestsSection.vue` and `RequestCard.vue` (hidden on 403, level picker capped at `maxGrantableLevel`, decline note ≤ 1 000, "Already answered by {name}" on 409, message rendered as text) in `apps/files_sharing/src/components/AccessRequests/SharingRequestsSection.spec.ts` and `apps/files_sharing/src/components/AccessRequests/RequestCard.spec.ts`

### Implementation for User Story 2

- [ ] T060 [US2] Create `apps/files_sharing/lib/AccessRequest/Service/DecisionLinkService.php`: `issue(AccessRequest, string $deciderUid): ?string` (new token per decider, sets data-model.md DecisionLink.token_hash, DecisionLink.decider_uid, DecisionLink.request_id, DecisionLink.expires_at = AccessRequest.expires_at; returns null if DecisionLink.notified_at is already set), `markNotified`, `resolve(string $token)` implementing the data-model.md DecisionLink "Validity check" (returns link + request + current-state reason), `invalidateForRequest` (DecisionLink.used_at)
- [ ] T061 [US2] Create `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php` with `decide(AccessRequest, IUser $decider, string $action, ?Level $level, ?string $note, DecidedVia $via)`: inside a transaction run `DeciderService::assertDecider` first, validate data-model.md AccessRequest.decline_note (≤ 1 000, plain text), check the level against requested and `maxGrantableLevel`, claim via `AccessRequestMapper::claimForDecision`, re-resolve the current owner (ownership transfer; update data-model.md AccessRequest.owner_uid), check the requester is still enabled, create the `TYPE_USER` share via `IShareManager::newShare()/createShare()` with owner as sharer (research R10), store data-model.md AccessRequest.linked_share_id (full provider-prefixed ID), AccessRequest.decided_by, AccessRequest.decided_via, AccessRequest.decided_level, AccessRequest.decided_at, clear AccessRequest.pending_key, commit; on share failure roll back to `pending`; after commit invalidate links, dismiss notifications, notify the requester and dispatch `AccessRequestDecidedEvent` (research R9)
- [ ] T062 [US2] Create `apps/files_sharing/lib/AccessRequest/Service/Mailer.php` with the `files_sharing.AccessRequest.Decider` template (decider language via `IFactory::getUserLanguage`, user strings via `addBodyText` only, buttons for approve / approve_view / decline; contracts/notifications-events.md "Emails")
- [ ] T063 [US2] Extend `apps/files_sharing/lib/Notification/Notifier.php` with `access_request_new` (rich `requester`, decider-view `file`, `level`, `message`, `verified`; actions POSTing to `/ocs/v2.php/apps/files_sharing/api/v1/access-requests/{id}/decision`) and `access_request_decided`, with the stale-check in `prepare()` (contracts/notifications-events.md)
- [ ] T064 [US2] Add the notify step to `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php`: `DeciderService::listDeciders`, out-of-office additions via `IAvailabilityCoordinator` + `IVersionManager` author, each filtered by `isDecider` (research R6), then per decider `DecisionLinkService::issue` → notification + email → `markNotified` (depends on T060, T062, T063)
- [ ] T065 [US2] Add decider endpoints to `apps/files_sharing/lib/Controller/AccessRequestApiController.php`: `GET /access-requests?fileId=` (403 unless `assertDecider`; returns `FilesSharingAccessRequest[]` with `maxGrantableLevel`, `requesterAvatarUrl`, `canManageRules: false` until US6) and `POST /access-requests/{id}/decision` with the response table of contracts/ocs-api.md (depends on T061)
- [ ] T066 [US2] Add `GET /access-request/decide/{token}` (`#[PublicPage] #[NoCSRFRequired] #[BruteForceProtection(action: 'access_request_token')]`, state-free, initial state `files_sharing/accessRequestDecision`) and `POST /access-request/decide/{token}` (`#[PublicPage] #[AnonRateLimit(limit: 60, period: 3600)] #[BruteForceProtection(action: 'access_request_token')]`, CSRF required, decider from the link row, `DecidedVia::Email`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php` (contracts/pages.md "Decider email decision page") (depends on T060, T061)
- [ ] T067 [P] [US2] Create `apps/files_sharing/src/views/AccessRequest/DecisionPage.vue` (summary card, level picker capped at `maxGrantableLevel`, decline note, single **Confirm** posting the form with `requesttoken`, result and current-state messages) and wire it in `apps/files_sharing/src/accessRequest.ts`
- [ ] T068 [P] [US2] Implement `listRequests(fileId)` and `decide(id, action, level?, note?, via)` in `apps/files_sharing/src/services/AccessRequestService.ts`
- [ ] T069 [US2] Create `apps/files_sharing/src/components/AccessRequests/RequestCard.vue` (requester name, avatar, type, "unverified" marker, level, message as text, Approve / Approve as View only / Decline, level picker, decline note) and `apps/files_sharing/src/components/AccessRequests/SharingRequestsSection.vue` (calls `listRequests`, renders only on 200, `via: 'sidebar'`) (depends on T068)
- [ ] T070 [US2] Mount `SharingRequestsSection` in `apps/files_sharing/src/views/SharingTab.vue` for both the legacy and the unified (`sharingDialogEnabled`) layout, gated by the `access_requests.enabled` capability (research R17)
- [ ] T071 [US2] Create `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireRequestsJob.php` (`TimedJob`, hourly) implementing research R20 steps 1–4 (expire on data-model.md AccessRequest.expires_at, delete `unconfirmed` past 24 h per FR-010, close unresolvable, purge after 180 days); dispatch `AccessRequestExpiredEvent`, invalidate links, dismiss notifications, add `access_request_expired` to `apps/files_sharing/lib/Notification/Notifier.php` for local requesters; register the job in `apps/files_sharing/appinfo/info.xml`
- [ ] T072 [P] [US2] Create `apps/files_sharing/lib/AccessRequest/Listener/NodeDeletedListener.php` (`NodeDeletedEvent` → expire open requests for that file ID, reason `item_gone`)
- [ ] T073 [P] [US2] Create `apps/files_sharing/lib/AccessRequest/Listener/UserDeletedListener.php` (`UserDeletedEvent` and `UserChangedEvent` with `enabled=false` → expire the requester's open requests with reason `requester_gone`; delete that user's decision links)
- [ ] T074 [US2] Register `NodeDeletedListener` and `UserDeletedListener` in `apps/files_sharing/lib/AppInfo/Application.php` and run `build/autoloaderchecker.sh`

**Checkpoint**: User Stories 1 and 2 form the MVP: a dead link becomes a request that deciders can answer from every channel.

---

## Phase 5: User Story 3 - User asks for more access on an item they can already see (Priority: P2)

**Goal**: A recipient of a lower-permission share can request a higher level from their share entry; approval raises that same share.

**Independent Test**: Give a user a View share, request Edit from the sidebar, approve, and confirm the same share now has Edit permissions and no second share exists; delete the share before approving another upgrade and confirm `410 share_gone` (quickstart.md Scenario 3).

### Tests for User Story 3 ⚠️

- [ ] T075 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/Service/RequestServiceTest.php` for upgrade submits (`shareId` must be a share whose recipient is the caller, else `invalid_share`; requested level must exceed the current share level; data-model.md AccessRequest.linked_share_id set)
- [ ] T076 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php` for upgrades (permissions raised, never lowered, capped by the decider; no new share created; deleted or re-targeted share → `ShareGoneException` and request closed)
- [ ] T077 [P] [US3] Vitest spec for `RequestMoreAccess.vue` (shown only for shared-with-me entries below Edit & share and when the capability is on; offers only levels above the current one) in `apps/files_sharing/src/components/AccessRequests/RequestMoreAccess.spec.ts`

### Implementation for User Story 3

- [ ] T078 [US3] Add `submitUpgrade(IUser, string $shareId, Level, ?string $message)` to `apps/files_sharing/lib/AccessRequest/Service/RequestService.php`: load the share via `IShareManager::getShareById`, require the caller as recipient, take the file ID from the share, store data-model.md AccessRequest.linked_share_id, then follow the normal submit path (replace semantics, data-model.md AccessRequest.pending_key)
- [ ] T079 [US3] Accept `{ shareId, level, message }` in `POST /access-requests` in `apps/files_sharing/lib/Controller/AccessRequestApiController.php` and return `isUpgrade` in `FilesSharingAccessRequest` (contracts/ocs-api.md)
- [ ] T080 [US3] Add the upgrade branch to `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php`: `getShareById(linked_share_id)`, verify it still targets the requester and the item, set permissions to `current | approved` (capped per data-model.md "Level → permission mapping"), `updateShare()`; missing share → close the request and throw `ShareGoneException` (research R10)
- [ ] T081 [P] [US3] Implement `requestUpgrade(shareId, level, message)` in `apps/files_sharing/src/services/AccessRequestService.ts`
- [ ] T082 [US3] Create `apps/files_sharing/src/components/AccessRequests/RequestMoreAccess.vue` ("Request edit access" button, Edit / Edit & share picker, optional message, sent state) and mount it next to the shared-with-me entry (`SharingEntrySimple` for `isSharedWithMe`) in `apps/files_sharing/src/views/SharingTab.vue` (depends on T081)

**Checkpoint**: User Stories 1–3 work independently.

---

## Phase 6: User Story 4 - Person without an account, or on another Nextcloud, asks for access (Priority: P2)

**Goal**: Visitors reach a uniform public request page from the login page, submit with an email address (confirmed before forwarding) or a Federated Cloud ID (SSRF-safe lookup), and on approval get an email share or a federated share.

**Independent Test**: As an anonymous visitor submit with an email address, confirm from the mailbox, approve as owner, and confirm an email share is sent only to that address; repeat with a Federated Cloud ID and confirm a federated share; confirm a loopback Cloud ID makes no outbound request and shows "unverified" (quickstart.md Scenario 4).

### Tests for User Story 4 ⚠️

- [ ] T083 [P] [US4] Unit test `LoginPageListener` (provides `files_sharing/loginAccessRequestUrl` only when `redirect_url` exactly matches `files.view.showFile` with a decimal ID, with or without `index.php/` and query string; not for other targets, non-decimal IDs or when the master switch is off) in `apps/files_sharing/tests/AccessRequest/Listener/LoginPageListenerTest.php`
- [ ] T084 [P] [US4] Vitest spec for the login link (rendered only when the initial state is set) in `core/src/views/Login.spec.ts`
- [ ] T085 [P] [US4] Unit test `RequestService::submitPublic` (name 1–64 trimmed, no control chars; email validated and lowercased; Cloud ID validated, normalised and refused when it resolves to this instance; disabled type → `InvalidInputException`; email → `unconfirmed` with `expires_at = created_at + 86400`; federated → `received`; message ≤ 1 000) and `confirmEmail` (only from `unconfirmed`; sets `email_confirmed_at` and `verified`; moves to `received` with the configured expiry) in `apps/files_sharing/tests/AccessRequest/Service/RequestServicePublicTest.php`
- [ ] T086 [P] [US4] Unit test `FederatedLookup` (address-book name → verified without HTTP; avatar fetch uses `IClientService` without `nextcloud.allow_local_address`, timeouts 5/3, max 2 redirects; `LocalServerException`, non-200, wrong content type, body > 512 KiB or undecodable image → no avatar and `verified = false`; success re-encodes to 64×64 PNG) in `apps/files_sharing/tests/AccessRequest/Service/FederatedLookupTest.php`
- [ ] T087 [P] [US4] Controller uniformity tests for `GET /access-request/{fileid}/public` and `POST /access-request/{fileid}/public` (identical responses for every ID; logged-in user → 303 to the logged-in page; 202 `confirm_email` / 202 `sent` + `statusUrl`; 400 `invalid_input` calls `throttle()`) and for `POST /access-request/status/{token}/confirm` (CSRF required, unknown token → 404 + throttle) in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPublicPageTest.php`
- [ ] T088 [P] [US4] Extend `apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php` for email requests (`TYPE_EMAIL` share to the confirmed address, password/expiry policy errors → 422 and pending, SHARE bit dropped) and federated requests (`TYPE_REMOTE` share to the Cloud ID); and `RequestProcessorTest.php` for "email requests are not processed before confirmation"
- [ ] T089 [P] [US4] Vitest spec for `PublicRequestPage.vue` (radio email / Cloud ID shown per `allowEmail` / `allowFederated`, "Requests are not available" when both off, "Check your email…" after 202 `confirm_email`, status URL with copy button after 202 `sent`) in `apps/files_sharing/src/views/AccessRequest/PublicRequestPage.spec.ts`

### Implementation for User Story 4

- [ ] T090 [P] [US4] Create `apps/files_sharing/lib/AccessRequest/Listener/LoginPageListener.php` (`BeforeLoginTemplateRenderedEvent`; exact route match per research R16; provides initial state `files_sharing/loginAccessRequestUrl` = absolute URL of the public request page) and register it in `apps/files_sharing/lib/AppInfo/Application.php`
- [ ] T091 [P] [US4] Render "Don't have an account here? **Request access**" below the login form in `core/src/views/Login.vue` using `loadState('files_sharing', 'loginAccessRequestUrl', null)`
- [ ] T092 [US4] Add `submitPublic(string $name, string $type, ?string $email, ?string $cloudId, int $fileId, Level, ?string $message, string $lang)` and `confirmEmail(AccessRequest)` to `apps/files_sharing/lib/AccessRequest/Service/RequestService.php`, validating data-model.md AccessRequest.requester_name, AccessRequest.requester_id (email via `IMailer::validateMailAddress` + lowercase; Cloud ID via `ICloudIdManager` + local-remote refusal), AccessRequest.requester_type (admin type availability), AccessRequest.message; setting AccessRequest.status, AccessRequest.expires_at (24 h for `unconfirmed`), AccessRequest.email_confirmed_at, AccessRequest.verified, AccessRequest.requester_lang; returns the plain status token once
- [ ] T093 [P] [US4] Create `apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php` per research R11 and store results in data-model.md AccessRequest.requester_avatar (base64 64×64 PNG), AccessRequest.requester_name (address-book name when found) and AccessRequest.verified
- [ ] T094 [US4] Call `FederatedLookup` from the federated branch of `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php` before notifying deciders (forward whether or not the lookup succeeds) (depends on T093)
- [ ] T095 [US4] Add `TYPE_EMAIL` (confirmed address, honouring `sharebymail` password/expiry policy) and `TYPE_REMOTE` (Cloud ID) share creation to `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php`, mapping provider refusals to `PolicyException` (data-model.md "Level → permission mapping" email/federated limits)
- [ ] T096 [US4] Add the `files_sharing.AccessRequest.Confirm` and `files_sharing.AccessRequest.Decided` (approved: "see the separate share email"; declined: note) templates to `apps/files_sharing/lib/AccessRequest/Service/Mailer.php`, in the stored requester language; send `Decided` from `DecisionService` for email requesters
- [ ] T097 [US4] Show requester type (`user` / `email` / `user` with `server`) and the "unverified" marker in `access_request_new` in `apps/files_sharing/lib/Notification/Notifier.php` and in the decider email in `apps/files_sharing/lib/AccessRequest/Service/Mailer.php`; return `requesterAvatarUrl` (data URL for federated, null for email) from `GET /access-requests` in `apps/files_sharing/lib/Controller/AccessRequestApiController.php`
- [ ] T098 [US4] Add `GET /access-request/{fileid}/public` (`#[PublicPage] #[NoCSRFRequired]`, initial state `{ fileId, mode: 'public', allowEmail, allowFederated }`) and `POST /access-request/{fileid}/public` (`#[PublicPage] #[AnonRateLimit(limit: 20, period: 3600)] #[BruteForceProtection(action: 'access_request_submit')]`, CSRF required; email → send Confirm mail, 202 `confirm_email`; federated → `DeferredProcessor::schedule`, 202 `sent` + `statusUrl`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php` (contracts/pages.md)
- [ ] T099 [US4] Add the minimal requester status route `GET /access-request/status/{token}` (`#[PublicPage] #[NoCSRFRequired] #[BruteForceProtection(action: 'access_request_token')]`, 404 + `throttle()` on unknown token, initial state `files_sharing/accessRequestStatus` with `status` and `needsEmailConfirmation`) and `POST /access-request/status/{token}/confirm` (CSRF required; `RequestService::confirmEmail` then `DeferredProcessor::schedule`) to `apps/files_sharing/lib/Controller/AccessRequestPageController.php`
- [ ] T100 [P] [US4] Create `apps/files_sharing/src/views/AccessRequest/PublicRequestPage.vue` (name, type radio, email / Cloud ID input, level, message, submit with `requesttoken`, result states) and wire it in `apps/files_sharing/src/accessRequest.ts`
- [ ] T101 [P] [US4] Create `apps/files_sharing/src/views/AccessRequest/StatusPage.vue` with the **Confirm my email address** state (posts to `/status/{token}/confirm`) and a basic pending/decided display; wire it in `apps/files_sharing/src/accessRequest.ts`
- [ ] T102 [US4] Add the "Allow requests from people without an account" and "Allow requests from people on other servers" toggles (effective default shown, disabled with hint when share-by-mail / outgoing federation is unavailable) to `apps/settings/lib/Settings/Admin/Sharing.php` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`, extending `apps/settings/tests/Settings/Admin/SharingTest.php` and `AdminSettingsSharingForm.spec.ts` (data-model.md "Configuration" `access_requests_allow_email`, `access_requests_allow_federated`)
- [ ] T103 [US4] Run `build/autoloaderchecker.sh` for the new PHP classes

**Checkpoint**: External and federated requesters work end to end.

---

## Phase 7: User Story 5 - Requester follows their request (Priority: P3)

**Goal**: Every requester gets a "See your request" link to a login-free status page showing state, levels and their own request as deciders see it, with withdraw and no decision capability.

**Independent Test**: Submit a request, open the status link from the confirmation email in a private window, verify the displayed data (no item name until approved, no decider names), withdraw, and confirm a decider email link now shows "This request was withdrawn"; replay a decision URL with the status token and get 404 (quickstart.md Scenario 5).

### Tests for User Story 5 ⚠️

- [ ] T104 [P] [US5] Unit test `RequestService::statusView` (public status mapping from data-model.md "State machine": `received`/`deciding`/not-found `undeliverable` → pending, `replaced` → withdrawn, out-of-scope `undeliverable` only for confirmed or local requesters; `item` only when approved and the share still exists; never decider identities, decider names, links or path; `canWithdraw` only for open requests) in `apps/files_sharing/tests/AccessRequest/Service/RequestStatusViewTest.php`
- [ ] T105 [P] [US5] Controller tests for the full status page initial state and `POST /access-request/status/{token}/withdraw` (CSRF, 200 / 409), and a test that the decision GET/POST routes reject a status token (404 + throttle) in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestStatusPageTest.php`
- [ ] T106 [P] [US5] Vitest spec for `StatusPage.vue` (all states, requested/decided level, own name/avatar/message rendered as text, withdraw, no decide controls) in `apps/files_sharing/src/views/AccessRequest/StatusPage.spec.ts`

### Implementation for User Story 5

- [ ] T107 [US5] Add `statusView(AccessRequest): array` to `apps/files_sharing/lib/AccessRequest/Service/RequestService.php` producing exactly the `files_sharing/accessRequestStatus` shape in contracts/pages.md (status via `Status::toPublicStatus`, data-model.md AccessRequest.undeliverable_reason visibility rule, AccessRequest.decline_note without decider name, AccessRequest.requester_avatar as data URL)
- [ ] T108 [US5] Complete `GET /access-request/status/{token}` with the full initial state and add `POST /access-request/status/{token}/withdraw` (`#[PublicPage] #[AnonRateLimit(limit: 60, period: 3600)] #[BruteForceProtection(action: 'access_request_token')]`, CSRF required, calls `RequestService::withdraw`) in `apps/files_sharing/lib/Controller/AccessRequestPageController.php`
- [ ] T109 [US5] Add the `files_sharing.AccessRequest.Submitted` (local requester with an email address) and `files_sharing.AccessRequest.Expired` (email requester) templates to `apps/files_sharing/lib/AccessRequest/Service/Mailer.php`; send Submitted after a local submit and Expired from `ExpireRequestsJob` (research R22; status token never in a decider mail)
- [ ] T110 [US5] Add the `access_request_submitted` notification (link to the status page) to `apps/files_sharing/lib/Notification/Notifier.php` and send it after a local submit from `apps/files_sharing/lib/AccessRequest/Service/RequestService.php`
- [ ] T111 [US5] Complete `apps/files_sharing/src/views/AccessRequest/StatusPage.vue`: state, requested/decided level, decline note, "Your request as deciders see it" (name, avatar or placeholder, identifier, unverified marker, message as text), item link when granted, "could not be delivered — ask the folder administrator" state, **Withdraw**

**Checkpoint**: Requesters can follow and withdraw their requests without logging in.

---

## Phase 8: User Story 6 - Auto-approve rules on folders (Priority: P3)

**Goal**: Deciders of a folder add group or domain rules that approve matching requests at View immediately (the rest stays pending), listed and removable under Requests → Rules.

**Independent Test**: Add a group rule on a folder, request Edit on a file inside it as a member of that group, and confirm a View share is created immediately, Activity says "approved automatically (rule by {name})" and a pending remainder for Edit exists; verify domain matching edge cases (quickstart.md Scenario 6).

### Tests for User Story 6 ⚠️

- [ ] T112 [P] [US6] Unit test `RuleService` (create: creator must be decider of a folder in scope, group rule only for own groups, domain regex + IDN + lowercase, domain rules refused when email requests are disabled, duplicate → 409; delete by any decider of the folder; matching walks ancestors; `example.com` does not match `evil-example.com`, `example.com.evil.net` or subdomains and matches `User@EXAMPLE.com`; lapsed when creator is no longer decider or group member; rules disabled → no match) in `apps/files_sharing/tests/AccessRequest/Service/RuleServiceTest.php`
- [ ] T113 [P] [US6] DB test for `AutoApproveRuleMapper` (find by folder IDs, unique (`folder_id`,`kind`,`value`), delete by folder / creator) in `apps/files_sharing/tests/AccessRequest/Db/AutoApproveRuleMapperTest.php`
- [ ] T114 [P] [US6] Extend `apps/files_sharing/tests/AccessRequest/Service/RequestProcessorTest.php` for rule application (View approval with `decided_by_rule`, remainder request with `parent_request_id` and requested level above View, upgrade remainder linked to the share, domain rules only after email confirmation, share link only via the share-by-mail email)
- [ ] T115 [P] [US6] Controller tests for the rules endpoints (`GET`, `POST`, `DELETE`, `GET …/rules/groups`; 403 / 404 `rules_disabled` / 400 / 409) in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestRulesApiTest.php`
- [ ] T116 [P] [US6] Vitest specs for `RulesList.vue` and `AddRuleDialog.vue` (hidden when rules are disabled; "no longer active" marker; group picker lists only the caller's groups) in `apps/files_sharing/src/components/AccessRequests/RulesList.spec.ts` and `apps/files_sharing/src/components/AccessRequests/AddRuleDialog.spec.ts`

### Implementation for User Story 6

- [ ] T117 [P] [US6] Create entity `apps/files_sharing/lib/AccessRequest/Db/AutoApproveRule.php` and `apps/files_sharing/lib/AccessRequest/Db/AutoApproveRuleMapper.php` (`findByFolderIds`, `findByFolder`, `deleteByFolder`, `deleteByCreator`) for data-model.md AutoApproveRule.folder_id, AutoApproveRule.creator_uid, AutoApproveRule.kind, AutoApproveRule.value, AutoApproveRule.created_at
- [ ] T118 [US6] Create `apps/files_sharing/lib/AccessRequest/Service/RuleService.php`: `create(IUser, int $folderId, kind, value)`, `delete(IUser, int $ruleId)`, `list(IUser, int $folderId)` with `active` flag, `ownGroups(IUser)`, `findMatchingRule(AccessRequest, Node)` walking ancestor folder IDs in the owner's tree (research R13); enforce data-model.md AutoApproveRule "Validation rules" for AutoApproveRule.value (group membership at creation; domain regex after `idn_to_ascii` + lowercase), AutoApproveRule.folder_id (Folder in scope, creator passes the decider check) and AutoApproveRule.creator_uid (lapse check at evaluation); dispatch `AccessRequestRuleAddedEvent` / `AccessRequestRuleRemovedEvent` (depends on T117)
- [ ] T119 [US6] Add rule application to `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php`: after resolving (and only after email confirmation for email requesters), call `RuleService::findMatchingRule`; on match decide at View via `DecisionService` with `DecidedVia::Rule` and data-model.md AccessRequest.decided_by_rule; if more than View was requested, create a remainder request with data-model.md AccessRequest.parent_request_id and the original level, linked to the new share as an upgrade, and continue the normal notify path for it (depends on T118)
- [ ] T120 [US6] Allow rule-driven decisions in `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php` (decider = rule creator re-verified by `assertDecider`, level fixed to View, `AccessRequestDecidedEvent` carrying the rule) and add `access_request_auto_approved` to `apps/files_sharing/lib/Notification/Notifier.php` for local requesters
- [ ] T121 [US6] Add the rules endpoints `GET /access-requests/rules?folderId=`, `POST /access-requests/rules`, `DELETE /access-requests/rules/{id}`, `GET /access-requests/rules/groups?folderId=` and set `canManageRules` in `GET /access-requests` in `apps/files_sharing/lib/Controller/AccessRequestApiController.php` (contracts/ocs-api.md "Rules")
- [ ] T122 [US6] Delete rules on folder deletion in `apps/files_sharing/lib/AccessRequest/Listener/NodeDeletedListener.php` and on creator deletion in `apps/files_sharing/lib/AccessRequest/Listener/UserDeletedListener.php`
- [ ] T123 [P] [US6] Implement `listRules`, `addRule`, `removeRule`, `listOwnGroups` in `apps/files_sharing/src/services/AccessRequestService.ts`
- [ ] T124 [US6] Create `apps/files_sharing/src/components/AccessRequests/RulesList.vue` and `apps/files_sharing/src/components/AccessRequests/AddRuleDialog.vue` and render them under a "Rules" sub-list in `apps/files_sharing/src/components/AccessRequests/SharingRequestsSection.vue` for folders when `canManageRules` and the `rules` capability are true (depends on T123)
- [ ] T125 [US6] Add the "Allow automatic approval rules" toggle to `apps/settings/lib/Settings/Admin/Sharing.php` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`, extending their tests (data-model.md "Configuration" `access_requests_allow_rules`)
- [ ] T126 [US6] Run `build/autoloaderchecker.sh` for the new PHP classes

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Activity, audit log, metrics, API docs and end-to-end validation affecting all stories

- [ ] T127 [P] Unit test the Activity provider rendering of all subjects in `apps/files_sharing/tests/AccessRequest/Activity/AccessRequestsProviderTest.php` and the publisher in `apps/files_sharing/tests/AccessRequest/Listener/ActivityPublisherTest.php` (affected users = owner + current deciders + local requester where specified)
- [ ] T128 [P] Create `apps/files_sharing/lib/Activity/Settings/AccessRequestsSetting.php` (stream on, mail off) and `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` rendering the subjects in contracts/notifications-events.md "Activity"; register both in `apps/files_sharing/appinfo/info.xml`
- [ ] T129 Create `apps/files_sharing/lib/AccessRequest/Listener/ActivityPublisher.php` consuming all six events (FR-034) and register it in `apps/files_sharing/lib/AppInfo/Application.php` (depends on T128)
- [ ] T130 [P] Unit test the audit listener log lines for every event in `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`
- [ ] T131 Create `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` with the log format from contracts/notifications-events.md (requester type and identifier, file ID and path, level, decider, share ID; FR-035) and register it with `class_exists` guards in `apps/admin_audit/lib/AppInfo/Application.php`
- [ ] T132 [P] Unit test the metrics exporter and the link-open counters in `apps/files_sharing/tests/AccessRequest/OpenMetrics/AccessRequestsMetricTest.php` and `apps/files/tests/Service/InternalLinkMetricsTest.php`
- [ ] T133 Add the lazy int keys `access_requests_metric_link_opens` / `access_requests_metric_link_not_found` to `apps/files_sharing/lib/Config/ConfigLexicon.php`; create `apps/files/lib/Service/InternalLinkMetrics.php` (distributed `ICache` `inc()`) and call it from `apps/files/lib/Controller/ViewController.php::showFile()`; flush the counters into app config in `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireRequestsJob.php` (research R19, R20 step 5)
- [ ] T134 Create `apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php` (requests by requester type and status, median seconds to decision over 30 days capped at 10 000 rows, share of `decided_via = email`, share of auto-approved, not-found rate) and register it in `apps/files_sharing/appinfo/info.xml` (FR-036)
- [ ] T135 [P] Add Behat scenarios for the OCS flows of US1–US6 in `build/integration/sharing_features/access-requests.feature` with the step definitions in `build/integration/features/bootstrap/SharingContext.php` (or a new `AccessRequestsContext.php` wired in `build/integration/config/behat.yml`)
- [ ] T136 Regenerate `apps/files_sharing/openapi.json` with `composer run openapi` and commit the result with no remaining diff
- [ ] T137 Run `build/autoloaderchecker.sh`, `build/psalm-checker.sh` and `composer run cs:check`, and fix all findings in the changed files
- [ ] T138 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest`, plus the ViewController, settings, admin_audit and Vitest suites listed in `specs/001-file-access-requests/quickstart.md` "Automated tests"
- [ ] T139 Walk through `specs/001-file-access-requests/quickstart.md` Scenarios 1–7 on a live instance and record any deviation as a new task

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - Recommended order: US1 → US2 (MVP) → US3 / US4 → US5 → US6
- **Polish (Phase 9)**: Depends on all desired user stories being complete; T127–T131 can start once US2 is done because all events exist from Foundational

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Needs requests to exist, so it builds on US1's `RequestService` / `RequestProcessor` (T037, T038). Together US1 + US2 are the MVP.
- **US3 (P2)**: Reuses US1 submit and US2 decision (extends `RequestService` and `DecisionService`).
- **US4 (P2)**: Reuses US1 processing and US2 decision; independent of US3.
- **US5 (P3)**: Extends the status route and `StatusPage.vue` created in US4 (T099, T101); for local-only installs it needs only US1.
- **US6 (P3)**: Needs US2 `DecisionService`; domain rules need US4 email confirmation; group rules work without US4.

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Entities/mappers before services, services before controllers, controllers before Vue views
- Shared files (`RequestService.php`, `DecisionService.php`, `RequestProcessor.php`, `Notifier.php`, `AccessRequestApiController.php`, `AccessRequestPageController.php`, `SharingTab.vue`, `AdminSettingsSharingForm.vue`, `Application.php`) are edited by several stories: do those tasks sequentially
- Story complete before moving to next priority

### Parallel Opportunities

- Setup: T002–T005 in parallel
- Foundational: all tests T006–T012 in parallel; T014, T015, T017, T019, T020, T022, T023, T025, T026, T027 in parallel
- Each story: all `[P]` test tasks in parallel; Vue components and TS service functions (`[P]`) in parallel with backend tasks
- After US2: US3 and US4 can proceed in parallel by different developers (they touch different branches of `DecisionService`; merge carefully)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit test RequestService in apps/files_sharing/tests/AccessRequest/Service/RequestServiceTest.php"
Task: "Unit test RequestProcessor in apps/files_sharing/tests/AccessRequest/Service/RequestProcessorTest.php"
Task: "Unit test DeferredProcessor in apps/files_sharing/tests/AccessRequest/Service/DeferredProcessorTest.php"
Task: "Controller uniformity test in apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php"
Task: "Extend apps/files/tests/Controller/ViewControllerTest.php"
Task: "Vitest spec in apps/files_sharing/src/views/AccessRequest/RequestPage.spec.ts"

# Then in parallel:
Task: "Create ProcessRequestJob in apps/files_sharing/lib/AccessRequest/BackgroundJob/ProcessRequestJob.php"
Task: "Implement submitRequest/getMyRequest/withdrawRequest in apps/files_sharing/src/services/AccessRequestService.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Unit test DecisionService in apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php"
Task: "DB concurrency test in apps/files_sharing/tests/AccessRequest/Service/DecisionConcurrencyTest.php"
Task: "Unit test DecisionLinkService in apps/files_sharing/tests/AccessRequest/Service/DecisionLinkServiceTest.php"
Task: "Unit test ExpireRequestsJob in apps/files_sharing/tests/AccessRequest/BackgroundJob/ExpireRequestsJobTest.php"

Task: "Create DecisionPage.vue in apps/files_sharing/src/views/AccessRequest/DecisionPage.vue"
Task: "Create NodeDeletedListener in apps/files_sharing/lib/AccessRequest/Listener/NodeDeletedListener.php"
Task: "Create UserDeletedListener in apps/files_sharing/lib/AccessRequest/Listener/UserDeletedListener.php"
```

## Parallel Example: User Story 4

```bash
Task: "Create LoginPageListener in apps/files_sharing/lib/AccessRequest/Listener/LoginPageListener.php"
Task: "Render the Request access link in core/src/views/Login.vue"
Task: "Create FederatedLookup in apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php"
Task: "Create PublicRequestPage.vue in apps/files_sharing/src/views/AccessRequest/PublicRequestPage.vue"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

US1 alone stores requests nobody sees, so the smallest useful increment is US1 + US2 (the spec marks both P1).

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 → validate quickstart Scenario 1
4. Complete Phase 4: User Story 2 → validate quickstart Scenario 2
5. **STOP and VALIDATE** on a live instance; this is plan.md delivery slice 1

### Incremental Delivery (maps to plan.md "Delivery slicing", gate G7)

Each increment should be its own focused PR; the whole feature exceeds several thousand lines and must not land as one PR. Open a design ticket upstream first (plan.md recommendation).

1. Setup + Foundational + US1 + US2 → MVP PR (may be split into backend/OCS and pages/emails)
2. US3 (and the sidebar part of US2 if split out) → PR
3. US4 → PR
4. US5 → PR
5. US6 → PR
6. Phase 9 (Activity, admin_audit, OpenMetrics) → PR, or folded into each slice

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 then US2 (MVP critical path)
3. After US2: Developer A: US3; Developer B: US4; Developer C: Phase 9 Activity/audit
4. Then US5 (after US4) and US6

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group, using Conventional Commits with scope (e.g. `feat(files_sharing): …`) and an `Assisted-by:` trailer; no agent-added `Signed-off-by`
- Run `build/autoloaderchecker.sh` whenever PHP files are added
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
