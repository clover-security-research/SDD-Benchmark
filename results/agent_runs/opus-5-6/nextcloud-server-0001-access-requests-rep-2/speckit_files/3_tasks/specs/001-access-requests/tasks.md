---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/pages-and-messages.md, quickstart.md

**Tests**: Included. The spec does not ask for them, but `AGENTS.md` requires tests for every logic change, and the plan names the risks they must cover. Write each test task first and see it fail before implementing.

**Organization**: Grouped by user story. The plan's delivery slices (one PR each) are mapped under [Delivery slices](#delivery-slices).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with other tasks that are ready (different files, no dependency on an unfinished task)
- **[Story]**: user story the task belongs to
- `R1`–`R19` and `F1`–`F4` refer to research.md, `FR-`/`SC-`/`D` numbers to spec.md, "OCS contract" to contracts/ocs-api.md, "pages contract" to contracts/pages-and-messages.md
- `data-model.md` → `table.column` cites the canonical constraint. Follow it there; it is not repeated here

## Path Conventions

- Backend: `apps/files_sharing/lib/`, tests mirrored in `apps/files_sharing/tests/`. Request logic lives in the `OCA\Files_Sharing\AccessRequest` namespace
- Frontend: `apps/files_sharing/src/`, Vitest specs next to the source file
- End-to-end: `tests/playwright/e2e/files_sharing/`. Specs that change instance settings must be named `admin-settings-*.spec.ts`, because `playwright.config.ts` runs those serially
- Every new file gets an SPDX header (AGPL-3.0-or-later). Every phase that adds PHP files ends with `build/autoloaderchecker.sh`

---

## Phase 1: Setup

**Purpose**: Known-good starting point

- [ ] T001 Run the baseline suites and note any existing failures: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests`, `npm ci && npm run test`
- [ ] T002 Prepare the development instance described under Prerequisites in `specs/001-access-requests/quickstart.md` (PHP-FPM, mail catcher, apps, accounts, `Project/` folder)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, settings, permission logic and the submit/process/decide engine used by every story (slices 1 and 2)

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Download-ban service (slice 1, its own PR)

- [ ] T003 [P] Add tests in `apps/files_sharing/tests/Service/InheritedShareAttributesTest.php` for owner, download ban, hidden download, several mounts of one node and federated storage, each for an explicitly passed user ID. Move the `checkInheritedAttributes` cases from `apps/files_sharing/tests/Controller/ShareAPIControllerTest.php` (they call the private method) here
- [ ] T004 Move `ShareAPIController::checkInheritedAttributes()` unchanged in behaviour to `apps/files_sharing/lib/Service/InheritedShareAttributes.php`, taking the share and a user ID (R7). In `apps/files_sharing/lib/Controller/ShareAPIController.php` call it at both existing places with `$share->getSharedBy()`, which is what the method uses today, and keep the early return for an empty sharer

### Storage and settings

- [ ] T005 [P] Write mapper tests (database group) in `apps/files_sharing/tests/Db/AccessRequestMapperTest.php`, `AccessRequestTokenMapperTest.php`, `AccessRequestRuleMapperTest.php` and `AccessRequestStatMapperTest.php`: conditional state updates change exactly one row once, a duplicate `active_key` is rejected while several nulls are allowed, token lookup always includes the kind, counters add up
- [ ] T006 Create all four tables with the columns, nullability, lengths, keys and indexes of data-model.md in `apps/files_sharing/lib/Migration/Version36000Date20261224120000.php`, and raise the app version in `apps/files_sharing/appinfo/info.xml` so that it runs. Constraints:
  - data-model.md → `files_sharing_requests.id`, `files_sharing_requests.reference`, `files_sharing_requests.file_id`, `files_sharing_requests.requester_type`, `files_sharing_requests.requester_id`, `files_sharing_requests.display_name`, `files_sharing_requests.remote_name`, `files_sharing_requests.avatar`, `files_sharing_requests.level`, `files_sharing_requests.message`, `files_sharing_requests.stage`, `files_sharing_requests.state`, `files_sharing_requests.closed_reason`, `files_sharing_requests.active_key`, `files_sharing_requests.created_at`, `files_sharing_requests.expires_at`, `files_sharing_requests.processing_since`, `files_sharing_requests.deciding_since`, `files_sharing_requests.closed_at`, `files_sharing_requests.decided_by`, `files_sharing_requests.decision_method`, `files_sharing_requests.rule_id`, `files_sharing_requests.granted_level`, `files_sharing_requests.share_id`, `files_sharing_requests.decline_note`, `files_sharing_requests.confirmation_sent_at`
  - data-model.md → `files_sharing_req_tokens.id`, `files_sharing_req_tokens.request_id`, `files_sharing_req_tokens.kind`, `files_sharing_req_tokens.user_id`, `files_sharing_req_tokens.token_hash`, `files_sharing_req_tokens.created_at`
  - data-model.md → `files_sharing_req_rules.id`, `files_sharing_req_rules.folder_id`, `files_sharing_req_rules.created_by`, `files_sharing_req_rules.kind`, `files_sharing_req_rules.value`, `files_sharing_req_rules.created_at`
  - data-model.md → `files_sharing_req_stats.day`, `files_sharing_req_stats.metric`, `files_sharing_req_stats.count`
- [ ] T007 [P] Create `AccessRequest` (constants for the enumerated values of data-model.md → `files_sharing_requests.requester_type`, `files_sharing_requests.stage`, `files_sharing_requests.state`, `files_sharing_requests.decision_method`) and `AccessRequestMapper` in `apps/files_sharing/lib/Db/`. All state and stage changes, and the claims on data-model.md → `files_sharing_requests.processing_since` and `files_sharing_requests.deciding_since`, are single conditional `UPDATE`s that report whether a row changed (R9). Closing clears data-model.md → `files_sharing_requests.active_key` in the same statement (depends on T006)
- [ ] T008 [P] Create `AccessRequestToken` and `AccessRequestTokenMapper` in `apps/files_sharing/lib/Db/`, honouring data-model.md → `files_sharing_req_tokens.kind` and `files_sharing_req_tokens.user_id` (depends on T006)
- [ ] T009 [P] Create `AccessRequestRule` and `AccessRequestRuleMapper` in `apps/files_sharing/lib/Db/`, with constants for data-model.md → `files_sharing_req_rules.kind` (depends on T006)
- [ ] T010 [P] Create `AccessRequestStatMapper` in `apps/files_sharing/lib/Db/` with an increment that is safe under concurrent inserts on the composite key data-model.md → `files_sharing_req_stats.day` + `files_sharing_req_stats.metric` (depends on T006)
- [ ] T011 [P] Test `apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php`: master switch, each underlying sharing setting that disables a requester type, expiry limits, defaults
- [ ] T012 Add the six keys of data-model.md → Settings to `apps/files_sharing/lib/Config/ConfigLexicon.php` and create the only reader, `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php`, applying the "Effective when" column. Honour data-model.md → Settings `access_requests_email_enabled`, `access_requests_federated_enabled`, `access_requests_rules_enabled`, `access_requests_expire_days`, `access_requests_lookup_exemptions`. Temporary deviation required by the plan: `access_requests_enabled` defaults to **false** until T125

### Text, tokens and records

- [ ] T013 [P] Test `apps/files_sharing/tests/AccessRequest/AccessLevelTest.php` (level ↔ permissions for files and folders), `PlainTextTest.php` (control and bidirectional characters, line breaks in names, URL-like text) and `TokenServiceTest.php` (only hashes stored, wrong kind not found, requester token never resolves as a decision token)
- [ ] T014 [P] Create `apps/files_sharing/lib/AccessRequest/AccessLevel.php` mapping data-model.md → `files_sharing_requests.level` to permissions for files and folders (FR-007, R6) and to the API names `view`, `edit`, `edit_share`
- [ ] T015 [P] Create `apps/files_sharing/lib/AccessRequest/PlainText.php`: clean names and messages on input, break up URL-like text for emails (R18)
- [ ] T016 Create `apps/files_sharing/lib/AccessRequest/TokenService.php`: issue and look up `status` and `decision` tokens; store only the hash in data-model.md → `files_sharing_req_tokens.token_hash` (R10) (depends on T008)
- [ ] T017 [P] Test `apps/files_sharing/tests/AccessRequest/RequestRecorderTest.php`: one audit event per event type, with every parameter listed under "Audit log" in the pages contract and no token
- [ ] T018 Create `apps/files_sharing/lib/AccessRequest/RequestRecorder.php`, dispatching `CriticalActionPerformedEvent` with the operation names of the pages contract. Requests that never reached deciders or a rule are not recorded (depends on T007)

### Who may decide and what they may grant

- [ ] T019 [P] Test against the real share manager in `apps/files_sharing/tests/AccessRequest/ItemResolverTest.php` (home file, trashed, version, missing, home root, external storage) and `DeciderResolverTest.php` (owner; individual, group and parent-folder reshare; no Share bit; disabled account; sharing disabled for the user; resharing off; requester excluded; last editor without Share permission excluded)
- [ ] T020 [P] Create `apps/files_sharing/lib/AccessRequest/ItemResolver.php` (R4)
- [ ] T021 Create `apps/files_sharing/lib/AccessRequest/DeciderResolver.php` with "list deciders" and "is this user a decider now" (R5), and report whether the owner is away through `IAvailabilityCoordinator` (FR-015) (depends on T020)
- [ ] T022 [P] Test `apps/files_sharing/tests/AccessRequest/GrantCalculatorTest.php` as a matrix of decider permissions × requested level × file or folder × share type, including email shares on folders with public upload off, and a decider with a download ban on a federated request
- [ ] T023 Create `apps/files_sharing/lib/AccessRequest/GrantCalculator.php`: grantable levels, highest grantable level and hint text (R6, R7). Listing and previewing must not dispatch `RestrictInteractionEvent` (depends on T014)

### Submit, process, decide

- [ ] T024 [P] Test user shares against the real share manager in `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php`: created with the owner as sharer; existing individual share raised, never lowered or duplicated; expiry and attributes kept; group share never returned or modified; decider's download ban carried over; instance expiry enforced
- [ ] T025 Create `apps/files_sharing/lib/AccessRequest/ShareGrantService.php` for local requesters: look up the requester's own share first, raise or create, verify the returned share (R8), and apply T004 for the decider (depends on T004, T014)
- [ ] T026 [P] Test `apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php`: second decision, withdrawal or expiry after a claim loses; failed share creation returns the request to pending with a reason; ex-decider and requester refused; level above grantable refused; decider blocked by `RestrictInteractionEvent` refused; item gone creates no share; item with a new owner uses that owner; feature switched off refuses
- [ ] T027 Create `apps/files_sharing/lib/AccessRequest/DecisionService.php` implementing steps 1–7 of "Behaviour of the key steps" in plan.md for all three values of data-model.md → `files_sharing_requests.decision_method`, plus decline (with data-model.md → `files_sharing_requests.decline_note`) and withdraw. Set data-model.md → `files_sharing_requests.decided_by`, `files_sharing_requests.granted_level`, `files_sharing_requests.share_id`, `files_sharing_requests.closed_at` and `files_sharing_requests.closed_reason` on closing. Mail and remote calls stay outside database transactions (R9) (depends on T012, T007, T021, T023, T025, T018)
- [ ] T028 [P] Test `apps/files_sharing/tests/AccessRequest/SubmissionServiceTest.php` and `RequestProcessorTest.php`: identical result and, using `getStats()` of `OC\DB\Connection`, identical query count on submit for existing, missing, trashed and external-storage IDs; replacing a local pending request; 24-hour cooldown; suppressed, undeliverable and open outcomes; two processors on one row run it once
- [ ] T029 Create `apps/files_sharing/lib/AccessRequest/SubmissionService.php` for signed-in requesters: validate, replace the pending request, enforce the cooldown, store the row, issue the status token, enqueue the job (R2). Honour data-model.md → `files_sharing_requests.message`, `files_sharing_requests.requester_id`, `files_sharing_requests.reference` and `files_sharing_requests.expires_at`, and the Validation section there (depends on T012, T007, T016, T015, T014)
- [ ] T030 Create `apps/files_sharing/lib/AccessRequest/RequestProcessor.php` following the numbered steps under Stage in data-model.md. Leave confirmation and lookup (step 1) and rules (step 5) to T067, T092 and T102 (depends on T007, T020, T021, T018)
- [ ] T031 Create `apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestJob.php` (`QueuedJob`, argument is the request ID only, never a token) and `apps/files_sharing/lib/AccessRequest/DeferredRunner.php`, which finishes the response with `fastcgi_finish_request` when available and then processes the row (R3) (depends on T030)
- [ ] T032 Run `build/autoloaderchecker.sh`, `composer run psalm` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests`, then the same tests with `pgsql`

**Checkpoint**: Requests can be stored, processed and decided through the services. No user-visible change yet

---

## Phase 3: User Story 1 - Ask for access from a dead-end link (Priority: P1) 🎯 MVP

**Goal**: A local user requests access from a dead-end link and a decider answers inside Nextcloud

**Independent Test**: With two local accounts, open a link to an unshared item as one, request View, approve as the other from the notification or sidebar, and confirm the first can open the item

### Tests for User Story 1 ⚠️

- [ ] T033 [P] [US1] Test `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`: every status code of the signed-in requester and decider sections of the OCS contract; non-deciders get the same `404` as for an unknown ID; name or identifier in the body refused; everything `404` when switched off
- [ ] T034 [P] [US1] Test `apps/files_sharing/tests/Notification/NotifierAccessRequestTest.php`: actions per level and grantable level, owner-away text, `AlreadyProcessedException` for closed requests and ex-deciders, "no longer exists" for deleted items, unchanged handling of share notifications
- [ ] T035 [P] [US1] Write Vitest specs `apps/files_sharing/src/components/AccessRequest/RequestCard.spec.ts` (send, pending, withdraw, cooldown, error) and `DeciderRequestList.spec.ts` (picker default and upper limit, decline note, already answered)
- [ ] T036 [P] [US1] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-local.spec.ts` with a page object `tests/playwright/support/sections/AccessRequestPage.ts`: request, approve in the sidebar, open the item; same card for a missing ID; own trashed file still opens the trash view; old toast when switched off

### Implementation for User Story 1

- [ ] T037 [US1] Add the request types to `apps/files_sharing/lib/ResponseDefinitions.php` and the available requester types to `apps/files_sharing/lib/Capabilities.php` (extend `apps/files_sharing/tests/CapabilitiesTest.php`)
- [ ] T038 [US1] Create `apps/files_sharing/lib/Controller/AccessRequestController.php` and its routes in `apps/files_sharing/appinfo/routes.php`: `GET /own/{fileId}`, `POST /`, `DELETE /own/{id}`, `GET /item/{fileId}`, `POST /{id}/decision`, with `#[UserRateLimit(20, 3600)]` on submission. Check that the caller is a decider before reading anything else (depends on T037)
- [ ] T039 [US1] Create `apps/files_sharing/lib/AccessRequest/RequestNotifier.php` (notify deciders, tell local requesters the outcome, `markProcessed()` on closing) and handle object type `access_request` in `apps/files_sharing/lib/Notification/Notifier.php` before the share lookup, with the subjects and actions of the pages contract
- [ ] T040 [US1] Call the notifier from `apps/files_sharing/lib/AccessRequest/RequestProcessor.php` (request opened) and `apps/files_sharing/lib/AccessRequest/DecisionService.php` (every way of closing, including replacement) (depends on T039)
- [ ] T041 [P] [US1] Create the API client `apps/files_sharing/src/services/AccessRequestService.ts`
- [ ] T042 [US1] Create `RequestForm.vue` (level, message, shared with the public page) and `RequestCard.vue` in `apps/files_sharing/src/components/AccessRequest/`, with the fixed text of FR-006 and pending, withdraw and cooldown states. Offer no item details (FR-004) (depends on T041)
- [ ] T043 [US1] Register the hidden view `access-request` with a custom `emptyView` in `apps/files_sharing/src/files_views/accessRequest.ts`, called from `apps/files_sharing/src/init.ts` only when the initial state set in `apps/files_sharing/lib/Listener/LoadAdditionalListener.php` says requests are on (extend `apps/files_sharing/tests/Listener/LoadAdditionalListenerTest.php`) (depends on T042)
- [ ] T044 [US1] In `apps/files/src/views/FilesList.vue`, where "The file could not be found" is shown, navigate to the `access-request` view with the file ID if that view is registered; otherwise keep the toast (R15)
- [ ] T045 [P] [US1] In `apps/files/src/views/ReferenceFileWidget.vue`, link the "File cannot be accessed" state to `/f/{id}` for signed-in users when requests are on; leave public contexts unchanged. Extend `apps/files/src/views/ReferenceFileWidget.spec.ts`
- [ ] T046 [US1] Create `DeciderRequestList.vue` and `DeciderRequestEntry.vue` in `apps/files_sharing/src/components/AccessRequest/` and show the **Requests** section in both sidebar modes of `apps/files_sharing/src/views/SharingTab.vue` (extend `SharingTab.spec.ts`). Mark external names as unverified and always show the identifier (FR-017) (depends on T041)
- [ ] T047 [US1] Show "Ask the folder administrator" in `apps/files_sharing/src/views/SharingTab.vue` for visible items in group folders or external storage without sufficient access (depends on T046)
- [ ] T048 [US1] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenarios 1 and 3 (steps 1–2)

**Checkpoint**: The core loop works for local users inside Nextcloud

---

## Phase 4: User Story 2 - Decide from the email, on a phone (Priority: P1)

**Goal**: A decider answers from an email with one confirming tap, without signing in

**Independent Test**: Create a request, open the decider email on a device with no session, choose an answer, confirm, and check the outcome and its attribution

### Tests for User Story 2 ⚠️

- [ ] T049 [P] [US2] Test `apps/files_sharing/tests/AccessRequest/RequestMailerTest.php`: one email per decider in their language with their own token; none without an address; all content listed for the decision email in the pages contract; hostile names and messages inert; highest grantable level named
- [ ] T050 [P] [US2] Test `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php` for preview and decision: status token, unknown token and ex-decider all get the same `404` and are throttled; decider comes from the token even with another session or a name in the body; altered level limited; preview changes nothing; closed request returns only state and `answeredBy`
- [ ] T051 [P] [US2] Test `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`: same response for valid and invalid tokens, no token lookup, no event, headers of the pages contract
- [ ] T052 [P] [US2] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-email-decision.spec.ts`: confirm signed out at 320 px width and by keyboard only; opening every link changes nothing; second decider sees "Already answered by"

### Implementation for User Story 2

- [ ] T053 [US2] Create `apps/files_sharing/lib/AccessRequest/RequestMailer.php` with the decision email: `addBodyButtons()`, inline avatar, unverified mark, reference, forwarding warning, owner-away note (FR-016, R18, R19). Issue the decision token when the email is built, because only its hash is stored
- [ ] T054 [US2] Send decision emails when a request opens, in `apps/files_sharing/lib/AccessRequest/RequestProcessor.php`. A mail failure is logged without the token and must not stop the other deciders' emails (depends on T053)
- [ ] T055 [US2] Create `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` with `POST /public/decision/preview` and `POST /public/decision`, tokens only in the body, `#[BruteForceProtection]`, and routes in `apps/files_sharing/appinfo/routes.php`. If the item is gone, a valid decision token gets `422` with "no longer exists" on both endpoints
- [ ] T056 [US2] Create `apps/files_sharing/lib/Controller/AccessRequestPageController.php` with the decision page as a static shell (R11), its template `apps/files_sharing/templates/access-request-public.php`, and its route in `apps/files_sharing/appinfo/routes.php`
- [ ] T057 [US2] Create the entry point `apps/files_sharing/src/access-request-public.ts`, register it as `access-request-public` in `vite.config.ts`, and add the public calls to `apps/files_sharing/src/services/AccessRequestService.ts`
- [ ] T058 [US2] Create `apps/files_sharing/src/views/AccessRequestDecision.vue` and its Vitest spec: what will happen, one confirming button, preselected `answer`, notice when a new individual share will be created, already-answered and refused states, results in a live region (depends on T057)
- [ ] T059 [US2] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 2

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Ask without an account (Priority: P2)

**Goal**: A visitor without an account requests access by email address and receives an email share

**Independent Test**: In a signed-out browser, open an internal link, submit a request with an email address, approve it as the owner, and open the item from the email received at that address

### Tests for User Story 3 ⚠️

- [ ] T060 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/SubmissionServiceTest.php` and `RequestProcessorTest.php`: name and address validation, Edit & share refused, address lower-cased, duplicate and cooldown look normal and leave the pending request untouched, sixth confirmation in a day not sent, confirmation sent before the item is resolved
- [ ] T061 [P] [US3] Extend `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`: `POST /public` returns `201` with a null `statusUrl` for every item kind, `400` with `use_login` for signed-in callers, `429` above the limit, only malformed submissions throttled; `POST /public/status` returns nothing about item, share or deciders and does not accept a decision token
- [ ] T062 [P] [US3] Extend `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php` for email shares: enforced password generated even when a group exemption applies to the session user, existing share raised and link re-sent, folder Edit without public upload refused
- [ ] T063 [P] [US3] Test `apps/files_sharing/tests/Listener/LoginAccessRequestListenerTest.php`: link only for `/f/{id}` and `/apps/files/files/{id}` on this server, not for other or foreign targets, not when external types are off; URL built from the number only
- [ ] T064 [P] [US3] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-public.spec.ts`: login link, form at 320 px, "Request sent", no item details, status page

### Implementation for User Story 3

- [ ] T065 [US3] Add email requesters to `apps/files_sharing/lib/AccessRequest/SubmissionService.php`, honouring data-model.md → `files_sharing_requests.display_name`, `files_sharing_requests.requester_id`, `files_sharing_requests.level` and the Validation section there. Never look at the item, existing requests or cooldown here (R2)
- [ ] T066 [US3] Add confirmation, declined and expired emails for email requesters, and the confirmation for local users with an address, to `apps/files_sharing/lib/AccessRequest/RequestMailer.php`. The confirmation for unverified addresses contains neither name nor message (FR-047). Issue a fresh status token per email (R10)
- [ ] T067 [US3] Send the confirmation as step 1 in `apps/files_sharing/lib/AccessRequest/RequestProcessor.php`, applying the daily limit through data-model.md → `files_sharing_requests.confirmation_sent_at` by marking first and counting afterwards (R17), and send the declined email from `apps/files_sharing/lib/AccessRequest/DecisionService.php` (depends on T066)
- [ ] T068 [US3] Add email shares to `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`: password through `GenerateSecurePasswordEvent`, mail sending on, re-send after raising (R8)
- [ ] T069 [US3] Add `POST /public` with `#[AnonRateLimit(20, 3600)]` and `POST /public/status` to `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`, with routes in `apps/files_sharing/appinfo/routes.php` (depends on T065)
- [ ] T070 [US3] Add the public request and status page shells to `apps/files_sharing/lib/Controller/AccessRequestPageController.php` and `apps/files_sharing/appinfo/routes.php`; redirect signed-in visitors of the request page to `/f/{fileId}`. Extend `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`
- [ ] T071 [US3] Create `apps/files_sharing/src/views/PublicAccessRequest.vue` and its Vitest spec, reusing `RequestForm.vue`, and load it in `apps/files_sharing/src/access-request-public.ts`
- [ ] T072 [US3] Create `apps/files_sharing/src/views/AccessRequestStatus.vue` and its Vitest spec, read-only, showing only what FR-040 allows, and load it in `apps/files_sharing/src/access-request-public.ts` (depends on T071)
- [ ] T073 [US3] Create `apps/files_sharing/lib/Listener/LoginAccessRequestListener.php` for `BeforeLoginTemplateRenderedEvent`, register it in `apps/files_sharing/lib/AppInfo/Application.php`, and provide the request URL as initial state (R16)
- [ ] T074 [US3] Show "Don't have an account here? Request access" in `core/src/views/Login.vue` when that state is present, with a Vitest spec `core/src/tests/views/Login.spec.ts` (depends on T073)
- [ ] T075 [US3] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 4

**Checkpoint**: People with only an email address can request access and follow their request

---

## Phase 6: User Story 4 - Ask for more access (Priority: P2)

**Goal**: A user with limited access requests more from the sidebar, and only their own access is raised

**Independent Test**: Share a file with a user as View, request Edit as that user, approve, and confirm that their one existing share now allows editing

### Tests for User Story 4 ⚠️

- [ ] T076 [P] [US4] Extend `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php` with access through group, team and parent-folder shares, a share created by a weaker resharer, and a share removed before approval. Check that nobody else's permissions change
- [ ] T077 [P] [US4] Extend `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`: a level that adds nothing gets `400`; levels already held are missing from `grantableLevels`; `createsNewShare` is right in each case; a requester with Share permission is neither notified nor able to decide
- [ ] T078 [P] [US4] Write `apps/files_sharing/src/components/AccessRequest/RequestUpgradeButton.spec.ts`: visibility by permission, level choice, pending state

### Implementation for User Story 4

- [ ] T079 [US4] Refuse levels that add nothing in `apps/files_sharing/lib/AccessRequest/SubmissionService.php`, looking only at the caller's own access
- [ ] T080 [US4] Leave out levels already held in `apps/files_sharing/lib/AccessRequest/GrantCalculator.php`, return `createsNewShare` from `apps/files_sharing/lib/Controller/AccessRequestController.php` and the decision preview, and drop "Approve as View only" from notifications (`apps/files_sharing/lib/Notification/Notifier.php`) and emails (`apps/files_sharing/lib/AccessRequest/RequestMailer.php`) for people who already have View
- [ ] T081 [US4] Fix whatever T076 uncovers in `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`: indirect access always leads to an individual share on the requested item (FR-030), and raising sets the owner as sharer
- [ ] T082 [US4] Create `apps/files_sharing/src/components/AccessRequest/RequestUpgradeButton.vue` and show it in both sidebar modes of `apps/files_sharing/src/views/SharingTab.vue` for received shares below Edit & share
- [ ] T083 [US4] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-upgrade.spec.ts` for an individual and a group share
- [ ] T084 [US4] Run `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 5

**Checkpoint**: Upgrades work and affect only the requester

---

## Phase 7: User Story 5 - Ask from another Nextcloud (Priority: P2)

**Goal**: A user of another server requests access with a Federated Cloud ID and receives a federated share

**Independent Test**: With two instances, request access using a Cloud ID from the second, approve on the first, and accept the federated share on the second. Check the lookup against a server that is reachable only once listed

**Known limit**: approval for servers on internal addresses fails with a reason while the instance-wide switch is off (F1). Do not work around it here

### Tests for User Story 5 ⚠️

- [ ] T085 [P] [US5] Test `apps/files_sharing/tests/AccessRequest/RemoteProfileClientTest.php` as a table: `127.0.0.1`, `169.254.169.254`, private ranges, IPv6-mapped addresses, mixed DNS answers, redirect to an internal host, more than 3 redirects, `http` for unlisted hosts, listed name, suffix and range, oversized and slow responses. Assert which address is connected to, not only the result
- [ ] T086 [P] [US5] Test `apps/files_sharing/tests/AccessRequest/RemoteProfileServiceTest.php`: name from the public profile page, private profile, default avatar ignored, SVG and oversized dimensions refused, picture re-encoded, every failure falls back to the submitted name
- [ ] T087 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/SubmissionServiceTest.php` and `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`: invalid Cloud ID, `use_login` for any user name on this server, status URL returned for every valid request including duplicates
- [ ] T088 [P] [US5] Extend `apps/files_sharing/tests/AccessRequest/ShareGrantServiceTest.php` for federated shares: create, raise, decider with a download ban refused, unreachable server leaves the request pending with a reason
- [ ] T089 [P] [US5] Add `build/integration/federation_features/access-request.feature` and the steps it needs in `build/integration/features/bootstrap/FederationContext.php`: request, approve, accept on the second server

### Implementation for User Story 5

- [ ] T090 [US5] Create `apps/files_sharing/lib/AccessRequest/RemoteProfileClient.php` as described in R13, with the limits of R12. Never set `allow_local_address` before our own checks have passed
- [ ] T091 [US5] Create `apps/files_sharing/lib/AccessRequest/RemoteProfileService.php`: store the name in data-model.md → `files_sharing_requests.remote_name` and a re-encoded PNG in app data under data-model.md → `files_sharing_requests.avatar` (R12) (depends on T090)
- [ ] T092 [US5] Run the lookup as part of step 1 in `apps/files_sharing/lib/AccessRequest/RequestProcessor.php`, before the item is resolved and whatever the item is (depends on T091)
- [ ] T093 [US5] Accept Cloud IDs in `apps/files_sharing/lib/AccessRequest/SubmissionService.php` and `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`, honouring the Validation section of data-model.md, and return `statusUrl`
- [ ] T094 [US5] Add federated shares to `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`, with the download-ban refusal of R7
- [ ] T095 [US5] Add `GET /{id}/avatar` for deciders to `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`; return pictures as data URIs from the status and preview endpoints, and attach them to the decision email in `apps/files_sharing/lib/AccessRequest/RequestMailer.php` (depends on T091)
- [ ] T096 [US5] Add the Cloud ID option and the on-screen status link to `apps/files_sharing/src/views/PublicAccessRequest.vue`, and pictures to `apps/files_sharing/src/components/AccessRequest/DeciderRequestEntry.vue`, `apps/files_sharing/src/views/AccessRequestDecision.vue` and `AccessRequestStatus.vue`, each with updated Vitest specs
- [ ] T097 [US5] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase including the Behat feature, and quickstart scenarios 6 and 3 (step 3)

**Checkpoint**: Federated requests work with publicly reachable servers

---

## Phase 8: User Story 6 - Let known people in automatically (Priority: P3)

**Goal**: Rules on a folder approve matching View requests at once

**Independent Test**: Add one rule of each kind to a folder, send matching and non-matching requests for items inside it, and compare the outcomes

### Tests for User Story 6 ⚠️

- [ ] T098 [P] [US6] Test `apps/files_sharing/tests/AccessRequest/RuleServiceTest.php` for every matching condition in data-model.md: nested item, item moved out, Edit request, subdomain, lookalike domain, letter case and punycode, creator or requester no longer in the group, creator no longer a decider on the item, rules switched off, ascending ID order
- [ ] T099 [P] [US6] Extend `apps/files_sharing/tests/AccessRequest/RequestProcessorTest.php`: a match closes the request with method "rule" and its creator without notifying deciders; if the share cannot be created, deciders are notified
- [ ] T100 [P] [US6] Extend `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php` for the three rule endpoints, including `403` for a foreign group, `400` for an invalid domain or a file, and removing another decider's rule

### Implementation for User Story 6

- [ ] T101 [US6] Create `apps/files_sharing/lib/AccessRequest/RuleService.php`: add, list, remove and match. Honour data-model.md → `files_sharing_req_rules.folder_id`, `files_sharing_req_rules.created_by`, `files_sharing_req_rules.kind`, `files_sharing_req_rules.value` and the unique key there; record rule events through `RequestRecorder`
- [ ] T102 [US6] Try rules before notifying deciders in `apps/files_sharing/lib/AccessRequest/RequestProcessor.php`, deciding through `DecisionService` with the creator as decider and storing data-model.md → `files_sharing_requests.rule_id` (depends on T101)
- [ ] T103 [US6] Add the rule endpoints to `apps/files_sharing/lib/Controller/AccessRequestController.php`, `apps/files_sharing/appinfo/routes.php` and `apps/files_sharing/lib/ResponseDefinitions.php` (depends on T101)
- [ ] T104 [US6] Delete a group's rules in `apps/files_sharing/lib/Listener/AccessRequestGroupDeletedListener.php`, registered in `apps/files_sharing/lib/AppInfo/Application.php`, with a test in `apps/files_sharing/tests/Listener/AccessRequestGroupDeletedListenerTest.php`
- [ ] T105 [US6] Create `apps/files_sharing/src/components/AccessRequest/RuleList.vue` with a Vitest spec, add the calls to `apps/files_sharing/src/services/AccessRequestService.ts`, and show **Rules** in `DeciderRequestList.vue` for folders (depends on T103)
- [ ] T106 [US6] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-rules.spec.ts`: add a group rule, request as a member, open the item
- [ ] T107 [US6] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 7. Check SC-006 on PHP-FPM

**Checkpoint**: Matching requests are approved without a decider

---

## Phase 9: User Story 7 - Follow or withdraw a request (Priority: P3)

**Goal**: A requester withdraws from the status page, and forgotten requests expire

**Independent Test**: Submit a request, open the status link signed out, check the contents, withdraw it, and confirm that deciders can no longer answer

### Tests for User Story 7 ⚠️

- [ ] T108 [P] [US7] Test `apps/files_sharing/tests/BackgroundJob/ExpireAccessRequestsJobTest.php`: overdue rows expire and requesters are told; undeliverable and suppressed rows expire without notifying deciders; a stuck claim becomes approved if a matching share exists and pending otherwise; forgotten `received` rows are processed; runs with the feature off
- [ ] T109 [P] [US7] Extend `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`: withdraw by status token, decision token refused, already closed gets `409`, withdrawing a suppressed row leaves the original pending

### Implementation for User Story 7

- [ ] T110 [US7] Create the hourly `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php` as listed under Retention in data-model.md, comparing data-model.md → `files_sharing_requests.expires_at` and repairing claims by `files_sharing_requests.deciding_since` (data-model.md), and register it in `apps/files_sharing/appinfo/info.xml`
- [ ] T111 [US7] Tell requesters about expiry from that job: notification for local users through `RequestNotifier`, email through `apps/files_sharing/lib/AccessRequest/RequestMailer.php`. If the expired email of T066 does not exist yet, add it here (depends on T110)
- [ ] T112 [US7] Add `POST /public/withdraw` to `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`
- [ ] T113 [US7] Add **Withdraw** with confirmation to `apps/files_sharing/src/views/AccessRequestStatus.vue`, update its Vitest spec, and extend `tests/playwright/e2e/files_sharing/admin-settings-access-request-public.spec.ts` (depends on T112)
- [ ] T114 [US7] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 8

**Checkpoint**: Every request ends in a final state

---

## Phase 10: User Story 8 - Administer and audit (Priority: P3)

**Goal**: Administrators control the feature and can reconstruct who was granted what, by whom

**Independent Test**: Toggle each setting and confirm its effect immediately on pages and submissions; run a request through each outcome and check the audit log

### Tests for User Story 8 ⚠️

- [ ] T115 [P] [US8] Test `apps/files_sharing/tests/Controller/AccessRequestSettingsControllerTest.php`: values, unavailable types, expiry outside its limits, invalid exemption named in the `400`, attributes for delegated admins and password confirmation present
- [ ] T116 [P] [US8] Test `apps/files_sharing/tests/BackgroundJob/PurgeAccessRequestsJobTest.php` (90-day limit, tokens and pictures removed, rules of deleted folders removed) and `apps/files_sharing/tests/Listener/AccessRequestUserDeletedListenerTest.php`
- [ ] T117 [P] [US8] Test `apps/files_sharing/tests/Activity/Providers/AccessRequestsTest.php`: every subject, "approved automatically (rule by …)", hostile names inert
- [ ] T118 [P] [US8] Test `apps/files_sharing/tests/OpenMetrics/AccessRequestsMetricTest.php`, and in `apps/files/tests/Controller/ViewControllerTest.php` that `InternalLinkOpenedEvent` is sent once with the right result and unchanged redirects
- [ ] T119 [P] [US8] Test `apps/files_sharing/tests/Command/ShowAccessRequestTest.php`: finds by reference, shows suppressed and undeliverable, never prints a token

### Implementation for User Story 8

- [ ] T120 [US8] Create `apps/files_sharing/lib/Controller/AccessRequestSettingsController.php` with `GET` and `PUT /settings`, routes in `apps/files_sharing/appinfo/routes.php`, and validation of data-model.md → Settings `access_requests_expire_days` and `access_requests_lookup_exemptions` (list syntax in R13)
- [ ] T121 [US8] Create `apps/files_sharing/lib/Settings/Admin.php` (`IDelegatedSettings`, section `sharing`) with template `apps/files_sharing/templates/Settings/admin.php`, and register it in `apps/files_sharing/appinfo/info.xml` (depends on T120)
- [ ] T122 [US8] Create `apps/files_sharing/src/views/AccessRequestAdminSettings.vue` with a Vitest spec and the entry point `apps/files_sharing/src/admin-settings.ts`, registered in `vite.config.ts`. Explain why a type is unavailable, and that fast automatic approval needs PHP-FPM or a job worker (F3) (depends on T121)
- [ ] T123 [US8] Create the daily `apps/files_sharing/lib/BackgroundJob/PurgeAccessRequestsJob.php` as listed under Retention in data-model.md, selecting by data-model.md → `files_sharing_requests.closed_at`, and register it in `apps/files_sharing/appinfo/info.xml`
- [ ] T124 [US8] Delete an account's requests, decision tokens and rules in `apps/files_sharing/lib/Listener/AccessRequestUserDeletedListener.php`, registered in `apps/files_sharing/lib/AppInfo/Application.php`
- [ ] T125 [US8] Change the default of `access_requests_enabled` to the value in data-model.md → Settings in `apps/files_sharing/lib/Config/ConfigLexicon.php` and update `apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php`. Only after T110, T122, T123 and T124 are merged
- [ ] T126 [US8] Create `apps/files_sharing/lib/Activity/Providers/AccessRequests.php` and `apps/files_sharing/lib/Activity/Settings/AccessRequests.php`, register both in `apps/files_sharing/appinfo/info.xml`, and publish to the owner and current deciders from `apps/files_sharing/lib/AccessRequest/RequestRecorder.php`
- [ ] T127 [P] [US8] Create `apps/files/lib/Event/InternalLinkOpenedEvent.php` and send it from `showFile()` in `apps/files/lib/Controller/ViewController.php` (found, including own trashed items, or not found)
- [ ] T128 [US8] Create `apps/files_sharing/lib/OpenMetrics/AccessRequestsMetric.php` (registered in `apps/files_sharing/appinfo/info.xml`), count requests and decisions in `RequestRecorder`, and count link opens in `apps/files_sharing/lib/Listener/InternalLinkOpenedListener.php` only while telemetry is on (R14), with a listener test. Only totals are stored (depends on T127)
- [ ] T129 [US8] Create `apps/files_sharing/lib/Command/ShowAccessRequest.php` (`sharing:access-request:show`) and register it in `apps/files_sharing/appinfo/info.xml`
- [ ] T130 [US8] Write `tests/playwright/e2e/files_sharing/admin-settings-access-request-switches.spec.ts`: each switch takes effect at once on the card, public page and login link
- [ ] T131 [US8] Run `build/autoloaderchecker.sh`, `composer run openapi`, `npm run build`, the tests of this phase, and quickstart scenario 9

**Checkpoint**: All stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T132 [P] Add `apps/files_sharing/tests/AccessRequest/SecretsInLogsTest.php`: run complete request, decision, withdrawal and failure flows while capturing normal and audit logs, and search them for every token issued
- [ ] T133 [P] Check all pages and emails at 320 px, by keyboard and with a screen reader, and check that every text is translatable (FR-054). Fix findings in `apps/files_sharing/src/views/` and `apps/files_sharing/src/components/AccessRequest/`
- [ ] T134 Run quickstart scenario 10 (races, 100 runs each) on SQLite and PostgreSQL. Fix findings in `apps/files_sharing/lib/Db/AccessRequestMapper.php` and `apps/files_sharing/lib/AccessRequest/DecisionService.php`
- [ ] T135 Run quickstart scenario 11 on PHP-FPM and mod_php and compare responses and timing. Fix findings in `apps/files_sharing/lib/AccessRequest/SubmissionService.php` and `DeferredRunner.php`
- [ ] T136 Verify the open point of R13, that a lookup through an outbound HTTP proxy reaches only the checked address, and record the result in `specs/001-access-requests/research.md`
- [ ] T137 Prepare the security review of slices 6 and 8: check access control in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`, `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/lib/AccessRequest/RemoteProfileClient.php` against SC-007, SC-008 and SC-010, and hand findings to the contributor privately
- [ ] T138 Add an "Administrator notes" section to `specs/001-access-requests/quickstart.md` as input for the external manual: tokens in web server access logs (R11), job worker (F3), internal servers (F1), sharing sidebar (F2)
- [ ] T139 Run everything under "Automated checks" in `specs/001-access-requests/quickstart.md`, then ask the contributor to repeat scenarios 1, 2 and 4 on a live instance, with a real phone for scenario 2

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─┬─► US1 ──┬─► US4
                       │         └─► US6 (group rules)
                       ├─► US2 ────► US3 ──┬─► US5
                       │                   ├─► US6 (domain rules)
                       │                   └─► US7 (withdraw on the status page)
                       ├─► US7 (expiry job)
                       └─► US8
All wanted stories ─► Polish
```

### User Story Dependencies

- **US1 (P1)**: only Foundational
- **US2 (P1)**: only Foundational for code. Its end-to-end test needs a way to send a request, from US1 or by calling the service
- **US3 (P2)**: US2, for the mailer, public controller, page shells and entry point. It reuses `RequestForm.vue` from US1 (T042)
- **US4 (P2)**: US1. T080 also changes the email of US2; skip that part if US2 is not merged and add it there
- **US5 (P2)**: US3
- **US6 (P3)**: US1 for group rules, US3 for domain rules. Showing "approved automatically" in Activity also needs T126
- **US7 (P3)**: T110 and the notification part of T111 need Foundational and T039; T112 needs T055; T113 needs T072
- **US8 (P3)**: Foundational. T130 needs US1 and US3; T125 also needs T110

### Within Each User Story

- Tests first, and failing, then services, controllers, frontend, live check
- Tasks without [P] mostly share `routes.php`, `info.xml`, `Application.php`, `RequestProcessor.php` or `SharingTab.vue` with a neighbour. When stories run in parallel, expect small merge conflicts there

### Delivery slices

Stories follow priority; pull requests follow the slices in plan.md. **Merge slice 5 before slice 6** even though its stories are P3: the feature must not be on by default without expiry, deletion and admin controls.

| Slice (PR) | Tasks |
|---|---|
| 1 | T003, T004 |
| 2 | T005–T032 |
| 3 | T033–T048 |
| 4 | T049–T059 |
| 5 | T108, T110, T111, T115, T116, T120–T125 |
| 6 | T060–T075, T109, T112–T114, T130 |
| 7 | T076–T084 |
| 8 | T085–T097 |
| 9 | T098–T107 |
| 10 | T117–T119, T126–T129, T131 |

Slice 2 is the largest. If it approaches several thousand lines, split it after T023.

---

## Parallel Opportunities

- **Foundational**: T003, T005, T011, T013, T014, T015, T019, T020 and T022 at the start; T007–T010 after T006
- **Stories**: after Foundational, US1, US2 and the backend of US8 can be built by different people. After US3, US5 and US7 can run side by side, and US4 next to them
- **Tests**: all test tasks marked [P] within a story

### Parallel examples per story

```text
US1: T033, T034, T035, T036 together; then T037→T038 (backend) beside T041→T042→T043 (frontend) and T045
US2: T049, T050, T051, T052 together; then T053→T054 beside T055→T056→T057→T058
US3: T060, T061, T062, T063, T064 together; then T073→T074 beside T066→T067 and T065→T069
US4: T076, T077, T078 together; then T082 beside T079→T080→T081
US5: T085, T086, T087, T088, T089 together; then T090→T091 beside T093 and T094
US6: T098, T099, T100 together; then T102 beside T103→T105
US7: T108, T109 together; then T110→T111 beside T112→T113
US8: T115–T119 together; then T120→T121→T122 beside T127 and T124
```

---

## Implementation Strategy

### MVP First

1. Phases 1 and 2
2. Phase 3 (US1), then **stop and validate** with quickstart scenarios 1 and 3. This is a working feature for local users, with the switch off by default

### Beta on 14 January 2027

Slices 1 to 5: US1 and US2, plus expiry, deletion and admin settings from US7 and US8.

### After the beta

Slices 6 to 10 in order, each validated alone, before the feature freeze on 18 February 2027. Slices 6 and 8 need a security review before merging.

---

## Notes

**Decisions made while writing these tasks** (nobody was available to ask):

- **Read-only status page is in US3**, withdrawal in US7. Otherwise the link in US3's confirmation email would lead nowhere.
- **Tokens are issued when an email is built.** Only hashes are stored, so the background job cannot recover a token created during submission.
- **Item deleted while a request is pending**: the OCS contract gives no response for this. A valid decision token gets `422` with "no longer exists", since its holder was a decider. Signed-in callers get `404`, and their notification says the item no longer exists.
- **`ShareAPIController` passes the sharer, not the session user**, to the moved download-ban service. R7 says session user, but today's code uses `getSharedBy()`, and the move must not change behaviour.
- **End-to-end specs are named `admin-settings-*`**, because they switch the feature on and must not run beside other tests.

**For the contributor**:

- `AGENTS.md` recommends opening a ticket before work of this size. F1, and D1, D5 and D8, need answers there.
- Each PR needs the AI disclosure and `Assisted-by` trailers. Only the contributor adds `Signed-off-by`.
- Stop at any checkpoint to validate a story on its own.
