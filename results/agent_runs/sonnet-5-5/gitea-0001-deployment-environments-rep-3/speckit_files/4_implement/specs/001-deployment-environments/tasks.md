---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/external-gate.md, quickstart.md

**Tests**: The plan (Testing, Constitution Check) and `AGENTS.md` call for tests, kept to the fewest and fastest that cover the behaviour: unit tests for isolable logic, integration tests for end-to-end flows, one e2e for the UI. Test tasks are listed per story.

**Organization**: Tasks are grouped by user story. Stories 1–4 and 6 ship in 1.28 behind `[actions] ENVIRONMENTS_ENABLED`; stories 7–9 ship in 1.29.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Maps to user stories in spec.md (US1–US9)
- `data-model.md` citations use `Entity.field` and refer to `specs/001-deployment-environments/data-model.md`
- Paths are relative to the repository root. Before coding read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`. Run `make fmt` after `.go` edits and the matching `make lint-*` targets.

---

## Phase 1: Setup

**Purpose**: Instance switch and shared scaffolding

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and note the migration and test conventions to follow (no file output)
- [X] T002 Add `[actions] ENVIRONMENTS_ENABLED` (default false), approval validity hours (default 24) and gate timeout hours (default 168) in `modules/setting/actions.go`, and document them in `custom/conf/app.example.ini`
- [X] T003 [P] Add `Environment yaml.Node` (string or `{name, url}`) to the job model with an accessor returning name and URL, evaluated with the existing expression evaluator, in `modules/actions/jobparser/model.go`, with a unit test in `modules/actions/jobparser/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, status, audit actions and the shared gate service that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `modelmigration/v29/v370.go` creating `action_environment`, `action_environment_reviewer`, `action_environment_ref`, `action_environment_secret`, `action_environment_variable`, `action_deployment`, `action_deployment_decision` and adding `EnvironmentName` (indexed) and `DeploymentID` to `action_run_job`; register it in the migration list and add `modelmigration/v29/v370_test.go` modelled on `v369_test.go`. Schema per data-model.md: `Environment.Name`, `Environment.LowerName` (unique `(OwnerID, RepoID, LowerName)`), `Environment.OwnerID`, `Environment.RepoID`, `Deployment.RunAttemptID` (unique `(JobID, RunAttemptID)`), `DeploymentDecision.UserID` (unique `(DeploymentID, UserID)`), `EnvironmentReviewer.UserID`, `EnvironmentReviewer.TeamID`
- [X] T005 [P] Implement `Environment`, `EnvironmentReviewer`, `EnvironmentRef` models with CRUD and name validation (`Environment.Name`, `Environment.LowerName`, `Environment.URL`, `Environment.MinApprovals`, `Environment.WaitTimerMinutes`, `Environment.ApprovalValidityHours`, `EnvironmentRef.Kind`, `EnvironmentRef.Pattern`) in `models/actions/environment.go`
- [X] T006 [P] Implement `EnvironmentSecret` (encrypted via `secret_module.EncryptSecret`, `EnvironmentSecret.Name`, `EnvironmentSecret.Data`, write-only) in `models/actions/environment_secret.go` and `EnvironmentVariable` (`EnvironmentVariable.Name`, `EnvironmentVariable.Data`) in `models/actions/environment_variable.go`
- [X] T007 [P] Implement `Deployment` and `DeploymentDecision` models (`Deployment.Status`, `Deployment.ReleasedBy`, `Deployment.ReadyAfterUnix`, `Deployment.ApprovedUnix`, `Deployment.WorkflowHash`, `Deployment.EnvironmentName`, `DeploymentDecision.Decision`, `DeploymentDecision.QualifiedAtDecision`) including the guarded transition `UPDATE … WHERE status='awaiting_approval'` requiring rows-affected = 1, in `models/actions/deployment.go`
- [X] T008 Add `StatusAwaitingApproval` (10) with string/icon/terminal handling and the `EnvironmentName`/`DeploymentID` fields on `ActionRunJob` in `models/actions/status.go` and `models/actions/run_job.go`; register new tables in `models/actions` init/`models/migrations` fixtures as needed
- [X] T009 [P] Add `actions:environment:*` audit action definitions listed in data-model.md "Audit actions" in `models/audit/action.go`, with an allow-listed metadata key set (no values, no tokens)
- [X] T010 Add a strict audit helper that returns an error and can be called inside the caller's DB transaction (R-11) in `services/audit/`, with a unit test that a failing write rolls back the surrounding transaction
- [X] T011 Implement the shared gate service in `services/actions/environment_gate.go`: resolve environment by name (FR-004), branch/tag policy match via `modules/glob` (FR-005, R-15), fork detection (FR-006), qualification and quorum recomputation from stored decisions (FR-008, R-6), single guarded release transition (FR-021); web, API and callback entry points must all call it
- [X] T012 [P] Unit tests for quorum, independence (trigger user, rerun actor, commit pusher/author), policy matching and the single-transition race in `services/actions/environment_gate_test.go` and `models/actions/deployment_test.go`; add fixtures under `models/fixtures/`
- [X] T013 Gate the whole feature on `ENVIRONMENTS_ENABLED`: parser result ignored, no gating or secrets, in `services/actions/job_emitter.go` and `services/actions/task.go`; routes and API return 404 when off (route registration done in story phases)

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: A job declaring `environment: X` receives X's secrets and variables (overriding repo ones) and never another environment's.

**Independent Test**: Two environments with different secrets, one job each; each sees only its own values plus repo/org secrets; same-named repo secret is overridden.

### Tests for User Story 1

- [X] T014 [P] [US1] Unit test for secret/variable overlay precedence, no overlay for fork PRs and no overlay before release in `models/secret/secret_test.go` and `models/actions/environment_secret_test.go`

### Implementation for User Story 1

- [X] T015 [US1] Resolve the job's environment at emit time (unknown name fails the job with an explicit message, FR-004) and store `ActionRunJob.EnvironmentName`; unprotected environments create a `released` deployment with `Deployment.ReleasedBy` = `no_rules` in `services/actions/job_emitter.go`
- [X] T016 [US1] Overlay environment secrets after owner/repo merge (environment wins) only when the deployment is `released` and the run is not a fork PR in `models/secret/secret.go` (`GetSecretsOfTask`); overlay environment variables in the task-level variables path in `models/actions/variable.go`/`services/actions/task.go`; ensure the existing log masking covers them
- [X] T017 [US1] Integration test: two environments, per-job isolation, precedence, masking in `tests/integration/actions_environment_secrets_test.go`

**Checkpoint**: US1 delivers secret isolation as a standalone MVP (environments created via fixtures until US6 UI lands)

---

## Phase 4: User Story 6 - Environment configuration (Priority: P2, needed to configure US1–US4)

**Goal**: Repo admins manage environments, secrets, variables, reviewers, timer, ref patterns in Settings → Environments; secrets write-only.

**Independent Test**: Create an environment with all rules, verify persistence and enforcement, and that a write-only user gets 403.

### Tests for User Story 6

- [X] T018 [P] [US6] Unit tests for name validation/uniqueness (`Environment.Name`, `Environment.LowerName`), warning when `Environment.MinApprovals` exceeds eligible reviewers, and rule-change audit before/after in `services/actions/environment_test.go`
- [X] T019 [P] [US6] Integration test: admin CRUD, non-admin refused, secret value never rendered, rename keeps deployment history name, in `tests/integration/actions_environment_settings_test.go`

### Implementation for User Story 6

- [X] T020 [US6] Implement environment service (create/update/delete, secrets, variables, reviewers, refs, validation, audit with before/after, warning on unreachable quorum, re-evaluation of pending deployments under current rules per FR-025) in `services/actions/environment.go`
- [X] T021 [US6] Add settings handlers (admin-only) and routes behind the feature flag in `routers/web/repo/setting/environments.go` and `routers/web/web.go`
- [X] T022 [P] [US6] Add settings templates (list, edit form with secrets/variables/reviewers/refs/timer) in `templates/repo/settings/environments.tmpl` and `templates/repo/settings/environment_edit.tmpl`, plus the Settings nav entry in `templates/repo/settings/navbar.tmpl`
- [X] T023 [P] [US6] Add English strings in `options/locale/locale_en-US.json` (only this locale file)
- [X] T024 [US6] Handle team deletion and reviewer/permission changes: ignore deleted teams, notify repo admins when no eligible reviewer remains, in `services/actions/environment_gate.go` (hook in `services/repository`/`services/org` team-delete paths as needed)
- [ ] T025 [US6] Playwright e2e for creating a `production` environment with a reviewer, timer and one secret in `tests/e2e/environments.test.ts`

**Checkpoint**: Environments are fully configurable through the UI

---

## Phase 5: User Story 2 - Required reviewer approval (Priority: P1)

**Goal**: Jobs on protected environments pause in `awaiting_approval` until N distinct, independent, qualifying approvals; any rejection stops them; batch approval works.

**Independent Test**: N=2: one approval keeps paused, second releases, rejection ends it; initiator and read-only users cannot count/approve.

### Tests for User Story 2

- [X] T026 [P] [US2] Integration test: quorum 2, duplicate approval counts once, team reviewer, initiator excluded, read-only refused, rejection stops run, concurrent approvals start job once, batch approve, in `tests/integration/actions_environment_approval_test.go`

### Implementation for User Story 2

- [X] T027 [US2] In `services/actions/job_emitter.go` move jobs with protection rules to `StatusAwaitingApproval` when `needs` are satisfied, create the `Deployment` (`pending_policy` → `awaiting_approval`) with `Deployment.CommitSHA`, `Deployment.Ref`, `Deployment.WorkflowHash`, `Deployment.TriggerUserID`; release to `waiting` through the guarded transition from T007
- [X] T028 [US2] Implement approve/reject/batch-approve in `services/actions/environment_gate.go` with decisions stored in one transaction with the strict audit write (FR-019); rejection stops the run and releases no secrets; cancelled run/deleted environment closes held gates and audits late decisions as `deployment:ignored`
- [X] T029 [US2] Add reviewer notification on approval needed via `services/notify` and mail, with templates in `templates/mail/` and `services/mailer/`
- [X] T030 [US2] Add web handlers and routes for approve/reject/batch approve and the pending-approvals view (commit, ref, workflow content, diff since last successful deployment per FR-010) in `routers/web/repo/actions/deployments.go`
- [X] T031 [P] [US2] Add approval UI (job `awaiting_approval` badge/icon, approve/reject form on the run view, environment page batch approve, diff view) in `templates/repo/actions/` and `web_src/js/components/RepoActionView.vue`; add strings to `options/locale/locale_en-US.json`

**Checkpoint**: Reviewer approval gates deployments end to end

---

## Phase 6: User Story 3 - Only trusted code targets protected environments (Priority: P1)

**Goal**: Disallowed refs and fork runs never receive environment secrets; unknown environments fail clearly.

**Independent Test**: Branch outside policy targeting `production` is refused with audit; fork PR gets no environment secrets and needs both approvals.

### Tests for User Story 3

- [X] T032 [P] [US3] Integration test: refused branch (job failed, not held, audited), `v*` tag allowed, fork PR without secrets and requiring both approvals, unknown environment fails, in `tests/integration/actions_environment_policy_test.go`

### Implementation for User Story 3

- [X] T033 [US3] Evaluate branch/tag policy (same-repo PR resolves to head ref) before any approval is solicited; failing jobs get `failure` status with an explanatory message and `deployment:refuse` audit in `services/actions/environment_gate.go` and `services/actions/job_emitter.go`
- [X] T034 [US3] Enforce fork rule: no environment secrets for fork PR runs; fork-run `NeedApproval` and environment approval both required (FR-006) in `models/secret/secret.go` and `services/actions/environment_gate.go`
- [X] T035 [US3] Show ref and workflow content being deployed to reviewers when no ref policy exists in `templates/repo/actions/` approval view

**Checkpoint**: Protected environments cannot be targeted from untrusted refs

---

## Phase 7: User Story 4 - Wait timers and safe re-runs (Priority: P2)

**Goal**: Timers delay release; re-runs carry approval only for identical commit, workflow and environment within the validity window.

**Independent Test**: Approved failed run re-run unchanged skips approval; changed commit/workflow or expired window requires approval.

### Tests for User Story 4

- [X] T036 [P] [US4] Unit tests for carry-over rules (commit, `Deployment.WorkflowHash`, environment ID, `Environment.ApprovalValidityHours`, `Deployment.ApprovedUnix`) and timer readiness (`Deployment.ReadyAfterUnix`) in `services/actions/environment_gate_test.go`; short integration test in `tests/integration/actions_environment_rerun_test.go`

### Implementation for User Story 4

- [X] T037 [US4] Set `Deployment.ReadyAfterUnix` from `Environment.WaitTimerMinutes` and add a cron task that releases deployments whose timer elapsed and other gates passed (audited as actor "system: timer") in `services/actions/environment_gate.go` and `services/cron/tasks_actions.go`
- [X] T038 [US4] Implement re-run carry-over with `Deployment.ReleasedBy` = `rerun_carryover`, recording `Deployment.RerunUserID` and referencing original approvals in audit; otherwise create a fresh deployment in `awaiting_approval`, in `services/actions/rerun.go`

**Checkpoint**: Soak windows and safe retries work

---

## Phase 8: User Story 5 - Complete audit trail (Priority: P2)

**Goal**: Every environment event is in the audit log with actor, environment, repo, commit SHA, run; filterable; no secrets; fail-closed.

**Independent Test**: Full deployment yields one entry per event with no secret values.

### Tests for User Story 5

- [X] T039 [P] [US5] Integration test: one entry per event for a full approved deployment, filter by `actions:environment`, system actor for timer, no secret/token strings in any entry, audit failure blocks approval, in `tests/integration/actions_environment_audit_test.go`

### Implementation for User Story 5

- [X] T040 [US5] Emit remaining events (`deployment:start`, `deployment:complete` with `Deployment.Result`, `deployment:cancel`, `secret:*`, `variable:*`) with commit SHA/run metadata, and system actors for automation, in `services/actions/environment.go`, `services/actions/environment_gate.go`, `services/actions/task.go`
- [X] T041 [US5] Ensure audit log UI/filter lists the `actions:environment` family and renders new events in `services/audit/` and `templates/shared/audit/` (verify the existing listing; edit only if needed) plus strings in `options/locale/locale_en-US.json`

**Checkpoint**: 1.28 scope (US1–US6) complete

---

## Phase 9: User Story 7 - Secured external approval gate (Priority: P3, 1.29)

**Goal**: Outbound gate request and token-authenticated, single-use, per-deployment callback.

**Independent Test**: Valid callback releases; forged, replayed, wrong-run and session-cookie callbacks do not.

### Tests for User Story 7

- [X] T042 [P] [US7] Unit tests for token generation/hash verification, single use, binding to deployment and environment, and blocked host refusal in `services/actions/environment_external_gate_test.go`
- [X] T043 [P] [US7] Integration test for the callback contract (200/401/404/409, session cookie ignored, GET unsupported) in `tests/integration/actions_environment_gate_test.go`

### Implementation for User Story 7

- [X] T044 [US7] Add gate fields handling (`Environment.GateURL`, `Environment.GateTimeoutHours`, `Deployment.GateTokenHash`, `Deployment.GateState`, `Deployment.GateRequestedUnix`) to the environment service, settings form and templates in `services/actions/environment.go`, `templates/repo/settings/environment_edit.tmpl`
- [X] T045 [US7] Send the outbound request per contracts/external-gate.md through the webhook HTTP client honouring `[webhook] ALLOWED_HOST_LIST`/`SKIP_TLS_VERIFY`; on failure keep the run held, record the error and audit; add an admin retry action in `services/actions/environment_external_gate.go` and `routers/web/repo/actions/deployments.go`
- [X] T046 [US7] Implement the callback endpoint `POST /api/v1/repos/{owner}/{repo}/actions/gates/{deployment_uuid}/decision` with bearer-token-only auth (ignore sessions, CSRF-exempt), hashed single-use token, audit of invalid/late callbacks, in `routers/api/v1/repo/environment_gate.go` and `routers/api/v1/api.go`
- [X] T047 [US7] Extend the cron task to cancel unanswered gates after `Environment.GateTimeoutHours` (default from `[actions]`) with audit, in `services/cron/tasks_actions.go`

**Checkpoint**: External gates are secure and functional

---

## Phase 10: User Story 8 - Break-glass (Priority: P3, 1.29)

**Goal**: Instance admins can force-release a held deployment with a reason, visibly and accountably.

**Independent Test**: Admin with reason releases and history shows break-glass with zero approvals; repo admin or missing reason refused.

### Tests for User Story 8

- [X] T048 [P] [US8] Integration test: non-admin (incl. repo admin) refused, empty reason refused, bypassed gates audited, history shows break-glass and zero approvals, branch policy still enforced, in `tests/integration/actions_environment_breakglass_test.go`

### Implementation for User Story 8

- [X] T049 [US8] Implement break-glass in `services/actions/environment_breakglass.go`: `IsAdmin` only, required reason, `Deployment.ReleasedBy` = `breakglass` with `Deployment.BreakGlassUserID`, `Deployment.BreakGlassReason`, `Deployment.BypassedGates`; no approval row; policy and environment existence checked first; strict audit in the same transaction; notify reviewers and repo admins
- [X] T050 [US8] Add the web action and UI (reason required) in `routers/web/admin/` or the deployment view handlers (`routers/web/repo/actions/deployments.go`), templates in `templates/repo/actions/`, strings in `options/locale/locale_en-US.json`

**Checkpoint**: Break-glass available and distinct from approvals

---

## Phase 11: User Story 9 - API and organisation-shared environments (Priority: P3, 1.29)

**Goal**: REST API with UI-identical permissions and org-level environments that repos cannot weaken.

**Independent Test**: API as each persona matches UI permissions; org environment inherited; weaker repo override rejected.

### Tests for User Story 9

- [X] T051 [P] [US9] Integration test for API per contracts/rest-api.md (read-only sees rules not secrets, non-writer approve 403, 409/422 cases, history fields) in `tests/integration/api_repo_environment_test.go`
- [X] T052 [P] [US9] Unit test for org/repo strictness comparison (min approvals ≥, timer ≥, policy subset, gate present) in `services/actions/environment_test.go`

### Implementation for User Story 9

- [X] T053 [P] [US9] Define API structs in `modules/structs/environment.go` and convert helpers in `services/convert/environment.go`
- [X] T054 [US9] Implement repo API endpoints from contracts/rest-api.md with swagger annotations in `routers/api/v1/repo/environment.go` and `routers/api/v1/repo/deployment.go`, registered in `routers/api/v1/api.go` only when the flag is on; all calls route through the shared gate service
- [ ] T055 [US9] Implement org-shared environments (`OwnerID` set, `RepoID` 0): resolution order, strictness check at save time, org API in `routers/api/v1/org/environment.go`, org settings UI in `routers/web/org/setting/environments.go` and `templates/org/settings/environments.tmpl`, in `services/actions/environment.go`
- [X] T056 [US9] Run `make generate-swagger` and commit the updated `templates/swagger/v1_json.tmpl`

**Checkpoint**: All user stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T057 [P] Write a concise user-facing guide (environments, reviewers, timers, policies, gates, break-glass, settings) under `docs/` in the project's docs location, no implementation details
- [X] T058 Verify SC-009 with the flag off: `environment:` ignored, pages/API 404, existing Actions integration tests unchanged (`make test-sqlite` for `TestIntegrationActions*`)
- [X] T059 [P] Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` (if TS/Vue changed) and fix findings at their cause
- [ ] T060 Run the quickstart.md manual scenarios and migration tests on SQLite plus one other engine where available

---

## Dependencies & Execution Order

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** needs Phase 2 only (MVP). **US6 (4)** needs Phase 2 and can run parallel to US1 by a different developer (US1 test data via fixtures until then).
- **US2 (5)** needs Phase 2, T015 (emitter resolution) and benefits from US6 for UI configuration. **US3 (6)** extends the gate service from US2 (T033 shares `job_emitter.go`/`environment_gate.go`, so sequence after T027). **US4 (7)** needs US2 deployments. **US5 (8)** needs events from US2/US4/US6 to exist.
- **US7, US8, US9 (1.29)** each need US2; US9 org environments need US6; they are otherwise independent of one another.
- **Polish (12)** last.

## Parallel Opportunities

- Phase 2: T005, T006, T007, T009 in parallel (separate files); T012 in parallel with T011 once models exist.
- US1: T014 alongside T015.
- US6: T018, T019, T022, T023 in parallel; US6 whole phase parallel to US1.
- US2: T026 and T031 in parallel with service work.
- 1.29: US7, US8 and US9 phases can be staffed in parallel after US2; within each, test tasks [P].

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) with fixtures; then US6 + US2 + US3 for a usable, safe protected-environment flow (all P1/needed-config).
- **Incremental 1.28**: add US4, then US5, behind `ENVIRONMENTS_ENABLED`; validate each checkpoint using the matching quickstart scenario.
- **1.29**: US7 → US8 → US9 (US9 org environments last).
