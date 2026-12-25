---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-endpoints.md, events-and-notifications.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change (PHPUnit, Vitest, Behat per plan.md).

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. `AR` = `apps/files_sharing/lib/AccessRequest`, `T` = `apps/files_sharing/tests`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US8) from spec.md
- Field constraints are cited as `data-model.md` + `table.column`; they are not repeated here.
- Every new PHP file needs the SPDX AGPL-3.0-or-later header and `declare(strict_types=1);`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton and registration points

- [X] T001 Create directories `apps/files_sharing/lib/AccessRequest/Event`, `apps/files_sharing/tests/AccessRequest`, `apps/files_sharing/templates/access-request` and `apps/files_sharing/src/views` entries per plan.md Structure
- [X] T002 [P] Add the six config keys from `data-model.md` "Config keys" (`access_requests_enabled`, `access_requests_allow_email`, `access_requests_allow_federated`, `access_requests_allow_rules`, `access_requests_expiry_days`, `access_requests_lookup_hosts`) to `apps/files_sharing/lib/Config/ConfigLexicon.php`; expiry clamped to the range in `data-model.md`; email/federated defaults follow the existing "share via email" and "send shares to other servers" settings (FR-028)
- [X] T003 [P] Add empty route group for AccessRequest pages, form endpoints and OCS endpoints from `contracts/http-endpoints.md` to `apps/files_sharing/appinfo/routes.php` (controllers wired in later phases)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, level mapping, credentials, events, decider computation, shared services used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `apps/files_sharing/lib/Migration/Version36000Date2026122400000.php` creating `share_access_requests`, `share_access_tokens`, `share_access_rules` exactly as defined in `data-model.md` (all columns, indexes, unique keys; Oracle-safe names; nullable/length constraints from the cited columns)
- [X] T005 [P] Create `AR/Level.php` enum (view, edit, edit_share) mapping to permission bits per FR-007, for files vs folders, with the integer values of `data-model.md` `share_access_requests.level`, plus `T/AccessRequest/LevelTest.php`
- [X] T006 [P] Create entity `AR/AccessRequest.php` and `AR/AccessRequestMapper.php` (QBMapper) covering all columns and status values of `data-model.md` `share_access_requests.status` and `.requester_type`; include mapper methods: find by id, find pending by requester+file, find latest declined for cool-down, list pending by file, atomic claim `pending→deciding` (single conditional UPDATE), release `deciding→pending`, expire-due query
- [X] T007 [P] Create entity `AR/AccessToken.php` and `AR/AccessTokenMapper.php`: store only SHA-256 hash per `data-model.md` `share_access_tokens.token_hash`; purposes per `share_access_tokens.purpose`; `decider_uid` per `share_access_tokens.decider_uid`; lookup by plaintext token (hash then query); delete by request id
- [X] T008 [P] Create entity `AR/AutoApproveRule.php` and `AR/AutoApproveRuleMapper.php` honoring `data-model.md` `share_access_rules.kind`, `.value` and the unique key; lookup by folder IDs (ancestors)
- [X] T009 [P] Create typed events in `AR/Event/` (`AccessRequestCreated`, `AccessRequestApproved`, `AccessRequestDeclined`, `AccessRequestWithdrawn`, `AccessRequestExpired`, `AutoApproveRuleAdded`, `AutoApproveRuleRemoved`) carrying the payload listed in `contracts/events-and-notifications.md`
- [X] T010 Mapper integration tests (including claim exclusivity, token hash lookup, rule uniqueness) in `T/AccessRequest/AccessRequestMapperTest.php`, `AccessTokenMapperTest.php`, `AutoApproveRuleMapperTest.php`; migration test in `T/Migration/Version36000Date2026122400000Test.php`
- [X] T011 [P] Create `AR/TokenService.php`: generate 32-byte random tokens, persist hashed per purpose, validate token → (request, purpose, decider_uid), reject decider/verify tokens unless request is pending, invalidate all tokens on terminal state (FR-020); test in `T/AccessRequest/TokenServiceTest.php` covering purpose cross-authorisation refusal
- [X] T012 [P] Create `AR/Settings.php` helper reading the lexicon keys (master switch, allow email/federated/rules, clamped expiry, lookup hosts) for reuse by controllers/services; test in `T/AccessRequest/SettingsTest.php`
- [X] T013 Create `AR/DeciderResolver.php`: owner + all Share-permission holders (direct, group, team) via `IManager` share lookups, 50-decider notification cap, out-of-office fallback to last modifier only if they hold Share permission, `isDecider(uid, fileId)` and `maxPermissions(uid, fileId)` (FR-013, FR-014, FR-015); test in `T/AccessRequest/DeciderResolverTest.php`
- [X] T014 Create `AR/CardBuilder.php` producing the read-only card DTO (name, icon, owner name/avatar, size, mtime, thumbnail URL; path only when authenticated per FR-006); detects not-found/trashed (FR-004), group-folder/external-storage "Ask the folder administrator" (FR-005) and already-has-access cases; owner lookup via `IUserMountCache`; test in `T/AccessRequest/CardBuilderTest.php`
- [X] T015 Create `AR/DecisionService.php` core: `approve(request, deciderUid, level)` re-checking decider status and capping level to `min(requested, decider permissions)` **before** acting, atomic claim via T006, share creation through `OCP\Share\IManager::createShare` as owner for local/email/federated types (FR-016), policy failure → release to `pending` with a reason (US2-7), `decline(request, deciderUid, note)` honoring `data-model.md` `share_access_requests.decline_note`, `withdraw`, `expire`; dispatches T009 events; test in `T/AccessRequest/DecisionServiceTest.php` (cap, concurrency, lost permission, policy refusal)
- [X] T016 Create `AR/RequestService.php` core: `create` validating `data-model.md` `share_access_requests.message`, `.requester_name`, `.requester_id` (email lower-cased) and `.level`; master-switch and type-enabled checks; replace existing pending request (marks old `withdrawn` in one transaction); 24 h cool-down after decline (FR-012); creates tokens; dispatches `AccessRequestCreated`; test in `T/AccessRequest/RequestServiceTest.php`
- [X] T017 Run `build/autoloaderchecker.sh` and commit-ready regenerate of `lib/composer` autoload files for all new PHP classes created in this phase

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Local user requests access from a link (Priority: P1) 🎯 MVP

**Goal**: Logged-in user hitting `/f/{fileid}` for an inaccessible item gets the request card, can submit, see pending, and withdraw.

**Independent Test**: As `bob`, open `/f/<alice file id>`, submit View request, see pending, withdraw; verify no share exists (quickstart §2.1).

### Tests for User Story 1

- [X] T018 [P] [US1] Controller tests for card page, create (session identity only, FR-011), replace, withdraw, not-found, folder-admin states in `T/Controller/AccessRequestControllerTest.php`
- [X] T019 [P] [US1] ViewController test for inaccessible-but-existing file → request page redirect and master-switch-off unchanged behavior in `apps/files/tests/Controller/ViewControllerTest.php`
- [X] T020 [P] [US1] Vitest spec for card component in `apps/files_sharing/src/views/AccessRequestCard.spec.ts`
- [X] T021 [P] [US1] Preview controller test (throttle, 256 px, icon fallback) in `T/Controller/AccessRequestPreviewControllerTest.php`

### Implementation for User Story 1

- [X] T022 [US1] Hook `showFile` in `apps/files/lib/Controller/ViewController.php`: when the file exists in the filecache but is inaccessible to the logged-in user and the feature is enabled, redirect to `/request/{fileid}`; otherwise keep current behavior (R2, SC-008)
- [X] T023 [US1] Implement `apps/files_sharing/lib/Controller/AccessRequestController.php` actions `card` (GET `/request/{fileid}`), `create` (POST `/request/{fileid}`), `withdraw`; throttle attributes per FR-027; error bodies reveal no internal details
- [X] T024 [P] [US1] Implement `apps/files_sharing/lib/Controller/AccessRequestPreviewController.php` (GET `/request/{fileid}/preview`, session or PublicPage, throttled)
- [X] T025 [P] [US1] Create templates `apps/files_sharing/templates/access-request/card.php` and entry script `apps/files_sharing/src/access-request.ts` with initial state
- [X] T026 [US1] Create `apps/files_sharing/src/views/AccessRequestCard.vue` (level selector, message limited per `data-model.md` `share_access_requests.message`, sent/pending/withdraw states, "no longer exists" and "Ask the folder administrator" states) and register it in the webpack/vite entry config
- [X] T027 [US1] Register routes for these actions in `apps/files_sharing/appinfo/routes.php`; run `build/autoloaderchecker.sh`

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 2 - Deciders approve or decline (Priority: P1)

**Goal**: Deciders are notified (INotifier, email, Activity), can approve/decline from notifications and the Files sidebar; first decision wins.

**Independent Test**: Create a request; approve via notification, then via sidebar in separate runs; verify share, dismissed notifications, requester informed (quickstart §2.2).

### Tests for User Story 2

- [X] T028 [P] [US2] OCS controller tests (list, approve cap 403, decline, withdraw, 409 on answered) in `T/Controller/AccessRequestOCSControllerTest.php`
- [X] T029 [P] [US2] Notifier tests (prepare, actions, dismissal) in `T/Notification/AccessRequestNotifierTest.php`
- [X] T030 [P] [US2] Mailer tests (escaping, reference number, per-decider links) in `T/AccessRequest/MailerTest.php`
- [X] T031 [P] [US2] Activity provider/setting tests in `T/Activity/Providers/AccessRequestsTest.php`
- [X] T032 [P] [US2] Vitest specs for sidebar section in `apps/files_sharing/src/views/SharingRequests.spec.ts`
- [X] T033 [P] [US2] Behat scenarios for create/approve/decline/already-decided in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 2

- [X] T034 [US2] Extend `apps/files_sharing/lib/Notification/Notifier.php` for object type `access_request` (subject params, actions `approve`, `approve_view`, `decline`, unverified flag) and requester decision/expiry notifications per `contracts/events-and-notifications.md`
- [X] T035 [P] [US2] Create `AR/Mailer.php` request and decision mails (templates in `apps/files_sharing/templates/access-request/mail-*.php`), escaping all user content, reference number = `data-model.md` `share_access_requests.id`
- [X] T036 [P] [US2] Create listener `apps/files_sharing/lib/Listener/AccessRequestNotificationListener.php` creating per-decider notifications on `AccessRequestCreated` and dismissing on terminal events; register in `Application.php`
- [X] T037 [P] [US2] Create `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` and `Settings/AccessRequests.php`; register in `appinfo/info.xml`
- [X] T038 [US2] Implement `apps/files_sharing/lib/Controller/AccessRequestOCSController.php` (list pending, approve with level, decline with note, withdraw) delegating to `DecisionService`; routes in `routes.php`
- [X] T039 [P] [US2] Create sidebar `apps/files_sharing/src/views/SharingRequests.vue` (+ `SharingRequestEntry.vue`) with level picker defaulting to requested level, decline note, and mount it in the sharing tab
- [X] T040 [US2] Requester decision notification/email (local: notification; others: email) in `DecisionService` via the T034/T035 pieces

**Checkpoint**: US1 + US2 work end to end for local users

---

## Phase 5: User Story 3 - Decide from the email without logging in (Priority: P1)

**Goal**: Per-decider email links open a confirmation screen; only POST applies the decision.

**Independent Test**: Open each email button logged out: DB unchanged until confirm; capped level; requester token refused (quickstart §2.2).

### Tests for User Story 3

- [X] T041 [P] [US3] Controller tests: GET never mutates, POST applies and attributes decider from token, level capped, requester/verify token refused, altered identity rejected, 409 `answeredBy`, 422 policy, 403 lost permission in `T/Controller/AccessRequestDecisionControllerTest.php`
- [X] T042 [P] [US3] Behat scenario for email decision and parallel POSTs (one 200, one 409) in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 3

- [X] T043 [US3] Implement `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php`: GET `/request/decide/{token}` (confirmation only, advisory `level`) and POST `/request/decide/{token}`; identity from token only; brute-force protection attributes
- [X] T044 [P] [US3] Create template `apps/files_sharing/templates/access-request/decide-confirm.php` including "Already answered by <name>" state
- [X] T045 [US3] Add decide links (per-decider tokens from `TokenService`) to the request mail in `AR/Mailer.php`; register routes

**Checkpoint**: Email decision flow works

---

## Phase 6: User Story 4 - No-account and federated requesters (Priority: P2)

**Goal**: Public request page, login-page link, email and federated requesters, SSRF-safe federated lookup.

**Independent Test**: Submit via public page with email and with Cloud ID; approve; verify share types; unlisted private host causes no outgoing call (quickstart §2.3–2.4).

### Tests for User Story 4

- [X] T046 [P] [US4] `FederatedProfileFetcher` tests (timeout, 3 redirects, avatar size, non-image, redirect-to-internal, trusted CIDR/suffix allow, no failure detail leak) in `T/AccessRequest/FederatedProfileFetcherTest.php`
- [X] T047 [P] [US4] `TrustedLookupHosts` tests (CIDR, suffix, IPv6, malformed entries) in `T/AccessRequest/TrustedLookupHostsTest.php`
- [X] T048 [P] [US4] Controller tests for anonymous create (path hidden, 20/h limit → 429, disabled type → 403, cool-down 409) added to `T/Controller/AccessRequestControllerTest.php`
- [X] T049 [P] [US4] LoginController test for "Request access" link only for `/f/` post-login targets in `tests/Core/Controller/LoginControllerTest.php`
- [X] T050 [P] [US4] Decision tests for email share and federated share creation in `T/AccessRequest/DecisionServiceTest.php`

### Implementation for User Story 4

- [X] T051 [P] [US4] Create `AR/TrustedLookupHosts.php` (admin allow-list of CIDR / host-suffix from `access_requests_lookup_hosts`)
- [X] T052 [US4] Create `AR/FederatedProfileFetcher.php` using `IClientService` with 5 s bound, 3 redirects, 256 KiB avatar cap, image re-encode, per-hop private-address check honoring T051, avatar stored under appdata per `data-model.md` `share_access_requests.requester_avatar` (FR-026)
- [X] T053 [US4] Extend `RequestService::create` for email/federated requesters: validate `requester_id` forms, call fetcher once at submit, fall back to the supplied name on failure, per-address/per-item confirmation throttling, anonymous path-hiding via `CardBuilder`
- [X] T054 [US4] Extend `AccessRequestController` for anonymous (PublicPage) create with 20/h/IP limit and brute-force throttling; public form in `AccessRequestCard.vue` (name + email or Cloud ID); disabled types not offered
- [X] T055 [US4] Core login page hook in `core/Controller/LoginController.php` and login template/initial state to show "Don't have an account here? Request access" for `/f/` targets only (FR-003)
- [X] T056 [P] [US4] Confirmation email to requester in `AR/Mailer.php` and unverified labelling of self-declared identity in notification, email and sidebar (FR-018)
- [X] T057 [US4] Verify support for email/federated share creation (password/expiry policy) in `DecisionService`; add Behat scenarios in `build/integration/sharing_features/access_requests.feature`

**Checkpoint**: Public and federated requests work

---

## Phase 7: User Story 5 - Requester follows and withdraws a request (Priority: P2)

**Goal**: Status page without login, withdraw, expiry with notification.

**Independent Test**: Open status link from confirmation email, verify content, withdraw; shorten expiry and run job (quickstart §2.5).

### Tests for User Story 5

- [X] T058 [P] [US5] Status/withdraw controller tests (requester token only, 409 if not pending, nothing beyond the request revealed) in `T/Controller/AccessRequestControllerTest.php`
- [X] T059 [P] [US5] `ExpireAccessRequestsJob` test in `T/BackgroundJob/ExpireAccessRequestsJobTest.php`
- [X] T060 [P] [US5] Vitest spec for `AccessRequestStatus.vue` in `apps/files_sharing/src/views/AccessRequestStatus.spec.ts`

### Implementation for User Story 5

- [X] T061 [US5] Add `status` and `withdrawStatus` actions to `AccessRequestController` (GET `/request/status/{token}`, POST `/request/status/{token}/withdraw`), throttled
- [X] T062 [P] [US5] Create `templates/access-request/status.php` and `src/views/AccessRequestStatus.vue` (state, level, decider display names, "Your request as deciders see it", withdraw)
- [X] T063 [P] [US5] Create `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php` (daily, uses `expires_at` from `data-model.md` `share_access_requests.expires_at`, calls `DecisionService::expire`); register in `appinfo/info.xml`
- [X] T064 [US5] Add status link to decision and expiry mails; expiry notification/email to requester

---

## Phase 8: User Story 6 - Request more access to an existing share (Priority: P2)

**Goal**: Raise an existing share from the sharing sidebar.

**Independent Test**: With a View share request Edit, approve, verify one share changed (quickstart §2.5).

### Tests for User Story 6

- [X] T065 [P] [US6] Tests for `raise` OCS action and approval raising/recreating share (no duplicate) in `T/Controller/AccessRequestOCSControllerTest.php` and `T/AccessRequest/DecisionServiceTest.php`
- [X] T066 [P] [US6] Vitest spec for "Request edit access" action in `apps/files_sharing/src/components/SharingEntrySimple.spec.ts`

### Implementation for User Story 6

- [X] T067 [US6] Add `POST /access-requests/raise` to `AccessRequestOCSController` creating a request with `data-model.md` `share_access_requests.existing_share_id` set after verifying the share belongs to the caller
- [X] T068 [US6] In `DecisionService`, when `existing_share_id` is set, update that share's permissions; if removed, create a new share or return a "cannot proceed" result without duplicates
- [X] T069 [US6] Add "Request edit access" action to the user's own share entry in `apps/files_sharing/src/components/SharingEntrySimple.vue` with level choice and send

---

## Phase 9: User Story 7 - Auto-approve rules for folders (Priority: P3)

**Goal**: Group and domain rules approve View automatically, with verification for domains.

**Independent Test**: Add group and domain rules; submit matching/non-matching requests (quickstart §2.6).

### Tests for User Story 7

- [X] T070 [P] [US7] `RuleMatcher` tests (group member, exact-domain, lookalike `valmont-legal.com.evil.example`, IDN, case-insensitive, creator lost Share permission, admin disabled, View-only regardless of level) in `T/AccessRequest/RuleMatcherTest.php`
- [X] T071 [P] [US7] Rules OCS tests (add requires Share permission and group membership, remove by any decider, disabled → 403) in `T/Controller/AccessRequestOCSControllerTest.php`
- [X] T072 [P] [US7] Verify-flow controller tests in `T/Controller/AccessRequestDecisionControllerTest.php`; Vitest spec `apps/files_sharing/src/views/SharingRequestRules.spec.ts`

### Implementation for User Story 7

- [X] T073 [US7] Create `AR/RuleMatcher.php`: walk folder ancestors, match per `data-model.md` `share_access_rules.kind` and `.value` (domain exact, IDN-normalised), gate domain matches on `share_access_requests.email_verified`, re-check creator's Share permission and group memberships at match time
- [X] T074 [US7] Integrate matcher into `RequestService::create`: automatic approval at View via `DecisionService` with `rule_id` set, `AccessRequestApproved(automatic)` event, share link returned/emailed for verified domain match
- [X] T075 [US7] Add verify token flow: verification mail in `AR/Mailer.php`, GET/POST `/request/verify/{token}` actions in `AccessRequestDecisionController`, template `templates/access-request/verify-confirm.php`; may trigger rule approval and return the share link
- [X] T076 [US7] Add rules list/add/remove to `AccessRequestOCSController` dispatching `AutoApproveRuleAdded/Removed`
- [X] T077 [P] [US7] Create sidebar Rules section `apps/files_sharing/src/views/SharingRequestRules.vue`

---

## Phase 10: User Story 8 - Admin configuration and audit (Priority: P3)

**Goal**: Admin settings, Activity and audit coverage, opt-in metrics.

**Independent Test**: Toggle settings and verify behavior; run lifecycle and check Activity and audit (quickstart §2.7).

### Tests for User Story 8

- [X] T078 [P] [US8] Tests for admin settings validation (expiry 1–90, lookup hosts CIDR/suffix) in `T/Settings/AdminAccessRequestsTest.php`
- [X] T079 [P] [US8] Audit listener tests for every event in `apps/admin_audit/tests/Listener/SharingEventListenerTest.php`
- [X] T080 [P] [US8] OpenMetrics tests in `T/OpenMetrics/AccessRequest*Test.php`; Behat master-switch-off scenario in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 8

- [X] T081 [US8] Admin UI and setter: extend `apps/settings/src/components/AdminSettingsSharingForm.vue` (or `apps/files_sharing/lib/Settings/Admin.php`) with master switch, no-account, federated, rules, expiry and trusted lookup hosts; server-side validation of expiry and host entries
- [X] T082 [US8] Handle every event in `apps/admin_audit/lib/Listener/SharingEventListener.php` and `Actions/Sharing.php` (requester type/id, file ID and path, level, decider, share ID); register listeners
- [X] T083 [P] [US8] Add opt-in metrics under `apps/files_sharing/lib/OpenMetrics/` (requests by type, median time to decision, email-decision share, auto-approved share, `/f/` not-found rate)
- [X] T084 [US8] Ensure master switch off disables routes, card, login link, notifications and expiry job (404 as today) in controllers, `ViewController` hook and `LoginController`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T085 [P] Run `build/autoloaderchecker.sh` and regenerate composer autoload files for all new PHP files
- [ ] T086 [P] Verify SPDX headers on every new PHP/TS/Vue/PHP-template file and run `composer run cs:check`, `composer run psalm`, `npm run lint`
- [X] T087 Add `apps/files_sharing/tests/AccessRequest/SecurityRegressionTest.php` covering SC-006 (requester credential can't decide, no GET state change, level cap) and SC-007 (no outgoing connection to unlisted internal hosts)
- [ ] T088 Run quickstart.md scenarios end to end on a live instance (including concurrency) and record results for the contributor; list the security-sensitive code (credentials, SSRF, access control) for human review
- [X] T089 Report to the contributor the recommended PR split and ticket-first advice from plan.md Constitution Check

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2, blocks all stories) → stories → Polish (11)
- **US1 (P1)**: after Phase 2 only (MVP)
- **US2 (P1)**: after Phase 2; end-to-end verification needs US1's creation path
- **US3 (P1)**: after US2 (reuses Mailer, DecisionService)
- **US4 (P2)**: after US1/US2 (extends `RequestService`, controller, Mailer)
- **US5 (P2)**: after US1; status link in mails builds on US2 mails
- **US6 (P2)**: after US2 (decision path)
- **US7 (P3)**: after US2, US3 (verify flow) and US4 (email requesters)
- **US8 (P3)**: after event definitions (Phase 2); audit/admin can proceed in parallel with other stories, T084 last

### Within Each Story

- Tests first (they must fail), then entities/services, controllers, templates/UI
- Tasks touching the same file (`AccessRequestController.php`, `routes.php`, `Mailer.php`, `DecisionService.php`) are sequential

### Parallel Opportunities

- Phase 2: T005–T009, T011, T012 run in parallel after T004's design is fixed
- Each story's `[P]` test tasks can be written together; US2 T035–T037/T039 are independent files
- After Phase 2, US1, US8 (audit/admin) and, with staffing, US5 can proceed in parallel

## Parallel Example: User Story 2

```bash
Task: "Notifier tests in apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php"
Task: "Mailer tests in apps/files_sharing/tests/AccessRequest/MailerTest.php"
Task: "Activity provider in apps/files_sharing/lib/Activity/Providers/AccessRequests.php"
Task: "Sidebar view in apps/files_sharing/src/views/SharingRequests.vue"
```

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1; validate (quickstart §2.1)
2. Add US2 + US3 (all P1) to make requests decidable, then validate §2.2

### Incremental Delivery

US4 → US5 → US6 → US7 → US8, validating each against its quickstart scenario. Suggested PR split (plan.md): (1) schema + service + local flow = Phases 1–4, (2) email/credentials = US3, (3) public/federated = US4–US5, (4) rules = US7, (5) admin/audit/metrics = US8.

## Notes

- Commits follow Conventional Commits with the `Assisted-by` trailer; no `Signed-off-by`
- Never change state on a GET; never derive decider identity from a link parameter
- Run `NOCOVERAGE=0 ./autotest.sh sqlite <path>` for PHP tests
