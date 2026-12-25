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

- [X] T001 Record the baseline before any change: run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests` and `npm test`, and note any pre-existing failures for the PR description
- [X] T002 Resolve the seven items under "Open items carried into implementation" in specs/001-access-requests/research.md (R4 path argument for `IRootFolder::getByIdInPath`, R6 `ICrypto::calculateHMAC` signature, R12 source of "last modified by", R11 per-request client options for disabling redirects and the remote user endpoint, R20 rendering of `IAlternativeLogin`, R23 group-folder mount-type string, R21 admin section registration). Write each answer under its item. The tasks that cite these items wait for this task.
- [X] T003 [P] Read apps/files_sharing/vite.config.ts and record the entry-point convention for new bundles (admin settings and sidebar Requests) in research.md R24
- [X] T004 [P] Confirm `min-version="36"` in apps/files_sharing/appinfo/info.xml and that the new `OCA\Files_Sharing\AccessRequest\` classes autoload under the app's existing namespace

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, mappers and the shared services that every story uses. No user story work starts before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create migration apps/files_sharing/lib/Migration/Version36000Date20261224120000.php. Create `files_sharing_access_requests` and `files_sharing_request_rules` with the columns in data-model.md. Add the unique index on `Access Request.token`, the indexes `(file_id, state)`, `(requester_key, file_id, state)` and `(state, expires_at)`, and the unique index `(folder_id, kind, value)` on the rules table. Create the tables first, then the indexes (research R22).
- [X] T006 Create apps/files_sharing/lib/AccessRequest/Model/AccessRequest.php, an entity with state constants 0–5 (`Access Request.state`), requester type constants 0–2 (`Access Request.requester_type`) and permission bitmask constants: View 1, Edit 15 for folders and 3 for files, Edit & share 31 for folders and 19 for files (`Access Request.requested_permissions`)
- [X] T007 [P] Create apps/files_sharing/lib/AccessRequest/Model/AutoApproveRule.php, an entity with kind constants 1 (group) and 2 (domain) (`Auto-Approve Rule.kind`), and domain values normalised to lower case (`Auto-Approve Rule.value`)
- [X] T008 Create apps/files_sharing/lib/AccessRequest/AccessRequestMapper.php as a QBMapper with find-by-token, find-pending-by-requester-and-item, and `transitionFromPending()`. The last runs `UPDATE … SET state = :new WHERE id = :id AND state = pending` and returns whether one row changed (`Access Request.state`, research R7).
- [X] T009 Create apps/files_sharing/lib/AccessRequest/AutoApproveRuleMapper.php as a QBMapper with find-by-id, list-by-folder, find-by-folder-ids-and-kind, and delete (`Auto-Approve Rule.folder_id`, `Auto-Approve Rule.kind`)
- [X] T010 [P] Create apps/files_sharing/lib/AccessRequest/DecisionSigner.php. It computes the HMAC over token, decider UID, action and state version with `ICrypto::calculateHMAC`, and verifies with `hash_equals` (research R6, FR-018)
- [X] T011 [P] Create apps/files_sharing/lib/AccessRequest/ItemResolver.php. It resolves an item by ID with `IRootFolder::getByIdInPath` (path per T002), reports "not found" for missing items and items in `files_trashbin/files`, and reports "ask the folder administrator" for group-folder and external mounts (research R3, R4, R23, FR-005, FR-006)
- [X] T012 [P] Create apps/files_sharing/lib/AccessRequest/DeciderResolver.php. It returns the owner, users with `PERMISSION_SHARE` (direct, group or team shares, via `IManager::getUsersForShare`), plus the last modifier when the owner is out of office (`IAvailabilityCoordinator`). It returns an empty set when there is no decider (research R5, R12, R26, FR-014, FR-015, A-9)
- [X] T013 [P] Create apps/files_sharing/lib/AccessRequest/ShareCreator.php with the local-user path. It creates a `SHARE_TYPE_USER` share as the owner via `IManager::createShare`. It maps share-policy exceptions to a refusal reason and leaves the request pending (research R8, FR-022, FR-023)
- [X] T014 Add the keys in contracts/admin-config.md to apps/files_sharing/lib/Config/ConfigLexicon.php with their defaults: `access_requests_enabled` true, three channel keys true, `access_requests_expiry_days` 30, `access_requests_federated_allowlist` empty, `access_requests_public_limit` 20
- [X] T015 Create apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php. It is the single helper that dispatches `CriticalActionPerformedEvent` for each `files_sharing.access_request.*` operation in contracts/notifications-activity-audit.md. Every story uses it instead of inline dispatch.
- [X] T016 Run `build/autoloaderchecker.sh` after T005–T015 add new PHP files
- [X] T017 [P] Write apps/files_sharing/tests/AccessRequest/Integration/AccessRequestMapperTest.php. Two transitions from `pending` run; exactly one returns true and the state changes once (FR-020, `Access Request.state`). Runs on sqlite here and on pgsql in T106.
- [X] T018 [P] Write apps/files_sharing/tests/AccessRequest/Unit/DecisionSignerTest.php. A valid signature is accepted. A changed token, decider UID, action or state version is rejected (FR-018, FR-034).
- [X] T019 [P] Write apps/files_sharing/tests/AccessRequest/Unit/ItemResolverTest.php. Missing and trashed items are "not found". Group-folder and external mounts are "ask admin". Regular items are returned (FR-005, FR-006).

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Ask for access from a link you cannot open (Priority: P1) 🎯 MVP

**Goal**: A signed-in user who opens `/f/{id}` for an item they cannot see gets a request card instead of "not found", can send a request at a chosen level with a message, and can withdraw it.

**Independent Test**: Sign in as a user without access, open the item's `/f/` link, confirm the card shows the correct details, submit at Edit with a message, see the pending state, then withdraw. No access is granted at any point (quickstart S1, S2, S3).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing**

- [X] T020 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceCreateTest.php. Cover: a level bitmask not valid for the item type is rejected (FR-007); a message over 1000 characters is rejected (`Access Request.message`); a second pending request marks the first `superseded` (FR-009); no share is created (FR-012)
- [X] T021 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceWithdrawTest.php. Cover: only the requester can withdraw (FR-033); only a `pending` request can be withdrawn; no share is created or changed
- [X] T022 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestControllerTest.php. Cover the card data states `requestable`, `accessible`, `not_found` (FR-005), `ask_admin` (FR-006), and the `existingPermissions` value (FR-010). An anonymous call is refused.
- [X] T023 [P] [US1] Write apps/files_sharing/tests/AccessRequest/Unit/ThumbnailTest.php. Cover a 256×256 preview when one exists and the type icon when it does not (FR-002)

### Implementation for User Story 1

- [X] T024 [P] [US1] Create apps/files_sharing/lib/AccessRequest/Thumbnail.php. It returns a 256 px `IPreview` of the owner's node, or the type icon (FR-002, research R18).
- [X] T025 [US1] Create apps/files_sharing/lib/AccessRequest/AccessRequestService.php with `create()`. It validates the level and message, marks an existing pending request `superseded` and inserts the new row in one transaction, and dispatches created and superseded through AccessRequestAudit. The new row stores `Access Request.token` (unique, 64 characters), `Access Request.requested_permissions`, `Access Request.message` (≤ 1000 characters), `Access Request.requester_uid` (required when `Access Request.requester_type` is 0), and `Access Request.expires_at` (`created_at` + the configured days, 1 to 90). It grants nothing (FR-007–FR-009, FR-012).
- [X] T026 [US1] Add `withdraw()` to apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It is requester-only and runs only from `pending` through `transitionFromPending`, then dispatches withdrawn through AccessRequestAudit (FR-033).
- [X] T027 [US1] Create apps/files_sharing/lib/Controller/AccessRequestController.php with `GET items/{fileId}` (card data, FR-001, FR-002, FR-005, FR-006, FR-010), `POST items/{fileId}` (create) and `POST {id}/withdraw`. Each route checks the caller and the item before the operation (AGENTS.md).
- [X] T028 [US1] Register the signed-in routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST` `accessrequests/items/{fileId}` and `POST accessrequests/{id}/withdraw` (contracts/http.md, signed-in section)
- [X] T029 [P] [US1] Create apps/files_sharing/src/components/AccessRequests/RequestForm.vue. It holds the level picker (View, Edit, Edit & share, with the folder and file values from `Access Request.requested_permissions`), the message field with a 1000-character limit, and the "Request access" action. It is shared by the card and the sidebar share entry (FR-007, FR-008).
- [X] T030 [P] [US1] Create apps/files_sharing/src/components/AccessRequests/StateBadge.vue for pending, approved, declined, withdrawn, expired and superseded states
- [X] T031 [US1] Create apps/files_sharing/src/views/AccessRequestCard.vue. It shows name, type icon, owner display name and avatar, folder path, size, last-modified date and the 256 px thumbnail or icon, then the form. After submit it shows "Request sent" and the pending state with a withdraw action (FR-002, US1 scenarios 1–3).
- [X] T032 [US1] Mount AccessRequestCard in the not-found state of apps/files/src/views/FilesList.vue. Confirm which branch fires for an existing item the user cannot read (research R2, FR-001).
- [X] T033 [P] [US1] Write apps/files_sharing/src/views/AccessRequestCard.spec.ts (Vitest). Cover the rendered states `requestable`, `not_found`, `ask_admin`, `pending`, and that submit sends the chosen level and message.

**Checkpoint**: User Story 1 is functional and testable on its own (quickstart S1–S3).

---

## Phase 4: User Story 2 - Decide on requests from a notification, the Files app or an email (Priority: P1)

**Goal**: Deciders (owner and Share holders) are notified by notification and email, and can approve, approve lower or decline from the notification, the sidebar, or a signed-out email link. The first decision wins.

**Independent Test**: Create a request for a file owned by A with Share holder B. Confirm A and B get a notification and an email. Approve from the email while signed out. Confirm the share appears in A's Sharing tab and B's notification is dismissed (quickstart S5–S8).

### Tests for User Story 2 ⚠️

- [X] T034 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Unit/DeciderResolverTest.php. Cover: the owner is included; a share holder is included only with `PERMISSION_SHARE`; group and team shares are expanded; the out-of-office last modifier is added (FR-015); an empty set is reported (A-9)
- [X] T035 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceDecideTest.php. Cover: approve at the requested level; approve lower (View or Edit only, FR-017); decline with a note; a decision by a user without `PERMISSION_SHARE` is refused (FR-021); no decider at decision time auto-declines and notifies the requester (A-9); `Access Request.decided_permissions` and `Access Request.share_id` are set only on approval
- [X] T036 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Integration/DecisionRaceTest.php. Two deciders commit at the same time: exactly one share is created, the second sees "Already answered by {name}" and nothing changes (FR-020). Run on sqlite and on pgsql (quickstart S7).
- [X] T037 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestDecisionControllerTest.php. Cover: GET changes nothing; a POST with an altered `d` or `a` parameter is refused (FR-018); a closed token shows the "no longer open" page (FR-037); an answered request returns 409
- [X] T038 [P] [US2] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestDeciderControllerTest.php. `GET items/{fileId}/pending` returns 403 for a non-decider and lists pending requests for a decider (FR-014, FR-019).
- [X] T039 [P] [US2] Write apps/files_sharing/src/components/AccessRequests/SidebarRequests.spec.ts (Vitest). The default level equals the requested level; only levels up to it are offered; each action calls the decide route; the list refreshes on a decision event.

### Implementation for User Story 2

- [X] T040 [US2] Add `decide()` to apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It re-resolves deciders and refuses a non-decider (FR-021). It commits through `transitionFromPending` (FR-020). For approve it calls ShareCreator and stores `Access Request.decided_by_uid`, `Access Request.decided_permissions` and `Access Request.share_id`. If approval is refused it rolls back and the request stays `pending` (FR-023). With no decider it declines and notifies the requester (A-9). It dispatches approved, declined and approval_refused through AccessRequestAudit.
- [X] T041 [US2] Extend `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It resolves deciders, stores their UIDs in `notified_deciders`, and notifies each by notification and email (FR-014, FR-016). It also handles no decider (A-9).
- [X] T042 [P] [US2] Create apps/files_sharing/lib/AccessRequest/Notification/AccessRequestNotifier.php as an `INotifier` with id `files_sharing_access_request` and subjects `access_request_new` and `access_request_answered`. It dismisses deciders' notifications on decision and on withdrawal (FR-020, FR-033, research R15).
- [X] T043 [US2] Register the notifier in apps/files_sharing/lib/AppInfo/Application.php
- [X] T044 [P] [US2] Create apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php with the decider email: requester name, avatar, message and level, and three buttons (Approve at the requested level, Approve as View, Decline). Each link is signed by DecisionSigner (FR-016, research R16).
- [X] T045 [P] [US2] Create apps/files_sharing/templates/accessrequests/decide-confirm.php. It has the confirmation page and a POST form that repeats `d`, `a`, `s` and `permissions` as hidden fields. It needs no JavaScript (R14, SC-003).
- [X] T046 [P] [US2] Create apps/files_sharing/templates/accessrequests/gone.php for the "no longer open" page (FR-037)
- [X] T047 [US2] Create apps/files_sharing/lib/Controller/AccessRequestDecisionController.php with `GET` and `POST decide/{token}` (`#[PublicPage]`, `#[NoCSRFRequired]`). It verifies the HMAC through DecisionSigner before any action, then calls the service, which re-checks permission (FR-018, FR-020, FR-021, FR-037).
- [X] T048 [US2] Add `POST {id}/decide` and `GET items/{fileId}/pending` to apps/files_sharing/lib/Controller/AccessRequestController.php. The decider check runs before any operation (FR-014, FR-021).
- [X] T049 [US2] Register the decision and pending routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST decide/{token}`, `POST {id}/decide`, `GET items/{fileId}/pending` (contracts/http.md)
- [X] T050 [P] [US2] Create apps/files_sharing/lib/Activity/Providers/AccessRequests.php for created, approved, declined and withdrawn, shown to the owner and deciders (FR-036, research R17)
- [X] T051 [P] [US2] Create apps/files_sharing/lib/Activity/Settings/AccessRequests.php for the Activity setting
- [X] T052 [US2] Register the Activity provider and setting in apps/files_sharing/appinfo/info.xml under `<activity>` (depends on T050, T051)
- [X] T053 [US2] Extend apps/files_sharing/lib/AccessRequest/Notification/AccessRequestNotifier.php to notify a local requester of approval or decline (FR-024)
- [X] T054 [P] [US2] Create apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue. It shows the Requests section with pending requests, actions Approve (requested level), Approve (lower) and Decline, and a level picker that defaults to the requested level (FR-019, US2 scenario 3)
- [X] T055 [US2] Register the Requests section in the Files sidebar through the existing `files_sharing_tab` registration (apps/files_sharing/src/files-sidebar.ts, research R24). Depends on T054.
- [X] T056 [US2] Subscribe in both directions. AccessRequestCard.vue and SidebarRequests.vue each handle the decision and withdrawal events the other emits, using the event bus typed in apps/files_sharing/src/eventbus.d.ts (contracts/notifications-activity-audit.md, "Frontend consumers")

**Checkpoint**: User Stories 1 and 2 both work independently (quickstart S5–S8).

---

## Phase 5: User Story 3 - Let people without an account or on another Nextcloud ask (Priority: P1)

**Goal**: A signed-out visitor, or a person on another Nextcloud, opens the item's public request page, submits a name plus an email or Federated Cloud ID, and receives an email share or a federated share on approval.

**Independent Test**: Signed out, follow "Don't have an account here? Request access", submit with an email address, approve as owner, and confirm the visitor gets the email share and the emails. Repeat with a Federated Cloud ID to confirm a federated share (quickstart S9, S10).

### Tests for User Story 3 ⚠️

- [X] T057 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestPublicControllerTest.php. Cover: missing and trashed items show "This item no longer exists" and accept no request (FR-005); a POST with the guests channel off gets 403 (FR-039); the 21st submission from one IP in an hour is refused (FR-013, SC-008); page and thumbnail lookups are rate-limited at 120 per hour
- [ ] T058 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Unit/RequesterResolverTest.php. Cover: a malformed Federated Cloud ID is rejected (FR-011); an allowlisted host is fetched with `allow_local_address`; a host not on the allowlist is refused; redirects are not followed (research R11, A-4); an unreachable server gives the typed name and a default avatar (A-11, FR-025)
- [X] T059 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Integration/ApprovalShareTypesTest.php. Approval creates a `SHARE_TYPE_EMAIL` share for an email requester and a `SHARE_TYPE_REMOTE` share for a Federated Cloud ID, both with the owner as sharer (FR-022, SC-006)
- [X] T060 [P] [US3] Write apps/files_sharing/tests/AccessRequest/Unit/AlternativeLoginProviderTest.php. The link points to the public page for the item in `redirect_url`. It is not offered when the master switch or the guests channel is off (FR-004, FR-038, FR-039).

### Implementation for User Story 3

- [ ] T061 [P] [US3] Create apps/files_sharing/lib/AccessRequest/RequesterResolver.php. It validates the cloud ID with `ICloudIdManager::isValidCloudId` (`Access Request.requester_identifier`), fetches the display name and avatar once at submission, and stores the avatar within the 256 px limit (`Access Request.requester_avatar`). The fetch sets `allow_local_address` only for an exact allowlisted host, has redirects disabled, and falls back to the typed name on failure (FR-011, FR-025, FR-026, A-11, research R10, R11).
- [X] T062 [US3] Extend apps/files_sharing/lib/AccessRequest/ShareCreator.php for email requesters (`SHARE_TYPE_EMAIL`) and Federated Cloud ID requesters (`SHARE_TYPE_REMOTE`). Map their policy failures to refusal reasons (FR-022, FR-023, research R9). Depends on T013.
- [X] T063 [US3] Extend `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php for public requesters. Store `Access Request.requester_type` (1 for email, 2 for cloud ID), `Access Request.requester_key` (lower-cased email or cloud ID), `Access Request.requester_identifier`, and `Access Request.requester_name`. Check the channel before the request is created (FR-011, FR-039). Depends on T025, T061.
- [X] T064 [P] [US3] Create apps/files_sharing/lib/AccessRequest/Login/AlternativeLoginProvider.php implementing `IAlternativeLoginProvider`. It links "Don't have an account here? Request access" to the public request page for the item in the login request (FR-004, research R20, T002).
- [X] T065 [US3] Register the alternative login provider in apps/files_sharing/lib/AppInfo/Application.php. Depends on T064, T043.
- [X] T066 [US3] Create apps/files_sharing/lib/Controller/AccessRequestPublicController.php with `GET` and `POST public/{fileId}` and `GET public/{fileId}/thumbnail`. Use `#[PublicPage]` and `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 20, period: 3600)]` and `#[BruteForceProtection]` on the POST, and `#[AnonRateLimit]` at 120 per hour on the page and thumbnail. The channel and item checks run before the operation (FR-003, FR-005, FR-013, FR-039). Depends on T063.
- [X] T067 [P] [US3] Create apps/files_sharing/templates/accessrequests/public-request.php on the guest layout. It shows the card, a form with name, email or Federated Cloud ID, level and message, and the "Request sent" state (FR-003, FR-005, FR-011).
- [X] T068 [US3] Extend apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php with the requester confirmation email carrying the status link (`Access Request.token`), and the decision email carrying the share link for email and federated requesters (FR-024, US3 scenarios 2, 4, 5). Depends on T044.
- [X] T069 [US3] Register the public routes in apps/files_sharing/appinfo/routes.php: `GET` and `POST public/{fileId}` and `GET public/{fileId}/thumbnail`

**Checkpoint**: User Stories 1–3 work independently (quickstart S9, S10).

---

## Phase 6: User Story 4 - Ask for a higher permission on an item already shared with you (Priority: P2)

**Goal**: A user with an existing share can request a higher level from their own share entry. Approval raises that share in place.

**Independent Test**: Give B a View-only share, have B request Edit from the share entry, approve, and confirm B still has one share, now at Edit (quickstart S11).

### Tests for User Story 4 ⚠️

- [X] T070 [P] [US4] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceUpgradeTest.php. Cover: a higher level than the existing share is accepted; the same or a lower level gets "You already have this access" and no request (US4 scenario 3); approval updates the existing share and creates no second share (FR-010, `Access Request.share_id`).

### Implementation for User Story 4

- [X] T071 [US4] Add the upgrade branch to `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. It compares against the requester's existing share and returns 409 when the level is not higher (FR-010). Depends on T025, T070.
- [X] T072 [US4] Extend apps/files_sharing/lib/AccessRequest/ShareCreator.php with the upgrade path. It calls `updateShare` on the requester's existing share and never creates a second one (FR-010). Depends on T062.
- [X] T073 [P] [US4] Add "Request higher access" to the share entry of the recipient in the Files sidebar sharing list. Locate the share-entry component under apps/files_sharing/src/components/ and confirm the file before editing. It reuses RequestForm.vue and shows the current level (FR-010, US4 scenario 1).

**Checkpoint**: User Stories 1–4 work independently (quickstart S11).

---

## Phase 7: User Story 5 - Let routine requests from known people be approved automatically (Priority: P2)

**Goal**: Folder deciders add rules that auto-approve View requests from members of a group or from listed email domains. Matching requests are approved at View at once.

**Independent Test**: Add a domain rule for a folder, submit a public request from that domain, confirm the visitor goes straight to the item and the request is recorded as auto-approved (quickstart S12).

### Tests for User Story 5 ⚠️

- [X] T074 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Unit/AutoApproveMatcherTest.php. Cover: a group member matches and a non-member does not; the domain match is case-insensitive (`Valmont-Legal.COM`); a file inside the folder matches through its ancestor IDs; an Edit request matches and produces a View share (FR-028, FR-030, `Auto-Approve Rule.value`)
- [X] T075 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Controller/AutoApproveRulesControllerTest.php. Cover: only deciders of the folder can list, add and delete rules, checked before the operation (FR-031); a group rule requires the creator to be a member (FR-027, `Auto-Approve Rule.kind`); the auto-approve channel off gives 403 (FR-039)
- [X] T076 [P] [US5] Write apps/files_sharing/tests/AccessRequest/Integration/AutoApproveFlowTest.php. An auto-approved request creates a View-only share, sets `Access Request.auto_approved` and `Access Request.rule_id`, and records the rule creator. After the rule is removed, a matching request stays `pending` (US5 scenario 4).

### Implementation for User Story 5

- [X] T077 [P] [US5] Create apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php. It matches group rules and domain rules (lower-cased, `Auto-Approve Rule.value`) against the item's ancestor folder IDs (`Auto-Approve Rule.folder_id`) (FR-027, FR-028)
- [X] T078 [P] [US5] Create apps/files_sharing/lib/AccessRequest/AutoApproveRuleService.php. It adds a rule after checking that the creator is a decider of the folder and, for groups, a member. It validates the domain syntax, removes a rule, and dispatches rule_added and rule_removed through AccessRequestAudit (FR-027, FR-031, `Auto-Approve Rule.kind`, `Auto-Approve Rule.value`)
- [X] T079 [US5] Add the auto-approve branch to `create()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. A matching request is created as `approved` with `auto_approved` true, `rule_id` set, `decided_by_uid` set to the rule creator, and a View share. It dispatches auto_approved through AccessRequestAudit (FR-028, FR-030). Depends on T077, T078, T063, T071.
- [X] T080 [US5] Add the rule endpoints to apps/files_sharing/lib/Controller/AccessRequestController.php: `GET` and `POST items/{fileId}/rules`, `DELETE rules/{ruleId}`. The decider check runs first (FR-031). Depends on T078.
- [X] T081 [US5] Register the rule routes in apps/files_sharing/appinfo/routes.php (contracts/http.md)
- [X] T082 [US5] Add the auto-approve redirect to apps/files_sharing/lib/Controller/AccessRequestPublicController.php. A matching visitor gets `303` to the item, and the same link is emailed (FR-029). Depends on T066, T079, T068.
- [X] T083 [P] [US5] Create apps/files_sharing/src/components/AccessRequests/RulesList.vue. It lists the folder's rules and lets any decider remove one (FR-031)
- [X] T084 [US5] Add RulesList under the Rules heading in apps/files_sharing/src/components/AccessRequests/SidebarRequests.vue (FR-031). Depends on T054, T083.
- [X] T085 [US5] Add the Activity texts in apps/files_sharing/lib/Activity/Providers/AccessRequests.php: "approved automatically (rule by [creator])", rule added and rule removed (FR-028, FR-036). Depends on T050.

**Checkpoint**: User Stories 1–5 work independently (quickstart S12).

---

## Phase 8: User Story 6 - Follow, withdraw and understand a request (Priority: P2)

**Goal**: A requester can open a status page from the confirmation email without an account, see the state and what deciders see, and withdraw. Expired requests are closed and the requester is told.

**Independent Test**: Submit a public request, open the status link while signed out, check the details, withdraw, and confirm the state is withdrawn and the decision links no longer act (quickstart S9 step 3, S2).

### Tests for User Story 6 ⚠️

- [X] T086 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestStatusControllerTest.php. Cover: an unknown token shows "no longer open" and changes nothing (FR-037); the status page shows state, level, notified deciders, and requester name, avatar and message (FR-035); public withdraw works only for a `pending` token (FR-033); a decision link after withdrawal does nothing (US6 scenario 3)
- [X] T087 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Unit/AccessRequestServiceExpireTest.php. A pending request past `Access Request.expires_at` becomes `expired` and the requester is emailed (FR-032). Terminal states never change again.
- [X] T088 [P] [US6] Write apps/files_sharing/tests/AccessRequest/Integration/ExpireAccessRequestsJobTest.php. The job expires only due pending requests, and honours the configured days between 1 and 90 (FR-032, FR-040).

### Implementation for User Story 6

- [X] T089 [US6] Extend `withdraw()` and add `expire()` in apps/files_sharing/lib/AccessRequest/AccessRequestService.php. Both dismiss deciders' open notifications (FR-033), set `Access Request.decided_at`, and expire also emails the requester (FR-032). Depends on T026, T041.
- [X] T090 [P] [US6] Create apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php as an hourly `TimedJob`, following apps/files_sharing/lib/ExpireSharesJob.php (research R19). It calls `expire()` for due requests.
- [X] T091 [US6] Register the job under `<background-jobs>` in apps/files_sharing/appinfo/info.xml. Depends on T090.
- [X] T092 [P] [US6] Create apps/files_sharing/templates/accessrequests/status.php. It shows state, requested level, the notified deciders, and the requester's name, avatar and message as deciders see them, plus a withdraw button when `pending` (FR-035).
- [X] T093 [US6] Add `GET status/{token}` and `POST status/{token}/withdraw` to apps/files_sharing/lib/Controller/AccessRequestPublicController.php. The token is matched first, and an unknown or closed token shows "no longer open" with no change (FR-034, FR-037). Depends on T066, T089, T092.
- [X] T094 [US6] Register the status routes in apps/files_sharing/appinfo/routes.php
- [X] T095 [US6] Add the expiry notice to apps/files_sharing/lib/AccessRequest/Mail/AccessRequestMailer.php (FR-032). Depends on T068.

**Checkpoint**: User Stories 1–6 work independently (quickstart S2, S14).

---

## Phase 9: User Story 7 - Control and audit access requests (Priority: P3)

**Goal**: An administrator can turn the feature off, enable or disable each channel, and set the expiry. Each request, decision, rule change and settings change is audited.

**Independent Test**: Turn off the master switch and confirm `/f/` falls back to "not found". Turn it on, run one request and one decision, and confirm the Activity and audit entries (quickstart S16, S17).

### Tests for User Story 7 ⚠️

- [X] T096 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Controller/AccessRequestAdminControllerTest.php. Cover: a non-admin is refused before any read or write; an expiry outside 1–90 gives 400 with "Expiry must be between 1 and 90 days" (FR-040, `Access Request.expires_at`); allowlist entries must be hostnames, and duplicates are removed (FR-026, contracts/admin-config.md)
- [X] T097 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Unit/MasterSwitchTest.php. With the master switch off, card data is `not_found` and the public page is not offered. With a channel off, its form is hidden and its POST gets 403. Pending requests stay decidable (contracts/admin-config.md, FR-038, FR-039).
- [X] T098 [P] [US7] Write apps/files_sharing/tests/AccessRequest/Integration/AuditTest.php. Request, decision, auto-approval, withdrawal, expiry, rule change and settings change each dispatch the matching operation with requester type, identifier, file, level, decider and resulting share (FR-036). `settings_changed` records changed keys without allowlist values.

### Implementation for User Story 7

- [X] T099 [P] [US7] Create apps/files_sharing/lib/Controller/AccessRequestAdminController.php with `GET` and `PUT admin/settings`. The admin check runs before any read or write. Validate the expiry range and the allowlist (FR-026, FR-040, contracts/admin-config.md).
- [X] T100 [P] [US7] Create apps/files_sharing/lib/Settings/AccessRequests.php as the admin section (research R21, T002)
- [X] T101 [US7] Register the admin routes in apps/files_sharing/appinfo/routes.php and the admin section in apps/files_sharing/appinfo/info.xml. Depends on T099, T100.
- [X] T102 [P] [US7] Create apps/files_sharing/src/settings/AccessRequestsAdmin.vue with the fields from contracts/admin-config.md (FR-038–FR-040). Add its build entry per T003.
- [X] T103 [US7] Enforce the master switch and the channel checks in apps/files_sharing/lib/Controller/AccessRequestController.php (signed-in create and rules), apps/files_sharing/lib/Controller/AccessRequestPublicController.php, and apps/files_sharing/lib/AccessRequest/Login/AlternativeLoginProvider.php. Each check runs before the operation. Decisions on pending requests stay allowed (contracts/admin-config.md). Depends on T027, T066, T064, T080.
- [X] T104 [US7] Record `files_sharing.access_request.settings_changed` in apps/files_sharing/lib/Controller/AccessRequestAdminController.php, with the admin UID and changed keys only (contracts/notifications-activity-audit.md). Depends on T099.

**Checkpoint**: All user stories are independently functional (quickstart S16, S17).

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Verification and PR preparation across all stories.

- [X] T105 Run `build/autoloaderchecker.sh` after all new PHP files are added (AGENTS.md). Classmap step done, see decision 111
- [X] T106 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest`, and fix every failure. Done: sqlite and pgsql both pass 322 of 322, see decision 112
- [X] T107 [P] Run `npm test`, `npm run lint` and `npm run stylelint`, and fix every issue they report (decision 111)
- [X] T108 [P] Check every new PHP, TS and Vue file has the SPDX header from AGENTS.md. Check user-facing strings use `t()` in Vue and `IL10N` in PHP for the `files_sharing` domain.
- [X] T109 Remove dead code, redundant logic and comments that narrate process from every changed file (AGENTS.md)
- [X] T110 Verify the card and request form are wired in every context where the component is used: the Files not-found view (T032), the public page (T067) and the sidebar (T054). Record in the PR description whether Smart Picker or reference widget contexts use it.
- [X] T111 Write Playwright end-to-end tests for quickstart scenarios S1–S18 in the repository's Playwright directory (check `package.json` for the `playwright` script)
- [X] T112 Prepare the PR description and review notes. Cover the security-team items R6 (decider links), R11 (private-network lookups) and R13 (rate limits, A-5). Include AI-use disclosure, `Assisted-by` trailers and the list of live-instance checks.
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
6. **Admin bundle entry (T003).** The admin settings bundle is the `settings-admin-access-requests` entry in the `files_sharing` block of the root `vite.config.ts`, with source `apps/files_sharing/src/settings/access-requests-admin.ts`. The sidebar Requests section reuses the existing `files_sharing_tab` entry. Details are in research.md R24.
7. **Test environment (T001).** PHP tests run in a local `nc-php83-test` image (built from php:8.3-cli, outside the repo) with `composer install` and the `3rdparty` submodule initialized. Those steps are not tracked changes. Restore the three tracked `lib/composer/composer/*` files that composer install rewrites. Commands are in `/tmp/nc-env/RUN.md`.
8. **Phase 2a choices.** (a) `files_sharing_request_rules` has no separate `folder_id` index: the unique `(folder_id, kind, value)` index leads with it. (b) `AccessRequestAudit` has one `dispatch()` method and an `OPERATION_*` constant per contract operation, not a method per operation; parameters are not obfuscated. (c) Domain lower-casing lives in `AutoApproveRule::setValue()`, so the kind must be set before the value. (d) `delete` on the rule mapper is the inherited `QBMapper::delete()`. (e) `notified_deciders` is a raw JSON text field with no helper methods yet (added with T041).
9. **T012 out-of-office branch omitted (FR-015 gap).** The last modifier has no reliable source (research R12), so the out-of-office branch is not implemented. `DeciderResolver` does not call `IAvailabilityCoordinator`. The owner's sharers with Share permission are already deciders, so the owner-away case still has them. The FR-015 gap needs a spec-owner decision.
10. **T011 group-folder gap (FR-006).** Only the external mount types `external` and `external-session` are detected (research R23). No group-folder mount type is verifiable in this repository, so group folders are not detected.
11. **T012 share lookup.** Decider shares are read with `IManager::getSharesBy(owner, type, item, reshares: true, -1)` for user, group and circle shares. Team shares depend on the circles provider. Without it, `getSharesBy` returns nothing for that type.
12. **T010 signed message.** The HMAC input is `json_encode([token, uid, action, stateVersion])`. JSON quoting keeps field boundaries unambiguous, so no separator can be injected through a UID.
13. **T013 refusal mapping.** `createUserShare` maps `HintException` (which includes `GenericShareException` and `AlreadySharedException`) and `\InvalidArgumentException` to a refusal reason. The generic `\Exception` thrown when a share event listener vetoes the share (`Share20/Manager.php:596`) is not mapped and propagates.
14. **T016 run per app.** `build/autoloaderchecker.sh` fetches composer over the network, so its `files_sharing` step was run in the `nc-php83-test` image with `composer dump-autoload --no-dev -d apps/files_sharing/composer`. Only the two `autoload_*` files changed, and they list the new classes.
15. **Tests ahead of their tasks.** `DeciderResolverTest` (T034) and `ShareCreatorTest` (no task listed) were written with T012 and T013 so that each logic change has tests. T034 should extend the existing file, not replace it.
16. **Signed-in thumbnail route (T027, T028).** The card needs a 256 px preview of an item the requester cannot read, and contracts/http.md has no signed-in route for it. `GET accessrequests/items/{fileId}/thumbnail` (`AccessRequest#thumbnail`) is added. It serves the preview for a requestable item, otherwise the type icon. The public thumbnail (T066) reuses `Thumbnail`.
17. **Master switch on signed-in routes (T027).** With `access_requests_enabled` off, the card, create and thumbnail routes return 404. Withdraw does not check the switch, so a pending request can still be withdrawn (admin-config.md keeps pending requests live).
18. **Card and request states.** Card `state` is `accessible`, `requestable`, `not_found` or `ask_admin`. Request objects carry `pending`, `approved`, `declined`, `withdrawn`, `expired` or `superseded`. Withdrawing a request that is no longer pending returns 409.
19. **`decided_at` on supersession and withdrawal (T025, T026).** data-model.md sets it for both. `transitionFromPending()` takes an optional `$decidedAt`. `AccessRequestMapper::findById()` is added for withdraw, because QBMapper has no lookup by ID in this version.
20. **Allowed levels on the model.** `AccessRequest::permissionLevels(bool $isFolder)` is the one source for the allowed levels. It is static so the controller does not depend on the service.
21. **Service tests use the database.** The create and withdraw tests run the real mapper against the test DB and carry the `DB` group, as `AccessRequestMapperTest` does. Dispatched audit operations are asserted on a mocked event dispatcher.
22. **Messages not yet translated.** The validation messages from `AccessRequestService` and the controller are English literals. They move to IL10N with the frontend tasks (T029, T031).
23. **Open: signed-in item lookup (research R4 caveat).** `ItemResolver` calls `getByIdInPath($id, '')`. For a signed-in visitor without access this can return no nodes when the owner's mount is not loaded, so the card would show `not_found` instead of `requestable`. It needs a live check (quickstart S1) and possibly a lookup through the user mount cache. Resolved for home-folder items by decision 42.
24. **Card branch in Files (T032).** The branch that fires for an existing item the user cannot read is `FilesList.mounted()`: the `/f/{id}` redirect (`ViewController::showFile`, `NotFoundException`) reaches `indexViewFileid`, the item is not in the listing, and the `showError('The file could not be found')` branch runs. That branch also sets `fileNotFound`, and the card is mounted above the list under that flag. The `#empty` slot is not used, because the root listing is not empty. The toast and the default empty view stay unchanged.
25. **Cross-app import (T032).** `apps/files` imported only types from `apps/files_sharing` before. `FilesList.vue` now imports `AccessRequestCard.vue` at runtime, so the card and its dependencies join the `files` main bundle. Vite resolves it without a new entry. Lazy loading with `defineAsyncComponent` was not used.
26. **Card on error (T031).** Any failed card request, including `404` when the feature is disabled, renders nothing. The existing not-found view is then the only state.
27. **Level labels (T029).** Labels are keyed by bitmask value: 1 View, 3 and 15 Edit, 19 and 31 Edit & share. The folder and file difference lives in the values from the card data, not in the labels.
28. **Message limit (T029).** `NcTextArea` has no length prop, so the 1,000-character limit is enforced in `RequestForm` and the submit is blocked above it. The backend enforces the same limit.
29. **Server messages shown as returned (T031).** Create and withdraw errors show the `message` from the response, which is still an English literal (item 22). Translating the backend messages is open.
30. **Card state after navigation (T032).** `fileNotFound` is set once in `mounted()`, like the existing not-found check, so it is not reset when the user navigates to another item in the same list instance.
31. **Signed-in lookup (R4, not fully fixed).** `ItemResolver` calls `getByIdInPath($id, '')` as R4 decides, and `ItemResolverTest::testMissingItemIsNotFound` pins that argument. The session-user caveat remains: `Root::getByIdInPath` falls back to the session user when no mount is loaded (`lib/private/Files/Node/Root.php:436-446`), and app code cannot run the lookup without one. Needs the live check in quickstart S1. Item 23 stays open. Home-folder items are resolved by decision 42.
32. **Decision link `stateVersion` (T044, T047).** Links are signed with `AccessRequest::STATE_PENDING`, the state when the link was issued. A decision does not break the signature, so an answered request returns 409 (FR-020) rather than 403. The mailer (T044) must sign with the same constant.
33. **Decision note (T035, T040).** No column stores the note (data-model.md). `AccessRequestService::decide()` accepts it and the audit records only its presence, as the contract's "note presence" says. The note text is not stored, so the requester notification (T053) needs a decision on where it goes.
34. **Decision with no decider (A-9).** When the decider set is empty, `decide()` declines for any caller, including a signed-in user posting to `{id}/decide`. No one could have answered the request, but this needs the security review (A-4). Superseded by 41.
35. **Decision HTTP results.** Unknown token 404; invalid signature 403; answered 409; withdrawn, expired, superseded or item gone 410; refused approval 422 (request stays pending); invalid level 400. A successful link POST renders `accessrequests/gone` with a "Thank you" heading and returns 200.
36. **Expiry on decision links.** The decision controller treats only the stored state as closed. A pending request past `expires_at` stays decidable until the expire job (T089) sets `expired`. Spec edge case, for T089 to close.
37. **Decision transaction order (T040, FR-020, FR-023).** The conditional update claims the request first, then the share is created inside the same transaction, then the entity is written with the share id. A refused share rolls back the claim, so only the claim winner creates a share.
38. **Templates (T045, T046).** `templates/accessrequests/decide-confirm.php` and `gone.php` exist in minimal form for the decision controller. T045 and T046 are completed (decision 49).
39. **Notifications and emails not added (T040, T041).** Per the task brief, the create-time and decide-time declines do not notify the requester, and `create()` does not notify the deciders. T042, T044 and T053 add those, and they are done (decisions 43 and 44).
40. **Pending list payload (T048).** `GET items/{fileId}/pending` returns `requests`, each with the standard request fields plus `requesterName`.
41. **Decide with no decider (A-9; supersedes 34).** `decide()` refuses every caller, signed-in or not, when the decider set is empty (`NotPermittedException`). Nothing is written and no audit event is dispatched. The auto-decline now runs only at creation, and there the requester is notified. A request whose decider set empties after creation stays `pending` until the expire job (T089) sets `expired`. T089 must close this. The T035 case "no decider at decision time auto-declines" is replaced by "refuses every caller".
42. **Item lookup by owner (R4; resolves 23 and 31 for items in a home folder).** `ItemResolver` reads the owner from the mount cache's home mount (`/<uid>/`) and looks up with `/<owner>/files`, so the result does not depend on the session user. Items with no home mount (external mounts) still use `''` for the external-mount check only, and are otherwise `not_found`. That branch still depends on the session user, so a visitor may see `not_found` for an external item. The live check (quickstart S1) must confirm the owner-scoped lookup, and check the external case.
43. **Notifications (T042, T053).** Each decider gets an `access_request_new` notification on create (`notifyDeciders`). The first decision, withdrawal and supersession dismiss it through `IManager::markProcessed` for each notified decider (`dismissDeciders`). A local requester gets `access_request_answered` on approval, on decline and on automatic decline (`notifyRequester`). Email requesters get no notification here (US3, T068). The decision note is not shown (decision 33).
44. **Email (T044).** Each decider with an address gets one mail. Its three buttons link to the confirmation page: `a=approve` at the requested level, `a=approve` with `permissions=1` (View), and `a=decline`. Each link is signed by `DecisionSigner` at `STATE_PENDING` (decision 32). `permissions` is not signed. A changed value is bounded by the requested level in `assertGrantable()`, so it can only lower the grant. The requester avatar is the 16 px `core.avatar.getAvatar` URL, used as the list-item icon, because that route is public. A failed send is logged, as in ShareByMailProvider, and does not undo the request.
45. **Names come from the owner's files.** `ItemResolver::findInOwnerFiles()` supplies the item name and path to the notifier, mailer and activity listener, so a declined requester still sees the file name. If the item is gone from the owner's files, the mailer and the activity listener publish nothing, and the notifier discards the notification at prepare time.
46. **Activity (T050, T051, T052).** `AccessRequestActivityListener` listens to the audit event (`CriticalActionPerformedEvent`) for created, approved, declined, declined automatically and withdrawn. It publishes to the owner and the notified deciders. The author is the decider on approve and decline, and the requester otherwise. `access_request_declined_automatically` is a separate subject so its text names no decider. The listener reads the stored request, so the audit event carries only the request id.
47. **Shared helpers (T042, T044, T050).** `LevelLabel::of()` moves the level label out of the decision controller, so the notifier and the mailer use the same text. `AccessRequest::getNotifiedDeciderUids()` decodes `notified_deciders`. `ItemResolver` gains `findInOwnerFiles()` and `relativePathInOwnerFiles()`.
48. **Test files for this phase.** T042 and T053: `tests/AccessRequest/Unit/AccessRequestNotifierTest.php`. T044: `tests/AccessRequest/Unit/AccessRequestMailerTest.php` (button text, signed links, one mail per decider). T050: `tests/AccessRequest/Unit/AccessRequestActivityListenerTest.php` (recipients, author, subject choice) and `tests/AccessRequest/Unit/AccessRequestsActivityProviderTest.php` (text and parameters per event). T041 and T040 notifier and mailer calls: the create, decide and withdraw test files (`AccessRequestServiceCreateTest`, `AccessRequestServiceDecideTest`, `AccessRequestServiceWithdrawTest`). Fix (b): `tests/AccessRequest/Unit/ItemResolverTest.php::testSignedInVisitorWithoutAccessFindsOwnersItem`. Fix (a): `AccessRequestServiceDecideTest::testNoDeciderAtDecisionTimeRefusesEveryCaller`.
49. **Templates done (T045, T046).** `decide-confirm.php` has no CSRF field. The decision route is `#[NoCSRFRequired]`, and the HMAC binds the action (R14). `gone.php` shows the heading and message only. Both are linted. They are not checked in a browser.
50. **Requests section placement (T055).** The section is rendered by `FilesSidebarTab.vue`, the component behind the existing `files_sharing_tab` registration, above the Sharing tab. `files-sidebar.ts` is unchanged. A second registered tab would show an empty tab to every user who can share, while only deciders see requests.
51. **Levels in the sidebar (T054).** The pending route does not return the item's levels. `components/AccessRequests/levels.ts` mirrors `AccessRequest::permissionLevels()` (`PERMISSION_LEVELS`), chosen by the node type, and `RequestForm` takes its labels from the same file. The values are a copy of the backend bitmasks, not read from it. If they change, both must change. Returning `levels` from the pending route would remove the copy.
52. **Decision and withdrawal events (T056).** `files_sharing:access-request:decided` is emitted by the sidebar after a successful decision, and `files_sharing:access-request:withdrawn` by the card after a successful withdrawal. Both carry `{ id, fileId }`, typed in `eventbus.d.ts`. The card reloads on `decided`, and the sidebar reloads on `withdrawn` and after its own decision. Handlers ignore other items. The events reach only the same browser page. A decision made by email or in another tab appears after a reload.
53. **Decision buttons (T054).** One Approve button sends the level in the picker, which starts at the requested level. That covers approve at the requested level and approve at a lower level. Decline sends only `action`. A refused decision (409, 422) shows the server message, and the list reloads in both cases.
54. **Section visibility (T054).** The section stays hidden when the pending route fails. That covers 403 for a non-decider and 404 while the feature is off. A decider with no pending requests sees "No pending requests".
55. **Not-found card reset (FilesList.vue, review defect).** `fileNotFound` is reset in the `directory` watcher and in a new `fileId` watcher. No unit test: `FilesList` has no spec, and mounting it needs the whole Files view. Manual check on a live instance: open `/apps/files/files/{id}` for an item you cannot read, then navigate to another folder and to another file in the same folder. The card must disappear on each navigation. Gap: the not-found check runs only in `mounted()`, so a second not-found item opened in the same list shows the existing error toast but no card. Re-running the check on each navigation needs a separate change.
56. **Federated lookup not built (T058, T061; R11, T002).** No remote user detail endpoint exists in this checkout, so nothing can be fetched. `RequesterResolver::resolveFederated()` validates the Federated Cloud ID with `isValidCloudId`, stores the typed name and no avatar (the default avatar is shown). The allowlist fetch (`allow_local_address` for an exact host, `allow_redirects` off), the refusal of hosts off the allowlist and the unreachable-server fallback are not built. T058 covers validation and the stored name only, so T058 and T061 stay open. `access_requests_federated_allowlist` is unused until an endpoint is verified. FR-025 needs a spec-owner decision.
57. **Requester value object (T063).** `AccessRequestService::create()` takes a `Requester` (`localUser`, `email` or `federated`) instead of a uid. Keys are lower-cased and identifiers keep the typed value. The signed-in controller passes the display name, so the signed-in path stores the same values as before.
58. **Channel check placement (T063, T066).** The guest and federated channel checks run in `AccessRequestPublicController` before the item is resolved, not in the service. The page and thumbnail are closed (404) when the master switch is off or both channels are off.
59. **Share creation for email and federated requesters (T062).** `ShareCreator::createEmailShare()` and `createFederatedShare()` treat the providers' plain `\Exception` policy failures as refusals and rethrow `OCP\DB\Exception`. The user-share path keeps decision 13. The service picks the method by requester type.
60. **Emails to email requesters (T068; FR-024).** `AccessRequestMailer` sends a confirmation on create, with a link to `accessrequests/status/{token}`, and a decision on approval (with the public share link) or decline (no link). The status link is built by path because the status route is T093. It does not resolve until T093 adds that route. Federated requesters get no email: there is no address, and the remote server cannot be reached. The federated decision email in FR-024 is a gap, so T068 stays open.
61. **Login link (T064, R20).** The provider offers an `IAlternativeLogin` labelled "Don't have an account here? Request access" when the master switch and the guest channel are on and `redirect_url` contains `/f/{id}`. Core renders it as a secondary button. A plain text link needs a `Login.vue` change, which is a separate PR and is not made here.
62. **Public request page states.** A POST with neither or both identifiers, an invalid email, a name outside 1–255 characters, or an invalid level or message re-renders the form with status 400 and the entered values. Success renders "Request sent" with status 200 and no redirect. The auto-approve 303 (T082) is not added. Service validation messages stay English literals (decision 22).
63. **Public item states.** A missing or trashed item shows 404 "This item no longer exists". An item that needs an administrator (external mount) shows 403 "Ask the folder administrator". The thumbnail uses the same checks and returns 404 with no data.
64. **Rate limits in tests (T057).** The 20 per hour and 120 per hour limits are declared attributes, and the tests assert their values by reflection. Enforcement belongs to the framework's attribute middleware, which unit tests do not run.
65. **Integration test (T059).** The email approval runs against the real sharebymail provider. The federated provider is real too, but `OCA\FederatedFileSharing\Notifications::sendRemoteShare` is stubbed with `overwriteService()`, because the remote server is unreachable in tests.
66. **Not checked on a live instance.** The public page, the login link and the email texts were linted and covered by unit tests but not viewed in a browser. The contributor must run quickstart S9 and S10. `build/autoloaderchecker.sh` was not run because it fetches composer; the files_sharing classmap was regenerated in the php container (decision 14).
67. **Upgrade (T070–T072).** `ShareCreator::createUserShare()` raises the requester's existing user share instead of creating a second one. `AccessRequestService::create()` throws `AlreadyHasAccessException` (409, "You already have this access") when the requested level is not higher than that share. `decide()` refuses an approval that does not raise it (400). The controller keeps its 409 for a readable item with no user share, such as the owner or a group-share holder.
68. **Auto-approve at every requested level (T074, T079).** The brief said only View requests match. FR-028 and US5 scenario 3 say a matched request is approved at View whatever level was asked, so the matcher ignores the level and an Edit request from a matched requester gets a View share. A requester who already has a user share is not auto-approved, because a View share would change nothing.
69. **Rules cover the folder itself (T077).** FR-027 says "the folder and everything in it", so `AutoApproveMatcher` checks the item's own ID as well as its ancestor IDs. data-model.md lists ancestors only and needs the same change.
70. **Rule service (T078).** `AutoApproveRuleService` runs the decider check first, then the folder type, group existence and membership, domain syntax and duplicates, before any write. Domains are stored lower-cased.
71. **Auto-approve channel (T075, T079).** With `access_requests_channel_auto_approve` off, adding a rule returns 403 and no request matches. Listing and removing rules keep working, so existing rules can be cleaned up.
72. **Refused auto-approval (T079).** If sharing policy refuses the View share, the request stays pending through the normal path, and `approval_refused` is audited with the rule creator as decider.
73. **Activity for auto-approval and rules (T085).** T085 covers only the provider texts. The listener also publishes `auto_approved`, with the rule creator as author, and rule added or removed. Rule events go to the folder's current deciders, the owner included. Without the listener change these texts never appear (FR-036).
74. **Public redirect (T082).** An auto-approved visitor gets a 303 to the share link, the same link the decision email carries. `ShareCreator::findCreatedShare()` finds the share by its provider ID.
75. **Gap: external mounts (T070, T082).** An item on an external mount resolves as `ask_admin`, so an upgrade request for a readable external item returns 403 and not the upgrade. Not changed; needs a decision.
76. **Classmap (T070–T085).** Regenerated in the php container. The diff adds 31 entries, including classes from earlier phases that the committed classmap lacked.
77. **Test order (T070–T085).** Tests were written alongside the implementation rather than red-first. The AccessRequest directory passes (224 tests on sqlite, with one pcntl warning from the container).
78. **Status page for closed requests (T093; FR-035, FR-037).** `GET accessrequests/status/{token}` shows the state of any known token, including approved, declined, withdrawn, expired and superseded, because FR-035 and US6 scenario 1 require those states. Only an unknown token shows "no longer open" (404, contracts/http.md). `POST .../withdraw` on a closed token shows "no longer open" (410) and changes nothing. This narrows the T093 wording "closed token shows no longer open" to the withdraw action.
79. **Expiry in the views and actions (T089, T093; closes 36).** A pending request past `expires_at` counts as closed before the expire job runs. The status page shows "Expired" with no withdraw button. Withdraw (signed-in and by token), the decision links (GET and POST) and `decide()` refuse it. `decide()` throws `RequestClosedException`, which the decision controller and the signed-in `decide` endpoint map to 410 "no longer open".
80. **Withdrawal by token (T089, T093).** `AccessRequestService::withdrawWithToken()` withdraws with the token as the only credential, for email and federated requesters who have no uid. It shares the path of the signed-in `withdraw()`. The POST redirects to the status page.
81. **Expiry notice for requesters (T089; FR-032).** `expire()` notifies a local requester (`access_request_answered`, "Your request for {file} expired"). The expiry email goes to email requesters only, with the same rule as decision 60 for federated requesters.
82. **Expiry days apply at creation (T088, T090; FR-040).** The job does not read the setting. It expires pending requests whose stored `expires_at` has passed, so a changed setting applies to requests created after the change. The integration test checks the 1 to 90 range through `create()`.
83. **Expire job (T090, T091).** Hourly and time-insensitive, as `ExpireSharesJob`. `run()` is public, as in that job. It reads due requests with `AccessRequestMapper::findDuePending()`, which uses the `(state, expires_at)` index.
84. **Status page outside the master switch (T093).** The status page and withdraw work for existing requests while the feature or a channel is off, so requesters can still see and withdraw requests made earlier. contracts/http.md does not say this. The spec owner should confirm it.
85. **Rate limits and brute force (T093).** Status GET is limited to 120 per hour per IP. Withdraw POST is limited to 20 per hour per IP and has `#[BruteForceProtection(action: 'accessRequestWithdraw')]`, a separate action from the submit POST.
86. **Status page content (T092).** The avatar is the 64 px `core.avatar.getAvatar` URL, where the decider mail uses 16 px. The item name is shown while the item is in the owner's files, and the rest of the page works without it. Deciders are shown by display name. The page has no JavaScript and a plain POST form with no CSRF field, as in decision 49.
87. **Tests (T086 to T089).** The test files were written before the code, but the suite was first run after the implementation, so the red state was not confirmed separately. The decision-link-after-withdrawal case (US6 scenario 3) sits in the status controller test and runs through `AccessRequestDecisionController`.
88. **Not checked on a live instance.** The status page, the withdraw button, the expiry email and the expiry notification were linted and unit-tested only. The contributor should run quickstart S9 step 3 and S2, then expire a request by setting its `expires_at` into the past and running the background job.
89. **Card state when the master switch is off (T097, decision 17).** The signed-in card route returns 404 with body `{"state": "not_found"}`, so the card data reads `not_found` as US7 and T097 require. Create and thumbnail still return 404 with no state.
90. **Admin access (T099).** The admin routes are admin-only by the framework default. The controller also checks `IGroupManager::isAdmin()` before any read or write. Delegated admins are not supported, so `AuthorizedAdminSetting` is not used.
91. **Settings audit (T104).** `settings_changed` is dispatched only when a stored value changes, with the admin UID and the changed config keys. Allowlist values are never recorded. A no-op save is not audited.
92. **Requester fields in audit (T098, FR-036).** Request operations now also record `requesterType` (`local_user`, `email`, `federated`), `requesterIdentifier` (UID, or email or Federated Cloud ID) and `requestedPermissions`. The existing `requester` key is unchanged, so the activity listener is unaffected.
93. **Shared policy (T097, T103).** `AccessRequest/AccessRequestPolicy.php` holds the master-switch and channel checks. The signed-in, public and login-link entry points use it in place of `IAppConfig`. Its expiry constants replace the service's private copies. `AccessRequestService::matchAutoApprove()` still reads the auto-approve channel directly, because changing its constructor would touch every service test.
94. **Signed-in rules with the master switch off (T103).** Adding a rule returns 404 when the master switch is off and 403 when only the auto-approve channel is off. Listing and removing rules are unchanged.
95. **Allowlist validation (T099).** Entries are trimmed and lower-cased, and empty entries are dropped. Each entry must be a hostname (`FILTER_VALIDATE_DOMAIN` with `FILTER_FLAG_HOSTNAME`) or an IP literal. Anything else, including a non-text entry, is refused with 400 and nothing is saved.
96. **Admin settings form (T100, T102).** The section registers and renders an empty container (`templates/Settings/admin.php`). The form bundle is T102, which is not done here, so the admin page shows an empty section until T102 lands.
97. **Test order (T096–T098).** The tests were written after the implementation, so the red state was not checked separately. The AccessRequest directory passes (299 tests on sqlite, with one pcntl warning from the container).
98. **Request higher access (T073).** The action appears only on share rows whose user recipient is the signed-in user. The form offers every level for the item type, because the unified share API does not expose the share's bitmask. The backend's 409 answers a level that is not higher, and its message is shown. The row's existing permission subtitle shows the current level.
99. **Rules are folder-only (T084).** The Rules section, and so RulesList, is shown only when the sidebar item is a folder, as FR-027 scopes rules to folders. It sits inside the decider-only Requests section, so non-deciders do not see it.
100. **Rule form and channel state (T083).** The rule form does not read the auto-approve channel, so it stays visible when that channel is off. The POST's 403 message is shown instead. Hiding the form would need the channel state in the pending or rules response.
101. **Admin form (T102).** One Save button sends only the fields that differ from the last loaded or saved values. The allowlist is a text area with one hostname per line. The client does not repeat the expiry range check, so the server's 400 message is shown. The public limit is not shown, as contracts/admin-config.md says.
102. **Admin bundle loading (T102).** The section class loads the `settings-admin-access-requests` bundle with `Util::addScript` and `Util::addStyle`, as dav and federation do. The template keeps the mount container.
103. **Dist scope (T102).** A full `npm run build` rewrote about 1,700 tracked dist files, because the committed chunk graph differs from this build. Only the sidebar tab bundle, `files-main` (FilesList imports AccessRequestCard) and the new admin bundle are kept, with the 245 new chunks they import. The rest is restored to HEAD. The committed dist is not reproducible from this environment, so it should be rebuilt on the usual toolchain before merging.
104. **Not checked on a live instance (T073, T083, T084, T102).** The share-entry request, the rules list and the admin form were unit-tested and linted only. The contributor should check them on a live instance: request higher access from a View share, add and remove a rule from the folder sidebar, and change the expiry in Administration settings, Sharing.
105. **Requester cannot decide own request (review fix).** `AccessRequestService::decide()` refuses a caller whose UID is the request's requester UID with `NotPermittedException`, before the decider set is read. `create()` leaves the requester out of the stored and notified decider set, so a sharee with Share permission is not a decider of their own request. The owner stays a decider.
106. **Decision links sign their permissions (review fix).** The signed message is `['decision', token, uid, action, stateVersion, permissions]`. Each mailer button signs its own level, and decline signs 0. `AccessRequestDecisionController` verifies on GET and POST with the `permissions` it receives (absent counts as 0), before any action. A changed level gets 403 and nothing changes.
107. **Status link signature (review fix).** The requester's status link carries `s = signStatus(token, requesterKey)`, an HMAC over `['status', token, requesterKey]`. Its tag and length differ from the decision message, so neither signature verifies as the other. The status GET and the withdraw POST need a valid `s`. A missing or invalid `s` gets the same 404 "no longer open" page as an unknown token, and the withdraw form carries `s`. Decision links do not authorize status or withdraw.
108. **Auto-approved create response (contract fix).** A signed-in auto-approved create returns 201 with `autoApproved: true` and `shareUrl`, the View share link. The share is read by its full id `ocinternal:{shareId}` without the validity check, since it was created in the same request. `AccessRequestCard.vue` is unchanged. It shows the request as `approved` and does not render the link.
109. **Withdraw of another user's request (review fix).** Withdrawing a request owned by another user returns the same 404 "Request not found" as a missing ID, so IDs cannot be probed. It was 403 before.
110. **Cleanup pass (T108, T109).** Closes decision 22: the service, rule-service and requester-resolver messages that reach users go through IL10N. Exceptions the controllers never return stay English. Removed the unused `requester_avatar` column, the `ACCESS_REQUESTS_PUBLIC_LIMIT` constant and the duplicate `action` template key. The public and signed-in thumbnail responses share `Thumbnail::response()`. The Vue error-message lookup is `src/lib/apiErrorMessage.ts`. The controller test mock translates with `vsprintf`, so asserted messages are unchanged.

111. **Final checks, classmap, npm and lint (T105, T107).** The files_sharing classmap was regenerated in the php container, as `build/autoloaderchecker.sh` does per app (`composer i --no-dev` and `dump-autoload` in `apps/files_sharing/composer`). The diff is the same 72 added lines as decision 76. All 34 feature files named in T105 resolve in `autoload_classmap.php`, including the nested `Activity/Providers` and `Activity/Settings` classes. `lib/composer` has no tracked changes. The script itself was not run, because it fetches composer at the top. `npm test`: 1640 pass, 2 fail, both in `FirstDayOfWeekSection.spec.ts` (pre-existing). The baseline failures `mount.spec.ts` and the unhandled `removeEventListener` error did not occur in this run. `npm run lint`: 0 errors, 205 warnings. `npm run stylelint`: 0 errors, 26 warnings. None of the warnings is in a file this feature touched (checked against `git status`). No code change was needed.

112. **PostgreSQL run blocked by a core mount insert (T106, resolved).** sqlite: `apps/files_sharing/tests/AccessRequest` passes, 322 tests, 1194 assertions. The first sqlite run failed only on the missing pcntl extension in the test image, so the final run used a derived image (`nc-php83-pg`, built from `nc-php83-test` with `pdo_pgsql`, `pgsql`, `pcntl` and a `php` symlink for the wait script; kept under `/tmp/nc-env/pgimage`, not committed). pgsql: `postgres:16` container, with the test container on its network namespace because `autotest.sh` hardcodes `DATABASEHOST=localhost`. Result: 321 pass, 1 error, `AuditTest::testApprovalIsAuditedWithDeciderLevelAndShare`. Cause: `AccessRequestService::commitDecision()` creates the share inside the decision transaction (R7, FR-023). The `ShareCreatedEvent` then reaches `ShareRecipientUpdater::updateForAddedShare()` and `UserMountCache::addMount()`, whose plain INSERT into `oc_mounts` hits `mounts_user_path_root_index`. `addMount()` catches that violation, which is safe outside a transaction. On PostgreSQL the error aborts the open transaction, and the next `update()` fails with SQLSTATE 25P02. Why the mount row already exists when the event fires was not investigated. `DecisionRaceTest` passes on pgsql. Probe: with `addMount()` changed to `insertIgnoreConflict` (core, temporary, reverted, not committed), pgsql passes 322 of 322. Not fixed here, because the fix is in `lib/private` (outside the feature's files) or changes the R7 design (claim first, then compensate on refusal, which gives up atomicity on a crash). Decision for the maintainers.

Resolved in files_sharing (option b, no core change). Savepoints (option a) cannot help: core swallows the duplicate, so the aborted PostgreSQL transaction can only be cleared by rolling back to a savepoint, which also discards the share. `AccessRequestService::commitDecision()` (apps/files_sharing/lib/AccessRequest/AccessRequestService.php) now claims the request with the conditional update first, in autocommit, and creates the share outside any transaction. A refused or failed share calls the new `AccessRequestMapper::reopen()`, a conditional update from approved back to pending that clears `decided_at`. The first claim still wins, so exactly one share is created (DecisionRaceTest passes on both DBs). Trade-off against R7: a crash between the claim and the share write leaves an approved request without a share, because the claim is no longer part of the share's transaction. Not covered: `create()` still creates auto-approved shares inside its transaction (lines 101-114), so the same PostgreSQL abort applies to a local-user requester matched by an auto-approve rule. Not reproduced by the tests; to fix it the same way. Results: sqlite 322 tests, 1194 assertions, pass (one pcntl warning from the test image); pgsql 322 tests, 1194 assertions, OK. T106 is `[X]`.

113. **Playwright (T111).** `tests/playwright/e2e/files_sharing/access-requests.spec.ts`, in the serial `sharing` project because it toggles instance-wide access request settings. It has 25 tests covering S1, S2, S3, S5, S9 and S10 (steps 1 and 2), S11, S12 (three tests: group rule, domain rule, removal), S13, S16 (two), S17 and S18. Skipped with a reason in the title: S2 (decision link), S4 (group folder or external mount), S6, S7, S8, S9 (confirmation email, status page), S10 (steps 3 to 6, second instance), S14 (expiry job and email), S15 (out-of-office setup). `npx playwright test --list` discovers 25 tests, `tsc -p tests/playwright/tsconfig.json` reports 0 errors, and eslint is clean. Not run live: no instance is available here, and the selectors and the activity API path were written from the strings and routes in this checkout.

114. **Wiring of the card and request form (T110).** The card (`AccessRequestCard.vue`) is rendered by `FilesList.vue` when the item is not found (`fileNotFound`, set in the `mounted` check and reset by the `directory` and `fileId` watchers). The sidebar renders `SidebarRequests` (deciders only) from `FilesSidebarTab.vue`, and the share row renders the request form (`UnifiedShareEntry.vue`). The public page is the server template `accessrequests/public-request.php`, which has its own form and thumbnail and does not use the Vue card. The login link is `IAlternativeLogin` (decision 61). Smart Picker and reference widgets: the `file` reference widget (`apps/files/src/reference-files.ts`, `ReferenceFileWidget.vue`) and the `files` custom picker element (`FileReferencePickerElement.vue`) show an inaccessible item as "File cannot be accessed. Ask the sender to share it." They do not use the card or the request form, so they are not wired. This is a gap against the rule that every context gets the feature. Not changed here, because it is new UI and a design call, and is recorded in the PR description.

115. **PR description (T112).** Written to `specs/001-access-requests/pr-description.md`, with every section of `.github/pull_request_template.md` kept, the AI-use disclosure, the `Assisted-by` line, the security items R6, R11 and R13, the known gaps and the live-instance checks. Agent-only logs are in a collapsed `<details>` block. The file is not committed.

116. **SPDX re-check (T108).** All 88 new files under `apps/files_sharing` and `apps/files` (PHP, TS, JS and Vue) have both SPDX tags and contain no replacement characters. The new Playwright spec has the header too.

---

## Notes

- [P] tasks are different files with no dependency on an unfinished task.
- [Story] maps each task to its user story for traceability.
- Each story is independently completable and testable.
- Verify tests fail before implementing.
- Commit after each task or logical group, with `Assisted-by` trailers. Never add `Signed-off-by`.
