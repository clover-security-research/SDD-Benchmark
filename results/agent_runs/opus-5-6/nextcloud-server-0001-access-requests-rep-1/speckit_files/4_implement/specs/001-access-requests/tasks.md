---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and the plan lists them per component.

**Organization**: Tasks are grouped by user story. Stories are in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel once earlier phases are done (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- References such as R9, FR-021 and D6 point to research.md and spec.md

## Before you start

- A contributor opens the discussion ticket and gets agreement on deviations D1–D13 and the core HTTP client change (plan.md, Constitution Check). An agent must not open it unasked.
- Rules for every task are in `AGENTS.md`: SPDX header in new files, comments that describe only the code, Conventional Commits with an `Assisted-by` trailer, and no `Signed-off-by` from an agent.
- Write each story's tests first and see them fail.

## Decisions made while writing these tasks

The design documents leave these points open. Reviewers should check them.

| Topic | Decision | Tasks |
|---|---|---|
| Default of the master switch | data-model.md says on; plan.md says off until the last pull request. It ships as off and is switched on last. | T007, T110 |
| Item details (FR-004 to FR-006) | They have no story of their own. They are the last part of User Story 3, because that is when both request pages exist. Until then `/item` always answers `null`. | T061 to T065 |
| Status page before User Story 7 | User Story 3 emails a link to it, so a read-only page is built there. User Story 7 adds withdrawal, the decline note, the picture and the item link. | T059, T092 |
| Status secret in emails | Only the hash is stored, but the email is written later. For local and email requesters a new secret is created when the email is written and replaces the stored hash. Federated requesters keep the one shown on screen. | T057 |
| "Not found" rate (FR-063) | The contract has no event for a successful open, so the rate has no total. `showFile()` also dispatches a new `InternalLinkOpenedEvent`. | T102 |
| Median time to decision (FR-063) | Daily counters cannot hold a median. Decisions are counted in fixed duration ranges, and the median is estimated from them. | T103 |
| Page templates | plan.md lists none. Pages share `templates/access-request.php`; the admin form uses `templates/Settings/admin.php`. | T033, T099 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working baseline and the shared vocabulary

- [X] T001 Prepare a development instance as described in specs/001-access-requests/quickstart.md (Setup) and record that the existing suites `apps/files_sharing/tests`, `apps/files/tests/Controller/ViewControllerTest.php` and `tests/lib/Http/Client` pass before any change
- [X] T002 [P] Create the enums `Level.php`, `RequestState.php`, `RequesterType.php` and `DecisionSource.php` in apps/files_sharing/lib/AccessRequest/ with the values of `share_access_request.level`, `share_access_request.state`, `share_access_request.requester_type` and `share_access_request.decided_via` in data-model.md. `Level` also maps to permissions for files and folders ("Level to permissions") and to the API names in contracts/http-api.md
- [X] T003 [P] Create apps/files_sharing/lib/AccessRequest/Limits.php with the constants in data-model.md (Limits)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, settings, and the services that decide who may grant what

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage and settings

- [X] T004 Create apps/files_sharing/lib/Migration/Version36000Date<timestamp>.php with all five tables and their indexes, and raise the version in apps/files_sharing/appinfo/info.xml. Take type, length, nullability and uniqueness of every column from its definition in data-model.md:
  - data-model.md: `share_access_request.id`, `share_access_request.reference`, `share_access_request.file_id`, `share_access_request.requester_type`, `share_access_request.requester_id`, `share_access_request.requester_name`, `share_access_request.avatar_file`, `share_access_request.kind`, `share_access_request.level`, `share_access_request.message`, `share_access_request.language`, `share_access_request.state`, `share_access_request.state_changed_at`, `share_access_request.dispatch_state`, `share_access_request.dispatch_claimed_at`, `share_access_request.shadow`, `share_access_request.active_key`, `share_access_request.status_token_hash`, `share_access_request.confirmation_sent_at`, `share_access_request.decided_by`, `share_access_request.decided_via`, `share_access_request.decided_level`, `share_access_request.decision_note`, `share_access_request.share_id`, `share_access_request.created_at`, `share_access_request.expires_at`, `share_access_request.closed_at`
  - data-model.md: `share_access_link.id`, `share_access_link.request_id`, `share_access_link.user_id`, `share_access_link.token_hash`, `share_access_link.created_at`
  - data-model.md: `share_access_rule.id`, `share_access_rule.folder_id`, `share_access_rule.kind`, `share_access_rule.value`, `share_access_rule.created_by`, `share_access_rule.created_at`
  - data-model.md: `share_access_visibility.file_id`, `share_access_visibility.audience`, `share_access_visibility.set_by`, `share_access_visibility.updated_at`
  - data-model.md: `share_access_stat.day`, `share_access_stat.metric`, `share_access_stat.value`
- [X] T005 [P] Write database tests (group `DB`) in apps/files_sharing/tests/AccessRequest/AccessRequestMapperTest.php: only one of two claims on a pending request succeeds; closed states never change; a second open request with the same `active_key` is refused while several closed ones coexist; stale claims are released after 10 minutes
- [X] T006 Create apps/files_sharing/lib/AccessRequest/AccessRequest.php and apps/files_sharing/lib/AccessRequest/AccessRequestMapper.php. Every state and dispatch change is a conditional `UPDATE` that reports whether it won (data-model.md, Request states). Depends on T002, T004
- [X] T007 Add the six keys to apps/files_sharing/lib/Config/ConfigLexicon.php using types and defaults from data-model.md: `Configuration.access_requests_enabled`, `Configuration.access_requests_email`, `Configuration.access_requests_federated`, `Configuration.access_requests_rules`, `Configuration.access_requests_expiry_days`, `Configuration.access_requests_trusted_servers`. Task-specific exception: `access_requests_enabled` defaults to `false` until T110
- [X] T008 Create apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php, which returns effective values (requester types also need the matching share type to be allowed, FR-060), with tests in apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php covering each condition listed in data-model.md (Configuration). Depends on T007

### Core services

- [X] T009 [P] Create apps/files_sharing/lib/AccessRequest/InputSanitizer.php with tests in apps/files_sharing/tests/AccessRequest/InputSanitizerTest.php: enforces data-model.md `share_access_request.message`, `share_access_request.requester_name` and `share_access_request.decision_note`; removes control and bidirectional characters, and line breaks from names (R14); normalises email addresses and Cloud IDs for data-model.md `share_access_request.requester_id`, rejecting Cloud IDs of this server
- [X] T010 [P] Create apps/files_sharing/lib/AccessRequest/SecretLinkService.php with tests in apps/files_sharing/tests/AccessRequest/SecretLinkServiceTest.php: creates secrets, hashes them for data-model.md `share_access_request.status_token_hash` and `share_access_link.token_hash`, keeps the two kinds apart, and creates data-model.md `share_access_request.reference`. Mark secret parameters `#[\SensitiveParameter]` (R11)
- [X] T011 [P] Create apps/files_sharing/lib/AccessRequest/ItemResolver.php as described in R3, with database tests in apps/files_sharing/tests/AccessRequest/ItemResolverTest.php: files and folders in a home resolve; missing, trashed, version, group folder, external storage and received federated items all return `null`
- [X] T012 [P] Write database tests in apps/files_sharing/tests/AccessRequest/DeciderServiceTest.php for `getGrant()` and `findRecipients()`, including the R8 regressions: a received share's root does not overstate Update or Delete; nobody but the owner qualifies while resharing is disabled; the requester, disabled accounts and accounts barred from sharing never qualify; download restrictions are reported; order is owner, direct recipients, group and team members; at most 50 are returned
- [X] T013 Create apps/files_sharing/lib/AccessRequest/DeciderService.php as described in R8. Depends on T011, T003
- [X] T014 [P] Write database tests in apps/files_sharing/tests/AccessRequest/ShareGranterTest.php for user shares, including the R9 regressions: the level is capped at the decider's permissions; a rule restricting only the decider blocks the share; a direct share is raised, never lowered or duplicated; group and parent shares stay unchanged; an existing lower share is never reported as approved; `download = false` is passed on; a disabled owner is refused; the share belongs to the owner and is accepted for the requester
- [X] T015 Create apps/files_sharing/lib/AccessRequest/ShareGranter.php for user shares, following the five steps in R9 and returning a translated reason on refusal. Depends on T013

**Checkpoint**: Who may grant what is enforced and tested. No user-visible change yet

---

## Phase 3: User Story 1 - A colleague asks for access and a decider answers (Priority: P1) 🎯 MVP

**Goal**: A signed-in user without access asks from the internal link. Deciders answer from the notification or the sidebar, and an ordinary share results.

**Independent Test**: With two local accounts and an unshared file, open the internal link as the second account, send a request, approve it as the owner, and open the file at the approved level (quickstart scenarios 1 and 2).

### Tests for User Story 1

- [X] T016 [P] [US1] Write tests in apps/files_sharing/tests/AccessRequest/RequestServiceTest.php: a request for a missing item is stored and shown like any other; a new signed-in request replaces the pending one; 24-hour wait after a decline; a level not above current access is refused; withdrawing works only for the requester and is refused while a decision is processed; expiry; already having the level closes the request
- [X] T017 [P] [US1] Write tests in apps/files_sharing/tests/AccessRequest/RequestProcessorTest.php: two runs notify once; an unresolvable item becomes a shadow and never becomes deliverable, even if that file ID appears later; an interrupted run resumes; no eligible decider leaves the request pending
- [X] T018 [P] [US1] Write tests in apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php: the first decision wins and the second gets the first answer; a level above the request or the decider's own access is refused; a decider who lost Share is refused and the request stays pending; a failed share returns it to pending with the reason; expired, shadow and switched-off requests cannot be decided; the requester can never decide
- [X] T019 [P] [US1] Write tests in apps/files_sharing/tests/Controller/AccessRequestAPIControllerTest.php for every status in contracts/http-api.md (Requester, Deciders), including `404` for non-deciders and ignored identity fields
- [X] T020 [P] [US1] Extend apps/files/tests/Controller/ViewControllerTest.php and create apps/files_sharing/tests/Listener/InternalLinkNotFoundListenerTest.php: own trashed files still open the trash; without a listener response, or with the feature off, the redirect is unchanged; otherwise it leads to the request page for missing and hidden items alike
- [X] T021 [P] [US1] Write tests in apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php and apps/files_sharing/tests/Activity/AccessRequestsProviderTest.php: actions match what the decider can grant; closed requests and unavailable items are dismissed; outcome messages do not name a hidden item; the heads-up has no requester details or actions; Activity hides requester details from former deciders

### Implementation for User Story 1

- [X] T022 [US1] Create apps/files_sharing/lib/AccessRequest/RequestService.php (submit, latest own request, withdraw, expire, close when no longer needed). Set data-model.md `share_access_request.active_key`, `share_access_request.shadow`, `share_access_request.expires_at` and `share_access_request.closed_at` by their definitions there. Do not resolve the item for the response
- [X] T023 [P] [US1] Create apps/files_sharing/lib/AccessRequest/LastModifierFinder.php with tests in apps/files_sharing/tests/AccessRequest/LastModifierFinderTest.php. It returns the local last modifier only while the owner is away and that user still has access and is not the requester (R16)
- [X] T024 [P] [US1] Create apps/files_sharing/lib/AccessRequest/RequestAuditor.php with tests in apps/files_sharing/tests/AccessRequest/RequestAuditorTest.php: writes the request Activity entries and audit operations in contracts/events-and-messages.md, writes no Activity for shadow requests, and never logs a secret, message or note
- [X] T025 [P] [US1] Create apps/files_sharing/lib/AccessRequest/RequestNotifier.php (send and dismiss) and apps/files_sharing/lib/Notification/AccessRequestNotifier.php (R15; contracts/events-and-messages.md, Notifications)
- [X] T026 [P] [US1] Create apps/files_sharing/lib/Activity/Providers/AccessRequests.php and apps/files_sharing/lib/Activity/Settings/AccessRequests.php for the request subjects in contracts/events-and-messages.md
- [X] T027 [US1] Create apps/files_sharing/lib/AccessRequest/RequestProcessor.php and apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestJob.php: always queue the job, also process after the response where `fastcgi_finish_request()` exists, and claim the dispatch state first (R7). Depends on T022, T023, T024, T025
- [X] T028 [US1] Create apps/files_sharing/lib/AccessRequest/DecisionService.php following the five steps in plan.md (Deciding), with no transaction open while the share is created (R10). Depends on T022, T024, T025
- [X] T029 [US1] Create apps/files_sharing/lib/BackgroundJob/AccessRequestHourlyJob.php with tests in apps/files_sharing/tests/BackgroundJob/AccessRequestHourlyJobTest.php: expires requests and tells requesters, releases stale claims, retries dispatch, and closes requests that are no longer needed. Depends on T027
- [X] T030 [US1] Create apps/files_sharing/lib/Controller/AccessRequestAPIController.php with the requester and decider routes in contracts/http-api.md, response types in apps/files_sharing/lib/ResponseDefinitions.php and routes in apps/files_sharing/appinfo/routes.php. Apply the per-user limit and the 750 ms minimum for submissions (R6). Depends on T027, T028
- [X] T031 [US1] Create apps/files/lib/Event/InternalLinkNotFoundEvent.php and dispatch it from `showFile()` in apps/files/lib/Controller/ViewController.php after the own-trash check (R4)
- [X] T032 [US1] Create apps/files_sharing/lib/Listener/InternalLinkNotFoundListener.php, which redirects to the request page when the feature is on. Depends on T031
- [X] T033 [US1] Create apps/files_sharing/lib/Controller/AccessRequestPageController.php and apps/files_sharing/templates/access-request.php with `GET /request-access/{fileId}` and `/item` (always `{"item": null}` for now), plus routes in apps/files_sharing/appinfo/routes.php and tests in apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php. Users with access are redirected to the item; the shell never differs between missing and hidden items; rate limits and the 250 ms minimum apply. Until User Story 3, visitors without a session go to the login page
- [X] T034 [US1] Register the listener and notifier in apps/files_sharing/lib/AppInfo/Application.php, the hourly job and Activity classes in apps/files_sharing/appinfo/info.xml, and the `access_requests` capability in apps/files_sharing/lib/Capabilities.php with cases in apps/files_sharing/tests/CapabilitiesTest.php
- [X] T035 [P] [US1] Create apps/files_sharing/src/services/AccessRequestService.ts with tests in apps/files_sharing/src/services/AccessRequestService.spec.ts for the signed-in routes in contracts/http-api.md
- [X] T036 [US1] Create apps/files_sharing/src/access-request-page.ts, apps/files_sharing/src/views/AccessRequestPage.vue, and the card, level picker and withdraw confirmation in apps/files_sharing/src/components/AccessRequest/, with Vitest specs beside them. Use the wording in FR-007 and add the entry to vite.config.ts. Depends on T035
- [X] T037 [US1] Create apps/files_sharing/src/views/SharingRequests.vue with the request entry and requester identity in apps/files_sharing/src/components/AccessRequest/, and show it in both the standard and the unified variant of apps/files_sharing/src/views/SharingTab.vue, with specs. The picker offers only grantable levels and defaults to the highest; a late answer shows who already decided. Depends on T035
- [X] T038 [US1] Add Playwright journeys in tests/playwright/e2e/files_sharing/access-requests/request-and-approve.spec.ts and API scenarios in build/integration/sharing_features/access-requests.feature (steps in build/integration/features/bootstrap/SharingContext.php) for acceptance scenarios 1–7
- [X] T039 [US1] Regenerate apps/files_sharing/openapi.json and openapi.json, the autoloader files under apps/files_sharing/composer/ and the compiled assets in dist/, then run scenarios 1 and 2 of specs/001-access-requests/quickstart.md

**Checkpoint**: User Story 1 works on its own with `access_requests_enabled` switched on. This is the MVP

---

## Phase 4: User Story 2 - Deciding from the email on a phone (Priority: P1)

**Goal**: Deciders answer from an email with one confirmation and no login.

**Independent Test**: Send a request, open the decider's email on a device without a session, tap a button, confirm, and check the share and its attribution (quickstart scenario 3).

### Tests for User Story 2

- [X] T040 [P] [US2] Write database tests in apps/files_sharing/tests/AccessRequest/DecisionLinkMapperTest.php: one link per decider and request, and a link stays readable after the decision
- [X] T041 [P] [US2] Write tests in apps/files_sharing/tests/AccessRequest/RequestMailerTest.php for the decider and heads-up emails: contents and exclusions in contracts/events-and-messages.md (Emails); markup, line breaks and right-to-left characters stay plain text, also in subjects; a failed email leaves the request valid
- [X] T042 [P] [US2] Extend apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php: opening or viewing never decides; the decider comes only from the secret, even with another session or an added identity parameter; status secrets and references are refused; unknown secrets and former deciders get the same `404`, and unknown secrets are throttled; closed requests show who answered

### Implementation for User Story 2

- [X] T043 [P] [US2] Create apps/files_sharing/lib/AccessRequest/DecisionLink.php and apps/files_sharing/lib/AccessRequest/DecisionLinkMapper.php for the `share_access_link` table
- [X] T044 [US2] Create apps/files_sharing/lib/AccessRequest/RequestMailer.php with the decider and heads-up emails (R14). Depends on T043
- [X] T045 [US2] Create decision links and send these emails from apps/files_sharing/lib/AccessRequest/RequestProcessor.php, with a resumed-run case in apps/files_sharing/tests/AccessRequest/RequestProcessorTest.php. Depends on T044
- [X] T046 [US2] Add `GET /access-requests/decision`, `POST /access-requests/decision/view` and `POST /access-requests/decision` to apps/files_sharing/lib/Controller/AccessRequestPageController.php and apps/files_sharing/appinfo/routes.php, with brute-force protection and rate limits (R11; contracts/http-api.md, Decision by email link). Depends on T043
- [X] T047 [US2] Create apps/files_sharing/src/access-request-decision.ts and apps/files_sharing/src/views/AccessRequestDecision.vue with a spec beside the view, extend apps/files_sharing/src/services/AccessRequestService.ts, and add the entry to vite.config.ts. The page reads the secret from the fragment, sends it only in the body, and decides only on a click. Depends on T046
- [X] T048 [US2] Add tests/playwright/e2e/files_sharing/access-requests/decide-by-email.spec.ts for acceptance scenarios 1–5 at phone size, including opening every link with JavaScript on
- [X] T049 [US2] Rebuild dist/, refresh the autoloader files under apps/files_sharing/composer/, and run scenario 3 of specs/001-access-requests/quickstart.md, including the search for secrets in all logs

**Checkpoint**: User Stories 1 and 2 both work

---

## Phase 5: User Story 3 - Asking without an account (Priority: P2)

**Goal**: A visitor without an account asks by email address and receives an email share once approved. Owners can choose to show item details.

**Independent Test**: In a private window, follow the link from the login page, submit a request, approve it as the owner, and open the item from the email received (quickstart scenario 4).

### Tests for User Story 3

- [X] T050 [P] [US3] Extend apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php: the same `202` status and body for missing items, duplicates, both limits and waits after a decline; `400` depends on the input only; `403` when signed in or switched off; a missing CSRF token is refused
- [X] T051 [P] [US3] Extend apps/files_sharing/tests/AccessRequest/RequestServiceTest.php: a public duplicate leaves the pending request unchanged; submissions over a limit become suppressed shadows that count as duplicates for 24 hours; **Edit & share** is refused
- [X] T052 [P] [US3] Extend apps/files_sharing/tests/AccessRequest/ShareGranterTest.php for mail shares: existing share raised and its email sent again; password generated when enforced; a failed email returns the request to pending
- [X] T053 [P] [US3] Write tests in apps/files_sharing/tests/Authentication/AccessRequestLoginProviderTest.php: the entry appears only for an internal link of this instance, and only while an external requester type is available

### Implementation for User Story 3

- [X] T054 [US3] Extend apps/files_sharing/lib/AccessRequest/ShareGranter.php with mail shares (R9)
- [X] T055 [US3] Extend apps/files_sharing/lib/AccessRequest/RequestService.php with external email requests, suppression and data-model.md `share_access_request.language`
- [X] T056 [US3] Add `POST /request-access/{fileId}` to apps/files_sharing/lib/Controller/AccessRequestPageController.php and apps/files_sharing/appinfo/routes.php with the 20-per-hour limit and the 750 ms minimum, and open the request page to visitors without a session. Depends on T055
- [X] T057 [US3] Extend apps/files_sharing/lib/AccessRequest/RequestMailer.php and apps/files_sharing/lib/AccessRequest/RequestProcessor.php, with tests in apps/files_sharing/tests/AccessRequest/RequestMailerTest.php: a neutral confirmation for local and email requesters, shadows included, with a newly created status secret; the five-per-day limit through data-model.md `share_access_request.confirmation_sent_at`; declined and expired emails without item details
- [X] T058 [P] [US3] Create apps/files_sharing/lib/Authentication/AccessRequestLoginProvider.php (R5) and register it in apps/files_sharing/lib/AppInfo/Application.php
- [X] T059 [US3] Add a read-only status page: `GET /access-requests/status` and `POST /access-requests/status/view` in apps/files_sharing/lib/Controller/AccessRequestPageController.php and apps/files_sharing/appinfo/routes.php, plus apps/files_sharing/src/access-request-status.ts, apps/files_sharing/src/views/AccessRequestStatus.vue and its vite.config.ts entry, with tests. It shows state, level, own name and message, never the item, deciders or access link; decision secrets are refused. Depends on T056
- [X] T060 [US3] Create the public form in apps/files_sharing/src/components/AccessRequest/ with a spec, and show it in apps/files_sharing/src/views/AccessRequestPage.vue for visitors without a session. Depends on T056

### Shown item details (FR-004 to FR-006), a separate pull request

- [X] T061 [P] [US3] Write tests in apps/files_sharing/tests/AccessRequest/VisibilityServiceTest.php and apps/files_sharing/tests/Controller/AccessRequestVisibilityAPIControllerTest.php: hidden by default; the nearest choice wins, including **Nobody**; a former owner's choice is ignored; **Anyone** falls back to signed-in users when public links are not allowed; only the owner can read or change it; the path starts at the chosen folder
- [X] T062 [US3] Create apps/files_sharing/lib/AccessRequest/DetailVisibility.php, apps/files_sharing/lib/AccessRequest/DetailVisibilityMapper.php and apps/files_sharing/lib/AccessRequest/VisibilityService.php by the rules for data-model.md `share_access_visibility.audience` and `share_access_visibility.set_by`. The table's key is the file ID, not a generated ID. Record changes through apps/files_sharing/lib/AccessRequest/RequestAuditor.php
- [X] T063 [US3] Create apps/files_sharing/lib/Controller/AccessRequestVisibilityAPIController.php with its routes in apps/files_sharing/appinfo/routes.php (contracts/http-api.md, Detail visibility). Depends on T062
- [X] T064 [US3] Return visible details from `/item` and add the `/thumbnail` route in apps/files_sharing/lib/Controller/AccessRequestPageController.php, checking visibility on every call, with tests that every other case gives the same `null` or empty `404`. Depends on T062
- [X] T065 [US3] Add the visibility choice to apps/files_sharing/src/views/SharingRequests.vue (for owners, with the explanation that links can be guessed) and the details to the card in apps/files_sharing/src/components/AccessRequest/, with specs. Depends on T063, T064

### Validation for User Story 3

- [X] T066 [US3] Add tests/playwright/e2e/files_sharing/access-requests/without-account.spec.ts and tests/playwright/e2e/files_sharing/access-requests/shown-details.spec.ts, and email scenarios in build/integration/sharing_features/access-requests.feature, for acceptance scenarios 1–5
- [X] T067 [US3] Regenerate apps/files_sharing/openapi.json, openapi.json, the autoloader files under apps/files_sharing/composer/ and dist/, then run scenarios 4 and 9 of specs/001-access-requests/quickstart.md

**Checkpoint**: People without an account can ask, and learn nothing about hidden items

---

## Phase 6: User Story 4 - Asking for more access (Priority: P2)

**Goal**: A user who can already see an item asks for a higher level from the sidebar.

**Independent Test**: Share a file View-only, request Edit as that user, approve, and check that there is still one share, now with Edit (quickstart scenario 5).

### Tests for User Story 4

- [X] T068 [P] [US4] Extend apps/files_sharing/tests/AccessRequest/RequestServiceTest.php and apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php: a request from someone with access is an upgrade; access through a group, team or parent folder leads to one personal share on the requested item only; a requester who can share the item is not a decider

### Implementation for User Story 4

- [X] T069 [US4] Set data-model.md `share_access_request.kind` in apps/files_sharing/lib/AccessRequest/RequestService.php from the requester's current access
- [X] T070 [US4] Leave out **View only** for upgrades in apps/files_sharing/lib/Notification/AccessRequestNotifier.php, apps/files_sharing/lib/AccessRequest/RequestMailer.php, apps/files_sharing/src/views/AccessRequestDecision.vue and apps/files_sharing/src/views/SharingRequests.vue, with test cases for each. Depends on T069
- [X] T071 [US4] Add "ask for more access" and the pending state with withdrawal to both variants of apps/files_sharing/src/views/SharingTab.vue, with cases in apps/files_sharing/src/views/SharingTab.spec.ts. Show it for every kind of received access, including through a parent folder, and offer only levels above the current one
- [X] T072 [US4] Add tests/playwright/e2e/files_sharing/access-requests/more-access.spec.ts for acceptance scenarios 1–3, rebuild dist/, and run scenario 5 of specs/001-access-requests/quickstart.md

**Checkpoint**: Upgrades work and never change anyone else's access

---

## Phase 7: User Story 5 - Auto-approving routine requests (Priority: P3)

**Goal**: Deciders of a folder add group or domain rules that approve View requests at once.

**Independent Test**: Add one rule of each kind, submit matching and non-matching requests, and compare results (quickstart scenario 6). Domain rules need User Story 3.

### Tests for User Story 5

- [X] T073 [P] [US5] Write database tests in apps/files_sharing/tests/AccessRequest/RuleServiceTest.php for every matching condition in data-model.md (`share_access_rule`, Matching): Edit requests wait; subdomains and look-alike domains do not match; a creator who left the group or lost Share disables the rule; order is nearest folder, then oldest; a rule refused by a sharing rule is skipped; creators cannot add a duplicate
- [X] T074 [P] [US5] Write tests in apps/files_sharing/tests/Controller/AccessRequestRuleAPIControllerTest.php for every status in contracts/http-api.md (Rules), and extend apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php so that the public answer is the same with and without a matching rule

### Implementation for User Story 5

- [X] T075 [US5] Create apps/files_sharing/lib/AccessRequest/AutoApproveRule.php, apps/files_sharing/lib/AccessRequest/AutoApproveRuleMapper.php and apps/files_sharing/lib/AccessRequest/RuleService.php, validating data-model.md `share_access_rule.kind` and `share_access_rule.value`
- [X] T076 [US5] Apply rules through `DecisionService` with source `rule`: within the request for signed-in users in apps/files_sharing/lib/AccessRequest/RequestService.php, and in apps/files_sharing/lib/AccessRequest/RequestProcessor.php for external requesters (R7). Extend their tests. Depends on T075
- [X] T077 [P] [US5] Add automatic approvals and added or removed rules to apps/files_sharing/lib/AccessRequest/RequestAuditor.php and apps/files_sharing/lib/Activity/Providers/AccessRequests.php, with tests
- [X] T078 [US5] Create apps/files_sharing/lib/Controller/AccessRequestRuleAPIController.php with its routes in apps/files_sharing/appinfo/routes.php. Any decider of the folder can list and remove rules. Depends on T075, T077
- [X] T079 [US5] Create the rules list and form in apps/files_sharing/src/components/AccessRequest/ with specs, extend apps/files_sharing/src/services/AccessRequestService.ts, and show them for folders in apps/files_sharing/src/views/SharingRequests.vue. State that anyone with an address at the domain gets access. Depends on T078
- [X] T080 [US5] Add tests/playwright/e2e/files_sharing/access-requests/auto-approve.spec.ts for acceptance scenarios 1–4, regenerate apps/files_sharing/openapi.json, openapi.json, the autoloader files under apps/files_sharing/composer/ and dist/, and run scenario 6 of specs/001-access-requests/quickstart.md, including the one-minute goal (SC-005)

**Checkpoint**: Routine View requests are answered without a decider

---

## Phase 8: User Story 6 - Asking from another Nextcloud (Priority: P3)

**Goal**: A requester gives a Cloud ID. Deciders see name and picture, and approval creates a federated share.

**Independent Test**: With two servers, submit a request with a Cloud ID from the second, approve it, and check that the share arrives there (quickstart scenario 7). Needs the public page of User Story 3.

### Core HTTP client scope, a separate pull request for security review

- [X] T081 [P] [US6] Write tests in tests/lib/Http/Client/TrustedDestinationScopeTest.php and tests/lib/Http/Client/TrustedDestinationsTest.php, and extend tests/lib/Http/Client/ClientTest.php and tests/lib/Http/Client/DnsPinMiddlewareTest.php, for each rule in R12: host and every address must match the same entry; loopback, link-local, unspecified and own addresses are always refused, also IPv4-mapped; `strict` ignores `allow_local_remote_servers`; the scope ends after exceptions and refuses nesting; behaviour outside a scope is unchanged
- [X] T082 [US6] Create lib/private/Http/Client/TrustedDestinations.php and lib/private/Http/Client/TrustedDestinationScope.php (contracts/events-and-messages.md, Core HTTP client scope)
- [X] T083 [US6] Apply the scope to each request in lib/private/Http/Client/Client.php and lib/private/Http/Client/DnsPinMiddleware.php, and always install the middleware in lib/private/Http/Client/ClientService.php, with tests/lib/Http/Client/ClientServiceTest.php updated. Refresh the autoloader files under lib/composer/composer/. Depends on T082

### Tests for User Story 6

- [X] T084 [P] [US6] Write tests in apps/files_sharing/tests/AccessRequest/RemoteProfileFetcherTest.php with a mocked handler and DNS: time, size and redirect limits; every redirect is checked again; hosts given as addresses are refused; only valid raster pictures are kept, converted to PNG; proxy handling; every failure ends in a placeholder without blocking the request (R13)
- [X] T085 [P] [US6] Extend apps/files_sharing/tests/AccessRequest/ShareGranterTest.php and apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php: a federated share is created or raised inside the scope; `statusUrl` is returned except for a duplicate; Cloud IDs of this server are rejected

### Implementation for User Story 6

- [X] T086 [US6] Create apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php (R13), storing data-model.md `share_access_request.avatar_file` and `share_access_request.requester_name`. Depends on T083
- [X] T087 [US6] Accept Cloud IDs in apps/files_sharing/lib/AccessRequest/RequestService.php and apps/files_sharing/lib/Controller/AccessRequestPageController.php, and run the lookup only from apps/files_sharing/lib/AccessRequest/RequestProcessor.php. Depends on T086
- [X] T088 [US6] Create and raise federated shares in apps/files_sharing/lib/AccessRequest/ShareGranter.php inside a non-strict scope, with fresh discovery first (R12). Depends on T083
- [X] T089 [US6] Add the Cloud ID option and the on-screen status link to the public form, and the stored picture and unverified mark to the requester identity, in apps/files_sharing/src/components/AccessRequest/, with specs. Depends on T087
- [X] T090 [US6] Add build/integration/federation_features/access-requests.feature (steps in build/integration/features/bootstrap/FederationContext.php) for placeholder and delivery, regenerate the autoloader files under apps/files_sharing/composer/ and dist/, and run scenario 7 of specs/001-access-requests/quickstart.md on two hosts

**Checkpoint**: Federated requests work, and visitors cannot make the server probe the internal network

---

## Phase 9: User Story 7 - Following and withdrawing a request (Priority: P3)

**Goal**: Requesters see the full state of their request and withdraw it without logging in.

**Independent Test**: Send a request, open the status link in a browser without a session, and withdraw it (quickstart scenario 8, steps 1 and 2). Needs the read-only page of User Story 3.

### Tests for User Story 7

- [X] T091 [P] [US7] Extend apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php: withdrawal works only with a status secret and only while pending; `replaced`, `closed` and `deciding` are shown as in data-model.md (Request states); the item link appears only for approved local requesters; deciders and the email share's link never appear; both work with the master switch off (R19)

### Implementation for User Story 7

- [X] T092 [US7] Add `POST /access-requests/status/withdraw`, the decline note, the requester's picture and the item link to apps/files_sharing/lib/Controller/AccessRequestPageController.php and apps/files_sharing/appinfo/routes.php
- [X] T093 [US7] Show them in apps/files_sharing/src/views/AccessRequestStatus.vue, with an explicit confirmation before withdrawing, and add cases to its spec. Depends on T092
- [X] T094 [US7] Add tests/playwright/e2e/files_sharing/access-requests/status-page.spec.ts for acceptance scenarios 1–3, rebuild dist/, and run scenario 8 (steps 1 and 2) of specs/001-access-requests/quickstart.md

**Checkpoint**: Requesters can follow and withdraw requests from any browser

---

## Phase 10: User Story 8 - Administering the feature (Priority: P3)

**Goal**: Administrators control the feature and can trace every decision. Data is removed when it is no longer needed.

**Independent Test**: Change each setting and check that entry points, forms and pending links follow at once (quickstart scenario 8, steps 3 and 4).

### Tests for User Story 8

- [X] T095 [P] [US8] Write tests in apps/files_sharing/tests/Controller/AccessRequestSettingsControllerTest.php: each rule for data-model.md `Configuration.access_requests_expiry_days` and `Configuration.access_requests_trusted_servers`; `400` names the invalid field; nothing is saved if one value is invalid
- [X] T096 [P] [US8] Add scenarios to build/integration/sharing_features/access-requests.feature that switch off the feature, each requester type and rules with requests pending, and check that every submission and decision route refuses
- [X] T097 [P] [US8] Write tests in apps/files_sharing/tests/BackgroundJob/AccessRequestCleanupJobTest.php and apps/files_sharing/tests/Listener/AccessRequestCleanupListenerTest.php for each row in data-model.md (Clean-up). A request for a permanently deleted item becomes a shadow and stays pending for the requester (R19)

### Implementation for User Story 8

- [X] T098 [US8] Create apps/files_sharing/lib/Controller/AccessRequestSettingsController.php with `PUT /settings/access-requests` and its route in apps/files_sharing/appinfo/routes.php
- [X] T099 [US8] Create apps/files_sharing/lib/Settings/Admin.php as a delegated settings form in the `sharing` section and apps/files_sharing/templates/Settings/admin.php, and register the form in apps/files_sharing/appinfo/info.xml (R18). Depends on T098
- [X] T100 [US8] Create apps/files_sharing/src/settings-admin.ts and apps/files_sharing/src/views/AccessRequestSettings.vue with a spec and a vite.config.ts entry, offering the six settings in FR-059 and explaining why a requester type is unavailable. Depends on T099
- [X] T101 [US8] Create apps/files_sharing/lib/BackgroundJob/AccessRequestCleanupJob.php and apps/files_sharing/lib/Listener/AccessRequestCleanupListener.php, and register them in apps/files_sharing/appinfo/info.xml and apps/files_sharing/lib/AppInfo/Application.php
- [X] T102 [US8] Create apps/files/lib/Event/InternalLinkOpenedEvent.php, dispatch it for every open in `showFile()` in apps/files/lib/Controller/ViewController.php without changing the response, add cases to apps/files/tests/Controller/ViewControllerTest.php, and add it to specs/001-access-requests/contracts/events-and-messages.md
- [X] T103 [US8] Create apps/files_sharing/lib/AccessRequest/StatisticsService.php with tests in apps/files_sharing/tests/AccessRequest/StatisticsServiceTest.php. It keeps the aggregates in FR-063 through data-model.md `share_access_stat.day`, `share_access_stat.metric` and `share_access_stat.value`, only while `survey_client` is enabled, and counts link opens that end in "not found" separately from those that lead to the request page. Call it from the listener, `RequestService` and `DecisionService`. Depends on T102
- [X] T104 [US8] Add tests/playwright/e2e/files_sharing/access-requests/admin-settings.spec.ts, regenerate the autoloader files under apps/files_sharing/composer/ and apps/files/composer/ and dist/, and run scenario 8 (steps 3 and 4) of specs/001-access-requests/quickstart.md

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release checks across all stories

- [X] T105 [P] Add a regression test for two simultaneous decisions, repeated 100 times, in apps/files_sharing/tests/AccessRequest/ConcurrentDecisionTest.php: one decision and at most one share each time
- [X] T106 Run every check in specs/001-access-requests/quickstart.md (Security checks) and fix what fails. Report a suspected vulnerability in existing code to the contributor, not in a public issue
- [X] T107 [P] Check that one decision of each source (session, email link, rule) can be traced to its decider or rule and share (SC-009), with scenarios in build/integration/sharing_features/access-requests.feature
- [X] T108 Go through the card, form, status and decision pages with keyboard, screen reader and a phone-sized window (FR-065), check that all text is translatable, and fix findings in apps/files_sharing/src/views/ and apps/files_sharing/src/components/AccessRequest/
- [X] T109 Run all commands in specs/001-access-requests/quickstart.md (Automated checks) and fix what they report
- [X] T110 Set the default of `access_requests_enabled` to the value of data-model.md `Configuration.access_requests_enabled` in apps/files_sharing/lib/Config/ConfigLexicon.php and update apps/files_sharing/tests/AccessRequest/AccessRequestConfigTest.php and apps/files_sharing/tests/CapabilitiesTest.php. Do this last, after T106, T107, T108 and T109

### Outside this repository

Hand these to the contributor. They are not tasks here.

- `survey_client`: send the aggregates from `StatisticsService`.
- Admin manual: job worker for the one-minute goal (R7), SSO apps that skip the login page (R5), trusted internal servers and later notifications to them (R12), forward proxies (R13).
- Maintainers: shares are not listed while the experimental unified sharing flag is on (R2).

---

## Requirement Coverage

| Phase | Requirements first met there |
|---|---|
| Foundational | FR-009, FR-011, FR-017, FR-018, FR-021, FR-034, FR-035, FR-036, FR-037, FR-060 |
| US1 | FR-001, FR-003, FR-007, FR-008, FR-012, FR-014, FR-015, FR-019, FR-020, FR-022, FR-023, FR-024, FR-025, FR-026, FR-049, FR-061, FR-062 |
| US2 | FR-027, FR-028, FR-029, FR-031 |
| US3 | FR-002, FR-004, FR-005, FR-006, FR-010, FR-013, FR-030, FR-032, FR-033, FR-038, FR-039, FR-046, FR-048, FR-050, FR-057, FR-058 |
| US4 | FR-016 |
| US5 | FR-040, FR-041, FR-042, FR-043, FR-044, FR-045 |
| US6 | FR-051, FR-052, FR-053, FR-054, FR-055, FR-056 |
| US7 | FR-047 |
| US8 | FR-059, FR-063, FR-064 |
| Polish | FR-065 |

Later stories extend several of these to email and federated requesters, for example FR-022, FR-033, FR-049, FR-061 and FR-062.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories
- **User Stories (Phases 3–10)**: Depend on Foundational and on the stories below
- **Polish (Phase 11)**: Depends on all stories to be released

### User Story Dependencies

```text
Foundational ─> US1 ─┬─> US2 ─┬─> US3 ─┬─> US6
                     │        │        ├─> US7
                     │        │        └─> US5 (domain rules)
                     │        └─> US4 (email part)
                     ├─> US4
                     ├─> US5 (group rules)
                     └─> US8 (each setting once its story exists)
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | – |
| US2 | US1 | Decides requests created there |
| US3 | US1, US2 | Extends the request page and the mailer |
| US4 | US1; US2 for the email part | Reuses the sidebar and emails |
| US5 | US1; US3 for domain rules | Approves requests from both flows |
| US6 | US3 | Extends the public form. The core scope (T081–T083) can start at any time |
| US7 | US3 | Completes the read-only status page |
| US8 | US1; the others for a full test | Settings apply to all requester types |

### Within Each User Story

- Tests first, then storage, services, controllers, pages, and the validation task last
- These files are changed by several tasks, so those tasks run one after another: `appinfo/routes.php`, `appinfo/info.xml`, `lib/AppInfo/Application.php`, `AccessRequestPageController.php`, `RequestProcessor.php`, `RequestAuditor.php` and `SharingRequests.vue` in `apps/files_sharing`, and `vite.config.ts`

### Parallel Opportunities

- Phase 1: T002 and T003
- Phase 2: T009, T010 and T011, and the test tasks T005, T012 and T014
- All test tasks marked [P] within one story
- After US3: US4, US5, US6 and US7 by different people, coordinating on the shared files above
- The core HTTP client scope alongside any story

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T016 RequestServiceTest.php"
Task: "T017 RequestProcessorTest.php"
Task: "T018 DecisionServiceTest.php"
Task: "T019 AccessRequestAPIControllerTest.php"
Task: "T020 ViewControllerTest.php and InternalLinkNotFoundListenerTest.php"
Task: "T021 AccessRequestNotifierTest.php and AccessRequestsProviderTest.php"

# Then the independent classes:
Task: "T023 LastModifierFinder.php"
Task: "T024 RequestAuditor.php"
Task: "T025 RequestNotifier.php and AccessRequestNotifier.php"
Task: "T026 Activity provider and setting"
Task: "T035 AccessRequestService.ts"
```

## Parallel Examples: Other Stories

| Story | Can run together |
|---|---|
| US2 | T040, T041, T042, T043 |
| US3 | T050, T051, T052, T053, T058; T061 |
| US4 | T068 alone; the rest is sequential |
| US5 | T073, T074, T077 |
| US6 | T081, T084, T085; later T088 next to T086 |
| US7 | T091 alone; the rest is sequential |
| US8 | T095, T096, T097 |

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phases 1 and 2
2. Complete Phase 3
3. **Stop and validate** with quickstart scenarios 1 and 2 on an instance with `access_requests_enabled` switched on
4. Demo to design partners. User Story 2 is also P1 and should follow before a wider beta

### Incremental Delivery

Each pull request leaves the main branch working, with the feature off by default until the last one. Numbers follow plan.md (Delivery).

| Pull request | Tasks |
|---|---|
| 1 | T001–T015 |
| 2 | T016–T039 (consider separate server and frontend pull requests, as this is the largest) |
| 3 | T040–T049 |
| 4 | T050–T060 and T091–T094, with their part of T066 and T067 |
| 5 | T068–T072 |
| 6 | T061–T065, with their part of T066 and T067 |
| 7 | T073–T080 |
| 8 | T081–T083 |
| 9 | T084–T090 |
| 10 | T095–T110 |
