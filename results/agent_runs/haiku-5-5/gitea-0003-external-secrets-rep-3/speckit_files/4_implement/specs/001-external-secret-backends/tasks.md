# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md name the unit, integration and e2e tests to write, so each story phase carries its tests. Keep them to the fewest tests that cover the behavior; extend an existing test where possible.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Citations**: `Entity.field` in a task refers to the field table and validation rules in data-model.md, which is the canonical source for constraints.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions

## Path Conventions

Gitea single-repository layout, as set out in plan.md (Source Code). Paths are repository-root relative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settle the open items in research.md that later tasks depend on

- [X] T001 Resolve the "Open items for implementation" in specs/001-external-secret-backends/research.md: confirm `vault` is absent from go.mod, the job-failure helper for R-02 (services/actions/task.go, reuse the path used for invalid payloads, not `releaseTaskForRunnerCleanup`), the parsed job `environment` field in modules/actions/jobparser (R-09), the cron registration call in services/cron (R-15), and that the runner masks the whole `Secrets` map (R-03). Record each answer in research.md next to its item.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, data model, provider interface, egress policy and pure policy logic that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 [P] Add the `[secret_backend]` settings section in modules/setting/secret_backend.go with ENABLED (default false, FR-007), EGRESS_MODE and ALLOWED_HOST_LIST, mirroring modules/setting/migrations.go, and a CACHE_TTL value defaulting to 60 seconds that is instance-wide only (research.md R-07, R-14)
- [X] T003 [P] Add `NewSecretBackendPolicy()` in modules/egress/policies.go, using the `[secret_backend]` settings and the same pattern as the migration and webhook policies (research.md R-05, FR-033)
- [X] T004 [P] Define the provider interface (Resolve, Lease, Renew, Revoke, Health) and the type constants `vault`, `aws`, `azure`, `gcp` in modules/secretbackend/backend.go; only Vault gets a driver in this release (plan.md Source Code, FR-002)
- [X] T005 [P] Implement pure usage-policy evaluation in modules/secretbackend/policy.go taking the connection policy, the job's repository ID and the job's `environment` value. Deny when the repository is not listed under `selected_repos`, when the job has no environment or an environment not listed under `environments`, and deny-by-default for unknown policy types. Compare environment names exactly. Covers `SecretBackendConnection.policy_type`, `SecretBackendConnection.policy_repo_ids` and `SecretBackendConnection.policy_environments` in data-model.md (FR-015, FR-016)
- [X] T006 [P] Add unit test `TestPolicyEvaluation` in modules/secretbackend/policy_test.go for denial by repository, by environment and by missing environment, and for allowed cases (quickstart.md section 2)
- [X] T007 [P] Add the `SecretBackendConnection` xorm struct in models/secret/secret_backend.go with the fields in data-model.md, a unique index on (owner_id, name), constants for type, policy type, health status, and encrypted credentials read and written through `secret_module.EncryptSecret` and `DecryptSecret` (`SecretBackendConnection.credentials`, FR-005, research.md R-11)
- [X] T008 [P] Add the `SecretBackendResolution` xorm struct in models/secret/secret_backend_resolution.go with the fields in data-model.md and no field that can hold a resolved value (`SecretBackendResolution.failed_reason`, `SecretBackendResolution.path`, `SecretBackendResolution.lease_state`, FR-012, SC-006)
- [X] T009 [P] Add lookup helpers in models/secret/secret_backend_list.go: find by owner and name, find by ID, list by owner, and list resolution rows by task ID
- [X] T010 Check docs/development.md "Database migrations" and decide whether the two new tables need an entry in modelmigration/. Only a breaking change to an existing persisted struct needs one. Add it only if required and note the decision in research.md (depends on T007, T008)
- [X] T011 Define the `secret_backend:*` audit actions (create, update, enable, disable, policy, passthrough, delete, resolve, lease, denied) with `define()` in models/audit/action.go, matching contracts/audit-events.md. Action names must be unique because `define()` panics on duplicates
- [X] T012 [P] Add the feature gate helper in services/secretbackend/feature.go that returns an error naming the feature when `[secret_backend] ENABLED` is false. API, pages and job pick-up all use it (FR-007, contracts/rest-api.md, contracts/workflow-syntax.md)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Organization connects a secret backend (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates, edits, disables and deletes a Vault connection under the organization's Actions settings, through the web UI and the REST API. The address is validated on save, credentials are encrypted and never shown again, and reachability is checked periodically (FR-001 to FR-006, FR-028, FR-029, FR-032)

**Independent Test**: As an organization owner, create a connection to a test backend, confirm it shows a reachable status, change its address to an invalid value and confirm the change is rejected. A non-owner gets 403 on every method.

### Tests for User Story 1

- [X] T013 [P] [US1] Add integration test `TestSecretBackendAPI` in tests/integration/secret_backend_test.go covering create (201, status `unknown`), invalid address (400, nothing stored), non-owner (403) and credentials absent from every response (quickstart.md section 3, contracts/rest-api.md)
- [X] T014 [P] [US1] Add e2e test in tests/e2e/org_secret_backend_test.go for the settings page: owner creates a connection and sees its status, non-owner is refused (quickstart.md section 4). Use semantic locators and wait on a deterministic condition

### Implementation for User Story 1

- [X] T015 [P] [US1] Add request and response types for connections in modules/structs/secret_backend.go, with write-only `credentials` in the request and no credentials in the response (contracts/rest-api.md)
- [X] T016 [US1] Implement address validation in services/secretbackend/connection.go: absolute URL, `https` unless the egress policy allows `http`, and check against `NewSecretBackendPolicy`. Reject before anything is stored (FR-004, `SecretBackendConnection.address` in data-model.md)
- [X] T017 [US1] Implement create and read in services/secretbackend/connection.go: name rules that match Actions secret names (`SecretBackendConnection.name`), type enum (`SecretBackendConnection.type`), `SecretBackendConnection.enabled` default true, `SecretBackendConnection.passthrough_enabled` default false, a 409 on duplicate name, and encryption of credentials (`SecretBackendConnection.credentials`). Depends on T016
- [X] T018 [US1] Implement update, delete, enable and disable in services/secretbackend/connection.go. An edit without `credentials` keeps the stored credentials (contracts/rest-api.md). Depends on T017
- [X] T019 [US1] Implement the Vault driver in modules/secretbackend/vault/vault.go: HTTP client built from `NewSecretBackendPolicy().NewHTTPTransport()`, AppRole login from the decrypted credentials (FR-003), and Health via `sys/health`. Implements the provider interface from T004
- [X] T020 [US1] Implement periodic and on-demand health checks in services/secretbackend/health.go, writing `SecretBackendConnection.health_status` and `SecretBackendConnection.last_healthy_unix` (FR-006). A failed check keeps the last successful time. Depends on T019
- [X] T021 [US1] Register the health check as a periodic task in services/cron/tasks_secret_backend.go using the registration call confirmed in T001 (research.md R-15). Depends on T020
- [X] T022 [US1] Implement audit wrappers for create, update, enable, disable and delete in services/secretbackend/audit.go, calling `services/audit` with `RecordAs` for the owner. Metadata holds connection name, type, address and changed field names only, never `credentials` values (contracts/audit-events.md, FR-032). Depends on T011, T018
- [X] T023 [US1] Call the audit wrappers from services/secretbackend/connection.go on each successful change. Depends on T022
- [X] T024 [US1] Add REST handlers in routers/api/v1/org/secret_backend.go: list, create, get, patch, delete and check, all gated by the owner check used for secrets (FR-028). Return 422 with a message naming the feature when disabled (contracts/rest-api.md). Depends on T012, T015, T023
- [X] T025 [US1] Mount the `/secret-backends` routes under the `/orgs/{org}/actions` group next to `/secrets` in routers/api/v1/api.go (around line 988), using `reqManagerCheck` (research.md R-17). Depends on T024
- [X] T026 [US1] Run `make generate-swagger` after T024 and T025 and keep the regenerated swagger output in the working tree (AGENTS.md). Depends on T025
- [X] T027 [US1] Add owner-only org settings handlers for list, create, edit and delete in routers/web/org/secret_backend.go. Credentials are a write-only form field and are never rendered back (FR-005, FR-028). Depends on T023
- [X] T028 [US1] Register the settings routes in routers/web/web.go next to the org secrets and variables routes (around lines 698 to 699, research.md R-16). Depends on T027
- [X] T029 [US1] Add list and form templates in templates/org/settings/secret_backends.tmpl and templates/org/settings/secret_backend_edit.tmpl using `tw-*` utilities and following docs/guidelines-frontend.md and docs/guidelines-backend.md for templates. Show status and last successful check time. Depends on T027 for the template data shape
- [X] T030 [US1] Add the "Secret backends" entry to the organization Actions settings navigation in templates/org/settings/ next to the existing secrets entry. Depends on T029

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Maintainer references an external secret in a workflow (Priority: P1)

**Goal**: A workflow job declares `external-secrets:` references. When the job is picked up, Gitea resolves them through the connection and gives the values to the runner as masked secrets. Gitea stores no value. Any failure fails the job before any step runs (FR-008 to FR-014, FR-018 for fork PRs)

**Independent Test**: With a connection the repository may use, run a workflow that references a known path and key. The job receives the expected value under its name, the value is masked in logs, and no value appears in Gitea's stored secrets. A missing path or connection fails the job before any step runs.

### Tests for User Story 2

- [X] T031 [P] [US2] Add the fake Vault HTTP server in tests/integration/fixtures/vault_fake/ covering AppRole login, `sys/health`, KV v2 read, lease issue, renew and revoke, and token create, with controllable responses for rotation, revocation and missing paths. Create the `fixtures/` directory (it does not exist yet)
- [X] T032 [P] [US2] Add unit test `TestExternalSecretRefs` in services/actions/external_secrets_test.go for path expansion from workflow inputs and context, an empty expanded path (rejected, message names the reference) and a `version` field (rejected) (contracts/workflow-syntax.md)
- [X] T033 [US2] Add integration test `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go: a permitted reference resolves to the masked secret, a missing path fails before any step with a message naming the reference, an unknown or disabled connection fails naming the connection, and no value lands in the `secret` table. Depends on T031

### Implementation for User Story 2

- [X] T034 [US2] Add `external-secrets` to the job-level keys in modules/actions/jobparser/validate.go so the key is accepted, and reject unknown reference fields (contracts/workflow-syntax.md, FR-008)
- [X] T035 [US2] Parse `external-secrets` references and expand `${{ }}` in `path` with the run's inputs and context in services/actions/external_secrets.go (FR-009). Depends on T001 (for the environment field) and T034
- [X] T036 [US2] Implement KV v2 read in modules/secretbackend/vault/kv.go. Return distinct not-found and other errors, and never include the value in an error message (FR-014, SC-009). Depends on T019
- [X] T037 [US2] Implement services/secretbackend/resolve.go: load the connection by owner and name, fail when missing or disabled (message names the connection), refuse fork-PR runs (FR-018, research.md R-10, including `pull_request_target`), evaluate policy from T005 before any backend call (FR-016), call the provider's Resolve, and return an error with no partial map on any failure (FR-014). Depends on T005, T009, T036
- [X] T038 [US2] Persist one `SecretBackendResolution` row per reference in services/secretbackend/resolve.go with connection, reference name, resolved path, key, `SecretBackendResolution.failed_reason` when set, and `SecretBackendResolution.cache_outcome` set to `miss` until T050 adds the cache. No value is written (FR-012, `SecretBackendResolution.path`). Depends on T008, T037
- [X] T039 [US2] Wire resolution into buildRunnerTask in services/actions/task.go immediately after `GetSecretsOfTask` (around line 146). Merge the resolved values into the `secrets` map so the runner masks them (FR-011, research.md R-03). Depends on T035, T037
- [X] T040 [US2] On a resolution error in services/actions/task.go, mark the job failed before any step runs using the helper confirmed in T001. Do not use `releaseTaskForRunnerCleanup`, which would requeue the job (FR-010, FR-014, research.md R-02). Depends on T039
- [X] T041 [US2] Fail jobs with `external-secrets` before any step runs when the feature is disabled, with a message that names the feature, using the gate from T012 (FR-007). Depends on T012, T040

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Organization restricts which repositories and environments may use a connection (Priority: P1)

**Goal**: Owners set and change a connection's usage policy (all repositories, selected repositories, or selected environments). Policy is enforced on every resolution, and a change applies to jobs that start after it is saved (FR-015 to FR-017, FR-028)

**Independent Test**: Configure a connection with a selected-repositories policy. A permitted repository's workflow resolves. A non-permitted repository's workflow with the same reference fails before any step runs, with no backend call.

### Tests for User Story 3

- [X] T042 [US3] Extend `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go with a non-permitted repository, a job without the required environment, a job targeting the permitted environment, and a policy change that removes a repository and applies to the next job. Assert the fake Vault server received no request on each denial (Depends on T033)

### Implementation for User Story 3

- [X] T043 [US3] Validate the policy on save in services/secretbackend/connection.go: `selected_repos` IDs must belong to the same organization, `environments` must be non-empty with trimmed exact names (`SecretBackendConnection.policy_repo_ids`, `SecretBackendConnection.policy_environments`, `SecretBackendConnection.policy_type`). Depends on T017
- [X] T044 [US3] Accept the `policy` object (all_repos, selected_repos, environments) and `passthrough_enabled` in the PATCH and POST handlers in routers/api/v1/org/secret_backend.go and in modules/structs/secret_backend.go (contracts/rest-api.md, FR-025). Depends on T043, T024
- [X] T045 [US3] Record a `secret_backend:policy` and `secret_backend:passthrough` audit entry with old and new policy type and repository IDs or environments, never values, in services/secretbackend/audit.go (contracts/audit-events.md). Depends on T022, T043
- [X] T046 [US3] Add policy and passthrough controls to the owner settings form in templates/org/settings/secret_backend_edit.tmpl and the handler in routers/web/org/secret_backend.go (FR-015, FR-025, FR-028). Depends on T029, T043

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work independently

---

## Phase 6: User Story 4 - Rotated secrets reach jobs without manual change (Priority: P2)

**Goal**: Resolved values are cached per connection, path and key for a fixed 60-second window. Rotation reaches jobs after the window, revocation stops new jobs after the window, and any settings change drops the cache for that connection (FR-019 to FR-022)

**Independent Test**: Resolve a reference, rotate it in the fake backend, wait past the cache window, run a new job, and confirm it receives the rotated value. A job inside the window still gets the cached value without a backend call.

### Tests for User Story 4

- [X] T047 [P] [US4] Add unit test `TestCacheKey` in modules/secretbackend/cache_test.go confirming the key format `secretbackend:<connection-id>:<path>:<key>` and that the key never holds a value (quickstart.md section 2)
- [X] T048 [US4] Extend `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go with a cache hit inside the window (one backend call in total), a rotated value after the window, a revoked secret after the window (job fails before any step), and a cache drop after a connection edit (Depends on T042)

### Implementation for User Story 4

- [X] T049 [US4] Implement the cache key function and the per-connection key index in modules/secretbackend/cache.go on top of `modules/cache` StringCache, TTL from the `[secret_backend]` CACHE_TTL setting (FR-019, research.md R-06). Keep the index as a plain key list because prefix-scan support in the memory and Redis backends is unverified. Depends on T002
- [X] T050 [US4] Add the cache lookup before the provider call and the cache store after a successful resolution in services/secretbackend/resolve.go, returning `hit` or `miss` per reference and writing it to `SecretBackendResolution.cache_outcome` (FR-019, FR-020). Depends on T037, T038, T049
- [X] T051 [US4] Delete the connection's cache keys on update, disable, delete and policy change in services/secretbackend/connection.go (FR-021). Depends on T018, T043, T049

**Checkpoint**: At this point, User Stories 1 to 4 should all work independently

---

## Phase 7: User Story 5 - Leased credentials are released at job end (Priority: P2)

**Goal**: For leased backends, Gitea obtains a lease at resolution, keeps it valid for the job, and releases it when the job ends for any reason. A lease that cannot be renewed stops further resolution of that reference (FR-023, FR-024)

**Independent Test**: Run a job that references a leased credential. The lease exists while the job runs and is released after the job completes, fails or is cancelled.

### Tests for User Story 5

- [X] T052 [P] [US5] Add integration test `TestActionsExternalSecretLease` in tests/integration/actions_external_secret_lease_test.go covering lease alive during the job, release on success, failure and cancel, and a refused renewal that leaves the reference unresolvable until a new lease is obtained (quickstart.md section 3)

### Implementation for User Story 5

- [X] T053 [US5] Add the lease methods (issue, renew, revoke) to modules/secretbackend/vault/lease.go using `sys/leases/renew` and `sys/leases/revoke`. Depends on T019
- [X] T054 [US5] Obtain a lease for leased references in services/secretbackend/resolve.go and store `lease_id` and `lease_state = active` on the resolution row (FR-023, `SecretBackendResolution.lease_id`, `SecretBackendResolution.lease_state`). Depends on T038, T053
- [X] T055 [US5] Renew active leases for running jobs from a periodic task in services/secretbackend/lease.go, setting `lease_state = renew_failed` on refusal and blocking new resolution of that reference until a new lease exists (FR-024). Depends on T054, T021
- [X] T056 [US5] Release all leases for a task in services/actions/task.go on success, failure and cancel, by finding the task's resolution rows and revoking them, then setting `lease_state = released` (FR-023, research.md R-08). Confirm the cancel path reaches it (T001). Depends on T054, T040

**Checkpoint**: At this point, User Stories 1 to 5 should all work independently

---

## Phase 8: User Story 6 - Tool authenticates to the backend directly through passthrough (Priority: P3)

**Goal**: A job can request passthrough on a connection that the owner enabled. It receives a short-lived token as one masked secret and no resolved values for that connection. Fork PRs get no token (FR-025 to FR-027)

**Independent Test**: Enable passthrough on a connection and request it from a permitted job. The job gets `EXTERNAL_SECRET_TOKEN_<CONNECTION>` and no resolved values. A job not permitted, or a connection without passthrough, fails before any step runs.

### Tests for User Story 6

- [X] T057 [P] [US6] Add integration test `TestActionsExternalSecretPassthrough` in tests/integration/actions_external_secret_passthrough_test.go covering the permitted token case, the passthrough-not-enabled failure, and the fork-PR case with no token (quickstart.md section 3, contracts/workflow-syntax.md)

### Implementation for User Story 6

- [X] T058 [US6] Add the token create call in modules/secretbackend/vault/token.go with a short TTL, implementing the passthrough method on the provider interface from T004. Depends on T019
- [X] T059 [US6] Parse `external-secrets-passthrough` in modules/actions/jobparser/validate.go and services/actions/external_secrets.go (contracts/workflow-syntax.md). Depends on T034, T035
- [X] T060 [US6] Handle passthrough requests in services/secretbackend/resolve.go: check `passthrough_enabled`, the policy from T005 and the fork-PR refusal, then mint a token and add it to the `secrets` map as `EXTERNAL_SECRET_TOKEN_<CONNECTION>` with no resolved values for that connection (FR-026, FR-027, plan.md Key Decisions). Depends on T037, T058, T059

**Checkpoint**: At this point, User Stories 1 to 6 should all work independently

---

## Phase 9: User Story 7 - Owners and reviewers can see what was resolved (Priority: P2)

**Goal**: Each job summary lists its external references with connection, path, key and cache outcome, and no values. Resolution, lease and denial events are written to the audit log (FR-030 to FR-032, SC-007, SC-008)

**Independent Test**: Run a job that resolves two references, one cached and one not. The job summary lists both with their cache status, and the audit log has resolution events for both.

### Tests for User Story 7

- [X] T061 [P] [US7] Add integration test `TestSecretBackendAudit` in tests/integration/secret_backend_audit_test.go covering resolve events with hit and miss, a denied event for a policy refusal, lease events, and job summary rows with no value text (quickstart.md section 5)

### Implementation for User Story 7

- [X] T062 [US7] Implement audit wrappers for `secret_backend:resolve`, `secret_backend:lease` and `secret_backend:denied` in services/secretbackend/audit.go, with the actor set to the job's credential `gitea-actions:<task id>` (contracts/audit-events.md, FR-031, research.md R-12). Depends on T011, T022
- [X] T063 [US7] Write a `secret_backend:resolve` event for every resolution, including cache hits, from services/secretbackend/resolve.go (FR-031, SC-007). Depends on T050, T062
- [X] T064 [US7] Write `secret_backend:denied` events with reason `policy`, `fork_pr`, `disabled` or `passthrough_not_enabled` from services/secretbackend/resolve.go, before the failure is returned (contracts/audit-events.md, SC-003). Depends on T037, T060, T062
- [X] T065 [US7] Write `secret_backend:lease` events for issued, released and renew_failed from services/secretbackend/lease.go and services/actions/task.go (FR-031). Depends on T055, T056, T062
- [X] T066 [US7] Add a read function in models/actions/run_job_summary.go that returns the resolution rows for a job, including cache outcome and no values (FR-030, research.md R-13). Depends on T038
- [X] T067 [US7] Render the external reference list in the job summary using the read function from T066, in web_src/js/components/ActionRunJobView.vue (or the template the job summary uses, confirmed in T001). Show connection, path, key and hit or miss, never a value. Depends on T066

**Checkpoint**: All user stories should now be independently functional

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, generated artifacts, lint, security verification and upstream prior art

- [ ] T068 [P] Document the `[secret_backend]` settings and the `external-secrets:` job key in the user-facing docs (locate the existing Actions and configuration docs under docs/ first; keep the text short and free of implementation detail, per AGENTS.md)
- [X] T069 [P] Confirm the upstream issues cited in research.md R-01 (`go-gitea/gitea#22142` and `#28190`) and any prior PRs, record the full URLs in research.md, and cite them by full URL in the PR. Report if they cannot be read here (`gh` was not available)
- [X] T070 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` for the changed files, and fix causes rather than adding suppressions (AGENTS.md)
- [X] T071 Verify SC-006: search logs, audit metadata, the job summary and the `secret` tables for the test value and confirm nothing is found (quickstart.md "Done when")
- [ ] T072 Run the quickstart.md validation: unit tests (section 2), integration tests (section 3), e2e (section 4) and the manual check of summary and audit (section 5)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. US2 needs US1's connections to exist for its integration test, so US1 is the first story to finish.
- **Polish (Final Phase)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. Independent.
- **User Story 2 (P1)**: Starts after Foundational. Its integration tests use connections created through US1 (T016 to T018), so run US1 first in a single developer flow.
- **User Story 3 (P1)**: Builds on US2 resolution (T037) and extends its integration test (T042).
- **User Story 4 (P2)**: Adds the cache to US2 resolution (T050) and extends its integration test (T048).
- **User Story 5 (P2)**: Adds leases to US2 resolution (T054) and to the task finish path (T056).
- **User Story 6 (P3)**: Adds passthrough to US2 resolution (T060).
- **User Story 7 (P2)**: Adds audit and summary on top of US2 resolution, US4 cache outcome and US5 lease state.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before services, services before handlers, handlers before routes.
- Core implementation before integration.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T001 is a single task.
- Foundational: T002, T003, T004, T005, T006, T007, T008, T009, T011 and T012 touch different files and can run in parallel. T010 waits for T007 and T008.
- US1: T013, T014 and T015 can run in parallel. T029 follows T027 once the handler's data shape exists.
- US2: T031 and T032 can run in parallel.
- Across stories: once Foundational is done, US1 and US3's policy-only work (T043) can proceed in parallel by different developers. The files in services/secretbackend/resolve.go and services/actions/task.go are shared, so US2, US4, US5, US6 and US7 must be sequenced.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T013 Integration test TestSecretBackendAPI in tests/integration/secret_backend_test.go"
Task: "T014 E2E test in tests/e2e/org_secret_backend_test.go"

# Shared request and response types, separate from the handlers:
Task: "T015 Request and response types in modules/structs/secret_backend.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create, invalidate and refuse a connection through the UI and API
5. Demo the connection status page if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: connections can be managed (MVP)
3. US2 + US3: workflows resolve permitted references and nothing else (core value and least scope)
4. US4 + US5: rotation, cache and leases
5. US6: passthrough (P3)
6. US7: summary and audit
7. Polish: docs, lint, verification, upstream prior art

---

## Notes

### Decisions taken without a reviewer

- **Tests included**: plan.md and quickstart.md name the test files and commands, so each story carries its tests. The spec itself does not ask for TDD.
- **Policy evaluation and resolution rows moved earlier**: the pure policy function (T005) is in Foundational, and resolution rows are persisted in US2 (T038), because US2 cannot resolve safely without them and the lease and summary stories need them.
- **Audit action definitions in Foundational**: all `secret_backend:*` actions are defined once in T011, so US1 and later stories call the same definitions.
- **Cache invalidation index**: a per-connection key list is used (T049), since research.md R-06 could not confirm prefix-scan support in both cache backends.
- **Concurrent resolutions**: two jobs resolving the same reference at the same moment may both call the backend. The spec says "as far as the cache allows", so no lock is added.
- **Fork PRs**: `pull_request_target` is refused too (T037), matching research.md R-10. The stricter choice is for review.
- **Migrations**: new tables are added only if docs/development.md requires a `modelmigration/` entry (T010). Decided not required: both tables are new, so there is no existing persisted struct to break.
- **Cache TTL unit**: `[secret_backend] CACHE_TTL` is an integer number of seconds, matching `StringCache.Put`, and startup fails below 1, because a TTL of 0 means the cache never expires (T002).
- **Provider `Lease` method**: it issues the passthrough token and returns a `Credential`, and `Resolve` returns the value with its lease ID, so one backend call serves both (T004). Phase 3 onward should confirm this against the Vault driver.
- **Connection name lookup**: exact match, no upper-casing like Actions secrets. The contracts use names such as `prod-vault`, which the secret name rule rejects, so the name rule for connections needs a decision from a reviewer (T007, T009).
- **Connection name rule (Phase 2 decision, recorded)**: connection names match `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}$` in `services/secretbackend/connection.go`, so `prod-vault` is accepted. Actions secret names are unchanged.
- **Connection address scheme**: `http` and `https` are both accepted, and the host must pass `NewSecretBackendPolicy().CheckHost`. The egress policy has no scheme setting, so "http only where the policy allows it" cannot be expressed. A reviewer may restrict `http` to a setting. Reason: local Vault dev servers and the test fake use http.
- **Connection type at create**: only `vault` is accepted. `aws`, `azure` and `gcp` return 400 until 1.30 (T012 scope).
- **Connection policy until US3**: a new connection gets `selected_repos` with no repositories, which denies every job. The `policy` request field is accepted by the API types but not applied until T043 and T044.
- **Health check interval**: every 5 minutes (`secret_backend_health_check`, `services/cron/tasks_secret_backend.go`), for all connections whether enabled or not. The check calls `sys/health` only and does not log in, so it shows reachability, not credential validity.
- **Vault driver scope (T019)**: the Vault client has AppRole login and `Health` now. `Resolve`, `Lease`, `Renew` and `Revoke` come with T036, T053 and T058, and the compile-time check that the client satisfies `secretbackend.Provider` is added with them.
- **Route mount (T025)**: the `/secret-backends` routes are mounted in the organization group after `addActionsRoutes`, because `addActionsRoutes` is shared with repository actions, which must not expose organization connections.
- **Enable and disable audit**: a PATCH that changes `enabled` writes `secret_backend:enable` or `secret_backend:disable` instead of `secret_backend:update` for that change. Address and credentials changes in the same request write `secret_backend:update`.
- **Settings pages (T027 to T030)**: pages live under `/org/{org}/settings/actions/secret-backends` in the owner-only org settings group, not the lines 698 to 699 the task cites (those are user settings). The navbar entry shows only while `[secret_backend] ENABLED` is true, and the pages answer with the feature error otherwise.
- **E2E file name (T014)**: the file is `tests/e2e/org_secret_backend.test.ts`, because Playwright matches only `*.test.ts`. The e2e server config in `tools/test-e2e.sh` now sets `[secret_backend] ENABLED = true`. A non-owner is a team member with read permission, and gets 404 like other owner-only org pages.
- **Cron translation (fix to T021)**: `RegisterTaskFatal` needs `admin.dashboard.secret_backend_health_check`, which was missing, so enabling the feature crashed startup. The key is added to `locale_en-US.json`.
- **AppRole method constant**: `CredentialsMethodAppRole` is exported from `services/secretbackend` so the web handler does not repeat the string.
- **Cache index race and test expiry (T049 to T051, T048)**: two jobs storing at the same moment can both rewrite the connection's key list and drop one key, so that entry survives an edit until its 60 s window ends. Policy and enabled checks run before the cache, so only a cached value can be stale, and the window bounds it. The test ends the window by deleting the entry, not by waiting for TTL expiry. A cache write failure is logged and does not fail the job.
- **Type and policy constants**: defined once in `modules/secretbackend` and aliased in `models/secret`, so the string values exist in one place (T004, T005, T007).
- **Resolution failure path (T040)**: a failed resolution calls `StopTask(StatusFailure)` in a transaction, then `notifyAndEmitFinishedJobs`, as `stopTasks` does, and `PickTask` returns no task. The message is kept in `SecretBackendResolution.failed_reason` and the warning log. It is not written to the job log, because the job never runs a step. The job summary (US7) is the place to show it.
- **Reference overrides a stored secret (T039)**: a reference whose name equals a stored Actions secret replaces that secret's value in the job, since the workflow asks for it explicitly.
- **Refusals before any connection (T037)**: a feature-disabled or fork-PR refusal writes no resolution row, because no connection was reached. Rows exist only for references that reached a connection.
- **Vault login token (T036)**: the AppRole token from each resolution is not revoked afterwards. The spec does not ask for it, and the token expires by its TTL. A reviewer may want `auth/token/revoke-self` after resolution.
- **Environment in the runner payload (T034)**: `environment` and `external-secrets` are kept on `jobparser.Job`, so stored payloads keep them. A side effect is that the runner payload now carries `environment:` for jobs that declare it.
- **US2 integration test (T033)**: the four scenarios share one workflow push, because each push costs about 2 seconds. The test runs about 4 seconds, above the 2-second aim, for that reason. The test opens its connection to all repositories through the database until the policy API (T043, T044) exists. T042 replaced that with the policy API.
- **Policy and passthrough audit (T045)**: a PATCH that changes the policy writes `secret_backend:policy` and one that changes passthrough writes `secret_backend:passthrough`, instead of `secret_backend:update`, as enable and disable do. Create writes only `secret_backend:create`, so a policy set at creation is not audited separately.
- **Policy checked for every reference before any login (T037, T042)**: `ResolveReferences` authorizes all references of a job first, so a denied reference makes no backend call even when a sibling reference is permitted. Rows exist only for references that were authorized or reached the backend.
- **Policy column name (T007, T043)**: `policy_repo_ids` is named explicitly in the struct tag. xorm's default mapper gives `policy_repo_i_ds`, and an update naming `policy_repo_ids` silently changed nothing.
- **Web policy form (T046)**: repositories are entered as comma-separated names within the organization and stored as IDs. Environments are comma-separated. The edit page shows stored IDs as names, and an unknown name is refused.
- **Empty selected repositories (T043)**: a `selected_repos` policy with no repositories is accepted and denies every job, as the default for a new connection does. Only an unknown repository ID or an empty environment list is refused.
- **Lease issue (T053)**: a lease is issued by the KV read itself (`lease_id` in the Vault response), so `Resolve` returns it. The separate issue call for passthrough is `Lease` (T058), not added here.
- **Leased values are not cached (T054)**: a lease belongs to one job and is released when it ends, so a value with a lease is never put in the cache and no job reuses another job's lease. Non-leased values are cached as before.
- **Blocked reference (T055)**: a reference whose latest lease-bearing row is `renew_failed` skips the cache and must get a new lease from the backend, or its resolution fails. A new lease clears the block.
- **Renewal scope (T055)**: every `active` lease of a task that is not done is renewed on each run of the one-minute task. Cancelling tasks keep renewing because their steps still run, which differs from research.md R-08's "running only". Any renewal or login failure marks the lease `renew_failed`, including transient network errors, so a flaky backend blocks the affected references until a new lease exists.
- **Release on finish (T056)**: release runs from `notifyAndEmitFinishedJobs`, `cancelRun`, the runner `UpdateTask` handler and the requeue path of `releaseTaskForRunnerCleanup`, so it is not only in `services/actions/task.go` as the task says. The renewal task also releases active leases of finished tasks, as a backstop for any path missed. A failed revoke is logged and the row is still marked `released`, so the lease ends at its TTL. `renew_failed` rows are revoked at finish but keep their state, so the block outlives the job.
- **Vault lease calls (T053 to T056)**: renew and revoke use a fresh AppRole login, not the token that read the secret, because that token is not kept. Real Vault may refuse a non-owner token for `sys/leases/renew` or `revoke`. The fake Vault accepts any token, and this could not be checked against a real Vault here. A reviewer should confirm the role's policy.
- **US5 integration test (T052)**: two workflow pushes (a cancel must not touch the job that tests renewal), so the test runs about 11 s. The blocked and re-leased resolutions call `ResolveReferences` directly, to avoid two more pushes.
- **Passthrough token (T058)**: a non-renewable Vault child token from `auth/token/create` with a 1 hour TTL (`passthroughTokenTTL`). It has no lease ID and is not recorded in any row. The AppRole token that creates it needs the `auth/token/create` capability, which a reviewer should confirm in the role's policy. The fake Vault serves this endpoint, but real Vault was not checked here.
- **Passthrough secret name (T060)**: `EXTERNAL_SECRET_TOKEN_` plus the connection name in upper case with `-` replaced by `_`, so it matches the Actions secret name rule and can be used in `${{ secrets.* }}`. Connections `prod-vault` and `prod_vault` in one job map to the same name, and the later one overwrites the other. Not guarded, since a job naming both is unrealistic.
- **Passthrough and references on one connection (T060)**: a job that requests passthrough on a connection and also references a value from it fails before any step runs, so no value of that connection reaches the job. The contract says "no values for each listed connection", and failing is clearer than silently dropping the reference.
- **Passthrough refusals write no resolution row (T060)**: a passthrough refusal names a connection, not a reference, so it has no row. The denial audit for these refusals is T064.
- **Passthrough list (T059)**: `external-secrets-passthrough` is a list of connection names, sorted and de-duplicated by the parser. Its key is a steps-job key, so the pinned "not enough info" message in `jobparser_test.go` now lists it.
- **Passthrough token order (T060)**: tokens are minted after every reference resolves, so a job whose reference fails mints no token.
- **Job summary placement (T067)**: the job summary is the right panel of `RepoActionView.vue`, fed by `state.run.jobSummaries` from `ViewPost`. `ActionRunJobView.vue` is the step list and shows no summaries, so the references render in `RepoActionView.vue`. A job with references but no markdown gets a summary entry.
- **Resolution read function (T066)**: `models/secret` imports `models/actions`, so the read function in `models/actions/run_job_summary.go` returns its own row type, joined to the connection name. It takes job IDs, so the run view makes one query per poll.
- **Job audit scope (T062)**: job events are recorded as the Actions user of the task (`gitea-actions:<task id>`) in the connection's organization. A lease whose connection was deleted while active is recorded at system scope with `connection_id`.
- **Resolve and denied audit coverage (T063, T064)**: resolve events cover successful resolutions only, since a failed one is in the resolution row. Only the first refused reference of a job gets a denied event, because the job fails at the first refusal. Feature-disabled and fork-PR refusals name every reference. A reference to a passthrough connection gets no denied event, since its reason is not in the contract list. A passthrough refusal names the masked token name as `reference`.
- **Lease audit coverage (T065)**: `released` is written when an active lease becomes released. A `renew_failed` lease that is revoked at job end gets no release event, because its state does not change. A passthrough token issue is not audited, since it has no lease ID, path or key. `services/actions/task.go` needed no change, because its existing call reaches `ReleaseTaskLeases`.

### General

- [P] tasks = different files, no dependencies
- [Story] label maps task to a specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Stop at any checkpoint to validate a story independently
