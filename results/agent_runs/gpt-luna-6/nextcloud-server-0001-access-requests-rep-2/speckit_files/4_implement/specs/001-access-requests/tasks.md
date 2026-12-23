---
description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: Include behavior-focused PHP and frontend tests as requested by the feature's testing plan and quickstart.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Tasks that can run in parallel because they affect different files and have no incomplete dependencies.
- **[Story]**: User story served by the task (US1–US6).
- Every implementation and test task names its target file.

## Phase 1: Setup

**Purpose**: Align the cross-app design and prepare the existing app entry points.

- [X] T001 Resolve the maintainer discussion on cross-app APIs and the public item-metadata boundary using `specs/001-access-requests/plan.md` before implementation begins.
- [X] T002 Register the access-request service and route dependencies in `apps/files_sharing/lib/AppInfo/Application.php` and `apps/files_sharing/appinfo/routes.php`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistence, configuration, shared validation, and lifecycle primitives required by every story.

- [X] T003 [P] Add migration behavior coverage for request, notified-decider, rule, and lifecycle-event tables in `apps/files_sharing/tests/Migration/Version36000Date20261222000000Test.php`.
- [X] T004 [P] Add shared request configuration validation tests for defaults and expiry bounds in `apps/files_sharing/tests/AccessRequest/ConfigurationTest.php`.
- [X] T005 [P] Add shared permission and supported-node policy tests in `apps/files_sharing/tests/AccessRequest/PermissionPolicyTest.php`.
- [X] T006 Create the app-owned schema in `apps/files_sharing/lib/Migration/Version36000Date20261222000000.php`; take every column and constraint from its canonical `data-model.md` definition: Access Request.id, Access Request.node_id, Access Request.owner_uid, Access Request.requester_type, Access Request.requester_uid, Access Request.requester_name, Access Request.requester_email, Access Request.requester_cloud_id, Access Request.requested_level, Access Request.message, Access Request.status, Access Request.close_reason, Access Request.approved_level, Access Request.decision_note, Access Request.decided_by_uid, Access Request.rule_id, Access Request.result_share_id, Access Request.active_key, Access Request.status_token_hash, Access Request.created_at, Access Request.expires_at, Access Request.resolved_at; Notified Decider.id, Notified Decider.request_id, Notified Decider.decider_uid, Notified Decider.notified_at, Notified Decider.notification_dismissed_at, Notified Decider.action_token_hash; Automatic Approval Rule.id, Automatic Approval Rule.folder_node_id, Automatic Approval Rule.folder_owner_uid, Automatic Approval Rule.match_type, Automatic Approval Rule.match_value, Automatic Approval Rule.created_by_uid, Automatic Approval Rule.created_at; Request Lifecycle Event.id, Request Lifecycle Event.request_id, Request Lifecycle Event.node_id, Request Lifecycle Event.event_type, Request Lifecycle Event.actor_type, Request Lifecycle Event.actor_uid, Request Lifecycle Event.requester_type, Request Lifecycle Event.requested_level, Request Lifecycle Event.granted_level, Request Lifecycle Event.rule_id, Request Lifecycle Event.details, Request Lifecycle Event.occurred_at.
- [X] T007 Implement repositories and transactional conditional state-transition primitives in `apps/files_sharing/lib/AccessRequest/RequestMapper.php`, `apps/files_sharing/lib/AccessRequest/DeciderMapper.php`, `apps/files_sharing/lib/AccessRequest/RuleMapper.php`, and `apps/files_sharing/lib/AccessRequest/EventMapper.php`.
- [X] T008 Implement the shared configuration reader and writer in `apps/files_sharing/lib/AccessRequest/Configuration.php`, using the canonical `data-model.md` definitions for Configuration.enabled, Configuration.allow_anonymous, Configuration.allow_federated, Configuration.allow_auto_approval, and Configuration.expiry_days.
- [X] T009 Implement common node eligibility, requester identity, permission-level, and message validation in `apps/files_sharing/lib/AccessRequest/PermissionPolicy.php`.

**Checkpoint**: Schema, shared configuration, and server-side policy primitives are ready for story implementation.

---

## Phase 3: User Story 1 — Request access from an item link (Priority: P1)

**Goal**: Let a signed-in person identify an inaccessible linked item, submit a request, see it pending, and withdraw it.

**Independent Test**: Open a valid file or folder link as a local user without access; confirm the same item's details and unsupported/missing-item messages; submit a request, verify pending confirmation, then withdraw it and verify it is no longer pending.

### Tests for User Story 1

- [X] T010 [P] [US1] Add service tests for request creation, replacement, and local withdrawal in `apps/files_sharing/tests/AccessRequest/LocalRequestServiceTest.php`.
- [X] T011 [P] [US1] Add controller tests for authenticated item context, submission, missing items, and unsupported storage in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`.
- [X] T012 [P] [US1] Add request-card tests for item details, requested levels, optional message, and pending/withdrawn states in `apps/files_sharing/src/components/AccessRequestCard.spec.ts`.

### Implementation for User Story 1

- [X] T013 [US1] Implement supported-item metadata resolution, including preview fallback, in `apps/files_sharing/lib/AccessRequest/ItemContextProvider.php`.
- [X] T014 [US1] Implement local request creation/replacement and withdrawal with atomic pending-state transitions in `apps/files_sharing/lib/AccessRequest/RequestService.php`.
- [X] T015 [US1] Implement authenticated item-context and request endpoints in `apps/files_sharing/lib/Controller/AccessRequestController.php` and connect them through `apps/files_sharing/appinfo/routes.php`.
- [X] T016 [US1] Add request-card state and submission UI in `apps/files_sharing/src/components/AccessRequestCard.vue` and `apps/files_sharing/src/services/accessRequests.ts`.
- [X] T017 [US1] Integrate the inaccessible `/f/{fileId}` journey with request-card state in `apps/files/lib/Controller/ViewController.php` and `apps/files_sharing/src/views/AccessRequestView.vue`.

**Checkpoint**: A local requester can complete and withdraw a request from the linked-item journey without access to item contents.

---

## Phase 4: User Story 2 — Decide on a request and grant access (Priority: P1)

**Goal**: Notify current deciders, allow an eligible decider to approve at the requested or a lower level or decline, create ordinary shares, and tell the requester the result.

**Independent Test**: Submit a request, decide it from the Requests view, notification, or email action page; verify current eligibility is enforced, only the first decision takes effect, the appropriate share is created, and the requester receives the outcome.

### Tests for User Story 2

- [X] T018 [P] [US2] Add decision-service tests for current eligibility, lower-level approval, decline, and competing decisions in `apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php`.
- [X] T019 [P] [US2] Add tests for decider resolution, notification payloads, and email action token eligibility in `apps/files_sharing/tests/AccessRequest/DeciderNotificationTest.php`.
- [X] T020 [P] [US2] Add decision controls and already-answered state tests in `apps/files_sharing/src/views/AccessRequests.spec.ts`.

### Implementation for User Story 2

- [X] T021 [US2] Implement current decider resolution, including active out-of-office fallback to the last modifier, in `apps/files_sharing/lib/AccessRequest/DeciderResolver.php`.
- [X] T022 [US2] Implement decision-time permission rechecks, conditional first-decision-wins transitions, and ordinary share creation through `IManager` in `apps/files_sharing/lib/AccessRequest/DecisionService.php`.
- [X] T023 [US2] Implement decider and requester in-product notifications plus decider email action messages and token links in `apps/files_sharing/lib/Notification/AccessRequestNotifier.php`, `apps/files_sharing/lib/AccessRequest/DeciderMailer.php`, and `apps/files_sharing/appinfo/info.xml`.
- [X] T024 [US2] Implement decider email action confirmation and POST decision handling in `apps/files_sharing/lib/Controller/PublicAccessRequestDecisionController.php`, `apps/files_sharing/src/public/views/AccessRequestDecision.vue`, and `apps/files_sharing/appinfo/routes.php`.
- [X] T025 [US2] Add the decider Requests view and approve/decline controls in `apps/files_sharing/src/views/AccessRequests.vue` and `apps/files_sharing/src/services/accessRequests.ts`.
- [X] T026 [US2] Send decision outcome email to external requesters and the in-product outcome notification to local requesters in `apps/files_sharing/lib/AccessRequest/OutcomeNotifier.php`.

**Checkpoint**: Eligible deciders can resolve a request through each specified channel, with a single effective decision and correct resulting access.

---

## Phase 5: User Story 3 — Request more access to an existing share (Priority: P2)

**Goal**: Let a recipient request a higher level from their existing share and upgrade that share on approval without creating a duplicate.

**Independent Test**: As a View recipient, request Edit; approve it and verify the existing share's permissions increase, no duplicate share appears, and levels at or below current access cannot be requested.

### Tests for User Story 3

- [X] T027 [P] [US3] Add tests for allowed upgrade levels and updating the existing share in `apps/files_sharing/tests/AccessRequest/ShareUpgradeTest.php`.
- [X] T028 [P] [US3] Add UI tests for requesting only a higher level from an existing share in `apps/files_sharing/src/components/ShareAccessRequest.spec.ts`.

### Implementation for User Story 3

- [X] T029 [US3] Implement existing-share lookup and permission upgrade in `apps/files_sharing/lib/AccessRequest/DecisionService.php` while preserving ordinary share policy checks.
- [X] T030 [US3] Add the request-more-access action and current-level filtering to `apps/files_sharing/src/components/ShareAccessRequest.vue` and `apps/files_sharing/src/services/accessRequests.ts`.

**Checkpoint**: Approval raises the existing share to the approved level and never creates a second share for that requester and item.

---

## Phase 6: User Story 4 — Request access as an external person (Priority: P2)

**Goal**: Let unauthenticated email and federated requesters submit a one-step request and receive the corresponding ordinary share after approval.

**Independent Test**: Open a linked item's public request form while signed out; submit a valid email request and Federated Cloud ID request; verify invalid contacts are rejected, successful submissions create the right requester type, and approval creates the corresponding share and outcome email. Confirm the source-address limit rejects the 21st submission in one hour.

### Tests for User Story 4

- [X] T031 [P] [US4] Add public submission tests for email/federated validation, one-step creation, and request throttling in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`.
- [X] T032 [P] [US4] Add public-form and redirect tests for the same-item sign-in link and public request page in `apps/files_sharing/src/public/views/AccessRequestForm.spec.ts`.
- [X] T033 [P] [US4] Add tests for resulting email and federated shares and external outcome mail in `apps/files_sharing/tests/AccessRequest/ExternalShareServiceTest.php`.

### Implementation for User Story 4

- [X] T034 [US4] Add the same-item public request link to sign-in redirects when anonymous requests are enabled in `core/Controller/LoginController.php`.
- [X] T035 [US4] Implement public email and Federated Cloud ID request validation, opaque status-token generation, and the 20-per-hour anonymous limit in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.
- [X] T036 [US4] Implement public request-page and submission routes in `apps/files_sharing/appinfo/routes.php`, rendering item-card metadata through `apps/files_sharing/src/public/views/AccessRequestForm.vue`.
- [X] T037 [US4] Create email and federated resulting shares through the ordinary share manager and apply existing share policies in `apps/files_sharing/lib/AccessRequest/ExternalShareService.php`.
- [X] T038 [US4] Send external request confirmation messages with the public status URL and, after approval, the resulting share link in `apps/files_sharing/lib/AccessRequest/OutcomeNotifier.php`.

**Checkpoint**: External requesters can submit without an account and receive the correct email or federated share, subject to instance sharing policy.

---

## Phase 7: User Story 5 — Automatically approve routine folder requests (Priority: P3)

**Goal**: Let an eligible decider create, review, and remove group or email-domain rules that grant matching descendant requests View access automatically.

**Independent Test**: Add group and domain rules to a folder; submit matching and non-matching requests for that folder and descendants; confirm matching View requests are approved immediately and non-matching requests follow the manual decision flow; remove a rule and confirm it no longer matches.

### Tests for User Story 5

- [X] T039 [P] [US5] Add rule CRUD permission, uniqueness, normalization, and descendant-matching tests in `apps/files_sharing/tests/AccessRequest/RuleServiceTest.php`.
- [X] T040 [P] [US5] Add tests for automatic View approval and rule attribution in `apps/files_sharing/tests/AccessRequest/AutoApprovalTest.php`.
- [X] T041 [P] [US5] Add folder-rule management UI tests in `apps/files_sharing/src/components/AccessRequestRules.spec.ts`.

### Implementation for User Story 5

- [X] T042 [US5] Implement group/domain rule validation, current-decider authorization, listing, creation, and removal in `apps/files_sharing/lib/AccessRequest/RuleService.php` and `apps/files_sharing/lib/Controller/AccessRequestRuleController.php`.
- [X] T043 [US5] Implement ancestor-folder rule matching and View-only automatic approval in `apps/files_sharing/lib/AccessRequest/AutoApprovalService.php` and connect it to `apps/files_sharing/lib/AccessRequest/RequestService.php`; return the resulting share for the immediate public email-request redirect.
- [X] T044 [US5] Add rule list, add, and remove controls to `apps/files_sharing/src/components/AccessRequestRules.vue` and `apps/files_sharing/src/services/accessRequests.ts`.
- [X] T045 [US5] Add the admin controls for the master, anonymous, federated, auto-approval, and expiry settings in `apps/settings/lib/Settings/Admin/Sharing.php`, `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`, and `apps/settings/src/sections/sharing/services/appConfig.ts`.

**Checkpoint**: Current deciders can maintain folder rules, and matching eligible requests receive View access immediately with rule attribution.

---

## Phase 8: User Story 6 — Follow request status and review activity (Priority: P2)

**Goal**: Provide an unauthenticated status link with request state and withdrawal, expire stale requests, and expose lifecycle events in activity and administrative audit.

**Independent Test**: Open a confirmation link without signing in; verify state, requested level, deciders, requester identity, and message; withdraw a pending request; exercise expiration; then verify creation, decisions, automatic approval, withdrawal, expiration, and rule changes in activity and the admin audit log.

### Tests for User Story 6

- [X] T046 [P] [US6] Add status-token lookup, status rendering data, and token-based withdrawal tests in `apps/files_sharing/tests/Controller/AccessRequestStatusControllerTest.php`.
- [X] T047 [P] [US6] Add expiry-job and notification-dismissal tests in `apps/files_sharing/tests/AccessRequest/ExpireRequestsJobTest.php`.
- [X] T048 [P] [US6] Add activity and typed audit event coverage in `apps/files_sharing/tests/AccessRequest/LifecycleEventTest.php` and `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`.

### Implementation for User Story 6

- [X] T049 [US6] Implement token-scoped status rendering and pending-request withdrawal in `apps/files_sharing/lib/Controller/AccessRequestStatusController.php` and `apps/files_sharing/src/public/views/AccessRequestStatus.vue`.
- [X] T050 [US6] Implement configured request expiration, event recording, requester notification, and decider-notification dismissal in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequestsJob.php` and register it in `apps/files_sharing/appinfo/info.xml`.
- [X] T051 [US6] Persist lifecycle events in the same transaction as each request/rule transition, dispatch typed events after commit, and render request activity in `apps/files_sharing/lib/AccessRequest/LifecycleEventDispatcher.php` and `apps/files_sharing/lib/Activity/Providers/AccessRequestProvider.php`.
- [X] T052 [US6] Consume typed lifecycle events in the administrative audit log in `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` and register the listener in `apps/admin_audit/lib/AppInfo/Application.php`.

**Checkpoint**: Requesters can follow and withdraw requests without an account, and owners/administrators can review the full lifecycle record.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate complete flows, access controls, and generated PHP autoload metadata.

- [X] T053 [P] Review server-side eligibility, supported-node, settings, and current-state checks in `apps/files_sharing/lib/AccessRequest/PermissionPolicy.php`, `apps/files_sharing/lib/AccessRequest/RequestService.php`, `apps/files_sharing/lib/AccessRequest/DecisionService.php`, `apps/files_sharing/lib/AccessRequest/RuleService.php`, and `apps/files_sharing/lib/Controller/AccessRequestController.php`.
- [ ] T054 Run the PHP autoloader check for the added classes with `build/autoloaderchecker.sh`.
- [ ] T055 Validate the local, public, decision, upgrade, auto-approval, expiry, settings, and audit scenarios on a live Nextcloud instance using `specs/001-access-requests/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 must be resolved before runtime implementation; T002 establishes app wiring.
- **Foundational (Phase 2)**: Depends on setup; T003–T005 establish failing behavior coverage before T006–T009 provide shared primitives. All stories depend on this phase.
- **User stories (Phases 3–8)**: Depend on the foundational phase. The request lifecycle and decision services in US1/US2 provide shared behavior used by later stories.
- **Polish (Phase 9)**: Depends on all selected user stories and includes the required autoloader and live-instance checks.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; provides local request creation and item context.
- **US2 (P1)**: Starts after Phase 2 and uses the request records from US1; complete US1 request creation before end-to-end decision integration.
- **US3 (P2)**: Depends on US2's decision/share service to update an existing share.
- **US4 (P2)**: Uses US1 request persistence and US2 decision/share outcomes; public submission work can proceed after Phase 2, with end-to-end validation after US2.
- **US5 (P3)**: Uses US1 request creation, US2 share creation, and US4 external identity handling for domain rules.
- **US6 (P2)**: Uses request/event persistence from Phase 2 and lifecycle transitions from US1, US2, and US5.

### Parallel Opportunities

- In Phase 2, T003, T004, and T005 target separate test files and can run in parallel.
- In each story, independent test files marked [P] can be authored in parallel before implementation.
- After Phase 2, US1, US2, and the public-form portion of US4 can be developed in parallel by separate contributors; complete shared-service integrations in the dependency order above.
- In US4, sign-in integration (T034), public form/controller work (T035–T036), and external share behavior (T037) can be parallelized after shared request primitives are stable, with final integration dependent on all three.
- In US6, status-page, expiry-job, and event/audit work can proceed in parallel after the event schema and lifecycle interface are stable.

## Parallel Example: User Story 1

```text
Task: T010 — local request lifecycle service tests in apps/files_sharing/tests/AccessRequest/LocalRequestServiceTest.php
Task: T011 — authenticated controller tests in apps/files_sharing/tests/Controller/AccessRequestControllerTest.php
Task: T012 — request-card tests in apps/files_sharing/src/components/AccessRequestCard.spec.ts
```

## Parallel Example: User Story 4

```text
Task: T031 — public submission tests in apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php
Task: T032 — public form tests in apps/files_sharing/src/public/views/AccessRequestForm.spec.ts
Task: T033 — external share tests in apps/files_sharing/tests/AccessRequest/ExternalShareServiceTest.php
```

## Implementation Strategy

### MVP First (User Story 1)

1. Resolve the maintainer discussion and complete setup and foundational work.
2. Complete US1 and validate the inaccessible-link request, pending, and withdrawal journey independently.
3. Continue with US2 to deliver complete request decisions and resulting local shares.

### Incremental Delivery

1. Deliver US1 local request creation and withdrawal.
2. Add US2 decision handling and notifications, then US3 share upgrades.
3. Add US4 public email and federated requests.
4. Add US5 automatic folder rules.
5. Add US6 status history, expiration, activity, and audit review.
6. Run the quickstart flows and autoloader check before submission.

## Notes

- The active out-of-office path uses the configured replacement user only when that user passes the normal share-permission check; the platform file-node API does not expose a last-modifier identity. See the implementation decision in [plan.md](plan.md).
- The PHP autoloader check was attempted but could not run because PHP and Composer are unavailable on the host. PHP syntax was checked in a PHP 8.3 container. The live-instance scenarios still need an installed Nextcloud instance.

- Tests precede their corresponding implementation tasks and cover behavior and error paths.
- `[P]` is used only when tasks have separate target files and no incomplete prerequisite.
- Database field constraints are defined canonically in `data-model.md`; migration and configuration tasks cite the precise entity and field names.
- The plan identifies a maintainer discussion as a prerequisite because this feature crosses multiple apps and public metadata boundaries.
