---
description: "Task list for organization rulesets and push protection"
---

# Tasks: Organization Rulesets and Push Protection

**Input**: Design documents from `specs/001-ruleset-push-protection/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: The specification defines independent test criteria and acceptance scenarios for each user story, so this task list includes focused model, service, frontend, and integration test tasks.

**Organization**: Tasks are grouped by user story to support incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it uses different files and has no unfinished dependency.
- **[Story]**: User story this task implements (US1–US7).
- Descriptions include repository file paths. Data-model constraints cite `data-model.md` and the exact entity fields.

## Phase 1: Setup

**Purpose**: Register the operator controls and their documented defaults before feature services consume them.

- [ ] T001 [P] Add typed `[ruleset]` settings and defaults for feature enablement, built-in secret patterns, external-check timeout, Insight retention, and per-owner ruleset limit in `modules/setting/ruleset.go`.
- [ ] T002 [P] Document the `[ruleset]` settings and defaults in `custom/conf/app.example.ini`.

---

## Phase 2: Foundational

**Purpose**: Add shared persistence and migration infrastructure required by all stories.

- [ ] T003 [P] Implement ruleset and target persistence with ownership and target validation; cite `data-model.md` fields `Ruleset.owner_type`, `Ruleset.owner_id`, `Ruleset.name`, `Ruleset.enforcement`, `Target.target_kind`, `Target.include_patterns`, and `Target.exclude_patterns` in `models/ruleset/ruleset.go` and `models/ruleset/target.go`.
- [ ] T004 [P] Implement external-check configuration and run persistence, encrypting secrets and bounding stored response details; cite `data-model.md` fields `ExternalCheck.name`, `ExternalCheck.url`, `ExternalCheck.secret_encrypted`, `ExternalCheckRun.ref`, `ExternalCheckRun.before_revision`, `ExternalCheckRun.after_revision`, `ExternalCheckRun.state`, `ExternalCheckRun.attempt_count`, `ExternalCheckRun.next_attempt_at`, `ExternalCheckRun.response_status`, and `ExternalCheckRun.details` in `models/ruleset/external_check.go` and `models/ruleset/external_check_run.go`.
- [ ] T005 [P] Implement bypass-request persistence and first-decision transition helpers; cite `data-model.md` fields `BypassRequest.requester_id`, `BypassRequest.ref`, `BypassRequest.reason`, `BypassRequest.status`, `BypassRequest.decided_by`, `BypassRequest.decision`, `BypassRequest.review_expires_at`, and `BypassRequest.bypass_valid_until` in `models/ruleset/bypass_request.go`.
- [ ] T006 [P] Implement evaluation, per-rule result, and finding persistence with bounded details and masked secret excerpts; cite `data-model.md` fields `Rule Evaluation.outcome`, `Rule Result.result`, `Rule Result.details`, `Finding.path`, `Finding.line`, `Finding.secret_type`, `Finding.commit_id`, and `Finding.masked_excerpt` in `models/ruleset/evaluation.go` and `models/ruleset/finding.go`.
- [ ] T007 Add the ordered schema migration and indexes for rulesets, targets, bypass actors/reviewer teams, external checks/runs, bypass requests, evaluations, rule results, and findings in `modelmigration/v1_27/v343.go`.
- [ ] T008 Add SQLite migration coverage for all ruleset tables, indexes, and upgrade/downgrade expectations in `models/ruleset/ruleset_test.go`.

**Checkpoint**: Shared settings and persistence are available; story work can proceed after the migration and model tasks complete.

---

## Phase 3: User Story 1 - Set organization-wide ref rules (Priority: P1) 🎯 MVP

**Goal**: Let organization owners define targetable policies, let repository administrators add local policies, and apply all matching active policies alongside existing branch protection.

**Independent Test**: Create an organization ruleset that targets two repositories and selected branch/tag patterns; verify matching and nonmatching scope, Evaluate-mode outcomes without blocking, read-only inherited policy, and enforcement of all applicable active ref-operation rules.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add unit tests for repository/ref include and exclude patterns, `~DEFAULT_BRANCH`, `~ALL`, and active/evaluate/disabled matching in `services/ruleset/match_test.go`.
- [ ] T010 [P] [US1] Add integration coverage for organization and repository ruleset permissions, matching ref operations, and inherited-policy visibility in `tests/integration/ruleset_test.go`.

### Implementation for User Story 1

- [ ] T011 [P] [US1] Implement repository and ref target resolution with include/exclude precedence and special selectors in `services/ruleset/match.go`.
- [ ] T012 [US1] Implement ruleset aggregation so all matching active policies and existing branch protection must pass, Evaluate records outcomes without blocking, and Disabled policies are skipped in `services/ruleset/evaluate.go`.
- [ ] T013 [US1] Implement create/delete/force-push ref-operation rules and bypass-actor matching in `services/ruleset/ref_rules.go` and `services/ruleset/bypass_actor.go`.
- [ ] T014 [US1] Integrate matching ruleset ref-operation enforcement into private pre-receive evaluation before refs move in `routers/private/hook_pre_receive.go`.
- [ ] T015 [P] [US1] Add organization ruleset list, create, edit, delete, and permission handlers in `routers/web/org/setting/ruleset.go`.
- [ ] T016 [P] [US1] Add repository ruleset management handlers, including read-only inherited organization policies, in `routers/web/repo/setting/ruleset.go`.
- [ ] T017 [P] [US1] Add organization ruleset management views with repository/ref patterns, enforcement mode, rules, bypass actors, and reviewer-team controls in `templates/org/settings/rulesets.tmpl`.
- [ ] T018 [P] [US1] Add repository ruleset management views that distinguish editable repository policy from inherited organization policy in `templates/repo/settings/rulesets.tmpl`.
- [ ] T019 [US1] Implement ruleset pattern and rule form interactions in `web_src/js/features/ruleset.ts`.

**Checkpoint**: Organization and repository rulesets can be configured, displayed, matched, and independently evaluated for ref operations.

---

## Phase 4: User Story 2 - Understand and resolve a blocked push (Priority: P1)

**Goal**: Reject violating pushes before refs move, explain the blocking policy, and detect newly added secret-like text without scanning binary, oversized, or existing content.

**Independent Test**: Attempt a violating ref update and a push adding a recognized synthetic secret; verify both rejection details and unchanged refs, then push a corrected change. Verify binary files, files over 1 MB, and changes only to existing lines are excluded.

### Tests for User Story 2

- [ ] T020 [P] [US2] Add unit tests for added-line scanning, new-ref commit range handling, masking, binary/over-1-MB exclusions, and built-in/custom patterns in `services/ruleset/secret_scan_test.go`.
- [ ] T021 [P] [US2] Add integration coverage for rejected pushes, persisted failure outcomes, corrected pushes, and unchanged refs in `tests/integration/ruleset_push_protection_test.go`.

### Implementation for User Story 2

- [ ] T022 [P] [US2] Add the initial 40 built-in credential patterns and secret-type identifiers in `services/ruleset/secret_patterns.go`.
- [ ] T023 [US2] Scan only added lines in newly introduced commits and return masked findings with file, line, type, and commit details in `services/ruleset/secret_scan.go`.
- [ ] T024 [US2] Evaluate secret rules and persist rejected-push findings before returning from receive processing in `services/ruleset/push.go` and `routers/private/hook_pre_receive.go`.
- [ ] T025 [US2] Record accepted push evaluations after refs move and ensure raw credential candidates are not logged or persisted in `routers/private/hook_post_receive.go` and `models/ruleset/finding.go`.
- [ ] T026 [P] [US2] Add the blocked-push explanation and finding page with ruleset, rule, ref, file, line, secret type, commit, masked excerpt, and remediation link in `templates/repo/ruleset/blocked_push.tmpl` and `routers/web/repo/ruleset.go`.

**Checkpoint**: Contributors receive actionable rejection details, while secret findings remain masked and bounded to newly added text.

---

## Phase 5: User Story 3 - Request and review a one-time exception (Priority: P1)

**Goal**: Allow a rejected pusher to request a ruleset/ref-specific exception, designated team members to make a final decision, and approved pushes to bypass only that ruleset for 24 hours.

**Independent Test**: Submit requests through the web form and Git push option, decide concurrently as eligible reviewers, and verify notification, first-decision finality, seven-day pending expiry, 24-hour approval, amend/rebase eligibility, and continued enforcement by other rulesets.

### Tests for User Story 3

- [ ] T027 [P] [US3] Add unit tests for request validation, reviewer authorization, first-decision concurrency, seven-day expiry, and requester/ref/ruleset-bound 24-hour approval in `services/ruleset/bypass_request_test.go`.
- [ ] T028 [P] [US3] Add integration coverage for web and push-option requests, reviewer decisions, notifications, approved pushes, and unaffected rulesets in `tests/integration/ruleset_bypass_request_test.go`.

### Implementation for User Story 3

- [ ] T029 [US3] Implement request creation, reviewer-team authorization, atomic approve/deny decisions, expiry checks, and approval lookup in `services/ruleset/bypass_request.go`.
- [ ] T030 [US3] Parse and validate `gitea.ruleset-bypass-request` on rejected pushes and bind requests to the authenticated pusher and full ref in `routers/private/hook_pre_receive.go`.
- [ ] T031 [US3] Add bypass request create/show/approve/deny handlers with requester and reviewer authorization in `routers/web/repo/ruleset_bypass.go`.
- [ ] T032 [P] [US3] Add the blocked-push bypass request form and reviewer decision views in `templates/repo/ruleset/bypass_request.tmpl` and `templates/repo/ruleset/bypass_review.tmpl`.
- [ ] T033 [US3] Notify configured reviewer teams and requesters through Gitea notifications and email with repository, ref, blocking rule, finding, and reason in `services/ruleset/bypass_notification.go`.
- [ ] T034 [US3] Apply an approved request only to its requester, ruleset, repository, and full ref, and record each actual bypass in `services/ruleset/evaluate.go`.

**Checkpoint**: A reviewed exception can authorize eligible pushes for its defined window without waiving other policies.

---

## Phase 6: User Story 4 - Enforce pull request, check, and signature policy (Priority: P1)

**Goal**: Require pull requests, minimum approvals, successful named checks, and verified signatures from registered signing keys for applicable branches.

**Independent Test**: Exercise direct updates and pull-request merges with insufficient approvals, missing/pending/failed checks, and verified/unverified GPG or SSH signatures; only eligible updates proceed, regardless of commit email.

### Tests for User Story 4

- [ ] T035 [P] [US4] Add service tests for required PRs, approval counts, required commit statuses, signature identity, and key-based verification independent of commit email in `services/ruleset/pull_rules_test.go`.
- [ ] T036 [P] [US4] Add integration coverage for direct-push rejection and merge eligibility under combined rulesets and existing branch protection in `tests/integration/ruleset_pull_request_test.go`.

### Implementation for User Story 4

- [ ] T037 [P] [US4] Implement new-commit signature verification against registered GPG/SSH keys and instance signing keys in `services/ruleset/signature.go`.
- [ ] T038 [US4] Implement pull-request, minimum-approval, and named commit-status evaluation in `services/ruleset/pull_rules.go`.
- [ ] T039 [US4] Add ruleset checks to pull-request merge eligibility, including checks tied to the current head revision, in `services/pull/check.go`.
- [ ] T040 [US4] Enforce ruleset eligibility during the final merge validation path in `services/pull/merge.go`.
- [ ] T041 [US4] Record merge-attempt rule evaluations and per-rule failures for Rule Insights in `services/ruleset/evaluate.go`.

**Checkpoint**: Direct pushes and merges follow the same applicable policy floor, including existing branch protection.

---

## Phase 7: User Story 5 - Configure an external policy check (Priority: P2)

**Goal**: Let repository administrators configure and test external policy services, run authenticated checks asynchronously, and make required results visible and merge-blocking.

**Independent Test**: Configure a deterministic HTTP service, verify the test response is capped at 4 KB, trigger a push and pull-request-head check, and verify signed request content, status context, retries, response bounds, egress/redirect policy, and merge gating.

### Tests for User Story 5

- [ ] T042 [P] [US5] Add service tests for HMAC request signing, bounded bodies/details, timeout, retry/backoff, invalid results, redirect limits, and outbound-egress enforcement in `services/ruleset/external_check_test.go`.
- [ ] T043 [P] [US5] Add integration coverage for check configuration, test connection, push/PR triggers, status results, and merge gating in `tests/integration/ruleset_external_check_test.go`.

### Implementation for User Story 5

- [ ] T044 [US5] Implement external-check configuration validation, encrypted secret handling, sample connection requests, and 4-KB test response bounds in `services/ruleset/external_check.go`.
- [ ] T045 [US5] Implement asynchronous signed requests using the exact contract payload, outbound egress checks, at most five validated redirects, and 1-KB displayed details in `services/ruleset/external_check_client.go`.
- [ ] T046 [US5] Schedule checks for matching pushes and pull-request head updates, persist status context `ruleset/<name>`, and retry failed runs at most three times after the initial attempt in `services/ruleset/external_check_worker.go` and `routers/private/hook_post_receive.go`.
- [ ] T047 [US5] Add repository external-check configuration and connection-test handlers without returning saved secrets in `routers/web/repo/setting/external_check.go`.
- [ ] T048 [P] [US5] Add external-check settings and test-result views in `templates/repo/settings/external_checks.tmpl`.
- [ ] T049 [US5] Include required external-check status for the current pull-request head in merge eligibility in `services/pull/check.go`.

**Checkpoint**: External check results are authenticated, asynchronous, bounded, visible, and enforced when required.

---

## Phase 8: User Story 6 - Review rule activity and decisions (Priority: P2)

**Goal**: Provide authorized repository and organization readers with searchable Rule Insights for evaluations, findings, bypass requests, decisions, and bypass use.

**Independent Test**: Generate pass, fail, evaluate-only, bypass, and request decision events; verify repository and organization permissions, filters, masked details, and configured retention cleanup.

### Tests for User Story 6

- [ ] T050 [P] [US6] Add query tests for Insight filters, permission scopes, organization repository aggregation, and retention cutoff in `models/ruleset/insight_test.go`.
- [ ] T051 [P] [US6] Add integration coverage for repository/organization Insight views, filter combinations, public-repository read access, and masked secret findings in `tests/integration/ruleset_insights_test.go`.

### Implementation for User Story 6

- [ ] T052 [US6] Implement indexed Insight queries and repository/organization permission scoping for ruleset, repository, actor, outcome, and ref filters in `models/ruleset/insight.go`.
- [ ] T053 [US6] Add repository and organization Rule Insights handlers with pagination and filter validation in `routers/web/repo/ruleset_insights.go` and `routers/web/org/setting/ruleset_insights.go`.
- [ ] T054 [P] [US6] Add repository and organization Rule Insights list and detail templates with bounded findings and request decisions in `templates/repo/ruleset/insights.tmpl` and `templates/org/settings/ruleset_insights.tmpl`.
- [ ] T055 [US6] Implement Insight retention cleanup using the configured retention period in `services/ruleset/insight_cleanup.go`.
- [ ] T056 [US6] Add audit events for ruleset CRUD, external-check addition/removal, and bypass decisions in `services/ruleset/audit.go`.
- [ ] T057 [US6] Publish bounded-label counters and histograms for evaluations, secret-type blocks, bypass request decisions/timing, and external-check latency/failures in `modules/metrics/ruleset.go`.
- [ ] T058 [US6] Add Insight filter interactions for ruleset, repository, actor, outcome, and branch in `web_src/js/features/ruleset_insights.ts`.

**Checkpoint**: Authorized readers can review policy outcomes and decisions across the permitted repository scope.

---

## Phase 9: User Story 7 - Keep release automation working (Priority: P2)

**Goal**: Allow Gitea Actions to bypass only rulesets that explicitly list it, and make each automation bypass visible in Rule Insights.

**Independent Test**: Configure Gitea Actions as a bypass actor and push a matching branch update and tag using the automatic token; verify allowed updates are attributed to Gitea Actions and unlisted workflows remain subject to policy.

### Tests for User Story 7

- [ ] T059 [P] [US7] Add integration coverage for Actions token identity, matching and nonmatching bypass configuration, branch/tag updates, and recorded actor in `tests/integration/ruleset_actions_bypass_test.go`.

### Implementation for User Story 7

- [ ] T060 [US7] Resolve automatic-token receive identity to the Gitea Actions bypass actor and evaluate it only against explicitly configured rulesets in `services/ruleset/bypass_actor.go`.
- [ ] T061 [US7] Record Gitea Actions as the actor and bypass outcome for each permitted ref update in `services/ruleset/evaluate.go`.

**Checkpoint**: Configured release automation works under its explicit exception and remains auditable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Validate the complete feature against the implementation quickstart and repository conventions.

- [ ] T062 [P] Validate the end-to-end acceptance scenarios and operator settings in `specs/001-ruleset-push-protection/quickstart.md`.
- [ ] T063 Review ruleset and external-check routes, persisted findings, logs, metrics labels, and templates for permission enforcement and secret redaction in `services/ruleset/`, `routers/`, and `templates/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings and operator documentation can be prepared first.
- **Foundational (Phase 2)**: Depends on setup; shared models and schema block all story implementation.
- **User Stories (Phases 3–9)**: Depend on foundational persistence and migration.
- **Polish (Phase 10)**: Depends on the stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after foundational work; no dependency on another story. This is the suggested MVP.
- **US2 (P1)**: Starts after foundational work; extends US1's receive evaluation path to scan and explain violations.
- **US3 (P1)**: Starts after foundational work; uses the rejected-push flow from US2 and the evaluator from US1.
- **US4 (P1)**: Starts after foundational work; integrates with existing pull-request checks and merge flow, and shares evaluation persistence.
- **US5 (P2)**: Starts after foundational work; its required check is consumed by US4 merge eligibility, so merge gating completes after both stories.
- **US6 (P2)**: Starts after foundational work; uses the event records produced by the other stories. Seeded records allow its query and permission work to be implemented independently.
- **US7 (P2)**: Starts after foundational work; extends the bypass actor matching introduced in US1 and records the resulting event.

### Within Each User Story

- Complete focused tests before or alongside the corresponding implementation tasks.
- Implement model/service behavior before route, receive-hook, or merge-flow integration.
- Keep repository and organization permission checks in the same story as the user-visible operation.
- US2 depends on US1's receive evaluator; US3 depends on the US2 rejection flow; US5 merge gating depends on US4's merge integration; US7 extends US1's bypass actor model.

### Parallel Opportunities

- T001 and T002 can run in parallel; T003–T006 can also run in parallel because each owns distinct model files.
- In US1, T009 and T010 can run in parallel; organization handlers/templates can proceed alongside repository handlers/templates after target/rule contracts are stable.
- In US2, scanner tests and integration tests can run in parallel; built-in patterns can be assembled while scanner tests are written.
- In US3, model/service tests can run alongside the web templates; notifications can proceed independently once request fields are fixed.
- In US4, signature verification and PR rule tests can proceed in parallel; final merge integration follows the rule evaluator.
- In US5, client tests and settings UI can proceed independently; worker scheduling follows the external-check client.
- In US6, query tests, templates, retention cleanup, and bounded metrics can be developed in parallel after evaluation fields are stable.
- US1, US4, US6, and initial US5 configuration work can be staffed in parallel after foundational tasks; US2, US3, and US7 follow their stated receive/bypass dependencies.

## Parallel Example: User Story 1

```text
Task: T009 — Add target and enforcement-mode unit tests in services/ruleset/match_test.go
Task: T010 — Add ruleset permission and ref-operation integration coverage in tests/integration/ruleset_test.go
Task: T015 — Add organization ruleset handlers in routers/web/org/setting/ruleset.go
Task: T016 — Add repository ruleset handlers in routers/web/repo/setting/ruleset.go
Task: T017 — Add organization ruleset templates in templates/org/settings/rulesets/
Task: T018 — Add repository ruleset templates in templates/repo/settings/rulesets/
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1: organization/repository configuration, targeting, Evaluate mode, and ref-operation enforcement.
3. Validate US1 independently with two repositories, selected refs, and matching/nonmatching updates.
4. Deliver US1 as the initial policy-management increment; add push explanations and secret protection in US2 next.

### Incremental Delivery

1. Setup + Foundational → settings and persistence ready.
2. US1 → organization/repository ruleset targeting and ref policy.
3. US2 + US3 + US4 → protected pushes, delegated exceptions, and merge requirements.
4. US5 + US6 + US7 → external policy checks, reviewable history, and automation bypass.
5. Complete the quickstart scenarios and cross-cutting security review before release.

### Parallel Team Strategy

1. Complete Setup and Foundational tasks together.
2. Start independent story slices in parallel after shared schema is stable; coordinate shared receive hooks, evaluator files, and pull merge files using the stated dependencies.
3. Add US2 before US3, complete US4 before US5 merge gating, and complete US1 bypass support before US7.

## Notes

- `[P]` marks tasks that can run concurrently without editing the same files or depending on incomplete work.
- Every story task has a `[US#]` label; setup, foundation, and polish tasks intentionally do not.
- Constraints for persisted fields are cited to `data-model.md` by entity and field in the implementing model tasks.
- The feature adds no public REST API; route work is limited to the specified web flows and internal Git receive/external-check contracts.
