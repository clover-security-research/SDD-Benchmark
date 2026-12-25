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

- [ ] T001 Resolve the "Open items for implementation" in specs/001-external-secret-backends/research.md: confirm `vault` is absent from go.mod, the job-failure helper for R-02 (services/actions/task.go, reuse the path used for invalid payloads, not `releaseTaskForRunnerCleanup`), the parsed job `environment` field in modules/actions/jobparser (R-09), the cron registration call in services/cron (R-15), and that the runner masks the whole `Secrets` map (R-03). Record each answer in research.md next to its item.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, data model, provider interface, egress policy and pure policy logic that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T002 [P] Add the `[secret_backend]` settings section in modules/setting/secret_backend.go with ENABLED (default false, FR-007), EGRESS_MODE and ALLOWED_HOST_LIST, mirroring modules/setting/migrations.go, and a CACHE_TTL value defaulting to 60 seconds that is instance-wide only (research.md R-07, R-14)
- [ ] T003 [P] Add `NewSecretBackendPolicy()` in modules/egress/policies.go, using the `[secret_backend]` settings and the same pattern as the migration and webhook policies (research.md R-05, FR-033)
- [ ] T004 [P] Define the provider interface (Resolve, Lease, Renew, Revoke, Health) and the type constants `vault`, `aws`, `azure`, `gcp` in modules/secretbackend/backend.go; only Vault gets a driver in this release (plan.md Source Code, FR-002)
- [ ] T005 [P] Implement pure usage-policy evaluation in modules/secretbackend/policy.go taking the connection policy, the job's repository ID and the job's `environment` value. Deny when the repository is not listed under `selected_repos`, when the job has no environment or an environment not listed under `environments`, and deny-by-default for unknown policy types. Compare environment names exactly. Covers `SecretBackendConnection.policy_type`, `SecretBackendConnection.policy_repo_ids` and `SecretBackendConnection.policy_environments` in data-model.md (FR-015, FR-016)
- [ ] T006 [P] Add unit test `TestPolicyEvaluation` in modules/secretbackend/policy_test.go for denial by repository, by environment and by missing environment, and for allowed cases (quickstart.md section 2)
- [ ] T007 [P] Add the `SecretBackendConnection` xorm struct in models/secret/secret_backend.go with the fields in data-model.md, a unique index on (owner_id, name), constants for type, policy type, health status, and encrypted credentials read and written through `secret_module.EncryptSecret` and `DecryptSecret` (`SecretBackendConnection.credentials`, FR-005, research.md R-11)
- [ ] T008 [P] Add the `SecretBackendResolution` xorm struct in models/secret/secret_backend_resolution.go with the fields in data-model.md and no field that can hold a resolved value (`SecretBackendResolution.failed_reason`, `SecretBackendResolution.path`, `SecretBackendResolution.lease_state`, FR-012, SC-006)
- [ ] T009 [P] Add lookup helpers in models/secret/secret_backend_list.go: find by owner and name, find by ID, list by owner, and list resolution rows by task ID
- [ ] T010 Check docs/development.md "Database migrations" and decide whether the two new tables need an entry in modelmigration/. Only a breaking change to an existing persisted struct needs one. Add it only if required and note the decision in research.md (depends on T007, T008)
- [ ] T011 Define the `secret_backend:*` audit actions (create, update, enable, disable, policy, passthrough, delete, resolve, lease, denied) with `define()` in models/audit/action.go, matching contracts/audit-events.md. Action names must be unique because `define()` panics on duplicates
- [ ] T012 [P] Add the feature gate helper in services/secretbackend/feature.go that returns an error naming the feature when `[secret_backend] ENABLED` is false. API, pages and job pick-up all use it (FR-007, contracts/rest-api.md, contracts/workflow-syntax.md)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Organization connects a secret backend (Priority: P1) 🎯 MVP

**Goal**: An organization owner creates, edits, disables and deletes a Vault connection under the organization's Actions settings, through the web UI and the REST API. The address is validated on save, credentials are encrypted and never shown again, and reachability is checked periodically (FR-001 to FR-006, FR-028, FR-029, FR-032)

**Independent Test**: As an organization owner, create a connection to a test backend, confirm it shows a reachable status, change its address to an invalid value and confirm the change is rejected. A non-owner gets 403 on every method.

### Tests for User Story 1

- [ ] T013 [P] [US1] Add integration test `TestSecretBackendAPI` in tests/integration/secret_backend_test.go covering create (201, status `unknown`), invalid address (400, nothing stored), non-owner (403) and credentials absent from every response (quickstart.md section 3, contracts/rest-api.md)
- [ ] T014 [P] [US1] Add e2e test in tests/e2e/org_secret_backend_test.go for the settings page: owner creates a connection and sees its status, non-owner is refused (quickstart.md section 4). Use semantic locators and wait on a deterministic condition

### Implementation for User Story 1

- [ ] T015 [P] [US1] Add request and response types for connections in modules/structs/secret_backend.go, with write-only `credentials` in the request and no credentials in the response (contracts/rest-api.md)
- [ ] T016 [US1] Implement address validation in services/secretbackend/connection.go: absolute URL, `https` unless the egress policy allows `http`, and check against `NewSecretBackendPolicy`. Reject before anything is stored (FR-004, `SecretBackendConnection.address` in data-model.md)
- [ ] T017 [US1] Implement create and read in services/secretbackend/connection.go: name rules that match Actions secret names (`SecretBackendConnection.name`), type enum (`SecretBackendConnection.type`), `SecretBackendConnection.enabled` default true, `SecretBackendConnection.passthrough_enabled` default false, a 409 on duplicate name, and encryption of credentials (`SecretBackendConnection.credentials`). Depends on T016
- [ ] T018 [US1] Implement update, delete, enable and disable in services/secretbackend/connection.go. An edit without `credentials` keeps the stored credentials (contracts/rest-api.md). Depends on T017
- [ ] T019 [US1] Implement the Vault driver in modules/secretbackend/vault/vault.go: HTTP client built from `NewSecretBackendPolicy().NewHTTPTransport()`, AppRole login from the decrypted credentials (FR-003), and Health via `sys/health`. Implements the provider interface from T004
- [ ] T020 [US1] Implement periodic and on-demand health checks in services/secretbackend/health.go, writing `SecretBackendConnection.health_status` and `SecretBackendConnection.last_healthy_unix` (FR-006). A failed check keeps the last successful time. Depends on T019
- [ ] T021 [US1] Register the health check as a periodic task in services/cron/tasks_secret_backend.go using the registration call confirmed in T001 (research.md R-15). Depends on T020
- [ ] T022 [US1] Implement audit wrappers for create, update, enable, disable and delete in services/secretbackend/audit.go, calling `services/audit` with `RecordAs` for the owner. Metadata holds connection name, type, address and changed field names only, never `credentials` values (contracts/audit-events.md, FR-032). Depends on T011, T018
- [ ] T023 [US1] Call the audit wrappers from services/secretbackend/connection.go on each successful change. Depends on T022
- [ ] T024 [US1] Add REST handlers in routers/api/v1/org/secret_backend.go: list, create, get, patch, delete and check, all gated by the owner check used for secrets (FR-028). Return 422 with a message naming the feature when disabled (contracts/rest-api.md). Depends on T012, T015, T023
- [ ] T025 [US1] Mount the `/secret-backends` routes under the `/orgs/{org}/actions` group next to `/secrets` in routers/api/v1/api.go (around line 988), using `reqManagerCheck` (research.md R-17). Depends on T024
- [ ] T026 [US1] Run `make generate-swagger` after T024 and T025 and keep the regenerated swagger output in the working tree (AGENTS.md). Depends on T025
- [ ] T027 [US1] Add owner-only org settings handlers for list, create, edit and delete in routers/web/org/secret_backend.go. Credentials are a write-only form field and are never rendered back (FR-005, FR-028). Depends on T023
- [ ] T028 [US1] Register the settings routes in routers/web/web.go next to the org secrets and variables routes (around lines 698 to 699, research.md R-16). Depends on T027
- [ ] T029 [US1] Add list and form templates in templates/org/settings/secret_backends.tmpl and templates/org/settings/secret_backend_edit.tmpl using `tw-*` utilities and following docs/guidelines-frontend.md and docs/guidelines-backend.md for templates. Show status and last successful check time. Depends on T027 for the template data shape
- [ ] T030 [US1] Add the "Secret backends" entry to the organization Actions settings navigation in templates/org/settings/ next to the existing secrets entry. Depends on T029

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Maintainer references an external secret in a workflow (Priority: P1)

**Goal**: A workflow job declares `external-secrets:` references. When the job is picked up, Gitea resolves them through the connection and gives the values to the runner as masked secrets. Gitea stores no value. Any failure fails the job before any step runs (FR-008 to FR-014, FR-018 for fork PRs)

**Independent Test**: With a connection the repository may use, run a workflow that references a known path and key. The job receives the expected value under its name, the value is masked in logs, and no value appears in Gitea's stored secrets. A missing path or connection fails the job before any step runs.

### Tests for User Story 2

- [ ] T031 [P] [US2] Add the fake Vault HTTP server in tests/integration/fixtures/vault_fake/ covering AppRole login, `sys/health`, KV v2 read, lease issue, renew and revoke, and token create, with controllable responses for rotation, revocation and missing paths. Create the `fixtures/` directory (it does not exist yet)
- [ ] T032 [P] [US2] Add unit test `TestExternalSecretRefs` in services/actions/external_secrets_test.go for path expansion from workflow inputs and context, an empty expanded path (rejected, message names the reference) and a `version` field (rejected) (contracts/workflow-syntax.md)
- [ ] T033 [US2] Add integration test `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go: a permitted reference resolves to the masked secret, a missing path fails before any step with a message naming the reference, an unknown or disabled connection fails naming the connection, and no value lands in the `secret` table. Depends on T031

### Implementation for User Story 2

- [ ] T034 [US2] Add `external-secrets` to the job-level keys in modules/actions/jobparser/validate.go so the key is accepted, and reject unknown reference fields (contracts/workflow-syntax.md, FR-008)
- [ ] T035 [US2] Parse `external-secrets` references and expand `${{ }}` in `path` with the run's inputs and context in services/actions/external_secrets.go (FR-009). Depends on T001 (for the environment field) and T034
- [ ] T036 [US2] Implement KV v2 read in modules/secretbackend/vault/kv.go. Return distinct not-found and other errors, and never include the value in an error message (FR-014, SC-009). Depends on T019
- [ ] T037 [US2] Implement services/secretbackend/resolve.go: load the connection by owner and name, fail when missing or disabled (message names the connection), refuse fork-PR runs (FR-018, research.md R-10, including `pull_request_target`), evaluate policy from T005 before any backend call (FR-016), call the provider's Resolve, and return an error with no partial map on any failure (FR-014). Depends on T005, T009, T036
- [ ] T038 [US2] Persist one `SecretBackendResolution` row per reference in services/secretbackend/resolve.go with connection, reference name, resolved path, key, `SecretBackendResolution.failed_reason` when set, and `SecretBackendResolution.cache_outcome` set to `miss` until T050 adds the cache. No value is written (FR-012, `SecretBackendResolution.path`). Depends on T008, T037
- [ ] T039 [US2] Wire resolution into buildRunnerTask in services/actions/task.go immediately after `GetSecretsOfTask` (around line 146). Merge the resolved values into the `secrets` map so the runner masks them (FR-011, research.md R-03). Depends on T035, T037
- [ ] T040 [US2] On a resolution error in services/actions/task.go, mark the job failed before any step runs using the helper confirmed in T001. Do not use `releaseTaskForRunnerCleanup`, which would requeue the job (FR-010, FR-014, research.md R-02). Depends on T039
- [ ] T041 [US2] Fail jobs with `external-secrets` before any step runs when the feature is disabled, with a message that names the feature, using the gate from T012 (FR-007). Depends on T012, T040

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Organization restricts which repositories and environments may use a connection (Priority: P1)

**Goal**: Owners set and change a connection's usage policy (all repositories, selected repositories, or selected environments). Policy is enforced on every resolution, and a change applies to jobs that start after it is saved (FR-015 to FR-017, FR-028)

**Independent Test**: Configure a connection with a selected-repositories policy. A permitted repository's workflow resolves. A non-permitted repository's workflow with the same reference fails before any step runs, with no backend call.

### Tests for User Story 3

- [ ] T042 [US3] Extend `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go with a non-permitted repository, a job without the required environment, a job targeting the permitted environment, and a policy change that removes a repository and applies to the next job. Assert the fake Vault server received no request on each denial (Depends on T033)

### Implementation for User Story 3

- [ ] T043 [US3] Validate the policy on save in services/secretbackend/connection.go: `selected_repos` IDs must belong to the same organization, `environments` must be non-empty with trimmed exact names (`SecretBackendConnection.policy_repo_ids`, `SecretBackendConnection.policy_environments`, `SecretBackendConnection.policy_type`). Depends on T017
- [ ] T044 [US3] Accept the `policy` object (all_repos, selected_repos, environments) and `passthrough_enabled` in the PATCH and POST handlers in routers/api/v1/org/secret_backend.go and in modules/structs/secret_backend.go (contracts/rest-api.md, FR-025). Depends on T043, T024
- [ ] T045 [US3] Record a `secret_backend:policy` and `secret_backend:passthrough` audit entry with old and new policy type and repository IDs or environments, never values, in services/secretbackend/audit.go (contracts/audit-events.md). Depends on T022, T043
- [ ] T046 [US3] Add policy and passthrough controls to the owner settings form in templates/org/settings/secret_backend_edit.tmpl and the handler in routers/web/org/secret_backend.go (FR-015, FR-025, FR-028). Depends on T029, T043

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work independently

---

## Phase 6: User Story 4 - Rotated secrets reach jobs without manual change (Priority: P2)

**Goal**: Resolved values are cached per connection, path and key for a fixed 60-second window. Rotation reaches jobs after the window, revocation stops new jobs after the window, and any settings change drops the cache for that connection (FR-019 to FR-022)

**Independent Test**: Resolve a reference, rotate it in the fake backend, wait past the cache window, run a new job, and confirm it receives the rotated value. A job inside the window still gets the cached value without a backend call.

### Tests for User Story 4

- [ ] T047 [P] [US4] Add unit test `TestCacheKey` in modules/secretbackend/cache_test.go confirming the key format `secretbackend:<connection-id>:<path>:<key>` and that the key never holds a value (quickstart.md section 2)
- [ ] T048 [US4] Extend `TestActionsExternalSecret` in tests/integration/actions_external_secret_test.go with a cache hit inside the window (one backend call in total), a rotated value after the window, a revoked secret after the window (job fails before any step), and a cache drop after a connection edit (Depends on T042)

### Implementation for User Story 4

- [ ] T049 [US4] Implement the cache key function and the per-connection key index in modules/secretbackend/cache.go on top of `modules/cache` StringCache, TTL from the `[secret_backend]` CACHE_TTL setting (FR-019, research.md R-06). Keep the index as a plain key list because prefix-scan support in the memory and Redis backends is unverified. Depends on T002
- [ ] T050 [US4] Add the cache lookup before the provider call and the cache store after a successful resolution in services/secretbackend/resolve.go, returning `hit` or `miss` per reference and writing it to `SecretBackendResolution.cache_outcome` (FR-019, FR-020). Depends on T037, T038, T049
- [ ] T051 [US4] Delete the connection's cache keys on update, disable, delete and policy change in services/secretbackend/connection.go (FR-021). Depends on T018, T043, T049

**Checkpoint**: At this point, User Stories 1 to 4 should all work independently

---

## Phase 7: User Story 5 - Leased credentials are released at job end (Priority: P2)

**Goal**: For leased backends, Gitea obtains a lease at resolution, keeps it valid for the job, and releases it when the job ends for any reason. A lease that cannot be renewed stops further resolution of that reference (FR-023, FR-024)

**Independent Test**: Run a job that references a leased credential. The lease exists while the job runs and is released after the job completes, fails or is cancelled.

### Tests for User Story 5

- [ ] T052 [P] [US5] Add integration test `TestActionsExternalSecretLease` in tests/integration/actions_external_secret_lease_test.go covering lease alive during the job, release on success, failure and cancel, and a refused renewal that leaves the reference unresolvable until a new lease is obtained (quickstart.md section 3)

### Implementation for User Story 5

- [ ] T053 [US5] Add the lease methods (issue, renew, revoke) to modules/secretbackend/vault/lease.go using `sys/leases/renew` and `sys/leases/revoke`. Depends on T019
- [ ] T054 [US5] Obtain a lease for leased references in services/secretbackend/resolve.go and store `lease_id` and `lease_state = active` on the resolution row (FR-023, `SecretBackendResolution.lease_id`, `SecretBackendResolution.lease_state`). Depends on T038, T053
- [ ] T055 [US5] Renew active leases for running jobs from a periodic task in services/secretbackend/lease.go, setting `lease_state = renew_failed` on refusal and blocking new resolution of that reference until a new lease exists (FR-024). Depends on T054, T021
- [ ] T056 [US5] Release all leases for a task in services/actions/task.go on success, failure and cancel, by finding the task's resolution rows and revoking them, then setting `lease_state = released` (FR-023, research.md R-08). Confirm the cancel path reaches it (T001). Depends on T054, T040

**Checkpoint**: At this point, User Stories 1 to 5 should all work independently

---

## Phase 8: User Story 6 - Tool authenticates to the backend directly through passthrough (Priority: P3)

**Goal**: A job can request passthrough on a connection that the owner enabled. It receives a short-lived token as one masked secret and no resolved values for that connection. Fork PRs get no token (FR-025 to FR-027)

**Independent Test**: Enable passthrough on a connection and request it from a permitted job. The job gets `EXTERNAL_SECRET_TOKEN_<CONNECTION>` and no resolved values. A job not permitted, or a connection without passthrough, fails before any step runs.

### Tests for User Story 6

- [ ] T057 [P] [US6] Add integration test `TestActionsExternalSecretPassthrough` in tests/integration/actions_external_secret_passthrough_test.go covering the permitted token case, the passthrough-not-enabled failure, and the fork-PR case with no token (quickstart.md section 3, contracts/workflow-syntax.md)

### Implementation for User Story 6

- [ ] T058 [US6] Add the token create call in modules/secretbackend/vault/token.go with a short TTL, implementing the passthrough method on the provider interface from T004. Depends on T019
- [ ] T059 [US6] Parse `external-secrets-passthrough` in modules/actions/jobparser/validate.go and services/actions/external_secrets.go (contracts/workflow-syntax.md). Depends on T034, T035
- [ ] T060 [US6] Handle passthrough requests in services/secretbackend/resolve.go: check `passthrough_enabled`, the policy from T005 and the fork-PR refusal, then mint a token and add it to the `secrets` map as `EXTERNAL_SECRET_TOKEN_<CONNECTION>` with no resolved values for that connection (FR-026, FR-027, plan.md Key Decisions). Depends on T037, T058, T059

**Checkpoint**: At this point, User Stories 1 to 6 should all work independently

---

## Phase 9: User Story 7 - Owners and reviewers can see what was resolved (Priority: P2)

**Goal**: Each job summary lists its external references with connection, path, key and cache outcome, and no values. Resolution, lease and denial events are written to the audit log (FR-030 to FR-032, SC-007, SC-008)

**Independent Test**: Run a job that resolves two references, one cached and one not. The job summary lists both with their cache status, and the audit log has resolution events for both.

### Tests for User Story 7

- [ ] T061 [P] [US7] Add integration test `TestSecretBackendAudit` in tests/integration/secret_backend_audit_test.go covering resolve events with hit and miss, a denied event for a policy refusal, lease events, and job summary rows with no value text (quickstart.md section 5)

### Implementation for User Story 7

- [ ] T062 [US7] Implement audit wrappers for `secret_backend:resolve`, `secret_backend:lease` and `secret_backend:denied` in services/secretbackend/audit.go, with the actor set to the job's credential `gitea-actions:<task id>` (contracts/audit-events.md, FR-031, research.md R-12). Depends on T011, T022
- [ ] T063 [US7] Write a `secret_backend:resolve` event for every resolution, including cache hits, from services/secretbackend/resolve.go (FR-031, SC-007). Depends on T050, T062
- [ ] T064 [US7] Write `secret_backend:denied` events with reason `policy`, `fork_pr`, `disabled` or `passthrough_not_enabled` from services/secretbackend/resolve.go, before the failure is returned (contracts/audit-events.md, SC-003). Depends on T037, T060, T062
- [ ] T065 [US7] Write `secret_backend:lease` events for issued, released and renew_failed from services/secretbackend/lease.go and services/actions/task.go (FR-031). Depends on T055, T056, T062
- [ ] T066 [US7] Add a read function in models/actions/run_job_summary.go that returns the resolution rows for a job, including cache outcome and no values (FR-030, research.md R-13). Depends on T038
- [ ] T067 [US7] Render the external reference list in the job summary using the read function from T066, in web_src/js/components/ActionRunJobView.vue (or the template the job summary uses, confirmed in T001). Show connection, path, key and hit or miss, never a value. Depends on T066

**Checkpoint**: All user stories should now be independently functional

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, generated artifacts, lint, security verification and upstream prior art

- [ ] T068 [P] Document the `[secret_backend]` settings and the `external-secrets:` job key in the user-facing docs (locate the existing Actions and configuration docs under docs/ first; keep the text short and free of implementation detail, per AGENTS.md)
- [ ] T069 [P] Confirm the upstream issues cited in research.md R-01 (`go-gitea/gitea#22142` and `#28190`) and any prior PRs, record the full URLs in research.md, and cite them by full URL in the PR. Report if they cannot be read here (`gh` was not available)
- [ ] T070 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` for the changed files, and fix causes rather than adding suppressions (AGENTS.md)
- [ ] T071 Verify SC-006: search logs, audit metadata, the job summary and the `secret` tables for the test value and confirm nothing is found (quickstart.md "Done when")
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
- **Migrations**: new tables are added only if docs/development.md requires a `modelmigration/` entry (T010).

### General

- [P] tasks = different files, no dependencies
- [Story] label maps task to a specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Stop at any checkpoint to validate a story independently
