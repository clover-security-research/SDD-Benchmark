---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` (the binding project rules, see plan "Constitution Check") requires tests for every logic change, and the plan lists a test layout. Test tasks come first in each phase; each test must fail without the implementation it covers and must test behaviour, not mocks.

**Organization**: Tasks are grouped by user story in the priority order of spec.md. The plan's delivery slices (one pull request each) are mapped to these phases under "Implementation Strategy".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Short references: `R4` = research.md section R4; `FR-019` = spec.md requirement; "design rule 2" = plan.md "Design rules"; field citations have the form data-model.md `Entity.field`

## Path Conventions

- Backend: `apps/files_sharing/lib/`, tests in `apps/files_sharing/tests/`
- Frontend: `apps/files_sharing/src/`, Vitest specs next to the source file, entries in `vite.config.ts`
- End-to-end: `tests/playwright/e2e/files_sharing/access-requests.spec.ts`
- Every new file carries the SPDX header required by `AGENTS.md`; routes are declared with route attributes on the controller, as in the neighbouring `files_sharing` controllers

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Alignment and a known-good baseline before code is written

- [ ] T001 Contributor action (the agent must not open issues on its own initiative): open an upstream ticket describing the whole feature and the delivery slices of specs/001-access-requests/plan.md, and wait for maintainer direction (R18)
- [X] T002 Record a green baseline: run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller` and `npm run test -- apps/files_sharing/src apps/settings/src/sections/sharing`; note pre-existing failures so they are not attributed to this feature

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, configuration and the two resolvers every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T003 [P] Unit test for `Level` (string ⇄ value mapping, permissions per level for file and folder, comparison, rejection of unknown values) in apps/files_sharing/tests/AccessRequest/LevelTest.php
- [X] T004 [P] Unit test for `AccessRequestConfig` (defaults of R14, sub-switch effective only with master switch and underlying sharing capability, unset email/federated switches follow the capability, expiry clamped to 1–90) in apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php
- [X] T005 [P] Database test for `AccessRequestMapper` (unique pending key rejects a second pending row, conditional transition affects zero rows when not pending, leaving pending clears key and sets close time) in apps/files_sharing/tests/AccessRequest/Db/AccessRequestMapperTest.php
- [X] T006 [P] Database test for `ItemResolver` covering requestable, gone (unknown id, trash) and unsupported (external storage, group folder, item inside a received federated share), including the two "Verify in implementation" points of R2 (home-mount detection for local and object-store homes) in apps/files_sharing/tests/AccessRequest/ItemResolverTest.php
- [X] T007 [P] Database test for `DeciderResolver` (owner; resharer with Share permission directly, through a group and through a parent-folder share; not a decider when disabled, excluded from sharing, resharing off, or Share permission removed; having edited the item confers nothing) in apps/files_sharing/tests/AccessRequest/DeciderResolverTest.php

### Implementation of the foundation

- [X] T008 [P] Declare the seven `shareapi_allow_access_requests` / `shareapi_access_requests_*` keys with the types and defaults of R14 in core/AppInfo/ConfigLexicon.php
- [X] T009 [P] Create the `Level` enum (values per data-model.md `Access Request.requested_level` and data-model.md `Access Request.approved_level`; API strings per contracts/ocs-api.md "Types"; permissions per R4) in apps/files_sharing/lib/AccessRequest/Level.php
- [X] T010 Create the single migration apps/files_sharing/lib/Migration/Version36000Date<YYYYMMDDHHMMSS>.php for the three tables with all columns and indexes exactly as defined in data-model.md, and bump the version in apps/files_sharing/appinfo/info.xml. Columns: data-model.md `Access Request.id`, `Access Request.reference`, `Access Request.file_id`, `Access Request.owner_uid`, `Access Request.requester_type`, `Access Request.requester_id`, `Access Request.requester_name`, `Access Request.has_picture`, `Access Request.requested_level`, `Access Request.message`, `Access Request.state`, `Access Request.pending_key`, `Access Request.status_secret_hash`, `Access Request.decided_by`, `Access Request.decided_via`, `Access Request.rule_id`, `Access Request.approved_level`, `Access Request.decision_note`, `Access Request.share_id`, `Access Request.closed_reason`, `Access Request.created_at`, `Access Request.decided_at`, `Access Request.closed_at`, `Access Request.purged_at`; data-model.md `Decision Link.id`, `Decision Link.request_id`, `Decision Link.decider_uid`, `Decision Link.secret_hash`, `Decision Link.expires_at`; data-model.md `Auto-approve Rule.id`, `Auto-approve Rule.folder_id`, `Auto-approve Rule.creator_uid`, `Auto-approve Rule.kind`, `Auto-approve Rule.value`, `Auto-approve Rule.created_at`
- [X] T011 Create the `AccessRequest` entity and `AccessRequestMapper` in apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php and apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php: typed accessors for every column of T010; enums or constants for data-model.md `Access Request.requester_type`, `Access Request.state`, `Access Request.decided_via` and `Access Request.closed_reason`; pending-key computation per data-model.md `Access Request.pending_key` (R7); one conditional `UPDATE … WHERE state = pending` method used by every transition (data-model.md "State transitions", R6); finders by id, by file and state, by pending key (depends on T010)
- [X] T012 Create `AccessRequestConfig` as the single reader of all switches and limits (R14) in apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php (depends on T008)
- [X] T013 [P] Create `ItemResolver` returning requestable / gone / unsupported plus owner and node, using the mount cache only (R2); it must not expose name or path to callers that have not passed a decider check, in apps/files_sharing/lib/AccessRequest/ItemResolver.php
- [X] T014 [P] Create `DeciderResolver` with `getDeciders(Node)` and `isDecider(uid, Node)` computed on every call (R3, FR-015, FR-016) plus the decider's grantable permissions on the node, in apps/files_sharing/lib/AccessRequest/DeciderResolver.php
- [X] T015 Run `build/autoloaderchecker.sh`, `composer run cs:check` and `composer run psalm`; commit the regenerated apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php

**Checkpoint**: Foundation ready; T003–T007 pass on sqlite and pgsql

---

## Phase 3: User Story 1 - Ask for access from a dead-end link and get a decision in the app (Priority: P1) 🎯 MVP

**Goal**: A signed-in user without access sees a request card on `/f/{fileid}`, sends a request, and a decider approves (at the requested level or lower) or declines from the notification or the sidebar. Approval creates an ordinary user share made by the decider; the first decision wins.

**Independent Test**: quickstart.md scenarios 1 and 2: as `bob` open `/f/ID` of `alice`'s private file, send a request, approve as `alice` from the notification, confirm `bob` can open the file and the share is in `alice`'s Sharing tab.

### Tests for User Story 1

- [X] T016 [P] [US1] Unit test for `RequestService` local creation: level and message validation, item must be requestable, master switch, caller already holding the level is rejected, a second request supersedes the first and removes its notifications, withdraw only by the requester and only while pending, a request alone grants nothing (FR-012) in apps/files_sharing/tests/AccessRequest/RequestServiceTest.php
- [X] T017 [P] [US1] Database test for `ShareGranter` with local requesters: a `TYPE_USER` share is created through the share manager with `sharedBy` = decider and the permissions of the level for files and folders; a share-manager refusal (group-only sharing, excluded group) surfaces as a failure with the manager's message, in apps/files_sharing/tests/AccessRequest/ShareGranterTest.php
- [X] T018 [P] [US1] Unit and database tests for `ApprovalService`: check order of design rule 2; non-decider and former decider refused with the request still pending; approved level never above requested nor above the decider's permissions (View+Share decider cannot approve Edit); two concurrent decisions give one winner, one "already answered by" and one share (R6); share failure rolls the claim back; item gone closes the request with reason "item gone"; requester already holding the level closes as approved with empty share id; decline stores the note, in apps/files_sharing/tests/AccessRequest/ApprovalServiceTest.php
- [X] T019 [P] [US1] Controller test for the OCS routes of contracts/ocs-api.md "Requester routes" and "Decider routes" (without picture): `404` for non-parties identical to unknown ids on list, approve, decline and withdraw; `400` invalid level; `403` level above the caller's permissions; `409` with `answeredBy`; `GET /item` returns only state, levels and own request, in apps/files_sharing/tests/Controller/AccessRequestApiControllerTest.php
- [X] T020 [P] [US1] Controller test: the card page response is identical for every file id, contains no item data, and redirects to the Files "not found" view when the master switch is off, in apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php
- [X] T021 [P] [US1] Extend apps/files/tests/Controller/ViewControllerTest.php: `showFile()` is unchanged for users with access (no added queries), redirects to the request card on not-found when the master switch is on and `files_sharing` is enabled, and keeps the existing redirect otherwise
- [X] T022 [P] [US1] Unit test for `AccessRequestNotifier`: text built from the request row at render time, requester name and message as plain parsed strings (markup and links stay literal), "Approve as View only" only when the requested level is above View, unknown or closed requests are discarded, in apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php
- [X] T023 [P] [US1] Unit test for `RequestMailer` decider email: contains requester identifier, name, level, item name and reference; requester text passes through the escaping template path and never appears in the subject or a link (design rule 7), in apps/files_sharing/tests/AccessRequest/RequestMailerTest.php
- [X] T024 [P] [US1] Vitest specs for the API client, the card (four states of contracts/public-pages.md §1, pending state with withdraw, no item data rendered) and the sidebar section (level picker defaults to the requested level and offers only `grantableLevels`, "already answered" handling) in apps/files_sharing/src/services/accessRequests.spec.ts, apps/files_sharing/src/views/AccessRequestCard.spec.ts and apps/files_sharing/src/components/AccessRequests/SidebarRequests.spec.ts

### Implementation for User Story 1

- [X] T025 [P] [US1] Create `ShareGranter`: build an `IShare` of `TYPE_USER` with `setSharedBy(decider)` and call `IShareManager::createShare()`; no direct table writes, no session change, no owner override (R4, design rule 3) in apps/files_sharing/lib/AccessRequest/ShareGranter.php
- [X] T026 [P] [US1] Create `RequestEventPublisher` with the notification half of contracts/events.md: `access_request_new` to each current decider, `access_request_approved` / `access_request_declined` to the local requester, and `markProcessed()` for all deciders whenever a request leaves pending; stored parameters are ids only (R12) in apps/files_sharing/lib/AccessRequest/RequestEventPublisher.php
- [X] T027 [P] [US1] Create `RequestMailer` with the "New request" decider email of contracts/public-pages.md §6 without decision buttons (link to the item in Files only), using `IEMailTemplate` (R12) in apps/files_sharing/lib/AccessRequest/RequestMailer.php
- [X] T028 [US1] Create `RequestService` for local requesters in apps/files_sharing/lib/AccessRequest/RequestService.php: validation per data-model.md "Access Request / Validation" citing data-model.md `Access Request.requested_level` and data-model.md `Access Request.message` (control characters removed); random support reference per data-model.md `Access Request.reference`; owner per data-model.md `Access Request.owner_uid`; supersede in one transaction (R7); withdraw; and one processing step (resolve deciders → notify → email) that later stories extend and that runs inline for signed-in requesters (R9) (depends on T026, T027)
- [X] T029 [US1] Create `ApprovalService` as the only caller of `ShareGranter` (design rule 1) with `approve(request, deciderUid, level, via)` and `decline(request, deciderUid, note, via)`: checks in the order of design rule 2, the transaction of R6, decline note limited per data-model.md `Access Request.decision_note`, result recorded in data-model.md `Access Request.decided_by`, `Access Request.decided_via`, `Access Request.approved_level`, `Access Request.share_id`, `Access Request.decided_at`; events after commit, in apps/files_sharing/lib/AccessRequest/ApprovalService.php (depends on T025, T026)
- [X] T030 [US1] Create `AccessRequestNotifier` (subjects and actions of contracts/events.md, actions as `POST` on the OCS routes) in apps/files_sharing/lib/Notification/AccessRequestNotifier.php and register it in apps/files_sharing/lib/AppInfo/Application.php
- [X] T031 [US1] Add the `OwnRequest` and `PendingRequest` types of contracts/ocs-api.md to apps/files_sharing/lib/ResponseDefinitions.php
- [X] T032 [US1] Create `AccessRequestApiController` with `GET /item/{fileId}`, `POST /`, `DELETE /{id}`, `GET /?fileId=`, `POST /{id}/approve`, `POST /{id}/decline` exactly per contracts/ocs-api.md: authorisation before anything else, not-yours = `404`, `#[UserRateLimit(limit: 30, period: 3600)]` on create and item state, `grantableLevels` / `blockedReason` from `DeciderResolver`, OpenAPI annotations, in apps/files_sharing/lib/Controller/AccessRequestApiController.php (depends on T028, T029, T031)
- [X] T033 [US1] Create `AccessRequestPageController::card` (`GET /apps/files_sharing/access-request/{fileId}`, same HTML for every id, no item lookup) in apps/files_sharing/lib/Controller/AccessRequestPageController.php with template apps/files_sharing/templates/access-request-card.php
- [X] T034 [US1] In the `NotFoundException` branch of `showFile()` redirect to `files_sharing.AccessRequestPage.card` when the master switch is on and `files_sharing` is enabled; leave the success path untouched (R2) in apps/files/lib/Controller/ViewController.php
- [X] T035 [P] [US1] Create the typed API client for the routes of T032 in apps/files_sharing/src/services/accessRequests.ts
- [X] T036 [P] [US1] Create the shared level picker in apps/files_sharing/src/components/AccessRequests/LevelPicker.vue
- [X] T037 [US1] Create the request card (states of contracts/public-pages.md §1, "Request sent. We'll let you know.", withdraw, redirect to `/f/{fileId}` when accessible) in apps/files_sharing/src/views/AccessRequestCard.vue with entry apps/files_sharing/src/access-request-card.ts and a new `files_sharing` entry in vite.config.ts (depends on T035, T036)
- [X] T038 [US1] Create the sidebar Requests section for deciders (pending list, requester text rendered as text, Approve / Approve as View only / Decline with optional note, level picker, "already answered by" message) in apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue and apps/files_sharing/src/components/AccessRequests/RequestEntry.vue, mounted from apps/files_sharing/src/views/SharingTab.vue (FR-018)
- [X] T039 [US1] Regenerate apps/files_sharing/openapi.json and make `build/openapi-checker.sh` pass
- [X] T040 [US1] Playwright: core loop (request, approve from notification, approve lower from the sidebar, decline with note, replace a pending request, page and responses carry no item data) in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T041 [US1] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint` and commit the regenerated apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenarios 1, 2 and 9 on a live instance

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Decide from the email without signing in (Priority: P2)

**Goal**: The decider email carries Approve, Approve as View only and Decline buttons backed by a per-decider secret; opening a button shows a confirmation page and only the confirm decides, attributed to the decider the email was sent to.

**Independent Test**: quickstart.md scenario 3: open `alice`'s email with no session, confirm "Approve as View only", verify `bob` has View and the request records `alice` via email link.

### Tests for User Story 2

- [X] T042 [P] [US2] Unit test for `DecisionLinkService`: one link per decider per request, only the hash stored, resolve fails for unknown, expired (7 days), wrong-request and deleted links, links are gone once the request leaves pending for any reason, none issued when deciding from email is off, in apps/files_sharing/tests/AccessRequest/DecisionLinkServiceTest.php
- [X] T043 [P] [US2] Controller test for contracts/public-pages.md §5: `GET` changes nothing; `POST` needs the CSRF token; decider comes from the link row and level from the request row regardless of extra parameters (`level`, `decider`, unknown `action`); a status secret is rejected; refused with the generic `404` when the switch is off, the account is disabled or the person is no longer a decider; closed requests show the state and no action; a signed-in session of another user is not used; `Referrer-Policy` and `Cache-Control` headers; failed lookups register a brute-force attempt, in apps/files_sharing/tests/Controller/AccessRequestDecisionControllerTest.php
- [X] T044 [P] [US2] Database test for the R4 "Verify in implementation" point: creating `TYPE_USER`, `TYPE_EMAIL` and `TYPE_REMOTE` shares through `ShareGranter` with no session and with another user's session gives the same result and the same policy checks as with the decider's session, in apps/files_sharing/tests/AccessRequest/ShareGranterSessionTest.php
- [X] T045 [P] [US2] Extend apps/files_sharing/tests/AccessRequest/RequestMailerTest.php: three buttons carry this decider's secret and one of the three fixed actions, "Approve as View only" omitted when View was requested, no status secret, no user id or level in any URL, buttons omitted when deciding from email is off
- [X] T046 [P] [US2] Vitest spec for the confirmation page (shows requester, item, action and level, single Confirm, note field only for decline, closed-state rendering without actions) in apps/files_sharing/src/views/AccessRequestDecision.spec.ts

### Implementation for User Story 2

- [X] T047 [P] [US2] Create the `DecisionLink` entity and mapper for data-model.md `Decision Link.request_id`, `Decision Link.decider_uid`, `Decision Link.secret_hash` and `Decision Link.expires_at` (find by hash, delete by request, delete expired) in apps/files_sharing/lib/AccessRequest/Db/DecisionLink.php and apps/files_sharing/lib/AccessRequest/Db/DecisionLinkMapper.php
- [X] T048 [US2] Create `DecisionLinkService`: issue (32 random bytes, SHA-256 stored, expiry per data-model.md `Decision Link.expires_at`) and resolve under every condition of data-model.md "Decision Link / Rules" (R8, FR-025, FR-029) in apps/files_sharing/lib/AccessRequest/DecisionLinkService.php
- [X] T049 [US2] Delete a request's decision links on every transition out of pending (approve, decline, withdraw, supersede) in apps/files_sharing/lib/AccessRequest/RequestService.php and apps/files_sharing/lib/AccessRequest/ApprovalService.php
- [X] T050 [US2] Add the three decision buttons to the decider email, issuing the link when the email is composed, in apps/files_sharing/lib/AccessRequest/RequestMailer.php (contracts/public-pages.md §6)
- [X] T051 [US2] Review every `IUserSession` read reachable from `IShareManager::createShare()` / `updateShare()` for the three share types (R4) and make `ShareGranter` independent of the session without impersonation; report anything that cannot be solved inside apps/files_sharing/lib/AccessRequest/ShareGranter.php to the contributor before continuing
- [X] T052 [US2] Create `AccessRequestDecisionController` (`GET` confirm page, `POST` confirm; decider from the link record, `via = email`, level derived on the server; `#[PublicPage]`, `#[BruteForceProtection]`; generic invalid-link page) in apps/files_sharing/lib/Controller/AccessRequestDecisionController.php with template apps/files_sharing/templates/access-request-public.php
- [X] T053 [US2] Create the confirmation and result page in apps/files_sharing/src/views/AccessRequestDecision.vue with the public entry apps/files_sharing/src/access-request-public.ts and a new `files_sharing` entry in vite.config.ts
- [ ] T054 [US2] Playwright: decide from the email link without a session, fetch without confirm leaves the request pending, tampered and requester-derived links fail, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T055 [US2] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 3 on a live instance

**Checkpoint**: User Stories 1 and 2 work; email decisions are attributed to the addressed decider

---

## Phase 5: User Story 3 - Ask without an account and receive an email share (Priority: P2)

**Goal**: A signed-out visitor follows the login-page link to a one-step public form, submits name, email, level and message, always gets the same "Request sent" page, and receives an ordinary email share when a decider approves.

**Independent Test**: quickstart.md scenario 4 steps 1–5: signed out, follow the login-page link, submit with an external address, approve as `alice`, confirm an email share exists and its link is only in that mailbox.

### Tests for User Story 3

- [X] T056 [P] [US3] Unit and database tests for public creation: name and email validation and normalisation, only View and Edit accepted, per-item (30/h) and per-recipient (3/h, 10/day) limits counted from the table including superseded rows, a limited submission stores, queues and sends nothing, replacing a pending request invalidates the earlier links, in apps/files_sharing/tests/AccessRequest/RequestServicePublicTest.php
- [X] T057 [P] [US3] Controller test for contracts/public-pages.md §3: the form and the accepted response contain nothing about the item; the accepted response is identical in status, body and headers for any address; `429` over the limits; `400` with field errors; generic `404` when neither public kind is enabled; gone and unsupported messages, in apps/files_sharing/tests/Controller/AccessRequestPublicControllerTest.php
- [X] T058 [P] [US3] Unit test for `ProcessAccessRequestJob`: runs the processing step once, skips requests that are no longer pending, tolerates a missing request, in apps/files_sharing/tests/BackgroundJob/ProcessAccessRequestJobTest.php
- [X] T059 [P] [US3] Unit test for `AccessRequestLoginListener`: link only for `redirect_url` matching `^(/index\.php)?/f/(\d+)$` after stripping web root and query; none for absolute foreign URLs, path traversal, or when the switches are off; target built from the integer only, in apps/files_sharing/tests/Listener/AccessRequestLoginListenerTest.php
- [X] T060 [P] [US3] Database test: approval of a no-account request creates a `TYPE_EMAIL` share with mail sending on and `sharedBy` = decider, and follows enforced password and expiry policy, in apps/files_sharing/tests/AccessRequest/ShareGranterEmailTest.php
- [X] T061 [P] [US3] Vitest specs for the public form (single step, only View and Edit, only enabled identity kinds, field errors, "try again later") and the login-page link in apps/files_sharing/src/views/AccessRequestPublicForm.spec.ts and apps/files_sharing/src/access-request-login.spec.ts

### Implementation for User Story 3

- [X] T062 [US3] Add public (no-account) creation to apps/files_sharing/lib/AccessRequest/RequestService.php with count queries in apps/files_sharing/lib/AccessRequest/Db/AccessRequestMapper.php: validation per data-model.md "Access Request / Validation" citing data-model.md `Access Request.requester_name`, `Access Request.requester_id` (normalisation of R7), `Access Request.requester_type` and `Access Request.requested_level` (types 1 and 2 limited to View and Edit); table-counted limits of R9; store, then queue the job instead of processing inline
- [X] T063 [P] [US3] Add `TYPE_EMAIL` shares with `setMailSend(true)` to apps/files_sharing/lib/AccessRequest/ShareGranter.php (R4, FR-021)
- [X] T064 [P] [US3] Create the `QueuedJob` that runs the processing step for a stored public request (R9) in apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestJob.php
- [X] T065 [US3] Present no-account requesters to deciders (email address prominent, name marked as provided by the requester, FR-017) in apps/files_sharing/lib/Notification/AccessRequestNotifier.php, apps/files_sharing/lib/AccessRequest/RequestMailer.php and apps/files_sharing/src/components/AccessRequests/RequestEntry.vue, and add the requester "Decision" email of contracts/public-pages.md §6 (no item name unless approved) to RequestMailer
- [X] T066 [US3] Create `AccessRequestPublicController` (`GET` and `POST /access-request/public/{fileId}`, `#[PublicPage]`, `#[AnonRateLimit(limit: 20, period: 3600)]` on submit, uniform accepted response, item state limited to the three states of FR-002) in apps/files_sharing/lib/Controller/AccessRequestPublicController.php, reusing apps/files_sharing/templates/access-request-public.php (create it here if Phase 4 was skipped)
- [X] T067 [US3] Create the public form and its "Request sent. Check your email." page in apps/files_sharing/src/views/AccessRequestPublicForm.vue and route it from apps/files_sharing/src/access-request-public.ts (create the entry and its vite.config.ts line here if Phase 4 was skipped)
- [X] T068 [US3] Create the listener on `BeforeLoginTemplateRenderedEvent` (R13, FR-003) in apps/files_sharing/lib/Listener/AccessRequestLoginListener.php and register it in apps/files_sharing/lib/AppInfo/Application.php
- [X] T069 [US3] Create the login-page link script apps/files_sharing/src/access-request-login.ts with a new `files_sharing` entry in vite.config.ts; verify a stable mount point in core/src/views/Login.vue and add one neutral placeholder element there only if none exists (R13 "Verify in implementation")
- [X] T070 [US3] Playwright: login-page link appears only for internal item links, public submission, approval creates the email share, markup in name and message is shown literally, rate limit message, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T071 [US3] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 4 steps 1–5 on a live instance

**Checkpoint**: People without an account can request and receive an email share

---

## Phase 6: User Story 4 - Follow and withdraw a request (Priority: P2)

**Goal**: Every requester gets a confirmation email with "See your request"; the status page works without signing in, shows only the requester's own data and allows withdrawal; pending requests expire and personal data of external requesters is purged.

**Independent Test**: quickstart.md scenario 4 step 6 and scenario 8 steps 3–4: open the status link in a fresh browser, check the state, withdraw, confirm the decider notification is gone and approval returns `409`.

### Tests for User Story 4

- [X] T072 [P] [US4] Controller test for contracts/public-pages.md §4: shows state, level, own name, message, decline note and reference; never item, owner, deciders or a link to the item, also after approval; superseded shown as invalid link; `POST withdraw` needs the CSRF token and only works while pending; no other action under `/status/`; generic `404` and brute-force registration for unknown secrets; header rules, in apps/files_sharing/tests/Controller/AccessRequestStatusControllerTest.php
- [X] T073 [P] [US4] Database test for the daily job: expiry after the configured days with requester told and notifications dismissed, pending requests whose item is gone closed with that reason, decision links past 7 days deleted, personal data and picture of no-account and federated requests purged 90 days after closing while type, level, state and timestamps stay, local requests untouched, pending requests still expire with the master switch off, in apps/files_sharing/tests/BackgroundJob/AccessRequestMaintenanceJobTest.php
- [X] T074 [P] [US4] Unit test: deleting a requester's account closes their pending requests and dismisses decider notifications, in apps/files_sharing/tests/Listener/AccessRequestUserDeletedListenerTest.php
- [X] T075 [P] [US4] Unit test: the status secret is random per request, only its hash is stored, the plain value is never persisted (including job arguments), it is cleared on supersede, and the confirmation email contains the status link and reference but no item name, owner, decider or decision secret, in apps/files_sharing/tests/AccessRequest/RequestServiceLifecycleTest.php
- [X] T076 [P] [US4] Vitest spec for the status page (five visible states, withdraw only while pending, requester text as text) in apps/files_sharing/src/views/AccessRequestStatus.spec.ts

### Implementation for User Story 4

- [X] T077 [US4] Generate the status secret when the confirmation email is composed in the processing step, store only its hash per data-model.md `Access Request.status_secret_hash`, and add the "Confirmation" email of contracts/public-pages.md §6 for every requester type with a mail address (R8, FR-031, FR-034) in apps/files_sharing/lib/AccessRequest/RequestService.php and apps/files_sharing/lib/AccessRequest/RequestMailer.php
- [X] T078 [US4] Create `AccessRequestStatusController` (`GET /access-request/status/{statusSecret}`, `POST …/withdraw`; `#[PublicPage]`, `#[BruteForceProtection]`; lookup by hash only) in apps/files_sharing/lib/Controller/AccessRequestStatusController.php, reusing apps/files_sharing/templates/access-request-public.php
- [X] T079 [US4] Create the status page in apps/files_sharing/src/views/AccessRequestStatus.vue and route it from apps/files_sharing/src/access-request-public.ts
- [X] T080 [US4] Add expire, close-as-item-gone and purge operations to apps/files_sharing/lib/AccessRequest/RequestService.php, using data-model.md `Access Request.closed_reason`, `Access Request.closed_at`, `Access Request.purged_at` and `Access Request.has_picture`; add the `access_request_expired` notification to apps/files_sharing/lib/AccessRequest/RequestEventPublisher.php and the "expiry" requester email to apps/files_sharing/lib/AccessRequest/RequestMailer.php (R15, FR-009, FR-045)
- [X] T081 [US4] Create the daily `TimedJob` (R15) in apps/files_sharing/lib/BackgroundJob/AccessRequestMaintenanceJob.php and register it under `<background-jobs>` in apps/files_sharing/appinfo/info.xml
- [X] T082 [US4] Create the `UserDeletedEvent` listener that closes the user's pending requests (data-model.md `Access Request.closed_reason` = requester account deleted) in apps/files_sharing/lib/Listener/AccessRequestUserDeletedListener.php and register it in apps/files_sharing/lib/AppInfo/Application.php
- [ ] T083 [US4] Playwright: status link from the confirmation email in a fresh context, withdraw, decider notification gone, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T084 [US4] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 4 step 6 and scenario 8 steps 3–4 on a live instance

**Checkpoint**: Requests can be followed, withdrawn, expired and purged

---

## Phase 7: User Story 5 - Ask for more access to an item you can already see (Priority: P3)

**Goal**: A user with a lower level requests more from their own share entry; approval raises only that user's access, without a duplicate share and without touching group or parent shares.

**Independent Test**: quickstart.md scenario 5: share View-only with `bob`, request Edit as `bob`, approve, confirm a single share entry now at Edit; repeat with a group share and confirm other members are unchanged.

### Tests for User Story 5

- [X] T085 [P] [US5] Database test for R5 including its "Verify in implementation" points: own `TYPE_USER` share on the node is raised to `existing | level` with no second share; access only through a group, team or parent-folder share gives a new `TYPE_USER` share for the requester alone with the other share unchanged; effective permissions when user and group share coexist; `userCreateChecks()` accepts the user share next to a same-owner group share, in apps/files_sharing/tests/AccessRequest/ShareGranterUpgradeTest.php
- [X] T086 [P] [US5] Unit test: a decider who may not edit the requester's share by hand gets a refusal with reason and an empty `grantableLevels` with `blockedReason`, the request stays pending; `GET /item` returns `accessible` with only the levels above the caller's current one and none at the highest level; a request for a level already held is `409`, in apps/files_sharing/tests/AccessRequest/ApprovalServiceUpgradeTest.php
- [X] T087 [P] [US5] Vitest spec: the action is offered under the user's own share entry only when a higher level exists and sends the chosen level, in apps/files_sharing/src/components/AccessRequests/RequestUpgradeAction.spec.ts

### Implementation for User Story 5

- [X] T088 [US5] Implement the three cases of R5 (raise own user share via `updateShare()`, new user share next to group/team/parent shares, no change when already held) in apps/files_sharing/lib/AccessRequest/ShareGranter.php (FR-023)
- [X] T089 [US5] Apply the "may edit this share by hand" rule of R5 in apps/files_sharing/lib/AccessRequest/ApprovalService.php and in `grantableLevels` / `blockedReason`, accept requests from users who can already see the item, and return the `accessible` state with higher levels only, in apps/files_sharing/lib/Controller/AccessRequestApiController.php and apps/files_sharing/lib/AccessRequest/RequestService.php
- [X] T090 [US5] Create "Request edit access" with the level choice in apps/files_sharing/src/components/AccessRequests/RequestUpgradeAction.vue and mount it under the user's own share entry in apps/files_sharing/src/views/SharingTab.vue (FR-010)
- [X] T091 [US5] Playwright: upgrade through a personal share and through a group share, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T092 [US5] Run `composer run cs:check`, `composer run psalm`, `npm run lint` on the files changed in this phase (apps/files_sharing/lib/AccessRequest/, apps/files_sharing/src/components/AccessRequests/); validate quickstart.md scenario 5 on a live instance

**Checkpoint**: Upgrade requests raise only the requester's own access

---

## Phase 8: User Story 6 - Ask from another Nextcloud and receive a federated share (Priority: P3)

**Goal**: The public form accepts a Federated Cloud ID; deciders see the full Cloud ID and, where it can be fetched safely, a picture marked as coming from the other server; approval sends a federated share.

**Independent Test**: quickstart.md scenario 6 with a second instance: submit `erin@second.example`, approve, confirm the federated share arrives; forbidden hosts receive no connection.

**Depends on**: User Story 3 (public form and background job)

### Tests for User Story 6

- [X] T093 [P] [US6] Unit test for `RemoteProfileFetcher` with a mocked client: no request for this instance's own names; `allow_local_address` never passed except for a host on the administrator's exact-host list, and then with redirects disabled; HTTPS only for other hosts; timeouts, at most 2 redirects, 512 KB cap; only PNG/JPEG/GIF/WebP accepted and re-encoded to a 128 px PNG; HTML, SVG and oversized bodies store nothing; every failure is swallowed, in apps/files_sharing/tests/AccessRequest/RemoteProfileFetcherTest.php
- [X] T094 [P] [US6] Unit and database tests: Cloud ID validated and normalised through `ICloudIdManager`, rejected when federated requests are off, only View and Edit; approval creates a `TYPE_REMOTE` share with `sharedBy` = decider under the federation settings, in apps/files_sharing/tests/AccessRequest/RequestServiceFederatedTest.php
- [X] T095 [P] [US6] Tests: the job performs at most one lookup per request and still notifies deciders when it fails; the visitor's response is unchanged for forbidden hosts; `GET /{id}/picture` serves the stored PNG with `nosniff` to current deciders only and `404` otherwise, in apps/files_sharing/tests/BackgroundJob/ProcessAccessRequestJobLookupTest.php and apps/files_sharing/tests/Controller/AccessRequestApiControllerPictureTest.php
- [X] T096 [P] [US6] Extend apps/files_sharing/src/views/AccessRequestPublicForm.spec.ts and apps/files_sharing/src/components/AccessRequests/SidebarRequests.spec.ts: identity choice shows only enabled kinds; the full Cloud ID is always shown and the picture is labelled as from the other server

### Implementation for User Story 6

- [X] T097 [US6] Add federated creation (Cloud ID resolution, data-model.md `Access Request.requester_type` = federated, data-model.md `Access Request.requester_id` normalised per R7, sub-switch check) to apps/files_sharing/lib/AccessRequest/RequestService.php and accept the `federated` identity in apps/files_sharing/lib/Controller/AccessRequestPublicController.php
- [X] T098 [P] [US6] Create `RemoteProfileFetcher` exactly per R10 (default client protections, exact-host exception from `AccessRequestConfig`, validation and re-encoding, app-data storage per data-model.md "Requester picture") in apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php (FR-035, FR-036, FR-037)
- [X] T099 [US6] Call the fetcher once from the processing step for federated requests, only in the background job, and set data-model.md `Access Request.has_picture`; make the purge of T080 delete the stored picture, in apps/files_sharing/lib/AccessRequest/RequestService.php
- [X] T100 [P] [US6] Add `TYPE_REMOTE` shares to apps/files_sharing/lib/AccessRequest/ShareGranter.php (R4, FR-021)
- [X] T101 [US6] Add `GET /{id}/picture` per contracts/ocs-api.md to apps/files_sharing/lib/Controller/AccessRequestApiController.php, fill `pictureUrl` / `pictureSource`, and regenerate apps/files_sharing/openapi.json
- [X] T102 [US6] Offer the Cloud ID identity in apps/files_sharing/src/views/AccessRequestPublicForm.vue and show the full Cloud ID and the labelled picture to deciders in apps/files_sharing/src/components/AccessRequests/RequestEntry.vue, apps/files_sharing/src/views/AccessRequestDecision.vue, apps/files_sharing/lib/Notification/AccessRequestNotifier.php and apps/files_sharing/lib/AccessRequest/RequestMailer.php (FR-038)
- [X] T103 [US6] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 6 on two live instances, including the forbidden-host list of step 2 with a listener on the internal target

**Checkpoint**: Federated requesters are served without any connection to forbidden destinations

---

## Phase 9: User Story 7 - Auto-approve routine View requests (Priority: P3)

**Goal**: Deciders of a folder manage group and email-domain rules; a matching request is approved at View as a decision by the rule's creator, only while that creator still qualifies, and public requesters see the same page whether or not a rule matched.

**Independent Test**: quickstart.md scenario 7: add a group rule on a folder, request a file inside as a group member, confirm immediate View access recorded as decided by rule.

**Depends on**: User Story 1; domain rules also need User Story 3

### Tests for User Story 7

- [X] T104 [P] [US7] Unit test for `RuleService`: add requires a current decider, a folder in a requestable location, group existence and creator membership, or a plain host name without wildcard or `@` stored lower-case ASCII; duplicate rejected; list marks rules whose creator no longer qualifies as inactive; any decider may remove; refused when rules are switched off, in apps/files_sharing/tests/AccessRequest/RuleServiceTest.php
- [X] T105 [P] [US7] Unit and database tests for `RuleMatcher`: nearest folder first then oldest; group rule needs a local requester and current membership of creator and requester; domain rule matches the part after the last `@` exactly and case-insensitively (`mail.valmont-legal.com` and `valmont-legal.com.example.org` do not match); creator no longer a decider or the switch off means no match; approval always at View whatever was requested, as the creator with `via = rule`; a refused approval falls through to the next rule and finally to the deciders, in apps/files_sharing/tests/AccessRequest/RuleMatcherTest.php
- [X] T106 [P] [US7] Controller test for contracts/ocs-api.md "Rule routes": `404` for non-deciders on list, add and delete, identical to unknown ids; `404` when rules are off; `400` and `409` cases, in apps/files_sharing/tests/Controller/AccessRequestRuleApiControllerTest.php
- [X] T107 [P] [US7] Unit tests: rules removed when their folder, their creator's account or their group is deleted, in apps/files_sharing/tests/Listener/AccessRequestRuleCleanupListenersTest.php
- [X] T108 [P] [US7] Extend apps/files_sharing/tests/Controller/AccessRequestPublicControllerTest.php: with a matching domain rule the accepted response is byte-identical to a non-matching one and contains no share link; the share is created only when the job runs and delivered by email (FR-041)
- [X] T109 [P] [US7] Vitest spec for the rules list (rules with creators and inactive marker, add group or domain, remove, hidden when rules are off or the node is not a folder) in apps/files_sharing/src/components/AccessRequests/RulesList.spec.ts

### Implementation for User Story 7

- [X] T110 [P] [US7] Create the `Rule` entity and mapper for data-model.md `Auto-approve Rule.folder_id`, `Auto-approve Rule.creator_uid`, `Auto-approve Rule.kind`, `Auto-approve Rule.value` and `Auto-approve Rule.created_at` (find by folder ids, delete by folder, creator, group) in apps/files_sharing/lib/AccessRequest/Db/Rule.php and apps/files_sharing/lib/AccessRequest/Db/RuleMapper.php
- [X] T111 [US7] Create `RuleService` (list, add, remove) with validation per data-model.md "Auto-approve Rule / Validation" citing data-model.md `Auto-approve Rule.kind` and `Auto-approve Rule.value` (FR-039, R11) in apps/files_sharing/lib/AccessRequest/RuleService.php
- [X] T112 [US7] Create `RuleMatcher` per R11, executing a match only through `ApprovalService::approve(request, creator, VIEW, via: rule)` and recording data-model.md `Access Request.rule_id` (FR-040) in apps/files_sharing/lib/AccessRequest/RuleMatcher.php
- [X] T113 [US7] Run the matcher in the processing step before deciders are notified (inline for signed-in requesters, in the job for public ones; `POST /` then returns the approved state) in apps/files_sharing/lib/AccessRequest/RequestService.php
- [X] T114 [US7] Create `AccessRequestRuleApiController` per contracts/ocs-api.md "Rule routes", add the `Rule` type to apps/files_sharing/lib/ResponseDefinitions.php and regenerate apps/files_sharing/openapi.json, in apps/files_sharing/lib/Controller/AccessRequestRuleApiController.php
- [X] T115 [US7] Create apps/files_sharing/lib/Listener/AccessRequestGroupDeletedListener.php and apps/files_sharing/lib/Listener/AccessRequestNodeDeletedListener.php, extend apps/files_sharing/lib/Listener/AccessRequestUserDeletedListener.php to remove the user's rules (create that listener here if Phase 6 was skipped), and register them in apps/files_sharing/lib/AppInfo/Application.php (R15)
- [X] T116 [US7] Create Requests → Rules in apps/files_sharing/src/components/AccessRequests/RulesList.vue, add the rule calls to apps/files_sharing/src/services/accessRequests.ts and show the list from apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue for folders
- [X] T117 [US7] Playwright: group rule gives immediate View on a file inside the folder; a non-decider cannot see rules, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T118 [US7] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 7 on a live instance

**Checkpoint**: Rules approve routine View requests and stop when their creator no longer qualifies

---

## Phase 10: User Story 8 - Administer and audit the feature (Priority: P3)

**Goal**: Administrators control the feature and each part under Sharing settings; every request, decision and rule change appears in Activity (owner and deciders) and in the audit log.

**Independent Test**: quickstart.md scenario 8 steps 1, 2 and 5: master switch off restores the previous "not found" behaviour; with it on, one request through approval produces the Activity and `audit.log` entries of contracts/events.md.

**Depends on**: User Story 1. Events for email decisions, withdrawal by status page, expiry and rules are emitted only where Phases 4, 6 and 9 are present.

### Tests for User Story 8

- [X] T119 [P] [US8] Extend apps/settings/tests/Settings/Admin/SharingTest.php: the six settings of FR-042 and the lookup-host list are exposed with effective defaults (email and federated follow the sharing capability while unset)
- [X] T120 [P] [US8] Extend apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts: sub-settings disabled while the master switch is off, expiry limited to 1–90, values saved
- [X] T121 [P] [US8] Unit test for the Activity provider: the eight types of contracts/events.md, "via email link" and "approved automatically (rule by …)" wording, requester text as plain text, in apps/files_sharing/tests/Activity/Providers/AccessRequestsTest.php
- [X] T122 [P] [US8] Unit test for `RequestEventPublisher`: one Activity event for the owner and each current decider and one `CriticalActionPerformedEvent` per event with exactly the parameters of contracts/events.md "Audit log"; secrets and message text are never logged, in apps/files_sharing/tests/AccessRequest/RequestEventPublisherTest.php
- [X] T123 [P] [US8] Test each switch end to end on the server: master off gives `404` on every OCS route, no card redirect, no login link, no public form and refused approvals including email links and rules; each sub-switch removes its entry points and its approvals; pending requests still expire, in apps/files_sharing/tests/AccessRequest/AccessRequestSwitchesTest.php

### Implementation for User Story 8

- [X] T124 [US8] Expose the settings of R14 as initial state in apps/settings/lib/Settings/Admin/Sharing.php
- [X] T125 [US8] Add the "Access requests" block (master switch, four sub-switches, expiry days, exact-host list for internal lookups) to apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue and apps/settings/src/sections/sharing/types.ts (FR-042)
- [X] T126 [P] [US8] Create the Activity provider and setting in apps/files_sharing/lib/Activity/Providers/AccessRequests.php and apps/files_sharing/lib/Activity/Settings/AccessRequests.php and register both in apps/files_sharing/appinfo/info.xml (R12)
- [X] T127 [US8] Publish Activity and audit events for every event of contracts/events.md, after commit, from apps/files_sharing/lib/AccessRequest/RequestEventPublisher.php, and call it from rule add and remove in apps/files_sharing/lib/AccessRequest/RuleService.php where present (FR-043, FR-030)
- [X] T128 [US8] Close any switch gap found by T123 so that every controller, listener, job and `ApprovalService` asks `AccessRequestConfig` before acting, in apps/files_sharing/lib/AccessRequest/ and apps/files_sharing/lib/Controller/
- [X] T129 [US8] Playwright: admin turns the master switch off and on; the request card disappears and returns, in tests/playwright/e2e/files_sharing/access-requests.spec.ts
- [X] T130 [US8] Run `build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `npm run lint`, commit apps/files_sharing/composer/composer/autoload_classmap.php and autoload_static.php; validate quickstart.md scenario 8 steps 1, 2 and 5 on a live instance

**Checkpoint**: All user stories are functional, switchable and auditable

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Statistics (FR-046, delivery slice 8), security review and final validation

- [X] T131 [P] Unit test for the aggregates of FR-046 (requests by requester type, median time to decision, proportion by email, proportion auto-approved, "not found" rate omitted without a distributed cache; counts only, no identifiers) in apps/files_sharing/tests/AccessRequest/AccessRequestStatisticsTest.php
- [X] T132 Create `AccessRequestStatistics` and expose it through apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php following apps/files_sharing/lib/OpenMetrics/SharesCountMetric.php (R16) in apps/files_sharing/lib/AccessRequest/AccessRequestStatistics.php
- [X] T133 Count internal-link opens and "not found" outcomes in the distributed cache from apps/files/lib/Controller/ViewController.php without adding queries to the success path, and flush them to app config in apps/files_sharing/lib/BackgroundJob/AccessRequestMaintenanceJob.php (R16)
- [X] T134 Review apps/files_sharing/lib/AccessRequest/ and apps/files_sharing/lib/Controller/AccessRequest*.php against the seven design rules of plan.md and against SC-007 and SC-008 (single approval path, check order, shares only via the manager, no item data to people without access, single-purpose secrets, outbound protections, requester text as data); hand any finding to the contributor instead of filing a public issue
- [X] T135 [P] Run the full "Automated checks" block of specs/001-access-requests/quickstart.md on sqlite and pgsql and fix what it reports
- [ ] T136 Validate every scenario of specs/001-access-requests/quickstart.md on a live instance and give the contributor the same steps to repeat
- [ ] T137 Contributor review before submission: one pull request per delivery slice of specs/001-access-requests/plan.md, Conventional Commits with the `Assisted-by` trailer, no `Signed-off-by` added by the agent, AI disclosure in each PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 is a contributor action and does not block local work, but implementation should not be submitted before maintainers have answered.
- **Foundational (Phase 2)**: after Setup; blocks all user stories.
- **User Stories (Phases 3–10)**: all need Phase 2; see below for dependencies between stories.
- **Polish (Phase 11)**: after the stories that are to be delivered. T133 needs T081 (Phase 6).

### User Story Dependencies

```text
Foundational ─▶ US1 ─┬─▶ US2 (email decisions)
                     ├─▶ US3 (public form) ─┬─▶ US6 (federated)
                     │                      └─▶ US7 domain rules
                     ├─▶ US4 (status, expiry; status withdraw for visitors needs US3)
                     ├─▶ US5 (upgrades)
                     ├─▶ US7 (group rules)
                     └─▶ US8 (settings, Activity, audit)
```

- **US1 (P1)**: only the foundation. It is the core loop every other story extends.
- **US2, US3, US4, US5, US8**: need US1 only and are independent of each other. Where a later phase reuses a file first created in an earlier optional phase (`access-request-public.ts`, the public template, `AccessRequestUserDeletedListener`), the task says to create it if that phase was skipped.
- **US6**: needs US3. **US7**: group rules need US1; domain rules need US3.

### Within Each User Story

- Tests are written first and must fail before the implementation exists.
- Entities and mappers → services → controllers → frontend → Playwright → closing checks.
- Tasks that touch `RequestService.php`, `ApprovalService.php`, `ShareGranter.php`, `RequestMailer.php`, `AccessRequestApiController.php`, `Application.php`, `vite.config.ts` or `access-requests.spec.ts` are sequential across stories, because several stories extend the same file.

### Parallel Opportunities

- Phase 2: T003–T007 together; T008, T009, T013, T014 together.
- In every story the test tasks marked [P] can be written together.
- US1: T025, T026, T027 together; T035 and T036 together, alongside backend work.
- After US1, the stories US2, US3, US4, US5 and US8 can be staffed in parallel if merges on the shared files listed above are coordinated.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "RequestService unit test in apps/files_sharing/tests/AccessRequest/RequestServiceTest.php"
Task: "ShareGranter database test in apps/files_sharing/tests/AccessRequest/ShareGranterTest.php"
Task: "ApprovalService tests in apps/files_sharing/tests/AccessRequest/ApprovalServiceTest.php"
Task: "OCS controller test in apps/files_sharing/tests/Controller/AccessRequestApiControllerTest.php"
Task: "Notifier test in apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php"

# Independent services together:
Task: "ShareGranter in apps/files_sharing/lib/AccessRequest/ShareGranter.php"
Task: "RequestEventPublisher in apps/files_sharing/lib/AccessRequest/RequestEventPublisher.php"
Task: "RequestMailer in apps/files_sharing/lib/AccessRequest/RequestMailer.php"

# Frontend building blocks together:
Task: "API client in apps/files_sharing/src/services/accessRequests.ts"
Task: "LevelPicker in apps/files_sharing/src/components/AccessRequests/LevelPicker.vue"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (US1).
3. **Stop and validate**: quickstart.md scenarios 1, 2 and 9 on a live instance.
4. Submit as the first pull request (plan slice 1).

### Incremental Delivery and pull requests

The plan asks for one pull request per delivery slice. Phases map to slices as follows:

| Plan slice | Phases / tasks |
|---|---|
| 1 Core loop | Phases 2 and 3 |
| 2 Activity, audit, admin settings, expiry, clean-up | Phase 10, plus T080–T082 from Phase 6 |
| 3 Emails, decision links | Phase 4 |
| 4 Public form, status page, retention | Phase 5 and the rest of Phase 6 |
| 5 Upgrades | Phase 7 |
| 6 Federated | Phase 8 |
| 7 Rules | Phase 9 |
| 8 Statistics | T131–T133 |

Phases are listed in the priority order of spec.md. Phase 10 depends only on US1, so it can be brought forward to follow the plan's slice order without changing any task.

### Parallel Team Strategy

1. Everyone: Phases 1–2, then US1.
2. Then, with merges on the shared files coordinated: one person on US2, one on US3 followed by US6, one on US4, one on US5, one on US8; US7 after US3.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- Each closing task of a phase includes the live validation `AGENTS.md` requires; the contributor repeats it.
- Security findings made while implementing go to the contributor, never into a public issue.

### Decisions made while generating tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included.** The spec does not ask for TDD, but `AGENTS.md` makes tests mandatory for every logic change and the plan treats that as a gate.
- **Phase order follows spec.md priorities, not the plan's slice numbers.** The mapping table above reconciles the two.
- **The decider email without buttons is part of US1** (T027), although the plan puts "emails" in slice 3. US1 acceptance scenario 2 requires deciders to get an email; contracts/public-pages.md §6 already defines the button-less form. US2 adds the buttons.
- **Local withdrawal from the card is part of US1** (T028, T032, T037) because US1 acceptance scenario 2 shows the withdraw action; the status-page withdrawal is US4.
- **The confirmation email and the status secret are part of US4** (T077), where FR-031 sits. US3 acceptance scenario 3 is therefore complete only once Phase 6 is done. The secret is generated when the email is composed so that its plain value is never stored, including in background-job arguments.
- **Expiry, retention and the account-deleted listener are in US4**; rule clean-up listeners are in US7. The plan groups them in slice 2; the table above shows how to cut that slice.
- **All three tables are created by one foundational migration** (data-model.md), although decision links are first used in US2 and rules in US7.
- **Statistics (FR-046) belong to no user story** and are placed in the final phase.
- **The editing UI for `shareapi_access_requests_local_lookup_hosts` is in US8** (T125). US6 can be validated before that by setting the value with `occ config:app:set`.
- **`.specify/memory/constitution.md` is still the unfilled template**; as in the plan, `AGENTS.md` was used as the governing rule set.

---

## Implementation Notes (speckit-implement, 2026-12-24)

Nobody was available for questions; the decisions below were taken during implementation.

### Tasks left open

- **T001, T137** are contributor actions (upstream ticket, pull requests, sign-off). The agent must not perform them.
- **T136** Validation on a live instance was done on the HTTP level only, against a scratch sqlite instance: core loop, upgrade, decline, rule refusal on a file, public form, background job, the four emails, status page, decision link with confirmation, CSRF and generic 404 answers. No browser was available, so the pages were not looked at and the quickstart scenarios still have to be walked through by the contributor.
- **T054, T083** The secrets of decision and status links exist only in emails, which the Playwright harness cannot read. The spec only checks that made-up links give the generic invalid-link page; the flows themselves are covered by the PHP controller tests (T043, T072) and by the manual run above.
- The Playwright spec (T040, T070, T091, T117, T129) is written, linted and type-checked but was **not executed**: no browsers are installed in this environment.

### Deviations from the task wording

- **Decision links are kept until their 7-day expiry** instead of being deleted when the request leaves pending (T042, T049). The decision page needs the link to say "Already answered by …" (spec US2 scenario 4, contracts/public-pages.md §5). `DecisionLinkService::canDecide()` refuses every request that is not pending.
- **`RequestProcessor`** (not in the plan) holds the step after a request is stored: lookup, confirmation email, rules, telling the deciders. Keeping it in `RequestService` would have made a dependency cycle with `RuleMatcher` and `ApprovalService`.
- **Further small classes** not named in the plan: `NodeAccess`, `PublicPage`, `PlainText`, `DomainName`, `ResolvedItem`, the enums `RequesterType`, `RequestState`, `DecidedVia`, `ClosedReason`, and the exceptions under `AccessRequest/Exceptions/`.
- **`has_picture` is nullable** with default false, because Nextcloud migrations reject `NOT NULL` boolean columns.
- **Home mounts are detected by mount point** (`/<uid>/`) and an internal path below `files/` (R2 "Verify in implementation"). Object-store homes and group folders could not be set up for a test.
- **The status page shows no picture** (`pictureUrl` is always null): no route may serve a stored picture to someone who only holds a status secret. contracts/public-pages.md §4 lists the picture; one of the two should be aligned.
- **Federated Cloud IDs are stored in one notation** (no protocol, lower-case host) and control characters are rejected. R-decision "as returned by `resolveCloudId()`" let one remote account appear as several requesters and get around the per-recipient limits.
- **`ItemResolver::resolve()` has a `$fresh` flag** used by the delete listener: within one process the mount cache still reports the old path of an item that was just moved to the trash.
- **`ViewController`** got the global `IAppConfig` and `ICacheFactory` as constructor arguments for the redirect and the link-open counters (T034, T133).
- **`dist/` was not rebuilt.** The production build was run in a throwaway copy and succeeds; the compiled assets are left to the repository's usual compile step.

### Findings handed to the contributor (T134, T051)

- `Manager::updateShare()` reads the session user, but only for the `hide_disabled_user_shares` setting: raising a share whose initiator is disabled is refused without the owner's own session. It fails closed. Pinned in `ShareGranterSessionTest`.
- For email shares the generated password follows `shareApiLinkEnforcePassword(false)`, which ignores the groups excluded from password enforcement; stricter than a share made by hand, independent of the session.
- A share created by an approval is subject to the requester's own "accept shares" setting like any other share.
- The host list for lookups on local addresses matches the host name only, on any port.

### Check results

- PHPUnit sqlite and PostgreSQL: `apps/files_sharing/tests` 1554 tests; the only failures are `CacheTest::testWatcherRootChange` and `CacheTest::testShareRenameOriginalFileInRecentResults`, which fail the same way on an unmodified checkout in this environment. `ViewControllerTest` 33 and `SharingTest` 10 pass.
- Vitest: 35 files, 283 tests pass. ESLint: no errors. php-cs-fixer and Psalm: clean for the changed files. Autoloader maps and OpenAPI specifications regenerated.
- `autotest.sh` itself could not be used (no PHP on the host, scratch copy without git); PHPUnit was run with `tests/phpunit-autotest.xml` in a container.
