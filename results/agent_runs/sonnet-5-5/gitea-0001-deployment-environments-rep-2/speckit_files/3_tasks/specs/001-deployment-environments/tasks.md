# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/external-gate.md, quickstart.md

**Tests**: Included. plan.md and quickstart.md call for unit tests, one integration test file, a migration test and one e2e test. Keep them few and fast (AGENTS.md): extend existing tests where possible.

**Organization**: Grouped by user story. Stories US1–US3 are P1, US4–US6 P2, US7–US9 P3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1…US9)
- Field citations use `data-model.md` and `Entity.field`; the data model is the canonical source for constraints.
- Before coding, read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`. Run `make fmt` after `.go` edits, `make generate-swagger` after API changes, and the relevant `make lint-*` targets. Only edit `locale_en-US.json` in `options/locale`.

## Path Conventions

Gitea layering per plan.md: `models/` → `services/` → `routers/` → `templates/`; migration in `modelmigration/v29/`.

---

## Phase 1: Setup

**Purpose**: Feature flag and settings

- [ ] T001 Add `[actions]` settings `ENVIRONMENTS_ENABLED` (default false), `ENVIRONMENT_RUN_EXPIRY` (30d), `ENVIRONMENT_RERUN_WINDOW` (24h), `ENVIRONMENT_GATE_DEADLINE` (7d) in `modules/setting/actions.go` (FR-070, FR-028, FR-035, FR-055)
- [ ] T002 [P] Document the new settings in `custom/conf/app.example.ini`
- [ ] T003 [P] Add the `environment:` audit action family (the list in data-model.md "Audit actions") and register the family prefix for `ActionFilters` in `models/audit/action.go` (FR-030, FR-031)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, fail-closed audit, job parsing. No story can start before this completes.

**⚠️ CRITICAL**: Complete before any user story.

- [ ] T004 Create migration `modelmigration/v29/` adding tables `action_environment`, `action_environment_reviewer`, `action_deployment`, `action_deployment_approval`, `action_deployment_gate`; add `environment_id` to `secret` and `action_variable` (included in their uniqueness); add `EnvironmentName` and `DeploymentID` to `action_run_job`; register it in the migration list. Honour the constraints of `data-model.md` `ActionEnvironment.Name`, `ActionEnvironmentReviewer`, `ActionDeploymentApproval`
- [ ] T005 [P] Add migration test for v29 in `modelmigration/v29/` per `docs/testing.md` (migration tests)
- [ ] T006 [P] Implement `ActionEnvironment` and `ActionEnvironmentReviewer` models with CRUD, scope handling, case-insensitive name lookup and validation in `models/actions/environment.go`, citing `data-model.md` `ActionEnvironment.Name`, `ActionEnvironment.WaitMinutes`, `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.BranchPolicy`, `ActionEnvironment.GateURL`, `ActionEnvironment.GateDeadlineSeconds`, `ActionEnvironmentReviewer` (exactly one of user/team)
- [ ] T007 [P] Implement `ActionDeployment`, `ActionDeploymentApproval`, `ActionDeploymentGate` models with state-transition helpers (conditional update on status so exactly one release occurs, R7) in `models/actions/deployment.go`, citing `data-model.md` `ActionDeployment.Status`, `ActionDeployment.ReleasedBy`, `ActionDeployment.WorkflowHash`, `ActionDeployment.BreakGlassReason`, `ActionDeploymentApproval.Decision`, `ActionDeploymentGate.Status`, `ActionDeploymentGate.CredentialHash`
- [ ] T008 Add `EnvironmentName`/`DeploymentID` fields to the run-job model in `models/actions/run_job.go` (depends on T004)
- [ ] T009 [P] Add fail-closed transactional audit helper (returns error, joins caller's transaction, never records secret values or credentials) in `services/audit/` (R5, FR-032, FR-033)
- [ ] T010 [P] Parse job `environment:` as string or `{name,url}` in `modules/actions/jobparser/` with a unit test
- [ ] T011 Add environment scope (`environment_id`) to secret/variable models and lookups in `models/secret/` and `models/actions/variable.go` (depends on T004)
- [ ] T012 Implement environment resolution (repo first, then org; feature-off ignores the key; unresolved fails with clear message) in `services/actions/environment.go` (FR-006, FR-010, R12; depends on T006)
- [ ] T013 Unit tests for models and resolution in `models/actions/environment_test.go`, `models/actions/deployment_test.go`, `services/actions/environment_test.go`, `services/audit/` (depends on T006, T007, T009, T012)

**Checkpoint**: Foundation ready.

---

## Phase 3: User Story 1 - Environment-scoped secrets (P1) 🎯 MVP

**Goal**: Jobs see only their environment's secrets/variables, only once rules pass; values never shown.

**Independent Test**: Same secret name in two environments plus a repo secret; one job per target sees only its own value; job without environment sees none.

### Tests for User Story 1

- [ ] T014 [P] [US1] Unit test for secret/variable layering and release gating (env > repo/org; none while unreleased; none for fork PRs without secrets; none when feature off) in `models/secret/secret_test.go`
- [ ] T015 [P] [US1] Integration test for secret isolation (US1 scenarios 1–4) in `tests/integration/actions_environment_test.go`

### Implementation for User Story 1

- [ ] T016 [US1] Extend task secret/variable resolution with the environment layer applied last, only for a `released` deployment, non-fork-without-access runs, feature on, in `models/secret/` (`GetSecretsOfTask`) and the task payload code under `services/actions/` (R4, FR-003, FR-005, FR-012)
- [ ] T017 [US1] Create a deployment row for env-targeting jobs at emit time; with no rules mark it `released` immediately; fail jobs with unresolved environments, in `services/actions/job_emitter.go` and `services/actions/deployment.go` (FR-010; R3)
- [ ] T018 [US1] Repo settings UI to create/edit/delete environments (name, URL), with write-only secrets and variables, in `routers/web/repo/setting/environments.go` and `templates/repo/settings/environments*.tmpl`; register routes in `routers/web/web.go` (FR-001, FR-004)
- [ ] T019 [P] [US1] Audit events for environment, secret, variable create/update/delete via the transactional helper in the handlers of T018 (FR-030)
- [ ] T020 [P] [US1] Add locale strings to `options/locale/locale_en-US.json`

**Checkpoint**: US1 independently functional (MVP).

---

## Phase 4: User Story 2 - Required-reviewer approval (P1)

**Goal**: Runs pause for N distinct eligible reviewers; reject ends the run; bulk approve per run.

**Independent Test**: One reviewer: run pauses, approve proceeds, reject stops; requester and non-writers refused.

### Tests for User Story 2

- [ ] T021 [P] [US2] Unit tests for eligibility (team+direct dedupe, write access, requester excluded), count N, single release under concurrent approvals in `services/actions/deployment_test.go`
- [ ] T022 [P] [US2] Integration test for approve/reject/self-approval/non-write reviewer/bulk in `tests/integration/actions_environment_test.go`

### Implementation for User Story 2

- [ ] T023 [US2] Reviewer and required-approvals configuration (users/teams, `ActionEnvironment.RequiredApprovals`, warning when eligible reviewers cannot meet N) in `routers/web/repo/setting/environments.go` and templates (FR-020, FR-022)
- [ ] T024 [US2] Implement approve/reject with eligibility per R7, binding to run/commit/`ActionDeployment.WorkflowHash`, atomic audit, in `services/actions/deployment.go` (FR-021–FR-023, FR-027, FR-032)
- [ ] T025 [US2] Hold jobs `StatusBlocked` until deployment released; reject/cancel/expiry updates jobs; re-evaluate pending deployments on rule change with audit, in `services/actions/job_emitter.go` and `services/actions/deployment.go` (R3, Edge Cases)
- [ ] T026 [US2] Notify reviewers when a deployment awaits approval via the notification service in `services/actions/deployment.go` and `services/notify/` (FR-025)
- [ ] T027 [US2] Pending-deployments approval page showing commit, workflow and changes since last successful deployment, with bulk approve/reject, in `routers/web/repo/actions/` and `templates/repo/actions/` (FR-024, FR-026)
- [ ] T028 [US2] Cron task for 30-day expiry in `services/actions/deployment.go` and `services/cron/tasks_actions.go` (FR-028)
- [ ] T029 [P] [US2] Playwright e2e for approving a pending deployment in `tests/e2e/`
- [ ] T030 [P] [US2] Add locale strings to `options/locale/locale_en-US.json`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Complete audit trail (P1)

**Goal**: Every FR-030 event is auditable with required metadata, atomically, filterable by family.

**Independent Test**: Full lifecycle yields an entry for each step with actor, environment, repository, commit, time.

### Tests for User Story 3

- [ ] T031 [P] [US3] Integration test for the lifecycle audit entries, filter by `environment` family, atomicity (action fails when audit write fails), no secrets or credentials in metadata, in `tests/integration/actions_environment_test.go`

### Implementation for User Story 3

- [ ] T032 [US3] Ensure all FR-030 events (deployment start/approve/reject/complete/expire/cancel, rule change, variable changes) are emitted with metadata keys of data-model.md "Audit actions", in `services/actions/deployment.go`, `services/actions/environment.go`, `routers/web/repo/setting/environments.go`
- [ ] T033 [US3] Record deployment completion by mirroring job result into the deployment in `services/actions/job_emitter.go` or run-completion code under `services/actions/` (FR-030)
- [ ] T034 [US3] Expose the `environment` family in the audit log filter UI/locale in `models/audit/action.go`, `options/locale/locale_en-US.json`, and the admin audit template (FR-031)
- [ ] T035 [US3] Verify no edit/delete path exists for audit entries in the new code (FR-034); add test assertion in `tests/integration/actions_environment_test.go`

**Checkpoint**: P1 stories complete.

---

## Phase 6: User Story 4 - Wait timers and branch policies (P2)

**Goal**: Branch policy checked first; timer must elapse in addition to approvals.

**Independent Test**: Short timer plus branch rule; run from allowed and disallowed branch.

### Tests for User Story 4

- [ ] T036 [P] [US4] Unit tests for branch/tag glob matching and timer plus approvals in either order in `services/actions/environment_test.go`
- [ ] T037 [P] [US4] Integration test for disallowed branch refused without secrets, timer hold, in `tests/integration/actions_environment_test.go`

### Implementation for User Story 4

- [ ] T038 [US4] Evaluate `ActionEnvironment.BranchPolicy` against the run ref before approval is requested; refusal sets `failed` with reason, in `services/actions/environment.go` (FR-013)
- [ ] T039 [US4] Set `ActionDeployment.WaitUntilUnix` from `ActionEnvironment.WaitMinutes` and release only when timer and approvals both satisfied; cron completes timers within 1 minute, in `services/actions/deployment.go` and `services/cron/tasks_actions.go` (FR-014, FR-015, SC-008)
- [ ] T040 [US4] Settings UI for wait timer and branch policy in `routers/web/repo/setting/environments.go` and templates; show refusal reason on the run view in `templates/repo/actions/`

**Checkpoint**: US4 independently testable.

---

## Phase 7: User Story 5 - Safe re-runs (P2)

**Goal**: Re-run skips approval only for identical commit, workflow hash and environment within the window.

**Independent Test**: Approve, fail, re-run unchanged (proceeds); changed content/commit/rules (held).

### Tests for User Story 5

- [ ] T041 [P] [US5] Unit tests for reuse conditions (commit, hash, environment, 24h window, tightened rules) in `services/actions/rerun_test.go`

### Implementation for User Story 5

- [ ] T042 [US5] Implement approval reuse by creating a new deployment with `ActionDeployment.RerunOfDeploymentID`, re-evaluating current rules, in `services/actions/rerun.go` (FR-035, R6)
- [ ] T043 [US5] Audit `environment:deployment:rerun` linked to original approvals in `services/actions/rerun.go` (FR-036)
- [ ] T044 [US5] Integration test for re-run reuse and invalidation in `tests/integration/actions_environment_test.go`

---

## Phase 8: User Story 6 - External approval gate (P2)

**Goal**: Gate notification, per-run credential, decision callback, fail closed.

**Independent Test**: Test receiver gets the notification; valid decision releases; forged/replayed/expired refused; blocked URL fails closed.

### Tests for User Story 6

- [ ] T045 [P] [US6] Unit tests for credential issue/hash/single-use/expiry/invalidation and egress-blocked URL in `services/actions/gate_test.go`
- [ ] T046 [P] [US6] Integration test for notification contents, decision accept/refuse (401/409), timeout, blocked URL, retry in `tests/integration/actions_environment_test.go`

### Implementation for User Story 6

- [ ] T047 [US6] Send gate notification using the webhook egress policy (no exemption), generate 32-byte random token stored only as `ActionDeploymentGate.CredentialHash`, set `ActionDeploymentGate.Status` `failed` on error, in `services/actions/gate.go` (FR-050–FR-053, FR-056, R8; contracts/external-gate.md)
- [ ] T048 [US6] Implement `POST /api/v1/gates/decision` (Bearer token only, 200/401/409) with audit of every outcome, in `routers/api/v1/repo/environment.go` or `routers/api/v1/gate.go`, and register in `routers/api/v1/api.go` (FR-052, FR-054)
- [ ] T049 [US6] Invalidate credentials on cancel/reject/release and reject on gate deadline via cron, in `services/actions/gate.go` and `services/cron/tasks_actions.go` (FR-053, FR-055)
- [ ] T050 [US6] Gate URL/deadline settings and retry action (repo admin) with failure visible to reviewers and admins, in `routers/web/repo/setting/environments.go`, `routers/web/repo/actions/` and templates (`ActionEnvironment.GateURL`, `ActionEnvironment.GateDeadlineSeconds`)
- [ ] T051 [US6] Cancellation of a held run abandons gates and is audited in `services/actions/deployment.go` (Edge Cases)

---

## Phase 9: User Story 7 - Organisation-shared environments (P3)

**Goal**: Repos inherit org environments; repo definition wins; approval checked against the target repo.

**Independent Test**: Org environment targeted from a repo with no local definition.

### Tests for User Story 7

- [ ] T052 [P] [US7] Unit test for repo-over-org precedence in `services/actions/environment_test.go`; integration test for org inheritance and reviewer write-access in `tests/integration/actions_environment_test.go`

### Implementation for User Story 7

- [ ] T053 [US7] Org environment settings UI (environments, secrets, variables, rules) in `routers/web/org/setting/environments.go` and templates under `templates/org/settings/`
- [ ] T054 [US7] Make resolution and secret lookup honour org-scoped environments (OwnerID with RepoID=0) and check reviewer permission against the target repository in `services/actions/environment.go`, `services/actions/deployment.go`, `models/secret/` (R10, FR-002)

---

## Phase 10: User Story 8 - Break-glass (P3)

**Goal**: Site admins force-release with a reason; accountable and visible.

**Independent Test**: Admin break-glass proceeds and is audited; non-admin and missing reason refused.

### Tests for User Story 8

- [ ] T055 [P] [US8] Unit tests for authorization, mandatory reason, bypassed gate list, branch policy not bypassed in `services/actions/deployment_test.go`; integration test in `tests/integration/actions_environment_test.go`

### Implementation for User Story 8

- [ ] T056 [US8] Implement break-glass (site admin only, non-empty reason, bypasses approvals/timer/gate but not branch policy, stores `ActionDeployment.BypassedGates`) with atomic audit in `services/actions/deployment.go` (FR-040–FR-042)
- [ ] T057 [US8] Notify environment reviewers and mark the deployment as bypassed in history/run view in `services/actions/deployment.go`, `templates/repo/actions/` (FR-041)
- [ ] T058 [US8] Admin break-glass action on the pending deployment page in `routers/web/repo/actions/` and templates; add locale strings in `options/locale/locale_en-US.json`

---

## Phase 11: User Story 9 - API access (P3)

**Goal**: REST API per contracts/rest-api.md with UI-identical authorization and no secret leakage.

**Independent Test**: Each endpoint with admin, write, read and unauthenticated identities.

### Tests for User Story 9

- [ ] T059 [P] [US9] Integration test for API permission parity, 403/404/409/422 responses and absence of secret values/credentials in `tests/integration/actions_environment_test.go`

### Implementation for User Story 9

- [ ] T060 [P] [US9] Define API structs for environment, rules, secrets (names only), variables, pending deployments, deployments in `modules/structs/environment.go`
- [ ] T061 [US9] Implement repo environment, secret, variable endpoints in `routers/api/v1/repo/environment.go`; disabled feature returns 404 (FR-060, FR-061)
- [ ] T062 [US9] Implement pending-deployments list/approve-reject/break_glass and gate retry endpoints in `routers/api/v1/repo/environment.go` reusing the services of T024, T056, T047
- [ ] T063 [US9] Implement deployment history endpoint (commit, environment, approvers, break_glass, result) in `routers/api/v1/repo/environment.go`
- [ ] T064 [US9] Implement org environment endpoints in `routers/api/v1/org/environment.go`; register all routes in `routers/api/v1/api.go`
- [ ] T065 [US9] Add swagger annotations and run `make generate-swagger`, updating `templates/swagger/v1_json.tmpl`

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T066 [P] Concise user-facing docs for the feature if a docs location exists in this repo (check `make help`/`docs/`); otherwise skip
- [ ] T067 [P] Add integration test case for feature-off behaviour (`environment:` ignored, no env secrets) and fork PR restriction in `tests/integration/actions_environment_test.go` (FR-012, FR-070)
- [ ] T068 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css`; fix causes rather than disabling linters
- [ ] T069 Run quickstart.md validation: the unit, migration and integration commands listed there

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) → Foundational (Phase 2) → user stories → Polish.
- Phase 2 blocks everything. T004 blocks T005, T008, T011; T006/T007 block T012/T013.

### User Story Dependencies

- **US1 (P1)**: after Foundational. Delivers the deployment emitter and settings UI reused by later stories.
- **US2 (P1)**: after US1 (needs T017 deployment creation and T018 settings page).
- **US3 (P1)**: after US2 for approval events; foundation audit work (T009) is earlier.
- **US4 (P2)**: after US2 (`services/actions/deployment.go` release logic).
- **US5 (P2)**: after US2.
- **US6 (P2)**: after US2; uses T024 release path.
- **US7 (P3)**: after US1/US2.
- **US8 (P3)**: after US2.
- **US9 (P3)**: after US2, US6 and US8 for the endpoints that reuse their services (T062).

### Within Each Story

- Tests are written first and should fail before implementation; models → services → handlers → templates.

### Parallel Opportunities

- Phase 1: T002, T003 in parallel.
- Phase 2: T005, T006, T007, T009, T010 in parallel after T004 where applicable.
- Within stories: all `[P]` test tasks together; locale tasks in parallel with other work.
- After US2, US4, US5, US6, US7, US8 can proceed in parallel by different developers (note shared `services/actions/deployment.go`: coordinate or serialize edits).

## Parallel Example: User Story 2

```text
Task: "Unit tests for eligibility in services/actions/deployment_test.go"        (T021)
Task: "Integration test for approve/reject in tests/integration/actions_environment_test.go" (T022)
Task: "Playwright e2e in tests/e2e/"                                              (T029)
Task: "Add locale strings in options/locale/locale_en-US.json"                    (T030)
```

---

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1 (environment-scoped secrets with the deployment row and emitter hold). Validate independently.
2. Add US2 and US3 to complete the P1 set (gate plus audit): the minimum that satisfies FR-071's rule that no phase exposes a less-restricted version of later rules.

### Incremental Delivery

1. Core gating (US1–US5): ship behind `ENVIRONMENTS_ENABLED` (off by default).
2. Next phase (1.29 per spec): US6 external gates, US7 org environments, US8 break-glass, US9 API.

### Notes

- `[P]` tasks touch different files. `services/actions/deployment.go` is shared by many stories, so serialize edits to it.
- No history rewriting; commit with Conventional Commits and the `Assisted-by` trailer per AGENTS.md.
