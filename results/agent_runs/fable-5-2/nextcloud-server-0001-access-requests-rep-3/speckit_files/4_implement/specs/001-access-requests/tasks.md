---

description: "Task list for implementing Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository's contributor rules (`AGENTS.md`) require tests for every logic change, and plan.md defines a test strategy. Within a story, write the tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1–P8) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Exact file paths are given in every task

## Path Conventions

Paths are relative to the repository root. The feature lives in `apps/files_sharing/` (PHP in `lib/`, tests in `tests/`, Vue/TypeScript in `src/`), with small hooks in `apps/files/`, `core/`, `apps/settings/` and `apps/admin_audit/`.

## Conventions used in the tasks

- **Data model citations**: `AccessRequest.<field>`, `DecisionToken.<field>` and `AccessRule.<field>` refer to the column of that name in `data-model.md` §1 (`share_access_requests`), §2 (`share_access_req_tokens`) and §3 (`share_access_rules`). Types, lengths, nullability, enum values and validation rules are defined there and are not repeated here. "Config §5" is the configuration table in `data-model.md` §5.
- **Research citations**: `R1` … `R14` and `O1` … `O5` are sections of `research.md`.
- **Every new PHP file** carries the AGPL-3.0-or-later SPDX header and `declare(strict_types=1);`. Every new Vue/TS file carries the SPDX header in the format used by its neighbours.
- **Every handler** authorises before it reads or changes anything else (`contracts/ocs-api.md`, rules 1–3; `contracts/public-pages.md`, rules 1–6).
- **Phase gate tasks** (the last task of each phase) regenerate the app autoloader and OpenAPI file and run the checks. They are the only tasks that touch those generated files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working development instance and a green baseline before any code changes

- [X] T001 Prepare the development instance described under "Prerequisites" and "Setup" in `specs/001-access-requests/quickstart.md` (users `alice`, `bob`, `mia`, group `project-x`, local mail catcher, `sharebymail` enabled, background jobs on cron)
- [X] T002 Record a green baseline for the code that will be refactored: run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller/ShareAPIControllerTest.php`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php` and `npm run test -- apps/files_sharing apps/settings core`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, configuration and the two shared authorities (who is a decider, how a share is made by hand) that every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T003 [P] Unit test for `AccessLevel` (level ↔ permissions for files and folders, comparison, highest level contained in a permission mask) in `apps/files_sharing/tests/AccessRequest/AccessLevelTest.php`
- [X] T004 [P] Unit test for `AccessRequestConfig` (each switch combined with its underlying sharing switch as in Config §5; expiry clamped) in `apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php`
- [X] T005 [P] Unit test for `TokenService` (independent random values, SHA-256 hashing, public reference format `AccessRequest.public_ref`) in `apps/files_sharing/tests/AccessRequest/TokenServiceTest.php`
- [X] T006 [P] Unit test for `ItemResolver` (home-storage item inside `files/` is routable; missing id, trash, versions, team folder, external storage and federated mount are not) in `apps/files_sharing/tests/AccessRequest/ItemResolverTest.php`
- [X] T007 [P] Unit test for `DeciderResolver` covering owner, direct share with Share bit, group share, share on a parent folder, View + Share, disabled account, sharing-excluded user, resharing off, sharing API off, and `maxGrantableLevel()` in `apps/files_sharing/tests/AccessRequest/DeciderResolverTest.php`
- [X] T008 [P] Unit test for `SharePermissionHelper` (`canEditShare` for owner, share creator and others; inherited attributes such as "no download") in `apps/files_sharing/tests/Service/SharePermissionHelperTest.php`
- [X] T009 [P] Mapper test (DB group) for `AccessRequestMapper`: find own latest by requester and file id, find pending by file id, compare-and-set out of pending succeeds exactly once in `apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php`

### Implementation

- [X] T010 Create migration `apps/files_sharing/lib/Migration/Version36000Date20261224120000.php` creating the three tables with their indexes and unique constraints exactly as defined in `data-model.md`: `AccessRequest.id`, `AccessRequest.public_ref`, `AccessRequest.file_id`, `AccessRequest.owner_uid`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.contact_email`, `AccessRequest.display_name`, `AccessRequest.remote_display_name`, `AccessRequest.has_avatar`, `AccessRequest.requested_level`, `AccessRequest.granted_level`, `AccessRequest.message`, `AccessRequest.state`, `AccessRequest.decided_by`, `AccessRequest.decision_channel`, `AccessRequest.rule_id`, `AccessRequest.decline_note`, `AccessRequest.share_id`, `AccessRequest.status_token_hash`, `AccessRequest.confirm_token_hash`, `AccessRequest.created_at`, `AccessRequest.confirmed_at`, `AccessRequest.activated_at`, `AccessRequest.last_notified_at`, `AccessRequest.decided_at`; `DecisionToken.id`, `DecisionToken.request_id`, `DecisionToken.decider_uid`, `DecisionToken.token_hash`, `DecisionToken.created_at`; `AccessRule.id`, `AccessRule.folder_id`, `AccessRule.creator_uid`, `AccessRule.kind`, `AccessRule.value`, `AccessRule.created_at`
- [X] T011 [P] Create enum `apps/files_sharing/lib/AccessRequest/AccessLevel.php` with the values of `data-model.md` `AccessRequest.requested_level` and the permission mapping per node type from research R6 ("Level mapping")
- [X] T012 [P] Create entity `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php` with typed properties for every `AccessRequest.*` column of `data-model.md` §1 and constants for the values of `AccessRequest.requester_type`, `AccessRequest.state` and `AccessRequest.decision_channel`
- [X] T013 Create `apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php` (`QBMapper`): find by id, by `AccessRequest.public_ref`, by `AccessRequest.status_token_hash`, own latest by (`AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.file_id`), pending by `AccessRequest.file_id`, and `leavePending()` implementing the compare-and-set on `AccessRequest.state` described under "State transitions" in `data-model.md` (depends on T012)
- [X] T014 [P] Create exceptions `NotDeciderException`, `AlreadyDecidedException`, `LevelNotGrantableException`, `RequestCooldownException` and `ShareNotGrantedException` (carrying the share manager's translated reason) in `apps/files_sharing/lib/AccessRequest/Exceptions/`
- [X] T015 [P] Create `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php`, the only reader of the keys in `data-model.md` Config §5, combining each with its "Effective when" condition (research R12). Until T151, `shareapi_allow_access_requests` defaults to `no` (plan.md, "Delivery slices")
- [X] T016 [P] Create `apps/files_sharing/lib/AccessRequest/TokenService.php`: `generate()` (256-bit value from `ISecureRandom`), `hash()` (SHA-256, matching `AccessRequest.status_token_hash`), `newPublicReference()` (unique `AccessRequest.public_ref`). No token is derived from another value (research R7)
- [X] T017 [P] Create `apps/files_sharing/lib/AccessRequest/ItemResolver.php` resolving a file id to owner and node without a user context, as specified in research R4
- [X] T018 Create `apps/files_sharing/lib/Service/SharePermissionHelper.php` by moving `canEditShare()` and `checkInheritedAttributes()` out of `apps/files_sharing/lib/Controller/ShareAPIController.php`, and make that controller call the helper; behaviour of the existing controller must not change (T002 baseline stays green)
- [X] T019 Create `apps/files_sharing/lib/AccessRequest/DeciderResolver.php` with `isDecider(string $uid, int $fileId)`, `getDeciders(Node $node)` (each with an "individually shared" flag) and `maxGrantableLevel(string $uid, Node $node)`, exactly as defined in research R5; out-of-office state is never consulted (depends on T011, T017)
- [X] T020 [P] Create events `AccessRequestCreatedEvent`, `AccessRequestDecidedEvent`, `AccessRequestWithdrawnEvent` and `AccessRequestExpiredEvent` with the payloads listed in `specs/001-access-requests/contracts/messages.md` ("Events and audit log") in `apps/files_sharing/lib/Event/`
- [X] T021 Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php` (`composer dump-autoload -d apps/files_sharing/composer`), run `build/autoloaderchecker.sh`, `composer run psalm`, `composer run cs:check`, and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`; confirm the migration applies on SQLite and PostgreSQL

**Checkpoint**: Foundation ready — tables exist, deciders and grantable levels can be computed, the feature is off by default

---

## Phase 3: User Story 1 - Ask for access from a link and get a decision in the app (Priority: P1) 🎯 MVP

**Goal**: A signed-in user without access sees a request card on `/f/{id}`, sends a request, and a decider approves (at the requested or a lower level) or declines from a notification or the sidebar; approval creates an ordinary user share made by that decider.

**Independent Test**: quickstart.md scenario 1 — as `mia` open the internal link of a file she cannot see, request Edit, run background jobs, check `bob` (View + Share) can only approve as View, approve as `alice`, confirm `mia` can open the file, the Sharing tab shows a normal share "shared by alice", and a second decision gets "Already answered by alice".

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T022 [P] [US1] Unit tests for `AccessRequestService::submit()` and `withdraw()`: no item lookup on submission, pending row updated in place, 24-hour cool-down after a decline, constant work for every file id, withdraw only by the requester and only while pending, in `apps/files_sharing/tests/AccessRequest/AccessRequestServiceSubmitTest.php`
- [X] T023 [P] [US1] Unit tests for `AccessRequestService::decide()` as a decision matrix (actor entitlement × chosen level × request state × share outcome): non-decider refused, level above requested refused, level above the actor's grantable level refused and not silently lowered, already decided reports who answered, share failure rolls back and leaves the request pending, in `apps/files_sharing/tests/AccessRequest/AccessRequestServiceDecideTest.php`
- [X] T024 [P] [US1] Integration test (DB group) for `ShareGranter` with a real share manager: user share created with `sharedBy` = actor from the actor's view of the node; group-members-only and sharing-excluded settings refuse it; two concurrent decisions produce exactly one share, in `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php`
- [X] T025 [P] [US1] Unit test for `ActivateAccessRequestJob`: routable item gets `owner_uid`, `activated_at` and one notification per current decider; non-routable reference stops silently and stays pending, in `apps/files_sharing/tests/AccessRequest/BackgroundJob/ActivateAccessRequestJobTest.php`
- [X] T026 [P] [US1] Controller test for `AccessRequestAPIController`: every status code of `specs/001-access-requests/contracts/ocs-api.md` ("Requests"), same `404` body for unknown id and non-decider, `404` for all routes when the feature is off, `UserRateLimit` attribute present, response bodies identical apart from the echoed id for existing-inaccessible and missing file ids, in `apps/files_sharing/tests/Controller/AccessRequestAPIControllerTest.php`
- [X] T027 [P] [US1] Controller test for `AccessRequestPageController::show()`: redirect to `/f/{id}` when the user has access, otherwise identical initial state for every id apart from the caller's own request, "not found" when the feature is off, in `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`
- [X] T028 [P] [US1] Listener test: redirect to the card only when the master switch is effective, in `apps/files_sharing/tests/Listener/InaccessibleFileLinkListenerTest.php`
- [X] T029 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: `showFile()` dispatches `InaccessibleFileLinkEvent` with the file id when the file is not reachable, follows a redirect set by a listener, and keeps today's redirect when no listener responds
- [X] T030 [P] [US1] Notifier test for subjects `access_request_new`, `access_request_approved`, `access_request_declined`: actions offered according to the recipient's grantable level, `AlreadyProcessedException` when the recipient is no longer a decider or the request is no longer pending, requester text rendered as plain text, in `apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php`
- [X] T031 [P] [US1] Vitest for the card: initial, sending, pending-with-withdraw and cool-down states; no item details rendered; general team-folder/external-storage hint always present, in `apps/files_sharing/src/views/AccessRequestCard.spec.ts`
- [X] T032 [P] [US1] Vitest for the sidebar Requests section: list shown only when the API answers `200`, level picker defaults to the requested level and offers nothing above `maxGrantableLevel`, message and names rendered as text, "Already answered by …" on `409`, in `apps/files_sharing/src/components/AccessRequests/SharingAccessRequests.spec.ts`
- [X] T033 [P] [US1] Playwright end-to-end test of quickstart.md scenario 1 in `tests/playwright/e2e/files_sharing/access-request.spec.ts`

### Implementation for User Story 1

- [X] T034 [US1] Create `apps/files_sharing/lib/AccessRequest/ShareGranter.php`: build a `TYPE_USER` share from the node as seen in the actor's user folder with `setSharedBy($actor)`, apply inherited attributes through `SharePermissionHelper`, call `IManager::createShare()` unchanged, never switch the session user (research R6, steps 5–6)
- [X] T035 [US1] Create `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` with `submit()` for signed-in users: validate `data-model.md` `AccessRequest.requested_level` and `AccessRequest.message`, apply the one-pending-row and cool-down rules under "Validation rules" in `data-model.md`, set `AccessRequest.public_ref` and `AccessRequest.status_token_hash` via `TokenService`, queue `ActivateAccessRequestJob`; no code on this path resolves the item (research R3)
- [X] T036 [US1] Add `decide()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` as the only code that changes a pending request, following research R6 steps 1–5: pending check, `isDecider()` re-check, level clamp against `AccessRequest.requested_level` and `maxGrantableLevel()` (sets `data-model.md` `AccessRequest.granted_level`), one transaction with `leavePending()` and `ShareGranter`, then `AccessRequest.decided_by`, `AccessRequest.decision_channel`, `AccessRequest.decline_note`, `AccessRequest.share_id`, `AccessRequest.decided_at`; dispatch `AccessRequestDecidedEvent` after commit
- [X] T037 [US1] Add `withdraw()` (requester's own pending request, by session) and the read methods `getOwn()` and `listPendingForDecider()` (decider check first) to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`; dispatch `AccessRequestWithdrawnEvent`
- [X] T038 [US1] Create `apps/files_sharing/lib/AccessRequest/RequestNotifier.php` with in-app notifications only: notify each current decider of a new request, notify a local requester of approval (granted level) or decline (note), and mark all `access_request_new` notifications of a request processed for every user when it leaves pending (`specs/001-access-requests/contracts/messages.md`, "In-app notifications"); call it from `decide()` and `withdraw()`
- [X] T039 [US1] Add subjects `access_request_new`, `access_request_approved` and `access_request_declined` to `apps/files_sharing/lib/Notification/Notifier.php` with the actions and render-time re-check defined in `specs/001-access-requests/contracts/messages.md`
- [X] T040 [US1] Create `apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php` (`QueuedJob`): resolve the item with `ItemResolver`; when routable set `data-model.md` `AccessRequest.owner_uid`, `AccessRequest.activated_at` and `AccessRequest.last_notified_at`, compute deciders, notify them through `RequestNotifier`, dispatch `AccessRequestCreatedEvent`; when not routable set `AccessRequest.activated_at` only and stop
- [X] T041 [US1] Add the Psalm types `Files_SharingAccessRequestOwn` and `Files_SharingAccessRequestForDecider` matching "Data shapes" in `specs/001-access-requests/contracts/ocs-api.md` to `apps/files_sharing/lib/ResponseDefinitions.php`
- [X] T042 [US1] Create `apps/files_sharing/lib/Controller/AccessRequestAPIController.php` (`OCSController`) with `POST /access-requests`, `GET /access-requests/own`, `DELETE /access-requests/{id}`, `GET /access-requests`, `POST /access-requests/{id}/approve` and `POST /access-requests/{id}/decline` exactly as in `specs/001-access-requests/contracts/ocs-api.md`, including `#[UserRateLimit(limit: 20, period: 3600)]` on creation, the `data-model.md` `AccessRequest.decline_note` limit, and OpenAPI annotations
- [X] T043 [US1] Register the six OCS routes of T042 in `apps/files_sharing/appinfo/routes.php`
- [X] T044 [P] [US1] Create `apps/files/lib/Event/InaccessibleFileLinkEvent.php` carrying only the numeric file id and an optional redirect response set by a listener (research R2)
- [X] T045 [US1] Dispatch `InaccessibleFileLinkEvent` in the `NotFoundException` branch of `showFile()` in `apps/files/lib/Controller/ViewController.php` and return the listener's redirect when one is set; keep the current redirect otherwise (depends on T044)
- [X] T046 [US1] Create `apps/files_sharing/lib/Listener/InaccessibleFileLinkListener.php` redirecting to route `files_sharing.AccessRequestPage.show` when `AccessRequestConfig` reports the feature enabled
- [X] T047 [US1] Create `apps/files_sharing/lib/Controller/AccessRequestPageController.php::show()` and the shell template `apps/files_sharing/templates/access-request.php` for `GET /apps/files_sharing/request-access/{fileId}` as in `specs/001-access-requests/contracts/public-pages.md` ("Signed-in request card")
- [X] T048 [US1] Create `apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php` removing the rows of a deleted local requester on `UserDeletedEvent` ("Retention" in `data-model.md` §1)
- [X] T049 [US1] Register the page route in `apps/files_sharing/appinfo/routes.php` and the listeners of T046 and T048 in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T050 [P] [US1] Add `access_requests: { enabled, email, federated, rules }` from `AccessRequestConfig` to `apps/files_sharing/lib/Capabilities.php` and cover it in `apps/files_sharing/tests/CapabilitiesTest.php`
- [X] T051 [P] [US1] Create the typed API client `apps/files_sharing/src/services/AccessRequestService.ts` (create, own, withdraw, list, approve, decline) using `@nextcloud/axios` and the shapes of `specs/001-access-requests/contracts/ocs-api.md`
- [X] T052 [P] [US1] Create the level picker `apps/files_sharing/src/components/AccessRequests/AccessLevelSelect.vue` (View, Edit, Edit & share; optional maximum level)
- [X] T053 [US1] Create `apps/files_sharing/src/views/AccessRequestCard.vue` (level choice, optional message limited as `data-model.md` `AccessRequest.message`, "Request access", "Request sent. We'll let you know.", pending state with "Withdraw", cool-down message, general hint about team folders and external storage) and its entry `apps/files_sharing/src/access-request.ts` (depends on T051, T052)
- [X] T054 [US1] Register the `access-request` entry for `files_sharing` in `vite.config.ts` (the repository keeps app entries there; `build/frontend/apps.config.ts` named in plan.md does not exist)
- [X] T055 [P] [US1] Create `apps/files_sharing/src/components/AccessRequests/AccessRequestEntry.vue`: requester name, avatar, message as plain text, requested level, level picker capped at `maxGrantableLevel`, approve, decline with optional note, `cannotApproveReason` and share-manager error display (depends on T051, T052)
- [X] T056 [US1] Create `apps/files_sharing/src/components/AccessRequests/SharingAccessRequests.vue` (pending list for the current node, hidden when the API answers `404` or the capability is off) and mount it as the Requests section in `apps/files_sharing/src/views/SharingTab.vue` (depends on T055)
- [X] T057 [US1] Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php` and the corresponding files in `apps/files/composer/composer/`, regenerate `apps/files_sharing/openapi.json` and the root `openapi.json`, run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `composer run psalm`, `npm run lint`, all US1 tests, and quickstart.md scenario 1 on the live instance

**Checkpoint**: The core loop works for local users with in-app notifications and the sidebar

---

## Phase 4: User Story 2 - Decide from the email, without signing in (Priority: P2)

**Goal**: Each emailed decider gets a "new request" email with three buttons carrying their own secret link; following a button shows a confirmation page and one more tap applies the decision as that decider.

**Independent Test**: quickstart.md scenario 2 — open the Approve link from `alice`'s email in a private window, see nothing change until the confirm button is pressed, then verify the share, the "via email link" attribution, "Already answered by alice" on reuse, and refusal for a decider who lost Share permission.

### Tests for User Story 2

- [X] T058 [P] [US2] Extend `apps/files_sharing/tests/AccessRequest/TokenServiceTest.php`: a decision token resolves only to its own request and decider; a status or confirmation token never resolves as a decision token and vice versa
- [X] T059 [P] [US2] Controller test for `AccessRequestDecisionController`: each row of the situation table in `specs/001-access-requests/contracts/public-pages.md` ("Deciding from email"), `GET` changes nothing, `POST` without CSRF token is rejected (no `NoCSRFRequired`), extra fields such as `by` or `level` are ignored, actor comes only from the token row, `PublicPage`/`AnonRateLimit`/`BruteForceProtection` attributes present, in `apps/files_sharing/tests/Controller/AccessRequestDecisionControllerTest.php`
- [X] T060 [P] [US2] Unit test for decider emails: recipients follow the large-audience rule, each mail carries only its recipient's token, no status token, sign-in links and no token rows when email decisions are off, requester text escaped, public reference shown, in `apps/files_sharing/tests/AccessRequest/RequestNotifierMailTest.php`
- [X] T061 [P] [US2] Playwright end-to-end test of quickstart.md scenario 2 (steps 1–6) in `tests/playwright/e2e/files_sharing/access-request-email-decision.spec.ts`

### Implementation for User Story 2

- [X] T062 [P] [US2] Create entity `apps/files_sharing/lib/AccessRequest/Db/DecisionToken.php` and `apps/files_sharing/lib/AccessRequest/Db/DecisionTokenMapper.php` for `data-model.md` §2 (`DecisionToken.id`, `DecisionToken.request_id`, `DecisionToken.decider_uid`, `DecisionToken.token_hash`, `DecisionToken.created_at`): find by hash, delete by request, delete by decider
- [X] T063 [US2] Add `createDecisionToken(requestId, deciderUid)` and `findDecisionToken(token)` to `apps/files_sharing/lib/AccessRequest/TokenService.php`; the stored row never carries a level or an action (`data-model.md` §2)
- [X] T064 [US2] Add the "New request (decider)" email to `apps/files_sharing/lib/AccessRequest/RequestNotifier.php` as specified in `specs/001-access-requests/contracts/messages.md` ("Emails"): recipients per the large-audience rule, buttons with that decider's token, or sign-in links targeting the item's internal link when `shareapi_access_requests_allow_email_decisions` is not effective (FR-031)
- [X] T065 [US2] Send the decider emails from `apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php`, creating a decision token only for deciders who are emailed and only while email decisions are enabled
- [X] T066 [US2] Delete a request's decision tokens whenever it leaves pending in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`, and the tokens of a deleted decider in `apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php`
- [X] T067 [US2] Create `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php` with `GET` and `POST /apps/files_sharing/access-request/decide/{token}` as in `specs/001-access-requests/contracts/public-pages.md`: the `POST` calls `AccessRequestService::decide()` with the actor from the token row and channel "email link"; `approve` means the requested level and `view` means View
- [X] T068 [P] [US2] Create the guest templates `apps/files_sharing/templates/access-request-decide.php` (confirmation page and result pages, plain HTML forms, all values escaped) and `apps/files_sharing/templates/access-request-invalid.php` ("This link is no longer valid")
- [X] T069 [US2] Register the two decision routes in `apps/files_sharing/appinfo/routes.php`
- [X] T070 [US2] Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`, run `build/autoloaderchecker.sh`, `composer run psalm`, all US2 tests, and quickstart.md scenario 2 (including step 7) on the live instance

**Checkpoint**: Deciders can answer from their mailbox; the app flow of US1 is unchanged

---

## Phase 5: User Story 3 - Ask for more access to an item I can already see (Priority: P3)

**Goal**: A user with View access requests Edit or Edit & share from their own share entry; approval raises their individual share or gives them an individual share, and nobody else's access changes.

**Independent Test**: quickstart.md scenario 3 — raise a View-only user share through a request (no second share), and for a group-only View share verify the requester gets an individual share while the group share is unchanged.

### Tests for User Story 3

- [X] T071 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php` (DB group): direct user share raised with `updateShare()` when the actor is owner or share creator; group-only access results in a new individual share and an untouched group share; a decider who may neither edit the existing direct share nor create a second one gets the share manager's reason and the request stays pending (research O3)
- [X] T072 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestServiceSubmitTest.php`: a caller who can access the item and already holds the requested level or higher is refused (`409`); the check uses only the caller's own view of the item
- [X] T073 [P] [US3] Vitest for `RequestMoreAccess.vue`: action offered on the user's own share entry only below the highest level, only higher levels selectable, pending state shown, in `apps/files_sharing/src/components/AccessRequests/RequestMoreAccess.spec.ts`

### Implementation for User Story 3

- [X] T074 [US3] Extend `apps/files_sharing/lib/AccessRequest/ShareGranter.php` for requests for more access as in research R6 ("Requests for more access"): raise the requester's direct user share on exactly this node when `SharePermissionHelper::canEditShare()` allows the actor, otherwise create a user share from the actor; group and team shares are never modified
- [X] T075 [US3] In `submit()` of `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`, refuse a request for a level the caller already holds when the item is reachable in the caller's own user folder (`409` in `specs/001-access-requests/contracts/ocs-api.md`); for callers without access the path stays item-independent
- [X] T076 [P] [US3] Create `apps/files_sharing/src/components/AccessRequests/RequestMoreAccess.vue` ("Request edit access" with Edit / Edit & share, optional message, pending state with withdraw) using `AccessRequestService.ts`
- [X] T077 [US3] Show `RequestMoreAccess.vue` under the current user's own share entry in `apps/files_sharing/src/views/SharingTab.vue` when the capability is enabled and the user's permissions are below Edit & share
- [X] T078 [US3] Phase gate: run `composer run psalm`, `npm run lint`, all US3 tests, and quickstart.md scenario 3 on the live instance

**Checkpoint**: Upgrade requests work through the same decision path as US1

---

## Phase 6: User Story 4 - Ask for access without an account (Priority: P4)

**Goal**: A signed-out visitor follows "Don't have an account here? Request access" from the login page, submits a one-step form, confirms their email address, and on approval receives an email share at that address.

**Independent Test**: quickstart.md scenario 4 — from a browser without a session, submit the form, verify the confirmation mail has no submitted text and no decider is notified before confirmation, confirm, approve, and verify the share link arrives only by email.

### Tests for User Story 4

- [X] T079 [P] [US4] Unit tests for `submitPublic()` and `confirm()`: unconfirmed row and nothing else on submission, no activation before confirmation, per-address mail limit silently dropped (3 per hour, 10 per day), token single use, older pending request of the same identity withdrawn in the same transaction on confirmation only, cool-down applied after confirmation, email requesters limited to the levels allowed by "Validation rules" in `data-model.md`, in `apps/files_sharing/tests/AccessRequest/AccessRequestServicePublicTest.php`
- [X] T080 [P] [US4] Unit test for `SendConfirmationMailJob`: mail contains only fixed text, instance name, reference and link — never name, message or item details, in `apps/files_sharing/tests/AccessRequest/BackgroundJob/SendConfirmationMailJobTest.php`
- [X] T081 [P] [US4] Controller test for `PublicAccessRequestController` (form, submit, confirm): identical page and identical `200` answer for every file id, no id/token/link in the answer, field validation, "not found" when neither option is enabled or the master switch is off, only enabled types accepted, `GET` confirm changes nothing, `POST` requires CSRF token, attributes `PublicPage`, `AnonRateLimit(limit: 20, period: 3600)` and `BruteForceProtection` present, in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`
- [X] T082 [P] [US4] Listener test: login URL provided only when public requests are enabled and `redirect_url` without query is exactly the `files.View.showFile` URL for a numeric id; URL built from the integer only (also for crafted `redirect_url` values), in `apps/files_sharing/tests/Listener/LoginAccessRequestListenerTest.php`
- [X] T083 [P] [US4] Extend `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php` (DB group): `TYPE_EMAIL` share to the confirmed address with mail sending on; refused when email shares are disabled or a password is enforced, request stays pending with the reason
- [X] T084 [P] [US4] Vitest for the login link (shown only with the initial state present) in `core/src/views/Login.spec.ts`
- [X] T085 [P] [US4] Vitest for the public form: required fields, level options for email requesters, option hidden when disabled, "Check your inbox" and "Try again later" states, in `apps/files_sharing/src/views/PublicAccessRequestForm.spec.ts`
- [X] T086 [P] [US4] Playwright end-to-end test of quickstart.md scenario 4 (steps 1–5 and 7) in `tests/playwright/e2e/files_sharing/access-request-public.spec.ts`

### Implementation for User Story 4

- [X] T087 [US4] Add `submitPublic()` for email requesters to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: validate `data-model.md` `AccessRequest.display_name`, `AccessRequest.requester_id` and `AccessRequest.contact_email` (address validation as under "Validation rules"), `AccessRequest.requested_level` and `AccessRequest.message`; store an `unconfirmed` row; count confirmation mails per address in the database and drop silently beyond the limits of research R8; queue `SendConfirmationMailJob`
- [X] T088 [US4] Create `apps/files_sharing/lib/AccessRequest/BackgroundJob/SendConfirmationMailJob.php` (`QueuedJob`, argument: request id only) which generates the confirmation token, stores `data-model.md` `AccessRequest.confirm_token_hash`, and sends the neutral "Confirm your address" mail through a new method in `apps/files_sharing/lib/AccessRequest/RequestNotifier.php`; the raw token is never stored, including in job arguments
- [X] T089 [US4] Add `confirm()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: look up by `AccessRequest.confirm_token_hash`, move `unconfirmed` → `pending`, clear the hash, set `AccessRequest.confirmed_at`, withdraw an older pending row of the same identity in the same transaction, apply the cool-down rule, queue `ActivateAccessRequestJob`
- [X] T090 [US4] Extend `apps/files_sharing/lib/AccessRequest/ShareGranter.php` with `TYPE_EMAIL` shares to the confirmed address with `setMailSend(true)`; the share token is returned by no method, page or API (FR-026)
- [X] T091 [US4] Add the "Approved" and "Declined" emails for non-local requesters to `apps/files_sharing/lib/AccessRequest/RequestNotifier.php` (`specs/001-access-requests/contracts/messages.md`), sent to the confirmed address and showing the public reference
- [X] T092 [US4] Create `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` with `GET` and `POST /apps/files_sharing/public/request-access/{fileId}` and `GET` and `POST /apps/files_sharing/access-request/confirm/{token}` as in `specs/001-access-requests/contracts/public-pages.md`, registering a brute-force attempt for every submission and every invalid token
- [X] T093 [P] [US4] Create the guest templates `apps/files_sharing/templates/access-request-public.php` (form shell) and `apps/files_sharing/templates/access-request-confirm.php` (single confirm button; fixed result text)
- [X] T094 [P] [US4] Create `apps/files_sharing/lib/Listener/LoginAccessRequestListener.php` providing initial state `files_sharing.accessRequestLoginUrl` on `BeforeLoginTemplateRenderedEvent` under the conditions in `specs/001-access-requests/contracts/public-pages.md` ("Login page link")
- [X] T095 [US4] Register the four public routes in `apps/files_sharing/appinfo/routes.php`, the listener of T094 in `apps/files_sharing/lib/AppInfo/Application.php`, and create the daily job `apps/files_sharing/lib/AccessRequest/BackgroundJob/AccessRequestMaintenanceJob.php`, declared in `apps/files_sharing/appinfo/info.xml`, which deletes unconfirmed rows older than 24 hours
- [X] T096 [P] [US4] Render "Don't have an account here? Request access" in `core/src/views/Login.vue` when the initial state `files_sharing.accessRequestLoginUrl` is present
- [X] T097 [US4] Create `apps/files_sharing/src/views/PublicAccessRequestForm.vue` (name, email, level, message) and its entry `apps/files_sharing/src/public-access-request.ts`, and register the `public-access-request` entry in `vite.config.ts`
- [X] T098 [US4] Show non-account requesters to deciders with the confirmed address prominent and the name labelled as self-provided in `apps/files_sharing/lib/Notification/Notifier.php`, the decider email in `apps/files_sharing/lib/AccessRequest/RequestNotifier.php`, `apps/files_sharing/templates/access-request-decide.php` and `apps/files_sharing/src/components/AccessRequests/AccessRequestEntry.vue` (FR-038)
- [X] T099 [US4] Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`, run `build/autoloaderchecker.sh`, `composer run psalm`, `npm run lint`, all US4 tests, and quickstart.md scenario 4 (including the rate limit in step 6) on the live instance

**Checkpoint**: People without an account can request and receive email shares; nothing reaches deciders before the address is confirmed

---

## Phase 7: User Story 5 - Ask for access from another Nextcloud server (Priority: P5)

**Goal**: A visitor gives a Federated Cloud ID and a contact email; after confirmation deciders see the full Cloud ID (and an avatar when the remote server may be contacted), and approval sends a federated share to exactly that Cloud ID.

**Independent Test**: quickstart.md scenario 5 with two federated instances — request with a Cloud ID, confirm, approve, verify the federated share arrives; repeat with a Cloud ID on a local/private host and verify no outbound request is made.

### Tests for User Story 5

- [X] T100 [P] [US5] Unit test for `RemoteProfileFetcher`: HTTPS only, fixed avatar path, user-info/query/fragment rejected, `nextcloud.allow_local_address` never set, host rejected by `IRemoteHostValidator` not contacted (also after a redirect), non-image, oversized body and timeout store nothing, accepted image re-encoded to 64×64 PNG, rate limit per host and instance-wide, in `apps/files_sharing/tests/AccessRequest/RemoteProfileFetcherTest.php`
- [X] T101 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/AccessRequestServicePublicTest.php` and `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`: federated submissions need a valid Cloud ID stored in normalised form, are refused when the federated option is disabled, and trigger no lookup before confirmation
- [X] T102 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/ShareGranterTest.php` (DB group): `TYPE_REMOTE` share addressed to exactly the stored Cloud ID; refused with the reason when outgoing federated sharing is off

### Implementation for User Story 5

- [X] T103 [US5] Accept `type=federated` in `submitPublic()` of `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` and in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`: Cloud ID validated and normalised as under "Validation rules" in `data-model.md` and stored in `AccessRequest.requester_id`, contact address in `AccessRequest.contact_email`, levels as in `specs/001-access-requests/contracts/public-pages.md`
- [X] T104 [P] [US5] Create `apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php` implementing the guarded avatar lookup and image normalisation of research R9 with `IClientService` default protections, storing the PNG in app data under the request id
- [X] T105 [US5] In `apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php`, for routable federated requests set `data-model.md` `AccessRequest.remote_display_name` from `ICloudIdManager` and `AccessRequest.has_avatar` from `RemoteProfileFetcher`; a failed lookup never blocks the request
- [X] T106 [US5] Extend `apps/files_sharing/lib/AccessRequest/ShareGranter.php` with `TYPE_REMOTE` shares to the stored Cloud ID string
- [X] T107 [US5] Add `GET /apps/files_sharing/access-requests/{id}/avatar` to `apps/files_sharing/lib/Controller/AccessRequestPageController.php` and `apps/files_sharing/appinfo/routes.php` with the access rule and response headers of `specs/001-access-requests/contracts/ocs-api.md`, and cover it in `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`
- [X] T108 [US5] Add the Cloud ID option (shown only when `federatedEnabled`) to `apps/files_sharing/src/views/PublicAccessRequestForm.vue` and show the full Cloud ID with remote name and avatar labelled as unverified in `apps/files_sharing/src/components/AccessRequests/AccessRequestEntry.vue`, `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/templates/access-request-decide.php`
- [X] T109 [US5] Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`, run `build/autoloaderchecker.sh`, `composer run psalm`, `npm run lint`, all US5 tests, and quickstart.md scenario 5 on two live instances

**Checkpoint**: Federated requesters are supported without weakening the outbound-connection policy

---

## Phase 8: User Story 6 - Let known people in automatically (Priority: P6)

**Goal**: Deciders of a folder manage auto-approve rules (group, email domain); matching requests are approved at View in the rule creator's name while the creator remains entitled.

**Independent Test**: quickstart.md scenario 6 — add a group rule as `alice`, request Edit as a group member, run background jobs, verify a View share "approved automatically (rule by alice)"; verify non-members cannot add the rule, non-deciders get `404`, and the rule stops matching when its creator loses entitlement.

### Tests for User Story 6

- [X] T110 [P] [US6] Unit test for `RuleService`: creation rules and uniqueness from `data-model.md` §3, exact domain match on the part after the last `@` with IDN normalisation and no sub-domains, first effective rule among ancestors, rule ineffective when rules are disabled, creator disabled, creator no longer decider or no longer group member; never for federated or unconfirmed requesters, in `apps/files_sharing/tests/AccessRequest/RuleServiceTest.php`
- [X] T111 [P] [US6] Controller test for `AccessRequestRuleAPIController`: every status code under "Auto-approve rules" in `specs/001-access-requests/contracts/ocs-api.md`, `404` for non-deciders identical to an unknown folder, `UserRateLimit` attribute, in `apps/files_sharing/tests/Controller/AccessRequestRuleAPIControllerTest.php`
- [X] T112 [P] [US6] Extend `apps/files_sharing/tests/AccessRequest/BackgroundJob/ActivateAccessRequestJobTest.php`: matching request approved through `decide()` as the creator at View with channel rule and `rule_id`; a failing rule approval falls back to the manual flow; a request for Edit gets View
- [X] T113 [P] [US6] Vitest for `AccessRequestRules.vue`: list with inactive marker, add group/domain, remove, hidden when the `rules` capability is off, in `apps/files_sharing/src/components/AccessRequests/AccessRequestRules.spec.ts`

### Implementation for User Story 6

- [X] T114 [P] [US6] Create entity `apps/files_sharing/lib/AccessRequest/Db/AccessRule.php` and `apps/files_sharing/lib/AccessRequest/Db/AccessRuleMapper.php` for `data-model.md` §3 (`AccessRule.id`, `AccessRule.folder_id`, `AccessRule.creator_uid`, `AccessRule.kind`, `AccessRule.value`, `AccessRule.created_at`): find by folder ids, delete by folder, by creator, by group value
- [X] T115 [P] [US6] Create `AccessRequestRuleAddedEvent` and `AccessRequestRuleRemovedEvent` in `apps/files_sharing/lib/Event/` with the payload of `specs/001-access-requests/contracts/messages.md`
- [X] T116 [US6] Create `apps/files_sharing/lib/AccessRequest/RuleService.php` with `list()`, `add()`, `remove()` (decider check first) and `match()` implementing the creation and effectiveness rules of `data-model.md` §3 and research R10, normalising `AccessRule.value` as defined there
- [X] T117 [US6] Allow actor = rule creator with channel rule in `decide()` of `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`, recording `data-model.md` `AccessRequest.rule_id`; the same decider re-check and level clamp apply
- [X] T118 [US6] Evaluate rules in `apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php` before decider fan-out, for local and confirmed email requesters only; on any failure continue with the manual flow
- [X] T119 [US6] Tell auto-approved requesters that View was granted automatically: in-app text in `apps/files_sharing/lib/Notification/Notifier.php` and the "Approved" email in `apps/files_sharing/lib/AccessRequest/RequestNotifier.php`, which for requesters without an account also says the link was sent to their address (FR-043)
- [X] T120 [US6] Add the Psalm type `Files_SharingAccessRequestRule` to `apps/files_sharing/lib/ResponseDefinitions.php` and create `apps/files_sharing/lib/Controller/AccessRequestRuleAPIController.php` with `GET`, `POST` and `DELETE` as in `specs/001-access-requests/contracts/ocs-api.md`; register the three routes in `apps/files_sharing/appinfo/routes.php`
- [X] T121 [US6] Remove rules on `NodeDeletedEvent` (folder), `UserDeletedEvent` (creator) and `GroupDeletedEvent` in `apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php` and register the additional events in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T122 [US6] Add the rule calls to `apps/files_sharing/src/services/AccessRequestService.ts`, create `apps/files_sharing/src/components/AccessRequests/AccessRequestRules.vue`, and show it under Requests → Rules for folders in `apps/files_sharing/src/components/AccessRequests/SharingAccessRequests.vue`
- [X] T123 [US6] Phase gate: regenerate `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`, `apps/files_sharing/openapi.json` and the root `openapi.json`, run `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `composer run psalm`, `npm run lint`, all US6 tests, and quickstart.md scenario 6 on the live instance

**Checkpoint**: Routine requests are approved by rule, bound to the creator's continued entitlement

---

## Phase 9: User Story 7 - Follow, withdraw and expire requests (Priority: P7)

**Goal**: Every requester gets a "See your request" link to a status page that works without signing in and allows withdrawing; unanswered requests expire and the requester is told; a new request replaces the pending one.

**Independent Test**: quickstart.md scenario 7 — open the status link in a private window (state, level, own name and message, nothing about item or deciders), withdraw and verify deciders' notifications disappear and approval is refused; age a request and verify expiry and the requester's notification.

### Tests for User Story 7

- [X] T124 [P] [US7] Extend `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php` for status, status avatar and withdraw: content limited to the list in `specs/001-access-requests/contracts/public-pages.md` ("Requester status page"), no item or decider data, withdraw only by `POST` with CSRF token and only while pending, a status token is refused on the decide and confirm routes
- [X] T125 [P] [US7] Unit test for `AccessRequestMaintenanceJob`: pending rows past the configured period expire (counted from `activated_at`, or `created_at` when never set), notifications of people who are no longer deciders are dropped, finished rows and their avatars purged after 90 days, unconfirmed rows deleted after 24 hours, in `apps/files_sharing/tests/AccessRequest/BackgroundJob/AccessRequestMaintenanceJobTest.php`
- [X] T126 [P] [US7] Extend `apps/files_sharing/tests/AccessRequest/BackgroundJob/ActivateAccessRequestJobTest.php`: "Request received" mail with a status link sent once per request before the item is resolved and for every reference alike; replacing a pending request re-notifies deciders at most once per hour
- [X] T127 [P] [US7] Playwright end-to-end test of quickstart.md scenario 7 (steps 1, 2 and 4) in `tests/playwright/e2e/files_sharing/access-request-status.spec.ts`

### Implementation for User Story 7

- [X] T128 [US7] In `apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php`, as the first step and only when `AccessRequest.activated_at` is still empty, generate the status token, store `data-model.md` `AccessRequest.status_token_hash`, and send the "Request received" mail (new method in `apps/files_sharing/lib/AccessRequest/RequestNotifier.php`; confirmed address, or the local requester's account address when they have one) — before and independent of item resolution
- [X] T129 [US7] Re-queue activation when a signed-in user replaces their pending request in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`, and re-notify deciders in `ActivateAccessRequestJob` only when `data-model.md` `AccessRequest.last_notified_at` is more than one hour old
- [X] T130 [US7] Add `withdrawByStatusToken()` and `expire()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` (both through `leavePending()`, setting `AccessRequest.decided_at`, dismissing notifications, deleting decision tokens, dispatching `AccessRequestWithdrawnEvent` / `AccessRequestExpiredEvent`)
- [X] T131 [US7] Add the "Expired" notification subject `access_request_expired` to `apps/files_sharing/lib/Notification/Notifier.php` and the "Expired" email for non-local requesters to `apps/files_sharing/lib/AccessRequest/RequestNotifier.php`
- [X] T132 [US7] Extend `apps/files_sharing/lib/AccessRequest/BackgroundJob/AccessRequestMaintenanceJob.php` with expiry after `shareapi_access_requests_expire_days` (Config §5; expiry time as in `data-model.md` §4), removal of notifications of people who are no longer deciders, and purge of finished rows and avatars 90 days after `AccessRequest.decided_at`
- [X] T133 [US7] Add `GET /apps/files_sharing/access-request/status/{token}`, `GET …/status/{token}/avatar` and `POST …/status/{token}/withdraw` to `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` as in `specs/001-access-requests/contracts/public-pages.md`, create the guest template `apps/files_sharing/templates/access-request-status.php`, and register the routes in `apps/files_sharing/appinfo/routes.php`
- [X] T134 [US7] Phase gate: run `build/autoloaderchecker.sh`, `composer run psalm`, all US7 tests, and quickstart.md scenario 7 (including step 3) on the live instance

**Checkpoint**: Requesters can follow and withdraw their request; requests no longer stay pending forever

---

## Phase 10: User Story 8 - Administer and audit (Priority: P8)

**Goal**: Administrators control the feature and its parts under the sharing settings; every request and rule event appears in activity and the audit log; opt-in metrics and a support command exist.

**Independent Test**: quickstart.md scenario 8 — toggle each setting and verify the matching entry point disappears; run a request lifecycle with `admin_audit` enabled and find every event in `data/audit.log` and in Activity.

### Tests for User Story 8

- [X] T135 [P] [US8] Extend `apps/settings/tests/Settings/Admin/SharingTest.php`: the six settings of Config §5 are in the initial state with their effective dependencies
- [X] T136 [P] [US8] Extend `apps/settings/src/sections/sharing/composables/useSharingSettings.spec.ts` and add `apps/settings/src/sections/sharing/components/AdminSettingsAccessRequests.spec.ts`: sub-settings disabled when the master switch, email sharing or outgoing federation is off; expiry limited to 1–90
- [X] T137 [P] [US8] Listener test: one audit line per event with the fields listed in `specs/001-access-requests/contracts/messages.md` ("Events and audit log"), never-routable requests logged with the file id only, in `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`
- [X] T138 [P] [US8] Activity test: each subject of `specs/001-access-requests/contracts/messages.md` ("Activity") is published to the owner and current deciders and parsed with requester text as plain text, in `apps/files_sharing/tests/Activity/AccessRequestsProviderTest.php`
- [X] T139 [P] [US8] Unit tests for the metric (requests by type and state, decisions by channel, median time to decision, link-open counters) in `apps/files_sharing/tests/OpenMetrics/AccessRequestsMetricTest.php` and for the command (lookup by reference, read-only) in `apps/files_sharing/tests/Command/ShowAccessRequestTest.php`

### Implementation for User Story 8

- [X] T140 [US8] Add the six settings of `data-model.md` Config §5 to the initial state in `apps/settings/lib/Settings/Admin/Sharing.php`
- [X] T141 [US8] Add the settings to `apps/settings/src/sections/sharing/types.ts` and `apps/settings/src/sections/sharing/composables/useSharingSettings.ts`, create the block `apps/settings/src/sections/sharing/components/AdminSettingsAccessRequests.vue`, and include it in `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`
- [X] T142 [P] [US8] Create `apps/files_sharing/lib/Activity/Settings/AccessRequest.php` and `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` with the eight subjects of `specs/001-access-requests/contracts/messages.md`
- [X] T143 [US8] Publish activity for the owner and current deciders on every request and rule event from `apps/files_sharing/lib/AccessRequest/RequestNotifier.php` (FR-046)
- [X] T144 [P] [US8] Create `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` for the six events and register it in `apps/admin_audit/lib/AppInfo/Application.php`
- [X] T145 [P] [US8] Create `apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php` (`specs/001-access-requests/contracts/messages.md`, "Metrics") and count internal-link opens and "not found" outcomes in `showFile()` of `apps/files/lib/Controller/ViewController.php`, covered in `apps/files/tests/Controller/ViewControllerTest.php`
- [X] T146 [P] [US8] Create the read-only command `apps/files_sharing/lib/Command/ShowAccessRequest.php` (`occ sharing:access-requests:show <reference>`)
- [X] T147 [US8] Declare the activity setting and provider, the metric and the command in `apps/files_sharing/appinfo/info.xml`
- [X] T148 [US8] Phase gate: regenerate the autoloader files in `apps/files_sharing/composer/composer/` and `apps/admin_audit/composer/composer/`, run `build/autoloaderchecker.sh`, `composer run psalm`, `npm run lint`, all US8 tests, and quickstart.md scenario 8 on the live instance

**Checkpoint**: All user stories are functional and observable by administrators

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Security regression coverage, final defaults and repository checks

- [X] T149 [P] Add the security regression set from the end of `specs/001-access-requests/quickstart.md` as automated tests in `apps/files_sharing/tests/AccessRequest/SecurityRegressionTest.php`: identical bodies for existing-inaccessible, missing, trashed and team-folder ids on the card, `POST /access-requests` and `GET /access-requests/own`; `404` for non-deciders on listing and rule endpoints; no decision from a non-decider on any channel (app, notification action, email link, rule); a request alone creates no share and no mount; no outbound connection to a host rejected by `IRemoteHostValidator`
- [X] T150 [P] Add a plain-text rendering test for names, messages and decline notes containing markup across notifications, emails and guest templates (FR-049) in `apps/files_sharing/tests/AccessRequest/PlainTextOutputTest.php`
- [X] T151 Set the default of `shareapi_allow_access_requests` to `yes` in `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php` (FR-044; last delivery slice in plan.md) and update `apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php`
- [X] T152 Review every new and changed file for dead code, leftover debugging, process comments and unrelated changes, and confirm SPDX headers, starting from `apps/files_sharing/lib/AccessRequest/`
- [X] T153 Run the full check set from "Automated checks" in `specs/001-access-requests/quickstart.md` on SQLite and PostgreSQL, and confirm `apps/files_sharing/openapi.json` and the root `openapi.json` are up to date
- [X] T154 Run all manual scenarios 1–8 of `specs/001-access-requests/quickstart.md` on the live instance and write the test steps the contributor needs for the pull request descriptions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (decision path, activation job, notifier)
- **US3 (Phase 5)**: depends on US1
- **US4 (Phase 6)**: depends on US1
- **US5 (Phase 7)**: depends on US4 (public form, confirmation)
- **US6 (Phase 8)**: depends on US1; its domain rules additionally need US4
- **US7 (Phase 9)**: depends on US1; its status page for non-account requesters needs US4
- **US8 (Phase 10)**: depends on US1; audit and activity of rule events need US6
- **Polish (Phase 11)**: depends on all stories that are to be delivered

### User Story Dependencies

```text
Foundational ─► US1 ─┬─► US2
                     ├─► US3
                     ├─► US4 ─► US5
                     ├─► US6 (domain rules after US4)
                     ├─► US7 (public status page after US4)
                     └─► US8 (rule events after US6)
```

Every story builds on US1, as stated in spec.md. US2, US3, US4 and US8 are independent of each other.

### Mapping to the delivery slices in plan.md

| Slice (pull request) | Tasks |
|---|---|
| 1 Backend core | Phase 2; T022–T026, T030, T034–T043, T048 |
| 2 Entry point and UI | T027–T029, T031–T033, T044–T047, T049–T057; Phase 5 |
| 3 Administration | Phase 10 |
| 4 Emails and token pages | Phase 4; Phase 9 |
| 5 Without an account | Phase 6 |
| 6 Other servers | Phase 7 |
| 7 Rules | Phase 8 |
| Last slice | Phase 11 (T151 turns the default on) |

### Within Each User Story

- Tests are written first and fail before implementation
- Entities and mappers before services; services before controllers and jobs; routes and registration after the classes they name
- Backend before the frontend that calls it
- The phase gate task is last

### Parallel Opportunities

- Phase 2: T003–T009 together; then T011, T012, T014–T017 and T020 together; T013, T018, T019 afterwards
- In every story, all test tasks marked [P] together
- US1: T044, T050, T051, T052 alongside the backend chain T034 → T043; T055 once T051 and T052 are done
- US2: T062 and T068 together; US4: T093, T094, T096 together; US6: T114 and T115 together; US8: T142, T144, T145, T146 together
- After US1, different people can take US2, US3, US4 and US8 at the same time. They share `AccessRequestService.php`, `RequestNotifier.php`, `ActivateAccessRequestJob.php`, `routes.php` and `Application.php`, so those edits need coordination

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for AccessRequestService::submit() and withdraw() in apps/files_sharing/tests/AccessRequest/AccessRequestServiceSubmitTest.php"
Task: "Unit tests for AccessRequestService::decide() in apps/files_sharing/tests/AccessRequest/AccessRequestServiceDecideTest.php"
Task: "Controller test for AccessRequestAPIController in apps/files_sharing/tests/Controller/AccessRequestAPIControllerTest.php"
Task: "Vitest for the card in apps/files_sharing/src/views/AccessRequestCard.spec.ts"

# Independent implementation files together:
Task: "Create apps/files/lib/Event/InaccessibleFileLinkEvent.php"
Task: "Create apps/files_sharing/src/services/AccessRequestService.ts"
Task: "Create apps/files_sharing/src/components/AccessRequests/AccessLevelSelect.vue"
```

## Parallel Example: User Story 4

```bash
Task: "Create templates apps/files_sharing/templates/access-request-public.php and access-request-confirm.php"
Task: "Create apps/files_sharing/lib/Listener/LoginAccessRequestListener.php"
Task: "Render the request-access link in core/src/views/Login.vue"
```

---

## Implementation Strategy

### Before any code

plan.md (gate G5) and `AGENTS.md` ask for an upstream discussion ticket covering the feature, the ten PRD deviations in spec.md and open points O1–O5 of research.md. Only the human contributor opens it; an agent may draft the text when asked. Maintainer feedback can change tasks below.

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. **Stop and validate**: quickstart.md scenario 1 on a live instance with the master switch turned on by hand
4. The MVP ships with the switch off by default. Until US7 lands, pending requests do not expire, which is acceptable only while the feature is off by default

### Incremental Delivery

Stories are numbered by priority; the slices in plan.md order the pull requests slightly differently (administration before emails). Either order works after US1. Each pull request stays within one slice, carries its own tests, and is validated with the matching quickstart scenario.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational
2. One person takes US1 backend (T034–T043), one the entry point and frontend (T044–T056)
3. After US1: US2, US3, US4 and US8 in parallel; then US5 after US4, US6 and US7 last

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- Commits use Conventional Commits with the `Assisted-by` trailer; agents do not add `Signed-off-by`
- The whole feature is several thousand changed lines; it must not be submitted as one pull request (see the slice mapping above)
- Human security review of the access-control paths (`DeciderResolver`, `decide()`, token controllers, `RemoteProfileFetcher`) is required before merge (plan.md gate G8)

### Decisions taken while generating tasks

Nobody was available to answer questions; these were decided here and should be confirmed by the contributor:

1. **Tests are included** although Spec Kit treats them as optional, because `AGENTS.md` requires tests for every logic change and plan.md defines a test strategy.
2. **Raw tokens are never stored, including in queued job arguments.** research R7 stores tokens only as hashes, but the confirmation and "Request received" mails are sent from background jobs. The token is therefore generated inside the job that sends the mail (T088 for the confirmation token, T128 for the status token, T065 for decision tokens). The status token hash written on submission (T035) is a placeholder that no link matches until T128 replaces it.
3. **Outcome emails do not repeat the status link.** `contracts/messages.md` lists a status link in the "Approved" and "Declined / Expired" mails, but the raw status token no longer exists when they are sent. These mails show the outcome and the public reference; the link from the "Request received" mail keeps working. The alternative (issuing a new status token with every mail) would invalidate the earlier link.
4. **`AccessRequestMaintenanceJob` is created in US4** (removal of unconfirmed rows, T095) and extended in US7 (expiry, purge), because US4 comes first in priority order and needs it.
5. **Activity is published from `RequestNotifier`** (T143); plan.md names the provider and setting but no publishing class.
6. **Frontend entries are registered in `vite.config.ts`** (T054, T097); the file `build/frontend/apps.config.ts` named in plan.md does not exist in this checkout.
7. **Exception names** `RequestCooldownException` and `ShareNotGrantedException` (T014) fill the "…" left open in plan.md.
8. **The admin settings block** is a new component `AdminSettingsAccessRequests.vue` in the existing `apps/settings/src/sections/sharing/components/` folder (T141).

### Decisions taken while implementing

Nobody was available to answer questions; these were decided during implementation and should be confirmed by the contributor:

1. **Decision credentials are kept until the request is purged** (T066). data-model.md and research R7 say they are deleted when the request leaves `pending`, but spec FR-020, User Story 2 scenario 4 and `contracts/public-pages.md` require a reused email link to show "Already answered by {name}", which needs the credential to resolve. A kept credential cannot change anything: every use goes through `decide()`, which refuses a request that is not pending, and the page is shown only to a person who is still a decider. Credentials are still deleted with the request, with the decider's account and when the decider loses the right to decide.
2. **The share is created outside of a database transaction** (T036). plan.md wraps the state change and the share in one transaction. On PostgreSQL this fails, because the share manager's listeners rely on failed inserts (mount cache), which abort a surrounding transaction. `decide()` now claims the request with the compare-and-set, creates the share, and gives the claim up again when the share is refused. A crash between the two steps leaves an approved request without a share.
3. **A requester's direct share that the decider cannot edit blocks the approval** (T074, research O3): the request stays pending with a reason instead of being marked approved without a change.
4. **Self-provided names with control characters are rejected** (T087), so a name cannot add lines to the decider's notification.
5. **`share_access_requests.has_avatar` is nullable with default `false`**, because Oracle cannot store `false` in a `NOT NULL` boolean column.
6. **Public requesters can ask for View or Edit only**; "Edit and share" is offered to accounts and Cloud IDs.
7. **`build/psalm-baseline.xml` got two entries** for patterns the surrounding code already has baselined (`ShowAccessRequest` extends the console base class; one more `getAppValue` in the admin sharing settings).
8. **`dist/` is not part of the change.** `npm run build` succeeds, but it renames most of the 1,700 tracked bundle files; the compiled assets have to be added in their own commit when the pull requests are prepared.
9. **Not done in this environment** (T153, T154): quickstart scenario 5 (two federated instances), a browser run of the UI and of the Playwright specs, and the complete server test suite on PostgreSQL. The access request test suites ran on SQLite and PostgreSQL; scenarios 1–4 and 6–8 were run over HTTP against a live SQLite instance with a mail catcher.
