# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for tests, but AGENTS.md requires unit tests for every logic change and a regression test for each bug fix, and plan.md defines the test plan (research R25, quickstart §3). Each story's tests come before its implementation tasks.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US7, from spec.md
- Paths are relative to the repository root. New PHP files need the SPDX header and `build/autoloaderchecker.sh` (T016, T105).

## Constraint citations

Constrained fields are cited as `data-model.md` `Entity.field`, using the entity names from the Key Entities section of spec.md (`Access Request`, `Auto-Approve Rule`). Task-specific narrowing is noted where it applies. No constraint is restated beyond the citation.

## Path Conventions

- Server: `apps/files_sharing/lib/`, `apps/files_sharing/appinfo/`, `apps/files_sharing/templates/`
- Frontend: `apps/files_sharing/src/`, plus one edit in `apps/files/src/views/FilesList.vue`
- Tests: `apps/files_sharing/tests/AccessRequest/{Unit,Integration,Controller}/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the baseline and resolve the open research items that later tasks depend on.

- [ ] T001 Record the baseline before any change: run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests` and `npm test`, and note any pre-existing failures for the PR description
- [ ] T002 Resolve the seven items under "Open items carried into implementation" in specs/001-access-requests/research.md (R4 path argument for `IRootFolder::getByIdInPath`, R6 `ICrypto::calculateHMAC` signature, R12 source of "last modified by", R11 per-request client options for disabling redirects and the remote user endpoint, R20 rendering of `IAlternativeLogin`, R23 group-folder mount-type string, R21 admin section registration). Write each answer under its item. The tasks that cite these items wait for this task.
- [ ] T003 [P] Read apps/files_sharing/vite.config.ts and record the entry-point convention for new bundles (admin settings and sidebar Requests) in research.md R24
- [ ] T004 [P] Confirm `min-version="36"` in apps/files_sharing/appinfo/info.xml and that the new `OCA\Files_Sharing\AccessRequest\` classes autoload under the app's existing namespace

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, mappers and the shared services that every story uses. No user story work starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 Create migration apps/files_sharing/lib/Migration/Version36000Date20261224120000.php. Create `files_sharing_access_requests` and `files_sharing_request_rules` with the columns in data-model.md. Add the unique index on `Access Request.token`, the indexes `(file_id, state)`, `(requester_key, file_id, state)` and `(state, expires_at)`, and the unique index `(folder_id, kind, value)` on the rules table. Create the tables first, then the indexes (research R22).
- [ ] T006 Create apps/files_sharing/lib/AccessRequest/Model/AccessRequest.php, an entity with state constants 0–5 (`Access Request.state`), requester type constants 0–2 (`Access Request.requester_type`) and permission bitmask constants: View 1, Edit 15 for folders and 3 for files, Edit & share 31 for folders and 19 for files (`Access Request.requested_permissions`)
- [ ] T007 [P] Create apps/files_sharing/lib/AccessRequest/Model/AutoApproveRule.php, an entity with kind constants 1 (group) and 2 (domain) (`Auto-Approve Rule.kind`), and domain values normalised to lower case (`Auto-Approve Rule.value`)
- [ ] T008 Create apps/files_sharing/lib/AccessRequest/AccessRequestMapper.php as a QBMapper with find-by-token, find-pending-by-requester-and-item, and `transitionFromPending()`. The last runs `UPDATE … SET state = :new WHERE id = :id AND state = pending` and returns whether one row changed (`Access Request.state`, research R7).
- [ ] T009 Create apps/files_sharing/lib/AccessRequest/AutoApproveRuleMapper.php as a QBMapper with find-by-id, list-by-folder, find-by-folder-ids-and-kind, and delete (`Auto-Approve Rule.folder_id`, `Auto-Approve Rule.kind`)
- [ ] T010 [P] Create apps/files_sharing/lib/AccessRequest/DecisionSigner.php. It computes the HMAC over token, decider UID, action and state version with `ICrypto::calculateHMAC`, and verifies with `hash_equals` (research R6, FR-018)
- [ ] T011 [P] Create apps/files_sharing/lib/AccessRequest/ItemResolver.php. It resolves an item by ID with `IRootFolder::getByIdInPath` (path per T002), reports "not found" for missing items and items in `files_trashbin/files`, and reports "ask the folder administrator" for group-folder and external mounts (research R3, R4, R23, FR-005, FR-006)
- [ ] T012 [P] Create apps/files_sharing/lib/AccessRequest/DeciderResolver.php. It returns the owner, users with `PERMISSION_SHARE` (direct, group or team shares, via `IManager::getUsersForShare`), plus the last modifier when the owner is out of office (`IAvailabilityCoordinator`). It returns an empty set when there is no decider (research R5, R12, R26, FR-014, FR-015, A-9)
- [ ] T013 [P] Create apps/files_sharing/lib/AccessRequest/ShareCreator.php with the local-user path. It creates a `SHARE_TYPE_USER` share as the owner via `IManager::createShare`. It maps share-policy exceptions to a refusal reason and leaves the request pending (research R8, FR-022, FR-023)
- [ ] T014 Add the keys in contracts/admin-config.md to apps/files_sharing/lib/Config/ConfigLexicon.php with their defaults: `access_requests_enabled` true, three channel keys true, `access_requests_expiry_days` 30, `access_requests_federated_allowlist` empty, `access_requests_public_limit` 20
- [ ] T015 Create apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php. It is the single helper that dispatches `CriticalActionPerformedEvent` for each `files_sharing.access_request.*` operation in contracts/notifications-activity-audit.md. Every story uses it instead of inline dispatch.
- [ ] T016 Run `build/autoloaderchecker.sh` after T005–T015 add new PHP files
- [ ] T017 [P] Write apps/files_sharing/tests/AccessRequest/Integration/AccessRequestMapperTest.php. Two transitions from `pending` run; exactly one returns true and the state changes once (FR-020, `Access Request.state`). Runs on sqlite here and on pgsql in T106.
- [ ] T018 [P] Write apps/files_sharing/tests/AccessRequest/Unit/DecisionSignerTest.php. A valid signature is accepted. A changed token, decider UID, action or state version is rejected (FR-018, FR-034).
- [ ] T019 [P] Write apps/files_sharing/tests/AccessRequest/Unit/ItemResolverTest.php. Missing and trashed items are "not found". Group-folder and external mounts are "ask admin". Regular items are returned (FR-005, FR-006).

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Ask for access from a link you cannot open (Priority: P1) 🎯 MVP

**Goal**: A signed-in user who opens `/f/{id}` for an item they cannot see gets a request card instead of "not found", can send a request at a chosen level with a message, and can withdraw it.

**Independent Test**: Sign in as a user without access, open the item's `/f/` link, confirm the card shows the correct details, submit at Edit with a message, see the pending state, then withdraw. No access is granted at any point (quickstart S1, S2, S3).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing**

- [ ] T020 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceCreateTest.php. Cover: a level bitmask not valid for the item type is rejected (FR-007); a message over 1000 characters is rejected (`Access Request.message`); a second pending request marks the first `superseded` (FR-009); no share is created (FR-012)
- [ ] T021 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceWithdrawTest.php. Cover: only the requester can withdraw (FR-033); only a `pending` request can be withdrawn; no share is created or changed
- [ ] T022 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestControllerTest.php. Cover the card data states `requestable`, `accessible`, `not_found` (FR-005), `ask_admin` (FR-006), and the `existingPermissions` value (FR-010). An anonymous call is refused.
- [ ] T023 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/ThumbnailTest.php. Cover a 256×256 preview when one exists and the type icon when it does not (FR-002)

### Implementation for User Story 1

- [ ] T024 [P] [US1] Create apps/files_sharing/lib/AccessRequest/Thumbnail.php. It returns a 256 px `IPreview` of the owner's node, or the type icon (FR-002, research R18).
- [ ] T025 [US1] Create apps/files_sharing/lib/AccessRequest/AccessRequestService.php with `create()`. It validates the level and message, marks an existing pending request `superseded` and inserts the new row in one transaction, and dispatches created and superseded through AccessRequestAudit. The new row stores `Access Request.token` (unique, 64 characters), `Access Request.requested_permissions`, `Access Request.message` (≤ 1000 characters), `Access Request.requester_uid` (required when `Access Request.requester_type` is 0), and `Access Request.expires_at` (`created_at` + the configured days, 1 to 90). It grants nothing (FR-007–FR-009, FR-012).
- [ ] T026 [US1] Add `withdraw()` to apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It is requester-only and runs only from `pending` through `transitionFromPending`, then dispatches withdrawn through AccessRequestAudit (FR-033).
- [ ] T027 [US1] Create apps/files_sharing/lib/Controller/AccessRequestController.php with `GET items/{fileId}` (card data, FR-001, FR-002, FR-005, FR-006, FR-010), `POST items/{fileId}` (create) and `POST {id}/withdraw`. Each route checks the caller and the item before the operation (AGENTS.md).
- [ ] T028 [US1] Register the signed-in routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST` `accessrequests/items/{fileId}` and `POST accessrequests/{id}/withdraw` (contracts/http.md, signed-in section)
- [ ] T029 [P] [US1] Create apps/files_sharing/src/components/AccessRequests/RequestForm.vue. It holds the level picker (View, Edit, Edit & share, with the folder and file values from `Access Request.requested_permissions`), the message field with a 1000-character limit, and the "Request access" action. It is shared by the card and the sidebar share entry (FR-007, FR-008).
- [ ] T030 [P] [US1] Create apps/files_sharing/src/components/AccessRequests/StateBadge.vue for pending, approved, declined, withdrawn, expired and superseded states
- [ ] T031 [US1] Create apps/files_sharing/src/views/AccessRequestCard.vue. It shows name, type icon, owner display name and avatar, folder path, size, last-modified date and the 256 px thumbnail or icon, then the form. After submit it shows "Request sent" and the pending state with a withdraw action (FR-002, US1 scenarios 1–3).
- [ ] T032 [US1] Mount AccessRequestCard in the not-found state of apps/files/src/views/FilesList.vue. Confirm which branch fires for an existing item the user cannot read (research R2, FR-001).
- [ ] T033 [P] [US1] Write apps/files_sharing/src/views/AccessRequestCard.spec.ts (Vitest). Cover the rendered states `requestable`, `not_found`, `ask_admin`, `pending`, and that submit sends the chosen level and message.

**Checkpoint**: User Story 1 is functional and testable on its own (quickstart S1–S3).

---

## Phase 4: User Story 2 - Decide on requests from a notification, the Files app or an email (Priority: P1)

**Goal**: Deciders (owner and Share holders) are notified by notification and email, and can approve, approve lower or decline from the notification, the sidebar, or a signed-out email link. The first decision wins.

**Independent Test**: Create a request for a file owned by A with Share holder B. Confirm A and B get a notification and an email. Approve from the email while signed out. Confirm the share appears in A's Sharing tab and B's notification is dismissed (quickstart S5–S8).

### Tests for User Story 2 ⚠️

- [ ] T034 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Unit/DeciderResolverTest.php. Cover: the owner is included; a share holder is included only with `PERMISSION_SHARE`; group and team shares are expanded; the out-of-office last modifier is added (FR-015); an empty set is reported (A-9)
- [ ] T035 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceDecideTest.php. Cover: approve at the requested level; approve lower (View or Edit only, FR-017); decline with a note; a decision by a user without `PERMISSION_SHARE` is refused (FR-021); no decider at decision time auto-declines and notifies the requester (A-9); `Access Request.decided_permissions` and `Access Request.share_id` are set only on approval
- [ ] T036 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Integration/DecisionRaceTest.php. Two deciders commit at the same time: exactly one share is created, the second sees "Already answered by {name}" and nothing changes (FR-020). Run on sqlite and on pgsql (quickstart S7).
- [ ] T037 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestDecisionControllerTest.php. Cover: GET changes nothing; a POST with an altered `d` or `a` parameter is refused (FR-018); a closed token shows the "no longer open" page (FR-037); an answered request returns 409
- [ ] T038 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestDeciderControllerTest.php. `GET items/{fileId}/pending` returns 403 for a non-decider and lists pending requests for a decider (FR-014, FR-019).
- [ ] T039 [P] [US2] Write apps/files_sharing/src/components/AccessRequests/SidebarRequests.spec.ts (Vitest). The default level equals the requested level; only levels up to it are offered; each action calls the decide route; the list refreshes on a decision event.

### Implementation for User Story 2

- [ ] T040 [US2] Add `decide()` to apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It re-resolves deciders and refuses a non-decider (FR-021). It commits through `transitionFromPending` (FR-020). For approve it calls ShareCreator and stores `Access Request.decided_by_uid`, `Access Request.decided_permissions` and `Access Request.share_id`. If approval is refused it rolls back and the request stays `pending` (FR-023). With no decider it declines and notifies the requester (A-9). It dispatches approved, declined and approval_refused through AccessRequestAudit.
- [ ] T041 [US2] Extend `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It resolves deciders, stores their UIDs in `notified_deciders`, and notifies each by notification and email (FR-014, FR-016). It also handles no decider (A-9).
- [ ] T042 [P] [US2] Create apps/files_sharing/lib/AccessRequest/Notification/AccessRequestNotifier.php as an `INotifier` with id `files_sharing_access_request` and subjects `access_request_new` and `access_request_answered`. It dismisses deciders' notifications on decision and on withdrawal (FR-020, FR-033, research R15).
- [ ] T043 [US2] Register the notifier in apps/files_sharing/lib/AppInfo/Application.php
- [ ] T044 [P] [US2] Create apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php with the decider email: requester name, avatar, message and level, and three buttons (Approve at the requested level, Approve as View, Decline). Each link is signed by DecisionSigner (FR-016, research R16).
- [ ] T045 [P] [US2] Create apps/files_sharing/templates/accessrequests/decide-confirm.php. It has the confirmation page and a POST form that repeats `d`, `a`, `s` and `permissions` as hidden fields. It needs no JavaScript (R14, SC-003).
- [ ] T046 [P] [US2] Create apps/files_sharing/templates/accessrequests/gone.php for the "no longer open" page (FR-037)
- [ ] T047 [US2] Create apps/files_sharing/lib/Controller/AccessRequestDecisionController.php with `GET` and `POST decide/{token}` (`#[PublicPage]`, `#[NoCSRFRequired]`). It verifies the HMAC through DecisionSigner before any action, then calls the service, which re-checks permission (FR-018, FR-020, FR-021, FR-037).
- [ ] T048 [US2] Add `POST {id}/decide` and `GET items/{fileId}/pending` to apps/files_sharing/lib/Controller/AccessRequestController.php. The decider check runs before any operation (FR-014, FR-021).
- [ ] T049 [US2] Register the decision and pending routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST decide/{token}`, `POST {id}/decide`, `GET items/{fileId}/pending` (contracts/http.md)
- [ ] T050 [P] [US2] Create apps/files_sharing/lib/Activity/Providers/AccessRequests.php for created, approved, declined and withdrawn, shown to the owner and deciders (FR-036, research R17)
- [ ] T051 [P] [US2] Create apps/files_sharing/lib/Activity/Settings/AccessRequests.php for the Activity setting
- [ ] T052 [US2] Register the Activity provider and setting in apps/files_sharing/appinfo/info.xml under `<activity>` (depends on T050, T051)
- [ ] T053 [US2] Extend apps/files_sharing/lib/AccessRequest/Notification/AccessRequestNotifier.php to notify a local requester of approval or decline (FR-024)
- [ ] T054 [P] [US2] Create apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue. It shows the Requests section with pending requests, actions Approve (requested level), Approve (lower) and Decline, and a level picker that defaults to the requested level (FR-019, US2 scenario 3)
- [ ] T055 [US2] Register the Requests section in the Files sidebar through the existing `files_sharing_tab` registration (apps/files_sharing/src/files-sidebar.ts, research R24). Depends on T054.
- [ ] T056 [US2] Subscribe in both directions. AccessRequestCard.vue and SidebarRequests.vue each handle the decision and withdrawal events the other emits, using the event bus typed in apps/files_sharing/src/eventbus.d.ts (contracts/notifications-activity-audit.md, "Frontend consumers")

**Checkpoint**: User Stories 1 and 2 both work independently (quickstart S5–S8).

---

## Phase 5: User Story 3 - Let people without an account or on another Nextcloud ask (Priority: P1)

**Goal**: A signed-out visitor, or a person on another Nextcloud, opens the item's public request page, submits a name plus an email or Federated Cloud ID, and receives an email share or a federated share on approval.

**Independent Test**: Signed out, follow "Don't have an account here? Request access", submit with an email address, approve as owner, and confirm the visitor gets the email share and the emails. Repeat with a Federated Cloud ID to confirm a federated share (quickstart S9, S10).

### Tests for User Story 3 ⚠️

- [ ] T057 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPublicControllerTest.php. Cover: missing and trashed items show "This item no longer exists" and accept no request (FR-005); a POST with the guests channel off gets 403 (FR-039); the 21st submission from one IP in an hour is refused (FR-013, SC-008); page and thumbnail lookups are rate-limited at 120 per hour
- [ ] T058 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Unit/RequesterResolverTest.php. Cover: a malformed Federated Cloud ID is rejected (FR-011); an allowlisted host is fetched with `allow_local_address`; a host not on the allowlist is refused; redirects are not followed (research R11, A-4); an unreachable server gives the typed name and a default avatar (A-11, FR-025)
- [ ] T059 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Integration/ApprovalShareTypesTest.php. Approval creates a `SHARE_TYPE_EMAIL` share for an email requester and a `SHARE_TYPE_REMOTE` share for a Federated Cloud ID, both with the owner as sharer (FR-022, SC-006)
- [ ] T060 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Unit/AlternativeLoginProviderTest.php. The link points to the public page for the item in `redirect_url`. It is not offered when the master switch or the guests channel is off (FR-004, FR-038, FR-039).

### Implementation for User Story 3

- [ ] T061 [P] [US3] Create apps/files_sharing/lib/AccessRequest/RequesterResolver.php. It validates the cloud ID with `ICloudIdManager::isValidCloudId` (`Access Request.requester_identifier`), fetches the display name and avatar once at submission, and stores the avatar within the 256 px limit (`Access Request.requester_avatar`). The fetch sets `allow_local_address` only for an exact allowlisted host, has redirects disabled, and falls back to the typed name on failure (FR-011, FR-025, FR-026, A-11, research R10, R11).
- [ ] T062 [US3] Extend apps/files_sharing/lib/AccessRequest/ShareCreator.php for email requesters (`SHARE_TYPE_EMAIL`) and Federated Cloud ID requesters (`SHARE_TYPE_REMOTE`). Map their policy failures to refusal reasons (FR-022, FR-023, research R9). Depends on T013.
- [ ] T063 [US3] Extend `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php for public requesters. Store `Access Request.requester_type` (1 for email, 2 for cloud ID), `Access Request.requester_key` (lower-cased email or cloud ID), `Access Request.requester_identifier`, and `Access Request.requester_name`. Check the channel before the request is created (FR-011, FR-039). Depends on T025, T061.
- [ ] T064 [P] [US3] Create apps/files_sharing/lib/AccessRequest/Login/AlternativeLoginProvider.php implementing `IAlternativeLoginProvider`. It links "Don't have an account here? Request access" to the public request page for the item in the login request (FR-004, research R20, T002).
- [ ] T065 [US3] Register the alternative login provider in apps/files_sharing/lib/AppInfo/Application.php. Depends on T064, T043.
- [ ] T066 [US3] Create apps/files_sharing/lib/Controller/AccessRequestPublicController.php with `GET` and `POST public/{fileId}` and `GET public/{fileId}/thumbnail`. Use `#[PublicPage]` and `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 20, period: 3600)]` and `#[BruteForceProtection]` on the POST, and `#[AnonRateLimit]` at 120 per hour on the page and thumbnail. The channel and item checks run before the operation (FR-003, FR-005, FR-013, FR-039). Depends on T063.
- [ ] T067 [P] [US3] Create apps/files_sharing/templates/accessrequests/public-request.php on the guest layout. It shows the card, a form with name, email or Federated Cloud ID, level and message, and the "Request sent" state (FR-003, FR-005, FR-011).
- [ ] T068 [US3] Extend apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php with the requester confirmation email carrying the status link (`Access Request.token`), and the decision email carrying the share link for email and federated requesters (FR-024, US3 scenarios 2, 4, 5). Depends on T044.
- [ ] T069 [US3] Register the public routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST public/{fileId}` and `GET public/{fileId}/thumbnail`

**Checkpoint**: User Stories 1–3 work independently (quickstart S9, S10).

---

## Phase 6: User Story 4 - Ask for a higher permission on an item already shared with you (Priority: P2)

**Goal**: A user with an existing share can request a higher level from their own share entry. Approval raises that share in place.

**Independent Test**: Give B a View-only share, have B request Edit from the share entry, approve, and confirm B still has one share, now at Edit (quickstart S11).

### Tests for User Story 4 ⚠️

- [ ] T070 [P] [US4] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceUpgradeTest.php. Cover: a higher level than the existing share is accepted; the same or a lower level gets "You already have this access" and no request (US4 scenario 3); approval updates the existing share and creates no second share (FR-010, `Access Request.share_id`).

### Implementation for User Story 4

- [ ] T071 [US4] Add the upgrade branch to `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It compares against the requester's existing share and returns 409 when the level is not higher (FR-010). Depends on T025, T070.
- [ ] T072 [US4] Extend apps/files_sharing/lib/AccessRequest/ShareCreator.php with the upgrade path. It calls `updateShare` on the requester's existing share and never creates a second one (FR-010). Depends on T062.
- [ ] T073 [P] [US4] Add "Request higher access" to the share entry of the recipient in the Files sidebar sharing list. Locate the share-entry component under apps/files_sharing/src/components/ and confirm the file before editing. It reuses RequestForm.vue and shows the current level (FR-010, US4 scenario 1).

**Checkpoint**: User Stories 1–4 work independently (quickstart S11).

---

## Phase 7: User Story 5 - Let routine requests from known people be approved automatically (Priority: P2)

**Goal**: Folder deciders add rules that auto-approve View requests from members of a group or from listed email domains. Matching requests are approved at View at once.

**Independent Test**: Add a domain rule for a folder, submit a public request from that domain, confirm the visitor goes straight to the item and the request is recorded as auto-approved (quickstart S12).

### Tests for User Story 5 ⚠️

- [ ] T074 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Unit/AutoApproveMatcherTest.php. Cover: a group member matches and a non-member does not; the domain match is case-insensitive (`Valmont-Legal.COM`); a file inside the folder matches through its ancestor IDs; an Edit request matches and produces a View share (FR-028, FR-030, `Auto-Approve Rule.value`)
- [ ] T075 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Controller/AutoApproveRulesControllerTest.php. Cover: only deciders of the folder can list, add and delete rules, checked before the operation (FR-031); a group rule requires the creator to be a member (FR-027, `Auto-Approve Rule.kind`); the auto-approve channel off gives 403 (FR-039)
- [ ] T076 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Integration/AutoApproveFlowTest.php. An auto-approved request creates a View-only share, sets `Access Request.auto_approved` and `Access Request.rule_id`, and records the rule creator. After the rule is removed, a matching request stays `pending` (US5 scenario 4).

### Implementation for User Story 5

- [ ] T077 [P] [US5] Create apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php. It matches group rules and domain rules (lower-cased, `Auto-Approve Rule.value`) against the item's ancestor folder IDs (`Auto-Approve Rule.folder_id`) (FR-027, FR-028)
- [ ] T078 [P] [US5] Create apps/files_sharing/lib/AccessRequest/AutoApproveRuleService.php. It adds a rule after checking that the creator is a decider of the folder and, for groups, a member. It validates the domain syntax, removes a rule, and dispatches rule_added and rule_removed through AccessRequestAudit (FR-027, FR-031, `Auto-Approve Rule.kind`, `Auto-Approve Rule.value`)
- [ ] T079 [US5] Add the auto-approve branch to `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. A matching request is created as `approved` with `auto_approved` true, `rule_id` set, `decided_by_uid` set to the rule creator, and a View share. It dispatches auto_approved through AccessRequestAudit (FR-028, FR-030). Depends on T077, T078, T063, T071.
- [ ] T080 [US5] Add the rule endpoints to apps/files_sharing/lib/Controller/AccessRequestController.php: `GET` and `POST items/{fileId}/rules`, `DELETE rules/{ruleId}`. The decider check runs first (FR-031). Depends on T078.
- [ ] T081 [US5] Register the rule routes in apps/files_sharing/appinfo/routes.php (contracts/http.md)
- [ ] T082 [US5] Add the auto-approve redirect to apps/files_sharing/lib/Controller/AccessRequestPublicController.php. A matching visitor gets `303` to the item, and the same link is emailed (FR-029). Depends on T066, T079, T068.
- [ ] T083 [P] [US5] Create apps/files_sharing/src/components/AccessRequests/RulesList.vue. It lists the folder's rules and lets any decider remove one (FR-031)
- [ ] T084 [US5] Add RulesList under the Rules heading in apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue (FR-031). Depends on T054, T083.
- [ ] T085 [US5] Add the Activity texts in apps/files_sharing/lib/Activity/Providers/AccessRequests.php: "approved automatically (rule by [creator])", rule added and rule removed (FR-028, FR-036). Depends on T050.

**Checkpoint**: User Stories 1–5 work independently (quickstart S12).

---

## Phase 8: User Story 6 - Follow, withdraw and understand a request (Priority: P2)

**Goal**: A requester can open a status page from the confirmation email without an account, see the state and what deciders see, and withdraw. Expired requests are closed and the requester is told.

**Independent Test**: Submit a public request, open the status link while signed out, check the details, withdraw, and confirm the state is withdrawn and the decision links no longer act (quickstart S9 step 3, S2).

### Tests for User Story 6 ⚠️

- [ ] T086 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestStatusControllerTest.php. Cover: an unknown token shows "no longer open" and changes nothing (FR-037); the status page shows state, level, notified deciders, and requester name, avatar and message (FR-035); public withdraw works only for a `pending` token (FR-033); a decision link after withdrawal does nothing (US6 scenario 3)
- [ ] T087 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceExpireTest.php. A pending request past `Access Request.expires_at` becomes `expired` and the requester is emailed (FR-032). Terminal states never change again.
- [ ] T088 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Integration/ExpireAccessRequestsJobTest.php. The job expires only due pending requests, and honours the configured days between 1 and 90 (FR-032, FR-040).

### Implementation for User Story 6

- [ ] T089 [US6] Extend `withdraw()` and add `expire()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. Both dismiss deciders' open notifications (FR-033), set `Access Request.decided_at`, and expire also emails the requester (FR-032). Depends on T026, T041.
- [ ] T090 [P] [US6] Create apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php as an hourly `TimedJob`, following apps/files_sharing/lib/ExpireSharesJob.php (research R19). It calls `expire()` for due requests.
- [ ] T091 [US6] Register the job under `<background-jobs>` in apps/files_sharing/appinfo/info.xml. Depends on T090.
- [ ] T092 [P] [US6] Create apps/files_sharing/templates/accessrequests/status.php. It shows state, requested level, the notified deciders, and the requester's name, avatar and message as deciders see them, plus a withdraw button when `pending` (FR-035).
- [ ] T093 [US6] Add `GET status/{token}` and `POST status/{token}/withdraw` to apps/files_sharing/lib/Controller/AccessRequestPublicController.php. The token is matched first, and an unknown or closed token shows "no longer open" with no change (FR-034, FR-037). Depends on T066, T089, T092.
- [ ] T094 [US6] Register the status routes in apps/files_sharing/appinfo/routes.php
- [ ] T095 [US6] Add the expiry notice to apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php (FR-032). Depends on T068.

**Checkpoint**: User Stories 1–6 work independently (quickstart S2, S14).

---

## Phase 9: User Story 7 - Control and audit access requests (Priority: P3)

**Goal**: An administrator can turn the feature off, enable or disable each channel, and set the expiry. Each request, decision, rule change and settings change is audited.

**Independent Test**: Turn off the master switch and confirm `/f/` falls back to "not found". Turn it on, run one request and one decision, and confirm the Activity and audit entries (quickstart S16, S17).

### Tests for User Story 7 ⚠️

- [ ] T096 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestAdminControllerTest.php. Cover: a non-admin is refused before any read or write; an expiry outside 1–90 gives 400 with "Expiry must be between 1 and 90 days" (FR-040, `Access Request.expires_at`); allowlist entries must be hostnames, and duplicates are removed (FR-026, contracts/admin-config.md)
- [ ] T097 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Unit/MasterSwitchTest.php. With the master switch off, card data is `not_found` and the public page is not offered. With a channel off, its form is hidden and its POST gets 403. Pending requests stay decidable (contracts/admin-config.md, FR-038, FR-039).
- [ ] T098 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Integration/AuditTest.php. Request, decision, auto-approval, withdrawal, expiry, rule change and settings change each dispatch the matching operation with requester type, identifier, file, level, decider and resulting share (FR-036). `settings_changed` records changed keys without allowlist values.

### Implementation for User Story 7

- [ ] T099 [P] [US7] Create apps/files_sharing/lib/Controller/AccessRequestAdminController.php with `GET` and `PUT admin/settings`. The admin check runs before any read or write. Validate the expiry range and the allowlist (FR-026, FR-040, contracts/admin-config.md).
- [ ] T100 [P] [US7] Create apps/files_sharing/lib/Settings/AccessRequests.php as the admin section (research R21, T002)
- [ ] T101 [US7] Register the admin routes in apps/files_sharing/appinfo/routes.php and the admin section in apps/files_sharing/appinfo/info.xml. Depends on T099, T100.
- [ ] T102 [P] [US7] Create apps/files_sharing/src/settings/AccessRequestsAdmin.vue with the fields from contracts/admin-config.md (FR-038–FR-040). Add its build entry per T003.
- [ ] T103 [US7] Enforce the master switch and the channel checks in apps/files_sharing/lib/Controller/AccessRequestController.php (signed-in create and rules), apps/files_sharing/lib/Controller/AccessRequestPublicController.php, and apps/files_sharing/lib/AccessRequest/Login/AlternativeLoginProvider.php. Each check runs before the operation. Decisions on pending requests stay allowed (contracts/admin-config.md). Depends on T027, T066, T064, T080.
- [ ] T104 [US7] Record `files_sharing.access_request.settings_changed` in apps/files_sharing/lib/Controller/AccessRequestAdminController.php, with the admin UID and changed keys only (contracts/notifications-activity-audit.md). Depends on T099.

**Checkpoint**: All user stories are independently functional (quickstart S16, S17).

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Verification and PR preparation across all stories.

- [ ] T105 Run `build/autoloaderchecker.sh` after all new PHP files are added (AGENTS.md)
- [ ] T106 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest`, and fix every failure
- [ ] T107 [P] Run `npm test`, `npm run lint` and `npm run stylelint`, and fix every issue they report
- [ ] T108 [P] Check every new PHP, TS and Vue file has the SPDX header from AGENTS.md. Check user-facing strings use `t()` in Vue and `IL10N` in PHP for the `files_sharing` domain.
- [ ] T109 Remove dead code, redundant logic and comments that narrate process from every changed file (AGENTS.md)
- [ ] T110 Verify the card and request form are wired in every context where the component is used: the Files not-found view (T032), the public page (T067) and the sidebar (T054). Record in the PR description whether Smart Picker or reference widget contexts use it.
- [ ] T111 Write Playwright end-to-end tests for quickstart scenarios S1–S18 in the repository's Playwright directory (check `package.json` for the `playwright` script)
- [ ] T112 Prepare the PR description and review notes. Cover the security-team items R6 (decider links), R11 (private-network lookups) and R13 (rate limits, A-5). Include AI-use disclosure, `Assisted-by` trailers and the list of live-instance checks.
- [ ] T113 [contributor] Open the discussion ticket recommended in plan.md "Delivery plan" before PR 1. The agent does not open it.
- [ ] T114 [contributor] Split the work into the five PRs in plan.md "Delivery plan" and run quickstart §5 on a live instance. The contributor signs off with `git commit -s`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 gates every task that cites a research open item (R4, R6, R11, R12, R20, R21, R23).
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3–9)**: All depend on Foundational. US1 is the MVP. US2 and US3 extend it but are independently testable. US4 depends on US1 and US2. US5 and US6 depend on US1–US3. US7 is independent of the story logic and can run in parallel with US5 and US6 once the controllers exist.
- **Polish (Final Phase)**: Depends on all desired stories.

### Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P1)**: After Foundational and US1 (T025, T027).
- **US3 (P1)**: After US2 (T040, T044, T043) for the decision and mailer paths.
- **US4 (P2)**: After US1 and US2.
- **US5 (P2)**: After US2 and US3 (the public controller and the share creation paths).
- **US6 (P2)**: After US1, US2 and US3.
- **US7 (P3)**: After US1, US3 and US5 (the controllers and channel checks it enforces).

### Within Each Story

- Tests are written first and must fail before implementation.
- Entities and mappers before services; services before controllers; controllers before routes; backend before the Vue components that call it.

### Parallel Opportunities

- Setup: T003 and T004.
- Foundational: T007, T010, T011, T012, T013 (different files), and T017, T018, T019 once their targets exist.
- Each story's test tasks marked [P] run together.
- Within US1: T024, T029, T030 are independent files.
- US2 and US3 can be split between two developers after T040 and T044 land.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T020 Unit test AccessRequestServiceCreateTest"
Task: "T021 Unit test AccessRequestServiceWithdrawTest"
Task: "T022 Controller test AccessRequestControllerTest"
Task: "T023 Unit test ThumbnailTest"

# Independent implementation files together:
Task: "T024 Thumbnail.php"
Task: "T029 RequestForm.vue"
Task: "T030 StateBadge.vue"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1: Setup (T001–T004)
2. Complete Phase 2: Foundational (T005–T019). This is the blocking step.
3. Complete Phase 3: US1 (T020–T033)
4. **STOP and VALIDATE** with quickstart S1–S3 on a live instance

### Launch set

US1, US2 and US3 are all P1 and together form the feature's first release. US1 alone removes the dead end but leaves requests with nobody to decide them, so do not ship it without US2.

### Incremental Delivery

1. Foundational → US1 (request and withdraw; quickstart S1–S3)
2. US2 (decisions; S5–S8)
3. US3 (public and federated; S9–S10)
4. US4 (upgrades; S11)
5. US5 (auto-approve; S12)
6. US6 (status and expiry; S2, S14)
7. US7 (admin and audit; S16–S17)

---

## Decisions taken without clarification

No one could answer questions during task generation. These choices were made here:

1. **Tests included.** The spec does not request tests, but AGENTS.md requires them for every logic change, and plan.md defines the test plan. Each story has test tasks before its implementation tasks.
2. **Extra service.** `AutoApproveRuleService.php` (T078) is added beyond the file list in plan.md. It keeps rule creation and removal, and their audit calls, out of `AccessRequestService.php`, which is already large.
3. **Migration name.** `Version36000Date20261224120000.php` (T005) is the chosen timestamp.
4. **Task count.** Tasks are split at file granularity. Where two tasks touch the same file (for example T025, T026, T040, T041), they are not marked [P].
5. **Frontend subscription.** The two-way event subscription (T056) follows contracts/notifications-activity-audit.md, which requires every consumer to handle the events it emits.

---

## Notes

- [P] tasks are different files with no dependency on an unfinished task.
- [Story] maps each task to its user story for traceability.
- Each story is independently completable and testable.
- Verify tests fail before implementing.
- Commit after each task or logical group, with `Assisted-by` trailers. Never add `Signed-off-by`.
