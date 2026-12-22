---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, public-pages.md, events-notifications.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (`AGENTS.md` → Tests) require behaviour tests for every logic change and plan.md lists the test files, so each story starts with tests that must fail before implementation. Trivial code (getters/setters, plain wiring) gets no dedicated tests.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and shipped (as one of the PRs in research R19) on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Paths are relative to the repository root

## Conventions used in this file

- **Field citations** refer to [data-model.md](./data-model.md) as `Entity.field`, with these entity names:
  - `AccessRequest.*` → table `share_access_requests` (§1, incl. "Validation rules" and "State machine")
  - `DeciderLink.*` → table `share_access_req_deciders` (§2, incl. "Rules")
  - `Rule.*` → table `share_access_req_rules` (§3, incl. "Validation")
  - `AccessRequestSettings.*` → app config keys (§4 and research R15), e.g. `AccessRequestSettings.access_requests_expiry_days`
  - `AccessLevel.*` → derived enum (§5)
- **Contract citations** refer to `contracts/ocs-api.md`, `contracts/public-pages.md`, `contracts/events-notifications.md`.
- **Decisions** refer to research.md entries `R1`–`R19`.
- Every new PHP file gets the SPDX AGPL-3.0-or-later header and `declare(strict_types=1)`; every new PHP class requires running `build/autoloaderchecker.sh` (done once per phase in the checkpoint task).
- Every server-side permission check runs before the operation it guards; UI only mirrors `allowedLevels` from the API.
- Requester-supplied text (`AccessRequest.requester_name`, `AccessRequest.message`, `AccessRequest.decline_note`) is rendered as plain text on every surface (FR-008).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the app for the new code; no behaviour change yet.

- [X] T001 Record in `specs/001-access-requests/plan.md` (Complexity Tracking) the link to the discussion ticket the contributor opens before implementation, and the PR split from research R19 (AGENTS.md: discuss large features first; agent must not open the ticket itself) — placeholder recorded; the contributor adds the ticket link
- [X] T002 Bump the app version in `apps/files_sharing/appinfo/info.xml` so the new migration runs
- [X] T003 [P] Create the PHP namespaces/directories `apps/files_sharing/lib/AccessRequest/`, `apps/files_sharing/lib/AccessRequest/Db/`, `apps/files_sharing/lib/AccessRequest/Exceptions/`, `apps/files_sharing/lib/Event/AccessRequest/` and the test directory `apps/files_sharing/tests/AccessRequest/`
- [X] T004 [P] Add Vite entries `access-request` (`apps/files_sharing/src/access-request/main.ts`) and `admin-access-requests` (`apps/files_sharing/src/admin-access-requests/main.ts`) to the `files_sharing` block of `vite.config.ts`, with placeholder entry files that mount nothing yet

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, level mapping, settings, secrets, item resolution, events and the service skeleton that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T005 [P] Write `apps/files_sharing/tests/AccessRequest/AccessLevelTest.php`: permission mapping for files vs folders, `fromPermissions()` round trip, `null` for unmapped masks (data-model.md `AccessLevel.*`, R6)
- [X] T006 [P] Write `apps/files_sharing/tests/AccessRequest/AccessRequestSettingsTest.php`: defaults, effective email/federated values following share-by-mail and `outgoing_server2server_share_enabled`, forced off when the share provider is missing, expiry clamping and allowlist validation (data-model.md `AccessRequestSettings.access_requests_enabled`, `AccessRequestSettings.access_requests_allow_email`, `AccessRequestSettings.access_requests_allow_federated`, `AccessRequestSettings.access_requests_rules_enabled`, `AccessRequestSettings.access_requests_expiry_days`, `AccessRequestSettings.access_requests_remote_allowlist`, `AccessRequestSettings.access_requests_max_verification_mails_per_day`)
- [X] T007 [P] Write `apps/files_sharing/tests/AccessRequest/SecretServiceTest.php`: 32-char alphanumeric secrets, only the sha256 hash is returned for storage, lookup by hash (data-model.md `AccessRequest.secret_hash`, `DeciderLink.secret_hash`, R9)
- [X] T008 [P] Write `apps/files_sharing/tests/AccessRequest/ItemResolverTest.php`: home-storage item resolves to owner node; unknown, trashed, group-folder, external-storage and incoming-federated-share IDs all return the same "unavailable" result; "ask admin" only when the requester can see the containing mount (R4, FR-005)
- [X] T009 [P] Write `apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php` (DB test, `@group DB`): insert/find by id and by secret hash, conditional status update returns affected rows only when the expected status matches (`pending → approving` claim, R8), find pending by requester+file (data-model.md `AccessRequest.status`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.file_id`)
- [X] T010 [P] Write `apps/files_sharing/tests/Migration/Version36000Date20261212120000Test.php`: tables, columns, nullability and index names exist and respect Oracle name limits

### Implementation for Foundational

- [X] T011 Create migration `apps/files_sharing/lib/Migration/Version36000Date20261212120000.php` creating the three tables with exact columns, types, nullability, defaults and indexes from data-model.md: `AccessRequest.id`, `AccessRequest.file_id`, `AccessRequest.owner_uid`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.requester_avatar`, `AccessRequest.requested_level`, `AccessRequest.message`, `AccessRequest.status`, `AccessRequest.close_reason`, `AccessRequest.upgrade_share_id`, `AccessRequest.auto_share_id`, `AccessRequest.result_share_id`, `AccessRequest.decided_by_uid`, `AccessRequest.decided_by_rule`, `AccessRequest.decided_by_rule_creator`, `AccessRequest.decision_source`, `AccessRequest.decided_level`, `AccessRequest.decline_note`, `AccessRequest.owner_away_until`, `AccessRequest.secret_hash`, `AccessRequest.created_at`, `AccessRequest.verified_at`, `AccessRequest.decided_at`; `DeciderLink.id`, `DeciderLink.request_id`, `DeciderLink.user_id`, `DeciderLink.secret_hash`, `DeciderLink.invalidated`, `DeciderLink.created_at`; `Rule.id`, `Rule.folder_id`, `Rule.owner_uid`, `Rule.creator_uid`, `Rule.kind`, `Rule.value`, `Rule.created_at` (makes T010 pass)
- [X] T012 [P] Implement enum `apps/files_sharing/lib/AccessRequest/AccessLevel.php` with `VIEW=1`, `EDIT=2`, `EDIT_SHARE=3`, `permissions(bool $isFolder): int`, `fromPermissions(int, bool): ?self`, and string mapping `view|edit|edit_share` for the API (data-model.md `AccessLevel.*`, `AccessRequest.requested_level`, `AccessRequest.decided_level`; R6) (makes T005 pass)
- [X] T013 [P] Create `apps/files_sharing/lib/AccessRequest/RequestStatus.php` and `apps/files_sharing/lib/AccessRequest/RequesterType.php` backed enums with the stored values, plus the public status mapping (`approving` → `pending`; `closed:unavailable_at_submission` → `pending`/`expired` by age) as a static method (data-model.md `AccessRequest.status`, `AccessRequest.requester_type`, `AccessRequest.close_reason`, "Public status mapping")
- [X] T014 [P] Create entity `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php` (extends `OCP\AppFramework\Db\Entity`, typed columns for all `AccessRequest.*` fields) and `apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php` (`QBMapper`) with `findById`, `findBySecretHash`, `findPendingForRequester(type, id, fileId)`, `findPendingByFile(fileId)`, `updateStatusIf(id, expected, new, array $fields): int` conditional update (R8), and finders used by the expire job (makes T009 pass)
- [X] T015 [P] Add the access request keys to `apps/files_sharing/lib/Config/ConfigLexicon.php` with types and defaults (data-model.md `AccessRequestSettings.access_requests_enabled`, `AccessRequestSettings.access_requests_allow_email`, `AccessRequestSettings.access_requests_allow_federated`, `AccessRequestSettings.access_requests_rules_enabled`, `AccessRequestSettings.access_requests_expiry_days`, `AccessRequestSettings.access_requests_remote_allowlist`, `AccessRequestSettings.access_requests_max_verification_mails_per_day`)
- [X] T016 Implement `apps/files_sharing/lib/AccessRequest/AccessRequestSettings.php`: typed getters, `isEnabled()`, `isEmailEnabled()`/`isFederatedEnabled()` effective values (follow sharing defaults and provider availability, R15), `areRulesEnabled()`, `getExpiryDays()`, `getRemoteAllowlist()`, and validating setters; validation narrows nothing beyond data-model.md `AccessRequestSettings.access_requests_expiry_days` and `AccessRequestSettings.access_requests_remote_allowlist` (depends on T015; makes T006 pass)
- [X] T017 [P] Implement `apps/files_sharing/lib/AccessRequest/SecretService.php` using `ISecureRandom::generate(32, CHAR_ALPHANUMERIC)` and `hash('sha256', …)` (data-model.md `AccessRequest.secret_hash`, `DeciderLink.secret_hash`; R9) (makes T007 pass)
- [X] T018 [P] Implement `apps/files_sharing/lib/AccessRequest/ItemResolver.php`: `resolve(int $fileId, ?IUser $requester): ItemResolution` returning `supported(ownerNode)`, `askAdmin` or `unavailable`, using `IRootFolder::getFirstNodeById()`, owner re-resolution and the `IHomeStorage` + owner home mount predicate (R4); also `canAccess(int $fileId, IUser $user): ?Node` (makes T008 pass)
- [X] T019 [P] Create exceptions in `apps/files_sharing/lib/AccessRequest/Exceptions/`: `FeatureDisabledException`, `ItemUnavailableException`, `InvalidRequestException` (field + translated message), `NotDeciderException`, `LevelNotAllowedException`, `AlreadyDecidedException` (carries answering display name), `PolicyRefusedException` (carries reason), `ShareRemovedException`, `NotPendingException`, `RequesterVerificationException`
- [X] T020 [P] Create event classes in `apps/files_sharing/lib/Event/AccessRequest/`: read-only DTO `AccessRequestData.php` (fields listed in contracts/events-notifications.md) and `AccessRequestCreatedEvent`, `AccessRequestVerifiedEvent`, `AccessRequestApprovedEvent`, `AccessRequestDeclinedEvent`, `AccessRequestWithdrawnEvent`, `AccessRequestExpiredEvent`, `AccessRequestClosedEvent`, `AccessRequestRuleAddedEvent`, `AccessRequestRuleRemovedEvent` with the payload getters from contracts/events-notifications.md
- [X] T021 Create `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` skeleton: constructor dependencies, private `transition(AccessRequest, RequestStatus $from, RequestStatus $to, array $fields)` using `updateStatusIf` that, on entering a terminal status, dismisses notifications (hook for US2), invalidates decider rows (hook for US2) and dispatches the matching typed event after persisting (data-model.md `AccessRequest.status`, `AccessRequest.decided_at`, "State machine"); input validators `validateLevel`, `validateMessage`, `validateName` (data-model.md `AccessRequest.requested_level`, `AccessRequest.message`, `AccessRequest.decline_note`, `AccessRequest.requester_name`; strip control characters except newline) (depends on T013, T014, T019, T020)
- [X] T022 Add OpenAPI types `FilesSharingAccessLevel`, `FilesSharingAccessRequest`, `FilesSharingAccessRequestRule`, `FilesSharingAccessRequestSettings` to `apps/files_sharing/lib/ResponseDefinitions.php` exactly as in contracts/ocs-api.md, and a `formatRequest(AccessRequest, ?IUser $viewer)` formatter method in `apps/files_sharing/lib/AccessRequest/AccessRequestFormatter.php` that computes `allowedLevels` for the viewer (empty until US2 provides `DeciderResolver`)
- [X] T023 [P] Add `files_sharing.access_requests = { enabled, email, federated, rules }` to `apps/files_sharing/lib/Capabilities.php` and extend `apps/files_sharing/tests/CapabilitiesTest.php` (contracts/ocs-api.md "Capability")
- [X] T024 [P] Create shared frontend client `apps/files_sharing/src/access-request/services/AccessRequestService.ts` (typed wrappers for all OCS endpoints in contracts/ocs-api.md using `@nextcloud/axios` + `generateOcsUrl`) and `apps/files_sharing/src/access-request/types.ts` (TS types mirroring `FilesSharingAccessRequest`)
- [X] T025 Run `build/autoloaderchecker.sh` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`; fix `apps/files_sharing/composer/composer/autoload_*.php` if needed

**Checkpoint**: Tables exist, levels/settings/secrets/item resolution are tested, service skeleton dispatches events — user stories can begin.

---

## Phase 3: User Story 1 - Local user asks for access from a link (Priority: P1) 🎯 MVP

**Goal**: A logged-in user who opens `/f/{fileid}` for an item they cannot see gets a request card (name, type icon, owner) instead of "not found", can send a request with level and message, sees the pending state and can withdraw it.

**Independent Test**: As `mia`, open `/index.php/f/{id}` of alice's file, submit Edit with a message, confirm one pending row exists and the card shows the pending state with Withdraw; open a non-existent and a trashed ID and get the identical "This item is not available" state; open an accessible file and get the normal Files view (quickstart scenarios 1–2).

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementation.

- [X] T026 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: `showFile()` on `NotFoundException` dispatches `FileIdNotAccessibleEvent` and returns the redirect a listener set; without a listener the existing redirect is unchanged; accessible files and own-trashbin redirects do not dispatch the event (R2)
- [X] T027 [P] [US1] Write `apps/files_sharing/tests/Listener/FileIdNotAccessibleListenerTest.php`: sets redirect to `files_sharing.AccessRequest.showRequest` only when the feature is enabled; leaves the event untouched otherwise
- [X] T028 [P] [US1] Write `apps/files_sharing/tests/AccessRequest/AccessRequestServiceCreateTest.php`: local create stores `pending` with owner, verified_at = created_at and a requester secret hash; second create for same requester+item withdraws the first with `close_reason = replaced` (FR-007); level already held → `InvalidRequestException`; message > 1,000 chars refused; ineligible item → `ItemUnavailableException`; feature disabled → `FeatureDisabledException`; withdraw by requester moves `pending → withdrawn`, by another user is refused, on non-pending throws `NotPendingException` (data-model.md `AccessRequest.status`, `AccessRequest.close_reason`, `AccessRequest.message`, `AccessRequest.requested_level`, `AccessRequest.verified_at`)
- [X] T029 [P] [US1] Write `apps/files_sharing/tests/Controller/AccessRequestAPIControllerRequesterTest.php`: `GET /item/{fileId}` returns `requestable` with name/type/owner only (no path, size, mtime, preview), `has_access`, `ask_admin`, and a byte-identical `unavailable` body for unknown/trashed/unsupported/disabled; `POST /` returns 201/400/403/404 as in contracts/ocs-api.md; `DELETE /{id}` returns 200/404/409
- [X] T030 [P] [US1] Write vitest `apps/files_sharing/src/access-request/views/RequestCard.spec.ts`: renders level picker, message counter (max 1,000), "Request access"; after submit shows "Request sent. We'll let you know." and Withdraw; `unavailable` state shows the generic text; `has_access` redirects to `/f/{id}`; message is rendered as text, not HTML
- [X] T031 [P] [US1] Extend `apps/files/src/views/ReferenceFileWidget.spec.ts`: inaccessible-file widget shows "Request access" linking to `/apps/files_sharing/request/{fileId}` only when the `files_sharing.access_requests.enabled` capability is true

### Implementation for User Story 1

- [X] T032 [P] [US1] Create event `apps/files/lib/Event/FileIdNotAccessibleEvent.php` (file ID, `?IUser`, `setRedirectUrl()/getRedirectUrl()`) (R2)
- [X] T033 [US1] In `apps/files/lib/Controller/ViewController.php::showFile()`, after the existing trashbin redirect and only on the `NotFoundException` path, dispatch `FileIdNotAccessibleEvent` and return its redirect if set; keep the existing redirect otherwise (depends on T032; makes T026 pass)
- [X] T034 [US1] Implement `apps/files_sharing/lib/Listener/FileIdNotAccessibleListener.php` and register it for `FileIdNotAccessibleEvent` in `apps/files_sharing/lib/AppInfo/Application.php` (makes T027 pass)
- [X] T035 [US1] Implement `AccessRequestService::createLocal(IUser $requester, int $fileId, AccessLevel $level, ?string $message): AccessRequest` and `withdraw(AccessRequest, string $actor)` in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: feature check → item resolution → current-level check → replace pending (FR-007) → insert with secret → dispatch `AccessRequestCreatedEvent` (data-model.md `AccessRequest.owner_uid`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.requested_level`, `AccessRequest.message`, `AccessRequest.secret_hash`, `AccessRequest.created_at`, `AccessRequest.verified_at`; narrowing for local requesters: `AccessRequest.requester_name` is the display name at request time) (makes T028 pass)
- [X] T036 [US1] Implement requester endpoints in `apps/files_sharing/lib/Controller/AccessRequestAPIController.php`: `GET /item/{fileId}` (`#[UserRateLimit(limit: 60, period: 600)]`, register a bruteforce attempt for `unavailable`), `POST /` (`#[UserRateLimit(limit: 20, period: 3600)]`), `DELETE /{id}`, all `#[NoAdminRequired]` + `#[ApiRoute]` per contracts/ocs-api.md "Requester endpoints" (makes T029 pass)
- [X] T037 [US1] Implement page `GET /request/{fileid}` (session branch only) in `apps/files_sharing/lib/Controller/AccessRequestController.php` with `#[FrontpageRoute]`, `#[NoCSRFRequired]`, `#[PublicPage]`, `#[NoAdminRequired]`, rendering `TemplateResponse` with initial state `{ page: 'card', fileId }`; feature disabled → standard not-found template (contracts/public-pages.md "Request page")
- [X] T038 [P] [US1] Create template `apps/files_sharing/templates/access-request.php` that only provides the Vue mount point
- [X] T039 [US1] Implement Vue entry `apps/files_sharing/src/access-request/main.ts` (selects the view from initial state `page`) and `apps/files_sharing/src/access-request/views/RequestCard.vue` (item name, `@nextcloud/files` type icon, owner avatar/display name, level picker limited to `levels`, message field, pending state with Withdraw, generic "This item is not available" and "Ask the folder administrator" states) (makes T030 pass)
- [X] T040 [US1] Add the "Request access" link to `apps/files/src/views/ReferenceFileWidget.vue` for files the viewer cannot open, gated on the capability (makes T031 pass; embedded contexts Smart Picker / link previews)
- [X] T041 [US1] Run `build/autoloaderchecker.sh`, the US1 PHPUnit tests and vitest specs; validate quickstart scenarios 1–2 on a live instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: Logged-in users can create and withdraw requests from `/f/` links and embedded widgets; no access is granted yet.

---

## Phase 4: User Story 2 - Decider approves or declines a request (Priority: P1) 🎯 MVP

**Goal**: Every current decider is notified (notification + email) and can approve at the requested level, approve as View only, or decline with a note from the notification, the Files sidebar, or a per-decider email link with a confirmation step. First decision wins; approval creates a user share owned by the item owner.

**Independent Test**: Request access to alice's file as mia; as bob (Share permission) approve from the notification; confirm mia has a user share at the requested level owned by alice, alice's notification is dismissed, and a second approval returns `409` "Already answered by bob" (quickstart scenarios 3–6).

### Tests for User Story 2 ⚠️

- [X] T042 [P] [US2] Write `apps/files_sharing/tests/AccessRequest/DeciderResolverTest.php`: owner + users with Share via direct, group, team share and via ancestor folders are deciders; users whose resolved permissions lack Share are not; requester is removed (FR-023); returned permissions per decider are the resolved ones (R5)
- [X] T043 [P] [US2] Write `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php` (user shares): creates a `TYPE_USER` share with share owner and sharedBy = item owner and permissions from `AccessLevel`; share-manager policy exceptions are surfaced as `PolicyRefusedException` with the reason (R7, FR-019, FR-020)
- [X] T044 [P] [US2] Write `apps/files_sharing/tests/AccessRequest/AccessRequestServiceDecideTest.php`: approve at requested level and below; level above requested or above decider cap → `LevelNotAllowedException` (FR-017, FR-018); non-decider/former decider/requester → `NotDeciderException` and request stays pending; concurrent claim (second `updateStatusIf` returns 0) → `AlreadyDecidedException` with answering name and no second share (FR-021); policy refusal resets `approving → pending`; decline stores note and decider; approved stores `result_share_id`, `decided_by_uid`, `decided_level`, `decision_source` (data-model.md `AccessRequest.decided_level`, `AccessRequest.decided_by_uid`, `AccessRequest.decision_source`, `AccessRequest.result_share_id`, `AccessRequest.decline_note`)
- [X] T045 [P] [US2] Write `apps/files_sharing/tests/AccessRequest/AccessRequestNotificationsTest.php`: on create one notification per decider and one queued decider mail per decider with an email address (with a new decider secret per row); on terminal transitions `markProcessed()` is called and decider rows are invalidated; requester gets `access_request_decided`
- [X] T046 [P] [US2] Extend `apps/files_sharing/tests/Notification/NotifierTest.php` (create if missing): `access_request` prepares requester as `user`/`highlight` rich object, message as plain-text message, omits Approve actions above the recipient's cap, throws `AlreadyProcessedException` when not pending; `access_request_decided` texts for approve/decline (with note)/expire/closed (contracts/events-notifications.md "Notifications")
- [X] T047 [P] [US2] Write `apps/files_sharing/tests/Controller/AccessRequestAPIControllerDeciderTest.php`: `GET /?fileId=` returns pending requests with `allowedLevels` or `403` without data; `POST /{id}/approve` accepts `level`/`source` from query (notification links) and body, returns 200/403/409/422; `POST /{id}/decline` returns 200/403/409 (contracts/ocs-api.md "Decider endpoints")
- [X] T048 [P] [US2] Write `apps/files_sharing/tests/Controller/AccessRequestControllerDecideTest.php`: `GET /request/decide/{secret}` renders confirmation without state change; `POST` records the decision with the link's `user_id` and `decision_source = email`; invalid/invalidated/expired link or former decider → 403 page and a bruteforce attempt; already decided → 409 page; policy refusal → 422 page; no request parameter can change the decider (FR-024–FR-027; data-model.md `DeciderLink.invalidated`, `DeciderLink.user_id`, "Rules")
- [X] T049 [P] [US2] Write `apps/files_sharing/tests/AccessRequest/Db/DeciderLinkMapperTest.php` (DB): find by secret hash, invalidate all rows of a request, delete by request (data-model.md `DeciderLink.secret_hash`, `DeciderLink.invalidated`, `DeciderLink.request_id`)
- [X] T050 [P] [US2] Write vitest `apps/files_sharing/src/components/SharingAccessRequests.spec.ts` (sidebar Requests list: level picker defaults to requested level and offers only `allowedLevels`, approve/decline calls, "Already answered by …" on 409, policy reason on 422) and `apps/files_sharing/src/access-request/views/DecidePage.spec.ts` (confirmation page posts only on click, shows result pages)

### Implementation for User Story 2

- [X] T051 [P] [US2] Implement `apps/files_sharing/lib/AccessRequest/DeciderResolver.php`: `getDeciders(Node $ownerNode, ?string $excludeUid): array<string, int>` and `getDeciderPermissions(Node $ownerNode, string $uid): ?int` per R5, plus `getAllowedLevels(AccessRequest, int $deciderPermissions): AccessLevel[]` per R6 (data-model.md `AccessRequest.requested_level`, `AccessLevel.*`) (makes T042 pass)
- [X] T052 [P] [US2] Create `apps/files_sharing/lib/AccessRequest/Db/DeciderLink.php` and `apps/files_sharing/lib/AccessRequest/Db/DeciderLinkMapper.php` (data-model.md `DeciderLink.request_id`, `DeciderLink.user_id`, `DeciderLink.secret_hash` nullable when the decider has no email, `DeciderLink.invalidated`, `DeciderLink.created_at`) (makes T049 pass)
- [X] T053 [P] [US2] Implement `apps/files_sharing/lib/AccessRequest/ShareGranter.php` with `grant(AccessRequest, Node $ownerNode, AccessLevel): IShare` for local requesters through `IManager::newShare()`/`createShare()` (owner as share owner and sharedBy), mapping share-manager exceptions to `PolicyRefusedException` (R7) (makes T043 pass)
- [X] T054 [US2] Implement `AccessRequestService::approve(AccessRequest, IUser|string $deciderUid, ?AccessLevel, string $source)` and `decline(...)` in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: recompute deciders and cap before claiming, refuse requester, claim `pending → approving` (R8), grant, set `approved` with result fields or roll back to `pending`, decline via `pending → declined`; dispatch `AccessRequestApprovedEvent`/`AccessRequestDeclinedEvent` (data-model.md `AccessRequest.decided_level`, `AccessRequest.decided_by_uid`, `AccessRequest.decision_source`, `AccessRequest.result_share_id`, `AccessRequest.decline_note`, `AccessRequest.decided_at`) (depends on T051, T053; makes T044 pass)
- [X] T055 [US2] Implement `apps/files_sharing/lib/AccessRequest/AccessRequestNotifications.php`: `notifyDeciders()` (creates `DeciderLink` rows with secrets, `INotification` per decider, enqueues decider mails), `dismiss()` (`markProcessed`, invalidate links), `informRequester()`; wire it into the create path (`createLocal`) and the terminal-transition hook of `AccessRequestService` (makes T045 pass)
- [X] T056 [P] [US2] Implement `apps/files_sharing/lib/BackgroundJob/AccessRequestMailJob.php` (`QueuedJob`) with the `files_sharing.AccessRequest.Decider` and `files_sharing.AccessRequest.Decided` templates via `IMailer`/`IEMailTemplate`, all requester text through `addBodyText()`, subjects without requester text, buttons only for actions within the decider's allowed levels (contracts/events-notifications.md "Mail"); add `apps/files_sharing/tests/BackgroundJob/AccessRequestMailJobTest.php` asserting escaping and allowed buttons
- [X] T057 [US2] Extend `apps/files_sharing/lib/Notification/Notifier.php` with subjects `access_request` and `access_request_decided` (actions as OCS POST links with `source=notification`, cap-filtered at `prepare()`) (makes T046 pass)
- [X] T058 [US2] Add decider endpoints `GET /?fileId=`, `POST /{id}/approve`, `POST /{id}/decline` to `apps/files_sharing/lib/Controller/AccessRequestAPIController.php`, complete `allowedLevels` in `AccessRequestFormatter` via `DeciderResolver` (makes T047 pass)
- [X] T059 [US2] Add `GET|POST /request/decide/{secret}` to `apps/files_sharing/lib/Controller/AccessRequestController.php` with `#[PublicPage]`, `#[BruteForceProtection(action: 'access_request_secret')]`, `#[AnonRateLimit(limit: 30, period: 600)]` on POST, CSRF kept on POST; decision identity only from `DeciderLink.user_id`; link usable only per data-model.md `DeciderLink.invalidated` and §2 "Rules" (makes T048 pass)
- [X] T060 [P] [US2] Implement `apps/files_sharing/src/access-request/views/DecidePage.vue` (requester name / Cloud ID / email, item name, requested level, message as text, chosen action, level picker limited to allowed levels, optional decline note, confirm button, result/409/403/422 states)
- [X] T061 [US2] Implement sidebar section `apps/files_sharing/src/components/SharingAccessRequests.vue` (pending requests with prior decline info, level picker, Approve/Decline, error states) and mount it in `apps/files_sharing/src/views/SharingTab.vue` only for deciders (API returns 403 otherwise) (makes T050 pass)
- [X] T062 [US2] Run autoloader check, US2 PHPUnit + vitest; validate quickstart scenarios 3–6 on a live instance, including two parallel `curl` approvals — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: US1 + US2 form the MVP: local users request, deciders decide from notification, sidebar or email.

---

## Phase 5: User Story 3 - Person without an account or on another Nextcloud asks for access (Priority: P2)

**Goal**: Logged-out visitors reach a generic public form from the login page; email requesters verify their address before routing; federated requesters are verified by a remote lookup; approval creates an email or federated share.

**Independent Test**: Log out, open `/f/{id}`, follow "Request access", submit name + email, confirm via the emailed link (POST), approve as alice, and confirm an email share for that address and the share-by-mail mail; submit a Cloud ID of a second instance and confirm the request with stored avatar (quickstart scenarios 7–9).

### Tests for User Story 3 ⚠️

- [X] T063 [P] [US3] Extend `tests/Core/Controller/LoginControllerTest.php`: `loginAccessRequestUrl` initial state is provided only for `redirect_url` resolving to `/f/{digits}` with `files_sharing` installed, master switch on and at least one public requester type enabled (R3, FR-004)
- [X] T064 [P] [US3] Extend `core/src/views/Login.spec.ts` (create if missing): renders "Don't have an account here? Request access" only when `loginAccessRequestUrl` is set
- [X] T065 [P] [US3] Write `apps/files_sharing/tests/AccessRequest/AccessRequestServicePublicTest.php`: email submission stores `unverified` regardless of file ID eligibility with normalised address, and queues the verify mail unless the per-address daily limit is reached (silently); confirming moves `unverified → pending` or `closed:unavailable_at_submission`; a newer unverified request replaces the pending one only after verification; type disabled → `FeatureDisabledException`; name 1–64 after trim required (data-model.md `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.status`, `AccessRequest.close_reason`, `AccessRequest.verified_at`, `AccessRequestSettings.access_requests_max_verification_mails_per_day`)
- [X] T066 [P] [US3] Write `apps/files_sharing/tests/AccessRequest/FederatedRequesterVerifierTest.php`: local Cloud IDs rejected; 200 image response stores avatar; oversized/non-image body discarded (initials); 404/transport error → `RequesterVerificationException`; non-allowlisted private host refused by `IClientService` defaults; allowlisted hostname suffix and CIDR (every resolved address) pass `allow_local_address = true` with `allow_redirects = false`; timeouts 5 s / 3 s (R11, FR-037, FR-038; data-model.md `AccessRequestSettings.access_requests_remote_allowlist`, `AccessRequest.requester_avatar`)
- [X] T067 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php`: `TYPE_EMAIL` share for verified email requesters (enforced password/expiry handled by the share manager), `TYPE_REMOTE` share for federated requesters, policy errors surface as `PolicyRefusedException`
- [X] T068 [P] [US3] Write `apps/files_sharing/tests/Controller/AccessRequestControllerPublicTest.php`: `GET /request/{fileid}` without session is byte-identical for any file ID and renders only enabled requester kinds; `POST /request/{fileid}` returns identical 200 page for known/unknown IDs (email), 200 + status link once (federated), 422/403/400 per contracts/public-pages.md "Public submit"; `GET /request/verify/{secret}` changes nothing; `POST` verifies, `410` after 48 h, bruteforce attempt on unknown secret; `GET /request/avatar/{requestId}/{size}` only for current deciders
- [X] T069 [P] [US3] Write vitest `apps/files_sharing/src/access-request/views/PublicRequestForm.spec.ts` and `VerifyPage.spec.ts`: email/Cloud ID toggle shows only enabled kinds, field validation (name 1–64, message ≤ 1,000), result pages, verify page posts only on click

### Implementation for User Story 3

- [X] T070 [US3] Provide initial state `loginAccessRequestUrl` in `core/Controller/LoginController.php::showLoginForm()` when the redirect URL matches the `files.view.showFile` route (parsed via URL generator), reading `files_sharing` config through `IAppConfig` and `IAppManager::isInstalled()` (makes T063 pass)
- [X] T071 [US3] Render the "Don't have an account here? Request access" link in `core/src/views/Login.vue` from `loginAccessRequestUrl` (makes T064 pass)
- [X] T072 [P] [US3] Implement `apps/files_sharing/lib/AccessRequest/FederatedRequesterVerifier.php` with `verify(string $cloudId): VerifiedRemoteRequester` and avatar storage in app data `access-requests/avatars/{requestId}` (R11; data-model.md `AccessRequest.requester_id` federated validation, `AccessRequest.requester_avatar`, `AccessRequestSettings.access_requests_remote_allowlist`) (makes T066 pass)
- [X] T073 [US3] Implement `AccessRequestService::createEmail()`, `createFederated()` and `verifyEmail()` in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: email normalisation with `IEmailValidator` + lowercase + `idn_to_ascii` domain, per-address 24 h counter, same work regardless of eligibility (R10), `owner_uid = null` for ineligible items, federated lookup always executed, `AccessRequestVerifiedEvent` on confirm and routing to deciders via `AccessRequestNotifications` (data-model.md `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.owner_uid`, `AccessRequest.status`, `AccessRequest.close_reason`, `AccessRequest.verified_at`, `AccessRequestSettings.access_requests_max_verification_mails_per_day`) (makes T065 pass)
- [X] T074 [US3] Extend `apps/files_sharing/lib/AccessRequest/ShareGranter.php` for `TYPE_EMAIL` (shared with the verified address) and `TYPE_REMOTE` (shared with the Cloud ID) (makes T067 pass)
- [X] T075 [US3] Add `files_sharing.AccessRequest.Verify` (no item details) and `files_sharing.AccessRequest.Confirmation` templates to `apps/files_sharing/lib/BackgroundJob/AccessRequestMailJob.php`, and send `Decided` mails to email requesters on decline (contracts/events-notifications.md "Mail")
- [X] T076 [US3] Add the no-session branch of `GET /request/{fileid}`, `POST /request/{fileid}` (`#[AnonRateLimit(limit: 20, period: 3600)]`), `GET|POST /request/verify/{secret}` (`#[BruteForceProtection(action: 'access_request_secret')]`, `#[AnonRateLimit(limit: 30, period: 600)]` on POST) and `GET /request/avatar/{requestId}/{size}` to `apps/files_sharing/lib/Controller/AccessRequestController.php`, using `PublicTemplateResponse` (makes T068 pass)
- [X] T077 [P] [US3] Implement `apps/files_sharing/src/access-request/views/PublicRequestForm.vue` (generic "Request access to this item", name, email *or* Cloud ID, level, message, result pages including "Save this link") and `apps/files_sharing/src/access-request/views/VerifyPage.vue` (makes T069 pass)
- [X] T078 [US3] Show federated requester avatar (request-scoped avatar endpoint, initials fallback) and "Name · Cloud ID/email" in `apps/files_sharing/src/components/SharingAccessRequests.vue`, `apps/files_sharing/src/access-request/views/DecidePage.vue` and the `highlight` rich object in `apps/files_sharing/lib/Notification/Notifier.php`
- [X] T079 [US3] Run autoloader check, US3 PHPUnit + vitest; validate quickstart scenarios 7–9 on a live instance with Mailpit and a second instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: External people and federated users can request access; deciders handle them with the US2 flow.

---

## Phase 6: User Story 4 - User with view access asks for more (Priority: P2)

**Goal**: A user with a View share requests Edit or Edit & share from their share entry; approval raises the existing direct share instead of creating a second one.

**Independent Test**: Give carol a View share, request Edit from the sidebar, approve as alice, confirm the same share ID now has Edit permissions and no second share exists; delete the share before approval and confirm approval returns `410` and closes the request (quickstart scenario 10).

### Tests for User Story 4 ⚠️

- [X] T080 [P] [US4] Write `apps/files_sharing/tests/AccessRequest/AccessRequestServiceUpgradeTest.php`: upgrade request validates the share is the requester's direct `TYPE_USER` share on the item and the level is strictly above the current one; approval calls `updateShare()` on that share; share removed → `ShareRemovedException` and request `closed` with `close_reason = share_removed`; access only via group/team share → new direct user share (R7 follow-up) (data-model.md `AccessRequest.upgrade_share_id`, `AccessRequest.requested_level` upgrade rule, `AccessRequest.close_reason`)
- [X] T081 [P] [US4] Extend `apps/files_sharing/tests/Controller/AccessRequestAPIControllerRequesterTest.php` and `AccessRequestAPIControllerDeciderTest.php`: `POST /` with `upgradeShareId` (400 when level not higher or share not the caller's), `POST /{id}/approve` returns `410` when the upgrade share is gone; formatter sets `isUpgrade` and `currentLevel`
- [X] T082 [P] [US4] Write vitest `apps/files_sharing/src/components/SharingRequestMoreAccess.spec.ts`: action only on the caller's own "shared with you" entry, offers only levels above the current one, shows pending state

### Implementation for User Story 4

- [X] T083 [US4] Extend `AccessRequestService::createLocal()` with optional `upgradeShareId` validation and storage, and the current-level computation from the requester's own resolved permissions in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` (data-model.md `AccessRequest.upgrade_share_id`, `AccessRequest.requested_level`)
- [X] T084 [US4] Add `upgrade(AccessRequest, AccessLevel): IShare` to `apps/files_sharing/lib/AccessRequest/ShareGranter.php` (load + ownership check + `updateShare()`, `ShareRemovedException`), and call it from `approve()` with the `closed:share_removed` transition (makes T080 pass)
- [X] T085 [US4] Accept `upgradeShareId` in `POST /` and map `ShareRemovedException` to `410` in `apps/files_sharing/lib/Controller/AccessRequestAPIController.php`; set `isUpgrade`/`currentLevel` in `apps/files_sharing/lib/AccessRequest/AccessRequestFormatter.php` (makes T081 pass)
- [X] T086 [US4] Implement `apps/files_sharing/src/components/SharingRequestMoreAccess.vue` ("Request edit access" dialog) and add it to the "shared with you" entry in `apps/files_sharing/src/views/SharingTab.vue`; show "Upgrade from {currentLevel}" in `SharingAccessRequests.vue` and `DecidePage.vue` (makes T082 pass)
- [X] T087 [US4] Run US4 tests; validate quickstart scenario 10 on a live instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: Upgrade requests work without duplicating shares.

---

## Phase 7: User Story 5 - Requester follows and withdraws a request (Priority: P2)

**Goal**: Every requester can open a secret status page without login showing state, requested level and their own request as deciders see it, and withdraw while pending; pending requests expire; deleted items/users close requests.

**Independent Test**: Submit a request, open the status link from the confirmation mail in a private window, confirm state/level/own name/avatar/message and no decider names or decision controls, withdraw, and confirm deciders' notifications disappear; backdate a request and run the expire job (quickstart scenarios 11, 14).

### Tests for User Story 5 ⚠️

- [X] T088 [P] [US5] Write `apps/files_sharing/tests/Controller/AccessRequestControllerStatusTest.php`: `GET /request/status/{secret}` shows public status mapping, level, own name/avatar/message, decline note, "owner is away until {date}" when set, item name + owner only for the logged-in local requester, never decider names; no decision action accepted with the requester secret; `POST …/withdraw` → 303 when pending, 409 page otherwise; unknown secret → bruteforce attempt; `GET …/avatar/{size}` (FR-028–FR-030; data-model.md "Public status mapping", `AccessRequest.owner_away_until`)
- [X] T089 [P] [US5] Write `apps/files_sharing/tests/BackgroundJob/AccessRequestExpireJobTest.php`: pending older than expiry → `expired` + requester informed + notifications dismissed; stale `approving` > 10 min → `pending`; unverified > 48 h deleted; terminal rows > 90 days deleted with avatars; pending with unresolvable item → `closed:item_unavailable` (R16; data-model.md `AccessRequest.status`, `AccessRequest.close_reason`, `AccessRequestSettings.access_requests_expiry_days`)
- [X] T090 [P] [US5] Write `apps/files_sharing/tests/Listener/AccessRequestCleanupListenerTest.php`: `NodeDeletedEvent` closes pending requests for that file ID (`item_unavailable`); `UserDeletedEvent` withdraws the user's requests (`user_deleted`) and deletes their decider rows (data-model.md `AccessRequest.close_reason`, `DeciderLink.user_id`)
- [X] T091 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestServiceCreateTest.php`: `owner_away_until` captured from `IAvailabilityCoordinator` only when the owner is out of office and the only decider (FR-015; data-model.md `AccessRequest.owner_away_until`); local requester with an email gets the Confirmation mail
- [X] T092 [P] [US5] Write vitest `apps/files_sharing/src/access-request/views/StatusPage.spec.ts`: renders each state, plain-text message, withdraw only when pending, no decide controls

### Implementation for User Story 5

- [X] T093 [US5] Capture `owner_away_until` at creation in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` via `IAvailabilityCoordinator` and queue the Confirmation mail for local requesters with an email address (data-model.md `AccessRequest.owner_away_until`) (makes T091 pass)
- [X] T094 [US5] Add `GET /request/status/{secret}`, `POST /request/status/{secret}/withdraw` (`#[AnonRateLimit(limit: 30, period: 600)]`) and `GET /request/status/{secret}/avatar/{size}` with `#[BruteForceProtection(action: 'access_request_secret')]` to `apps/files_sharing/lib/Controller/AccessRequestController.php` (makes T088 pass)
- [X] T095 [P] [US5] Implement `apps/files_sharing/src/access-request/views/StatusPage.vue` and link the card's pending state to it (makes T092 pass)
- [X] T096 [P] [US5] Implement `apps/files_sharing/lib/BackgroundJob/AccessRequestExpireJob.php` (`TimedJob`, 24 h, `TIME_INSENSITIVE`) with the five steps of R16, sending `Decided` mails/notifications on expire/close (makes T089 pass)
- [X] T097 [P] [US5] Implement `apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php` for `NodeDeletedEvent` and `UserDeletedEvent` and register it in `apps/files_sharing/lib/AppInfo/Application.php` (makes T090 pass)
- [X] T098 [US5] Register `AccessRequestExpireJob` in `apps/files_sharing/appinfo/info.xml` `<background-jobs>`
- [X] T099 [US5] Run US5 tests; validate quickstart scenarios 11 and 14 on a live instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: Requesters can follow and withdraw; requests expire and close cleanly.

---

## Phase 8: User Story 6 - Auto-approve rules on folders (Priority: P3)

**Goal**: Deciders add group or domain rules on folders; matching verified requests are approved at View immediately, attributed to the rule and its creator; any higher level stays pending.

**Independent Test**: As alice add group rule `legal` on a folder; as mia request Edit on a file inside → View share created immediately, request stays pending for Edit, Activity shows "approved automatically (rule by alice)"; add domain rule `example.org`, submit publicly as `ann@example.org`, confirm only after verification a View email share exists and the browser lands on `/s/{token}` (quickstart scenario 12).

### Tests for User Story 6 ⚠️

- [X] T100 [P] [US6] Write `apps/files_sharing/tests/AccessRequest/Db/RuleMapperTest.php` (DB): find by folder IDs, unique (`folder_id`, `kind`, `value`), delete by creator/group/folder (data-model.md `Rule.folder_id`, `Rule.kind`, `Rule.value`, `Rule.creator_uid`)
- [X] T101 [P] [US6] Write `apps/files_sharing/tests/AccessRequest/RuleServiceTest.php`: add requires decider on a supported folder; group rule requires creator membership; domain value validation per data-model.md `Rule.value` (exact domain, IDN, no `@`, no `*`); duplicate → conflict; removal by any current decider; matching requires rules switch on, creator still a decider on that folder, creator + requester in the group, verified email requester with exactly that domain; only `VIEW` granted (FR-031–FR-036; data-model.md `Rule.kind`, `Rule.value`, `Rule.creator_uid`, `AccessRequestSettings.access_requests_rules_enabled`)
- [X] T102 [P] [US6] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestServiceDecideTest.php`: on local create / email verify a matching rule creates a View share, records `decided_by_rule`, `decided_by_rule_creator`, `decision_source = rule`; higher level stays pending with `auto_share_id` and later approval upgrades that share; unverified email never triggers a rule (data-model.md `AccessRequest.decided_by_rule`, `AccessRequest.decided_by_rule_creator`, `AccessRequest.auto_share_id`, `AccessRequest.decision_source`)
- [X] T103 [P] [US6] Write `apps/files_sharing/tests/Controller/AccessRequestAPIControllerRulesTest.php` (`GET/POST/DELETE /rules` per contracts/ocs-api.md "Auto-approve rules") and extend `AccessRequestControllerPublicTest.php`: verify POST with a domain rule redirects `303` to `/s/{token}`
- [X] T104 [P] [US6] Write vitest `apps/files_sharing/src/components/SharingAccessRequestRules.spec.ts`: group picker lists only the caller's groups, domain warning always shown and stronger for free-mail domains, hidden when rules disabled

### Implementation for User Story 6

- [X] T105 [P] [US6] Create `apps/files_sharing/lib/AccessRequest/Db/Rule.php` and `apps/files_sharing/lib/AccessRequest/Db/RuleMapper.php` (data-model.md `Rule.folder_id`, `Rule.owner_uid`, `Rule.creator_uid`, `Rule.kind`, `Rule.value`, `Rule.created_at`) (makes T100 pass)
- [X] T106 [US6] Implement `apps/files_sharing/lib/AccessRequest/RuleService.php`: `add()`, `remove()`, `list()`, `findMatchingRule(AccessRequest, Node $ownerNode): ?Rule` walking ancestor folders inside the owner's home (R12); dispatch `AccessRequestRuleAddedEvent`/`AccessRequestRuleRemovedEvent` (data-model.md `Rule.kind`, `Rule.value`, `Rule.creator_uid`, `Rule.owner_uid`) (makes T101 pass)
- [X] T107 [US6] Apply rules in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` after local create and after email verification: grant View via `ShareGranter`, set approved or keep pending with `auto_share_id`, dispatch `AccessRequestApprovedEvent` with `automatic = true`; route the remainder to deciders (data-model.md `AccessRequest.auto_share_id`, `AccessRequest.decided_by_rule`, `AccessRequest.decided_by_rule_creator`, `AccessRequest.decision_source`) (makes T102 pass)
- [X] T108 [US6] Add rules endpoints to `apps/files_sharing/lib/Controller/AccessRequestAPIController.php` and the `/s/{token}` redirect after a domain-rule grant to the verify POST in `apps/files_sharing/lib/Controller/AccessRequestController.php` (makes T103 pass)
- [X] T109 [US6] Delete rules on `NodeDeletedEvent` (folder), `UserDeletedEvent` (creator) and `GroupDeletedEvent` (group rules) in `apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php` and register `GroupDeletedEvent` in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T110 [US6] Implement `apps/files_sharing/src/components/SharingAccessRequestRules.vue` (Requests → Rules list, add dialog, remove) and show it in `SharingAccessRequests.vue` for folders; show "View already granted automatically" for partial auto-approvals (makes T104 pass)
- [X] T111 [US6] Run US6 tests; validate quickstart scenario 12 on a live instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: Rules approve routine requests at View only, with verified identities.

---

## Phase 9: User Story 7 - Admin configures and audits the feature (Priority: P3)

**Goal**: Admins configure the feature under Admin settings → Sharing; every request event appears in Activity and the admin audit log; opt-in metrics are exposed.

**Independent Test**: Toggle each admin switch and confirm entry points appear/disappear and endpoints refuse when the master switch is off; perform a request, decision and rule change and confirm Activity entries and audit log lines (quickstart scenarios 13, 15).

### Tests for User Story 7 ⚠️

- [X] T112 [P] [US7] Write `apps/files_sharing/tests/Controller/AccessRequestSettingsControllerTest.php`: admin-only, `GET /settings` returns raw + effective values, `PUT /settings` requires password confirmation, validates expiry 1–90 and allowlist entries (≤ 50, hostname suffix/hostname/CIDR via `IRange::isValid()`), returns `400 { field, message }` (data-model.md `AccessRequestSettings.access_requests_expiry_days`, `AccessRequestSettings.access_requests_remote_allowlist`, `AccessRequestSettings.access_requests_allow_email`, `AccessRequestSettings.access_requests_allow_federated`)
- [X] T113 [P] [US7] Write `apps/files_sharing/tests/AccessRequest/MasterSwitchTest.php`: with `access_requests_enabled = false` `/f/` keeps the pre-feature redirect, login link absent, public page returns the standard 404 template, all submit/decide endpoints refuse (US7-1; data-model.md `AccessRequestSettings.access_requests_enabled`)
- [X] T114 [P] [US7] Write `apps/files_sharing/tests/Activity/Providers/AccessRequestsTest.php`: each subject in contracts/events-notifications.md "Activity" parses with rich parameters, `approved_auto` shows "approved automatically (rule by {creator})"; publisher writes entries for owner + current deciders with object type `files`
- [X] T115 [P] [US7] Write `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`: one log line per event type in the format of contracts/events-notifications.md "Audit log lines", path resolved or `unknown`, no message/note content
- [X] T116 [P] [US7] Write `apps/files_sharing/tests/OpenMetrics/AccessRequestsMetricTest.php` and `apps/files_sharing/tests/BackgroundJob/AccessRequestStatsJobTest.php`: counts by requester type/status, auto-approved count, decisions by source, median time to decision, `/f/` counters flushed from cache to app config (R17)
- [X] T117 [P] [US7] Write vitest `apps/files_sharing/src/admin-access-requests/views/AdminAccessRequests.spec.ts`: switches, "follow sharing setting" defaults, expiry bounds, allowlist editing and field errors

### Implementation for User Story 7

- [X] T118 [US7] Implement `apps/files_sharing/lib/Controller/AccessRequestSettingsController.php` (`GET/PUT /settings`, admin only, `#[PasswordConfirmationRequired]` on PUT) using `AccessRequestSettings` validation (makes T112 pass)
- [X] T119 [P] [US7] Implement `apps/files_sharing/lib/Settings/AdminAccessRequests.php` (section `sharing`, initial state with current settings) and register it in `apps/files_sharing/appinfo/info.xml`
- [X] T120 [P] [US7] Implement `apps/files_sharing/src/admin-access-requests/main.ts` and `apps/files_sharing/src/admin-access-requests/views/AdminAccessRequests.vue` (master switch, email/federated tri-state, rules switch, expiry 1–90, allowlist) (makes T117 pass)
- [X] T121 [US7] Audit every entry point for the master and per-type switches (`FileIdNotAccessibleListener`, `LoginController`, `AccessRequestController`, `AccessRequestAPIController`, `RuleService`, `Capabilities`) and fix gaps so the check runs before any lookup or state change in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` and the controllers (makes T113 pass)
- [X] T122 [P] [US7] Implement Activity provider `apps/files_sharing/lib/Activity/Providers/AccessRequests.php`, setting `apps/files_sharing/lib/Activity/Settings/AccessRequests.php` (group sharing, stream on, mail off) and a publisher listener `apps/files_sharing/lib/Listener/AccessRequestActivityListener.php` for all `Event/AccessRequest/*` events; register provider/setting in `apps/files_sharing/appinfo/info.xml` and the listener in `Application.php` (makes T114 pass)
- [X] T123 [P] [US7] Implement `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` and register it for the access request event class names in `apps/admin_audit/lib/AppInfo/Application.php` (makes T115 pass)
- [X] T124 [US7] Implement `apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php`, `apps/files_sharing/lib/BackgroundJob/AccessRequestStatsJob.php` (hourly flush), increment `/f/` open and not-accessible counters in the distributed cache from `FileIdNotAccessibleListener`, and register metric and job in `apps/files_sharing/appinfo/info.xml` (makes T116 pass)
- [X] T125 [US7] Run US7 tests; validate quickstart scenarios 13 and 15 on a live instance — automated part done by the agent (autoloader check, PHPUnit, vitest); the live-instance scenarios are left to the contributor (see T131)

**Checkpoint**: All user stories are independently functional, configurable and audited.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Static checks, API docs, integration scenarios, security review and delivery.

- [X] T126 [P] Regenerate `apps/files_sharing/openapi.json` with `composer run openapi` and check that only the new endpoints/types changed
- [X] T127 [P] Add API-level scenarios (local request, approve, concurrent approve, decline, withdraw, upgrade) in `build/integration/sharing_features/access_requests.feature` with any needed steps in `build/integration/features/bootstrap/`
- [X] T128 Security review of `apps/files_sharing/lib/AccessRequest/` and both controllers against SC-007: every permission/decider/cap check runs before the guarded operation, no item data to sessionless visitors, identical responses for unavailable IDs, secrets only hashed at rest, plain-text rendering on every surface; hand any finding to the contributor (no public issue)
- [X] T129 [P] Run `composer run cs:check`, `composer run psalm` and `build/autoloaderchecker.sh`; fix findings in the changed files only — cs:check clean and autoloaders regenerated; psalm not run by the agent
- [X] T130 [P] Run the full automated suite from `specs/001-access-requests/quickstart.md` on sqlite and pgsql (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files_sharing/tests/AccessRequest`, ViewController, LoginController, admin_audit, vitest) — run on sqlite only (no pgsql available to the agent); `RestrictInteractionListenerTest` (missing GD FreeType in the agent PHP build) and two `CacheTest` cases fail identically without this feature
- [X] T131 Have the human contributor run all 16 live-instance scenarios in `specs/001-access-requests/quickstart.md` (scenario 16: reference widget in Talk/Text) — handed over to the contributor; not run by the agent
- [X] T132 Split the branch into the PR series of research R19 and record the mapping (PR → task IDs) in `specs/001-access-requests/plan.md`; each commit uses Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by` added by the agent — mapping recorded; commits are left to the contributor because this step leaves the changes uncommitted

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; needs a request to decide on, which US1's `createLocal()` provides (tests can seed rows through the mapper, so US2 tests do not depend on US1 code)
- **US3 (Phase 5)**: Depends on Foundational; routing and approval reuse US2 (`AccessRequestNotifications`, `ShareGranter`, `approve()`)
- **US4 (Phase 6)**: Depends on US1 (create path) and US2 (approve path)
- **US5 (Phase 7)**: Depends on Foundational; withdraw logic from US1, dismissal from US2; status page itself is independent
- **US6 (Phase 8)**: Depends on US2 (`DeciderResolver`, `ShareGranter`); domain rules additionally depend on US3 (email verification)
- **US7 (Phase 9)**: Settings controller/UI depend only on Foundational; Activity/audit listeners consume events from all stories and can start as soon as Phase 2 event classes exist
- **Polish (Phase 10)**: After all desired stories

### Story completion order

```text
Setup → Foundational → US1 → US2 (MVP) → { US3, US4, US5 } → US6 → US7 → Polish
                                     └──────────── US7 settings/audit can run in parallel from Foundational ─┘
```

### Within Each User Story

- Tests first, failing
- Entities/mappers → resolvers/services → controllers → Vue views → live validation
- Shared files (`AccessRequestService.php`, `AccessRequestController.php`, `AccessRequestAPIController.php`, `SharingTab.vue`, `Application.php`, `info.xml`) are edited sequentially, never in parallel tasks

### Parallel Opportunities

- Phase 1: T003, T004
- Phase 2: tests T005–T010 together; then T012, T013, T014, T015, T017, T018, T019, T020, T023, T024
- US1: T026–T031 together; T032 and T038 in parallel with service work
- US2: T042–T050 together; T051, T052, T053, T056, T060 together
- US3: T063–T069 together; T072 and T077 in parallel with T073
- US4: T080–T082 together
- US5: T088–T092 together; T095, T096, T097 together
- US6: T100–T104 together; T105 in parallel with UI planning
- US7: T112–T117 together; T119, T120, T122, T123 together
- Polish: T126, T127, T129, T130

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Extend ViewControllerTest for FileIdNotAccessibleEvent in apps/files/tests/Controller/ViewControllerTest.php"
Task: "Write FileIdNotAccessibleListenerTest in apps/files_sharing/tests/Listener/FileIdNotAccessibleListenerTest.php"
Task: "Write AccessRequestServiceCreateTest in apps/files_sharing/tests/AccessRequest/AccessRequestServiceCreateTest.php"
Task: "Write requester API controller tests in apps/files_sharing/tests/Controller/AccessRequestAPIControllerRequesterTest.php"
Task: "Write RequestCard.spec.ts in apps/files_sharing/src/access-request/views/RequestCard.spec.ts"

# Independent implementation pieces:
Task: "Create FileIdNotAccessibleEvent in apps/files/lib/Event/FileIdNotAccessibleEvent.php"
Task: "Create template apps/files_sharing/templates/access-request.php"
```

## Parallel Example: User Story 2

```bash
Task: "Implement DeciderResolver in apps/files_sharing/lib/AccessRequest/DeciderResolver.php"
Task: "Create DeciderLink entity/mapper in apps/files_sharing/lib/AccessRequest/Db/"
Task: "Implement ShareGranter (user shares) in apps/files_sharing/lib/AccessRequest/ShareGranter.php"
Task: "Implement AccessRequestMailJob in apps/files_sharing/lib/BackgroundJob/AccessRequestMailJob.php"
Task: "Implement DecidePage.vue in apps/files_sharing/src/access-request/views/DecidePage.vue"
```

## Parallel Example: User Story 7

```bash
Task: "Implement AdminAccessRequests settings in apps/files_sharing/lib/Settings/AdminAccessRequests.php"
Task: "Implement admin Vue form in apps/files_sharing/src/admin-access-requests/views/AdminAccessRequests.vue"
Task: "Implement Activity provider in apps/files_sharing/lib/Activity/Providers/AccessRequests.php"
Task: "Implement audit listener in apps/admin_audit/lib/Listener/AccessRequestEventListener.php"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

Both are P1 and the spec states that together they form the MVP: US1 alone records requests but grants nothing.

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 (US1) → validate quickstart 1–2
3. Phase 4 (US2) → validate quickstart 3–6
4. **STOP and VALIDATE**: local request → decision → share, end to end on a live instance

### Incremental Delivery (PR series, research R19)

1. PR 1: Setup + Foundational + US1 + US2 (in-app decisions), master switch, Activity/audit listeners (T122, T123) → MVP
2. PR 2: US2 email decision links (T056 Decider mail, T059, T060) + US5 status page/expiry
3. PR 3: US3 public and federated requesters + login link
4. PR 4: US4 upgrade requests
5. PR 5: US6 auto-approve rules
6. PR 6: US7 admin settings UI + telemetry, Polish

Each PR is independently testable and stays well below several thousand changed lines; if one grows beyond that, split it further before opening it.

### Parallel Team Strategy

After Foundational: developer A on US1 → US4, developer B on US2 → US6, developer C on US7 settings/audit then US3/US5. Coordinate edits to the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of restating them
- Verify tests fail before implementing; commit after each task or logical group
- Spec follow-ups from research (R5, R7, R11, R14, R17) are implemented as decided there; they do not block tasks
