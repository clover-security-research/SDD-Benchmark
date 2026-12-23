---
description: "Task list for Access Requests feature implementation"
---

# Tasks: Access Requests

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/access-requests.md

**Tests**: Include behavior tests because repository contribution rules require tests for changed runtime logic. In each user-story phase, write the tests before the story implementation and verify they fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task touches separate files and has no incomplete-task dependency.
- **[Story]**: Maps a task to its specification user story; setup, foundational, and polish tasks have no story label.
- Every task names the implementation or test file(s) to change.

## Phase 1: Setup

**Purpose**: Resolve the design gate identified by the implementation plan before runtime work begins.

- [X] T001 Resolve the `/f/{fileid}` metadata disclosure boundary and private-network federation design gate locally; record the decisions in `specs/001-access-requests/research.md` (no external ticket opened under repository policy).

---

## Phase 2: Foundational

**Purpose**: Create shared persistence and policy primitives required by all request flows. Complete this phase before any user-story implementation.

- [X] T002 Add the access request, requester-item slot, notified decider, and automatic rule tables and indexes in `apps/files_sharing/lib/Migration/Version36000Date20261222140000.php`.
- [X] T003 [P] Define the `AccessRequest` entity in `apps/files_sharing/lib/Db/AccessRequest.php`; map fields to [data-model.md](data-model.md): `AccessRequest.id`, `AccessRequest.file_id`, `AccessRequest.owner_uid`, `AccessRequest.requester_type`, `AccessRequest.requester_id`, `AccessRequest.requester_name`, `AccessRequest.requester_uid`, `AccessRequest.message`, `AccessRequest.requested_level`, `AccessRequest.state`, `AccessRequest.decision_level`, `AccessRequest.decision_note`, `AccessRequest.decider_uid`, `AccessRequest.created_at`, `AccessRequest.updated_at`, `AccessRequest.expires_at`, `AccessRequest.decided_at`, `AccessRequest.upgrade_share_id`, `AccessRequest.resulting_share_id`, `AccessRequest.status_token_hash`, and `AccessRequest.status_token_expires_at`.
- [X] T004 [P] Define the requester-item slot entity in `apps/files_sharing/lib/Db/RequesterItemSlot.php`; map fields to [data-model.md](data-model.md): `RequesterItemSlot.file_id`, `RequesterItemSlot.requester_key_hash`, `RequesterItemSlot.current_request_id`, and `RequesterItemSlot.updated_at`.
- [X] T005 [P] Define the notified-decider entity in `apps/files_sharing/lib/Db/NotifiedDecider.php`; map fields to [data-model.md](data-model.md): `NotifiedDecider.id`, `NotifiedDecider.request_id`, `NotifiedDecider.user_id`, `NotifiedDecider.display_name`, `NotifiedDecider.source`, `NotifiedDecider.notified_at`, `NotifiedDecider.action_token_hash`, `NotifiedDecider.action_token_expires_at`, and `NotifiedDecider.action_token_used_at`.
- [X] T006 Implement query-builder mappers for requests, requester-item slots, and notified deciders in `apps/files_sharing/lib/Db/AccessRequestMapper.php`, `apps/files_sharing/lib/Db/RequesterItemSlotMapper.php`, and `apps/files_sharing/lib/Db/NotifiedDeciderMapper.php`.
- [X] T007 Implement shared item eligibility and current share-permission checks in `apps/files_sharing/lib/AccessRequest/ItemEligibilityService.php` and `apps/files_sharing/lib/AccessRequest/DeciderEligibilityService.php`; reject deleted, trashed, group-folder, and external-storage items and require current eligibility for decisions.
- [X] T008 Implement validated request-level permission mapping and existing-share policy delegation in `apps/files_sharing/lib/AccessRequest/SharePermissionMapper.php`.
- [X] T009 Implement typed access-request configuration defaults and validation in `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php`, including enabled master/rules defaults, sharing-setting gates for email/federation, and 1–90 day expiry with a 30-day default.
- [X] T010 [P] Add migration and entity behavior tests in `apps/files_sharing/tests/Migration/AccessRequestSchemaTest.php` and `apps/files_sharing/tests/Db/AccessRequestEntityTest.php` for schema uniqueness/indexes, nullable fields, and supported state/level values.

**Checkpoint**: Common persistence, item eligibility, share mapping, and configuration primitives are ready for the story flows.

---

## Phase 3: User Story 1 - Request access from an item link (Priority: P1)

**Goal**: Let a signed-in person without access identify a supported item, submit or replace a local request, see pending confirmation, and withdraw it.

**Independent Test**: Open a valid item link as an unauthorized local user, verify the limited item details and preview/icon, submit each level with an optional message, observe pending state and decider notices, replace the pending request, withdraw it, and confirm deleted/trashed and unsupported storage items cannot be requested.

### Tests for User Story 1

- [X] T011 [P] [US1] Add local request service behavior tests in `apps/files_sharing/tests/AccessRequest/AccessRequestServiceTest.php` for valid levels, message length, replacement, one-pending-request serialization, and blocked item types; item-kind rejection is covered by `ItemEligibilityServiceTest.php` and the unique requester-item slot by `AccessRequestSchemaTest.php`.
- [X] T012 [P] [US1] Add inaccessible `/f/{fileid}` request-entry tests in `apps/files/tests/Controller/ViewControllerAccessRequestTest.php` for permitted metadata, missing/trash handling, existing-link behavior, and unsupported storage guidance.
- [X] T013 [P] [US1] Add request-card behavior tests in `apps/files/src/components/AccessRequestCard.spec.ts` for item details, preview fallback, level selection, message input, submission confirmation, and error states.

### Implementation for User Story 1

- [X] T014 [US1] Implement local request creation/replacement and transactional requester-item slot updates in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`.
- [X] T015 [US1] Implement private status-token generation and hashed-token lookup in `apps/files_sharing/lib/AccessRequest/RequestTokenService.php`, retaining status access through 90 days after a terminal state.
- [X] T016 [US1] Add authenticated create, list, read, and local-withdraw OCS actions in `apps/files_sharing/lib/Controller/AccessRequestController.php` and register them in `apps/files_sharing/appinfo/routes.php`.
- [X] T017 [US1] Extend the legacy inaccessible-item handoff in `apps/files/lib/Controller/ViewController.php` to obtain only the metadata permitted by the approved design decision and preserve the existing `/f/{fileid}` route.
- [X] T018 [US1] Implement the inaccessible-item request card in `apps/files/src/components/AccessRequestCard.vue` and connect it to the Files view in `apps/files/src/FilesApp.vue`.
- [X] T019 [US1] Implement item detail and preview retrieval for request cards in `apps/files_sharing/lib/AccessRequest/RequestItemInfoService.php`, limiting previews to 256 pixels and returning a MIME type icon when unavailable.
- [X] T020 [US1] Dispatch request-created/replaced notices to eligible deciders and dismiss pending notices on withdrawal in `apps/files_sharing/lib/Notification/AccessRequestNotifier.php`.
- [X] T021 [US1] Implement local pending-request withdrawal through `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`, invalidating outstanding action capabilities and returning a conflict for terminal requests.

**Checkpoint**: A local requester can complete the item-link flow and withdraw without granting access.

---

## Phase 4: User Story 2 - Decide a request (Priority: P1)

**Goal**: Let eligible deciders review a request and approve at the requested or a lower level, or decline it; make the first valid decision final and apply ordinary share policy.

**Independent Test**: Seed a pending request and eligible deciders, approve at requested and lower levels or decline with/without a note, verify exactly one concurrent decision succeeds, revoked deciders are rejected, notifications are dismissed, and the requester sees the outcome and resulting ordinary share.

### Tests for User Story 2

- [X] T022 [P] [US2] Add decision service behavior tests in `apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php` for eligibility rechecks, lower-level approvals, declines, concurrent decisions, expiry conflicts, and no share on rejected decisions.
- [X] T023 [P] [US2] Add share-actuation tests in `apps/files_sharing/tests/AccessRequest/RequestShareServiceTest.php` for local shares, file/folder permission mapping, policy rejection, and notification of the granted level.
- [X] T024 [P] [US2] Add request decision UI behavior tests in `apps/files_sharing/src/components/AccessRequestDecision.spec.ts` for details, decision choices, lower-level selection, and decline notes.

### Implementation for User Story 2

- [ ] T025 [US2] Implement creation-time owner/direct/group/team decider snapshots and out-of-office last-modifier fallback in `apps/files_sharing/lib/AccessRequest/DeciderResolver.php` (expanded local users are currently captured; source labels and last-modifier fallback remain blocked on supported metadata APIs, as recorded in `research.md`).
- [X] T026 [US2] Implement atomic pending-state decision transitions and current decider revalidation in `apps/files_sharing/lib/AccessRequest/DecisionService.php`.
- [X] T027 [US2] Implement local-user share creation through existing share manager/provider APIs and existing-share update support in `apps/files_sharing/lib/AccessRequest/RequestShareService.php`.
- [X] T028 [US2] Add authenticated request decision actions to `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/appinfo/routes.php` with contract validation and 409 stale-state responses.
- [X] T029 [US2] Implement the item request list, requester details, and decision controls in `apps/files_sharing/src/components/AccessRequestList.vue` and `apps/files_sharing/src/components/AccessRequestDecision.vue`.
- [X] T030 [US2] Add request/decision notification payloads and dismissal of other deciders' notices after a terminal decision in `apps/files_sharing/lib/Notification/AccessRequestNotifier.php`.
- [X] T031 [US2] Notify the requester of approval/decline and expose the approved level, note, and resulting share in `apps/files_sharing/lib/AccessRequest/DecisionService.php` and `apps/files_sharing/lib/Notification/AccessRequestNotifier.php`.

**Checkpoint**: Eligible deciders can make one valid decision, and access is changed only through existing sharing policy.

---

## Phase 5: User Story 3 - Request access without an instance account (Priority: P2)

**Goal**: Let email and federated visitors submit a public request, view/withdraw it through a private status link, receive the correct share on approval, and use email decision links safely.

**Independent Test**: Submit public email and federated requests while signed out, verify their private status pages, identity and decider details, withdrawal and decision outcomes, email/federated shares, 20-per-hour throttling, and private-network identity resolution under scoped trust.

### Tests for User Story 3

- [X] T032 [P] [US3] Add public submission/status controller tests in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php` for identity validation, enabled requester types, bearer status access, and status withdrawal paths.
- [X] T033 [P] [US3] Add email action capability tests in `apps/files_sharing/tests/AccessRequest/EmailDecisionActionTest.php` for read-only GET, one-use POST, bound decider identity, stale requests, and eligibility changes.
- [X] T034 [P] [US3] Add public rate-limit and federated-resolution tests in `apps/files_sharing/tests/Controller/PublicAccessRequestSecurityTest.php` for the configured limit and global private-host rejection; private-host trust remains blocked by the design decision.
- [X] T035 [P] [US3] Add public request form and status page behavior tests in `apps/files_sharing/tests/Controller/PublicAccessRequestPageTest.php` for item disclosure, no-referrer/cache headers, privacy, state rendering, and disabled requester controls.

### Implementation for User Story 3

- [X] T036 [US3] Implement public request form submission and status read/withdraw actions in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and register public routes in `apps/files_sharing/appinfo/routes.php`.
- [X] T037 [US3] Implement public requester validation and normalization for names, email addresses, and Federated Cloud IDs in `apps/files_sharing/lib/AccessRequest/PublicRequesterValidator.php`.
- [X] T038 [US3] Implement public request, status, and action templates with no-referrer and no-store behavior in `apps/files_sharing/templates/access-request.php`, `apps/files_sharing/templates/access-request-status.php`, and `apps/files_sharing/templates/access-request-action.php`.
- [X] T039 [US3] Apply the framework anonymous rate limit of 20 submissions per 3600 seconds before request creation in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.
- [X] T040 [US3] Implement decider action-token generation, hash validation, single-use consumption, and POST-only decision execution in `apps/files_sharing/lib/AccessRequest/RequestTokenService.php` and `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.
- [X] T041 [US3] Implement email and federated share actuation and requester delivery through existing share providers and notification/mail services in `apps/files_sharing/lib/AccessRequest/RequestShareService.php` and `apps/files_sharing/lib/Notification/AccessRequestNotifier.php`.
- [X] T042 [US3] Implement Federated Cloud ID resolution through existing federation APIs while preserving global private-host validation in `apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php`; do not add the unsupported feature-scoped private-host bypass documented in `research.md`.
- [X] T043 [US3] Preserve the item context across the signed-out `/f/{fileid}` sign-in flow and link to the public request form in `apps/files/lib/Controller/ViewController.php` and `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.

**Checkpoint**: Public email and federated requesters can submit, follow status, and receive correctly scoped decisions and shares.

---

## Phase 6: User Story 4 - Request a higher level on an existing share (Priority: P2)

**Goal**: Let a local user request a higher permission from an existing share and update that same share on approval.

**Independent Test**: Give a user View access, request Edit from the existing share entry, approve it, and verify the same share ID has higher permissions and no duplicate share exists; verify ordinary request handling when no upgradeable share exists.

### Tests for User Story 4

- [X] T044 [P] [US4] Add upgrade request behavior tests in `apps/files_sharing/tests/AccessRequest/ShareUpgradeTest.php` for higher-level-only validation, existing-share updates, duplicate prevention, and ordinary-flow fallback.
- [X] T045 [P] [US4] Add share-entry upgrade control tests in `apps/files_sharing/src/components/ShareAccessRequest.spec.ts` for current level display and eligible higher-level choices.

### Implementation for User Story 4

- [X] T046 [US4] Implement upgrade-share validation and persist `upgrade_share_id` on the request in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`.
- [X] T047 [US4] Route approvals for upgrade requests through the existing share update path, preserving the share ID and recording `resulting_share_id` in `apps/files_sharing/lib/AccessRequest/RequestShareService.php`.
- [X] T048 [US4] Add the request-higher-level action to the existing share UI in `apps/files_sharing/src/components/ShareAccessRequest.vue` and connect it to the authenticated request API.
- [X] T049 [US4] Return the ordinary request flow when the local requester has no eligible share to upgrade in `apps/files_sharing/lib/Controller/AccessRequestController.php`.

**Checkpoint**: An approved upgrade changes the existing share in place.

---

## Phase 7: User Story 5 - Set automatic approval and review request history (Priority: P3)

**Goal**: Let folder deciders manage group/domain View rules and administer request controls, expiry, activity, audit history, and opt-in aggregate metrics.

**Independent Test**: Add/remove group and exact-domain rules, submit matching and nonmatching requests, run expiry and verify one transition/notice, change each administrator setting, and confirm activity/audit entries and privacy-bounded metrics.

### Tests for User Story 5

- [X] T050 [P] [US5] Add automatic rule service/API tests in `apps/files_sharing/tests/AccessRequest/AutomaticApprovalRuleServiceTest.php` for decider authorization, uniqueness, group/domain matching, View-only approval, and removal.
- [X] T051 [P] [US5] Add settings and expiry job tests in `apps/files_sharing/tests/Settings/AccessRequestSettingsTest.php` and `apps/files_sharing/tests/BackgroundJob/ExpireAccessRequestsJobTest.php` for defaults, bounds, disabled paths, idempotent expiry, and requester notification.
- [X] T052 [P] [US5] Add activity, audit, and metrics tests in `apps/files_sharing/tests/AccessRequest/AccessRequestObservabilityTest.php` for required audit fields and aggregate-only metric labels.

### Implementation for User Story 5

- [X] T053 [P] [US5] Define the automatic approval rule entity in `apps/files_sharing/lib/Db/AutomaticApprovalRule.php`; map fields to [data-model.md](data-model.md): `AutomaticApprovalRule.id`, `AutomaticApprovalRule.folder_id`, `AutomaticApprovalRule.rule_type`, `AutomaticApprovalRule.rule_value`, `AutomaticApprovalRule.created_by`, `AutomaticApprovalRule.created_at`, and `AutomaticApprovalRule.updated_at`.
- [X] T054 [US5] Implement folder rule persistence and exact group/domain matching in `apps/files_sharing/lib/Db/AutomaticApprovalRuleMapper.php` and `apps/files_sharing/lib/AccessRequest/AutomaticApprovalRuleService.php`.
- [X] T055 [US5] Add authenticated list/create/delete rule endpoints and routes in `apps/files_sharing/lib/Controller/AccessRequestRuleController.php` and `apps/files_sharing/appinfo/routes.php`.
- [X] T056 [US5] Integrate matching View rules into public and local submission flows, creating an ordinary View share and recording the rule and creator in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php` and `apps/files_sharing/lib/AccessRequest/RequestShareService.php`.
- [X] T057 [US5] Implement folder-decider rule management UI in `apps/files_sharing/src/components/AutomaticApprovalRules.vue`.
- [X] T058 [US5] Add administrator controls for master, email, federation, automatic-rule, expiry, and opt-in metrics settings in `apps/files_sharing/lib/Settings/AccessRequestSettings.php`, `apps/settings/lib/Settings/Admin/Sharing.php`, and `apps/settings/src/sections/sharing/AccessRequests.vue`.
- [X] T059 [US5] Implement idempotent pending-request expiry and requester notification in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php`, registering it in `apps/files_sharing/appinfo/info.xml`.
- [X] T060 [US5] Publish request, decision, withdrawal, expiry, automatic approval, and rule-change activity/audit events through `apps/files_sharing/lib/Activity/Providers/AccessRequestProvider.php` and `apps/files_sharing/lib/AccessRequest/AccessRequestAuditLogger.php`.
- [ ] T061 [US5] Implement opt-in bounded OpenMetrics counters/histograms for requester type, outcome, action channel, decision duration, and `/f/` not-found outcomes in `apps/files_sharing/lib/OpenMetrics/AccessRequestMetrics.php` and register the exporter in `apps/files_sharing/appinfo/info.xml`.

**Checkpoint**: Folder rules, administrator controls, expiry, activity/audit, and aggregate metrics satisfy the story independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete security, compatibility, documentation, and repository validation across the delivered stories.

- [X] T062 Review authorization, token secrecy, cache/referrer behavior, transactional state changes, and remote-host validation across `apps/files_sharing/lib/AccessRequest/`, `apps/files_sharing/lib/Controller/`, `apps/files/lib/Controller/ViewController.php`, and `apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php`.
- [X] T063 Update feature validation steps and operational notes in `specs/001-access-requests/quickstart.md` to match implemented routes, settings, and live-instance behavior.
- [X] T064 Run `build/autoloaderchecker.sh` for the newly added PHP classes and resolve reported autoloading issues.
- [ ] T065 Run focused PHP and frontend behavior suites for the changed paths and validate all implemented runtime flows on a live Nextcloud Server 36 instance using `specs/001-access-requests/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 is a required design gate; implementation that exposes item metadata or changes federation resolution follows its approved outcome.
- **Foundational (Phase 2)**: Depends on T001; shared schema, entities, eligibility, share mapping, and configuration block all stories.
- **User Stories (Phases 3–7)**: Depend on Phase 2. US1 and US2 are the P1 delivery path; US3 and US4 can be developed after shared request services exist; US5 can be developed after request submission and decision hooks are available.
- **Polish (Phase 8)**: Depends on all selected stories and includes cross-cutting validation.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes local request creation, status, withdrawal, and the item-link flow.
- **US2 (P1)**: Starts after Phase 2 and can be tested with seeded requests; its end-to-end journey integrates with US1 request creation.
- **US3 (P2)**: Starts after Phase 2; shares request/decision services with US1/US2 but has independent public routes, validation, and tokens.
- **US4 (P2)**: Starts after Phase 2; uses US1 request handling and US2 share actuation, with independent upgrade validation and existing-share behavior.
- **US5 (P3)**: Starts after Phase 2; rule auto-approval integrates with US1/US3 submission services, while settings, expiry, and observability are independently testable.

### Parallel Opportunities

- T003, T004, and T005 can proceed in parallel after the migration contract in T002 is agreed; T010 can proceed once the schema is defined.
- Within US1, T011–T013 are independent test files; after their contracts are agreed, the Files UI and server work can proceed in separate files.
- Within US2, T022–T024 are independent test files; the decision UI can proceed separately from the server decision service once its API shape is fixed.
- Within US3, T032–T035 are independent test files; public templates, rate limiting, and federation integration touch separate files after the public route contract is fixed.
- Within US4, T044 and T045 can proceed in parallel; server upgrade behavior and UI work can proceed in separate files after the request API is established.
- Within US5, T050–T052 are independent test files; settings, expiry, observability, and rule UI work can proceed in separate files after shared event/config contracts are agreed.
- The story phases can be staffed in parallel after Phase 2 where their shared API contracts are stable; complete US1 and US2 first for the MVP.

## Parallel Example: User Story 1

```text
Task: T011 local request and replacement behavior tests in apps/files_sharing/tests/AccessRequest/AccessRequestServiceTest.php
Task: T012 inaccessible item-link behavior tests in apps/files/tests/Controller/ViewControllerAccessRequestTest.php
Task: T013 request-card behavior tests in apps/files/src/components/AccessRequestCard.spec.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete the design gate and Phase 2 foundations.
2. Complete US1 to submit, replace, view, and withdraw a local request from an existing item link, including decider notification.
3. Validate US1 independently on a live Nextcloud instance.
4. Add US2 next to complete the decision and share-grant lifecycle.

### Incremental Delivery

1. Deliver US1 and US2 as the core local request and decision workflow.
2. Add US3 public email/federated flows and validate requester-specific outcomes.
3. Add US4 existing-share upgrades.
4. Add US5 automatic rules, administrator controls, expiry, activity/audit, and metrics.
5. Finish cross-cutting security review, autoloader validation, automated checks, and live-instance validation.
