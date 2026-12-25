# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section, the quickstart test commands and success criteria SC-001 to SC-010 need them. No test-first ordering was requested, so each story's tests come after its implementation. Keep them to the fewest tests that cover the behaviour (AGENTS.md).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Decisions made without human input

- **D1 Story order**: P1 stories first (US1, US2, US3, US4), then P2 (US5, US6, US8), then P3 (US7). US8 comes before US7 because of its priority.
- **D2 Foundational scope**: The security gates (instance switch, fork check, enabled check, usage policy), the backend clients, the connection service and the cache are blocking prerequisites. Every resolution path must pass through them (contracts/workflow-reference.md, resolution order), and US1 cannot be tested without a connection. Story phases add their own behaviour and tests on top.
- **D3 Passthrough expression**: `secrets.ext_passthrough('<connection>')`. contracts/workflow-reference.md left the name open.
- **D4 AWS passthrough**: refused with a clear message (research Decision 5). Vault only.
- **D5 Lease renewal**: renew when half the lease TTL has elapsed.
- **D6 Settings keys**: `[actions] EXTERNAL_SECRETS_ENABLED` (default false), `EXTERNAL_SECRETS_CACHE_TTL` (default 60s), `EXTERNAL_SECRETS_HEALTH_INTERVAL` (default 5m). Only the first name is fixed by the spec.
- **D7 Generated reference names**: use a prefix that `services/secrets/validation.go` rejects for stored secrets, so a generated name can never shadow one (research Decision 10).

Every new `.go` file gets a `Copyright 2026` header (AGENTS.md). Write sizes as `64 * 1024`. Run `make fmt` after Go edits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story label (US1 to US8). Setup, Foundational, and Polish tasks have none.
- Each task names its file path(s). Constrained fields cite `data-model.md` and their `Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration keys and the one new dependency

- [ ] T001 Add `EXTERNAL_SECRETS_ENABLED`, `EXTERNAL_SECRETS_CACHE_TTL`, and `EXTERNAL_SECRETS_HEALTH_INTERVAL` to the `[actions]` section in `modules/setting/actions.go` (defaults: false, 60s, 5m; spec FR-022, FR-036, FR-006)
- [ ] T002 [P] Document the three `[actions]` keys in `custom/conf/app.example.ini` (docs/development.md)
- [ ] T003 Add `github.com/aws/aws-sdk-go-v2` with its `config`, `service/sts`, and `service/secretsmanager` packages to `go.mod`, then run `make tidy`. Record the justification for the PR (research Decision 4)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, backend clients, gates, cache, and connection service. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 [P] Create `ActionSecretBackend` in `models/actions/secret_backend.go` with all fields from data-model.md `ActionSecretBackend`. Enums: `type` (vault, aws; data-model.md `ActionSecretBackend.type`), `auth_method` (approle, iam_role; data-model.md `ActionSecretBackend.auth_method`), `policy_kind` (none default, all_repos, selected_repos, environments), `reachable` (unknown, reachable, unreachable). Unique index on (`owner_id`, `name`) (data-model.md Indexes)
- [ ] T005 [P] Create `ActionSecretBackendRepo` in `models/actions/secret_backend_repo.go` with `backend_id` and `repo_id` (data-model.md `ActionSecretBackendRepo.backend_id`, `ActionSecretBackendRepo.repo_id`), unique on the pair
- [ ] T006 [P] Create `ActionSecretBackendLease` in `models/actions/secret_backend_lease.go`. Fields `task_id` and `lease_ref` unique together (data-model.md `Lease.task_id`, `Lease.lease_ref`). `expires` and `released` indexed (data-model.md `Lease.expires`, `Lease.released`). Encrypt `lease_ref` at rest with `modules/secret` (research Decision 6)
- [ ] T007 Add migration 370 in `modelmigration/migrations.go` creating the three tables and their indexes (data-model.md Migration). Depends on T004–T006
- [ ] T008 [P] Define the connection and resolution audit actions from contracts/audit-events.md in `models/audit/action.go`, using the existing `define(id, message)` pattern: `organization:secret_backend:add|update|passthrough|remove` and `repository:secret_backend:resolve|deny|fail|lease`
- [ ] T009 [P] Create `modules/secretbackend/reference.go`. Split the arguments of `secrets.ext(...)` and `secrets.ext_passthrough(...)` at top-level commas, honouring `''` escaping. Rewrite each call to `${{ secrets['<generated-name>'] }}` (contracts/workflow-reference.md Syntax; research Decision 1; D3)
- [ ] T010 [P] Reject the generated reference name prefix for stored secret names in `services/secrets/validation.go` (research Decision 10; D7)
- [ ] T011 [P] Add `NewSecretBackendPolicy` in `modules/egress/policies.go` next to `NewWebhookPolicy`. Every backend call, including save-time calls, uses it (FR-005; research Decision 4)
- [ ] T012 [P] Create `modules/secretbackend/vault.go`: an HTTP JSON client over the egress-policy transport (`net/http`, no SDK). Implements AppRole login (`POST /v1/auth/approle/login`), KV v2 latest-version read (`GET /v1/<mount>/data/<path>`), lease renew (`POST /v1/sys/leases/renew`), lease revoke (`PUT /v1/sys/leases/revoke`), client token create, and token revoke. Attach repository, environment, and run metadata where Vault accepts it (FR-021). List in the PR which fields were accepted
- [ ] T013 [P] Create `modules/secretbackend/aws.go`: STS `AssumeRole` for the connection's IAM role (`auth_method` iam_role) and Secrets Manager `GetSecretValue` for the current version. Use AWS SDK clients with the egress-policy HTTP client (FR-003, FR-005). Attach repository, environment, and run metadata where AWS accepts it (FR-021). Return not-found and unreachable as distinct results
- [ ] T014 [P] Create `services/secretbackend/cache.go`: a process-local `expirable.LRU` from golang-lru v2 with the TTL from `EXTERNAL_SECRETS_CACHE_TTL`. Key: connection id, `generation`, repository id, environment, path, key (data-model.md `ActionSecretBackend.generation`; research Decision 3). Concurrent reads collapse with `singleflight` (SC-007). Never write to disk or the database (FR-023). Provide a purge by connection (FR-024)
- [ ] T015 [P] Create `services/secretbackend/policy.go`: evaluate the usage policy for one reference before any backend call. `none` never allows; `all_repos` allows repositories of the connection owner; `selected_repos` allows repositories listed in `action_secret_backend_repo`; `environments` allows the owner's repositories when the job declares a listed environment (data-model.md Usage Policy; data-model.md `ActionSecretBackend.policy_kind`; FR-015). Repository identity comes from the job's repository only, never the path (spec edge case)
- [ ] T016 Create `services/secretbackend/gate.go`. Run the checks in contracts/workflow-reference.md, Resolution order: instance switch (FR-036), fork pull request (FR-020, `ActionTask.IsForkPullRequest` in `models/actions/task.go`), connection exists and is enabled (data-model.md `ActionSecretBackend.enabled`), then the policy from T015. A missing connection and a not-permitted connection return the same message (FR-016). Return the exact messages from contracts/workflow-reference.md. No message contains a value (FR-012)
- [ ] T017 Create the connection service in `services/secretbackend/connection.go`: create, update, enable or disable, delete. Save-time validation: `name` is non-empty, unique per owner, and follows the stored-secret name rules in `services/secrets/validation.go` (data-model.md `ActionSecretBackend.name`). `address` parses as a URL with `https`, or `http` only when the egress policy allows it, and passes the egress policy (data-model.md `ActionSecretBackend.address`; FR-004, FR-005). Then an AppRole login or AssumeRole runs through T012 or T013; a failure rejects the save with a reason and stores nothing (contracts/management-api.md Save-time behaviour). On success set `reachable` and `last_checked` (data-model.md `ActionSecretBackend.reachable`) and increment `generation` (data-model.md `ActionSecretBackend.generation`). Encrypt `auth_material` with `modules/secret` and never return it (data-model.md `ActionSecretBackend.auth_material`; FR-007). Changes to address, auth material, enabled, or delete purge the cache at save (FR-024). Default `policy_kind` is `none` (data-model.md `ActionSecretBackend.policy_kind`; FR-014)

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Use a backend secret in a workflow without copying it (Priority: P1) 🎯 MVP

**Goal**: A job that references `${{ secrets.ext(...) }}` receives the value as a masked secret. Nothing is stored in Gitea's own stores.

**Independent Test**: Configure one Vault connection and permit one repository. Reference one path and key from a workflow and run a job. The step receives the value, the value is masked in logs, and no new stored secret exists.

- [ ] T018 [US1] Create `services/actions/external_secrets.go`. Find each `secrets.ext(` call in job-level and step-level `env`, `run`, and `with` values. Evaluate the three arguments with the server interpreter (github, needs, strategy, matrix, inputs, vars; FR-009). Fail the job when the path or key is empty, with no fallback (spec edge case). Resolve each distinct (connection, path, key) once (FR-013). Rewrite each call with T009 (research Decision 1)
- [ ] T019 [US1] Create `services/secretbackend/resolve.go`. For each distinct reference, run the gate (T016), then read the cache (T014). On a miss, call the Vault or AWS client (T012 or T013) by connection type with the decrypted auth material (data-model.md `ActionSecretBackend.auth_material`). Map results to resolved, not-found, and unreachable. Errors name connection, path, and key only (FR-012). Resolve every reference before returning any value, so a failure injects nothing (FR-010)
- [ ] T020 [US1] Wire `buildRunnerTask` in `services/actions/task.go`. Run T018 and T019 before the task is returned. Put each resolved value into `Task.Secrets` under its generated name, as stored secrets are (`services/actions/task.go:146-175`). On failure, fail the job through `handleInvalidWorkflows` (`services/actions/invalid_workflow.go`) instead of `releaseTaskForRunnerCleanup` (research Decision 2; FR-010)
- [ ] T021 [US1] Accept references in the caller `secrets:` mapping of reusable workflows in `services/actions/reusable_workflow.go`, resolved with the caller's per-job context (plan Risks; spec US1-4)
- [ ] T022 [P] [US1] Unit test `modules/secretbackend/reference_test.go`: argument splitting with `''` escaping and the rewrite to `secrets['<generated-name>']` in one table test
- [ ] T023 [US1] Integration test `tests/integration/secret_backend_resolve_test.go` using an `httptest` fake Vault. Cover: success (value reaches a step, masked); missing key (job fails before any step, error names connection, path, key, and no value); `${{ inputs.service }}` in the path resolves per job (spec US1-4). Confirm no stored-secret row is created. Under 2s

**Checkpoint**: User Story 1 works on its own.

---

## Phase 4: User Story 2 - Org owner connects a backend and monitors its reachability (Priority: P1)

**Goal**: Owners manage connections from organization Actions settings (web and API). A periodic health check keeps the reachability status current.

**Independent Test**: Create a connection with a reachable address and see it saved with a reachable status. Submit an invalid address and see it rejected. A non-owner is denied.

- [ ] T024 [US2] Create `services/secretbackend/health.go`. Check each connection's reachability through T012 or T013 and update `reachable` and `last_checked` (data-model.md `ActionSecretBackend.reachable`, `ActionSecretBackend.last_checked`). A failed check never changes `enabled` (FR-006; data-model.md state transitions)
- [ ] T025 [US2] Register the health check in `services/cron/tasks_actions.go` with `RegisterTaskFatal`, at the interval from `EXTERNAL_SECRETS_HEALTH_INTERVAL` (research Decision 7)
- [ ] T026 [US2] Create request and response structs in `modules/structs/` for connections. The response carries `auth_material_set` and never the material. Include `reachable`, `last_checked`, `policy` (kind, repositories, environments), and `passthrough_enabled` (contracts/management-api.md Connection representation)
- [ ] T027 [US2] Create owner-only handlers in `routers/api/v1/org/secret_backends.go` for list (paged, `X-Total-Count`), create, get, patch, and delete under `/orgs/{org}/actions/secret-backends`. Return 403 to non-owners (FR-018) and 404 when the instance switch is off. Add swagger comments per docs/guidelines-backend.md
- [ ] T028 [US2] Register the routes in the org Actions group in `routers/api/v1/api.go`. Register swagger responses in `routers/api/v1/swagger/`. Run `make generate-swagger`
- [ ] T029 [US2] Add the owner-only web page under organization settings → Actions → "Secret backends": route in `routers/web/web.go`, handler in `routers/web/org/`, Go template in `templates/org/settings/secret_backends.tmpl`. Use the same service as the API (contracts/management-api.md Web UI). Show the list (type, reachability, last check, policy kind) and a form for create, edit, enable or disable, and delete. Auth material fields are write-only. Hide the page when the switch is off (FR-036). Follow docs/guidelines-frontend.md and use `tw-*` utilities
- [ ] T030 [US2] Integration test `tests/integration/secret_backend_connection_test.go`: valid connection saved with reachable status; invalid and egress-forbidden addresses rejected with a reason; non-owner gets 403 on create, patch, and delete; responses never contain auth material. Under 2s
- [ ] T031 [P] [US2] E2E test `tests/e2e/secret_backends.test.ts`: an owner opens the page, creates a connection, and sees its status. Use semantic locators. Run with `GITEA_TEST_E2E_FLAGS='secret_backends' make test-e2e`. Under 4s

**Checkpoint**: Connections can be managed by owners through the web and API.

---

## Phase 5: User Story 3 - Org owner limits which repositories and environments may use a connection (Priority: P1)

**Goal**: Each connection has one usage policy, enforced before any backend call.

**Independent Test**: Create a connection with a selected-repositories policy. A permitted repository gets the value. A non-permitted repository fails with the same message as an unknown connection, and the fake backend receives no request.

- [ ] T032 [US3] Extend `services/secretbackend/connection.go` with the policy write path. `selected_repos` requires at least one row in `ActionSecretBackendRepo` (data-model.md Validation rules; `ActionSecretBackendRepo.backend_id`, `ActionSecretBackendRepo.repo_id`). `environments` requires at least one name, stored as a JSON array (data-model.md `ActionSecretBackend.policy_environments`). Each policy change increments `generation` (data-model.md `ActionSecretBackend.generation`; FR-017). Removing a repository purges the cache at save (FR-024)
- [ ] T033 [US3] Extend the policy field in `modules/structs/` and the handlers in `routers/api/v1/org/secret_backends.go`. An invalid policy returns 400 (contracts/management-api.md). Owner-only (FR-018)
- [ ] T034 [US3] Add policy controls to `templates/org/settings/secret_backends.tmpl` and its handler: kind selector, repository list, environment list. A new connection shows "no repository permitted" until a policy is chosen
- [ ] T035 [P] [US3] Table unit test `services/secretbackend/policy_test.go` for each `policy_kind` and the job-repository-only rule, plus a check that the policy runs before the backend client is called
- [ ] T036 [US3] Integration test `tests/integration/secret_backend_policy_test.go`: permitted repository gets the value; repository C gets the same error as an unknown connection; the fake backend records zero requests; a policy change applies to the next job that starts (spec US3-4). Under 2s

---

## Phase 6: User Story 4 - Fork pull requests never receive external secrets or backend credentials (Priority: P1)

**Goal**: Runs from fork pull requests, under any trigger, receive no external values, leases, or passthrough tokens.

**Independent Test**: A fork `pull_request` run that references an external secret and requests passthrough fails before any step runs, with no backend request and no token.

- [ ] T037 [US4] In `services/actions/task.go` `buildRunnerTask`, check fork status first. Before resolution starts, a run with `IsForkPullRequest` set and an external reference fails with the message from contracts/workflow-reference.md. Verify the flag for `pull_request_target` (`services/actions/notifier_helper.go:599`) and for agit (`services/actions/notifier_helper.go:738`) before relying on it. Those are the cases plan Risks names
- [ ] T038 [US4] Integration test `services/actions/external_secret_fork_test.go` as `TestForkRunsDenied` (quickstart Scenario 4). One table covers `pull_request`, `pull_request_target`, and the agit flow, and asserts: job fails before any step, zero backend requests, no token or lease. Add one non-fork control case in the same table: the same workflow on a branch of the repository resolves normally (spec US4-3). Under 2s

---

## Phase 7: User Story 5 - Rotated and revoked secrets take effect in CI (Priority: P2)

**Goal**: A rotated value reaches jobs that start after the TTL. A disabled or deleted connection gives no values to later jobs. Versioned secrets resolve the latest version.

**Independent Test**: Resolve a reference, rotate the value in the fake backend, expire the cache through a test hook, and start a job. It receives the new value. Then disable the connection and confirm the next job gets nothing.

- [ ] T039 [US5] Make the cache clock injectable in `services/secretbackend/cache.go` and `services/secretbackend/resolve.go`, so tests expire entries without `sleep` (AGENTS.md; quickstart Scenario 5). A disabled connection returns before the cache is read (data-model.md `ActionSecretBackend.enabled`; SC-003)
- [ ] T040 [US5] Verify latest-version reads in `modules/secretbackend/vault.go` (KV v2 without a version parameter) and `modules/secretbackend/aws.go` (current version). Add a test case in T038's suite or the T041 file. Version pinning stays out of scope (FR-028)
- [ ] T041 [US5] Integration test `tests/integration/secret_backend_rotation_test.go`: rotated value received after TTL; disabled connection gives no value and makes no backend call; deleted connection's cached values are gone (FR-024). Under 2s

---

## Phase 8: User Story 6 - Leased credentials are scoped to the job (Priority: P2)

**Goal**: For leasing backends, a lease is requested at job start, renewed while the job runs, and released when the job ends.

**Independent Test**: Run a job that references a leased credential. The lease is active during the job and released after it ends, whatever the result.

- [ ] T042 [US6] Create `services/secretbackend/lease.go`. Issue: record an `ActionSecretBackendLease` row per task and reference, with `lease_ref` encrypted (data-model.md `Lease.task_id`, `Lease.lease_ref`). Release: set `released` (data-model.md `Lease.released`) and revoke through T012 (FR-027)
- [ ] T043 [US6] Add the renewal and sweep cron tasks in `services/cron/tasks_actions.go` with `RegisterTaskFatal`. Renewal happens at half of the lease TTL (D5). The sweep releases rows whose task reached a final state or whose `expires` has passed (data-model.md `Lease.expires`; FR-027)
- [ ] T044 [US6] Wire lease issuance into `services/secretbackend/resolve.go` for leased references, and release in the task completion path in `services/actions/task.go`. Release happens for success, failure, and cancellation (FR-027)
- [ ] T045 [US6] When a lease cannot be renewed, or the backend ends a lease, cancel the job through `services/actions/cancel.go` with the message "Lease for connection 'X' could not be renewed; the job was cancelled." No further step runs (FR-026; spec US5-3)
- [ ] T046 [US6] Integration test `tests/integration/secret_backend_lease_test.go`: lease renewed past its initial TTL and the job keeps the value; released on success, failure, and cancel; two jobs on the same leased reference hold separate leases; a failed renewal cancels the job. Use a test hook for time, not `sleep`. Under 2s

---

## Phase 9: User Story 8 - Reviewers can see what each job resolved (Priority: P2)

**Goal**: Each job's summary lists its external references with cache outcome. The audit trail records resolutions and connection changes. No value appears in either.

**Independent Test**: Run a job with two references, one cached and one fetched. The summary lists both with their outcome and no value. A connection change appears in the audit trail with the acting user.

- [ ] T047 [US8] Record resolution events from `services/secretbackend/resolve.go` and `services/secretbackend/gate.go` through `services/audit` using the actions from T008. One event per distinct reference per job. Fields: connection, path, key, outcome (hit or miss, or a reason category), repository, environment, job, actor, time. Never a value (FR-032; contracts/audit-events.md; research Decision 9)
- [ ] T048 [US8] Record connection changes in `services/secretbackend/connection.go` with the acting user and time. Record the names of changed fields, never their values (FR-034; contracts/audit-events.md)
- [ ] T049 [US8] Write the server-side job summary of external references (connection, path, key, hit or miss, no value). Check how `models/actions/run_job_summary.go` stores runner-uploaded summaries before choosing the write path
- [ ] T050 [US8] Integration test `tests/integration/secret_backend_audit_test.go`: a job with one cached and one fetched reference shows both in the summary with no value; the audit trail has the resolution and the connection change with the actor. Search the logs, summary, and audit records for the fake secret value and expect zero matches (SC-006). Under 2s

---

## Phase 10: User Story 7 - A tool authenticates to the backend directly through passthrough (Priority: P3)

**Goal**: An owner can enable passthrough on a Vault connection. A permitted job that requests it gets a short-lived token that expires no later than the job's end.

**Independent Test**: Enable passthrough and run a permitted job that requests it. The job receives a masked token that expires at job end. A job requesting passthrough on a connection without it is refused.

- [ ] T051 [US7] Extend `services/secretbackend/connection.go` with the passthrough setting. It is off by default (data-model.md `ActionSecretBackend.passthrough_enabled`; FR-029). Enabling needs `passthrough_acknowledged: true` in the same request, or the request fails with 422 and the FR-031 text (contracts/management-api.md). `passthrough_enabled` requires `type` vault (data-model.md `ActionSecretBackend.passthrough_enabled`; D4). Audit with `organization:secret_backend:passthrough`
- [ ] T052 [US7] Add `passthrough_enabled` and `passthrough_acknowledged` to `modules/structs/` and the handler in `routers/api/v1/org/secret_backends.go` (422). Add an acknowledgement control with the FR-031 text to `templates/org/settings/secret_backends.tmpl`
- [ ] T053 [US7] Create `services/secretbackend/passthrough.go`. For `secrets.ext_passthrough('<connection>')`, run the gate (T016) and refuse when passthrough is not enabled with "Passthrough is not enabled for connection 'X'." (contracts/workflow-reference.md). Issue a Vault token through T012 with an expiry no later than the job's end. Put it in `Task.Secrets` under a generated name so it is masked (FR-030). Revoke it at task end
- [ ] T054 [US7] Route `ext_passthrough` through `services/actions/external_secrets.go` (T018) and revoke tokens in the task completion path in `services/actions/task.go` (T044). Refuse AWS passthrough with a clear message (D4)
- [ ] T055 [US7] Integration test `tests/integration/secret_backend_passthrough_test.go`: refused when not enabled; 422 without acknowledgement; with acknowledgement a permitted job gets a masked token revoked at job end; AWS passthrough refused. Under 2s

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks across all stories

- [ ] T056 [P] Run `make fmt`, `make lint-go`, `make lint-templates`, and `make generate-swagger` (`Makefile`, `routers/api/v1/swagger/`). Run `make lint-js` and `make lint-css` only if TypeScript or CSS changed. Fix causes rather than disabling linters (AGENTS.md)
- [ ] T057 [P] Run `make test-migration` for migration 370 (`modelmigration/migrations.go`, from T007)
- [ ] T058 Run quickstart.md Scenarios 1 to 9 (`specs/001-external-secret-backends/quickstart.md`) on a local build with `EXTERNAL_SECRETS_ENABLED = true` and record each result in the PR description
- [ ] T059 Run the security tests for SC-001 (policy denial, zero backend requests), SC-002 (no cross-repository or cross-environment delivery), and SC-005 (fork runs) in `tests/integration/` and `services/actions/external_secret_fork_test.go`. Confirm each has a passing test
- [ ] T060 Measure resolution-event volume for a job with several references (`models/audit/action.go`, `services/audit/`) and record it in the PR description (contracts/audit-events.md Volume; research Decision 9)
- [ ] T061 [P] Write concise user-facing documentation for owners: create a Vault or AWS connection, set a policy, and reference a secret. Verify the docs location under `docs/` before writing. Skip implementation detail
- [ ] T062 [P] Prepare the separate config cheat-sheet change for the three `[actions]` keys (docs/development.md) and list it in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Stories build on each other in the order US1 → US2 → US3 → US4 → US5 → US6 → US8 → US7. Within the story list, US1's tests need only Foundational output, so US1 can be tested on its own
- **Polish (Final Phase)**: Depends on the stories you want to ship

### Story Dependencies

- **US1 (P1)**: Needs Foundational only. Its test (T023) uses the connection service from T017 and the policy from T015
- **US2 (P1)**: Needs Foundational. Adds the health check, API, and web page on top of T017
- **US3 (P1)**: Needs US2's API and page to set policy. Enforcement itself is in Foundational (T015, T016)
- **US4 (P1)**: Needs US1's `buildRunnerTask` wiring (T020)
- **US5 (P2)**: Needs US1 resolution (T019) and the cache (T014)
- **US6 (P2)**: Needs US1 resolution (T019) and the lease table (T006)
- **US8 (P2)**: Needs US1 resolution (T019) and the audit actions (T008)
- **US7 (P3)**: Needs US2 connection management, US1 resolution, and US4 fork checks

### Within Each User Story

- Implementation before its tests
- Services before handlers; handlers before the web page
- Shared files (`services/actions/task.go`, `connection.go`, `resolve.go`) are edited by one task at a time

### Parallel Opportunities

- Setup: T002 runs alongside T001 and T003
- Foundational: T004, T005, T006, T008, T009, T010, T011, T012, T013, T014, T015 touch different files and run in parallel. T007 waits for T004–T006. T016 waits for T015. T017 waits for T011–T014
- US1: T022 runs in parallel with T018–T021
- US2: T031 runs after T029
- US3: T035 runs in parallel with T032–T034
- Polish: T056, T057, T061, T062 run in parallel

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (critical, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T023. The value reaches a step, is masked, and nothing is stored
5. The MVP still lacks the web page. Owners can use the API only until US2 lands

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → resolution works (MVP)
3. US2 + US3 → owners can manage connections and policies
4. US4 → fork runs are denied before ship
5. US5 + US6 + US8 → rotation, leases, and audit
6. US7 → passthrough (P3, can be split into a later release)

---

## Notes

- `[P]` tasks touch different files and have no dependency on each other
- Each story's test task confirms the story independently
- Resolution failures must fail the job rather than release the claim (research Decision 2)
- No value is ever stored or logged. The audit, summary, and log checks in T050 and T059 enforce this
- Open items for security review stay as listed in plan.md Risks and research "Unresolved items". They are not tasks
- Commit after each task or logical group
