# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for them, but `AGENTS.md` refuses logic changes without tests. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story. Stories of equal priority follow the delivery order in plan.md, so User Stories 5, 8 and 4 come before 3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- R1–R20 are sections of [research.md](./research.md). `data-model.md` citations use `table.column`, or `Settings.key` for app config, and refer to [data-model.md](./data-model.md)

## Path Conventions

- `FS` = `apps/files_sharing`. So `FS/lib/AccessRequest/X.php` is `apps/files_sharing/lib/AccessRequest/X.php`. All other paths are relative to the repository root
- PHP namespace: `OCA\Files_Sharing\AccessRequest`. PHP tests live in `FS/tests/AccessRequest/`, Vitest specs next to the component
- New files need the SPDX header from `AGENTS.md`. Never edit autoloader class maps, `openapi.json` or `dist/` by hand

## Decisions made while generating tasks

- **Defaults during development**: data-model.md gives the final defaults. The master switch starts off and is turned on by T070. The email, rules and federated switches start off and are turned on by T093, T108 and T123. plan.md says this for master, email and federated; rules are treated the same way, so that the capability is not announced before rules exist.
- **Admin controls arrive with their part**: User Story 8 builds the page with the master switch and expiry period. The stories for email, rules and federated requesters add their own controls, so a release never shows a switch that does nothing.
- **Revocations are recorded from User Story 1 on** (T028), although only rules (User Story 6) use them. Otherwise, shares revoked before rules ship would be forgotten and FR-035 broken.
- **Audit and activity** belong to User Story 8 here, but plan.md delivers them in part 2. See [Delivery parts](#delivery-parts).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Preconditions and test support

- [X] T001 Record in the "Risks" section of `specs/001-access-requests/plan.md` the tracking ticket and the product sign-off on the departures from the PRD, as given by the contributor. If they are missing, record them as open and tell the contributor. Do not open a ticket yourself (`AGENTS.md`)
- [X] T002 Raise `<version>` in `FS/appinfo/info.xml` so that the new migration runs on upgrade
- [X] T003 [P] Create the base test class `FS/tests/AccessRequest/AccessRequestTestCase.php`, extending `FS/tests/TestCase.php`: helpers to create accounts, a file and a folder with a parent share, a request row, and to clean the five tables after each test

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, settings, authority and tokens used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Settings and storage

- [X] T004 Add the six keys to `FS/lib/Config/ConfigLexicon.php` with types as in data-model.md `Settings.access_requests_enabled`, `Settings.access_requests_allow_email`, `Settings.access_requests_allow_federated`, `Settings.access_requests_allow_rules`, `Settings.access_requests_expiry_days` and `Settings.access_requests_private_servers`. Until the tasks named under "Decisions" run, the four switches default to `false`
- [X] T005 Implement `FS/lib/AccessRequest/AccessRequestConfig.php` as the only reader of these settings, returning the effective values defined in data-model.md for `Settings.access_requests_enabled`, `Settings.access_requests_allow_email`, `Settings.access_requests_allow_federated`, `Settings.access_requests_allow_rules` and `Settings.access_requests_expiry_days`, plus `isRequesterTypeEnabled(string $type)`. Cover each instance setting being off, and out-of-range expiry values, in `FS/tests/AccessRequest/AccessRequestConfigTest.php`
- [X] T006 Create all five tables with columns, nullability, defaults and indexes exactly as in data-model.md in `FS/lib/Migration/Version36000Date20261224000000.php`. Check index lengths and names against the limits for MySQL and Oracle; hash `share_access_rules.value` for its unique index if needed, as data-model.md allows
- [X] T007 [P] Create the enum `FS/lib/AccessRequest/AccessLevel.php` for data-model.md `share_access_requests.level` with the permission bits for files and folders from R7, comparison of levels, and the best level contained in a permission mask. Test in `FS/tests/AccessRequest/AccessLevelTest.php`
- [X] T008 Create `FS/lib/AccessRequest/Db/AccessRequest.php` and `AccessRequestMapper.php` using `SnowflakeAwareEntity` and `QBMapper`. Follow data-model.md for the columns set at submission (`share_access_requests.id`, `share_access_requests.reference`, `share_access_requests.file_id`, `share_access_requests.owner_uid`, `share_access_requests.requester_type`, `share_access_requests.requester_id`, `share_access_requests.requester_key`, `share_access_requests.typed_name`, `share_access_requests.remote_name`, `share_access_requests.has_picture`, `share_access_requests.address_confirmed_at`, `share_access_requests.language`, `share_access_requests.level`, `share_access_requests.message`, `share_access_requests.status_token_hash`, `share_access_requests.created_at`, `share_access_requests.expires_at`) and for state and decision (`share_access_requests.state`, `share_access_requests.close_reason`, `share_access_requests.pending_key`, `share_access_requests.claim_id`, `share_access_requests.claimed_until`, `share_access_requests.decided_by`, `share_access_requests.decision_channel`, `share_access_requests.rule_id`, `share_access_requests.granted_level`, `share_access_requests.decline_note`, `share_access_requests.share_id`, `share_access_requests.confirmation_sent_at`, `share_access_requests.notified_at`, `share_access_requests.closed_at`). Add the conditional updates of R9: claim, release, finalise by `claim_id`, and close without a live claim. Each returns whether exactly one row changed
- [X] T009 [P] Create `FS/lib/AccessRequest/Db/AccessLink.php` and `AccessLinkMapper.php` following data-model.md `share_access_links.id`, `share_access_links.request_id`, `share_access_links.user_id`, `share_access_links.token_hash` and `share_access_links.created_at`. Include finding by token hash, listing notified users of a request, and deleting by request and by user
- [X] T010 [P] Create `FS/lib/AccessRequest/Db/AccessStanding.php` and `AccessStandingMapper.php` following data-model.md `share_access_standing.id`, `share_access_standing.file_id`, `share_access_standing.requester_key`, `share_access_standing.status`, `share_access_standing.share_id` and `share_access_standing.updated_at`. Include an upsert that survives two processes inserting the same row
- [X] T011 Test the mappers in `FS/tests/AccessRequest/Db/AccessRequestMapperTest.php`: a second claim fails while the first is live and succeeds after `claimed_until`; an expired request cannot be claimed; closing fails during a live claim; `pending_key` is unique but may be null many times

### Authority, tokens and events

- [X] T012 [P] Implement `FS/lib/AccessRequest/ItemResolver.php` as in R5. Everything except items in a local home storage, and the home folder itself, is out of scope. Test shared, trashed, missing, external and home-folder items in `FS/tests/AccessRequest/ItemResolverTest.php`
- [X] T013 Implement `FS/lib/AccessRequest/DeciderService.php` with `getAuthority()` and `findDeciders()` as in R6 and R7 (depends on T007, T012). `getAuthority()` is the only authorisation check in the module. It never accepts the requester and never returns a level above the request or the decider's own permissions
- [X] T014 Test `DeciderService` in `FS/tests/AccessRequest/DeciderServiceTest.php`: owner; access through user, group and parent-folder shares; a View-and-share decider on an Edit request; no Share permission; disabled account; sharing disabled for the user; the requester; a group member without Share permission
- [X] T015 Implement `FS/lib/AccessRequest/TokenService.php` as in R10: create 48-character tokens, hash with SHA-256, and look up status and decision tokens separately (data-model.md `share_access_requests.status_token_hash`, `share_access_links.token_hash`). Also create references and the keyed `requester_key` and `pending_key` with the normalisation in data-model.md (`share_access_requests.reference`, `share_access_requests.requester_key`, `share_access_requests.pending_key`). Mark token parameters `#[\SensitiveParameter]`. Test in `FS/tests/AccessRequest/TokenServiceTest.php`, including that a status token never resolves as a decision token
- [X] T016 [P] Create `FS/lib/AccessRequest/Event/AccessRequestEvent.php` with the actions and data listed under "Domain event" in `contracts/internal-interfaces.md`

**Checkpoint**: Foundation ready. User stories can begin

---

## Phase 3: User Story 1 - Ask a colleague for access from a link (Priority: P1) 🎯 MVP

**Goal**: A signed-in user without access asks from an internal link. Deciders answer from a notification or the Sharing tab, and the requester gets an ordinary share.

**Independent Test**: With `access_requests_enabled` set to true and two local accounts, open a link to an unshared item, request View, approve as the owner, and open the item (quickstart scenarios 1, 2 and 9).

### Tests for User Story 1

- [X] T017 [P] [US1] Extend `apps/files/tests/Controller/ViewControllerTest.php`: the event is dispatched with the right `accessible` value; a listener's response is returned; without one the redirect is unchanged; an item in the user's own trash still leads to the trash and never to a listener's response
- [X] T018 [P] [US1] Write `FS/tests/AccessRequest/AccessRequestServiceTest.php`: submission for existing, missing, trashed and out-of-scope items gives the same result; the pending request is replaced; replacement during a live claim is refused; 24-hour wait after a decline; validation limits; withdrawal by the requester only
- [X] T019 [P] [US1] Write `FS/tests/AccessRequest/DecisionServiceTest.php`: approve, approve lower, decline with note; level above the request or the decider's permissions; own request; second decision reports who answered; expired, switched-off and changed-owner requests; authority lost between the checks; the request stays pending when sharing is blocked; retry after a lapsed claim creates no second share. Run it on SQLite and PostgreSQL
- [X] T020 [P] [US1] Write `FS/tests/AccessRequest/ShareGrantServiceTest.php`: owner and initiator are the item's owner; the share outlives the decider's access; group-only sharing is checked for owner and decider; download restriction is carried over; an existing individual share is raised and never lowered; the level already held is reported without changing a share
- [X] T021 [P] [US1] Write `FS/tests/AccessRequest/ProcessAccessRequestJobTest.php`: each decider is notified once even after a retry; more than 100 deciders take several runs; unresolvable items notify nobody; the last modifier is highlighted only if they are a decider and the owner is away
- [X] T022 [P] [US1] Write `FS/tests/AccessRequest/AccessRequestNotifierTest.php`: subjects, buttons per permitted level, plain-text handling of names and messages, and `AlreadyProcessedException` for closed requests and users who no longer qualify
- [X] T023 [P] [US1] Write `FS/tests/AccessRequest/AccessRequestControllerTest.php` against `contracts/http-api.md`: status codes and error codes, `404` without authority or with the feature off, and `already_has_level`, `unsupported_storage` and `is_owner` only when the caller can already see the item
- [X] T024 [P] [US1] Write Vitest specs `FS/src/views/AccessRequestForm.spec.ts` and `FS/src/components/AccessRequest/RequestsSection.spec.ts`: form, pending, declined and approved states; level picker default; approve and decline; "Already answered by…"

### Implementation for User Story 1

- [X] T025 [US1] Implement `FS/lib/AccessRequest/ShareGrantService.php` for local users as in R8: check the decider's restrictions, find an individual unexpired share on exactly this item and raise it to `existing | level`, otherwise create a user share owned and initiated by the owner, carry over download restrictions, accept the share for the recipient, then re-read it to confirm
- [X] T026 [US1] Implement `submitLocal()`, `withdraw()` and `getLatest()` in `FS/lib/AccessRequest/AccessRequestService.php`, validating data-model.md `share_access_requests.file_id`, `share_access_requests.level` and `share_access_requests.message`, setting `share_access_requests.expires_at`, and reading the 24-hour wait from `share_access_standing.updated_at`. Queue `ProcessAccessRequestJob` and dispatch the created or withdrawn event
- [X] T027 [US1] Implement `FS/lib/AccessRequest/DecisionService.php` with the seven steps in the fixed order of `contracts/internal-interfaces.md` (depends on T013, T025). Validate data-model.md `share_access_requests.decline_note`; write `share_access_requests.decision_channel`, `share_access_requests.granted_level` and `share_access_standing.status`. Refuse if the current owner differs from `share_access_requests.owner_uid`. Create the share outside any database transaction and release the claim on failure
- [X] T028 [US1] Add `FS/lib/Listener/AccessRequestShareDeletedListener.php`, which marks the standing of a revoked share as `revoked` as described in R12, ignoring expired shares and recipients who leave. Register it in `FS/lib/AppInfo/Application.php` and test it in `FS/tests/AccessRequest/ShareDeletedListenerTest.php`
- [X] T029 [US1] Implement `FS/lib/Notification/AccessRequestNotifier.php` with the five subjects in `contracts/internal-interfaces.md`, and hand over to it from `FS/lib/Notification/Notifier.php` for object type `access_request`. Extend the supported-object check without changing how shares are handled
- [X] T030 [US1] Implement `FS/lib/AccessRequest/RequestNotifier.php`: notify a decider, tell the requester the outcome, tell the owner when someone else approved, and mark `access_request_new` as processed for everyone when a request closes. Call it from `DecisionService` and `AccessRequestService`
- [X] T031 [US1] Implement `FS/lib/BackgroundJob/ProcessAccessRequestJob.php`: resolve the item, store the owner, find deciders and notify them in batches of 100, using `share_access_links` rows as the cursor and queueing the next batch. Work out the last modifier as in R6 and highlight them only when `IAvailabilityCoordinator` reports the owner as away
- [X] T032 [US1] Implement `POST /access-requests`, `GET /access-requests/mine`, `DELETE /access-requests/{id}`, `GET /access-requests` and `POST /access-requests/{id}/decision` in `FS/lib/Controller/AccessRequestController.php` with routes in `FS/appinfo/routes.php` and types in `FS/lib/ResponseDefinitions.php`. Submission is limited to 20 per hour per user and padded to at least 1 s for every outcome, including errors (R4)
- [X] T033 [P] [US1] Create `apps/files/lib/Event/InternalLinkOpenedEvent.php` and dispatch it once from `showFile()` in `apps/files/lib/Controller/ViewController.php` as in R2, checking the user's own trash before a listener can answer
- [X] T034 [US1] Add `FS/lib/Listener/InternalLinkOpenedListener.php`, which answers with `FS/templates/access-request.php` when the feature is on and the item is not accessible. The page and its initial state depend only on the file ID from the URL. Register it in `FS/lib/AppInfo/Application.php` and test it in `FS/tests/AccessRequest/InternalLinkOpenedListenerTest.php`
- [X] T035 [P] [US1] Add `access_requests` with `enabled` and `rules` for signed-in clients to `FS/lib/Capabilities.php` and extend `FS/tests/CapabilitiesTest.php`
- [X] T036 [P] [US1] Create the typed API client `FS/src/services/accessRequests.ts` for the signed-in endpoints, mapping `error` codes to results
- [X] T037 [US1] Create the entry `FS/src/access-request.ts`, add it to `vite.config.ts`, and build `FS/src/views/AccessRequestForm.vue` following "Request form (signed in)" and "Accessibility" in `contracts/ui.md`
- [X] T038 [US1] Build `FS/src/components/AccessRequest/RequestsSection.vue` and `RequestEntry.vue`, and place the section in `FS/src/views/SharingTab.vue` outside the `sharingDialogEnabled` branches so that it appears with both sharing UIs. Requester text uses Vue interpolation only
- [X] T039 [US1] Add `build/integration/sharing_features/access-requests.feature` with steps in the new trait `build/integration/features/bootstrap/AccessRequests.php`, used by `SharingContext.php`: ask, approve, approve lower, decline, withdraw, second decision, and equal responses for existing and missing IDs
- [X] T040 [US1] Add `tests/playwright/e2e/files_sharing/access-requests/request-and-approve.spec.ts`: the whole journey, with the classic and the unified sidebar

**Checkpoint**: User Story 1 works alone with the feature switched on by hand

---

## Phase 4: User Story 2 - Decide from an email on a phone (Priority: P1)

**Goal**: Deciders answer from an email with one confirmation and without signing in.

**Independent Test**: Create a request, open the decider's email with no session, tap Approve and confirm, then check the share and the recorded decider and channel (quickstart scenario 3).

### Tests for User Story 2

- [X] T041 [P] [US2] Write `FS/tests/AccessRequest/DecisionLinkTest.php` for the decision-link endpoints: reading changes nothing; the decider comes from the stored link; altered token, higher level and status token are refused; a browser signed in as the requester is refused; disabled or no longer qualified deciders get `403` without details; closed requests return only `state`, `answeredBy` and `reference`; unknown tokens are throttled
- [X] T042 [P] [US2] Write `FS/tests/AccessRequest/RequestMailerTest.php` for the decider email: one per decider with their own link, only permitted actions, verification notes, markup and URLs shown as text, reference present, `Auto-Submitted` set, and nothing sent to deciders without an address
- [X] T043 [P] [US2] Write `FS/src/views/AccessRequestDecision.spec.ts`: the token is read from the fragment and removed from the address bar; loading sends no decision; an unavailable preselection leaves nothing selected; one confirmation sends one decision

### Implementation for User Story 2

- [X] T044 [US2] Implement `FS/lib/AccessRequest/RequestMailer.php` with shared handling of language, reference, plain text, inline pictures and `Auto-Submitted`, and the template `files_sharing.accessRequest.decider` (`contracts/internal-interfaces.md`, R15). Action links are `/access-requests/decide#{token}` with the preselected action appended to the fragment
- [X] T045 [US2] In `FS/lib/BackgroundJob/ProcessAccessRequestJob.php`, create a decision token for each decider with an address and send the email with the notification. Add the line for the highlighted last modifier. A mail failure for one decider must not stop the others or cause a second notification
- [X] T046 [US2] Create `FS/lib/Controller/AccessRequestPublicController.php` with `POST /access-requests/decision-link` and `POST /access-requests/decision-link/decide`, routes in `FS/appinfo/routes.php` and types in `FS/lib/ResponseDefinitions.php`. Decide through `DecisionService` with channel `email_link`. Use `#[BruteForceProtection(action: 'accessRequestToken')]` and `throttle()` on bad tokens
- [X] T047 [US2] Create `FS/lib/Controller/AccessRequestPageController.php` with the public `decide` page, identical HTML for every visit, `Referrer-Policy: no-referrer` and noindex. Add a no-JavaScript notice to `FS/templates/access-request.php`
- [X] T048 [US2] Build `FS/src/views/AccessRequestDecision.vue` following "Decision page" in `contracts/ui.md`, and add the decision-link calls to `FS/src/services/accessRequests.ts`
- [X] T049 [US2] Add `tests/playwright/e2e/files_sharing/access-requests/decide-by-email.spec.ts`: phone-sized viewport at 320 px, repeated loading without effect, confirm once, then the "Already answered" view

**Checkpoint**: Both P1 stories work

---

## Phase 5: User Story 5 - Follow or withdraw a request (Priority: P2)

**Goal**: Requesters follow and withdraw a request through a private link. Requests expire and are cleaned up.

**Independent Test**: Submit a request as a local user with an email address, open the emailed status link signed out, withdraw, and check that deciders' notifications disappear and their links stop working (quickstart scenarios 2 and 8, step 2).

### Tests for User Story 5

- [X] T050 [P] [US5] Write `FS/tests/AccessRequest/StatusLinkTest.php`: reading changes nothing; the response never contains item details, decider names, a share link or a reason for a delay; withdrawing closes the request and its decision links; unknown tokens are throttled; a request closed as `item_deleted` or `owner_changed` still reads "pending" until `expires_at`
- [X] T051 [P] [US5] Write `FS/tests/AccessRequest/AccessRequestMaintenanceJobTest.php`: expiry tells the requester once; live claims are skipped; missing items and changed owners are closed silently; requests, links and pictures are deleted 90 days after closing while a decline is still remembered; account deletion withdraws requests and removes links and standing
- [X] T052 [P] [US5] Write `FS/src/views/AccessRequestStatus.spec.ts`: every state, buttons according to `actions`, and withdrawing

### Implementation for User Story 5

- [X] T053 [US5] Add the template `files_sharing.accessRequest.confirmation` to `FS/lib/AccessRequest/RequestMailer.php` with no submitted text (FR-048), and extend `FS/tests/AccessRequest/RequestMailerTest.php`. Send it from `FS/lib/BackgroundJob/ProcessAccessRequestJob.php` for every requester with an address, whether or not the item resolves. Create the status token there and set data-model.md `share_access_requests.confirmation_sent_at`
- [X] T054 [US5] Add `POST /access-requests/status` and `POST /access-requests/status/withdraw` to `FS/lib/Controller/AccessRequestPublicController.php`, with routes in `FS/appinfo/routes.php` and types in `FS/lib/ResponseDefinitions.php`. Answer from the request row alone, without resolving the item
- [X] T055 [US5] Add the `status` page to `FS/lib/Controller/AccessRequestPageController.php` and build `FS/src/views/AccessRequestStatus.vue` following "Status page" in `contracts/ui.md`, with its calls in `FS/src/services/accessRequests.ts`
- [X] T056 [US5] Add expiry and internal closing to `FS/lib/AccessRequest/AccessRequestService.php` with the reasons of data-model.md `share_access_requests.close_reason`. Tell local requesters through `RequestNotifier`; for `item_deleted` and `owner_changed` only once `expires_at` has passed
- [X] T057 [US5] Implement `FS/lib/BackgroundJob/AccessRequestMaintenanceJob.php` (hourly, in batches) and register it in `FS/appinfo/info.xml`: expire, close, delete 90 days after `share_access_requests.closed_at`, and remove standing for items that no longer exist
- [X] T058 [US5] Add `FS/lib/Listener/AccessRequestUserDeletedListener.php` and register it in `FS/lib/AppInfo/Application.php`: withdraw the account's requests as `account_deleted`, delete its decision links and standing
- [X] T059 [US5] Add `tests/playwright/e2e/files_sharing/access-requests/status-page.spec.ts`: open signed out, read the state, withdraw

**Checkpoint**: Requests can be followed, withdrawn and expire by themselves

---

## Phase 6: User Story 8 - Administer and audit (Priority: P2)

**Goal**: Administrators control the feature and can trace every request and decision. The feature is then switched on by default.

**Independent Test**: Turn the master switch off and check that the page, API routes and pending links all stop working. Run a request through and read the audit entries (quickstart scenario 8).

### Tests for User Story 8

- [X] T060 [P] [US8] Write `FS/tests/AccessRequest/AccessRequestSettingsControllerTest.php`: range of the expiry period, partial updates, and refusal for users who are neither admin nor delegated admin
- [X] T061 [P] [US8] Write `FS/tests/AccessRequest/AuditListenerTest.php`: every action in `contracts/internal-interfaces.md` gives one entry with all listed parameters; tokens, messages and notes never appear; unresolvable items are audited too
- [X] T062 [P] [US8] Write `FS/tests/AccessRequest/ActivityTest.php`: who receives which entry, provider texts for each action, and no activity for unresolvable items
- [X] T063 [P] [US8] Write `FS/tests/AccessRequest/FeatureSwitchTest.php`: with the master switch off, every route in `contracts/http-api.md` that exists so far returns `404`, pending requests cannot be decided through any channel, and jobs send nothing

### Implementation for User Story 8

- [X] T064 [P] [US8] Add `FS/lib/Listener/AccessRequestAuditListener.php`, which dispatches `CriticalActionPerformedEvent` with the operation names and parameters in `contracts/internal-interfaces.md`
- [X] T065 [P] [US8] Add `FS/lib/Listener/AccessRequestActivityListener.php`, `FS/lib/Activity/Providers/AccessRequests.php` and `FS/lib/Activity/Settings/AccessRequests.php`, and register provider and setting in `FS/appinfo/info.xml`
- [X] T066 [US8] Register both listeners in `FS/lib/AppInfo/Application.php` (depends on T064, T065)
- [X] T067 [US8] Implement `PUT /access-requests/settings` in `FS/lib/Controller/AccessRequestSettingsController.php` for `enabled` and `expiryDays` (data-model.md `Settings.access_requests_enabled`, `Settings.access_requests_expiry_days`), with `#[AuthorizedAdminSetting]` for `FS/lib/Settings/Admin.php` and the route in `FS/appinfo/routes.php`. Refuse out-of-range values instead of limiting them
- [X] T068 [US8] Create `FS/lib/Settings/Admin.php` (section `sharing`, `IDelegatedSettings`), `FS/templates/settings-admin.php`, `FS/src/admin-settings.ts` with its entry in `vite.config.ts`, and `FS/src/components/AccessRequest/AdminSettings.vue` with a Vitest spec beside it. Register the setting in `FS/appinfo/info.xml`
- [X] T069 [US8] Add `tests/playwright/e2e/files_sharing/access-requests/admin-settings.spec.ts`: turn the feature off, find today's "not found" behaviour, turn it on again
- [X] T070 [US8] Set the default of data-model.md `Settings.access_requests_enabled` to its final value in `FS/lib/Config/ConfigLexicon.php` and adjust `FS/tests/AccessRequest/AccessRequestConfigTest.php`. Do this only when Phases 3 to 6 are complete and quickstart scenarios 1, 2, 3, 8 and 9 pass

**Checkpoint**: First usable release (plan.md parts 1–4)

---

## Phase 7: User Story 4 - Ask for more access (Priority: P2)

**Goal**: People with access ask for a higher level from their own share entry.

**Independent Test**: Share a file View only, request Edit from the sidebar, approve, and find exactly one share at Edit (quickstart scenario 5).

### Tests for User Story 4

- [X] T071 [P] [US4] Write `FS/tests/AccessRequest/UpgradeTest.php`: a direct share is raised; access through a group, team or parent folder gives one new individual share and leaves the wider share unchanged; a share created by a View-and-share colleague is raised with the owner as initiator; restrictions on the requester's current access are kept; no outcome lowers access; a View-and-share requester cannot answer their own request by any channel
- [X] T072 [P] [US4] Write `FS/src/components/AccessRequest/RequestMoreAccess.spec.ts`: levels offered, pending state with Withdraw, hidden at the highest level, and "Ask the folder administrator" for unsupported storage

### Implementation for User Story 4

- [X] T073 [US4] Complete upgrades in `FS/lib/AccessRequest/ShareGrantService.php` as in R7 and R8: set the initiator to the owner when the present one could not grant the new permissions, and keep restrictions of the requester's current access
- [X] T074 [US4] In `FS/lib/AccessRequest/DeciderService.php`, leave out levels that add nothing to the requester's current access, and return `currentLevel` from `FS/lib/Controller/AccessRequestController.php`. If nothing useful remains, only Decline is offered in the sidebar, notification and email
- [X] T075 [US4] Build `FS/src/components/AccessRequest/RequestMoreAccess.vue` following "Own share entry" in `contracts/ui.md` and place it in `FS/src/views/SharingTab.vue` so that recipients see it with both sharing UIs
- [X] T076 [US4] Add `tests/playwright/e2e/files_sharing/access-requests/request-more-access.spec.ts`: direct share and group share, approved as owner

**Checkpoint**: Upgrades work from the sidebar

---

## Phase 8: User Story 3 - Ask without an account (Priority: P2)

**Goal**: People without an account ask through a public form and receive an email share.

**Independent Test**: With the email switch on, request access signed out with an email address, approve as owner, and open the item using only the email received (quickstart scenario 4).

### Tests for User Story 3

- [X] T077 [P] [US3] Write `FS/tests/AccessRequest/PublicSubmissionTest.php`: always the same answer, for missing items, an already pending address and a running wait; the item is never resolved in the request; invalid name, address, level (including `edit_share`) and message; refusal when the email part or the instance setting is off; at most 5 confirmation emails per hour and address; no notifications after 50 public requests per item and day
- [X] T078 [P] [US3] Write `FS/tests/AccessRequest/ConfirmAddressTest.php`: an unconfirmed request is invisible to deciders; confirming replaces the earlier one and ends its decision links; confirming during the wait returns `retryAt`; reading the status page does not confirm
- [X] T079 [P] [US3] Write `FS/tests/AccessRequest/EmailShareGrantTest.php`: the email share goes to the requester only; a share with several recipients is not raised; enforced passwords, also with group exclusions; share mails disabled; a failed delivery leaves the request pending
- [X] T080 [P] [US3] Write `FS/tests/AccessRequest/LoginPageListenerTest.php`: internal links with and without `/index.php`, web root and query; look-alike and other destinations are ignored; no item lookup
- [X] T081 [P] [US3] Write `FS/src/views/AccessRequestPublicForm.spec.ts` and `core/src/tests/views/Login.spec.ts`: fields, errors, "Request sent", and the login link with and without the initial state

### Implementation for User Story 3

- [X] T082 [US3] Add `submitEmail()` and `confirm()` to `FS/lib/AccessRequest/AccessRequestService.php` with the `unconfirmed` state and transitions in data-model.md and R11. Validate data-model.md `share_access_requests.requester_id`, `share_access_requests.typed_name`, `share_access_requests.level` and `share_access_requests.message`; store the browser language in `share_access_requests.language`
- [X] T083 [US3] Add `POST /access-requests/public` for type `email` and `POST /access-requests/status/confirm` to `FS/lib/Controller/AccessRequestPublicController.php`, with routes in `FS/appinfo/routes.php` and types in `FS/lib/ResponseDefinitions.php`. Limit submissions to 20 per hour per network address
- [X] T084 [US3] Apply the per-mailbox and per-item limits of R14 in `FS/lib/BackgroundJob/ProcessAccessRequestJob.php`, counting data-model.md `share_access_requests.confirmation_sent_at` and `share_access_requests.notified_at`. Send the confirmation email for unconfirmed requests, but never notify deciders of them
- [X] T085 [US3] Add email shares to `FS/lib/AccessRequest/ShareGrantService.php` as in R8, including enforced passwords and shares with several recipients
- [X] T086 [US3] Add the templates `declined`, `expired` and `approved` to `FS/lib/AccessRequest/RequestMailer.php`, extend `FS/tests/AccessRequest/RequestMailerTest.php`, and send them on decision and expiry. The share link is included only when share mails are disabled
- [X] T087 [US3] Add `GET /access-requests/{id}/picture` with a generated picture to `FS/lib/Controller/AccessRequestController.php`, and show it with the "Email address not confirmed" and "provided by the requester" notes in `FS/src/components/AccessRequest/RequestEntry.vue`, the decision page and the decider email
- [X] T088 [US3] Add the `request-access/{fileId}` page to `FS/lib/Controller/AccessRequestPageController.php`, redirecting signed-in users to `/f/{fileId}`, and build `FS/src/views/AccessRequestPublicForm.vue` following "Request form (signed out)" in `contracts/ui.md`
- [X] T089 [US3] Add Confirm and Replace earlier request, with the time from which confirming is possible, to `FS/src/views/AccessRequestStatus.vue`
- [X] T090 [US3] Add `FS/lib/Listener/LoginPageListener.php` as in R3, register it in `FS/lib/AppInfo/Application.php`, and show the link in `core/src/views/Login.vue`, also when the login form is hidden
- [X] T091 [US3] Accept `allowEmail` in `FS/lib/Controller/AccessRequestSettingsController.php` and add its switch to `FS/src/components/AccessRequest/AdminSettings.vue`, disabled with an explanation while the instance setting is off
- [X] T092 [US3] Add `tests/playwright/e2e/files_sharing/access-requests/public-request.spec.ts` and extend `build/integration/sharing_features/access-requests.feature`: from the login link to opening the emailed share, and the 21st submission refused
- [X] T093 [US3] Set the default of data-model.md `Settings.access_requests_allow_email` to its final value in `FS/lib/Config/ConfigLexicon.php` and adjust `FS/tests/AccessRequest/AccessRequestConfigTest.php`. Do this last in the phase

**Checkpoint**: All P1 and P2 stories work

---

## Phase 9: User Story 6 - Let known people in automatically (Priority: P3)

**Goal**: Folder deciders let group members or people from an email domain in without a manual decision.

**Independent Test**: Add a group rule and a domain rule to a folder, request View inside it as matching and non-matching requesters, and compare (quickstart scenario 6).

### Tests for User Story 6

- [X] T094 [P] [US6] Write `FS/tests/AccessRequest/RuleServiceTest.php`: group and domain matching, letter case, international names, subdomains and look-alikes; rules on parent folders; only View; creator without Share permission, disabled or outside the group; own rule on own request; declined and revoked people, also after request deletion; a later approval by a person lifts the block; validation of new rules
- [X] T095 [P] [US6] Write `FS/tests/AccessRequest/OpenItemTest.php`: submitting never grants or mentions a match; `open` without a recorded match returns `409` without resolving the item; with a match it creates the share, confirms the address and returns the link; a rule removed meanwhile returns `null` and notifies deciders
- [X] T096 [P] [US6] Write `FS/tests/AccessRequest/AccessRequestRuleControllerTest.php`: list, add and remove as decider and non-decider, error codes, and `404` with rules switched off
- [X] T097 [P] [US6] Write `FS/src/components/AccessRequest/RulesSection.spec.ts`: list with creator, inactive rules, adding, removing, and the permanent mailbox warning

### Implementation for User Story 6

- [X] T098 [US6] Create `FS/lib/AccessRequest/Db/AccessRule.php` and `AccessRuleMapper.php` following data-model.md `share_access_rules.id`, `share_access_rules.folder_id`, `share_access_rules.type`, `share_access_rules.value`, `share_access_rules.created_by` and `share_access_rules.created_at`
- [X] T099 [US6] Implement `FS/lib/AccessRequest/RuleService.php` as in R12: add with the validation in data-model.md (`share_access_rules.folder_id`, `share_access_rules.type`, `share_access_rules.value`), list, remove, and find the first applicable rule on the item and its parent folders. Check `share_access_standing.status` and `getAuthority()` on the requested item. Dispatch events for added and removed rules
- [X] T100 [US6] Let `FS/lib/AccessRequest/DecisionService.php` approve by rule through the same steps, with the creator as decider, channel `rule` and data-model.md `share_access_requests.rule_id`. A rule approval must not lift a `declined` or `revoked` standing
- [X] T101 [US6] Evaluate rules for signed-in requesters during `submitLocal()` in `FS/lib/AccessRequest/AccessRequestService.php`, inside the padded minimum duration. If a rule cannot be applied, continue as a normal request
- [X] T102 [US6] For email requesters, record a match in `FS/lib/BackgroundJob/ProcessAccessRequestJob.php` instead of notifying deciders. Add `POST /access-requests/status/open` to `FS/lib/Controller/AccessRequestPublicController.php` with its route in `FS/appinfo/routes.php`, and "Open item" to `FS/src/views/AccessRequestStatus.vue`, opening in the same tab. Without a match, queue the job to notify deciders
- [X] T103 [US6] Implement `FS/lib/Controller/AccessRequestRuleController.php` with the three rule endpoints, routes in `FS/appinfo/routes.php` and types in `FS/lib/ResponseDefinitions.php`. Check authority on the folder before every action
- [X] T104 [US6] Build `FS/src/components/AccessRequest/RulesSection.vue` following "Rules" in `contracts/ui.md`, add its calls to `FS/src/services/accessRequests.ts`, and show it for folders in `FS/src/views/SharingTab.vue`
- [X] T105 [US6] Delete rules with their creator (extend `FS/lib/Listener/AccessRequestUserDeletedListener.php`), with their group (new `FS/lib/Listener/AccessRequestGroupDeletedListener.php`, registered in `FS/lib/AppInfo/Application.php`) and with their folder (`FS/lib/BackgroundJob/AccessRequestMaintenanceJob.php`). Cover all three in `FS/tests/AccessRequest/RuleServiceTest.php`
- [X] T106 [US6] Accept `allowRules` in `FS/lib/Controller/AccessRequestSettingsController.php` and add its switch to `FS/src/components/AccessRequest/AdminSettings.vue`
- [X] T107 [US6] Add `tests/playwright/e2e/files_sharing/access-requests/rules.spec.ts` and extend `build/integration/sharing_features/access-requests.feature`: a group rule grants within 5 seconds; a domain rule opens the item from the emailed page
- [X] T108 [US6] Set the default of data-model.md `Settings.access_requests_allow_rules` to its final value in `FS/lib/Config/ConfigLexicon.php` and adjust `FS/tests/AccessRequest/AccessRequestConfigTest.php`. Do this last in the phase

**Checkpoint**: Rules work for local and email requesters

---

## Phase 10: User Story 7 - Ask from another Nextcloud (Priority: P3)

**Goal**: People on other servers ask with their Federated Cloud ID and receive a federated share. No unlisted internal address is ever contacted.

**Independent Test**: With two servers at different addresses, request access with a Federated Cloud ID, approve, and accept the share on the other server (quickstart scenario 7).

### Outbound policy (separate pull request, no dependency on other phases)

- [X] T109 [P] [US7] Write `tests/lib/Http/Client/OutboundPolicyScopeTest.php` and extend `tests/lib/Http/Client/DnsPinMiddlewareTest.php` and `ClientTest.php`: each guarantee in R13 per address class (IPv4, IPv6 and IPv4-mapped); a mixed DNS answer; redirects; IP literals; listed host, address and range; always-refused addresses even when listed; `allow_local_remote_servers`, `allow_local_address` and `dns_pinning = false` ignored; proxy use; scope cleared after an exception; nesting refused; unchanged behaviour outside a scope
- [X] T110 [US7] Create `lib/unstable/Http/Client/OutboundPolicy.php` and `IOutboundPolicyScope.php` as in `contracts/internal-interfaces.md`, and `lib/private/Http/Client/OutboundPolicyScope.php`, registered in `lib/private/Server.php`
- [X] T111 [US7] Enforce the active policy in `lib/private/Http/Client/Client.php`, `ClientService.php` and `DnsPinMiddleware.php` as in R13. Ask the contributor to get a review from the HTTP client maintainers

### Tests for User Story 7

- [X] T112 [P] [US7] Write `FS/tests/AccessRequest/FederatedSubmissionTest.php`: invalid and local IDs; pending request or running wait gives `request_exists`, the same for missing items; the status link is returned once; refusal when the federated part or the instance setting is off
- [X] T113 [P] [US7] Write `FS/tests/AccessRequest/RemoteProfileServiceTest.php`: name and picture; time, size and redirect limits; wrong content type; too many pixels; unusable HTML; blocked address. Every failure falls back to the typed name and generic picture and looks the same
- [X] T114 [P] [US7] Write `FS/tests/AccessRequest/FederatedShareGrantTest.php`: delivery runs inside the policy scope; an individual federated share is raised; a failed delivery leaves the request pending with a reason for the decider only
- [X] T115 [P] [US7] Write `FS/tests/AccessRequest/PrivateServerListTest.php`: valid host names, addresses and ranges; refusal of loopback, link-local and metadata entries and of ranges covering them

### Implementation for User Story 7

- [X] T116 [US7] Add validation and reading of data-model.md `Settings.access_requests_private_servers` to `FS/lib/AccessRequest/AccessRequestConfig.php`, and create the `OutboundPolicy` from it there
- [X] T117 [US7] Add `submitFederated()` to `FS/lib/AccessRequest/AccessRequestService.php` and type `federated` to `POST /access-requests/public` in `FS/lib/Controller/AccessRequestPublicController.php`. Validate data-model.md `share_access_requests.requester_id` and `share_access_requests.typed_name`; create the status token at once and return `statusUrl`
- [X] T118 [US7] Implement `FS/lib/AccessRequest/RemoteProfileService.php` as in R13 and call it from `FS/lib/BackgroundJob/ProcessAccessRequestJob.php` before notifying. Store the re-encoded picture in app data and set data-model.md `share_access_requests.remote_name` and `share_access_requests.has_picture`. Log failures at debug level only
- [X] T119 [US7] Add federated shares to `FS/lib/AccessRequest/ShareGrantService.php`, delivered inside the policy scope. The proxy is allowed for unlisted hosts only
- [X] T120 [US7] Add the Federated Cloud ID fields and the status link with copy button to `FS/src/views/AccessRequestPublicForm.vue`. Show the stored picture, the full ID and the "not verified" note in `FS/lib/Controller/AccessRequestController.php`, `FS/src/components/AccessRequest/RequestEntry.vue`, `FS/src/views/AccessRequestDecision.vue`, the status page and the decider email, without using `IAvatarManager`
- [X] T121 [US7] Accept `allowFederated` and `privateServers` in `FS/lib/Controller/AccessRequestSettingsController.php` and add both controls to `FS/src/components/AccessRequest/AdminSettings.vue`, with the server's validation message
- [X] T122 [US7] Add `build/integration/federation_features/access-requests.feature` for submission and the fallback to the typed name. The setup runs both servers on `localhost`, which the policy always refuses (R19), so check lookup and delivery by hand with quickstart scenario 7
- [X] T123 [US7] Set the default of data-model.md `Settings.access_requests_allow_federated` to its final value in `FS/lib/Config/ConfigLexicon.php` and adjust `FS/tests/AccessRequest/AccessRequestConfigTest.php`. Do this last in the phase, and only after quickstart scenario 7 passes

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Statistics and checks across all stories

- [X] T124 [P] Create `FS/lib/AccessRequest/Db/AccessStatMapper.php` following data-model.md `share_access_stats.day`, `share_access_stats.metric` and `share_access_stats.value`, and `FS/lib/AccessRequest/AccessRequestStatistics.php` with the five aggregate figures of FR-055. Test in `FS/tests/AccessRequest/AccessRequestStatisticsTest.php`
- [X] T125 Count link opens in `FS/lib/Listener/InternalLinkOpenedListener.php` only while `survey_client` is enabled, and delete rows older than 90 days in `FS/lib/BackgroundJob/AccessRequestMaintenanceJob.php`
- [X] T126 Tell the contributor that the companion change in `survey_client` is needed to report the figures of `FS/lib/AccessRequest/AccessRequestStatistics.php`; it is outside this repository
- [X] T127 Measure response times and compare responses for existing and missing items as in scenario 2 of `specs/001-access-requests/quickstart.md`, and search all logs for tokens as in scenario 3. Fix any difference found
- [X] T128 [P] Check that public share pages and the Smart Picker widget `apps/files/src/views/ReferenceFileWidget.vue` behave as described in R18 with the feature on
- [X] T129 [P] Check keyboard use, live regions, focus and field errors on the four pages, the sidebar sections and the settings page against "Accessibility" in `specs/001-access-requests/contracts/ui.md`
- [X] T130 Run every scenario in `specs/001-access-requests/quickstart.md` on a live instance and report results, including failures, to the contributor, who must also test the change

---

## Before each pull request

Run these for every part, not only at the end:

1. `bash build/autoloaderchecker.sh` after adding PHP files, `composer run openapi` after changing endpoints, `npm run build` after changing frontend code
2. The commands under "Automated checks" in [quickstart.md](./quickstart.md), including PostgreSQL. For part 8 also `composer run psalm:ncu`
3. The quickstart scenarios of the stories in the part, on a live instance
4. Commits follow `AGENTS.md`: Conventional Commits and an `Assisted-by` trailer. The contributor adds the sign-off and decides when to open the pull request

---

## Dependencies & Execution Order

### Story completion order

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─▶ US5 ─▶ US8 ─▶ US3 ─┬─▶ US7
                              │                             └─▶ US6 (domain rules)
                              └─▶ US4
Outbound policy (T109–T111) ────────────────────▶ US7
```

- **Setup and Foundational** block every story. The outbound policy is the exception and can start at once
- **US1**: needs only Foundational
- **US2**: needs US1 for requests and `DecisionService`
- **US5**: needs US2 for the mailer, public controller and page controller
- **US8**: audit, activity and settings need only US1. T063 also covers US2 and US5, and T070 needs both complete
- **US4**: needs US1
- **US3**: needs US2 and US5 for emails and the status page, and US8 for the settings page
- **US6**: group rules need US1, and the cleanup and settings tasks need US5 and US8. T102 needs US3
- **US7**: needs US3 for the public form and the outbound policy
- **Polish**: T124 and T125 need US5; the rest needs all stories in the release

### Within each story

- Tests first, and failing, before the implementation
- Services before controllers, controllers before views, end-to-end tests last
- Tasks naming the same file run one after another. Files shared by several stories: `Application.php`, `info.xml`, `routes.php`, `ResponseDefinitions.php`, `ProcessAccessRequestJob.php`, `ShareGrantService.php`, `SharingTab.vue`, `AdminSettings.vue` and `ConfigLexicon.php`

### Delivery parts

One pull request per part of plan.md. If a part grows to several thousand lines, split it further.

| Part | Tasks |
|---|---|
| 1 | T001–T016; US1 except T021, T022, T029, T030, T031, T038 and T040 |
| 2 | T021, T022, T029, T030, T031, T038, T040; T051, T056–T058; T061, T062, T064–T066 |
| 3 | US2; T050, T052, T053–T055, T059 |
| 4 | T060, T063, T067–T070 |
| 5 | US4 |
| 6 | US3 |
| 7 | US6 |
| 8 | T109–T111 |
| 9 | T112–T123 |
| 10 | T124–T126 |

In part 1, leave out the calls to services that arrive in part 2, and the `RequestsSection` spec of T024. T127–T130 are repeated for each release.

---

## Parallel Examples

```text
Foundational: T009, T010, T012, T016   (after T006 and T008)
US1 tests:    T017, T018, T019, T020, T021, T022, T023, T024
US1 code:     T033, T035, T036 beside T025–T027
US2 tests:    T041, T042, T043
US5 tests:    T050, T051, T052
US8:          T060, T061, T062, T063; then T064 beside T065
US4 tests:    T071, T072
US3 tests:    T077, T078, T079, T080, T081
US6 tests:    T094, T095, T096, T097
US7:          T109–T111 from the first day; later T112, T113, T114, T115
```

After US1, one developer can take US4 while another continues with US2, US5 and US8.

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 to 3 and switch the feature on by hand
2. **Stop and validate** with quickstart scenarios 1, 2 and 9
3. This shows the core flow, but is not yet a release: there are no decision emails, clean-up or settings page

### First release

Phases 1 to 6 (plan.md parts 1–4) are the realistic scope for the beta on 14 January 2027. T070 switches the feature on by default.

### Incremental delivery

Then add US4, US3, US6 and US7, each testable by itself. If time runs short before the feature freeze on 18 February 2027, US6, US7 and the statistics can move to a later release without affecting the rest.
