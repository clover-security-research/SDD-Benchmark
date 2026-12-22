---

description: "Task list for External Secret Backends for Actions"
---

# Tasks: External Secret Backends for Actions

**Input**: Design documents from `specs/001-external-secret-backends/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and quickstart.md name specific unit, integration and migration tests, and `AGENTS.md` asks for the fewest, fastest tests that cover the behavior. Extend the files listed below rather than adding more.

**Organization**: Tasks are grouped by user story. US1, US2, US3 and US6 are all P1. US2 depends on US1's connections and grants. US3 and US6 harden the resolution path that US2 builds.

**Decisions made while generating tasks** (nobody was available to ask):

- Phase 2 holds `policy.go` (`NormalizePath`, `MatchGrant`), because US2, US3 and US6 all need it. US3 and US6 add their own checks and tests on top of it.
- The plan's "AWS Secrets Manager" phase is labeled `[US2]`, because it delivers FR-004 reads for the core flow. It is scheduled after the P2 stories, as the plan orders it, so the MVP does not need the new `go.mod` dependency.
- US4 (rotation) needs almost no code, because there is no cache. Its tasks check that guarantee and test it.
- Every implementer must reread the `docs/` guides that `AGENTS.md` lists for each area before touching it, and must run `make fmt` after Go edits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The enablement setting and the package skeleton

- [X] T001 Add `ExternalSecretsEnabled` (`[actions] EXTERNAL_SECRETS_ENABLED`, default `false`) to the Actions settings struct and loader in `modules/setting/actions.go` (research R13, FR-001)
- [X] T002 [P] Document `EXTERNAL_SECRETS_ENABLED` under `[actions]` in `custom/conf/app.example.ini`, using the comment text from contracts/audit-events.md
- [X] T003 [P] Create the empty `services/actions/externalsecret/` package with a 2026 copyright header in `services/actions/externalsecret/service.go`, and a `main_test.go` that uses `unittest.MainTest` in `services/actions/externalsecret/main_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, network policy, audit actions, workflow parsing and policy matching that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Add `NewSecretBackendPolicy()` in `modules/egress/policies.go`. It returns `NewSecurityPolicy("secret-backend")` with `WithLocalNeedsIPAllow()` (research R11)
- [X] T005 [P] Create `ActionSecretBackend` and the `SecretBackendConfig` JSON struct in `models/actions/secret_backend.go`, with the columns, unique index and enums from data-model.md `ActionSecretBackend.OwnerID`, `ActionSecretBackend.Name` (stored lower-cased), `ActionSecretBackend.Type`, `ActionSecretBackend.Endpoint`, `ActionSecretBackend.Config`, `ActionSecretBackend.HealthStatus` and `ActionSecretBackend.HealthCheckedUnix`. Add `GetSecretBackendByName(ctx, ownerID, name)`, `GetSecretBackendByID`, `FindSecretBackends` (paginated), `UpdateSecretBackendHealth`, and a `DeleteSecretBackend` that deletes the grants in the same transaction
- [X] T006 [P] Create `ActionSecretBackendGrant` in `models/actions/secret_backend.go`, with the columns and defaults from data-model.md `ActionSecretBackendGrant.BackendID`, `ActionSecretBackendGrant.AllRepos`, `ActionSecretBackendGrant.RepoIDs`, `ActionSecretBackendGrant.PathPatterns`, `ActionSecretBackendGrant.Environments`, `ActionSecretBackendGrant.ProtectedRefsOnly`, `ActionSecretBackendGrant.AllowPullRequestTarget`, `ActionSecretBackendGrant.AllowPassthrough` and `ActionSecretBackendGrant.Role`. Add `FindSecretBackendGrants(ctx, backendID)`, `GetSecretBackendGrant(ctx, backendID, id)`, insert, update and delete. Must be in the same file as T005, so do it after T005 if one person does both
- [X] T007 [P] Create `ActionTaskExternalSecret` in `models/actions/task_external_secret.go`, with the columns and the `(lease_state, lease_expires_unix)` index from data-model.md `ActionTaskExternalSecret.TaskID`, `ActionTaskExternalSecret.BackendID`, `ActionTaskExternalSecret.BackendName`, `ActionTaskExternalSecret.Path`, `ActionTaskExternalSecret.Kind`, `ActionTaskExternalSecret.Outcome`, `ActionTaskExternalSecret.LeaseID`, `ActionTaskExternalSecret.LeaseState`, `ActionTaskExternalSecret.LeaseExpiresUnix` and `ActionTaskExternalSecret.DeadlineUnix`. Add `InsertTaskExternalSecrets`, `FindTaskExternalSecretsByJob`, `FindActiveLeases(ctx, limit)` and a conditional `UpdateLeaseState(ctx, id, from, to, expires)` that uses `WHERE lease_state = 'active'` (data-model.md "Lease state transitions")
- [X] T008 Register the three models with `db.RegisterModel` in `models/actions/secret_backend.go` and `models/actions/task_external_secret.go`, and add fixture files `models/fixtures/action_secret_backend.yml`, `models/fixtures/action_secret_backend_grant.yml` and `models/fixtures/action_task_external_secret.yml` (one Vault connection on org 3 with one grant for repo 32; no task rows). Add them to `FixtureFiles` in `models/actions/main_test.go` and `services/actions/externalsecret/main_test.go`
- [X] T009 Add migration 370 "Add external secret backend tables" in `modelmigration/v29/v370.go`, with snapshot structs for the three tables, and register it in `modelmigration/migrations.go`. Add `modelmigration/v29/v370_test.go`, following `v369_test.go`
- [X] T010 [P] Add the 13 audit actions and their message templates from contracts/audit-events.md in `models/audit/action.go`, plus any locale strings they need in `options/locale/locale_en-US.json`
- [X] T011 [P] Add `RawEnvironment yaml.Node` and `RawExternalSecrets yaml.Node` to `jobparser.Job` in `modules/actions/jobparser/model.go`. Add `EvaluateEnvironment()` (string form and `{name: ...}` form) and `EvaluateExternalSecrets()`, both using `newJobEvaluator`. They return a slice of references with data-model.md External secret reference `(map key)` (validated with `services/secrets/validation.go` rules and uppercased, rejecting `GITEA_`/`GITHUB_` prefixes), `connection`, `path`, `key` and `passthrough` (research R2, R3)
- [X] T012 Add `external-secrets` to `stepsJobKeys`, and add parse-time validation in `modules/actions/jobparser/validate.go` for the rules in contracts/workflow-syntax.md "Validation when the workflow is parsed": unknown fields, a missing `connection`, a missing `path` without passthrough, `passthrough` combined with `path`/`key`, and expressions in literal-only fields (data-model.md External secret reference `connection`, `key`, `passthrough`)
- [X] T013 [P] Test T011 and T012 with a table test `TestExternalSecrets` in `modules/actions/jobparser/model_test.go` (valid references, each invalid case, expression evaluation of `path` and `environment`)
- [X] T014 [P] Implement `NormalizePath(path string) (string, error)` and `MatchGrant(grants, repo, backend, env, refProtected, event, path, passthrough) (*ActionSecretBackendGrant, denyReason)` in `services/actions/externalsecret/policy.go`, following research R6. Use `modules/glob` with the `/` separator for data-model.md `ActionSecretBackendGrant.PathPatterns`. Check `repo.OwnerID == backend.OwnerID` (data-model.md `ActionSecretBackend.OwnerID`) at match time
- [X] T015 [P] Write table tests `TestNormalizePath` and `TestMatchGrant` in `services/actions/externalsecret/policy_test.go`: charset, `%`, `\`, control characters, `.`/`..` segments, empty segments, leading or trailing `/`, `*` vs `**`, all-repos vs selected repos, environments, protected refs, events, passthrough, and a transferred repository
- [X] T016 [P] Define the `backend` interface (`Login`, `Read`, `Passthrough`, `RenewToDeadline`, `RenewLease`, `RevokeSelf`, `RevokeLease`, `Health`), the reason-category error type with the categories from research R10, and an HTTP client factory in `services/actions/externalsecret/backend.go`. The factory uses `egress.NewSecretBackendPolicy().NewHTTPTransport()`, the optional CA bundle from data-model.md `SecretBackendConfig.CACertPEM`, a `CheckRedirect` that refuses cross-host redirects and re-checks with `CheckHostIPs`, and response bodies capped at `64 * 1024` bytes (contracts/backend-identity-and-calls.md "Network policy")

**Checkpoint**: Tables migrate, workflows with `external-secrets` parse, and the policy matcher is tested

---

## Phase 3: User Story 1 - Org owner connects a backend and grants repositories access (Priority: P1) 🎯 MVP

**Goal**: Org owners create, edit, health-check and delete connections and grants through the UI and the API

**Independent Test**: `make test-integration#TestAPIOrgSecretBackends` passes: owners succeed, non-owners get 403, blocked endpoints get 422, the feature-off case gets 404. The UI forms work the same way.

### Tests for User Story 1

- [X] T017 [P] [US1] Write `TestAPIOrgSecretBackends` in `tests/integration/api_org_secret_backends_test.go`: CRUD for connections and grants by an owner; 403 for a non-owner member; 422 for a non-https endpoint, a loopback endpoint without an allow list entry, a bad name, an unsupported type, a repository from another org, an invalid pattern, and no patterns without passthrough; 409 for a duplicate name; 404 with the feature off (US1.2, US1.3, US1.5). Assert the `organization:secret_backend:*` audit rows

### Implementation for User Story 1

- [X] T018 [US1] Implement connection validation in `services/actions/externalsecret/service.go` for data-model.md `ActionSecretBackend.Name`, `ActionSecretBackend.Type`, `ActionSecretBackend.Endpoint`, `SecretBackendConfig.AuthMount`, `SecretBackendConfig.Role`, `SecretBackendConfig.Audience`, `SecretBackendConfig.Namespace`, `SecretBackendConfig.CACertPEM` and `SecretBackendConfig.Region`, including the `CheckHostIPs` pre-check (and the derived STS and Secrets Manager hosts for AWS). Return typed errors that the API maps to 409 or 422. Reject non-org owners (data-model.md `ActionSecretBackend.OwnerID`)
- [X] T019 [US1] Implement `CreateBackend`, `UpdateBackend` (type is immutable) and `DeleteBackend` in `services/actions/externalsecret/service.go`. Each records `organization:secret_backend:add|update|remove` with `audit.Record`; the update event lists the names of changed fields
- [X] T020 [US1] Implement grant validation and `CreateGrant`, `UpdateGrant` and `DeleteGrant` in `services/actions/externalsecret/service.go` for data-model.md `ActionSecretBackendGrant.RepoIDs` (owned by the org when saved), `ActionSecretBackendGrant.PathPatterns` (path charset and segment rules from T014), `ActionSecretBackendGrant.Environments`, `ActionSecretBackendGrant.AllowPassthrough` (patterns or passthrough required) and `ActionSecretBackendGrant.Role`. Record `organization:secret_backend:grant_add|grant_update|grant_remove`
- [X] T021 [P] [US1] Implement the Vault `Health` call (`GET /v1/sys/health`, any HTTP response means reachable) in `services/actions/externalsecret/vault.go`, and the AWS health request (HTTPS to `secretsmanager.<region>.amazonaws.com` or the endpoint override, no SDK) in `services/actions/externalsecret/aws.go` (research R12)
- [X] T022 [US1] Implement `CheckHealth(ctx, backend)` and `CheckAllHealth(ctx)` in `services/actions/externalsecret/sweep.go`. They store only data-model.md `ActionSecretBackend.HealthStatus` and `ActionSecretBackend.HealthCheckedUnix`, mapping egress refusals to `blocked`, and never store or log response bodies (FR-007)
- [X] T023 [US1] Register the cron task `actions_secret_backend_health` (`@every 10m`) in `services/cron/tasks_actions.go`, only when Actions and `setting.Actions.ExternalSecretsEnabled` are both on
- [X] T024 [P] [US1] Add API structs `SecretBackend`, `SecretBackendHealth`, `CreateSecretBackendOption`, `EditSecretBackendOption`, `SecretBackendGrant`, `CreateSecretBackendGrantOption` and `EditSecretBackendGrantOption` in `modules/structs/actions_secret_backend.go`, following contracts/rest-api.md
- [X] T025 [US1] Add the connection and grant handlers with swagger comments in `routers/api/v1/org/action.go`, and model-to-API conversion in `services/convert/` (new function next to the existing Actions converters). Map service errors to the statuses in contracts/rest-api.md, set `X-Total-Count`, and paginate lists
- [X] T026 [US1] Register the routes under `/orgs/{org}/actions/secret-backends` in `routers/api/v1/api.go` with `reqToken()`, the organization scopes and `reqOrgOwnership()`. Return 404 when the feature is off. Register responses and options in `routers/api/v1/swagger/action.go` and `routers/api/v1/swagger/options.go`, then run `make generate-swagger`
- [X] T027 [P] [US1] Add `SecretBackendForm` and `SecretBackendGrantForm` with binding validation in `services/forms/secret_backend_form.go`
- [X] T028 [US1] Implement web handlers for list, new, edit, delete, health, grant new, grant edit and grant delete in `routers/web/shared/actions/secret_backends.go`. They call the T019–T022 service functions and follow `routers/web/shared/actions/variables.go`
- [X] T029 [US1] Register the org settings routes at `/org/{org}/settings/actions/secret-backends` next to `addSettingsSecretsRoutes()` in the org settings group of `routers/web/web.go`, only when the feature is enabled
- [X] T030 [P] [US1] Create `templates/shared/actions/secret_backend_list.tmpl` (connections with type, health status and checked time, and their grants) and `templates/shared/actions/secret_backend_edit.tmpl` (connection form with type-specific fields, grant form). Put logic in Go, pass struct data, and use `tw-*` and `flex-*` helpers
- [X] T031 [US1] Dispatch `PageType "secret-backends"` in `templates/org/settings/actions.tmpl` and add the navbar entry, shown only when the feature is enabled, in `templates/org/settings/navbar.tmpl`
- [X] T032 [P] [US1] Add all UI strings for T028–T031 in `options/locale/locale_en-US.json`

**Checkpoint**: Connections and grants can be managed through the UI and the API, with health status

---

## Phase 4: User Story 2 - Maintainer references an external secret in a workflow (Priority: P1)

**Goal**: A job that references an allowed Vault KV path receives the value in `task.Secrets`, masked, and never stored

**Independent Test**: In `TestActionsExternalSecrets`, a job on a granted repository receives the fake Vault value in `task.Secrets`; the summary lists the reference; the value appears in no DB table; a missing connection, a disabled feature or an unreadable reference fails the job before any step runs.

### Tests for User Story 2

- [X] T033 [P] [US2] Write `TestVaultLoginRead` in `services/actions/externalsecret/vault_test.go` against an `httptest.NewTLSServer` fake Vault: JWT login, KV v1 and KV v2 detection, missing key, non-string value, 403 and 404 mapped to `backend denied` and `not found`, namespace header, and no response body in returned errors
- [X] T034 [P] [US2] Extend `TestCreateOIDCClaims` in `services/actions/oidc_test.go` for the `environment` claim (present and omitted) and the `job_id` claim
- [X] T035 [P] [US2] Write `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`, with a reusable fake Vault helper (TLS, CA PEM passed to the connection, loopback allowed with `test.MockVariableValue(&setting.Security.AllowedHostList, ...)`, recording every request). Cover US2.1–US2.5 with `mockRunner`: the value is in `task.Secrets`; the path uses `inputs`; one failing reference fails the job with a summary naming it; the summary lists resolved references; disabled feature and missing connection fail. Assert that the value is absent from `action_task_external_secret`, `audit_event`, `action_run_job_summary` and `secret` (SC-008). Keep each subtest under 2s with no sleeps

### Implementation for User Story 2

- [X] T036 [US2] Add `environment` and `job_id` claims to `createOIDCClaims`, add them to `OIDCClaimsSupported()`, and export `MintJobOIDCToken(ctx, job, audience string) (string, error)` with a 5-minute lifetime in `services/actions/oidc.go` (contracts/backend-identity-and-calls.md "OIDC token minted for each job")
- [X] T037 [US2] Implement the Vault `Login` (`POST /v1/auth/{mount}/login` with the role from data-model.md `ActionSecretBackendGrant.Role`, falling back to `SecretBackendConfig.Role`) and `Read` (`GET /v1/{path}` with path segments URL-escaped again, KV v2 detection, `key` required) in `services/actions/externalsecret/vault.go`. Reject a login TTL longer than the job deadline with the `config` reason (research R7)
- [X] T038 [US2] Implement `Resolve(ctx, task) (map[string]string, error)` in `services/actions/externalsecret/resolve.go`. It: returns `feature disabled` when off; rejects repositories not owned by an org; evaluates references and environment (T011); looks up connections by name (data-model.md External secret reference `connection`); normalizes and matches (T014); mints one OIDC JWT and logs in once per connection; reads in parallel under one 3-second `context.WithTimeout`; revokes KV-only login tokens right after the reads; and returns typed errors that name the reference and its reason category. It never caches values (FR-015)
- [X] T039 [US2] Persist one `ActionTaskExternalSecret` row per reference in `services/actions/externalsecret/resolve.go`, setting data-model.md `ActionTaskExternalSecret.Outcome`, `ActionTaskExternalSecret.Kind`, `ActionTaskExternalSecret.BackendName` and `ActionTaskExternalSecret.DeadlineUnix` (task start + `ENDLESS_TASK_TIMEOUT`). Record `actions:external_secret:resolve` and `actions:external_secret:fail` with `audit.RecordAs(ctx, user_model.NewActionsUser(), …)` and origin `system`
- [X] T040 [US2] Write the job summary in `services/actions/externalsecret/resolve.go`: upsert the `ActionRunJobSummary` row with `StepIndex = -1` that holds the table from contracts/workflow-syntax.md "Job summary", or the single failure line. Follow `services/actions/invalid_workflow.go`
- [X] T041 [US2] Integrate with task pickup in `services/actions/task.go`: in `buildRunnerTask`, call `externalsecret.Resolve` after `GetSecretsOfTask` and merge the result (external names override stored ones); in `PickTask`, on a resolution error stop the task with `StatusFailure`, notify, and return no task; in `runnerWorkflowPayload`, strip `external-secrets` and `environment` from the payload sent to runners
- [X] T042 [US2] Make sure job outputs that contain a resolved value are masked like stored secrets, by checking that the runner masks every `task.Secrets` entry in outputs. Extend `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with an output assertion if the existing output path needs a server-side change in `services/actions/task.go`

**Checkpoint**: The core flow works against Vault KV

---

## Phase 5: User Story 3 - A job can only read what its repository was granted (Priority: P1)

**Goal**: Least-scope reads, isolation between jobs and repositories, and per-repository attribution at the backend

**Independent Test**: Two repositories with different grants on one connection cannot read each other's paths (direct, input-built or with traversal). The fake Vault records two logins with different `repository_id` claims.

### Tests for User Story 3

- [X] T043 [P] [US3] Extend `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with repo A and repo B: A referencing B's path is refused with no request to the fake Vault and a `deny` audit row; a `workflow_dispatch` input with `..` or `%2F` is rejected; both repos reading a shared path produce JWTs with different `repository_id` claims; a backend 403 for A's identity fails with no second login (US3.1–US3.5)

### Implementation for User Story 3

- [X] T044 [US3] Record `actions:external_secret:deny` with reasons `policy` and `invalid_path` in `services/actions/externalsecret/resolve.go` before any JWT is minted or any backend is contacted (US3.1, US3.2), with data-model.md `ActionTaskExternalSecret.Outcome` set to `denied`
- [X] T045 [US3] Make sure the Vault client in `services/actions/externalsecret/vault.go` never retries a failed read or login under another role or identity, and that one job's login token is never used for another task (US3.4, US3.5). Add a case to `TestVaultLoginRead` in `services/actions/externalsecret/vault_test.go`

**Checkpoint**: Isolation and least-scope guarantees are tested

---

## Phase 6: User Story 6 - Fork pull requests never receive external secrets (Priority: P1)

**Goal**: Fork pull requests skip every reference without contacting a backend; `pull_request_target` needs an explicit grant

**Independent Test**: A fork `pull_request` run gets no value, the fake Vault records no request, the summary says "skipped: fork pull request" and a `skip` audit row exists. A `pull_request_target` run without `AllowPullRequestTarget` fails.

### Tests for User Story 6

- [X] T046 [P] [US6] Extend `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go` with a fork `pull_request` run (including a passthrough reference), a `pull_request_target` run with and without the grant flag, and an unprotected-branch run against a `ProtectedRefsOnly` grant (US6.1–US6.3)

### Implementation for User Story 6

- [X] T047 [US6] Add the fork check at the start of `Resolve` in `services/actions/externalsecret/resolve.go` (research R5): when `run.IsForkPullRequest` and the event is not `pull_request_target`, mint no JWT, contact no backend, leave the names out of the secrets map, set data-model.md `ActionTaskExternalSecret.Outcome` to `skipped`, record `actions:external_secret:skip`, and list the references as "skipped: fork pull request" in the summary
- [X] T048 [US6] Deny `pull_request_target` references in `MatchGrant` in `services/actions/externalsecret/policy.go` unless data-model.md `ActionSecretBackendGrant.AllowPullRequestTarget` is set, and enforce `ActionSecretBackendGrant.ProtectedRefsOnly` against `ref_protected` from `GenerateGiteaContext`, returning the `pull_request_target` and `policy` deny reasons. Add these cases to `TestMatchGrant` in `services/actions/externalsecret/policy_test.go`

**Checkpoint**: All P1 stories are done; this is the MVP release scope

---

## Phase 7: User Story 4 - Rotation and revocation take effect for the next job (Priority: P2)

**Goal**: Every job start reads the backend's current state

**Independent Test**: Change the fake Vault's value between two jobs; the second job gets the new value. Make the fake Vault return 404 or 403; the next job fails.

### Tests for User Story 4

- [X] T049 [P] [US4] Extend `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`: rotate the fake Vault value between two jobs and assert the second gets the new one; revoke it and assert the next job fails with no earlier copy served; re-run a job and assert a fresh read (US4.1, US4.2, US4.4)

### Implementation for User Story 4

- [X] T050 [US4] Check that `Resolve` in `services/actions/externalsecret/resolve.go` and `buildRunnerTask` in `services/actions/task.go` keep no value across calls (no package-level maps of values, no reuse on re-run attempts), and that a connection deleted or a grant narrowed while jobs are queued is re-read at pickup. Fix any gap found

**Checkpoint**: Rotation and revocation behavior is proven by tests

---

## Phase 8: User Story 5 - Leased, short-lived credentials last only as long as the job (Priority: P2)

**Goal**: One lease per job, renewed while running, revoked when the job ends, never outliving the job deadline

**Independent Test**: `TestExternalSecretLeaseSweep` passes for success, failure, cancel, timeout, abandonment and restart. In the manual scenario, a cancelled job's lease disappears from Vault within 1 minute.

### Tests for User Story 5

- [X] T051 [P] [US5] Write `TestVaultLeases` in `services/actions/externalsecret/vault_test.go`: a leased read is detected by `lease_id`; `renew-self` uses `increment = deadline - now`; lease renewal is capped at the deadline; `revoke-self` and `sys/leases/revoke` are called correctly
- [X] T052 [P] [US5] Write `TestExternalSecretLeaseSweep` in `services/actions/externalsecret/sweep_test.go`, with fixture tasks in each final status and a running one: active leases of ended tasks are revoked or marked expired; running tasks' leases near expiry are renewed; the restart path (no in-memory token) logs in again for running tasks and uses `sys/leases/revoke` for ended ones; the conditional update stops double revocation

### Implementation for User Story 5

- [X] T053 [US5] Implement the in-memory session map keyed by task ID (`Put`, `Get`, `Drop`) in `services/actions/externalsecret/session.go`, holding only the login token and any passthrough child token (data-model.md "In-memory only")
- [X] T054 [US5] Implement Vault `RenewToDeadline` (`renew-self`), `RenewLease` (`sys/leases/renew`), `RevokeSelf` and `RevokeLease` (`sys/leases/revoke`) in `services/actions/externalsecret/vault.go`
- [X] T055 [US5] In `Resolve` in `services/actions/externalsecret/resolve.go`, when any read returns a lease: renew the login token to the deadline, keep it in the session map, and store data-model.md `ActionTaskExternalSecret.LeaseID`, `ActionTaskExternalSecret.LeaseState` (`active`) and `ActionTaskExternalSecret.LeaseExpiresUnix` (capped at `ActionTaskExternalSecret.DeadlineUnix`). Record `actions:external_secret:lease_issue`
- [X] T056 [US5] Implement `SweepLeases(ctx)` in `services/actions/externalsecret/sweep.go`, following research R9: revoke leases of ended tasks (via `revoke-self` when the token is in memory, else `sys/leases/revoke` per lease ID) and move them to `revoked` or `expired`; renew leases of running tasks that expire within two sweep intervals, logging in again with a fresh JWT if the token is not in memory; drop session entries of ended tasks. Record `actions:external_secret:lease_revoke`. Revoke the leases of tasks whose connection was deleted
- [X] T057 [US5] Register the cron task `actions_external_secret_leases` (`@every 30s`, `RunAtStart: true`) in `services/cron/tasks_actions.go`, only when the feature is enabled
- [X] T058 [US5] On the `PickTask` release path in `services/actions/task.go` (request context cancelled after resolution), revoke any token and leases obtained for that task right away and drop its session entry
- [X] T059 [P] [US5] Delete `action_task_external_secret` rows together with their runs in `services/actions/cleanup.go`

**Checkpoint**: Leases are bounded by the job deadline and revoked within a minute of the job ending

---

## Phase 9: User Story 2 (continued) - AWS Secrets Manager reads (Priority: P1, scheduled after P2 as in the plan)

**Goal**: The second supported backend type from FR-004

**Independent Test**: `TestAWS` passes against an `httptest` fake STS and Secrets Manager; a job referencing an `aws-secrets-manager` connection receives the value.

- [X] T060 [US2] First check whether minio-go's `pkg/signer`, already in the tree, can SigV4-sign Secrets Manager requests (research R8). If it cannot, add `github.com/aws/aws-sdk-go-v2` (`aws`, `credentials`), `service/sts` and `service/secretsmanager` (not `config`) to `go.mod`, then run `make tidy`. Record the outcome in `specs/001-external-secret-backends/research.md` R8
- [X] T061 [US2] Implement the AWS `Login` (`AssumeRoleWithWebIdentity` with `RoleSessionName = gitea-<repoID>-<runID>-<jobID>`, `DurationSeconds = 900`, role from data-model.md `ActionSecretBackendGrant.Role` falling back to `SecretBackendConfig.Role`, region from `SecretBackendConfig.Region`) and `Read` (`GetSecretValue`, with `key` optionally picking a top-level string field from a JSON `SecretString`, per data-model.md External secret reference `key`) in `services/actions/externalsecret/aws.go`. All HTTP traffic uses the T016 egress client, with no ambient credentials
- [X] T062 [P] [US2] Write `TestAWS` in `services/actions/externalsecret/aws_test.go` against an `httptest` fake: session naming, JSON key pick, missing key, access denied and not found mapped to reason categories, and no body leakage
- [X] T063 [US2] Add an `aws-secrets-manager` case to `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`, using the endpoint override pointed at the fake

---

## Phase 10: User Story 7 - Passthrough for tools that talk to the backend themselves (Priority: P3)

**Goal**: A job with a passthrough-enabled grant receives a masked, job-bounded backend credential for its own identity

**Independent Test**: With `AllowPassthrough`, the job gets a Vault child token (or AWS STS credentials) whose TTL is at most the remaining job time; without it, the job fails.

### Tests for User Story 7

- [X] T064 [P] [US7] Add passthrough cases to `TestVaultLeases` in `services/actions/externalsecret/vault_test.go` (child token `ttl` and `explicit_max_ttl` equal the remaining time) and to `TestAWS` in `services/actions/externalsecret/aws_test.go` (`DurationSeconds = min(ENDLESS_TASK_TIMEOUT, 12h)`, refused under 15 minutes)
- [X] T065 [P] [US7] Extend `TestActionsExternalSecrets` in `tests/integration/actions_external_secrets_test.go`: passthrough refused without the grant flag; with the flag, the token is in `task.Secrets` and a `passthrough` audit row exists (US7.1–US7.3)

### Implementation for User Story 7

- [X] T066 [US7] Implement Vault `Passthrough` (`POST /v1/auth/token/create` as a child of the login token) in `services/actions/externalsecret/vault.go`, and AWS `Passthrough` (STS credentials delivered as `<NAME>_AWS_ACCESS_KEY_ID`, `<NAME>_AWS_SECRET_ACCESS_KEY` and `<NAME>_AWS_SESSION_TOKEN`) in `services/actions/externalsecret/aws.go`
- [X] T067 [US7] Handle passthrough references in `Resolve` in `services/actions/externalsecret/resolve.go`: require data-model.md `ActionSecretBackendGrant.AllowPassthrough` (deny reason `passthrough_not_allowed`); for Vault, renew the login token to the deadline, keep it in the session map, and store the token accessor in `ActionTaskExternalSecret.LeaseID` with `ActionTaskExternalSecret.Kind` = `passthrough`; for AWS, store no lease row state. Record `actions:external_secret:passthrough` and add "passthrough token issued" to the summary

**Checkpoint**: Passthrough works for both backend types

---

## Phase 11: User Story 8 - Audit and observability (Priority: P3)

**Goal**: Every configuration change and every resolution outcome is in the audit log without values

**Independent Test**: After the integration tests run, every action from contracts/audit-events.md has at least one row, with the expected metadata and no secret values.

- [X] T068 [US8] Check that every action in contracts/audit-events.md is recorded with the listed metadata (run ID, job ID, connection, path, key, reason, lease ID) and never a value, token or JWT, in `services/actions/externalsecret/service.go`, `services/actions/externalsecret/resolve.go` and `services/actions/externalsecret/sweep.go`. Add any missing event
- [X] T069 [US8] Add one assertion helper to `tests/integration/actions_external_secrets_test.go` that checks the audit actions seen across the test and that no audit row contains the fake secret values (US8.1, US8.2, SC-008)

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Docs, lint and final validation

- [X] T070 [P] Write the user-facing docs for the Gitea docs repository (separate PR): connection setup, backend-side roles for Vault and AWS (including the recommended policy from contracts/backend-identity-and-calls.md), the `external-secrets` syntax, the policy model, environments not being a security boundary, passthrough, fork behavior, rotation for running jobs, masking limits, and the `EXTERNAL_SECRETS_ENABLED` cheat-sheet entry (FR-025). Draft it in `specs/001-external-secret-backends/docs-draft.md` until the docs PR exists
- [X] T071 Run `make fmt`, `make generate-swagger`, `make lint-go` and `make lint-templates`, and fix the causes of any findings, in the files changed above
- [X] T072 Run every command in the "Automated tests" table of `specs/001-external-secret-backends/quickstart.md`, including `make test-migration`, and confirm each integration test stays under 2s
- [X] T073 Walk through the manual scenario in `specs/001-external-secret-backends/quickstart.md` against a `vault server -dev-tls`, and record any deviation — **Deviation recorded: not executed** (no Vault binary or act_runner in the implementation environment; see research.md "Implementation notes"). The fake-Vault integration test covers the same flows

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every story
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational, and on US1's service layer (T018–T020) to create connections and grants in tests
- **US3 (Phase 5)** and **US6 (Phase 6)**: Depend on US2's `Resolve` (T038). They can run in parallel with each other
- **US4 (Phase 7)**: Depends on US2
- **US5 (Phase 8)**: Depends on US2
- **AWS (Phase 9)**: Depends on US2 and on T021 for the AWS health file
- **US7 (Phase 10)**: Depends on US5 (session map, renew to deadline) and on Phase 9 for AWS passthrough. The Vault part needs only US5
- **US8 (Phase 11)**: Depends on every phase that records events
- **Polish (Phase 12)**: Depends on all desired stories

### Story completion order

```text
Setup → Foundational → US1 → US2 ─┬─ US3
                                  ├─ US6      (P1 complete = MVP)
                                  ├─ US4
                                  ├─ US5 ── US7 (Vault)
                                  └─ AWS ── US7 (AWS)
                                              └─ US8 → Polish
```

### Within each story

- Tests first; they should fail before the implementation
- Models → services → routers and templates
- `resolve.go` tasks touch one file, so do them in order

---

## Parallel Examples

### Foundational

```text
Task: "T004 NewSecretBackendPolicy in modules/egress/policies.go"
Task: "T007 ActionTaskExternalSecret in models/actions/task_external_secret.go"
Task: "T010 Audit actions in models/audit/action.go"
Task: "T011 jobparser fields in modules/actions/jobparser/model.go"
Task: "T014 NormalizePath and MatchGrant in services/actions/externalsecret/policy.go"
Task: "T016 backend interface in services/actions/externalsecret/backend.go"
```

### User Story 1

```text
Task: "T017 TestAPIOrgSecretBackends in tests/integration/api_org_secret_backends_test.go"
Task: "T021 Health calls in services/actions/externalsecret/vault.go and aws.go"
Task: "T024 API structs in modules/structs/actions_secret_backend.go"
Task: "T027 Forms in services/forms/secret_backend_form.go"
Task: "T030 Templates in templates/shared/actions/"
Task: "T032 Locale strings in options/locale/locale_en-US.json"
```

### User Story 2

```text
Task: "T033 TestVaultLoginRead in services/actions/externalsecret/vault_test.go"
Task: "T034 TestCreateOIDCClaims in services/actions/oidc_test.go"
Task: "T035 TestActionsExternalSecrets in tests/integration/actions_external_secrets_test.go"
```

### User Story 5

```text
Task: "T051 TestVaultLeases in services/actions/externalsecret/vault_test.go"
Task: "T052 TestExternalSecretLeaseSweep in services/actions/externalsecret/sweep_test.go"
Task: "T059 Cleanup in services/actions/cleanup.go"
```

---

## Implementation Strategy

### MVP first (P1 stories)

1. Phase 1 and Phase 2
2. US1: connections and grants. Validate with `TestAPIOrgSecretBackends`
3. US2: Vault KV resolution. Validate with `TestActionsExternalSecrets`
4. US3 and US6: isolation and fork safety. These are required before the feature is safe to enable, so the MVP includes them
5. **Stop and validate** with quickstart.md steps 1–6 and 9–10

### Incremental delivery

1. MVP (US1, US2 Vault KV, US3, US6)
2. US4 tests, then US5 leases
3. AWS Secrets Manager
4. US7 passthrough
5. US8 audit check and docs

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- `services/actions/externalsecret/resolve.go`, `vault.go` and `tests/integration/actions_external_secrets_test.go` are edited by several stories; do not run those tasks in parallel
- Error prefixes such as `fmt.Errorf("Resolve: %w", err)` must name the function they are in
- New `.go` files get a 2026 copyright header
- Commit after each task or logical group, using Conventional Commits
