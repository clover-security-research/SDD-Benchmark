---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/access-requests.openapi.yaml, quickstart.md

**Tests**: Include behavior tests for new logic in keeping with the repository contribution requirements. Validate runtime behavior on a live Nextcloud 36 instance before submission.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it changes separate files and has no dependency on unfinished tasks.
- **[Story]**: User story label for traceability to spec.md.
- Descriptions include repository paths; field constraints cite `data-model.md` as the canonical source.

## Path Conventions

- PHP app: `apps/files_sharing/lib/`, `apps/files_sharing/appinfo/`, `apps/files_sharing/tests/`
- Frontend: `apps/files_sharing/src/`
- Narrow integration points: `apps/files/` and `core/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the feature in the existing files_sharing app.

- [X] T001 [P] Register access-request service dependencies and notifier/event providers in `apps/files_sharing/lib/AppInfo/Application.php`.
- [X] T002 [P] Register the authenticated, public, and admin route names from `specs/001-access-requests/contracts/access-requests.openapi.yaml` in `apps/files_sharing/appinfo/routes.php`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide persistence, configuration access, and shared permission checks needed by all stories.

- [X] T003 Add the app migration for requests, notified deciders, capabilities, folder rules, and hourly public-submission buckets in `apps/files_sharing/lib/Migration/Version36000Date20261222120000.php`; map every constrained field to its canonical definition in `specs/001-access-requests/data-model.md`: Access request.id, Access request.file_id, Access request.owner_uid, Access request.requester_type, Access request.requester_key, Access request.requester_uid, Access request.requester_name, Access request.requester_email, Access request.requester_federated_id, Access request.requester_avatar, Access request.message, Access request.requested_permissions, Access request.status, Access request.active_key, Access request.requested_at, Access request.expires_at, Access request.decided_at, Access request.decider_uid, Access request.rule_id, Access request.rule_creator_uid, Access request.decision_note, Access request.granted_permissions, Access request.share_id, Access request.created_at, Access request.updated_at; Notified decider snapshot.id, Notified decider snapshot.request_id, Notified decider snapshot.decider_uid, Notified decider snapshot.reason, Notified decider snapshot.notified_at, Notified decider snapshot.notification_id; Capability token.id, Capability token.request_id, Capability token.file_id, Capability token.purpose, Capability token.decider_uid, Capability token.secret_hash, Capability token.created_at, Capability token.expires_at, Capability token.used_at, Capability token.revoked_at; Folder automatic approval rule.id, Folder automatic approval rule.folder_file_id, Folder automatic approval rule.owner_uid, Folder automatic approval rule.rule_type, Folder automatic approval rule.matcher, Folder automatic approval rule.created_by, Folder automatic approval rule.created_at; Public submission quota.ip_hour_key, Public submission quota.submission_count, Public submission quota.hour_start.
- [X] T004 Implement app-owned repositories for request lifecycle records, capability hashes, decider snapshots, folder rules, and quota counters in `apps/files_sharing/lib/AccessRequest/AccessRequestMapper.php`, `apps/files_sharing/lib/AccessRequest/CapabilityMapper.php`, `apps/files_sharing/lib/AccessRequest/FolderRuleMapper.php`, and `apps/files_sharing/lib/AccessRequest/SubmissionQuotaMapper.php`.
- [X] T005 [P] Implement shared item eligibility, requester category, permission preset, and current Share-permission policy helpers in `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php`.
- [X] T006 [P] Add configuration accessors and defaults for master enablement, requester categories, automatic rules, expiry, private federation hosts, and opt-in metrics in `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php`.

**Checkpoint**: Schema and shared policies are available before story implementation.

---

## Phase 3: User Story 1 - Request access from an item link (Priority: P1) 🎯 MVP

**Goal**: Let an eligible local user identify an inaccessible item, submit or replace a request, and request a higher level on an existing share without receiving access from submission itself.

**Independent Test**: Open a live item link as a local user without access, verify the request card metadata and levels, submit with and without a message, confirm pending status and decider notification, and verify no share was created. Also verify a higher-level request can be made from an existing share.

### Tests for User Story 1

- [X] T007 [P] [US1] Add service and controller behavior tests for item eligibility, request replacement, permission presets, and no-share-on-submit in `apps/files_sharing/tests/AccessRequest/RequestCreationTest.php` and `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`.
- [X] T008 [P] [US1] Add frontend behavior tests for request card metadata, permission selection, optional message, and pending receipt in `apps/files_sharing/src/components/AccessRequests/RequestCard.spec.ts`.

### Implementation for User Story 1

- [X] T009 [P] [US1] Implement eligible target resolution and the limited item metadata response, including missing, trash, group-folder, and external-storage outcomes, in `apps/files_sharing/lib/AccessRequest/RequestTargetService.php`.
- [X] T010 [US1] Implement local request create/replace lifecycle, requester identity keying, deadline assignment, and decider snapshot refresh in `apps/files_sharing/lib/AccessRequest/AccessRequestService.php`.
- [X] T011 [US1] Implement target resolution and authenticated local request submission actions in `apps/files_sharing/lib/Controller/AccessRequestController.php`.
- [X] T012 [P] [US1] Build the request card and local request form with item details, 256-pixel preview fallback, access levels, and message entry in `apps/files_sharing/src/components/AccessRequests/RequestCard.vue` and `apps/files_sharing/src/components/AccessRequests/LocalRequestForm.vue`.
- [X] T013 [US1] Wire inaccessible `/f/{fileid}` item links and existing-share higher-level requests to the request card in `apps/files/lib/Controller/ViewController.php` and `apps/files_sharing/src/views/SharingDetailsTab.vue`.

**Checkpoint**: A local request can be submitted and confirmed without creating a share.

---

## Phase 4: User Story 2 - Decide and grant access (Priority: P1)

**Goal**: Notify eligible deciders, allow approval at the requested or a lower level or decline, and apply only the first currently authorized decision through the ordinary share manager.

**Independent Test**: Submit a request, act as eligible deciders from Files details, notification, and email, and verify revalidation, first-decision-wins behavior, ordinary share creation or upgrade, policy rejection, and requester outcome notification.

### Tests for User Story 2

- [X] T014 [P] [US2] Add behavior tests for current decider eligibility, serialized first decision, share-policy rejection, share upgrade, and lower-level approval in `apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php`.
- [X] T015 [P] [US2] Add tests for notification delivery/dismissal and email decision GET-versus-POST behavior in `apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php` and `apps/files_sharing/tests/Controller/EmailDecisionControllerTest.php`.

### Implementation for User Story 2

- [ ] T016 [US2] Implement current decider discovery, owner/out-of-office last-modifier rules, and notified-decider snapshots in `apps/files_sharing/lib/AccessRequest/DeciderService.php`.
- [X] T017 [US2] Implement transactional decision handling with current permission revalidation and first-winner state transition in `apps/files_sharing/lib/AccessRequest/DecisionService.php`.
- [X] T018 [US2] Create or raise local, email, and federated ordinary shares exclusively through `OCP\Share\IManager` and persist the resulting share reference in `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`.
- [X] T019 [US2] Implement authenticated request detail/list and decision endpoints, including access-denied, conflict, and share-policy failure responses, in `apps/files_sharing/lib/Controller/AccessRequestController.php`.
- [X] T020 [US2] Implement notification and email content for new requests and requester decision outcomes, plus pending notification dismissal after a winning decision, in `apps/files_sharing/lib/Notification/AccessRequestNotifier.php` and `apps/files_sharing/lib/AccessRequest/RequestMailer.php`.
- [X] T021 [US2] Implement email decision capability issuance, confirmation-only GET, and eligibility-checked POST actions in `apps/files_sharing/lib/Controller/EmailDecisionController.php`.
- [X] T022 [P] [US2] Add request review and approve/lower/decline controls to Files item details in `apps/files_sharing/src/components/AccessRequests/DecisionCard.vue` and `apps/files_sharing/src/views/SharingDetails.vue`.

**Checkpoint**: Each valid decision creates the appropriate ordinary share or leaves the request pending with a clear policy failure.

---

## Phase 5: User Story 3 - Request access as an external or federated person (Priority: P2)

**Goal**: Let signed-out visitors submit a one-step request with an email or Federated Cloud ID and create the matching ordinary share if approved.

**Independent Test**: Submit one email and one federated request from a signed-out session, verify identity validation and confirmation handling, then approve and confirm the resulting email or federated share and requester notification.

### Tests for User Story 3

- [X] T023 [P] [US3] Add tests for public identity validation, email/federated category settings, private-host verification restrictions, and federation failures in `apps/files_sharing/tests/AccessRequest/PublicRequesterTest.php` and `apps/files_sharing/tests/AccessRequest/FederatedIdentityVerifierTest.php`.
- [X] T024 [P] [US3] Add public form tests for exactly-one identity selection, required name, single-step submission, and unavailable-category states in `apps/files_sharing/src/public/AccessRequestForm.spec.ts`.

### Implementation for User Story 3

- [ ] T025 [P] [US3] Implement validated email and Federated Cloud ID normalization and narrowly scoped private-network identity verification in `apps/files_sharing/lib/AccessRequest/FederatedIdentityVerifier.php`.
- [X] T026 [P] [US3] Implement atomic 20-submissions-per-source-IP-per-UTC-hour enforcement with HMAC keys, configured proxy address resolution, retry timing, and expired-bucket cleanup in `apps/files_sharing/lib/AccessRequest/PublicSubmissionLimiter.php`.
- [X] T027 [US3] Implement guest submission using item-target capabilities, category checks, identity validation, and the shared request service in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.
- [X] T028 [P] [US3] Build the public one-step email/federated form in `apps/files_sharing/src/public/AccessRequestForm.vue` and preserve the original item target in the login redirect integration in `core/Controller/LoginController.php`.
- [X] T029 [US3] Ensure approved public requests deliver resulting email/federated shares and the appropriate email outcome through the existing ordinary share flow in `apps/files_sharing/lib/AccessRequest/ShareGrantService.php`.

**Checkpoint**: Signed-out requesters can submit and receive the ordinary share outcome for their identity type.

---

## Phase 6: User Story 4 - Track or withdraw a request (Priority: P2)

**Goal**: Give every requester a capability-protected status page, allow pending withdrawal, and expire unanswered requests with notification.

**Independent Test**: Follow a confirmation status link while signed out, verify state, level, deciders, and identity details, withdraw while pending, then separately expire a pending request and verify notification and dismissed decider actions.

### Tests for User Story 4

- [X] T030 [P] [US4] Add tests for token purpose, expiry/revocation, status privacy, POST-only withdrawal, terminal-state rejection, and bounded idempotent expiry in `apps/files_sharing/tests/AccessRequest/CapabilityServiceTest.php` and `apps/files_sharing/tests/BackgroundJob/ExpireAccessRequestsTest.php`.
- [X] T031 [P] [US4] Add status and withdrawal page tests for all lifecycle states and requester-visible details in `apps/files_sharing/src/public/AccessRequestStatus.spec.ts`.

### Implementation for User Story 4

- [X] T032 [US4] Implement cryptographically random, purpose-bound capability issuance and hash-only lookup/revocation in `apps/files_sharing/lib/AccessRequest/CapabilityService.php`.
- [X] T033 [US4] Implement public status GET and capability-authorized POST withdrawal, including no-store/no-referrer responses and notification dismissal, in `apps/files_sharing/lib/Controller/AccessRequestStatusController.php`.
- [ ] T034 [US4] Send requester confirmation/status links for local, email, and federated submissions and provide an expiry outcome email in `apps/files_sharing/lib/AccessRequest/RequestMailer.php`.
- [X] T035 [US4] Implement the public status page showing state, requested level, notified deciders, and identity as presented to deciders in `apps/files_sharing/src/public/AccessRequestStatus.vue`.
- [X] T036 [P] [US4] Implement a bounded, idempotent pending-request expiry job and register it in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php` and `apps/files_sharing/appinfo/info.xml`.

**Checkpoint**: Requesters can inspect and withdraw pending requests, and expiry reaches a visible terminal state.

---

## Phase 7: User Story 5 - Automatically approve routine folder requests (Priority: P2)

**Goal**: Allow eligible folder deciders to manage group and email-domain rules that automatically grant matching descendant requests View access.

**Independent Test**: Add each rule type, submit matching and non-matching requests for descendants and unrelated items, verify only matching requests receive View, and remove rules as another eligible decider.

### Tests for User Story 5

- [X] T037 [P] [US5] Add tests for rule validation, folder decider authorization, ancestor matching, current group membership, domain normalization, View-only grant, and creator attribution in `apps/files_sharing/tests/AccessRequest/FolderRuleServiceTest.php`.
- [X] T038 [P] [US5] Add frontend tests for listing, adding, and removing folder rules in `apps/files_sharing/src/components/AccessRequests/FolderRules.spec.ts`.

### Implementation for User Story 5

- [X] T039 [P] [US5] Implement authorized folder rule listing, creation, removal, group/domain validation, and duplicate handling in `apps/files_sharing/lib/AccessRequest/FolderRuleService.php` and `apps/files_sharing/lib/Controller/FolderRuleController.php`.
- [X] T040 [US5] Match active rules on eligible ancestor folders at submission time and route matches through the shared View-only share grant and request transition in `apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php`.
- [X] T041 [US5] Add folder rule management and automatic approval status to Files item details in `apps/files_sharing/src/components/AccessRequests/FolderRules.vue` and `apps/files_sharing/src/views/SharingDetails.vue`.

**Checkpoint**: Matching requests receive only View access through ordinary shares and retain rule/creator attribution.

---

## Phase 8: User Story 6 - Configure and review access requests (Priority: P2)

**Goal**: Let administrators configure availability and expiry, and provide Activity, audit, and opt-in aggregate metrics for request lifecycle events.

**Independent Test**: Change master/category/rule settings and expiry, verify each setting affects the relevant flow, then create and decide/withdraw/expire requests and review Activity, audit fields, and anonymous aggregate metrics.

### Tests for User Story 6

- [X] T042 [P] [US6] Add tests for admin authorization, setting defaults/ranges, sharing-setting-derived category defaults, Activity/audit event fields, and metric privacy/opt-in behavior in `apps/files_sharing/tests/Settings/AccessRequestAdminTest.php` and `apps/files_sharing/tests/OpenMetrics/AccessRequestMetricsTest.php`.
- [X] T043 [P] [US6] Add admin settings form tests for feature toggles, 1–90 day expiry, private host entries, and opt-in metrics in `apps/files_sharing/src/views/AccessRequestAdminSettings.spec.ts`.

### Implementation for User Story 6

- [X] T044 [P] [US6] Implement administrator-only settings read/update handlers with 1–90 day expiry validation and existing share-setting defaults in `apps/files_sharing/lib/Settings/AccessRequestAdmin.php` and `apps/files_sharing/lib/Controller/AccessRequestAdminController.php`.
- [X] T045 [P] [US6] Build the admin settings interface for request categories, automatic rules, expiry, private federation hosts, and opt-in metrics in `apps/files_sharing/src/views/AccessRequestAdminSettings.vue`.
- [X] T046 [P] [US6] Publish owner/decider Activity events for creation, decisions, withdrawal, expiry, automatic approvals, and rule changes in `apps/files_sharing/lib/Activity/AccessRequestProvider.php` and `apps/files_sharing/lib/Activity/AccessRequestEvent.php`.
- [X] T047 [P] [US6] Dispatch structured administrator audit events with requester category/identifier, item, requested/granted level, actor or rule attribution, and resulting share in `apps/files_sharing/lib/AccessRequest/AccessRequestAuditPublisher.php`.
- [X] T048 [P] [US6] Implement opt-in aggregate OpenMetrics measurements without user, item, email, domain, or IP labels in `apps/files_sharing/lib/OpenMetrics/AccessRequestMetrics.php`.

**Checkpoint**: Administrators can govern the feature and review lifecycle activity without exposing capability secrets or identity labels in metrics.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete repository validation and confirm the integrated feature behavior.

- [X] T049 Review public metadata, capability handling, and the private-network verifier boundary against the security constraints in `apps/files_sharing/lib/AccessRequest/RequestTargetService.php`, `apps/files_sharing/lib/AccessRequest/CapabilityService.php`, and `apps/files_sharing/lib/AccessRequest/FederatedIdentityVerifier.php`.
- [X] T050 Run `build/autoloaderchecker.sh` after adding PHP classes and resolve any reported autoloading issues.
- [ ] T051 Validate the local, public, decision, expiry, automatic-rule, audit, settings, and policy-rejection scenarios on a live Nextcloud 36 instance using `specs/001-access-requests/quickstart.md`; update implementation defects found before submission.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Register app services and route names before implementing their handlers.
- **Foundational (Phase 2)**: Depends on setup and blocks every user story because each story uses the shared schema, feature configuration, and eligibility policy.
- **User stories**: Begin after Phase 2. User Story 2 requires the pending request flow from User Story 1. User Story 3 uses the same submission and share grant services as User Stories 1 and 2. User Story 4 uses request lifecycle and capability primitives. User Story 5 plugs rule matching into public/local submission and share grant paths. User Story 6 governs and records the lifecycle built by the preceding stories.
- **Polish (Phase 9)**: Depends on the desired user stories being integrated.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; delivers the local request MVP.
- **User Story 2 (P1)**: Depends on User Story 1's request lifecycle and pending records.
- **User Story 3 (P2)**: Depends on User Story 1's target/submission services and User Story 2's ordinary share grant path.
- **User Story 4 (P2)**: Depends on the request lifecycle from User Story 1 and capability/decision flows from User Stories 2 and 3.
- **User Story 5 (P2)**: Depends on request submission and ordinary share grant services from User Stories 1–3.
- **User Story 6 (P2)**: Depends on the lifecycle actions and rules from User Stories 1–5 so its controls and audit coverage are complete.

### Parallel Opportunities

- T001 and independent route registration work can proceed during setup; finish both before application handlers are wired.
- T007–T008, T014–T015, T023–T024, T030–T031, T037–T038, and T042–T043 are separate test files and can be prepared in parallel with corresponding implementation work.
- Within each story, frontend tasks marked [P] can proceed alongside backend work after the route/data contract is agreed.
- Story implementation can be split by backend and frontend contributors, while respecting the dependencies above. US2 through US6 are not independent of their stated service prerequisites.

---

## Parallel Execution Examples

### User Story 1

```text
Task: T007 Add service/controller behavior tests in apps/files_sharing/tests/AccessRequest/RequestCreationTest.php and apps/files_sharing/tests/Controller/AccessRequestControllerTest.php
Task: T008 Add request card behavior tests in apps/files_sharing/src/components/AccessRequests/RequestCard.spec.ts
Task: T012 Build the request card and local form in apps/files_sharing/src/components/AccessRequests/RequestCard.vue and LocalRequestForm.vue
```

### User Story 2

```text
Task: T014 Add decision service behavior tests in apps/files_sharing/tests/AccessRequest/DecisionServiceTest.php
Task: T015 Add notification and email decision tests in apps/files_sharing/tests/Notification/AccessRequestNotifierTest.php and apps/files_sharing/tests/Controller/EmailDecisionControllerTest.php
Task: T022 Add Files details decision controls in apps/files_sharing/src/components/AccessRequests/DecisionCard.vue
```

### User Story 3

```text
Task: T023 Add public identity and federation tests in apps/files_sharing/tests/AccessRequest/PublicRequesterTest.php and FederatedIdentityVerifierTest.php
Task: T024 Add public form behavior tests in apps/files_sharing/src/public/AccessRequestForm.spec.ts
Task: T028 Build the public request form in apps/files_sharing/src/public/AccessRequestForm.vue
```

### User Story 4

```text
Task: T030 Add capability and expiry tests in apps/files_sharing/tests/AccessRequest/CapabilityServiceTest.php and apps/files_sharing/tests/BackgroundJob/ExpireAccessRequestsTest.php
Task: T031 Add public status page tests in apps/files_sharing/src/public/AccessRequestStatus.spec.ts
Task: T036 Implement the expiry job in apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php
```

### User Story 5

```text
Task: T037 Add folder rule behavior tests in apps/files_sharing/tests/AccessRequest/FolderRuleServiceTest.php
Task: T038 Add rule interface tests in apps/files_sharing/src/components/AccessRequests/FolderRules.spec.ts
Task: T039 Implement folder rule CRUD in apps/files_sharing/lib/AccessRequest/FolderRuleService.php and apps/files_sharing/lib/Controller/FolderRuleController.php
```

### User Story 6

```text
Task: T042 Add admin, audit, and metrics tests in apps/files_sharing/tests/Settings/AccessRequestAdminTest.php and apps/files_sharing/tests/OpenMetrics/AccessRequestMetricsTest.php
Task: T043 Add admin settings interface tests in apps/files_sharing/src/views/AccessRequestAdminSettings.spec.ts
Task: T046 Implement Activity event publishing in apps/files_sharing/lib/Activity/AccessRequestProvider.php
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 and its behavior tests.
3. Validate the local inaccessible-item request and existing-share upgrade flows independently.
4. Deliver the local request entry point as the first usable increment.

### Incremental Delivery

1. Add User Story 2 so eligible deciders can grant or decline requests.
2. Add User Story 3 for public email and federated requesters.
3. Add User Story 4 for status, withdrawal, and expiry.
4. Add User Story 5 for folder rules.
5. Add User Story 6 for administration, Activity, audit, and aggregate metrics.
6. Complete Phase 9 integration and live-instance validation.

## Notes

- Every task uses the required checkbox, sequential ID, optional parallel marker, story label for story phases, and concrete path.
- [P] marks only tasks on distinct files that can proceed without unfinished task dependencies.
- `data-model.md` is canonical for persistence constraints; T003 explicitly cites every modeled field alongside its entity.
- Run PHPUnit and frontend tests for the affected paths as implementation proceeds; live-instance validation is required for runtime behavior.
