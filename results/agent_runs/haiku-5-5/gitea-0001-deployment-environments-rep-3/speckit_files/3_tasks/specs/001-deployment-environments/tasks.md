# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and Phase 8 require unit, integration, migration and e2e tests, and each user story has Independent Test criteria in spec.md. Test tasks come before the implementation they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Scope**: 1.28 only, per plan.md and FR-029: User Stories 1–7 (FR-001 to FR-019). User Stories 8–10 and FR-020 to FR-028 are 1.29 and are not generated here; the plan schedules them separately.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US7)
- Paths are relative to the repository root. Field citations point to `data-model.md` as `Entity.field`.

## Path Conventions

Gitea's layout, as listed in plan.md "Source Code". New files are marked *(new)*.

---

## Phase 1: Setup (Feature Flag and Parsing)

**Purpose**: Make `environment:` readable and gate the feature behind its setting

- [ ] T001 [P] Add `ENVIRONMENTS_ENABLED` (default `false`) to the `[actions]` settings struct in `modules/setting/actions.go` (FR-029, research.md section 9)
- [ ] T002 Decode the job-level `environment` key, in scalar (`environment: production`) and mapping (`environment: {name, url}`) forms, into a new field on the job wrapper in `modules/actions/jobparser/model.go`, following how `RawSecrets` is read from the raw YAML node (research.md section 1)
- [ ] T003 Reject `environment` on reusable-workflow callers (`uses:`) with a parse error in `modules/actions/jobparser/validate.go` (research.md section 1)
- [ ] T004 Add parser unit tests for the scalar form, the mapping form, and the reusable-workflow rejection in `modules/actions/jobparser/model_test.go` (depends on T002, T003)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, audit actions and the flag-off path. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create `models/actions/deployment_environment.go` with the `Environment` and `EnvironmentReviewer` structs. `name` is stored lower-case and unique with `repo_id`, with `display_name` kept as typed (`data-model.md` `Environment.name`). `required_approvals` defaults to 1 and must be at least 1 (`data-model.md` `Environment.required_approvals`). `wait_timer_minutes`, `branch_policy_enabled`, `branch_patterns` and `tag_patterns` follow `data-model.md` `Environment.wait_timer_minutes`, `Environment.branch_patterns` and `Environment.tag_patterns`. Reviewers are unique on (`environment_id`, `user_id`, `team_id`) per `data-model.md` `Environment reviewer`. Name length is 1–255 with no `/` and no leading or trailing whitespace (`data-model.md` `Environment.name`).
- [ ] T006 [P] Create `models/actions/deployment_environment_variable.go` with the `EnvironmentVariable` struct, mirroring `action_variable` with `environment_id` in place of owner and repo. `name` is unique with `environment_id` (`data-model.md` `Environment secret and variable.name`), with `data` and `description` as in `data-model.md` `Environment secret and variable.data`.
- [ ] T007 [P] Create `models/secret/deployment_environment_secret.go` with the `EnvironmentSecret` struct. `name` is uppercased and unique with `environment_id` (`data-model.md` `Environment secret and variable.name`). `data` is encrypted with `EncryptSecret` (`data-model.md` `Environment secret and variable.data`; FR-002).
- [ ] T008 Create `models/actions/deployment.go` with the `Deployment` struct per `data-model.md` `Deployment`. `run_job_id` is unique (`data-model.md` `Deployment.run_job_id`). `state` constants are `waiting`, `approved`, `rejected`, `running`, `completed`, `cancelled` and `refused` (`data-model.md` `Deployment.state`). Include `rules_snapshot` (`data-model.md` `Deployment.rules_snapshot`) and an index on (`repo_id`, `environment_id`, `state`).
- [ ] T009 Add the `Decision` struct to `models/actions/deployment.go`. `kind` takes `approve` and `reject` for 1.28 (`data-model.md` `Decision.kind`). `actor_id` and `reason` follow `data-model.md` `Decision.actor_id`. Unique on (`deployment_id`, `actor_id`, `kind`) per `data-model.md` `Decision.kind` (depends on T008)
- [ ] T010 Create `modelmigration/v29/v370.go` creating the environment, reviewer, secret, variable, deployment and decision tables and their indexes, using `SyncWithOptions(IgnoreDropIndices...)` as `modelmigration/v29/v369.go` does (`data-model.md` Migration). Register `newMigration(370, ...)` in `modelmigration/migrations.go` (depends on T005, T006, T007, T008, T009)
- [ ] T011 Add the migration test in `modelmigration/v29/v370_test.go`, following `modelmigration/v29/v369_test.go` (depends on T010)
- [ ] T012 Define the 1.28 `actions:environment:*` audit actions in `models/audit/action.go` with `define(...)`: configuration events (create, update, delete, secret add and remove, variable add, remove and update) and deployment events (start, approve, reject, refuse, complete, cancel), per `contracts/audit-events.md`. Add a check in `services/audit/audit_test.go` that `actions:environment` is returned by `ActionFilters()`.
- [ ] T013 Fail a job that declares `environment` while `ENVIRONMENTS_ENABLED` is off, with a message saying environments are disabled, in `services/actions/job_emitter.go`. Jobs without `environment` are unaffected (FR-007, research.md section 9; depends on T001)
- [ ] T014 [P] Add a unit test for the flag-off refusal in `services/actions/job_emitter_test.go`, covering SC-009 and `quickstart.md` scenario 9 (depends on T013)

**Checkpoint**: The data model, migration, audit actions and flag are in place. User story work can start.

---

## Phase 3: User Story 1 - Keep production secrets out of other jobs (Priority: P1) 🎯 MVP

**Goal**: An environment has its own secrets and variables. A job receives them only when it targets that environment.

**Independent Test**: Create `staging` and `production` with different values for `DB_PASSWORD`. A job targeting `staging` sees only the staging value, a job targeting `production` sees only the production value, and a job with no environment sees neither (`quickstart.md` scenario 1).

### Tests for User Story 1

- [ ] T015 [P] [US1] Add a unit test for environment-secret precedence and the no-environment exclusion in `models/secret/secret_test.go` (acceptance scenarios 1–4; FR-005)
- [ ] T016 [P] [US1] Add a unit test for environment-variable precedence and the no-environment exclusion in `models/actions/variable_test.go` (new file) (FR-005)
- [ ] T017 [US1] Create `tests/integration/actions_environment_test.go` with the staging and production isolation scenario, covering acceptance scenarios 1–4 and SC-001. Keep it under 2 s.

### Implementation for User Story 1

- [ ] T018 [US1] Create `services/actions/environment.go` *(new)* with create, update and delete for environments, and add, replace and remove for environment secrets and variables. The web and API handlers both call these. Audit recording is added in User Story 3 (FR-001, FR-002).
- [ ] T019 [US1] Add a lookup of an environment by name within one repository, case-insensitive, to `models/actions/deployment_environment.go` (FR-004; depends on T005)
- [ ] T020 [US1] Create `services/actions/deployment.go` *(new)* with `ResolveEnvironment`, which fails the job before it runs with a message naming the missing environment. Call it from `services/actions/job_emitter.go` (FR-004; depends on T019)
- [ ] T021 [US1] In `services/actions/deployment.go`, create the `Deployment` row when a job with an environment is emitted. Snapshot `commit_sha`, `ref`, `trigger_actor_id` and `rules_snapshot` (`data-model.md` `Deployment.rules_snapshot`). Set `approved` directly when the environment has no protection rules (FR-008). Wire into `services/actions/job_emitter.go` (depends on T020)
- [ ] T022 [P] [US1] Add create, replace, delete and name-listing functions to `models/secret/deployment_environment_secret.go`. Listing returns names and descriptions only, never values (FR-002)
- [ ] T023 [P] [US1] Add create, replace, delete and listing functions to `models/actions/deployment_environment_variable.go` (variables are readable, as repository variables are, per `contracts/api.md`)
- [ ] T024 [US1] Inject environment secrets in `models/secret/secret.go` `GetSecretsOfTask`, applied last, so they override repository and organisation values with the same name. Inject only when the job's deployment is `approved`, and never for a fork pull request, including `pull_request_target` runs (FR-005, FR-006; research.md section 3). Depends on T021, T022.
- [ ] T025 [US1] Inject environment variables in `models/actions/variable.go` `GetVariablesOfRun`, applied last, under the same conditions as T024 (FR-005, FR-006; depends on T021, T023)
- [ ] T026 [US1] Create the environment settings page in `routers/web/repo/setting/environments.go` *(new)*, with its route in `routers/web/web.go` and templates in `templates/repo/settings/environment*.tmpl`. It lists, creates, edits and deletes environments, and manages environment secrets (write-only) and variables. It returns 404 when the feature is disabled (FR-001, FR-002; depends on T018)
- [ ] T027 [US1] Create the REST routes for environments, secrets and variables in `routers/api/v1/repo/environment.go` *(new)*, per `contracts/api.md`. Writes need repository admin. No response contains a secret value. Add Swagger comments. Return 404 when the feature is disabled (depends on T018)

**Checkpoint**: User Story 1 is fully functional and testable on its own.

---

## Phase 4: User Story 2 - Gate a production deployment behind named approvers (Priority: P1)

**Goal**: An environment requires N distinct approvals from named reviewers or teams. Reviewers can see what they approve. The triggering actor cannot approve.

**Independent Test**: Configure `production` with two reviewers and a required count of 2. Trigger a run as a non-reviewer. The job waits. Two different reviewers approve, and the job proceeds (`quickstart.md` scenarios 2–3).

### Tests for User Story 2

- [ ] T028 [P] [US2] Add the unit test `TestEnvironmentApprovalRules` in `services/actions/deployment_test.go` *(new)*. Cover: N distinct approvals are needed (FR-013); the trigger actor does not count (FR-012); a user reached directly and through a team counts once; a reviewer removed after approving does not count (FR-014).
- [ ] T029 [P] [US2] Add a unit test for `required_approvals` validation in `models/actions/deployment_environment_test.go` *(new)*. Refuse values below 1 and values above the count of distinct eligible reviewers (FR-009; `data-model.md` `Environment.required_approvals`)
- [ ] T030 [US2] Add the two-reviewer scenario to `tests/integration/actions_environment_test.go`: a self-approval gets 403, one approval keeps the run waiting, a second distinct approval proceeds, and a rejection ends the deployment as `rejected`. Covers acceptance scenarios US2 1–5 (depends on T017)

### Implementation for User Story 2

- [ ] T031 [US2] Validate `required_approvals` at save time in `models/actions/deployment_environment.go`: at least 1 and at most the number of distinct eligible reviewers (FR-009; `data-model.md` `Environment.required_approvals`)
- [ ] T032 [US2] Add reviewers (users and teams) and the required count to the settings page in `routers/web/repo/setting/environments.go` and its template, showing the 422 error from T031 (FR-009; depends on T026, T031)
- [ ] T033 [US2] Accept reviewers and `required_approvals` in the REST PUT in `routers/api/v1/repo/environment.go`. Return 422 for an invalid rule, per `contracts/api.md` (depends on T027, T031)
- [ ] T034 [US2] When a job with reviewers reaches its environment, set its deployment to `waiting`, snapshot the reviewers and required count into `rules_snapshot`, and keep the job in `StatusBlocked`. Do not set `ActionRun.NeedApproval`, which stays reserved for fork pull requests (FR-010; research.md section 2; spec Assumptions "Rules snapshot"). Edit `services/actions/deployment.go` and `services/actions/job_emitter.go` (depends on T021)
- [ ] T035 [US2] Notify the configured reviewers, including team members, when a deployment starts waiting, through the existing notifier in `services/actions/notifier_helper.go` and `services/actions/notify.go` (FR-010; depends on T034)
- [ ] T036 [US2] In `services/actions/deployment.go`, add approve and reject. Only a configured reviewer (directly or through a team) with repository write access at decision time may decide (FR-011). The trigger actor is refused (FR-012). A rejection by an eligible reviewer sets `rejected` and the job does not run (FR-013). Record each approval once per (`deployment_id`, `actor_id`, `kind`), per `data-model.md` `Decision.kind`, so concurrent submissions count once (spec edge case; depends on T034)
- [ ] T037 [US2] Release a waiting deployment when distinct eligible approvals reach N, checked when the run would proceed (FR-013, FR-014). Reuse the release path in `services/actions/approve.go` (`ApproveRuns`) so the job proceeds exactly once (depends on T036)
- [ ] T038 [US2] Add the single approve and reject endpoints `POST /repos/{owner}/{repo}/deployments/{id}/approve` and `/reject` in `routers/api/v1/repo/deployment.go` *(new)*, per `contracts/api.md`. Refuse with 403 for an ineligible actor or self-approval. Add Swagger comments (depends on T036)
- [ ] T039 [US2] Add approve and reject buttons, and an awaiting-approval banner, to the run page in `routers/web/repo/actions/view.go` and `templates/repo/actions/view.tmpl` (FR-010, SC-004; depends on T036)
- [ ] T040 [US2] On the run page, show the commit, the workflow file, and the changes since the last `completed` deployment to the same environment before a reviewer decides, in `routers/web/repo/actions/view.go` and `templates/repo/actions/view.tmpl` (FR-015; depends on T039)
- [ ] T041 [P] [US2] Add an e2e test in `tests/e2e/actions_environment.test.e2e.ts` in which a reviewer approves from the run page, using semantic locators, under 4 s (SC-004; depends on T039)

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Answer "who approved this deploy" from the audit log (Priority: P1)

**Goal**: Every environment event is in the audit log with actor, environment, repository, commit SHA and time. Each deployment can be traced from the log alone.

**Independent Test**: Approve one deployment with two reviewers. Filter the audit log by `actions:environment`. The start, both approvals and the completion are listed, each with actor, environment, repository, commit and time (`quickstart.md` scenario 7).

### Tests for User Story 3

- [ ] T042 [US3] Add the audit-trail scenario to `tests/integration/actions_environment_test.go`: after a two-reviewer approval, filter by `actions:environment` and expect start, two approve and complete events, each with its fields (SC-002; depends on T030)
- [ ] T043 [US3] Add to `tests/integration/actions_environment_test.go`: a rejected deployment records the rejecting actor and reason. Every terminal deployment that had protection rules has a matching approve, reject or refuse record (SC-010; depends on T042)

### Implementation for User Story 3

- [ ] T044 [US3] Record configuration audit events in `services/actions/environment.go`: create, update (names of changed fields only), delete, and secret and variable add, remove and update. Never write a value to metadata (FR-003; `contracts/audit-events.md`; depends on T018, T012)
- [ ] T045 [US3] Record deployment audit events in `services/actions/deployment.go` and `services/actions/job_emitter.go`: `start` with `required_approvals`, `approve` once per reviewer, `reject` with reason, `refuse` with reason, and `complete` with result. Each carries environment, `commit_sha`, `run_id`, `deployment_id` and `ref` (FR-025; `contracts/audit-events.md`; depends on T036, T012)

**Checkpoint**: Audit trail complete for User Stories 1–3.

---

## Phase 6: User Story 4 - Soak windows with wait timers (Priority: P2)

**Goal**: An environment can hold a job for a wait timer. The job starts only after both the timer and the approvals are satisfied.

**Independent Test**: Set a 5-minute timer on an environment with no reviewers. The job does not start before 5 minutes and starts shortly after (`quickstart.md` scenario 4).

### Tests for User Story 4

- [ ] T046 [P] [US4] Create `services/actions/deployment_timer_test.go` *(new)*. Cover: no start before `wait_until`; timer elapsed but approvals missing does not start; both satisfied starts (FR-017, SC-006)
- [ ] T047 [US4] Add to `tests/integration/actions_environment_test.go` a case that sets `wait_until` in the past by fixture. Cover: a job with no approvals does not start; a job with the timer elapsed and approvals met starts; a job cancelled while waiting never starts and records `cancel` (acceptance US4 1–3; sub-2 s; depends on T042)

### Implementation for User Story 4

- [ ] T048 [US4] Validate `wait_timer_minutes` (0 to 43200) in `models/actions/deployment_environment.go`, and expose it in the settings page (`routers/web/repo/setting/environments.go`) and REST PUT (`routers/api/v1/repo/environment.go`) (`data-model.md` `Environment.wait_timer_minutes`; depends on T031, T032, T033)
- [ ] T049 [US4] Set `wait_until` to the time the run reached the environment plus `wait_timer_minutes`, when a deployment starts waiting in `services/actions/deployment.go`. The timer runs alongside approvals (FR-017; `data-model.md` `Deployment.wait_until`; spec Assumptions "Wait timer timing"; depends on T034)
- [ ] T050 [US4] Create `services/actions/deployment_timer.go` *(new)*. Every 30 s, find waiting deployments whose `wait_until` has elapsed and whose approvals are met, and release them through the path in T037 (FR-017, SC-006; research.md section 5; depends on T037, T049)
- [ ] T051 [US4] Register the timer scan in `services/cron/tasks_actions.go`, alongside the existing Actions tasks. Confirm the cron mechanism supports a 30 s interval first (research.md section 5; depends on T050)
- [ ] T052 [US4] Cancel a waiting deployment when its run is cancelled, in `services/actions/cancel.go`. The job never starts, no environment values are injected, and `cancel` is recorded (acceptance US4 3; spec edge case; depends on T045)

**Checkpoint**: User Story 4 works independently.

---

## Phase 7: User Story 5 - Restrict which branches and tags can deploy (Priority: P2)

**Goal**: An environment can allow only some branches or tags. A run from any other ref is refused before any reviewer is asked.

**Independent Test**: Restrict `production` to `main`. A run from `feature/x` is refused, no reviewer is notified, and the refusal is recorded. A run from `main` reaches approval (`quickstart.md` scenario 5).

### Tests for User Story 5

- [ ] T053 [P] [US5] Create `services/actions/deployment_policy_test.go` *(new)*. Cover: `main` matches the branch `main`; `v*` matches the tag `v1.4.0`; `feature/x` is refused. Matching uses the short name (FR-018; research.md section 6)
- [ ] T054 [US5] Add to `tests/integration/actions_environment_test.go` a case where a run from `feature/x` is refused before awaiting approval, with no reviewer notified and a `refuse` audit event carrying the reason, and a run from `main` reaches `waiting` (acceptance US5 1–2; SC-007; depends on T047)

### Implementation for User Story 5

- [ ] T055 [US5] Create `services/actions/deployment_policy.go` *(new)*. Match `branch_patterns` and `tag_patterns` against the short branch or tag name, using the glob matcher from `models/git/protected_branch.go` (FR-018; research.md section 6)
- [ ] T056 [US5] Validate `branch_patterns` and `tag_patterns` as JSON arrays of patterns in `models/actions/deployment_environment.go`. Expose them in the settings page and REST PUT (`data-model.md` `Environment.branch_patterns`, `Environment.tag_patterns`; depends on T048)
- [ ] T057 [US5] In `services/actions/deployment.go`, apply the policy before any reviewer is notified. A non-matching ref sets `refused`, records the reason in `data-model.md` `Deployment.reason`, and the job does not start (FR-018; depends on T055, T034)

**Checkpoint**: User Story 5 works independently.

---

## Phase 8: User Story 6 - Re-run a failed deploy without asking for approval again (Priority: P2)

**Goal**: A failed job in an approved deployment can be re-run without new approvals or a new timer. A rejected or unapproved deployment cannot.

**Independent Test**: Approve a run, make a deployment job fail, and re-run it. It starts with no approval request and no wait. A new run on the same commit needs its own approvals (`quickstart.md` scenario 6).

### Tests for User Story 6

- [ ] T058 [P] [US6] Extend `services/actions/rerun_test.go`. Cover: an approved deployment with unchanged commit and environment restarts with no new approval or timer; a rejected or unapproved deployment does not start; a new run on the same commit creates a new deployment (FR-019; SC-005)
- [ ] T059 [US6] Add to `tests/integration/actions_environment_test.go` the approve, fail, re-run and new-run sequence from `quickstart.md` scenario 6 (depends on T054)

### Implementation for User Story 6

- [ ] T060 [US6] In `services/actions/rerun.go`, when the deployment for the re-run job is `approved` and its `commit_sha` and environment are unchanged, start the job without a new approval or timer. Refuse re-runs of `rejected` or unapproved deployments until a new run creates a new deployment (FR-019; `data-model.md` `Deployment.state`; depends on T037, T049)

**Checkpoint**: User Story 6 works independently.

---

## Phase 9: User Story 7 - Approve many pending deployments at once (Priority: P2)

**Goal**: A reviewer approves or rejects several waiting deployments of one environment in one action. Each deployment records its own decision. A refused item does not block the others.

**Independent Test**: Create ten waiting deployments on `production`. Approve all of them from the environment page. Each has its own approval record (`quickstart.md`; SC-004).

### Tests for User Story 7

- [ ] T061 [US7] Extend `services/actions/deployment_test.go`. Cover: a batch records each deployment's approval separately; an ineligible item, such as one the reviewer triggered, is refused and reported while the others succeed (FR-016; depends on T028)
- [ ] T062 [US7] Add to `tests/integration/actions_environment_test.go` a case that approves a batch of ten waiting deployments in one API request and checks each has its own approve record (SC-004; depends on T059)

### Implementation for User Story 7

- [ ] T063 [US7] In `services/actions/deployment.go`, add a batch decision that returns a per-deployment result. A refused item does not block the others (FR-016; depends on T036)
- [ ] T064 [US7] Add `POST /repos/{owner}/{repo}/environments/{name}/deployments/decisions` in `routers/api/v1/repo/deployment.go`. The body is `{"decision", "deployment_ids"}`, and the response has a per-ID `{id, ok, error}` (`contracts/api.md`; FR-016; depends on T063, T038)
- [ ] T065 [US7] Create the environment page in `routers/web/repo/actions/environment.go` *(new)*, with its template `templates/repo/actions/environment.tmpl` *(new)* and its route in `routers/web/web.go`. It lists waiting deployments with selection and batch approve and reject, and reports refused items (FR-016, SC-004; depends on T063)
- [ ] T066 [P] [US7] Add batch selection and submit in `web_src/js/features/environment-batch.ts` *(new)*, calling the endpoint from T064 (FR-016; depends on T064)
- [ ] T067 [US7] Add an e2e test in `tests/e2e/actions_environment.test.e2e.ts` that approves a batch from the environment page, using semantic locators, under 4 s (SC-004; depends on T041, T065, T066)

**Checkpoint**: All 1.28 user stories (US1–US7) are complete.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, lint, strings and docs

- [ ] T068 Run `make generate-swagger` after the REST changes in T027, T033, T038, T048, T056 and T064 (AGENTS.md)
- [ ] T069 [P] Add every new UI string to `options/locale/locale_en-US.json` only. Other locales are synced automatically (AGENTS.md)
- [ ] T070 [P] Write a concise, user-facing docs page on environments, protection rules and environment secrets. Leave out implementation details. There are no user docs for Actions under `docs/`, so this page's location is recorded in the PR description (AGENTS.md)
- [ ] T071 Run `make fmt`, `make lint-go`, `make lint-js` and `make lint-templates`, and fix every finding in changed files without disabling linters (AGENTS.md)
- [ ] T072 Run `make test-backend` and `make test-migration`, and fix failures in touched packages
- [ ] T073 Walk through `quickstart.md` scenarios 1–9 on SQLite. Run the same scenarios on MySQL or PostgreSQL in CI, and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational. Priority order is US1 → US2 → US3 (P1), then US4 → US5 → US6 → US7 (P2)
- **Polish (Final Phase)**: Depends on the user stories that are wanted

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency.
- **US2 (P1)**: Starts after US1 (the deployment row and rules snapshot come from US1).
- **US3 (P1)**: Starts after US2 (it audits the approval path).
- **US4 (P2)**: Starts after US2 (it extends the waiting state and release path).
- **US5 (P2)**: Starts after US2 (the policy check runs before the waiting state).
- **US6 (P2)**: Starts after US2 and US4 (re-run reuses the approval and timer state).
- **US7 (P2)**: Starts after US2 (it reuses the single-decision path).

### Within Each User Story

- Tests come first, and they must fail before the implementation they cover
- Models before services, services before endpoints, endpoints before the UI

### Parallel Opportunities

- Setup: T001 runs alongside T002 and T003
- Foundational: T006 and T007 run in parallel. T014 runs after T013.
- US1: T015 and T016 run in parallel. T022 and T023 run in parallel.
- US2: T028 and T029 run in parallel. T041 can start once T039 is done.
- US4: T046 runs in parallel with the other US4 tasks.
- US5: T053 runs in parallel with the other US5 tasks.
- Stories US4, US5 and US7 can be taken by different people once US2 is done, if the same files are not edited at once.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Environment-secret precedence unit test in models/secret/secret_test.go"
Task: "Environment-variable precedence unit test in models/actions/variable_test.go"

# Models for User Story 1 together:
Task: "Secret create, replace, delete and listing in models/secret/deployment_environment_secret.go"
Task: "Variable create, replace, delete and listing in models/actions/deployment_environment_variable.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run `quickstart.md` scenario 1 and the US1 integration test

US1 alone gives secret isolation but no gate. US2 and US3 (both P1) are needed before the feature can be used to protect a production deploy, so the first release should include them.

### Incremental Delivery

1. Setup + Foundational → data model and flag in place
2. US1 → secret isolation (MVP)
3. US2 + US3 → approval gate with audit trail (first usable release)
4. US4, US5, US6, US7 → timers, branch policy, re-runs, batch approval
5. Polish → generated artifacts, lint, docs, quickstart run

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- Tasks that edit `tests/integration/actions_environment_test.go` or `tests/e2e/actions_environment.test.e2e.ts` are not marked [P] because they share a file
- Field citations use `data-model.md` `Entity.field` as required. Constrained fields with an implementing task: `Environment.name`, `Environment.required_approvals`, `Environment.wait_timer_minutes`, `Environment.branch_patterns`, `Environment.tag_patterns`, `Environment reviewer`, `Environment secret and variable`, `Deployment.run_job_id`, `Deployment.state`, `Deployment.rules_snapshot`, `Deployment.wait_until`, `Deployment.reason`, `Decision.kind`, `Decision.actor_id`
- Security-review flags from plan.md (environment values for `pull_request_target`, encrypted gate tokens) are noted in T024 and T049 and are not decided here
- The plan puts the REST API (FR-027) in 1.28, while FR-029 lists FR-027 under 1.29. The API tasks (T027, T033, T038, T048, T056, T064) follow the plan. Confirm in review
- Full history view (FR-026), external gates (FR-020–FR-023), break-glass (FR-024), and organisation environments (FR-028) are 1.29 and are not generated
- Audit actions for 1.29 events (`gate:*`, `breakglass`) are not registered in T012
