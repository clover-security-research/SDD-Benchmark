---

description: "Task list for External Secret Backends & Rotation for Actions"
---

# Tasks: External Secret Backends & Rotation for Actions

**Input**: Design documents from `/specs/001-external-secret-backends/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: Included, because the plan's Test Strategy and `AGENTS.md` ask for them. Unit tests are part of the task that adds the logic. Integration and e2e tests have their own tasks.

**Organization**: One phase per user story, in priority order. AWS Secrets Manager has its own phase because FR-002 requires it for the release but no single story owns it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files, and no dependency on an unfinished task in the same phase
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root. R1–R14 refer to [research.md](research.md)

## Rules for every task

- Read the `docs/` guides for the area first, and follow `AGENTS.md`: `make fmt` after Go edits, `make generate-swagger` after API changes, the current year in the header of new `.go` files, and only `locale_en-US.json` for strings.
- Never put a value, credential, token, expanded path or backend response body in a user-visible error. Never log a value, credential, token or response body.
- **Fail closed until a later phase adds support**: before Phase 7 (US5), environment rules are rejected on save and never match. Before Phase 8 (US6), a read that returns a lease is refused. Before Phase 10, type `aws_secrets_manager` is rejected. Before Phase 11 (US8), `passthrough` and `secrets.ext_token()` are refused.

---

## Phase 1: Setup

**Purpose**: The feature switch and the test double that every story needs

- [X] T001 Add `ExternalSecrets bool` with ini key `EXTERNAL_SECRETS`, default false, to `modules/setting/actions.go`, and document it in `custom/conf/app.example.ini` with the text from the Configuration section of `contracts/rest-api.md`
- [X] T002 [P] Create a fake Vault in `tests/integration/secret_backend_fake_test.go`: an `httptest` TLS server that counts all requests and records path, token and login JWT claims. It supports JWT login, token self-lookup and self-revoke, `sys/health`, KV version 2 reads, rotating or removing a secret, and scripted refusals, delays and 5xx responses

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, path rules, network client, environment retention and trust recording

**⚠️ CRITICAL**: No user story can start until this phase is complete

- [X] T003 Create migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. It adds the five tables and three columns in `data-model.md`, with their indexes and unique constraints, using migration-local structs. In `modelmigration/v29/v370_test.go`, check that existing `action_run` and `action_run_job` rows get the default 0
- [X] T004 [P] Create the connection model and its queries in `models/secretbackend/backend.go`, with `models/secretbackend/main_test.go`. Field definitions are in `data-model.md`: `secret_backend.id`, `secret_backend.owner_id`, `secret_backend.name`, `secret_backend.type`, `secret_backend.endpoint`, `secret_backend.auth_method`, `secret_backend.config`, `secret_backend.credential`, `secret_backend.ca_cert`, `secret_backend.is_enabled`, `secret_backend.health_status`, `secret_backend.health_checked_unix`, `secret_backend.created_unix`, `secret_backend.updated_unix`. Encrypt and decrypt the credential with `modules/secret`
- [X] T005 [P] Create the grant models and their queries in `models/secretbackend/grant.go`, including lookup by connection and repository, and deletion by repository and by connection. Field definitions are in `data-model.md`: `secret_backend_grant.id`, `secret_backend_grant.backend_id`, `secret_backend_grant.all_repos`, `secret_backend_grant.paths`, `secret_backend_grant.environments`, `secret_backend_grant.role`, `secret_backend_grant.passthrough`, `secret_backend_grant.passthrough_policy`, `secret_backend_grant.created_unix`, `secret_backend_grant.updated_unix`, `secret_backend_grant_repo.grant_id`, `secret_backend_grant_repo.repo_id`
- [X] T006 [P] Create the lease model struct and state constants in `models/secretbackend/lease.go`. Its operations come in T051. Field definitions are in `data-model.md`: `secret_backend_lease.id`, `secret_backend_lease.backend_id`, `secret_backend_lease.owner_id`, `secret_backend_lease.repo_id`, `secret_backend_lease.run_id`, `secret_backend_lease.job_id`, `secret_backend_lease.task_id`, `secret_backend_lease.state`, `secret_backend_lease.handle`, `secret_backend_lease.references`, `secret_backend_lease.needs_recheck`, `secret_backend_lease.next_action_unix`, `secret_backend_lease.claimed_until_unix`, `secret_backend_lease.expires_unix`, `secret_backend_lease.failure_count`, `secret_backend_lease.created_unix`, `secret_backend_lease.updated_unix`
- [X] T007 [P] Create the resolution record model with event, outcome and reason constants, insert and paginated find in `models/secretbackend/record.go`. Field definitions are in `data-model.md`: `secret_backend_record.id`, `secret_backend_record.owner_id`, `secret_backend_record.repo_id`, `secret_backend_record.run_id`, `secret_backend_record.job_id`, `secret_backend_record.task_id`, `secret_backend_record.attempt`, `secret_backend_record.repo_name`, `secret_backend_record.backend_name`, `secret_backend_record.backend_id`, `secret_backend_record.environment`, `secret_backend_record.path`, `secret_backend_record.secret_key`, `secret_backend_record.event`, `secret_backend_record.outcome`, `secret_backend_record.reason`, `secret_backend_record.version`, `secret_backend_record.duration_ms`, `secret_backend_record.created_unix`
- [X] T008 [P] Add the new columns to `models/actions/run.go` and `models/actions/run_job.go` as defined in `data-model.md`: `action_run.secrets_trust`, `action_run_job.secrets_deadline`, `action_run_job.secrets_not_before`. Leave `cloneRunJobForAttempt` in `services/actions/rerun.go` not copying the two job columns, and assert that in `services/actions/rerun_test.go`
- [X] T009 [P] Define the backend interface (probe, log in, read, revoke), result types and the fixed error categories in `modules/secretbackend/backend.go`. Categories match the reasons for `secret_backend_record.reason` in `data-model.md` and mark which errors are temporary. Error text never contains a response body
- [X] T010 [P] Implement the R5 path rules in `modules/secretbackend/path.go`: path validation, pattern validation, matching of `*` and final `**`, the reserved Vault roots, and whether one pattern covers another rule. Cover traversal, empty segments, encoding, control characters, query and fragment in `modules/secretbackend/path_test.go`
- [X] T011 Implement the R7 HTTP client factory in `modules/secretbackend/httpclient.go` on `egress.NewSecurityPolicy("actions-secret-backends").NewHTTPTransport()`, with the custom CA, TLS 1.2 or later, refused redirects, a 4 MiB response limit and endpoint validation. Blocked and unreachable addresses return the same category. Test a blocked address at dial time, a redirect, an untrusted certificate and an oversized response in `modules/secretbackend/httpclient_test.go` (depends on T009)
- [X] T012 [P] Keep `environment` in stored job payloads by adding it to `Job` and `Clone` in `modules/actions/jobparser/model.go`, and remove it again in `runnerWorkflowPayload` in `services/actions/task.go` so that runners see no change. Cover both in `modules/actions/jobparser/roundtrip_test.go` and `services/actions/task_test.go`
- [X] T013 Record trust when a run is created. Implement the R4 table in `services/actions/secrets_trust.go` and set `action_run.secrets_trust` in `PrepareRunAndInsert` in `services/actions/run.go` before `InsertRun`, only while the feature is on. Use `user_model.GetActionsUserTaskID` for runs started with a job token, and the upstream run for `workflow_run`. Any error means untrusted and must not stop the run. Add a table test for every row of R4 in `services/actions/secrets_trust_test.go` (depends on T001, T008)

**Checkpoint**: The schema migrates, all runs record their trust, and nothing is visible to users yet

---

## Phase 3: User Story 1 - Use a backend secret in a workflow (Priority: P1) 🎯 MVP

**Goal**: An org owner connects Vault and grants paths to a repository through the API. A job in that repository receives the value, masked. Everything else is refused before the backend is contacted.

**Independent Test**: Connect the fake Vault, grant one repository one path, and run a trusted job that references it. The job gets the value, and no table contains it.

### Tests for User Story 1

- [X] T014 [P] [US1] Write `TestAPIOrgSecretBackend` in `tests/integration/api_org_secret_backend_test.go`: create, read, edit, disable, delete and test connections and grants, the status codes in `contracts/rest-api.md`, 403 for non-owners, public-only tokens and missing scopes, 404 while the feature is off, no credential in any response, and 422 when the credential's destination changes without the credential
- [X] T015 [P] [US1] Write `TestActionsExternalSecret` in `tests/integration/actions_external_secret_test.go` covering US1 scenarios 1–5 with the fake Vault. Assert zero backend requests for each refusal, one read for repeated references, the failure message in the task log under "Set up job", an ephemeral runner that survives a refused job, and an unchanged payload for jobs without references

### Implementation for User Story 1

- [X] T016 [P] [US1] Implement the R2 scanner in `modules/actions/jobparser/external_secret.go`: find `secrets.ext(...)` and `secrets.ext_token(...)` in every scalar of a single-job workflow, including `${{ }}` nested in the path string. Require a literal connection and key, check the path's syntax tree against the allowed contexts before evaluating it once, and rewrite references to `secrets.GITEA_EXT_<n>`. Report pinned versions as "not supported". Offer a cheap check for payloads without references. Cover quoting, disallowed contexts, text that looks like an expression after expansion, matrix values and a plain secret named `EXT` in `modules/actions/jobparser/external_secret_test.go`
- [X] T017 [US1] Reject references in the server-evaluated fields listed in `contracts/workflow-syntax.md`, and malformed references anywhere, from `ValidateWorkflowStatic` in `modules/actions/jobparser/validate.go`. It already runs for called workflows too. Add cases to `modules/actions/jobparser/jobparser_test.go` (depends on T016)
- [X] T018 [P] [US1] Implement the Vault client in `modules/secretbackend/vault.go`: `sys/health` probe, JWT login, token revocation, namespace header, and reads grouped by path with KV version 2 detection, version reporting, encoding of non-string values and the 64 KiB value limit (R8). Refuse responses that carry a lease. Test response parsing and error categories in `modules/secretbackend/vault_test.go`
- [X] T019 [P] [US1] Implement the resolution issuer in `services/secretbackend/identity.go` (R6): a separate RS256 key file `jwt/actions_secrets_oidc.pem` loaded with `services/oauth2_provider`, and claims as listed in `contracts/backend-identity.md`, including `purpose`. Take run data as arguments, because this package must not import `services/actions`. In `services/secretbackend/identity_test.go`, check the claims and that the key and issuer differ from the existing Actions issuer
- [X] T020 [US1] Serve the issuer metadata and public key for `/api/actions/secrets-oidc` in the new file `routers/api/actions/external_oidc.go`, and register both routes in `routers/api/actions/actions.go`. They return 404 while the feature is off, and there is no token route (depends on T019)
- [X] T021 [P] [US1] Implement policy evaluation in `services/secretbackend/policy.go` for connection state, current repository owner, repository scope and expanded path, returning the same refusal for every cause. Add a table test in `services/secretbackend/policy_test.go`
- [X] T022 [US1] Implement connection and grant management in `services/secretbackend/backend.go`, validating against the Rules sections of `secret_backend` and `secret_backend_grant` in `data-model.md`. Include credential re-entry, deletion of a connection with its grants in one transaction, and a connection test with the `reachable` and `authenticate` checks that revokes any token it obtains (depends on T018, T019, T021)
- [X] T023 [P] [US1] Add request and response types for connections, grants and the connection test in `modules/structs/secret_backend.go`, as shown in `contracts/rest-api.md`. The credential exists only in request types
- [X] T024 [US1] Add the connection and grant endpoints in `routers/api/v1/org/secret_backend.go`, and register them under `/orgs/{org}/actions` in `routers/api/v1/api.go` with `reqToken()`, `reqOrgOwnership()`, `rejectPublicOnly()` and the feature switch. Register the types in `routers/api/v1/swagger/options.go` and `routers/api/v1/swagger/action.go`, then regenerate `templates/swagger/` (depends on T022, T023)
- [X] T025 [P] [US1] Write one resolution record per reference for the final result in `services/secretbackend/record.go`, following the notes under `secret_backend_record` in `data-model.md`. Write them even when the audit log is disabled
- [X] T026 [US1] Implement `ResolveForTask` in `services/secretbackend/resolve.go`, following Job start steps 1–4 and 6–8 in `plan.md`. It requires a recorded trust value of trusted and `secrets: inherit` in every caller, enforces the limits of FR-030, logs in once per connection and role, reads once per path with at most 10 simultaneous requests per connection, checks policy and task state again before returning, and revokes every token it obtained on all exits. It returns the values or one failure with the text from `contracts/workflow-syntax.md`. Test limits, deduplication, partial failure and the caller chain in `services/secretbackend/resolve_test.go` (depends on T016, T018, T019, T021, T025)
- [X] T027 [P] [US1] Add a function to `models/actions/task.go` that prepares a claimed task for failing before its first step: in one transaction, conditional on the task still running, set `runner_id` to 0 and mark all steps skipped (R3). Test in `models/actions/task_test.go` that `StopTask` afterwards keeps the steps skipped and an ephemeral runner registered
- [X] T028 [US1] Resolve between claim and delivery in `services/actions/task.go`. Release the task-pick slot before resolving, pass the job's context, variables and inputs to `ResolveForTask`, put the values into `Task.Secrets` with the rewritten payload, and send the job-started commit status and notifications only after success. On failure, write the message to the task log, use T027, stop the task as failed and call `notifyAndEmitFinishedJobs`. Jobs without references take the existing path. While the feature is off, references fail with the documented message (depends on T026, T027)
- [X] T029 [US1] Keep grants tied to repositories: delete a repository's grant rows in `transferOwnership` in `services/repository/transfer.go` and in `services/repository/delete.go`, and delete connections, grants and records in `deleteOrganization` in `services/org/org.go`, all in the existing transactions. Extend `tests/integration/api_org_secret_backend_test.go` with rename, transfer out and back, and recreation under the same name (depends on T005, T014)

**Checkpoint**: Trusted jobs receive granted secrets from Vault with JWT login. Do not release before US2, US3 and US4 are done

---

## Phase 4: User Story 2 - Keep secrets away from untrusted contributors (Priority: P1)

**Goal**: No untrusted run causes a backend request, and neither approval, a re-run nor later write access changes that.

**Independent Test**: Trigger a valid, granted reference from every untrusted trigger type and check that the fake Vault received no request.

### Tests for User Story 2

- [X] T030 [P] [US2] Write `TestActionsExternalSecretUntrusted` in `tests/integration/actions_external_secret_untrusted_test.go`, asserting zero backend requests for: `pull_request` and `pull_request_target` from a fork, AGit pull requests, comments and reviews on a fork's pull request, issues and comments by a user without write access, `workflow_run` after an untrusted run, and a dispatch with an untrusted job's token. Repeat after approval, re-run and a later grant of write access. Assert that schedules and same-repository pull requests resolve, and that stored secrets for `pull_request_target` are unchanged

### Implementation for User Story 2

- [X] T031 [US2] Add the live check to `services/actions/secrets_trust.go`: the triggering user and the user who re-ran the attempt must be able to write code now, except for the triggering user of scheduled runs. An error means untrusted. Extend `services/actions/secrets_trust_test.go` with lost access and a re-run by another user
- [X] T032 [US2] Call the live check from `services/actions/task.go` on every attempt and pass the result to `ResolveForTask` in `services/secretbackend/resolve.go`, which refuses before parsing paths or policy. Use separate messages for untrusted runs and for runs created before the feature was enabled, from `contracts/workflow-syntax.md` (depends on T031)

**Checkpoint**: Invariant 1 in `plan.md` holds for all trigger types

---

## Phase 5: User Story 3 - Rotation and revocation take effect immediately (Priority: P1)

**Goal**: Every attempt reads again. A backend outage delays or fails only the jobs that use that backend.

**Independent Test**: Run a job, rotate the secret, run another job at once and compare. Repeat with the secret removed and with the backend down.

### Tests for User Story 3

- [X] T033 [P] [US3] Write `TestActionsExternalSecretRotation` in `tests/integration/actions_external_secret_rotation_test.go`: new value after rotation, failure after removal, re-run after a rotation and after a grant change, success when a short outage ends within the retry window, failure with the documented message after it, and a job without references that is delivered during the outage. Move the retry timestamps in the database instead of sleeping

### Implementation for User Story 3

- [X] T034 [US3] Add a requeue variant of `ReleaseTaskForRunner` to `models/actions/task.go` that also sets `action_run_job.secrets_deadline` on the first try and `action_run_job.secrets_not_before`, both defined in `data-model.md`. Make `CreateTaskForRunner` skip jobs until `secrets_not_before`, and report when it skipped a matching job. Test both in `models/actions/task_test.go`
- [X] T035 [US3] Add the time budget and retry decision to `services/secretbackend/resolve.go`: one try uses the request deadline less 1 s, or 4 s without one. Temporary errors ask for a requeue after 2, 4 and then 8 s until 30 s after the first try, then fail permanently. Waiting for a request slot counts against the budget. Write records only for the final result. Test the decisions in `services/secretbackend/resolve_test.go`
- [X] T036 [US3] Add the 15 s per-process cool-down for a connection that failed temporarily to `services/secretbackend/resolve.go`. Let `CreateTaskForRunner` in `models/actions/task.go` accept a predicate so that jobs of a cooling connection are claimed only when no other job matches the runner (depends on T034, T035)
- [X] T037 [US3] Requeue on temporary errors in `services/actions/task.go`, using a context that survives the request. In `FetchTask` in `routers/api/actions/runner/runner.go`, return the runner's own tasks version when a job was requeued, deferred or failed before delivery, as throttling does today (depends on T034, T035)

**Checkpoint**: SC-002 and SC-008 hold against the fake Vault

---

## Phase 6: User Story 4 - The backend sees who is reading (Priority: P1)

**Goal**: The backend can tell repositories and runs apart and can refuse on its own. Gitea refuses identities that are too broad or cannot be attributed.

**Independent Test**: Allow only repository A in the backend, grant A and B in Gitea, and run both. Only A succeeds, and the backend's log names the repository and run.

### Tests for User Story 4

- [X] T038 [P] [US4] Extend the fake in `tests/integration/secret_backend_fake_test.go` with login bound to claims, token metadata, `sys/internal/ui/resultant-acl`, AppRole login and token creation through a token role with an entity alias
- [X] T039 [US4] Write `TestActionsExternalSecretIdentity` in `tests/integration/actions_external_secret_identity_test.go`: the backend refuses repository B, every read carries repository and run IDs, a token from the existing Actions issuer is rejected, and a root, too broad, too long-lived or unattributed token is revoked and fails the job. The stored AppRole credential never reads a secret (depends on T038)

### Implementation for User Story 4

- [X] T040 [P] [US4] Implement the comparison from the Permission check section of `contracts/backend-identity.md` in `modules/secretbackend/vault_acl.go`. An unknown or missing response fails closed. Add a table test with exact, prefix and segment-wildcard rules, `deny`, the default policy and `secret/data/pay*` in `modules/secretbackend/vault_acl_test.go`
- [X] T041 [US4] Verify every Vault login in `modules/secretbackend/vault.go` as listed in R8: not root, a service token, at most 1 hour, expected metadata, and permissions covered by the grants for that role. Otherwise revoke the token and return `identity_too_broad` or `identity_unattributed` (depends on T040)
- [X] T042 [US4] Add the `approle` method to `modules/secretbackend/vault.go` and accept it in `services/secretbackend/backend.go`: log in, create the orphan job token through the token role with the repository's entity alias and run metadata, then revoke the login token (depends on T041)
- [X] T043 [US4] Use one identity per connection and role in `services/secretbackend/resolve.go` and `services/secretbackend/identity.go`, honoring `secret_backend_grant.role` as defined in `data-model.md`, and pass each login only the grant paths that apply to its role (depends on T041)
- [X] T044 [US4] Add the `identity_attribution` and `identity_scope` checks, the optional repository and the `partial` result to the connection test in `services/secretbackend/backend.go`, sharing the code that jobs use. Cover them in `tests/integration/api_org_secret_backend_test.go` (depends on T042, T043)

**Checkpoint**: All P1 stories work. This is the smallest slice that may be shown to a pilot

---

## Phase 7: User Story 5 - Restrict production secrets to an environment (Priority: P2)

**Goal**: A grant can require a declared environment together with a protected branch or tag.

**Independent Test**: Restrict a grant to `production` on protected `main`, and run the same job from `main` and from a feature branch.

### Tests for User Story 5

- [X] T045 [P] [US5] Write `TestActionsExternalSecretEnvironment` in `tests/integration/actions_external_secret_environment_test.go` for US5 scenarios 1–4, a protected tag, and a pull request from the same repository. Assert zero backend requests for refusals, and the `environment` claim only on the verified run

### Implementation for User Story 5

- [X] T046 [US5] Accept environment rules in `services/secretbackend/backend.go` and `routers/api/v1/org/secret_backend.go`, validated as defined for `secret_backend_grant.environments` in `data-model.md`. Add cases to `tests/integration/api_org_secret_backend_test.go`
- [X] T047 [US5] Evaluate the job's declared environment, in both its string and `name` forms, in `modules/actions/jobparser/external_secret.go`, and make it available as `github.environment` only inside reference paths. Add cases to `modules/actions/jobparser/external_secret_test.go`
- [X] T048 [US5] Match environment rules in `services/secretbackend/policy.go` with the evaluated environment, `run.Ref` and `git_model.IsRefProtected` at that moment (R5). Return the verified environment, and extend the table in `services/secretbackend/policy_test.go` with pull request refs and jobs without a stored environment (depends on T047)
- [X] T049 [US5] Pass the verified environment through `services/secretbackend/resolve.go` to the subject, claims and AppRole alias in `services/secretbackend/identity.go`, the metadata check in `modules/secretbackend/vault.go`, the connection test in `services/secretbackend/backend.go` and the resolution record in `services/secretbackend/record.go`. Never use an unverified name (depends on T046, T048)

**Checkpoint**: A feature branch cannot reach production paths

---

## Phase 8: User Story 6 - Short-lived leased credentials (Priority: P2)

**Goal**: Each job gets its own lease, which is renewed while the job runs and released however it ends.

**Independent Test**: Run a job longer than its lease. The credential works throughout and stops working after the job ends.

### Tests for User Story 6

- [X] T050 [P] [US6] Write `TestActionsExternalSecretLease` in `tests/integration/actions_external_secret_lease_test.go`, driving the worker directly instead of waiting: separate leases for two jobs, renewal, release after success, failure, cancellation, timeout, runner loss, failed delivery and run deletion, two workers competing for one lease, a worker restart, a removed grant and a deleted connection, a failed release that is retried, no renewal after the job ended, and an erased handle on every final state. Add dynamic secrets, renewal and lease lookup to `tests/integration/secret_backend_fake_test.go`

### Implementation for User Story 6

- [X] T051 [US6] Add lease operations to `models/secretbackend/lease.go`: insert, claim due work with a conditional `UPDATE`, the state transitions in `data-model.md` that erase the handle on final states, and marking for release or recheck by connection. Test claiming and transitions in `models/secretbackend/lease_test.go`
- [X] T052 [US6] Allow dynamic secrets and add token and lease renewal and revocation by handle to `modules/secretbackend/vault.go`, telling "already gone" and "not renewable" apart from other errors
- [X] T053 [US6] Insert the lease row directly after login and before the permission check and first read in `services/secretbackend/resolve.go` (Job start step 5 in `plan.md`). Release it right after resolution when only static secrets were read, and mark it for release when resolution or delivery fails (depends on T051, T052)
- [X] T054 [US6] Implement the worker in `services/secretbackend/lease.go` (R10): every 15 s, release leases whose task is finished or gone, renew at half of the remaining lifetime after checking the task again, recheck policy, trust the handle rather than the connection row, and back off on failure. Record lease events as described for `secret_backend_record` in `data-model.md` (depends on T051, T052)
- [X] T055 [US6] Start the worker from a new `Init` in `services/secretbackend/init.go`, called in `routers/init.go` even when the feature or Actions is off, so that outstanding leases are still released (depends on T054)
- [X] T056 [US6] Mark leases as listed under Lifecycle effects in `data-model.md`, in the same transactions as the changes: connection and grant changes in `services/secretbackend/backend.go`, `services/repository/transfer.go`, `services/repository/delete.go` and `services/org/org.go` (depends on T051)
- [X] T057 [US6] Append a notice to the job log when a lease reached its maximum lifetime, as part of finalizing the log in `UpdateLog` in `routers/api/actions/runner/runner.go`, and extend the last step's log range for runners that report their own steps (R10). Test both runner types in `tests/integration/actions_log_finalize_test.go` (depends on T054)

**Checkpoint**: SC-009 holds against the fake Vault, including after a restart

---

## Phase 9: User Story 7 - Operate and audit connections (Priority: P2)

**Goal**: Owners manage and watch connections in the UI, reviewers see changes and resolutions, and writers see what their job resolved.

**Independent Test**: Change a connection, run one permitted and one refused job, and check the audit log, the records, the run page as a writer and as a visitor, and the health status.

### Tests for User Story 7

- [X] T058 [P] [US7] Write one Playwright test in `tests/e2e/secret-backends.test.ts`: an owner creates a connection and a grant, sees the note next to "All repositories", and disables and deletes the connection
- [X] T059 [P] [US7] Write `TestSecretBackendObservability` in `tests/integration/secret_backend_observability_test.go`: audit events without credentials, records for a permitted and a refused reference, filters and permissions of the records endpoint, `externalSecrets` present for a writer and absent for a reader and an anonymous visitor, 403 or 404 for non-owners on the settings pages, admin totals without names or paths, and the health status after an outage

### Implementation for User Story 7

- [X] T060 [P] [US7] Define the nine actions listed under Audit actions in `contracts/rest-api.md` in `models/audit/action.go`, and record them from `services/secretbackend/backend.go` with the connection name, grant ID and names of changed fields
- [X] T061 [P] [US7] Implement health checks in `services/secretbackend/health.go` (R12) for enabled connections, without credentials and with bounded parallelism, updating `secret_backend.health_status` and `secret_backend.health_checked_unix` as defined in `data-model.md`. Mark unreadable credentials as well
- [X] T062 [US7] Register the cron task `check_secret_backends` in `services/cron/tasks_actions.go`, doing nothing while the feature is off, and document it in `custom/conf/app.example.ini`. Prune old records and final leases by `[audit] RETENTION_DAYS` from the existing `cleanup_actions` task, using a function in `services/secretbackend/record.go` (depends on T061)
- [X] T063 [P] [US7] Add `GET /orgs/{org}/actions/secret-resolutions` with its filters to `routers/api/v1/org/secret_backend.go` and `routers/api/v1/api.go`, its type to `modules/structs/secret_backend.go` and `routers/api/v1/swagger/action.go`, then regenerate `templates/swagger/`
- [X] T064 [US7] Add the web handlers in `routers/web/org/setting/secret_backends.go` for the connection list with health, create, edit, test, enable, disable, delete, grants and the organization's resolutions, using form structs in `services/forms/org.go`. Register them for owners behind the feature switch in `routers/web/web.go` (depends on T060)
- [X] T065 [US7] Create the pages in `templates/org/settings/secret_backends.tmpl`, `templates/org/settings/secret_backend_edit.tmpl`, `templates/org/settings/secret_backend_grant_edit.tmpl` and `templates/org/settings/secret_backend_resolutions.tmpl`, include them in `templates/org/settings/actions.tmpl`, and link them in `templates/org/settings/navbar.tmpl` while the feature is on. Never render a stored credential. Add strings to `options/locale/locale_en-US.json` (depends on T064)
- [X] T066 [P] [US7] Add `externalSecrets` (connection, path, key) to the current job in `routers/web/repo/actions/view.go`, only for users who can write code
- [X] T067 [US7] Show the resolved references on the job page in `web_src/js/components/ActionRunJobView.vue`, with the type in `web_src/js/modules/gitea-actions.ts`, the strings passed through `templates/repo/actions/view_component.tmpl` and `web_src/js/components/RepoActionView.vue`, and a case in `web_src/js/components/ActionRunView.test.ts` (depends on T066)
- [X] T068 [US7] Add the totals listed in FR-043 as queries in `models/secretbackend/record.go` and `models/secretbackend/lease.go`, a handler in `routers/web/admin/secret_backends.go`, its route in `routers/web/web.go`, the page `templates/admin/secret_backends.tmpl` and a link in `templates/admin/navbar.tmpl` (depends on T065, which edits the same locale file)

**Checkpoint**: Owners can do everything in the UI, and US1 scenario 6 holds there too

---

## Phase 10: AWS Secrets Manager (completes User Story 1, FR-002)

**Goal**: The same references, grants, identity and refusals work with AWS Secrets Manager.

**Independent Test**: Repeat the US1, US3 and US4 checks against a fake AWS server.

- [X] T069 [US1] Add `aws-sdk-go-v2` with its `credentials`, `service/sts` and `service/secretsmanager` modules to `go.mod`, and run `make tidy`. Do not add the `config` module (R9)
- [X] T070 [P] [US1] Create a fake STS and Secrets Manager server in `tests/integration/secret_backend_fake_aws_test.go` that counts requests and records session names, tags, session policies and the access key used
- [X] T071 [US1] Implement the client in `modules/secretbackend/aws.go` (R9): `web_identity` and `access_key`, the T011 HTTP client, SDK retries off, no credentials from the server's environment, 900 s sessions, attribution by name and tags, and session policies split at 2,048 characters. Read a top-level field or `SecretString`. In `modules/secretbackend/aws_test.go`, test policy batching, error categories and that AWS environment variables are ignored (depends on T069)
- [X] T072 [US1] Accept the type, its `config` and its credential in `services/secretbackend/backend.go`, `services/secretbackend/resolve.go`, `services/secretbackend/health.go` and `routers/api/v1/org/secret_backend.go`, as defined for `secret_backend.config` and `secret_backend.auth_method` in `data-model.md`. Add the AWS tags claim to `services/secretbackend/identity.go`. Refuse passthrough for this type (depends on T071)
- [X] T073 [US1] Add the AWS fields to `templates/org/settings/secret_backend_edit.tmpl`, `services/forms/org.go`, `routers/web/org/setting/secret_backends.go` and `options/locale/locale_en-US.json` (depends on T072)
- [X] T074 [US1] Write `TestActionsExternalSecretAWS` in `tests/integration/actions_external_secret_aws_test.go`: both methods, an ungranted path without a request, rotation, a refusal by the backend, attribution, and an access key that only ever calls `AssumeRole` (depends on T070, T072)

**Checkpoint**: Both backends required for 1.29 work

---

## Phase 11: User Story 8 - Let a tool talk to the backend itself (Priority: P3)

**Goal**: A job with a passthrough grant receives a short-lived Vault token limited to that grant's paths.

**Independent Test**: Use the token on a granted and another path, then again after the job ends.

### Tests for User Story 8

- [X] T075 [P] [US8] Write `TestActionsExternalSecretPassthrough` in `tests/integration/actions_external_secret_passthrough_test.go`: refusal without passthrough, for untrusted runs and for AWS, a token limited to passthrough paths, refusal when the child token is too broad, revocation after the job, expiry within 5 minutes without renewal, masking, and no token in the database. Add child tokens and accessors to `tests/integration/secret_backend_fake_test.go`

### Implementation for User Story 8

- [X] T076 [US8] Add child token creation, its permission check, and renewal by accessor to `modules/secretbackend/vault.go` and `modules/secretbackend/vault_acl.go`, with the lifetime rules of R11 and the passthrough management paths from `contracts/backend-identity.md`
- [X] T077 [US8] Accept passthrough on grants in `services/secretbackend/backend.go` and `routers/api/v1/org/secret_backend.go`, as defined for `secret_backend_grant.passthrough` and `secret_backend_grant.passthrough_policy` in `data-model.md`, and add the `passthrough` check to the connection test (depends on T076)
- [X] T078 [US8] Resolve `secrets.ext_token()` in `services/secretbackend/resolve.go` using only passthrough-enabled grants, under all rules that apply to references. Store only the accessor in the lease handle, always keep that lease until the job ends, and record the `passthrough` event (depends on T076)
- [X] T079 [US8] Renew the child token by accessor in `services/secretbackend/lease.go` so that its remaining lifetime never exceeds 5 minutes, and revoke it through its parent (depends on T078)
- [X] T080 [US8] Add the passthrough fields with a warning to `templates/org/settings/secret_backend_grant_edit.tmpl`, `services/forms/org.go`, `routers/web/org/setting/secret_backends.go` and `options/locale/locale_en-US.json` (depends on T077)

**Checkpoint**: All user stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T081 [P] Write the leak check `TestActionsExternalSecretNoLeak` in `tests/integration/actions_external_secret_leak_test.go`: after runs with a reference, a dynamic secret, passthrough and a failure, search every table, the log storage and the captured server log for the marker value and token (SC-006)
- [X] T082 [P] Check that each of the nine security invariants in `plan.md` has a test, and add the missing ones to the matching `*_test.go` file in `modules/secretbackend/` or `services/secretbackend/`
- [X] T083 Prepare the companion PR in the documentation repository (https://gitea.com/gitea/docs), as `docs/development.md` requires: the ini text from `custom/conf/app.example.ini`, and a user guide based on `contracts/backend-identity.md` and `contracts/workflow-syntax.md` that covers FR-045, the write-access trust boundary, enabling `[audit] RECORD_OUTPUT`, proxies and AWS name limits
- [ ] T084 Run all scenarios and the leak check in `specs/001-external-secret-backends/quickstart.md` against each supported Vault version and OpenBao, paying attention to `resultant-acl`. Repeat scenarios 1, 2, 5, 8 and 9 with a real AWS account, and measure SC-007 with 10 references
- [X] T085 Run the integration tests added under `tests/integration/` on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`, plus `make test-migration`
- [X] T086 Run the commands under Automated checks in `specs/001-external-secret-backends/quickstart.md`, and `make lint-go`, `lint-js`, `lint-templates` and `checks-backend`, and fix what they report
- [X] T087 Hand over the inputs for the security review and for confirming the PRD departures listed in `specs/001-external-secret-backends/spec.md`. People must complete both before the feature is enabled for pilot organizations

---

## Dependencies & Execution Order

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┐
                              ├─▶ US3 ─┼─▶ P1 release gate
                              └─▶ US4 ─┴─┬─▶ US5 ─┐
                                         └─▶ US6 ─┴─▶ US7 ─▶ AWS ─▶ US8 ─▶ Polish
```

- **US1** needs only Foundational. All other stories extend its resolver, so none can start before it.
- **US2, US3 and US4** are independent of each other, but all change `services/secretbackend/resolve.go`, so parallel branches will need merging there. US2 and US3 also both change `services/actions/task.go`.
- **P1 release gate**: US1–US4 ship together. The spec forbids resolution without trust checks and per-job identity.
- **US5** and **US6** need US4, because both build on the verified identity. They are independent of each other.
- **US7** is placed after US5 and US6 so that its pages include environments and its totals include leases. Audit actions, health checks and the records endpoint (T060–T063) can start after US4, except for the lease pruning in T062.
- **AWS** needs US4 for identity and US7 for the form in T073. T069–T072 and T074 can start after US5, apart from the health check part of T072.
- **US8** needs US6 for leases and US7 for the form in T080.

Within a phase, write the integration test first and see it fail. Tasks without [P] run in the listed order, or once their stated dependencies are done.

## Parallel Examples

```text
Foundational: T004, T005, T006, T007, T008, T009, T010, T012
US1:          T014, T015, T016, T018, T019, T021, T023, T025, T027
US2:          T030 (test) with T031
US3:          T033 (test) with T034
US4:          T038 with T040
US5:          T045 (test) with T046
US6:          T050 (test) with T051
US7:          T058, T059, T060, T061, T063, T066
AWS:          T069 with T070
US8:          T075 (test) with T076
Polish:       T081 with T082
```

## Implementation Strategy

1. **MVP**: Phases 1–3 (T001–T029) prove the whole path with Vault. Demonstrate it internally only.
2. **First releasable slice**: Add Phases 4–6 (T030–T044). Everything stays behind `EXTERNAL_SECRETS`, which is off by default.
3. **Production use**: Add US5, US6 and US7, each checked at its checkpoint.
4. **1.29 release**: Add AWS, which FR-002 requires, then US8 and Polish.

## Decisions made while generating tasks

No one was available to answer questions, so these were decided from the design documents and the code.

| Topic | Decision |
|-------|----------|
| AWS | A separate phase after US7, as in the plan's delivery order, labeled US1 because that story covers connecting a backend |
| Lease rows in P1 | The plan stores a lease row at every login. The row and worker arrive with US6. Until then, tokens are revoked at the end of resolution and expire within 1 hour if that fails |
| Audit actions | Nine actions, as in `contracts/rest-api.md`. R12's "four each" is older and less specific |
| Settings pages | Built in US7, as in the plan. US1 is complete through the API, so its UI part (scenario 6 and FR-001) is checked in US7 |
| `external_oidc.go` | A new file. The plan does not mark it as new, but only `oidc.go` exists today |
| Resolved references in the UI | Shown in `ActionRunJobView.vue`, which renders a job. The plan names only its parent, `RepoActionView.vue`. The field is on the current job, so records are read only for the job being viewed |
| Record pruning | Runs in the existing `cleanup_actions` task, because the contract defines no second cron section |
| Job notifications | Moved after resolution. Today `PickTask` sends them at claim time, which would announce a start for every retry |

## Decisions made while implementing

No one was available to answer questions. T084 stays open: Vault and OpenBao were tested, but no AWS account was available. [handover.md](handover.md) lists what was checked and what is missing.

| Topic | Decision |
|-------|----------|
| Trust check at job start | Repeats the check of the recorded trust. Schedules and the Actions system user are exempt, whoever re-runs a job must be able to write code, and `workflow_run` needs a trusted upstream run as well |
| Static validation | Malformed references and disallowed values in a path are rejected when a workflow is parsed. References in a step `if` are rejected too |
| Retries | 2, 4, then 8 seconds apart within a window of 30 seconds that starts with the first try |
| Jobs that fail before their start | The task is detached from its runner first, so an ephemeral runner can still get another job. All steps are skipped and the message is shown under "Set up job" |
| Release of short identities | Tokens without a lease are revoked at once, for at most 800 ms. If that fails, the lease worker does it |
| Lease records | One per reference. `not_renewable` is recorded once |
| Notice in the job log (T057) | Always the last row. The last step is extended when steps are read, because the final report of a runner would overwrite a stored range |
| Passthrough check | A token without the `default` policy cannot list its permissions, so a short-lived second token with the same policies and `default` is checked first |
| Vault namespaces | Permission rules must start with the namespace. Verified with OpenBao |
| AWS connection test without a repository | An access key is tested with `AssumeRole`, repository ID 0 and a session policy that denies everything |
| AWS leases | None are stored, sessions end after 15 minutes |
| Errors on save | 400 for invalid values, 422 if the credential must be entered again because its destination changed |
| Unreadable credential in a test | Reported as failed `authenticate`, without contacting the backend |
| Settings pages | One form per backend type, which cannot be changed later on the page. Pages use the connection's ID, because names could clash with other page names. Environments are rows with two spare ones, so no script is needed |
| Job page mock | `/devtest/repo-action-view` shows example references |
| `tools/test-e2e.sh` | Turns the feature on for the e2e server |
| T083 | The text is in [documentation.md](documentation.md). No pull request was opened, as this needs access to another repository |
| T085 | MySQL was tested with the `db` issue indexer and MSSQL with local storage, because Elasticsearch and Azurite were not available |
| T087 | [handover.md](handover.md) has the inputs. The review and the confirmations themselves are for people to do |
