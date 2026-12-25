---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, contracts/notifications-and-mail.md, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change (PHPUnit under `apps/files_sharing/tests/AccessRequests/`, Vitest next to the Vue code, Behat in `build/integration/`).

**Organization**: Tasks are grouped by user story. Stories share one schema and service core (Phase 2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- All paths are relative to the repository root. `AR` = `apps/files_sharing/lib/AccessRequests`, `ART` = `apps/files_sharing/tests/AccessRequests`.
- Field citations use the form `data-model.md` `Table.column` for the canonical field definition (for example `data-model.md` `access_requests.level`). Constraints are not restated here.

## Conventions for every task that adds a PHP file

- `declare(strict_types=1);` and an SPDX AGPL-3.0-or-later header.
- After adding PHP files run `build/autoloaderchecker.sh` (done once in the Polish phase, but re-run whenever convenient).
- Commits: Conventional Commits with an `Assisted-by` trailer, no `Signed-off-by`.
- The plan recommends discussing the feature in a ticket first and delivering in six PRs (see plan.md Structure Decision); phases below map to that split.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton and configuration keys

- [X] T001 Create the directory skeleton `apps/files_sharing/lib/AccessRequests/{Db,Notification,Mail,Activity,Audit,Settings,BackgroundJob}`, `apps/files_sharing/tests/AccessRequests/`, `apps/files_sharing/src/access-request/` per plan.md
- [X] T002 Add the config keys `access_requests_enabled`, `access_requests_email_enabled`, `access_requests_federated_enabled`, `access_requests_rules_enabled`, `access_requests_expiry_days`, `access_requests_allowed_hosts`, `access_requests_public_thumbnails` to the app lexicon in `apps/files_sharing/lib/ConfigLexicon.php` (create it and register it per the app's `Application.php` if the app has none), with defaults and types from research.md §12 and FR-034
- [X] T003 [P] Add a PHPUnit test for the lexicon defaults (expiry range 1–90, email/federated defaults following existing sharing settings) in `apps/files_sharing/tests/AccessRequests/ConfigLexiconTest.php`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, events and the master-switch gate that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create the migration `apps/files_sharing/lib/Migration/Version36000Date20261224000000AccessRequests.php` creating `access_requests`, `access_request_deciders` and `access_request_rules` exactly as defined in `data-model.md` (all columns, indexes and the unique constraints on `access_requests.status_token_hash` and `access_request_deciders.secret_hash`; table names ≤ 23 chars)
- [X] T005 [P] Create entity and mapper `AccessRequest`/`AccessRequestMapper` in `apps/files_sharing/lib/AccessRequests/Db/`, covering `data-model.md` `access_requests.requester_type`, `access_requests.level`, `access_requests.status` as typed constants/enums, plus mapper methods: find pending by (file id, requester type, requester id), find by status token hash, conditional `transition(id, from pending, to ...)` returning affected rows (first-wins, research §5), list pending by file id, list expired candidates
- [X] T006 [P] Create entity and mapper `RequestDecider`/`RequestDeciderMapper` in `apps/files_sharing/lib/AccessRequests/Db/` for `data-model.md` `access_request_deciders.secret_hash`, `access_request_deciders.decider_uid`, `access_request_deciders.notified_at` (lookup by secret hash, list by request, delete by request)
- [X] T007 [P] Create entity and mapper `AutoApproveRule`/`AutoApproveRuleMapper` in `apps/files_sharing/lib/AccessRequests/Db/` for `data-model.md` `access_request_rules.kind`, `access_request_rules.value`, `access_request_rules.folder_id` (list by folder ids, delete by id)
- [X] T008 [P] Create the events `AccessRequestCreatedEvent`, `AccessRequestDecidedEvent`, `AccessRequestWithdrawnEvent`, `AccessRequestExpiredEvent`, `AccessRuleAddedEvent`, `AccessRuleRemovedEvent` in `apps/files_sharing/lib/Event/` per contracts/notifications-and-mail.md
- [X] T009 [P] Create `TokenGenerator` helper in `apps/files_sharing/lib/AccessRequests/TokenService.php`: 32-char `ISecureRandom` tokens, SHA-256 hashing, `hash_equals` comparison (research §4); used for `data-model.md` `access_requests.status_token_hash`, `access_request_deciders.secret_hash`
- [X] T010 [P] Create `FeatureGate` in `apps/files_sharing/lib/AccessRequests/FeatureGate.php` exposing master switch, email/federated/rules enabled, expiry days and public-thumbnail flags from the lexicon (FR-034, FR-038)
- [X] T011 [P] Create `LevelMapper` in `apps/files_sharing/lib/AccessRequests/LevelMapper.php` mapping `data-model.md` `access_requests.level` to share permission bitmasks (View=READ, Edit=READ|UPDATE|CREATE|DELETE, single file Edit=READ|UPDATE, Edit&share adds SHARE) and back (FR-008, research §7)
- [X] T012 [P] Create `DeciderResolver` in `apps/files_sharing/lib/AccessRequests/DeciderResolver.php`: owner plus users with SHARE bit from `IManager::getAccessList` (groups/teams expanded, capped), out-of-office last-modifier addition, disabled owner excluded, recomputed on demand (FR-014, FR-015, research §6)
- [X] T013 Create `CardBuilder` in `apps/files_sharing/lib/AccessRequests/CardBuilder.php`: look up the node by file id as admin, return name, type icon, owner display name/avatar, relative path, size, mtime, preview (256 px), flags for "no longer exists" (identical payload for unknown and trashed) and "ask the folder administrator" (group folder / external storage) (FR-002, FR-004, FR-006, research §3)
- [X] T014 Register everything (mappers, services, event listeners, notifier, activity provider/setting, background job) in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T015 [P] PHPUnit tests: mappers (first-wins transition, pending uniqueness lookups) in `apps/files_sharing/tests/AccessRequests/Db/AccessRequestMapperTest.php` (database test group)
- [X] T016 [P] PHPUnit tests for `TokenService`, `LevelMapper`, `FeatureGate` in `apps/files_sharing/tests/AccessRequests/TokenServiceTest.php`, `LevelMapperTest.php`, `FeatureGateTest.php`
- [X] T017 [P] PHPUnit tests for `DeciderResolver` (owner, Share-bit users, group expansion, out-of-office, disabled owner) in `apps/files_sharing/tests/AccessRequests/DeciderResolverTest.php`
- [X] T018 [P] PHPUnit tests for `CardBuilder` (existing, trashed vs unknown payload equality, group folder, external storage) in `apps/files_sharing/tests/AccessRequests/CardBuilderTest.php`

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Ask for access from a link I can't open (Priority: P1) 🎯 MVP

**Goal**: A logged-in user without access sees the request card at `/f/{fileid}`, submits, sees pending state, replaces or withdraws.

**Independent Test**: As `alice`, open another user's file link, submit a View request, confirm one pending row and a pending card; resubmit and confirm still one pending row.

### Tests for User Story 1

- [X] T019 [P] [US1] PHPUnit tests for `AccessRequestService` (create, replace pending, reject message and level violations from `data-model.md` `access_requests.message` and `access_requests.level`, owner/already-has-access short circuit, group folder/external storage refusal, no-decider-reachable error, withdraw by requester only) in `apps/files_sharing/tests/AccessRequests/AccessRequestServiceTest.php`
- [X] T020 [P] [US1] PHPUnit tests for `AccessRequestController` create/card/withdraw (status codes 400/403/404/409 per contracts/http-api.md, 404 when master switch off) in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`
- [X] T021 [P] [US1] PHPUnit tests for `ViewController::showFile` branches (accessible, inaccessible card, missing id, switch off keeps old redirect) in `apps/files/tests/Controller/ViewControllerTest.php`
- [X] T022 [P] [US1] Vitest tests for `RequestCard.vue` (card fields rendered as plain text, level picker, pending state, withdraw) in `apps/files_sharing/src/access-request/RequestCard.spec.ts`
- [X] T023 [P] [US1] Behat scenarios for create/replace/withdraw and the 404-when-disabled case in `build/integration/sharing_features/access_requests.feature` (plus step definitions in `build/integration/features/bootstrap/` if missing)

### Implementation for User Story 1

- [X] T024 [US1] Implement `AccessRequestService` in `apps/files_sharing/lib/AccessRequests/AccessRequestService.php`: `cardFor`, `create` (transactional replace of the pending row, status token generation, decider secret rows, per-item/per-email limits via `ILimiter` per research §10), `withdraw`, eligibility (FR-006, FR-009, FR-012, FR-013), populating `data-model.md` `access_requests.requester_id`, `access_requests.requester_name`, `access_requests.expires_at`, `access_requests.upgrade_share_id`; dispatches `AccessRequestCreatedEvent`
- [X] T025 [US1] Implement `apps/files_sharing/lib/Controller/AccessRequestController.php` endpoints `GET /card/{fileId}`, `POST /`, `DELETE /{id}`, `GET /?fileId=` with `#[NoAdminRequired]` and `#[UserRateLimit]` (stricter bucket for misses), all returning 404 with the master switch off (FR-007, FR-038)
- [X] T026 [US1] Add the OCS routes for the authenticated endpoints in `apps/files_sharing/appinfo/routes.php`
- [X] T027 [US1] Modify `showFile` in `apps/files/lib/Controller/ViewController.php`: on `NotFoundException`, ask `AccessRequestService::cardFor`; if the item exists and the feature is on, render the request-card page (provide initial state), if missing render "This item no longer exists", otherwise original redirect; count "not found" outcomes for telemetry (FR-001, FR-004, FR-038)
- [X] T028 [P] [US1] Create `apps/files_sharing/src/services/AccessRequestService.ts` (axios/OCS client for card, create, withdraw, list, decide, rules)
- [X] T029 [P] [US1] Create `apps/files_sharing/src/access-request/RequestCard.vue` and its entry point with `@nextcloud/vue`, rendering all text through interpolation only (no `v-html`), including the "no longer exists" and "Ask the folder administrator" states and pending/withdraw state; register the webpack entry in `apps/files_sharing/webpack` config used by the app
- [X] T030 [US1] Add the page loading of the card script/initial state in the files view template/controller path used by T027 (`apps/files/lib/Controller/ViewController.php`, `apps/files_sharing/lib/AppInfo/Application.php` for script registration)
- [X] T031 [US1] Handle edge cases in `AccessRequestService`: owner or equal/higher access redirects to the item; email of an existing local account returns the login hint (spec Edge Cases)

**Checkpoint**: US1 fully functional and testable independently

---

## Phase 4: User Story 2 - Decide from notification, email or sidebar (Priority: P1)

**Goal**: Deciders are notified (in-app and mail) and can approve, approve as View, or decline via notification, mail landing page, or sidebar; first decision wins.

**Independent Test**: Create a request; decide it via each channel in separate runs; the second decider sees "Already answered by …" and nothing changes.

### Tests for User Story 2

- [X] T032 [P] [US2] PHPUnit tests for `DecisionService` (first wins under simulated concurrent calls, permission re-check, cap at decider permissions FR-017, lower-level approval, decline note per `data-model.md` `access_requests.decision_note`, secret bound to its own decider and request, requester status token cannot decide) in `apps/files_sharing/tests/AccessRequests/DecisionServiceTest.php`
- [X] T033 [P] [US2] PHPUnit tests for `Notifier` and `NotificationDispatcher` (three actions, plain-text params, dismissal on first decision/withdrawal/expiry) in `apps/files_sharing/tests/AccessRequests/Notification/NotifierTest.php`
- [X] T034 [P] [US2] PHPUnit tests for `MailSender` decider mail (one secret per decider, no requester token in decider mail and vice versa, escaped content) in `apps/files_sharing/tests/AccessRequests/Mail/MailSenderTest.php`
- [X] T035 [P] [US2] PHPUnit tests for `PublicAccessRequestController` decide landing (GET changes nothing; POST applies; scanner-prefetch case; "Already answered by"; expired/withdrawn shows final state) in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerDecideTest.php`
- [X] T036 [P] [US2] Vitest tests for `SidebarRequestsSection.vue` and `DecisionLanding.vue` in `apps/files_sharing/src/components/SidebarRequestsSection.spec.ts`, `apps/files_sharing/src/access-request/DecisionLanding.spec.ts`
- [X] T037 [P] [US2] Behat scenarios for approve/decline via OCS and via decide secret (including self-approval attempt with the status token failing) in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 2

- [X] T038 [US2] Implement `DecisionService` in `apps/files_sharing/lib/AccessRequests/DecisionService.php`: resolve decider (from OCS session or from secret row only), re-check current Share permission before anything else, cap level, conditional transition to approved/declined (first wins, rollback to pending on share failure), set `data-model.md` `access_requests.decided_by`, `access_requests.decided_level`, `access_requests.decision_note`, dispatch `AccessRequestDecidedEvent`; the share creation call itself is delivered in US3 via an injected `ShareProvisioner` interface (stub returning no share until T049)
- [X] T039 [US2] Implement `Notifier` and `NotificationDispatcher` in `apps/files_sharing/lib/AccessRequests/Notification/` for `access_request_created` and the result subjects (object type `access_request`), approve/approve-view/decline API actions, dismissal; register the notifier in `apps/files_sharing/lib/AppInfo/Application.php`
- [X] T040 [US2] Implement decider `MailSender` methods in `apps/files_sharing/lib/AccessRequests/Mail/MailSender.php` using `IEMailTemplate`: requester name, avatar, message, level and three buttons to `/accessrequest/decide/{deciderSecret}`
- [X] T041 [US2] Add the OCS endpoints `POST /{id}/approve` and `POST /{id}/decline` (409 with `decidedBy`, 400 on policy failure) to `apps/files_sharing/lib/Controller/AccessRequestController.php`, and routes in `apps/files_sharing/appinfo/routes.php`
- [X] T042 [US2] Create `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` decide actions `GET/POST /accessrequest/decide/{deciderSecret}` (`#[PublicPage]`, `#[AnonRateLimit]`, GET never changes state, POST requires the confirmation) and add the public routes in `apps/files_sharing/appinfo/routes.php`
- [X] T043 [P] [US2] Create `apps/files_sharing/src/access-request/DecisionLanding.vue` (request summary, three buttons, one-tap confirm, final-state display) plus the template shell `apps/files_sharing/templates/accessrequest/decision.php`
- [X] T044 [P] [US2] Create `apps/files_sharing/src/components/SidebarRequestsSection.vue` (pending list, three actions, level picker defaulting to requested level) and register it in the existing sharing sidebar tab in `apps/files_sharing/src/` (the tab registration file)
- [X] T045 [US2] Out-of-office handling and notification of the last modifier (informed only when without Share permission) in `NotificationDispatcher` and `DeciderResolver` call sites (FR-015); when no decider is reachable, `AccessRequestService::create` returns the "cannot currently be processed" error

**Checkpoint**: US1 and US2 work independently; decisions are recorded but shares come in US3

---

## Phase 5: User Story 3 - Approval creates the normal share (Priority: P1)

**Goal**: Approval creates user / email / federated shares owned by the item owner, subject to sharing policy, and notifies the requester.

**Independent Test**: Approve one request per requester type; verify share type, level, and revocability in the owner's Sharing tab.

### Tests for User Story 3

- [X] T046 [P] [US3] PHPUnit tests for `ShareProvisioner` (TYPE_USER/TYPE_EMAIL/TYPE_REMOTE, single-file Edit mapping, owner as sharer, policy failure leaves request pending, item deleted or moved closes the request) in `apps/files_sharing/tests/AccessRequests/ShareProvisionerTest.php`
- [X] T047 [P] [US3] PHPUnit tests for requester result notifications and mails (approved with link for email share, declined, expired) in `apps/files_sharing/tests/AccessRequests/Mail/RequesterMailTest.php`
- [X] T048 [P] [US3] Behat scenarios: approved share exists for local, email and federated requester and appears in the owner's share list in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 3

- [X] T049 [US3] Implement `ShareProvisioner` in `apps/files_sharing/lib/AccessRequests/ShareProvisioner.php` using `IManager::newShare()/createShare()` with `setSharedBy` and `setShareOwner` set to the owner, type by `data-model.md` `access_requests.requester_type`, permissions via `LevelMapper`, store `data-model.md` `access_requests.share_id`; surface `GenericShareException` text; wire into `DecisionService` replacing the T038 stub
- [X] T050 [US3] Handle changed state at decision time in `DecisionService`: owner changed (recompute deciders and owner), item deleted/moved (close request with a clear message)
- [X] T051 [US3] Requester result notifications: local requesters via `Notifier` subjects `access_request_approved|declined|expired`, others via `MailSender` (approval mail contains the email-share link, never in HTTP responses) in `apps/files_sharing/lib/AccessRequests/Notification/` and `apps/files_sharing/lib/AccessRequests/Mail/MailSender.php`

**Checkpoint**: The core P1 loop (request → decide → share) works end to end

---

## Phase 6: Activity, audit and telemetry (cross-cutting for FR-035–FR-037)

**Purpose**: Records of every request and decision (SC-005); required by P1 stories, delivered as PR 2 in the plan

- [X] T052 [P] Create activity `Provider` and `Setting` in `apps/files_sharing/lib/AccessRequests/Activity/` for types `access_request_created|approved|approved_auto|declined|withdrawn|expired|rule_added|rule_removed` on owner and decider streams (plain-text parameters); register in `apps/files_sharing/appinfo/info.xml` and `Application.php`
- [X] T053 [P] Create the activity event listener publishing from the events of T008 in `apps/files_sharing/lib/AccessRequests/Activity/Listener.php`
- [X] T054 [P] Create `admin_audit` listener for the same events with requester type and identifier, file id and path, level, decider, share id in `apps/admin_audit/lib/Actions/AccessRequestActions.php` and register it in `apps/admin_audit/lib/AppInfo/Application.php`
- [X] T055 [P] Create OpenMetrics collection (requests by requester type, median time to decision, email decision share, auto-approved share, `/f/` not-found rate) in `apps/files_sharing/lib/OpenMetrics/AccessRequestMetrics.php` and register it
- [X] T056 [P] PHPUnit tests for the activity provider/listener, audit actions and metrics in `apps/files_sharing/tests/AccessRequests/Activity/ProviderTest.php`, `apps/admin_audit/tests/Actions/AccessRequestActionsTest.php`, `apps/files_sharing/tests/OpenMetrics/AccessRequestMetricsTest.php`

---

## Phase 7: User Story 4 - Ask without an account or from another Nextcloud (Priority: P2)

**Goal**: Logged-out visitors can request via email or Federated Cloud ID; the lookup is SSRF-safe; abuse is limited.

**Independent Test**: Logged out, submit once with an email and once with a Federated Cloud ID; both reach deciders with the right requester type; non-allowed internal host not contacted.

### Tests for User Story 4

- [X] T057 [P] [US4] PHPUnit tests for `RemoteProfileFetcher` (timeouts/size limits, redirect re-validation per hop, allowlist for private hosts, non-allowed internal host never contacted, image validation and PNG re-encode, failure falls back to given name) in `apps/files_sharing/tests/AccessRequests/RemoteProfileFetcherTest.php`
- [X] T058 [P] [US4] PHPUnit tests for public submit (validation of `data-model.md` `access_requests.requester_id` as email via `IEmailValidator` or Federated Cloud ID via `ICloudIdManager`, name length from `data-model.md` `access_requests.requester_name`, disabled types rejected, 20/h/IP and per-item/per-email limits, local-account email returns login hint) in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerSubmitTest.php`
- [X] T059 [P] [US4] PHPUnit test for the login initial state (`requestAccessUrl` only for `/f/{id}` targets and when enabled) in `tests/Core/Controller/LoginControllerTest.php`
- [X] T060 [P] [US4] Vitest tests for `PublicRequestPage.vue` (inputs shown per admin settings, plain-text rendering) in `apps/files_sharing/src/access-request/PublicRequestPage.spec.ts`
- [X] T061 [P] [US4] Behat scenarios for public submit, rate limit and disabled types in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 4

- [X] T062 [P] [US4] Implement `RemoteProfileFetcher` in `apps/files_sharing/lib/AccessRequests/RemoteProfileFetcher.php` per research §9 (`IClientService`, 3 s/5 s timeouts, 1 MiB profile and 512 KiB avatar limits, max 3 redirects, `IRemoteHostValidator` per hop, `access_requests_allowed_hosts` hostnames/CIDR), producing the value stored in `data-model.md` `access_requests.requester_avatar`
- [X] T063 [US4] Add public submit and page actions `GET/POST /accessrequest/{fileId}` to `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` with `#[AnonRateLimit(limit: 20, period: 3600)]`, the extra `ILimiter` buckets, thumbnail only when `access_requests_public_thumbnails` is on, and routes in `apps/files_sharing/appinfo/routes.php`
- [X] T064 [US4] Extend `AccessRequestService::create` for email and federated requesters (type enabling checks, verification fields from `data-model.md` `access_requests.email_verified`, federated profile fetch, confirmation mail with status link) in `apps/files_sharing/lib/AccessRequests/AccessRequestService.php` and `Mail/MailSender.php`
- [X] T065 [P] [US4] Create `apps/files_sharing/src/access-request/PublicRequestPage.vue` and shell template `apps/files_sharing/templates/accessrequest/public.php`
- [X] T066 [US4] Add `requestAccessUrl` initial state in `core/Controller/LoginController.php` when the redirect target matches `/f/{id}` and the feature is on, and render the "Don't have an account here? Request access" link under the login form in `core/src/` login view (and the matching template if the login form is server-rendered in `core/templates/login.php`)

**Checkpoint**: Public requests work independently of US5–US7

---

## Phase 8: User Story 5 - Ask for more access on an item I already have (Priority: P2)

**Goal**: A user with a View share requests Edit/Edit & share; approval raises the same share.

**Independent Test**: With a View share, request Edit, approve, confirm the one share now has Edit.

### Tests for User Story 5

- [X] T067 [P] [US5] PHPUnit tests for upgrade requests (level must exceed current permissions per Validation in data-model.md, 409 when already at level, approval calls `updateShare` and no second share) in `apps/files_sharing/tests/AccessRequests/UpgradeRequestTest.php`
- [X] T068 [P] [US5] Vitest tests for `RequestEditAccessButton.vue` (hidden when level already held) in `apps/files_sharing/src/components/RequestEditAccessButton.spec.ts`
- [X] T069 [P] [US5] Behat scenario for upgrade approve in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 5

- [X] T070 [US5] Support `upgrade: true` in `AccessRequestService::create` (find the requester's current share, record `data-model.md` `access_requests.upgrade_share_id`) and in `ShareProvisioner` (raise permissions via `IManager::updateShare`, no new share) in `apps/files_sharing/lib/AccessRequests/`
- [X] T071 [P] [US5] Create `apps/files_sharing/src/components/RequestEditAccessButton.vue` and add it to the existing `SharingEntry*` components in `apps/files_sharing/src/components/` for the user's own share entry

---

## Phase 9: User Story 6 - Follow and withdraw my request (Priority: P2)

**Goal**: Login-free status page with withdraw, plus expiry.

**Independent Test**: Submit, open the status link without logging in, withdraw, deciders' notifications disappear; expiry job marks old requests expired.

### Tests for User Story 6

- [X] T072 [P] [US6] PHPUnit tests for status page and withdraw (read + withdraw only, no decider secrets exposed, withdraw hidden after decision, token for `data-model.md` `access_requests.status_token_hash` lookups) in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerStatusTest.php`
- [X] T073 [P] [US6] PHPUnit tests for `ExpireRequestsJob` (expiry from the admin period and `data-model.md` `access_requests.expires_at`, notifications dismissed, requester notified, terminal states untouched) in `apps/files_sharing/tests/AccessRequests/BackgroundJob/ExpireRequestsJobTest.php`
- [X] T074 [P] [US6] Vitest tests for `StatusPage.vue` in `apps/files_sharing/src/access-request/StatusPage.spec.ts`
- [X] T075 [P] [US6] Behat scenarios for status, withdraw and attempt to decide with the status token (must fail) in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 6

- [X] T076 [US6] Add `GET /accessrequest/status/{statusToken}` and `POST /accessrequest/status/{statusToken}/withdraw` to `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and routes; the page lists notified deciders by display name from `data-model.md` `access_request_deciders.notified_at` rows and "Your request as deciders see it"
- [X] T077 [P] [US6] Create `apps/files_sharing/src/access-request/StatusPage.vue` and shell template `apps/files_sharing/templates/accessrequest/status.php`
- [X] T078 [US6] Implement `ExpireRequestsJob` (`TimedJob`, hourly) in `apps/files_sharing/lib/AccessRequests/BackgroundJob/ExpireRequestsJob.php`, register it in `apps/files_sharing/appinfo/info.xml`, dispatch `AccessRequestExpiredEvent`
- [X] T079 [US6] Ensure withdraw/expire dismiss all decider notifications and mark the decider secrets unusable (final state shown, no change) in `AccessRequestService`

---

## Phase 10: User Story 7 - Auto-approve routine requests on a folder (Priority: P3)

**Goal**: Folder rules auto-approve View requests for group members and verified email domains.

**Independent Test**: Add a group rule; a member requests an inner file and gets View immediately attributed to the rule; domain rule waits for mailbox verification.

### Tests for User Story 7

- [X] T080 [P] [US7] PHPUnit tests for `RuleService` (ancestor lookup, only View granted, creator still decider and still group member, verified-only domain match per `data-model.md` `access_request_rules.kind`/`value`, rules disabled) in `apps/files_sharing/tests/AccessRequests/RuleServiceTest.php`
- [X] T081 [P] [US7] PHPUnit tests for `RequesterVerification` (GET no state change, POST confirms, unverified never auto-approved, link emailed not returned) in `apps/files_sharing/tests/AccessRequests/RequesterVerificationTest.php`
- [X] T082 [P] [US7] Vitest tests for `RulesList.vue` in `apps/files_sharing/src/components/RulesList.spec.ts`
- [X] T083 [P] [US7] Behat scenarios for group rule, domain rule and rule removal in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 7

- [X] T084 [P] [US7] Implement `RuleService` in `apps/files_sharing/lib/AccessRequests/RuleService.php` (CRUD by deciders only, validation and lower-casing of `data-model.md` `access_request_rules.value`, evaluation by ancestor folder ids, level fixed at View), dispatching `AccessRuleAddedEvent`/`AccessRuleRemovedEvent`
- [X] T085 [P] [US7] Implement `RequesterVerification` in `apps/files_sharing/lib/AccessRequests/RequesterVerification.php` and the endpoints `GET/POST /accessrequest/verify/{verifyToken}` in `PublicAccessRequestController.php` (verify mail via `MailSender`), setting `data-model.md` `access_requests.email_verified`, then triggering rule evaluation
- [X] T086 [US7] Hook rule evaluation into `AccessRequestService::create` (group rules for logged-in local users) and verification success (domain rules), recording `data-model.md` `access_requests.rule_id` and `decided_by` null, status approved, activity `approved_auto`
- [X] T087 [US7] Add OCS endpoints `GET /rules`, `POST /rules`, `DELETE /rules/{id}` (404 when rules disabled) in `apps/files_sharing/lib/Controller/AccessRequestController.php` and routes in `apps/files_sharing/appinfo/routes.php`
- [X] T088 [P] [US7] Create `apps/files_sharing/src/components/RulesList.vue` and add the Requests → Rules subsection to `SidebarRequestsSection.vue`, hidden when rules are disabled

---

## Phase 11: Administration settings (FR-034)

**Purpose**: Admin UI for the keys defined in T002

- [X] T089 Add the "Access requests" block to the Sharing admin section in `apps/settings/lib/Settings/Admin/Sharing.php` and its Vue/template counterpart under `apps/settings/` (initial state for all seven keys, validation of expiry 1–90 and of host/CIDR entries in `access_requests_allowed_hosts`)
- [X] T090 [P] PHPUnit tests for the admin settings initial state and validation in `apps/settings/tests/Settings/Admin/SharingTest.php`

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T091 Run `build/autoloaderchecker.sh` and update `lib/composer` autoload files if it reports new classes
- [X] T092 [P] Security review pass against SC-006 in `apps/files_sharing/lib/AccessRequests/` and the controllers: requester/status-token cannot decide, secret never in requester mail, no state change on GET, all outputs plain text, permission checks before any operation
- [X] T093 [P] Cypress e2e `cypress/e2e/files_sharing/access-requests/access-requests.cy.ts` covering the quickstart manual scenarios 1, 2, 5 and master-switch-off behaviour
- [ ] T094 [P] (not run: PHP and node_modules are not installed in this environment) Run PHP lint/psalm and frontend lint/typecheck (`composer run cs:check`, `composer run psalm`, `npm run lint`, `npm run typescript:check`) and fix findings in the new files
- [ ] T095 [P] (psalm response types added to `ResponseDefinitions.php`; `openapi*.json` still has to be regenerated with PHP available) Add OCS API documentation entries for the new endpoints (openapi regeneration via `composer run openapi` for `apps/files_sharing`) and commit the updated `openapi*.json`
- [ ] T096 (needs a live instance, none available here) Run the full quickstart validation in `specs/001-access-requests/quickstart.md` on a live instance (including the security scenario) and record results for the contributor
- [X] T097 Check the change size and advise the contributor to split into the PRs listed in plan.md and to open a discussion ticket first (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** needs Phase 2. **US2 (4)** needs US1 (requests exist). **US3 (5)** needs US2 (`DecisionService`). US1–US3 together are the P1 MVP.
- **Phase 6 (activity/audit/telemetry)** needs events (T008) and can run in parallel with US2/US3 once T024/T038 exist.
- **US4 (7)** needs US1; its mails reuse T040. **US5 (8)** needs US3. **US6 (9)** needs US1 and US2 (notification dismissal). **US7 (10)** needs US3 and the verification from US4 (email domain rules).
- **Phase 11 (admin UI)** only needs T002 and can run any time after Phase 1.
- **Polish (12)** needs all desired stories.

### Within Each Story

Tests first (they must fail), then services, then controllers/routes, then Vue. Tasks touching the same file (`AccessRequestService.php`, `PublicAccessRequestController.php`, `routes.php`, `access_requests.feature`, `MailSender.php`) are not marked [P] with each other and must be done sequentially.

## Parallel Examples

```bash
# Phase 2 after T004: entities and helpers in parallel
T005 AccessRequest entity+mapper | T006 RequestDecider | T007 AutoApproveRule | T008 events | T009 TokenService | T010 FeatureGate | T011 LevelMapper | T012 DeciderResolver

# User Story 1 tests together
T019 service tests | T020 controller tests | T021 ViewController tests | T022 RequestCard spec

# After US3: independent stories
US4 (T057–T066) | US5 (T067–T071) | US6 (T072–T079) | Phase 6 | Phase 11
```

## Implementation Strategy

### MVP First (US1 + US2 + US3)

1. Phase 1 → Phase 2 → US1 → US2 → US3, then Phase 6 (activity and audit are required by SC-005).
2. **Stop and validate** quickstart scenarios 1, 2 and the security scenario for local users.
3. Ship as PRs 1–2 of the plan.

### Incremental Delivery

1. Add US4 (public page, email, federated) → PRs 3–4.
2. Add US5 and US6 (small, independent).
3. Add US7 and admin settings (PRs 5–6).
4. Each increment is testable without breaking previous ones.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- Master switch off must leave `/f/{id}` behaving as today at every increment (FR-038).
- Do not add `Signed-off-by`; the contributor signs with `git commit -s`.
- Validate behaviour on a live instance (T096) in addition to automated tests.
