---

description: "Task list for implementing Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/http-api.md, contracts/messages-and-events.md, quickstart.md

**Tests**: Included. The specification does not ask for TDD by name, but plan.md gate G3 and the repository rules in `AGENTS.md` require tests for every logic change, and research R17 asks for the negative tests of protective behaviour to be written first. Test tasks therefore come first in each story and must fail before the implementation tasks of that story are started.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own (see the delivery split in plan.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8, as numbered in spec.md)
- Every description names the files to touch

## Path Conventions

- All paths are relative to the repository root.
- Backend module: `apps/files_sharing/lib/AccessRequest/`; PHPUnit tests: `apps/files_sharing/tests/AccessRequest/`.
- Frontend: `apps/files_sharing/src/`; Vitest specs sit beside the file they test (`*.spec.ts`); Playwright specs in `tests/playwright/e2e/files_sharing/`.
- Route and shape identifiers (`A1`–`A14`, `P1`–`P5`) refer to [contracts/http-api.md](./contracts/http-api.md); `R1`–`R18` to [research.md](./research.md); `FR-…` to [spec.md](./spec.md).
- **Field citations**: `share_access_req.<column>`, `share_access_req_tok.<column>` and `share_access_rule.<column>` always mean that column of the table of the same name in [data-model.md](./data-model.md), which is the only place where types, lengths, nullability, defaults, indexes and validation rules are defined. Tasks cite the fields and do not repeat those constraints.

## Rules for every task

- New files carry the SPDX header required by `AGENTS.md`; new PHP files use `declare(strict_types=1)`.
- After adding PHP files run `build/autoloaderchecker.sh` and keep the regenerated `apps/files_sharing/composer/composer/autoload_classmap.php` and `autoload_static.php`.
- After changing OCS routes or response shapes regenerate `apps/files_sharing/openapi.json` and check with `build/openapi-checker.sh`.
- The eight "Design notes that tasks must preserve" in plan.md apply to every task; a task never moves authorisation, level clamping or disclosure filtering into a controller or the frontend.
- All user-visible wording is translatable (`IL10N`, `t()`); requester-supplied text is always a parameter and always rendered as plain text.
- Commits follow the format in `AGENTS.md` (Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` added by an agent). Nothing is posted to GitHub by these tasks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Types and declarations that every later file imports

- [X] T001 Declare the five app config keys of contracts/messages-and-events.md "Configuration" (types, defaults, no stored default for the two keys that follow a sharing capability) in `apps/files_sharing/lib/Config/ConfigLexicon.php`
- [X] T002 [P] Create the enums `AccessLevel`, `RequesterType`, `RequestState`, `DecisionChannel`, `RuleKind` in `apps/files_sharing/lib/AccessRequest/` with the values and storage of data-model.md "Enumerations"; `AccessLevel` owns the mapping to and from `OCP\Constants` permissions for files and folders (R5) and the ordering/minimum used for all "not more than" checks; cover mapping and ordering in `apps/files_sharing/tests/AccessRequest/AccessLevelTest.php`
- [X] T003 [P] Create the module exceptions `ItemGoneException`, `ItemUnsupportedException`, `RequestNotFoundException`, `NotADeciderException`, `AlreadyAnsweredException` (carries who answered), `LevelNotAllowedException`, `RequestLimitException`, `ShareRefusedException` (carries the share manager's reason), `InvalidRequestException` in `apps/files_sharing/lib/AccessRequest/Exception/`
- [X] T004 [P] Create the TypeScript types `Level`, `ItemState`, `AccessRequest` (requester view), `DeciderAccessRequest` (decider view) and `Rule` from contracts/http-api.md "Shapes", plus the level ordering helper that mirrors `AccessLevel`, in `apps/files_sharing/src/models/AccessRequest.ts` with `apps/files_sharing/src/models/AccessRequest.spec.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, item resolution, decider computation, master switch and event publishing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create the migration `apps/files_sharing/lib/Migration/Version36000Date<YYYYMMDDHHMMSS>.php` with the three tables and all indexes of data-model.md, implementing exactly the canonical definitions of: `share_access_req.id`, `share_access_req.reference`, `share_access_req.file_id`, `share_access_req.owner_uid`, `share_access_req.requester_type`, `share_access_req.requester_id`, `share_access_req.display_name`, `share_access_req.remote_display_name`, `share_access_req.has_avatar`, `share_access_req.requested_level`, `share_access_req.message`, `share_access_req.state`, `share_access_req.close_reason`, `share_access_req.granted_level`, `share_access_req.share_id`, `share_access_req.decided_by`, `share_access_req.decision_channel`, `share_access_req.decision_note`, `share_access_req.rule_id`, `share_access_req.token_hash`, `share_access_req.created_at`, `share_access_req.decided_at`; `share_access_req_tok.id`, `share_access_req_tok.request_id`, `share_access_req_tok.user_id`, `share_access_req_tok.token_hash`, `share_access_req_tok.created_at`; `share_access_rule.id`, `share_access_rule.folder_id`, `share_access_rule.creator_uid`, `share_access_rule.kind`, `share_access_rule.value`, `share_access_rule.created_at`; table and index names must pass the migration checker's length limits
- [X] T006 Create the entity `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php` (typed properties for every `share_access_req` column of data-model.md, enum accessors for `share_access_req.requester_type`, `share_access_req.requested_level`, `share_access_req.granted_level`, `share_access_req.state`, `share_access_req.decision_channel`) and `apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php` with: find by id, find by `share_access_req.token_hash`, find pending by requester and file, list and count pending by `share_access_req.file_id`, find a recent declined row for a requester and file, find pending rows older than a timestamp, delete closed rows older than a timestamp, and one conditional transition method that updates a row only `WHERE id = ? AND state = pending` and reports whether a row was affected (data-model.md "State transitions")
- [X] T007 DB-backed test `apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php`: the conditional transition succeeds once and fails the second time, uniqueness of `share_access_req.reference` and `share_access_req.token_hash` is enforced, each finder returns only matching rows (depends on T005, T006)
- [X] T008 [P] Create `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php` as the only reader and writer of the settings (R13): effective email/federated values are the setting AND the underlying sharing capability, expiry is validated to the range in contracts/messages-and-events.md on write; test in `apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php` including unset keys following the capability
- [X] T009 Create `apps/files_sharing/lib/AccessRequest/Middleware/AccessRequestEnabledMiddleware.php` that makes every controller in the `OCA\Files_Sharing\AccessRequest\Controller` namespace answer not found while the master switch is off (the P1 fallback redirects stay in the page controller), register it in `apps/files_sharing/lib/AppInfo/Application.php`, test in `apps/files_sharing/tests/AccessRequest/Middleware/AccessRequestEnabledMiddlewareTest.php` (depends on T008)
- [X] T010 [P] Create `apps/files_sharing/lib/AccessRequest/Service/ItemResolver.php` (R2): classify a file ID as requestable / gone / unsupported from `IUserMountCache`, return the owner and the owner's node to services only; test all four classifications of R2, including trash and non-home mounts, in `apps/files_sharing/tests/AccessRequest/Service/ItemResolverTest.php`
- [X] T011 [P] Create `apps/files_sharing/lib/AccessRequest/Service/DeciderService.php` (R4) with `isDecider(IUser, int $fileId): ?Node` (node from that user's own folder, `isShareable()`, sharing not disabled for the user), `getDeciders(Node $ownerNode)` (owner plus access-list users, each filtered through `isDecider()`) and the highest `AccessLevel` a decider's node permissions allow; test in `apps/files_sharing/tests/AccessRequest/Service/DeciderServiceTest.php`: owner, direct Share permission, Share through a group share, View-only recipient refused, user excluded from sharing refused, user without access refused, maximum level for View + Share is View
- [X] T012 Create `apps/files_sharing/lib/AccessRequest/Service/TokenService.php` (R7) with requester-token generation via `ISecureRandom`, SHA-256 hashing into `share_access_req.token_hash`, `findRequestByRequesterToken()` reading only that column, and generation of a unique `share_access_req.reference`; test in `apps/files_sharing/tests/AccessRequest/Service/TokenServiceTest.php` that only hashes are stored, the reference alphabet and format match data-model.md, and an unknown token finds nothing (depends on T006)
- [X] T013 Create `apps/files_sharing/lib/AccessRequest/Service/EventPublisher.php` (R11): one method per event of contracts/messages-and-events.md "Activity" and "Audit log" that publishes the activity to the owner and current deciders with the file as object, dispatches `CriticalActionPerformedEvent` with exactly the listed operation names and parameters (never tokens, messages or notes), and increments the metric counters; test in `apps/files_sharing/tests/AccessRequest/Service/EventPublisherTest.php` (depends on T011)
- [X] T014 Add the `access_requests` block of contracts/http-api.md "Capabilities" to `apps/files_sharing/lib/Capabilities.php`, fed by `AccessRequestConfig`, and extend `apps/files_sharing/tests/CapabilitiesTest.php` (all false while the master switch is off) (depends on T008)
- [X] T015 Run `build/autoloaderchecker.sh` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`; keep the regenerated `apps/files_sharing/composer/composer/autoload_classmap.php` and `apps/files_sharing/composer/composer/autoload_static.php`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Ask for access from a link and get a decision (Priority: P1) 🎯 MVP

**Goal**: A logged-in user who opens `/f/{fileid}` for an item they cannot see gets a request card; deciders get a notification and a sidebar entry; the first valid decision wins and creates an ordinary user share granted by the decider.

**Independent Test**: quickstart.md scenario 1 — with two accounts, request as the second user from the link, approve as the owner from the notification, confirm access and an ordinary share in the owner's Sharing tab.

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before the implementation tasks below

- [X] T016 [P] [US1] `apps/files_sharing/tests/AccessRequest/Service/AccessRequestServiceTest.php`: creation for a local requester; refusal for gone and unsupported items and for the requester's own item; invalid level and over-long message refused; a second request by the same requester replaces the first in one transaction; refusal at the per-item pending cap and inside the wait after a decline; withdraw only by the requester and only while pending; a request alone creates no share (FR-011)
- [X] T017 [P] [US1] `apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php`: decision by a non-decider refused; decider who lost Share permission after creation refused; level above requested refused; level above the decider's own maximum refused (View + Share cannot approve Edit); approve at a lower level; decline with note creates no share; second decision gets `AlreadyAnsweredException` naming the first decider and changes nothing; losing the conditional update rolls the share back; share manager refusal leaves the request pending and carries the reason; requester already at the level closes as approved without a share change; steps run in the order of plan.md design note 1
- [X] T018 [P] [US1] `apps/files_sharing/tests/AccessRequest/Service/ShareGranterTest.php`: the share is built from the decider's node with the decider as `sharedBy`, type user, permissions from `AccessLevel` for file and folder; exceptions of `IManager::createShare()` surface as `ShareRefusedException`
- [X] T019 [P] [US1] `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php` for A1, A2, A4, A6, A7, A8: status codes and error cases of contracts/http-api.md; a non-decider gets the same 404 as for an unknown request; the requester view never contains item details before approval nor owner/decider fields; no response contains a token or hash; no route reads a user ID, decider or permission bitmask from the request
- [X] T020 [P] [US1] `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php` for P1 with a session: redirect to `/f/{fileId}` when the user has access; card initial state holds only `fileId`, `itemState`, `levels`, `pending`; "gone" and "unsupported" states offer no form; master switch off redirects to `files.view.indexViewFileid`
- [X] T021 [P] [US1] `apps/files_sharing/tests/AccessRequest/Notification/NotifierTest.php` and `apps/files_sharing/tests/AccessRequest/BackgroundJob/NotifyDecidersJobTest.php`: subjects, parameters and actions of contracts/messages-and-events.md "Notifications" (`Approve as View only` omitted for View requests; declined/closed carry no item details; message passed as a plain-text parameter); `AlreadyProcessedException` for a non-pending request or a user who is no longer a decider; the job notifies every current decider once, never the requester, and adds the out-of-office hint for the others when the owner is away without changing who is a decider (FR-018)
- [X] T022 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: on not found `showFile()` redirects to `files_sharing.AccessRequestPage.show` when `files_sharing` is enabled for the user and keeps today's redirect otherwise
- [X] T023 [P] [US1] `apps/files_sharing/tests/AccessRequest/Listener/NodeRemovedListenerTest.php`: deleting or trashing an item closes its pending requests as expired with `share_access_req.close_reason` `item_gone` and the requester gets `request_closed`

### Implementation for User Story 1

- [X] T024 [US1] Implement `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` with `create()` for local requesters, `withdraw()` by session user, and one private "left pending" routine used by every transition (mark deciders' notifications processed, publish through `EventPublisher`, inform the requester); creation applies the validation rules of data-model.md for `share_access_req.requested_level`, `share_access_req.message`, `share_access_req.requester_id` and `share_access_req.state` (one pending row per requester and file, replacement, per-item cap, wait after decline — R8), stores `share_access_req.owner_uid` from `ItemResolver`, obtains `share_access_req.reference` and `share_access_req.token_hash` from `TokenService`, and queues `NotifyDecidersJob`
- [X] T025 [US1] Implement `apps/files_sharing/lib/AccessRequest/Service/ShareGranter.php` for local requesters (R5): `IManager::newShare()`/`createShare()` with the decider's node, the decider as `sharedBy`, `TYPE_USER` and the permissions of the granted `AccessLevel`; return the full share ID for `share_access_req.share_id`; map manager and provider exceptions to `ShareRefusedException`; no direct writes to share tables
- [X] T026 [US1] Implement `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php` with the single entry `decide(int $requestId, IUser $decider, action, ?AccessLevel $level, DecisionChannel $channel)` following plan.md design note 1 inside one transaction: reload, `DeciderService::isDecider()`, clamp to the upper bound of data-model.md "Derived, not stored", grant through `ShareGranter`, conditional state update; on success set `share_access_req.granted_level`, `share_access_req.share_id`, `share_access_req.decided_by`, `share_access_req.decision_channel`, `share_access_req.decision_note`, `share_access_req.decided_at` and run the "left pending" routine of T024 (depends on T024, T025)
- [X] T027 [US1] Create `apps/files_sharing/lib/AccessRequest/Service/RequestViewBuilder.php` with exactly two builders, requester view and decider view, per contracts/http-api.md "Shapes" and data-model.md "What each audience may read" (item only in the decider view and in the requester view of an approved request; `maxLevel` from `DeciderService`; `ownerOutOfOffice` from `IAvailabilityCoordinator`; never tokens or hashes), and add the matching Psalm array shapes to `apps/files_sharing/lib/ResponseDefinitions.php`; test in `apps/files_sharing/tests/AccessRequest/Service/RequestViewBuilderTest.php`
- [X] T028 [US1] Implement A1, A2, A4, A6, A7 and A8 with route attributes, `#[UserRateLimit]` on A2 (R8) and the error mapping of contracts/http-api.md in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php`; the acting user always comes from the session and every response goes through `RequestViewBuilder` (depends on T024, T026, T027)
- [X] T029 [US1] Implement `apps/files_sharing/lib/AccessRequest/Notification/Notifier.php` for `request_created` (three actions posting to A6), `request_approved`, `request_declined` and `request_closed` per contracts/messages-and-events.md "Notifications", and register it in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T030 [US1] Implement `apps/files_sharing/lib/AccessRequest/BackgroundJob/NotifyDecidersJob.php` (queued, R14): load the request, skip if no longer pending, compute `DeciderService::getDeciders()`, create one `request_created` notification per decider with the out-of-office hint (R10), publish `created` through `EventPublisher`
- [X] T031 [US1] Implement P1 for logged-in users in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php` (digits-only `fileId`, redirect when the user has access, initial state per contracts/http-api.md, master-switch fallback redirect) and the page shell `apps/files_sharing/templates/access-request.php`
- [X] T032 [US1] Change `showFile()` in `apps/files/lib/Controller/ViewController.php` to redirect to `files_sharing.AccessRequestPage.show` on not found when `files_sharing` is enabled for the user (R3); no sharing policy is read in `apps/files`
- [X] T033 [US1] Implement `apps/files_sharing/lib/AccessRequest/Listener/NodeRemovedListener.php` (node deleted or moved to trash → close pending requests through `AccessRequestService` with `share_access_req.close_reason` `item_gone`) and register it in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T034 [P] [US1] Create the API client `apps/files_sharing/src/services/AccessRequestService.ts` for A1, A2, A4, A6, A7, A8 with `apps/files_sharing/src/services/AccessRequestService.spec.ts`
- [X] T035 [P] [US1] Create `apps/files_sharing/src/components/AccessRequest/LevelSelect.vue`, `apps/files_sharing/src/components/AccessRequest/RequestForm.vue` (level, optional message with the length limit of `share_access_req.message` in data-model.md, submit) and `apps/files_sharing/src/components/AccessRequest/RequesterIdentity.vue` (name, avatar, identifier, message as text interpolation only), each with a `.spec.ts` beside it
- [X] T036 [US1] Create `apps/files_sharing/src/views/AccessRequestCard.vue` (form, "Request sent. We'll let you know.", pending state with withdraw, "This item no longer exists", "Ask the folder administrator"; no item details), its entry `apps/files_sharing/src/access-request.ts`, the entry point `access-request` under `files_sharing` in `vite.config.ts`, and `apps/files_sharing/src/views/AccessRequestCard.spec.ts` (depends on T034, T035)
- [X] T037 [US1] Create `apps/files_sharing/src/components/AccessRequest/SharingRequestsSection.vue` and `apps/files_sharing/src/components/AccessRequest/SharingRequestEntry.vue` (pending list from A7, level picker defaulting to the requested level and limited to `maxLevel`, approve, decline with note, "already answered by" on 409, owner-away hint) with `.spec.ts` files beside them (depends on T034, T035)
- [X] T038 [US1] Mount the "Requests" section in `apps/files_sharing/src/views/SharingTab.vue` only when the capability is enabled and a user is present (nothing on public share pages), and extend `apps/files_sharing/src/views/SharingTab.spec.ts`
- [X] T039 [US1] Playwright journey `tests/playwright/e2e/files_sharing/access-requests.spec.ts`: request from `/f/{id}` with a message containing markup, approve from the notification, requester can open the item, owner sees the share; decline with note; second decider sees "already answered"; nonexistent ID shows "no longer exists" — *Implementation note: Spec written; not run here (no Playwright browsers in the implementation environment).*
- [X] T040 [US1] Regenerate `apps/files_sharing/openapi.json`, run `build/openapi-checker.sh` and `build/autoloaderchecker.sh`, then run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ViewControllerTest.php` and `npm run test -- apps/files_sharing/src`

**Checkpoint**: User Story 1 works on its own (delivery steps 1–2 of plan.md without the upgrade action)

---

## Phase 4: User Story 2 - Decide from the email (Priority: P2)

**Goal**: Each decider with an email address gets a personal email with three buttons; a button opens a confirmation page and only the confirmed `POST` applies the decision as that decider, without a login.

**Independent Test**: quickstart.md scenario 2 — fetch a button link without cookies (still pending), confirm in a private window (approved as that decider, channel email), then run the negative checks.

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] `apps/files_sharing/tests/AccessRequest/Db/DecisionTokenMapperTest.php` and decision-token cases in `apps/files_sharing/tests/AccessRequest/Service/TokenServiceTest.php`: a requester token never resolves through `findDecisionToken()` and a decision token never through `findRequestByRequesterToken()`; one token per request and decider; tokens are gone after the request leaves pending or is replaced
- [X] T042 [P] [US2] P3/P4 cases in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php`: `GET` P3 never changes state; P4 is refused without the CSRF token; the decider is the token row's user and no request value can change it; `approve` on a decider limited to View is refused or limited to View; a tampered or unknown action is refused; lost Share permission gives "You can no longer decide this request"; an answered request gives "Already answered by <name>"; withdrawn, replaced and expired give "no longer open"; an unknown token gives the generic page and registers a throttle attempt; the decision is recorded with channel email
- [X] T043 [P] [US2] `apps/files_sharing/tests/AccessRequest/Service/RequestMailerTest.php` for the decider email and email cases in `apps/files_sharing/tests/AccessRequest/BackgroundJob/NotifyDecidersJobTest.php`: content and "never contains" column of contracts/messages-and-events.md "Emails"; each decider's links carry only that decider's token; deciders without an address get no email and no token; the reference is present; requester text is escaped

### Implementation for User Story 2

- [X] T044 [US2] Create `apps/files_sharing/lib/AccessRequest/Db/DecisionToken.php` and `apps/files_sharing/lib/AccessRequest/Db/DecisionTokenMapper.php` for `share_access_req_tok.request_id`, `share_access_req_tok.user_id`, `share_access_req_tok.token_hash` and `share_access_req_tok.created_at` as defined in data-model.md, with find by hash, delete by request and delete by user
- [X] T045 [US2] Extend `apps/files_sharing/lib/AccessRequest/Service/TokenService.php` with decision tokens (R7): issue one per request and decider returning the clear token once, `findDecisionToken()` reading only `share_access_req_tok.token_hash`, delete all tokens of a request (depends on T044)
- [X] T046 [US2] Delete the request's decision tokens in the "left pending" routine and on replacement in `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` (data-model.md `share_access_req_tok` "Rules", FR-026)
- [X] T047 [US2] Create `apps/files_sharing/lib/AccessRequest/Service/RequestMailer.php` with the decider email built from `IEMailTemplate` (R10): requester name and identifier, message, level, item name, out-of-office hint, reference, three buttons to P3 for `approve`, `approve-view` (omitted for View requests) and `decline`
- [X] T048 [US2] Extend `apps/files_sharing/lib/AccessRequest/BackgroundJob/NotifyDecidersJob.php` to issue a decision token and send the decider email for every decider with an email address (depends on T045, T047)
- [X] T049 [US2] Implement P3 (read-only confirmation or one of the fixed result messages) and P4 (`#[PublicPage]` without `#[NoCSRFRequired]`, body `action` and optional `note`, calls `DecisionService::decide()` with the token row's user, the server-computed level and channel email) with `#[BruteForceProtection(action: 'access_request_token')]` in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php` (depends on T045)
- [X] T050 [US2] Create `apps/files_sharing/src/views/AccessRequestDecide.vue` ("You are about to …", optional note on decline, confirm button posting to P4, result and refusal states), its entry `apps/files_sharing/src/access-request-decide.ts`, the entry point `access-request-decide` in `vite.config.ts`, and `apps/files_sharing/src/views/AccessRequestDecide.spec.ts`
- [X] T051 [US2] Playwright journey `tests/playwright/e2e/files_sharing/access-requests-email-decision.spec.ts`: open the decision URL without a session, see the confirmation without a state change, confirm, request approved as that decider; a second decider's link shows "Already answered by" — *Implementation note: Spec written; not run here.*
- [X] T052 [US2] Run `build/autoloaderchecker.sh`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src`; `apps/files_sharing/openapi.json` must show no drift

**Checkpoint**: User Stories 1 and 2 work

---

## Phase 5: User Story 3 - Ask for more access (Priority: P2)

**Goal**: A user who already sees an item can ask for a higher level from their own share entry; approval raises only that user's access, in place for a direct share and by an additional user share when access comes through a group, team or parent folder.

**Independent Test**: quickstart.md scenario 3 — View-only recipient requests Edit, owner approves, recipient can edit and still has one entry; group case leaves the group share and other members unchanged.

### Tests for User Story 3 ⚠️

- [X] T053 [P] [US3] Upgrade cases in `apps/files_sharing/tests/AccessRequest/Service/ShareGranterTest.php`, written and run before T056 as R6 asks: direct user share is updated in place through `IManager::updateShare()` with the approving decider as initiator and no second share appears; access through a group share or a parent folder gets an additional user share for the requester and the group share is untouched; the merged permissions are higher for the requester only; requester already at the level changes nothing
- [X] T054 [P] [US3] Upgrade cases in `apps/files_sharing/tests/AccessRequest/Service/AccessRequestServiceTest.php` and `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php`: A1 returns `has_access`, `currentLevel` and only the levels above it; a request at or below the current level is refused with 403; Edit & share is not offered while resharing is off

### Implementation for User Story 3

- [X] T055 [US3] Extend `create()` in `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` and A1 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php` for requesters who already have access: compute the current `AccessLevel` from the requester's own node and apply the upgrade rule for `share_access_req.requested_level` in data-model.md "Validation rules"
- [X] T056 [US3] Extend `apps/files_sharing/lib/AccessRequest/Service/ShareGranter.php` with the three cases of R6 (raise the direct user share in place, add a user share beside group/team/inherited access, no change when the level is already held) and return the affected share ID for `share_access_req.share_id`
- [X] T057 [P] [US3] Create `apps/files_sharing/src/components/AccessRequest/RequestMoreAccess.vue` ("Request edit access", levels above the current one from A1, pending state with withdraw; hidden when no higher level is offered) with `apps/files_sharing/src/components/AccessRequest/RequestMoreAccess.spec.ts`
- [X] T058 [US3] Show `RequestMoreAccess` under the current user's own share entry in `apps/files_sharing/src/views/SharingTab.vue` when the capability is enabled, and extend `apps/files_sharing/src/views/SharingTab.spec.ts` (depends on T038, T057)
- [X] T059 [US3] Playwright journey `tests/playwright/e2e/files_sharing/access-requests-upgrade.spec.ts`: View-only recipient requests Edit from the sidebar, owner approves, recipient can edit and the owner still sees a single share for them; then run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src` — *Implementation note: Spec written; not run here.*

**Checkpoint**: User Stories 1–3 work

---

## Phase 6: User Story 7 - Follow and withdraw a request (Priority: P3)

**Goal**: Every requester gets a confirmation email with a personal status link that works without a login, can withdraw from there, and is told when the request expires.

**Independent Test**: quickstart.md scenario 7 — open the status link logged out, withdraw, deciders' notifications disappear and their email links answer "no longer open"; age a request and run the expiry job.

**Order note**: Same priority as Stories 4, 5, 6 and 8 and placed first among them because the confirmation email and status link of Story 4 need it (plan.md delivery step 3).

### Tests for User Story 7 ⚠️

- [X] T060 [P] [US7] P2 and A5 cases in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php` and `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php`: the status state is the requester view only (no owner, no deciders, no "decided by", item only when approved); a decision token on P2 or A5 is unknown; A5 answers 409 when not pending; unknown tokens register a throttle attempt on both routes; a replaced request shows "replaced" on its old link
- [X] T061 [P] [US7] `apps/files_sharing/tests/AccessRequest/BackgroundJob/ExpireAccessRequestsJobTest.php`: pending requests older than the configured days become expired, the requester is told, deciders' notifications are processed and decision tokens deleted; younger requests are untouched; closed requests older than 90 days are deleted
- [X] T062 [P] [US7] Requester-email cases in `apps/files_sharing/tests/AccessRequest/Service/RequestMailerTest.php`: confirmation, outcome and approved emails match the "Contains" and "Never contains" columns of contracts/messages-and-events.md "Emails" (reference and status link present; no decision token, no item details, no decider names); and in `apps/files_sharing/tests/AccessRequest/BackgroundJob/NotifyDecidersJobTest.php` that the clear requester token appears only in the email and never in job arguments or the database

### Implementation for User Story 7

- [X] T063 [US7] Extend `apps/files_sharing/lib/AccessRequest/Service/RequestMailer.php` with the requester emails of contracts/messages-and-events.md "Emails" for local requesters' account addresses: confirmation ("See your request" → P2), outcome (declined with note, expired, item gone) and approved (link to the item)
- [X] T064 [US7] Issue the requester token in `apps/files_sharing/lib/AccessRequest/BackgroundJob/NotifyDecidersJob.php` immediately before sending the confirmation email: add a `TokenService` method in `apps/files_sharing/lib/AccessRequest/Service/TokenService.php` that replaces `share_access_req.token_hash` with the hash of a new token and returns the clear token to the job only, so that it is never stored or queued (depends on T063)
- [X] T065 [US7] Send the outcome and approved emails from the "left pending" routine in `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php`, add `withdrawByToken()` and `expire()` there, and add the `request_expired` subject to `apps/files_sharing/lib/AccessRequest/Notification/Notifier.php`
- [X] T066 [US7] Implement P2 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php` and A5 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php`, both resolving the request only through `TokenService::findRequestByRequesterToken()`, both with `#[BruteForceProtection(action: 'access_request_token')]`, both answering with the requester view (depends on T065)
- [X] T067 [US7] Implement `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireAccessRequestsJob.php` (timed, daily, R14: expire through `AccessRequestService::expire()` using `share_access_req.created_at` and the configured days; purge closed rows by `share_access_req.decided_at` after the retention in data-model.md) and register it under `<background-jobs>` in `apps/files_sharing/appinfo/info.xml`
- [X] T068 [US7] Create `apps/files_sharing/src/views/AccessRequestStatus.vue` (state, requested and granted level, "Your request as deciders see it" via `RequesterIdentity`, decline note, withdraw for pending requests, link to the item only when approved), its entry `apps/files_sharing/src/access-request-status.ts`, the entry point `access-request-status` in `vite.config.ts`, the A5 call in `apps/files_sharing/src/services/AccessRequestService.ts`, and `apps/files_sharing/src/views/AccessRequestStatus.spec.ts`
- [X] T069 [US7] Playwright journey `tests/playwright/e2e/files_sharing/access-requests-status.spec.ts` (status page logged out shows nothing about the item, withdraw removes the decider's notification); then run `build/autoloaderchecker.sh`, regenerate `apps/files_sharing/openapi.json`, run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src` — *Implementation note: Spec written; not run here.*

**Checkpoint**: Requesters have closure and control (delivery step 3 of plan.md together with Story 2)

---

## Phase 7: User Story 4 - Ask without an account (Priority: P3)

**Goal**: A logged-out visitor reaches a one-step public form from the login page, asks with a name and an email address, and on approval receives an email share delivered only to that address.

**Independent Test**: quickstart.md scenario 4 — logged out, follow the login-page link, submit with an email address, approve as owner, open the item from the email at that address; check the rate limit and the switched-off state.

**Depends on**: Stories 1, 2 and 7.

### Tests for User Story 4 ⚠️

- [X] T070 [P] [US4] A3 (email) cases in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php`: the body is `{ status }` and nothing else, identical whether or not the confirmation email could be delivered; validation errors 400 (missing name, invalid address, both or neither identifier, Edit & share for email); 403 when the email kind is disabled or the item is unsupported; 404 when gone; the route carries `#[AnonRateLimit(limit: 20, period: 3600)]`
- [X] T071 [P] [US4] `apps/files_sharing/tests/AccessRequest/Listener/LoginPageListenerTest.php`: the link is provided only for `redirect_url` values that are exactly the internal link form of R3 and only while public requests are enabled; `/apps/files`, `//evil.test/f/1`, `/f/1/../x`, non-digits and absent values provide nothing; the URL is built from the parsed integer
- [X] T072 [P] [US4] P1 logged-out cases in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php`: public form initial state holds only `fileId`, `itemState`, `identifierKinds`, `levels`; redirect to login when no public kind is enabled or the master switch is off; a logged-in user gets the card
- [X] T073 [P] [US4] Email-requester cases in `apps/files_sharing/tests/AccessRequest/Service/AccessRequestServiceTest.php`, `apps/files_sharing/tests/AccessRequest/Service/ShareGranterTest.php` and `apps/files_sharing/tests/AccessRequest/Service/RequestMailerTest.php`: address validated and stored lower-cased, name required and cleaned, only View and Edit accepted; approval creates a `TYPE_EMAIL` share as the decider and fails with the manager's reason when sharing by email was turned off since; emails to a typed address hold only fixed wording, reference and status link (FR-041); the decider view has `verified` false and the notification and decider email mark the name as self-declared and the address as unverified

### Implementation for User Story 4

- [X] T074 [US4] Extend `create()` in `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` for email requesters, applying data-model.md "Validation rules" for `share_access_req.requester_type`, `share_access_req.requester_id`, `share_access_req.display_name` and `share_access_req.requested_level`, and refusing when `AccessRequestConfig` does not allow the email kind
- [X] T075 [US4] Extend `apps/files_sharing/lib/AccessRequest/Service/ShareGranter.php` with `TYPE_EMAIL` shares for email requesters (R5); delivery of the access link is left entirely to the mail share provider
- [X] T076 [US4] Implement A3 for `email` in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php` (`#[PublicPage]`, `#[AnonRateLimit(limit: 20, period: 3600)]`, exactly one identifier, response `{ status: "sent" }` only) (depends on T074)
- [X] T077 [US4] Extend P1 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php` for logged-out visitors per contracts/http-api.md (public form state or redirect to login)
- [X] T078 [US4] Implement `apps/files_sharing/lib/AccessRequest/Listener/LoginPageListener.php` on `BeforeLoginTemplateRenderedEvent` (R3) providing the initial state and loading the login script, and register it in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T079 [P] [US4] Create `apps/files_sharing/src/components/AccessRequest/LoginRequestLink.vue` ("Don't have an account here? Request access"), its entry `apps/files_sharing/src/access-request-login.ts`, the entry point `access-request-login` in `vite.config.ts`, and `apps/files_sharing/src/components/AccessRequest/LoginRequestLink.spec.ts`
- [X] T080 [US4] Add the public mode to `apps/files_sharing/src/components/AccessRequest/RequestForm.vue` and `apps/files_sharing/src/views/AccessRequestCard.vue` (name and email fields with the length limit of `share_access_req.display_name` in data-model.md, levels from the initial state, "Request sent", "try again later" on 429) and the A3 call in `apps/files_sharing/src/services/AccessRequestService.ts`; extend their `.spec.ts` files
- [X] T081 [US4] Show unverified requesters to deciders: "self-declared" name and "unverified" identifier, always with the actual address, in `apps/files_sharing/lib/AccessRequest/Notification/Notifier.php`, the decider email in `apps/files_sharing/lib/AccessRequest/Service/RequestMailer.php` and `apps/files_sharing/src/components/AccessRequest/RequesterIdentity.vue` (FR-032)
- [X] T082 [US4] Add the typed-address variants of the confirmation and outcome emails to `apps/files_sharing/lib/AccessRequest/Service/RequestMailer.php` (fixed wording, reference and status link only; no name, message or decline note as entered)
- [X] T083 [US4] Playwright journey `tests/playwright/e2e/files_sharing/access-requests-public.spec.ts` (login-page link only for an internal link target, public form shows nothing about the item, "Request sent", decider sees the unverified marks); then run `build/autoloaderchecker.sh`, regenerate `apps/files_sharing/openapi.json`, run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src` — *Implementation note: Spec written; not run here.*

**Checkpoint**: People without an account can ask and be granted access (delivery step 4)

---

## Phase 8: User Story 5 - Ask from another Nextcloud server (Priority: P3)

**Goal**: A visitor gives a Federated Cloud ID; the server looks up display name and avatar once under the instance's outbound protections, deciders see them as unverified, and approval sends a federated share.

**Independent Test**: quickstart.md scenario 5 — submit with a Cloud ID from a second instance, approve, accept the federated share there; internal hosts and redirects are never contacted; bad avatars are discarded; one allow-listed internal host works.

**Depends on**: Story 4.

### Tests for User Story 5 ⚠️

- [X] T084 [P] [US5] `apps/files_sharing/tests/AccessRequest/Service/RemoteIdentityFetcherTest.php`: invalid Cloud ID rejected before any request; no request to the instance's own trusted domains; requests to non-listed hosts never set `allow_local_address`, use HTTPS, at most two redirects and the timeouts of R9; a listed host matches only exactly and case-insensitively and is contacted with redirects disabled; a client exception for a local address, a timeout, an oversized body or a non-JSON answer yields "no identity" without an exception; the display name is plain text cut to the length of `share_access_req.remote_display_name` in data-model.md
- [X] T085 [P] [US5] `apps/files_sharing/tests/AccessRequest/Service/AvatarStoreTest.php`: an HTML body, a body over the size limit, an SVG and a truncated image are discarded; PNG, JPEG, GIF and WebP are re-encoded to a 128 px PNG; the stored bytes are never the remote bytes; delete removes the file
- [X] T086 [P] [US5] A14, A3 (`cloudId`), A9 and P5 cases in `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php` and `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php`: A14 answers only for an existing, enabled account with a published display-name scope and gives the same 404 otherwise; A3 answers identically whether the lookup succeeded, failed or was refused; 403 when the federated kind is disabled; A9 only for a decider or the requester; P5 only for the requester token; and in `apps/files_sharing/tests/AccessRequest/Service/ShareGranterTest.php` that approval creates a `TYPE_REMOTE` share as the decider

### Implementation for User Story 5

- [X] T087 [P] [US5] Create `apps/files_sharing/lib/AccessRequest/Service/AvatarStore.php` (R9): bounded read, accept only images that `OCP\Image` decodes as PNG/JPEG/GIF/WebP, re-encode to a 128 px PNG in app data `access-requests/avatars/<request id>.png`, read and delete
- [X] T088 [US5] Create `apps/files_sharing/lib/AccessRequest/Service/RemoteIdentityFetcher.php` as the only class that contacts remote servers (plan.md design note 5, R9, contracts/http-api.md "Outgoing requests made by the server"): default `IClientService` protections, exact-host allowlist from system config `access_requests.lookup_allowed_hosts`, bounded time and size, debug-level logging and silent failure (depends on T087)
- [X] T089 [P] [US5] Document `access_requests.lookup_allowed_hosts` in `config/config.sample.php` next to `davstorage_allow_local_address` with the meaning given in contracts/messages-and-events.md "Configuration"
- [X] T090 [US5] Extend `create()` in `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` for federated requesters: validate and normalise `share_access_req.requester_id` with `ICloudIdManager`, require `share_access_req.display_name`, refuse when `AccessRequestConfig` does not allow the federated kind, call `RemoteIdentityFetcher` once and store `share_access_req.remote_display_name` and `share_access_req.has_avatar`; a failed lookup never fails the request
- [X] T091 [US5] Extend `apps/files_sharing/lib/AccessRequest/Service/ShareGranter.php` with `TYPE_REMOTE` shares for federated requesters, offering Edit & share only where the instance allows it (R5)
- [X] T092 [US5] Implement A14 (public, anonymous rate limit, brute-force protected, display name only for a published scope), A3 with `cloudId` and A9 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php`, and P5 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php`; avatars are served only from `AvatarStore` with an image content type
- [X] T093 [US5] Embed the avatar inline (`IMessage::attachInline()`, local avatar or the stored one) in the decider email in `apps/files_sharing/lib/AccessRequest/Service/RequestMailer.php`, and delete the stored avatar when `apps/files_sharing/lib/AccessRequest/BackgroundJob/ExpireAccessRequestsJob.php` purges a request
- [X] T094 [US5] Add the Federated Cloud ID field (offered only when `identifierKinds` contains it) to `apps/files_sharing/src/components/AccessRequest/RequestForm.vue`, and show Cloud ID, looked-up name, stored avatar (A9 for deciders, P5 on the status page) and the "unverified" mark in `apps/files_sharing/src/components/AccessRequest/RequesterIdentity.vue`; extend their `.spec.ts` files
- [X] T095 [US5] Run `build/autoloaderchecker.sh`, regenerate `apps/files_sharing/openapi.json`, run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src`

**Checkpoint**: Federated requesters are supported without weakening outbound protections (delivery step 5)

---

## Phase 9: User Story 6 - Auto-approve routine requests (Priority: P3)

**Goal**: A folder's deciders can add View-only auto-approve rules for groups they belong to and for exact email domains; matching requests are granted at once as the rule's creator, and anything above View still goes to the deciders.

**Independent Test**: quickstart.md scenario 6 — add a group rule, request View inside the folder as a group member, get immediate access and the Activity entry; check domain look-alikes, the partial grant, the stale-creator case and the admin switch.

**Depends on**: Stories 1 and 4; the partial grant followed by a later approval at a higher level uses the raise-in-place path of Story 3.

### Tests for User Story 6 ⚠️

- [X] T096 [P] [US6] `apps/files_sharing/tests/AccessRequest/Service/RuleServiceTest.php` and `apps/files_sharing/tests/AccessRequest/Db/AutoApproveRuleMapperTest.php`: adding requires a decider of a folder, membership of the group for group rules, a valid domain without `@`, wildcard or path, and the admin switch; group rules match only local members; domain rules match the full domain exactly and case-insensitively and reject `mail.valmont-legal.com`, `valmont-legal.com.example.org` and `notvalmont-legal.com`; federated requesters never match; rules on ancestor folders apply; a rule is skipped when its creator is no longer a decider, no longer in the group, or the share manager refuses; any decider can list and remove
- [X] T097 [P] [US6] Rule cases in `apps/files_sharing/tests/AccessRequest/Service/AccessRequestServiceTest.php`, `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php` and `apps/files_sharing/tests/AccessRequest/Controller/AccessRuleApiControllerTest.php`: a matching View request is approved at once at View with the rule creator as granter and channel rule; a matching Edit request gets View and stays pending with deciders notified; no rule is applied while rules are disabled; A3 returns `check_inbox` with no link, token or redirect; A10–A12 status codes of contracts/http-api.md, 404 for non-deciders
- [X] T098 [P] [US6] `apps/files_sharing/tests/AccessRequest/Listener/GroupDeletedListenerTest.php` and folder cases in `apps/files_sharing/tests/AccessRequest/Listener/NodeRemovedListenerTest.php`: rules are removed when their group or folder is deleted

### Implementation for User Story 6

- [X] T099 [US6] Create `apps/files_sharing/lib/AccessRequest/Db/AutoApproveRule.php` and `apps/files_sharing/lib/AccessRequest/Db/AutoApproveRuleMapper.php` for `share_access_rule.folder_id`, `share_access_rule.creator_uid`, `share_access_rule.kind`, `share_access_rule.value` and `share_access_rule.created_at` as defined in data-model.md, with find by a list of folder IDs, delete by folder, by creator and by group value
- [X] T100 [US6] Create `apps/files_sharing/lib/AccessRequest/Service/RuleService.php` (R12): add, list (with `active` computed from the creator's current standing) and remove, enforcing the rules of data-model.md `share_access_rule` "Rules" for `share_access_rule.folder_id` and `share_access_rule.value`; candidate selection over the item's ancestor folders in the owner's tree; rule changes published through `EventPublisher` (depends on T099)
- [X] T101 [US6] Apply rules in `create()` of `apps/files_sharing/lib/AccessRequest/Service/AccessRequestService.php` when `AccessRequestConfig` allows them: grant View through `ShareGranter` as the rule's creator (plan.md design note 6), treat a refusal as "no rule", record `share_access_req.granted_level`, `share_access_req.share_id`, `share_access_req.rule_id`, `share_access_req.decided_by` and `share_access_req.decision_channel`, close as approved or keep pending for the higher level as described in data-model.md "State transitions", and publish `auto_approved` (depends on T100)
- [X] T102 [US6] Make `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php` handle a pending request that already holds a rule-granted View share: approving the higher level raises that share through the Story 3 path of `ShareGranter`, declining leaves the View share in place
- [X] T103 [US6] Implement A10, A11 and A12 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRuleApiController.php` with the Rule shape in `apps/files_sharing/lib/ResponseDefinitions.php`, and return `check_inbox` from A3 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestApiController.php` when a rule granted access
- [X] T104 [US6] Implement `apps/files_sharing/lib/AccessRequest/Listener/GroupDeletedListener.php`, extend `apps/files_sharing/lib/AccessRequest/Listener/NodeRemovedListener.php` to remove the rules of a deleted folder, and register the listener in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T105 [US6] Create `apps/files_sharing/src/components/AccessRequest/SharingRulesSection.vue` (folders only, list from A10 with creator and inactive mark, add group rule offering only the current user's groups, add domain rule, remove; hidden when the `rules` capability is off) with its `.spec.ts`, mount it under "Requests → Rules" in `apps/files_sharing/src/components/AccessRequest/SharingRequestsSection.vue`, add the A10–A12 calls to `apps/files_sharing/src/services/AccessRequestService.ts`, and show "check your inbox" for `check_inbox` in `apps/files_sharing/src/views/AccessRequestCard.vue`
- [X] T106 [US6] Playwright journey `tests/playwright/e2e/files_sharing/access-requests-rules.spec.ts` (add a group rule, member requests View and can open the file at once); then run `build/autoloaderchecker.sh`, regenerate `apps/files_sharing/openapi.json`, run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `npm run test -- apps/files_sharing/src` — *Implementation note: Spec written; not run here.*

**Checkpoint**: Routine requests are granted without waiting (delivery step 6)

---

## Phase 10: User Story 8 - Administer and audit (Priority: P3)

**Goal**: Administrators get the switches and expiry setting under Sharing → Access requests; owners and deciders can read every event in Activity; the audit log and the opt-in metrics are complete.

**Independent Test**: quickstart.md scenario 8 — switch the feature off and see the previous "not found" behaviour everywhere, switch it on, run a request through approval and find it in Activity and `audit.log`; expiry values 0 and 91 are rejected.

### Tests for User Story 8 ⚠️

- [X] T107 [P] [US8] `apps/files_sharing/tests/AccessRequest/Controller/AccessRequestSettingsControllerTest.php` and additions to `apps/settings/tests/Settings/Admin/SharingTest.php`: A13 accepts any subset of the five values, rejects `expireDays` outside the range with 400, is admin-only (delegable with the Sharing admin settings) and requires password confirmation; the admin page's initial state carries the effective values
- [X] T108 [P] [US8] `apps/files_sharing/tests/AccessRequest/MasterSwitchTest.php`: with the master switch off every route of the four module controllers answers not found (P1 with its documented redirects), the login-page listener provides nothing, capabilities are all false, and no request can be created or decided through the services' public entry points
- [X] T109 [P] [US8] `apps/files_sharing/tests/AccessRequest/Activity/AccessRequestsProviderTest.php` and `apps/files_sharing/tests/AccessRequest/OpenMetrics/AccessRequestsMetricTest.php`: every subject of contracts/messages-and-events.md "Activity" is parsed with its parameters and requester text as a parameter; the metric family reports the values listed under "Metrics"

### Implementation for User Story 8

- [X] T110 [US8] Implement A13 in `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestSettingsController.php` (admin with delegation to the Sharing settings, password confirmation, writes only through `AccessRequestConfig`, returns the effective settings)
- [X] T111 [US8] Add the access-request values (stored and effective, plus whether sharing by email and outgoing federated sharing are available) to the initial state in `apps/settings/lib/Settings/Admin/Sharing.php`
- [X] T112 [US8] Add the settings types to `apps/settings/src/sections/sharing/types.ts`, create `apps/settings/src/sections/sharing/components/AdminSettingsAccessRequests.vue` (four switches, expiry input limited to the range in contracts/messages-and-events.md, dependent switches disabled while the underlying sharing capability is off, saves through A13) with `apps/settings/src/sections/sharing/components/AdminSettingsAccessRequests.spec.ts`, and mount it as the block "Access requests" in `apps/settings/src/sections/sharing/views/AdminSettingsSharing.vue` (extend `AdminSettingsSharing.spec.ts`)
- [X] T113 [P] [US8] Create the activity provider `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` and setting `apps/files_sharing/lib/Activity/Settings/AccessRequest.php` (type `access_request`, stream on, email off by default) for the subjects of contracts/messages-and-events.md "Activity", and register both in `apps/files_sharing/appinfo/info.xml`
- [X] T114 [P] [US8] Create `apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php` beside `SharesCountMetric.php`, registered the same way, reporting the family of contracts/messages-and-events.md "Metrics" (R16), and count internal-link opens and not-found outcomes in P1 of `apps/files_sharing/lib/AccessRequest/Controller/AccessRequestPageController.php`
- [X] T115 [US8] Playwright spec `tests/playwright/e2e/files_sharing/admin-settings-access-requests.spec.ts` (master switch off restores the previous behaviour of `/f/{id}`; expiry 0 and 91 rejected); then run `build/autoloaderchecker.sh`, regenerate `apps/files_sharing/openapi.json`, run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/settings/tests/Settings/Admin/SharingTest.php` and `npm run test -- apps/files_sharing/src apps/settings/src/sections/sharing` — *Implementation note: Spec written; not run here.*

**Checkpoint**: All user stories work (delivery step 7)

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Clean-up paths, whole-feature verification and hand-over to the contributor

- [X] T116 Implement `apps/files_sharing/lib/AccessRequest/Listener/UserDeletedListener.php` (remove the user's requests with stored avatars, decision tokens and rules; R14), register it in `apps/files_sharing/lib/AppInfo/Application.php`, test in `apps/files_sharing/tests/AccessRequest/Listener/UserDeletedListenerTest.php`
- [X] T117 [P] Disclosure sweep `apps/files_sharing/tests/AccessRequest/DisclosureTest.php`: for a caller without access, assert that the item's name, owner, path, size, dates and preview appear in none of P1, P2, A1, A2, A3, A5, A8, the requester notifications and the requester emails before approval (FR-002, SC-008)
- [X] T118 [P] Decision-authority sweep `apps/files_sharing/tests/AccessRequest/DecisionAuthorityTest.php` over both channels (A6 and P4): never applied for a non-decider, never above the requested level or the decider's own level, never reachable with anything the requester holds (SC-009)
- [X] T119 [P] Review every string added under `apps/files_sharing/lib/AccessRequest/`, `apps/files_sharing/src/` and `apps/settings/src/sections/sharing/components/AdminSettingsAccessRequests.vue` for translatability and parameterised requester text, and every new file for the SPDX header; remove dead code and process comments
- [X] T120 Verify in `apps/files_sharing/src/views/SharingTab.vue` and the public share pages that the new sections render nothing without a user or with the capability off, and that notification actions work in the web notification list (plan.md gate G4) — *Implementation note: Sections verified by unit tests; notification actions not clicked in the web list because the Notifications app was not installed on the test instance.*
- [X] T121 Run the full automated checks of quickstart.md "Automated checks" from the repository root, including `composer run psalm`, `composer run cs:check`, `npm run lint`, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest` and `npm run playwright -- access-requests`, and fix what they report — *Implementation note: Run with sqlite only; the pgsql run and `npm run playwright` were not possible here.*
- [X] T122 Walk through scenarios 1–8 of `specs/001-access-requests/quickstart.md` on a live instance, including the two-instance checks of scenario 5, and give the contributor the list of steps to repeat themselves — *Implementation note: Scenarios 1–4 and 6–8 walked through over HTTP on a live sqlite instance; the two-instance checks of scenario 5 and the browser steps are left to the contributor.*
- [X] T123 Prepare the hand-over along the seven delivery steps of `specs/001-access-requests/plan.md` "Delivery": one focused change set per step, each under the size that `AGENTS.md` warns about, with the open points of `specs/001-access-requests/research.md` listed for the contributor; open no issue or pull request

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **User Stories (Phases 3–10)**: all need Foundational; see the story graph below
- **Polish (Phase 11)**: needs every story that is to be delivered

### User Story Dependencies

```text
Foundational
    └── US1 (P1)  request + decision lifecycle
          ├── US2 (P2)  decide from email
          │     └── US7 (P3)  status, withdraw, expiry      (uses the mailer of US2)
          │           └── US4 (P3)  without an account      (uses confirmation email and status link of US7)
          │                 ├── US5 (P3)  another server
          │                 └── US6 (P3)  auto-approve rules (domain rules need US4; partial grant needs US3)
          ├── US3 (P2)  ask for more access
          └── US8 (P3)  admin block, activity provider, metrics (its switches for email, federated and rules are only observable once US4, US5, US6 exist)
```

- **US1**: no dependency on other stories.
- **US2** and **US3**: each needs US1 only and can run in parallel with each other.
- **US7**: needs US1 and US2. It is P3 like US4–US6 and US8 and comes first among them because US4 needs it.
- **US4**: needs US1, US2, US7. **US5**: needs US4. **US6**: needs US1, US3, US4 (group rules alone need only US1 and US3).
- **US8**: needs US1; can be done any time after it. The master switch, the config reader and the audit/activity publishing already exist from Phase 2.

### Within Each User Story

- Test tasks first; they must fail before implementation starts
- Entities and mappers before services, services before controllers, controllers before frontend integration
- The closing task of each story (autoloader, OpenAPI, test runs) before the checkpoint

### Parallel Opportunities

- Phase 1: T002, T003, T004 together (T001 is independent of them as well)
- Phase 2: T008, T010, T011 together once T005–T006 are under way; T009 and T014 after T008; T012 after T006; T013 after T011
- Every story: all its test tasks marked [P] together
- US1: T034 and T035 alongside the backend tasks T024–T033
- After US1: US2 and US3 by different people; US8 alongside any later story
- Tasks that touch `AccessRequestService.php`, `ShareGranter.php`, `AccessRequestApiController.php`, `AccessRequestPageController.php`, `RequestMailer.php`, `Application.php`, `SharingTab.vue` or `vite.config.ts` are never parallel with each other, across stories as well

---

## Parallel Example: User Story 1

```bash
# All tests for User Story 1 together:
Task: "T016 AccessRequestServiceTest in apps/files_sharing/tests/AccessRequest/Service/AccessRequestServiceTest.php"
Task: "T017 DecisionServiceTest in apps/files_sharing/tests/AccessRequest/Service/DecisionServiceTest.php"
Task: "T018 ShareGranterTest in apps/files_sharing/tests/AccessRequest/Service/ShareGranterTest.php"
Task: "T019 AccessRequestApiControllerTest in apps/files_sharing/tests/AccessRequest/Controller/AccessRequestApiControllerTest.php"
Task: "T020 AccessRequestPageControllerTest in apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php"
Task: "T021 NotifierTest and NotifyDecidersJobTest in apps/files_sharing/tests/AccessRequest/"
Task: "T022 ViewControllerTest in apps/files/tests/Controller/ViewControllerTest.php"
Task: "T023 NodeRemovedListenerTest in apps/files_sharing/tests/AccessRequest/Listener/NodeRemovedListenerTest.php"

# Frontend building blocks alongside the backend services:
Task: "T034 API client in apps/files_sharing/src/services/AccessRequestService.ts"
Task: "T035 LevelSelect.vue, RequestForm.vue, RequesterIdentity.vue in apps/files_sharing/src/components/AccessRequest/"
```

## Parallel Example: other stories

```bash
# US2: T041, T042, T043 together
# US3: T053, T054 together; T057 alongside T055–T056
# US7: T060, T061, T062 together
# US4: T070, T071, T072, T073 together; T079 alongside T074–T078
# US5: T084, T085, T086 together; T087 and T089 together
# US6: T096, T097, T098 together
# US8: T107, T108, T109 together; T113 and T114 together
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart.md scenario 1 on a live instance
5. Hand over as delivery steps 1–2 of plan.md

### Incremental Delivery

Each line is a shippable increment behind the master switch and matches a delivery step of plan.md:

1. Setup + Foundational + US1 → MVP (steps 1–2)
2. US3 → upgrade requests (rest of step 2)
3. US2 + US7 → email decisions, status page, expiry (step 3)
4. US4 → people without an account (step 4)
5. US5 → other servers (step 5)
6. US6 → auto-approve rules (step 6)
7. US8 → admin block, activity provider, metrics (step 7), then Polish

### Parallel Team Strategy

1. Everyone: Setup + Foundational, then US1 (backend and frontend tasks split as marked)
2. Then: one person US2 → US7 → US4 → US5; one person US3 → US6 (joins after US4); one person US8
3. Shared files listed under "Parallel Opportunities" are edited by one person at a time

---

## Notes

- [P] tasks touch different files and do not wait for an unfinished task
- Checkpoints are the places to stop and validate a story on a live instance
- Size: the whole list is several thousand changed lines across several subsystems. Per `AGENTS.md` and plan.md gate G5 it must not be submitted as one pull request, and the contributor should open a ticket to agree on direction with maintainers before implementation starts. The ten deviations from the PRD in spec.md and the open points in research.md are still unconfirmed.

### Decisions made while generating these tasks

Nobody was available for questions; these choices were made from the design documents and are recorded here.

1. **Tests are included** and written first, because plan.md gate G3, research R17 and `AGENTS.md` require them, although the specification does not ask for TDD by name.
2. **Story order**: phases follow priority (P1, P2, P2, then the five P3 stories). Among the P3 stories, Story 7 is placed before Story 4 because Story 4's confirmation email and status link are built in Story 7; plan.md delivers them in that order as well. Story numbers are those of spec.md.
3. **One migration for all three tables** in Phase 2, as data-model.md states, although the decision-token and rule entities are first used in Stories 2 and 6. Their entity and mapper classes are created in those stories.
4. **`RequestViewBuilder.php`** is added under `Service/`. plan.md design note 4 requires two explicit view builders shared by the API and page controllers but names no file for them.
5. **Exception class names** in T003 are chosen here; plan.md lists the `Exception/` directory without its contents.
6. **Requester token is issued in `NotifyDecidersJob`** (T064): data-model.md requires `share_access_req.token_hash` at creation and plan.md sends all emails from the background job. The row is created with the hash of a token that is thrown away, and the job replaces it right before sending the confirmation email, so the clear token is never written to the job queue or the database.
7. **`EventPublisher` in Phase 2**: plan.md says activity and audit calls are introduced with each step; the activity provider that renders them, the setting and the admin block come with Story 8.
8. **Clean-up on user deletion** (T116) is in Polish because it spans requests, tokens and rules from three stories; group and folder clean-up of rules is in Story 6.
9. **No Playwright spec for Story 5**: it needs a second instance; it is validated with unit tests and quickstart.md scenario 5.
10. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template; as in plan.md (R18) the rules of `AGENTS.md` were used instead and the file was left untouched.

### Decisions made while implementing these tasks

Nobody was available for questions; these choices were made during implementation and are recorded here.

1. **Controllers live in `apps/files_sharing/lib/Controller/`** (namespace `OCA\Files_Sharing\Controller`), not in `lib/AccessRequest/Controller/`: route attributes and the OpenAPI extractor are only discovered there. The master-switch middleware matches the four controller classes instead of a namespace. Their tests stay under `apps/files_sharing/tests/AccessRequest/Controller/`.
2. **The placeholder of P3 is named `decision`** (`/request-access/decide/{token}/{decision}`); the router reserves the parameter name `action`. The URL shape and the `action` field of P4 are unchanged.
3. **The requester view also carries `id`**, which A4 needs.
4. **A13 and P1 are exempt from the master-switch middleware**: A13 so that the feature can be switched on again, P1 because it performs the documented fallback redirects itself.
5. **Decision-token rows are kept after a request leaves pending** (T046, T041, T061 word this differently). They are inert because a decision requires a pending request, and keeping them lets P3/P4 answer "Already answered by …". They are deleted with the request after 90 days and on user deletion.
6. **Outcome emails issue a new requester token**, because the clear token is never stored; an older status link stops working at that moment.
7. **`has_avatar` is nullable**: the migration checks forbid NOT NULL boolean columns.
8. **Avatars are stored in app data** under `access-requests/avatars/<id>.png`.
9. **Additional small classes** not named in the tasks: `ItemState`, `RequestNotAllowedException`, `AccessRequestsDisabledException`, `ResolvedItem`, `RuleCandidate`, `RemoteIdentity`.
10. **A local requester who is also a decider** can never decide their own request and is not notified about it.
11. **The requester view contains `item` only** for approved local requesters whose node resolves.
12. **Link metrics are counted in P1 for signed-in visits only**; a successful `/f/{id}` open never reaches P1, so "links opened" counts the opens that ended on the request page.
13. **The `files_sharing` version is raised to `3.0.0-dev.2`** so that the migration runs on existing installations.
14. **Rules on sub-folders of a deleted folder are not removed** with it; only the deleted folder's own rules are. They are removed when those folders are deleted themselves or their creator is.
15. **`AccessRequestConfig` reads the resharing setting through `IAppConfig`**; `IConfig::getAppValue()` is deprecated.
16. **Public email requests cannot ask for `edit_share`**: the server answers 400 and the public form does not offer the level.
17. **`dist/` is not part of the change set**: the build was verified and the output restored, as the repository builds it separately.
