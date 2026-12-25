# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests for every logic change and no PR is accepted without them, and plan.md lists PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files_access_requests`) and Vitest. Each test task comes before the implementation tasks of the same story and must fail without that implementation.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US6). Setup, Foundational and Polish tasks have no story label
- Every task names its exact file path

## Conventions

- App root: `apps/files_access_requests/`. Full repository paths are given in every task.
- Field constraints are cited, not copied. A citation names `data-model.md` and the exact `Entity.field`, for example `data-model.md` `Access Request.requested_level`. Settings constraints cite `contracts/admin-config.md` by key.
- FR-nnn and SC-nnn refer to `spec.md`. R-n refers to the risk table in `plan.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and frontend build, following the layout of existing bundled apps (`apps/comments` is the reference)

- [X] T001 Create app metadata in `apps/files_access_requests/appinfo/info.xml` (id `files_access_requests`, namespace `FilesAccessRequests`, AGPL-3.0-or-later, dependencies `files`, `files_sharing`, `sharebymail`, `federatedfilesharing`)
- [X] T002 [P] Create the empty route file `apps/files_access_requests/appinfo/routes.php`
- [ ] T003 [P] Create `apps/files_access_requests/package.json` and `apps/files_access_requests/vite.config.ts` with the build setup of `apps/comments`; add no new third-party packages (plan.md Technical Context)
- [ ] T004 [P] Create the Vitest configuration `apps/files_access_requests/vitest.config.ts` and `apps/files_access_requests/tests/js/setup.ts`
- [X] T005 [P] Create the app icon `apps/files_access_requests/img/app.svg`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, entities, settings and the master switch. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create migration `apps/files_access_requests/lib/Migration/Version1000Date20261224000000.php` for table `files_access_requests` with every column of `data-model.md` `Access Request`, an index on `file_id`, a unique index on `token_hash` (`data-model.md` `Access Request.token_hash`) and a unique index on `pending_key` (`data-model.md` `Access Request.pending_key`)
- [X] T007 [P] Create migration `apps/files_access_requests/lib/Migration/Version1000Date20261224000001.php` for table `files_access_request_deciders` with the fields of `data-model.md` `Decider`, an index on `request_id` and a unique index on `decision_token_hash`
- [X] T008 [P] Create migration `apps/files_access_requests/lib/Migration/Version1000Date20261224000002.php` for table `files_access_request_rules` with the fields of `data-model.md` `Request Rule` and a unique index on (`folder_file_id`, `kind`, `value`)
- [X] T009 [P] Create entity and mapper `apps/files_access_requests/lib/Db/AccessRequest.php` and `apps/files_access_requests/lib/Db/AccessRequestMapper.php`, with a conditional state update method (`WHERE id = ? AND state = 'pending'`) returning the affected row count (`data-model.md` State transitions)
- [X] T010 [P] Create entity and mapper `apps/files_access_requests/lib/Db/Decider.php` and `apps/files_access_requests/lib/Db/DeciderMapper.php`
- [X] T011 [P] Create entity and mapper `apps/files_access_requests/lib/Db/Rule.php` and `apps/files_access_requests/lib/Db/RuleMapper.php`
- [X] T012 Create `apps/files_access_requests/lib/AppInfo/Application.php` implementing `IBootstrap`; it registers services now and gains notifier, activity provider, listeners and jobs in later phases
- [X] T013 Create `apps/files_access_requests/lib/Service/SettingsService.php` reading every key in `contracts/admin-config.md` through `IAppConfig` with the defaults from that table; it rejects `expiry_days` outside 1 to 90 (`contracts/admin-config.md` `expiry_days`, FR-042) and offers an `assertEnabled()` check used by every entry point (FR-041)
- [X] T014 Create the install repair step `apps/files_access_requests/lib/Repair/InitialSettings.php` and register it under `repair-steps` install in `apps/files_access_requests/appinfo/info.xml`. It sets `anonymous_requests_enabled` from sharing by email and `federated_requests_enabled` from sharing with other servers, once (`contracts/admin-config.md` Constraint column, FR-043)
- [X] T015 [P] Create `apps/files_access_requests/lib/Capabilities.php` implementing `ICapability`, exposing the `files_access_requests` block of `contracts/admin-config.md` Capabilities
- [X] T016 [P] Create `apps/files_access_requests/tests/Unit/Service/SettingsServiceTest.php`: defaults, `expiry_days` 0 and 91 rejected, `assertEnabled()` throws when `enabled` is off
- [X] T017 [P] Create `apps/files_access_requests/tests/Unit/Repair/InitialSettingsTest.php`: defaults follow sharing by email and federation, and an existing value is not overwritten on a second run
- [X] T018 [P] Create `apps/files_access_requests/tests/Unit/CapabilitiesTest.php` for the capability keys and values
- [ ] T019 Run `build/autoloaderchecker.sh` after the PHP files of this phase are added (AGENTS.md; plan.md Constitution Check)

**Checkpoint**: Foundation ready. Tables, entities, settings and capability exist. User story work can start.

---

## Phase 3: User Story 1 - Ask for access from a link to an item I can't see (Priority: P1)

**Goal**: A logged-in user who opens an `/f/` link to an item they cannot access sees a request card (FR-001 to FR-005, FR-007, FR-008, FR-012) and can submit a request.

**Independent Test**: As `carol`, open the `/f/` link of a file owned by `alice` and not shared with `carol`. The card shows the FR-002 fields, a level and message can be submitted, and the card then shows the pending state. Covers quickstart Scenarios 1 and 2.

### Tests for User Story 1

- [X] T020 [P] [US1] Create `apps/files_access_requests/tests/Unit/Service/ItemServiceTest.php`: each card state (`requestable`, `has_access`, `pending`, `external_storage`, `not_found`) per `contracts/ocs-api.md`; a missing or trashed item gives `not_found` (FR-005); a group folder or external storage item gives `external_storage` (FR-045); the response carries only the FR-002 fields
- [X] T021 [P] [US1] Create `apps/files_access_requests/tests/Unit/Service/RequestServiceTest.php` (create path): a message over 1,000 characters is refused (`data-model.md` `Access Request.message`); a level outside 1 to 3 is refused (`data-model.md` `Access Request.requested_level`); a requester already at or above the level is refused (FR-012); a second request replaces the pending one, which moves to `withdrawn` and loses its `pending_key` (FR-008, `data-model.md` `Access Request.pending_key`)
- [ ] T022 [P] [US1] Create `apps/files_access_requests/tests/Unit/Controller/OCSControllerCardTest.php`: `GET /items/{fileId}` returns 404 for an unknown or trashed item and no file data in the `has_access` state; `POST /requests` returns 409 `already_has_access`, 422 `level_not_allowed` and 404 `item_not_found` as in `contracts/ocs-api.md`
- [X] T023 [P] [US1] Create `apps/files_access_requests/tests/js/RequestCard.spec.ts` (Vitest): each state renders its message; submit sends `level` and `message`; the message field stops at `maxMessageLength`; after submit the card shows "Request sent" and the pending state

### Implementation for User Story 1

- [X] T024 [US1] Create `apps/files_access_requests/lib/Service/ItemService.php`: resolve the item for the caller, check visibility before any card data is read, detect group folder and external storage by mount point type, detect trashed items, and build the card data of FR-002 (folder path relative to the owner's files, size, last modified, thumbnail URL or type icon)
- [X] T025 [US1] Create `apps/files_access_requests/lib/Service/RequestService.php` with `create()` for a local requester: check `SettingsService::assertEnabled()`; validate `data-model.md` `Access Request.requested_level` and `Access Request.message`; set `pending_key` to `local:{uid}` (`data-model.md` Requester key); withdraw any previous pending row for the same key; set `expires_at` from the configured expiry (FR-009); refuse at-or-above access (FR-012). Store `owner_uid` as the item owner
- [X] T026 [US1] Publish the create event in `apps/files_access_requests/lib/Service/RequestService.php` through `OCP\Activity\IManager` and the admin audit logger, recording requester type and identifier, file ID and path, and level (FR-023, SC-009; research.md sections 4 and 5)
- [X] T027 [US1] Create `apps/files_access_requests/lib/Controller/OCSController.php` (`NoAdminRequired`) with `GET /items/{fileId}` and `POST /requests` (`contracts/ocs-api.md`); permission checks run in `ItemService` and `RequestService` before any read or write; add both routes to `apps/files_access_requests/appinfo/routes.php`
- [X] T028 [US1] Create `apps/files_access_requests/src/views/RequestCard.vue` with the states of `contracts/ocs-api.md` (`requestable`, `has_access`, `pending`, `external_storage`, `not_found`), a three-level picker (View, Edit, Edit & share), an optional message of `maxMessageLength`, and the texts "Request sent", "This item no longer exists" and "Ask the folder administrator"
- [X] T029 [US1] Create `apps/files_access_requests/src/main.ts` to register the card component and its API calls against `GET /items/{fileId}` and `POST /requests`
- [X] T030 [US1] Hook the card into the not-found branch of the Files view: mount `RequestCard` in the Files not-found view in `apps/files/src/`. In `apps/files/lib/Controller/ViewController.php`, confirm that the `showFile()` redirect to `files.view.indexViewFileid` gives the client the file ID (research.md section 2); change the controller only if the client cannot read the ID from the redirect

**Checkpoint**: User Story 1 works independently. A requester sees the card and can submit and see the pending state.

---

## Phase 4: User Story 2 - Decide on a request from anywhere (Priority: P1)

**Goal**: Deciders are notified by notification and email, and approve or decline from the notification, the Files sidebar, or an email link without signing in (FR-015 to FR-024, FR-029, FR-044).

**Independent Test**: As `carol`, request View from `alice`'s file. As `alice` (owner) and `bob` (share holder), receive the notification and email. Approve at Edit from the sidebar, and check that `bob`'s second decision is refused with "Already answered by alice". Covers quickstart Scenarios 3 and 4.

### Tests for User Story 2

- [X] T031 [P] [US2] Create `apps/files_access_requests/tests/Unit/Service/DeciderResolverTest.php`: owner and users or group members with Share permission are deciders; they are recomputed at decision time, so a holder who lost Share permission is dropped (FR-015, FR-020); the out-of-office last modifier is added (FR-016); with no last modifier only the owner and share holders are deciders (spec edge case)
- [X] T032 [P] [US2] Create `apps/files_access_requests/tests/Unit/Service/DecisionServiceTest.php`: approve at the requested level and at a lower level, with `approved_level` never above `requested_level` (FR-017); decline with an optional note; a non-decider is refused before any write (FR-020); a non-pending request is not changed (FR-024); the first decision sets `decided_by_uid` and a later one is refused with the first decider (FR-019); a deleted or trashed item gives 410 (spec edge case)
- [ ] T033 [P] [US2] Add token tests to `apps/files_access_requests/tests/Unit/Service/DecisionServiceTest.php`: a decision token is stored only as its SHA-256 (`data-model.md` `Decider.decision_token_hash`); a valid token of another decider on the same request is refused (FR-022, plan.md item 2)
- [ ] T034 [P] [US2] Create `apps/files_access_requests/tests/Integration/FirstDecisionWinsTest.php`: two concurrent decisions on one pending request, exactly one changes the state, the other is refused (FR-019, SC-005)
- [ ] T035 [P] [US2] Create `apps/files_access_requests/tests/Unit/Controller/OCSControllerDecisionTest.php`: `POST /requests/{requestId}/decision` returns 403 `not_a_decider` before any write, 409 `already_answered` with `decidedBy`, and 410 `item_gone`; `GET /files/{fileId}/requests` returns 403 for a non-decider
- [ ] T036 [P] [US2] Create `apps/files_access_requests/tests/Unit/Controller/PublicPageControllerDecisionTest.php`: an unknown or stale token shows the generic "This link is no longer valid" page with no request details; `GET /decide/{decisionToken}` changes nothing; `POST` without a valid CSRF token is refused; the decision is applied only by the POST (contracts/public-pages.md, plan.md item 3)
- [X] T037 [P] [US2] Create `apps/files_access_requests/tests/js/RequestsSection.spec.ts` (Vitest): lists pending requests with the three actions; the level picker defaults to the requested level (FR-018)

### Implementation for User Story 2

- [X] T038 [US2] Spike: confirm the source of the last modifier of a file (Activity `file_changed`, `files_versions`, or none) by reading the code, and record the result in `specs/001-access-requests/research.md` section 6 before the out-of-office branch is written (research.md section 6, R3)
- [X] T039 [US2] Create `apps/files_access_requests/lib/Service/DeciderResolver.php`: owner, users and group members with Share permission on the item (through `OCP\Share\IManager`), and the out-of-office last modifier when the spike in T038 found a source; the fallback of the spec edge case otherwise. Called at request creation and at decision time
- [X] T040 [US2] Create `apps/files_access_requests/lib/Service/DecisionService.php` with `decide()`: recompute deciders (FR-020), check the item through `ItemService`, apply the conditional state update (`data-model.md` State transitions, FR-019), approve at a level no higher than requested, or decline; create the share through `OCP\Share\IManager::createShare()` with `shareOwner` and `sharedBy` set to `owner_uid` (FR-025, FR-026); set `resulting_share_id`; create no share on decline (FR-029)
- [X] T041 [US2] In `apps/files_access_requests/lib/Service/RequestService.php`, issue one decision token per decider at creation, store only its SHA-256 in `Decider.decision_token_hash`, and keep `Decider.notified_at` (FR-021, FR-022; plan.md item 2)
- [X] T042 [US2] Publish each decision through `OCP\Activity\IManager` and the admin audit logger in `apps/files_access_requests/lib/Service/DecisionService.php`, with requester type and identifier, file ID and path, level, decider and resulting share ID (FR-023, SC-009)
- [X] T043 [US2] Create `apps/files_access_requests/lib/Notification/Notifier.php` implementing `INotifier` and `IDismissableNotifier`, with approve and decline actions; register it in `apps/files_access_requests/lib/AppInfo/Application.php` (FR-044)
- [X] T044 [US2] Create `apps/files_access_requests/lib/Mail/DeciderMail.php` (`IEMailTemplate` through `IMailer`) with the requester name, avatar, message and requested level, and one decision link per decider using that decider's token (User Story 2 scenario 1, FR-044)
- [X] T045 [US2] In `apps/files_access_requests/lib/Service/RequestService.php`, send the notification and the email to every decider after a request is created (contracts/public-pages.md Notifications table)
- [X] T046 [US2] Create `apps/files_access_requests/lib/Listener/DismissNotificationsListener.php` for share and user events that dismiss decider notifications once a request is decided; register it in `apps/files_access_requests/lib/AppInfo/Application.php` (FR-037, spec Assumptions)
- [X] T047 [US2] Create `apps/files_access_requests/lib/Activity/Provider.php` (`IProvider`) to render the request and decision events in the Activity stream (research.md section 4, R4)
- [X] T048 [US2] Add `GET /files/{fileId}/requests` and `POST /requests/{requestId}/decision` to `apps/files_access_requests/lib/Controller/OCSController.php` and to `apps/files_access_requests/appinfo/routes.php` (`contracts/ocs-api.md`); the decider check is in `DecisionService` before any write
- [X] T049 [US2] Create `apps/files_access_requests/lib/Controller/PublicPageController.php` with `GET /decide/{decisionToken}` (landing page, no state change) and `POST /decide/{decisionToken}` (applies the decision in the order of `contracts/public-pages.md`: token, pending, decider recomputed, item exists); add templates `apps/files_access_requests/templates/decide-landing.php` and `apps/files_access_requests/templates/decide-result.php`, including "Already answered by [name]"
- [X] T050 [US2] Create `apps/files_access_requests/src/sidebar/RequestsSection.vue`: lists pending requests, three actions (Approve (Edit), Approve as View only, Decline), and a level picker that approves at any level up to the requested one (FR-017, FR-018)
- [X] T051 [US2] Register `RequestsSection` in `apps/files_sharing/src/files-sidebar.ts`, following the pattern of `apps/comments/src/files-sidebar.ts`

**Checkpoint**: User Stories 1 and 2 work independently. The MVP is User Stories 1 and 2 (spec.md User Story 2 is required for the MVP).

---

## Phase 5: User Story 3 - Ask for more access to an item I can already see (Priority: P2)

**Goal**: A user with a View share asks for Edit from their own share entry. Approval raises that same share and creates no second share (FR-010).

**Independent Test**: Give `carol` View on a file. From her share entry, request Edit, approve as `alice`, and check that the same share now has Edit and no new share exists. Covers quickstart Scenario 5.

### Tests for User Story 3

- [ ] T052 [P] [US3] Create `apps/files_access_requests/tests/Unit/Service/DecisionServiceUpgradeTest.php`: approval on an existing View share calls `IManager::updateShare()` and never `createShare()` (FR-010); the resulting permissions equal the approved level (SC-003); a decline leaves the share unchanged (FR-029)
- [ ] T053 [US3] Add to `apps/files_access_requests/tests/Unit/Service/RequestServiceTest.php`: a request is accepted when the requester holds a View share, and refused when that share is already at or above the requested level (FR-012, contracts/ocs-api.md `existingShare`)
- [X] T054 [P] [US3] Create `apps/files_access_requests/tests/js/ShareUpgradeAction.spec.ts` (Vitest): "Request edit access" is shown on a View share and hidden on an Edit share

### Implementation for User Story 3

- [X] T055 [US3] Extend `apps/files_access_requests/lib/Service/ItemService.php` to return `existingShare` (permissions and level) and the `requestable` state for a View share (`contracts/ocs-api.md` GET `/items/{fileId}`)
- [X] T056 [US3] Extend `apps/files_access_requests/lib/Service/DecisionService.php` so that an approval with an existing share calls `IManager::updateShare()` on it and sets `resulting_share_id` to that share, and creates a share only when none exists (FR-010, FR-025; research.md section 3)
- [X] T057 [US3] Create `apps/files_access_requests/src/sidebar/ShareUpgradeAction.vue` for "Request edit access" on the requester's own View share, and register it in `apps/files_sharing/src/files-sidebar.ts`

**Checkpoint**: User Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - Request access without an account or from another Nextcloud server (Priority: P2)

**Goal**: An anonymous visitor or a user on another server submits a request from a public page. Approval creates an email share or a federated share. Federated name and avatar lookups work on private networks (FR-004, FR-011, FR-013, FR-014, FR-025, FR-028, FR-038 to FR-040).

**Independent Test**: As an anonymous visitor, submit a request with an email address. As a federated user, submit one with a Federated Cloud ID. Approve each and check that the matching share type reaches each requester. Covers quickstart Scenarios 4, 7 and 9.

### Tests for User Story 4

- [X] T058 [P] [US4] Create `apps/files_access_requests/tests/Unit/Service/FederatedIdentityServiceTest.php`: loopback, link-local (including 169.254.169.254), multicast and unspecified addresses are refused before any fetch; RFC 1918 and site-local addresses are fetched without changing `allow_local_remote_servers` (FR-039, plan.md R1); redirects are not followed; a timeout and an oversized avatar are handled; a failure gives the Cloud ID as the name (FR-040)
- [ ] T059 [P] [US4] Create `apps/files_access_requests/tests/Unit/Service/RequestServiceExternalTest.php`: an email is checked with `IEmailValidator` and a Cloud ID with `ICloudIdManager::isValidCloudId()` (`data-model.md` Validation rules); `pending_key` is `email:{lowercased}` or `cloudid:{lowercased}` (`data-model.md` `Access Request.pending_key`); `requester_type` and the matching identifier field are set (`data-model.md` `Access Request.requester_type`); a duplicate pending request replaces the earlier one (FR-008)
- [ ] T060 [P] [US4] Create `apps/files_access_requests/tests/Unit/Controller/PublicPageControllerRequestTest.php`: `POST /request/{fileId}` returns 429 from the 21st submission per client IP in an hour (FR-014); the GET page shows only the FR-002 fields and the owner name (FR-006); an item in a group folder shows "Ask the folder administrator" and no form (FR-045)
- [ ] T061 [P] [US4] Create `apps/files_access_requests/tests/Unit/Service/DecisionServiceExternalTest.php`: approval for an email requester calls `createShare()` with the email share type and sends the share link (FR-025, FR-028); approval for a Cloud ID requester creates a federated share (FR-025); a decline creates no share (FR-029)
- [X] T062 [P] [US4] Create `apps/files_access_requests/tests/js/RequestPage.spec.ts` (Vitest): one step with name, email or Cloud ID, level and message; the address to be submitted is shown before submit; switching between email and Cloud ID changes the field
- [X] T063 [P] [US4] Create `core/tests/Controller/LoginControllerRequestLinkTest.php`: the request link is passed only when the validated redirect is an `/f/{fileId}` item link (FR-004, research.md section 9)

### Implementation for User Story 4

- [X] T064 [US4] Spike: confirm which discovery endpoint the existing federated share flow uses for name and avatar (OCM discovery in `apps/cloud_federation_api` or `apps/federatedfilesharing/lib/OCM`), and record it in `specs/001-access-requests/research.md` section 7 (research.md section 7)
- [X] T065 [US4] Create `apps/files_access_requests/lib/Service/FederatedIdentityService.php`: name and avatar fetch through `IClientService` with the per-request `nextcloud.allow_local_address` option only for this fetch; a custom address check before the fetch that allows RFC 1918 and site-local and denies loopback, link-local, multicast and unspecified; no redirects; a timeout; an avatar size limit; the result stored with the request (FR-038, FR-039; plan.md R1)
- [X] T066 [US4] Extend `apps/files_access_requests/lib/Service/RequestService.php` with the email and Cloud ID requester branches: the validators of `data-model.md` Validation rules, the requester key of `data-model.md` `Access Request.pending_key`, the fetched name and avatar into `Access Request.requester_name` and `Access Request.requester_avatar` (FR-038, FR-040)
- [X] T067 [US4] Create `apps/files_access_requests/lib/Controller/PublicPageController.php` actions `GET /request/{fileId}`, `POST /request/{fileId}` with `#[AnonRateLimit(limit: 20, period: 3600)]` (FR-014), and `GET /request/{fileId}/sent`; add templates `apps/files_access_requests/templates/request.php` and `apps/files_access_requests/templates/request-sent.php`; add the routes to `apps/files_access_requests/appinfo/routes.php`
- [X] T068 [US4] Create `apps/files_access_requests/src/public/RequestPage.vue` (single-step form: name, email or Cloud ID, level, message, and the address shown before submit) and mount it from `apps/files_access_requests/src/main.ts` on the public page
- [X] T069 [US4] Create `apps/files_access_requests/lib/Mail/RequesterMail.php` for the confirmation email with the "See your request" link to `/status/{token}` (FR-035); the token is the one whose hash is stored in `data-model.md` `Access Request.token_hash`
- [X] T070 [US4] In `apps/files_access_requests/lib/Service/DecisionService.php`, handle approval for an email requester by creating an email share and sending the link to the requester, and for a Cloud ID requester by creating a federated share and sending the notice (FR-025, FR-028)
- [X] T071 [US4] In `core/Controller/LoginController.php`, pass the public request URL for the item to the login template when the validated `redirect_url` is an `/f/{fileId}` link (FR-004, research.md section 9)
- [X] T072 [US4] In `core/templates/login.php`, show "Don't have an account here? Request access" linking to the public request page when `LoginController` passes that URL (FR-004). Keep this change in its own commit, as plan.md recommends

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Automatic approval for known requesters (Priority: P3)

**Goal**: Folder deciders add rules (group or exact domain) that approve View requests at once. Rules apply to the folder subtree and can be listed and removed by any folder decider (FR-030 to FR-034).

**Independent Test**: On `/Projects`, add a rule for group `engineering`. A member of `engineering` requests View on a file inside `/Projects` and gets it at once. Removing the rule makes later requests pending. Covers quickstart Scenario 6.

### Tests for User Story 5

- [X] T073 [P] [US5] Create `apps/files_access_requests/tests/Unit/Service/RuleServiceTest.php`: a group rule matches only members at request time (spec edge case); a domain rule matches the exact domain case-insensitively and does not match subdomains or look-alike domains (spec Assumptions); a rule grants View only (FR-033); a removed rule no longer matches (FR-034); no matching when `rules_enabled` is off (`contracts/admin-config.md` `rules_enabled`)
- [ ] T074 [P] [US5] Create `apps/files_access_requests/tests/Unit/Controller/OCSControllerRulesTest.php`: `POST /files/{fileId}/rules` returns 403 for a non-decider, 409 `duplicate_rule` and 422 `invalid_value` for a wildcard or subdomain value (`contracts/ocs-api.md` Rules); `DELETE` returns 403 and 404 as specified
- [ ] T075 [P] [US5] Create `apps/files_access_requests/tests/Unit/Service/RequestServiceAutoApproveTest.php`: a matching View request is approved at once with a View share (FR-032, FR-033); no pending request and no decider notification are created; the Activity event names the rule creator (FR-032)
- [X] T076 [P] [US5] Create `apps/files_access_requests/tests/js/RulesSection.spec.ts` (Vitest): rules are listed; a group or domain rule can be added and removed from the Rules view

### Implementation for User Story 5

- [X] T077 [US5] Create `apps/files_access_requests/lib/Service/RuleService.php`: add a rule (decider only, FR-030), list rules, remove a rule (any decider, FR-034); `kind` and the lowercased exact domain of `data-model.md` `Request Rule.kind` and `Request Rule.value`; a unique-index violation gives 409; write each change to the admin audit log (SC-009)
- [X] T078 [US5] In `apps/files_access_requests/lib/Service/RequestService.php`, match a View request against the folder's rules (folder and its ancestors, FR-031), approve it at View through `IManager::createShare()`, set `state` to `approved`, and publish the Activity event "approved automatically (rule by [creator])" (FR-032, FR-033)
- [X] T079 [US5] Add `GET`, `POST` and `DELETE` of `/files/{fileId}/rules` and `/files/{fileId}/rules/{ruleId}` to `apps/files_access_requests/lib/Controller/OCSController.php` and `apps/files_access_requests/appinfo/routes.php` (`contracts/ocs-api.md` Rules)
- [X] T080 [US5] Add the Rules view to `apps/files_access_requests/src/sidebar/RequestsSection.vue`: list, add group or domain, and remove (FR-030, FR-034)
- [X] T081 [US5] In `apps/files_access_requests/lib/Controller/PublicPageController.php`, when an email request is auto-approved, show the new share link in the same tab and email the same link to the requester (User Story 5 scenario 3)

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Follow and withdraw a request (Priority: P2)

**Goal**: A requester checks the status of a request without an account, withdraws a pending request, and is told about declines and expiry. Expiry is an hourly job (FR-009, FR-035 to FR-037).

**Independent Test**: Submit a request without signing in, open "See your request" from the email, check the status, withdraw it, and confirm that the deciders' notifications are dismissed. Covers quickstart Scenario 8 and the withdrawal part of Scenario 1.

### Tests for User Story 6

- [ ] T082 [P] [US6] Create `apps/files_access_requests/tests/Unit/Service/RequestServiceWithdrawTest.php`: only the requester may withdraw; a non-pending request gives 409 `not_pending` and is unchanged (FR-024); withdrawal dismisses the deciders' notifications (FR-037); no share is changed (FR-029)
- [X] T083 [P] [US6] Create `apps/files_access_requests/tests/Unit/BackgroundJob/ExpireRequestsJobTest.php`: a pending request past its `expires_at` becomes `expired`, the requester is notified and deciders' notifications are dismissed (FR-009, FR-037); decided requests are untouched; the stored `expires_at` is used, not the current setting (plan.md item 9)
- [ ] T084 [P] [US6] Create `apps/files_access_requests/tests/Unit/Controller/PublicPageControllerStatusTest.php`: `GET /status/{token}` shows only the FR-036 fields; an unknown token shows a generic page; `POST /status/{token}/withdraw` on a decided request changes nothing (FR-024, contracts/public-pages.md)
- [X] T085 [US6] Add to `apps/files_access_requests/tests/js/RequestCard.spec.ts`: the Withdraw action is shown only in the pending state and sends the withdraw request (FR-037)

### Implementation for User Story 6

- [X] T086 [US6] Add `withdraw()` to `apps/files_access_requests/lib/Service/RequestService.php`: requester only, conditional update from `pending` to `withdrawn`, dismiss the deciders' notifications (FR-037, `data-model.md` State transitions)
- [X] T087 [US6] Add `DELETE /requests/{requestId}` to `apps/files_access_requests/lib/Controller/OCSController.php` and `apps/files_access_requests/appinfo/routes.php` (`contracts/ocs-api.md`)
- [X] T088 [US6] Add `GET /status/{token}` and `POST /status/{token}/withdraw` to `apps/files_access_requests/lib/Controller/PublicPageController.php`, with template `apps/files_access_requests/templates/status.php`, showing the state, requested level, notified deciders by display name and the requester name, avatar and message (FR-036)
- [X] T089 [US6] Create `apps/files_access_requests/lib/BackgroundJob/ExpireRequestsJob.php` as an hourly `TimedJob` that expires pending requests past `Access Request.expires_at` (`data-model.md`), notifies the requester, dismisses deciders' notifications and writes the audit entry (FR-009, SC-009); register it in `apps/files_access_requests/lib/AppInfo/Application.php`
- [X] T090 [US6] Create the declined and expired notifications for the requester in `apps/files_access_requests/lib/Notification/Notifier.php` and `apps/files_access_requests/lib/Mail/RequesterMail.php` (contracts/public-pages.md Notifications table, FR-009)
- [X] T091 [US6] Add the withdraw action to the pending state of `apps/files_access_requests/src/views/RequestCard.vue` (FR-037)

**Checkpoint**: All six user stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Administration UI, enforcement checks, validation on a live instance, and release gates

- [ ] T092 [P] Create `apps/files_access_requests/lib/Controller/SettingsController.php` (GET and PUT of the keys in `contracts/admin-config.md`; invalid values give 422 and are not saved; key changes go to the admin audit log, SC-009) and `apps/files_access_requests/tests/Unit/Controller/SettingsControllerTest.php`
- [X] T093 [P] Create `apps/files_access_requests/lib/Settings/Admin.php` and `apps/files_access_requests/src/admin/AdminSettings.vue` for the master switch, the two requester options, the rules switch and expiry from 1 to 90 days (FR-041, FR-042)
- [X] T094 Enforce `SettingsService::assertEnabled()` and the per-flow switches (anonymous, federated, rules) in every entry point: `OCSController`, `PublicPageController` and the Activity and notification paths (FR-041)
- [ ] T095 Run `build/autoloaderchecker.sh` after all new PHP files are added (AGENTS.md)
- [ ] T096 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_access_requests` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_access_requests`, and the Vitest suite for the app, and fix every failure
- [X] T097 Check that every new file under `apps/files_access_requests/` and the new `core` test file has the AGPL-3.0-or-later SPDX header (AGENTS.md, License headers)
- [ ] T098 Validate on a live Nextcloud instance: quickstart Scenarios 1 to 10 in `specs/001-access-requests/quickstart.md`, with `activity` enabled for the Activity checks (plan.md R4). Record the results for the contributor's PR; do not change repository files for this
- [ ] T099 Release gate, human task: security team review of FR-006 disclosure (plan.md R2) and FR-039 federated lookups (`apps/files_access_requests/lib/Service/FederatedIdentityService.php`, plan.md R1). Release and the federated flow stay blocked until this review is done
- [ ] T100 Confirm the wiring scope in `specs/001-access-requests/research.md` section 10: Files view, sidebar and public page are wired; Smart Picker and reference widgets are out of scope for 36. Record the reviewer confirmation in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 8)**: Depend on Foundational. US1 and US2 are the MVP. US3 needs US1 (card and request create) and US2 (decision). US4 needs US2 (decision and mail). US5 needs US1 (create path). US6 needs US2 (notifications to dismiss) and US4 (confirmation email, status token)
- **Polish (Phase 9)**: Depends on the user stories selected for the release

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on other stories
- **User Story 2 (P1)**: Starts after Foundational and uses the request create path of US1 (T025). Can be built in parallel with US1 once T025 is in place
- **User Story 3 (P2)**: Uses `ItemService` and `DecisionService` from US1 and US2
- **User Story 4 (P2)**: Uses the decision path of US2 for email and federated approvals
- **User Story 5 (P3)**: Uses the create path of US1. Independent of US3, US4 and US6
- **User Story 6 (P2)**: Uses the notifications of US2 and the confirmation email of US4

### Within Each User Story

- Tests are written first and fail without the implementation
- Entities and services before controllers
- Controllers and routes before frontend components
- Story complete before the next priority

### Parallel Opportunities

- Setup: T002 to T005 in parallel
- Foundational: T007 to T011 and T015 to T018 in parallel (different files)
- Each story: its test tasks marked [P] in parallel
- Across stories: after Foundational and T025, US1 and US2 can be built by different people
- Polish: T092 and T093 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T020 ItemServiceTest in apps/files_access_requests/tests/Unit/Service/ItemServiceTest.php"
Task: "T021 RequestServiceTest in apps/files_access_requests/tests/Unit/Service/RequestServiceTest.php"
Task: "T022 OCSControllerCardTest in apps/files_access_requests/tests/Unit/Controller/OCSControllerCardTest.php"
Task: "T023 RequestCard.spec.ts in apps/files_access_requests/tests/js/RequestCard.spec.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 (request card and create)
4. Complete Phase 4: User Story 2 (decisions)
5. **STOP and VALIDATE**: quickstart Scenarios 1 to 3 on a live instance

### Incremental Delivery

Follow the five PR split of plan.md: (1) core data and services (Phases 1, 2, and the service parts of 3 and 4); (2) logged-in API and sidebar (US1 to US3 UI and OCS); (3) anonymous and federated requesters (US4), blocked until T099; (4) rules and expiry (US5, US6 expiry, T092 and T093); (5) login link and not-found hook (T030, T071, T072), kept separate for review.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to its user story for traceability
- Verify tests fail before implementing
- Commit per task or per logical group, with `Assisted-by` and without `Signed-off-by` (AGENTS.md)

## Autonomous decisions (recorded for review)

No one was available to answer questions. These choices were made from the spec and plan and are open for review:

1. **Tests included**: the template makes tests optional, but AGENTS.md requires them for every logic change, so each story has test tasks.
2. **MVP is User Stories 1 and 2**: spec.md says the decision flow of User Story 2 is required for the MVP.
3. **Admin settings in Polish**: admin settings (FR-041 to FR-043) are not tied to one user story. The enforcement needed by every story (`SettingsService`, install defaults, capability) is in Foundational.
4. **Activity and audit before the Activity app is verified**: the publishing code is written now. Rendering is checked live (T098, R4).
5. **Dismiss-on-share-event listener** (T046) is kept in US2 because it is needed for the first decision to clear notifications.
6. **Items 2, 3, 4 and 7 of `plan.md` Autonomous decisions** (decision tokens, two-step email decision, per-IP limit, last-modifier fallback) are built as the plan describes. They change spec wording and need spec-owner confirmation (plan.md R5).

## Implementation notes (recorded during /speckit-implement)

Decisions made without a reviewer. Each one changes or narrows a task as written:

7. **No per-app `package.json` or Vite/Vitest config (T003, T004)**: the monorepo root `vite.config.ts` and `vitest.config.ts` build and test the app. The module `files_access_requests` is added there. No new packages.
8. **Pending key includes the file ID (T025)**: `pending_key` is `{fileId}|local:{uid}` (or `email:`/`cloudid:`), so one requester can have one pending request per item rather than one across all items.
9. **Card states (T020, T024)**: `has_access` is shown only at Edit & share. A View-only share gives `requestable` with `existingShare`, and the request is raised from that share entry.
10. **Public confirmation page (T067)**: the confirmation page is served without the status token in the URL. The status link arrives by email.
11. **Notification actions (T043)**: the notification opens the file. Approve and decline happen in the sidebar or from the email link.
12. **Mount types (T024)**: `external`, `external-session` and `group` mounts are treated as external storage (FR-045).
13. **Install-time defaults (T014)**: the repair step reads the sharing settings only when the key is absent, so reinstalling never overwrites an admin choice.
14. **Core test location (T063)**: the core test lives in `tests/Core/Controller/LoginControllerTest.php`, the repository's existing location. There is no `core/tests/` directory.
15. **Dismissal listener (T046)**: `DismissNotificationsListener` handles `UserDeletedEvent` only, withdrawing a deleted user's pending requests. Decision dismissal for FR-037 runs directly in `DecisionService`. The share-event dismissal from the task text is not implemented.
16. **Rules view (T080)**: the Rules view is its own component, `src/sidebar/RulesSection.vue`, registered next to `RequestsSection` in `apps/files_sharing/src/files-sidebar.ts`, not part of `RequestsSection.vue`.
17. **Audit (T026, T042)**: the admin audit logger is resolved only when `admin_audit` is enabled, and it is referenced by class name so the app does not depend on that app.
18. **`.gitignore`**: the allowlist entry `!/apps/files_access_requests` is required so the app is tracked. Keep it in the PR.
19. **FR-038 not met**: no existing remote name or avatar endpoint was found (research.md section 7). Name falls back to the Cloud ID, and the avatar comes from `{remote}/index.php/avatar/{user}/128`.
20. **FR-016 not implemented**: the out-of-office last modifier has no reliable source (research.md section 6). Deciders are the owner plus users with Share permission.

### Verification

- PHPUnit: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_access_requests` passes, 71 tests and 172 assertions. Run in a copy of the tree with the app enabled. The app's composer classmap was regenerated (`composer dump-autoload --optimize`) because the first generation had no classes.
- `Core/Controller/LoginControllerTest.php` passes, 24 tests.
- Vitest: 6 spec files, 25 tests passing.
- `php -l` passes on every new and changed PHP file.
- Not run: the pgsql suite, `build/autoloaderchecker.sh` end to end (it needs network to self-update Composer), `vite build` and `vue-tsc`, and any live instance.

### Open items

Left unchecked because they are not finished:

- **Test files not written (T022, T033, T034, T035, T036, T052, T053, T059, T060, T061, T074, T075, T082, T084, T092)**: the behaviour is covered only partly by other tests. Examples: `OCSControllerCardTest`, `FirstDecisionWinsTest` (integration, concurrency), `PublicPageControllerDecisionTest`, `DecisionServiceUpgradeTest`, `RequestServiceExternalTest`, `PublicPageControllerRequestTest`, `DecisionServiceExternalTest`, `OCSControllerRulesTest`, `RequestServiceAutoApproveTest`, `RequestServiceWithdrawTest`, `PublicPageControllerStatusTest`, `SettingsControllerTest`.
- **T019, T095**: run `build/autoloaderchecker.sh` in a network-enabled environment. The per-app `composer/` directory is regenerated and committed-ready.
- **T096**: the pgsql run has not been done.
- **T098**: live validation of quickstart Scenarios 1 to 10. Not performed. Contributor work.
- **T099**: security review of FR-006 and FR-039. Human release gate.
- **T100**: wiring-scope confirmation by a reviewer. Human.
