---
description: "Task list for Organization Rulesets and Push Protection"
---

# Tasks: Organization Rulesets and Push Protection

**Input**: Design documents from `/specs/001-rulesets-push-protection/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included because quickstart.md names focused test scenarios to add with the implementation.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the same phase because it uses separate files and has no unfinished-task dependency.
- **[Story]**: The user story the task supports.
- All tasks name the repository paths they create or change.

## Path Conventions

Paths follow the layered Gitea structure in plan.md: `models/`, `services/`, `routers/`, `modules/`, `templates/`, `web_src/`, and `tests/` at repository root.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the ruleset domain persistence in Gitea's existing XORM model system.

- [ ] T001 Define the Ruleset, Target, Rule, BypassActor, and RuleEvaluation persistence types in `models/ruleset/ruleset.go` and `models/ruleset/evaluation.go`; use `data-model.md` canonical constraints for Ruleset.name, Ruleset.enforcement, Target.ref_kind, Target.include_patterns, Target.exclude_patterns, Target.default_branch_selector, Target.repository_include_patterns, Target.repository_exclude_patterns, Rule.parameters, Rule.custom_secret_pattern_name, Rule.expression, BypassActor.actor_type, BypassActor.actor_id, RuleEvaluation.repository_id, RuleEvaluation.organization_id, RuleEvaluation.actor_id, RuleEvaluation.ruleset_id, RuleEvaluation.outcome, RuleEvaluation.ref, RuleEvaluation.event_time, RuleEvaluation.retention_expiry, and RuleEvaluation.per_rule_detail.
- [ ] T002 Register the ruleset domain models for XORM table synchronization and add the required indexed columns in `models/db/models.go`, following the fields and query needs described in `data-model.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared permission checks for organization and repository ruleset surfaces.

- [ ] T003 Implement shared ruleset read/write authorization helpers in `services/ruleset/permissions.go` for organization members, repository readers, repository administrators, and organization owners, using the access boundaries in `contracts/rulesets-api.md`.

**Checkpoint**: Ruleset models are registered and every story can use the shared ownership and permission boundary.

---

## Phase 3: User Story 1 - Apply consistent rules across repositories (Priority: P1) 🎯 MVP

**Goal**: Manage rulesets and cumulatively enforce matching repository, ref, pull-request, check, signature, and ref-operation policies while supporting Evaluate mode.

**Independent Test**: Create an organization ruleset in Evaluate mode for two repositories and a branch pattern, verify matching and excluded updates are recorded without blocking, activate it, then verify a violating update is rejected and a compliant update succeeds alongside repository rules and legacy branch protection.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add target matching and policy combination unit coverage, including include/exclude patterns and organization plus repository scope, in `services/ruleset/ruleset_test.go`.
- [ ] T005 [P] [US1] Add the `TestRulesetEnforcement` integration scenario for Evaluate mode, active rejection, legacy branch protection, and multi-ref receives in `tests/integration/ruleset_enforcement_test.go`.

### Implementation for User Story 1

- [ ] T006 [US1] Implement target compilation, organization repository filtering, ref matching, and cumulative policy evaluation in `services/ruleset/targets.go` and `services/ruleset/evaluate.go`; cite `data-model.md` canonical constraints for Target.ref_kind, Target.include_patterns, Target.exclude_patterns, Target.default_branch_selector, Target.repository_include_patterns, and Target.repository_exclude_patterns.
- [ ] T007 [US1] Implement rule validation and evaluation for pull-request requirements, approval minimums, named statuses, verified signing keys, ref creation/deletion/force-update restrictions, and per-ruleset bypass actor resolution in `services/ruleset/rules.go`; cite `data-model.md` canonical constraints for Rule.parameters, Rule.custom_secret_pattern_name, Rule.expression, BypassActor.actor_type, and BypassActor.actor_id.
- [ ] T008 [US1] Connect cumulative ruleset and legacy branch-protection decisions to Git receive and pull-request merge readiness in `routers/private/hook_pre_receive.go` and `services/ruleset/pull.go`, preserving Evaluate and Disabled behavior from `contracts/receive-hook.md`.
- [ ] T009 [US1] Define ruleset request and response types in `modules/structs/ruleset.go` for organization and repository CRUD, target/rule configuration, inherited ruleset reads, pagination, and enforcement modes.
- [ ] T010 [US1] Implement organization and repository ruleset CRUD and applicable-parent listing endpoints with owner-scoped authorization in `routers/api/v1/org/ruleset.go` and `routers/api/v1/repo/ruleset.go`, following `contracts/rulesets-api.md`.
- [ ] T011 [US1] Register the ruleset API types and endpoints in `routers/api/v1/swagger/rulesets.go`.
- [ ] T012 [US1] Add organization ruleset management routes and templates in `routers/web/org/setting/ruleset.go` and `templates/org/settings/ruleset/`.
- [ ] T013 [US1] Add repository ruleset management routes and templates in `routers/web/repo/setting/ruleset.go` and `templates/repo/settings/ruleset/`, showing inherited organization rules as read-only and documenting the scan-size limitation when push protection is configured.

**Checkpoint**: Organization and repository rules can be created, inspected, evaluated cumulatively, and enforced independently of later bypass-request, external-check, and insights surfaces.

---

## Phase 4: User Story 2 - Stop credentials before they reach a repository (Priority: P1)

**Goal**: Detect recognized credentials in newly added content and reject matching pushes before refs move while showing actionable masked findings.

**Independent Test**: Push a synthetic recognized secret on a targeted ref and verify rejection with ruleset, type, file, line, commit, and masked excerpt; remove it and retry successfully, then confirm unchanged history is ignored and binary or oversized files are skipped.

### Tests for User Story 2

- [ ] T014 [P] [US2] Add the `TestPushProtection` integration scenario for added lines, unchanged content, new refs, multi-ref rejection, masking, and skipped binary or oversized files in `tests/integration/push_protection_test.go`.

### Implementation for User Story 2

- [ ] T015 [US2] Define the push-protection finding persistence type in `models/ruleset/finding.go` and register it in `models/db/models.go`; cite `data-model.md` canonical constraints for PushProtectionFinding.secret_type, PushProtectionFinding.file_path, PushProtectionFinding.line, PushProtectionFinding.commit_id, and PushProtectionFinding.masked_excerpt.
- [ ] T016 [US2] Implement built-in and custom secret-pattern scanning over newly added quarantine-aware diff lines in `services/ruleset/secret_scan.go` and `modules/secret/ruleset_patterns.go`; skip binary files and files over the documented limit, and cite `data-model.md` canonical constraints for PushProtectionFinding.file_path, PushProtectionFinding.line, and PushProtectionFinding.masked_excerpt.
- [ ] T017 [US2] Persist findings without raw matched values and format blocked-push diagnostics with ruleset, rule, type, commit, path, line, and fully masked excerpt in `services/ruleset/secret_scan.go` and `routers/private/hook_pre_receive.go`; cite `data-model.md` canonical constraints for PushProtectionFinding.secret_type, PushProtectionFinding.commit_id, and PushProtectionFinding.masked_excerpt.
- [ ] T018 [US2] Add a blocked-push details page that displays finding locations and safe retry guidance in `routers/web/repo/setting/ruleset.go` and `templates/repo/settings/ruleset/blocked_push.tmpl` without exposing matched credential text.

**Checkpoint**: Push protection blocks only newly introduced supported text matches and gives contributors enough masked location detail to fix a push.

---

## Phase 5: User Story 3 - Request and review a one-time bypass (Priority: P2)

**Goal**: Let blocked contributors request a branch-specific exception and let selected reviewers decide once, with notification and auditable consumption.

**Independent Test**: Submit a request for a blocked push, approve it as a selected team reviewer, amend the commit and retry as the requester on the approved branch; verify one successful push is allowed, while denial, expiry, another branch, or another requester grants no bypass.

### Tests for User Story 3

- [ ] T019 [P] [US3] Add integration coverage for request creation, reviewer authorization, first-decision-wins, approval consumption, branch/requester binding, denial, and expiry in `tests/integration/ruleset_bypass_test.go`.

### Implementation for User Story 3

- [ ] T020 [US3] Define bypass-request persistence and register it in `models/ruleset/bypass_request.go` and `models/db/models.go`; cite `data-model.md` canonical constraints for BypassRequest.ruleset_id, BypassRequest.repository_id, BypassRequest.branch, BypassRequest.requester_id, BypassRequest.reason, BypassRequest.status, BypassRequest.reviewer_team_ids, BypassRequest.approval_expiry, and BypassRequest.pending_expiry.
- [ ] T021 [US3] Implement atomic reviewer decisions, seven-day pending expiry, requester-and-branch-bound 24-hour approvals, and single successful-push consumption in `services/ruleset/bypass_request.go`; cite `data-model.md` canonical constraints for BypassRequest.status, BypassRequest.approval_expiry, BypassRequest.pending_expiry, and BypassRequest.consumed_time.
- [ ] T022 [US3] Define bypass-request API types and implement repository request list/create/read/approve/deny endpoints in `modules/structs/bypass_request.go` and `routers/api/v1/repo/bypass_request.go`, following `contracts/rulesets-api.md` and its visibility rules.
- [ ] T023 [US3] Add request review, decision, and status pages for contributors and selected reviewer-team members in `routers/web/repo/setting/bypass_request.go` and `templates/repo/settings/ruleset/bypass_request/`.
- [ ] T024 [US3] Parse `gitea.ruleset_bypass_request=<reason>` and create a request only for the single blocked ruleset/ref case in `routers/private/hook_pre_receive.go`, returning the request ID and review URL as specified by `contracts/receive-hook.md`.
- [ ] T025 [US3] Notify selected reviewer teams and requesters in-product and by email, including masked finding location, repository, branch, blocking rule, and reason, in `services/uinotification/ruleset.go` and `services/ruleset/bypass_request.go`.

**Checkpoint**: A bypass request is reviewable and grants only its requester one successful matching push during its approval window.

---

## Phase 6: User Story 4 - Use external checks and release automation (Priority: P2)

**Goal**: Configure repository-owned external checks, test their connection, associate bounded results with commits, and honor explicitly configured Gitea Actions bypasses.

**Independent Test**: Configure and test an HTTPS check; verify explicit success satisfies a required check and failure, pending, invalid, unreadable, non-2xx, or timeout outcomes do not; verify an allowed Gitea Actions push is recorded as a bypass.

### Tests for User Story 4

- [ ] T026 [P] [US4] Add the `TestExternalChecks` integration scenario for success, failure, pending, malformed responses, non-2xx, timeout, result association, and bounded previews in `tests/integration/external_checks_test.go`.

### Implementation for User Story 4

- [ ] T027 [US4] Define external-check and result persistence types and register them in `models/ruleset/external_check.go`, `models/ruleset/external_check_result.go`, and `models/db/models.go`; cite `data-model.md` canonical constraints for ExternalCheck.name, ExternalCheck.url, ExternalCheck.encrypted_shared_secret, ExternalCheck.enabled, ExternalCheckResult.commit_sha, ExternalCheckResult.result_status, and ExternalCheckResult.response_detail.
- [ ] T028 [US4] Implement encrypted secret storage, HTTPS-only URLs, redirect refusal, bounded concurrent HTTP requests, explicit-success response parsing, and sanitized result persistence in `services/ruleset/external_check.go`; cite `data-model.md` canonical constraints for ExternalCheck.url, ExternalCheck.encrypted_shared_secret, ExternalCheckResult.commit_sha, and ExternalCheckResult.response_detail.
- [ ] T029 [US4] Invoke configured external checks for matching receive and pull-request head evaluations and apply fail-closed active rules with non-blocking Evaluate results in `services/ruleset/evaluate.go` and `services/ruleset/pull.go`.
- [ ] T030 [US4] Define external-check API types and implement repository list/create/update/delete/test endpoints in `modules/structs/external_check.go` and `routers/api/v1/repo/external_check.go`, never returning the shared secret and limiting test previews per `contracts/external-check.md`.
- [ ] T031 [US4] Add repository external-check management and connection-test feedback in `routers/web/repo/setting/external_check.go` and `templates/repo/settings/ruleset/external_check.tmpl`.
- [ ] T032 [US4] Expose external-check status to ruleset evaluation details while honoring a configured Gitea Actions bypass actor in `services/ruleset/evaluate.go` and `routers/private/hook_pre_receive.go`.

**Checkpoint**: Required external checks have bounded, secret-safe results tied to the proposed commit and can block active policy failures.

---

## Phase 7: User Story 5 - Understand ruleset decisions (Priority: P2)

**Goal**: Make evaluations, findings, bypass decisions, and check results queryable with appropriate repository and organization visibility and retention.

**Independent Test**: Generate passing, failing, Evaluate-mode, bypassed, and request-decision records; verify readers can filter and inspect them with masked findings and that records disappear after configured retention.

### Tests for User Story 5

- [ ] T033 [P] [US5] Add integration coverage for evaluation grouping, filters, public repository visibility, organization-member visibility, masked findings, and retention expiry in `tests/integration/ruleset_insights_test.go`.

### Implementation for User Story 5

- [ ] T034 [US5] Implement retention cleanup for rule-evaluation records and schedule it with Gitea's existing maintenance jobs in `services/ruleset/retention.go`; cite `data-model.md` canonical constraints for RuleEvaluation.event_time and RuleEvaluation.retention_expiry.
- [ ] T035 [US5] Persist per-ref outcomes for accepted, rejected, evaluated, and bypassed receive and merge operations, retaining rejected receive records and sanitized check/finding details in `services/ruleset/evaluate.go`; cite `data-model.md` canonical constraints for RuleEvaluation.outcome and RuleEvaluation.per_rule_detail.
- [ ] T036 [US5] Implement repository and organization Rule Insights filtering, grouped multi-ref suites, access control, and exclusion of expired records in `services/ruleset/insights.go`; cite `data-model.md` canonical constraints for RuleEvaluation.repository_id, RuleEvaluation.organization_id, RuleEvaluation.actor_id, RuleEvaluation.ruleset_id, RuleEvaluation.outcome, RuleEvaluation.ref, and RuleEvaluation.event_time.
- [ ] T037 [US5] Define Rule Insights API types and implement repository and organization rule-suite list/detail endpoints with ruleset, actor, outcome, and branch filters in `modules/structs/rule_insights.go`, `routers/api/v1/repo/rule_insights.go`, and `routers/api/v1/org/rule_insights.go`.
- [ ] T038 [US5] Register Rule Insights endpoints and response types in `routers/api/v1/swagger/rule_insights.go`.
- [ ] T039 [US5] Add repository and organization Rule Insights pages with filter controls and per-rule explanations in `routers/web/repo/setting/rule_insights.go`, `routers/web/org/setting/rule_insights.go`, `templates/repo/settings/ruleset/insights.tmpl`, and `templates/org/settings/rule_insights.tmpl`.

**Checkpoint**: Readers can inspect permitted, retained evaluation and request records and understand outcomes without seeing credential values.

---

## Phase 8: User Story 6 - Set instance-wide ruleset defaults (Priority: P3)

**Goal**: Let instance operators control feature availability, secret-pattern defaults, check timeout, insight retention, and owner ruleset limits while preserving existing behavior without rulesets.

**Independent Test**: Verify feature enablement on upgrade and configurable defaults/limits, then confirm a repository without matching rulesets continues to follow its existing behavior.

### Tests for User Story 6

- [ ] T040 [P] [US6] Add integration coverage for default-on upgrade behavior, each operator setting, owner limit enforcement, and unaffected repositories without rulesets in `tests/integration/ruleset_settings_test.go`.

### Implementation for User Story 6

- [ ] T041 [US6] Add ruleset instance settings and defaults to `modules/setting/ruleset.go` and wire config parsing in `modules/setting/setting.go`; cite `data-model.md` canonical constraints for InstanceRulesetSettings.feature_enabled, InstanceRulesetSettings.builtin_patterns_enabled, InstanceRulesetSettings.external_check_timeout, InstanceRulesetSettings.insights_retention, and InstanceRulesetSettings.owner_ruleset_limit.
- [ ] T042 [US6] Add operator-facing settings controls and validation in `routers/web/admin/config/ruleset.go` and `templates/admin/config/ruleset.tmpl`, citing `data-model.md` canonical constraints for InstanceRulesetSettings.external_check_timeout, InstanceRulesetSettings.insights_retention, and InstanceRulesetSettings.owner_ruleset_limit.
- [ ] T043 [US6] Enforce the configured owner ruleset limit and apply instance defaults to new rulesets and evaluations in `services/ruleset/rulesets.go` and `services/ruleset/evaluate.go`; cite `data-model.md` canonical constraints for InstanceRulesetSettings.feature_enabled, InstanceRulesetSettings.builtin_patterns_enabled, InstanceRulesetSettings.external_check_timeout, InstanceRulesetSettings.insights_retention, and InstanceRulesetSettings.owner_ruleset_limit.

**Checkpoint**: Instance settings govern subsequent ruleset operations, and repositories without applicable rulesets retain existing behavior.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Finish user-facing guidance and validate the implementation through the feature quickstart.

- [ ] T044 [P] Document ruleset management, supported secret scanning limits, external-check configuration, bypass requests, and Rule Insights in `docs/usage/rulesets.md`.
- [ ] T045 Update `specs/001-rulesets-push-protection/quickstart.md` with the final focused test names and commands after the story tests are implemented.
- [ ] T046 Run the feature validation commands documented in `specs/001-rulesets-push-protection/quickstart.md` and resolve any failures in the affected implementation paths.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes XORM models and registration.
- **Foundational (Phase 2)**: Depends on Setup; provides shared authorization helpers and blocks all story work.
- **User Stories (Phases 3-8)**: Depend on Foundational. US1 and US2 are P1. US3, US4, and US5 are P2; US6 is P3.
- **Polish (Phase 9)**: Depends on the stories included in the delivery and their focused validation.

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2; delivers the core cumulative ruleset behavior and management surface.
- **US2 (P1)**: Can start after Phase 2; uses US1 target resolution and receive evaluation to scope secret scanning.
- **US3 (P2)**: Can start after Phase 2; its Git push-option path extends the receive integration from US1/US2.
- **US4 (P2)**: Can start after Phase 2; external-check evaluations plug into the policy evaluator delivered by US1.
- **US5 (P2)**: Can start after Phase 2; records and queries outcomes produced by US1-US4, with list/detail UI and API deliverable once at least one evaluator is integrated.
- **US6 (P3)**: Can start after Phase 2; settings feed ruleset creation, scanning, check timeouts, and retention in the other stories.

### Within Each User Story

- Test tasks precede their story implementation tasks.
- Persistence and service behavior precede their API and UI consumers.
- Contract behavior in `contracts/` is the source for endpoint, receive, and external-check details.

### Parallel Opportunities

- T004 and T005 can be prepared in parallel after Phase 2; they use separate test files.
- T014 can proceed alongside other story test preparation after Phase 2.
- T019, T026, T033, and T040 use separate story test files and can be prepared in parallel after Phase 2.
- After Phase 2, separate story phases can be staffed in parallel where their shared files are coordinated; integration tasks that touch `routers/private/hook_pre_receive.go`, `services/ruleset/evaluate.go`, or `models/db/models.go` should be sequenced when editing the same file.
- Within US5, the three page templates and their separate repository/organization route handlers can be split after the insights service and API types are defined.

## Parallel Example: User Story 1

```text
Task: T004 target matching unit coverage in services/ruleset/ruleset_test.go
Task: T005 enforcement integration coverage in tests/integration/ruleset_enforcement_test.go
```

## Parallel Example: User Story 3

```text
Task: T023 request review pages in routers/web/repo/setting/bypass_request.go and templates/repo/settings/ruleset/bypass_request/
Task: T025 reviewer and requester notifications in services/uinotification/ruleset.go
```

## Parallel Example: User Story 5

```text
Task: T037 Rule Insights API endpoints in routers/api/v1/repo/rule_insights.go and routers/api/v1/org/rule_insights.go
Task: T039 Rule Insights pages in templates/repo/settings/ruleset/insights.tmpl and templates/org/settings/rule_insights.tmpl
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 target matching, cumulative evaluation, management APIs, and settings pages.
3. Validate the US1 independent test and deliver organization/repository ruleset management and enforcement as the MVP.

### Incremental Delivery

1. Add US2 to prevent recognized credentials from reaching protected refs.
2. Add US3 delegated, one-time bypass decisions.
3. Add US4 external checks and release automation bypass support.
4. Add US5 queryable insights across evaluations and decisions.
5. Add US6 operator defaults and limits.
6. Complete Polish tasks for user guidance and focused validation.

### Parallel Team Strategy

After Phase 2, US1 and US2 can progress in parallel with coordination around the receive hook and evaluation files. US3, US4, and US5 can follow in parallel when the shared hook, evaluator, persistence registration, and service files are assigned without overlapping edits. US6 can proceed in parallel on its settings-specific files and connect to shared service defaults at integration.
