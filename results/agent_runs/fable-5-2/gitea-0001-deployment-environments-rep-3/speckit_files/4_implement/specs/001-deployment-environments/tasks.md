---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md ("Testing approach") and quickstart.md ("Automated checks") name the tests this feature must ship with. TDD was not requested, so each story's test tasks come after its implementation tasks and extend three shared test files instead of adding one file per case (repository rule: fewest, fastest tests).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing Gitea monolith, paths relative to the repository root: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/`, `tests/`. No new top-level package (plan.md, Structure Decision).

Abbreviations used in task descriptions:

- **DM** = [data-model.md](data-model.md); `Entity.field` names the row of that entity's table in DM, which is the canonical definition of the field's type and constraints.
- **AUDIT** = [contracts/audit-events.md](contracts/audit-events.md), **REST** = [contracts/rest-api.md](contracts/rest-api.md), **GATE** = [contracts/external-gate.md](contracts/external-gate.md), **WEB** = [contracts/workflow-and-web.md](contracts/workflow-and-web.md).
- **D1…D24** = decisions in [research.md](research.md) §3.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

- **Tests are included but not test-first**, for the reason given under **Tests** above.
- **Audit entries are written by the story that introduces the state change**, not collected in User Story 3, because FR-048 forbids a state change without its entry. User Story 3 adds what is left: refused-attempt entries for reviews, the retention marker, and the end-to-end audit coverage test.
- **All tables are created in Phase 2 by one migration** (plan.md: "one migration"), including those only used by 1.29 stories, so later stories add no schema change.
- **Phases follow spec.md priority order** (US1 … US9). plan.md's delivery order ships the 1.28 part of US9 before US6–US8; the tasks of US9 are split and marked so that this order can be followed (see Dependencies).
- **The workflow-token refusal of US2 scenario 10** is enforced in the service layer in US1/US2 and exercised through the API in US9, because the only route a workflow token can reach is the API.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch and required reading

- [X] T001 Read the guides for every area this feature touches before writing code: `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`, and the rules in `AGENTS.md`
- [X] T002 Add `[actions] ENVIRONMENTS_ENABLED` (default false) to `modules/setting/actions.go`, forced off with an error logged at start-up unless `[audit] RECORD_OUTPUT = database` (D12, D19, WEB "Configuration"), and document it in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, strict audit recording and the parser field that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Add `Job.RawEnvironment` (string or `{name, url}`, only the name is used, D24), remove it from the stored job payload, and add `EvaluateEnvironment` in `modules/actions/jobparser/model.go`, with cases added to `modules/actions/jobparser/model_test.go`
- [X] T004 [P] Create the `Environment`, `EnvironmentReviewer` and `EnvironmentRefPattern` models in `models/actions/environment.go` and register them, with columns, indexes and uniqueness exactly as DM defines for Environment.owner_id, Environment.repo_id, Environment.name, Environment.lower_name, Environment.url, Environment.required_approvals, Environment.wait_timer_minutes, Environment.has_ref_policy, Environment.gate_url, Environment.gate_signing_secret, Environment.gate_timeout_minutes, Environment.gate_last_delivery_ok, Environment.rules_version, Environment reviewer.environment_id, Environment reviewer.reviewer_type, Environment reviewer.reviewer_id, Environment ref pattern.environment_id, Environment ref pattern.kind and Environment ref pattern.pattern; include a `HasProtectionRules` method per DM Environment "Validation"
- [X] T005 [P] Create the `EnvironmentVariable` model with insert, update, delete and list-by-environment functions in `models/actions/environment_variable.go`, per DM Environment variable.environment_id, Environment variable.name and Environment variable.data
- [X] T006 [P] Create the `EnvironmentSecret` model with insert, update, delete and list functions in `models/secret/environment_secret.go`, per DM Environment secret.environment_id, Environment secret.name, Environment secret.data and Environment secret.updated_unix; list functions must not select the value (DM Environment secret, closing note)
- [X] T007 [P] Create the `Deployment` model, its state and release-kind enums, and conditional state-transition functions (first valid outcome wins) in `models/actions/deployment.go`, per DM Deployment.repo_id, Deployment.environment_id, Deployment.environment_name, Deployment.is_inherited, Deployment.run_id, Deployment.run_attempt_id, Deployment.job_id, Deployment.attempt_job_id, Deployment.commit_sha, Deployment.trigger_user_id, Deployment.run_trigger_user_id, Deployment.state, Deployment.release_kind, Deployment.rules_version, Deployment.reused_from_id, Deployment.timer_elapsed_audited, Deployment.break_glass_bypassed, Deployment.failure_reason, Deployment.held_unix and DM "States"
- [X] T008 [P] Create the `DeploymentReview` model in `models/actions/deployment_review.go`, per DM Review decision.deployment_id, Review decision.reviewer_id, Review decision.decision and Review decision.commit_sha
- [X] T009 [P] Create the `DeploymentGateRequest` model in `models/actions/deployment_gate.go`, per DM Gate request.id, Gate request.deployment_id, Gate request.token_hash, Gate request.delivery_status, Gate request.next_attempt_unix, Gate request.decision, Gate request.decided_unix and Gate request.expires_unix
- [X] T010 [P] Add the `RawEnvironment` column to `ActionRunJob` in `models/actions/run_job.go`, per DM "Changed existing tables" (`action_run_job.raw_environment`)
- [X] T011 Add migration 370 creating the seven tables of T004–T009 and the column of T010 in `modelmigration/v29/v370.go`, register it in `modelmigration/migrations.go`, and add `Test_AddActionEnvironments` in `modelmigration/v29/v370_test.go` (depends on T004–T010)
- [X] T012 [P] Define every action of AUDIT "Actions", including `system:audit:prune`, with message templates that name the environment, the deployment and the short commit, in `models/audit/action.go`
- [X] T013 [P] Add `RecordStrict`, which returns an error when the entry cannot be written or recording is not `database` (D12), in `services/audit/event.go`, with a unit test in `services/audit/event_test.go`
- [X] T014 Add the environment audit helper in `services/actions/environment.go`: one function that writes a strict entry with the common scope, actor and metadata of AUDIT "Common content" (system-driven entries as the `gitea-actions` user), for use inside `db.WithTx` by every later task (depends on T012, T013)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Isolate secrets per environment (Priority: P1) 🎯 MVP

**Goal**: Repository admins define environments with their own secrets and variables; a job receives an environment's values only when it targets that environment and its deployment is `proceeding`

**Independent Test**: Define two environments with a differently valued secret of the same name, run one job against each, and confirm each job sees only its own value and that a job targeting neither sees neither (quickstart.md scenario 1)

### Implementation for User Story 1

- [X] T015 [US1] Add repository name resolution (by DM Environment.lower_name within the repository) and list/get queries in `models/actions/environment.go`
- [X] T016 [US1] Implement create, update (URL) and delete of a repository environment in `services/actions/environment.go`: validate DM Environment.name and DM Environment.url per DM Environment "Validation", require repository admin and refuse the `gitea-actions` user (plan.md "Authorisation summary"), delete children and fail held deployments per DM Environment (closing paragraph), each change in one transaction with its `actions:environment:create|update|delete` entry (AUDIT)
- [X] T017 [US1] Implement add, update and remove of environment secrets and variables in `services/actions/environment.go`, reusing the validation in `services/secrets/validation.go` for DM Environment secret.name and the existing variable rules for DM Environment variable.name, with `actions:environment:secret:*` and `actions:environment:variable:*` entries that carry the name and never the value (AUDIT)
- [X] T018 [US1] Implement the gate in `services/actions/environment_gate.go` returning release, hold or fail (plan.md "How a job reaches a runner", step 2): skip fork pull-request runs using the same condition as `GetSecretsOfTask` (D23); evaluate the name; fail the job through `upsertJobErrorSummary` with "Environment `<name>` is not defined" when unresolved; find or create the deployment per DM "States" (`proceeding` with release kind "no rules" when `HasProtectionRules` is false, otherwise `awaiting_approval` and hold); write `actions:environment:deployment:start` in the same transaction
- [X] T019 [US1] Call the gate from the resolver in `services/actions/job_emitter.go` after `needs` and `if` and before concurrency and `max-parallel`, as the only place an environment job may become `Waiting` (D1, D2)
- [X] T020 [US1] Store `RawEnvironment` and keep environment jobs `Blocked` at planning time when the feature is on in `services/actions/run.go` (`insertRunJob`), `services/actions/approve.go` and `services/actions/rerun.go` (copying `RawEnvironment` to the new job row), then ask the emitter to look at the run (D1)
- [X] T021 [P] [US1] Add environment secrets to `GetSecretsOfTask` in `models/secret/secret.go` only when the task's job has a deployment in DM Deployment.state `proceeding`, loaded by DM Deployment.environment_id and taking precedence over repository and organisation secrets (D3, FR-014, FR-015)
- [X] T022 [US1] Add a variables-of-released-deployment query in `models/actions/variable.go` and use it in `buildRunnerTask` in `services/actions/task.go` with the precedence of WEB "Workflow syntax"; leave server-side expression evaluation on the run's ordinary variables (D21)
- [X] T023 [US1] Mark the deployment succeeded, failed or cancelled from the job's result in `services/actions/notifier.go`, with `actions:environment:deployment:complete` (AUDIT)
- [X] T024 [P] [US1] Delete a repository's environments, their children, deployments, reviews and gate requests in `services/repository/delete.go` (DM "Lifecycle of related data")
- [X] T025 [P] [US1] Add the environment, secret and variable forms in `services/forms/actions_environment.go`
- [X] T026 [US1] Add the repository settings handlers (list, create, edit URL, delete, secrets, variables) in `routers/web/shared/actions/environments.go` and register them under `/{owner}/{repo}/settings/actions/environments` behind the feature switch and repository admin check in `routers/web/web.go` (WEB "Web pages")
- [X] T027 [US1] Create `templates/shared/actions/environment_list.tmpl` and `templates/shared/actions/environment_edit.tmpl` (secrets show name and last change only; warning on environments that hold secrets and have no protection rules, FR-007), wire them in `templates/repo/settings/actions.tmpl`, add the entry to `templates/repo/settings/navbar.tmpl`, and add the strings to `options/locale/locale_en-US.json`

### Tests for User Story 1

- [X] T028 [P] [US1] Unit tests: case-insensitive name resolution in `models/actions/environment_test.go`, and environment secrets absent from `GetSecretsOfTask` unless the deployment is `proceeding` in `models/secret/secret_test.go`
- [X] T029 [US1] Create `tests/integration/actions_environment_test.go` with `TestActionsEnvironment` (mock runner) and subtests for: secret isolation and precedence between two environments; undefined name fails the job and creates nothing; a fork pull-request job gets no environment values and no deployment; a writer cannot manage environments; an environment job is never handed to a runner from run creation, fork-PR approval or re-run without passing the gate; and the feature switch off (pages 404, workflow runs as before, no environment secret delivered)

**Checkpoint**: User Story 1 is fully functional and testable independently

---

## Phase 4: User Story 2 - Require independent approval before deploying (Priority: P1)

**Goal**: A job targeting an environment with required reviewers is held until N distinct eligible reviewers approve; a rejection fails it; nobody else can release it

**Independent Test**: Configure one required reviewer, trigger a deployment as another user, and verify the job stays held until the reviewer approves, fails on rejection, and cannot be released by anyone else (quickstart.md scenario 2)

### Implementation for User Story 2

- [X] T030 [US2] Implement saving the reviewer rule in `services/actions/environment.go`: reviewers per DM Environment reviewer.reviewer_type and DM Environment reviewer.reviewer_id (teams restricted per DM Environment reviewer, closing note), DM Environment.required_approvals validated per DM Environment "Validation", increment DM Environment.rules_version, and write one `actions:environment:rule:update` entry (AUDIT)
- [X] T031 [US2] Implement eligibility in `services/actions/environment_review.go` per DM Review decision "Eligibility" (D6, D7), returning the reason codes of REST "Review errors", plus a distinct-eligible-approver count for a deployment
- [X] T032 [US2] Implement approve and reject in `services/actions/environment_review.go`: one decision per reviewer per DM Review decision.deployment_id, record DM Review decision.commit_sha, a rejection moves the deployment to `rejected` and fails its job, each in one transaction with `actions:environment:deployment:approve|reject` (AUDIT), then ask the emitter to look at the run
- [X] T033 [US2] Implement the batch decision in `services/actions/environment_review.go`: each selected deployment authorised, decided and audited on its own, returning a per-deployment result or reason (FR-025)
- [X] T034 [US2] Evaluate held deployments in `services/actions/environment_gate.go`: re-read the environment inside the releasing transaction and release only when the conditions of DM "States" (`awaiting_approval → proceeding`) hold for the reviewer rule (D8), set DM Deployment.release_kind and DM Deployment.rules_version, write `actions:environment:deployment:release` with the approvers (AUDIT); a deployment already `proceeding` releases again without re-evaluation
- [X] T035 [P] [US2] Exclude jobs whose deployment is `awaiting_approval` from abandoned-job cancellation in `services/actions/clear_tasks.go` (D11)
- [X] T036 [P] [US2] Add the last-successful-deployment query (for `previous_successful_sha`) and pending/history list queries using the DM Deployment.environment_id + DM Deployment.state index in `models/actions/deployment.go`
- [X] T037 [US2] Add the `DeploymentAwaitingReview` event to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, and fire it from the gate in `services/actions/environment_gate.go` when a deployment is first held, to currently eligible reviewers only (WEB "Notifications", D22)
- [X] T038 [P] [US2] Send the awaiting-review mail in `services/mailer/notify.go` with a new `services/mailer/mail_deployment.go` and template `templates/mail/repo/actions/deployment_review.tmpl`
- [X] T039 [P] [US2] Add the awaiting-review in-app notification in `services/uinotification/notify.go`
- [X] T040 [US2] Add reviewer and required-approvals fields to the form in `services/forms/actions_environment.go`, the handler in `routers/web/shared/actions/environments.go` and the section in `templates/shared/actions/environment_edit.tmpl` (flag an environment whose required count now exceeds its eligible reviewers, spec.md Edge Cases)
- [X] T041 [US2] Add the environment overview, deployment review and batch-decision handlers in `routers/web/repo/actions/deployment.go` and register them in `routers/web/web.go` at the paths of WEB "Web pages" (POST with CSRF; deployment ID always looked up with repository and run)
- [X] T042 [US2] Create `templates/repo/actions/environment.tmpl` (pending deployments with checkboxes, Approve / Reject, per-deployment batch result, history) and `templates/repo/actions/deployment.tmpl` (commit, ref, trigger user, workflow, compare link or "no previous deployment", rule status, reviews, Approve / Reject with comment, all user text rendered as plain text), with strings in `options/locale/locale_en-US.json`
- [X] T043 [US2] Expose the deployment state and review link of each job in `routers/web/repo/actions/view.go` and show "Awaiting approval" with the link in `web_src/js/components/ActionRunView.ts` and `web_src/js/components/ActionRunJobView.vue`

### Tests for User Story 2

- [X] T044 [P] [US2] Unit tests for eligibility, distinct counting (one person in two teams, approving twice) and first-wins state transitions in `services/actions/environment_review_test.go` and `models/actions/deployment_test.go`
- [X] T045 [US2] Add a required-reviewers subtest to `tests/integration/actions_environment_test.go`: held until approved, rejection fails without secrets, self-review and non-reviewer refused, two environments in one run are independent, batch decision leaves ineligible deployments held with the reason, reviewer removed mid-approval no longer counts

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Answer "who approved this and what did it deploy" from the audit log (Priority: P1)

**Goal**: Every environment event, including refused attempts and removal by retention, is in the audit log under the `actions:environment` family and one deployment's story can be read from the log alone

**Independent Test**: Perform one of each environment action and confirm each produces exactly one audit entry with actor, environment, repository, commit and time, findable with the environment filter (quickstart.md scenario 3)

### Implementation for User Story 3

- [X] T046 [US3] Record refused approve and reject attempts as `actions:environment:deployment:review:refuse` with decision and reason, written outside the refused transaction, in `services/actions/environment_review.go` (FR-044, D12)
- [X] T047 [P] [US3] Record a `system:audit:prune` entry with the cut-off and number removed whenever audit retention removes entries, in `services/cron/tasks_extended.go` (D14, FR-047)
- [X] T048 [US3] Review every entry written by T016, T017, T018, T023, T030, T032 and T034 against AUDIT "Common content" and fix gaps in `services/actions/environment.go`: deployment entries share `deployment_id`, and no entry contains a secret value, variable value or gate secret

### Tests for User Story 3

- [X] T049 [US3] Add an audit-trail subtest to `tests/integration/actions_environment_test.go`: filtering by `actions:environment` returns start, approve, release and complete for one deployment sharing `deployment_id`; refused attempts are present with their reason; secret entries carry the name only; entries and deployment history remain after the environment is deleted; and a state change is rolled back when its audit entry cannot be written (FR-048)

**Checkpoint**: The 1.28 core (US1–US3) is complete and auditable

---

## Phase 6: User Story 4 - Restrict branches and add a soak window (Priority: P2)

**Goal**: An environment can restrict the branches and tags that may deploy and delay every deployment by a wait timer; held deployments expire or are cancelled cleanly

**Independent Test**: Configure a branch pattern and a timer with no reviewers, trigger deployments from an allowed and a disallowed branch, and verify the refusal and the delay (quickstart.md scenario 4)

### Implementation for User Story 4

- [X] T050 [US4] Implement saving the branch/tag policy and the wait timer in `services/actions/environment.go`: patterns per DM Environment ref pattern.kind and DM Environment ref pattern.pattern, DM Environment.has_ref_policy, DM Environment.wait_timer_minutes, incrementing DM Environment.rules_version, one `actions:environment:rule:update` entry per changed rule (AUDIT)
- [X] T051 [P] [US4] Add ref matching in `models/actions/environment.go` using the glob library and separator of `models/git/protected_branch.go`; only branch and tag refs of non-pull-request events can match (D10)
- [X] T052 [US4] Extend the gate in `services/actions/environment_gate.go`: evaluate the branch policy first on every deployment and fail it at once with `actions:environment:deployment:branch:refuse` and no notification (FR-028); require DM Deployment.held_unix plus the current timer to have passed before release, writing `actions:environment:deployment:timer:elapse` once guarded by DM Deployment.timer_elapsed_audited (FR-027)
- [X] T053 [US4] Create `services/actions/environment_sweep.go`: re-emit runs whose deployments have an elapsed timer, expire deployments held longer than the 30-day holding period with `actions:environment:deployment:expire` and fail their jobs (FR-029), and complete deployments whose job finished without the notifier firing (D11)
- [X] T054 [US4] Register the every-minute cron task `check_environment_deployments` calling the sweep in `services/cron/tasks_actions.go`, with its name string in `options/locale/locale_en-US.json`
- [X] T055 [US4] Cancel the deployment when its job or run is cancelled or superseded while held, with `actions:environment:deployment:cancel`, in `services/actions/notifier.go` (spec.md Edge Cases)
- [X] T056 [US4] Add branch patterns, tag patterns and wait timer to the form in `services/forms/actions_environment.go`, the handler in `routers/web/shared/actions/environments.go` and `templates/shared/actions/environment_edit.tmpl`, and show timer status on `templates/repo/actions/deployment.tmpl`

### Tests for User Story 4

- [X] T057 [P] [US4] Unit test for ref-pattern matching (exact, glob, tag, pull-request ref never matches) in `models/actions/environment_test.go`
- [X] T058 [US4] Add a branch-policy-and-timer subtest to `tests/integration/actions_environment_test.go`: disallowed branch fails at once without notifying reviewers; allowed branch is held until the timer has passed even when approved first (advance time with the test clock, no `sleep`); cancelling a held run ends the deployment as cancelled; a deployment past the holding period expires

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Re-run a failed deployment without waking the approver (Priority: P2)

**Goal**: Re-running a failed, approved deployment job reuses the approval under strict conditions; every other re-run is evaluated from the start

**Independent Test**: Approve a deployment whose job fails, re-run it and observe it proceeds; then change the rules, or pass the reuse period, or re-run a successful deployment, and observe approval is requested again (quickstart.md scenario 5)

### Implementation for User Story 5

- [X] T059 [P] [US5] Add the previous-attempt lookup (same run, DM Deployment.attempt_job_id, DM Deployment.environment_id and DM Deployment.commit_sha) in `models/actions/deployment.go`
- [X] T060 [US5] Implement approval reuse in `services/actions/environment_gate.go` exactly per D9: after the branch policy, create the deployment as `proceeding` with release kind "approval reused" and DM Deployment.reused_from_id pointing at the deployment that holds the original approvals, write `actions:environment:deployment:approval:reuse` with `reused_from` and `approvers` (AUDIT); in every other case hold and evaluate from the start (FR-030 to FR-032)
- [X] T061 [US5] Show "approval reused from deployment …" with the original approvers on `templates/repo/actions/deployment.tmpl` and in the history on `templates/repo/actions/environment.tmpl`

### Tests for User Story 5

- [X] T062 [P] [US5] Unit test for each reuse condition (failed versus succeeded, rules version changed, approver no longer eligible, older than 24 hours, rejected, chain of re-runs measured from the real approval) in `services/actions/environment_gate_test.go`
- [X] T063 [US5] Add a re-run subtest to `tests/integration/actions_environment_test.go`: failed job re-run proceeds with a reuse audit entry; re-run after a rule change is held; re-run of a successful deployment is held; branch policy is evaluated again

**Checkpoint**: All 1.28 web behaviour (US1–US5) is complete; the 1.28 part of US9 (T085–T090, T094) can follow here

---

## Phase 8: User Story 6 - Let the change-management system decide (Priority: P3)

**Goal**: An environment can declare one external gate; Gitea sends a signed request and holds the deployment until an authenticated, single-use decision arrives or the waiting period ends

**Independent Test**: Configure a gate pointing at a test receiver, trigger a deployment, confirm the request content, report a decision with and without the issued credential, and confirm only the authenticated decision takes effect (quickstart.md scenario 6)

### Implementation for User Story 6

- [X] T064 [US6] Implement saving the external gate in `services/actions/environment.go`: DM Environment.gate_url validated with `egress.NewWebhookPolicy()` per DM Environment "Validation", DM Environment.gate_timeout_minutes, generate DM Environment.gate_signing_secret and return it only from the call that sets or replaces the gate, increment DM Environment.rules_version, write `actions:environment:rule:update` without the secret (AUDIT, D15)
- [X] T065 [P] [US6] Add credential functions in `models/actions/deployment_gate.go`: create a request storing only DM Gate request.token_hash, look up by hash, consume with a conditional update that enforces DM Gate request (closing note on when the credential is accepted), and list requests due for retry by DM Gate request.next_attempt_unix
- [X] T066 [US6] Create `services/actions/environment_external.go`: build and sign the request of GATE "Request sent by Gitea", deliver it with a client built from `egress.NewWebhookPolicy()` that follows no redirects and discards the response body, record DM Gate request.delivery_status and DM Environment.gate_last_delivery_ok, and write `actions:environment:deployment:gate:request` on first send (D15)
- [X] T067 [US6] Implement decision handling in `services/actions/environment_external.go` per GATE "Decision reported to Gitea": constant-time credential check, first valid decision final, `approved` asks the emitter to look at the run and `rejected` moves the deployment to `rejected`, with `actions:environment:deployment:gate:result`; refused attempts write `actions:environment:deployment:gate:refuse` with origin address, at most once per deployment, origin and minute (D16)
- [X] T068 [US6] Extend the gate in `services/actions/environment_gate.go`: when a deployment is first held and its branch policy is satisfied, create and queue the gate request; require DM Gate request.decision approved for release (DM "States"); include the gate in the reuse conditions of T060 (D9)
- [X] T069 [US6] Extend `services/actions/environment_sweep.go`: retry undelivered requests with increasing delay, and fail deployments whose DM Gate request.expires_unix has passed with `actions:environment:deployment:gate:result` decision `timed_out` (FR-039)
- [X] T070 [US6] Add the decision request struct to `modules/structs/actions_environment.go`, the handler in `routers/api/v1/repo/actions_deployment.go`, and the route `POST /repos/{owner}/{repo}/actions/runs/{run}/deployment_protection_rule` in `routers/api/v1/api.go` behind the feature switch, authorised only by `X-Gitea-Gate-Token` with cookies, access tokens and workflow tokens ignored and no `GET` form (GATE, FR-038)
- [X] T071 [US6] Add the external gate section (address, waiting period, signing secret shown once, last delivery "delivered"/"failed" only) to `services/forms/actions_environment.go`, `routers/web/shared/actions/environments.go` and `templates/shared/actions/environment_edit.tmpl`, and gate status to `templates/repo/actions/deployment.tmpl`

### Tests for User Story 6

- [X] T072 [P] [US6] Unit tests for credential single use, expiry and wrong-deployment refusal in `models/actions/deployment_gate_test.go`, and for the request signature and body containing no secret values in `services/actions/environment_external_test.go`
- [X] T073 [US6] Add an external-gate subtest to `tests/integration/actions_environment_test.go` with a local test receiver: one signed request arrives; decision without token, with another deployment's token, or from a signed-in session is refused and audited; `approved` releases and a repeat returns 403; `rejected` fails; a disallowed address is refused on save; no decision by the end of the waiting period fails the deployment

**Checkpoint**: External gates work independently of US7 and US8

---

## Phase 9: User Story 7 - Share environments across an organisation (Priority: P3)

**Goal**: Organisation owners define environments every repository of the organisation can target; a repository environment of the same name shadows it and never receives its values

**Independent Test**: Define an organisation environment with a secret and a reviewer rule, target it from a repository, and confirm the rule is enforced and a repository admin cannot alter it or obtain its secrets another way (quickstart.md scenario 7)

### Implementation for User Story 7

- [X] T074 [US7] Extend name resolution in `models/actions/environment.go` to fall back to the owning organisation's environment (FR-009) and add a list of inherited environments not shadowed by the repository, using DM Environment.owner_id and DM Environment.repo_id
- [X] T075 [US7] Allow organisation environments in `services/actions/environment.go`: organisation owners only (FR-003), audit scope the organisation (AUDIT "Common content"), reviewer validation for organisation environments per DM Environment "Validation"
- [X] T076 [US7] Extend the gate in `services/actions/environment_gate.go`: set DM Deployment.is_inherited on creation, and at release require that the environment is still available to the repository's current owner (D8); eligibility in `services/actions/environment_review.go` uses the environment's reviewers with the repository's Actions write access
- [X] T077 [US7] Register the organisation settings routes `/org/{org}/settings/actions/environments[/{name}]` in `routers/web/web.go`, serve them from `routers/web/shared/actions/environments.go`, wire `templates/org/settings/actions.tmpl` and `templates/org/settings/navbar.tmpl`
- [X] T078 [US7] Show inherited environments as read-only (name, rules, secret and variable names only) in the repository list and edit pages in `routers/web/shared/actions/environments.go`, `templates/shared/actions/environment_list.tmpl` and `templates/shared/actions/environment_edit.tmpl`
- [X] T079 [P] [US7] Delete an organisation's environments and their children when the organisation is deleted in `services/org/org.go` (DM "Lifecycle of related data")

### Tests for User Story 7

- [X] T080 [US7] Extend the name-resolution unit test in `models/actions/environment_test.go` with organisation fallback and shadowing, and add an organisation subtest to `tests/integration/actions_environment_test.go`: inherited rule enforced and secret delivered after approval; repository admin cannot change it; after the repository defines the same name, jobs never receive the organisation's secret

**Checkpoint**: Organisation environments work independently of US6 and US8

---

## Phase 10: User Story 8 - Break glass during an incident (Priority: P3)

**Goal**: An instance administrator can force one held deployment with a reason; it is recorded and announced as break-glass, never as an approval

**Independent Test**: Hold a deployment, force it as an instance administrator with a reason, and verify it proceeds, is recorded as break-glass, and that non-administrators cannot do it (quickstart.md scenario 8)

### Implementation for User Story 8

- [X] T081 [US8] Implement break-glass in `services/actions/environment_review.go` per D17 and plan.md "Authorisation summary": instance administrator acting as themselves, non-empty reason, release that deployment only with release kind "break-glass" (DM "States": skips all conditions but the first), store DM Deployment.break_glass_user_id, DM Deployment.break_glass_reason and DM Deployment.break_glass_bypassed, write `actions:environment:deployment:breakglass`; refused attempts write `actions:environment:deployment:breakglass:refuse` (AUDIT)
- [X] T082 [US8] Add the `DeploymentBreakGlass` event to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, deliver it to the environment's reviewers and the repository's admins by mail (`services/mailer/notify.go`, `services/mailer/mail_deployment.go`, `templates/mail/repo/actions/deployment_break_glass.tmpl`) and in-app (`services/uinotification/notify.go`)
- [X] T083 [US8] Add the Force action with a required reason for instance administrators to `routers/web/repo/actions/deployment.go`, `routers/web/web.go` and `templates/repo/actions/deployment.tmpl`, and show "released by break-glass" with actor, reason and bypassed rules, and no approvers, in the history on `templates/repo/actions/environment.tmpl`; make a break-glass release never reusable in `services/actions/environment_gate.go` (FR-031)

### Tests for User Story 8

- [X] T084 [US8] Add a break-glass subtest to `tests/integration/actions_environment_test.go`: only the forced deployment of two proceeds; history and audit show break-glass with reason and bypassed rules; repository admin, organisation owner and reviewer are refused and audited; an impersonated session is refused; an empty reason is refused; re-run is held again

**Checkpoint**: All 1.29 web behaviour is complete

---

## Phase 11: User Story 9 - Automate environments and approvals through the API (Priority: P3)

**Goal**: Environments, rules, secrets, variables, pending deployments, reviews, break-glass and history are available through the REST API under the same rules as the web interface

**Independent Test**: Perform each environment operation through the API with credentials of an admin, a reviewer, a writer and a reader, and confirm the outcomes match the web interface for the same person

### Implementation for User Story 9 — 1.28 part (needs US1, US2, US4)

- [X] T085 [P] [US9] Add the `Environment`, environment `PUT` body, `Deployment`, review and force request structs of REST to `modules/structs/actions_environment.go` and register them for Swagger in `routers/api/v1/swagger/`
- [X] T086 [P] [US9] Add `ToEnvironment` and `ToDeployment` in `services/convert/actions_environment.go`; neither may ever output a secret value, the stored signing secret or a gate credential (REST "Rules that apply to every route")
- [X] T087 [US9] Implement environment `GET` (list, single), `PUT` (create or update all rules in one atomic save) and `DELETE`, and the environment secret and variable routes, in `routers/api/v1/shared/environment.go`, calling the service functions of T016, T017, T030 and T050 only (FR-050)
- [X] T088 [US9] Implement `GET .../actions/runs/{run}/pending_deployments`, `POST .../pending_deployments/{deployment_id}` (403 reason codes and 409 per REST "Review errors") and `GET .../environments/{environment_name}/deployments` restricted to `state=awaiting_approval` in `routers/api/v1/repo/actions_deployment.go`
- [X] T089 [US9] Register the repository routes of T087 and T088 in `routers/api/v1/api.go`: 404 while the feature is off, token scope and public-only checks, the `gitea-actions` user refused with 403 on every changing route, and reviews refused with 403 under `sudo` (REST "Rules that apply to every route")
- [X] T090 [US9] Run `make generate-swagger` to regenerate `templates/swagger/v1_json.tmpl`

### Implementation for User Story 9 — 1.29 part (needs US6, US7, US8)

- [X] T091 [US9] Add the organisation routes `/orgs/{org}/environments[/{environment_name}]` with their secrets and variables, and `inherited` environments in the repository list, in `routers/api/v1/shared/environment.go` and `routers/api/v1/api.go` (needs US7)
- [X] T092 [US9] Add `external_gate` to the `PUT` body and response, with `gate_signing_secret` only in the response that sets or replaces the gate, in `routers/api/v1/shared/environment.go` and `services/convert/actions_environment.go` (needs US6)
- [X] T093 [US9] Add `POST .../pending_deployments/{deployment_id}/force` requiring the admin write scope, and the full deployment list with `state`, `sha` and `run` filters including `gate`, `break_glass` and `reused_from`, in `routers/api/v1/repo/actions_deployment.go` and `routers/api/v1/api.go`, then run `make generate-swagger` (needs US8)

### Tests for User Story 9

- [X] T094 [US9] Create `tests/integration/api_actions_environment_test.go` with `TestAPIActionsEnvironment`: each 1.28 operation as admin, reviewer, writer, reader, workflow token and read-only token; secret value never returned; self-review refused with its reason code; deployment ID with a mismatching run is 404; 404 with the feature off
- [X] T095 [US9] Extend `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go` for the 1.29 routes: organisation routes as owner and non-owner, `force` as administrator with and without the admin scope and under `sudo`, full history fields readable by Actions readers only

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks and documentation that span stories

- [X] T096 [P] Add the e2e test `tests/e2e/actions-environment.test.ts`: create an environment with a reviewer in settings, then approve a held deployment from the review page (semantic locators, deterministic waits)
- [X] T097 [P] Prepare the companion documentation change for the docs repository covering `ENVIRONMENTS_ENABLED`, the `environment` workflow key, the external gate contract and the note that `[audit] RETENTION_DAYS` must cover the period auditors need (D14); user-facing and concise
- [X] T098 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make swagger-check`, and fix the cause of every finding
- [X] T099 Run the automated checks and manual scenarios 1–9 of `specs/001-deployment-environments/quickstart.md`, including scenario 9 (feature switch off, SC-010)
- [X] T100 Flag in the pull request description that applying outbound restrictions to the gate address departs from the PRD and needs confirmation from Product and the security review (spec.md Assumptions, research.md §4)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phases 3–11)**: All depend on Foundational
- **Polish (Phase 12)**: Depends on the user stories being delivered

### User Story Dependencies

```text
Foundational ─► US1 ─┬─► US2 ─┬─► US3
                     │        ├─► US5
                     │        ├─► US8
                     │        └─► US9 (1.28 part: also needs US4)
                     ├─► US4
                     ├─► US6
                     └─► US7
US6 + US7 + US8 ─► US9 (1.29 part)
```

- **US1 (P1)**: Needs only Foundational. Provides environments, the gate and the hold state every other story uses.
- **US2 (P1)**: Needs US1 (environments, gate, settings page).
- **US3 (P1)**: Needs US2 (review refusals); its coverage test exercises US1 and US2 entries.
- **US4 (P2)**: Needs US1. Independent of US2; T056's deployment-page part applies once US2's page exists.
- **US5 (P2)**: Needs US2 (approvals to reuse). Evaluates the branch policy when US4 is present.
- **US6 (P3)**: Needs US1 and the sweep and cron task from US4 (T053, T054). Independent of US2.
- **US7 (P3)**: Needs US1; its reviewer scenario needs US2.
- **US8 (P3)**: Needs US2 (held deployments, review page, notifier plumbing).
- **US9 (P3)**: 1.28 part needs US1, US2, US4; 1.29 part needs US6, US7, US8.

Order for delivery by release (plan.md "Delivery order"): Phases 1–7, then T085–T090 and T094 (1.28); then Phases 8–10, T091–T093 and T095 (1.29); then Phase 12.

### Within Each User Story

- Models before services, services before routers, routers before templates
- Implementation before that story's tests (TDD not requested)
- Tasks naming the same file run in task-ID order: `services/actions/environment.go`, `services/actions/environment_gate.go`, `services/actions/environment_review.go`, `routers/web/web.go`, `routers/api/v1/api.go`, `templates/shared/actions/environment_edit.tmpl`, `options/locale/locale_en-US.json` and `tests/integration/actions_environment_test.go` are each touched by several stories
- Run `make fmt` after `.go` edits and lint what changed before closing a story

### Parallel Opportunities

- Phase 2: T003–T010, T012 and T013 touch different files and can run together; T011 and T014 follow
- US1: T021, T024 and T025 alongside the service and gate work; T028 alongside T029
- US2: T035, T036, T038, T039 and T044
- US4: T051 and T057; US5: T059 and T062; US6: T065 and T072; US7: T079; US9: T085 and T086
- After US1, US4 and US7 can proceed alongside US2 if staffed separately; after US2, US5 and US8 can proceed alongside each other. Stories running in parallel must coordinate on the shared files listed above

---

## Parallel Example: Foundational and User Story 1

```bash
# Phase 2 — launch all model and module tasks together:
Task: "T003 Job.RawEnvironment and EvaluateEnvironment in modules/actions/jobparser/model.go"
Task: "T004 Environment models in models/actions/environment.go"
Task: "T005 EnvironmentVariable model in models/actions/environment_variable.go"
Task: "T006 EnvironmentSecret model in models/secret/environment_secret.go"
Task: "T007 Deployment model in models/actions/deployment.go"
Task: "T008 DeploymentReview model in models/actions/deployment_review.go"
Task: "T009 DeploymentGateRequest model in models/actions/deployment_gate.go"
Task: "T010 RawEnvironment column in models/actions/run_job.go"
Task: "T012 Audit actions in models/audit/action.go"
Task: "T013 RecordStrict in services/audit/event.go"

# User Story 1 — alongside T016–T020:
Task: "T021 Environment secrets in GetSecretsOfTask in models/secret/secret.go"
Task: "T024 Repository deletion cleanup in services/repository/delete.go"
Task: "T025 Forms in services/forms/actions_environment.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `make test-integration#TestActionsEnvironment` and quickstart.md scenarios 1 and 9
5. Secret isolation is usable on its own behind the switch

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → secret isolation (MVP)
3. US2 + US3 → recorded, auditable approvals (the 1.28 core)
4. US4 → branch policy and wait timer; US5 → approval reuse
5. US9 1.28 part → management and review API; 1.28 is complete
6. US6, US7, US8 in any order → US9 1.29 part; 1.29 is complete
7. Polish

Each step is usable and testable on its own behind `ENVIRONMENTS_ENABLED`.

### Parallel Team Strategy

1. Team completes Setup + Foundational together, then US1
2. Then: Developer A takes US2 → US3 → US5; Developer B takes US4 → US6; Developer C takes US7
3. US8 and US9 follow once US2 is merged

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- data-model.md is the canonical source for field constraints; tasks cite fields as `DM Entity.field` and do not restate them
- Every state change is one `db.WithTx` with its strict audit entry; guard read-then-write with a conditional `UPDATE` (plan.md Constraints)
- Web and API handlers call the same service functions; never implement a permission check in a router only
- Only `options/locale/locale_en-US.json` is edited among the locale files
- Commit after each task or logical group, using Conventional Commits
- Stop at any checkpoint to validate the story independently

## Implementation notes

Decisions made while implementing, nobody being available to answer questions:

- **Gate credential**: derived as HMAC-SHA256 of the gate request (id, deployment, expiry) with the instance's token signing secret, so a delivery retry sends the same credential while only its SHA-256 hash is stored.
- **PUT semantics**: an omitted or `null` `reviewers`, `branch_patterns`, `tag_patterns` or `external_gate` keeps the current value; an empty array, or a gate with an empty URL, removes the rule. JSON `null` cannot be told apart from an omitted field, so the contract's "null removes" is not implemented.
- **In-app notifications** for "awaiting review" and "break-glass" are repository notifications, as there is no issue or commit to point at; the mails link to the deployment's review page.
- **Gate decision route**: answers 403 for an unknown repository as for an unknown credential, so it does not reveal which repositories exist. The decision's `comment` is accepted and not stored.
- **Web**: the signing secret of a gate is shown once in a flash message after saving; batch decisions report one line per deployment.
- **T097**: the companion documentation text is in `docs-companion.md` in this directory, for the docs repository.
- **T098**: `make swagger-check` compares against the committed spec and passes once the regenerated `templates/swagger/*.generated.json` are committed; `make generate-swagger`, `lint-go`, `lint-templates` and `lint-js` are clean.
- **T099**: the automated checks of quickstart.md pass. The manual scenarios 1–9 were not clicked through in a browser; their flows are covered by `TestActionsEnvironment`, `TestAPIActionsEnvironment` and `tests/e2e/actions-environment.test.ts` (which passed in chromium and firefox, and in webkit only when run alone on a loaded machine).
- **T100, for the pull request description**: applying the webhook outbound restrictions (`[webhook] ALLOWED_HOST_LIST`, no redirects) to the external gate address departs from the PRD and needs confirmation from Product and the security review.
