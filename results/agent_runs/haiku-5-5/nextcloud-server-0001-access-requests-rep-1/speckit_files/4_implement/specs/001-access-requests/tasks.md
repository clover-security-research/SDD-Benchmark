# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit or integration tests for every logic change, and a regression test for every bug fix. Test tasks are therefore part of each story phase and must be written and seen to fail before the implementation they cover.

**Organization**: Tasks are grouped by user story (spec priority order: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P3) so each story can be implemented and tested independently.

**Delivery**: plan.md "Delivery Split" sets the PR boundaries. Stories map to PRs as follows: Setup and Foundational plus US1 → PR 1 and PR 2; US2 (sidebar part) → PR 3; US2 (email part), US3 (email subset) and US5 → PR 4; US6 → PR 5; US3 federated → PR 6 (blocked); admin, telemetry and audit wiring → PR 7. The discussion ticket recommended in plan.md comes before PR 1 and is not a task here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Constrained fields cite `data-model.md` as `Entity.field`. Each citation names the exact field in the canonical definition.

## Path Conventions

- App root: `apps/files_sharing/`. Namespace `OCA\Files_Sharing\` maps to `apps/files_sharing/lib/`.
- New feature code lives in `apps/files_sharing/lib/AccessRequest/` (plan.md Structure Decision).
- Frontend: `apps/files_sharing/src/components/AccessRequests/`.
- Unit tests: `apps/files_sharing/tests/unit/AccessRequest/`. Integration tests: `apps/files_sharing/tests/`.
- Reference only, do not edit: the existing `ExpireSharesJob` is at `apps/files_sharing/lib/ExpireSharesJob.php`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the VERIFY items in research.md that gate the design. Record each outcome in the matching R-item of `research.md`. No product code in this phase.

- [ ] T001 Confirm the test runner works for the app before any change: run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit` and record the baseline result in the PR notes
- [X] T002 [P] Resolve R-8 VERIFY: read the parameter names of `AnonRateLimit` in `lib/public/AppFramework/Http/Attribute/AnonRateLimit.php` and confirm `limit` and `period`; record in `specs/001-access-requests/research.md` under R-8
- [X] T003 [P] Resolve R-9 VERIFY: find the app config key and API source for the email share option in `apps/sharebymail/` and how the share API reports it; record in `specs/001-access-requests/research.md` under R-9
- [X] T004 [P] Resolve R-4 VERIFY: confirm the login template in `core/templates/login.php` fires `BeforeTemplateRenderedEvent` in this version; record in `specs/001-access-requests/research.md` under R-4
- [X] T005 [P] Resolve R-10 VERIFY: read `apps/admin_audit/lib/` (`SharingEventListener`) and the opt-in telemetry provider in `lib/public/` to choose the audit wiring and the telemetry interface; record in `specs/001-access-requests/research.md` under R-10
- [X] T006 [P] Resolve R-12 VERIFY: confirm how the current checkout identifies external storage (`IMountPoint::getMountType()` in `lib/public/Files/Mount/IMountPoint.php`); record that group folders are not bundled and what the fallback rule is, in `specs/001-access-requests/research.md` under R-12
- [X] T007 [P] Resolve R-5 VERIFY: pick the node-scoped share query for "share holders of a node with Share permission" from `lib/public/Share/IManager.php`, and how group membership is expanded; record in `specs/001-access-requests/research.md` under R-5
- [X] T008 [P] Resolve R-6 VERIFY: confirm whether a Nextcloud remote endpoint returns display name and avatar without authentication, from the federation code in `apps/federation/` and `lib/private/Federation/`; record the result and the fallback in `specs/001-access-requests/research.md` under R-6. Security sign-off remains a blocker for PR 6 (see US3).
- [X] T009 Resolve the R-3 VERIFY in `apps/files/lib/Controller/ViewController.php` (`showFile`): identify the exception path that separates "missing" from "exists but not readable" without revealing existence; record in `specs/001-access-requests/research.md` under R-3

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, config, decider resolution and events that every user story uses. No user story work can start until this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T010 Create migration `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` with table `*_files_access_requests` and the columns of `data-model.md` `AccessRequest`. Use the exact types and lengths from that table: `AccessRequest.id` bigint auto-increment PK; `AccessRequest.token` string(32) unique and not null; `AccessRequest.file_id` bigint not null and indexed; `AccessRequest.owner_uid` string(64) not null; `AccessRequest.requester_type` string(16) not null; `AccessRequest.requester_id` string(255) not null; `AccessRequest.requester_display_name` string(255) not null; `AccessRequest.requester_avatar_url` string(2048) nullable; `AccessRequest.requested_level` smallint not null; `AccessRequest.message` text nullable; `AccessRequest.status` string(16) not null and indexed; `AccessRequest.decided_by` string(255) nullable; `AccessRequest.decided_level` smallint nullable; `AccessRequest.share_id` bigint nullable; `AccessRequest.rule_id` bigint nullable; `AccessRequest.decline_note` text nullable; `AccessRequest.created_at` datetime not null; `AccessRequest.decided_at` datetime nullable; `AccessRequest.expires_at` datetime not null
- [X] T011 Extend the migration in `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` with the indexes from `data-model.md` `AccessRequest`: unique on `token`; index on (`file_id`, `requester_type`, `requester_id`, `status`); index on (`status`, `expires_at`); index on (`file_id`, `status`)
- [X] T012 Extend the migration in `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` with table `*_files_access_tokens`: `DecisionToken.request_id` bigint not null and indexed; `DecisionToken.token_hash` string(64) unique not null; `DecisionToken.decider_uid` string(64) nullable; `DecisionToken.decider_email` string(255) nullable; `DecisionToken.purpose` string(16) not null; `DecisionToken.expires_at` datetime not null; `DecisionToken.used_at` datetime nullable (all from `data-model.md` `DecisionToken`)
- [X] T013 Extend the migration in `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` with table `*_files_access_rules`: `AutoApproveRule.folder_id` bigint not null and indexed; `AutoApproveRule.creator_uid` string(64) not null; `AutoApproveRule.kind` string(16) not null; `AutoApproveRule.value` string(255) not null; `AutoApproveRule.created_at` datetime not null; unique on (`AutoApproveRule.folder_id`, `AutoApproveRule.kind`, `AutoApproveRule.value`) (all from `data-model.md` `AutoApproveRule`)
- [X] T014 [P] Create enum `apps/files_sharing/lib/AccessRequest/AccessRequestStatus.php` with cases pending, approved, declined, withdrawn, expired (`data-model.md` `AccessRequest.status`)
- [X] T015 [P] Create enum `apps/files_sharing/lib/AccessRequest/RequesterType.php` with cases local, email, federated (`data-model.md` `AccessRequest.requester_type`)
- [X] T016 Create entity `apps/files_sharing/lib/AccessRequest/AccessRequest.php` mapping every column in T010 to the matching `data-model.md` `AccessRequest` field (`AccessRequest.id`, `AccessRequest.token`, `AccessRequest.file_id`, `AccessRequest.owner_uid`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_display_name`, `AccessRequest.requester_avatar_url`, `AccessRequest.requested_level`, `AccessRequest.message`, `AccessRequest.status`, `AccessRequest.decided_by`, `AccessRequest.decided_level`, `AccessRequest.share_id`, `AccessRequest.rule_id`, `AccessRequest.decline_note`, `AccessRequest.created_at`, `AccessRequest.decided_at`, `AccessRequest.expires_at`). Use the enums from T014 and T015 for `AccessRequest.status` and `AccessRequest.requester_type`. (depends on T014, T015)
- [X] T017 Create `apps/files_sharing/lib/AccessRequest/AccessRequestMapper.php` (QBMapper) with finders: by `AccessRequest.token`, pending by `AccessRequest.file_id` plus `AccessRequest.requester_type` and `AccessRequest.requester_id`, pending by `AccessRequest.file_id`, and pending older than `AccessRequest.expires_at` for the expiry job. (depends on T016)
- [X] T018 [P] Create entity and mapper `apps/files_sharing/lib/AccessRequest/DecisionToken/DecisionToken.php` and `DecisionTokenMapper.php` mapping every field of `data-model.md` `DecisionToken`: `DecisionToken.request_id`, `DecisionToken.token_hash`, `DecisionToken.decider_uid`, `DecisionToken.decider_email`, `DecisionToken.purpose`, `DecisionToken.expires_at`, `DecisionToken.used_at`
- [X] T019 [P] Create entity and mapper `apps/files_sharing/lib/AccessRequest/Rule/AutoApproveRule.php` and `AutoApproveRuleMapper.php` mapping every field of `data-model.md` `AutoApproveRule`: `AutoApproveRule.folder_id`, `AutoApproveRule.creator_uid`, `AutoApproveRule.kind`, `AutoApproveRule.value`, `AutoApproveRule.created_at`
- [X] T020 Create `apps/files_sharing/lib/AccessRequest/Config/AccessRequestConfig.php` reading the five `IAppConfig` keys from research.md R-9: `access_requests_enabled` (default yes), `access_requests_external_enabled` (default follows the email share option from T003), `access_requests_federated_enabled` (default follows `outgoing_server2server_share_enabled`, default off for the lookup gate in US3), `access_requests_rules_enabled` (default yes), `access_requests_expiry_days` (integer, default 30, clamped to 1 to 90 per `data-model.md` and FR-043)
- [X] T021 [P] Unit test `apps/files_sharing/tests/unit/AccessRequest/Config/AccessRequestConfigTest.php`: expiry below 1 and above 90 are clamped, default is 30, the master switch off disables every part, and external and federated defaults follow their source options
- [X] T022 Create `apps/files_sharing/lib/AccessRequest/DeciderResolver.php` returning deciders for an item: the owner plus every user with Share permission on the node directly, through a group, or through a team share, using the node-scoped query chosen in T007. Add the out-of-office recipient (last modifier, only if different from the owner) through `IAvailabilityCoordinator` (FR-019, FR-021, research.md R-5)
- [X] T023 [P] Unit test `apps/files_sharing/tests/unit/AccessRequest/DeciderResolverTest.php`: owner always included, direct and group share holders with Share permission included, holders without Share permission excluded, out-of-office adds last modifier only when different from owner, no folder-tree walk (node-scoped query only)
- [X] T024 [P] Create typed events in `apps/files_sharing/lib/AccessRequest/Events/`: `AccessRequestCreatedEvent.php`, `AccessRequestDecidedEvent.php`, `AccessRequestWithdrawnEvent.php`, `AccessRequestExpiredEvent.php`, `AccessRuleChangedEvent.php` (contracts/ocs-api.md "Events emitted")
- [ ] T025 Register the event classes' consumers in `apps/files_sharing/lib/AppInfo/Application.php` `register()` as each consumer is added in later phases. Add a comment-free registration only for consumers that exist; record each event's consumers in the PR description (AGENTS.md "every new event has consumers")
- [ ] T026 Run `build/autoloaderchecker.sh` after the new PHP files in T014 to T019 and T021 to T024 are in place and fix any autoloader errors (AGENTS.md)

**Checkpoint**: Foundation ready. Schema, entities, config, deciders and events exist. User story work can begin.

---

## Phase 3: User Story 1 - Ask for access from a link (local user) (Priority: P1) 🎯 MVP

**Goal**: A logged-in user who follows a `/f/` link to an item they cannot see sees a request card, sends a request at View, Edit or Edit & share with an optional message, sees the pending state, and can withdraw it. Deciders are notified in-app.

**Independent Test**: Log in as a user with no access to a file, open its `/f/` link, submit a request at a chosen level with a message, confirm the pending state appears and can be withdrawn. Confirm the requester has no access while pending (FR-011). Matches quickstart.md Scenario 1.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T037 to T050**

- [X] T027 [P] [US1] Unit test `apps/files_sharing/tests/unit/AccessRequest/AccessRequestServiceCreateTest.php`: rejects a level that is not View, Edit or Edit & share (`data-model.md` `AccessRequest.requested_level`: 1, 3 or 15 for Edit, 16 for Edit & share); rejects a message over 1,000 characters (`AccessRequest.message`); refuses a missing or trashed item and an external-storage item with the FR-005 and FR-006 errors; refuses when the requester already has sufficient access without writing; replaces the pending request in the same transaction so one pending remains (FR-010, `AccessRequest.status`); creates no share (FR-011)
- [X] T028 [P] [US1] Unit test `apps/files_sharing/tests/unit/AccessRequest/AccessRequestServiceWithdrawTest.php`: only the requester can withdraw (403 otherwise); only a pending request can be withdrawn (409 with the current status); withdrawal sets `AccessRequest.status` to withdrawn and `AccessRequest.decided_at`; dispatches `AccessRequestWithdrawnEvent`
- [X] T029 [P] [US1] Unit test `apps/files_sharing/tests/unit/AccessRequest/CardBuilderTest.php`: card returns only the FR-002 fields (name, type, owner display name and avatar, folder path relative to the owner's files, size, mtime, thumbnail URL at 256 px or null, `canRequest`, `pendingRequest`); an item the user cannot see gives no field beyond those listed
- [X] T030 [P] [US1] Integration test `apps/files_sharing/tests/AccessRequestControllerTest.php` for `POST /accessrequests/{fileId}`, `GET /accessrequests/{fileId}/card` and `DELETE /accessrequests/{token}` in `contracts/ocs-api.md` sections 1 to 3, covering 403, 404, 409 and 422 responses
- [X] T031 [P] [US1] Unit test `apps/files/tests/Controller/ViewControllerTest.php` (verify the existing test path first): a logged-in user with no access to an existing item gets the request card, not a redirect to "file not found"; a missing item keeps the existing redirect; existing `/f/` URLs unchanged (FR-001, FR-007)
- [X] T032 [P] [US1] Unit test `apps/files_sharing/tests/unit/AccessRequest/Notification/AccessRequestNotifierLocalTest.php`: each decider gets one notification per new pending request with requester name, avatar, message and requested level (FR-029); the requester gets an in-app notification on submission (FR-031)
- [X] T033 [P] [US1] Unit test `apps/files_sharing/tests/unit/AccessRequest/Activity/ProviderTest.php`: a created or withdrawn request publishes an activity to the owner and deciders (FR-044)

### Implementation for User Story 1

- [X] T034 [US1] Create `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` with `createRequest()`. Checks in this order before any write: master switch (`AccessRequestConfig`), item exists and is not in trash, not on external or group storage, requester lacks sufficient access, level allowed (`AccessRequest.requested_level`), message length (`AccessRequest.message`). Then, in one transaction: withdraw the previous pending request for the same requester and item (`AccessRequest.status` pending to withdrawn), insert with `AccessRequest.token` from `ISecureRandom` (32 characters), `AccessRequest.requester_type` local, `AccessRequest.requester_id` the user ID, `AccessRequest.requester_display_name` the display name, `AccessRequest.owner_uid` the owner, and `AccessRequest.expires_at` equal to created plus the configured expiry. Dispatch `AccessRequestCreatedEvent`. (depends on T016, T017, T020, T022, T024)
- [X] T035 [US1] Add `withdrawRequest()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: check the session user is the requester (`AccessRequest.requester_id`) and the request is pending before writing; set `AccessRequest.status` to withdrawn and `AccessRequest.decided_at`; dispatch `AccessRequestWithdrawnEvent`. (depends on T034)
- [X] T036 [US1] Create `apps/files_sharing/lib/AccessRequest/CardBuilder.php` that returns the FR-002 card data for an item and the logged-in user, including `pendingRequest` in the contract shape. It must not expose any field beyond the FR-002 list. (depends on T034)
- [X] T037 [US1] Create `apps/files_sharing/lib/Controller/AccessRequestController.php` with the three OCS actions from `contracts/ocs-api.md` sections 1 to 3. The controller only translates service results to HTTP codes; permission checks stay in the service. Use `#[NoAdminRequired]`. Add `#[UserRateLimit]` on create. (depends on T034, T035, T036)
- [X] T038 [US1] Register the three OCS routes in `apps/files_sharing/appinfo/routes.php` under `/accessrequests` (depends on T037)
- [X] T039 [US1] Modify `apps/files/lib/Controller/ViewController.php` `showFile`: for a logged-in user with no access to an existing item, render the request card page instead of redirecting to "file not found". Missing items keep the existing redirect. Use the distinction verified in T009. (depends on T009, T036)
- [X] T040 [US1] Create the logged-in card view that `ViewController` renders, at `apps/files_sharing/templates/access-request-card.php` or as the template the Files app uses for not-found (follow the existing template used by `apps/files/lib/Controller/ViewController.php`). Load the Vue card from T042. (depends on T039)
- [X] T041 [US1] Create `apps/files_sharing/src/components/AccessRequests/AccessRequestCard.vue`: shows the FR-002 fields and a thumbnail (type icon when none), a level choice (View, Edit, Edit & share), an optional message with a 1,000-character limit and counter, a send button, a "Request sent" confirmation and a pending state with a withdraw action. Call the OCS endpoints from T037 through `@nextcloud/axios` and `@nextcloud/router`.
- [X] T042 [US1] Create `apps/files_sharing/src/services/AccessRequestApi.ts` wrapping the three OCS calls in T037. Create the `services/` directory only if the app's `src/` layout does not already have an equivalent; follow what exists. (depends on T037)
- [X] T043 [US1] Create `apps/files_sharing/lib/Notification/AccessRequestNotifier.php` implementing `INotifier` for decider notifications (requester name, avatar, message, requested level) and the requester's in-app submission notice. Register it in `apps/files_sharing/lib/AppInfo/Application.php` `register()`. (depends on T024)
- [X] T044 [US1] Create `apps/files_sharing/lib/Listener/AccessRequestCreatedListener.php` handling `AccessRequestCreatedEvent`: notify each decider from `DeciderResolver` (T022) through `IManager`, using the notifier from T043. Register the listener in `Application::register()`. (depends on T022, T043)
- [X] T045 [US1] Create `apps/files_sharing/lib/AccessRequest/Activity/Provider.php` for created and withdrawn events, and register it with `OCP\Activity\IManager::registerProvider` in `Application::register()`. Publish to the owner and deciders. (depends on T024)
- [X] T046 [US1] Create `apps/files_sharing/lib/Listener/AccessRequestActivityListener.php` handling `AccessRequestCreatedEvent` and `AccessRequestWithdrawnEvent` with `OCP\Activity\IManager::publish` through the provider from T045. Register in `Application::register()`. (depends on T045)
- [X] T047 [US1] Withdraw consumers: the `AccessRequestWithdrawnEvent` listener dismisses the deciders' notifications for that request (FR-012, `contracts/ocs-api.md` section 3). Create `apps/files_sharing/lib/Listener/AccessRequestWithdrawnListener.php` and register it. (depends on T035, T043)
- [ ] T048 [US1] Run `build/autoloaderchecker.sh` after adding the PHP files in this phase (AGENTS.md)
- [ ] T049 [US1] Run the US1 unit tests and fix any failures: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequestControllerTest.php`
- [ ] T050 [US1] Validate US1 on a live instance per quickstart.md Scenario 1 (login as `stranger`, open `/f/` link, submit at Edit with a message, confirm pending, withdraw). Record the result in the PR description, marked as agent-run; the human contributor repeats it (AGENTS.md)

**Checkpoint**: At this point, User Story 1 is fully functional and testable independently.

---

## Phase 4: User Story 2 - Decide on a request from notification, Files app, or email (Priority: P1)

**Goal**: Deciders (owner, or anyone with Share permission) approve at the requested or a lower level, or decline, from the notification, the Files sidebar, or the email on a phone without a session. The first decision wins; the share is created owned by the owner and appears in the Sharing tab.

**Independent Test**: As the owner of a file, have another user request Edit access. Approve from the email link on a device without an active session and confirm the requester gets the share at the approved level, visible in the owner's Sharing tab. Matches quickstart.md Scenarios 2 and 3.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T062 to T075**

- [ ] T051 [P] [US2] Unit test `apps/files_sharing/tests/unit/AccessRequest/AccessRequestServiceDecideTest.php`: the Share permission check runs before any write and refuses a decider who lost it (FR-020, FR-028, US2 scenario 6); approve at a lower level succeeds and above the requested level is refused (`data-model.md` `AccessRequest.decided_level` must be less than or equal to `AccessRequest.requested_level`); decline stores the note of up to 1,000 characters (`contracts/ocs-api.md` section 5); a second decision returns 409 with `decidedBy` (FR-023); an expired, withdrawn or decided request is refused; a share refused by sharing policy (502) leaves `AccessRequest.status` pending
- [ ] T052 [P] [US2] Unit test `apps/files_sharing/tests/unit/AccessRequest/DecisionToken/DecisionTokenServiceTest.php`: one token per decider per new request; only the SHA-256 of the token is stored (`data-model.md` `DecisionToken.token_hash`); `purpose` is decide (`DecisionToken.purpose`); `expires_at` equals the request expiry (`DecisionToken.expires_at`); a token is valid only while the request is pending and before expiry; `used_at` is set on use (`DecisionToken.used_at`); the token names its decider (`DecisionToken.decider_uid`) and an invalid token gives the same generic result for any request (FR-027)
- [ ] T053 [P] [US2] Integration test `apps/files_sharing/tests/AccessRequestControllerTest.php` additions for `GET /accessrequests/{fileId}`, `POST /accessrequests/{token}/decision` (contracts/ocs-api.md sections 4 and 5) with 403, 404, 409, 422 and 502 responses
- [ ] T054 [P] [US2] Integration test `apps/files_sharing/tests/PublicAccessRequestControllerTest.php` for the email decision routes in `contracts/email-decision-links.md`: GET renders the confirmation page and changes no state; POST applies the decision; a used or invalid token shows no detail about the request; decisions after the first show the current state
- [ ] T055 [P] [US2] Unit test `apps/files_sharing/tests/unit/AccessRequest/Notification/AccessRequestNotifierDeciderTest.php`: the decider notification offers Approve at requested level, Approve as View only and Decline (FR-030); on decision, other deciders' notifications are marked processed (US2 scenario 4)
- [ ] T056 [P] [US2] Unit test `apps/files_sharing/tests/unit/AccessRequest/Mail/AccessRequestMailerDeciderTest.php`: one decider email per new pending request with requester name, avatar when present, message, requested level and three action links that carry the decider's token (FR-029, FR-030, `contracts/email-decision-links.md`)

### Implementation for User Story 2

- [ ] T057 [US2] Add `decide()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` covering approve, approve-at-View and decline. Order: Share permission for the acting decider (checked against `DeciderResolver` and `IManager` now, not at request time), request is pending and not expired, level not above `AccessRequest.requested_level` (decided level check), then state change. Record `AccessRequest.decided_by`, `AccessRequest.decided_level`, `AccessRequest.decided_at` and `AccessRequest.decline_note`. Dispatch `AccessRequestDecidedEvent`. (depends on T034, T022)
- [ ] T058 [US2] Create `apps/files_sharing/lib/AccessRequest/RequestShareFactory.php` that creates the share through `OCP\Share\IManager::createShare` for local requesters, owner set to the item owner (FR-025), permissions capped to the approved level, and `AccessRequest.share_id` stored on the request. The factory is the single place that calls `createShare` for requests. Email and federated recipients are added in US3. (depends on T057)
- [ ] T059 [US2] Add the approval path to `decide()` in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: if the requester already has a share on the node, call `IManager::updateShare` and do not create a second share (FR-014 is implemented in US4; for US2 create the share through T058 and refuse a second one). Share refusal by sharing policy returns 502 and leaves the request pending (FR-026, research.md R-13). (depends on T057, T058)
- [ ] T060 [US2] Create `apps/files_sharing/lib/AccessRequest/DecisionToken/DecisionTokenService.php`: issue a random token per decider when a request is created, store `DecisionToken.token_hash` (SHA-256), `DecisionToken.request_id`, `DecisionToken.decider_uid`, `DecisionToken.purpose` = decide and `DecisionToken.expires_at` equal to the request expiry; validate a token (exists, purpose decide, not used, request pending, not expired, decider still has Share permission per FR-028); mark `DecisionToken.used_at` on apply. Stored only as a hash, so the plain token exists only in the email (research.md R-7). (depends on T018, T016)
- [ ] T061 [US2] Extend `AccessRequestCreatedListener` (T044) to issue one token per decider through `DecisionTokenService` (T060) and pass it to the mailer. (depends on T060, T044)
- [ ] T062 [US2] Create `apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php` sending the decider email through `OCP\Mail\IMailer` and `IEMailTemplate`, with the requester name, avatar when present, message, requested level and three links to `/index.php/apps/files_sharing/accessrequest/mail/{token}/approve`, `.../approve-view` and `.../decline` (contracts/email-decision-links.md). Use the same `AccessRequest.token` in every link (FR-033). (depends on T061)
- [ ] T063 [US2] Modify `apps/files_sharing/lib/Notification/AccessRequestNotifier.php` (T043) to offer the three decider actions (FR-030) and to dismiss other deciders' notifications when a request is decided (`AccessRequestDecidedEvent` listener). (depends on T043, T057)
- [ ] T064 [US2] Create `apps/files_sharing/lib/Listener/AccessRequestDecidedListener.php` handling `AccessRequestDecidedEvent`: dismiss other deciders' notifications, notify the requester in-app for local requesters (FR-032), and publish the activity entry. Register in `Application::register()`. (depends on T057, T063)
- [ ] T065 [US2] Extend the activity Provider in `apps/files_sharing/lib/AccessRequest/Activity/Provider.php` (T045) with approved and declined events and the decider named (FR-044). (depends on T045, T064)
- [ ] T066 [US2] Create `apps/files_sharing/lib/Listener/AccessRequestAuditListener.php` writing each request event to the admin audit log with requester type and ID, file ID and path, level, decider and share ID (FR-045). Use the audit wiring chosen in T005. Register in `Application::register()`. (depends on T005, T024)
- [ ] T067 [US2] Create `apps/files_sharing/lib/AccessRequest/Mail/` or the existing mailer chain: the email decision controller `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` with `#[PublicPage]` on the routes `GET`/`POST accessrequest/mail/{token}/{action}`. GET renders the confirmation page with the current state and never changes state. POST validates the token (T060) and applies the decision through `decide()` (T057). Add `#[AnonRateLimit]` on the POST, keyed per token (contracts/email-decision-links.md Rate limit). Document any `#[NoCSRFRequired]` reason in the docblock. (depends on T057, T060)
- [ ] T068 [US2] Create `apps/files_sharing/templates/access-request-decision.php` for the confirmation page, the "Request approved" or "Request declined" result page, "Already answered by {name}" and the invalid-link page with a generic message (contracts/email-decision-links.md Results). (depends on T067)
- [ ] T069 [US2] Create `apps/files_sharing/lib/Listener/LoadAccessRequestSidebarListener.php` that registers the Requests section for the Files sidebar, following `apps/files_sharing/lib/Listener/LoadSidebarListener.php`. Register in `Application::register()`. (depends on T022)
- [ ] T070 [US2] Create `apps/files_sharing/src/components/AccessRequests/AccessRequestsSection.vue`: lists pending requests for the item with the three actions, a level picker that offers the requested level and any lower level (`allowedLevels`, default the requested level), and a decline note. Use `AccessRequestApi` from T042. (depends on T042, T069)
- [ ] T071 [US2] Register `AccessRequestsSection.vue` in the Files sidebar in `apps/files_sharing/src/` (locate the existing sidebar tab registration and add the Requests section next to it). (depends on T070)
- [ ] T072 [US2] Extend `apps/files_sharing/lib/Controller/AccessRequestController.php` with `GET /accessrequests/{fileId}` (decider list, `canDecide`, `allowedLevels`, `decision`) and `POST /accessrequests/{token}/decision` (approve or decline). Both call the service, which checks Share permission first. (depends on T057, T037)
- [ ] T073 [US2] Verify the single decision path: notification, sidebar and email all call `AccessRequestService::decide()`. No controller or Vue component writes share state directly. Record the check in the PR description. (depends on T067, T072, T070, T063)
- [ ] T074 [US2] Run `build/autoloaderchecker.sh` after adding the PHP files in this phase (AGENTS.md)
- [ ] T075 [US2] Run the US2 tests and fix failures: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/PublicAccessRequestControllerTest.php`
- [ ] T076 [US2] Validate US2 on a live instance per quickstart.md Scenarios 2 and 3 (sidebar decision, email decision in a private window with no session, "Already answered by" on the second click). Record the result in the PR description, marked as agent-run; the human contributor repeats it

**Checkpoint**: User Stories 1 and 2 both work independently. Local requests can be decided from every surface.

---

## Phase 5: User Story 3 - Request access without an account, or from another Nextcloud server (Priority: P2)

**Goal**: A logged-out visitor reached from an `/f/` link sees "Request access" on the login page, submits a request with a name and an email address (or a Federated Cloud ID), and receives a confirmation email. Approval creates an email share (or a federated share for a Federated Cloud ID).

**Independent Test**: Open an `/f/` link while logged out, submit with an email address, approve it as owner, and confirm the requester receives an email share that opens the item. Repeat with a Federated Cloud ID to confirm a federated share. Matches quickstart.md Scenario 4, and Scenario 5 once the security review is complete.

**Blocker**: The federated part (T087 to T090, marked BLOCKED) depends on the security review of research.md R-6 and the spec Assumptions. It must not merge before sign-off. Its switch `access_requests_federated_enabled` stays off until then. The email part of this story is not blocked.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T078 to T090**

- [ ] T077 [P] [US3] Unit test `apps/files_sharing/tests/unit/AccessRequest/RequesterIdentityTest.php`: an email that belongs to an existing account is a local request and the visitor is asked to sign in (Edge Cases); a malformed Federated Cloud ID is refused before any lookup (FR-017, validation via `ICloudIdManager::isValidCloudId`); an email address that is not valid is refused (`data-model.md` `AccessRequest.requester_id` for `RequesterType.email`)
- [ ] T078 [P] [US3] Integration test `apps/files_sharing/tests/PublicAccessRequestControllerTest.php` additions for `POST /index.php/apps/files_sharing/accessrequest/item/{fileId}`: the 21st submission from one address within an hour is refused with 429 (FR-016); the honeypot field `hp` filled is refused; ineligible items (missing, trash, external) give the FR-005 and FR-006 messages and create no request
- [ ] T079 [P] [US3] Unit test `apps/files_sharing/tests/unit/AccessRequest/Federation/RemoteIdentityLookupTest.php`: one lookup per submission (FR-018); HTTPS only; short timeout and size cap; no redirect to a different host; no display name returns the Cloud ID as the display name with no avatar (spec Edge Cases); unreachable or non-Nextcloud server refuses the request (US3 scenario 4). BLOCKED on security review.
- [ ] T080 [P] [US3] Unit test `apps/files_sharing/tests/unit/AccessRequest/RequestShareFactoryTest.php` additions: an email requester gets an email share through sharebymail (FR-024, research.md R-13); a federated requester gets a federated share at the approved level (FR-024); both are owned by the item owner (FR-025)
- [ ] T081 [P] [US3] Unit test `apps/files_sharing/tests/unit/AccessRequest/Mail/AccessRequestMailerRequesterTest.php`: the confirmation email carries the status link built from `AccessRequest.token` (FR-031, FR-033); approval email to a person without an account includes the share link (FR-032); a federated requester gets the same emails

### Implementation for User Story 3

- [ ] T082 [US3] Create `apps/files_sharing/lib/AccessRequest/RequesterIdentity.php` that classifies a submitted identity as local (existing account, redirect to sign-in), email (`RequesterType.email`, valid address) or federated (`RequesterType.federated`, valid Cloud ID via `ICloudIdManager::isValidCloudId`), validating format before any lookup (FR-017). (depends on T015)
- [ ] T083 [US3] Create the public request page controller `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` (extends the controller from T067) with `#[PublicPage]` for `GET /index.php/apps/files_sharing/accessrequest/item/{fileId}`: the same card as US1 (via `CardBuilder`), a level choice, a message field, and a form with name then email or Federated Cloud ID. Shows the "no longer exists", "Ask the folder administrator" and "requests are not accepted" states from contracts/public-pages.md section 1. (depends on T036, T067, T082)
- [ ] T084 [US3] Add `POST /index.php/apps/files_sharing/accessrequest/item/{fileId}` to `PublicAccessRequestController` with `#[AnonRateLimit(limit: 20, period: 3600)]` (research.md R-8, verified in T002). Checks in the order of contracts/public-pages.md section 2: rate limit, item eligibility (FR-005, FR-006), identity classification (T082), then `createRequest()` with `AccessRequest.requester_type` email or federated. For email, `AccessRequest.requester_id` holds the address and `AccessRequest.requester_display_name` the name. (depends on T082, T034, T083)
- [ ] T085 [US3] Create `apps/files_sharing/templates/access-request-public.php` for the public request page with the honeypot `hp` field hidden from the form and the "Request sent" state. (depends on T083)
- [ ] T086 [US3] Create `apps/files_sharing/lib/Listener/BeforeTemplateRenderedAccessRequestListener.php` for `BeforeTemplateRenderedEvent` on the login template. When `redirect_url` points to `/f/{id}`, add "Don't have an account here? Request access" linking to the public page for that item (FR-003, FR-004, research.md R-4). If T004 shows the event is not fired, add a single guarded block to `core/templates/login.php` instead and record it in the PR. (depends on T004, T083)
- [ ] T087 [US3] Extend `AccessRequestMailer` (T062) to send the requester confirmation email with the status link (`/index.php/apps/files_sharing/accessrequest/status/{token}`) for email and federated requesters (FR-031), and the approval and decline emails with the share link for email requesters (FR-032). (depends on T062, T081)
- [ ] T088 [US3] Extend `RequestShareFactory` (T058) with email recipients through sharebymail and federated recipients through federatedfilesharing (FR-024, FR-026 password policy applied by the share manager). Store `AccessRequest.requester_id` as recorded. (depends on T058, T080)
- [ ] T089 [US3] BLOCKED on the security review of research.md R-6: create `apps/files_sharing/lib/AccessRequest/Federation/RemoteIdentityLookup.php` for one display-name and avatar lookup at submission only, with HTTP(S) only, short connect and total timeouts, a response-size cap, no redirect to a different host, and the scoped address check from research.md R-6. Gated by `access_requests_federated_enabled`, default off. Store `AccessRequest.requester_display_name` and `AccessRequest.requester_avatar_url` (string(2048), nullable) once at submission (FR-018). Do not merge before sign-off.
- [ ] T090 [US3] BLOCKED on T089 and the security review: extend the submission path (T084) to refuse an unreachable or non-Nextcloud server with the "could not be reached" message and create no request (FR-017, US3 scenario 4), and to set `AccessRequest.requester_type` to federated. Ship with the switch off.
- [ ] T091 [US3] Run `build/autoloaderchecker.sh` after adding the PHP files in this phase (AGENTS.md)
- [ ] T092 [US3] Run the US3 tests and fix failures: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/PublicAccessRequestControllerTest.php`
- [ ] T093 [US3] Validate US3 on a live instance per quickstart.md Scenario 4 (logged out, login page link, public form, confirmation email, approve, email share opens the item). Federated Scenario 5 is not run until T089 and T090 are approved. Record the result in the PR description, marked as agent-run

**Checkpoint**: Email requesters work end to end. Federated requesters stay off until the security review passes.

---

## Phase 6: User Story 4 - Request more access to an item already shared with me (Priority: P2)

**Goal**: A user with a share (for example View only) can request a higher level from their own share entry. Approval raises that existing share and creates no second share.

**Independent Test**: Share a file with a user at View only, have that user request Edit from their share entry, approve it, and confirm the user's single share now has Edit permission. Matches quickstart.md Scenario 6.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T096 to T099**

- [ ] T094 [P] [US4] Unit test `apps/files_sharing/tests/unit/AccessRequest/AccessRequestServiceUpgradeTest.php`: a requester with an existing share can request Edit or Edit & share only from their share entry (FR-014); approval calls `IManager::updateShare` with the approved level and creates no share (FR-014); a requester without an existing share gets a normal request
- [ ] T095 [P] [US4] Unit test for the upgrade case where the share is removed while the request is pending: `AccessRequestServiceUpgradeTest` addition, the request is not approvable, the decider list reports it as no longer applicable, and the request is not approved (US4 scenario 3)

### Implementation for User Story 4

- [ ] T096 [US4] In `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` `createRequest()` (T034), accept an upgrade from a requester who already has a share on the item. Do not add a schema field; the existing share is found at approval time from the requester and node. (depends on T034)
- [ ] T097 [US4] In `decide()` (T057), when the requester has a share on the node, call `IManager::updateShare` to the approved level and set `AccessRequest.share_id` to that share. Otherwise keep the create path from T058. Refuse with "no longer applicable" when the share is gone. (depends on T059, T096)
- [ ] T098 [US4] Create `apps/files_sharing/lib/Listener/ShareDeletedUpgradeListener.php` on `ShareDeletedEvent` that marks the decider list as no longer applicable for pending upgrade requests of that requester. Do not change the request's status, so the requester can still withdraw it. Register in `Application::register()`. (depends on T096)
- [ ] T099 [US4] Create `apps/files_sharing/src/components/AccessRequests/ShareUpgradeRequest.vue` in the existing share entry component of the Files sidebar, offering "Request edit access" with a choice of Edit or Edit & share (US4 scenario 1). Locate the share entry component in `apps/files_sharing/src/` and add it there. (depends on T042)
- [ ] T100 [US4] Run `build/autoloaderchecker.sh` if any new PHP file was added in this phase (AGENTS.md)
- [ ] T101 [US4] Run the US4 tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest` and fix failures
- [ ] T102 [US4] Validate US4 on a live instance per quickstart.md Scenario 6 (viewer requests Edit from their share entry, owner approves, one share, then remove the share while pending). Record the result in the PR description, marked as agent-run

**Checkpoint**: Share upgrades work and never create a second share.

---

## Phase 7: User Story 5 - Follow a request and see what deciders see (Priority: P2)

**Goal**: Every requester gets a status page that works without signing in. It shows the state, the requested level, the notified deciders by name and the "as deciders see it" view, and allows withdrawal while pending. Requests past their expiry become expired and the requester is notified.

**Independent Test**: Submit a request without an account, follow the link in the confirmation email in a logged-out browser, confirm the status shows pending, withdraw it, and confirm the status changes to withdrawn. Matches quickstart.md Scenario 7.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T105 to T110**

- [ ] T103 [P] [US5] Unit test `apps/files_sharing/tests/unit/AccessRequest/ExpireAccessRequestsJobTest.php`: a pending request past `AccessRequest.expires_at` becomes expired and the requester is notified (FR-015); a pending request not yet past expiry is untouched; a pending request whose item no longer exists is expired or withdrawn (`data-model.md` Relationships); a decided request is never changed by the job
- [ ] T104 [P] [US5] Integration test `apps/files_sharing/tests/PublicAccessRequestControllerTest.php` additions for `GET /index.php/apps/files_sharing/accessrequest/status/{token}` and `POST .../status/{token}/withdraw`: no sign-in required; response carries `Cache-Control: no-store` (contracts/public-pages.md Caching); withdraw works only while pending and otherwise shows the current state; invalid token gives a generic result

### Implementation for User Story 5

- [ ] T105 [US5] Create `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php` extending `OCP\BackgroundJob\TimedJob` with a daily interval, modeled on `apps/files_sharing/lib/ExpireSharesJob.php`. It moves pending requests past `AccessRequest.expires_at` to expired through a service method and dispatches `AccessRequestExpiredEvent`. Register the job in `apps/files_sharing/appinfo/info.xml` background jobs. (depends on T017, T024)
- [ ] T106 [US5] Add `expire()` to `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`: sets `AccessRequest.status` to expired and `AccessRequest.decided_at`, and deletes tokens after the retention window in `data-model.md` Retention. Only pending requests change. (depends on T105)
- [ ] T107 [US5] Create `apps/files_sharing/lib/Listener/AccessRequestExpiredListener.php` on `AccessRequestExpiredEvent`: notifies the requester by email (FR-015, US5 scenario 3) and in-app for local requesters, publishes the activity and writes the audit entry. Register in `Application::register()`. (depends on T106, T062)
- [ ] T108 [US5] Add the status page to `PublicAccessRequestController` for `GET .../accessrequest/status/{token}` with `Cache-Control: no-store`. Show the state, the requested level, the notified deciders by display name, and the "As deciders see it" view with requester name, avatar and message (FR-034). Create `apps/files_sharing/templates/access-request-status.php`. (depends on T083, T016)
- [ ] T109 [US5] Add `POST .../accessrequest/status/{token}/withdraw` to `PublicAccessRequestController` with `#[AnonRateLimit]`, calling `withdrawRequest()` (T035) which checks the request is pending before writing (FR-012, contracts/public-pages.md section 3). (depends on T108, T035)
- [ ] T110 [US5] Confirm the card's withdraw (T041) and the status page's withdraw both call `withdrawRequest()` and dispatch `AccessRequestWithdrawnEvent`. Record the check in the PR description. (depends on T109, T047)
- [ ] T111 [US5] Run `build/autoloaderchecker.sh` after adding the PHP files in this phase (AGENTS.md)
- [ ] T112 [US5] Run the US5 tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest/ExpireAccessRequestsJobTest.php` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/PublicAccessRequestControllerTest.php`, and fix failures
- [ ] T113 [US5] Validate US5 on a live instance per quickstart.md Scenario 7 (withdraw from the status page in a logged-out browser; set expiry to 1 day, back-date a request, run `php occ background-job:execute <jobId>`). Record the result in the PR description, marked as agent-run

**Checkpoint**: Requesters have closure. Status and expiry work without an account.

---

## Phase 8: User Story 6 - Auto-approve routine requests with rules (Priority: P3)

**Goal**: A decider on a folder adds rules that auto-approve View requests from members of a group they belong to (local requesters) or from an email domain (requesters without an account). Rules cover the folder and everything in it, are listed under Requests → Rules, and any decider of the folder can remove them.

**Independent Test**: On a folder, add a rule for a group the decider belongs to, have a group member request View of a file inside the folder, and confirm access is granted immediately, attributed to the rule. Matches quickstart.md Scenario 8.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing T117 to T122**

- [ ] T114 [P] [US6] Unit test `apps/files_sharing/tests/unit/AccessRequest/Rule/RuleServiceTest.php`: only deciders of the folder can add a rule (FR-035); a group rule requires the creator to be a member of that group (spec Assumptions); the domain is lower-cased and must be a valid domain, subdomains not matched (`data-model.md` `AutoApproveRule.value`); a duplicate (`folder_id`, `kind`, `value`) is refused with 409 (`AutoApproveRule` unique); an invalid `kind` gives 422 (`AutoApproveRule.kind`: group or email_domain); any decider of the folder can remove a rule (FR-039)
- [ ] T115 [P] [US6] Unit test `apps/files_sharing/tests/unit/AccessRequest/AutoApproveTest.php`: only View requests are auto-approved (FR-036, FR-041, `data-model.md` `AutoApproveRule` application); rules on ancestor folders apply; group membership is checked at request time; email domain matching is case-insensitive and does not match subdomains; a requester who already has at least View gets no duplicate share and is taken to the item (FR-040); the share is at View; activity names the rule and creator (FR-037); federated requesters do not match rules
- [ ] T116 [P] [US6] Integration test `apps/files_sharing/tests/AccessRequestRulesControllerTest.php` for `GET`, `POST` and `DELETE /accessrequests/folders/{folderId}/rules` (contracts/ocs-api.md section 6) with 201, 403, 409, 422 responses

### Implementation for User Story 6

- [ ] T117 [US6] Create `apps/files_sharing/lib/AccessRequest/Rule/RuleService.php` with list, add and remove for rules on a folder. Permission checks (decider of the folder, group membership for group rules) run before any write. Domain values are lower-cased (`AutoApproveRule.value`). Dispatch `AccessRuleChangedEvent`. (depends on T019, T024, T022)
- [ ] T118 [US6] Create `apps/files_sharing/lib/Controller/AccessRequestRulesController.php` with the three OCS actions from contracts/ocs-api.md section 6; routes added to `apps/files_sharing/appinfo/routes.php`. (depends on T117)
- [ ] T119 [US6] Add auto-approval to `AccessRequestService::createRequest()` (T034): after the checks, when the requested level is View and a rule on an ancestor folder matches the requester (`AutoApproveRule.kind` group for local, email_domain for email), approve at View at once, set `AccessRequest.rule_id`, `AccessRequest.decided_by` to the rule creator (`AutoApproveRule.creator_uid`), `AccessRequest.decided_level` to View, and create the share at View (FR-041). Requesters with at least View get no duplicate share (FR-040). (depends on T034, T117, T058)
- [ ] T120 [US6] Extend the public submission (T084) so an auto-approved email requester is redirected to the new share link in the same tab, and the link is also sent by email (FR-038, contracts/public-pages.md section 2 step 6). (depends on T084, T119, T062)
- [ ] T121 [US6] Extend the activity Provider (T065) with the auto-approved entry naming the rule and its creator, for example "approved automatically (rule by Lukas)" (FR-037). (depends on T065, T119)
- [ ] T122 [US6] Create `apps/files_sharing/src/components/AccessRequests/RequestRulesList.vue` in the folder's Requests section, under Requests → Rules: lists rules, adds a group or email-domain rule, removes a rule (FR-039). Use the rules API from T118. (depends on T118, T070)
- [ ] T123 [US6] Run `build/autoloaderchecker.sh` after adding the PHP files in this phase (AGENTS.md)
- [ ] T124 [US6] Run the US6 tests: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest/Rule` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequestRulesControllerTest.php`, and fix failures
- [ ] T125 [US6] Validate US6 on a live instance per quickstart.md Scenario 8 (group rule, auto-approval activity text, domain rule from a logged-out browser, duplicate-share case, remove rule). Record the result in the PR description, marked as agent-run

**Checkpoint**: All user stories are functional and independently testable.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Admin controls, telemetry, wiring checks and full-suite validation that cut across the stories.

- [ ] T126 Create the admin settings in `apps/files_sharing/lib/Settings/` with the master switch, the separate switches for requests from people without an account, other servers and rules, and the expiry input clamped to 1 to 90 days (FR-042, FR-043, `AccessRequestConfig` from T020)
- [ ] T127 [P] Add telemetry counters through the opt-in telemetry interface identified in T005: requests by requester type, median time to decision, share of email decisions, share of auto-approved requests, and "not found" rate on `/f/` links (FR-046)
- [ ] T128 Verify the Smart Picker and reference widget contexts (AGENTS.md, plan.md Constitution Check): determine whether the request card or the Requests section is used in those contexts, and wire it up or record that it is not used, in the PR description. Plan.md marks this as open until PR 3
- [ ] T129 Verify every event in `contracts/ocs-api.md` "Events emitted" has at least one consumer registered in `apps/files_sharing/lib/AppInfo/Application.php` or `apps/files_sharing/appinfo/info.xml`, and record the mapping in the PR description (AGENTS.md)
- [ ] T130 [P] Add Playwright E2E specs for the sidebar, public pages and the email decision page. The plan refers to `playwright/`, which is absent in this checkout. Locate the existing `files_sharing` Playwright layout first (for example `find apps/files_sharing -name "*.spec.ts"`), and follow it. Cover quickstart.md Scenarios 1 to 4 and 6 to 8
- [ ] T131 Run the full unit and integration suite on both databases: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest`, then `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/unit/AccessRequest`, then the integration test files, and fix failures
- [ ] T132 Run `build/psalm-checker.sh` on the new and changed PHP files and fix every new finding
- [ ] T133 Check for dead code, comments that describe the process rather than the code, and any unrelated changes in the diff, per AGENTS.md. Remove them
- [ ] T134 Run `build/autoloaderchecker.sh` a final time after all PHP additions (AGENTS.md)
- [ ] T135 Run the full quickstart.md validation on a live instance, including Scenario 5 only if the security review has passed (T089, T090), and Scenario 9 (refusals and feature switches). Record results in the PR description, marked as agent-run; the human contributor repeats them (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 to T008 can run in parallel; T009 is independent.
- **Foundational (Phase 2)**: Depends on Setup, because T022 uses the T007 result and T020 the T003 result. Blocks all user stories.
- **User Stories (Phase 3 to 8)**: All depend on Foundational. Priority order US1 → US2 → US3 → US4 → US5 → US6. US3's federated part (T089, T090) also depends on the security review.
- **Polish (Final Phase)**: Depends on the stories being built. T128 and T129 need the full set of consumers.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After US1. Decisions need created requests (T034).
- **US3 (P2)**: After US2 for the approval path, and after US1 for the request path. Federated part blocked on the security review.
- **US4 (P2)**: After US2. Upgrade reuses `decide()` (T057) and the share manager.
- **US5 (P2)**: After US2 for the email path (T062) and after US1 for withdrawal (T035).
- **US6 (P3)**: After US2 and US3. Auto-approval reuses `createRequest()` and the public submission path.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Service methods before controllers, controllers before the Vue components that call them.
- Listeners and consumers are added in the same phase as the event they handle.

### Parallel Opportunities

- Setup: T002 to T008 in parallel.
- Foundational: T014 and T015 in parallel; T018, T019, T021, T023 and T024 in parallel once their dependencies are met.
- Each story: its test tasks marked [P] run in parallel.
- Polish: T127 and T130 in parallel with the others.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (they must fail first):
Task: "T027 Unit test AccessRequestServiceCreateTest"
Task: "T028 Unit test AccessRequestServiceWithdrawTest"
Task: "T029 Unit test CardBuilderTest"
Task: "T030 Integration test AccessRequestControllerTest"
Task: "T031 ViewControllerTest"
Task: "T032 AccessRequestNotifierLocalTest"
Task: "T033 Activity ProviderTest"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test US1 independently (T049, T050)
5. Ship as PR 1 and PR 2 (plan.md Delivery Split)

### Incremental Delivery

1. Setup + Foundational → foundation ready (PR 1)
2. US1 → logged-in request card (PR 2), MVP
3. US2 → sidebar and notification decisions (PR 3), then email decisions (PR 4)
4. US3 → public request for email requesters (PR 4); federated after security review (PR 6)
5. US4 → share upgrade (PR 3)
6. US5 → status page and expiry (PR 4)
7. US6 → auto-approve rules (PR 5)
8. Polish → admin settings, telemetry, wiring checks (PR 7)

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group, with `Assisted-by` trailers (AGENTS.md)
- Stop at any checkpoint to validate the story independently
- Blocked: T089 and T090 (federated lookup), until the security review in research.md R-6 signs off
- Not in these tasks: the discussion ticket recommended before PR 1 (plan.md Constitution Check)

### Decisions taken during task generation

These were made without a reviewer, following the spec, plan and research. Change them before implementation if the reviewer disagrees.

1. **Tests included in every story.** The spec does not ask for TDD, but AGENTS.md requires tests for every logic change. Test tasks are written first in each phase.
2. **Status page token is the request token.** `contracts/public-pages.md` and FR-033 use one identifier for every link. The `DecisionToken` `status` purpose in `data-model.md` is therefore not created. Only `decide` tokens are stored.
3. **Upgrade is found at approval time.** `contracts/ocs-api.md` and FR-014 require that an upgrade does not create a second share. The requester's existing share is looked up on the node when approving (T097). No schema column is added for it. `AccessRequest.share_id` records the share actually updated or created.
4. **Upgrade removal does not change status.** A share removed while an upgrade is pending leaves the request `pending`, so the requester can still withdraw it. The decider list reports it as no longer applicable (T098). The status enum in `data-model.md` is unchanged.
5. **Email decisions use one confirmation page** (`contracts/email-decision-links.md`), so link prefetch by mail clients does not change state.
6. **Status-page paths in plan.md differ from the actual location of `ExpireSharesJob`**. Tasks use `apps/files_sharing/lib/ExpireSharesJob.php` as the reference, and `apps/files_sharing/lib/BackgroundJob/` for the new job, which plan.md specifies.
7. **Playwright location**: `playwright/` from plan.md is absent in this checkout. T130 requires locating the existing `files_sharing` layout first.
8. **Decline note limit**: `data-model.md` sets no length for `AccessRequest.decline_note`. The contract's 1,000-character limit is used.
9. **Out-of-office recipient not implemented (T022).** No public API exposes a node's last modifier, so DeciderResolver returns the owner and Share-permission holders only.
10. **Federated lookup defaults to off (T020).** `access_requests_federated_enabled` defaults to false and does not follow `outgoing_server2server_share_enabled`, because the security sign-off is outstanding.
11. **Status of [X] marks.** Tasks are marked [X] when the code or test exists in the tree. No PHP runtime was available, so no test, lint, Psalm or autoloader run has happened. T001, T025 (three events have no consumer yet), T026, T048 and every validation task (T050 and later) remain open.
