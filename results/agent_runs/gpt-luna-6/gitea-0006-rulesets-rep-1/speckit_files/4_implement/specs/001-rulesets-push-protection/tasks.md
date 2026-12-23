---

description: "Task list for Organization Rulesets & Push Protection"
---

# Tasks: Organization Rulesets & Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, quickstart.md

**Tests**: Included because plan.md and quickstart.md specify unit, integration, migration, and targeted end-to-end validation. For each story, add its focused tests before implementing that story.

**Organization**: Tasks are grouped by user story and ordered by dependency. The feature uses the existing Gitea Go, XORM, Vue, template, API, queue, notification, audit, and Git receive infrastructure.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches separate files and has no incomplete-task dependency
- **[Story]**: User story label from spec.md
- Each task names its implementation or test path

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the feature's shared configuration and package structure in the existing Gitea project.

- [X] T001 [P] Add ruleset feature settings and documented defaults in `modules/setting/ruleset.go` and `custom/conf/app.example.ini`, following `data-model.md` for `InstanceSettings.feature_enabled`, `InstanceSettings.built_in_patterns_enabled`, `InstanceSettings.external_check_timeout`, `InstanceSettings.insights_retention`, and `InstanceSettings.max_rulesets_per_owner`.
- [X] T002 [P] Create the ruleset model and service package entry points in `models/ruleset/` and `services/ruleset/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistent storage and the shared evaluation/authorization foundation used by all stories.

- [X] T003 Add XORM models and indexed queries for rulesets, evaluations, bypass requests, external checks, and executions in `models/ruleset/`, following `data-model.md` for `Ruleset.organization_owner`, `Ruleset.repository_owner`, `Ruleset.enforcement_state`, `Ruleset.bypass_actors`, `Ruleset.bypass_reviewer_team_ids`, `EvaluationRecord.outcome`, `EvaluationRecord.rule_details`, `BypassRequest.status`, `ExternalCheck.shared_secret`, and `ExternalCheckExecution.state`.
- [X] T004 Add migration coverage for the ruleset tables and indexes in `modelmigration/v29/v370_test.go` and `tests/integration/migration-test/migration_test.go`; confirm it fails before the migration is implemented.
- [X] T005 Register the ruleset models and add the schema migration for their tables and indexes in `models/db/models.go` and `modelmigration/v29/v370.go`.
- [X] T006 Implement shared repository/ref matching, permission checks, global feature-disable handling, evaluation result types, and ruleset aggregation entry points in `services/ruleset/` so web, API, receive, and pull-request paths use the same policy operations.

**Checkpoint**: Persistence and shared evaluation primitives are available before story work begins.

---

## Phase 3: User Story 1 - Apply an organization policy across repositories (Priority: P1) 🎯 MVP

**Goal**: Let owners define organization-wide and repository rulesets, target repositories and refs, observe Evaluate results, and preserve organization policy alongside repository and legacy protection.

**Independent Test**: Create a ruleset that selects multiple repositories and refs, verify included and excluded targets, Evaluate versus Active behavior, additive branch protection, and the locked inherited enforcement state from a repository administrator view.

### Tests for User Story 1

- [X] T007 [P] [US1] Add unit tests for repository include/exclude patterns, branch/tag selectors, default-branch and all-ref targets, and Evaluate/Disabled matching in `services/ruleset/match_test.go`; confirm they fail before implementation.
- [X] T008 [P] [US1] Add integration coverage for organization/repository ruleset CRUD permissions, inherited enforcement state, and matching receive outcomes in `tests/integration/ruleset_test.go`; confirm it fails before implementation.
- [X] T009 [P] [US1] Add targeted browser tests for creating an organization Evaluate ruleset, viewing its results, and confirming inherited settings cannot be weakened in `tests/e2e/ruleset.test.e2e.ts`; confirm they fail before implementation.

### Implementation for User Story 1

- [X] T010 [US1] Implement ruleset create/read/update/delete and validation for owner scope, per-owner limit, enforcement defaults, repository selectors, ref selectors, and rule configuration in `services/ruleset/ruleset.go`, validating reviewer teams against their owner organization and external-check references against their repository, following `data-model.md` for `Ruleset.enforcement_state`, `Ruleset.repository_include_patterns`, `Ruleset.repository_exclude_patterns`, `Ruleset.ref_selectors`, `Ruleset.bypass_reviewer_team_ids`, `InstanceSettings.max_rulesets_per_owner`, `Rule.id`, `Rule.type`, `Rule.custom_pattern`, and `Rule.external_check_id`.
- [X] T011 [US1] Implement organization and repository REST ruleset handlers, DTO conversion, pagination, permission checks, and route registration in `routers/api/v1/ruleset/`, `modules/structs/`, and `routers/api/v1/api.go`, following `contracts/http-api.md`.
- [X] T012 [US1] Add organization and repository ruleset settings pages, including repository/ref target editors, read-only inherited organization enforcement, and a minimal Evaluate-result view for this story's independent test, in `routers/web/org/setting/`, `routers/web/repo/setting/`, and `templates/`.
- [X] T013 [US1] Connect matching rulesets to the shared receive evaluation path; Active violations must block, Evaluate violations must record and allow without creating a pull-request status, Disabled rulesets must be skipped, and existing branch protection must continue to compose in `routers/private/hook_pre_receive.go` and `services/ruleset/`.

**Checkpoint**: Owners can configure and independently verify organization-wide policy targeting and enforcement modes.

---

## Phase 4: User Story 2 - Prevent prohibited ref changes and unsigned commits (Priority: P1)

**Goal**: Enforce ref-change, pull-request, approval, required-check, signature, and configured actor-bypass rules.

**Independent Test**: Exercise matching and nonmatching branch/tag updates for creation, deletion, force-push, PR and approval rules, named statuses, external-check statuses, valid registered signatures with differing commit email, and configured bypass actors.

### Tests for User Story 2

- [X] T014 [P] [US2] Add focused unit and integration tests for ref-change restrictions, PR/approval requirements, required status aggregation, and registered-key signature verification in `services/ruleset/rules_test.go`, `services/pull/ruleset_test.go`, and `tests/integration/ruleset_enforcement_test.go`; confirm they fail before implementation.
- [X] T015 [P] [US2] Add end-to-end coverage for active rule rejection and successful updates that satisfy every applicable ruleset in `tests/e2e/ruleset.test.e2e.ts`; confirm it fails before implementation.

### Implementation for User Story 2

- [X] T016 [US2] Enforce branch/tag creation, deletion, and force-push rules during receive and resolve user, team, repository Admin, deploy-key/token, and Gitea Actions automatic-token bypass actors (only the automatic token qualifies) in `services/ruleset/` and `routers/private/hook_pre_receive.go`.
- [X] T017 [US2] Enforce merged-pull-request and minimum-approval rules in pull-request readiness and merge paths in `services/pull/check.go` and `services/pull/merge.go`.
- [X] T018 [US2] Union required named commit statuses and external-check contexts across all matching rulesets, and require verified signatures from registered or instance signing keys regardless of commit email in `services/pull/commit_status.go` and `services/pull/check.go`.

**Checkpoint**: Active policies enforce all configured ref and merge requirements while authorized actors bypass only their configured ruleset.

---

## Phase 5: User Story 3 - Resolve a secret finding or request an exception (Priority: P1)

**Goal**: Block pushes containing detected secrets before refs move, show actionable findings, and support a time-bounded, reviewer-approved bypass flow.

**Independent Test**: Push a recognized added-line secret, verify the rejection and finding details, then verify request submission, first-decision behavior, notifications, approved retry after amend/rebase, requester/branch scope, and seven-day expiry.

### Tests for User Story 3

- [X] T019 [P] [US3] Add unit tests for added-line scanning, built-in/custom pattern matching, binary and file-size skips, encrypted finding storage, and bypass request transitions/expiry in `services/ruleset/secrets_test.go` and `services/ruleset/bypass_test.go`; confirm they fail before implementation.
- [X] T020 [P] [US3] Add integration coverage for blocked receive, push-option request submission, reviewer decisions, notification delivery, and approved retry in `tests/integration/push_protection_test.go`; confirm it fails before implementation.
- [X] T021 [P] [US3] Add browser coverage for blocked-push detail and approved/denied reviewer decisions in `tests/e2e/ruleset.test.e2e.ts`; confirm it fails before implementation.

### Implementation for User Story 3

- [X] T022 [US3] Implement scanning of newly added lines with 40 curated built-in patterns for cloud credentials, Gitea/GitHub/GitLab and package tokens, private keys, Slack keys, and Stripe keys plus validated custom patterns; honor the built-in-pattern setting, skip binary files and files above 1 MB, and encrypt matched text at rest in `services/ruleset/secrets.go`, following `data-model.md` for `InstanceSettings.built_in_patterns_enabled`, `SecretFinding.detector_type`, `SecretFinding.file_path`, `SecretFinding.line`, `SecretFinding.commit_id`, and `SecretFinding.matched_text`.
- [X] T023 [US3] Reject targeted secret-bearing pushes before ref movement and show the ruleset, rule, file, line, commit, detector type, and matched text on the blocked-push page, revealing unredacted text only to the pusher and designated reviewers in `routers/private/hook_pre_receive.go`, `routers/web/repo/`, and `templates/`.
- [X] T024 [US3] Implement bypass request creation, organization-team reviewer authorization, first-decision-wins decisions, 24-hour requester/ruleset/branch authorization that survives rebases and amends, and seven-day pending expiry in `services/ruleset/bypass.go`, following `data-model.md` for `BypassRequest.status`, `BypassRequest.created_at`, `BypassRequest.expires_at`, `BypassRequest.decision_actor`, and `BypassRequest.authorization_scope`.
- [X] T025 [US3] Add bypass request and decision API handlers plus the `gitea.ruleset-bypass-reason` push-option path in `routers/api/v1/ruleset/`, `routers/private/hook_pre_receive.go`, and `services/ruleset/`.
- [X] T026 [US3] Add blocked-push request submission, reviewer decision pages, and in-product/email notifications containing repository, branch, blocking rule, finding, and reason for reviewers, plus the decision for requesters, in `routers/web/repo/`, `templates/`, and `services/notify/`.

**Checkpoint**: Secret findings are visible to authorized participants, requests have bounded scope and lifetime, and unauthorized pushes remain blocked.

---

## Phase 6: User Story 4 - Use external checks and release automation (Priority: P2)

**Goal**: Register and test external checks, run bounded authenticated checks asynchronously on pushes and PR heads, and support the Actions automatic-token bypass.

**Independent Test**: Register a check, verify connection output limits, require it on a branch, observe pending/success/failure for the exact head, confirm malformed or stale results cannot satisfy the rule, and verify an authorized Actions release update bypasses the configured ruleset.

### Tests for User Story 4

- [X] T027 [P] [US4] Add unit tests for check HMAC requests, timeout handling, response parsing and excerpt bounds, outbound destination policy, and stale-head results in `services/ruleset/external_check_test.go`; confirm they fail before implementation.
- [X] T028 [P] [US4] Add integration coverage for check registration, connection test, queued push/PR execution, required status, and Actions automatic-token bypass in `tests/integration/ruleset_external_check_test.go`; confirm it fails before implementation.

### Implementation for User Story 4

- [X] T029 [US4] Implement external-check CRUD for name, destination, and write-only encrypted shared secret, and return the connection-test HTTP status with at most 4 KB of response content in `services/ruleset/external_check.go` and `routers/api/v1/ruleset/`, following `data-model.md` for `ExternalCheck.destination`, `ExternalCheck.shared_secret`, and `ExternalCheckExecution.response_excerpt`.
- [X] T030 [US4] Add queued check execution with HMAC-SHA256 authentication, configured timeout and outbound-request policy, pending named commit status, parsed completion state, and 1 KB failure/4 KB connection response caps in `services/ruleset/external_check_worker.go`, following `data-model.md` for `InstanceSettings.external_check_timeout`, `ExternalCheckExecution.head_commit_id`, `ExternalCheckExecution.state`, and `ExternalCheckExecution.response_excerpt`.
- [X] T031 [US4] Trigger checks for targeted pushes and pull-request head updates and ensure results can satisfy required rules only for their initiating head SHA in `routers/private/hook_pre_receive.go`, `services/pull/`, and `services/ruleset/`.
- [X] T032 [US4] Add repository external-check management and connection-test UI in `routers/web/repo/setting/`, `templates/`, and `web_src/js/`.

**Checkpoint**: External checks run asynchronously under configured outbound policy and only the current head's successful result satisfies merge requirements.

---

## Phase 7: User Story 5 - Review rule outcomes and exceptions (Priority: P2)

**Goal**: Provide permission-aware repository and organization Rule Insights with filters, details, bypass decisions, retention, and audit events.

**Independent Test**: Generate passing, failing, evaluate-fail, bypassed, approved, denied, and expired records; verify required details and filters; check public repository, repository-reader, organization-member, pusher, and reviewer access scopes; confirm retained records are pruned after the configured period.

### Tests for User Story 5

- [X] T033 [P] [US5] Add integration tests for evaluation capture, ruleset/actor/outcome/branch filters, bypass summaries, secret redaction, and repository/organization visibility in `tests/integration/ruleset_insights_test.go`; confirm they fail before implementation.
- [X] T034 [P] [US5] Add browser coverage for repository and organization insights filters, evaluation detail, and bypass request status in `tests/e2e/ruleset.test.e2e.ts`; confirm it fails before implementation.

### Implementation for User Story 5

- [X] T035 [US5] Persist one evaluation per matching Active or Evaluate ruleset for each push or merge with actor, ref, old/new commits, outcome, and per-rule details, and register configured-retention cleanup in `services/ruleset/evaluation.go`, `models/ruleset/`, and `services/cron/`, following `data-model.md` for `EvaluationRecord.timestamp`, `EvaluationRecord.actor`, `EvaluationRecord.ref`, `EvaluationRecord.old_commit`, `EvaluationRecord.new_commit`, `EvaluationRecord.outcome`, `EvaluationRecord.rule_details`, and `InstanceSettings.insights_retention`.
- [X] T036 [US5] Implement paginated repository and organization insights queries and API filters for ruleset, actor, outcome, and branch with the contract's permission scopes in `services/ruleset/` and `routers/api/v1/ruleset/`.
- [X] T037 [US5] Add repository and organization Rule Insights pages with ruleset, actor, outcome, and branch filters, evaluation detail, bypass-request summaries, and matched-text redaction outside the pusher/reviewer view in `routers/web/repo/`, `routers/web/org/`, `templates/`, and `web_src/js/`.
- [X] T038 [US5] When audit logging is enabled, record ruleset create/update/delete, bypass approval/denial, and external-check add/remove events through existing audit APIs in `services/ruleset/` and the corresponding management handlers.
- [X] T039 [US5] Add retention cleanup tests and audit-event permission/detail coverage in `services/ruleset/evaluation_test.go` and `tests/integration/ruleset_insights_test.go`.

**Checkpoint**: Authorized readers can inspect complete, filterable policy outcomes and exception history without exposing secret matches broadly.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete API schema integration and validate the documented end-to-end workflow.

- [X] T040 Update generated Swagger/OpenAPI output for the ruleset, insight, bypass-request, and external-check endpoints in `routers/api/v1/swagger/`.
- [X] T041 Validate the feature scenarios and focused commands in `specs/001-rulesets-push-protection/quickstart.md` and adjust that guide to match the implemented workflow.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 are independent and can run in parallel.
- **Foundational (Phase 2)**: Starts after setup. Model registration and migrations depend on the model package; shared evaluation depends on persistence and migration structure. This phase blocks all stories.
- **User Stories (Phases 3-7)**: Start after foundation. Each story's tests precede implementation.
- **Polish (Phase 8)**: Depends on endpoint completion and all user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after foundation; establishes owner CRUD, target matching, enforcement modes, and receive integration.
- **US2 (P1)**: Depends on US1's matching and receive integration; adds concrete ref and merge rules.
- **US3 (P1)**: Depends on US1's ruleset matching and receive integration; adds secret scanning and delegated bypass requests.
- **US4 (P2)**: Depends on US1's rule configuration and US2's required-check status integration; adds external-check execution and the Actions automation flow.
- **US5 (P2)**: Depends on evaluation producers and bypass/external-check workflows from US1-US4; exposes their shared record and audit views.

### Parallel Opportunities

- T001 and T002 can run in parallel; T003-T006 are ordered by model and migration dependencies.
- Within US1, API handlers (T011) and settings pages (T012) can proceed in parallel after service validation and matching are defined; the receive integration (T013) uses separate hook files.
- Within US2, pull-request checks (T017) and status/signature aggregation (T018) touch separate service files after the receive rules are defined.
- Within US3, scanner work (T022) and bypass state-machine work (T024) can proceed in parallel after the story tests; request UI/API work follows the state-machine service.
- Within US4, external-check unit and integration tests (T027-T028) can be authored in parallel; worker implementation (T030) is independent of the management UI (T032) after the model contract is fixed.
- Within US5, API insight queries (T036) and insight pages (T037) can proceed in parallel after evaluation schema and permission behavior are agreed.

## Parallel Example: User Story 1

```text
After T010 establishes service operations and matching:
Task: T011 - Implement organization and repository ruleset REST handlers in routers/api/v1/ruleset/.
Task: T012 - Add organization and repository ruleset settings pages in routers/web/ and templates/.
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 to establish settings, storage, migrations, and shared evaluation.
2. Complete Phase 3 to deliver organization and repository ruleset targeting, Evaluate mode, and additive enforcement.
3. Validate US1 independently using its integration and browser scenarios before expanding the rule catalogue.

### Incremental Delivery

1. Deliver US1 as the first usable increment.
2. Add US2 ref, pull-request, approval, status, signature, and bypass-actor rules.
3. Add US3 push protection and reviewer-mediated exception requests.
4. Add US4 external checks and release automation.
5. Add US5 complete insights, filtering, retention, and audit history.

### Parallel Team Strategy

After shared foundation, US2 and US3 can be developed in parallel after US1's matching interfaces are stable. US4 follows the required-check interface; US5 integrates after evaluation and request records are available.
